"""Download pages and turn them into plain text.

* HTML is extracted with trafilatura (main content only, tables and figure captions kept).
* PDFs are extracted page by page with pypdfium2, so quotes can link to `#page=N`.
* Plain text is used as is.

A page that is a bot wall or a refusal (pages.wall_reason), fails, or yields too little text is read
from another route (`page_fallbacks`), for the best-ranked results only (and, in a later round, for
a page that failed in an earlier one: forget_failures), in this order by default:
1. the search provider's own copy of the page (Exa, Tavily), if it gave one;
2. an open-access copy, for a DOI (OpenAlex);
3. a headless browser, if the optional `browser` extra (Playwright) is installed;
4. the Jina Reader service, unless `RETRIEVER_READER_FALLBACK=none`;
5. an archived copy (Internet Archive), cited at its archive address.

Each page's state (downloading, reading, another route, then read, blocked, short or failed) goes to
the run's page board, which the live page cards show, and its verdict to `ctx.page_verdicts`.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote

import httpx

from . import extract
from .context import RunContext, domain_of, is_wikimedia, wikimedia_user_agent
from .dates import page_date, text_date
from .models import Document
from .pages import PageVerdict, needs_javascript, preview, url_key, wall_reason
from .search import is_skipped

logger = logging.getLogger("retriever.fetch")
# trafilatura logs at ERROR for every page or file it cannot parse ("parsed tree length: 1, wrong data
# type or not valid HTML", "empty HTML tree"), which the console printed over its own lines. An empty
# extraction is handled where it is used: a web page counts as failed, a file falls back to its plain text.
logging.getLogger("trafilatura").setLevel(logging.CRITICAL)


def _clean(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").strip()


_IMAGE = re.compile(r"!\[[^\]\n]*\]\([^)\s]*\)")  # trafilatura's markdown for an image


def html_to_text(html: str, url: str) -> tuple[str, str]:
    import trafilatura

    # include_images keeps <figure> captions: without it trafilatura drops the whole figure, and
    # simpleqa-1715's answer, a figure caption on academia.edu, with it (2026-12-16). It also writes
    # each image as ![alt](address), which is markup: removed, so images stay out as before.
    text = trafilatura.extract(
        html, url=url, include_tables=True, include_comments=False, include_links=False, output_format="txt",
        include_images=True,
    ) or ""
    text = _IMAGE.sub("", text)
    title = ""
    try:
        meta = trafilatura.extract_metadata(html, default_url=url)
        title = (meta.title or "") if meta else ""
    except Exception as exc:  # metadata is optional
        logger.debug("no metadata for %s: %s", url, exc)
    return _clean(text), title.strip()


def html_to_page(html: str, url: str) -> tuple[str, str, str]:
    """The page's text and title (html_to_text), and when it says it was published (dates.py), which
    its text rarely keeps."""
    text, title = html_to_text(html, url)
    try:
        dated = page_date(html, url)
    except Exception as exc:  # the date is an extra: a page is never lost for it
        logger.debug("no date for %s: %s", url, exc)
        dated = ""
    return text, title, dated


_JSON_LD = re.compile(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.IGNORECASE | re.DOTALL)
UNRELIABLE_TYPES = {"satiricalarticle"}
UNRELIABLE_GENRES = {"satire", "parody", "fiction", "fan fiction", "fanfiction", "alternate history", "short story"}


def page_genre(html: str) -> str:
    """What the page's own schema.org metadata (JSON-LD) says it is, when that is satire or fiction:
    a type such as SatiricalArticle, or a `genre` such as "satire". Empty when it says nothing so.
    Read from the page's tags, not judged from its text; most pages carry no such tag."""
    for block in _JSON_LD.findall(html):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack += item
                continue
            if not isinstance(item, dict):
                continue
            stack += [v for v in item.values() if isinstance(v, (dict, list))]
            types = item.get("@type", [])
            for t in types if isinstance(types, list) else [types]:
                if isinstance(t, str) and t.lower() in UNRELIABLE_TYPES:
                    return t
            genres = item.get("genre", [])
            for g in genres if isinstance(genres, list) else [genres]:
                if isinstance(g, str) and g.strip().lower() in UNRELIABLE_GENRES:
                    return g.strip()
    return ""


