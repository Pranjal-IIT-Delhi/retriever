"""Check the written answer against the quotes it cites.

The writer may only cite verified facts, and code already removes items that cite none. That
still lets a sentence cite a real fact while adding words the fact does not support (a date
from memory, a cause, a comparison). This module checks each answer statement against the
*quotes* of the facts it cites, the same text the reader sees in the evidence list:

1. **Numbers (free, always on).** Every number in a statement must appear in its cited quotes
   (or in the question). A number that appears in none of them was added by the model.
2. **Words (free).** A statement whose meaningful words all appear in its cited quotes, with no
   negation or comparison the quotes lack, passes without a model. Only the others go on.
3. **Meaning (`RETRIEVER_ANSWER_CHECK`).** For the statements step 2 could not settle, MiniCheck
   (`minicheck`) or one small model call (`llm`) that returns only the ids that fail.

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
from .models import AnswerDraft, Cited, UnsupportedStatements, VerifiedClaim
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
# Words
# ---------------------------------------------------------------------------


def _wordset(text: str) -> frozenset[str]:
    return frozenset(text.split())


_STOPWORDS = _wordset(
    """
    a an the and or but if then than that this these those there here it its it's they them their
    he she his her we our you your i is are was were be been being am do does did done has have had
    of in on at to for from by with as into onto over under about after before during between
    through per via within up down out off also too very just both each either neither any some
    such can could may might must shall should will would which who whom whose what when where why
    how one ones another other same own approximately roughly around nearly almost generally
    usually typically often called known named e.g i.e etc use uses used using run runs ran lie
    lies sit sits give gives gave offer offers provide provides make makes made include includes
    including get gets got take takes took become becomes became commonly reported noted cited
    according considered described defined listed found
    """
)
# Words that change meaning even when every other word matches the quote: a statement that uses
# one the quotes do not is always checked by meaning.
_NEGATIONS = _wordset(
    """
    not no never none nor cannot can't isn't aren't wasn't weren't doesn't don't didn't won't
    without
    """
)
_RELATIONS = _wordset(
    """
    more less most least fewer greater higher lower larger smaller bigger better worse best worst
    faster slower older newer earlier later unlike whereas while because since therefore thus hence
    so cause causes caused causing lead leads led due result results resulting only first last
    always all every
    """
)
_WORD_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?")


def _words(text: str) -> list[str]:
    return [w.lower().replace("’", "'") for w in _WORD_RE.findall(unicodedata.normalize("NFKC", text))]


def _stem(word: str) -> str:
    word = word.removesuffix("'s")
    for suffix in ("ing", "ed", "es", "s", "ly"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word[:6]



def new_words(text: str, sources: list[str], allowed_names: list[str] = ()) -> list[str]:
    """Words of `text` that its sources do not contain, plus meaning-changing words they lack.

    Empty means every meaningful word of the statement is in the quotes: nothing new was added
    in words, so no model is needed. Word forms are compared loosely ("completed" matches
    "completion"), but a synonym is a new word: rewording costs a meaning check, never a free
    pass. Names from `allowed_names` (the question's capitalised words) count as present, so
    restating the subject is not "new"; other question words do not, so an answer cannot pass by
    echoing the question.
    """
    source_words = {w for s in sources for w in _words(s)}
    source_stems = {_stem(w) for w in source_words}
    names = {w.lower() for t in allowed_names for w in re.findall(r"\b[A-Z][\w'-]+", t)}
    statement_words = _words(text)
    out = []
    for word in statement_words:
        if word in _NEGATIONS or word in _RELATIONS:
            if word not in source_words:
                out.append(word)
        elif word in _STOPWORDS or len(word) < 2 or word in names:
            continue
        elif word not in source_words and _stem(word) not in source_stems:
            out.append(word)
    # A negation in the quotes that the statement dropped can flip the meaning.
    if not _NEGATIONS & set(statement_words):
        out += sorted(_NEGATIONS & source_words)
    return out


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

ANSWER_CHECK_SYSTEM = """Check statements against the excerpts they cite. No outside knowledge.
A statement is unsupported if it says anything its excerpts do not state (a number, date, name,
cause, comparison or conclusion). Rewording and combining excerpts is fine.
Return the numbers of the unsupported statements only; an empty list if all are supported."""


def _source_text(claim: VerifiedClaim) -> str:
    return f"({(claim.title or claim.domain)[:80]}) {claim.quote}"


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
    failed: set[str] = set()
    for st in items:
        cited = [claims[c] for c in st.claims if c in claims]
        extra = unsupported_numbers(st.text, [_source_text(c) for c in cited], [ctx.question])
        if extra:
            logger.info("removing %s: numbers %s are not in its sources", st.key, extra)
            failed.add(st.key)

    checked_by = "numbers"
    if mode in ("llm", "minicheck"):
        # Only statements that add words their quotes lack need a meaning check.
        unsettled = []
        for st in items:
            if st.key in failed:
                continue
            cited = [claims[c] for c in st.claims if c in claims]
            added = new_words(st.text, [_source_text(c) for c in cited], [ctx.question])
            if added:
                logger.debug("%s adds %s; checking its meaning", st.key, added)
                unsettled.append(st)
        checked_by = "numbers, words"
        if unsettled:
            try:
                verdicts = await (_by_model(ctx, llm, unsettled) if mode == "llm" else _by_minicheck(ctx, unsettled))
            except BudgetExceeded:
                verdicts = None
                ctx.emit("warning", "No model calls left to check the answer's wording; only numbers and words were checked")
            except Exception as exc:
                verdicts = None
                logger.warning("answer check failed: %s", exc)
                ctx.emit("warning", f"Could not check the answer's wording ({exc}); only numbers and words were checked")
            if verdicts is not None:
                checked_by = f"numbers, words, {mode} on {len(unsettled)}"
                failed |= {st.key for st, ok in zip(unsettled, verdicts) if not ok}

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


__all__ = ["NO_DIRECT_ANSWER", "check_answer", "find_numbers", "statements", "unsupported_numbers"]
