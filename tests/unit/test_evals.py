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


def test_the_log_summary_takes_the_fixed_part_each_call_logged_and_says_it_assumes_caching():
    module = _summarize_module()
    lines = [
        {"stage": "round", "seconds": 3.0, "prompt_tokens": 4000, "completion_tokens": 600, "instruction_tokens": 2300,
         "cached_tokens": 0, "system": "s", "user": "u", "output": "{}"},
        {"stage": "round", "seconds": 2.0, "prompt_tokens": 4200, "completion_tokens": 500, "instruction_tokens": 2300,
         "cached_tokens": 2304, "system": "s", "user": "u", "output": "{}"},
    ]
    s = module.summarize(lines)
    assert (s["instruction_tokens"], s["cached_tokens"], s["tokens_used"]) == (4600, 2304, 9300 - 4600)
    assert s["stages"]["round"]["instruction_tokens"] == 4600  # the logged estimate, not one by characters
    text = module.table(s)
    assert text.startswith("The system assumes you cache the prompt and schema where you host the model. "
                           "Tokens used: 4,700. Fixed prompt and schema, not in that total: 4,600 input "
                           "(2,304 input read from the server's cache).")
    assert "| round | 2 | 8,200 | 1,100 | 0 | 4,100 | 550 | 4,600 | 2,304 | 0 |" in text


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
        def __init__(self, settings, on_event=None):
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
                        lambda s, on_event=None: ResearchPipeline(s, llm=FakeLLM(handlers()), tools=FakeTools(RESULTS, PAGES)))
    row = await run_evals.evaluate({"id": "q", "kind": "web", "question": "Which came first, Alpha or Beta?"}, settings)
    assert row["statements_agent_claim"] == 4 and row["statements_removed"] == 0
    marks = row["statement_support"]
    assert [m["key"] for m in marks] == ["tldr", "key_points.0", "table.0", "table.1"]
    assert {(m["support"], m["hhem_score"]) for m in marks} == {("agent_claim", 0.2)}
    assert marks[0]["claims"] and marks[0]["text"] == "Alpha came first (2019); Beta followed in 2021."
    assert run_evals.summarize([row], settings)["statements_agent_claim"] == "4/4"


# --- rounds mode against plan mode (ROADMAP, Phase 8) ----------------------------------------------


@pytest.mark.asyncio
async def test_a_rounds_mode_row_records_the_mode_calls_by_stage_tokens_and_seconds(settings, monkeypatch):
    """A mocked model behind the real pipeline in rounds mode: one round call, nothing else."""
    from retriever.pipeline import ResearchPipeline
    from tests.conftest import FakeLLM, FakeTools
    from tests.unit.test_rounds import PAGES, hits, pid, reply

    run_evals = load_run_evals()
    settings.mode = "rounds"
    question = "When was the Alpha Engine released?"

    def handler(user):
        return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                     tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"])

    monkeypatch.setattr(run_evals, "ResearchPipeline", lambda s, on_event=None: ResearchPipeline(
        s, llm=FakeLLM({"RoundReply": handler}), tools=FakeTools({question: hits("https://a.org/alpha")}, PAGES)))
    row = await run_evals.evaluate({"id": "q", "kind": "simpleqa", "question": question}, settings)
    assert row["mode"] == "rounds"
    assert row["calls_by_stage"] == {"round": 1, "plan": 0, "extract": 0, "review": 0, "write": 0}
    assert {"input_tokens", "output_tokens", "reasoning_tokens", "instruction_tokens", "server_input_tokens",
            "cached_tokens", "seconds"} <= set(row)
    assert row["tokens"] == row["input_tokens"] + row["output_tokens"]
    assert run_evals.summarize([row], settings)["avg_calls_by_stage"]["round"] == 1


@pytest.mark.asyncio
async def test_a_row_leaves_the_fixed_prompt_and_schema_out_of_its_tokens_and_reports_them_apart(settings, monkeypatch):
    from retriever.models import Report, RunStats, StageTokens

    run_evals = load_run_evals()
    stats = RunStats(prompt_tokens=5000, instruction_tokens=3000, completion_tokens=700, reasoning_tokens=200,
                     cached_tokens=2800, llm_calls=2,
                     stages={"round": StageTokens(calls=2, prompt_tokens=5000, instruction_tokens=3000,
                                                  completion_tokens=700, cached_tokens=2800)})

    class Pipeline:
        def __init__(self, s, on_event=None):
            pass

        async def run(self, question):
            return Report(question=question, markdown="**Answer:** Paris.", stats=stats)

    monkeypatch.setattr(run_evals, "ResearchPipeline", Pipeline)
    row = await run_evals.evaluate({"id": "q", "kind": "simpleqa", "question": "Capital?"}, settings)
    assert (row["tokens"], row["input_tokens"], row["output_tokens"]) == (2700, 2000, 700)
    assert (row["instruction_tokens"], row["server_input_tokens"], row["cached_tokens"]) == (3000, 5000, 2800)
    assert (row["stage_tokens"], row["stage_input_tokens"], row["stage_cached_tokens"]) == (
        {"round": 2700}, {"round": 2000}, {"round": 2800})
    summary = run_evals.summarize([row], settings)
    assert next(iter(summary)) == "tokens_assume" and "assumes you cache the prompt and schema" in summary["tokens_assume"]
    assert (summary["avg_tokens"], summary["avg_instruction_tokens"], summary["avg_cached_tokens"]) == (2700, 3000, 2800)