def pdf_to_text(data: bytes, max_pages: int, ocr: Callable[[Any], str] | None = None) -> tuple[str, list[int]]:
    """The text layer of each page, pages joined by a blank line, and where each page starts. With
    `ocr` (your files only, local.ocr_image), a page with no text layer, a scan, is rendered and read by it."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(data)
    try:
        parts: list[str] = []
        offsets: list[int] = []
        position = 0
        for index in range(min(len(pdf), max_pages)):
            page = pdf[index]
            textpage = page.get_textpage()
            try:
                page_text = _clean(textpage.get_text_range())
                if ocr is not None and not page_text.strip():
                    page_text = _clean(ocr(page.render(scale=2).to_numpy()))  # BGR, as OCR takes it
            finally:
                textpage.close()
                page.close()
            offsets.append(position)
            parts.append(page_text)
            position += len(page_text) + 2  # the "\n\n" joiner
        return "\n\n".join(parts), offsets
    finally:
        pdf.close()


def looks_like_pdf(url: str, content_type: str, head: bytes) -> bool:
    return "application/pdf" in content_type or head.startswith(b"%PDF") or url.lower().split("?")[0].endswith(".pdf")


# headers worth keeping with a page's verdict (fixtures, and to tell a wall from a failure)
KEPT_HEADERS = ("content-type", "server", "cf-mitigated", "cf-ray", "x-cache", "retry-after", "location",
                "x-amzn-waf-action", "x-datadome", "x-px-block")


@dataclass
class Download:
    status: int
    content_type: str
    body: bytes
    truncated: bool
    final_url: str
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class Fetched:
    """One route's attempt at a page: the document, or why there is none."""

    doc: Document | None
    reason: str = ""  # "" when doc is good; else "blocked: ...", "HTTP 404", "too short", ...
    status: int | None = None
    final_url: str = ""
    blocked: bool = False


async def _download(ctx: RunContext, url: str) -> Download:
    s = ctx.settings
    headers = {"User-Agent": wikimedia_user_agent(s)} if is_wikimedia(url) else None
    async with ctx.http.stream("GET", url, headers=headers, timeout=s.fetch_timeout, follow_redirects=True) as resp:
        content_type = resp.headers.get("content-type", "").lower()
        chunks: list[bytes] = []
        size = 0
        truncated = False
        async for chunk in resp.aiter_bytes():
            chunks.append(chunk)
            size += len(chunk)
            if size > s.max_page_bytes:
                truncated = True
                break
        kept = {k: resp.headers[k] for k in KEPT_HEADERS if k in resp.headers}
        return Download(resp.status_code, content_type, b"".join(chunks), truncated, str(resp.url), kept)


_CANONICAL = re.compile(r"<link\b[^>]*\brel=[\"']?canonical[\"']?[^>]*>", re.IGNORECASE)
_HREF = re.compile(r"\bhref=[\"']([^\"']+)[\"']", re.IGNORECASE)
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def canonical_of(html: str) -> str:
    """The page's own canonical address, from <link rel="canonical" href="...">, if absolute."""
    tag = _CANONICAL.search(html[:200_000])
    href = _HREF.search(tag.group(0)) if tag else None
    url = href.group(1).strip() if href else ""
    return url if url.startswith(("http://", "https://")) else ""


def html_title(html: str) -> str:
    m = _TITLE.search(html[:50_000])
    return " ".join(m.group(1).split()) if m else ""


