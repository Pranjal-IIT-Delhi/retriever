"""Where the time goes: a summary of the per-step timings that runs and captures record.

    uv run python evals/timing_report.py evals/fixtures/simpleqa          # a capture (fixtures folder)
    uv run python evals/timing_report.py evals/results/20261214-201500.json  # a run_evals.py result

Every run records one entry per step in `RunStats.timings`: each search per provider, each page
(waiting for a download slot, the download, text extraction, the browser, the reader service),
passage choice, and each model call (with the time spent waiting out rate limits). Steps run side by
side, so their seconds add up to more than the wall clock. This report gives both:

* busy time: for each kind of step, how long at least one of them was running (overlaps counted
  once), against the wall clock. This is where the wall-clock time went.
* totals and spread: count, total, median, 90th percentile and slowest, per step, per search provider
  (with what each returned: results, empty, a timeout, a refused connection, ...) and per model stage.
* the slowest questions and the slowest pages, with what each page spent its time on.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

PAGE_STEPS = ("fetch_wait", "download", "extract", "browser", "reader")


def load_runs(paths: list[Path]) -> list[dict]:
    """One dict per question: id, seconds (wall clock) and timings."""
    runs: list[dict] = []
    for path in paths:
        files = sorted(path.glob("*.json")) if path.is_dir() else [path]
        for f in files:
            data = json.loads(f.read_text(encoding="utf-8"))
            rows = data.get("rows") if isinstance(data, dict) and "rows" in data else [data]
            for row in rows:
                if isinstance(row, dict) and row.get("timings"):
                    runs.append({"id": row.get("id", f.stem), "seconds": row.get("seconds"), "timings": row["timings"]})
    return runs


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))] if ordered else 0.0


def busy_seconds(entries: list[dict]) -> float:
    """How long at least one of these steps was running: the union of their time spans."""
    spans = sorted((e["start"], e["start"] + e["seconds"]) for e in entries)
    total, end = 0.0, float("-inf")
    for a, b in spans:
        if b <= end:
            continue
        total += b - max(a, end)
        end = b
    return total


def wall_clock(run: dict) -> float:
    if run.get("seconds") is not None:
        return float(run["seconds"])
    return max((e["start"] + e["seconds"] for e in run["timings"]), default=0.0)


def stages(timings: list[dict]) -> dict[str, float]:
    """Seconds of one search-only question by stage, on the clock: search (first query sent to last
    provider answer), pick (ranking the results), read (pick done to passage selection starting:
    downloading and extracting pages) and passages (choosing them). Empty without timings."""
    if not timings:
        return {}
    t0 = min(e["start"] for e in timings)

    def span(step: str) -> tuple[float, float] | None:
        es = [e for e in timings if e["step"] == step]
        return (min(e["start"] for e in es) - t0, max(e["start"] + e["seconds"] for e in es) - t0) if es else None

    search, pick, passages = span("search"), span("page_rerank"), span("passages")
    out: dict[str, float] = {}
    if search:
        out["search"] = search[1] - search[0]
    if pick:
        out["pick"] = pick[1] - pick[0]
    picked = (pick or search or (0.0, 0.0))[1]
    if passages:
        out["read"] = max(0.0, passages[0] - picked)
        out["passages"] = passages[1] - passages[0]
    return {k: round(v, 1) for k, v in out.items()}


def spread(values: list[float]) -> dict:
    return {"count": len(values), "total": round(sum(values), 1), "median": round(median(values), 2) if values else 0,
            "p90": round(percentile(values, 0.9), 2), "max": round(max(values, default=0), 2)}


def summarize(runs: list[dict], top: int = 10) -> dict:
    walls = [wall_clock(r) for r in runs]
    busy: dict[str, float] = defaultdict(float)
    by_step: dict[str, list[float]] = defaultdict(list)
    providers: dict[str, list[float]] = defaultdict(list)
    outcomes: dict[str, Counter] = defaultdict(Counter)
    stages: dict[str, list[float]] = defaultdict(list)
    rate_wait: dict[str, float] = defaultdict(float)
    pages: list[dict] = []
    for run in runs:
        kinds: dict[str, list[dict]] = defaultdict(list)
        parts: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        for e in run["timings"]:
            step = e["step"]
            kinds[step].append(e)
            by_step[step].append(e["seconds"])
            if step == "search":
                providers[e.get("provider", "?")].append(e["seconds"])
                outcomes[e.get("provider", "?")][e.get("outcome", "?")] += 1
            elif step == "model":
                stages[e.get("stage", "?")].append(e["seconds"])
                rate_wait[e.get("stage", "?")] += e.get("rate_limit_wait") or 0.0
            if step in PAGE_STEPS and e.get("url"):
                parts[e["url"]][step] += e["seconds"]
        for step, entries in kinds.items():
            busy[step] += busy_seconds(entries)
        for e in kinds.get("page", []):
            pages.append({"question": run["id"], "url": e.get("url"), "seconds": e["seconds"], "outcome": e.get("outcome"),
                          "chars": e.get("chars"), **{k: round(v, 2) for k, v in parts[e.get("url")].items()}})
    wall = sum(walls)
    return {
        "questions": len(runs),
        "wall_clock": spread(walls),
        "busy": {step: {"seconds": round(s, 1), "share_of_wall_clock": round(s / wall, 3) if wall else 0}
                 for step, s in sorted(busy.items(), key=lambda kv: -kv[1])},
        "steps": {step: spread(v) for step, v in sorted(by_step.items(), key=lambda kv: -sum(kv[1]))},
        "search_providers": {p: {**spread(v), "outcomes": dict(outcomes[p])} for p, v in providers.items()},
        "model_stages": {s: {**spread(v), "rate_limit_wait": round(rate_wait[s], 1)} for s, v in stages.items()},
        "slowest_questions": sorted(({"id": r["id"], "seconds": round(wall_clock(r), 1)} for r in runs),
                                    key=lambda r: -r["seconds"])[:top],
        "slowest_pages": sorted(pages, key=lambda p: -p["seconds"])[:top],
    }


def markdown(s: dict) -> str:
    w = s["wall_clock"]
    out = [(f"{s['questions']} questions, {w['total']}s in all: median {w['median']}s, 90th percentile {w['p90']}s, "
            f"slowest {w['max']}s."), "",
           "Busy time (at least one step of this kind running; overlaps counted once):", "",
           "| Step | Busy seconds | Share of wall clock |", "|---|---|---|"]
    out += [f"| {k} | {v['seconds']} | {v['share_of_wall_clock']:.0%} |" for k, v in s["busy"].items()]
    out += ["", "| Step | Count | Total s | Median s | 90th pct s | Max s |", "|---|---|---|---|---|---|"]
    out += [f"| {k} | {v['count']} | {v['total']} | {v['median']} | {v['p90']} | {v['max']} |" for k, v in s["steps"].items()]
    if s["search_providers"]:
        out += ["", "| Search provider | Calls | Median s | 90th pct s | Max s | Outcomes |", "|---|---|---|---|---|---|"]
        out += [f"| {k} | {v['count']} | {v['median']} | {v['p90']} | {v['max']} | "
                + ", ".join(f"{o} {n}" for o, n in sorted(v["outcomes"].items(), key=lambda kv: -kv[1])) + " |"
                for k, v in s["search_providers"].items()]
    if s["model_stages"]:
        out += ["", "| Model stage | Calls | Total s | Median s | Max s | Rate-limit wait s |", "|---|---|---|---|---|---|"]
        out += [f"| {k} | {v['count']} | {v['total']} | {v['median']} | {v['max']} | {v['rate_limit_wait']} |"
                for k, v in s["model_stages"].items()]
    out += ["", "Slowest questions: " + ", ".join(f"{q['id']} {q['seconds']}s" for q in s["slowest_questions"])]
    if s["slowest_pages"]:
        out += ["", "| Page | Seconds | Outcome | Wait | Download | Extract | Browser | Reader |", "|---|---|---|---|---|---|---|---|"]
        out += [f"| {p['url']} | {round(p['seconds'], 1)} | {p['outcome']} | {p.get('fetch_wait', 0)} | {p.get('download', 0)} | "
                f"{p.get('extract', 0)} | {p.get('browser', 0)} | {p.get('reader', 0)} |" for p in s["slowest_pages"]]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("paths", type=Path, nargs="+", help="fixtures folders or run_evals.py result files")
    parser.add_argument("--top", type=int, default=10, help="slowest questions and pages to list")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    runs = load_runs(args.paths)
    if not runs:
        sys.exit("No timings found: capture or run again with this version (older files have none).")
    summary = summarize(runs, args.top)
    print(json.dumps(summary, indent=1) if args.json else markdown(summary))


if __name__ == "__main__":
    main()
