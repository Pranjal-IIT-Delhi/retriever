"""Check the written answer against the quotes it cites.

The writer may only cite verified facts, and code already removes items that cite none. That
still lets a sentence cite a real fact while saying something the fact does not support (a date
from memory, a cause, a comparison). So every answer statement is checked against the *quotes*
of the facts it cites, the text the reader sees in the evidence list.

Code checks only what code can check exactly; meaning is judged by a model:

- **Copied (free).** A statement that is a word-for-word copy of one of its quotes needs no
  check. This only skips a check; it never removes anything.
- **Meaning (`RETRIEVER_ANSWER_CHECK`).** Every other statement goes to one small model call
  (`llm`, returns only the ids that fail) or MiniCheck (`minicheck`). Rewording, combining
  quotes and correct inference (including arithmetic and unit conversion) count as supported.

Statements that fail are removed, and the count is shown with the answer. If the direct answer
fails, the first statement that passed takes its place.
"""

from __future__ import annotations

import asyncio
import logging
import re
import unicodedata
from dataclasses import dataclass

from .context import BudgetExceeded, RunContext
from .models import AnswerDraft, Cited, UnsupportedStatements, VerifiedClaim
from .writer import NO_DIRECT_ANSWER, sanitize

logger = logging.getLogger("retriever.grounding")


# ---------------------------------------------------------------------------
# Statements of an answer
# ---------------------------------------------------------------------------


@dataclass
class Statement:
    key: str  # where it lives in the draft, e.g. "key_points.2"
    text: str  # as the checker sees it ("Height: It is 330 metres tall.")
    claims: list[str]
    body: str = ""  # the item's own sentence, without a label ("It is 330 metres tall.")


def statements(draft: AnswerDraft) -> list[Statement]:
    out = [Statement("tldr", draft.tldr.text, draft.tldr.claims, draft.tldr.text)] if draft.tldr.claims else []
    for i, kp in enumerate(draft.key_points):
        out.append(Statement(f"key_points.{i}", f"{kp.term}: {kp.text}" if kp.term else kp.text, kp.claims, kp.text))
    for i, n in enumerate(draft.numbers):
        as_of = f" (as of {n.as_of})" if n.as_of.strip() else ""
        out.append(Statement(f"numbers.{i}", f"{n.label}: {n.value} {n.unit}".strip() + as_of, n.claims))
    if draft.table:
        cols = draft.table.columns
        for i, row in enumerate(draft.table.rows):
            text = "; ".join(f"{c}: {v}" for c, v in zip(cols, row.cells) if v.strip())
            out.append(Statement(f"table.{i}", text, row.claims))
    for block in ("steps", "caveats", "details"):
        for i, item in enumerate(getattr(draft, block)):
            out.append(Statement(f"{block}.{i}", item.text, item.claims, item.text))
    if draft.tradeoffs:
        for side in ("pros", "cons"):
            for i, item in enumerate(getattr(draft.tradeoffs, side)):
                out.append(Statement(f"{side}.{i}", item.text, item.claims, item.text))
    if draft.example:
        out.append(Statement("example", draft.example.text, draft.example.claims, draft.example.text))
    for i, g in enumerate(draft.glossary):
        if g.claims:
            out.append(Statement(f"glossary.{i}", f"{g.term}: {g.definition}", g.claims))
    return out


def remove(draft: AnswerDraft, keys: set[str], valid: set[str]) -> AnswerDraft:
    """Remove the failed statements, then let `sanitize` repair the direct answer and order."""

    def keep(block: str, items: list) -> list:
        return [x for i, x in enumerate(items) if f"{block}.{i}" not in keys]

    if "tldr" in keys:
        draft.tldr = Cited(text=draft.tldr.text, claims=[])
    draft.key_points = keep("key_points", draft.key_points)
    draft.numbers = keep("numbers", draft.numbers)
    if draft.table:
        draft.table.rows = keep("table", draft.table.rows)
    draft.steps = keep("steps", draft.steps)
    draft.caveats = keep("caveats", draft.caveats)
    draft.details = keep("details", draft.details)
    if draft.tradeoffs:
        draft.tradeoffs.pros = keep("pros", draft.tradeoffs.pros)
        draft.tradeoffs.cons = keep("cons", draft.tradeoffs.cons)
    if "example" in keys:
        draft.example = None
    draft.glossary = keep("glossary", draft.glossary)
    return sanitize(draft, valid)


# ---------------------------------------------------------------------------
# The check
# ---------------------------------------------------------------------------

