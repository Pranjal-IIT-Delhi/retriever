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
    repl.handle("test continue")
    assert "No run is waiting" in out.getvalue()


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


def test_the_menu_takes_any_number_and_a_random_pick(evals, console):
    repl, _ = console
    m = open_tests(repl)
    assert m.choices(m.rows[m.cursor])[m.sub] == "big"
    for key in "170":
        m.press(key)
    m.press("backspace")
    assert m.count == 17 and "‹ 17 ›" in drawn(m) and m.open == "tests"
    for key in ("up", "right"):
        m.press(key)
    assert "‹ random ›" in drawn(m)
    for key in ("down", "enter"):
        m.press(key)
    assert m.outcome == ("run", "big", 17, False, "random")


def test_left_and_right_still_step_through_the_numbers(evals, console):
    m = open_tests(console[0])
    m.sub = 0
    seen = []
    for key in ("right",) * 5 + ("left",):
        m.press(key)
        seen.append(m.count)
    assert seen == [1, 5, 10, 25, None, 25]
    for key in ("7", "right"):
        m.press(key)
    assert m.count == 10  # from a typed 7, up to the next one
    for key in ("0", "enter"):  # zero questions is not a number of questions
        m.press(key)
    assert m.count == 25 and not m.done


def test_enter_after_typing_a_number_moves_on_to_the_sets(evals, console):
    m = open_tests(console[0])
    m.sub = 0
    for key in ("8", "enter"):
        m.press(key)
    assert m.count == 8 and m.choices(m.rows[m.cursor])[m.sub] == "big"


def test_the_menu_offers_the_unfinished_run_first(evals, console):
    repl, _ = console
    fake(evals).trouble["q3"] = LIMIT
    repl.handle("test tiny")
    m = open_tests(repl)
    assert "tiny, 2 of 4 done" in drawn(m)
    m.press("enter")
    assert m.outcome[0] == "continue"
    repl.continue_run(m.outcome[1])
    assert results(evals) == [["q1", "q2", "q3", "q4"]] and "2 of 4 done" not in drawn(open_tests(repl))


def test_x_takes_a_run_off_the_list_and_keeps_its_results(evals, console):
    repl, _ = console
    fake(evals).trouble["q3"] = LIMIT
    repl.handle("test tiny")
    m = open_tests(repl)
    m.press("x")
    assert suites.unfinished_runs() == [] and results(evals) == [["q1", "q2"]] and not m.done
    m.press("x")  # on a set, x does nothing
    assert m.open == "tests" and "big" in drawn(m)


def test_a_broken_unfinished_file_is_passed_over(evals, console):
    (evals / "results").mkdir()
    for name, text in (("a", "not json"), ("b", "{}"), ("c", "[]")):
        (evals / "results" / f"{name}.unfinished").write_text(text, encoding="utf-8")
    assert suites.unfinished_runs() == []


@pytest.mark.parametrize(("line", "command"), [
    ("test big 20 random", True), ("test continue", True), ("test big 20 Random", True),
    ("test match 20 overs", False), ("test big random facts", False), ("test continue?", False)])
def test_what_counts_as_the_command(line, command):
    assert (parse_command(line) is not None) == command
