"""Settings by name: parsing what is typed, writing it so load_settings reads it back, and telling
where a value comes from."""

from __future__ import annotations

import os

import pytest

from retriever import settings_edit as edit
from retriever.config import config_file, load_settings


@pytest.fixture
def clean_env(tmp_path, monkeypatch):
    for key in list(os.environ):
        if key.startswith("RETRIEVER_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_names_are_found_whatever_their_case_dashes_or_prefix():
    assert edit.check_name("Web-Scraping") == "web_scraping"
    assert edit.check_name("RETRIEVER_DDGS_BACKENDS") == "ddgs_backends"
    with pytest.raises(edit.SettingError, match="Did you mean: web_scraping"):
        edit.check_name("scraping")
    with pytest.raises(edit.SettingError, match="No setting named"):
        edit.check_name("zzz")


@pytest.mark.parametrize(("name", "text", "value"), [
    ("ddgs_backends", "yandex, bing", ["yandex", "bing"]),
    ("ddgs_backends", '["yandex","bing"]', ["yandex", "bing"]),
    ("folders", "[]", []),
    ("folders", "", []),
    ("retry_failed_pages", "off", False),
    ("retry_failed_pages", "Yes", True),
    ("max_llm_calls", "70", 70),
    ("support_threshold", "0.7", 0.7),
    ("web_scraping", "on", "on"),
    ("embedding_model", '""', ""),
    ("llm_model", "qwen/qwen-2.5-72b-instruct", "qwen/qwen-2.5-72b-instruct"),
])
def test_typed_values_are_parsed_for_their_setting(name, text, value):
    assert edit.parse_value(name, text) == value


def test_a_value_the_setting_does_not_take_is_refused_with_what_it_takes():
    with pytest.raises(edit.SettingError, match="auto, on, off"):
        edit.parse_value("web_scraping", "sometimes")
    with pytest.raises(edit.SettingError, match="switch: on or off"):
        edit.parse_value("retry_failed_pages", "maybe")
    with pytest.raises(edit.SettingError, match="max_llm_calls"):
        edit.parse_value("max_llm_calls", "many")


def test_ranges_are_checked_when_the_settings_are_built(clean_env):
    with pytest.raises(edit.SettingError, match="greater than or equal to 5"):
        edit.build({"max_llm_calls": 3})


def test_saved_values_are_read_back_by_load_settings(clean_env):
    values = {
        "web_scraping": "off",
        "ddgs_backends": ["yandex", "bing"],
        "embedding_model": "",  # empty, not missing: the default must not come back
        "user_agent": "my agent (test) #1",
        "retry_failed_pages": False,
        "max_llm_calls": 70,
    }
    edit.save(values)
    s = load_settings()
    assert {name: getattr(s, name) for name in values} == values
    edit.unset(["web_scraping", "embedding_model"])
    s = load_settings()
    assert s.web_scraping == "auto" and s.embedding_model == "minishlab/potion-base-8M"
    assert s.ddgs_backends == ["yandex", "bing"]


def test_where_a_value_comes_from_follows_load_settings(clean_env, monkeypatch):
    assert edit.source("web_scraping", {}) == "default"
    assert edit.source("max_llm_calls", {}, load_settings(budget="large")) == "budget (large)"
    edit.save({"web_scraping": "on"})
    assert edit.source("web_scraping", {}) == "config file"
    (clean_env / ".env").write_text("RETRIEVER_WEB_SCRAPING=off\n")
    assert edit.source("web_scraping", {}) == ".env"
    assert edit.overridden("web_scraping") == "RETRIEVER_WEB_SCRAPING in ./.env"
    monkeypatch.setenv("RETRIEVER_WEB_SCRAPING", "auto")
    assert edit.source("web_scraping", {}) == "environment"
    assert edit.source("web_scraping", {"web_scraping": "on"}) == "session"
    assert edit.build({"web_scraping": "on"}).web_scraping == "on"  # the session wins


def test_keys_are_shown_by_their_last_characters_only():
    assert edit.show("exa_api_key", "exa-0123456789abcd") == "••••••abcd"
    assert edit.show("exa_api_key", "short") == "••••••"
    assert edit.show("exa_api_key", "exa-0123456789abcd", reveal=True) == "exa-0123456789abcd"
    assert edit.show("exa_api_key", "") == '""'
    assert edit.show("ddgs_backends", ["yandex"]) == '["yandex"]'


def test_the_config_file_written_is_the_one_setup_writes(clean_env):
    path = edit.save({"web_scraping": "off"})
    assert path == config_file() and "RETRIEVER_WEB_SCRAPING=off" in path.read_text(encoding="utf-8")
