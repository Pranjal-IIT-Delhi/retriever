import asyncio

import httpx
import pytest
import respx

from retriever.context import RunContext
from retriever.fetch import fetch_document, pdf_to_text


def make_pdf(pages: list[str]) -> bytes:
    """Build a minimal valid PDF with one line of Helvetica text per page."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>"]
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(len(pages)))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>")
    font_id = 3 + 2 * len(pages)
    for i, text in enumerate(pages):
        content_id = 4 + 2 * i
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {content_id} 0 R "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>"
        )
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = b"%PDF-1.4\n"
    offsets = []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


ARTICLE = "<html><head><title>Bridges</title></head><body><nav>Menu</nav><article><h1>Bridges</h1>" + "".join(
    f"<p>Paragraph {i}: suspension bridges carry loads through cables anchored at each end of the span.</p>" for i in range(8)
) + "</article><footer>Copyright</footer></body></html>"


def test_pdf_text_keeps_page_offsets():
    text, offsets = pdf_to_text(make_pdf(["first page words", "second page words"]), max_pages=10)
    assert "first page words" in text and "second page words" in text
    assert offsets[0] == 0
    assert text[offsets[1] :].startswith("second page")


@pytest.mark.asyncio
@respx.mock
async def test_html_and_pdf_and_failures(settings):
    settings.min_document_chars = 10
    respx.get("https://site.org/article").mock(
        return_value=httpx.Response(200, html=ARTICLE, headers={"content-type": "text/html; charset=utf-8"})
    )
    respx.get("https://site.org/report.pdf").mock(
        return_value=httpx.Response(200, content=make_pdf(["alpha beta gamma", "delta epsilon"]), headers={"content-type": "application/pdf"})
    )
    respx.get("https://site.org/missing").mock(return_value=httpx.Response(404))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        html_doc = await fetch_document(ctx, "https://site.org/article", "hint")
        pdf_doc = await fetch_document(ctx, "https://site.org/report.pdf", "Report")
        missing = await fetch_document(ctx, "https://site.org/missing")
        skipped = await fetch_document(ctx, "https://www.youtube.com/watch?v=1")
    assert html_doc.kind == "html" and "suspension bridges" in html_doc.text
    assert "Menu" not in html_doc.text and html_doc.title == "Bridges"
    assert pdf_doc.kind == "pdf" and len(pdf_doc.page_offsets) == 2 and pdf_doc.title == "Report"
    assert missing is None and skipped is None
    assert ctx.stats.pages_fetched == 2 and ctx.stats.pages_failed == 1


@pytest.mark.asyncio
@respx.mock
async def test_reader_fallback_used_when_local_fetch_fails(settings):
    settings.reader_fallback = "jina"
    settings.min_document_chars = 10
    respx.get("https://blocked.org/page").mock(return_value=httpx.Response(403))
    respx.get("https://r.jina.ai/https://blocked.org/page").mock(
        return_value=httpx.Response(200, text="Readable text recovered through the reader service.")
    )
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        doc = await fetch_document(ctx, "https://blocked.org/page")
    assert doc is not None and "Readable text" in doc.text


@pytest.mark.asyncio
@respx.mock
async def test_wikipedia_pages_are_asked_for_under_retrievers_own_name(settings):
    """Wikimedia answers a browser's User-Agent from a program with HTTP 429 (2026-12-14 capture):
    Wikipedia pages are fetched as retriever, with contact details; other sites keep the usual one."""
    settings.min_document_chars = 10
    settings.wikimedia_contact = "me@example.org"
    wiki = respx.get("https://en.wikipedia.org/wiki/Bridge").mock(
        return_value=httpx.Response(200, html=ARTICLE, headers={"content-type": "text/html; charset=utf-8"}))
    other = respx.get("https://site.org/article").mock(
        return_value=httpx.Response(200, html=ARTICLE, headers={"content-type": "text/html; charset=utf-8"}))
    async with httpx.AsyncClient(headers={"User-Agent": settings.user_agent}) as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        assert await fetch_document(ctx, "https://en.wikipedia.org/wiki/Bridge") is not None
        assert await fetch_document(ctx, "https://site.org/article") is not None
    agent = wiki.calls[0].request.headers["User-Agent"]
    from retriever import __version__

    # the policy's format: name/version with "bot", the operator's contact first, the project, library/version
    assert agent == (f"retriever-bot/{__version__} (me@example.org; https://github.com/Pranjal-IIT-Delhi/retriever) "
                     f"httpx/{httpx.__version__}")
    assert other.calls[0].request.headers["User-Agent"] == settings.user_agent


def test_without_a_contact_the_wikimedia_user_agent_still_names_the_program_and_its_page(settings):
    from retriever.context import wikimedia_user_agent

    settings.wikimedia_contact = "  "
    agent = wikimedia_user_agent(settings)
    assert agent.startswith("retriever-bot/") and "(https://github.com/Pranjal-IIT-Delhi/retriever) httpx/" in agent


def test_the_browser_is_never_used_for_wikimedia_pages(settings, monkeypatch):
    """Wikipedia needs no JavaScript, and Chromium would ask under a browser's name, which Wikimedia's
    User-Agent policy treats as malicious bot traffic."""
    from retriever import fetch

    settings.browser_fallback = "auto"
    monkeypatch.setattr(fetch, "browser_available", lambda: True)
    ctx = RunContext(settings=settings, question="q")
    assert fetch._applies(ctx, "browser", "https://site.org/page")
    for url in ("https://en.wikipedia.org/wiki/Bridge", "https://en.m.wikipedia.org/wiki/Bridge",
                "https://www.wikidata.org/wiki/Q42"):
        assert not fetch._applies(ctx, "browser", url)


@pytest.mark.asyncio
@respx.mock
async def test_each_page_step_is_timed(settings):
    """The 2026-12-14 capture took minutes a question, and nothing said which step: every page now
    records the wait for a download slot, the download, the text extraction and any fallback."""
    settings.reader_fallback = "jina"
    settings.min_document_chars = 10
    respx.get("https://site.org/article").mock(
        return_value=httpx.Response(200, html=ARTICLE, headers={"content-type": "text/html; charset=utf-8"}))
    respx.get("https://blocked.org/page").mock(return_value=httpx.Response(403))
    respx.get("https://r.jina.ai/https://blocked.org/page").mock(
        return_value=httpx.Response(200, text="Readable text recovered through the reader service."))
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        await fetch_document(ctx, "https://site.org/article")
        await fetch_document(ctx, "https://blocked.org/page")
    steps = [(t["step"], t["url"], t.get("outcome")) for t in ctx.stats.timings]
    assert steps == [
        ("fetch_wait", "https://site.org/article", None), ("download", "https://site.org/article", "ok"),
        ("extract", "https://site.org/article", None), ("page", "https://site.org/article", "ok"),
        ("fetch_wait", "https://blocked.org/page", None), ("download", "https://blocked.org/page", "failed"),
        ("reader", "https://blocked.org/page", None), ("page", "https://blocked.org/page", "ok"),
    ]
    extract = next(t for t in ctx.stats.timings if t["step"] == "extract")
    assert extract["kind"] == "html" and extract["chars"] > 0
    assert next(t for t in ctx.stats.timings if t["step"] == "download" and t["status"] == 403)["bytes"] >= 0


def test_figure_captions_are_kept_as_text():
    """trafilatura drops a whole <figure> unless asked to keep images; simpleqa-1715's answer is a
    caption in one (academia.edu, 2026-12-16). Only the caption's text comes through, no address."""
    from retriever.fetch import html_to_text

    body = " ".join(["The paper compares proximity maps built from corpora and from grammars."] * 8)
    html = (f"<html><head><title>Figure 5</title></head><body><article><p>{body}</p>"
            '<figure><img alt="Figure 5" src="https://figures.example.org/figure_005.jpg">'
            "<figcaption><p>Figure 5: A MDS solution Top: dimensions 1 and 2; bottom: dimensions 1 and 3.</p>"
            f"</figcaption></figure><p>{body}</p></article></body></html>")
    text, _ = html_to_text(html, "https://www.academia.edu/figures/15185332/figure-5")
    assert "Figure 5: A MDS solution Top: dimensions 1 and 2; bottom: dimensions 1 and 3." in text
    assert "figure_005.jpg" not in text and "https://" not in text


