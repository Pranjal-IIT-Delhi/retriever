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
    return Repl(Console(file=buffer, width=120, color_system=None), run_question=lambda s, q, c=None: None), buffer


LABEL_END = 3 + max(len(label) for label, _, _ in menu.ROWS)  # the label column: the pointer, then the longest label


def drawn(m: Menu) -> str:
    buffer = io.StringIO()
    Console(file=buffer, width=120, color_system=None).print(m.view())
    return buffer.getvalue()


def go_to(m: Menu, key: str) -> None:
    m.cursor = next(i for i, row in enumerate(m.rows) if row.key == key)


def saved() -> str:
    from retriever.config import config_file

    path = config_file()
    return path.read_text(encoding="utf-8") if path.exists() else ""


def test_each_row_shows_its_value_and_enter_opens_its_choices_below_it(clean_env):
    repl, _ = make()
    m = Menu(repl)
    view = drawn(m)
    for label in ("search with", "model", "mode", "budget", "sources", "Tests"):
        assert label in view
    labels = [line[3:LABEL_END].strip() for line in view.splitlines()]
    assert "mock" in next(line for line in view.splitlines() if line[3:LABEL_END].strip() == "model")  # no model key
    for gone in ("search type", "llm", "mock llm", "reranker", "free engines", "web scraping", "paid search"):
        assert gone not in labels  # gone from the menu, or internal
    assert "rounds" in view and "only Wikipedia: Enter to tick SearXNG (free) or a search API" in view
    assert "engine" not in labels and "searxng" not in labels  # the engine row is gone; searxng: only when on
    go_to(m, "mode")
    m.press("enter")
    lines = drawn(m).splitlines()
    at = next(i for i, line in enumerate(lines) if line[3:LABEL_END].strip() == "mode")
    assert "○ plan" in lines[at + 1] and "○ framework" in lines[at + 2] and "● rounds" in lines[at + 3]


def test_with_no_key_search_with_still_offers_searxng(clean_env):
    repl, _ = make()
    m = Menu(repl)
    m.press("enter")  # search with
    view = drawn(m)
    assert m.open == "search_with" and m.ticked == {"wikipedia"}
    assert "[x] wikipedia" in view and "[ ] searxng" in view and "free: SearXNG on this computer" in view
    assert "[ ] exa" in view and "no key set" in view


def test_ticked_providers_are_exactly_what_is_searched(clean_env, monkeypatch):
    monkeypatch.setenv("RETRIEVER_EXA_API_KEY", "exa-key")
    monkeypatch.setenv("RETRIEVER_TAVILY_API_KEY", "tavily-key")
    monkeypatch.setattr(Menu, "searxng_installed", lambda self: True)
    repl, _ = make()
    m = Menu(repl)
    m.press("enter")
    names = m.choices(m.rows[m.cursor])
    assert names == ["wikipedia", "searxng", "brave", "exa", "tavily", "jina"]
    assert m.open == "search_with" and m.ticked == {"wikipedia", "exa", "tavily"}
    view = drawn(m)
    assert "[x] wikipedia" in view and "always searched" in view and "[ ] brave" in view and "no key set" in view
    m.sub = 0
    m.press("space")
    assert "wikipedia" in m.ticked and "always searched" in drawn(m)  # it can't be unticked
    m.sub = names.index("brave")
    m.press("space")
    assert "brave" not in m.ticked  # no key: it can't be ticked
    m.sub = names.index("searxng")
    m.press("space")  # SearXNG on, beside exa and tavily
    m.press("enter")
    s = repl.settings
    assert s.search_providers == ["searxng", "exa", "tavily", "wikipedia"] and s.searxng_local
    assert s.search_fallback == ["wikipedia"] and s.paid_search is True and s.web_scraping == "auto"
    assert "RETRIEVER_SEARCH_PROVIDERS=" in saved()
    assert "wikipedia, searxng, exa, tavily" in row_line(m, "search with")
    assert "yandex, duckduckgo" in row_line(m, "searxng")  # its row, just below search with
    labels = [ln[3:LABEL_END].strip() for ln in drawn(m).splitlines()]
    assert labels.index("searxng") == labels.index("search with") + 1
    m.press("enter")  # exa and tavily only: SearXNG off, nothing else asked
    m.sub = names.index("searxng")
    m.press("space")
    m.press("enter")
    s = repl.settings
    assert s.search_providers == ["exa", "tavily", "wikipedia"] and not s.searxng_local
    assert "searxng" not in [ln[3:LABEL_END].strip() for ln in drawn(m).splitlines()]
    from retriever.context import RunContext
    from retriever.search import enabled_providers, primary_providers

    assert enabled_providers(s) == ["exa", "tavily", "wikipedia"]
    assert primary_providers(RunContext(settings=s, question="q")) == ["exa", "tavily", "wikipedia"]
    m.press("enter")  # nothing but Wikipedia
    for name in ("exa", "tavily"):
        m.sub = names.index(name)
        m.press("space")
    m.press("enter")
    assert repl.settings.search_providers == ["wikipedia"] and repl.settings.paid_search is False
    assert "only Wikipedia" in row_line(m, "search with")
    assert "Only Wikipedia is searched: tick SearXNG (free) or a search API" in drawn(m)
    from retriever.search import scraping_note

    assert "Only Wikipedia is searched" in scraping_note(repl.settings)  # also said when a question runs


