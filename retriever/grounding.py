"""Check the written answer against the quotes it cites.

The writer may only cite verified facts, and code already removes items that cite none. That
still lets a sentence cite a real fact while saying something the fact does not support (a date
from memory, a cause, a comparison). So every answer statement is checked against the *quotes*
of the facts it cites, the text the reader sees in the evidence list.

Code decides what is kept; the meaning model only marks:

- **Quote check (the gate).** A statement is kept only when every quote it cites appears in the
  text of the passage it was found in, after normalising whitespace, quote marks and layout
  markers (table bars, Markdown emphasis, heading and list marks) only. A quote that is not found
  is the only reason a citation fails.
- **Calculations (code).** A number the writer asked code to work out (`calc`, see calc.py) is
  computed from the cited numbers and shown with how it was reached. A calculation that uses
  a number no cited quote gives, or that cannot be worked out, removes its statement. No model
  judges a calculated number: the result and its "(calculated: ...)" note are taken out of the
  statement before the meaning check sees it.
- **Meaning (`RETRIEVER_ANSWER_CHECK`), a mark and never a gate.** Every statement that passed
  the checks above is scored by HHEM-2.1-Open (`hhem`, see hhem.py), a small local model, unless
  it is a word-for-word copy of one of its quotes or only a calculation. The premise is the
  user's question, the statement's cited quotes and the statement before it; without the
  question and the previous statement, sentences like "It is 330 m tall" cannot be judged
  (RAGTruth, 2026-12-12: HHEM then flagged 14% of supported sentences instead of 10%).
  A statement scored at or above the threshold is marked `support="source"`; below it,
  `support="agent_claim"`: kept with its citation and its score, and shown as the agent's claim
  rather than a sourced fact. A low score removes nothing and starts no new search, reading or
  round: the statement has already passed the quote check, and HHEM caught 74% of unsupported
  statements against whole passages (evals/statement_bench.py, 2026-12-15), too few to undo it.
  No model call is made; if HHEM cannot run, statements are marked `not_checked`.
  MiniCheck was measured on the same RAGTruth sentences and removed (2026-12-13): it ranked
  supported and unsupported sentences worse (AUROC 0.81 against 0.86) and removed 23% of
  supported sentences at its threshold.

Statements that fail the quote check or a calculation are removed, and the count is shown with
the answer. If the direct answer is removed, the first statement kept takes its place.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
import unicodedata
from dataclasses import dataclass
from typing import Any

from .calc import CalcError, copied_value, evaluate
from .context import RunContext
from .models import AnswerDraft, Cited, Marked, VerifiedClaim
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
    hypothesis: str = ""  # what the meaning check judges: `text` without code-checked calculations
    item: Any = None  # the draft item it comes from (it carries the support mark)


def statements(draft: AnswerDraft) -> list[Statement]:
    t = draft.tldr
    out = [Statement("tldr", t.text, t.claims, t.text, item=t)] if t.claims else []
    for i, kp in enumerate(draft.key_points):
        out.append(Statement(f"key_points.{i}", f"{kp.term}: {kp.text}" if kp.term else kp.text, kp.claims, kp.text,
                             item=kp))
    for i, n in enumerate(draft.numbers):
        as_of = f" (as of {n.as_of})" if n.as_of.strip() else ""
        out.append(Statement(f"numbers.{i}", f"{n.label}: {n.value} {n.unit}".strip() + as_of, n.claims, item=n))
    if draft.table:
        cols = draft.table.columns
        for i, row in enumerate(draft.table.rows):
            text = "; ".join(f"{c}: {v}" for c, v in zip(cols, row.cells) if v.strip())
            out.append(Statement(f"table.{i}", text, row.claims, item=row))
    for block in ("steps", "caveats", "details"):
        for i, item in enumerate(getattr(draft, block)):
            out.append(Statement(f"{block}.{i}", item.text, item.claims, item.text, item=item))
    if draft.tradeoffs:
        for side in ("pros", "cons"):
            for i, item in enumerate(getattr(draft.tradeoffs, side)):
                out.append(Statement(f"{side}.{i}", item.text, item.claims, item.text, item=item))
    if draft.example:
        out.append(Statement("example", draft.example.text, draft.example.claims, draft.example.text,
                             item=draft.example))
    for i, g in enumerate(draft.glossary):
        if g.claims:
            out.append(Statement(f"glossary.{i}", f"{g.term}: {g.definition}", g.claims, item=g))
    return out


def support_marks(draft: AnswerDraft | None) -> list[dict]:
    """Each statement of a checked answer with its mark, for the eval output and the JSON report:
    key, text, cited fact ids, support ("source", "agent_claim", "not_checked") and HHEM's score."""
    if draft is None:
        return []
    return [{"key": st.key, "text": st.text, "claims": list(st.claims), "support": st.item.support,
             "hhem_score": st.item.support_score} for st in statements(draft)]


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
# Calculations
# ---------------------------------------------------------------------------

