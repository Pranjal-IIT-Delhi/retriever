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
    assert counts["logged"] == {"search": 0, "pages": 0, "passages": 0, "questions": 1, "unsearched": 0}
    assert counts["question"] == {"search": 1, "pages": 1, "passages": 1, "questions": 1, "unsearched": 0}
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


def test_the_keyword_query_set_is_the_question_and_the_query_code_makes():
    df = load()
    assert df.queries_for(FIXTURE, "question+keywords") == [
        QUESTION, "city parade first person color grand marshal"]
    from retriever.search import code_queries

    assert code_queries("Bloom filters") == []  # nothing to take away: no second query


def test_a_query_the_fixture_never_searched_is_counted_not_hidden(settings):
    import asyncio

    df = load()
    assert df.unsearched(FIXTURE, df.queries_for(FIXTURE, "question+keywords")) == [
        "city parade first person color grand marshal"]
    counts = asyncio.run(df.measure([FIXTURE], settings))
    assert counts["question+keywords"]["unsearched"] == 1 and counts["both"]["unsearched"] == 0
    assert counts["question+keywords"]["passages"] == 1  # the question's own results still count
    assert "| question+keywords | 1 | 1 | 1 | 1 | 1 |" in df.table(counts)


def every(fake_search):
    """A stand-in for search_every_provider: the fake search, and no provider failed."""

    async def run(ctx, query, tries=4, wait=30.0):
        return await fake_search(ctx, query), []

    return run


def test_add_queries_searches_only_what_is_missing_and_keeps_what_was_saved(tmp_path, settings, monkeypatch):
    import asyncio
    import gzip
    import json

    from retriever import fetch
    from retriever.models import Document, SearchHit

    df = load()
    (tmp_path / "q1.json").write_text(json.dumps(FIXTURE))
    with gzip.open(tmp_path / "q1.raw.json.gz", "wt", encoding="utf-8") as fh:
        json.dump({"https://example.org/parade": "<p>old</p>"}, fh)
    searched, fetched = [], []

    async def fake_search(ctx, query):
        searched.append(query)
        return [SearchHit(title="Marshals", url="https://example.org/marshals", snippet="s", provider="exa"),
                SearchHit(title="Parade history", url="https://example.org/parade", snippet="s", provider="exa")]

    async def fake_fetch(ctx, url):
        fetched.append(url)
        return Document(url=url, title="Marshals", text="The first grand marshal of color led the parade in 1983.")

    monkeypatch.setattr(df, "search_every_provider", every(fake_search))
    monkeypatch.setattr(fetch, "fetch_document", fake_fetch)
    report = asyncio.run(df.capture_missing(tmp_path, "question+keywords", settings))
    assert searched == ["city parade first person color grand marshal"]
    assert fetched == ["https://example.org/marshals"]  # the saved page is not read again
    saved = json.loads((tmp_path / "q1.json").read_text())
    assert saved["pages"]["https://example.org/parade"] == FIXTURE["pages"]["https://example.org/parade"]
    assert set(saved["searches"]) == {*FIXTURE["searches"], "city parade first person color grand marshal"}
    assert saved["added_queries"] == ["city parade first person color grand marshal"]
    assert saved["answer_sentences"]["https://example.org/marshals"]
    with gzip.open(tmp_path / "q1.raw.json.gz", "rt", encoding="utf-8") as fh:
        assert json.load(fh) == {"https://example.org/parade": "<p>old</p>"}  # kept
    assert report == ["q1: searched 1, read 1 of 1 new pages"]
    assert asyncio.run(df.capture_missing(tmp_path, "question+keywords", settings)) == []  # nothing left


