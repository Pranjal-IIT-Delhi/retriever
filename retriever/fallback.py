"""The fallback model (Phase 10): for each part of the question that no source answered, one plain
call to a model the user chose, with the question alone (no passages, nothing from their files).

Its text is never a citation and never counted as verified: it is kept apart from the claims and the
answer, not checked by HHEM, and shown in its own block, "From an external model, not checked against
a source". It runs only with `model_fallback` on and a fallback model set (fallback_llm_base_url and
fallback_llm_model in .env, the key in fallback_llm_api_key); never in search-only mode, and never
when the question's premise was found not to hold (the answer then says so instead).
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from .config import Settings
from .context import RunContext
from .models import AnswerDraft, ExternalAnswer

logger = logging.getLogger("retriever.fallback")

LABEL = "From an external model, not checked against a source"
SYSTEM = ("Answer the question from what you know, in at most three short sentences. Today's date is {today}. "
          "If you do not know, or the question rests on something untrue, say so plainly. Write in the language "
          "of the question.")

Ask = Callable[[str, str], Awaitable[str]]  # (system, question) -> text


def configured(s: Settings) -> bool:
    return bool(s.model_fallback and s.fallback_llm_base_url and s.fallback_llm_model)


def openai_ask(s: Settings) -> Ask:
    """One plain chat call to the fallback model."""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(base_url=s.fallback_llm_base_url, api_key=s.fallback_llm_api_key or "not-needed",
                         timeout=s.llm_timeout, max_retries=1)

    async def ask(system: str, question: str) -> str:
        reply = await client.chat.completions.create(
            model=s.fallback_llm_model, max_tokens=300,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": question}])
        return (reply.choices[0].message.content or "").strip() if reply.choices else ""

    return ask


def unanswered(ctx: RunContext, draft: AnswerDraft | None) -> list[tuple[str, str]]:
    """(unit, question) of each part with no verified fact. The question itself (R1) counts only when
    there is no answer at all: an answer from its follow-ups covers it."""
    out = []
    for finding in ctx.findings.values():
        if finding.claim_ids:
            continue
        if finding.subquestion_id == "R1" and draft is not None:
            continue
        out.append((finding.subquestion_id, finding.question))
    if draft is None and not ctx.findings:
        out.append(("R1", ctx.question))
    return out


async def run_fallback(ctx: RunContext, draft: AnswerDraft | None, ask: Ask | None = None) -> list[ExternalAnswer]:
    """One plain call per unanswered part, at most `fallback_max_calls`; a failed call is left out."""
    s = ctx.settings
    if not configured(s):
        return []
    parts = unanswered(ctx, draft)[: s.fallback_max_calls]
    if not parts:
        return []
    ask = ask or openai_ask(s)
    out = []
    for unit, question in parts:
        ctx.emit("stage", f"Asking the fallback model ({s.fallback_llm_model}): {question}")
        try:
            text = await ask(SYSTEM.format(today=ctx.today), question)
        except Exception as exc:  # the fallback is optional: a failure costs only its block
            logger.warning("fallback model failed for %r: %s", question, exc)
            ctx.emit("warning", f"The fallback model did not answer: {exc}")
            continue
        ctx.stats.fallback_calls += 1
        if text:
            out.append(ExternalAnswer(unit=unit, question=question, text=text, model=s.fallback_llm_model))
    return out