async def _local_fetch(ctx: RunContext, url: str, title_hint: str, *, source: str = "") -> Fetched:
    """Download one address and turn it into text. `source`: the page this address stands in for
    (an archived or open-access copy); the document keeps the address actually read."""
    s = ctx.settings
    page = source or url
    with ctx.timed("download", url=url) as t:
        dl = await _download(ctx, url)
        t["outcome"], t["status"], t["bytes"] = ("ok" if dl.status == 200 and dl.body else "failed"), dl.status, len(dl.body)
    raw = ctx.extras.get("raw_pages")
    if raw is not None and not source:  # fixtures keep what the server sent (evals/discovery_fixtures.py)
        raw[url] = {"status": dl.status, "final_url": dl.final_url, "headers": dl.headers,
                    "html": dl.body[:2_000_000].decode(resp_encoding(dl.content_type), errors="replace")
                    if ("html" in dl.content_type or not dl.content_type) else ""}
    if dl.status != 200 or not dl.body:
        logger.info("fetch %s -> HTTP %s", url, dl.status)
        text = dl.body[:20_000].decode("utf-8", errors="replace") if dl.body else ""
        why = wall_reason(dl.status, dl.headers, text)
        if why:
            return Fetched(None, f"blocked: {why}", dl.status, dl.final_url, blocked=True)
        return Fetched(None, f"HTTP {dl.status}" if dl.status != 200 else "empty response", dl.status, dl.final_url)
    ctx.pages.update(page, state="reading")
    if looks_like_pdf(url, dl.content_type, dl.body[:5]):
        if dl.truncated:
            return Fetched(None, "PDF too large", dl.status, dl.final_url)  # a cut-off PDF cannot be parsed
        with ctx.timed("extract", url=url, kind="pdf") as t:
            text, offsets = await extract.run(s.extract_workers, pdf_to_text, dl.body, s.max_pdf_pages)
            t["chars"] = len(text)
        return Fetched(Document(url=url, title=title_hint, text=text, kind="pdf", page_offsets=offsets), "",
                       dl.status, dl.final_url)
    if "html" in dl.content_type or "xml" in dl.content_type or not dl.content_type:
        html = dl.body.decode(resp_encoding(dl.content_type), errors="replace")
        genre = page_genre(html)
        if genre:
            logger.info("skipping %s: the page marks itself as %s", url, genre)
            ctx.stats.pages_unreliable += 1
            return Fetched(None, f"marks itself as {genre}", dl.status, dl.final_url)
        with ctx.timed("extract", url=url, kind="html") as t:
            text, title, dated = await extract.run(s.extract_workers, html_to_page, html, url)
            t["chars"] = len(text)
        why = wall_reason(dl.status, dl.headers, text, html_title(html))
        if why:
            return Fetched(None, f"blocked: {why}", dl.status, dl.final_url, blocked=True)
        if needs_javascript(text, html_title(html)):
            return Fetched(None, NEEDS_JS, dl.status, dl.final_url)
        doc = Document(url=url, title=title or title_hint, text=text, kind="html", canonical=canonical_of(html),
                       dated=dated)
        return Fetched(doc, "", dl.status, dl.final_url)
    if dl.content_type.startswith("text/"):
        text = _clean(dl.body.decode(resp_encoding(dl.content_type), errors="replace"))
        return Fetched(Document(url=url, title=title_hint, text=text, kind="text"), "", dl.status, dl.final_url)
    return Fetched(None, f"not a readable type ({dl.content_type.split(';')[0] or 'unknown'})", dl.status, dl.final_url)


def resp_encoding(content_type: str) -> str:
    if "charset=" in content_type:
        return content_type.split("charset=")[-1].split(";")[0].strip() or "utf-8"
    return "utf-8"


async def _reader_fetch(ctx: RunContext, url: str, title_hint: str) -> Document | None:
    s = ctx.settings
    headers = {"Accept": "text/plain", "X-Return-Format": "text"}
    if s.jina_api_key and s.paid_search:  # paid search off: the free tier, never the key
        headers["Authorization"] = f"Bearer {s.jina_api_key}"
    resp = await ctx.http.get(f"https://r.jina.ai/{url}", headers=headers, timeout=s.fetch_timeout + 15)
    if resp.status_code != 200:
        return None
    text = _clean(resp.text)
    return Document(url=url, title=title_hint, text=text, kind="html", dated=text_date(text, title_hint, url))


def _provider_copy(ctx: RunContext, url: str, title_hint: str) -> Document | None:
    """The page's text as a search provider read it (Exa, Tavily), if one gave it (search.py)."""
    copy = ctx.extras.get("provider_text", {}).get(url_key(url))
    if not copy:
        return None
    text, title = _clean(copy["text"]), copy.get("title") or title_hint
    return Document(url=url, title=title, text=text, kind="html", dated=text_date(text, title, url))


_DOI = re.compile(r"\b(10\.\d{4,9}/[^\s?#\"<>]+)")


def doi_of(url: str) -> str:
    """The DOI in an address: doi.org/10.1000/xyz, or a publisher's /doi/10.1000/xyz."""
    from urllib.parse import unquote, urlsplit

    parts = urlsplit(url)
    path = unquote(parts.path)
    if parts.netloc.lower().endswith("doi.org") or "/doi/" in path.lower():
        m = _DOI.search(path)
        return m.group(1).rstrip(".") if m else ""
    return ""


