from typing import ClassVar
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
    settings.ddgs_backends = ["auto"]  # ddgs picks the engines: one DDGS().text call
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
    settings.ddgs_backends = ["auto"]  # ddgs picks the engines: one DDGS().text call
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


# --- ddgs_backends: each free engine asked on its own -------------------------------------------


def fake_engines(found: dict, calls: list | None = None):
    """A stand-in for search.ddgs_engine_search: engine -> results (a list) or an exception to raise."""

    def run(name, query, timeout):
        if calls is not None:
            calls.append((name, query))
        out = found[name]
        if isinstance(out, Exception):
            raise out
        return out

    return run


def row(url):
    return {"title": url, "href": url, "body": "b"}


@pytest.mark.asyncio
async def test_ddgs_backends_asks_each_engine_named_on_its_own(settings, monkeypatch):
    from retriever import search

    calls = []
    monkeypatch.setattr(search, "ddgs_engine_search", fake_engines(
        {"brave": [row("https://a.org/1"), row("https://b.org/2")], "yandex": [row("https://b.org/2")]}, calls))
    settings.ddgs_backends = ["brave", "yandex"]
    ctx = RunContext(settings=settings, question="q")
    hits = await search._ddgs(ctx, "the query", 5)
    assert sorted(calls) == [("brave", "the query"), ("yandex", "the query")]
    # fused as providers are: the page both engines found comes first
    assert [h.url for h in hits] == ["https://b.org/2", "https://a.org/1"]
    assert {h.provider for h in hits} == {"ddgs"}
    engines = {t["engine"]: t["outcome"] for t in ctx.stats.timings if t["step"] == "search_engine"}
    assert engines == {"brave": "results", "yandex": "results"}


@pytest.mark.asyncio
async def test_one_failing_engine_does_not_stop_the_others(settings, monkeypatch):
    from retriever import search

    monkeypatch.setattr(search, "ddgs_engine_search", fake_engines({
        "google": search.EngineBlocked("google", "HTTP 403", 403),
        "mojeek": TimeoutError("slow"),
        "yandex": [row("https://y.org/1")],
    }))
    settings.ddgs_backends = ["google", "mojeek", "yandex"]
    ctx = RunContext(settings=settings, question="q")
    hits = await search._ddgs(ctx, "query", 5)
    assert [h.url for h in hits] == ["https://y.org/1"]
    assert ctx.provider_failures == {"ddgs/google": 1, "ddgs/mojeek": 1, "ddgs/yandex": 0}
    outcomes = {t["engine"]: t["outcome"] for t in ctx.stats.timings if t["step"] == "search_engine"}
    assert outcomes == {"google": "EngineBlocked", "mojeek": "TimeoutError", "yandex": "results"}


@pytest.mark.asyncio
async def test_every_engine_failing_is_a_failed_search(settings, monkeypatch):
    """web_search counts ddgs as failed (and goes on with the other providers)."""
    from retriever import search

    monkeypatch.setattr(search, "ddgs_engine_search", fake_engines({
        "brave": search.EngineBlocked("brave", "HTTP 429", 429),
        "yandex": search.EngineBlocked("yandex", "robot check (HTTP 200)", 200),
    }))
    settings.ddgs_backends = ["brave", "yandex"]

    async def wiki(ctx, query, limit):
        return [SearchHit(title="W", url="https://en.wikipedia.org/wiki/W", provider="wikipedia")]

    settings.search_providers = ["wikipedia", "ddgs"]
    ctx = RunContext(settings=settings, question="q")
    with patch.dict(search.PROVIDERS, {"wikipedia": wiki}):
        hits = await web_search(ctx, "query")
    assert [h.provider for h in hits] == ["wikipedia"]
    assert ctx.provider_failures["ddgs"] == 1


@pytest.mark.asyncio
async def test_an_engine_that_failed_twice_in_a_row_is_left_out(settings, monkeypatch):
    from retriever import search

    calls = []
    monkeypatch.setattr(search, "ddgs_engine_search", fake_engines({
        "google": search.EngineBlocked("google", "HTTP 403", 403), "yandex": [row("https://y.org/1")]}, calls))
    settings.ddgs_backends = ["google", "yandex"]
    ctx = RunContext(settings=settings, question="q")
    for n in range(3):
        await search._ddgs(ctx, f"query {n}", 5)
    assert [q for e, q in calls if e == "google"] == ["query 0", "query 1"]
    assert [q for e, q in calls if e == "yandex"] == ["query 0", "query 1", "query 2"]


def test_ddgs_backends_default_and_unknown_names(settings):
    from retriever.config import DEFAULT_DDGS_BACKENDS, Settings
    from retriever.search import ddgs_engines

    assert Settings(_env_file=None).ddgs_backends == list(DEFAULT_DDGS_BACKENDS)
    assert "wikipedia" not in DEFAULT_DDGS_BACKENDS  # the wikipedia provider covers it
    settings.ddgs_backends = ["Yandex", "nope", "yandex", " bing "]
    assert ddgs_engines(settings) == ["yandex", "bing"]
    settings.ddgs_backends = ["auto"]
    assert ddgs_engines(settings) == ["auto"]
    settings.ddgs_backends = []
    assert ddgs_engines(settings) == ["auto"]


