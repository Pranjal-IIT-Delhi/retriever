"""Eval results for the assumption checks.

Which results are checked, in order:
1. with `--live` (or `--all`): the evals are run now with your configured model (costs tokens);
2. the files given with `--results FILE` (repeatable);
3. otherwise the newest file in evals/results/ for each question set.
With none of these, the checks are skipped and say how to get results.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EVALS = ROOT / "evals"
RESULTS = EVALS / "results"


def question_ids(name: str) -> list[dict]:
    return [json.loads(line) for line in (EVALS / name).read_text(encoding="utf-8").splitlines() if line.strip()]


FACT_QUESTIONS = question_ids("questions.jsonl")
FOLDER_QUESTIONS = question_ids("folder_questions.jsonl")


@dataclass
class Results:
    path: Path
    summary: dict
    rows: list[dict]
    ok: list[dict] = field(init=False)  # rows that finished without an error

    def __post_init__(self) -> None:
        self.ok = [r for r in self.rows if "error" not in r]

    def row(self, question_id: str) -> dict | None:
        return next((r for r in self.rows if r["id"] == question_id), None)

    def __str__(self) -> str:
        return f"{self.path.name} ({self.summary.get('model')}, budget {self.summary.get('budget') or self.summary.get('depth')})"


def load(path: Path) -> Results:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Results(path, data.get("summary", {}), data.get("rows", []))


def belongs(results: Results, questions: list[dict]) -> bool:
    """Results of this question set, with answers: a search-only run (mock_llm) wrote none."""
    ids = {q["id"] for q in questions}
    if any(r.get("search_only") for r in results.rows):
        return False
    return bool(results.rows) and sum(r["id"] in ids for r in results.rows) > len(results.rows) / 2


def run_evals(questions: str, *extra: str) -> Path:
    """Run evals/run_evals.py now and return the results file it wrote."""
    RESULTS.mkdir(exist_ok=True)
    before = set(RESULTS.glob("*.json"))
    command = [sys.executable, str(EVALS / "run_evals.py"), "--questions", str(EVALS / questions),
               "--budget", "small", "--llm-concurrency", "1", *extra]
    subprocess.run(command, cwd=ROOT, check=True)
    new = sorted(set(RESULTS.glob("*.json")) - before, key=lambda p: p.stat().st_mtime)
    if not new:
        raise RuntimeError(f"{' '.join(command)} wrote no results file")
    return new[-1]


@pytest.fixture(scope="session")
def all_results(pytestconfig) -> list[Results]:
    if pytestconfig.getoption("--live") or pytestconfig.getoption("--all"):
        return [load(run_evals("questions.jsonl")),
                load(run_evals("folder_questions.jsonl", "--folder", str(EVALS / "folder")))]
    given = [Path(p) for p in pytestconfig.getoption("--results")]
    if given:
        return [load(p) for p in given]
    files = sorted(RESULTS.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True) if RESULTS.exists() else []
    return [load(p) for p in files]


def pick(all_results: list[Results], questions: list[dict], name: str) -> Results:
    for results in all_results:  # newest first
        if belongs(results, questions):
            return results
    pytest.skip(f"no eval results for evals/{name}: run `uv run pytest --live` or pass --results FILE")


@pytest.fixture(scope="session")
def facts(all_results) -> Results:
    """Results for evals/questions.jsonl (questions answered from the web)."""
    return pick(all_results, FACT_QUESTIONS, "questions.jsonl")


@pytest.fixture(scope="session")
def folder(all_results) -> Results:
    """Results for evals/folder_questions.jsonl (the made-up company's files, the web, or both)."""
    return pick(all_results, FOLDER_QUESTIONS, "folder_questions.jsonl")


@pytest.fixture(scope="session")
def baseline(pytestconfig) -> Results:
    path = pytestconfig.getoption("--baseline")
    if not path:
        pytest.skip("comparison with an older version: pass --baseline FILE (its eval results)")
    return load(Path(path))
