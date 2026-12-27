"""Tests in the console: any number of questions, picked in order or at random, and a run that stopped
early (Ctrl+C, the provider's limit, a failed question) continued later from the menu or by typing."""

from __future__ import annotations

import io
import json
import os
import sys

import pytest
from rich.console import Console

from retriever import suites
from retriever.llm import LIMIT_REACHED
from retriever.menu import Menu
from retriever.repl import Repl, parse_command

RUNNER = '''
import json
from pathlib import Path

asked, trouble = [], {}


def load_items(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


async def evaluate(item, settings, emit):
    asked.append((item["id"], settings.mode, settings.budget, settings.mock_llm))
    problem = trouble.pop(item["id"], None)
    if problem == "ctrl-c":
        raise KeyboardInterrupt
    if problem:
        return {"id": item["id"], "error": problem}
    return {"id": item["id"], "search_only": True, "passages": 1, "found": True, "seconds": 1.0}


def save(path, rows, settings):
    Path(path).write_text(json.dumps({"rows": rows}), encoding="utf-8")


def result_line(row):
    return "done"
'''


@pytest.fixture
def evals(tmp_path, monkeypatch):
    for key in list(os.environ):
        if key.startswith("RETRIEVER_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "evals"
    folder.mkdir()
    (folder / "run_evals.py").write_text(RUNNER, encoding="utf-8")
    for name, size in (("big", 30), ("tiny", 4)):
        (folder / f"{name}.jsonl").write_text(
            "".join(json.dumps({"id": f"q{i}", "question": f"Question {i}?"}) + "\n" for i in range(1, size + 1)),
            encoding="utf-8")
    monkeypatch.setenv("RETRIEVER_EVALS_DIR", str(folder))
    monkeypatch.delitem(sys.modules, "run_evals", raising=False)
    return folder


@pytest.fixture
def console(evals):
    buffer = io.StringIO()
    repl = Repl(Console(file=buffer, width=160, color_system=None), run_question=lambda s, q, c=None: None)
    repl.handle("mock_llm on")
    return repl, buffer


def fake(evals):
    return suites.load_runner(evals)


def results(evals) -> list[list[str]]:
    return [[r["id"] for r in json.loads(p.read_text(encoding="utf-8"))["rows"]]
            for p in sorted((evals / "results").glob("*.json"))]


def drawn(m: Menu) -> str:
    buffer = io.StringIO()
    Console(file=buffer, width=160, color_system=None).print(m.view())
    return buffer.getvalue()


def open_tests(repl) -> Menu:
    m = Menu(repl)
    m.cursor = next(i for i, row in enumerate(m.rows) if row.key == "tests")
    m.press("enter")
    return m


LIMIT = f"RateLimited: {LIMIT_REACHED} 900s wait"


def test_random_takes_that_many_different_questions_from_the_whole_set(evals, console):
    repl, _ = console
    repl.handle("test big 12 random")
    ids = results(evals)[0]
    assert len(set(ids)) == len(ids) == 12
    items = [{"id": i} for i in range(1000)]
    assert suites.pick_items(items, 12) == items[:12]
    assert suites.pick_items(items, 12, suites.RANDOM) != items[:12]
    assert suites.pick_items(items, None, suites.RANDOM) == suites.pick_items(items, 5000, suites.RANDOM) == items


def test_the_providers_limit_stops_the_run_and_continue_finishes_it(evals, console):
    repl, out = console
    fake(evals).trouble["q3"] = LIMIT
    repl.handle("test tiny")
    assert results(evals) == [["q1", "q2"]] and [a[0] for a in fake(evals).asked] == ["q1", "q2", "q3"]  # q4 not tried
    assert "limit is used up" in out.getvalue() and "2 of 4 questions left" in out.getvalue()
    repl.handle("test continue")
    assert results(evals) == [["q1", "q2", "q3", "q4"]]  # the same file, nothing asked twice
    assert [a[0] for a in fake(evals).asked[3:]] == ["q3", "q4"]
    assert not list((evals / "results").glob("*.unfinished"))
    repl.handle("test resume")
    assert "nothing to resume" in out.getvalue()


def test_ctrl_c_keeps_a_random_pick_for_later(evals, console, monkeypatch):
    repl, _ = console
    monkeypatch.setattr(suites.random, "sample", lambda items, n: [items[i] for i in (20, 3, 11)])
    fake(evals).trouble["q4"] = "ctrl-c"
    repl.handle("test big 3 random")
    assert results(evals) == [["q21"]]
    repl.handle("test continue")
    assert results(evals) == [["q21", "q4", "q12"]]


def test_stopping_before_the_first_answer_can_be_continued_too(evals, console):
    repl, _ = console
    fake(evals).trouble["q1"] = LIMIT
    repl.handle("test tiny 2")
    assert results(evals) == [] and suites.unfinished_runs()[0].done == 0
    repl.handle("test continue")
    assert results(evals) == [["q1", "q2"]]


def test_a_failed_question_is_run_again(evals, console):
    repl, _ = console
    fake(evals).trouble["q2"] = "search failed"
    repl.handle("test tiny")
    assert results(evals) == [["q1", "q2", "q3", "q4"]]  # one failure does not stop the others
    repl.handle("test continue")
    assert results(evals) == [["q1", "q3", "q4", "q2"]] and suites.unfinished_runs() == []


def test_it_goes_on_with_the_settings_it_started_with_and_leaves_yours_alone(evals, console, monkeypatch):
    monkeypatch.setenv("RETRIEVER_LLM_API_KEY", "secret-key")
    repl, _ = console
    repl.handle("budget small")
    repl.handle("mode rounds")
    fake(evals).trouble["q2"] = LIMIT
    repl.handle("test tiny 2")
    kept = next((evals / "results").glob("*.unfinished")).read_text(encoding="utf-8")
    assert "secret-key" not in kept and "api_key" not in kept
    repl.handle("budget large")
    repl.handle("mode plan")
    repl.handle("test continue")
    assert fake(evals).asked[-1] == ("q2", "rounds", "small", True)
    assert (repl.settings.mode, repl.settings.budget) == ("plan", "large")


def press(m: Menu, *keys: str) -> Menu:
    for key in keys:
        m.press(key)
    return m


def line(m: Menu, name: str) -> str:
    return next(ln for ln in drawn(m).split("Tests", 1)[1].splitlines() if ln.lstrip(" ▸").startswith(name))


def test_the_set_is_picked_first_then_how_many_which_ones_and_start(evals, console):
    m = open_tests(console[0])
    assert [ln.lstrip(" ▸").split("  ")[0] for ln in drawn(m).split("Tests", 1)[1].splitlines()[1:6]] == [
        "test set", "how many", "which ones", "resume", "start"]
    press(m, "4")  # no number before a set: how many depends on it
    assert m.count is None and "Pick a test set first" in drawn(m)
    press(m, "enter")
    assert "30 questions" in drawn(m) and "4 questions" in drawn(m)
    press(m, "enter")
    assert "big" in line(m, "test set") and "‹ 30 ›" in line(m, "how many") and "all30_big" in line(m, "start")
    press(m, "1", "7", "enter", "right", "down", "down")
    assert "‹ 17 ›" in line(m, "how many") and "random" in line(m, "which ones") and "random17_big" in line(m, "start")
    press(m, "enter")
    assert m.outcome == ("run", "big", 17, False, "random")


@pytest.mark.parametrize(("typed", "count", "refused"), [
    ("1", 1, False), ("12", 12, False), ("29", 29, False), ("30", None, False),  # None is all of them
    ("0", None, True), ("-", None, True), ("31", None, True), ("999", None, True), ("50", None, True)])
def test_how_many_takes_only_1_to_the_size_of_the_set(evals, console, typed, count, refused):
    m = press(open_tests(console[0]), "enter", "enter", *typed)
    assert m.count == count and ("type a number from 1 to 30." in drawn(m)) == refused


def test_a_refused_key_keeps_the_number_typed_so_far(evals, console):
    m = press(open_tests(console[0]), "enter", "enter", "1", "-", "2")
    assert m.count == 12
    press(m, "backspace")
    assert m.count == 1
    press(m, "backspace")
    assert m.count is None and m.open == "tests"
    press(m, "left")
    assert m.count == 29  # one less than all
    press(m, "right", "right")
    assert m.count is None
    press(m, "1", "left")
    assert m.count == 1  # never below 1


def test_a_number_the_next_set_does_not_have_becomes_all_of_it(evals, console):
    m = press(open_tests(console[0]), "enter", "enter", "2", "0", "up", "enter", "down", "enter")
    assert m.test_set == "tiny" and m.count is None and "all4_tiny" in line(m, "start")
    press(m, "3", "up", "enter", "up", "enter")
    assert m.test_set == "big" and m.count == 3


def test_start_without_a_set_opens_the_sets_and_esc_goes_back_one_step(evals, console):
    m = press(open_tests(console[0]), "up", "enter")
    assert m.listing == "test set" and not m.done
    press(m, "esc")
    assert m.listing == "" and m.open == "tests"
    press(m, "esc")
    assert m.open is None and not m.done


def test_resume_lists_the_runs_that_stopped_by_name(evals, console):
    repl, _ = console
    m = press(open_tests(repl), "down", "down", "down", "enter")
    assert "none" in line(m, "resume") and "nothing to resume" in drawn(m) and not m.listing
    fake(evals).trouble["q3"] = LIMIT
    repl.handle("test tiny")
    fake(evals).trouble["q2"] = LIMIT
    repl.handle("test big 5")
    m = open_tests(repl)
    assert "2 stopped early" in line(m, "resume")
    press(m, "up", "up", "enter")
    assert "all4_tiny" in drawn(m) and "2 of 4 done" in drawn(m)
    assert "first5_big" in drawn(m) and "1 of 5 done" in drawn(m)
    m.at = [run.label for run in m.unfinished].index("all4_tiny")
    press(m, "enter")
    assert m.outcome[0] == "continue"
    repl.continue_run(m.outcome[1])
    assert ["q1", "q2", "q3", "q4"] in results(evals)
    assert [run.label for run in suites.unfinished_runs()] == ["first5_big"]


def test_x_takes_a_run_off_the_list_and_keeps_its_results(evals, console):
    repl, _ = console
    fake(evals).trouble["q3"] = LIMIT
    repl.handle("test tiny")
    m = press(open_tests(repl), "x")  # only where the runs are listed
    assert len(suites.unfinished_runs()) == 1
    press(m, "up", "up", "enter", "x")
    assert suites.unfinished_runs() == [] and results(evals) == [["q1", "q2"]] and not m.done
    assert m.listing == "" and "none" in line(m, "resume")


@pytest.mark.parametrize("number", ["0", "-3", "31", "500"])
def test_a_typed_number_out_of_range_is_refused_and_runs_nothing(evals, console, number):
    repl, out = console
    repl.handle(f"test big {number}")
    assert "big has 30 questions: give a number from 1 to 30" in out.getvalue() and results(evals) == []


@pytest.mark.parametrize("width", [70, 88, 150])
def test_a_narrow_window_cuts_the_notes_and_nothing_else(evals, console, width):
    m = press(open_tests(console[0]), "enter", "enter", "1", "7", "enter", "right", "down", "down")
    out = io.StringIO()
    Console(file=out, width=width).print(m.view())
    lines = out.getvalue().splitlines()
    assert any(ln.startswith("▸  start") and "random17_big" in ln for ln in lines)
    assert any("‹ random ›" in ln for ln in lines) and all(len(ln) <= width for ln in lines)
    assert len(lines) == len(drawn(m).splitlines())  # no note wraps onto a second line


def test_run_names():
    assert suites.run_label("simpleqa", 5, suites.FIRST, 20) == "first5_simpleqa"
    assert suites.run_label("verified", 10, suites.RANDOM, 141) == "random10_verified"
    assert suites.run_label("simpleqa", 20, suites.RANDOM, 20) == "all20_simpleqa"


def test_a_broken_unfinished_file_is_passed_over(evals, console):
    (evals / "results").mkdir()
    for name, text in (("a", "not json"), ("b", "{}"), ("c", "[]")):
        (evals / "results" / f"{name}.unfinished").write_text(text, encoding="utf-8")
    assert suites.unfinished_runs() == []


@pytest.mark.parametrize(("line", "command"), [
    ("test big 20 random", True), ("test continue", True), ("test resume", True), ("test big -5", True), ("test big 20 Random", True),
    ("test match 20 overs", False), ("test big random facts", False), ("test continue?", False)])
def test_what_counts_as_the_command(line, command):
    assert (parse_command(line) is not None) == command
