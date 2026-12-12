"""Assumptions about answers to web questions (evals/questions.jsonl), from ROADMAP.md.

Each test is one measured claim. A pass means the latest results still back it; a failure flags
it, and the message shows the measured value and the results file.
"""

from __future__ import annotations

import re

import pytest

from retriever.grounding import new_words, unsupported_numbers

pytestmark = pytest.mark.assumption


def share(part: int, whole: int) -> float:
    return part / whole if whole else 0.0


def test_no_question_ends_in_an_error(facts):
    """Every question gets an answer or an honest "not found", never a crash or a failed call."""
    failed = {r["id"]: r["error"][:120] for r in facts.rows if "error" in r}
    assert not failed, f"{facts}: {failed}"


def test_answers_are_correct(facts):
    """Phase 1 (2026-12-11, gpt-oss-120b, quick): 28 of 28 correct. Assumed: at least 90%."""
    graded = [r for r in facts.ok if isinstance(r.get("correct"), bool)]
    wrong = [r["id"] for r in graded if not r["correct"]]
    assert graded and share(len(graded) - len(wrong), len(graded)) >= 0.9, f"{facts}: wrong: {wrong}"


def test_readers_understand_the_answers(facts):
    """A reader given only the answer states the expected value: 27 of 27. Assumed: at least 90%."""
    graded = [r for r in facts.ok if isinstance(r.get("understood"), bool)]
    missed = [r["id"] for r in graded if not r["understood"]]
    assert graded and share(len(graded) - len(missed), len(graded)) >= 0.9, f"{facts}: not understood: {missed}"


def test_quotes_hold_up(facts):
    """Verified claims / extracted claims: 0.903. Assumed: at least 0.85."""
    ratios = [r["verified_ratio"] for r in facts.ok if r.get("verified_ratio") is not None]
    mean = sum(ratios) / len(ratios) if ratios else 0
    assert mean >= 0.85, f"{facts}: verified ratio {mean:.3f}"


def quick_only(facts) -> None:
    if facts.summary.get("depth") != "quick":
        pytest.skip(f"{facts} is not at quick depth; these limits are for quick")


def test_a_quick_answer_costs_under_6800_tokens(facts):
    """Phase 1: ~6,232 tokens per question (from 8,012), plus at most 400 for the answer check.
    Assumed: an average of at most 6,800."""
    quick_only(facts)
    tokens = [r["tokens"] for r in facts.ok if r.get("tokens")]
    mean = sum(tokens) / len(tokens)
    assert mean <= 6800, f"{facts}: {mean:,.0f} tokens per question"


def test_a_quick_answer_takes_at_most_4_model_calls(facts):
    """Phase 1: 3.0 calls per question; the answer check adds at most one. Assumed: at most 4."""
    quick_only(facts)
    calls = [r["llm_calls"] for r in facts.ok if r.get("llm_calls")]
    mean = sum(calls) / len(calls)
    assert mean <= 4, f"{facts}: {mean:.1f} calls per question"


def test_a_quick_answer_takes_under_a_minute(facts):
    """Phase 1: ~40 s per question on Groq. Assumed: under 60 s on average."""
    quick_only(facts)
    seconds = [r["seconds"] for r in facts.ok if r.get("seconds")]
    mean = sum(seconds) / len(seconds)
    assert mean < 60, f"{facts}: {mean:.0f} s per question"


def test_the_answer_check_costs_at_most_400_tokens(facts):
    """Phase 1b: validation must stay under 200-400 tokens per question (decided 2026-12-11).
    Needs results with `answer_check_tokens` (recorded since 2026-12-12)."""
    used = [r["answer_check_tokens"] for r in facts.ok if "answer_check_tokens" in r]
    if not used:
        pytest.skip(f"{facts} predates answer_check_tokens; run the evals again")
    mean = sum(used) / len(used)
    assert mean <= 400, f"{facts}: the answer check used {mean:,.0f} tokens per question"


