"""The console (`retriever` with no question): commands change the session's settings, /save keeps
them, and anything else is a question run with the session's settings."""

from __future__ import annotations

import io
import os
from types import SimpleNamespace

import pytest
from rich.console import Console

from retriever import cli
from retriever.config import config_file, load_settings
from retriever.repl import Repl, providers_table


@pytest.fixture
def clean_env(tmp_path, monkeypatch):
    for key in list(os.environ):
        if key.startswith("RETRIEVER_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def make(questions: list | None = None) -> tuple[Repl, io.StringIO]:
    buffer = io.StringIO()
    out = Console(file=buffer, width=200, color_system=None)

    def run_question(settings, question):
        questions.append((settings, question))
        return SimpleNamespace(markdown=f"# {question}\n\nAn answer.\n")

    return Repl(out, run_question=run_question if questions is not None else None), buffer


def test_set_changes_the_session_only_until_save(clean_env):
    repl, out = make()
    repl.handle("set web_scraping off")
    assert repl.settings.web_scraping == "off" and repl.session == {"web_scraping": "off"}
    assert "this session" in out.getvalue() and "Only Wikipedia" in out.getvalue()
    assert not config_file().exists() and load_settings().web_scraping == "auto"
    repl.handle("save")
    assert repl.session == {} and repl.settings.web_scraping == "off"
    assert load_settings().web_scraping == "off"


def test_a_refused_value_changes_nothing(clean_env):
    repl, out = make()
    repl.handle("set max_llm_calls 3")
    repl.handle("scraping sometimes")
    repl.handle("engines nosuchengine")
    assert repl.session == {} and repl.settings.max_llm_calls == 50
    text = out.getvalue()
    assert "greater than or equal to 5" in text and "auto, on, off" in text and "unknown nosuchengine" in text


def test_shortcuts_show_or_set(clean_env):
    repl, out = make()
    repl.handle("scraping")
    assert "web_scraping = auto" in out.getvalue()
    repl.handle("scraping on")
    repl.handle("engines yandex,bing")
    repl.handle("budget large")
    assert (repl.settings.web_scraping, repl.settings.ddgs_backends, repl.settings.budget) == (
        "on", ["yandex", "bing"], "large")
    assert repl.settings.max_llm_calls == 120  # the budget preset follows the session's budget


def test_reset_and_unset(clean_env):
    repl, _ = make()
    repl.handle("set web_scraping off")
    repl.handle("set budget small")
    repl.handle("reset budget")
    assert repl.session == {"web_scraping": "off"}
    repl.handle("save")
    repl.handle("unset web_scraping")
    assert repl.settings.web_scraping == "auto" and load_settings().web_scraping == "auto"
    repl.handle("set budget small")
    repl.handle("reset")
    assert repl.session == {}


def test_settings_lists_values_and_where_they_come_from(clean_env):
    repl, out = make()
    repl.handle("set ddgs_backends yandex")
    repl.handle("settings ddgs_back")
    text = out.getvalue()
    assert "ddgs_backends" in text and '["yandex"]' in text and "session" in text and "web_scraping" not in text
    repl.handle("show web-scraping")
    assert "RETRIEVER_WEB_SCRAPING" in out.getvalue() and "takes: auto, on, off" in out.getvalue()


def test_providers_show_what_runs_first_and_what_waits(clean_env):
    s = load_settings(exa_api_key="k", web_scraping="on")
    out = Console(file=io.StringIO(), width=200, color_system=None)
    out.print(providers_table(s))
    rows = {line.split()[0]: line for line in out.file.getvalue().splitlines()[1:] if line.strip()}
    assert "first" in rows["ddgs"] and "first" in rows["wikipedia"] and "fallback" in rows["exa"]
    assert "no key" in rows["brave"]
    out = Console(file=io.StringIO(), width=200, color_system=None)
    out.print(providers_table(load_settings(exa_api_key="k", web_scraping="off")))
    assert "web scraping is off" in out.file.getvalue()


def test_a_line_without_a_slash_is_a_question_run_with_the_session_settings(clean_env, tmp_path):
    asked: list = []
    repl, _ = make(asked)
    repl.handle("set web_scraping off")
    repl.handle("How tall is the Eiffel Tower?")
    assert asked[0][1] == "How tall is the Eiffel Tower?" and asked[0][0].web_scraping == "off"
    repl.handle(f"write {tmp_path / 'my answer.md'}")  # a Windows path keeps its backslashes, a space stays
    assert (tmp_path / "my answer.md").read_text(encoding="utf-8").startswith("# How tall")


def test_unknown_commands_guide_and_quit(clean_env):
    repl, out = make()
    assert repl.handle("/frobnicate") is True and "Unknown command" in out.getvalue()
    repl.handle("guide")
    text = out.getvalue()
    assert "Your settings" in text and "Change them" in text and "on | off | auto" in text
    assert repl.handle("quit") is False and repl.handle("exit") is False and repl.handle("/quit") is False
    assert repl.handle("") is True


def test_guide_shows_the_current_values_and_marks_session_changes(clean_env):
    repl, out = make()
    repl.handle("scraping off")
    repl.handle("budget large")
    out.seek(0)
    out.truncate(0)
    repl.handle("guide")
    lines = out.getvalue().splitlines()
    scraping = next(line for line in lines if line.strip().startswith("web scraping"))
    budget = next(line for line in lines if line.strip().startswith("budget") and "model calls" in line)
    assert "off •" in scraping and "large •" in budget and "120 model calls" in budget
    assert "changed this session (2)" in out.getvalue() and "Only Wikipedia is searched" in out.getvalue()


@pytest.mark.parametrize("line", [
    "guide", "help", "save", "quit", "providers", "scraping", "scraping off", "Scraping ON", "budget large",
    "mode rounds", "rerank off", "engines yandex, bing", "engines", "engines nosuchengine", "settings",
    "settings search", "show rerank", "set web_scraping off", "set ddgs_backends yandex,bing", "reset",
    "reset budget", "unset web_scraping", "write answer.md", r"write C:\Users\me\answer.md", "/scraping off",
    "/anything at all",
])
def test_these_lines_are_commands(line):
    from retriever.repl import parse_command

    assert parse_command(line) is not None


@pytest.mark.parametrize("line", [
    "How tall is the Eiffel Tower?", "set theory in one paragraph", "mode of transport in Delhi",
    "budget of the Indian railways in 2024", "scraping laws in the EU", "save the whales campaign history",
    "guide to Rome for three days", "show me the tallest building", "write a haiku about rain",
    "engines of the Boeing 747", "settings of the Lord of the Rings", "scraping off?", "quit smoking tips",
    "ask guide", "providers of 5G in India",
])
def test_these_lines_are_questions(line):
    from retriever.repl import parse_command

    assert parse_command(line) is None


def test_ask_in_front_runs_the_rest_as_a_question(clean_env):
    asked: list = []
    repl, _ = make(asked)
    repl.handle("ask guide")
    assert asked[0][1] == "guide"


def test_config_is_a_command_and_config_questions_are_questions():
    assert cli.is_command(["config"]) and cli.is_command(["config", "set", "web_scraping", "off"])
    assert cli.is_command(["config", "list"])
    assert not cli.is_command(["config", "files", "for", "nginx?"])


def test_config_command_sets_gets_and_unsets(clean_env, capsys):
    cli.main(["config", "set", "web_scraping", "off"])
    assert load_settings().web_scraping == "off"
    cli.main(["config", "get", "web_scraping"])
    assert "web_scraping = off" in capsys.readouterr().out
    cli.main(["config", "unset", "web_scraping"])
    assert load_settings().web_scraping == "auto"
    with pytest.raises(SystemExit):
        cli.main(["config", "set", "web_scraping", "sometimes"])
    with pytest.raises(SystemExit):
        cli.main(["config", "set", "ddgs_backends", "nosuchengine"])
    assert not config_file().read_text(encoding="utf-8").count("DDGS_BACKENDS")


def test_the_console_reads_lines_until_quit(clean_env, monkeypatch):
    from retriever import repl as repl_module

    lines = iter(["set web_scraping on", "quit", "never read"])
    buffer = io.StringIO()
    out = Console(file=buffer, width=200, color_system=None)
    monkeypatch.setattr(out, "input", lambda prompt="": next(lines))
    repl_module.run(out, {"budget": "small"}, lambda settings, question: None)
    assert "web_scraping → on" in buffer.getvalue() and "type guide" in buffer.getvalue()
