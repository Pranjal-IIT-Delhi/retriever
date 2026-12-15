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


def test_an_initial_does_not_end_a_sentence():
    """2026-12-14: simpleqa-295 counted as lost because "Robert H. Dicke" was split at "H."."""
    df = load()
    text = "The idea came later. Robert H. Dicke compared it with the data. J. R. R. Tolkien wrote it."
    assert df.answer_sentences(text, ["Robert H. Dicke"]) == ["Robert H. Dicke compared it with the data."]
    assert len(df._SENTENCE_BREAK.split(text)) == 3


def test_recall_lists_the_questions_lost_at_the_passages(settings):
    import asyncio

    lost = {}
    asyncio.run(load().measure([FIXTURE], settings, lost=lost))
    assert lost == {"logged": ["q1 (pages)"]}  # the planner's query found no page; the others kept it


def test_rerank_bench_rows_and_model_names():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("rerank_bench", EVALS / "rerank_bench.py")
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    assert bench.parse_model("minilm-l6-int8")[2] == "onnx/model_quint8_avx2.onnx"
    assert bench.parse_model("mine=me/reranker:onnx/model.onnx") == ("mine", "me/reranker", "onnx/model.onnx")
    rows = bench.configs([bench.parse_model("minilm-l6")])
    assert [label for label, _ in rows] == [
        "today", "headers", "minilm-l6: pages + passages",
        "minilm-l6: pages + passages, best 30", "minilm-l6: pages + passages, best 20",
        "minilm-l6, best 20: tables and pages split as before", "minilm-l6, best 20: tables whole, pages split",
        "minilm-l6, best 20: pages up to 800 words whole", "minilm-l6, best 20: tables whole up to 150 words",
        "minilm-l6, best 20: tables whole up to 400 words", "minilm-l6, best 20: caption units off",
        "minilm-l6, best 20: caption units, 30 words before", "minilm-l6, best 20: the sub-question alone to the cross-encoder",
            "minilm-l6: caption units, 30 words before, all candidates", "minilm-l6, best 20: page title in ranking",
            "minilm-l6, best 20: page title in ranking, caption units, 30 words before"]
    assert rows[0][1] == {"rerank": "off", "page_rerank": "off", "table_headers": False,
                          "table_passage_words": 0, "whole_page_words": 0}
    assert rows[4][1]["rerank_candidates"] == 20 and rows[4][1]["rerank_onnx_model"] == "cross-encoder/ms-marco-MiniLM-L6-v2"
    assert rows[5][1]["table_passage_words"] == 0 and rows[6][1]["whole_page_words"] == 0
    assert rows[7][1]["whole_page_words"] == 800 and rows[12][1]["rerank_query"] == "question"
    assert (rows[10][1]["caption_context_words"], rows[11][1]["caption_context_words"]) == (0, 30)
    assert (rows[8][1]["table_passage_words"], rows[9][1]["table_passage_words"]) == (150, 400)
    assert (rows[13][1]["caption_context_words"], rows[13][1]["rerank_candidates"]) == (30, 0)
    assert rows[13][0] == "minilm-l6: caption units, 30 words before, all candidates"
    assert rows[14][1]["rank_with_title"] and rows[14][1].get("caption_context_words", 0) == 0
    assert rows[15][1]["rank_with_title"] and rows[15][1]["caption_context_words"] == 30
    assert len(bench.configs([bench.parse_model("minilm-l6"), bench.parse_model("tinybert-l2")])) == 19  # first model only
    assert bench.DEFAULT_MODELS == ["jina-turbo-int8"]


def test_rerank_bench_runs_offline_with_a_stand_in_model(settings, monkeypatch):
    import asyncio

    from retriever import evidence, search

    class Model:
        def score(self, pairs):
            return [float("1983" in text) for _, text in pairs]

    monkeypatch.setattr(search, "load_cross_encoder", lambda *a: Model())
    monkeypatch.setattr(evidence, "load_cross_encoder", lambda *a: Model())
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("rerank_bench", EVALS / "rerank_bench.py")
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    monkeypatch.setattr(bench, "warm_up", lambda s: (23.2, 0.1))
    results = asyncio.run(bench.bench([FIXTURE], settings, bench.configs([("fake", "me/fake", "m.onnx")])))
    assert len(results) == 16 and all(r["counts"]["both"]["passages"] == 1 for r in results)
    assert "| fake: pages + passages | 0 / 0 of 1 | 1 / 1 of 1 | " in bench.table(results)
    assert all(r["words_per_choice"] > 0 for r in results)
    for r in results:
        r["seconds_per_choice"] = 0.5
    results[0]["seconds_per_choice"] = 0.1
    results[3]["seconds_per_choice"] = 0.3
    assert bench.best(results) == ("best: today (1 of 1 answers reach the extractor, 0.10 s a choice, "
                                   "0.00 s more than the fastest row)")  # all equal: the fastest
    results[3]["counts"]["both"]["passages"] = 2  # more answers win, whatever the time
    assert bench.best(results).startswith("best: fake: pages + passages, best 30 (2 of 1")
    assert bench.best(results).endswith("0.30 s a choice, 0.20 s more than the fastest row)")
