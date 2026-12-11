"""Decide whether the verified facts answer the question, and what to research next if not."""

from __future__ import annotations

import logging

from .context import RunContext
from .models import PlannedQuestion, Review
from .planner import normalize_questions
from .prompts import REVIEW_SYSTEM, REVIEW_USER

logger = logging.getLogger("retriever.reviewer")


def facts_listing(ctx: RunContext, with_sources: bool = False) -> str:
    if not ctx.claims:
        return "(none yet)"
    lines = []
    for claim in ctx.claims.values():
        source = f" [{', '.join(claim.domains)}]" if with_sources else ""
        lines.append(f"{claim.id}{source}: {claim.claim}")
    return "\n".join(lines)


async def review(ctx: RunContext, llm, round_number: int) -> tuple[Review, list[PlannedQuestion]]:
    s = ctx.settings
    slots = min(s.max_followups_per_round, max(0, s.max_subquestions * (s.max_review_rounds + 1) - len(ctx.findings)))
    result = await llm.structured(
        ctx,
        system=REVIEW_SYSTEM.format(today=ctx.today, max_followups=max(1, slots)),
        user=REVIEW_USER.format(question=ctx.question, ledger="\n".join(ctx.ledger), facts=facts_listing(ctx)),
        schema=Review,
        max_tokens=900,
    )
    if result.done or slots == 0:
        return result, []
    follow_ups = normalize_questions(
        result.follow_ups,
        fallback_question="",
        limit=slots,
        prefix=f"R{round_number}.",
        finished_ids=set(ctx.findings),
    )
    return result, follow_ups
