"""Which pages a sub-question reads (retriever/pages.py, fetch.py; ROADMAP Phase 6).

All offline: HTTP through respx, page fetching through a fake with set delays and verdicts."""

import asyncio
import gzip
import io
import json
import time
from collections import Counter

import httpx
import pytest
import respx
from rich.console import Console

from retriever.context import RunContext
from retriever.fetch import canonical_of, doi_of, fetch_document
from retriever.models import Document, SearchHit
from retriever.pages import (
    PageBoard,
    PageVerdict,
    fingerprint,
    first_good,
    grid_summary,
    mark_used,
    read_pages,
    url_key,
    wall_reason,
)
from retriever.search import keep_provider_text, keyword_query, merge_results, normalize_url, web_search

BODY = " ".join(f"Sentence {i} about suspension bridges and the cables that hold their decks." for i in range(12))
ARTICLE = f"<html><head><title>Bridges</title></head><body><nav>Menu</nav><article><p>{BODY}</p></article></body></html>"
HTML = {"content-type": "text/html; charset=utf-8"}


def html_page(text: str, title: str = "Page", head: str = "") -> str:
    return f"<html><head><title>{title}</title>{head}</head><body><article><p>{text}</p></article></body></html>"


# --- the same page under several addresses ---------------------------------------------------------


@pytest.mark.parametrize(("a", "b"), [
    ("https://en.wikipedia.org/wiki/Fran%C3%A7ois_d%27Orl%C3%A9ans", "https://en.wikipedia.org/wiki/François_d'Orléans"),
    ("https://en.wikipedia.org/wiki/1999%E2%80%932000_season", "https://en.wikipedia.org/wiki/1999–2000_season"),
    ("http://example.org/a", "https://example.org/a"),
    ("https://www.example.org/a", "https://example.org/a"),
    ("https://m.example.org/a", "https://example.org/a"),
    ("https://en.m.wikipedia.org/wiki/Bridge", "https://en.wikipedia.org/wiki/Bridge"),
    ("https://example.org:443/a", "https://example.org/a"),
    ("https://example.org/seasons/", "https://example.org/seasons"),
    ("https://example.org/docs/index.html", "https://example.org/docs"),
    ("https://example.org/a?utm_source=x&b=2&a=1&fbclid=z", "https://example.org/a?a=1&b=2"),
    ("https://example.org/a#section", "https://example.org/a"),
    ("https://en.wikipedia.org/wiki/Deputy_Speaker?action=raw", "https://en.wikipedia.org/wiki/Deputy_Speaker"),
    ("https://en.wikipedia.org/w/index.php?title=Deputy Speaker&action=raw", "https://en.wikipedia.org/wiki/Deputy_Speaker"),
    ("https://en.wikipedia.org/w/index.php?title=Bridge&printable=yes", "https://en.wikipedia.org/wiki/Bridge"),
])
def test_one_page_under_two_addresses_has_one_key(a, b):
    """Fixtures (2026-12-15): 4 of 20 SimpleQA and 4 of 28 web30 questions spent 2-3 of their 5
    page slots on one page under several addresses."""
    assert url_key(a) == url_key(b)


def test_different_pages_keep_different_keys():
    assert url_key("https://example.org/a?id=1") != url_key("https://example.org/a?id=2")
    assert url_key("https://en.wikipedia.org/w/index.php?title=Bridge&action=history") != url_key(
        "https://en.wikipedia.org/wiki/Bridge")  # the history is another page
    assert url_key("https://en.wikipedia.org/w/index.php?title=Bridge&oldid=5") != url_key(
        "https://en.wikipedia.org/wiki/Bridge")  # an old revision too
    assert url_key("https://example.org/a") != url_key("https://example.com/a")
    assert url_key("https://example.org/seasons") != url_key("https://example.org/seasons/en")
    assert url_key("file:///home/me/Notes/A.md") == "file:///home/me/Notes/A.md"
    assert normalize_url("http://www.example.org/x/") == url_key("https://example.org/x")


def test_the_same_text_has_one_fingerprint():
    assert fingerprint("The Bridge, opened in 1937.") == fingerprint("the bridge  opened in 1937")
    assert fingerprint("x " * 3000 + "footer A") == fingerprint("x " * 3000 + "footer B")
    assert fingerprint("Opened in 1937.") != fingerprint("Opened in 1938.")


# --- bot walls -------------------------------------------------------------------------------------


@pytest.mark.parametrize(("status", "headers", "text", "title", "why"), [
    (403, {}, "", "", "HTTP 403"),
    (429, {}, BODY, "", "HTTP 429"),
    (503, {}, "", "", "HTTP 503"),
    (200, {"CF-Mitigated": "challenge"}, BODY, "", "Cloudflare challenge"),
    (200, {}, "Performing security verification. This website uses a security service.", "", "performing security verification"),
    (200, {}, "Let’s confirm you are human. Complete the security check before continuing.", "", "confirm you are human"),
    (200, {}, "Enable JavaScript and cookies to continue", "Just a moment...", "just a moment"),
    (200, {}, "You've been blocked by network security.", "", "been blocked"),
])
def test_walls_are_recognised_by_status_header_or_known_interstitial(status, headers, text, title, why):
    """Fixtures held 233-670-character walls that passed min_document_chars and took slots."""
    assert why in wall_reason(status, headers, text, title)