PLACEHOLDER = "{result}"


def _calc_items(draft: AnswerDraft):
    """(statement key, item) for every item that can hold a calculation."""
    yield "tldr", draft.tldr
    yield from ((f"key_points.{i}", kp) for i, kp in enumerate(draft.key_points))
    yield from ((f"numbers.{i}", n) for i, n in enumerate(draft.numbers))
    for block in ("steps", "caveats", "details"):
        yield from ((f"{block}.{i}", item) for i, item in enumerate(getattr(draft, block)))
    if draft.tradeoffs:
        for side in ("pros", "cons"):
            yield from ((f"{side}.{i}", item) for i, item in enumerate(getattr(draft.tradeoffs, side)))
    if draft.example:
        yield "example", draft.example


_OPENERS = (",", ";", "(", "\u2014", "\u2013", " - ")  # marks that start a clause
_CLOSERS = (",", ";", ")", ".", "\u2014", "\u2013", " - ")  # marks that end one


def without_calculation(text: str) -> str:
    """The writer's sentence with each {result} taken out, for the meaning check: the number is
    checked by code. A result in a clause of its own (", which is {result} feet") goes with that
    clause and the rest is judged. A result in the main clause ("The wingspan is {result} feet.")
    means the sentence is the calculation: "" is returned and code alone checks it. Taking out only
    the value left "The wingspan is feet.", which HHEM rejected (local-wingspan-feet, 2026-12-12).
    Cuts on punctuation only; nothing here judges meaning."""
    while PLACEHOLDER in text:
        at = text.index(PLACEHOLDER)
        before, after = text[:at], text[at + len(PLACEHOLDER) :]
        start = max(before.rfind(mark) for mark in _OPENERS)
        if start > 0 and before[:start].strip():  # the result sits in a clause after the main one
            ends = [i for i in (after.find(mark) for mark in _CLOSERS) if i >= 0]
            rest = after[min(ends) :] if ends else ""
            if before[start] == "(" and rest.startswith(")"):
                rest = rest[1:]
            for dash in ("—", "–", " - "):  # "330 m - about {result} ft - and" keeps the "and"
                if rest.startswith(dash):
                    rest = "," + rest[len(dash) :]
            text = before[:start].rstrip() + rest
        else:
            return ""
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([.,;])", r"\1", text)
    return text if len(re.findall(r"[^\W_]+", text)) >= 3 else ""


def _mark_result(text: str, result: str) -> str:
    """A writer who gave a calculation but wrote the number itself ("is 10.5 feet" with calc
    "3.2 m to ft") instead of {result}: where that exact number is the one code computed, it is
    the result and is marked as such, so the meaning check does not judge a number no quote states
    (local-wingspan-feet, 2026-12-12). A different number is left for the meaning check."""
    found = re.search(rf"(?<![\d.,]){re.escape(result)}(?![\d]|[.,]\d)", text)
    return text[: found.start()] + PLACEHOLDER + text[found.end() :] if found else text


def _with_unit(text: str, number: str, unit: str, value: str) -> str:
    """What to put for {result}: `value` (the number with its unit), or `number` where the text has the unit."""
    after = text.partition(PLACEHOLDER)[2].lstrip()
    return number if unit and re.match(rf"{re.escape(unit)}\b", after) else value


