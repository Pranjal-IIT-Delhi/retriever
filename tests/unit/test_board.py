"""The progress board of scripts that run many questions (retriever.cli.Board)."""

import io
import json
import re

from rich.console import Console

from retriever.cli import Board

CARDS = [{"site": "a.org", "state": "read", "note": "", "via": "", "chars": 5000},
         {"site": "b.org", "state": "blocked", "note": "403", "via": "", "chars": 0}]


def grid(state_b="blocked"):
    return json.dumps({"grid": "R1", "title": "q", "cards": [CARDS[0], {**CARDS[1], "state": state_b}]})


def test_piped_output_says_each_start_each_finished_grid_and_each_end():
    out = io.StringIO()
    board = Board(Console(file=out, width=200), total=2)
    show = board.start("q1", "Who?")
    show("pages", grid("downloading"))  # not finished: nothing said yet
    show("pages", grid())
    show("pages", grid())  # said once
    show("warning", "Wikipedia answered 429")
    board.finish("q1", "correct, answered: Ada")
    show2 = board.start("q2", "When?")
    board.finish("q2", "failed: boom", ok=False)
    board.close()
    assert out.getvalue().splitlines() == [
        "[1/2] q1 started: Who?", "  q1 R1 pages: 1 page read, 1 blocked", "q1: Wikipedia answered 429",
        "[1/2] q1: correct, answered: Ada", "[2/2] q2 started: When?", "[2/2] q2: failed: boom"]
    show2("pages", grid())  # an event after the end is dropped
    assert board.done == 2 and board.failed == 1


def test_in_a_terminal_each_question_is_drawn_in_its_own_box_with_its_steps_and_cards():
    out = io.StringIO()
    board = Board(Console(file=out, force_terminal=True, width=160, legacy_windows=False), total=3)
    board.start("q1", "Who?")("pages", grid("downloading"))
    board.start("q2", "When?")("checklist", json.dumps([{"id": "S1", "text": "Search the year", "kind": "planned", "state": "searching"}]))
    drawn = io.StringIO()
    Console(file=drawn, width=160, legacy_windows=False).print(board._view())
    view = drawn.getvalue()
    assert "0 of 3 done" in view and "╭─ 1/3 · q1 ─" in view and "╭─ 2/3 · q2 ─" in view
    assert "│ Who?" in view and "│ When?" in view  # the question on top, inside the box
    assert view.count("╰") == 2  # two boxes, one below the other
    assert "a.org" in view and "reading pages (1 of 2 done)" in view and "Search the year" in view
    board.finish("q1", "done")
    board.close()
    kept = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", out.getvalue())  # the finished box stays on screen, with its result
    assert "1/3 · q1" in kept and "Question   Who?" in kept and "Result     done" in kept and "a.org" in kept


def test_with_grids_off_only_the_start_and_end_lines_are_printed():
    out = io.StringIO()
    board = Board(Console(file=out, force_terminal=True, width=160, legacy_windows=False), total=1, grids=False)
    board.start("q1", "Who?")("pages", grid())
    board.finish("q1", "done")
    board.close()
    assert board.live is None
    assert "[1/1] q1 started: Who?" in out.getvalue() and "[1/1] q1: done" in out.getvalue()