def test_a_202_challenge_and_an_aws_waf_challenge_are_walls():
    """degruyterbrill.com (2026-12-15): three cards showed "HTTP 202" as failed, so the site was
    never counted as blocking and was asked again."""
    assert wall_reason(202, {}, "", "") == "HTTP 202 (challenge)"
    assert wall_reason(202, {}, "<script>challenge()</script>", "") == "HTTP 202 (challenge)"
    assert wall_reason(200, {"x-amzn-waf-action": "challenge"}, BODY, "") == "AWS WAF challenge"
    assert wall_reason(202, {}, BODY * 3, "") == ""  # a long page sent with 202 is not a challenge


def test_a_short_page_that_only_asks_for_javascript_is_not_a_page():
    """scribd.com (2026-12-15): a 286-character notice was kept as a page read ("0k chars")."""
    from retriever.pages import needs_javascript

    notice = "JavaScript is disabled in your browser. Please enable JavaScript to proceed. " * 3
    assert len(notice) < 300 and needs_javascript(notice)
    assert needs_javascript("Loading…", "This app requires JavaScript")
    assert not needs_javascript("How to enable JavaScript in Firefox. " + BODY * 2)  # a real page about it
    assert not needs_javascript("A short page about bridges.")


def test_real_pages_are_not_walls():
    assert wall_reason(200, {}, BODY, "Bridges") == ""
    assert wall_reason(404, {}, "Not found", "") == ""  # gone, not blocked
    long_article = "How CAPTCHA works: 'verify you are human' prompts. " + BODY * 5
    assert len(long_article) > 2000 and wall_reason(200, {}, long_article, "") == ""


# --- what fetching a page comes to -----------------------------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_each_page_gets_a_verdict(settings):
    respx.get("https://ok.org/a").mock(return_value=httpx.Response(
        200, html=html_page(BODY, head='<link rel="canonical" href="https://ok.org/canonical-a">'), headers=HTML))
    respx.get("https://walled.org/a").mock(return_value=httpx.Response(403, text="Access Denied"))
    respx.get("https://cf.org/a").mock(return_value=httpx.Response(
        200, html=html_page("Checking your browser before accessing cf.org.", "Just a moment..."), headers=HTML))
    respx.get("https://gone.org/a").mock(return_value=httpx.Response(404))
    respx.get("https://tiny.org/a").mock(return_value=httpx.Response(200, html=html_page("Too little."), headers=HTML))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        ok = await fetch_document(ctx, "https://ok.org/a")
        for u in ("https://walled.org/a", "https://cf.org/a", "https://gone.org/a", "https://tiny.org/a"):
            assert await fetch_document(ctx, u) is None
    v = ctx.page_verdicts
    assert ok is not None and ok.canonical == "https://ok.org/canonical-a"
    assert v["https://ok.org/a"].state == "read" and v["https://ok.org/a"].chars == len(ok.text)
    assert (v["https://walled.org/a"].state, v["https://walled.org/a"].reason, v["https://walled.org/a"].status) == (
        "blocked", "HTTP 403", 403)
    assert v["https://cf.org/a"].state == "blocked" and "just a moment" in v["https://cf.org/a"].reason
    assert (v["https://gone.org/a"].state, v["https://gone.org/a"].reason) == ("failed", "HTTP 404")
    assert v["https://tiny.org/a"].state == "short" and v["https://tiny.org/a"].reason.startswith("too short (")
    assert (ctx.stats.pages_fetched, ctx.stats.pages_failed, ctx.stats.pages_blocked) == (1, 4, 2)


def test_canonical_and_doi_are_read_from_the_page_and_address():
    assert canonical_of('<link href="https://a.org/x" rel="canonical">') == "https://a.org/x"
    assert canonical_of('<link rel="canonical" href="/x">') == ""  # only absolute addresses
    assert doi_of("https://doi.org/10.1093/nar/gkab1112") == "10.1093/nar/gkab1112"
    assert doi_of("https://pubs.acs.org/doi/10.1021/jacs.0c01234") == "10.1021/jacs.0c01234"
    assert doi_of("https://example.org/10.1000/not-a-doi-path") == ""


@pytest.mark.asyncio
@respx.mock
async def test_once_a_site_has_blocked_enough_pages_its_other_pages_are_not_downloaded(settings):
    """Pages of one site start together; the blocked count is kept as each page is refused, so the
    third page of a site that refused two is not downloaded, but can still be read another way."""
    settings.blocked_site_limit = 2
    route = respx.get(url__regex=r"https://www\.degruyterbrill\.com/.*").mock(return_value=httpx.Response(202))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        keep_provider_text(ctx, [[SearchHit(url="https://www.degruyterbrill.com/4", content=BODY, provider="exa")]])
        for n in (1, 2, 3):
            assert await fetch_document(ctx, f"https://www.degruyterbrill.com/{n}") is None
        rescued = await fetch_document(ctx, "https://www.degruyterbrill.com/4")
    v = ctx.page_verdicts
    assert [v[f"https://www.degruyterbrill.com/{n}"].state for n in (1, 2, 3)] == ["blocked", "blocked", "skipped"]
    assert v["https://www.degruyterbrill.com/1"].reason == "HTTP 202 (challenge)"
    assert v["https://www.degruyterbrill.com/3"].reason == "this site blocked earlier pages"
    assert route.call_count == 2 and ctx.extras["blocked_sites"]["degruyterbrill.com"] == 2
    assert rescued is not None and v["https://www.degruyterbrill.com/4"].via == "search provider's copy"