def test_ddgs_engine_class_reaches_engines_ddgs_switched_off():
    from retriever.search import DDGS_ENGINES, ddgs_engine_class

    for name in DDGS_ENGINES:
        cls = ddgs_engine_class(name)
        assert cls.name == name and cls.category == "text"
    assert ddgs_engine_class("bing").disabled  # off in ddgs, still callable here


class FakeResponse:
    def __init__(self, status, text):
        self.status_code, self.text = status, text


def fake_engine_class(status, text, results):
    from ddgs.results import TextResult

    class Engine:
        search_method = "GET"
        search_url = "https://engine.example/search"
        sent: ClassVar[list] = []

        def __init__(self, timeout=None):
            self.http_client = self

        def build_payload(self, query, region, safesearch, timelimit, page):
            return {"q": query}

        def request(self, method, url, **kwargs):
            Engine.sent.append((method, url, kwargs))
            return FakeResponse(status, text)

        def extract_results(self, html):
            return [TextResult(title=t, href=h, body="b") for t, h in results]

        def post_extract_results(self, found):
            return found

    return Engine


@pytest.mark.parametrize(("status", "text", "results", "reason"), [
    (429, "Too Many Requests", [], "HTTP 429"),
    (202, "<html>anomaly</html>", [], "HTTP 202"),
    (200, "<html>Please solve this CAPTCHA</html>", [], "robot check (HTTP 200)"),
])
def test_ddgs_engine_search_reports_a_block_not_an_empty_search(monkeypatch, status, text, results, reason):
    from retriever import search

    monkeypatch.setattr(search, "ddgs_engine_class", lambda name: fake_engine_class(status, text, results))
    with pytest.raises(search.EngineBlocked) as err:
        search.ddgs_engine_search("bing", "query", 5)
    assert err.value.reason == reason and err.value.engine == "bing"


def test_ddgs_engine_search_returns_results_and_empty(monkeypatch):
    from retriever import search

    cls = fake_engine_class(200, "<html>ok</html>", [("T", "https://t.org/1"), ("No link", "")])
    monkeypatch.setattr(search, "ddgs_engine_class", lambda name: cls)
    assert search.ddgs_engine_search("yandex", "my query", 5) == [{"title": "T", "href": "https://t.org/1", "body": "b"}]
    assert cls.sent == [("GET", "https://engine.example/search", {"params": {"q": "my query"}})]
    monkeypatch.setattr(search, "ddgs_engine_class", lambda name: fake_engine_class(200, "<html>no hits</html>", []))
    assert search.ddgs_engine_search("yandex", "query", 5) == []


@pytest.mark.asyncio
async def test_a_paid_provider_without_its_key_is_skipped_quietly(settings):
    """No key, no call and no warning: only the free providers run."""
    from retriever import search

    settings.search_providers = ["brave", "searxng", "exa", "tavily", "jina", "wikipedia", "ddgs"]
    assert search.enabled_providers(settings) == ["wikipedia", "ddgs"]

    async def must_not_run(ctx, query, limit):
        raise AssertionError("a provider without its key was asked")

    async def free(ctx, query, limit):
        return [SearchHit(title="F", url=f"https://{ctx.question}.org/{limit}", provider="ddgs")]

    events = []
    ctx = RunContext(settings=settings, question="free", on_event=lambda kind, message: events.append(kind))
    paid = dict.fromkeys(("brave", "searxng", "exa", "tavily", "jina"), must_not_run)
    with patch.dict(search.PROVIDERS, {**paid, "wikipedia": free, "ddgs": free}):
        hits = await web_search(ctx, "query")
    assert hits and events == []
    assert {t["provider"] for t in ctx.stats.timings if t["step"] == "search"} == {"wikipedia", "ddgs"}


@pytest.mark.asyncio
async def test_a_query_keeps_page_candidates_results_and_only_the_free_scrapers_are_asked_for_more(settings):
    """Scraping gives links only, so a walled page needs a next one: the scrapers are asked for
    page_candidates results; the search APIs for search_results_per_query, so they cost the same.
    Either way the merged list keeps up to page_candidates, so both paths try as many pages."""
    from retriever import search

    asked = {}

    def provider(name):
        async def run(ctx, query, limit):
            asked[name] = limit
            return [SearchHit(title=f"{name}{i}", url=f"https://{name}.org/{i}", provider=name) for i in range(limit)]
        return run

    settings.search_providers = ["exa", "ddgs"]
    settings.exa_api_key = "k"
    settings.web_scraping = "on"
    settings.search_results_per_query, settings.page_candidates = 6, 12
    ctx = RunContext(settings=settings, question="q")
    with patch.dict(search.PROVIDERS, {"exa": provider("exa"), "ddgs": provider("ddgs")}):
        free = await web_search(ctx, "scraped")
        assert asked == {"ddgs": 12} and len(free) == 12
        settings.web_scraping = "off"
        asked.clear()
        paid = await web_search(ctx, "paid")
    assert asked == {"exa": 6} and len(paid) == 6  # one API's six results: all it gave


