"""Download pages and turn them into plain text.

* HTML is extracted with trafilatura (main content only, tables kept).
* PDFs are extracted page by page with pypdfium2, so quotes can link to `#page=N`.
* Plain text is used as is.

If a page yields too little text (script-rendered sites, cookie walls), it is retried:
1. in a headless browser, if the optional `browser` extra (Playwright) is installed;
2. through the Jina Reader service, unless `RETRIEVER_READER_FALLBACK=none`.
"""

from __future__ import annotations

import asyncio
import logging

import httpx

from .context import RunContext
from .models import Document
from .search import is_skipped

logger = logging.getLogger("retriever.fetch")


def _clean(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").strip()


def html_to_text(html: str, url: str) -> tuple[str, str]:
    import trafilatura

    text = trafilatura.extract(
        html, url=url, include_tables=True, include_comments=False, include_links=False, output_format="txt"
    ) or ""
    title = ""
    try:
        meta = trafilatura.extract_metadata(html, default_url=url)
        title = (meta.title or "") if meta else ""
    except Exception as exc:  # metadata is optional
        logger.debug("no metadata for %s: %s", url, exc)
    return _clean(text), title.strip()


def pdf_to_text(data: bytes, max_pages: int) -> tuple[str, list[int]]:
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


async def _download(ctx: RunContext, url: str) -> tuple[int, str, bytes, bool]:
    s = ctx.settings
    async with ctx.http.stream("GET", url, timeout=s.fetch_timeout, follow_redirects=True) as resp:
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
        return resp.status_code, content_type, b"".join(chunks), truncated


async def _local_fetch(ctx: RunContext, url: str, title_hint: str) -> Document | None:
    s = ctx.settings
    status, content_type, body, truncated = await _download(ctx, url)
    if status != 200 or not body:
        logger.info("fetch %s -> HTTP %s", url, status)
        return None
    if looks_like_pdf(url, content_type, body[:5]):
        if truncated:
            return None  # a cut-off PDF cannot be parsed
        text, offsets = await asyncio.to_thread(pdf_to_text, body, s.max_pdf_pages)
        return Document(url=url, title=title_hint, text=text, kind="pdf", page_offsets=offsets)
    if "html" in content_type or "xml" in content_type or not content_type:
        html = body.decode(resp_encoding(content_type), errors="replace")
        text, title = await asyncio.to_thread(html_to_text, html, url)
        return Document(url=url, title=title or title_hint, text=text, kind="html")
    if content_type.startswith("text/"):
        text = _clean(body.decode(resp_encoding(content_type), errors="replace"))
        return Document(url=url, title=title_hint, text=text, kind="text")
    return None  # images, archives, video...


def resp_encoding(content_type: str) -> str:
    if "charset=" in content_type:
        return content_type.split("charset=")[-1].split(";")[0].strip() or "utf-8"
    return "utf-8"


async def _reader_fetch(ctx: RunContext, url: str, title_hint: str) -> Document | None:
    s = ctx.settings
    headers = {"Accept": "text/plain", "X-Return-Format": "text"}
    if s.jina_api_key:
        headers["Authorization"] = f"Bearer {s.jina_api_key}"
    resp = await ctx.http.get(f"https://r.jina.ai/{url}", headers=headers, timeout=s.fetch_timeout + 15)
    if resp.status_code != 200:
        return None
    return Document(url=url, title=title_hint, text=_clean(resp.text), kind="html")


def browser_available() -> bool:
    try:
        import playwright.async_api  # noqa: F401
    except ImportError:
        return False
    return True


async def _browser(ctx: RunContext):
    """One headless Chromium per run, started on first use."""
    lock = ctx.extras.setdefault("browser_lock", asyncio.Lock())
    async with lock:
        if "browser" not in ctx.extras:
            from playwright.async_api import async_playwright

            playwright = await async_playwright().start()
            try:
                browser = await playwright.chromium.launch(headless=True)
            except Exception:
                await playwright.stop()
                ctx.extras["browser"] = None  # Chromium not installed: do not try again this run
                raise
            ctx.extras["playwright"] = playwright
            ctx.extras["browser"] = browser
    return ctx.extras["browser"]


async def close_browser(ctx: RunContext) -> None:
    browser = ctx.extras.pop("browser", None)
    playwright = ctx.extras.pop("playwright", None)
    if browser is not None:
        await browser.close()
    if playwright is not None:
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
    text, title = await asyncio.to_thread(html_to_text, html, url)
    return Document(url=url, title=title or title_hint, text=text, kind="html")


async def fetch_document(ctx: RunContext, url: str, title_hint: str = "") -> Document | None:
    s = ctx.settings
    if is_skipped(url, s):
        return None
    if url in ctx.fetch_cache:
        return ctx.fetch_cache[url]

    doc: Document | None = None
    async with ctx.fetch_slots, ctx.host_slot(url):
        try:
            doc = await _local_fetch(ctx, url, title_hint)
        except (httpx.HTTPError, ValueError, OSError) as exc:
            logger.info("local fetch failed for %s: %s", url, exc)
        except Exception as exc:  # parser crashes on hostile pages must not end the run
            logger.warning("extraction failed for %s: %s", url, exc)

        if doc is None or len(doc.text) < s.min_document_chars:
            try:
                doc = await _browser_fetch(ctx, url, title_hint) or doc
            except Exception as exc:  # a browser failure must not end the run
                logger.info("browser fallback failed for %s: %s", url, exc)

        if (doc is None or len(doc.text) < s.min_document_chars) and s.reader_fallback == "jina":
            try:
                doc = await _reader_fetch(ctx, url, title_hint) or doc
            except httpx.HTTPError as exc:
                logger.info("reader fallback failed for %s: %s", url, exc)

    if doc is not None and len(doc.text) < s.min_document_chars:
        doc = None
    if doc is None:
        ctx.stats.pages_failed += 1
    else:
        ctx.stats.pages_fetched += 1
    ctx.fetch_cache[url] = doc
    return doc
