"""Why a question's answer did not reach the extractor (offline, on saved discovery fixtures).

    uv run python evals/why_lost.py evals/fixtures/simpleqa-timed
    RETRIEVER_DEPTH=quick uv run python evals/why_lost.py evals/fixtures/simpleqa-timed

For the query set "both" (the planner's logged queries and the question as written), it repeats
what `discovery_fixtures.py recall` does and, for each question lost on the way, prints where:

- search: no result's title or snippet states the answer;
- pages: none of the pages read states it. Shows whether any other saved page does, how far down
  the merged results it was, and whether the pages name the answer's last word (a sign that the
  answer is there in other words, such as "Robert Dicke" for "Robert H. Dicke");
- passages: a page read states it, but no passage sent to the extractor does. Shows the sentence,
  its page, and where its passage ranked: not among the BM25 and meaning candidates at all, or
  ranked below the passages taken (and how many passages there were).
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from answer_match import states
from discovery_fixtures import load_fixtures, queries_for


def _short(text: str, n: int = 160) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


async def diagnose(fixture: dict, settings) -> dict | None:
    """Where the answer was lost for one question (None when it reached the extractor)."""
    from retriever.evidence import diversify, hybrid_rank, rerank, select_passages, split_passages
    from retriever.models import Document, SearchHit
    from retriever.search import merge_results, pick_pages

    expected, aliases = fixture["expected"], fixture.get("aliases")
    queries = queries_for(fixture, "both")
    lists = [[SearchHit(**h) for h in fixture["searches"].get(q, [])] for q in queries]
    focus = " ".join([fixture["question"], *queries])
    hits = await pick_pages(focus, lists, settings)
    in_search = any(states(f"{h.title}: {h.snippet}", expected, aliases) for h in hits)
    docs = [Document(**fixture["pages"][h.url]) for h in hits if h.url in fixture["pages"]]
    out = {"id": fixture["id"], "question": fixture["question"], "expected": expected, "in_search": in_search,
           "pages_read": [d.url for d in docs]}

    if not any(states(d.text, expected, aliases) for d in docs):
        everything = merge_results(lists, settings, limit=1000)
        holders = [(i, h.url) for i, h in enumerate(everything, 1)
                   if h.url in fixture["pages"] and states(fixture["pages"][h.url]["text"], expected, aliases)]
        last_word = expected[0].split()[-1] if expected and expected[0].split() else ""
        named = [d.url for d in docs if last_word and last_word.lower() in d.text.lower()]
        out |= {"lost_at": "pages", "answer_on_saved_pages_at_rank": holders[:5],
                "pages_read_naming_last_word": {"word": last_word, "pages": named}}
        return out

    sent = await select_passages(focus, docs, settings)
    if any(states(p.text, expected, aliases) for p in sent):
        return None
    passages = [p for d in docs for p in split_passages(d, settings.passage_words, settings.table_headers,
                                                   settings.table_passage_words, settings.whole_page_words)]
    candidates = await rerank(focus, await asyncio.to_thread(hybrid_rank, focus, passages, settings), settings)
    rank = next((i for i, p in enumerate(candidates, 1) if states(p.text, expected, aliases)), None)
    # the passage that ranked (or, when none did, the first one stating the answer)
    holding = candidates[rank - 1] if rank else next((p for p in passages if states(p.text, expected, aliases)), None)
    sentences = fixture.get("answer_sentences", {}).get(holding.url if holding else "", [])
    out |= {
        "lost_at": "passages",
        "passages_total": len(passages),
        "candidates": len(candidates),
        "taken": len(diversify(candidates, settings.passages_per_subquestion, settings.max_passages_per_source)),
        "answer_passage_rank": rank,  # None: not among the candidates at all
        "answer_page": holding.url if holding else None,
        "answer_sentence": _short(next((x for x in sentences if holding and x[:60] in holding.text), sentences[0]))
        if sentences else None,
        "answer_passage": _short(holding.text, 300) if holding else None,
        "answer_passage_context": holding.context if holding else "",
    }
    return out


def report(rows: list[dict], settings) -> str:
    header = (f"Depth settings: {settings.pages_per_subquestion} pages, {settings.passages_per_subquestion} passages, "
              f"rerank {settings.rerank}, page rerank {settings.page_rerank}, table headers {settings.table_headers}")
    lines = [header, ""]
    if not rows:
        return "\n".join([*lines, "Every answer reached the extractor."])
    for r in rows:
        lines.append(f"{r['id']}: lost at {r['lost_at']} (answer in search results: {r['in_search']})")
        lines.append(f"  question: {_short(r['question'])}")
        lines.append(f"  expected: {r['expected']}")
        if r["lost_at"] == "pages":
            lines.append(f"  saved pages stating it, by rank in the merged results: {r['answer_on_saved_pages_at_rank']}")
            w = r["pages_read_naming_last_word"]
            lines.append(f"  pages read that name {w['word']!r}: {w['pages']}")
        else:
            where = ("not among the candidates" if r["answer_passage_rank"] is None
                     else f"ranked {r['answer_passage_rank']} of {r['candidates']} candidates")
            lines.append(f"  answer passage {where}; {r['taken']} taken from {r['passages_total']} passages")
            lines.append(f"  page: {r['answer_page']}")
            lines.append(f"  sentence: {r['answer_sentence']}")
            lines.append(f"  passage: {r['answer_passage']}")
            if r.get("answer_passage_context"):
                lines.append(f"  its table or list context: {_short(r['answer_passage_context'])}")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    from retriever import load_settings

    settings = load_settings()

    async def run() -> list[dict]:
        rows = [await diagnose(f, settings) for f in load_fixtures(args.folder)]
        return [r for r in rows if r]

    print(report(asyncio.run(run()), settings))


if __name__ == "__main__":
    main()
