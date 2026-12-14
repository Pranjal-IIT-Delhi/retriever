"""Discovery fixtures and the offline passage-recall measure (evals/discovery_fixtures.py)."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVALS = ROOT / "evals"


def load():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("discovery_fixtures", EVALS / "discovery_fixtures.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["discovery_fixtures"] = module
    spec.loader.exec_module(module)
    return module


QUESTION = "In what year did the city parade first name a person of color as grand marshal?"
FIXTURE = {
    "id": "q1",
    "question": QUESTION,
    "expected": ["1983"],
    "logged_queries": ["first person of color grand marshal city parade"],
    "searches": {
        "first person of color grand marshal city parade": [],  # the planner's query found nothing
        QUESTION: [{"title": "Parade history", "url": "https://example.org/parade",
                    "snippet": "In 1983 the parade named its first grand marshal of color."}],
    },
    "pages": {"https://example.org/parade": {
        "url": "https://example.org/parade", "title": "Parade history",
        "text": "The parade began in 1975.\n\nIn 1983 the parade first named a person of color as grand marshal.",
    }},
}


def test_recall_counts_the_answer_at_each_step_for_each_query_set(settings):
    import asyncio

    counts = asyncio.run(load().measure([FIXTURE], settings))
    assert counts["logged"] == {"search": 0, "pages": 0, "passages": 0, "questions": 1}
    assert counts["question"] == {"search": 1, "pages": 1, "passages": 1, "questions": 1}
    assert counts["both"]["passages"] == 1


def test_answer_sentences_are_marked_by_exact_or_equivalent_match():
    df = load()
    text = "DisneyFest opened on Oct. 30, 1997. It closed in 1998."
    assert df.answer_sentences(text, ["October 30, 1997"]) == ["DisneyFest opened on Oct. 30, 1997."]
    assert df.answer_sentences(text, ["Ye Tian"]) == []


def test_planner_queries_are_read_from_the_baseline_log():
    queries = load().planner_queries(EVALS / "baseline" / "2026-12-13" / "simpleqa.llm.jsonl.gz")
    asked = ("In what year did Washington, D.C.'s Gay Pride Day first name a person of color as the "
             "Grand Marshal of its parade?")
    assert len(queries[asked]) == 3


def test_recall_can_replay_only_some_providers_results(settings):
    """2026-12-14: is free search (ddgs) still needed beside exa, tavily and Wikipedia? Measured
    offline by keeping only the other providers' saved results."""
    import asyncio
    import copy

    fixture = copy.deepcopy(FIXTURE)
    fixture["searches"][QUESTION][0]["provider"] = "ddgs"
    module = load()
    with_ddgs = asyncio.run(module.measure([fixture], settings))
    without = asyncio.run(module.measure([fixture], settings, ["exa", "tavily", "wikipedia"]))
    assert with_ddgs["question"]["pages"] == 1 and without["question"]["pages"] == 0
