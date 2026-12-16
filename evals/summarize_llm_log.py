"""Summarise a model-call log (RETRIEVER_LLM_LOG_FILE): where the tokens and the time go.

    RETRIEVER_LLM_LOG_FILE=calls.jsonl retriever "..."
    uv run python evals/summarize_llm_log.py calls.jsonl [--json]

The system assumes you cache the prompt and schema where you host the model: tokens used leave out
the fixed system prompt and schema, which are shown apart (as llm.py estimated them for each call;
older logs without that estimate get it by characters), with the input the server read from its
cache.

One row per stage (plan, extract, write, round, ...): calls, input and output tokens kept apart
(output costs more), the hidden reasoning inside the output, how much of the input is the fixed
prompt and schema, replies cut off by the token limit, and seconds. Reasoning is output: it is
counted in the output tokens and also on its own. Calls whose server gave no reasoning count but
returned its text are estimated by the text's share of the output (llm.py), and the table says how
many; calls with neither show no reasoning, and the table says how many of those there are.
Logs written before token counts were recorded (2026-12-13) are estimated at 4 characters per
token, and the table says so.
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

CHARS_PER_TOKEN = 4  # only for old log lines without the server's counts
TOKENS_ASSUME = "The system assumes you cache the prompt and schema where you host the model."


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
        reasoning = e.get("reasoning_tokens")
        row = stages.setdefault(_stage(e), {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0,
                                            "reasoning_estimated": 0, "reasoning_unknown": 0,
                                            "instruction_tokens": 0, "cached_tokens": 0, "cut_off": 0,
                                            "seconds": []})
        row["calls"] += 1
        row["prompt_tokens"] += prompt
        row["completion_tokens"] += reply
        row["reasoning_tokens"] += reasoning or 0
        row["reasoning_estimated"] += bool(e.get("reasoning_estimated"))
        row["reasoning_unknown"] += reasoning is None
        fixed = e.get("instruction_tokens")
        row["instruction_tokens"] += fixed if fixed is not None else round(prompt * len(system) / max(1, len(system) + len(user)))
        row["cached_tokens"] += e.get("cached_tokens") or 0
        row["cut_off"] += e.get("finish") == "length"
        row["seconds"].append(float(e.get("seconds") or 0))
    out = {}
    for name, row in sorted(stages.items(), key=lambda kv: -(kv[1]["prompt_tokens"] + kv[1]["completion_tokens"])):
        secs = row.pop("seconds")
        out[name] = {**row, "tokens": row["prompt_tokens"] + row["completion_tokens"],
                     "tokens_per_call": round((row["prompt_tokens"] + row["completion_tokens"]) / row["calls"]),
                     "input_per_call": round(row["prompt_tokens"] / row["calls"]),
                     "output_per_call": round(row["completion_tokens"] / row["calls"]),
                     "seconds": round(sum(secs), 1), "median_seconds": round(statistics.median(secs), 2)}

    def total(key: str) -> int:
        return sum(r[key] for r in out.values())

    return {"calls": len(lines), "tokens": total("tokens"), "input_tokens": total("prompt_tokens"),
            "tokens_used": total("tokens") - total("instruction_tokens"),
            "instruction_tokens": total("instruction_tokens"), "cached_tokens": total("cached_tokens"),
            "output_tokens": total("completion_tokens"), "reasoning_tokens": total("reasoning_tokens"),
            "reasoning_estimated_calls": total("reasoning_estimated"), "reasoning_unknown_calls": total("reasoning_unknown"),
            "instruction_share": round(total("instruction_tokens") / max(1, total("prompt_tokens")), 3),
            "seconds": round(sum(r["seconds"] for r in out.values()), 1),
            "estimated_calls": estimated, "stages": out}


def table(summary: dict) -> str:
    head = ("| Stage | Calls | Input | Output | of which reasoning | Input per call | Output per call "
            "| Fixed prompt and schema | Cached | Cut off | Seconds | Median s |")
    rows = [TOKENS_ASSUME + f" Tokens used: {summary['tokens_used']:,}. Fixed prompt and schema, not in that "
            f"total: {summary['instruction_tokens']:,} input ({summary['cached_tokens']:,} input read from the "
            "server's cache).", "", head, "|" + "---|" * 12]
    for name, r in summary["stages"].items():
        rows.append(f"| {name} | {r['calls']} | {r['prompt_tokens']:,} | {r['completion_tokens']:,} | "
                    f"{r['reasoning_tokens']:,} | {r['input_per_call']:,} | {r['output_per_call']:,} | "
                    f"{r['instruction_tokens']:,} | {r['cached_tokens']:,} | {r['cut_off']} | {r['seconds']} | {r['median_seconds']} |")
    out, reasoning = summary["output_tokens"], summary["reasoning_tokens"]
    rows.append(f"\n{summary['calls']} calls, {summary['seconds']} s. Input {summary['input_tokens']:,} tokens; "
                f"output {out:,} tokens, of which reasoning {reasoning:,} ({100 * reasoning / max(1, out):.0f}%). "
                f"{100 * summary['instruction_share']:.0f}% of input tokens are fixed instructions.")
    if summary["reasoning_estimated_calls"]:
        rows.append(f"{summary['reasoning_estimated_calls']} calls' reasoning is estimated from its text (the server "
                    "gave no count).")
    if summary["reasoning_unknown_calls"]:
        rows.append(f"{summary['reasoning_unknown_calls']} calls have no reasoning count and no reasoning text: "
                    "none is shown for them (the server reported none, hid it, or the log predates the count).")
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
