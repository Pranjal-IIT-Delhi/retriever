"""The answer matcher and the loss trace (evals/answer_match.py, evals/trace_losses.py): no model,
no network."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EVALS = ROOT / "evals"
BASELINE = EVALS / "baseline" / "2026-12-13"


def load(name: str):
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location(name, EVALS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def am():
    return load("answer_match")


@pytest.fixture(scope="module")
def tl():
    return load("trace_losses")


@pytest.mark.parametrize("text", ["on 30 October 1997", "Oct. 30, 1997 it opened", "the 30th of October 1997", "1997-10-30"])
def test_one_date_written_several_ways_is_equivalent(am, text):
    assert am.match(text, ["October 30, 1997"]) in ("exact", "equivalent")


def test_a_date_without_its_year_is_only_partial(am):
    """simpleqa-2324: the passage said "open ... on Oct. 30" with no year."""
    assert am.match("set to open near Singapore on Oct. 30; it is expected", ["October 30, 1997"]) == "partial"
    assert am.match("on 30 October 1998", ["October 30, 1997"]) is None


def test_a_date_asked_without_a_year_matches_any_year(am):
    assert am.match("Palma was born on January 7, 1978.", ["7 January"]) == "equivalent"


def test_numbers_compare_as_values_not_inside_other_numbers(am):
    assert am.match("299 792 458 m/s", ["299,792,458"]) in ("exact", "equivalent")
    assert am.match("in 2017", ["7"]) is None
    assert am.match("10.5 percent", ["10"]) is None


def test_names_need_an_exact_match_to_grade(am):
    assert am.states("Mohammad Nawaz Khokhar was elected", ["Mohammad Nawaz Khokhar"])
    assert am.match("Nawaz Khokhar was elected", ["Mohammad Nawaz Khokhar"]) == "partial"
    assert not am.states("Nawaz Khokhar was elected", ["Mohammad Nawaz Khokhar"])
    assert am.states("Nawaz Khokhar was elected", ["Mohammad Nawaz Khokhar"], aliases=["Nawaz Khokhar"])


def test_meaning_is_not_judged_by_code(am):
    """simpleqa-1721: a paraphrase is left to a person (rule 3), never matched by word overlap."""
    assert not am.states("dismissed for her rough singing style", ["she was considered too rough"])


def test_short_answer_is_the_first_bold_quote_that_is_not_a_note(tl):
    md = "# T\n\n> **Note:** Only one source says this.\n\n> **It opened on 30 October 1997.** [[1]](x)\n"
    assert tl.short_answer(md) == "It opened on 30 October 1997."


def test_trace_names_the_last_stage_that_held_the_answer(tl):
    question = "When did it open?"
    log = [
        {"stage": "plan", "user": f"QUESTION:\n{question}\n\nQUICK SEARCH RESULTS (titles and snippets):\n- A: opened on October 30, 1997",
         "output": json.dumps({"sub_questions": [{"id": "S1", "search_queries": ["opening date"]}]})},
        {"stage": "extract", "user": f"OVERALL QUESTION: {question}\nSUB-QUESTION: x\n\nPASSAGES:\n[P1] (from A)\nIt opened on Oct. 30.",
         "output": json.dumps({"claims": [], "missing": "the date"})},
    ]
    results = {"rows": [{"id": "q1", "correct": False, "markdown": "# T\n\n> **No verified answer.** None.\n"}]}
    rows = tl.trace(results, log, {"q1": {"id": "q1", "question": question, "expected_any": ["October 30, 1997"]}})
    assert rows[0]["stages"] == {"search": "exact", "passages": "partial", "extracted": None, "verified": None, "answer": None}
    assert rows[0]["last_stage_with_answer"] == "search"
    assert rows[0]["queries"] == ["opening date"]


def test_baseline_losses_have_the_causes_recorded_in_the_roadmap(tl):
    """The 2026-12-13 SimpleQA baseline (docs/history.md, working notes, Phase 6, step 1): of the 7 wrong answers, 2 had
    the answer in the quick search results only (2324, 841), 3 never had it at any logged stage
    (2904, 1715, 2596), and 2 had it among the verified facts (411, 1721)."""
    results = json.loads((BASELINE / "simpleqa.json").read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in tl.read_jsonl(EVALS / "simpleqa_sample.jsonl")}
    rows = {r["id"]: r for r in tl.trace(results, tl.read_jsonl(BASELINE / "simpleqa.llm.jsonl.gz"), questions)}
    last = {i: r["last_stage_with_answer"] for i, r in rows.items()}
    assert last == {
        "simpleqa-2324": "search", "simpleqa-841": "search",
        "simpleqa-2904": None, "simpleqa-1715": None, "simpleqa-2596": None,
        "simpleqa-411": "verified", "simpleqa-1721": "verified",
    }


def test_a_full_date_states_a_month_and_year_answer(am):
    """simpleqa-464: the passage said "entry into force on March 15, 2012"; the answer is "March 2012"."""
    assert am.states("entry into force on March 15, 2012", ["March 2012"])
    assert am.states("in force from 15 March 2012", ["March 2012"])
    assert am.states("signed 2012-03-15", ["March 2012"])
    assert not am.states("entry into force on March 15, 2013", ["March 2012"])
    assert not am.states("in April 2012", ["March 2012"])


def test_an_age_is_not_another_quantity(am):
    """simpleqa-2876: "the ten year old Kunihiko" does not state that he wrote 10 papers."""
    assert not am.states("the ten year old Kunihiko read the book", ["10"])
    assert not am.states("a 10-year-old boy", ["10"])
    assert not am.states("when he was aged 10", ["10"])
    assert am.states("he wrote ten papers on the subject", ["10"])
    assert am.states("10 papers in all", ["10"])
    assert am.states("she was 10 years old", ["10 years old"])


def test_a_full_date_answer_still_needs_its_day(am):
    """gen-056: "2. April 2007" (written the German way) is a day, not a month-year answer."""
    assert not am.states("construction began in April 2007", ["2. April 2007"])
    assert not am.states("in December 1967 the surgeons", ["third of December 1967"])


def test_a_value_starting_with_a_symbol_matches_after_a_word(am):
    """gen-072 (2026-12-20): "UTC+5:45" states "+5:45"; words still need their boundaries."""
    assert am.states("It stays on UTC+5:45 all year.", ["+5:45"])
    assert am.states("Standard time | UTC+5:45 |", ["+5:45"])
    assert not am.states("It stays on UTC+5:450 all year.", ["+5:45"])
    assert not am.states("Scotland", ["Scot"])
