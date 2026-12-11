import pytest

from retriever.config import DEPTH_PRESETS, config_file, load_settings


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
    assert s.depth == "standard"
    assert s.llm_base_url == "" and s.llm_model == ""  # detected at run time
    assert s.search_providers[-1] == "ddgs"


@pytest.mark.parametrize("depth", ["quick", "standard", "thorough"])
def test_depth_presets_set_budgets(clean_env, depth):
    s = load_settings(depth=depth)
    for name, value in DEPTH_PRESETS[depth].items():
        assert getattr(s, name) == value


def test_explicit_values_beat_the_preset(clean_env, monkeypatch):
    monkeypatch.setenv("RETRIEVER_MAX_LLM_CALLS", "33")
    s = load_settings(depth="thorough")
    assert s.max_llm_calls == 33
    assert s.max_subquestions == DEPTH_PRESETS["thorough"]["max_subquestions"]


def test_sources_in_order_config_file_then_dotenv_then_env(clean_env, monkeypatch):
    config_file().parent.mkdir(parents=True)
    config_file().write_text("RETRIEVER_LLM_MODEL=from-file\nRETRIEVER_BRAVE_API_KEY=k\nRETRIEVER_DEPTH=quick\n")
    (clean_env / ".env").write_text("RETRIEVER_LLM_MODEL=from-dotenv\n")
    s = load_settings()
    assert s.llm_model == "from-dotenv"
    assert s.brave_api_key == "k"
    assert s.max_llm_calls == DEPTH_PRESETS["quick"]["max_llm_calls"]
    monkeypatch.setenv("RETRIEVER_LLM_MODEL", "from-env")
    assert load_settings().llm_model == "from-env"
    assert load_settings(llm_model="from-arg", depth=None).llm_model == "from-arg"


def test_unprefixed_names_are_ignored(clean_env, monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "old-style")
    assert load_settings().llm_model == ""
