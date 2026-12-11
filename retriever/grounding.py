"""Check the written answer against the quotes it cites.

The writer may only cite verified facts, and code already removes items that cite none. That
still lets a sentence cite a real fact while adding words the fact does not support (a date
from memory, a cause, a comparison). This module checks each answer statement against the
*quotes* of the facts it cites, the same text the reader sees in the evidence list:

1. **Numbers (free, always on).** Every number in a statement must appear in its cited quotes
   (or in the question). A number that appears in none of them was added by the model.
2. **Meaning (`RETRIEVER_ANSWER_CHECK`).** One batched model call (`llm`) or MiniCheck
   (`minicheck`) judges whether the cited quotes state what each statement says.

Statements that fail are removed, and the count is shown with the answer. If the direct answer
fails, the first statement that passed takes its place.
"""

from __future__ import annotations

import asyncio
import logging
import re
import unicodedata
from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, InvalidOperation

from .context import BudgetExceeded, RunContext
from .models import AnswerDraft, Cited, SupportJudgement, VerifiedClaim
from .writer import NO_DIRECT_ANSWER, sanitize

logger = logging.getLogger("retriever.grounding")

# A number, with optional thousands separators and decimals; not part of a word (CO2, km2) or
# of a longer number.
_NUMBER_RE = re.compile(r"(?<![\w.,])(\d{1,3}(?:[,    ]\d{3})+(?!\d)|\d+)(\.\d+)?")
_WORDS = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
)
_WORD_NUMBERS = {w: i for i, w in enumerate(_WORDS)}
SMALL_NUMBER = 10  # counts up to this are often the writer's own tally ("3 types"); left to the model check


@dataclass
class Number:
    value: Decimal
    raw: str
    grouped: bool  # written with thousands separators

    @property
    def year_like(self) -> bool:
        return not self.grouped and "." not in self.raw and len(self.raw) == 4 and 1000 <= self.value <= 2199


def find_numbers(text: str) -> list[Number]:
    text = unicodedata.normalize("NFKC", text)
    out = []
    for m in _NUMBER_RE.finditer(text):
        whole, decimals = m.group(1), m.group(2) or ""
        digits = re.sub(r"\D", "", whole)
        try:
            value = Decimal(digits + decimals)
        except InvalidOperation:
            continue
        out.append(Number(value=value, raw=m.group(0), grouped=digits != whole))
    return out


_FRACTION_RE = re.compile(r"(?<![\w.,])(?:(\d+)\s+)?(\d+)\s*[/\u2044]\s*(\d+)(?![\d/])")


def _fractions(text: str) -> set[Decimal]:
    """'23 1/2' and '½' as decimals (NFKC turns '½' into '1⁄2')."""
    out = set()
    for whole, num, den in _FRACTION_RE.findall(unicodedata.normalize("NFKC", text)):
        if int(den) and int(num) < int(den):
            value = Decimal(int(whole or 0)) + Decimal(int(num)) / Decimal(int(den))
            out.add(value.quantize(Decimal("0.01")).normalize())
    return out


def _source_values(texts: list[str]) -> set[Decimal]:
    values = {n.value for t in texts for n in find_numbers(t)}
    for t in texts:
        values |= _fractions(t)
    for t in texts:
        for word in re.findall(r"[a-z]+", t.lower()):
            if word in _WORD_NUMBERS:
                values.add(Decimal(_WORD_NUMBERS[word]))
    return values


def _matches(n: Number, sources: set[Decimal]) -> bool:
    if n.value in sources:
        return True
    if n.year_like:
        return False
    # A rounded or truncated form of a source figure counts ("8,849" for 8,848.86; "1.5" for 1.48).
    exponent = n.value.normalize().as_tuple().exponent
    step = Decimal(1).scaleb(exponent) if isinstance(exponent, int) else Decimal(1)
    return any(_rounds_to(s, step, n.value) for s in sources)


def _rounds_to(source: Decimal, step: Decimal, value: Decimal) -> bool:
    if source == 0 or abs(source - value) / abs(source) >= Decimal("0.05"):
        return False
    try:
        return value in (source.quantize(step, rounding=ROUND_HALF_UP), source.quantize(step, rounding=ROUND_DOWN))
    except InvalidOperation:
        return False


def unsupported_numbers(text: str, sources: list[str], allowed: list[str] = ()) -> list[str]:
    """Numbers in `text` that appear in none of `sources` (or `allowed`, e.g. the question)."""
    values = _source_values(list(sources) + list(allowed))
    return [
        n.raw
        for n in find_numbers(text)
        if not (n.value <= SMALL_NUMBER and "." not in n.raw) and not _matches(n, values)
    ]


# ---------------------------------------------------------------------------
# Statements of an answer
# ---------------------------------------------------------------------------


@dataclass
class Statement:
    key: str  # where it lives in the draft, e.g. "key_points.2"
    text: str
    claims: list[str]


