from unittest.mock import patch

import httpx
import pytest
import respx

from retriever.context import RunContext
from retriever.models import SearchHit
from retriever.search import merge_results, normalize_url, web_search


def hit(url, provider="p"):
    return SearchHit(url=url, title=url, provider=provider)


def test_merge_fuses_dedupes_and_skips(settings):
    a = [hit("https://a.org/1"), hit("https://www.b.org/2/"), hit("https://youtube.com/watch")]
    b = [hit("https://b.org/2"), hit("https://c.org/3"), hit("ftp://d.org")]
    merged = merge_results([a, b], settings, limit=10)
    # b.org/2 was found by both lists, so it comes first (reciprocal rank fusion)
    assert [h.url for h in merged] == ["https://b.org/2", "https://a.org/1", "https://c.org/3"]


def test_merge_of_lists_with_nothing_in_common_takes_their_results_in_turn(settings):
    a = [hit("https://a.org/1"), hit("https://a.org/2")]
    b = [hit("https://b.org/1"), hit("https://b.org/2")]
    merged = merge_results([a, b], settings, limit=3)
    assert [h.url for h in merged] == ["https://a.org/1", "https://b.org/1", "https://a.org/2"]


def test_merge_ranks_a_page_several_queries_found_above_a_single_top_result(settings):
    """Cormack, Clarke and Buettcher (SIGIR 2009), k = 60: third in two lists (2/62) beats first
    in one (1/60)."""
    lists = [[hit("https://x.org/top"), hit("https://a.org"), hit("https://both.org")],
             [hit("https://y.org/top"), hit("https://b.org"), hit("https://both.org")]]
    assert merge_results(lists, settings, limit=1)[0].url == "https://both.org"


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
async def test_searxng_asks_again_when_its_engines_did_not_answer(settings, monkeypatch):
    """From a cloud IP, SearXNG's DuckDuckGo engine sometimes times out or shows a CAPTCHA and
    answers a moment later (2026-12-13). Empty with unresponsive engines is retried; empty with
    every engine answering is a real empty result."""
    waits = []

    async def no_wait(seconds):
        waits.append(seconds)

    monkeypatch.setattr("retriever.search.asyncio.sleep", no_wait)
    settings.search_providers, settings.searxng_url = ["searxng"], "http://sx.local"
    failed = {"results": [], "unresponsive_engines": [["duckduckgo", "timeout"]]}
    found = {"results": [{"title": "Eiffel Tower", "url": "https://en.wikipedia.org/wiki/Eiffel_Tower", "content": "1889"}],
             "unresponsive_engines": []}
    route = respx.get("http://sx.local/search").mock(side_effect=[httpx.Response(200, json=failed), httpx.Response(200, json=found)])
    async with httpx.AsyncClient() as http:
        hits = await web_search(RunContext(settings=settings, question="q", http=http), "eiffel")
    assert [h.url for h in hits] == ["https://en.wikipedia.org/wiki/Eiffel_Tower"] and route.call_count == 2 and waits == [2]

    route.side_effect = [httpx.Response(200, json={"results": [], "unresponsive_engines": []})]
    async with httpx.AsyncClient() as http:
        assert await web_search(RunContext(settings=settings, question="q", http=http), "nothing") == []
    assert route.call_count == 3  # a real empty result is not asked again

    route.side_effect = [httpx.Response(200, json=failed)] * 3
    async with httpx.AsyncClient() as http:
        assert await web_search(RunContext(settings=settings, question="q", http=http), "down") == []
    assert route.call_count == 6 and waits == [2, 2, 4]  # two retries, then it gives up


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


@pytest.mark.asyncio
@respx.mock
async def test_wikipedia_search_gives_article_links_and_plain_snippets(settings):
    settings.search_providers = ["wikipedia"]
    respx.get("https://en.wikipedia.org/w/api.php").mock(return_value=httpx.Response(200, json={"query": {"search": [
        {"title": "Walt Disney Imagineering", "snippet": 'opened on <span class="searchmatch">October</span> 30, 1997'},
    ]}}))
    async with httpx.AsyncClient() as http:
        hits = await web_search(RunContext(settings=settings, question="q", http=http), "DisneyFest Singapore")
    assert [(h.url, h.snippet, h.provider) for h in hits] == [
        ("https://en.wikipedia.org/wiki/Walt_Disney_Imagineering", "opened on October 30, 1997", "wikipedia")]


