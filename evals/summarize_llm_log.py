"""Summarise a model-call log (RETRIEVER_LLM_LOG_FILE): where the tokens and the time go.

    uv run python evals/summarize_llm_log.py calls.jsonl [--json]

One row per stage (plan, extract, write, ...): calls, prompt and reply tokens, how much of the
prompt is fixed instruction text, replies cut off by the token limit, and seconds. Logs written
before token counts were recorded (2026-12-13) are estimated at 4 characters per token, and the
table says so.
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

CHARS_PER_TOKEN = 4  # only for old log lines without the server's counts


def _stage(entry: dict) -> str:
    if entry.get("stage"):
        return entry["stage"]
    try:
        from retriever.llm import STAGES

        return STAGES.get(entry.get("schema", ""), entry.get("schema", "?"))
    except ImportError:
        return entry.get("schema", "?")


def summarize(lines: list[dict]) -> dict:
    stages: dict[str, dict] = {}
    estimated = 0
    for e in lines:
        system, user, output = e.get("system", ""), e.get("user", ""), e.get("output", "")
        prompt, reply = e.get("prompt_tokens"), e.get("completion_tokens")
        if prompt is None or reply is None:
            estimated += 1
            prompt = (len(system) + len(user)) // CHARS_PER_TOKEN
            reply = len(output) // CHARS_PER_TOKEN
        row = stages.setdefault(_stage(e), {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
                                            "instruction_tokens": 0, "cut_off": 0, "seconds": []})
        row["calls"] += 1
        row["prompt_tokens"] += prompt
        row["completion_tokens"] += reply
        row["instruction_tokens"] += round(prompt * len(system) / max(1, len(system) + len(user)))
        row["cut_off"] += e.get("finish") == "length"
        row["seconds"].append(float(e.get("seconds") or 0))
    out = {}
    for name, row in sorted(stages.items(), key=lambda kv: -(kv[1]["prompt_tokens"] + kv[1]["completion_tokens"])):
        secs = row.pop("seconds")
        out[name] = {**row, "tokens": row["prompt_tokens"] + row["completion_tokens"],
                     "tokens_per_call": round((row["prompt_tokens"] + row["completion_tokens"]) / row["calls"]),
                     "seconds": round(sum(secs), 1), "median_seconds": round(statistics.median(secs), 2)}
    total_tokens = sum(r["tokens"] for r in out.values())
    return {"calls": len(lines), "tokens": total_tokens,
            "instruction_share": round(sum(r["instruction_tokens"] for r in out.values()) / max(1, sum(r["prompt_tokens"] for r in out.values())), 3),
            "seconds": round(sum(r["seconds"] for r in out.values()), 1),
            "estimated_calls": estimated, "stages": out}


def table(summary: dict) -> str:
    head = "| Stage | Calls | Tokens | Per call | Prompt | Reply | Instructions | Cut off | Seconds | Median s |"
    rows = [head, "|" + "---|" * 10]
    for name, r in summary["stages"].items():
        rows.append(f"| {name} | {r['calls']} | {r['tokens']:,} | {r['tokens_per_call']:,} | {r['prompt_tokens']:,} | "
                    f"{r['completion_tokens']:,} | {r['instruction_tokens']:,} | {r['cut_off']} | {r['seconds']} | {r['median_seconds']} |")
    rows.append(f"\n{summary['calls']} calls, {summary['tokens']:,} tokens, {summary['seconds']} s; "
                f"{100 * summary['instruction_share']:.0f}% of prompt tokens are fixed instructions.")
    if summary["estimated_calls"]:
        rows.append(f"{summary['estimated_calls']} calls have no token counts (old log): estimated at "
                    f"{CHARS_PER_TOKEN} characters per token.")
    return "\n".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args()
    lines = [json.loads(line) for line in args.log.read_text(encoding="utf-8").splitlines() if line.strip()]
    summary = summarize(lines)
    print(json.dumps(summary, indent=1) if args.json else table(summary))


if __name__ == "__main__":
    main()