def test_add_queries_does_not_try_again_a_page_that_failed_at_capture(tmp_path, settings, monkeypatch):
    """A page refused at capture keeps its verdict: reading it now would change what the other query
    sets replay (2026-12-15: the first add-queries run re-read such pages and was stopped)."""
    import asyncio
    import json

    from retriever import fetch
    from retriever.models import Document, SearchHit

    df = load()
    fixture = json.loads(json.dumps(FIXTURE))
    fixture["verdicts"] = {"https://example.org/refused": {"state": "blocked", "status": 403}}
    (tmp_path / "q1.json").write_text(json.dumps(fixture))
    fetched = []

    async def fake_search(ctx, query):
        return [SearchHit(title="t", url="https://example.org/refused", snippet="s", provider="exa"),
                SearchHit(title="t", url="https://example.org/new", snippet="s", provider="exa")]

    async def fake_fetch(ctx, url):
        fetched.append(url)
        return Document(url=url, title="t", text="In 1983 the parade named its first grand marshal of color.")

    monkeypatch.setattr(df, "search_every_provider", every(fake_search))
    monkeypatch.setattr(fetch, "fetch_document", fake_fetch)
    asyncio.run(df.capture_missing(tmp_path, "question+keywords", settings))
    saved = json.loads((tmp_path / "q1.json").read_text())
    assert fetched == ["https://example.org/new"]
    assert saved["verdicts"]["https://example.org/refused"] == {"state": "blocked", "status": 403}
    assert "https://example.org/refused" not in saved["pages"]


def test_search_every_provider_asks_a_failing_provider_again_and_fuses_as_a_run_does(settings, monkeypatch):
    """Wikipedia answered HTTP 429 to the keyword searches (2026-12-15): saved as is, they would
    replay as Wikipedia finding nothing."""
    import asyncio

    from retriever import search
    from retriever.context import RunContext
    from retriever.models import SearchHit

    df = load()
    calls = {"wikipedia": 0, "ddgs": 0}

    async def wiki(ctx, query, limit):
        calls["wikipedia"] += 1
        if calls["wikipedia"] < 3:
            raise RuntimeError("429 Too Many Requests")
        return [SearchHit(url="https://en.wikipedia.org/wiki/KORUS", title="KORUS", provider="wikipedia")]

    async def ddgs(ctx, query, limit):
        calls["ddgs"] += 1
        raise RuntimeError("RequestError")

    monkeypatch.setitem(search.PROVIDERS, "wikipedia", wiki)
    monkeypatch.setitem(search.PROVIDERS, "ddgs", ddgs)
    s = settings.model_copy(update={"search_providers": ["wikipedia", "ddgs"], "ddgs_primary": "always"})
    hits, down = asyncio.run(df.search_every_provider(RunContext(settings=s, question="q"), "q", tries=3, wait=0))
    assert [h.url for h in hits] == ["https://en.wikipedia.org/wiki/KORUS"]
    assert calls == {"wikipedia": 3, "ddgs": 3}
    assert down == ["ddgs"]


def test_add_queries_does_not_save_a_search_a_provider_failed(tmp_path, settings, monkeypatch):
    import asyncio
    import json

    from retriever import fetch
    from retriever.models import Document, SearchHit

    df = load()
    (tmp_path / "q1.json").write_text(json.dumps(FIXTURE))
    down = ["wikipedia"]

    async def fake_every(ctx, query, tries=4, wait=30.0):
        return [SearchHit(title="t", url="https://example.org/new", snippet="s", provider="exa")], list(down)

    async def fake_fetch(ctx, url):
        return Document(url=url, title="t", text="In 1983 the parade named its first grand marshal of color.")

    monkeypatch.setattr(df, "search_every_provider", fake_every)
    monkeypatch.setattr(fetch, "fetch_document", fake_fetch)
    report = asyncio.run(df.capture_missing(tmp_path, "question+keywords", settings))
    saved = json.loads((tmp_path / "q1.json").read_text())
    query = "city parade first person color grand marshal"
    assert query not in saved["searches"]
    assert saved["failed_searches"] == {query: ["wikipedia"]}
    assert "added_queries" not in saved or query not in saved["added_queries"]
    assert report == ["q1: searched 0, read 0 of 0 new pages; not saved, a provider failed: " + str({query: ["wikipedia"]})]
    down.clear()  # the provider answers again: the next run saves the search
    asyncio.run(df.capture_missing(tmp_path, "question+keywords", settings))
    saved = json.loads((tmp_path / "q1.json").read_text())
    assert query in saved["searches"]
    assert "failed_searches" not in saved
