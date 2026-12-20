"""Framework mode's first step alone, on every eval question: which template, which slots, what it costs.

Needs no search and no web, only the model (the usual RETRIEVER_LLM_* settings):

    uv run python evals/classify_questions.py
"""

import asyncio
import json
from collections import Counter
from pathlib import Path

from retriever.config import load_settings
from retriever.context import RunContext
from retriever.framework import classify, slots_for
from retriever.llm import OpenAICompatibleLLM


async def main():
    s = load_settings()
    llm = OpenAICompatibleLLM(s, base_url=s.llm_base_url, model=s.llm_model)
    out, kinds = [], Counter()
    for f in ["evals/questions.jsonl", "evals/folder_questions.jsonl"]:
        for line in (Path(__file__).resolve().parents[1] / f).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            q = json.loads(line)
            ctx = RunContext(settings=s, question=q["question"])
            try:
                frame = await classify(ctx, llm)
                slots = slots_for(frame)
                kind = frame.type if slots else ("other" if frame.type == "other" else f"other ({frame.type}, slots missing)")
                row = {"id": q["id"], "type": kind, "slots": [x.question for x in slots or []]}
            except Exception as exc:
                row = {"id": q["id"], "type": "error", "error": str(exc)[:200]}
            row["tokens"] = ctx.stats.prompt_tokens + ctx.stats.completion_tokens
            kinds[row["type"]] += 1
            out.append(row)
            print(json.dumps(row), flush=True)
    print("TYPES", dict(kinds))
    print("AVG_TOKENS", round(sum(r["tokens"] for r in out) / len(out)))


if __name__ == "__main__":
    asyncio.run(main())
