"""The real `retriever` command, run as a user would, against fake model, search and web servers.

These catch what unit tests with fakes inside the process cannot: settings read from the
environment, the endpoint check, retries on real HTTP errors, page download and parsing, the
answer check over HTTP, the folder commands and the JSON output.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from tests.e2e.fake_services import FILE_TEXT, FakeServices


@pytest.fixture
def fake():
    with FakeServices() as services:
        yield services


def pick_model(config_dir) -> None:
    """The model is read from the config file only, as the console's menu saves it."""
    config_dir.mkdir(parents=True, exist_ok=True)
    path = config_dir / "config.env"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if "RETRIEVER_LLM_MODEL=" not in text:
        path.write_text(text + "RETRIEVER_LLM_MODEL=fake-model\n", encoding="utf-8")


def run(fake: FakeServices, home, *args: str, mode: str | None = "plan") -> subprocess.CompletedProcess:
    pick_model(home / "config")
    env = {k: v for k, v in os.environ.items() if not k.startswith("RETRIEVER_")}
    env.update({
        "RETRIEVER_CONFIG_DIR": str(home / "config"),
        "RETRIEVER_LLM_BASE_URL": f"{fake.base}/v1",
        "RETRIEVER_MODE": "plan",  # these tests drive the plan path; test_rounds_is_the_default runs rounds
        "RETRIEVER_LLM_API_KEY": "not-needed",
        "RETRIEVER_SEARCH_PROVIDERS": '["searxng"]',
        "RETRIEVER_SEARCH_FALLBACK": "[]",  # no real search engine from the tests
        "RETRIEVER_SEARXNG_URL": fake.base,
        "RETRIEVER_ANSWER_CHECK": "hhem",
        "RETRIEVER_HHEM_MODEL": "",  # no model offline: the answer must say it was not checked
        "NO_PROXY": "127.0.0.1,localhost",
        "no_proxy": "127.0.0.1,localhost",
        "PYTHONIOENCODING": "utf-8",
    })
    if mode is None:  # no RETRIEVER_MODE at all: the built-in default
        env.pop("RETRIEVER_MODE")
    return subprocess.run([sys.executable, "-m", "retriever", *args], cwd=home, env=env, capture_output=True, check=False,
                          text=True, encoding="utf-8", timeout=120)


def ask(fake, home, question: str, *flags: str) -> dict:
    done = run(fake, home, "-b", "small", "--no-clarify", "-q", "--json", *flags, question)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_a_web_question_is_answered_with_a_checked_citation(fake, tmp_path):
    report = ask(fake, tmp_path, "How tall is the Eiffel Tower?")
    assert [c["url"] for c in report["claims"]] == [f"{fake.base}/eiffel"]
    assert "330 metres tall" in report["markdown"]
    # without the HHEM model the answer is shown, marked as not checked; no model call stands in
    assert "answer not checked against its sources" in report["markdown"]
    assert report["stats"]["answer_check"].startswith("not checked")
    assert report["stats"]["statements_removed"] == 0 and "Lyon" in report["markdown"]
    # the conversion was worked out by code, shown with how, and kept
    assert "About 1,083 feet. (calculated: 330 m = 1,083 ft)" in report["markdown"]
    assert report["stats"]["calculations"] == 1
    # tokens are recorded per stage, and the stages add up to the run's totals
    stages = report["stats"]["stages"]
    assert {"plan", "extract", "write"} <= set(stages) and "answer_check" not in stages
    assert sum(st["calls"] for st in stages.values()) == report["stats"]["llm_calls"]
    assert sum(st["prompt_tokens"] for st in stages.values()) == report["stats"]["prompt_tokens"]
    assert all(0 < st["instruction_tokens"] <= st["prompt_tokens"] for st in stages.values())
    # the 429 was retried and the refused reasoning setting was replaced, without failing the run
    assert fake.refused[:2] == ["429", "reasoning_effort none"]
    assert fake.calls[:2] == ["Plan", "ClaimExtraction"] and fake.calls[-1] == "AnswerDraft"  # nothing after writing


def test_rounds_is_the_default(fake, tmp_path):
    """With no mode set, a question runs rounds mode: one RoundReply call, no plan."""
    done = run(fake, tmp_path, "-b", "small", "--no-clarify", "-q", "--json", "How tall is the Eiffel Tower?", mode=None)
    assert done.returncode == 0, done.stderr
    report = json.loads(done.stdout)
    assert "RoundSentenceReply" in fake.calls and "Plan" not in fake.calls
    assert "330 metres tall" in report["markdown"]
    assert [c["url"] for c in report["claims"]] == [f"{fake.base}/eiffel"]


