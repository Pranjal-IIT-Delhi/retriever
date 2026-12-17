"""The free-engine probe (evals/probe_ddgs_engines.py), offline with a fake search."""

import importlib.util
import sys
from pathlib import Path

EVALS = Path(__file__).resolve().parents[2] / "evals"


def load():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("probe_ddgs_engines", EVALS / "probe_ddgs_engines.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


QUESTIONS = [
    {"id": "a", "question": "In what year did the parade first run?", "expected_any": ["1983"]},
    {"id": "b", "question": "Who won?", "expected_any": ["Ada Lovelace"]},
    {"id": "c", "question": "Where?", "expected_any": ["Oslo"]},
    {"id": "d", "question": "When?", "expected_any": ["1990"]},
]


def test_probe_counts_results_blocks_failures_and_answers():
    from retriever.search import EngineBlocked

    probe = load()
    asked = []

    def search(engine, query, timeout):
        asked.append(query)
        if query.startswith("Who"):
            raise EngineBlocked(engine, "HTTP 429", 429)
        if query.startswith("Where"):
            raise TimeoutError("timed out")
        if query.startswith("When"):
            return []
        return [{"title": "Parade", "href": "https://p.org", "body": "It first ran in 1983."}]

    rows = probe.probe_engine("yandex", QUESTIONS, pause=0, timeout=5, search=search)
    assert [r["outcome"] for r in rows] == ["results", "blocked", "failed", "empty"]
    assert [r["answer"] for r in rows] == [True, False, False, False]
    assert rows[1]["reason"] == "HTTP 429" and rows[2]["reason"].startswith("TimeoutError")
    assert asked[0] == QUESTIONS[0]["question"]
    text = probe.table(rows, ["yandex"])
    assert "| yandex | 4 | 1 | 1 | 1 | 1 | 1 |" in text


def test_probe_can_search_the_keyword_query():
    probe = load()
    asked = []
    probe.probe_engine("bing", QUESTIONS[:1], pause=0, timeout=5,
                       search=lambda e, q, t: asked.append(q) or [], query="keywords")
    assert asked == ["parade first run"]