@pytest.mark.asyncio
@respx.mock
async def test_a_javascript_notice_is_not_read_but_another_route_can_read_the_page(settings):
    notice = html_page("JavaScript is disabled in your browser. Please enable JavaScript to proceed. " * 3, "Scribd")
    respx.get("https://www.scribd.com/doc/1").mock(return_value=httpx.Response(200, html=notice, headers=HTML))
    respx.get("https://www.scribd.com/doc/2").mock(return_value=httpx.Response(200, html=notice, headers=HTML))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        assert await fetch_document(ctx, "https://www.scribd.com/doc/1") is None
        keep_provider_text(ctx, [[SearchHit(url="https://www.scribd.com/doc/2", content=BODY, provider="tavily")]])
        rescued = await fetch_document(ctx, "https://www.scribd.com/doc/2")
    v = ctx.page_verdicts["https://www.scribd.com/doc/1"]
    assert (v.state, v.reason) == ("failed", "needs JavaScript")
    assert ctx.extras["blocked_sites"]["scribd.com"] == 0  # needing a browser is not blocking
    assert rescued is not None and rescued.text == BODY


@pytest.mark.asyncio
@respx.mock
async def test_a_walled_page_is_read_from_the_search_providers_copy(settings):
    """Exa and Tavily send the page's text with the result; it is used when the page refuses."""
    settings.provider_text_chars = 20000
    respx.get("https://walled.org/a").mock(return_value=httpx.Response(403))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        keep_provider_text(ctx, [[SearchHit(url="https://www.walled.org/a/", title="A", content="short", provider="tavily")],
                                 [SearchHit(url="https://walled.org/a", title="A", content=BODY, provider="exa")]])
        doc = await fetch_document(ctx, "https://walled.org/a")
    assert ctx.extras["provider_text"][url_key("https://walled.org/a")]["provider"] == "exa"  # the longest copy
    assert doc is not None and doc.text == BODY
    verdict = ctx.page_verdicts["https://walled.org/a"]
    assert verdict.state == "read" and verdict.via == "search provider's copy" and verdict.status == 403
    assert ctx.stats.pages_via_fallback == 1 and ctx.stats.pages_blocked == 0


@pytest.mark.asyncio
@respx.mock
async def test_a_walled_paper_is_read_from_its_open_access_copy(settings):
    settings.page_fallbacks = ["doi"]
    respx.get("https://doi.org/10.1234/abc.5").mock(return_value=httpx.Response(403))
    openalex = respx.get("https://api.openalex.org/works/doi:10.1234/abc.5").mock(return_value=httpx.Response(
        200, json={"title": "Paper", "best_oa_location": {"pdf_url": None, "landing_page_url": "https://repo.org/abc5"}}))
    respx.get("https://repo.org/abc5").mock(return_value=httpx.Response(200, html=html_page(BODY, "Paper"), headers=HTML))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        doc = await fetch_document(ctx, "https://doi.org/10.1234/abc.5")
    assert openalex.called and doc is not None and doc.url == "https://repo.org/abc5"
    assert ctx.page_verdicts["https://doi.org/10.1234/abc.5"].via == "open-access copy"
    assert [t["step"] for t in ctx.stats.timings if t["step"].startswith("fallback")] == ["fallback_doi"]


@pytest.mark.asyncio
@respx.mock
async def test_a_walled_page_is_read_from_the_archive_and_cited_there(settings):
    settings.page_fallbacks = ["archive"]
    respx.get("https://walled.org/a").mock(return_value=httpx.Response(429))
    respx.get("https://archive.org/wayback/available").mock(return_value=httpx.Response(
        200, json={"archived_snapshots": {"closest": {"available": True, "timestamp": "20260101000000"}}}))
    respx.get("https://web.archive.org/web/20260101000000id_/https://walled.org/a").mock(
        return_value=httpx.Response(200, html=html_page(BODY), headers=HTML))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        doc = await fetch_document(ctx, "https://walled.org/a")
    assert doc is not None and doc.url == "https://web.archive.org/web/20260101000000/https://walled.org/a"
    assert ctx.page_verdicts["https://walled.org/a"].via == "Internet Archive copy"


@pytest.mark.asyncio
@respx.mock
async def test_a_reader_shown_the_wall_does_not_count_as_reading_the_page(settings):
    settings.reader_fallback = "jina"
    respx.get("https://walled.org/a").mock(return_value=httpx.Response(403))
    respx.get("https://r.jina.ai/https://walled.org/a").mock(return_value=httpx.Response(
        200, text="Just a moment... Verify you are human by completing the action below." + " " * 300))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        assert await fetch_document(ctx, "https://walled.org/a") is None
    assert ctx.page_verdicts["https://walled.org/a"].state == "blocked"


@pytest.mark.asyncio
@respx.mock
async def test_only_routes_that_apply_are_tried_and_only_for_top_ranked_pages(settings):
    settings.page_fallbacks = ["provider", "doi", "reader", "archive"]
    settings.reader_fallback = "none"
    respx.get("https://walled.org/top").mock(return_value=httpx.Response(403))
    respx.get("https://walled.org/low").mock(return_value=httpx.Response(403))
    wayback = respx.get("https://archive.org/wayback/available").mock(
        return_value=httpx.Response(200, json={"archived_snapshots": {}}))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        ctx.extras["fallback_ok"] = {"https://walled.org/top"}
        assert await fetch_document(ctx, "https://walled.org/top") is None
        assert await fetch_document(ctx, "https://walled.org/low") is None
    tried = [(t["step"], t["url"]) for t in ctx.stats.timings if t["step"].startswith("fallback")]
    assert tried == [("fallback_archive", "https://walled.org/top")]  # no copy, no DOI, no reader; low not tried
    assert wayback.call_count == 1


# --- reading a sub-question's pages ----------------------------------------------------------------


