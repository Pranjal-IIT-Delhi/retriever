import os

from retriever.wizard import read_config, write_config


def test_write_config_merges_and_removes(tmp_path):
    path = tmp_path / "sub" / "config.env"
    write_config(path, {"RETRIEVER_LLM_MODEL": "m1", "RETRIEVER_BRAVE_API_KEY": "k"})
    write_config(path, {"RETRIEVER_LLM_MODEL": "m2", "RETRIEVER_BRAVE_API_KEY": None, "RETRIEVER_DEPTH": "quick"})
    assert read_config(path) == {"RETRIEVER_LLM_MODEL": "m2", "RETRIEVER_DEPTH": "quick"}
    if os.name == "posix":
        assert (path.stat().st_mode & 0o777) == 0o600


def test_read_config_ignores_comments_and_blank_lines(tmp_path):
    path = tmp_path / "config.env"
    path.write_text("# note\n\nRETRIEVER_LLM_MODEL = m \nnot a setting\n")
    assert read_config(path) == {"RETRIEVER_LLM_MODEL": "m"}


def test_budget_step_saves_a_budget_and_drops_an_old_depth(monkeypatch):
    from retriever import wizard

    monkeypatch.setattr(wizard.Prompt, "ask", lambda *a, **k: "small")
    assert wizard._budget_step({"RETRIEVER_DEPTH": "quick"}) == {"RETRIEVER_BUDGET": "small", "RETRIEVER_DEPTH": None}
    monkeypatch.setattr(wizard.Prompt, "ask", lambda *a, **k: "standard")
    assert wizard._budget_step({}) == {"RETRIEVER_BUDGET": None, "RETRIEVER_DEPTH": None}  # the default needs no line
