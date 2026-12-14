"""Assumptions about answers that use your files (evals/folder_questions.jsonl), from docs/history.md
Phase 9 (old Phase 2a): files are searched first, the web only for what they do not answer.

One test per question, so a failure names the question it flags.
"""

from __future__ import annotations

import pytest

from tests.assumptions.conftest import FOLDER_QUESTIONS

pytestmark = pytest.mark.assumption


def test_no_folder_answer_is_emptied_by_the_answer_check(folder):
    """both-moon-years (2026-12-12): both years verified, every statement removed because it held
    the computed difference. Calculations now go through code, so this must not happen."""
    emptied = [r["id"] for r in folder.ok
               if r.get("statements_checked") and r.get("statements_removed") == r["statements_checked"]]
    assert not emptied, f"{folder}: every statement removed in {emptied}"


def test_no_folder_question_ends_in_an_error(folder):
    failed = {r["id"]: r["error"][:120] for r in folder.rows if "error" in r}
    assert not failed, f"{folder}: {failed}"


@pytest.mark.parametrize("item", FOLDER_QUESTIONS, ids=lambda item: item["id"])
def test_each_question_is_answered_from_the_right_place(folder, item):
    """local: correct, from the files, with no web facts (the web was not needed).
    web: correct, from the web. both: every expected value, from the files and the web
    (`both-country` and `both-trip-country` need file_privacy=off, the default)."""
    row = folder.row(item["id"])
    if row is None:
        pytest.skip(f"{folder} has no row for {item['id']}")
    assert "error" not in row, f"{folder}: {row['error'][:200]}"
    where = f"files used: {row.get('used_local')}, web used: {row.get('used_web')}"
    assert row.get("correct"), f"{folder}: wrong answer ({where})"
    if item["expect_sources"] == "local":
        assert row.get("used_local") and not row.get("used_web"), f"{folder}: {where}"
    elif item["expect_sources"] == "web":
        assert row.get("used_web"), f"{folder}: {where}"
    else:
        assert row.get("used_local") and row.get("used_web"), f"{folder}: {where}"