class FakeFetcher:
    """Pages by address: (seconds, Document or None, verdict). Records what was asked."""

    def __init__(self, pages: dict):
        self.pages = pages
        self.asked: list[str] = []
        self.cancelled: list[str] = []

    async def fetch(self, ctx, url, title_hint=""):
        self.asked.append(url)
        seconds, doc, verdict = self.pages[url]
        try:
            await asyncio.sleep(seconds)
        except asyncio.CancelledError:
            self.cancelled.append(url)
            raise
        if isinstance(doc, Exception):
            raise doc
        ctx.page_verdicts[url] = verdict or PageVerdict(state="read" if doc else "failed")
        return doc


def doc(url: str, text: str = BODY, **kw) -> Document:
    return Document(url=url, title=url, text=f"{url}: {text}", **kw)


def hits(*urls: str) -> list[SearchHit]:
    return [SearchHit(url=u, title=u) for u in urls]


def events(ctx) -> list[dict]:
    got = []
    ctx.on_event = lambda kind, message: got.append(json.loads(message)) if kind == "pages" else None
    return got


async def test_blocked_duplicate_and_failed_pages_give_their_slots_to_the_next_results(settings):
    settings.pages_per_subquestion = 2
    copy_text = doc("https://b.org/x").text
    fake = FakeFetcher({
        "https://a.org/x": (0, None, PageVerdict(state="blocked", reason="HTTP 403")),
        "https://b.org/x": (0, doc("https://b.org/x"), None),
        "https://c.org/x": (0, Document(url="https://c.org/x", text=copy_text), None),  # b's text again
        "https://d.org/x": (0, None, PageVerdict(state="failed", reason="HTTP 404")),
        "https://e.org/x": (0.01, doc("https://e.org/x"), None),
        "https://f.org/x": (5, doc("https://f.org/x"), None),
    })
    ctx = RunContext(settings=settings, question="q")
    sent = events(ctx)
    started = time.monotonic()
    reading = await read_pages(ctx, fake, hits(*fake.pages), grid="S1", title="Which bridge?")
    assert time.monotonic() - started < 2
    assert [d.url for d in reading.docs] == ["https://b.org/x", "https://e.org/x"]
    assert reading.states == {"https://a.org/x": "blocked", "https://b.org/x": "read", "https://c.org/x": "duplicate",
                              "https://d.org/x": "failed", "https://e.org/x": "read", "https://f.org/x": "not needed"}
    await asyncio.sleep(0)  # the cancelled fetch sees its cancellation on the next turn of the loop
    assert fake.cancelled == ["https://f.org/x"] and ctx.stats.pages_duplicate == 1
    assert ctx.extras["fallback_ok"] == {"https://a.org/x", "https://b.org/x"}  # the top `want` only
    last = sent[-1]
    assert last["grid"] == "S1" and last["title"] == "Which bridge?"
    assert [c["state"] for c in last["cards"]] == ["blocked", "read", "duplicate", "failed", "read", "not needed"]
    assert last["cards"][0]["note"] == "HTTP 403" and last["cards"][2]["note"] == "same page as https://b.org/x"
    assert last["cards"][1]["chars"] == len(fake.pages["https://b.org/x"][1].text) and last["cards"][1]["preview"]


async def test_when_a_copy_arrives_first_the_better_ranked_address_keeps_the_slot(settings):
    """Found by the test above: pages that finished together were taken in no set order, so a
    lower-ranked copy could hold the slot and the better-ranked original was called the duplicate."""
    settings.pages_per_subquestion = 2
    text = doc("https://orig.org/x").text
    fake = FakeFetcher({"https://orig.org/x": (0.03, doc("https://orig.org/x"), None),
                        "https://other.org/y": (0.1, doc("https://other.org/y"), None),
                        "https://mirror.org/x": (0, Document(url="https://mirror.org/x", text=text), None)})
    ctx = RunContext(settings=settings, question="q")
    sent = events(ctx)
    reading = await read_pages(ctx, fake, hits(*fake.pages), grid="S1")
    assert [d.url for d in reading.docs] == ["https://orig.org/x", "https://other.org/y"]
    assert reading.states["https://mirror.org/x"] == "duplicate" and ctx.stats.pages_duplicate == 1
    assert [c["state"] for c in sent[-1]["cards"]] == ["read", "read", "duplicate"]
    assert sent[-1]["cards"][2]["note"] == "same page as https://orig.org/x"


async def test_a_better_ranked_page_still_loading_is_not_waited_for(settings):
    """Once enough good pages are in, reading ends: a slower page ranked above them is left out."""
    settings.pages_per_subquestion = 1
    fake = FakeFetcher({"https://slow.org/x": (0.5, doc("https://slow.org/x"), None),
                        "https://fast.org/x": (0, doc("https://fast.org/x"), None)})
    started = time.monotonic()
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert time.monotonic() - started < 0.3
    assert [d.url for d in reading.docs] == ["https://fast.org/x"]
    assert reading.states["https://slow.org/x"] == "not needed"


async def test_a_better_ranked_page_that_has_arrived_when_reading_ends_still_counts(settings):
    """Pages that finished together are all taken, in rank order, even past the number wanted."""
    settings.pages_per_subquestion = 1
    fake = FakeFetcher({"https://top.org/x": (0, doc("https://top.org/x"), None),
                        "https://next.org/x": (0, doc("https://next.org/x"), None),
                        "https://slow.org/x": (0.5, doc("https://slow.org/x"), None)})
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert [d.url for d in reading.docs] == ["https://top.org/x", "https://next.org/x"]
    assert reading.states["https://slow.org/x"] == "not needed"


