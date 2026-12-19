import pytest

from retriever.config import BUDGET_PRESETS, config_file, load_settings


@pytest.fixture
def clean_env(tmp_path, monkeypatch):
    for key in list(__import__("os").environ):
        if key.startswith("RETRIEVER_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_defaults_need_no_configuration(clean_env):
    s = load_settings()
    assert s.budget == "standard"
    assert s.llm_base_url == "" and s.llm_model == ""  # detected at run time
    assert "ddgs" not in s.search_providers and s.search_fallback == ["wikipedia"]  # ddgs is deprecated


def test_the_archive_is_not_a_default_page_fallback(clean_env, monkeypatch):
    """It took up to 10 s a page and recovered nothing in tests; it stays available when asked for."""
    assert load_settings().page_fallbacks == ["provider", "doi", "browser", "reader"]
    monkeypatch.setenv("RETRIEVER_PAGE_FALLBACKS", '["reader", "archive"]')
    assert load_settings().page_fallbacks == ["reader", "archive"]


@pytest.mark.parametrize("budget", ["small", "standard", "large"])
def test_budget_presets_set_the_model_budgets(clean_env, budget):
    s = load_settings(budget=budget)
    for name, value in BUDGET_PRESETS[budget].items():
        assert getattr(s, name) == value
    assert set(BUDGET_PRESETS[budget]) == {"max_llm_calls", "max_run_tokens", "max_subquestions", "max_review_rounds",
                                           "max_rounds"}  # max_rounds: rounds mode's model calls
    assert s.max_rounds == s.max_review_rounds + 1  # the same research steps as the plan path at each budget


@pytest.mark.parametrize("budget", ["small", "standard", "large"])
def test_discovery_reads_the_same_at_every_budget(clean_env, budget):
    """Discovery is code: its amount of reading is fixed at the old standard values, whatever the model may spend."""
    s = load_settings(budget=budget)
    assert (s.pages_per_subquestion, s.page_candidates, s.passages_per_subquestion) == (5, 12, 8)


def test_an_old_depth_setting_no_longer_changes_anything(clean_env, monkeypatch):
    monkeypatch.setenv("RETRIEVER_DEPTH", "quick")
    s = load_settings()
    assert not hasattr(s, "depth") and s.budget == "standard"
    assert (s.pages_per_subquestion, s.passages_per_subquestion, s.max_llm_calls) == (5, 8, 50)


def test_explicit_values_beat_the_preset(clean_env, monkeypatch):
    monkeypatch.setenv("RETRIEVER_MAX_LLM_CALLS", "33")
    monkeypatch.setenv("RETRIEVER_PASSAGES_PER_SUBQUESTION", "6")
    s = load_settings(budget="large")
    assert s.max_llm_calls == 33 and s.passages_per_subquestion == 6
    assert s.max_subquestions == BUDGET_PRESETS["large"]["max_subquestions"]


def test_sources_in_order_config_file_then_dotenv_then_env(clean_env, monkeypatch):
    config_file().parent.mkdir(parents=True)
    config_file().write_text("RETRIEVER_LLM_MODEL=from-file\nRETRIEVER_BRAVE_API_KEY=k\nRETRIEVER_BUDGET=small\n")
    (clean_env / ".env").write_text("RETRIEVER_BUDGET=large\n")
    s = load_settings()
    assert s.budget == "large"
    assert s.brave_api_key == "k"
    assert s.max_llm_calls == BUDGET_PRESETS["large"]["max_llm_calls"]
    monkeypatch.setenv("RETRIEVER_BUDGET", "standard")
    assert load_settings().budget == "standard"
    assert load_settings(budget="small").budget == "small"


def test_the_model_is_read_from_the_config_file_only(clean_env, monkeypatch):
    (clean_env / ".env").write_text("RETRIEVER_LLM_MODEL=from-dotenv\n")
    monkeypatch.setenv("RETRIEVER_LLM_MODEL", "from-env")
    assert load_settings().llm_model == ""  # picked in the console, never from .env or the environment
    config_file().parent.mkdir(parents=True)
    config_file().write_text("RETRIEVER_LLM_MODEL=from-file\n")
    assert load_settings().llm_model == "from-file"
    assert load_settings(llm_model="from-arg").llm_model == "from-arg"


def test_unprefixed_names_are_ignored(clean_env, monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "old-style")
    assert load_settings().llm_model == ""



def test_mock_is_the_default_until_a_model_key_or_model_is_set(clean_env, monkeypatch):
    assert load_settings().mock_llm is True  # no model key, no model picked: search only
    assert load_settings(llm_model="m").mock_llm is False
    monkeypatch.setenv("RETRIEVER_LLM_API_KEY", "sk-x")
    assert load_settings().mock_llm is False
    monkeypatch.setenv("RETRIEVER_MOCK_LLM", "true")
    assert load_settings().mock_llm is True