@pytest.mark.asyncio
@respx.mock
async def test_wikipedia_search_is_asked_under_retrievers_own_name(settings):
    """2026-12-14 capture: every Wikipedia search got HTTP 429 ("we suspect this request is
    automated") because it carried a browser's User-Agent. It now names retriever and a contact."""
    settings.search_providers = ["wikipedia"]
    route = respx.get("https://en.wikipedia.org/w/api.php").mock(
        return_value=httpx.Response(200, json={"query": {"search": [{"title": "Bridge", "snippet": "x"}]}}))
    async with httpx.AsyncClient(headers={"User-Agent": settings.user_agent}) as http:
        await web_search(RunContext(settings=settings, question="q", http=http), "bridge")
    agent = route.calls[0].request.headers["User-Agent"]
    assert agent.startswith("retriever-bot/") and "Mozilla" not in agent and "github.com" in agent


@pytest.mark.asyncio
@respx.mock
async def test_free_providers_are_asked_when_the_configured_ones_find_nothing(settings):
    """simpleqa-2596 and -1715 (2026-12-13 baseline): SearXNG with DuckDuckGo returned nothing for
    every query, so no page was read. A search that finds nothing now asks the fallbacks."""
    settings.search_providers, settings.searxng_url = ["searxng"], "http://sx.local"
    settings.search_fallback = ["wikipedia"]
    respx.get("http://sx.local/search").mock(return_value=httpx.Response(200, json={"results": []}))
    wiki = respx.get("https://en.wikipedia.org/w/api.php").mock(
        return_value=httpx.Response(200, json={"query": {"search": [{"title": "Vanessa Hudgens", "snippet": "x"}]}}))
    async with httpx.AsyncClient() as http:
        hits = await web_search(RunContext(settings=settings, question="q", http=http), "Hudgens Tucker wedding")
    assert [h.provider for h in hits] == ["wikipedia"] and wiki.called


@pytest.mark.asyncio
@respx.mock
async def test_fallbacks_are_not_asked_when_a_configured_provider_found_pages(settings):
    settings.search_providers, settings.searxng_url = ["searxng"], "http://sx.local"
    settings.search_fallback = ["wikipedia"]
    respx.get("http://sx.local/search").mock(return_value=httpx.Response(
        200, json={"results": [{"title": "T", "url": "https://t.org/x", "content": "c"}]}))
    wiki = respx.get("https://en.wikipedia.org/w/api.php").mock(return_value=httpx.Response(500))
    async with httpx.AsyncClient() as http:
        hits = await web_search(RunContext(settings=settings, question="q", http=http), "query")
    assert [h.url for h in hits] == ["https://t.org/x"] and not wiki.called


def test_a_provider_already_configured_is_not_asked_again_as_a_fallback(settings):
    from retriever.search import fallback_providers

    settings.search_providers, settings.search_fallback = ["ddgs"], ["wikipedia", "ddgs", "brave"]
    assert fallback_providers(settings) == ["wikipedia"]


@pytest.mark.asyncio
@respx.mock
async def test_each_provider_search_is_timed_with_what_it_returned(settings):
    settings.search_providers, settings.searxng_url = ["searxng", "wikipedia"], "http://sx.local"
    settings.search_fallback = []
    respx.get("http://sx.local/search").mock(side_effect=httpx.ConnectError("refused"))
    respx.get("https://en.wikipedia.org/w/api.php").mock(
        return_value=httpx.Response(200, json={"query": {"search": [{"title": "Bridge", "snippet": "x"}]}}))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        await web_search(ctx, "bridge")
    by_provider = {t["provider"]: t for t in ctx.stats.timings if t["step"] == "search"}
    assert by_provider["searxng"]["outcome"] == "ConnectError" and "refused" in by_provider["searxng"]["error"]
    assert by_provider["wikipedia"]["outcome"] == "results" and by_provider["wikipedia"]["results"] == 1
    assert all(t["seconds"] >= 0 and t["start"] >= 0 and t["query"] == "bridge" for t in by_provider.values())


def _web(url: str) -> httpx.Response:
    return httpx.Response(200, json={"results": [{"title": "T", "url": url, "content": "c"}]})


def _wiki(title: str = "Bridge") -> httpx.Response:
    return httpx.Response(200, json={"query": {"search": [{"title": title, "snippet": "x"}]}})


@pytest.fixture
def two_web_providers(settings):
    """SearXNG and Tavily configured beside Wikipedia and free search (ddgs)."""
    settings.search_providers = ["searxng", "tavily", "wikipedia", "ddgs"]
    settings.searxng_url, settings.tavily_api_key = "http://sx.local", "tvly-test"
    settings.search_fallback = ["wikipedia", "ddgs"]
    return settings