def test_the_answer_check_removes_few_statements(facts):
    """Phase 1b: the number check flagged 6 of 198 statements (3%). If the check removes much
    more, either the writer invents more or the check is too strict. Assumed: at most 10%."""
    checked = sum(r.get("statements_checked") or 0 for r in facts.ok)
    removed = sum(r.get("statements_removed") or 0 for r in facts.ok)
    if not checked:
        pytest.skip(f"{facts} predates the answer check")
    assert share(removed, checked) <= 0.10, f"{facts}: removed {removed} of {checked} statements"


# --- the free checks, measured on the answers as shown -----------------------------------


_EVIDENCE = re.compile(r"^(\d+)\. “(.*?)” — \[(.*?)\]", re.MULTILINE)
_CITE = re.compile(r"\[\[(\d+)\]\]")


def cited_statements(markdown: str) -> list[tuple[str, list[str]]]:
    """(statement, cited quotes) for every line of an answer that cites evidence."""
    evidence = {m.group(1): f"({m.group(3)[:80]}) {m.group(2)}" for m in _EVIDENCE.finditer(markdown)}
    out = []
    for line in markdown.splitlines():
        ids = _CITE.findall(line)
        if not ids or _EVIDENCE.match(line):
            continue
        text = re.sub(r"\[\[\d+\]\]\([^)]*\)", "", line)
        text = re.sub(r"_\(\d+ sources?\)_", "", text)
        text = re.sub(r"[*>|#-]", " ", text).strip()
        out.append((text, [evidence.get(i, "") for i in ids]))
    return out


def free_check_counts(facts) -> tuple[int, int, int, int]:
    """(statements, flagged by numbers, settled by words, questions needing no model call)."""
    total = numbers = settled = no_call = 0
    for row in facts.ok:
        markdown = row.get("markdown") or ""
        question = markdown.splitlines()[0] if markdown else ""
        unsettled = 0
        for text, quotes in cited_statements(markdown):
            total += 1
            if unsupported_numbers(text, quotes, [question]):
                numbers += 1
            elif new_words(text, quotes, [question]):
                unsettled += 1
            else:
                settled += 1
        no_call += unsettled == 0
    return total, numbers, settled, no_call


def test_the_word_check_settles_a_fifth_of_statements(facts):
    """Phase 1b: the free word check settled 47 of 198 statements (24%) with no model call.
    Assumed: at least 20%."""
    total, _, settled, _ = free_check_counts(facts)
    if not total:
        pytest.skip(f"{facts}: no cited statements found (answer format changed?)")
    assert share(settled, total) >= 0.20, f"{facts}: words settled {settled} of {total}"


def test_the_number_check_flags_few_shown_statements(facts):
    """After the answer check, statements shown should rarely have numbers their quotes lack.
    Assumed: at most 3% (Phase 1b found 6 of 198 before the check removed them)."""
    total, numbers, _, _ = free_check_counts(facts)
    if not total:
        pytest.skip(f"{facts}: no cited statements found (answer format changed?)")
    assert share(numbers, total) <= 0.03, f"{facts}: {numbers} of {total} shown statements have unquoted numbers"


# --- against an older version (--baseline FILE) ---------------------------------------


def test_phase1_saves_30_percent_of_tokens(facts, baseline):
    """Phase 1 goal: at least 30% fewer tokens than before Phase 1 (commit 8389a80), on the same
    questions and depth, without losing correct answers. Pass that commit's results as --baseline."""
    shared = {r["id"] for r in facts.ok} & {r["id"] for r in baseline.ok}
    assert shared, f"{facts} and {baseline} share no questions"
    now = sum(facts.row(i)["tokens"] for i in shared) / len(shared)
    before = sum(baseline.row(i)["tokens"] for i in shared) / len(shared)
    lost = [i for i in shared if baseline.row(i).get("correct") and not facts.row(i).get("correct")]
    assert now <= 0.7 * before, f"{now:,.0f} tokens per question now vs {before:,.0f} in {baseline}"
    assert not lost, f"correct in {baseline}, wrong now: {lost}"
