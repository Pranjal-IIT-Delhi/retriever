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