def test_free_search_waits_for_the_fallback_beside_two_working_web_providers(two_web_providers):
    """2026-12-14 web30 run: free search alone held up 987 of 1,740 seconds; with exa, tavily, jina
    and wikipedia, leaving it out lost no page or passage on 48 saved questions."""
    from retriever.search import primary_providers

    ctx = RunContext(settings=two_web_providers, question="q")
    assert primary_providers(ctx) == ["searxng", "tavily", "wikipedia"]
    two_web_providers.ddgs_primary = "always"
    assert primary_providers(ctx) == ["searxng", "tavily", "wikipedia", "ddgs"]


def test_free_search_stays_first_with_one_web_provider_or_none(settings):
    """With exa alone, ddgs still added a page; with no key, it is most of the web search there is."""
    from retriever.search import primary_providers

    settings.search_providers = ["exa", "wikipedia", "ddgs"]
    assert primary_providers(RunContext(settings=settings, question="q")) == ["wikipedia", "ddgs"]
    settings.exa_api_key = "exa-test"
    assert primary_providers(RunContext(settings=settings, question="q")) == ["exa", "wikipedia", "ddgs"]


def test_a_web_provider_that_keeps_failing_brings_free_search_back(two_web_providers):
    """A key whose quota runs out mid-run: after two failures in a row Tavily no longer counts as
    working, so ddgs runs again; one success puts it back."""
    from retriever.search import primary_providers

    ctx = RunContext(settings=two_web_providers, question="q")
    ctx.provider_failures["tavily"] = 1
    assert "ddgs" not in primary_providers(ctx)
    ctx.provider_failures["tavily"] = 2
    assert primary_providers(ctx)[-1] == "ddgs"


@pytest.mark.asyncio
@respx.mock
async def test_fallback_runs_when_only_wikipedia_found_something(two_web_providers):
    """Wikipedia nearly always returns something, so "nothing found" alone would never ask ddgs
    when the web providers fail; it is asked whenever every web search came back empty or failed."""
    from retriever import search

    respx.get("http://sx.local/search").mock(return_value=httpx.Response(200, json={"results": []}))
    tavily = respx.post("https://api.tavily.com/search").mock(return_value=httpx.Response(432))
    respx.get("https://en.wikipedia.org/w/api.php").mock(return_value=_wiki())
    asked = []

    async def free(ctx, query, limit):
        asked.append(query)
        return [SearchHit(title="Free", url="https://free.example/x", snippet="s", provider="ddgs")]

    with patch.dict(search.PROVIDERS, {"ddgs": free}):
        async with httpx.AsyncClient() as http:
            ctx = RunContext(settings=two_web_providers, question="q", http=http)
            hits = await web_search(ctx, "bridge")
    assert tavily.called and asked == ["bridge"]
    assert {h.provider for h in hits} == {"wikipedia", "ddgs"}
    assert ctx.provider_failures == {"searxng": 0, "tavily": 1, "wikipedia": 0, "ddgs": 0}


@pytest.mark.asyncio
@respx.mock
async def test_fallback_is_not_asked_when_a_web_provider_found_pages(two_web_providers):
    from retriever import search

    respx.get("http://sx.local/search").mock(return_value=_web("https://t.org/x"))
    respx.post("https://api.tavily.com/search").mock(return_value=httpx.Response(200, json={"results": []}))
    respx.get("https://en.wikipedia.org/w/api.php").mock(return_value=_wiki())

    async def free(ctx, query, limit):
        raise AssertionError("free search asked although SearXNG found a page")

    with patch.dict(search.PROVIDERS, {"ddgs": free}):
        async with httpx.AsyncClient() as http:
            hits = await web_search(RunContext(settings=two_web_providers, question="q", http=http), "bridge")
    assert "https://t.org/x" in [h.url for h in hits]


@pytest.mark.asyncio
@respx.mock
async def test_wikipedia_alone_by_choice_does_not_ask_free_search(settings):
    """Someone who lists only Wikipedia gets only Wikipedia while it finds something."""
    from retriever import search

    settings.search_providers, settings.search_fallback = ["wikipedia"], ["ddgs"]
    respx.get("https://en.wikipedia.org/w/api.php").mock(return_value=_wiki())

    async def free(ctx, query, limit):
        raise AssertionError("free search asked although Wikipedia, the only provider listed, found a page")

    with patch.dict(search.PROVIDERS, {"ddgs": free}):
        async with httpx.AsyncClient() as http:
            hits = await web_search(RunContext(settings=settings, question="q", http=http), "bridge")
    assert [h.provider for h in hits] == ["wikipedia"]