def calculate(ctx: RunContext, draft: AnswerDraft) -> tuple[set[str], dict[str, str]]:
    """Work out the writer's calculations in place. Returns the keys of statements to remove
    (a {result} with no valid calculation behind it) and, for each statement with a calculation,
    the text the meaning check judges instead (empty: nothing left for a model to judge)."""
    failed = set()
    judged: dict[str, str] = {}
    for key, item in _calc_items(draft):
        field = "value" if hasattr(item, "value") else "text"
        text = getattr(item, field)
        if not item.calc.strip():
            if PLACEHOLDER in text:
                failed.add(key)
            continue
        quotes = [ctx.claims[c].quote for c in item.claims if c in ctx.claims]
        if copied := copied_value(item.calc, quotes):  # a value from the page: judged like any other statement
            value, unit = copied
            item.calc = ""
            if field == "text":
                item.text = text.replace(PLACEHOLDER, _with_unit(text, value.split()[0].removesuffix(unit), unit, value))
            elif PLACEHOLDER in text or not text.strip():
                item.value = value
            continue
        try:
            calc = evaluate(item.calc, quotes)
        except CalcError as exc:
            logger.info("calculation %r for %s failed: %s", item.calc, key, exc)
            item.calc = ""
            if PLACEHOLDER in text or field == "value":
                failed.add(key)
            continue
        if field == "value":  # a row of the numbers table: the value is the result
            item.value = f"{calc.result} {calc.unit}".rstrip()
            item.label = f"{item.label} (calculated: {calc.shown})"
            judged[key] = ""  # the whole row is the calculation
        else:
            if PLACEHOLDER not in text:
                text = _mark_result(text, calc.result)
            judged[key] = without_calculation(text)
            result = _with_unit(text, calc.result, calc.unit, f"{calc.result} {calc.unit}".rstrip())
            item.text = f"{text.replace(PLACEHOLDER, result).rstrip()} (calculated: {calc.shown})"
        item.calc = calc.shown
        ctx.stats.calculations += 1
    return failed, judged


# ---------------------------------------------------------------------------
# The check
# ---------------------------------------------------------------------------

def _source_text(claim: VerifiedClaim) -> str:
    """A cited quote as HHEM reads it; a table row as a sentence with its column names."""
    label = "; ".join(x for x in ((claim.title or claim.domain)[:80], claim.dated) if x)
    quote = claim.row_sentence or claim.quote
    return f"({label}) {quote}" if label else quote


_PUNCT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"})


def _normal(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_PUNCT).lower()
    return " ".join(re.findall(r"[^\W_]+(?:[.,'-][^\W_]+)*", text))


def copied(sentence: str, quotes: list[str]) -> bool:
    """Whether `sentence` is a word-for-word copy of part of one quote (case, spacing and
    punctuation aside). Only used to skip a check, never to remove anything."""
    words = _normal(sentence)
    return len(words.split()) >= 3 and any(f" {words} " in f" {_normal(q)} " for q in quotes)


def premise(ctx: RunContext, statement: Statement, previous: str) -> str:
    """What the meaning check judges a statement against: the user's question, the statement's
    cited quotes and the statement before it (so "It is 330 m tall" has its subject)."""
    quotes = "\n".join(_source_text(ctx.claims[c]) for c in statement.claims if c in ctx.claims)
    text = f"Question: {ctx.question}\n\n{quotes}" if ctx.question.strip() else quotes
    return f"{text}\n\nEarlier in the answer: {previous}" if previous else text


def _hypothesis(statement: Statement, judged: dict[str, str]) -> str:
    """The statement as the meaning check sees it: with a calculation, the writer's sentence minus
    the code-checked result (keeping a "Term: " label), or "" when only the calculation is left."""
    if statement.key not in judged:
        return statement.text
    sentence = judged[statement.key]
    label = statement.text[: -len(statement.body)] if statement.body and statement.text.endswith(statement.body) else ""
    return f"{label}{sentence}" if sentence else ""


_QUOTE_MARKS = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u2039": "'", "\u203a": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"', "\u00ab": '"', "\u00bb": '"',
})
# A heading, list or quote-block mark standing alone. Matched anywhere, not only at a line's start:
# a verified quote has its line breaks collapsed ("Where:\n- A = ..." is kept as "Where: - A = ..."),
# so both texts must lose the mark the same way.
_BLOCK_MARKS = re.compile(r"(?<!\S)(?:#{1,6}|[-*+>\u2022])(?!\S)")
_INLINE_MARKS = re.compile(r"[|*_`]+")  # table bars, Markdown emphasis and code marks


def _layout_free(text: str) -> str:
    """Text with whitespace, quote marks and layout markers normalised, and nothing else: case,
    words, numbers and other punctuation stay as they are."""
    text = _INLINE_MARKS.sub(" ", _BLOCK_MARKS.sub(" ", text.translate(_QUOTE_MARKS)))
    return " ".join(text.split())


def quote_found(quote: str, passage: str) -> bool:
    """Whether a copied quote appears in the passage's text (the quote check)."""
    needle = _layout_free(quote)
    return bool(needle) and needle in _layout_free(passage)


