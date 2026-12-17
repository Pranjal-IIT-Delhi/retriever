"""Probe each free search engine of ddgs alone (network, no model, no key).

For each engine in turn, every question is searched as written, one search at a time with a pause
between them, through `retriever.search.ddgs_engine_search` (the same call free search makes). Each
search is counted as: results, empty, blocked (an HTTP status other than 200, or a robot check
served with 200) or failed (a timeout, a connection refused). "Answer in results" counts the
questions whose expected answer is in a result's title or snippet (evals/answer_match.py: the
expected text, or the same date or number); anything else about the results is read by hand.

    uv run python evals/probe_ddgs_engines.py --questions evals/simpleqa_sample.jsonl --limit 10 \\
        --out evals/results/ddgs-probe.json
    uv run python evals/probe_ddgs_engines.py --query keywords --pause 6

Engines run side by side (each is a different site); searches on one engine run one at a time.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from answer_match import states


def probe_engine(engine: str, questions: list[dict], pause: float, timeout: float, search=None,
                 query: str = "question") -> list[dict]:
    """One row per question: outcome, results, answer in results, seconds, reason. `query`:
    "question" searches the question as written, "keywords" the query code makes from it
    (retriever.search.keyword_query, the question without the words it is framed with)."""
    from retriever.search import EngineBlocked, ddgs_engine_search, keyword_query

    search = search or ddgs_engine_search
    rows = []
    for n, item in enumerate(questions):
        if n and pause:
            time.sleep(pause)
        started = time.monotonic()
        row = {"engine": engine, "id": item["id"], "outcome": "results", "results": 0, "answer": False, "reason": ""}
        try:
            text = keyword_query(item["question"]) if query == "keywords" else item["question"]
            found = search(engine, text, timeout)
            row["results"] = len(found)
            row["outcome"] = "results" if found else "empty"
            row["answer"] = any(states(f"{r.get('title', '')}: {r.get('body', '')}", item["expected_any"],
                                       item.get("aliases")) for r in found)
            row["urls"] = [r.get("href", "") for r in found]
        except EngineBlocked as exc:
            row["outcome"], row["reason"] = "blocked", exc.reason
        except Exception as exc:
            row["outcome"], row["reason"] = "failed", f"{type(exc).__name__}: {str(exc)[:160]}"
        row["seconds"] = round(time.monotonic() - started, 2)
        rows.append(row)
    return rows


def table(rows: list[dict], engines: list[str]) -> str:
    lines = ["| Engine | Searches | With results | Empty | Blocked | Failed | Answer in results | Median s | Reasons |",
             "|---|---|---|---|---|---|---|---|---|"]
    for engine in engines:
        mine = [r for r in rows if r["engine"] == engine]
        count = {k: sum(r["outcome"] == k for r in mine) for k in ("results", "empty", "blocked", "failed")}
        reasons = sorted({r["reason"] for r in mine if r["reason"]})
        median = statistics.median(r["seconds"] for r in mine) if mine else 0
        lines.append(f"| {engine} | {len(mine)} | {count['results']} | {count['empty']} | {count['blocked']} | "
                     f"{count['failed']} | {sum(r['answer'] for r in mine)} | {median:.1f} | "
                     f"{'; '.join(reasons)[:120]} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    from retriever.search import DDGS_ENGINES

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--questions", type=Path, default=Path("evals/simpleqa_sample.jsonl"))
    parser.add_argument("--limit", type=int, default=10, help="the first N questions with an expected answer")
    parser.add_argument("--engines", nargs="+", default=list(DDGS_ENGINES))
    parser.add_argument("--pause", type=float, default=3.0, help="seconds between two searches on one engine")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--query", choices=("question", "keywords"), default="question",
                        help="search the question as written, or the keyword query code makes from it")
    parser.add_argument("--out", type=Path, help="write every row as JSON here")
    args = parser.parse_args(argv)
    questions = [json.loads(line) for line in args.questions.read_text(encoding="utf-8").splitlines() if line.strip()]
    questions = [q for q in questions if q.get("expected_any")][: args.limit]
    with ThreadPoolExecutor(max_workers=len(args.engines)) as pool:
        per_engine = list(pool.map(lambda e: probe_engine(e, questions, args.pause, args.timeout, query=args.query), args.engines))
    rows = [r for rs in per_engine for r in rs]
    print(table(rows, args.engines))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