def test_paid_search_follows_the_ticks(clean_env, monkeypatch):
    monkeypatch.setenv("RETRIEVER_EXA_API_KEY", "exa-key")
    monkeypatch.setenv("RETRIEVER_JINA_API_KEY", "jina-key")
    monkeypatch.setattr(Menu, "searxng_installed", lambda self: True)
    repl, _ = make()
    m = Menu(repl)

    def toggle(*names):
        m.press("enter")
        for name in names:
            m.sub = m.choices(m.rows[m.cursor]).index(name)
            m.press("space")
        m.press("enter")
        return m.searched(), repl.settings.paid_search

    assert toggle("searxng") == (["wikipedia", "searxng", "exa", "jina"], True)  # free and paid together
    assert toggle("exa") == (["wikipedia", "searxng", "jina"], True)  # one of them is enough
    assert toggle("jina") == (["wikipedia", "searxng"], False)  # none left: free only
    assert "RETRIEVER_PAID_SEARCH=false" in saved()
    assert toggle() == (["wikipedia", "searxng"], False)  # opened and kept as it was
    assert toggle("jina") == (["wikipedia", "searxng", "jina"], True)  # ticked again
    assert "RETRIEVER_PAID_SEARCH=true" in saved()
    repl.handle("paid off")  # typed: every search API shows unticked, and ticking one turns it on
    m.press("enter")
    assert m.ticked == {"wikipedia", "searxng"}
    m.press("esc")
    assert toggle("exa") == (["wikipedia", "searxng", "exa"], True)


def test_the_model_row_lists_the_servers_models_with_their_limits(clean_env, monkeypatch):
    models = [("llama-3.1-8b", "131k context · 8k reply"), ("qwen-2.5-72b", "32k context")]
    monkeypatch.setattr(menu, "fetch_models", lambda settings: ("http://localhost:8000/v1", models))
    repl, _ = make()
    m = Menu(repl)
    go_to(m, "llm_model")
    m.press("enter")
    view = drawn(m)
    assert m.open == "llm_model" and "llama-3.1-8b" in view and "131k context · 8k reply" in view
    assert "● mock" in view and m.sub == 0  # no model key set: mock, the first choice, is the default
    for key in ("down", "down", "enter"):
        m.press(key)
    s = repl.settings
    assert s.llm_model == "qwen-2.5-72b" and s.llm_base_url == "http://localhost:8000/v1" and s.mock_llm is False
    assert "RETRIEVER_LLM_MODEL=qwen-2.5-72b" in saved() and "RETRIEVER_MOCK_LLM=false" in saved()
    assert "32k context" in drawn(m)
    m.press("enter")
    assert "● qwen-2.5-72b" in drawn(m) and m.sub == 2
    m.press("up")
    m.press("up")
    m.press("enter")  # back to mock: search only, the model kept for later
    assert repl.settings.mock_llm is True and repl.settings.llm_model == "qwen-2.5-72b"
    assert "search only, no model call" in drawn(m)


def test_the_model_row_says_so_when_no_list_comes(clean_env, monkeypatch):
    monkeypatch.setattr(menu, "fetch_models", lambda settings: ("https://api.example.com/v1", None))
    repl, _ = make()
    m = Menu(repl)
    go_to(m, "llm_model")
    m.press("enter")
    assert m.open == "llm_model" and m.choices(m.rows[m.cursor]) == ["mock"]
    assert "Could not list the models at https://api.example.com/v1" in drawn(m)


def test_a_long_list_scrolls(clean_env, monkeypatch):
    models = [(f"model-{i:02}", "") for i in range(30)]
    monkeypatch.setattr(menu, "fetch_models", lambda settings: ("http://x/v1", models))
    repl, _ = make()
    m = Menu(repl)
    go_to(m, "llm_model")
    m.press("enter")
    m.sub = 20
    view = drawn(m)
    assert "model-20" in view and "model-00" not in view and "more" in view