async def _doi_fetch(ctx: RunContext, url: str, title_hint: str) -> Fetched | None:
    """An open-access copy of a paper with a DOI, found through OpenAlex (no key)."""
    doi = doi_of(url)
    if not doi:
        return None
    resp = await ctx.http.get(f"https://api.openalex.org/works/doi:{quote(doi, safe='/')}", timeout=ctx.settings.fetch_timeout)
    if resp.status_code != 200:
        return None
    data = resp.json()
    best = data.get("best_oa_location") or {}
    oa_url = best.get("pdf_url") or (data.get("open_access") or {}).get("oa_url") or best.get("landing_page_url") or ""
    if not oa_url or url_key(oa_url) == url_key(url):
        return None
    return await _local_fetch(ctx, oa_url, title_hint or data.get("title") or "", source=url)


async def _archive_fetch(ctx: RunContext, url: str, title_hint: str) -> Fetched | None:
    """The Internet Archive's copy closest to now. The document is cited at the archive's address,
    since that is the text that was read."""
    resp = await ctx.http.get("https://archive.org/wayback/available", params={"url": url},
                              timeout=ctx.settings.fetch_timeout)
    if resp.status_code != 200:
        return None
    snap = (resp.json().get("archived_snapshots") or {}).get("closest") or {}
    stamp = str(snap.get("timestamp") or "")
    if not snap.get("available") or not stamp.isdigit():
        return None
    got = await _local_fetch(ctx, f"https://web.archive.org/web/{stamp}id_/{url}", title_hint, source=url)
    if got.doc is not None:
        got.doc.url = f"https://web.archive.org/web/{stamp}/{url}"
    return got


def browser_available() -> bool:
    try:
        import playwright.async_api  # noqa: F401
    except ImportError:
        return False
    return True


class NotNeeded(RuntimeError):
    """The browser was stopped while it started: no page waited for it any longer."""


async def _start_browser(unneeded: asyncio.Event) -> tuple[Any, Any, str]:
    """A headless browser: playwright, the browser and its name. Raises RuntimeError when none starts, and
    NotNeeded, with everything closed again, as soon as `unneeded` is set."""
    from playwright.async_api import Error, async_playwright

    from .browser_search import NO_BROWSER, browsers

    playwright, why = await async_playwright().start(), None
    stopped = asyncio.ensure_future(unneeded.wait())
    try:
        for name, options in browsers().items():
            launch = asyncio.ensure_future(playwright.chromium.launch(headless=True, **options))
            await asyncio.wait({launch, stopped}, return_when=asyncio.FIRST_COMPLETED)
            if unneeded.is_set():
                await playwright.stop()  # ends the browser too
                await asyncio.gather(launch, return_exceptions=True)
                raise NotNeeded
            try:
                return playwright, launch.result(), name
            except Error as exc:
                why = exc
    finally:
        stopped.cancel()
    await playwright.stop()
    raise RuntimeError(f"{NO_BROWSER}: {why}")


async def browser_works() -> str:
    """The browser that opens script-heavy pages, tried for real; "" when none starts."""
    try:
        playwright, browser, name = await _start_browser(asyncio.Event())
    except Exception as exc:
        logger.info("%s", exc)
        return ""
    version = browser.version
    await browser.close()
    await playwright.stop()
    return f"{name} {version}"


async def _browser(ctx: RunContext):
    """One headless browser per run, started on first use. It is started in a task of its own: a page no
    longer needed is cancelled, and a start cut off half way left its programs running and printed an error
    when retriever closed. The start is ended when its last page is: it takes 1 to 6 seconds of a laptop's
    processor, just when the passages are picked (2026-12-27)."""
    if "browser" not in ctx.extras:
        unneeded = asyncio.Event()
        ctx.extras["browser"] = asyncio.ensure_future(_start_browser(unneeded))
        ctx.extras["browser_unneeded"], ctx.extras["browser_waiting"] = unneeded, 0
    start = ctx.extras["browser"]
    if start is None:
        return None
    ctx.extras["browser_waiting"] += 1
    try:
        return (await asyncio.shield(start))[1]
    except asyncio.CancelledError:
        if ctx.extras["browser_waiting"] == 1 and not start.done() and ctx.extras.get("browser") is start:
            ctx.extras["browser_unneeded"].set()
            ctx.extras.setdefault("browsers_ending", []).append(ctx.extras.pop("browser"))
        raise
    except Exception:
        ctx.extras["browser"] = None  # none could be started: do not try again this run
        raise
    finally:
        ctx.extras["browser_waiting"] -= 1


