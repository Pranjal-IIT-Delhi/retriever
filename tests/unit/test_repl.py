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

    def run_question(settings, question, conversation=None):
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
    s = load_settings(exa_api_key="k", web_scraping="on", searxng_local=True)
    out = Console(file=io.StringIO(), width=200, color_system=None)
    out.print(providers_table(s))
    rows = {line.split()[0]: line for line in out.file.getvalue().splitlines()[1:] if line.strip()}
    assert "first" in rows["searxng"] and "first" in rows["wikipedia"] and "fallback" in rows["exa"]
    assert "ddgs" not in rows  # deprecated: not listed by default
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
    "/anything at all", "paid off", "paid", "paid_search on", "mock_llm on", "mock off", "test", "tests",
    "test simpleqa", "test simpleqa 5",
])
def test_these_lines_are_commands(line):
    from retriever.repl import parse_command

    assert parse_command(line) is not None


@pytest.mark.parametrize("line", [
    "How tall is the Eiffel Tower?", "set theory in one paragraph", "mode of transport in Delhi",
    "budget of the Indian railways in 2024", "scraping laws in the EU", "save the whales campaign history",
    "guide to Rome for three days", "show me the tallest building", "write a haiku about rain",
    "engines of the Boeing 747", "settings of the Lord of the Rings", "scraping off?", "quit smoking tips",
    "ask guide", "providers of 5G in India", "paid leave rules in India", "test cricket scores today",
    "mock interview questions for data science", "test simpleqa?",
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


@pytest.mark.parametrize("key", [KeyboardInterrupt, EOFError])
def test_ctrl_c_leaves_the_console_and_the_top_line_says_so(clean_env, monkeypatch, key):
    """2026-12-20: leaving took typing exit. Ctrl+C at the prompt leaves on Windows, macOS and Linux
    (Ctrl+D too, where the terminal sends it as the end of input), and the opening line names it."""
    from retriever import repl as repl_module

    asked = []

    def press(prompt=""):
        if asked:
            raise key
        asked.append(prompt)
        return "set web_scraping on"

    buffer = io.StringIO()
    out = Console(file=buffer, width=200, color_system=None)
    monkeypatch.setattr(out, "input", press)
    repl_module.run(out, {}, lambda settings, question: None)
    assert "Ctrl+C to leave" in buffer.getvalue() and buffer.getvalue().endswith("\n")
    assert "Ctrl+C" in repl_module.welcome(interactive=True).renderables[1].plain


def test_paid_search_and_mock_llm_from_the_console(clean_env):
    repl, out = make()
    repl.handle("paid off")
    repl.handle("mock_llm on")
    assert repl.settings.paid_search is False and repl.settings.mock_llm is True
    assert "paid_search → off" in out.getvalue() and "search only" in out.getvalue()
    out.seek(0)
    out.truncate(0)
    repl.handle("guide")
    lines = out.getvalue().splitlines()
    assert "off •" in next(line for line in lines if line.strip().startswith("paid search"))
    assert "on •" in next(line for line in lines if line.strip().startswith("mock llm"))
    assert "not called" in next(line for line in lines if line.strip().startswith("model"))
    repl.handle("mock off")
    assert repl.settings.mock_llm is False


def test_guide_says_where_the_mode_comes_from(clean_env):
    repl, out = make()
    repl.handle("guide")
    mode = next(line for line in out.getvalue().splitlines() if line.strip().startswith("mode"))
    assert "rounds" in mode and "default" in mode
    (clean_env / ".env").write_text("RETRIEVER_MODE=plan\n", encoding="utf-8")
    repl, out = make()
    repl.handle("guide")
    mode = next(line for line in out.getvalue().splitlines() if line.strip().startswith("mode"))
    assert "plan" in mode and "from .env" in mode and "default" not in mode


def test_rounds_is_the_default_mode(clean_env):
    from retriever.config import Settings
    assert Settings(_env_file=None).mode == "rounds"


FAKE_RUNNER = """
import json
from pathlib import Path


def load_items(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


async def evaluate(item, settings, on_event=None):
    if item["id"] == "q3":
        return {"id": item["id"], "error": "search failed"}
    found = item["id"] == "q1"
    return {"id": item["id"], "search_only": True, "passages": 3, "pages_read": 2, "found": found,
            "seconds": 1.0, "mode": "search only" if settings.mock_llm else settings.mode}


def save(path, rows, settings):
    Path(path).write_text(json.dumps({"rows": rows}), encoding="utf-8")


def result_line(row):
    return "done"
"""


def test_test_lists_the_sets_and_runs_one_with_one_report(clean_env, monkeypatch):
    evals = clean_env / "evals"
    evals.mkdir()
    (evals / "run_evals.py").write_text(FAKE_RUNNER, encoding="utf-8")
    (evals / "tiny_questions.jsonl").write_text("".join(
        f'{{"id": "q{i}", "question": "Question {i}?", "expected_any": ["x"]}}\n' for i in range(1, 5)),
        encoding="utf-8")
    (evals / "cases.jsonl").write_text('{"statement": "not a question set"}\n', encoding="utf-8")
    monkeypatch.setenv("RETRIEVER_EVALS_DIR", str(evals))
    monkeypatch.delitem(__import__("sys").modules, "run_evals", raising=False)
    repl, out = make()
    repl.handle("test")
    assert "tiny" in out.getvalue() and "cases" not in out.getvalue()
    repl.handle("test nosuchset")
    assert "No question set named nosuchset" in out.getvalue()
    repl.handle("mock_llm on")
    repl.handle("test tiny 3")
    report = out.getvalue().split("tiny · search only")[-1]
    for row in ("found        1", "not found    1", "no passages  0", "not graded   0", "failed       1"):
        assert row in report
    assert "0 model calls" in report and "saved to" in report
    saved = list((evals / "results").glob("tiny-*.json"))
    assert len(saved) == 1


def test_every_run_reports_the_same_outcome_rows():
    from retriever.suites import OUTCOMES, outcome, outcome_counts

    rows = [{"id": "a", "answered": True, "correct": True}, {"id": "b", "answered": True, "correct": False},
            {"id": "c", "answered": True, "correct": False, "needs_review": True},
            {"id": "d", "answered": False, "correct": False}, {"id": "e", "answered": True},
            {"id": "f", "error": "boom"}, {"id": "g", "answered": False, "correct": True, "abstained": True}]
    assert [outcome(r) for r in rows] == ["correct", "incorrect", "needs review", "no answer", "not graded",
                                          "failed", "correct"]
    assert list(outcome_counts(rows)) == [o[0] for o in OUTCOMES]
    assert list(outcome_counts(rows[:1])) == [o[0] for o in OUTCOMES]  # zeros included


def test_the_console_lists_the_older_48_and_the_141_verified_questions_graded():
    """2026-12-18: the Tests list had no 48-question set (web30 and SimpleQA with expected answers)
    and the 141 checked questions only without their answers (heldout, not graded)."""
    import json
    from pathlib import Path

    from retriever.suites import count_questions, question_sets

    sets = question_sets(Path(__file__).resolve().parents[2] / "evals")
    for name, size in (("older48", 48), ("verified", 141)):
        assert count_questions(sets[name]) == size
        rows = [json.loads(line) for line in sets[name].read_text(encoding="utf-8").splitlines() if line.strip()]
        assert all(r.get("expected_any") or r.get("expect_no_answer") for r in rows)  # 9 have no true answer
    held_out_file = Path(__file__).resolve().parents[2] / "evals" / "heldout_questions.jsonl"
    held_out = {json.loads(line)["id"] for line in held_out_file.read_text(encoding="utf-8").splitlines() if line}
    assert held_out == {json.loads(line)["id"] for line in sets["verified"].read_text(encoding="utf-8").splitlines()}


def test_every_set_in_the_tests_list_carries_its_answers():
    """2026-12-19: the 141 questions without their answers (heldout) were in the Tests list beside the
    verified set and graded nothing. Every listed set gives each question an expected answer, unless the
    question has no true answer (expect_no_answer) or is open-ended (kind open)."""
    import json
    from pathlib import Path

    from retriever.suites import question_sets

    sets = question_sets(Path(__file__).resolve().parents[2] / "evals")
    assert "heldout" not in sets and "verified" in sets
    for name, path in sets.items():
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        bare = [r["id"] for r in rows if not (r.get("expected_any") or r.get("expected_all") or r.get("expect_no_answer")
                                             or r.get("kind") == "open")]
        assert not bare, f"{name}: no expected answer for {bare[:5]}"
    gen_041 = next(json.loads(line) for line in sets["verified"].read_text(encoding="utf-8").splitlines() if '"gen-041"' in line)
    assert gen_041["expected_any"] == ["111-129 mph"]