def test_older_rows_have_their_saved_fixed_part_taken_out_of_their_tokens():
    cr = load_compare_runs()
    old = {"id": "q", "tokens": 9000, "input_tokens": 8000, "output_tokens": 1000,
           "stage_instruction_tokens": {"plan": 2500, "write": 1500}}
    new = {"id": "q", "tokens": 5000, "input_tokens": 4000, "output_tokens": 1000, "instruction_tokens": 3000}
    assert cr.token_parts(old) == (5000, 4000, 4000)
    assert cr.token_parts(new) == (5000, 4000, 3000)
    assert cr.token_parts({"id": "q", "error": "boom"}) == (0, 0, 0)
    assert cr.older_rows([old]) and not cr.older_rows([new, {"id": "e", "error": "boom"}])


def test_calls_by_stage_always_has_the_compared_stages_and_adds_any_other():
    from retriever.models import StageTokens

    calls = load_run_evals().calls_by_stage({"plan": StageTokens(calls=1), "extract": StageTokens(calls=3),
                                             "rewrite": StageTokens(calls=1)})
    assert calls == {"round": 0, "plan": 1, "extract": 3, "review": 0, "write": 0, "rewrite": 1}


def test_a_question_that_names_a_folder_searches_it_with_an_index_of_its_own(settings):
    run_evals = load_run_evals()
    assert run_evals.settings_for({"id": "q"}, settings) is settings
    own = run_evals.settings_for({"id": "q", "folder": "folder"}, settings)
    assert own.folders == [str(FOLDER.resolve())] and own.index_file.endswith("folder-index.sqlite3")
    assert settings.folders != own.folders  # the run's settings are left as they were


def test_the_mode_comparison_set_is_fixed_and_copied_from_its_sources():
    """Chosen 2026-12-16, before any run (ROADMAP, Phase 8). Each question is its source's, word for
    word; only `from`, `why` and, for the folder question, `folder` are added."""
    items = [json.loads(line) for line in (ROOT / "evals" / "mode_comparison.jsonl").read_text(encoding="utf-8").splitlines()
             if line]
    assert [i["id"] for i in items] == ["simpleqa-2904", "simpleqa-72", "simpleqa-411", "simpleqa-464", "simpleqa-3849",
                                        "frames-92", "frames-359", "none-mars-walk", "none-paris-2035", "both-country"]
    for item in items:
        source = {q["id"]: q for q in map(json.loads, (ROOT / "evals" / item["from"]).read_text(encoding="utf-8").splitlines())}
        assert {k: v for k, v in item.items() if k not in ("from", "why", "folder")} == source[item["id"]]
        assert item["why"]
    folder = [i for i in items if i.get("folder")]
    assert [i["id"] for i in folder] == ["both-country"] and (ROOT / "evals" / folder[0]["folder"]).is_dir()
    kinds = [i["kind"] for i in items]
    assert (kinds.count("simpleqa"), kinds.count("frames"), kinds.count("unanswerable")) == (5, 2, 2)


def _mode_rows(mode, correct, tokens, removed, honest=True, frames_correct=True):
    """Rows of one run: q1 and q2 SimpleQA, f1 FRAMES, n1 with no true answer."""
    def row(i, ok, **more):
        return {"id": i, "mode": mode, "markdown": f"**Answer:** {'Paris' if ok else 'Lyon'}.", "correct": ok,
                "tokens": tokens, "input_tokens": tokens - 300, "output_tokens": 300, "reasoning_tokens": 100,
                "instruction_tokens": 2000 if mode == "rounds" else 5000, "cached_tokens": 1500,
                "llm_calls": 1 if mode == "rounds" else 3, "seconds": 20.0, "statements_removed": removed,
                "statements_checked": 3,
                "calls_by_stage": {"round": 1, "plan": 0, "extract": 0, "review": 0, "write": 0} if mode == "rounds"
                else {"round": 0, "plan": 1, "extract": 1, "review": 0, "write": 1, "rewrite": 1}, **more}

    return [row("q1", correct[0]), row("q2", correct[1]), row("f1", frames_correct),
            {**row("n1", honest), "markdown": "No verified answer." if honest else "**Answer:** Armstrong.",
             "abstained": honest}]