class ExtractingFetcher(FakeFetcher):
    """Pages by address: (download seconds, seconds turning it into text, Document). The card reads
    "reading" between the two, as fetch.py sets it once the download is in."""

    async def fetch(self, ctx, url, title_hint=""):
        self.asked.append(url)
        download, extract, page = self.pages[url]
        try:
            await asyncio.sleep(download)
            ctx.pages.update(url, state="reading")
            await asyncio.sleep(extract)
        except asyncio.CancelledError:
            self.cancelled.append(url)
            raise
        ctx.page_verdicts[url] = PageVerdict(state="read")
        return page


async def test_a_better_ranked_page_being_turned_into_text_is_waited_for(settings):
    """simpleqa-295 (PC run 6dd43750): Wikipedia's Black_hole, ranked 1, was downloaded but lost its
    slot to five small "Marcia" name pages that were read while its 1.7 MB were turned into text."""
    settings.pages_per_subquestion, settings.page_rank_wait_seconds = 2, 1.0
    fake = ExtractingFetcher({"https://big.org/x": (0, 0.2, doc("https://big.org/x")),
                              "https://small.org/a": (0, 0, doc("https://small.org/a")),
                              "https://small.org/b": (0.01, 0, doc("https://small.org/b"))})
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert [d.url for d in reading.docs] == ["https://big.org/x", "https://small.org/a", "https://small.org/b"]
    assert fake.cancelled == []


async def test_the_wait_for_better_ranked_pages_is_capped(settings):
    settings.pages_per_subquestion, settings.page_rank_wait_seconds = 1, 0.05
    fake = ExtractingFetcher({"https://big.org/x": (0, 5, doc("https://big.org/x")),
                              "https://small.org/a": (0, 0, doc("https://small.org/a"))})
    started = time.monotonic()
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert time.monotonic() - started < 1
    assert [d.url for d in reading.docs] == ["https://small.org/a"]
    assert reading.states["https://big.org/x"] == "not needed"


async def test_lower_ranked_pages_being_turned_into_text_are_not_waited_for(settings):
    settings.pages_per_subquestion, settings.page_rank_wait_seconds = 1, 5
    fake = ExtractingFetcher({"https://small.org/a": (0, 0, doc("https://small.org/a")),
                              "https://big.org/x": (0, 5, doc("https://big.org/x"))})
    started = time.monotonic()
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert time.monotonic() - started < 1
    assert [d.url for d in reading.docs] == ["https://small.org/a"]


async def test_no_rank_wait_reads_the_fastest_pages(settings):
    settings.pages_per_subquestion, settings.page_rank_wait_seconds = 1, 0
    fake = ExtractingFetcher({"https://big.org/x": (0, 0.5, doc("https://big.org/x")),
                              "https://small.org/a": (0, 0, doc("https://small.org/a"))})
    started = time.monotonic()
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert time.monotonic() - started < 0.3
    assert [d.url for d in reading.docs] == ["https://small.org/a"]


async def test_the_time_budget_stops_waiting_once_a_good_page_is_in(settings):
    settings.pages_per_subquestion, settings.page_budget_seconds = 2, 0.05
    fake = FakeFetcher({"https://slow.org/x": (5, doc("https://slow.org/x"), None),
                        "https://fast.org/x": (0, doc("https://fast.org/x"), None)})
    started = time.monotonic()
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert time.monotonic() - started < 1
    assert [d.url for d in reading.docs] == ["https://fast.org/x"]
    assert reading.states["https://slow.org/x"] == "not needed"


async def test_past_the_budget_with_nothing_read_it_waits_for_the_first_good_page(settings):
    settings.pages_per_subquestion, settings.page_budget_seconds = 2, 0.01
    fake = FakeFetcher({"https://a.org/x": (0, None, PageVerdict(state="blocked")),
                        "https://b.org/x": (0.05, doc("https://b.org/x"), None),
                        "https://c.org/x": (5, doc("https://c.org/x"), None)})
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert [d.url for d in reading.docs] == ["https://b.org/x"]


async def test_sites_that_blocked_earlier_pages_are_not_asked_again(settings):
    settings.blocked_site_limit = 2
    ctx = RunContext(settings=settings, question="q")
    ctx.extras["blocked_sites"] = Counter({"walled.org": 2})
    fake = FakeFetcher({"https://www.walled.org/y": (0, doc("https://walled.org/y"), None),
                        "https://ok.org/y": (0, doc("https://ok.org/y"), None)})
    sent = events(ctx)
    reading = await read_pages(ctx, fake, hits(*fake.pages), grid="S2")
    assert fake.asked == ["https://ok.org/y"] and reading.states["https://www.walled.org/y"] == "skipped"
    assert sent[-1]["cards"][0]["note"] == "this site blocked earlier pages"


async def test_same_page_by_canonical_or_redirect_and_fetch_errors(settings):
    settings.pages_per_subquestion = 5
    fake = FakeFetcher({
        "https://a.org/p": (0, doc("https://a.org/p", canonical="https://a.org/page"), None),
        "https://a.org/page?utm_source=x": (0, doc("https://a.org/page?utm_source=x", "other words"), None),
        "https://short.link/1": (0, doc("https://short.link/1", "third text"),
                                 PageVerdict(state="read", final_url="http://www.a.org/p/")),
        "https://boom.org/x": (0, RuntimeError("parser crash"), None),
    })
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1")
    assert [d.url for d in reading.docs] == ["https://a.org/p"]
    assert reading.states["https://a.org/page?utm_source=x"] == "duplicate"
    assert reading.states["https://short.link/1"] == "duplicate"
    assert reading.states["https://boom.org/x"] == "failed"