# What unfccc.int's Imperva bot wall served for gen-066's page (2026-12-17): 212 bytes, no text
IMPERVA = ('<html>\n<head>\n<META NAME="robots" CONTENT="noindex,nofollow">\n<script src="/_Incapsula_Resource?'
           'SWJIYLWA=5074a744e2e3d891814e9a2dace20bd4"></script>\n<body>\n</body></html>')


@pytest.mark.asyncio
@respx.mock
async def test_a_page_that_failed_in_an_earlier_round_is_tried_again_once_with_every_route(settings):
    """gen-066: the page with Japan's Annex B target ranked below the pages allowed the fallbacks and
    read empty (a bot wall), so round 1 never tried the Jina Reader, which gets through. A later
    round's search returning it reads it again with every route, once."""
    from retriever.executor import WebTools
    from retriever.fetch import forget_failures

    settings.min_document_chars = 10
    settings.reader_fallback = "jina"
    url = "https://unfccc.example/targets"
    page = respx.get(url).mock(return_value=httpx.Response(200, html=IMPERVA))
    reader = respx.get(f"https://r.jina.ai/{url}").mock(
        return_value=httpx.Response(200, text="Japan, Hungary, Poland: -6% from the base year."))
    tools = WebTools()
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        ctx.extras["fallback_ok"] = {"https://better-ranked.example/"}  # round 1: allowed for the top results only
        assert await tools.fetch(ctx, url) is None
        assert ctx.page_verdicts[url].state == "short" and reader.call_count == 0
        assert await tools.fetch(ctx, url) is None and page.call_count == 1  # the same round keeps the failure

        assert forget_failures(ctx) == [url]  # a later round begins
        doc = await tools.fetch(ctx, url)
        assert doc is not None and "-6%" in doc.text and ctx.page_verdicts[url].via
        assert page.call_count == 2 and reader.call_count == 1
        assert forget_failures(ctx) == []  # read now: nothing to forget