def _quotes_found(claims: dict[str, VerifiedClaim], ids: list[str]) -> bool:
    """Every fact the statement cites is a verified fact whose quote is in its passage."""
    return bool(ids) and all(c in claims and quote_found(claims[c].quote, claims[c].passage) for c in ids)


def _mark(item: Marked, support: str, score: float | None = None) -> None:
    item.support = support
    item.support_score = None if score is None else round(float(score), 3)


async def check_answer(ctx: RunContext, draft: AnswerDraft) -> AnswerDraft:
    """Remove answer statements whose cited quotes are not in their passages (and failed
    calculations); mark every other statement as sourced or as the agent's claim. HHEM only marks.
    No model call is made."""
    started = time.monotonic()
    claims = ctx.claims
    bad_calcs, judged = calculate(ctx, draft)
    items = statements(draft)
    not_found = {st.key for st in items if not _quotes_found(claims, st.claims)}
    failed = bad_calcs | not_found
    kept = [st for st in items if st.key not in failed]
    mode = ctx.settings.answer_check
    missing = [f"{len(not_found)} with a quote not found"] if not_found else []
    if mode == "off":
        for st in kept:
            _mark(st.item, "not_checked")
        checked_by = ", ".join(["quotes only", *missing])
    else:
        notes: list[str] = []
        previous = {}
        for i, st in enumerate(items):
            st.hypothesis = _hypothesis(st, judged)
            previous[st.key] = (items[i - 1].hypothesis or items[i - 1].text) if i else ""
        copies = {st.key for st in kept if copied(st.body, [claims[c].quote for c in st.claims if c in claims])}
        by_code = {st.key for st in kept if not st.hypothesis}  # only a calculation: code has checked it
        to_check = [st for st in kept if st.key not in copies | by_code]
        for st in kept:
            if st.key in copies or st.key in by_code:
                _mark(st.item, "source")
        if copies:
            notes.append(f"{len(copies)} copied from quotes")
        if by_code - copies:
            notes.append(f"{len(by_code - copies)} calculations checked by code")
        checked_by = ", ".join([*notes, *missing])
        if to_check:
            try:
                scores = await _by_hhem(ctx, to_check, [previous[st.key] for st in to_check])
            except Exception as exc:
                logger.warning("answer check failed: %s", exc)
                scores = None
            if scores is None:
                ctx.emit("warning", f"The answer's meaning could not be checked against its sources ({mode} is not "
                         "available); its statements are shown as not checked")
                for st in to_check:
                    _mark(st.item, "not_checked")
                checked_by = ", ".join(["not checked", *notes, *missing])
            else:
                threshold = ctx.settings.hhem_threshold
                for st, score in zip(to_check, scores, strict=True):
                    _mark(st.item, "source" if score >= threshold else "agent_claim", score)
                checked_by = ", ".join([f"{mode} on {len(to_check)}", *notes, *missing])

    agent = [st for st in kept if st.item.support == "agent_claim"]
    ctx.stats.statements_checked = len(items)
    ctx.stats.statements_removed = len(failed)
    ctx.stats.statements_agent_claim = len(agent)
    ctx.stats.answer_check = checked_by
    ctx.stats.answer_check_seconds = round(time.monotonic() - started, 2)
    if agent:
        ctx.emit("checked", f"{len(agent)} of {len(items)} answer statements are shown as the agent's claim: "
                 "their quotes were found, but the meaning check did not find them supported")
    if failed:
        ctx.emit("checked", f"Removed {len(failed)} of {len(items)} answer statements: a cited quote was not found "
                 "in its passage, or a calculation failed")
        draft = remove(draft, failed, set(claims))
    return draft


async def _by_hhem(ctx: RunContext, items: list[Statement], previous: list[str]) -> list[float] | None:
    from .hhem import load_hhem

    s = ctx.settings
    model = await asyncio.to_thread(load_hhem, s.hhem_model, s.hhem_file, s.hhem_tokenizer)
    if model is None:
        return None
    pairs = [(premise(ctx, st, prev), st.hypothesis) for st, prev in zip(items, previous, strict=True)]
    scores = await asyncio.to_thread(model.score, pairs)
    for st, score in zip(items, scores, strict=True):
        logger.debug("hhem %.3f %s", score, st.hypothesis)
    return [float(score) for score in scores]


__all__ = ["NO_DIRECT_ANSWER", "check_answer", "copied", "quote_found", "statements", "support_marks"]
