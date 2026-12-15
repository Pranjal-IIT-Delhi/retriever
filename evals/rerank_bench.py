"""Compare small ONNX cross-encoders for choosing pages and passages, offline on saved discovery
fixtures (ROADMAP, Phase 6, step 3). No language model runs; the models download once.

    uv run python evals/rerank_bench.py evals/fixtures/simpleqa-timed evals/fixtures/web30
    uv run python evals/rerank_bench.py evals/fixtures/simpleqa-timed --models jina-turbo-int8 minilm-l6-int8

For each fixture folder it measures, at discovery's settings (one amount of reading, not tied to
the model budget) and as `discovery_fixtures.py recall` does, how many questions keep their
answer up to the pages read and up to the passages sent to the extractor:

- today: search order, BM25 and meaning order, no table headers;
- headers: the same with table and list headers on split passages;
- then for each model: pages and passages reranked by it (with headers), with every passage
  candidate scored, then only the best 30 and the best 20 of them (rerank_candidates);
- then, for the first model at best 20, one change at a time against today's defaults (tables
  as whole passages, pages of 400 words or fewer whole): tables and pages split as before,
  tables whole only, pages up to 800 words whole, tables whole up to 150 and up to 400 words
  (table_passage_words; a bigger table comes in windows of rows), caption units off and with 30
  words before them (caption_context_words), and the sub-question alone given to the cross-encoder
  (rerank_query); last, caption units with 30 words before and every candidate scored
  (rerank_candidates 0), which tells whether only the cut hides a caption; and the page title in
  front of each passage for the rankers (rank_with_title), alone and with caption units at 30
  words. "today" and "headers" split tables and pages as before.

Each row shows the words of the passages sent to the extractor per choice (what a run pays in
prompt tokens for them, about 1.3 tokens a word), the seconds per choice (one sub-question choosing its pages and passages, model
included: the time a real run adds to each sub-question on this computer), the questions still
lost at the passages for the query set "both", and the model file's size. A model is warmed up (downloaded and loaded) before it is
timed. --models takes names from MODELS below, or name=owner/repo:file for any other export.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from discovery_fixtures import load_fixtures, measure

# name: (repository, ONNX file). Sizes, licences and published scores: ROADMAP.md, Phase 6, step 3.
MODELS = {
    "minilm-l6": ("cross-encoder/ms-marco-MiniLM-L6-v2", "onnx/model.onnx"),  # 91 MB
    "minilm-l6-int8": ("cross-encoder/ms-marco-MiniLM-L6-v2", "onnx/model_quint8_avx2.onnx"),  # 23 MB
    "minilm-l12-int8": ("cross-encoder/ms-marco-MiniLM-L12-v2", "onnx/model_quint8_avx2.onnx"),  # 34 MB
    "tinybert-l2": ("cross-encoder/ms-marco-TinyBERT-L2-v2", "onnx/model.onnx"),  # 18 MB
    "jina-tiny-int8": ("jinaai/jina-reranker-v1-tiny-en", "onnx/model_int8.onnx"),  # 33 MB
    "jina-turbo-int8": ("jinaai/jina-reranker-v1-turbo-en", "onnx/model_int8.onnx"),  # 38 MB
    "mxbai-xsmall-int8": ("mixedbread-ai/mxbai-rerank-xsmall-v1", "onnx/model_quantized.onnx"),  # 87 MB
    "gte-modernbert-int8": ("Alibaba-NLP/gte-reranker-modernbert-base", "onnx/model_int8.onnx"),  # 151 MB
}
# the default (jina-turbo-int8); add others with --models
DEFAULT_MODELS = ["jina-turbo-int8"]
CANDIDATES = (0, 30, 20)  # rerank_candidates per row; 0: all
# caption_context_words per row: off (the default, chosen by the sweep in ROADMAP Phase 6) and the
# smallest value swept, so the choice can be checked on other fixtures
CAPTION_WORDS = (0, 30)


def parse_model(spec: str) -> tuple[str, str, str]:
    """(name, repository, file) from a name in MODELS or name=owner/repo:file."""
    if spec in MODELS:
        return (spec, *MODELS[spec])
    name, _, rest = spec.partition("=")
    repo, _, filename = rest.rpartition(":")
    if not (name and repo and filename):
        raise SystemExit(f"unknown model {spec!r}: use one of {', '.join(MODELS)} or name=owner/repo:file")
    return name, repo, filename


SPLIT_AS_BEFORE = {"table_passage_words": 0, "whole_page_words": 0}
WORDS_SETS = ("logged", "question", "both")  # what "words sent" averages over


def configs(models: list[tuple[str, str, str]]) -> list[tuple[str, dict]]:
    """(label, settings changes) for each row."""
    off = {"rerank": "off", "page_rerank": "off"}
    rows = [("today", off | SPLIT_AS_BEFORE | {"table_headers": False}),
            ("headers", off | SPLIT_AS_BEFORE | {"table_headers": True})]
    for k, (name, repo, filename) in enumerate(models):
        model = {"rerank_onnx_model": repo, "rerank_onnx_file": filename, "rerank_onnx_tokenizer": "", "table_headers": True}
        rows += [(f"{name}: pages + passages" + (f", best {n}" if n else ""),
                  model | {"rerank": "onnx", "page_rerank": "onnx", "rerank_candidates": n}) for n in CANDIDATES]
        if k == 0:  # one change at a time, against the defaults
            m = model | {"rerank": "onnx", "page_rerank": "onnx", "rerank_candidates": 20}
            rows += [(f"{name}, best 20: tables and pages split as before", m | SPLIT_AS_BEFORE),
                     (f"{name}, best 20: tables whole, pages split", m | {"whole_page_words": 0}),
                     (f"{name}, best 20: pages up to 800 words whole", m | {"whole_page_words": 800}),
                     (f"{name}, best 20: tables whole up to 150 words", m | {"table_passage_words": 150}),
                     (f"{name}, best 20: tables whole up to 400 words", m | {"table_passage_words": 400}),
                     *((f"{name}, best 20: caption units, {n} words before" if n else f"{name}, best 20: caption units off",
                        m | {"caption_context_words": n}) for n in CAPTION_WORDS),
                     (f"{name}, best 20: the sub-question alone to the cross-encoder", m | {"rerank_query": "question"}),
                     # whether only the rerank cut hides a caption (report P1.1): the cross-encoder scores them all
                     (f"{name}: caption units, {CAPTION_WORDS[-1]} words before, all candidates",
                      m | {"caption_context_words": CAPTION_WORDS[-1], "rerank_candidates": 0}),
                     # report P1.4: the page title in front of each passage, for the rankers only
                     (f"{name}, best 20: page title in ranking", m | {"rank_with_title": True}),
                     (f"{name}, best 20: page title in ranking, caption units, {CAPTION_WORDS[-1]} words before",
                      m | {"rank_with_title": True, "caption_context_words": CAPTION_WORDS[-1]})]
    return rows


def warm_up(settings) -> tuple[float | None, float]:
    """(file size in MB, or None when it did not load; seconds to download and load)."""
    from retriever.cross_encoder import load_cross_encoder
    from retriever.hhem import _resolve

    started = time.monotonic()
    model = load_cross_encoder(settings.rerank_onnx_model, settings.rerank_onnx_file, settings.rerank_onnx_tokenizer)
    seconds = time.monotonic() - started
    if model is None:
        return None, seconds
    model.score([("warm up", "warm up")])
    size = os.path.getsize(_resolve(settings.rerank_onnx_model, settings.rerank_onnx_file)) / 1e6
    return size, seconds


async def bench(fixtures: list[dict], base, rows: list[tuple[str, dict]]) -> list[dict]:
    from retriever.evidence import select_passages  # noqa: F401  (load the passage models before timing)

    out = []
    for label, changes in rows:
        settings = base.model_copy(update=changes)
        size = None
        if "onnx" in (settings.rerank, settings.page_rerank):
            size, load_seconds = warm_up(settings)
            if size is None:
                out.append({"label": label, "error": f"model did not load ({load_seconds:.0f}s)"})
                continue
        lost: dict[str, list[str]] = {}
        words: dict[str, int] = {}
        started = time.monotonic()
        counts = await measure(fixtures, settings, lost=lost, words=words)
        seconds = time.monotonic() - started
        choices = sum(c["questions"] for c in counts.values())
        # words a choice over the first three query sets, as measured before question+keywords was added,
        # so the numbers in the ROADMAP stay comparable; the new set's own words beside them
        old = [w for w in counts if w in WORDS_SETS]
        out.append({"label": label, "counts": counts, "lost": lost.get("both", []),
                    "lost_keywords": lost.get("question+keywords", []), "size_mb": size,
                    "seconds_per_choice": seconds / max(1, choices),
                    "words_per_choice": sum(words.get(w, 0) for w in old) / max(1, sum(counts[w]["questions"] for w in old)),
                    "words_keywords": words.get("question+keywords", 0) / max(1, counts["question+keywords"]["questions"])})
    return out


def table(results: list[dict]) -> str:
    sets = ("logged", "both", "question+keywords")
    header = ("| Setup | logged: pages / passages | both: pages / passages | question+keywords: pages / passages | "
              "words sent | words sent (question+keywords) | s per choice | MB | lost (both) | lost (question+keywords) |")
    lines = [header, "|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        if "error" in r:
            lines.append(f"| {r['label']} | {r['error']} | | | | | | | | |")
            continue
        c = r["counts"]
        cell = {w: (f"{c[w]['pages']} / {c[w]['passages']} of {c[w]['questions']}" if c[w]["questions"] else "-")
                for w in sets}
        size = f"{r['size_mb']:.0f}" if r["size_mb"] else "-"
        lines.append(f"| {r['label']} | {cell['logged']} | {cell['both']} | {cell['question+keywords']} | "
                     f"{r['words_per_choice']:.0f} | {r.get('words_keywords', 0):.0f} | {r['seconds_per_choice']:.2f} | {size} | "
                     f"{', '.join(r['lost']) or '-'} | {', '.join(r.get('lost_keywords', [])) or '-'} |")
    return "\n".join(lines)


def best(results: list[dict]) -> str:
    """The row that keeps the most answers for the query set "both" (then "logged", then pages), the
    faster on a tie, and how much time it adds to a choice over the fastest row."""
    rows = [r for r in results if "counts" in r]
    if not rows:
        return "no setup ran"
    top = max(rows, key=lambda r: (r["counts"]["both"]["passages"], r["counts"]["logged"]["passages"],
                                   r["counts"]["both"]["pages"], -r["seconds_per_choice"]))
    c = top["counts"]["both"]
    extra = top["seconds_per_choice"] - min(r["seconds_per_choice"] for r in rows)
    return f"best: {top['label']} ({c['passages']} of {c['questions']} answers reach the extractor, " \
           f"{top['seconds_per_choice']:.2f} s a choice, {extra:.2f} s more than the fastest row)"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    args = parser.parse_args()
    from retriever import load_settings

    rows = configs([parse_model(m) for m in args.models])
    base = load_settings()
    for folder in args.folders:
        fixtures = load_fixtures(folder)
        print(f"\n## {folder.name}: {base.pages_per_subquestion} pages, "
              f"{base.passages_per_subquestion} passages, {len(fixtures)} questions\n")
        results = asyncio.run(bench(fixtures, base, rows))
        print(table(results), "", best(results), sep="\n", flush=True)


if __name__ == "__main__":
    main()