async def close_browser(ctx: RunContext) -> None:
    await asyncio.gather(*ctx.extras.pop("browsers_ending", []), return_exceptions=True)
    start = ctx.extras.pop("browser", None)
    if start is None:
        return
    ctx.extras["browser_unneeded"].set()
    try:
        playwright, browser, _ = await start
    except Exception as exc:
        logger.debug("the browser had not started: %s", exc)
        return
    await browser.close()
    await playwright.stop()


async def _browser_fetch(ctx: RunContext, url: str, title_hint: str) -> Document | None:
    s = ctx.settings
    if s.browser_fallback == "off" or not browser_available() or ctx.extras.get("browser", False) is None:
        return None
    browser = await _browser(ctx)
    if browser is None:
        return None
    page = await browser.new_page(user_agent=s.user_agent)
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=s.fetch_timeout * 1000)
        try:
            await page.wait_for_load_state("networkidle", timeout=4000)
        except Exception as exc:  # busy pages never go idle; use what has rendered
            logger.debug("no network idle for %s: %s", url, exc)
        html = await page.content()
    finally:
        await page.close()
    text, title, dated = await extract.run(s.extract_workers, html_to_page, html, url)
    return Document(url=url, title=title or title_hint, text=text, kind="html", dated=dated)


NEEDS_JS = "needs JavaScript"
SITE_BLOCKED = "this site blocked earlier pages"

FALLBACK_LABELS = {"provider": "search provider's copy", "doi": "open-access copy", "browser": "headless browser",
                   "reader": "Jina Reader", "archive": "Internet Archive copy"}


def _applies(ctx: RunContext, name: str, url: str) -> bool:
    """Whether a route can be tried for this page at all (so only real attempts are shown and timed)."""
    s = ctx.settings
    if name == "provider":
        return s.provider_text != "off" and url_key(url) in ctx.extras.get("provider_text", {})
    if name == "doi":
        return bool(doi_of(url))
    if name == "browser":
        # never for Wikimedia: its pages need no JavaScript, and Chromium would ask under a browser's
        # name, which its User-Agent policy treats as malicious bot traffic
        return (s.browser_fallback == "auto" and browser_available() and ctx.extras.get("browser", False) is not None
                and not is_wikimedia(url))
    if name == "reader":
        return s.reader_fallback == "jina"
    return name == "archive" and url.startswith(("http://", "https://")) and "web.archive.org" not in url


def _good(ctx: RunContext, doc: Document | None) -> bool:
    return doc is not None and len(doc.text) >= ctx.settings.min_document_chars


async def _fallback(ctx: RunContext, name: str, url: str, title_hint: str) -> Fetched | None:
    """One other route to a page; None when the route does not apply or found nothing."""
    s = ctx.settings
    if name == "provider":
        doc = _provider_copy(ctx, url, title_hint)
        return Fetched(doc) if doc else None
    if name == "doi":
        return await _doi_fetch(ctx, url, title_hint)
    if name == "browser":
        if s.browser_fallback != "auto" or not browser_available() or is_wikimedia(url):
            return None
        doc = await _browser_fetch(ctx, url, title_hint)
    elif name == "reader":
        if s.reader_fallback != "jina":
            return None
        doc = await _reader_fetch(ctx, url, title_hint)
    elif name == "archive":
        return await _archive_fetch(ctx, url, title_hint)
    else:
        return None
    if doc is None:
        return None
    why = wall_reason(200, None, doc.text, doc.title)  # a browser or reader can be shown the wall too
    if why:
        return Fetched(None, f"blocked: {why}", blocked=True)
    return Fetched(None, NEEDS_JS) if needs_javascript(doc.text, doc.title) else Fetched(doc)


def forget_failures(ctx: RunContext) -> list[str]:
    """Before a later round: forget the pages that failed so far (failed, walled or too short), so
    that the round's search, if it returns one again, has it read again, with every route in
    `page_fallbacks` allowed whatever its rank. Each page gets this second try once. A page skipped
    because its site walled others stays forgotten as it was (blocked_site_limit still applies).

    gen-066: the page holding Japan's Annex B target ranked 6th, below the pages allowed the
    fallbacks, and its site served a bot wall that only the Jina Reader gets through."""
    if not ctx.settings.retry_failed_pages:
        return []
    tried: set[str] = ctx.extras.setdefault("second_try", set())
    inflight: dict = ctx.extras.get("inflight_fetches", {})
    forgotten = []
    for url, doc in list(ctx.fetch_cache.items()):
        verdict = ctx.page_verdicts.get(url)
        if doc is not None or url in tried or (verdict is not None and verdict.state == "skipped"):
            continue
        del ctx.fetch_cache[url]
        task = inflight.get(url)
        if task is not None and task.done():
            del inflight[url]
        ctx.page_verdicts.pop(url, None)
        tried.add(url)
        forgotten.append(url)
    return forgotten


