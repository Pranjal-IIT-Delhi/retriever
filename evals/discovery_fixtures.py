"""Discovery fixtures: search results and page texts saved once, then passage recall measured
offline in seconds (docs/history.md, working notes, Phase 6, step 2).

Save the fixtures (network only, no model; run once per question set):

    uv run python evals/discovery_fixtures.py capture --questions evals/simpleqa_sample.jsonl \\
        --log evals/baseline/2026-12-13/simpleqa.llm.jsonl.gz --out evals/fixtures/simpleqa
    uv run python evals/discovery_fixtures.py capture --questions evals/questions.jsonl \\
        --log evals/baseline/2026-12-13/web30.llm.jsonl.gz --out evals/fixtures/web30
    uv run python evals/discovery_fixtures.py capture --questions evals/frames_sample.jsonl --out evals/fixtures/frames

--wikimedia-gap 6 sends the Wikipedia and Wikidata API calls one at a time, 6 s apart, and waits out
a 429 (as evals/dump_round_inputs.py does): without it a burst of searches gets HTTP 429 and the
search is saved without Wikipedia's results.

For each question it searches the question as written and the planner's queries from the
baseline log (when given), with your configured search providers, reads every page found, and
writes one JSON file: the queries and their results, the page texts, and the sentences that state
the expected answer (evals/answer_match.py: exact text, or the same date or number).

Measure (offline, no network):

    uv run python evals/discovery_fixtures.py recall evals/fixtures/simpleqa
    uv run python evals/discovery_fixtures.py recall evals/fixtures/simpleqa --providers exa tavily wikipedia

Add the searches a query set needs to saved fixtures, without touching what they hold (network, no model):

    uv run python evals/discovery_fixtures.py capture --add-queries question+keywords --out evals/fixtures/simpleqa

For each way of choosing queries (the planner's logged queries; the question as written; both;
the question and the keyword query code makes from it, retriever.search.code_queries),
it repeats what the pipeline does with the saved results (merge, try page_candidates of them best
first, keep the first pages_per_subquestion good and distinct ones: a bot wall, a duplicate or an
unreadable page gives its slot to the next, as retriever/pages.py does; pick passages) and counts
the questions whose answer is still present after each step: the search results (titles and
snippets), the pages read, the passages sent to the extractor. Every change to search, page
reading or passage choice is judged on these numbers.

Audit what reading the pages lost (offline, no network):

    uv run python evals/discovery_fixtures.py audit evals/fixtures/simpleqa

It counts the pages tried by what became of them (read, blocked, short, failed; and through which
other route), the slots a question would have spent on one page under several addresses, and the
pages whose raw HTML holds the expected answer while the extracted text does not (the cleaning
lost it). Fixtures captured since 2026-12-15 keep each page's verdict, HTTP status, final address
and kept headers in the fixture, and the raw HTML in `<id>.raw.json.gz` beside it.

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
import logging
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

logger = logging.getLogger("evals.discovery_fixtures")

from answer_match import states

# logged: the planner's queries; question: the question as written; both; question+keywords: the
# question and the queries code makes from it (retriever.search.code_queries), discovery without a planner
QUERY_SETS = ("logged", "question", "both", "question+keywords")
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
    if which == "question+keywords":
        from retriever.search import code_queries

        return list(dict.fromkeys([fixture["question"], *code_queries(fixture["question"])]))
    return [*logged, fixture["question"]]


def unsearched(fixture: dict, queries: list[str]) -> list[str]:
    """The queries the fixture holds no search for (not searched at capture, not a search that found nothing)."""
    return [q for q in queries if q not in fixture["searches"]]


async def read_pages(fixture: dict, queries: list[str], settings, providers: list[str] | None = None) -> tuple:
    """What discovery reads for one question and query set, as a run would: (focus, the query the
    cross-encoder scores against, the pages picked, the pages read). The one replay `measure` and
    evals/why_lost.py share, so a diagnosis sees what the count saw."""
    from retriever.models import Document, SearchHit
    from retriever.pages import first_good
    from retriever.search import pick_pages

    lists = [[SearchHit(**h) for h in fixture["searches"].get(q, [])
              if providers is None or h.get("provider") in providers] for q in queries]
    focus = " ".join([fixture["question"], *queries])
    model_query = fixture["question"] if settings.rerank_query == "question" else focus
    hits = await pick_pages(model_query, lists, settings, max(settings.page_candidates, settings.pages_per_subquestion))
    pages = {u: Document(**p) for u, p in fixture["pages"].items()}
    docs = first_good(hits, pages, fixture.get("verdicts") or {}, settings.pages_per_subquestion)
    return focus, model_query, hits, docs


async def measure(
    fixtures: list[dict], settings, providers: list[str] | None = None, lost: dict[str, list[str]] | None = None,
    words: dict[str, int] | None = None,
) -> dict[str, dict[str, int]]:
    """Per query set: the number of questions whose answer is present after each step (only the
    results of `providers`, when given). `lost`, when given, collects per query set the ids of the
    questions whose answer was on a page read but in no passage sent; `words`, the words of the
    passages sent, summed per query set. "unsearched" counts the questions with a query the fixture
    holds no search for: their numbers are a floor (`capture --add-queries` fills them in)."""
    from retriever.evidence import select_passages, shown_text

    counts = {which: dict.fromkeys(STEPS, 0) | {"questions": 0, "unsearched": 0} for which in QUERY_SETS}
    for f in fixtures:
        expected, aliases = f["expected"], f.get("aliases")
        for which in QUERY_SETS:
            queries = queries_for(f, which)
            if not queries:
                continue
            counts[which]["questions"] += 1
            counts[which]["unsearched"] += bool(unsearched(f, queries))
            focus, model_query, hits, docs = await read_pages(f, queries, settings, providers)
            if any(states(f"{h.title}: {h.snippet}", expected, aliases) for h in hits):
                counts[which]["search"] += 1
            on_pages = any(states(d.text, expected, aliases) for d in docs)
            counts[which]["pages"] += on_pages
            passages = await select_passages(focus, docs, settings, rerank_query=model_query) if docs else []
            if words is not None:
                words[which] = words.get(which, 0) + sum(len(shown_text(p).replace("|", " ").split()) for p in passages)
            if any(states(p.text, expected, aliases) for p in passages):
                counts[which]["passages"] += 1
            elif lost is not None:
                lost.setdefault(which, []).append(f"{f['id']}{'' if on_pages else ' (pages)'}")
    return counts


def load_fixtures(folder: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))
            if not p.name.endswith(".raw.json")]


def visible_text(html: str) -> str:
    """All the text a browser would show, scripts and styles left out: what cleaning starts from."""
    import lxml.html

    try:
        tree = lxml.html.fromstring(html)
    except Exception:  # empty or broken markup
        return ""
    for bad in tree.xpath("//script|//style|//noscript|//template"):
        bad.drop_tree()
    return " ".join(tree.text_content().split())


def audit(folder: Path) -> dict:
    """What reading the saved pages lost: verdicts, duplicate slots, and answers lost in cleaning."""
    import gzip
    from collections import Counter

    from retriever.models import Document
    from retriever.pages import fingerprint, needs_javascript, url_key, wall_reason

    verdicts, routes = Counter(), Counter()
    walls_kept, dup_questions, dup_slots = [], [], 0
    lost_in_cleaning, raw_pages = [], 0
    for f in load_fixtures(folder):
        urls = list(dict.fromkeys(h["url"] for hits in f["searches"].values() for h in hits))
        saved = f.get("verdicts") or {}
        for u in urls:
            v = saved.get(u)
            if v:
                verdicts[v["state"]] += 1
                if v.get("via"):
                    routes[v["via"]] += 1
            elif u in f["pages"]:
                verdicts["read (no verdict saved)"] += 1
            else:
                verdicts["not read (no verdict saved)"] += 1
        # walls that older captures kept as pages
        for u, p in f["pages"].items():
            why = wall_reason(200, None, p["text"], p.get("title", "")) or (
                "needs JavaScript" if needs_javascript(p["text"], p.get("title", "")) else "")
            if why:
                walls_kept.append(f"{f['id']}: {u} ({len(p['text'])} chars, {why})")
        # one page under several addresses among the pages read
        seen, dups = set(), 0
        for u in urls:
            p = f["pages"].get(u)
            if p is None:
                continue
            doc = Document(**p)
            keys = {url_key(u), fingerprint(doc.text)} | ({url_key(doc.canonical)} if doc.canonical else set())
            if keys & seen:
                dups += 1
            seen |= keys
        if dups:
            dup_questions.append(f["id"])
            dup_slots += dups
        raw_path = folder / f"{f['id']}.raw.json.gz"
        if raw_path.exists():
            with gzip.open(raw_path, "rt", encoding="utf-8") as fh:
                raw = json.load(fh)
            for u, html in raw.items():
                raw_pages += 1
                if not states(visible_text(html), f["expected"], f.get("aliases")):
                    continue
                text = (f["pages"].get(u) or {}).get("text", "")
                if not states(text, f["expected"], f.get("aliases")):
                    lost_in_cleaning.append(f"{f['id']}: {u}" + ("" if text else " (no text kept)"))
    return {"verdicts": dict(verdicts), "other_routes": dict(routes), "walls_kept_as_pages": walls_kept,
            "questions_with_duplicate_pages": dup_questions, "duplicate_slots": dup_slots,
            "raw_pages": raw_pages, "answer_lost_in_cleaning": lost_in_cleaning}


def table(counts: dict[str, dict[str, int]]) -> str:
    header = ("| Queries | Questions | Answer in search results | In pages read | In passages to the extractor | "
              "Questions with a query not in the fixture |")
    lines = [header, "|---|---|---|---|---|---|"]
    for which, c in counts.items():
        if c["questions"]:
            lines.append(f"| {which} | {c['questions']} | {c['search']} | {c['pages']} | {c['passages']} | "
                         f"{c.get('unsearched', 0)} |")
    return "\n".join(lines)


async def capture(questions: list[dict], logged: dict[str, list[str]], out: Path, settings) -> None:
    import gzip
    from dataclasses import asdict

    import httpx

    from retriever.context import RunContext
    from retriever.fetch import fetch_document
    from retriever.search import web_search

    out.mkdir(parents=True, exist_ok=True)
    # save every provider's results, ddgs included, so that any subset can be measured later
    settings = settings.model_copy(update={"ddgs_primary": "always"})
    async with httpx.AsyncClient(headers={"User-Agent": settings.user_agent}, follow_redirects=True) as http:
        todo = [item for item in questions if item.get("expected_any")]
        print(f"Capturing {len(todo)} questions to {out}: every search result is read, so a question takes a "
              f"minute or more.", flush=True)
        for n, item in enumerate(todo, 1):
            expected = item["expected_any"]
            print(f"[{n}/{len(todo)}] {item['id']} started: {item['question']}", flush=True)
            ctx = RunContext(settings=settings, question=item["question"])
            ctx.http = http
            ctx.extras["raw_pages"] = {}  # what each server sent (fetch.py), for the cleaning audit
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
                # what became of every address tried: read, blocked, short or failed, why, and how
                "verdicts": {u: asdict(v) for u, v in ctx.page_verdicts.items()},
                "raw_headers": {u: {k: r[k] for k in ("status", "final_url", "headers")}
                                for u, r in ctx.extras["raw_pages"].items()},
                # what each search and page cost (evals/timing_report.py sums them up)
                "seconds": round(time.monotonic() - started, 1),
                "timings": ctx.stats.timings,
            }
            (out / f"{item['id']}.json").write_text(json.dumps(fixture, ensure_ascii=False, indent=1), encoding="utf-8")
            raw = {u: r["html"] for u, r in ctx.extras["raw_pages"].items() if r.get("html")}
            with gzip.open(out / f"{item['id']}.raw.json.gz", "wt", encoding="utf-8") as fh:
                json.dump(raw, fh, ensure_ascii=False)
            found = sum(bool(v) for v in fixture["answer_sentences"].values())
            print(f"[{n}/{len(todo)}] {item['id']}: {len(queries)} queries, {len(pages)} of {len(urls)} pages read, "
                  f"answer on {found}, {fixture['seconds']}s", flush=True)


async def search_every_provider(ctx, query: str, tries: int = 4, wait: float = 30.0) -> tuple[list, list[str]]:
    """One search as `search.web_search` makes it (every primary provider, fused by
    `merge_results`), for a fixture: a provider that fails is asked again, after `wait`, then twice
    as long, up to `tries` times (Wikipedia answers HTTP 429 to a burst of searches). Returns the
    fused hits and the providers that failed every try: a search with one is incomplete."""
    from retriever.search import PROVIDERS, keep_provider_text, merge_results, primary_providers

    limit = ctx.settings.search_results_per_query
    lists, down = [], []
    for name in primary_providers(ctx):
        found: list = []
        for attempt in range(tries):
            try:
                found = await PROVIDERS[name](ctx, query, limit)
                break
            except Exception as exc:
                logger.warning("capture: %s failed for %r (try %d of %d): %s", name, query, attempt + 1, tries, exc)
                if attempt + 1 == tries:
                    down.append(name)
                else:
                    await asyncio.sleep(wait * 2**attempt)
        lists.append(found)
    keep_provider_text(ctx, lists)
    return merge_results(lists, ctx.settings, limit), down


async def capture_missing(folder: Path, which: str, settings, tries: int = 4, wait: float = 30.0) -> list[str]:
    """Search the queries of `which` that the saved fixtures hold no search for, read only the pages
    never tried before (not saved, and no verdict: a page that failed or was refused at capture is not
    tried again, so the other query sets replay as before), and add both to the fixtures (network, no
    model). Nothing saved is overwritten. A search on which a provider failed every try is not saved
    (it would replay as that provider finding nothing): it is listed under "failed_searches" and
    searched again by the next run. Returns one line per question changed."""
    import gzip
    from dataclasses import asdict

    import httpx

    from retriever.context import RunContext
    from retriever.fetch import fetch_document
    settings = settings.model_copy(update={"ddgs_primary": "always"})  # as capture: every provider's results
    report = []
    async with httpx.AsyncClient(headers={"User-Agent": settings.user_agent}, follow_redirects=True) as http:
        for path in sorted(folder.glob("*.json")):
            f = json.loads(path.read_text(encoding="utf-8"))
            todo = unsearched(f, queries_for(f, which))
            if not todo:
                continue
            ctx = RunContext(settings=settings, question=f["question"])
            ctx.http = http
            ctx.extras["raw_pages"] = {}
            failed = f.setdefault("failed_searches", {})
            for q in list(todo):
                hits, down = await search_every_provider(ctx, q, tries, wait)
                if down:  # an incomplete search is not saved: it stays missing, to try again later
                    failed[q] = down
                    todo.remove(q)
                    continue
                failed.pop(q, None)
                f["searches"][q] = [h.model_dump() for h in hits]
            if not failed:
                f.pop("failed_searches")
            tried = set(f["pages"]) | set(f.get("verdicts") or {})
            new = list(dict.fromkeys(h["url"] for q in todo for h in f["searches"][q] if h["url"] not in tried))
            docs = await asyncio.gather(*(fetch_document(ctx, u) for u in new))
            for d in docs:
                if d is not None and d.url not in f["pages"]:
                    f["pages"][d.url] = d.model_dump()
                    f.setdefault("answer_sentences", {})[d.url] = answer_sentences(d.text, f["expected"], f.get("aliases"))
            verdicts, headers = f.setdefault("verdicts", {}), f.setdefault("raw_headers", {})
            for u, v in ctx.page_verdicts.items():
                verdicts.setdefault(u, asdict(v))
            for u, r in ctx.extras["raw_pages"].items():
                headers.setdefault(u, {k: r[k] for k in ("status", "final_url", "headers")})
            f.setdefault("added_queries", []).extend(todo)  # what was searched later than the rest
            path.write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding="utf-8")
            raw_path = folder / f"{f['id']}.raw.json.gz"
            raw = {}
            if raw_path.exists():
                with gzip.open(raw_path, "rt", encoding="utf-8") as fh:
                    raw = json.load(fh)
            for u, r in ctx.extras["raw_pages"].items():
                if r.get("html"):
                    raw.setdefault(u, r["html"])
            with gzip.open(raw_path, "wt", encoding="utf-8") as fh:
                json.dump(raw, fh, ensure_ascii=False)
            note = f"; not saved, a provider failed: {failed}" if failed else ""
            report.append(f"{f['id']}: searched {len(todo)}, read {sum(d is not None for d in docs)} of {len(new)} new pages{note}")
    return report


def pace_wikimedia(gap: float) -> None:
    """Wikipedia answers HTTP 429 to a burst of searches, and capture saves a search a provider failed
    as that provider finding nothing: pace the Wikimedia API calls as the round-input dump does."""
    from dump_round_inputs import WikimediaPacer, install_wikimedia_pacing

    install_wikimedia_pacing(WikimediaPacer(gap))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    cap = sub.add_parser("capture", help="search and read once, save fixtures (network, no model)")
    cap.add_argument("--questions", type=Path, help="questions to capture afresh")
    cap.add_argument("--log", type=Path, help="a baseline model-call log, for the planner's queries")
    cap.add_argument("--out", type=Path, required=True)
    cap.add_argument("--wikimedia-gap", type=float, default=0,
                     help="send Wikipedia and Wikidata API calls one at a time, this many seconds apart, and wait "
                     "out a 429 (evals/dump_round_inputs.py's pacer); 0: as retriever sends them")
    cap.add_argument("--add-queries", choices=QUERY_SETS,
                     help="instead: search only this set's queries the fixtures in --out lack, and read only new pages")
    rec = sub.add_parser("recall", help="measure passage recall on saved fixtures (offline)")
    rec.add_argument("folder", type=Path)
    rec.add_argument("--json", action="store_true")
    rec.add_argument("--providers", nargs="+", help="keep only these providers' saved results")
    aud = sub.add_parser("audit", help="walls, duplicates and answers lost in cleaning, on saved fixtures (offline)")
    aud.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.command == "audit":
        print(json.dumps(audit(args.folder), indent=1, ensure_ascii=False))
        return

    from retriever import load_settings

    settings = load_settings()
    if args.command == "capture":
        if args.wikimedia_gap:
            pace_wikimedia(args.wikimedia_gap)
        if args.add_queries:
            print("\n".join(asyncio.run(capture_missing(args.out, args.add_queries, settings))) or "nothing missing")
            return
        if not args.questions:
            parser.error("capture needs --questions (or --add-queries)")
        from trace_losses import read_jsonl

        logged = planner_queries(args.log) if args.log else {}
        asyncio.run(capture(read_jsonl(args.questions), logged, args.out, settings))
    else:
        counts = asyncio.run(measure(load_fixtures(args.folder), settings, args.providers))
        print(json.dumps(counts, indent=1) if args.json else table(counts))


if __name__ == "__main__":
    main()