ANSWER_CHECK_SYSTEM = """Check statements against the excerpts they cite. Judge meaning, not wording.
Supported: the excerpts state it, or it follows from them: rewording, combining excerpts, and
correct arithmetic or unit conversion on numbers they give.
Unsupported: it adds a fact the excerpts do not give (a number, date, name, cause, comparison or
conclusion), or it gets one wrong.
Return the numbers of the unsupported statements only; an empty list if all are supported."""


def _source_text(claim: VerifiedClaim) -> str:
    return f"({(claim.title or claim.domain)[:80]}) {claim.quote}"


_PUNCT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"})


def _normal(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_PUNCT).lower()
    return " ".join(re.findall(r"[^\W_]+(?:[.,'-][^\W_]+)*", text))


def copied(sentence: str, quotes: list[str]) -> bool:
    """Whether `sentence` is a word-for-word copy of part of one quote (case, spacing and
    punctuation aside). Only used to skip a check, never to remove anything."""
    words = _normal(sentence)
    return len(words.split()) >= 3 and any(f" {words} " in f" {_normal(q)} " for q in quotes)


def resolve_mode(ctx: RunContext) -> str:
    from .verify import minicheck_installed

    mode = ctx.settings.answer_check
    if mode == "auto":
        return "minicheck" if minicheck_installed() else "llm"
    return mode


async def check_answer(ctx: RunContext, llm, draft: AnswerDraft) -> AnswerDraft:
    """Remove answer statements that their cited quotes do not support."""
    mode = resolve_mode(ctx)
    if mode == "off":
        return draft
    claims = ctx.claims
    items = statements(draft)
    to_check = [st for st in items if not copied(st.body, [claims[c].quote for c in st.claims if c in claims])]
    skipped = len(items) - len(to_check)
    checked_by = f"{skipped} copied from quotes" if skipped else ""
    failed: set[str] = set()
    if to_check:
        try:
            verdicts = await (_by_model(ctx, llm, to_check) if mode == "llm" else _by_minicheck(ctx, to_check))
        except BudgetExceeded:
            verdicts = None
            ctx.emit("warning", "No model calls left to check the answer against its sources; it is shown unchecked")
        except Exception as exc:
            verdicts = None
            logger.warning("answer check failed: %s", exc)
            ctx.emit("warning", f"Could not check the answer against its sources ({exc}); it is shown unchecked")
        if verdicts is not None:
            checked_by = ", ".join(x for x in (f"{mode} on {len(to_check)}", checked_by) if x)
            failed = {st.key for st, ok in zip(to_check, verdicts) if not ok}
        else:
            checked_by = ", ".join(x for x in ("not checked", checked_by) if x)

    ctx.stats.statements_checked = len(items)
    ctx.stats.statements_removed = len(failed)
    ctx.stats.answer_check = checked_by
    if failed:
        ctx.emit("checked", f"Removed {len(failed)} of {len(items)} answer statements not supported by their sources")
        draft = remove(draft, failed, set(claims))
    return draft


async def _by_model(ctx: RunContext, llm, items: list[Statement]) -> list[bool]:
    used = list(dict.fromkeys(c for st in items for c in st.claims if c in ctx.claims))
    sources = "\n".join(f"{c}: {_source_text(ctx.claims[c])}" for c in used)
    listing = "\n".join(f"{i}. {st.text} [{', '.join(st.claims)}]" for i, st in enumerate(items, 1))
    reply = await llm.structured(
        ctx,
        system=ANSWER_CHECK_SYSTEM,
        user=f"EXCERPTS:\n{sources}\n\nSTATEMENTS:\n{listing}",
        schema=UnsupportedStatements,
        max_tokens=400,  # reasoning models spend part of this before the short reply
        reserved=True,
        light=True,
    )
    failing = {re.sub(r"\D", "", str(i)) for i in reply.unsupported}
    return [str(i) not in failing for i in range(1, len(items) + 1)]


async def _by_minicheck(ctx: RunContext, items: list[Statement]) -> list[bool] | None:
    from .verify import _minicheck

    scorer = await asyncio.to_thread(_minicheck, ctx.settings.minicheck_model)
    if scorer is None:
        return None
    docs = ["\n".join(_source_text(ctx.claims[c]) for c in st.claims if c in ctx.claims) for st in items]
    _, probs, _, _ = await asyncio.to_thread(scorer.score, docs=docs, claims=[st.text for st in items])
    return [float(p) >= ctx.settings.support_threshold for p in probs]


__all__ = ["NO_DIRECT_ANSWER", "check_answer", "copied", "statements"]
