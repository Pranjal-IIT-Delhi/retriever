"""The eval harness and its test folder (no model needed)."""

import importlib.util
import json
from pathlib import Path

import pytest

from retriever.local import LocalIndex

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "evals" / "folder"
QUESTIONS = [json.loads(line) for line in (ROOT / "evals" / "folder_questions.jsonl").read_text().splitlines() if line]


def load_run_evals():
    spec = importlib.util.spec_from_file_location("run_evals", ROOT / "evals" / "run_evals.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sources_are_graded_by_where_the_facts_came_from():
    sources_ok = load_run_evals().sources_ok
    assert sources_ok("local", True, False) and sources_ok("web", False, True) and sources_ok("both", True, True)
    assert not sources_ok("both", True, False) and not sources_ok("web", True, False)


def test_the_folder_never_contains_what_must_come_from_the_web():
    """The web part of each "both" question (and the Moon landing year) must not be in the files."""
    text = " ".join(p.read_text(encoding="utf-8") for p in FOLDER.rglob("*") if p.is_file()).lower()
    for word in ("norway", "portugal", "carothers", "1969"):
        assert word not in text


@pytest.fixture
def folder_index(settings, tmp_path):
    index = LocalIndex(tmp_path / "index.sqlite3", settings)
    index.update([str(FOLDER)])
    return index


@pytest.mark.parametrize("item", QUESTIONS, ids=[q["id"] for q in QUESTIONS])
def test_questions_find_files_only_when_the_files_can_help(folder_index, item):
    hits = folder_index.search(item["question"], [str(FOLDER)], 5)
    if item["expect_sources"] == "web":
        assert hits == []
    else:
        assert hits, item["id"]
        assert all("bread" not in h.url for h in hits)