@pytest.mark.asyncio
async def test_queries_that_send_wikipedia_the_same_words_make_one_wikipedia_search(settings):
    """Wikipedia gets a query's keywords, so the question and its keyword query send it the same
    words: one request, whose hits both queries get. The other providers get each query."""
    import asyncio

    from retriever import search

    asked: dict[str, list[str]] = {"wikipedia": [], "ddgs": []}

    def provider(name):
        async def run(ctx, query, limit):
            asked[name].append(query)
            await asyncio.sleep(0.01)  # both queries are in flight at once
            return [SearchHit(title=name, url=f"https://{name}.org/{len(asked[name])}", provider=name)]
        return run

    settings.search_providers = ["wikipedia", "ddgs"]
    ctx = RunContext(settings=settings, question="q")
    question = "When was the Eiffel Tower completed?"
    with patch.dict(search.PROVIDERS, {"wikipedia": provider("wikipedia"), "ddgs": provider("ddgs")}):
        first, second = await asyncio.gather(web_search(ctx, question),
                                             web_search(ctx, search.keyword_query(question)))
        later = await web_search(ctx, "Eiffel Tower completed?!")  # the same search: the cache
    assert len(asked["wikipedia"]) == 1 and len(asked["ddgs"]) == 2
    assert "https://wikipedia.org/1" in {h.url for h in first} and "https://wikipedia.org/1" in {h.url for h in second}
    assert later == second
    searches = [t for t in ctx.stats.timings if t["step"] == "search"]
    assert [t["provider"] for t in searches].count("wikipedia") == 1  # the report counts one request


@pytest.mark.asyncio
async def test_a_wikipedia_search_that_fails_fails_once_and_the_other_query_gets_no_hits(settings):
    import asyncio

    from retriever import search

    calls = []

    async def wiki(ctx, query, limit):
        calls.append(query)
        await asyncio.sleep(0.01)
        raise RuntimeError("HTTP 429")

    async def free(ctx, query, limit):
        return [SearchHit(title="F", url=f"https://f.org/{len(query)}", provider="ddgs")]

    settings.search_providers = ["wikipedia", "ddgs"]
    ctx = RunContext(settings=settings, question="q")
    with patch.dict(search.PROVIDERS, {"wikipedia": wiki, "ddgs": free}):
        hits = await asyncio.gather(web_search(ctx, "Who wrote Pride and Prejudice?"),
                                    web_search(ctx, "wrote Pride Prejudice"))
    assert len(calls) == 1 and ctx.provider_failures["wikipedia"] == 1
    assert all(h and {x.provider for x in h} == {"ddgs"} for h in hits)


@pytest.mark.asyncio
async def test_stopping_one_query_does_not_stop_the_wikipedia_search_the_other_waits_on(settings):
    import asyncio

    from retriever import search

    async def wiki(ctx, query, limit):
        await asyncio.sleep(0.05)
        return [SearchHit(title="W", url="https://en.wikipedia.org/wiki/W", provider="wikipedia")]

    settings.search_providers = ["wikipedia"]
    ctx = RunContext(settings=settings, question="q")
    with patch.dict(search.PROVIDERS, {"wikipedia": wiki}):
        owner = asyncio.create_task(web_search(ctx, "wrote Pride Prejudice"))
        await asyncio.sleep(0.01)
        waiter = asyncio.create_task(web_search(ctx, "Who wrote Pride and Prejudice?"))
        await asyncio.sleep(0.01)
        waiter.cancel()
        assert [h.url for h in await owner] == ["https://en.wikipedia.org/wiki/W"]
    with pytest.raises(asyncio.CancelledError):
        await waiter


async def test_a_keyword_query_goes_to_the_free_engines_only(monkeypatch):
    """keyword_query=scraping: the question goes to every provider, its keyword query to SearXNG and ddgs only."""
    from retriever import search
    from retriever.config import Settings
    from retriever.context import RunContext
    from retriever.models import SearchHit

    asked = []

    def provider(name):
        async def run(ctx, query, limit):
            asked.append((name, query))
            return [SearchHit(url=f"https://{name}.example/{len(asked)}", title=query)]
        return run

    for name in ("searxng", "exa", "wikipedia"):
        monkeypatch.setitem(search.PROVIDERS, name, provider(name))
    s = Settings(search_providers=["searxng", "exa", "wikipedia"], exa_api_key="k", searxng_url="http://127.0.0.1:1",
                 web_scraping="on", paid_search=True)
    ctx = RunContext(question="When was the Alpha Engine released?", settings=s)
    monkeypatch.setattr(search, "primary_providers", lambda ctx: ["searxng", "exa", "wikipedia"])
    ctx.extras["scraping_only_queries"] = {search.query_key("Alpha Engine released")}
    await search.web_search(ctx, "When was the Alpha Engine released?")
    await search.web_search(ctx, "Alpha Engine released")
    assert {n for n, q in asked if q == "Alpha Engine released"} == {"searxng"}
    assert {n for n, q in asked if q.startswith("When")} == {"searxng", "exa", "wikipedia"}
