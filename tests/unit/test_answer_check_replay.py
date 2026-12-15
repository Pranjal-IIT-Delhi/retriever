"""The answer-check replay on saved runs (evals/answer_check_replay.py), offline with a fake HHEM."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from tests.unit.test_grounding import FakeHHEM

ROOT = Path(__file__).resolve().parents[2]


def load():
    sys.path.insert(0, str(ROOT / "evals"))
    spec = importlib.util.spec_from_file_location("answer_check_replay", ROOT / "evals" / "answer_check_replay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


QUESTION = "When was the Eiffel Tower completed?"
EXTRACT_USER = f"""OVERALL QUESTION: {QUESTION}
SUB-QUESTION: {QUESTION}

PASSAGES:
[P1] (from Eiffel Tower - Wikipedia)
The tower was completed in March 1889 for the World's Fair.
It is 330 metres tall.

[P2] (from Paris guide)
Where:
- the tower is painted every seven years"""
EXTRACT_OUT = {"claims": [
    {"claim": "It was completed in 1889.", "quote": "The tower was completed in March 1889", "passage_id": "P1"},
    {"claim": "It is 330 m tall.", "quote": "It is 330 metres tall.", "passage_id": "P2"},  # wrong id: found in P1
    {"claim": "Painted every 7 years.", "quote": "Where: - the tower is painted every seven years", "passage_id": "P2"},
    {"claim": "It was painted gold.", "quote": "the tower was painted bright gold in 2001", "passage_id": "P1"},
]}
WRITE_USER = f"""QUESTION:
{QUESTION}

VERIFIED FACTS:
C1 [en.wikipedia.org]: It was completed in 1889.
C2 [en.wikipedia.org]: It is 330 m tall.
C3 [guide.fr]: Painted every 7 years."""
WRITE_OUT = {
    "title": "Eiffel Tower",
    "tldr": {"text": "It was completed on 31 March 1889.", "claims": ["C1"]},
    "key_points": [
        {"term": "Height", "text": "It is about 1,083 feet tall.", "claims": ["C2"]},
        {"term": "Paint", "text": "Where: - the tower is painted every seven years", "claims": ["C3"]},
    ],
}
LOG = [
    {"stage": "extract", "user": EXTRACT_USER, "output": json.dumps(EXTRACT_OUT)},
    {"stage": "write", "user": WRITE_USER, "output": WRITE_OUT},
]


def test_passages_of_an_extraction_prompt():
    found = load().passages(EXTRACT_USER)
    assert list(found) == ["P1", "P2"]
    assert found["P1"] == ("Eiffel Tower - Wikipedia",
                           "The tower was completed in March 1889 for the World's Fair.\nIt is 330 metres tall.")


def test_facts_are_rebuilt_with_their_quote_found_in_a_passage_as_verify_does():
    replay = load()
    facts = replay.extracted_facts(LOG)
    assert list(facts) == ["It was completed in 1889.", "It is 330 m tall.", "Painted every 7 years."]  # gold: no quote
    tall = facts["It is 330 m tall."]
    assert (tall.title, tall.quote, tall.passage.startswith("The tower was completed")) == (
        "Eiffel Tower - Wikipedia", "It is 330 metres tall.", True)
    given = replay.writer_facts(WRITE_USER, facts)
    assert [(cid, c.id, c.domain) for cid, c in given.items()] == [
        ("C1", "C1", "en.wikipedia.org"), ("C2", "C2", "en.wikipedia.org"), ("C3", "C3", "guide.fr")]


@pytest.mark.asyncio
async def test_the_replay_counts_what_hhem_removed_before_and_marks_now(settings, monkeypatch):
    replay = load()
    monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: FakeHHEM("31 March", "1,083"))
    settings.answer_check, settings.hhem_model = "hhem", "fake"
    results = {"rows": [{"id": "q1", "question": QUESTION, "statements_checked": 3, "statements_removed": 2}]}
    (row,) = await replay.replay(results, LOG, settings)
    assert (row["statements"], row["removed_now"], row["agent_claim_now"], row["removed_before"]) == (3, 0, 2, 2)
    assert (row["logged_removed"], row["facts_given"], row["facts_rebuilt"]) == (2, 3, 3)
    assert row["marks"][0] == ("tldr", "agent_claim", 0.1)
    assert ("key_points.1", "source", None) in row["marks"]  # a copy of its quote (list mark mid-line): sourced
    assert replay.totals([row])["agent_claim_now"] == 2


@pytest.mark.asyncio
async def test_an_older_result_without_its_question_is_matched_by_the_answer_heading(settings, monkeypatch):
    replay = load()
    monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: FakeHHEM())
    settings.answer_check, settings.hhem_model = "hhem", "fake"
    results = {"rows": [{"id": "q1", "markdown": "# Eiffel Tower\n\n> **It was completed in 1889.**"},
                        {"id": "q2", "markdown": "# Something else"}]}
    rows = await replay.replay(results, LOG, settings)
    assert [r["id"] for r in rows] == ["q1"] and rows[0]["agent_claim_now"] == 0
