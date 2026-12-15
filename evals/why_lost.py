"""Why a question's answer did not reach the extractor (offline, on saved discovery fixtures).

    uv run python evals/why_lost.py evals/fixtures/simpleqa-timed
    # the old "quick" amount of reading, as the ROADMAP's quick-depth numbers were measured:
    RETRIEVER_PAGES_PER_SUBQUESTION=3 RETRIEVER_PAGE_CANDIDATES=10 RETRIEVER_PASSAGES_PER_SUBQUESTION=6 uv run python evals/why_lost.py evals/fixtures/simpleqa-timed

For the query set "both" (the planner's logged queries and the question as written), it repeats
what `discovery_fixtures.py recall` does and, for each question lost on the way, prints where:

- search: no result's title or snippet states the answer;
- pages: none of the pages read states it. Shows whether any other saved page does, how far down
  the merged results it was, and whether the pages name the answer's last word (a sign that the
  answer is there in other words, such as "Robert Dicke" for "Robert H. Dicke");
- passages: a page read states it, but no passage sent to the extractor does. Shows the sentence,
  its page, and where its passage ranked: not among the BM25 and meaning candidates at all, or
  ranked below the passages taken (and how many passages there were).

Pages are picked and read by `discovery_fixtures.read_pages`, the replay `measure` uses (page
candidates, pages already read, the query the cross-encoder scores against), and passages are split
with every setting, caption_context_words included, so a question lost here is lost in the count.

    uv run python evals/why_lost.py evals/fixtures/simpleqa-cloud --trace simpleqa-1715
    uv run python evals/why_lost.py evals/fixtures/simpleqa-cloud --trace simpleqa-1715 --caption-words 30
    uv run python evals/why_lost.py evals/fixtures/simpleqa-cloud --both-sizes

--trace prints, for each passage of the question that states the answer: its BM25 rank, meaning
rank and fused rank (1 is best; "-" when outside the top bm25_candidates), the cross-encoder's rank
among the fused candidates and among all passages when it scores them all, and the token counts of
the (query, passage) pair the cross-encoder reads, with whether the answer is still in what is left
after the cut to its token limit. --both-sizes prints, per question, how many passages are in both
the BM25 and the meaning top bm25_candidates: with RRF_K = 60 those all outrank every passage in
one list only, so when there are rerank_candidates of them or more, the cross-encoder sees only them.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from answer_match import states
from discovery_fixtures import load_fixtures, queries_for, read_pages


def _short(text: str, n: int = 160) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


async def diagnose(fixture: dict, settings) -> dict | None:
    """Where the answer was lost for one question (None when it reached the extractor)."""
    from retriever.evidence import diversify, hybrid_rank, rerank, select_passages
    from retriever.models import SearchHit
    from retriever.search import merge_results

    expected, aliases = fixture["expected"], fixture.get("aliases")
    queries = queries_for(fixture, "both")
    lists = [[SearchHit(**h) for h in fixture["searches"].get(q, [])] for q in queries]
    focus, model_query, hits, docs = await read_pages(fixture, queries, settings)
    in_search = any(states(f"{h.title}: {h.snippet}", expected, aliases) for h in hits)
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

    sent = await select_passages(focus, docs, settings, rerank_query=model_query)
    if any(states(p.text, expected, aliases) for p in sent):
        return None
    passages = split_all(docs, settings)
    candidates = await rerank(model_query, await asyncio.to_thread(hybrid_rank, focus, passages, settings), settings)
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


def split_all(docs: list, settings) -> list:
    """Every passage of the pages read, split as select_passages splits them."""
    from retriever.evidence import split_passages

    return [p for d in docs for p in split_passages(d, settings.passage_words, settings.table_headers,
                                                   settings.table_passage_words, settings.whole_page_words,
                                                   settings.caption_context_words)]


def ranked_lists(focus: str, passages: list, settings) -> tuple[list, list, list]:
    """(BM25 keys, meaning keys, fused keys), best first, as hybrid_rank builds them: each ranker's
    top bm25_candidates, fused by reciprocal rank. No meaning list when the embedder is off."""
    from retriever import evidence
    from retriever.semantic import fuse

    k = settings.bm25_candidates
    words = [evidence.passage_key(p) for p in evidence.bm25_rank(focus, passages, k, settings.rank_with_title)]
    embedder = evidence.load_embedder(settings.embedding_model)
    if embedder is None or len(passages) <= 1:
        return words, [], words
    meaning = [evidence.passage_key(p) for p in evidence.meaning_rank(focus, passages, k, embedder, settings.rank_with_title)]
    return words, meaning, fuse(words, meaning)


def in_both(words: list, meaning: list) -> int:
    """How many passages are in both rankers' lists: the block that outranks the rest after fusion."""
    return len(set(words) & set(meaning))


def pair_tokens(tokenizer, query: str, text: str, limit: int, expected: list[str], aliases=None) -> dict:
    """Token counts of a (query, passage) pair for a cross-encoder, before the cut to `limit` tokens,
    and what is left of the passage after it (longest_first, as retriever/cross_encoder.py cuts)."""
    from tokenizers import Tokenizer

    whole = Tokenizer.from_str(tokenizer.to_str())
    whole.no_truncation()
    cut = Tokenizer.from_str(tokenizer.to_str())
    cut.enable_truncation(limit, strategy="longest_first")
    full, kept = whole.encode(query, text), cut.encode(query, text)
    kept_chars = max((end for (_, end), seq in zip(kept.offsets, kept.sequence_ids) if seq == 1), default=0)
    return {"query": sum(1 for s in full.sequence_ids if s == 0), "passage": sum(1 for s in full.sequence_ids if s == 1),
            "pair": len(full.ids), "limit": limit, "passage_chars": len(text), "kept_chars": kept_chars,
            "answer_kept": states(text[:kept_chars], expected, aliases)}


