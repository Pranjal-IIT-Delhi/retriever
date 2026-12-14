"""Compare small ONNX cross-encoders for choosing pages and passages, offline on saved discovery
fixtures (ROADMAP, Phase 6, step 3). No language model runs; the models download once.

    uv run python evals/rerank_bench.py evals/fixtures/simpleqa-timed evals/fixtures/web30
    uv run python evals/rerank_bench.py evals/fixtures/simpleqa-timed --models minilm-l6-int8 jina-turbo-int8 \\
        --depths quick standard

For each fixture folder and depth it measures, as `discovery_fixtures.py recall` does, how many
questions keep their answer up to the pages read and up to the passages sent to the extractor:

- today: search order, BM25 and meaning order, no table headers;
- headers: the same with table and list headers on split passages;
- then for each model: passages reranked by it (with headers), and that plus pages reranked
  before the cut (page_rerank onnx: the model's order; fuse: fused with the search order).

Each row shows the seconds per question (all three query sets, so the total time of choosing
pages and passages, model included), the questions still lost at the passages for the query set
"both", and the model file's size. A model is warmed up (downloaded and loaded) before it is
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
# the default (minilm-l6-int8) first, then the candidates it was chosen over
DEFAULT_MODELS = ["minilm-l6-int8", "minilm-l6", "jina-turbo-int8", "mxbai-xsmall-int8", "gte-modernbert-int8"]
MAX_SECONDS = 2.0  # a reranker that costs more than this per question (all three query sets) does not qualify


def parse_model(spec: str) -> tuple[str, str, str]:
    """(name, repository, file) from a name in MODELS or name=owner/repo:file."""
    if spec in MODELS:
        return (spec, *MODELS[spec])
    name, _, rest = spec.partition("=")
    repo, _, filename = rest.rpartition(":")
    if not (name and repo and filename):
        raise SystemExit(f"unknown model {spec!r}: use one of {', '.join(MODELS)} or name=owner/repo:file")
    return name, repo, filename


def configs(models: list[tuple[str, str, str]]) -> list[tuple[str, dict]]:
    """(label, settings changes) for each row."""
    off = {"rerank": "off", "page_rerank": "off"}
    rows = [("today", off | {"table_headers": False}), ("headers", off | {"table_headers": True})]
    for name, repo, filename in models:
        model = {"rerank_onnx_model": repo, "rerank_onnx_file": filename, "rerank_onnx_tokenizer": "", "table_headers": True}
        rows += [
            (f"{name}: passages", model | {"rerank": "onnx", "page_rerank": "off"}),
            (f"{name}: passages + pages", model | {"rerank": "onnx", "page_rerank": "onnx"}),
            (f"{name}: passages + pages fused", model | {"rerank": "onnx", "page_rerank": "fuse"}),
        ]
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
        started = time.monotonic()
        counts = await measure(fixtures, settings, lost=lost)
        seconds = time.monotonic() - started
        out.append({"label": label, "counts": counts, "lost": lost.get("both", []), "size_mb": size,
                    "seconds_per_question": seconds / max(1, len(fixtures))})
    return out


def table(results: list[dict]) -> str:
    lines = ["| Setup | logged: pages / passages | both: pages / passages | s per question | MB | lost (both) |",
             "|---|---|---|---|---|---|"]
    for r in results:
        if "error" in r:
            lines.append(f"| {r['label']} | {r['error']} | | | | |")
            continue
        c = r["counts"]
        cell = {w: (f"{c[w]['pages']} / {c[w]['passages']} of {c[w]['questions']}" if c[w]["questions"] else "-")
                for w in ("logged", "both")}
        size = f"{r['size_mb']:.0f}" if r["size_mb"] else "-"
        lines.append(f"| {r['label']} | {cell['logged']} | {cell['both']} | {r['seconds_per_question']:.2f} | {size} | "
                     f"{', '.join(r['lost']) or '-'} |")
    return "\n".join(lines)


def best(results: list[dict]) -> str:
    """The row that keeps the most answers for the query set "both" (then "logged"), within MAX_SECONDS
    a question, the faster on a tie."""
    rows = [r for r in results if "counts" in r and r["seconds_per_question"] <= MAX_SECONDS]
    if not rows:
        return "no setup ran within the time limit"
    top = max(rows, key=lambda r: (r["counts"]["both"]["passages"], r["counts"]["logged"]["passages"],
                                   r["counts"]["both"]["pages"], -r["seconds_per_question"]))
    c = top["counts"]["both"]
    return f"best: {top['label']} ({c['passages']} of {c['questions']} answers reach the extractor, " \
           f"{top['seconds_per_question']:.2f} s a question)"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    parser.add_argument("--depths", nargs="+", default=["standard", "quick"], choices=["quick", "standard", "thorough"])
    args = parser.parse_args()
    from retriever import load_settings

    rows = configs([parse_model(m) for m in args.models])
    for folder in args.folders:
        fixtures = load_fixtures(folder)
        for depth in args.depths:
            base = load_settings(depth=depth)
            print(f"\n## {folder.name}, {depth} depth: {base.pages_per_subquestion} pages, "
                  f"{base.passages_per_subquestion} passages, {len(fixtures)} questions\n")
            results = asyncio.run(bench(fixtures, base, rows))
            print(table(results), "", best(results), sep="\n", flush=True)


if __name__ == "__main__":
    main()
