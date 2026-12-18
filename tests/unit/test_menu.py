"""The console's arrow-key menu (menu.py): keys move a cursor, Enter opens a setting's choices and
picks one, Tests runs a question set with the model on or off. Driven here by a list of keys."""

from __future__ import annotations

import io
import os

import pytest
from rich.console import Console

from retriever import menu, suites
from retriever.menu import Menu, name_key, open_menu
from retriever.repl import Repl


@pytest.fixture
def clean_env(tmp_path, monkeypatch):
    for key in list(os.environ):
        if key.startswith("RETRIEVER_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.chdir(tmp_path)
    evals = tmp_path / "evals"
    evals.mkdir()
    (evals / "run_evals.py").write_text("", encoding="utf-8")
    for name in ("alpha", "beta"):
        (evals / f"{name}.jsonl").write_text('{"id": "q1", "question": "Q?"}\n' * 3, encoding="utf-8")
    monkeypatch.setenv("RETRIEVER_EVALS_DIR", str(evals))
    return tmp_path


def make() -> tuple[Repl, io.StringIO]:
    buffer = io.StringIO()
    return Repl(Console(file=buffer, width=120, color_system=None), run_question=lambda s, q: None), buffer


def drawn(m: Menu) -> str:
    buffer = io.StringIO()
    Console(file=buffer, width=120, color_system=None).print(m.view())
    return buffer.getvalue()


def go_to(m: Menu, key: str) -> None:
    m.cursor = next(i for i, row in enumerate(m.rows) if row.key == key)


def test_each_setting_shows_its_value_and_enter_opens_its_choices_below_it(clean_env):
    repl, _ = make()
    m = Menu(repl)
    view = drawn(m)
    for label in ("web scraping", "paid search", "mock llm", "mode", "budget", "free engines", "Tests"):
        assert label in view
    assert "rounds" in view and "auto" in view
    m.press("enter")  # web scraping
    lines = drawn(m).splitlines()
    at = next(i for i, line in enumerate(lines) if "web scraping" in line)
    assert [o for o in ("on", "off", "auto") if any(f"○ {o}" in x or f"● {o}" in x for x in lines[at + 1:at + 4])]
    assert "● auto" in lines[at + 1] + lines[at + 2] + lines[at + 3]


def test_arrow_keys_pick_a_value_for_the_session_and_save_keeps_it(clean_env):
    repl, _ = make()
    m = Menu(repl)
    for key in ("enter", "down", "enter"):  # web scraping: auto -> on, off, auto; down from auto wraps to on
        m.press(key)
    assert repl.settings.web_scraping == "on" and m.open is None
    assert "web_scraping → on for this session" in drawn(m)
    for key in ("down", "enter", "down", "enter"):  # paid search: on -> off
        m.press(key)
    assert repl.settings.paid_search is False
    go_to(m, "save")
    m.press("enter")
    saved = (clean_env / "cfg" / "config.env").read_text(encoding="utf-8")
    assert "RETRIEVER_WEB_SCRAPING=on" in saved and "RETRIEVER_PAID_SEARCH=false" in saved
    assert repl.session == {} and "Saved" in drawn(m)


def test_esc_closes_the_choices_without_a_change_then_leaves_the_menu(clean_env):
    repl, _ = make()
    m = Menu(repl)
    go_to(m, "mode")
    for key in ("enter", "up", "esc"):
        m.press(key)
    assert repl.settings.mode == "rounds" and m.open is None and not m.done
    m.press("esc")
    assert m.done and m.outcome is None


def test_free_engines_are_ticked_with_space_and_auto_stands_alone(clean_env):
    repl, _ = make()
    m = Menu(repl)
    go_to(m, "ddgs_backends")
    m.press("enter")
    options = m.choices(m.rows[m.cursor])
    m.sub = options.index("bing")
    m.press("space")
    m.press("enter")
    assert repl.settings.ddgs_backends == ["bing", "yandex"]
    m.press("enter")
    m.sub = 0  # auto
    m.press("space")
    assert m.ticked == {"auto"}
    m.press("enter")
    assert repl.settings.ddgs_backends == ["auto"]


def test_tests_lists_the_sets_and_runs_one_with_the_model_off(clean_env, monkeypatch):
    runs = []
    monkeypatch.setattr(suites, "run_set", lambda out, settings, name, limit: runs.append((name, limit,
                                                                                          settings.mock_llm)))
    repl, _ = make()
    m = open_menu(repl, keys=iter(["up"] * 6 + ["enter"]))  # up from web scraping, past the actions, to Tests
    assert m.open == "tests" and "alpha" in drawn(m) and "beta" in drawn(m)
    for key in ("up", "up", "right", "down", "right", "right", "down", "down", "enter"):  # llm off, 5 each, beta
        m.press(key)
    assert m.done and m.outcome == ("run", "beta", 5, False)
    repl.run_set(*m.outcome[1:])
    assert runs == [("beta", 5, True)] and repl.settings.mock_llm is False  # the setting itself is unchanged


def test_an_empty_line_opens_the_menu_in_a_terminal(clean_env, monkeypatch):
    opened = []
    real = menu.open_menu

    def fake_open(repl, start=None):
        opened.append(start)
        return real(repl, keys=iter(["enter"] if start else ["down", "enter", "down", "enter", "esc"]),
                    start=start)

    monkeypatch.setattr(menu, "open_menu", fake_open)
    runs = []
    monkeypatch.setattr(suites, "run_set", lambda out, settings, name, limit: runs.append((name, limit)))
    repl, out = make()
    repl.handle("")
    assert opened == [] and out.getvalue() == ""  # not a terminal: an empty line does nothing
    repl.interactive = True
    repl.handle("")  # paid search: on -> off
    assert opened == [None] and repl.settings.paid_search is False
    assert "1 changed this session: paid_search" in out.getvalue()
    repl.handle("test")  # opens on Tests at the first set; Enter runs it
    assert opened == [None, "tests"] and runs and runs[0][0] == "alpha"


def test_guide_prints_the_commands_where_there_is_no_terminal(clean_env):
    repl, out = make()
    repl.handle("guide")
    assert "Your settings" in out.getvalue() and "Change them" in out.getvalue()


@pytest.mark.parametrize(("sent", "key"), [("\x1b[A", "up"), ("\x1b[B", "down"), ("\x1bOC", "right"), ("\x1b", "esc"),
                                           ("\r", "enter"), (" ", "space"), ("\x03", "ctrl-c"), ("Q", "q")])
def test_keys_are_named_from_what_the_terminal_sends(sent, key):
    assert name_key(sent) == key


def test_windows_keys_come_from_msvcrt(monkeypatch):
    sent = iter(["\xe0", "P", "\x00", "H", "\r", "\x1b", " "])
    monkeypatch.setitem(__import__("sys").modules, "msvcrt", type("M", (), {"getwch": staticmethod(lambda: next(sent))}))
    keys = menu.windows_keys()
    assert [next(keys) for _ in range(5)] == ["down", "up", "enter", "esc", "space"]


def test_ctrl_c_leaves_the_menu_not_the_console(clean_env):
    def keys():
        yield "down"
        raise KeyboardInterrupt

    repl, _ = make()
    assert open_menu(repl, keys=keys()).done
