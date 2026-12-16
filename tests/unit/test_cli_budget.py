"""The command line's --budget sets the model's budget only (retriever/cli.py)."""

import pytest

from retriever import cli


class Stop(Exception):
    pass


def test_budget_flag_reaches_the_settings(monkeypatch):
    seen = {}

    def fake(**kwargs):
        seen.update(kwargs)
        raise Stop

    monkeypatch.setattr(cli, "load_settings", fake)
    with pytest.raises(Stop):
        cli._ask(["--budget", "small", "a question"])
    assert seen["budget"] == "small"


def test_the_old_depth_flag_is_gone(capsys):
    with pytest.raises(SystemExit):
        cli._ask(["--depth", "quick", "a question"])
    assert "unrecognized arguments: --depth" in capsys.readouterr().err