async def fetch_document(ctx: RunContext, url: str, title_hint: str = "") -> Document | None:
    s = ctx.settings
    if is_skipped(url, s):
        return None
    if url in ctx.fetch_cache:
        return ctx.fetch_cache[url]

    queued = time.monotonic()
    async with ctx.fetch_slots, ctx.host_slot(url):
        ctx.record("fetch_wait", time.monotonic() - queued, started=queued, url=url)
        page_started = time.monotonic()
        blocked_sites: Counter = ctx.extras.setdefault("blocked_sites", Counter())
        site = domain_of(url)
        try:
            if blocked_sites[site] >= s.blocked_site_limit:
                # pages of one site start together; once it has blocked enough of them, the rest
                # wait for their slot only to be refused: go straight to the other routes
                got = Fetched(None, SITE_BLOCKED)
            else:
                ctx.pages.update(url, state="downloading")
                got = await _local_fetch(ctx, url, title_hint)
        except (httpx.HTTPError, ValueError, OSError) as exc:
            logger.info("local fetch failed for %s: %s", url, exc)
            got = Fetched(None, type(exc).__name__)
        except Exception as exc:  # parser crashes on hostile pages must not end the run
            logger.warning("extraction failed for %s: %s", url, exc)
            got = Fetched(None, f"extraction failed ({type(exc).__name__})")
        first = got
        if got.doc is not None and not _good(ctx, got.doc):
            got = Fetched(None, f"too short ({len(got.doc.text)} characters)", got.status, got.final_url)
            first = got
        via = "direct"
        allowed = ctx.extras.get("fallback_ok")
        second_try = url in ctx.extras.get("second_try", ())  # failed in an earlier round: every route
        if not _good(ctx, got.doc) and (allowed is None or url in allowed or second_try):
            for name in s.page_fallbacks:
                if not _applies(ctx, name, url):
                    continue
                ctx.pages.update(url, state="fallback", note=f"trying the {FALLBACK_LABELS[name]}")
                try:
                    with ctx.timed(name if name in ("browser", "reader") else f"fallback_{name}", url=url) as t:
                        alt = await _fallback(ctx, name, url, title_hint)
                        t["chars"] = len(alt.doc.text) if alt and alt.doc else 0
                except Exception as exc:  # another route failing must not end the run
                    logger.info("%s fallback failed for %s: %s", name, url, exc)
                    continue
                if alt is not None and _good(ctx, alt.doc):
                    got, via = alt, name
                    ctx.stats.pages_via_fallback += 1
                    break

    doc = got.doc if _good(ctx, got.doc) else None
    if doc is not None:
        state, reason = "read", ""
    elif first.reason == SITE_BLOCKED:
        state, reason = "skipped", SITE_BLOCKED
    elif first.blocked:
        state, reason = "blocked", first.reason.removeprefix("blocked: ")
        blocked_sites[site] += 1
    elif first.doc is not None or first.reason.startswith("too short"):
        state, reason = "short", first.reason
    else:
        state, reason = "failed", first.reason
    ctx.page_verdicts[url] = PageVerdict(state=state, reason=reason, via="" if via == "direct" else FALLBACK_LABELS[via],
                                         status=first.status, final_url=first.final_url, chars=len(doc.text) if doc else 0)
    ctx.record("page", time.monotonic() - page_started, started=page_started, url=url,
               outcome="ok" if doc else state, chars=len(doc.text) if doc else 0, via=via)
    if doc is None:
        ctx.stats.pages_failed += 1
        if state == "blocked":
            ctx.stats.pages_blocked += 1
    else:
        ctx.stats.pages_fetched += 1
    ctx.pages.update(url, state=state if doc is None else "reading", note=reason,
                     chars=len(doc.text) if doc else 0, preview=preview(doc.text) if doc else "")
    ctx.fetch_cache[url] = doc
    return doc