def test_esc_closes_the_choices_without_a_change_then_leaves_the_menu(clean_env):
    repl, _ = make()
    m = Menu(repl)
    go_to(m, "mode")
    for key in ("enter", "up", "esc"):
        m.press(key)
    assert repl.settings.mode == "rounds" and m.open is None and not m.done and saved() == ""
    m.press("esc")
    assert m.done and m.outcome is None


def test_tests_lists_the_sets_and_runs_one_with_the_settings_above(clean_env, monkeypatch):
    runs = []
    monkeypatch.setattr(suites, "run_set", lambda out, settings, name, limit, which: runs.append(
        (name, limit, settings.mock_llm, which)))
    repl, _ = make()
    m = open_menu(repl, keys=iter(["up", "enter"]))  # up from search with wraps to Tests
    assert m.open == "tests" and "pick one" in row_line(m, "test set") and "none" in row_line(m, "resume")
    m.press("enter")
    assert "alpha" in drawn(m) and "beta" in drawn(m)
    for key in ("down", "enter", "1", "down", "down", "down"):  # beta, 1 question, to start
        m.press(key)
    assert "first1_beta" in row_line(m, "start") and "search only" in row_line(m, "start")
    m.press("enter")
    assert m.done and m.outcome == ("run", "beta", 1, False, "the first ones")  # the model is mock: search only
    repl.run_set(*m.outcome[1:])
    assert runs == [("beta", 1, True, "the first ones")]
    repl.keep({"mock_llm": False})  # a model picked: the model answers
    m = open_menu(repl, keys=iter(["up", "enter", "enter", "enter", "up", "up", "enter"]))
    assert m.outcome == ("run", "alpha", None, True, "the first ones")


def test_an_empty_line_opens_the_menu_in_a_terminal(clean_env, monkeypatch):
    opened = []
    real = menu.open_menu

    def fake_open(repl, start=None):
        opened.append(start)
        return real(repl, keys=iter(["enter", "enter", "up", "up", "enter"] if start else ["down", "enter", "down", "enter", "esc"]),  # model m1
                    start=start)

    monkeypatch.setattr(menu, "open_menu", fake_open)
    monkeypatch.setattr(menu, "fetch_models", lambda settings: ("", [("m1", "")]))
    runs = []
    monkeypatch.setattr(suites, "run_set", lambda out, settings, name, limit, which: runs.append((name, limit)))
    repl, out = make()
    repl.handle("")
    assert opened == [] and out.getvalue() == ""  # not a terminal: an empty line does nothing
    repl.interactive = True
    repl.handle("")  # model: mock -> m1, saved
    assert opened == [None] and repl.settings.llm_model == "m1" and "RETRIEVER_MOCK_LLM=false" in saved()
    repl.handle("test")  # opens on Tests: the first set, all of it, start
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


@pytest.mark.parametrize(("cpus", "choices"), [
    (1, ["auto", "1", "off"]),
    (4, ["auto", "1", "2", "4", "off"]),
    (7, ["auto", "1", "2", "4", "6", "7", "off"]),
    (16, ["auto", "1", "2", "4", "6", "8", "10", "12", "14", "16", "off"]),
])
def test_the_cores_choices_come_from_the_cpu_count(cpus, choices):
    assert menu.core_choices(cpus) == choices


def test_the_cores_row_picks_and_saves_the_extraction_workers(clean_env, monkeypatch):
    from retriever import extract

    monkeypatch.setattr(extract, "cpu_count", lambda: 8)
    repl, _ = make()
    m = Menu(repl)
    line = next(line for line in drawn(m).splitlines() if line[3:LABEL_END].strip() == "cores")
    assert "auto" in line and "4 of 8" in line  # one fewer than the CPUs, at most 4
    go_to(m, "extract_workers")
    m.press("enter")
    view = drawn(m)
    assert "● auto" in view and "○ 6" in view and "6 of 8" in view and "○ off" in view
    assert "more than the physical cores" in view and "100 MB" in view
    m.press("down")  # 1
    m.press("down")  # 2
    m.press("down")  # 4
    m.press("down")  # 6
    m.press("enter")
    assert repl.settings.extract_workers == 6 and "extract_workers" in saved().lower()
    assert m.open is None and "6 of 8" in drawn(m)
    go_to(m, "extract_workers")
    m.press("enter")
    m.press("up")  # 4
    m.press("up")  # 2
    m.press("up")  # 1
    m.press("up")  # auto
    m.press("up")  # off, round the list
    m.press("enter")
    assert repl.settings.extract_workers == 0
    assert make()[0].settings.extract_workers == 0  # read back from the config file


def row_line(m, label: str) -> str:
    return next(line for line in drawn(m).splitlines() if line[3:LABEL_END].strip() == label)


