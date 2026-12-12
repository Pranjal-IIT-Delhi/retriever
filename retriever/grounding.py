"""Check the written answer against the quotes it cites.

The writer may only cite verified facts, and code already removes items that cite none. That
still lets a sentence cite a real fact while saying something the fact does not support (a date
from memory, a cause, a comparison). So every answer statement is checked against the *quotes*
of the facts it cites, the text the reader sees in the evidence list.

Code checks only what code can check exactly; meaning is judged by a model:

- **Copied (free).** A statement that is a word-for-word copy of one of its quotes needs no
  check. This only skips a check; it never removes anything.
- **Calculations (code).** A number the writer asked code to work out (`calc`, see calc.py) is
  computed from the cited numbers and shown with how it was reached. A calculation that uses
  a number no cited quote gives, or that cannot be worked out, removes its statement. No model
  judges a calculated number: the result and its "(calculated: ...)" note are taken out of the
  statement before the meaning check sees it.
- **Meaning (`RETRIEVER_ANSWER_CHECK`).** Every other statement is scored by HHEM-2.1-Open
  (`hhem`, see hhem.py), a small local model, or MiniCheck (`minicheck`). The premise is the
  user's question, the statement's cited quotes and the statement before it; without the
  question and the previous statement, sentences like "It is 330 m tall" cannot be judged
  (RAGTruth, 2026-12-12: HHEM then removed 14% of supported sentences instead of 10%).
  No model call is made, and if the checker cannot run the answer is shown as not checked.

Statements that fail are removed, and the count is shown with the answer. If the direct answer
fails, the first statement that passed takes its place.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
import unicodedata
from dataclasses import dataclass

from .calc import CalcError, evaluate
from .context import RunContext
from .models import AnswerDraft, Cited, VerifiedClaim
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
        try:
            calc = evaluate(item.calc, quotes)
        except CalcError as exc:
            logger.info("calculation %r for %s failed: %s", item.calc, key, exc)
            item.calc = ""
            if PLACEHOLDER in text or field == "value":
                failed.add(key)
            continue
        if field == "value":  # a row of the numbers table: the value is the result
            item.value = calc.result
            item.label = f"{item.label} (calculated: {calc.shown})"
            judged[key] = ""  # the whole row is the calculation
        else:
            if PLACEHOLDER not in text:
                text = _mark_result(text, calc.result)
            judged[key] = without_calculation(text)
            item.text = f"{text.replace(PLACEHOLDER, calc.result).rstrip()} (calculated: {calc.shown})"
        item.calc = calc.shown
        ctx.stats.calculations += 1
    return failed, judged


# ---------------------------------------------------------------------------
# The check
# ---------------------------------------------------------------------------

def _source_text(claim: VerifiedClaim) -> str:
    label = (claim.title or claim.domain)[:80]
    return f"({label}) {claim.quote}" if label else claim.quote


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


async def check_answer(ctx: RunContext, draft: AnswerDraft) -> AnswerDraft:
    """Remove answer statements that their cited quotes do not support. No model call is made."""
    started = time.monotonic()
    claims = ctx.claims
    bad_calcs, judged = calculate(ctx, draft)
    mode = ctx.settings.answer_check
    if mode == "off":
        return remove(draft, bad_calcs, set(claims)) if bad_calcs else draft
    items = statements(draft)
    previous = {}
    for i, st in enumerate(items):
        st.hypothesis = _hypothesis(st, judged)
        previous[st.key] = (items[i - 1].hypothesis or items[i - 1].text) if i else ""
    copies = {st.key for st in items if copied(st.body, [claims[c].quote for c in st.claims if c in claims])}
    by_code = {st.key for st in items if not st.hypothesis}  # only a calculation: code has checked it
    to_check = [st for st in items if st.key not in bad_calcs | copies | by_code]
    notes = [f"{len(copies - bad_calcs)} copied from quotes"] if copies - bad_calcs else []
    if by_code - bad_calcs:
        notes.append(f"{len(by_code - bad_calcs)} calculations checked by code")
    failed: set[str] = set()
    checked_by = ", ".join(notes)
    if to_check:
        try:
            if mode == "hhem":
                verdicts = await _by_hhem(ctx, to_check, [previous[st.key] for st in to_check])
            else:
                verdicts = await _by_minicheck(ctx, to_check)
        except Exception as exc:
            logger.warning("answer check failed: %s", exc)
            verdicts = None
        if verdicts is None:
            ctx.emit("warning", f"The answer could not be checked against its sources ({mode} is not available); "
                     "it is shown unchecked")
            checked_by = ", ".join(["not checked", *notes])
        else:
            checked_by = ", ".join([f"{mode} on {len(to_check)}", *notes])
            failed = {st.key for st, ok in zip(to_check, verdicts, strict=True) if not ok}

    failed |= bad_calcs
    ctx.stats.statements_checked = len(items)
    ctx.stats.statements_removed = len(failed)
    ctx.stats.answer_check = checked_by
    ctx.stats.answer_check_seconds = round(time.monotonic() - started, 2)
    if failed:
        ctx.emit("checked", f"Removed {len(failed)} of {len(items)} answer statements not supported by their sources")
        draft = remove(draft, failed, set(claims))
    return draft


async def _by_hhem(ctx: RunContext, items: list[Statement], previous: list[str]) -> list[bool] | None:
    from .hhem import load_hhem

    s = ctx.settings
    model = await asyncio.to_thread(load_hhem, s.hhem_model, s.hhem_file, s.hhem_tokenizer)
    if model is None:
        return None
    pairs = [(premise(ctx, st, prev), st.hypothesis) for st, prev in zip(items, previous, strict=True)]
    scores = await asyncio.to_thread(model.score, pairs)
    for st, score in zip(items, scores, strict=True):
        logger.debug("hhem %.3f %s", score, st.hypothesis)
    return [score >= s.hhem_threshold for score in scores]


async def _by_minicheck(ctx: RunContext, items: list[Statement]) -> list[bool] | None:
    from .verify import _minicheck

    scorer = await asyncio.to_thread(_minicheck, ctx.settings.minicheck_model)
    if scorer is None:
        return None
    docs = ["\n".join(_source_text(ctx.claims[c]) for c in st.claims if c in ctx.claims) for st in items]
    _, probs, _, _ = await asyncio.to_thread(scorer.score, docs=docs, claims=[st.hypothesis for st in items])
    return [float(p) >= ctx.settings.support_threshold for p in probs]


__all__ = ["NO_DIRECT_ANSWER", "check_answer", "copied", "statements"]