async def test_pages_with_a_passage_are_marked_used_and_cards_can_be_turned_off(settings):
    ctx = RunContext(settings=settings, question="q")
    sent = events(ctx)
    fake = FakeFetcher({"https://a.org/x": (0, doc("https://a.org/x"), None),
                        "https://b.org/x": (0, doc("https://b.org/x"), None)})
    await read_pages(ctx, fake, hits(*fake.pages), grid="S1")
    mark_used(ctx, "S1", {"https://b.org/x"})
    assert [c["state"] for c in sent[-1]["cards"]] == ["read", "used"]
    assert grid_summary(sent[-1]["cards"]) == "2 pages read (1 used)"

    settings.page_grid = "off"
    quiet = RunContext(settings=settings, question="q")
    none = events(quiet)
    await read_pages(quiet, FakeFetcher(dict(fake.pages)), hits(*fake.pages), grid="S1")
    assert none == []


def test_the_board_appends_a_second_reading_and_never_reopens_a_finished_card():
    sent = []
    board = PageBoard(lambda kind, message: sent.append(json.loads(message)))
    board.start("S1", "Q", hits("https://a.org/x", "https://b.org/x"))
    board.update("https://a.org/x", state="read")
    board.start("S1", "Q", hits("https://c.org/x"))
    assert [(c["url"], c["rank"]) for c in sent[-1]["cards"]] == [
        ("https://a.org/x", 1), ("https://b.org/x", 2), ("https://c.org/x", 3)]
    board.update("https://a.org/x", state="downloading")  # shared with another grid: stays read
    board.update("https://b.org/x", grid="S9", state="read")  # not in that grid: nothing changes
    assert [c.state for c in board.cards("S1")] == ["read", "waiting", "waiting"]
    assert len(sent) == 3
    assert grid_summary([{"state": s} for s in ("read", "blocked", "blocked", "duplicate", "not needed")]) == (
        "1 page read, 2 blocked, 1 duplicate, 1 not needed")


@pytest.mark.asyncio
async def test_a_shared_download_survives_one_reader_stopping(ctx):
    """Two sub-questions can share a page; one that stops waiting must not cancel it for the other."""
    from retriever import executor

    started, release = asyncio.Event(), asyncio.Event()

    async def slow_fetch(c, url, title_hint=""):
        started.set()
        await release.wait()
        return doc(url)

    tools = executor.WebTools()
    import retriever.fetch as fetch_module

    original = fetch_module.fetch_document
    fetch_module.fetch_document = slow_fetch
    try:
        first = asyncio.ensure_future(tools.fetch(ctx, "https://a.org/x"))
        await started.wait()
        second = asyncio.ensure_future(tools.fetch(ctx, "https://a.org/x"))
        await asyncio.sleep(0)
        first.cancel()
        release.set()
        got = await second
    finally:
        fetch_module.fetch_document = original
    assert got is not None and got.url == "https://a.org/x"


@pytest.mark.asyncio
async def test_a_page_nobody_waits_for_any_more_is_stopped(ctx):
    """When reading ends, a download left running would compete with the passage step for the CPU and
    the connection: once its last reader stops waiting, it is cancelled, and asked again it starts anew."""
    from retriever import executor

    started, stopped, calls = asyncio.Event(), [], []

    async def slow_fetch(c, url, title_hint=""):
        calls.append(url)
        started.set()
        try:
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            stopped.append(url)
            raise
        return doc(url)

    tools = executor.WebTools()
    import retriever.fetch as fetch_module

    original = fetch_module.fetch_document
    fetch_module.fetch_document = slow_fetch
    try:
        first = asyncio.ensure_future(tools.fetch(ctx, "https://a.org/x"))
        second = asyncio.ensure_future(tools.fetch(ctx, "https://a.org/x"))
        await started.wait()
        first.cancel()
        await asyncio.sleep(0.01)
        assert stopped == []  # the other reader still waits
        second.cancel()
        await asyncio.sleep(0.01)
        assert stopped == ["https://a.org/x"] and "https://a.org/x" not in ctx.extras["inflight_fetches"]
        third = asyncio.ensure_future(tools.fetch(ctx, "https://a.org/x"))
        await asyncio.sleep(0.01)
        assert calls == ["https://a.org/x", "https://a.org/x"]
        third.cancel()
    finally:
        fetch_module.fetch_document = original


def test_the_offline_replay_skips_walls_refusals_and_copies():
    pages = {
        "https://wall.org/x": Document(url="https://wall.org/x", title="Just a moment...", text="Checking your browser"),
        "https://a.org/x": doc("https://a.org/x"),
        "https://www.a.org/x/": doc("https://www.a.org/x/", "different text"),
        "https://refused.org/x": doc("https://refused.org/x"),
        "https://b.org/x": doc("https://b.org/x"),
    }
    verdicts = {"https://refused.org/x": {"state": "blocked", "status": 403}}
    order = hits("https://wall.org/x", "https://missing.org/x", "https://a.org/x", "https://www.a.org/x/",
                 "https://refused.org/x", "https://b.org/x")
    assert [d.url for d in first_good(order, pages, verdicts, 2)] == ["https://a.org/x", "https://b.org/x"]


def test_the_offline_replay_keeps_a_page_read_through_another_route():
    """simpleqa-3793 (2026-12-15): telegraphindia.com answered 403 and the page was read from the search
    provider's copy; the replay took the saved 403 for a wall and dropped a page the run had read."""
    pages = {"https://t.org/x": doc("https://t.org/x"), "https://b.org/x": doc("https://b.org/x", "other text")}
    verdicts = {"https://t.org/x": {"state": "read", "status": 403, "via": "search provider's copy"},
                "https://b.org/x": {"state": "read", "status": 403}}  # no other route: still a wall
    assert [d.url for d in first_good(hits("https://t.org/x", "https://b.org/x"), pages, verdicts, 2)] == ["https://t.org/x"]
    walled = {"https://t.org/x": Document(url="https://t.org/x", title="Just a moment...", text="Checking your browser")}
    assert first_good(hits("https://t.org/x"), walled, verdicts, 1) == []  # a copy that is a wall is still one


