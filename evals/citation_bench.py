"""Quotes or numbered sentences: how rounds mode's facts cite their passages (`round_citations`).

Replays the round-1 prompts saved by evals/dump_round_inputs.py (no search, no page reading: the
same passages for both forms), once with the model copying quotes and once citing numbered
sentences, through the real prompt, client and fact check (rounds.keep_facts, cite_verified):

    uv run python evals/citation_bench.py --limit 20
    uv run python evals/citation_bench.py --dumps evals/round_inputs/old --questions evals/questions.jsonl \\
        evals/simpleqa_sample.jsonl --forms quote sentence --out evals/results/citation_bench.jsonl

The model is the one your settings name (`retriever config set llm_model ...`), or --base-url and
--model. Per form it reports, over the questions that have an expected answer:

* facts kept       : the facts whose citation code accepted (quote found in its passage, or sentence
                     ids shown), of the facts the model gave
* answer correct   : the tldr states the expected answer (answer_match.states: exact or equivalent)
* answer cited     : the answer is correct and a kept fact cited by the tldr states the expected
                     answer too, so the citation backs the answer
* tokens           : input, output without reasoning, reasoning (per question, the server's counts)

Questions run one at a time, the two forms back to back, so a slow or rate-limited server treats
them alike.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from answer_match import states

from retriever.config import load_settings
from retriever.context import RunContext
from retriever.llm import OpenAICompatibleLLM
from retriever.models import Passage, RoundReply, RoundSentenceReply
from retriever.prompts import ROUND_QUOTE_FACTS, ROUND_SENTENCE_FACTS, ROUND_SYSTEM, ROUND_USER
from retriever.rounds import NOTHING_YET, Shown, cite_verified, keep_facts, passages_text

FORMS = ("quote", "sentence")


def load_items(paths: list[str]) -> dict[str, dict]:
    items = {}
    for path in paths:
        for line in Path(path).read_text().splitlines():
            if line.strip():
                item = json.loads(line)
                items[item["id"]] = item
    return items


def dumps(folder: str, items: dict[str, dict], limit: int | None) -> list[dict]:
    """Saved round-1 inputs with passages and an expected answer, in id order."""
    out = []
    for path in sorted(Path(folder).glob("*.json")):
        dump = json.loads(path.read_text())
        if dump.get("passages") and (items.get(dump["id"]) or {}).get("expected_any"):
            out.append(dump)
    return out[:limit] if limit else out


async def run_form(llm, settings, dump: dict, item: dict, form: str) -> dict:
    sentence = form == "sentence"
    s = settings.model_copy(update={"round_citations": form})
    ctx = RunContext(settings=s, question=dump["question"], today="2026-12-18")
    passages = [Passage(id=p["id"], url=p["url"], title=p.get("title", ""), text=p["text"], start=p.get("start", 0),
                        context=p.get("context", "")) for p in dump["passages"]]
    shown = Shown(passages={p.id: p for p in passages}, unit={p.id: "R1" for p in passages})
    system = ROUND_SYSTEM.format(
        today=ctx.today, max_followups=s.max_followups_per_round,
        sentence_note=", each sentence numbered {1}, {2}, ...: sentence 3 of P2 is P2.3" if sentence else "",
        facts_step=ROUND_SENTENCE_FACTS if sentence else ROUND_QUOTE_FACTS)
    user = ROUND_USER.format(question=dump["question"], draft=NOTHING_YET, facts=NOTHING_YET, sites=NOTHING_YET,
                             passages=passages_text(passages, sentence))
    row = {"id": dump["id"], "form": form}
    started = time.monotonic()
    try:
        reply = await llm.structured(ctx, system=system, user=user,
                                     schema=RoundSentenceReply if sentence else RoundReply, max_tokens=3000)
    except Exception as exc:
        return {**row, "error": f"{type(exc).__name__}: {exc}"[:300], "seconds": round(time.monotonic() - started, 1)}
    kept = keep_facts(ctx, reply.facts, shown, {})
    draft, dropped = cite_verified(reply.answer, kept, set(ctx.claims))
    tldr = draft.tldr.text if draft.tldr else ""
    expected, aliases = item.get("expected_any") or [], item.get("aliases")
    correct = states(tldr, expected, aliases)
    cited = [ctx.claims[c] for c in (draft.tldr.claims if draft.tldr else []) if c in ctx.claims]
    st = ctx.stats
    return {**row, "facts": len(reply.facts), "kept": len(kept), "dropped_items": dropped, "tldr": tldr,
            "correct": correct, "cited": correct and any(states(c.quote, expected, aliases) for c in cited),
            "quotes": [c.quote for c in cited], "input_tokens": st.prompt_tokens,
            "output_tokens": st.completion_tokens - st.reasoning_tokens, "reasoning_tokens": st.reasoning_tokens,
            "seconds": round(time.monotonic() - started, 1)}


def summary(rows: list[dict], form: str) -> str:
    done = [r for r in rows if r["form"] == form and "error" not in r]
    errors = sum(1 for r in rows if r["form"] == form and "error" in r)
    if not done:
        return f"{form:9} no replies ({errors} errors)"
    facts, kept = sum(r["facts"] for r in done), sum(r["kept"] for r in done)

    def avg(key):
        return statistics.mean(r[key] for r in done)

    return (f"{form:9} {len(done)} questions ({errors} errors) · facts kept {kept}/{facts} "
            f"({100 * kept / max(1, facts):.0f}%) · answer correct {sum(r['correct'] for r in done)} · "
            f"answer cited {sum(r['cited'] for r in done)} · per question {avg('input_tokens'):,.0f} in · "
            f"{avg('output_tokens'):,.0f} out (+{avg('reasoning_tokens'):,.0f} reasoning) · {avg('seconds'):.0f} s")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dumps", default="evals/round_inputs/old")
    parser.add_argument("--questions", nargs="+", default=["evals/questions.jsonl", "evals/simpleqa_sample.jsonl"])
    parser.add_argument("--forms", nargs="+", choices=FORMS, default=list(FORMS))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--base-url")
    parser.add_argument("--model")
    parser.add_argument("--out", default="evals/results/citation_bench.jsonl")
    args = parser.parse_args()
    overrides = {k: v for k, v in (("llm_base_url", args.base_url), ("llm_model", args.model)) if v}
    settings = load_settings(**overrides) if overrides else load_settings()
    settings = settings.model_copy(update={"mock_llm": False})
    llm = OpenAICompatibleLLM(settings)
    items = load_items(args.questions)
    todo = dumps(args.dumps, items, args.limit)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("")
    rows = []
    for n, dump in enumerate(todo, 1):
        for form in args.forms:
            row = await run_form(llm, settings, dump, items[dump["id"]], form)
            rows.append(row)
            with out.open("a") as f:  # noqa: ASYNC230 (one short line a reply)
                f.write(json.dumps(row) + "\n")
            state = row.get("error") or f"kept {row['kept']}/{row['facts']}, correct {row['correct']}"
            print(f"[{n}/{len(todo)}] {dump['id']} {form}: {state}", flush=True)
    print()
    for form in args.forms:
        print(summary(rows, form))


if __name__ == "__main__":
    asyncio.run(main())
