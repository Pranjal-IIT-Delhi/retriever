from __future__ import annotations

from collections.abc import Callable

import pytest

from retriever.config import Settings
from retriever.context import RunContext
from retriever.models import Document, SearchHit


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        support_check="off",
        answer_check="numbers",
        rerank="off",
        reader_fallback="none",
        search_providers=["ddgs"],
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
        ctx.budget.charge(reserved=reserved)
        ctx.stats.llm_calls += 1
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