def test_the_searxng_row_ticks_the_engines_searxng_asks(clean_env):
    repl, _ = make()
    repl.keep({"searxng_local": True})
    m = Menu(repl)
    go_to(m, "searxng_engines")
    m.press("enter")
    view = drawn(m)
    assert "[x] yandex" in view and "[x] duckduckgo" in view and "[ ] brave" in view and "48 of 48" in view
    assert not any(gone in view for gone in ("bing", "mojeek", "startpage"))
    names = m.choices(m.rows[m.cursor])
    for _ in range(names.index("duckduckgo")):
        m.press("down")
    m.press("space")  # duckduckgo off
    for _ in range(names.index("brave") - names.index("duckduckgo")):
        m.press("down")
    m.press("space")  # brave on
    m.press("enter")
    assert repl.settings.searxng_engines == ["yandex", "brave"]
    assert make()[0].settings.searxng_engines == repl.settings.searxng_engines


def test_ticking_searxng_when_it_is_not_installed_asks_first(clean_env, monkeypatch):
    monkeypatch.setattr(Menu, "searxng_installed", lambda self: False)
    repl, _ = make()
    m = Menu(repl)
    m.press("enter")  # search with
    m.sub = 1  # searxng
    m.press("space")
    m.press("enter")
    view = drawn(m)
    assert m.asking == "install_searxng" and "Install it now?" in view and "y install now" in view
    m.press("down")  # not an answer: still asking, nothing moved or saved
    assert m.asking and saved() == ""
    m.press("n")
    assert not m.asking and not m.done and not repl.settings.searxng_local and saved() == ""
    assert "[ ] searxng" in drawn(m)  # left off
    m.press("space")
    m.press("enter")
    m.press("y")
    assert m.done and m.outcome == ("install_searxng", {"searxng", "wikipedia"}) and saved() == ""

def test_a_yes_installs_searxng_at_the_prompt_then_keeps_the_ticks(clean_env, monkeypatch):
    from retriever import searxng

    calls = []
    monkeypatch.setattr(searxng, "setup", lambda settings, say, download=None: (say("installed in 4.2 s"),
                                                                                 calls.append(settings), 6.0)[-1])
    repl, out = make()
    assert repl.install_searxng({"searxng"})
    s = repl.settings
    assert calls and calls[0].searxng_local and s.searxng_local and "searxng" in s.search_providers
    assert s.search_providers == ["searxng", "wikipedia"] and "SEARXNG_LOCAL=true" in saved()
    assert "installed in 4.2 s" in out.getvalue() and "SearXNG is ready" in out.getvalue()


def test_a_failed_install_leaves_searxng_off(clean_env, monkeypatch):
    from retriever import searxng

    def fail(settings, say, download=None):
        raise RuntimeError("uv failed (exit 2)")

    monkeypatch.setattr(searxng, "setup", fail)
    repl, out = make()
    assert not repl.install_searxng({"searxng", "yandex"})
    assert not repl.settings.searxng_local and saved() == ""
    assert "SearXNG was not installed: uv failed (exit 2)" in out.getvalue() and "install.log" in out.getvalue()


def test_the_human_checks_row_picks_what_to_do_and_its_limits_never_go_under_their_least(clean_env):
    repl, _ = make()
    assert "engine_check" not in [r.key for r in Menu(repl).rows]  # no SearXNG: nothing can ask for a check
    repl.keep({"searxng_local": True, "search_providers": ["searxng", "wikipedia"]})
    m = Menu(repl)
    go_to(m, "engine_check")
    assert "rest the engine" in row_line(m, "human checks")
    m.press("enter")
    view = drawn(m)
    assert "● rest the engine" in view and "○ let me solve it" in view
    assert all(text in view for text in ("most in a run", "most in 2 runs", "most in 5 runs", "‹ 2 ›", "‹ 3 ›"))

    def limits():
        s = repl.settings
        return s.checks_per_run, s.checks_per_2_runs, s.checks_per_5_runs

    for _ in range(2):
        m.press("down")
    m.press("left")
    assert limits() == (2, 2, 3) and "2 is the least" in drawn(m)
    m.press("right")
    assert limits() == (3, 3, 3)  # two runs in a row allow what one does
    m.press("left")
    assert limits() == (2, 3, 3)
    m.press("down")
    m.press("down")
    for key in ("right", "left", "left"):
        m.press(key)
    assert limits() == (2, 3, 3) and "3 is the least" in drawn(m)
    assert make()[0].settings.checks_per_2_runs == 3  # kept for the next session
    for _ in range(3):
        m.press("up")
    m.press("enter")
    assert repl.settings.engine_check == "solve" and "at most 2 in a run, 3 in 2, 3 in 5 in a row" in row_line(m, "human checks")
