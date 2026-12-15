"""Discovery fixtures: search results and page texts saved once, then passage recall measured
offline in seconds (ROADMAP, Phase 6, step 2).

Save the fixtures (network only, no model; run once per question set):

    uv run python evals/discovery_fixtures.py capture --questions evals/simpleqa_sample.jsonl \\
        --log evals/baseline/2026-12-13/simpleqa.llm.jsonl.gz --out evals/fixtures/simpleqa
    uv run python evals/discovery_fixtures.py capture --questions evals/questions.jsonl \\
        --log evals/baseline/2026-12-13/web30.llm.jsonl.gz --out evals/fixtures/web30
    uv run python evals/discovery_fixtures.py capture --questions evals/frames_sample.jsonl --out evals/fixtures/frames

For each question it searches the question as written and the planner's queries from the
baseline log (when given), with your configured search providers, reads every page found, and
writes one JSON file: the queries and their results, the page texts, and the sentences that state
the expected answer (evals/answer_match.py: exact text, or the same date or number).

Measure (offline, no network):

    uv run python evals/discovery_fixtures.py recall evals/fixtures/simpleqa
    uv run python evals/discovery_fixtures.py recall evals/fixtures/simpleqa --providers exa tavily wikipedia

For each way of choosing queries (the planner's logged queries; the question as written; both),
it repeats what the pipeline does with the saved results (merge, take the first pages, pick
passages) and counts the questions whose answer is still present after each step: the search
results (titles and snippets), the pages read, the passages sent to the extractor. Every change to
search, page reading or passage choice is judged on these numbers.

--providers keeps only the saved results that came from those providers, to see what a setup
without the others would have found. The capture saved at most search_results_per_query merged
results per query, so results that a left-out provider pushed below that line are missing: the
numbers are a floor for the smaller setup.

The capture asks every configured provider, free search (ddgs) included, so that any subset can be
measured later.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from answer_match import states

QUERY_SETS = ("logged", "question", "both")
STEPS = ("search", "pages", "passages")
# "Oct. 30" and "Robert H. Dicke" stay one sentence: no break after a lone capital and its full stop
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])(?<!\b[A-Z]\.)\s+(?=[A-Z\"“(])|\n+")


def answer_sentences(text: str, expected: list[str], aliases: list[str] | None = None) -> list[str]:
    """The sentences of a page that state the expected answer."""
    return [s.strip() for s in _SENTENCE_BREAK.split(text) if s.strip() and states(s, expected, aliases)]


def planner_queries(log_path: Path) -> dict[str, list[str]]:
    """Question as written -> the planner's search queries, from a model-call log."""
    from trace_losses import _json, _question_of, read_jsonl

    out: dict[str, list[str]] = {}
    for e in read_jsonl(log_path):
        if e.get("stage") != "plan":
            continue
        q = _question_of(e)
        for sq in _json(e.get("output")).get("sub_questions") or []:
            out.setdefault(q, []).extend(sq.get("search_queries") or [])
    return out


def queries_for(fixture: dict, which: str) -> list[str]:
    logged = fixture.get("logged_queries") or []
    if which == "logged":
        return logged
    if which == "question":
        return [fixture["question"]]
    return [*logged, fixture["question"]]


async def measure(
    fixtures: list[dict], settings, providers: list[str] | None = None, lost: dict[str, list[str]] | None = None
) -> dict[str, dict[str, int]]:
    """Per query set: the number of questions whose answer is present after each step (only the
    results of `providers`, when given). `lost`, when given, collects per query set the ids of the
    questions whose answer was on a page read but in no passage sent."""
    from retriever.evidence import select_passages
    from retriever.models import Document, SearchHit
    from retriever.search import pick_pages

    counts = {which: dict.fromkeys(STEPS, 0) | {"questions": 0} for which in QUERY_SETS}
    for f in fixtures:
        expected, aliases = f["expected"], f.get("aliases")
        for which in QUERY_SETS:
            queries = queries_for(f, which)
            if not queries:
                continue
            counts[which]["questions"] += 1
            lists = [[SearchHit(**h) for h in f["searches"].get(q, [])
                      if providers is None or h.get("provider") in providers] for q in queries]
            focus = " ".join([f["question"], *queries])
            hits = await pick_pages(focus, lists, settings)
            if any(states(f"{h.title}: {h.snippet}", expected, aliases) for h in hits):
                counts[which]["search"] += 1
            docs = [Document(**f["pages"][h.url]) for h in hits if h.url in f["pages"]]
            on_pages = any(states(d.text, expected, aliases) for d in docs)
            counts[which]["pages"] += on_pages
            passages = await select_passages(focus, docs, settings) if docs else []
            if any(states(p.text, expected, aliases) for p in passages):
                counts[which]["passages"] += 1
            elif lost is not None:
                lost.setdefault(which, []).append(f"{f['id']}{'' if on_pages else ' (pages)'}")
    return counts


