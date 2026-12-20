"""Where a search-only question's seconds went, from its timings (RunStats.timings).

Stages are spans on the run's clock: search (the first query sent to the last provider's answer),
pick (ranking the results), read (pick done to passage choice starting: downloading and extracting
pages) and passages (choosing them). "Waited on" names what reading was held by when it stopped:
with the reading budget used up, the page steps still running; otherwise the page step that
finished last before passage choice began.
"""

from __future__ import annotations

from urllib.parse import urlsplit

# page steps, and how they are named in "waited on"
PAGE_STEP_NAMES = {"download": "download", "extract": "extraction", "reader": "reader", "browser": "browser"}
BUDGET_SLACK = 0.15  # reading that ran this close to page_budget_seconds used it up
END_SLACK = 0.05


def _span(timings: list[dict], step: str) -> tuple[float, float] | None:
    es = [e for e in timings if e["step"] == step]
    return (min(e["start"] for e in es), max(e["start"] + e["seconds"] for e in es)) if es else None


def stages(timings: list[dict]) -> dict[str, float]:
    """Seconds by stage: search, pick, read, passages (those that ran). Empty without timings."""
    if not timings:
        return {}
    t0 = min(e["start"] for e in timings)
    search, pick, passages = _span(timings, "search"), _span(timings, "page_rerank"), _span(timings, "passages")
    out: dict[str, float] = {}
    if search:
        out["search"] = search[1] - search[0]
    if pick:
        out["pick"] = pick[1] - pick[0]
    picked = (pick or search or (t0, t0))[1]
    if passages:
        out["read"] = max(0.0, passages[0] - picked)
        out["passages"] = passages[1] - passages[0]
    return {k: round(v, 1) for k, v in out.items()}


def step_name(entry: dict) -> str | None:
    """How a page step is named in "waited on" (None for a step that is not a page's)."""
    step = entry["step"]
    if step.startswith("fallback_"):
        return step.removeprefix("fallback_")
    if step == "fetch_wait":
        return "Wikipedia queue" if "wikipedia.org" in entry.get("url", "") else "site queue"
    return PAGE_STEP_NAMES.get(step)


def cancelled(entry: dict) -> bool:
    """A page step stopped when reading ended (pipeline: nobody waited for the page any more)."""
    return entry.get("outcome") == "CancelledError"


def site(url: str) -> str:
    host = urlsplit(url).netloc.lower()
    return host.removeprefix("www.")


def waited_on(timings: list[dict], budget: float) -> tuple[str, list[tuple[str, str]]]:
    """What reading was waiting on when it stopped, as (kind, site) pairs: ("budget", the page steps
    still running) when it used up `budget` seconds (page_budget_seconds), else ("last", [the page
    step that finished last]); ("none", []) when no page step ran."""
    pick = _span(timings, "page_rerank") or _span(timings, "search")
    passages = _span(timings, "passages")
    if not passages:
        return "none", []
    stop = passages[0]
    steps = [e for e in timings if step_name(e) and e["start"] < stop]
    if pick and stop - pick[1] >= budget - BUDGET_SLACK:
        running = [e for e in steps if e["start"] + e["seconds"] > stop + END_SLACK or cancelled(e)]
        if running:
            return "budget", sorted({(step_name(e) or "", site(e.get("url", ""))) for e in running})
    # a step cancelled when reading ended (nobody waited for its page) ends there too, but held nothing up
    done = [e for e in steps if e["start"] + e["seconds"] <= stop + END_SLACK and e["step"] != "fetch_wait"
            and not cancelled(e)]
    if not done:
        return "none", []
    last = max(done, key=lambda e: e["start"] + e["seconds"])
    return "last", [(step_name(last) or "", site(last.get("url", "")))]


def speed_line(timings: list[dict], budget: float) -> str:
    """One line: search · read · passages · what reading waited on."""
    st = stages(timings)
    if not st:
        return ""
    parts = [f"{k} {st[k]:.1f} s" for k in ("search", "read", "passages") if k in st]
    how, pairs = waited_on(timings, budget)
    names = ", ".join(f"{kind} {where}".strip() for kind, where in pairs)
    if how == "budget":
        parts.append(f"read hit its {budget:g} s limit, still waiting on {names}")
    elif how == "last":
        parts.append(f"read waited on {names}")
    return " · ".join(parts)