@pytest.mark.asyncio
@respx.mock
async def test_a_page_gets_one_second_try_and_none_when_the_setting_is_off(settings):
    from retriever.executor import WebTools
    from retriever.fetch import forget_failures

    settings.min_document_chars = 10
    settings.reader_fallback = "none"
    url = "https://unfccc.example/targets"
    page = respx.get(url).mock(return_value=httpx.Response(200, html=IMPERVA))
    tools = WebTools()
    async with httpx.AsyncClient() as http:
        ctx = RunContext(settings=settings, question="q", http=http)
        assert await tools.fetch(ctx, url) is None
        assert forget_failures(ctx) == [url]
        assert await tools.fetch(ctx, url) is None and page.call_count == 2
        assert forget_failures(ctx) == []  # failed twice: not tried a third time
        assert await tools.fetch(ctx, url) is None and page.call_count == 2

        settings.retry_failed_pages = False
        other = "https://unfccc.example/other"
        respx.get(other).mock(return_value=httpx.Response(200, html=IMPERVA))
        assert await tools.fetch(ctx, other) is None
        assert forget_failures(ctx) == []  # off: a failure stays a failure, as before


def test_brave_is_the_only_browser_started_where_it_is_installed(monkeypatch):
    from retriever import browser_search

    monkeypatch.setattr(browser_search, "brave", lambda: "/apps/brave")
    assert browser_search.browsers() == {"Brave": {"executable_path": "/apps/brave"}}
    monkeypatch.setattr(browser_search, "brave", lambda: None)
    assert list(browser_search.browsers()) == ["Chromium", "Chrome", "Edge"]


class StandInBrowser:
    def __init__(self):
        self.closed = 0

    async def close(self):
        self.closed += 1

    stop = close


@pytest.fixture
def stand_in(monkeypatch):
    """A browser that takes a moment to start; what happened to each one asked for."""
    from retriever import fetch

    started = []

    async def start(unneeded):
        one = {"playwright": StandInBrowser(), "browser": StandInBrowser(), "ended early": False}
        started.append(one)
        try:
            await asyncio.wait_for(unneeded.wait(), 0.05)
        except TimeoutError:
            return one["playwright"], one["browser"], "Brave"
        one["ended early"] = True
        raise fetch.NotNeeded

    monkeypatch.setattr(fetch, "_start_browser", start)
    return started


@pytest.mark.asyncio
async def test_a_browser_no_page_waits_for_any_longer_is_ended_while_it_starts(settings, stand_in):
    """What had started was left running, and Python printed an error when retriever closed; left to
    finish, it took seconds of the processor from picking the passages (2026-12-27)."""
    from retriever import fetch

    ctx = RunContext(settings=settings, question="q")
    page = asyncio.ensure_future(fetch._browser(ctx))
    await asyncio.sleep(0.01)
    page.cancel()
    with pytest.raises(asyncio.CancelledError):
        await page
    assert await fetch._browser(ctx) is stand_in[1]["browser"]  # a later page can still start one
    await fetch.close_browser(ctx)
    assert [one["ended early"] for one in stand_in] == [True, False]
    assert stand_in[1]["browser"].closed == stand_in[1]["playwright"].closed == 1


@pytest.mark.asyncio
async def test_a_browser_another_page_waits_for_goes_on_starting(settings, stand_in):
    from retriever import fetch

    ctx = RunContext(settings=settings, question="q")
    pages = [asyncio.ensure_future(fetch._browser(ctx)) for _ in range(2)]
    await asyncio.sleep(0.01)
    pages[0].cancel()
    assert await pages[1] is stand_in[0]["browser"] and len(stand_in) == 1
    await fetch.close_browser(ctx)
    assert stand_in[0]["browser"].closed == 1


@pytest.mark.asyncio
async def test_a_browser_that_does_not_start_is_tried_once_a_run(settings, monkeypatch):
    from retriever import fetch

    starts = []

    async def start(unneeded):
        starts.append(1)
        raise RuntimeError("no browser could be started")

    monkeypatch.setattr(fetch, "_start_browser", start)
    ctx = RunContext(settings=settings, question="q")
    with pytest.raises(RuntimeError):
        await fetch._browser(ctx)
    assert await fetch._browser(ctx) is None and len(starts) == 1
    await fetch.close_browser(ctx)