def statements(draft: AnswerDraft) -> list[Statement]:
    out = [Statement("tldr", draft.tldr.text, draft.tldr.claims)] if draft.tldr.claims else []
    for i, kp in enumerate(draft.key_points):
        out.append(Statement(f"key_points.{i}", f"{kp.term}: {kp.text}" if kp.term else kp.text, kp.claims))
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
            out.append(Statement(f"{block}.{i}", item.text, item.claims))
    if draft.tradeoffs:
        for side in ("pros", "cons"):
            for i, item in enumerate(getattr(draft.tradeoffs, side)):
                out.append(Statement(f"{side}.{i}", item.text, item.claims))
    if draft.example:
        out.append(Statement("example", draft.example.text, draft.example.claims))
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

ANSWER_CHECK_SYSTEM = """You check an answer against its sources. Use no outside knowledge.
Each numbered statement lists the source excerpts it cites. Set supported=true only if those
excerpts state everything the statement says. Rewording, summarising and combining the excerpts
is fine. Anything they do not state (an extra number, date, name, cause, comparison, opinion or
conclusion) means supported=false."""


def _source_text(claim: VerifiedClaim) -> str:
    return f"({claim.title or claim.domain}) {claim.quote}"


def resolve_mode(ctx: RunContext) -> str:
    from .verify import minicheck_installed

    mode = ctx.settings.answer_check
    if mode == "auto":
        if minicheck_installed():
            return "minicheck"
        return "numbers" if ctx.settings.depth == "quick" else "llm"
    return mode


async def check_answer(ctx: RunContext, llm, draft: AnswerDraft) -> AnswerDraft:
    """Remove answer statements that their cited quotes do not support."""
    mode = resolve_mode(ctx)
    if mode == "off":
        return draft
    claims = ctx.claims
    items = statements(draft)
    failed: set[str] = set()
    for st in items:
        cited = [claims[c] for c in st.claims if c in claims]
        extra = unsupported_numbers(st.text, [_source_text(c) for c in cited], [ctx.question])
        if extra:
            logger.info("removing %s: numbers %s are not in its sources", st.key, extra)
            failed.add(st.key)

    remaining = [st for st in items if st.key not in failed]
    checked_by = "numbers"
    if mode in ("llm", "minicheck") and remaining:
        try:
            verdicts = await (_by_model(ctx, llm, remaining) if mode == "llm" else _by_minicheck(ctx, remaining))
        except BudgetExceeded:
            verdicts = None
            ctx.emit("warning", "No model calls left to check the answer's wording; only its numbers were checked")
        except Exception as exc:
            verdicts = None
            logger.warning("answer check failed: %s", exc)
            ctx.emit("warning", f"Could not check the answer's wording ({exc}); only its numbers were checked")
        if verdicts is not None:
            checked_by = f"numbers and {mode}"
            failed |= {st.key for st, ok in zip(remaining, verdicts) if not ok}

    ctx.stats.statements_checked = len(items)
    ctx.stats.statements_removed = len(failed)
    ctx.stats.answer_check = checked_by
    if failed:
        ctx.emit("checked", f"Removed {len(failed)} of {len(items)} answer statements not supported by their sources")
        draft = remove(draft, failed, set(claims))
    return draft


async def _by_model(ctx: RunContext, llm, items: list[Statement]) -> list[bool]:
    used = list(dict.fromkeys(c for st in items for c in st.claims if c in ctx.claims))
    sources = "\n".join(f"[{c}] {_source_text(ctx.claims[c])}" for c in used)
    listing = "\n".join(f"[{i}] {st.text} (cites {', '.join(st.claims)})" for i, st in enumerate(items))
    judgement = await llm.structured(
        ctx,
        system=ANSWER_CHECK_SYSTEM,
        user=(
            f"SOURCE EXCERPTS:\n{sources}\n\nSTATEMENTS:\n{listing}\n\n"
            "Return one item per statement, using the number in brackets as claim_id."
        ),
        schema=SupportJudgement,
        max_tokens=100 + 25 * len(items),
        reserved=True,
        light=True,
    )
    verdicts = {item.claim_id.strip("[] "): item.supported for item in judgement.items}
    return [verdicts.get(str(i), False) for i in range(len(items))]


async def _by_minicheck(ctx: RunContext, items: list[Statement]) -> list[bool] | None:
    from .verify import _minicheck

    scorer = await asyncio.to_thread(_minicheck, ctx.settings.minicheck_model)
    if scorer is None:
        return None
    docs = ["\n".join(_source_text(ctx.claims[c]) for c in st.claims if c in ctx.claims) for st in items]
    _, probs, _, _ = await asyncio.to_thread(scorer.score, docs=docs, claims=[st.text for st in items])
    return [float(p) >= ctx.settings.support_threshold for p in probs]


__all__ = ["NO_DIRECT_ANSWER", "check_answer", "find_numbers", "statements", "unsupported_numbers"]
