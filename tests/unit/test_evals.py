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
