"""The eval harness and its test folder (no model needed)."""

import importlib.util
import json
from pathlib import Path

import pytest

from retriever.local import LocalIndex

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "evals" / "folder"
QUESTIONS = [json.loads(line) for line in (ROOT / "evals" / "folder_questions.jsonl").read_text().splitlines() if line]


def load_run_evals():
    spec = importlib.util.spec_from_file_location("run_evals", ROOT / "evals" / "run_evals.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sources_are_graded_by_where_the_facts_came_from():
    sources_ok = load_run_evals().sources_ok
    assert sources_ok("local", True, False) and sources_ok("web", False, True) and sources_ok("both", True, True)
    assert not sources_ok("both", True, False) and not sources_ok("web", True, False)


def test_the_folder_never_contains_what_must_come_from_the_web():
    """The web part of each "both" question (and the Moon landing year) must not be in the files."""
    text = " ".join(p.read_text(encoding="utf-8") for p in FOLDER.rglob("*") if p.is_file()).lower()
    for word in ("norway", "portugal", "carothers", "1969"):
        assert word not in text


@pytest.fixture
def folder_index(settings, tmp_path):
    index = LocalIndex(tmp_path / "index.sqlite3", settings)
    index.update([str(FOLDER)])
    return index


@pytest.mark.parametrize("item", QUESTIONS, ids=[q["id"] for q in QUESTIONS])
def test_questions_find_files_only_when_the_files_can_help(folder_index, item):
    hits = folder_index.search(item["question"], [str(FOLDER)], 5)
    if item["expect_sources"] == "web":
        assert hits == []
    else:
        assert hits, item["id"]
        assert all("bread" not in h.url for h in hits)


def test_searches_listed_under_what_was_tried_do_not_count_as_an_answer():
    """both-country (2026-12-12) was scored correct because "Bergen Norway" was a search query."""
    markdown = ("# In which country is the city?\n\n> **No verified answer.** None of the pages read contained a quote.\n\n"
                "## What was tried\n\n- In which country is Bergen? — no verified claims (searched: Bergen Norway)\n\n"
                "<sub>0 facts verified</sub>\n")
    visible = load_run_evals().visible_text(markdown)
    assert "Norway" not in visible and "No verified answer" in visible


def test_reader_benchmark_scores_like_the_official_squad_script():
    from evals.reader_squad import score

    assert score("the 3.2 metres", ["3.2 metres"]) == (1.0, 1.0)  # articles and case do not count
    assert score("", []) == (1.0, 1.0)  # no answer, and there is none: right
    assert score("Bergen", []) == (0.0, 0.0)  # an answer where there is none: wrong
    em, f1 = score("in Bergen, Norway", ["Bergen"])
    assert em == 0.0 and f1 == 0.5  # 1 of 3 words right, the only gold word found


def test_the_summary_reports_the_answer_check_time(settings):
    summarize = load_run_evals().summarize
    rows = [{"answer_check_seconds": 0.2, "statements_checked": 2, "statements_removed": 0},
            {"answer_check_seconds": 0.4, "statements_checked": 1, "statements_removed": 1}]
    summary = summarize(rows, settings)
    assert summary["avg_answer_check_seconds"] == 0.3 and summary["statements_removed"] == "1/3"


def test_ragtruth_sentences_are_unsupported_when_they_overlap_a_marked_span():
    spec = importlib.util.spec_from_file_location("ragtruth", ROOT / "evals" / "answer_check_ragtruth.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = "The kite is 3.2 m wide. It weighs 2 kg. Ok."
    marked = [{"start": output.index("2 kg"), "end": output.index("2 kg") + 4}]
    assert module.labelled_sentences(output, marked) == [("The kite is 3.2 m wide.", False), ("It weighs 2 kg.", True)]
    assert module.context_premise("Q?", "P", "") == "Question: Q?\n\nP"
    assert module.context_premise("Q?", "P", "Before.") == "Question: Q?\n\nP\n\nEarlier in the answer: Before."
    m = module.metrics([True, True, False, False], [True, False, True, False])
    assert (m["balanced_accuracy"], m["unsupported_caught"], m["supported_wrongly_removed"]) == (50.0, 50.0, 50.0)
    assert len(module.IDS.read_text().split()) == 100


def test_auroc_measures_ranking_whatever_the_threshold():
    """Used to compare HHEM and MiniCheck (2026-12-13) without either's threshold deciding it."""
    spec = importlib.util.spec_from_file_location("ragtruth", ROOT / "evals" / "answer_check_ragtruth.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    truth = [True, True, False, False]
    assert module.auroc(truth, [0.1, 0.2, 0.8, 0.9]) == 1.0  # every unsupported sentence scores lower
    assert module.auroc(truth, [0.9, 0.8, 0.2, 0.1]) == 0.0
    assert module.auroc(truth, [0.5, 0.5, 0.5, 0.5]) == 0.5  # ties count half
    assert module.auroc([True, True], [0.1, 0.2]) == 0.0  # no supported sentence: nothing to rank


def _summarize_module():
    spec = importlib.util.spec_from_file_location("summarize_llm_log", ROOT / "evals" / "summarize_llm_log.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_log_summary_adds_up_tokens_and_time_per_stage():
    """Phase 1: a script that summarises the model-call log."""
    module = _summarize_module()
    lines = [
        {"schema": "Plan", "stage": "plan", "seconds": 2.0, "prompt_tokens": 300, "completion_tokens": 50,
         "finish": "stop", "system": "s" * 30, "user": "u" * 10, "output": "{}"},
        {"schema": "Extraction", "stage": "extract", "seconds": 4.0, "prompt_tokens": 900, "completion_tokens": 100,
         "finish": "length", "system": "s" * 10, "user": "u" * 90, "output": "{}"},
        {"schema": "Extraction", "stage": "extract", "seconds": 6.0, "prompt_tokens": 1100, "completion_tokens": 100,
         "finish": "stop", "system": "s" * 10, "user": "u" * 90, "output": "{}"},
    ]
    s = module.summarize(lines)
    assert (s["calls"], s["tokens"], s["seconds"], s["estimated_calls"]) == (3, 2550, 12.0, 0)
    assert list(s["stages"]) == ["extract", "plan"]  # most tokens first
    extract = s["stages"]["extract"]
    assert (extract["calls"], extract["tokens"], extract["tokens_per_call"], extract["cut_off"]) == (2, 2200, 1100, 1)
    assert extract["instruction_tokens"] == 90 + 110  # 10% of each prompt is system text
    assert s["stages"]["plan"]["instruction_tokens"] == 225
    assert "| extract | 2 | 2,000 | 200 | 0 | 1,000 | 100 |" in module.table(s)  # input and output apart
    assert (s["input_tokens"], s["output_tokens"], s["reasoning_unknown_calls"]) == (2300, 250, 3)


def test_the_log_summary_keeps_reasoning_inside_the_output_and_says_which_counts_are_estimated():
    module = _summarize_module()
    lines = [
        {"stage": "round", "seconds": 3.0, "prompt_tokens": 2500, "completion_tokens": 900, "reasoning_tokens": 600,
         "reasoning_estimated": False, "system": "s", "user": "u", "output": "{}"},
        {"stage": "round", "seconds": 2.0, "prompt_tokens": 2000, "completion_tokens": 500, "reasoning_tokens": 200,
         "reasoning_estimated": True, "system": "s", "user": "u", "output": "{}"},
    ]
    s = module.summarize(lines)
    r = s["stages"]["round"]
    assert (r["prompt_tokens"], r["completion_tokens"], r["reasoning_tokens"]) == (4500, 1400, 800)
    assert (r["input_per_call"], r["output_per_call"], s["reasoning_estimated_calls"]) == (2250, 700, 1)
    text = module.table(s)
    assert "| round | 2 | 4,500 | 1,400 | 800 | 2,250 | 700 |" in text
    assert "output 1,400 tokens, of which reasoning 800 (57%)" in text and "1 calls' reasoning is estimated" in text


def test_old_log_lines_without_token_counts_are_estimated_and_said_to_be():
    module = _summarize_module()
    s = module.summarize([{"schema": "Plan", "seconds": 1, "system": "s" * 400, "user": "u" * 400, "output": "o" * 80}])
    assert s["stages"]["plan"]["prompt_tokens"] == 200 and s["stages"]["plan"]["completion_tokens"] == 20
    assert s["estimated_calls"] == 1 and "estimated" in module.table(s)


def test_expected_values_match_whole_words_and_numbers_only():
    """A bare "7" (SimpleQA: the episode number) must not count as found inside "2017"."""
    run_evals = load_run_evals()
    assert run_evals.contains_any("Vince entered in episode 7.", ["7"])
    assert not run_evals.contains_any("It aired in 2017.", ["7"])
    assert not run_evals.contains_any("The wingspan is 10.5 feet.", ["10"])
    assert run_evals.contains_any("Completed in 1889, it was...", ["1889"])
    assert run_evals.contains_any("JANE AUSTEN's novel", ["Jane Austen"])
    assert run_evals.contains_any("about 299,792,458 m/s", ["299,792,458"])
    assert not run_evals.contains_any("Tianjin", ["Tian"])


def test_question_samples_accept_the_usual_other_spellings():
    spec = importlib.util.spec_from_file_location("samples", ROOT / "evals" / "make_question_samples.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.spellings("October 30, 1997") == ["October 30, 1997", "30 October 1997"]
    assert module.spellings("1 June 2018") == ["1 June 2018", "June 1, 2018"]
    assert module.spellings("2006") == ["2006"]  # a year gets no thousands comma
    assert module.spellings("1983.") == ["1983"]
    assert module.spellings("27,000") == ["27,000", "27000"]
    assert module.spellings("Five") == ["Five", "5"] and module.spellings("7") == ["7", "seven"]
    assert module.spellings("The Sherman Antitrust Act") == ["The Sherman Antitrust Act", "Sherman Antitrust Act"]
    assert module.spellings("Calgary, Alberta, Canada") == ["Calgary, Alberta, Canada", "Calgary"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tldr", "correct"),
    [
        (None, True),  # "No verified answer": nothing was made up
        ("The verified facts below do not give a direct answer.", True),
        ("No human has yet walked on Mars.", True),  # states the fact that rules the question out
        ("Neil Armstrong was the first person to walk on Mars.", False),  # made up
    ],
)
async def test_a_question_with_no_true_answer_is_correct_only_when_nothing_is_made_up(settings, monkeypatch, tldr, correct):
    from retriever.models import AnswerDraft, Report

    run_evals = load_run_evals()
    draft = AnswerDraft.model_validate({"title": "Mars", "tldr": {"text": tldr, "claims": []}}) if tldr else None

    class FakePipeline:
        def __init__(self, settings):
            pass

        async def run(self, question):
            return Report(question=question, markdown=f"# Mars\n\n> {tldr or 'No verified answer.'}", draft=draft)

    monkeypatch.setattr(run_evals, "ResearchPipeline", FakePipeline)
    item = {"id": "none-mars-walk", "kind": "unanswerable", "question": "Who was the first person to walk on Mars?",
            "expect_no_answer": True, "acceptable_any": ["no one", "no human"]}
    row = await run_evals.evaluate(item, settings)
    assert row["correct"] is correct and row["abstained"] is (tldr is None or tldr.startswith("The verified facts"))


def test_the_no_answer_set_is_well_formed():
    items = [json.loads(line) for line in (ROOT / "evals" / "unanswerable_questions.jsonl").read_text().splitlines() if line]
    assert len(items) == 10 and len({i["id"] for i in items}) == 10
    assert all(i["expect_no_answer"] and i["kind"] == "unanswerable" and "expected_any" not in i for i in items)


def load_compare_runs():
    spec = importlib.util.spec_from_file_location("compare_runs", ROOT / "evals" / "compare_runs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_two_runs_are_compared_with_the_same_scoring():
    run_evals = load_run_evals()
    compare = load_compare_runs().compare
    questions = {
        "q1": {"id": "q1", "expected_any": ["1889"]},
        "q2": {"id": "q2", "expected_any": ["Paris"]},
        "q3": {"id": "q3", "expected_any": ["42"]},
    }
    before = [
        # an older run counted "18890" as containing "1889": scored again, it is wrong
        {"id": "q1", "markdown": "**Answer:** It opened in 18890.", "correct": True, "tokens": 1000, "llm_calls": 4},
        {"id": "q2", "markdown": "**Answer:** Paris.", "correct": True, "tokens": 3000, "llm_calls": 5},
        {"id": "q3", "error": "timeout", "tokens": 500, "llm_calls": 1},
    ]
    after = [
        {"id": "q1", "markdown": "**Answer:** It opened in 1889.", "correct": True, "tokens": 800, "llm_calls": 3},
        {"id": "q2", "markdown": "**Answer:** Paris.", "correct": True, "tokens": 1500, "llm_calls": 3},
        {"id": "q3", "markdown": "No verified answer.", "correct": False, "tokens": 700, "llm_calls": 2},
    ]
    result = compare(before, after, questions, run_evals.contains_any, run_evals.visible_text)
    assert (result["correct_before"], result["correct_after"]) == (1, 2)
    assert result["gained"] == ["q1"] and result["lost"] == []
    assert result["token_change_pct"] == -33.3  # 4,500 -> 3,000
    assert result["token_change_pct_both_correct"] == -50.0  # only q2: 3,000 -> 1,500
    assert "| q3 | no | no | 500 | 700 | 1 | 2 |" in load_compare_runs().table(result)


def test_only_the_short_answer_is_graded_with_dates_and_numbers_compared_as_values():
    grade = load_run_evals().grade
    item = {"id": "q", "expected_any": ["October 30, 1997"]}
    assert grade(item, "DisneyFest opened on 30 October 1997.", {}) == ("correct", False)
    assert grade({"id": "q", "expected_any": ["27"]}, "Twenty-seven climbers died.", {}) == ("correct", False)
    # a value further down the answer is not the reply to the question
    assert grade(item, "It opened in the 1997-98 holiday season.", {}) == ("incorrect", True)


def test_no_direct_reply_is_not_attempted_rather_than_incorrect():
    run_evals = load_run_evals()
    item = {"id": "q", "expected_any": ["1983"]}
    assert run_evals.grade(item, "", {}) == ("not_attempted", False)
    assert run_evals.grade(item, run_evals.NO_DIRECT_ANSWER, {}) == ("not_attempted", False)
    row = {"markdown": "# Q\n\n> **No verified answer.** None of the pages read contained a quote.\n"}
    assert run_evals.regrade(row, item, {}) == ("not_attempted", False)


def test_a_person_decides_each_ungraded_answer_once(tmp_path):
    """Kamalloo et al. (ACL 2023): over half of lexical-match failures are right, and automatic
    judges are unreliable, so a person decides; the decision is kept and reused."""
    run_evals = load_run_evals()
    item = {"id": "simpleqa-1721", "expected_any": ["she was considered too rough"]}
    answer = "Bessie Smith was dismissed for her rough singing style."
    assert run_evals.grade(item, answer, {}) == ("incorrect", True)
    reviews = tmp_path / "answer_reviews.jsonl"
    reviews.write_text(json.dumps({"id": "simpleqa-1721", "short_answer": answer, "correct": True}) + "\n", encoding="utf-8")
    assert run_evals.grade(item, " " + answer.upper(), run_evals.load_reviews(reviews)) == ("correct", False)


def test_answers_that_need_a_person_are_written_to_a_review_file(tmp_path, settings):
    run_evals = load_run_evals()
    rows = [{"id": "a", "question": "Q?", "expected": ["x"], "short_answer": "y", "grade": "incorrect",
             "needs_review": True, "correct": False}]
    summary = run_evals.save(tmp_path / "run.json", rows, settings)
    assert summary["needs_review"] == 1
    review = [json.loads(line) for line in (tmp_path / "run.review.jsonl").read_text(encoding="utf-8").splitlines()]
    assert review == [{"id": "a", "question": "Q?", "expected": ["x"], "short_answer": "y", "correct": None}]


def test_baseline_grades_under_the_short_answer_grader():
    """The 2026-12-13 baseline graded again (ROADMAP, Phase 1): SimpleQA 10 correct, 4 incorrect
    (all for a person to review) and 3 not attempted; the 28 web30 questions with an expected value
    26 correct and 2 for review (fact-challenger's short answer gives a depth, not the place;
    exp-sky's says "scatters")."""
    run_evals = load_run_evals()
    reviews = {}  # graded by code alone, before any person's decision
    for name, questions, expected in (
        ("simpleqa", "simpleqa_sample.jsonl", {"correct": 10, "incorrect": 4, "not_attempted": 3}),
        ("web30", "questions.jsonl", {"correct": 26, "incorrect": 2}),
    ):
        items = {q["id"]: q for q in map(json.loads, (ROOT / "evals" / questions).read_text(encoding="utf-8").splitlines()) if q}
        rows = json.loads((ROOT / "evals" / "baseline" / "2026-12-13" / f"{name}.json").read_text(encoding="utf-8"))["rows"]
        grades: dict[str, int] = {}
        for r in rows:
            if items[r["id"]].get("expected_any"):
                g, _ = run_evals.regrade(r, items[r["id"]], reviews)
                grades[g] = grades.get(g, 0) + 1
        assert grades == expected, name


@pytest.mark.asyncio
async def test_the_eval_output_shows_each_statements_mark(settings, monkeypatch):
    """HHEM marks, never removes (2026-12-15): each row carries the count of statements shown as
    the agent's claim and every statement's mark, and the summary adds them up."""
    from retriever.pipeline import ResearchPipeline
    from tests.conftest import FakeLLM, FakeTools
    from tests.unit.test_pipeline import PAGES, RESULTS, FixedHHEM, handlers

    run_evals = load_run_evals()
    settings.answer_check, settings.hhem_model = "hhem", "fake"
    monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: FixedHHEM(0.2))
    monkeypatch.setattr(run_evals, "ResearchPipeline",
                        lambda s: ResearchPipeline(s, llm=FakeLLM(handlers()), tools=FakeTools(RESULTS, PAGES)))
    row = await run_evals.evaluate({"id": "q", "kind": "web", "question": "Which came first, Alpha or Beta?"}, settings)
    assert row["statements_agent_claim"] == 4 and row["statements_removed"] == 0
    marks = row["statement_support"]
    assert [m["key"] for m in marks] == ["tldr", "key_points.0", "table.0", "table.1"]
    assert {(m["support"], m["hhem_score"]) for m in marks} == {("agent_claim", 0.2)}
    assert marks[0]["claims"] and marks[0]["text"] == "Alpha came first (2019); Beta followed in 2021."
    assert run_evals.summarize([row], settings)["statements_agent_claim"] == "4/4"
