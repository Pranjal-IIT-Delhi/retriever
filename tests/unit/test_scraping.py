"""The web_scraping switch: off never scrapes, on scrapes first with the search APIs as the fallback,
auto keeps the rule measured on 2026-12-14 (free search waits while two search APIs work)."""

from __future__ import annotations

import pytest

from retriever import search
from retriever.context import RunContext
from retriever.models import SearchHit


@pytest.fixture
def every_provider(settings):
    """Every provider configured: two search APIs with a key, SearXNG, Wikipedia and free search."""
    settings.search_providers = ["brave", "searxng", "exa", "tavily", "jina", "wikipedia", "ddgs"]
    settings.searxng_url, settings.exa_api_key, settings.tavily_api_key = "http://sx.local", "exa-k", "tvly-k"
    settings.search_fallback = ["wikipedia", "ddgs"]
    return settings


def test_the_default_is_auto(settings):
    assert settings.web_scraping == "auto"


def test_off_never_enables_a_scraping_provider(every_provider):
    every_provider.web_scraping = "off"
    assert search.enabled_providers(every_provider) == ["exa", "tavily", "wikipedia"]
    ctx = RunContext(settings=every_provider, question="q")
    assert search.primary_providers(ctx) == ["exa", "tavily", "wikipedia"]
    assert search.fallback_providers(every_provider, ["exa", "tavily", "wikipedia"]) == []


def test_off_brings_no_free_search_back_when_the_apis_fail(every_provider):
    """auto would ask ddgs once the APIs failed twice in a row; off never does."""
    every_provider.web_scraping = "off"
    ctx = RunContext(settings=every_provider, question="q")
    ctx.provider_failures.update({"exa": 5, "tavily": 5})
    assert "ddgs" not in search.primary_providers(ctx)


def test_on_asks_the_free_providers_first_and_keeps_the_apis_for_the_fallback(every_provider):
    every_provider.web_scraping = "on"
    ctx = RunContext(settings=every_provider, question="q")
    first = search.primary_providers(ctx)
    assert first == ["searxng", "wikipedia", "ddgs"]
    assert search.fallback_providers(every_provider, first) == ["exa", "tavily"]


def test_on_with_no_scraping_provider_left_asks_the_apis_first(every_provider):
    """search_providers without ddgs or SearXNG: nothing would search the web first, so the APIs do."""
    every_provider.web_scraping = "on"
    every_provider.search_providers = ["exa", "wikipedia"]
    assert search.primary_providers(RunContext(settings=every_provider, question="q")) == ["exa", "wikipedia"]


def test_auto_is_unchanged(every_provider):
    ctx = RunContext(settings=every_provider, question="q")
    assert search.primary_providers(ctx) == ["searxng", "exa", "tavily", "wikipedia"]
    assert search.fallback_providers(every_provider, search.primary_providers(ctx)) == ["ddgs"]


def test_off_with_no_api_key_says_only_wikipedia_is_searched(settings):
    settings.search_providers = ["brave", "exa", "wikipedia", "ddgs"]
    settings.web_scraping = "off"
    assert "only Wikipedia" in search.scraping_note(settings)
    settings.exa_api_key = "k"
    assert search.scraping_note(settings) == ""
    settings.web_scraping, settings.exa_api_key = "on", ""
    assert search.scraping_note(settings) == ""


def _fake(found: dict[str, list[str]], asked: list[str]):
    def make(name):
        async def provider(ctx, query, limit):
            asked.append(name)
            return [SearchHit(title=u, url=u, provider=name) for u in found.get(name, [])]
        return provider
    return {name: make(name) for name in search.PROVIDERS}


@pytest.mark.asyncio
async def test_on_asks_a_search_api_when_free_search_finds_nothing(every_provider, monkeypatch):
    every_provider.web_scraping = "on"
    asked: list[str] = []
    monkeypatch.setattr(search, "PROVIDERS", _fake({"wikipedia": ["https://en.wikipedia.org/wiki/A"],
                                                    "exa": ["https://exa.example/1"]}, asked))
    hits = await search.web_search(RunContext(settings=every_provider, question="q"), "a question")
    assert set(asked[:3]) == {"searxng", "wikipedia", "ddgs"} and set(asked[3:]) == {"exa", "tavily"}
    assert "https://exa.example/1" in [h.url for h in hits]


@pytest.mark.asyncio
async def test_on_leaves_the_search_apis_alone_when_free_search_found_pages(every_provider, monkeypatch):
    every_provider.web_scraping = "on"
    asked: list[str] = []
    monkeypatch.setattr(search, "PROVIDERS", _fake({"ddgs": ["https://free.example/1"]}, asked))
    await search.web_search(RunContext(settings=every_provider, question="q"), "a question")
    assert sorted(asked) == ["ddgs", "searxng", "wikipedia"]


@pytest.mark.asyncio
async def test_off_with_no_key_warns_once_a_run(settings, monkeypatch):
    settings.search_providers, settings.web_scraping = ["exa", "wikipedia", "ddgs"], "off"
    asked: list[str] = []
    monkeypatch.setattr(search, "PROVIDERS", _fake({"wikipedia": ["https://en.wikipedia.org/wiki/A"]}, asked))
    events: list[tuple[str, str]] = []
    ctx = RunContext(settings=settings, question="q", on_event=lambda kind, message: events.append((kind, message)))
    await search.web_search(ctx, "one")
    await search.web_search(ctx, "two")
    assert asked == ["wikipedia", "wikipedia"]
    assert [kind for kind, message in events if "Web scraping is off" in message] == ["warning"]


# --- paid_search: the search APIs that take a paid key ------------------------------------------


def test_paid_search_off_leaves_out_every_search_api(settings):
    s = settings.model_copy(update={"search_providers": ["exa", "tavily", "jina", "brave", "wikipedia", "ddgs"],
                                    "exa_api_key": "k", "tavily_api_key": "k", "jina_api_key": "k",
                                    "brave_api_key": "k", "search_fallback": ["wikipedia", "ddgs"],
                                    "paid_search": False})
    from retriever.search import enabled_providers, fallback_providers

    assert enabled_providers(s) == ["wikipedia", "ddgs"]
    for scraping in ("auto", "on", "off"):
        s.web_scraping = scraping
        assert not {"exa", "tavily", "jina", "brave"} & set(enabled_providers(s) + fallback_providers(s, []))


def test_paid_and_scraping_both_off_warns_only_wikipedia_is_left(settings):
    from retriever.search import scraping_note

    s = settings.model_copy(update={"search_providers": ["exa", "wikipedia", "ddgs"], "exa_api_key": "k",
                                    "web_scraping": "off", "paid_search": False})
    assert "only Wikipedia" in scraping_note(s)
    s.search_providers = ["exa", "ddgs"]
    assert "not searched" in scraping_note(s)


@pytest.mark.asyncio
async def test_paid_search_off_sends_no_key_to_the_jina_reader(settings):
    import httpx

    from retriever.context import RunContext
    from retriever.fetch import _reader_fetch

    seen = []

    def handler(request):
        seen.append(request.headers.get("Authorization"))
        return httpx.Response(200, text="Some page text that is long enough.")

    for paid in (True, False):
        s = settings.model_copy(update={"jina_api_key": "secret", "paid_search": paid})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            await _reader_fetch(RunContext(settings=s, question="q", http=http), "https://x.org/a", "")
    assert seen == ["Bearer secret", None]
