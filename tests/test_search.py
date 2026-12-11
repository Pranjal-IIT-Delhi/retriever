import httpx
import pytest
import respx

from retriever.context import RunContext
from retriever.models import SearchHit
from retriever.search import merge_results, normalize_url, web_search


def hit(url, provider="p"):
    return SearchHit(url=url, title=url, provider=provider)


def test_merge_interleaves_dedupes_and_skips(settings):
    a = [hit("https://a.org/1"), hit("https://www.b.org/2/"), hit("https://youtube.com/watch")]
    b = [hit("https://b.org/2"), hit("https://c.org/3"), hit("ftp://d.org")]
    merged = merge_results([a, b], settings, limit=10)
    assert [h.url for h in merged] == ["https://a.org/1", "https://b.org/2", "https://c.org/3"]


def test_normalize_url():
    assert normalize_url("HTTPS://WWW.Example.org/path/#frag") == normalize_url("https://example.org/path")


@pytest.mark.asyncio
@respx.mock
async def test_web_search_runs_providers_and_survives_failures(settings):
    settings.search_providers = ["exa", "tavily"]
    settings.exa_api_key = "k1"
    settings.tavily_api_key = "k2"
    respx.post("https://api.exa.ai/search").mock(return_value=httpx.Response(500))
    respx.post("https://api.tavily.com/search").mock(
        return_value=httpx.Response(200, json={"results": [{"title": "T", "url": "https://t.org/x", "content": "snip"}]})
    )
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        hits = await web_search(ctx, "query")
        again = await web_search(ctx, "query")
    assert [h.url for h in hits] == ["https://t.org/x"]
    assert again is hits  # cached within the run
    assert ctx.stats.searches == 1


@pytest.mark.asyncio
@respx.mock
async def test_brave_provider(settings):
    settings.search_providers = ["brave"]
    settings.brave_api_key = "bk"
    route = respx.get("https://api.search.brave.com/res/v1/web/search").mock(
        return_value=httpx.Response(200, json={"web": {"results": [{"title": "B", "url": "https://b.org/x", "description": "d"}]}})
    )
    async with httpx.AsyncClient() as http:
        hits = await web_search(RunContext(settings=settings, question="q", http=http), "query")
    assert [(h.url, h.provider) for h in hits] == [("https://b.org/x", "brave")]
    assert route.calls[0].request.headers["X-Subscription-Token"] == "bk"


@pytest.mark.asyncio
async def test_ddgs_backs_off_then_succeeds(settings, monkeypatch):
    import ddgs
    from ddgs.exceptions import RatelimitException

    from retriever import search

    calls = []

    class FakeDDGS:
        def __init__(self, **kwargs):
            pass

        def text(self, query, max_results):
            calls.append(query)
            if len(calls) == 1:
                raise RatelimitException("202 Ratelimit")
            return [{"title": "D", "href": "https://d.org/1", "body": "b"}]

    async def no_sleep(_):
        return None

    monkeypatch.setattr(ddgs, "DDGS", FakeDDGS)
    monkeypatch.setattr(search.asyncio, "sleep", no_sleep)
    events = []
    ctx = RunContext(settings=settings, question="q", on_event=lambda k, m: events.append(k))
    hits = await search._ddgs(ctx, "query", 5)
    assert [h.url for h in hits] == ["https://d.org/1"]
    assert len(calls) == 2
    assert "warning" in events


@pytest.mark.asyncio
async def test_ddgs_gives_up_after_retries(settings, monkeypatch):
    import ddgs
    from ddgs.exceptions import RatelimitException

    from retriever import search

    class AlwaysLimited:
        def __init__(self, **kwargs):
            pass

        def text(self, query, max_results):
            raise RatelimitException("202 Ratelimit")

    async def no_sleep(_):
        return None

    monkeypatch.setattr(ddgs, "DDGS", AlwaysLimited)
    monkeypatch.setattr(search.asyncio, "sleep", no_sleep)
    settings.ddgs_retries = 1
    with pytest.raises(RatelimitException):
        await search._ddgs(RunContext(settings=settings, question="q"), "query", 5)