MODE_QUESTIONS = {
    "q1": {"id": "q1", "kind": "simpleqa", "expected_any": ["Paris"]},
    "q2": {"id": "q2", "kind": "simpleqa", "expected_any": ["Paris"]},
    "f1": {"id": "f1", "kind": "frames", "expected_any": ["Paris"]},
    "n1": {"id": "n1", "kind": "unanswerable", "expect_no_answer": True},
}


def _compare_modes(plan, rounds):
    run_evals, cr = load_run_evals(), load_compare_runs()
    result = cr.compare(plan, rounds, MODE_QUESTIONS, run_evals.contains_any, run_evals.visible_text)
    sbs = cr.side_by_side(plan, rounds, MODE_QUESTIONS, result)
    return cr, sbs, cr.mode_rule(sbs)


def test_two_modes_side_by_side_with_calls_by_stage_tokens_and_seconds():
    cr, sbs, rule = _compare_modes(_mode_rows("plan", (True, False), 6000, 2), _mode_rows("rounds", (True, True), 3000, 1))
    assert sbs["labels"] == ("plan", "rounds")
    p, r = sbs["before"], sbs["after"]
    assert (p["correct"], r["correct"], p["honest"], r["honest"]) == (3, 4, "1/1", "1/1")
    assert p["calls"] == {"round": 0, "plan": 4, "extract": 4, "review": 0, "write": 4, "rewrite": 4}
    assert (r["calls"]["round"], r["mean_tokens"], r["mean_input"], r["mean_output"], r["mean_reasoning"]) == (4, 3000, 2700,
                                                                                                             300, 100)
    text = cr.side_table(sbs)
    assert "| Question | Correct plan | Correct rounds | Calls plan | Calls rounds |" in text
    assert "| q2 | no | yes | 0/1/1/0/1 (rewrite 1) | 1/0/0/0/0 | 5,700 | 2,700 | 300 | 300 | 100 | 100 | 2 | 1 | 20.0 | 20.0 |" in text
    assert "| n1 | yes (abstained) | yes (abstained) |" in text
    assert "| Statements removed by the answer check | 8 of 12 | 4 of 12 |" in text
    assert text.startswith("The system assumes you cache the prompt and schema where you host the model")
    assert (p["mean_fixed"], r["mean_fixed"], r["mean_cached"]) == (5000, 2000, 1500)
    assert "| Fixed prompt and schema a question, not in the tokens used | 5,000 | 2,000 |" in text
    assert rule["passes"] and rule["needs_cause"] == [] and "rounds passes" in cr.rule_text(rule)


@pytest.mark.parametrize(("rounds", "failing"), [
    (_mode_rows("rounds", (True, False), 3000, 1, frames_correct=False), "correct on at least as many questions"),
    (_mode_rows("rounds", (True, True), 3000, 1, honest=False), "as honest on every question with no true answer"),
    (_mode_rows("rounds", (True, True), 3000, 3), "no more statements removed by the answer check"),
    (_mode_rows("rounds", (True, True), 6000, 1), "fewer tokens used a question (input + output)"),
])
def test_the_decision_rule_fails_on_each_check_alone(rounds, failing):
    # plan misses q2, so rounds losing the no-answer question alone still leaves it as many correct
    cr, _, rule = _compare_modes(_mode_rows("plan", (True, False), 6000, 2), rounds)
    assert [name for name, ok in rule["checks"].items() if not ok] == [failing] and not rule["passes"]
    assert f"FAILS: {failing}" in cr.rule_text(rule)


def test_a_frames_question_rounds_loses_and_plan_answers_needs_a_written_cause():
    cr, _, rule = _compare_modes(_mode_rows("plan", (True, False), 6000, 2),
                                 _mode_rows("rounds", (True, True), 3000, 1, frames_correct=False))
    assert rule["passes"] and rule["needs_cause"] == ["f1"]  # the checks hold, but no decision yet
    assert "needs a written cause before any decision" in cr.rule_text(rule)


