"""Measure answer quality on a fixed question set.

Usage:
    uv run python evals/run_evals.py                      # all questions
    uv run python evals/run_evals.py --only fact-eiffel   # one question
    uv run python evals/run_evals.py --limit 5

Metrics per question:
* verified_ratio : verified claims / claims the model extracted (how often quotes hold up)
* correct        : the answer's direct reply (tldr + first block) contains an expected value
* understood     : a reader model, given ONLY the rendered answer, can state the expected value
                   (tests whether the answer communicates, not just contains, the fact)
* words          : length of the visible answer (evidence and collapsed sections excluded)
* reading_ease   : Flesch reading ease of the visible answer (needs the `evals` extra)
* tokens, llm_calls, seconds

Results are written to evals/results/<timestamp>.json and summarised in a table.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

from pydantic import BaseModel
from rich.console import Console
from rich.table import Table

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from retriever import ResearchPipeline, load_settings
from retriever.context import RunContext
from retriever.endpoint import resolve_endpoint
from retriever.llm import OpenAICompatibleLLM

HERE = Path(__file__).parent
console = Console()


class ReaderAnswer(BaseModel):
    answer: str


def visible_text(markdown: str) -> str:
    text = re.sub(r"<details>.*?</details>", "", markdown, flags=re.DOTALL)
    text = re.sub(r"<sub>.*?</sub>", "", text, flags=re.DOTALL)
    text = re.sub(r"\[\[\d+\]\]\([^)]*\)", "", text)  # citation links
    text = re.sub(r"[#>*_|`-]", " ", text)
    return " ".join(text.split())


def contains_any(text: str, expected: list[str]) -> bool:
    low = text.lower()
    return any(e.lower() in low for e in expected)


def reading_ease(text: str) -> float | None:
    try:
        import textstat
    except ImportError:
        return None
    return round(textstat.flesch_reading_ease(text), 1)


async def reader_check(settings, question: str, visible: str) -> str:
    llm = OpenAICompatibleLLM(settings)
    ctx = RunContext(settings=settings, question=question)
    reply = await llm.structured(
        ctx,
        system="Answer the question in at most 20 words using ONLY the text provided. If the text does not say, answer 'unknown'.",
        user=f"TEXT:\n{visible}\n\nQUESTION: {question}",
        schema=ReaderAnswer,
        max_tokens=200,
    )
    return reply.answer


async def evaluate(item: dict, settings) -> dict:
    started = time.monotonic()
    pipeline = ResearchPipeline(settings)
    try:
        report = await pipeline.run(item["question"])
    except Exception as exc:  # record the failure and keep going
        return {"id": item["id"], "kind": item["kind"], "error": f"{type(exc).__name__}: {exc}"}
    visible = visible_text(report.markdown)
    s = report.stats
    row = {
        "id": item["id"],
        "kind": item["kind"],
        "verified_ratio": round(s.claims_verified / s.claims_extracted, 3) if s.claims_extracted else None,
        "claims_verified": s.claims_verified,
        "claims_extracted": s.claims_extracted,
        "words": len(visible.split()),
        "reading_ease": reading_ease(visible),
        "tokens": s.prompt_tokens + s.completion_tokens,
        "llm_calls": s.llm_calls,
        "seconds": round(time.monotonic() - started, 1),
        "answered": report.draft is not None,
    }
    expected = item.get("expected_any") or []
    if expected:
        direct = report.draft.tldr.text if report.draft else ""
        row["correct"] = contains_any(direct, expected) or contains_any(visible[:600], expected)
        try:
            reader = await reader_check(settings, item["question"], visible)
            row["reader_answer"] = reader
            row["understood"] = contains_any(reader, expected)
        except Exception as exc:
            row["understood"] = None
            row["reader_error"] = str(exc)
    row["markdown"] = report.markdown
    return row


def mean(values: list) -> float | None:
    values = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return round(sum(values) / len(values), 3) if values else None


def rate(values: list) -> str:
    values = [v for v in values if isinstance(v, bool)]
    return f"{sum(values)}/{len(values)}" if values else "-"


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="Question ids to run")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--questions", default=str(HERE / "questions.jsonl"))
    parser.add_argument("--depth", choices=["quick", "standard", "thorough"])
    args = parser.parse_args()

    items = [json.loads(line) for line in Path(args.questions).read_text().splitlines() if line.strip()]
    if args.only:
        items = [i for i in items if i["id"] in set(args.only)]
    if args.limit:
        items = items[: args.limit]

    settings = load_settings(depth=args.depth)
    # Pin the model once so every question (and the reader check) uses the same one.
    endpoint = await resolve_endpoint(settings)
    settings.llm_base_url, settings.llm_model, settings.llm_api_key = endpoint.base_url, endpoint.model, endpoint.api_key
    console.print(f"Model: {endpoint.model} ({endpoint.source}), depth: {settings.depth}")
    rows = []
    for item in items:
        console.print(f"[cyan]{item['id']}[/cyan] {item['question']}")
        row = await evaluate(item, settings)
        rows.append(row)
        console.print(f"  -> {({k: v for k, v in row.items() if k != 'markdown'})}", highlight=False)

    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    summary = {
        "model": settings.llm_model,
        "depth": settings.depth,
        "questions": len(rows),
        "errors": sum(1 for r in rows if "error" in r),
        "verified_ratio": mean([r.get("verified_ratio") for r in rows]),
        "correct": rate([r.get("correct") for r in rows]),
        "understood": rate([r.get("understood") for r in rows]),
        "avg_words": mean([r.get("words") for r in rows]),
        "avg_reading_ease": mean([r.get("reading_ease") for r in rows]),
        "avg_tokens": mean([r.get("tokens") for r in rows]),
        "avg_seconds": mean([r.get("seconds") for r in rows]),
    }
    out_file.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2, ensure_ascii=False))

    table = Table(title=f"retriever evals ({settings.llm_model})")
    for key in summary:
        table.add_column(key)
    table.add_row(*(str(v) for v in summary.values()))
    console.print(table)
    console.print(f"Saved {out_file}")


if __name__ == "__main__":
    asyncio.run(main())
