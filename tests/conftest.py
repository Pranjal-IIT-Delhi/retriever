"""Shared fakes and the switches for the slower test levels (see tests/README.md).

    uv run pytest                    unit, end-to-end and assumption checks on saved results
    uv run pytest --slow             also the performance checks (a 20,000-file folder)
    uv run pytest --live             also run the evals with your real model first (costs tokens)
    uv run pytest --all              everything
"""

from __future__ import annotations

from collections.abc import Callable

import pytest


def pytest_addoption(parser):
    group = parser.getgroup("retriever")
    group.addoption("--slow", action="store_true", help="run the performance checks (tests/perf)")
    group.addoption("--live", action="store_true", help="run the evals with the configured model (costs tokens)")
    group.addoption("--all", action="store_true", help="--slow and --live")
    group.addoption("--results", action="append", default=[], metavar="FILE",
                    help="eval results to check assumptions against (default: the newest in evals/results)")
    group.addoption("--baseline", metavar="FILE", help="eval results of an older version, to compare against")


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: performance checks; run with --slow")
    config.addinivalue_line("markers", "assumption: a measured claim from ROADMAP.md or docs/history.md, checked against eval results")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--slow") or config.getoption("--all"):
        return
    skip = pytest.mark.skip(reason="performance check: run with --slow")
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(skip)

from retriever.config import Settings
from retriever.context import RunContext
from retriever.models import Document, SearchHit


@pytest.fixture(autouse=True)
def own_data_folder(monkeypatch, tmp_path_factory):
    """Never the person's own data folder: resting engines and counted checks are written there. Nor their
    settings, where what is learned about a model is."""
    monkeypatch.setenv("RETRIEVER_DATA_DIR", str(tmp_path_factory.mktemp("data")))
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path_factory.mktemp("config")))


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        mode="plan",  # most unit tests drive the plan path with canned replies; rounds tests set mode="rounds"
        round_citations="quote",  # canned round replies copy quotes; tests of numbered sentences set "sentence"
        support_check="off",
        answer_check="off",
        embedding_model="",  # unit tests stay offline; tests/unit/test_semantic.py covers it
        rerank="off",  # unit tests stay offline; tests/unit/test_cross_encoder.py covers the reranker
        page_rerank="off",
        reader_fallback="none",
        extract_workers=0,  # in this process; tests/unit/test_extract.py covers the worker processes
        page_fallbacks=["provider", "reader"],  # offline: no open-access or archive lookups unless a test asks
        search_providers=["ddgs"],
        search_fallback=[],  # unit tests stay offline; tests/unit/test_search.py covers the fallback
        max_llm_calls=40,
        max_review_rounds=2,
    )


@pytest.fixture
def ctx(settings) -> RunContext:
    return RunContext(settings=settings, question="test question", today="2026-12-11")


class FakeLLM:
    """Answers structured calls with canned handlers keyed by schema name."""

    def __init__(self, handlers: dict[str, Callable]):
        self.handlers = handlers
        self.calls: list[tuple[str, str]] = []
        self.light: list[str] = []

    async def structured(self, ctx, *, system, user, schema, max_tokens=1500, reserved=False, light=False):
        from retriever.llm import STAGES
        from retriever.models import StageTokens

        ctx.budget.charge(reserved=reserved)
        ctx.stats.llm_calls += 1
        # per stage, as the real client counts them (no tokens: a fake has none)
        ctx.stats.stages.setdefault(STAGES.get(schema.__name__, schema.__name__), StageTokens()).calls += 1
        self.calls.append((schema.__name__, user))
        if light:
            self.light.append(schema.__name__)
        handler = self.handlers.get(schema.__name__)
        if handler is None:
            raise RuntimeError(f"no fake handler for {schema.__name__}")
        result = handler(user)
        return result if isinstance(result, schema) else schema.model_validate(result)


class FakeTools:
    """Search results and pages served from dictionaries."""

    def __init__(self, results: dict[str, list[SearchHit]], pages: dict[str, Document], default: list[SearchHit] | None = None):
        self.results = results
        self.pages = pages
        self.default = default or []
        self.searched: list[str] = []
        self.fetched: list[str] = []

    async def search(self, ctx, query, limit=None):
        self.searched.append(query)
        ctx.stats.searches += 1
        return self.results.get(query, self.default)

    async def fetch(self, ctx, url, title_hint=""):
        self.fetched.append(url)
        return self.pages.get(url)
