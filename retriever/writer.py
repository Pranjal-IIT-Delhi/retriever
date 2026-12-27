"""Write the answer as structured blocks, then enforce the rules in code.

The model chooses which blocks fit the question (table, steps, trade-offs, ...) and their
order. Code then removes anything that does not cite a verified fact, trims blocks to
their limits, and repairs the order list, so the rendered answer can only contain
statements backed by checked quotes.
"""

from __future__ import annotations

import logging
from typing import Any

from .context import RunContext
from .models import AnswerDraft, Cited, Plan, ShortAnswer, Tradeoffs
from .prompts import SHORT_WRITER_SYSTEM, WRITER_SYSTEM, WRITER_USER
from .reviewer import facts_listing

logger = logging.getLogger("retriever.writer")

NO_DIRECT_ANSWER = "The verified facts below do not give a direct answer."
DEFAULT_ORDER = ["key_points", "numbers", "table", "steps", "tradeoffs", "example", "caveats", "details", "glossary"]
LIMITS = {"key_points": 5, "numbers": 6, "steps": 8, "caveats": 4, "details": 6, "glossary": 6, "pros": 5, "cons": 5, "rows": 12}


async def write_answer(ctx: RunContext, llm, plan: Plan | None, short: bool = False) -> AnswerDraft | None:
    """The answer blocks. `short` (framework mode, fact questions): a small schema with the direct answer,
    a few points and caveats, turned into the same AnswerDraft, so checks and rendering are unchanged."""
    if not ctx.claims:
        return None
    language = (plan.language if plan and plan.language else "the same language as the question")
    if short:
        reply = await llm.structured(
            ctx,
            system=SHORT_WRITER_SYSTEM.format(today=ctx.today, language=language),
            user=WRITER_USER.format(question=ctx.question, facts=facts_listing(ctx, with_sources=True)),
            schema=ShortAnswer,
            max_tokens=800,
            reserved=True,
        )
        sections = [name for name in ("key_points", "caveats") if getattr(reply, name)]
        draft = AnswerDraft(
            title=reply.title, tldr=reply.tldr, sections=sections, key_points=reply.key_points[:3], caveats=reply.caveats
        )
        return sanitize(draft, set(ctx.claims))
    draft = await llm.structured(
        ctx,
        system=WRITER_SYSTEM.format(today=ctx.today, language=language),
        user=WRITER_USER.format(question=ctx.question, facts=facts_listing(ctx, with_sources=True)),
        schema=AnswerDraft,
        max_tokens=2500,
        reserved=True,
    )
    return sanitize(draft, set(ctx.claims))


def _ids(ids: list[str], valid: set[str]) -> list[str]:
    out = []
    for raw in ids:
        cid = raw.strip().strip("[]").upper()
        if cid in valid and cid not in out:
            out.append(cid)
    return out


def _once(items: list) -> list:
    """Without the items that say again, word for word, what one before them says: qwen3.8-27b filled a
    list with the same point five times (2026-12-27)."""
    first: dict[str, Any] = {}
    for item in items:
        first.setdefault(" ".join(f"{getattr(item, 'term', '')}: {item.text}".split()).casefold(), item)
    return list(first.values())


def _cited(items: list[Cited], valid: set[str], limit: int) -> list[Cited]:
    kept = []
    for item in items:
        item.claims = _ids(item.claims, valid)
        if item.claims and item.text.strip():
            kept.append(item)
    return _once(kept)[:limit]


def sanitize(draft: AnswerDraft, valid: set[str]) -> AnswerDraft:
    for kp in draft.key_points:
        kp.claims = _ids(kp.claims, valid)
    draft.key_points = _once([kp for kp in draft.key_points if kp.claims and kp.text.strip()])[: LIMITS["key_points"]]

    for n in draft.numbers:
        n.claims = _ids(n.claims, valid)
    draft.numbers = [n for n in draft.numbers if n.claims and n.value.strip()][: LIMITS["numbers"]]

    if draft.table:
        cols = [c for c in draft.table.columns if c.strip()]
        rows = []
        for row in draft.table.rows:
            row.claims = _ids(row.claims, valid)
            if row.claims and cols:
                row.cells = (row.cells + [""] * len(cols))[: len(cols)]
                rows.append(row)
        draft.table.columns = cols
        draft.table.rows = rows[: LIMITS["rows"]]
        if not cols or not draft.table.rows:
            draft.table = None

    draft.steps = _cited(draft.steps, valid, LIMITS["steps"])
    draft.caveats = _cited(draft.caveats, valid, LIMITS["caveats"])
    draft.details = _cited(draft.details, valid, LIMITS["details"])
    if draft.tradeoffs:
        draft.tradeoffs = Tradeoffs(
            pros=_cited(draft.tradeoffs.pros, valid, LIMITS["pros"]),
            cons=_cited(draft.tradeoffs.cons, valid, LIMITS["cons"]),
        )
        if not draft.tradeoffs.pros and not draft.tradeoffs.cons:
            draft.tradeoffs = None
    if draft.example:
        draft.example.claims = _ids(draft.example.claims, valid)
        if not draft.example.claims:
            draft.example = None
    for g in draft.glossary:
        g.claims = _ids(g.claims, valid)
    draft.glossary = [g for g in draft.glossary if g.term.strip() and g.definition.strip()][: LIMITS["glossary"]]

    draft.tldr.claims = _ids(draft.tldr.claims, valid)
    if not draft.tldr.claims or not draft.tldr.text.strip():
        replacement = _first_cited_statement(draft)
        if replacement:
            logger.info("tldr cited no verified fact; using the first cited point instead")
            draft.tldr = replacement
        else:  # never show the model's own uncited text as the answer
            draft.tldr = Cited(text=NO_DIRECT_ANSWER, claims=[])

    present = {name for name in DEFAULT_ORDER if _has(draft, name)}
    order = [name for name in dict.fromkeys(draft.sections) if name in present]
    order += [name for name in DEFAULT_ORDER if name in present and name not in order]
    draft.sections = order
    return draft


def _has(draft: AnswerDraft, name: str) -> bool:
    value = getattr(draft, name)
    return bool(value)


def _first_cited_statement(draft: AnswerDraft) -> Cited | None:
    if draft.key_points:
        kp = draft.key_points[0]
        return Cited(text=f"{kp.term}: {kp.text}" if kp.term else kp.text, claims=kp.claims,
                     support=kp.support, support_score=kp.support_score)
    if draft.numbers:
        n = draft.numbers[0]
        return Cited(text=f"{n.label}: {n.value} {n.unit}".strip(), claims=n.claims,
                     support=n.support, support_score=n.support_score)
    for block in (draft.steps, draft.caveats, draft.details):
        if block:
            return block[0]
    return None