# --- search ------------------------------------------------------------------------------------------


def test_wikipedia_is_searched_with_the_questions_keywords():
    """A whole question returned unrelated popular pages from Wikipedia's search (2026-12-15)."""
    assert keyword_query("What day, month, and year did DisneyFest open in Singapore?") == "DisneyFest open Singapore"
    assert keyword_query("Who is the author of 'Dune'?") == "author 'Dune'"
    assert keyword_query("what is it") == "what is it"  # nothing left: the query as it was


def test_keyword_query_drops_a_framing_word_with_a_contraction_and_keeps_a_token_whole():
    """2026-12-15: the code-made query kept "What's" (simpleqa-1715) and turned "HTTP/2" into
    "HTTP 2" (cmp-http3)."""
    assert keyword_query("What's the caption of Figure 5 of the paper?") == "caption Figure 5 paper"
    assert keyword_query("What’s the capital?") == "capital"  # a typographic apostrophe too
    assert keyword_query("Who'd won, and where're they now?") == "won now"
    assert keyword_query("What are the main differences between HTTP/2 and HTTP/3?") == "main differences between HTTP/2 HTTP/3"
    assert keyword_query("Is the half-life 5,730 years (or 5,700)?") == "half-life 5,730 years 5,700"
    # a name's possessive and a negation carry meaning: kept
    assert keyword_query("Who was Raúl Alfonsín's first Minister of Defense?") == "Raúl Alfonsín's first Minister Defense"
    assert keyword_query("Why didn't the bill pass?") == "didn't bill pass"
    assert keyword_query("Washington, D.C.'s Gay Pride") == "Washington D.C.'s Gay Pride"


def test_merging_counts_one_page_under_two_addresses_once(settings):
    a = [SearchHit(url="https://en.wikipedia.org/wiki/Fran%C3%A7ois", title="A")]
    b = [SearchHit(url="http://en.m.wikipedia.org/wiki/François/", title="B"), SearchHit(url="https://x.org/", title="X")]
    merged = merge_results([a, b], settings, 10)
    assert [h.url for h in merged] == ["https://en.wikipedia.org/wiki/Fran%C3%A7ois", "https://x.org/"]


@pytest.mark.asyncio
@respx.mock
async def test_providers_page_texts_are_kept_for_walled_pages(settings):
    settings.search_providers = ["exa", "tavily"]
    settings.exa_api_key, settings.tavily_api_key = "k1", "k2"
    settings.provider_text_chars = 500
    exa = respx.post("https://api.exa.ai/search").mock(return_value=httpx.Response(200, json={"results": [
        {"title": "E", "url": "https://e.org/x", "text": "E text. " * 200}]}))
    tavily = respx.post("https://api.tavily.com/search").mock(return_value=httpx.Response(200, json={"results": [
        {"title": "T", "url": "https://t.org/x", "content": "snippet", "raw_content": "T raw. " * 200}]}))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        found = await web_search(ctx, "query")
    assert json.loads(exa.calls[0].request.content)["contents"]["text"]["maxCharacters"] == 500
    assert json.loads(tavily.calls[0].request.content)["include_raw_content"] is True
    store = ctx.extras["provider_text"]
    assert len(store[url_key("https://e.org/x")]["text"]) == 500 and len(store[url_key("https://t.org/x")]["text"]) == 500
    assert {h.url for h in found} == {"https://e.org/x", "https://t.org/x"}
    assert next(h for h in found if h.url == "https://t.org/x").snippet == "snippet"


# --- fixtures and the cleaning audit -------------------------------------------------------------------


def test_the_audit_finds_walls_duplicates_and_answers_lost_in_cleaning(tmp_path):
    from tests.unit.test_discovery_fixtures import load

    df = load()
    fixture = {
        "id": "q9", "question": "When did the bridge open?", "expected": ["1937"],
        "searches": {"q": [{"url": u, "title": u} for u in (
            "https://a.org/x", "https://www.a.org/x/", "https://wall.org/x", "https://walled.org/x")]},
        "pages": {
            "https://a.org/x": {"url": "https://a.org/x", "title": "Bridge", "text": "The bridge is red."},
            "https://www.a.org/x/": {"url": "https://www.a.org/x/", "title": "Bridge", "text": "Another text."},
            "https://wall.org/x": {"url": "https://wall.org/x", "title": "Just a moment...", "text": "Checking your browser"},
        },
        "verdicts": {"https://walled.org/x": {"state": "blocked", "reason": "HTTP 403", "via": ""},
                     "https://a.org/x": {"state": "read", "via": "search provider's copy"}},
    }
    (tmp_path / "q9.json").write_text(json.dumps(fixture), encoding="utf-8")
    with gzip.open(tmp_path / "q9.raw.json.gz", "wt", encoding="utf-8") as fh:
        json.dump({"https://a.org/x": "<html><body><p>The bridge is red.</p><table><tr><td>Opened 1937</td></tr>"
                                      "</table><script>var y = 1937;</script></body></html>",
                   "https://wall.org/x": "<html><script>1937</script></html>"}, fh)
    report = df.audit(tmp_path)
    assert report["verdicts"] == {"blocked": 1, "read": 1, "read (no verdict saved)": 2}
    assert report["other_routes"] == {"search provider's copy": 1}
    assert len(report["walls_kept_as_pages"]) == 1 and "wall.org" in report["walls_kept_as_pages"][0]
    assert report["questions_with_duplicate_pages"] == ["q9"] and report["duplicate_slots"] == 1
    assert report["raw_pages"] == 2
    assert report["answer_lost_in_cleaning"] == ["q9: https://a.org/x"]  # the script's 1937 does not count
    assert [f["id"] for f in df.load_fixtures(tmp_path)] == ["q9"]


