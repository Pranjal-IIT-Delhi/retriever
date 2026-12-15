"""An extractive reader as a ranker (evals/reader_rank.py), offline: a fake reader and a fake
cross-encoder stand in for the models."""

import asyncio
import importlib.util
import sys
from pathlib import Path

from retriever.reader import Span

EVALS = Path(__file__).resolve().parents[2] / "evals"


def load():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("reader_rank", EVALS / "reader_rank.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeReader:
    """Finds a span only in passages that name Khokhar; the rest have none."""

    def __init__(self):
        self.questions = []

    def read(self, question, passages, min_score=0.0):
        self.questions.append(question)
        spans = [Span(text="Khokhar", passage=i, start=t.index("Khokhar"), end=t.index("Khokhar") + 7, score=5.0 - i * 0.01)
                 for i, t in enumerate(passages) if "Khokhar" in t]
        return sorted((s for s in spans if s.score >= min_score), key=lambda s: -s.score)


class FakeCrossEncoder:
    """Scores a text by how often it says "minister": like the question, not answering it."""

    def score(self, pairs):
        return [float(t.lower().count("minister")) for _, t in pairs]


QUESTION = "Who was the 13th chief minister?"
FILLER = [f"Paragraph {i} lists every chief minister and every minister of the province in order." for i in range(8)]
ANSWER = "The thirteenth to hold the office was Mohammad Nawaz Khokhar, who served one term."
FIXTURE = {
    "id": "q13",
    "question": QUESTION,
    "expected": ["Khokhar"],
    "logged_queries": ["13th chief minister"],
    "searches": {"13th chief minister": [{"title": "Ministers", "url": "https://example.org/m", "snippet": "A list."}],
                 QUESTION: []},
    "pages": {"https://example.org/m": {"url": "https://example.org/m", "title": "Ministers",
                                        "text": "\n\n".join([*FILLER, ANSWER])}},
}


def test_reader_order_puts_passages_without_a_span_last():
    rr = load()
    order, scores, seconds = rr.reader_order(FakeReader(), QUESTION, ["rain", "Khokhar was", "minister", "Khokhar"])
    assert order[:2] == [1, 3] and scores[0] == float("-inf") and seconds >= 0


def test_best_rank_is_the_first_answer_in_the_order():
    rr = load()
    assert rr.best_rank(["a", "b", "c"], {"c", "b"}) == 2
    assert rr.best_rank(["a"], set()) is None


def test_question_row_ranks_the_answer_by_each_ranker(settings):
    rr = load()
    reader = FakeReader()
    s = settings.model_copy(update={"passage_words": 30, "whole_page_words": 0, "passages_per_subquestion": 2})
    row = asyncio.run(rr.question_row(FIXTURE, s, reader, FakeCrossEncoder()))
    assert reader.questions == [QUESTION]  # the question as written
    assert row["passages"] > 2 and row["answer_passages"] == 1
    assert row["reader"] == 1 and row["reader_top"]
    assert row["cross_encoder"] > 1  # the passages like the question come first
    assert row["hybrid"] is not None


def test_verdict_applies_the_accept_rule():
    rr = load()
    rows = [{"id": "simpleqa-1715", "baseline_sends": False, "reader_top": True, "reader": 3, "reader_seconds": 1.0},
            {"id": "q2", "baseline_sends": True, "reader_top": False, "reader": 12, "reader_seconds": 4.0}]
    v = rr.verdict(rows)
    assert v["a"] and v["b"] and v["reader_top_alone"] == "0 of 1"
    assert v["seconds_per_question"] == 2.5 and v["slow"]
    rows[0]["reader"] = 9
    assert not rr.verdict(rows)["b"]
    assert "| simpleqa-1715 | " not in rr.table([]) and "reader top 8" in rr.table([])
