"""Does an extractive reader find the answer passages the rankers miss? Offline, on saved discovery
fixtures; no language model runs (ROADMAP, Phase 6).

    uv run python evals/reader_rank.py evals/fixtures/simpleqa-cloud
    # the old "quick" amount of reading, as the ROADMAP's quick-depth numbers were measured:
    RETRIEVER_PAGES_PER_SUBQUESTION=3 RETRIEVER_PAGE_CANDIDATES=10 RETRIEVER_PASSAGES_PER_SUBQUESTION=6 uv run python evals/reader_rank.py evals/fixtures/simpleqa-cloud

BM25, meaning and the cross-encoder score how like the question a passage is. A SQuAD 2.0 reader
(retriever/reader.py, settings.reader_model) asks where in the passage the answer is; a passage's
score is its best span's score over the reader's "no answer" score. For each question (query set
"both"), every passage of the pages read (`read_pages`, as `measure` reads them) is read with the
question as written, with caption units off and at 30 words, and ranked by that score.

Per question it prints the best rank of a passage stating the answer by: the reader, the hybrid
(fused BM25 and meaning) order, and the cross-encoder over all passages (rank 1 is best; "-": no
passage states it, or not in that list); whether the baseline sends one to the extractor and
whether the reader's top 8 holds one; the passages read and the reader's seconds. Then the accept
rule written in ROADMAP Phase 6 before the numbers: (a) every question whose answer the baseline
sends has it in the reader's top 8 or the baseline's 8; (b) 1715's caption is in the reader's top
8; (c) the reader's seconds a question, flagged above 2 s.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from answer_match import states
from discovery_fixtures import load_fixtures, queries_for, read_pages
from why_lost import ranked_lists, split_all

TOP = 8  # the accept rule's top 8, at standard and at the old quick amount of reading
SLOW_SECONDS = 2.0  # flagged when the reader takes more a question
CAPTION_WORDS = (0, 30)
CAPTION_QUESTION = "simpleqa-1715"


def reader_order(reader, question: str, texts: list[str]) -> tuple[list[int], list[float], float]:
    """Passage indices best first by the reader's score, the scores (-inf: no span found), and the
    seconds the reader took."""
    started = time.monotonic()
    spans = reader.read(question, texts, min_score=float("-inf"))
    seconds = time.monotonic() - started
    scores = [float("-inf")] * len(texts)
    for span in spans:
        scores[span.passage] = span.score
    return sorted(range(len(texts)), key=lambda i: -scores[i]), scores, seconds


def best_rank(order: list, answers: set) -> int | None:
    """The rank (1 is best) of the first item of `order` in `answers`."""
    return next((r for r, item in enumerate(order, 1) if item in answers), None)


async def question_row(fixture: dict, settings, reader, cross_encoder) -> dict:
    from retriever.evidence import passage_key, passage_text, select_passages

    expected, aliases = fixture["expected"], fixture.get("aliases")
    focus, model_query, _hits, docs = await read_pages(fixture, queries_for(fixture, "both"), settings)
    passages = split_all(docs, settings)
    keys = [passage_key(p) for p in passages]
    texts = [passage_text(p, settings.rank_with_title) for p in passages]
    answers = {k for k, p in zip(keys, passages, strict=True) if states(p.text, expected, aliases)}
    sent = await select_passages(focus, docs, settings, rerank_query=model_query) if docs else []
    _words, _meaning, fused = await asyncio.to_thread(ranked_lists, focus, passages, settings)
    order, _scores, seconds = reader_order(reader, fixture["question"], texts) if passages else ([], [], 0.0)
    by_reader = [keys[i] for i in order]
    ce_scores = cross_encoder.score([(model_query, t) for t in texts]) if passages else []
    by_ce = [keys[i] for i in sorted(range(len(keys)), key=lambda i: -ce_scores[i])]
    return {
        "id": fixture["id"], "passages": len(passages), "answer_passages": len(answers),
        "reader": best_rank(by_reader, answers), "hybrid": best_rank(fused, answers),
        "cross_encoder": best_rank(by_ce, answers),
        "baseline_sends": any(states(p.text, expected, aliases) for p in sent),
        "reader_top": bool(answers & set(by_reader[:TOP])),
        "reader_seconds": seconds,
    }


def verdict(rows: list[dict]) -> dict:
    """The accept rule over the rows of one amount of reading and caption setting."""
    sends = [r for r in rows if r["baseline_sends"]]
    caption = next((r for r in rows if r["id"] == CAPTION_QUESTION), None)
    seconds = sum(r["reader_seconds"] for r in rows) / max(1, len(rows))
    return {
        "a": all(r["baseline_sends"] or r["reader_top"] for r in sends),  # true by construction: see ROADMAP
        "reader_top_alone": f"{sum(r['reader_top'] for r in sends)} of {len(sends)}",
        "b": bool(caption and caption["reader"] is not None and caption["reader"] <= TOP),
        "seconds_per_question": seconds, "slow": seconds > SLOW_SECONDS,
    }


def table(rows: list[dict]) -> str:
    header = ("| question | passages | answer passages | reader | hybrid | cross-encoder | baseline sends | "
              f"reader top {TOP} | reader s |")
    lines = [header, "|---|---|---|---|---|---|---|---|---|"]

    def cell(v):
        return "-" if v is None else str(v)

    for r in rows:
        lines.append(f"| {r['id']} | {r['passages']} | {r['answer_passages']} | {cell(r['reader'])} | "
                     f"{cell(r['hybrid'])} | {cell(r['cross_encoder'])} | {'yes' if r['baseline_sends'] else 'no'} | "
                     f"{'yes' if r['reader_top'] else 'no'} | {r['reader_seconds']:.2f} |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    from retriever import load_settings
    from retriever.cross_encoder import load_cross_encoder
    from retriever.reader import load_reader

    base = load_settings()
    reader = load_reader(base.reader_model, base.reader_file)
    cross_encoder = load_cross_encoder(base.rerank_onnx_model, base.rerank_onnx_file, base.rerank_onnx_tokenizer)
    if reader is None or cross_encoder is None:
        raise SystemExit("the reader or the cross-encoder did not load")
    reader.read("warm up", ["warm up"])
    fixtures = load_fixtures(args.folder)
    print(f"reader: {reader.name}; {base.pages_per_subquestion} pages, {base.passages_per_subquestion} passages")
    for n in CAPTION_WORDS:
        settings = base.model_copy(update={"caption_context_words": n})
        rows = [asyncio.run(question_row(f, settings, reader, cross_encoder)) for f in fixtures]
        print(f"\n## caption units {'off' if not n else f'at {n} words'}\n")
        print(table(rows))
        v = verdict(rows)
        print(f"\n(a) {v['a']} (reader's top {TOP} alone: {v['reader_top_alone']}); (b) {v['b']}; "
              f"(c) {v['seconds_per_question']:.2f} s a question{' (over 2 s)' if v['slow'] else ''}", flush=True)


if __name__ == "__main__":
    main()