async def trace(fixture: dict, settings, model, which: str = "both") -> dict:
    """Where each passage stating the answer ranks at each step (1 is best; None: not in that list).
    `model` scores (query, text) pairs and has the tokenizer it reads them with; it scores all the
    passages, so its rank is known even for a passage the rerank cut leaves out."""
    from retriever.cross_encoder import MAX_TOKENS
    from retriever.evidence import passage_key, passage_text

    expected, aliases = fixture["expected"], fixture.get("aliases")
    focus, model_query, _hits, docs = await read_pages(fixture, queries_for(fixture, which), settings)
    passages = split_all(docs, settings)
    words, meaning, fused = await asyncio.to_thread(ranked_lists, focus, passages, settings)
    scores = await asyncio.to_thread(model.score, [(model_query, passage_text(p, settings.rank_with_title)) for p in passages])
    by_score = sorted(range(len(passages)), key=lambda i: -scores[i])
    order_all = [passage_key(passages[i]) for i in by_score]
    order_candidates = [key for key in order_all if key in set(fused)]

    def rank(key, keys):
        return keys.index(key) + 1 if key in keys else None

    answers = []
    for p in passages:
        if not states(p.text, expected, aliases):
            continue
        key = passage_key(p)
        answers.append({
            "page": p.url, "caption": p.caption_start is not None, "words": len(p.text.split()),
            "bm25": rank(key, words), "meaning": rank(key, meaning), "fused": rank(key, fused),
            "cross_encoder_in_candidates": rank(key, order_candidates), "cross_encoder_in_all": rank(key, order_all),
            "tokens": pair_tokens(model.tokenizer, model_query, passage_text(p, settings.rank_with_title), MAX_TOKENS, expected, aliases),
            "text": _short(p.text, 200),
        })
    return {"id": fixture["id"], "passages": len(passages), "bm25_list": len(words), "meaning_list": len(meaning),
            "candidates": len(fused), "in_both": in_both(words, meaning), "rerank_candidates": settings.rerank_candidates,
            "answers": answers}


async def both_sizes(fixtures: list[dict], settings, which: str = "both") -> list[dict]:
    """Per question: passages, candidates, and how many are in both rankers' lists."""
    rows = []
    for f in fixtures:
        queries = queries_for(f, which)
        if not queries:
            continue
        focus, _model_query, _hits, docs = await read_pages(f, queries, settings)
        passages = split_all(docs, settings)
        words, meaning, fused = await asyncio.to_thread(ranked_lists, focus, passages, settings)
        rows.append({"id": f["id"], "passages": len(passages), "candidates": len(fused),
                     "in_both": in_both(words, meaning)})
    return rows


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


def trace_report(t: dict) -> str:
    lines = [(f"{t['id']}: {t['passages']} passages; BM25 list {t['bm25_list']}, meaning list {t['meaning_list']}, "
              f"{t['candidates']} fused candidates, {t['in_both']} in both; the cross-encoder scores the best "
              f"{t['rerank_candidates'] or 'all'}")]
    for a in t["answers"]:
        tok = a["tokens"]
        lines.append(f"  {'caption unit' if a['caption'] else 'passage'} ({a['words']} words) on {a['page']}")
        lines.append(f"    ranks: BM25 {a['bm25'] or '-'}, meaning {a['meaning'] or '-'}, fused {a['fused'] or '-'}, "
                     f"cross-encoder {a['cross_encoder_in_candidates'] or '-'} of the candidates, "
                     f"{a['cross_encoder_in_all']} of all {t['passages']}")
        lines.append(f"    tokens: query {tok['query']}, passage {tok['passage']}, pair {tok['pair']} (limit {tok['limit']}); "
                     f"kept {tok['kept_chars']} of {tok['passage_chars']} characters; answer kept: {tok['answer_kept']}")
        lines.append(f"    text: {a['text']}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--trace", metavar="ID", help="where one question's answer passages rank at each step")
    parser.add_argument("--both-sizes", action="store_true", help="per question, how many passages both rankers list")
    parser.add_argument("--caption-words", type=int, help="caption_context_words for this run (default: the setting)")
    args = parser.parse_args()
    from retriever import load_settings

    settings = load_settings()
    if args.caption_words is not None:
        settings = settings.model_copy(update={"caption_context_words": args.caption_words})
    fixtures = load_fixtures(args.folder)

    if args.trace:
        from retriever.cross_encoder import load_cross_encoder

        model = load_cross_encoder(settings.rerank_onnx_model, settings.rerank_onnx_file, settings.rerank_onnx_tokenizer)
        if model is None:
            raise SystemExit("the cross-encoder did not load")
        fixture = next((f for f in fixtures if f["id"] == args.trace), None)
        if fixture is None:
            raise SystemExit(f"no fixture {args.trace!r} in {args.folder}")
        print(trace_report(asyncio.run(trace(fixture, settings, model))))
        return
    if args.both_sizes:
        rows = asyncio.run(both_sizes(fixtures, settings))
        print("| question | passages | candidates | in both |\n|---|---|---|---|")
        for r in rows:
            print(f"| {r['id']} | {r['passages']} | {r['candidates']} | {r['in_both']} |")
        many = sum(r["in_both"] >= settings.rerank_candidates for r in rows)
        print(f"\n{many} of {len(rows)} questions have {settings.rerank_candidates} or more passages in both lists")
        return

    async def run() -> list[dict]:
        rows = [await diagnose(f, settings) for f in fixtures]
        return [r for r in rows if r]

    print(report(asyncio.run(run()), settings))


if __name__ == "__main__":
    main()