def load_fixtures(folder: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


def table(counts: dict[str, dict[str, int]]) -> str:
    lines = ["| Queries | Questions | Answer in search results | In pages read | In passages to the extractor |",
             "|---|---|---|---|---|"]
    for which, c in counts.items():
        if c["questions"]:
            lines.append(f"| {which} | {c['questions']} | {c['search']} | {c['pages']} | {c['passages']} |")
    return "\n".join(lines)


async def capture(questions: list[dict], logged: dict[str, list[str]], out: Path, settings) -> None:
    import httpx

    from retriever.context import RunContext
    from retriever.fetch import fetch_document
    from retriever.search import web_search

    out.mkdir(parents=True, exist_ok=True)
    # save every provider's results, ddgs included, so that any subset can be measured later
    settings = settings.model_copy(update={"ddgs_primary": "always"})
    async with httpx.AsyncClient(headers={"User-Agent": settings.user_agent}, follow_redirects=True) as http:
        for item in questions:
            expected = item.get("expected_any") or []
            if not expected:
                continue
            ctx = RunContext(settings=settings, question=item["question"])
            ctx.http = http
            started = time.monotonic()
            queries = list(dict.fromkeys([item["question"], *logged.get(item["question"], [])]))
            searches = {}
            for q in queries:
                searches[q] = [h.model_dump() for h in await web_search(ctx, q)]
            urls = list(dict.fromkeys(h["url"] for hits in searches.values() for h in hits))
            docs = await asyncio.gather(*(fetch_document(ctx, u) for u in urls))
            pages = {d.url: d.model_dump() for d in docs if d is not None}
            fixture = {
                "id": item["id"], "question": item["question"], "expected": expected,
                "aliases": item.get("aliases") or [],
                "logged_queries": logged.get(item["question"], []),
                "searches": searches, "pages": pages,
                "answer_sentences": {u: answer_sentences(p["text"], expected, item.get("aliases"))
                                     for u, p in pages.items()},
                # what each search and page cost (evals/timing_report.py sums them up)
                "seconds": round(time.monotonic() - started, 1),
                "timings": ctx.stats.timings,
            }
            (out / f"{item['id']}.json").write_text(json.dumps(fixture, ensure_ascii=False, indent=1), encoding="utf-8")
            found = sum(bool(v) for v in fixture["answer_sentences"].values())
            print(f"{item['id']}: {len(queries)} queries, {len(pages)} of {len(urls)} pages read, answer on {found}, "
                  f"{fixture['seconds']}s")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    cap = sub.add_parser("capture", help="search and read once, save fixtures (network, no model)")
    cap.add_argument("--questions", type=Path, required=True)
    cap.add_argument("--log", type=Path, help="a baseline model-call log, for the planner's queries")
    cap.add_argument("--out", type=Path, required=True)
    rec = sub.add_parser("recall", help="measure passage recall on saved fixtures (offline)")
    rec.add_argument("folder", type=Path)
    rec.add_argument("--json", action="store_true")
    rec.add_argument("--providers", nargs="+", help="keep only these providers' saved results")
    args = parser.parse_args()

    from retriever import load_settings

    settings = load_settings()
    if args.command == "capture":
        from trace_losses import read_jsonl

        logged = planner_queries(args.log) if args.log else {}
        asyncio.run(capture(read_jsonl(args.questions), logged, args.out, settings))
    else:
        counts = asyncio.run(measure(load_fixtures(args.folder), settings, args.providers))
        print(json.dumps(counts, indent=1) if args.json else table(counts))


if __name__ == "__main__":
    main()