def test_folders_are_added_searched_without_the_web_and_removed(fake, tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "trip.md").write_text(FILE_TEXT, encoding="utf-8")

    added = run(fake, tmp_path, "add", str(notes))
    assert added.returncode == 0, added.stderr
    assert "notes" in run(fake, tmp_path, "folders").stdout

    report = ask(fake, tmp_path, "When is our visit to the Eiffel Tower booked?", "--sources", "local")
    claim = report["claims"][0]
    assert claim["url"].startswith("file:") and claim["url"].endswith("trip.md") and claim["line"] == 5
    assert "14 March 2027" in report["markdown"]
    assert fake.web == []  # nothing was searched or fetched on the web

    assert run(fake, tmp_path, "remove", str(notes)).returncode == 0
    assert "notes" not in run(fake, tmp_path, "folders").stdout


def test_in_auto_mode_a_question_the_files_answer_does_not_read_web_pages(fake, tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "trip.md").write_text(FILE_TEXT, encoding="utf-8")
    report = ask(fake, tmp_path, "When is our visit to the Eiffel Tower booked?", "--folder", str(notes))
    assert [c["url"].split(":")[0] for c in report["claims"]] == ["file"]
    assert not any(path.startswith("/eiffel") for path in fake.web)  # the scout may search; no page is read


def test_one_added_file_answers_a_question_and_is_cited(fake, tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "trip.md").write_text(FILE_TEXT, encoding="utf-8")
    (notes / "other.md").write_text("Our visit to the Louvre is not booked yet.", encoding="utf-8")
    added = run(fake, tmp_path, "add", str(notes / "trip.md"))  # one file, not its folder
    assert added.returncode == 0, added.stderr
    assert "trip.md" in run(fake, tmp_path, "folders").stdout
    report = ask(fake, tmp_path, "When is our visit to the Eiffel Tower booked?", "--sources", "local")
    assert {c["url"].rsplit("/", 1)[-1] for c in report["claims"]} == {"trip.md"}
    assert "14 March 2027" in report["markdown"]


def test_the_console_changes_a_setting_then_answers_with_it(fake, tmp_path):
    """`retriever` with no question, its lines piped in: two settings, a question, save, quit."""
    pick_model(tmp_path / "config")
    env = {k: v for k, v in os.environ.items() if not k.startswith("RETRIEVER_")}
    env.update({
        "RETRIEVER_CONFIG_DIR": str(tmp_path / "config"),
        "RETRIEVER_LLM_BASE_URL": f"{fake.base}/v1",
        "RETRIEVER_MODE": "plan",  # these tests drive the plan path; test_rounds_is_the_default runs rounds
        "RETRIEVER_SEARCH_PROVIDERS": '["searxng"]',
        "RETRIEVER_SEARCH_FALLBACK": "[]",
        "RETRIEVER_SEARXNG_URL": fake.base,
        "RETRIEVER_HHEM_MODEL": "",
        "NO_PROXY": "127.0.0.1,localhost",
        "no_proxy": "127.0.0.1,localhost",
        "PYTHONIOENCODING": "utf-8",
    })
    lines = "scraping on\nbudget small\nHow tall is the Eiffel Tower?\nsave\nquit\n"
    done = subprocess.run([sys.executable, "-m", "retriever", "--no-clarify", "-q"], cwd=tmp_path, env=env,
                          input=lines, capture_output=True, check=False, text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    assert "web_scraping → on" in done.stdout and "330 metres tall" in done.stdout
    saved = (tmp_path / "config" / "config.env").read_text(encoding="utf-8")
    assert "RETRIEVER_WEB_SCRAPING=on" in saved and "RETRIEVER_BUDGET=small" in saved


def test_config_set_writes_the_config_file(fake, tmp_path):
    done = run(fake, tmp_path, "config", "set", "web_scraping", "off")
    assert done.returncode == 0, done.stderr
    assert "RETRIEVER_WEB_SCRAPING=off" in (tmp_path / "config" / "config.env").read_text(encoding="utf-8")
    done = run(fake, tmp_path, "config", "get", "web_scraping")
    assert "web_scraping = off" in done.stdout and "config file" in done.stdout
