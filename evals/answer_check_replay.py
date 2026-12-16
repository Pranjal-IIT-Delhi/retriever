"""Replay the answer check on saved answers: what HHEM removed before, and what it marks now.

Since 2026-12-15 HHEM is a flag, never a gate (retriever/grounding.py): a statement is removed only
when a quote it cites is not in its passage (or a calculation fails); a statement HHEM scores
below the threshold is kept and marked as the agent's claim. This replays the check on the
answers of a saved eval run, with no model run of the main model and no network beyond HHEM's
download:

    uv run python evals/answer_check_replay.py evals/baseline/2026-12-13/simpleqa.json \\
        evals/baseline/2026-12-13/simpleqa.llm.jsonl.gz

From the model-call log it rebuilds, for each question, the passages the extractor saw, the facts
the writer was given (each with its quote found in its passage, as verify.py does) and the
writer's draft, then runs check_answer with the real HHEM. Per question it reports the statements,
those the saved run removed, those the rule before would remove (quote or calculation failures,
and HHEM below the threshold), and those it removes and marks now.

What the log does not hold is rebuilt as near as it can be: a quote found only across two passages
(verify.py then reads the whole page) is not found here and its fact is left out; a table quote's
header row is not in its passage, so HHEM reads the row as it is. The "logged" column shows how
close the replay comes to the saved run.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from trace_losses import _json, _question_of, _section, read_jsonl

from retriever.context import RunContext
from retriever.evidence import table_sentence
from retriever.grounding import check_answer, statements
from retriever.models import AnswerDraft, VerifiedClaim
from retriever.verify import locate_quote
from retriever.writer import sanitize

_PASSAGE_RE = re.compile(r"^\[(P\d+)\] \(from (.*)\)$", re.MULTILINE)
_FACT_RE = re.compile(r"^(C\d+) \[([^\]]*)\]: (.*)$", re.MULTILINE)


def passages(user: str) -> dict[str, tuple[str, str]]:
    """The passages of one extraction prompt: id -> (title, text)."""
    body = _section(user, "PASSAGES:")
    heads = list(_PASSAGE_RE.finditer(body))
    out = {}
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        out[m.group(1)] = (m.group(2).strip(), body[m.end():end].strip())
    return out


def extracted_facts(entries: list[dict], threshold: float = 90.0) -> dict[str, VerifiedClaim]:
    """Every extracted claim whose quote is found in a passage of its call, by claim text, as
    verify.check_quotes keeps it: the source span as the quote, and the passage it was found in."""
    out: dict[str, VerifiedClaim] = {}
    for e in entries:
        if e.get("stage") != "extract":
            continue
        found = passages(e.get("user") or "")
        for item in _json(e.get("output")).get("claims") or []:
            quote, claim = (item.get("quote") or "").strip().strip('"').strip(), (item.get("claim") or "").strip()
            order = [item.get("passage_id")] + [p for p in found if p != item.get("passage_id")]
            for pid in order:
                if pid not in found or not quote:
                    continue
                title, text = found[pid]
                hit = locate_quote(quote, text, threshold)
                if hit:
                    start, end, score = hit
                    out.setdefault(claim, VerifiedClaim(
                        claim=claim, quote=" ".join(text[start:end].split()), url=f"replay:{pid}", title=title,
                        quote_score=score, row_sentence=table_sentence(text, start, end), passage=text))
                    break
    return out


def writer_facts(user: str, facts: dict[str, VerifiedClaim]) -> dict[str, VerifiedClaim]:
    """The facts the writer was given (C1 [site]: claim), matched to their extracted quotes."""
    out = {}
    for cid, domain, claim in _FACT_RE.findall(_section(user, "VERIFIED FACTS:")):
        fact = facts.get(claim.strip())
        if fact is not None:
            out[cid] = fact.model_copy(update={"id": cid, "domain": domain})
    return out


async def replay_one(question: str, entries: list[dict], settings) -> dict | None:
    writes = [e for e in entries if e.get("stage") == "write"]
    if not writes:
        return None
    write = writes[-1]
    ctx = RunContext(settings=settings, question=question)
    ctx.claims = writer_facts(write.get("user") or "", extracted_facts(entries))
    given = len(_FACT_RE.findall(_section(write.get("user") or "", "VERIFIED FACTS:")))
    draft = sanitize(AnswerDraft.model_validate(_json(write.get("output"))), set(ctx.claims))
    before = len(statements(draft))
    draft = await check_answer(ctx, draft)
    marks = [(st.key, st.item.support, st.item.support_score) for st in statements(draft)]
    agent = ctx.stats.statements_agent_claim
    return {
        "facts_given": given,
        "facts_rebuilt": len(ctx.claims),
        "statements": before,
        "removed_now": ctx.stats.statements_removed,
        "agent_claim_now": agent,
        # before 2026-12-15 HHEM removed what it now marks; quote and calculation failures went too
        "removed_before": ctx.stats.statements_removed + agent,
        "answer_check": ctx.stats.answer_check,
        "marks": marks,
    }


async def replay(results: dict, log: list[dict], settings) -> list[dict]:
    by_question: dict[str, list[dict]] = {}
    for e in log:
        q = _question_of(e)
        if q:
            by_question.setdefault(q, []).append(e)
    rows = []
    for row in results.get("rows", []):
        question = row.get("question") or _question_from_markdown(row, by_question)
        entries = by_question.get(question or "", [])
        out = await replay_one(question or "", entries, settings)
        if out is not None:
            rows.append({"id": row["id"], "logged_checked": row.get("statements_checked"),
                         "logged_removed": row.get("statements_removed"), **out})
    return rows


def _question_from_markdown(row: dict, by_question: dict[str, list[dict]]) -> str | None:
    """Older results have no question field: find the logged question whose write call made this
    answer (the draft's title is the answer's heading)."""
    heading = (row.get("markdown") or "").splitlines()[0].removeprefix("# ").strip() if row.get("markdown") else ""
    for question, entries in by_question.items():
        for e in entries:
            if e.get("stage") == "write" and _json(e.get("output")).get("title", "").strip() == heading:
                return question
    return None


def totals(rows: list[dict]) -> dict:
    keys = ("statements", "logged_removed", "removed_before", "removed_now", "agent_claim_now", "facts_given",
            "facts_rebuilt")
    return {k: sum(r.get(k) or 0 for r in rows) for k in keys} | {"answers": len(rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("results", type=Path)
    parser.add_argument("log", type=Path)
    parser.add_argument("--json", action="store_true", help="print every row")
    args = parser.parse_args()
    from retriever.config import Settings

    settings = Settings(_env_file=None, answer_check="hhem")
    rows = asyncio.run(replay(json.loads(args.results.read_text()), read_jsonl(args.log), settings))
    if args.json:
        print(json.dumps(rows, indent=1))
    print(json.dumps(totals(rows)))


if __name__ == "__main__":
    main()