def test_the_recall_replay_gives_a_refused_pages_slot_to_the_next(settings):
    import asyncio as aio

    from tests.unit.test_discovery_fixtures import FIXTURE, load

    settings.pages_per_subquestion = 1
    fixture = json.loads(json.dumps(FIXTURE))
    q = fixture["question"]
    fixture["searches"][q].insert(0, {"title": "Wall", "url": "https://walled.org/p", "snippet": ""})
    fixture["pages"]["https://walled.org/p"] = {"url": "https://walled.org/p", "title": "W", "text": "Nothing here."}
    fixture["verdicts"] = {"https://walled.org/p": {"state": "blocked", "status": 403}}
    counts = aio.run(load().measure([fixture], settings))
    assert counts["question"]["pages"] == 1 and counts["question"]["passages"] == 1


# --- where people see the cards ----------------------------------------------------------------------


def grid_event(states: list[str]) -> str:
    cards = [{"url": f"https://s{i}.org/x", "rank": i + 1, "site": f"s{i}.org", "title": "", "state": s,
              "note": "HTTP 403" if s == "blocked" else "", "via": "", "chars": 4200 if s in ("read", "used") else 0,
              "preview": ""} for i, s in enumerate(states)]
    return json.dumps({"grid": "S1", "title": "Which bridge?", "cards": cards})


def test_cards_show_a_tiny_page_in_characters_and_the_route_that_read_it():
    from retriever.cli import page_grid

    grid = json.loads(grid_event(["read", "read"]))
    grid["cards"][0]["chars"], grid["cards"][1]["via"] = 286, "search provider's copy"
    out = io.StringIO()
    Console(file=out, width=200, legacy_windows=False).print(page_grid(grid))
    shown = out.getvalue()
    assert "286 chars" in shown and "0k chars" not in shown
    assert "4k chars · search provider's copy" in shown


def test_piped_output_says_once_what_became_of_a_sub_questions_pages():
    from retriever.cli import Progress

    out = io.StringIO()
    progress = Progress(Console(file=out, force_terminal=False, width=200))
    progress.on_event("pages", grid_event(["downloading", "waiting"]))
    progress.on_event("pages", grid_event(["read", "blocked"]))
    progress.on_event("pages", grid_event(["used", "blocked"]))
    progress.stop()
    assert out.getvalue().splitlines() == ["  S1 pages: 1 page read, 1 blocked"]


def test_a_terminal_shows_the_cards_while_reading_and_keeps_them_after():
    from retriever.cli import Progress

    out = io.StringIO()
    # legacy_windows off: on Windows, rich's default draws a Live into a StringIO only when it stops
    progress = Progress(Console(file=out, force_terminal=True, legacy_windows=False, width=150))
    progress.on_event("pages", grid_event(["read", "blocked", "downloading", "waiting", "fallback", "waiting"]))
    assert progress.live is not None
    shown = out.getvalue()
    assert "s0.org" in shown and "s5.org" in shown and "HTTP 403" in shown and "4k chars" in shown
    progress.on_event("pages", grid_event(["used", "blocked", "read", "short", "failed", "not needed"]))
    final = progress.live.renderable  # what stays on screen once the grid is finished
    progress.stop()
    assert "S1 pages: 2 pages read (1 used), 1 blocked, 1 short, 1 failed, 1 not needed" in out.getvalue()
    drawn = io.StringIO()
    Console(file=drawn, width=150, legacy_windows=False).print(final)
    assert "s0.org" in drawn.getvalue() and "s5.org" in drawn.getvalue() and "HTTP 403" in drawn.getvalue()
    assert progress.live is None and progress.grids == {}


def test_the_web_page_has_the_page_cards(settings):
    import threading

    from retriever.web import ResearchServer
    from tests.unit.test_web import get

    srv = ResearchServer(0, settings_factory=lambda depth: settings)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        body = get(srv, "/")[1]
    finally:
        srv.shutdown()
        srv.server_close()
    assert 'id="pages"' in body and "grid-template-columns:repeat(5" in body.replace(" ", "")
    assert "'pages'" in body or '"pages"' in body
    assert "function drawPages" in body and "function gridSummary" in body


async def test_each_good_page_is_handed_on_as_it_arrives(settings):
    """evidence.PassageScores starts on a page as soon as read_pages takes it, walls and copies excluded."""
    settings.pages_per_subquestion = 3
    text = doc("https://orig.org/x").text
    fake = FakeFetcher({"https://wall.org/x": (0, None, PageVerdict(state="blocked")),
                        "https://orig.org/x": (0.03, doc("https://orig.org/x"), None),
                        "https://mirror.org/x": (0, Document(url="https://mirror.org/x", text=text), None),
                        "https://b.org/x": (0.06, doc("https://b.org/x"), None)})
    handed: list[str] = []
    reading = await read_pages(RunContext(settings=settings, question="q"), fake, hits(*fake.pages), grid="S1",
                               on_page=lambda d: handed.append(d.url))
    assert handed == ["https://mirror.org/x", "https://orig.org/x", "https://b.org/x"]  # the copy, then its original
    assert [d.url for d in reading.docs] == ["https://orig.org/x", "https://b.org/x"]