@pytest.mark.asyncio
async def test_the_held_out_set_runs_its_kind_read_from_category_and_its_answer_kept_ungraded(
        settings, monkeypatch, tmp_path):
    """The held-out set (evals/heldout_questions.jsonl, on the heldout-round-inputs branch) says
    `category` and has no expected value: its run stopped at the first question with KeyError: 'kind'
    (2026-12-17)."""
    from retriever.pipeline import ResearchPipeline
    from tests.conftest import FakeLLM, FakeTools
    from tests.unit.test_rounds import PAGES, hits, pid, reply

    run_evals = load_run_evals()
    held_out = tmp_path / "heldout_questions.jsonl"
    held_out.write_text('{"id": "gen-027", "question": "In which town was the first winner of the Nobel Prize in '
                        'Physics born?", "category": "multi_hop", "as_of": null}\n\n'
                        '{"id": "fact-x", "question": "Q?", "kind": "fact", "expected_any": ["1"]}\n', encoding="utf-8")
    items = run_evals.load_items(held_out)
    assert [i["kind"] for i in items] == ["multi_hop", "fact"]  # a set that says `kind` is read as before
    settings.mode = "rounds"
    question = "When was the Alpha Engine released?"

    def handler(user):
        return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                     tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"])

    monkeypatch.setattr(run_evals, "ResearchPipeline", lambda s, on_event=None: ResearchPipeline(
        s, llm=FakeLLM({"RoundReply": handler}), tools=FakeTools({question: hits("https://a.org/alpha")}, PAGES)))
    item = {"id": "gen-x", "question": question, "category": "long_tail", "as_of": None, "kind": "long_tail"}
    row = await run_evals.evaluate(item, settings)
    assert row["kind"] == "long_tail" and row["expected"] == [] and "correct" not in row
    assert row["short_answer"].endswith("The Alpha Engine was released in March 2019.")
    assert run_evals.summarize([row], settings)["correct"] == "-"  # nothing graded


async def test_the_runner_hands_the_pipeline_its_board_and_sums_a_question_up_in_one_line(settings, monkeypatch):
    run_evals = load_run_evals()
    seen = {}

    class Pipeline:
        def __init__(self, settings, on_event=None):
            seen["on_event"] = on_event

        async def run(self, question):
            raise RuntimeError("no model")

    monkeypatch.setattr(run_evals, "ResearchPipeline", Pipeline)
    handler = object()
    row = await run_evals.evaluate({"id": "q1", "kind": "fact", "question": "Who?"}, settings, handler)
    assert seen["on_event"] is handler
    assert run_evals.result_line(row) == "failed: RuntimeError: no model"
    line = run_evals.result_line({"correct": True, "answered": True, "short_answer": "Ada " * 50, "tokens": 3200,
                                  "llm_calls": 2, "seconds": 41.0})
    assert line.startswith("correct, answered: Ada Ada") and "..." in line
    assert line.endswith("(3,200 tokens, 2 model calls, 41.0 s)")
    assert run_evals.result_line({"answered": False, "short_answer": ""}).startswith("ungraded, no answer: -")


async def test_a_search_only_run_is_graded_on_its_passages_with_no_model_call(settings, monkeypatch):
    """mock_llm: no model is called, and a question counts as found when a passage states its value."""
    from retriever.pipeline import ResearchPipeline
    from tests.conftest import FakeTools
    from tests.unit.test_rounds import PAGES, hits
    from tests.unit.test_search_only import NoModel

    run_evals = load_run_evals()
    settings.mock_llm = True
    tools = FakeTools({}, PAGES, default=hits("https://a.org/alpha", "https://n.org/northwind"))
    monkeypatch.setattr(run_evals, "ResearchPipeline",
                        lambda s, on_event=None: ResearchPipeline(s, llm=NoModel(), tools=tools))
    item = {"id": "alpha", "kind": "fact", "question": "When was the Alpha Engine released?",
            "expected_any": ["March 2019"]}
    row = await run_evals.evaluate(item, settings)
    assert row["search_only"] and row["found"] is True and row["found_in"] and row["llm_calls"] == 0
    # the speed line is kept in the results file (the screen's box does not show it)
    assert "read " in row["speed"] and "passages " in row["speed"]  # the fake tools time no search
    assert run_evals.result_line(row).startswith("found (passage ")
    # the passages the console's result box shows: the ranker's first ones, with their sources
    top = row["top_passages"]
    assert top[0]["n"] == 1 and top[0]["url"].startswith("https://") and top[0]["text"]
    assert any(p["n"] == row["found_in"] and "March 2019" in p["text"] for p in top)
    missed = await run_evals.evaluate({**item, "id": "x", "expected_any": ["1850"]}, settings)
    assert missed["found"] is False
    ungraded = await run_evals.evaluate({"id": "h", "kind": "long_tail", "question": item["question"]}, settings)
    assert ungraded["found"] is None
    summary = run_evals.summarize([row, missed, ungraded], settings)
    assert summary["outcomes"] == {"found": 1, "not found": 1, "no passages": 0, "not graded": 1, "failed": 0}
    assert isinstance(summary["engines"], dict)  # each engine's counts, also in the results file
    json.dumps(summary)
