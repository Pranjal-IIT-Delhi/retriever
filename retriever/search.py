"""Web search across several providers at once.

All configured providers run concurrently. Their result lists are merged by taking the
first result of each provider, then the second of each, and so on, so no single engine
dominates. Duplicate URLs are dropped.

With no configuration, search uses Wikipedia's own search and `ddgs`, a free metasearch library
whose engines (Yandex by default; `ddgs_backends`) are each asked on their own. It scrapes public
result pages, so an engine can be rate-limited or blocked; the others go on, and an engine that
failed twice in a row is left out for the rest of the run.
For heavier use, add a Brave Search API key or point to a SearXNG instance.

`web_scraping` decides whether scraping providers (ddgs, SearXNG) take part: off leaves only the
search APIs with a key and Wikipedia's API; on asks the free ones first and keeps the search APIs
with a key as the fallback; auto (the default) is the rule in `primary_providers`.
`paid_search` false leaves out the search APIs that take a paid key (brave, exa, tavily, jina)
everywhere, the fallback included.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import random
import re
import threading
import time
from urllib.parse import quote, urlsplit

import httpx

from . import browser_search, checks
from .config import Settings
from .context import RunContext, domain_of
from .cross_encoder import load_cross_encoder
from .models import SearchHit
from .semantic import RRF_K, fuse

logger = logging.getLogger("retriever.search")


def normalize_url(url: str) -> str:
    """One key for one page under several addresses (pages.url_key: percent-encoding, http and
    https, www. and m., trailing slash, tracking parameters)."""
    from .pages import url_key

    return url_key(url)


def _on_site(domain: str, site: str) -> bool:
    return domain == site or domain.endswith("." + site)


def is_unreliable(url: str, settings: Settings) -> bool:
    """A fiction, fan, alternate-history or satire page (`unreliable_sources`): a site with its
    subdomains, or a site and the path under it ("reddit.com/r/writingprompts")."""
    if not url.startswith(("http://", "https://")):
        return False
    domain = domain_of(url)
    path = urlsplit(url).path.lower().rstrip("/") + "/"
    for entry in settings.unreliable_sources:
        site, _, prefix = entry.lower().strip().strip("/").partition("/")
        if site and _on_site(domain, site) and (not prefix or path.startswith(f"/{prefix}/")):
            return True
    return False


def is_skipped(url: str, settings: Settings) -> bool:
    domain = domain_of(url)
    return any(_on_site(domain, d) for d in settings.skip_domains) or is_unreliable(url, settings)


def record_correction(ctx: RunContext, query: str, corrected: str) -> None:
    """The search engine rewrote a query ("Showing results for ..."): kept for the subject check."""
    corrected = " ".join(corrected.split())
    if corrected and query_key(corrected) != query_key(query):
        ctx.extras.setdefault("search_corrections", {})[query] = corrected


def merge_results(result_lists: list[list[SearchHit]], settings: Settings, limit: int) -> list[SearchHit]:
    """One list from several (one per query, or per provider), by reciprocal rank fusion: a page
    found high by any list comes early, and a page found by several lists comes before a page
    found by one (Cormack, Clarke and Buettcher, SIGIR 2009). With no page in common this is the
    same order as taking the lists' first results in turn. The same page under two addresses
    (`normalize_url`) counts once, as the address seen first in that order."""
    scores: dict[str, float] = {}
    first: dict[str, SearchHit] = {}
    depth = max((len(r) for r in result_lists), default=0)
    for rank in range(depth):
        for results in result_lists:
            if rank >= len(results):
                continue
            hit = results[rank]
            if not hit.url.startswith(("http://", "https://", "file:")) or is_skipped(hit.url, settings):
                continue
            key = normalize_url(hit.url)
            first.setdefault(key, hit)
            scores[key] = scores.get(key, 0.0) + 1 / (RRF_K + rank)
    order = sorted(first, key=lambda key: -scores[key])  # stable: ties keep the order seen
    return [first[key] for key in order[:limit]]


def hit_text(hit: SearchHit) -> str:
    """What the page reranker reads of a search result: its title, address and snippet."""
    return "\n".join(part for part in (hit.title, hit.url.split("://", 1)[-1], hit.snippet) if part)


async def pick_pages(
    query: str, result_lists: list[list[SearchHit]], settings: Settings, limit: int | None = None
) -> list[SearchHit]:
    """The pages to try, best first: the merged results cut to `limit` (pages_per_subquestion when
    not given; a run passes page_candidates, and pages.read_pages reads them until enough are good).
    With page_rerank on, the first page_rerank_candidates merged results are ordered by the ONNX
    cross-encoder first, so a page whose title and snippet answer the question is tried even when
    the engines ranked it 8th. If the model cannot load, the search order stands."""
    s = settings
    limit = limit or s.pages_per_subquestion
    if s.page_rerank == "off":
        return merge_results(result_lists, s, limit)
    hits = merge_results(result_lists, s, max(limit, s.page_rerank_candidates))
    if len(hits) <= 1:  # fewer results than `limit` still need ordering: pages are read best first
        return hits
    model = await asyncio.to_thread(load_cross_encoder, s.rerank_onnx_model, s.rerank_onnx_file, s.rerank_onnx_tokenizer)
    if model is None:
        return hits[:limit]
    scores = await asyncio.to_thread(model.score, [(query, hit_text(h)) for h in hits])
    by_model = sorted(range(len(hits)), key=lambda i: -scores[i])
    order = fuse(list(range(len(hits))), by_model) if s.page_rerank == "fuse" else by_model
    return [hits[i] for i in order[:limit]]


async def choose_pages(ctx: RunContext, query: str, result_lists: list[list[SearchHit]]) -> list[SearchHit]:
    """`pick_pages` for a run (page_candidates of them), timed as its own step when the page reranker is on."""
    limit = max(ctx.settings.page_candidates, ctx.settings.pages_per_subquestion)
    if ctx.settings.page_rerank == "off":
        return await pick_pages(query, result_lists, ctx.settings, limit)
    with ctx.timed("page_rerank") as t:
        hits = await pick_pages(query, result_lists, ctx.settings, limit)
        t["pages"] = len(hits)
    return hits


async def _brave(ctx: RunContext, query: str, limit: int) -> list[SearchHit]:
    s = ctx.settings
    resp = await ctx.http.get(
        "https://api.search.brave.com/res/v1/web/search",
        params={"q": query, "count": min(limit, 20)},
        headers={"X-Subscription-Token": s.brave_api_key, "Accept": "application/json"},
        timeout=s.search_timeout,
    )
    resp.raise_for_status()
    data = resp.json()
    altered = (data.get("query") or {}).get("altered") or ""
    if altered:
        record_correction(ctx, query, altered)
    return [
        SearchHit(title=r.get("title") or "", url=r.get("url") or "", snippet=r.get("description") or "", provider="brave")
        for r in (data.get("web") or {}).get("results", [])
    ]


async def _exa(ctx: RunContext, query: str, limit: int) -> list[SearchHit]:
    s = ctx.settings
    resp = await ctx.http.post(
        "https://api.exa.ai/search",
        headers={"x-api-key": s.exa_api_key},
        json={"query": query, "numResults": limit, "type": "auto",
              "contents": {"text": {"maxCharacters": s.provider_text_chars if s.provider_text != "off" else SNIPPET_CHARS}}},
        timeout=s.search_timeout,
    )
    resp.raise_for_status()
    return [
        SearchHit(title=r.get("title") or "", url=r.get("url") or "", snippet=(r.get("text") or "")[:SNIPPET_CHARS],
                  content=(r.get("text") or "")[: s.provider_text_chars] if s.provider_text != "off" else "",
                  provider="exa")
        for r in resp.json().get("results", [])
    ]


async def _tavily(ctx: RunContext, query: str, limit: int) -> list[SearchHit]:
    s = ctx.settings
    resp = await ctx.http.post(
        "https://api.tavily.com/search",
        headers={"Authorization": f"Bearer {s.tavily_api_key}"},
        json={"query": query, "max_results": limit, "search_depth": "basic",
              **({"include_raw_content": True} if s.provider_text != "off" else {})},
        timeout=s.search_timeout,
    )
    resp.raise_for_status()
    return [
        SearchHit(title=r.get("title") or "", url=r.get("url") or "", snippet=r.get("content") or "",
                  content=(r.get("raw_content") or "")[: s.provider_text_chars], provider="tavily")
        for r in resp.json().get("results", [])
    ]


async def _jina(ctx: RunContext, query: str, limit: int) -> list[SearchHit]:
    s = ctx.settings
    resp = await ctx.http.get(
        "https://s.jina.ai/",
        params={"q": query},
        headers={"Authorization": f"Bearer {s.jina_api_key}", "Accept": "application/json", "X-Respond-With": "no-content"},
        timeout=s.search_timeout,
    )
    resp.raise_for_status()
    items = resp.json().get("data", [])[:limit]
    return [
        SearchHit(
            title=r.get("title") or "",
            url=r.get("url") or "",
            snippet=r.get("description") or r.get("content") or "",
            provider="jina",
        )
        for r in items
    ]


SEARXNG_RETRIES = 2  # an engine that timed out or showed a CAPTCHA often answers a moment later


async def _searxng(ctx: RunContext, query: str, limit: int) -> list[SearchHit]:
    """SearXNG: the server at searxng_url, else the local one (searxng.py, started on first use). No
    results while it reports unresponsive engines (a timeout, a CAPTCHA) is a failed search, not an
    empty one, so it is asked again after a short wait. Each engine's answer is recorded on its own
    (searxng/<engine>) for the run's report."""
    s = ctx.settings
    asked = searxng_engines_for(ctx, query)
    windowed = [e for e in asked if s.engine_check == "solve" and e in browser_search.leads]
    if windowed:  # their checks were solved in the browser window: searched there from then on
        asked = [e for e in asked if e not in windowed]
        lists = await asyncio.gather(_searxng_server(ctx, query, limit, asked) if asked else _no_hits(),
                                     *(_in_window(ctx, e, query, limit) for e in windowed), return_exceptions=True)
        if isinstance(lists[0], Exception) and not any(lists[1:]):
            raise lists[0]
        return interleave([found for found in lists if isinstance(found, list)])[:limit]
    return await _searxng_server(ctx, query, limit, asked)


async def _no_hits() -> list[SearchHit]:
    return []


def interleave(lists: list[list[SearchHit]]) -> list[SearchHit]:
    """Each list's first hit, then each one's second, and so on; a page once."""
    hits: dict[str, SearchHit] = {}
    for at in range(max(map(len, lists), default=0)):
        for found in lists:
            if at < len(found):
                hits.setdefault(normalize_url(found[at].url), found[at])
    return list(hits.values())


async def _in_window(ctx: RunContext, engine: str, query: str, limit: int) -> list[SearchHit]:
    """Search this engine in the browser window (browser_search.py), where the person solves its check if
    it asks for one; no hits, and the engine rests, when that does not work out."""
    s = ctx.settings

    def tell() -> None:
        ctx.emit("warning", f"{engine} asks for a human check: solve it in the browser window ({s.check_wait:.0f} s; "
                            f"{checks.checks_left(s)} more allowed in this run)")

    with ctx.timed("search_engine", provider="searxng", engine=f"browser/{engine}", query=query) as t:
        try:
            hits = await browser_search.search(engine, query, limit, may_show=lambda: checks.take_check(s), tell=tell,
                                               wait=s.check_wait)
        except Exception as exc:
            browser_search.leads.discard(engine)
            why = str(exc) if isinstance(exc, browser_search.CheckNotSolved) else f"{type(exc).__name__}: {exc}"
            t["outcome"], t["error"] = "check not solved", why[:200]
            # nobody there to solve it: an hour. Past the limits: shorter, as a next run may show one again
            limited = isinstance(exc, browser_search.ChecksUsedUp)
            checks.rest(engine, checks.REST_AFTER_REFUSAL if limited else checks.REST_AFTER_CAPTCHA)
            ctx.emit("warning", f"{engine} rests for {'3 minutes' if limited else 'an hour'}: {why.splitlines()[0]}")
            return []
        t["outcome"], t["results"] = ("results" if hits else "empty"), len(hits)
        checks.wake(engine)
        return hits


async def _refused(ctx: RunContext, query: str, limit: int, data: dict, asked: list[str]) -> list[list[SearchHit]]:
    """The engines that refused this search: solved in the window (engine_check=solve), else they rest."""
    found = []
    errors = {str(e[0]): str(e[1]) for e in data.get("unresponsive_engines") or [] if len(e) >= 2}
    for name, error in errors.items():
        if name not in asked:
            continue
        seconds = checks.refusal(error)
        solve = ctx.settings.engine_check == "solve" and name in browser_search.ENGINES
        if solve and not browser_search.available():
            solve = False
            if not ctx.extras.get("browser_extra_said"):
                ctx.extras["browser_extra_said"] = True
                ctx.emit("warning", browser_search.NEEDS_EXTRA)
        if solve and (seconds or error.lower().startswith("suspended")):
            found.append(await _in_window(ctx, name, query, limit))
        elif seconds:
            checks.rest(name, seconds)
    return found


async def _searxng_server(ctx: RunContext, query: str, limit: int, asked: list[str]) -> list[SearchHit]:
    """The search through SearXNG itself, of the engines in `asked` (none named for a server of the user's)."""
    s = ctx.settings
    if s.searxng_url:
        base, http, own = s.searxng_url.rstrip("/"), ctx.http, None
    else:
        from .searxng import NOT_INSTALLED, home, installed, local

        if not installed(home(s)):  # never installed by a search: the menu asks first
            if not ctx.extras.get("searxng_install_said"):
                ctx.extras["searxng_install_said"] = True
                ctx.emit("warning", NOT_INSTALLED + ".")
            raise RuntimeError(NOT_INSTALLED)
        base = await asyncio.to_thread(local.url, s)
        http = own = httpx.AsyncClient(trust_env=False)  # this computer: never through a proxy
    try:
        data = await _searxng_ask(ctx, http, base, query, asked)
    finally:
        if own is not None:
            await own.aclose()
    record_searxng_engines(ctx, query, data, asked)
    for corrected in data.get("corrections") or []:
        record_correction(ctx, query, str(corrected))
        break
    solved = await _refused(ctx, query, limit, data, asked) if own is not None else []
    hits = [
        SearchHit(title=r.get("title") or "", url=r.get("url") or "", snippet=r.get("content") or "", provider="searxng")
        # a link with no site in it ("http:///go/v1/...", Brave's redirects) cannot be read
        for r in [r for r in data.get("results", []) if urlsplit(r.get("url") or "").netloc][:limit]
    ]
    return interleave([hits, *solved])[:limit] if any(solved) else hits


def searxng_engines_for(ctx: RunContext, query: str) -> list[str]:
    """The local SearXNG's engines this query is sent to: a question's keyword search goes only to the
    engines that take two searches a question (searxng.ENGINE_REQUESTS), and none to an engine that is
    resting after a refusal (checks.py). None for a server of the user's: its own settings pick them."""
    from .searxng import engine_requests, engines_of

    if ctx.settings.searxng_url:
        return []
    second = query_key(query) in ctx.extras.get("keyword_searches", ())
    awake = []
    for name in engines_of(ctx.settings):
        if (until := checks.resting_until(name)) is None:
            awake.append(name)
        elif name not in (said := ctx.extras.setdefault("resting_said", set())):
            said.add(name)
            ctx.emit("stage", f"{name} is resting until {time.strftime('%H:%M', time.localtime(until))}: it refused searches")
    return [e for e in awake if not second or engine_requests(e) > 1]


@contextlib.asynccontextmanager
async def _engine_turns(ctx: RunContext, engines: list[str]):
    """Wait until each of these engines has fewer searches in flight than it takes at once. Always taken
    in the list's one order, so two searches never wait for each other."""
    from .searxng import engine_requests

    gates = ctx.extras.setdefault("searxng_gates", {})
    held = []
    try:
        for name in engines:
            gate = gates.setdefault(name, asyncio.Semaphore(engine_requests(name)))
            await gate.acquire()
            held.append(gate)
        yield
    finally:
        for gate in held:
            gate.release()


def record_searxng_engines(ctx: RunContext, query: str, data: dict, asked: list[str]) -> None:
    """One search_engine step per SearXNG engine that answered or failed: results, empty, or why it
    failed ("Suspended: access denied" counts with "access denied")."""
    from collections import Counter

    found = Counter(e for r in data.get("results", []) for e in (r.get("engines") or [r.get("engine")]) if e)
    failed = {str(e[0]): str(e[1]) for e in data.get("unresponsive_engines") or [] if len(e) >= 2}
    for name in dict.fromkeys([*asked, *found, *failed]):
        with ctx.timed("search_engine", provider="searxng", engine=f"searxng/{name}", query=query) as t:
            if name in failed:
                why = failed[name]
                t["outcome"], t["error"] = why.removeprefix("Suspended: ").strip() or "failed", why
            else:
                t["outcome"], t["results"] = ("results" if found[name] else "empty"), found[name]


async def _searxng_ask(ctx: RunContext, http, base: str, query: str, engines: list[str]) -> dict:
    s = ctx.settings
    params = {"q": query, "format": "json", "safesearch": str(s.searxng_safesearch)}
    if engines:  # SearXNG ships some engines switched off (Yandex, Qwant): naming them asks them anyway
        params["engines"] = ",".join(engines)
    for attempt in range(SEARXNG_RETRIES + 1):
        async with _engine_turns(ctx, engines):
            resp = await http.get(base + "/search", params=params, timeout=s.search_timeout)
        if resp.status_code == 403:
            raise RuntimeError("SearXNG refused JSON output: enable `json` under search.formats in its settings.yml")
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results", [])
        if results or not data.get("unresponsive_engines") or attempt == SEARXNG_RETRIES:
            break
        logger.info("SearXNG engines did not answer for %r (%s); retrying", query, data["unresponsive_engines"])
        await asyncio.sleep(2 * (attempt + 1))
    return data


_ddgs_slots: threading.BoundedSemaphore | None = None
_ddgs_slots_size = 0


def _ddgs_gate(size: int) -> threading.BoundedSemaphore:
    """Process-wide cap on concurrent free searches, so parallel research does not trip rate limits."""
    global _ddgs_slots, _ddgs_slots_size
    if _ddgs_slots is None or _ddgs_slots_size != size:
        _ddgs_slots, _ddgs_slots_size = threading.BoundedSemaphore(size), size
    return _ddgs_slots


# The text engines of ddgs (9.16.1) that `ddgs_backends` may name. bing, google and yandex are
# switched off inside ddgs (`disabled = True`, so its "auto" never asks them); naming them here
# calls their engine class directly. Startpage's results come from Google, DuckDuckGo's and
# Yahoo's from Bing.
DDGS_ENGINES = ("brave", "duckduckgo", "bing", "google", "mojeek", "yahoo", "yandex", "startpage",
                "wikipedia", "grokipedia")
# Words of a robot check served with HTTP 200 (Google "unusual traffic", Yandex SmartCaptcha, Bing
# and DuckDuckGo's challenge pages). Looked for only when a page gave no results.
_ROBOT_CHECK = ("captcha", "unusual traffic", "are you a robot", "not a robot", "anomaly-modal",
                "automated queries", "challenge-form")


class EngineBlocked(Exception):
    """A free search engine refused the search: an HTTP status other than 200, or a robot check."""

    def __init__(self, engine: str, reason: str, status: int = 0) -> None:
        super().__init__(f"{engine}: {reason}")
        self.engine, self.reason, self.status = engine, reason, status


def ddgs_engine_class(name: str):
    """ddgs's engine class for a text engine, switched off in ddgs or not."""
    import importlib

    from ddgs.base import BaseSearchEngine

    module = importlib.import_module(f"ddgs.engines.{name}")
    for value in vars(module).values():
        if (isinstance(value, type) and issubclass(value, BaseSearchEngine) and value is not BaseSearchEngine
                and getattr(value, "name", None) == name and getattr(value, "category", None) == "text"):
            return value
    raise ValueError(f"ddgs has no text engine named {name!r}")


def ddgs_engine_search(name: str, query: str, timeout: float) -> list[dict]:
    """One search on one ddgs engine, as its own `search` does, but keeping the HTTP status: ddgs
    turns any status other than 200 into "no results", so a block would look like an empty search.
    Raises EngineBlocked for a refused search (HTTP 429 as a rate limit, other statuses, a robot
    check); returns [] when the engine found nothing."""
    engine = ddgs_engine_class(name)(timeout=int(timeout))
    payload = engine.build_payload(query=query, region="us-en", safesearch="moderate", timelimit=None, page=1)
    field = "params" if engine.search_method == "GET" else "data"
    resp = engine.http_client.request(engine.search_method, engine.search_url, **{field: payload})
    if resp.status_code != 200:
        raise EngineBlocked(name, f"HTTP {resp.status_code}", resp.status_code)
    results = engine.post_extract_results(engine.extract_results(resp.text)) if resp.text else []
    if not results and any(mark in resp.text.lower() for mark in _ROBOT_CHECK):
        raise EngineBlocked(name, "robot check (HTTP 200)", 200)
    return [{"title": r.title, "href": r.href, "body": r.body} for r in results if r.href]


_engine_slots: dict[str, tuple[int, threading.BoundedSemaphore]] = {}
_engine_slots_lock = threading.Lock()


def _engine_gate(name: str, size: int) -> threading.BoundedSemaphore:
    """Process-wide cap on searches in flight on one engine (each engine limits its own rate)."""
    with _engine_slots_lock:
        held = _engine_slots.get(name)
        if held is None or held[0] != size:
            held = _engine_slots[name] = (size, threading.BoundedSemaphore(size))
        return held[1]


def ddgs_engines(s: Settings) -> list[str]:
    """The engines `ddgs_backends` names, known ones only, in order; ["auto"] for ddgs's own choice."""
    names = [n.strip().lower() for n in s.ddgs_backends if n.strip()]
    if not names or "auto" in names:
        return ["auto"]
    return [n for n in dict.fromkeys(names) if n in DDGS_ENGINES]


def _hits(raw: list[dict]) -> list[SearchHit]:
    return [SearchHit(title=r.get("title") or "", url=r.get("href") or r.get("url") or "",
                      snippet=r.get("body") or "", provider="ddgs") for r in raw]


async def _ddgs(ctx: RunContext, query: str, limit: int) -> list[SearchHit]:
    """Free search through ddgs. With `ddgs_backends` a list of engines, each engine is asked on its
    own, all at once, and their results fused as providers' are (an engine that fails or blocks does
    not stop the others; one that failed DOWN_AFTER_FAILURES times in a row is left out for the rest
    of the run). With "auto", ddgs picks (Wikipedia, Grokipedia, then others), with backoff on rate
    limits."""
    engines = ddgs_engines(ctx.settings)
    if engines != ["auto"]:
        return await _ddgs_engines(ctx, query, limit, engines)
    from ddgs import DDGS
    from ddgs.exceptions import DDGSException, RatelimitException, TimeoutException

    s = ctx.settings
    gate = _ddgs_gate(s.ddgs_concurrency)

    def run() -> list[dict]:
        with gate:
            return list(DDGS(timeout=int(s.search_timeout)).text(query, max_results=limit))

    raw: list[dict] = []
    for attempt in range(s.ddgs_retries + 1):
        try:
            raw = await asyncio.to_thread(run)
            break
        except (RatelimitException, TimeoutException) as exc:
            if attempt == s.ddgs_retries:
                ctx.emit("warning", "Free search is rate-limited right now; results may be thin. "
                         "A Brave Search key or SearXNG avoids this (see `retriever setup`).")
                raise
            wait = 2.0 * (2**attempt) + random.uniform(0, 1)
            ctx.emit("warning", f"Free search is rate-limiting ({type(exc).__name__}); retrying in {wait:.0f}s")
            with ctx.timed("search_backoff", provider="ddgs", query=query, outcome=type(exc).__name__):
                await asyncio.sleep(wait)
        except DDGSException as exc:
            if "no results" in str(exc).lower():
                return []
            raise
    return _hits(raw)


async def _ddgs_engines(ctx: RunContext, query: str, limit: int, engines: list[str]) -> list[SearchHit]:
    s = ctx.settings
    asked = [e for e in engines if ctx.provider_failures.get(f"ddgs/{e}", 0) < DOWN_AFTER_FAILURES]
    if not asked:
        raise EngineBlocked("ddgs", f"every engine failed {DOWN_AFTER_FAILURES} times in a row: {', '.join(engines)}")

    async def one(name: str) -> list[SearchHit] | Exception:
        key = f"ddgs/{name}"

        def run() -> list[dict]:
            with _engine_gate(name, s.ddgs_concurrency):
                return ddgs_engine_search(name, query, s.search_timeout)

        with ctx.timed("search_engine", provider="ddgs", engine=name, query=query) as t:
            try:
                found = _hits(await asyncio.to_thread(run))
            except Exception as exc:  # one engine that fails or blocks must not sink the others
                logger.info("free search engine %s failed for %r: %s", name, query, exc)
                t["outcome"], t["error"] = type(exc).__name__, str(exc)[:200]
                ctx.provider_failures[key] = ctx.provider_failures.get(key, 0) + 1
                return exc
            ctx.provider_failures[key] = 0
            t["outcome"], t["results"] = ("results" if found else "empty"), len(found)
            return found

    outcomes = await asyncio.gather(*(one(e) for e in asked))
    lists = [o for o in outcomes if not isinstance(o, Exception)]
    if not lists:  # every engine failed: the provider failed (counted by web_search)
        raise outcomes[0]
    return merge_results(lists, s, limit)


_TAG = re.compile(r"<[^>]+>")
# Words a question is framed with. Wikipedia's search ranks by every word given and by popularity, so
# a whole question ("What day, month, and year did ...") returned unrelated popular pages (Thunderbolts*,
# The Eras Tour) for a DisneyFest question on 2026-12-15; it is given the remaining words instead.
QUESTION_WORDS = frozenset((
    "a", "an", "the", "of", "in", "on", "at", "to", "for", "by", "with", "from", "into", "about", "as", "and",
    "or", "but", "nor", "than", "then", "that", "this", "these", "those", "it", "its", "is", "are", "was",
    "were", "be", "been", "being", "am", "do", "does", "did", "done", "has", "have", "had", "having", "can",
    "could", "will", "would", "shall", "should", "may", "might", "must", "what", "which", "who", "whom",
    "whose", "when", "where", "why", "how", "whether", "if", "please", "tell", "me", "us", "you", "i", "we",
    "they", "he", "she", "his", "her", "their", "our", "your", "my", "there", "here", "day", "month", "year",
    "date", "name", "names", "named", "called", "exactly",
))


# The endings a word takes in a contraction ("what's", "they're", "who'd"); "n't" is not one of
# them: a negation is kept.
_CLITICS = frozenset(("s", "re", "ve", "ll", "d", "m"))
_EDGE_RE = re.compile(r"^[^\w’'\-.]+|[^\w’'\-.]+$")


def _framing(word: str) -> bool:
    """A word the question is framed with, or such a word with a contraction ("What's", "who'd")."""
    low = word.lower().replace("’", "'").strip(".'")
    base, mark, ending = low.rpartition("'")
    return low in QUESTION_WORDS or bool(mark and ending in _CLITICS and base in QUESTION_WORDS)


def keyword_query(query: str) -> str:
    """The query without the words it is framed with; the query itself if nothing would be left.
    Words are split at spaces, so a token such as "HTTP/2" or "5,730" stays whole; only the
    punctuation around a word goes. Word removal and token normalisation, never a judgement of
    what the question means."""
    words = [_EDGE_RE.sub("", w) for w in query.split()]
    kept = [w.strip(".") for w in words if w.strip(".") and not _framing(w)]
    return " ".join(kept) if kept else query


def code_queries(question: str) -> list[str]:
    """Search queries made by code from the question as written (the offline fixtures' query set;
    a run no longer searches them, rounds.discover):
    the question without the words it is framed with (keyword_query), when that differs. Word
    removal only, never a judgement of what the question means."""
    keywords = keyword_query(question)
    return [keywords] if keywords.casefold() != question.casefold() else []


async def _wikipedia(ctx: RunContext, query: str, limit: int) -> list[SearchHit]:
    """Wikipedia's own search (MediaWiki API, no key). Many factual answers are on Wikipedia, and
    its search does not throttle the way free web search does."""
    s = ctx.settings
    lang = s.wikipedia_language.strip() or "en"
    from .trust import wikimedia_get  # its own User-Agent: a browser's gets HTTP 429 from Wikimedia

    data = await wikimedia_get(
        ctx,
        f"https://{lang}.wikipedia.org/w/api.php",
        {"action": "query", "list": "search", "srsearch": keyword_query(query), "srlimit": limit, "format": "json",
         "utf8": 1},
        max_wait=s.wikipedia_search_wait,  # by default the other providers' results go on without waiting
    )
    items = (data.get("query") or {}).get("search") or []
    return [
        SearchHit(
            title=r.get("title") or "",
            url=f"https://{lang}.wikipedia.org/wiki/" + quote((r.get("title") or "").replace(" ", "_")),
            snippet=" ".join(_TAG.sub("", r.get("snippet") or "").split()),
            provider="wikipedia",
        )
        for r in items[:limit]
        if r.get("title")
    ]


PROVIDERS = {"brave": _brave, "searxng": _searxng, "exa": _exa, "tavily": _tavily, "jina": _jina,
             "wikipedia": _wikipedia, "ddgs": _ddgs}


# Providers that scrape search engines' public result pages: free search (ddgs) does, and a SearXNG
# server is a metasearch engine that does the same from where it runs. `web_scraping` off leaves them out.
SCRAPING_PROVIDERS = ("searxng", "ddgs")
# Search APIs with a key: paid or metered. `web_scraping` on asks them only as the fallback.
API_PROVIDERS = ("brave", "exa", "tavily", "jina")


def enabled_providers(s: Settings) -> list[str]:
    """The providers in `search_providers` that can run: those with their key or server set, with
    `web_scraping` off none that scrapes, and with `paid_search` off none that takes a paid key."""
    available = {
        "brave": bool(s.brave_api_key),
        "searxng": bool(s.searxng_url) or s.searxng_local,
        "exa": bool(s.exa_api_key),
        "tavily": bool(s.tavily_api_key),
        "jina": bool(s.jina_api_key),
        "wikipedia": True,
        "ddgs": True,
    }
    return [p for p in s.search_providers if available.get(p)
            and not (s.web_scraping == "off" and p in SCRAPING_PROVIDERS)
            and not (not s.paid_search and p in API_PROVIDERS)]


# Providers that search the whole web with a key or a server of the user's own. Wikipedia only
# searches the encyclopedia, so it never counts as one of these.
WEB_PROVIDERS = ("brave", "searxng", "exa", "tavily", "jina")
# Failures in a row after which a provider no longer counts as working for the rest of the run
DOWN_AFTER_FAILURES = 2
# Working web providers needed before free search (ddgs) waits for the fallback (ddgs_primary auto).
# Measured 2026-12-14 on 48 saved questions: with exa, tavily, jina and wikipedia, leaving ddgs out
# lost no page or passage, while ddgs alone held up 57% of a 30-question run; with exa alone,
# ddgs still added a page.
WEB_PROVIDERS_TO_SKIP_DDGS = 2


def working_web_providers(ctx: RunContext) -> list[str]:
    """Web providers that are configured and have not failed DOWN_AFTER_FAILURES times in a row."""
    return [p for p in enabled_providers(ctx.settings)
            if p in WEB_PROVIDERS and ctx.provider_failures.get(p, 0) < DOWN_AFTER_FAILURES]


def primary_providers(ctx: RunContext) -> list[str]:
    """The providers asked first. With `web_scraping` on, the free ones (scraping and Wikipedia), the
    search APIs with a key waiting for the fallback; when no scraping provider can run, every one. With
    it auto, free search is slow and often rate-limited, so with enough working web providers it is left
    to the fallback (unless ddgs_primary is "always"). With it off, no scraping provider is enabled."""
    names = enabled_providers(ctx.settings)
    if ctx.settings.web_scraping == "on":
        free = [n for n in names if n not in API_PROVIDERS]
        return free if any(n in SCRAPING_PROVIDERS for n in free) else names
    if ("ddgs" in names and ctx.settings.ddgs_primary == "auto"
            and len(working_web_providers(ctx)) >= WEB_PROVIDERS_TO_SKIP_DDGS):
        names = [n for n in names if n != "ddgs"]
    return names


def fallback_providers(s: Settings, asked: list[str] | None = None) -> list[str]:
    """Providers to ask when the first ones found nothing, minus those already asked (all enabled ones
    when `asked` is not given): the free ones in `search_fallback` (never ddgs with `web_scraping` off),
    and, with `web_scraping` on, first the search APIs with a key, the paid fallback."""
    enabled = enabled_providers(s)
    used = set(enabled if asked is None else asked)
    free = [p for p in s.search_fallback if p in ("wikipedia", "ddgs")
            and not (s.web_scraping == "off" and p in SCRAPING_PROVIDERS)]
    paid = [p for p in enabled if p in API_PROVIDERS] if s.web_scraping == "on" else []
    return [p for p in dict.fromkeys(paid + free) if p not in used]


def scraping_note(s: Settings) -> str:
    """A warning when `web_scraping` off leaves no web search at all: no search API key is set, or
    `paid_search` is off."""
    if s.web_scraping == "off" and not s.paid_search:
        if "wikipedia" in enabled_providers(s):
            return ("Web scraping and paid search are both off, so only Wikipedia is searched. Turn one of them "
                    "on (RETRIEVER_WEB_SCRAPING=on or RETRIEVER_PAID_SEARCH=true).")
        return ("Web scraping and paid search are both off, so the web is not searched. Turn one of them on "
                "(RETRIEVER_WEB_SCRAPING=on or RETRIEVER_PAID_SEARCH=true).")
    if s.web_scraping == "off" and "wikipedia" in s.search_providers and not any(
            p in API_PROVIDERS for p in enabled_providers(s)):
        return ("Web scraping is off and no search API key is set (brave, exa, tavily, jina), so only Wikipedia "
                "is searched. Add a key, or turn web scraping on (RETRIEVER_WEB_SCRAPING=on).")
    if s.web_scraping == "off" and not enabled_providers(s):
        return ("Web scraping is off and no search API key is set, so the web is not searched. Add a key, or "
                "turn web scraping on (RETRIEVER_WEB_SCRAPING=on).")
    if enabled_providers(s) == ["wikipedia"]:
        return ("Only Wikipedia is searched: tick SearXNG (free) or a search API in the menu's search with "
                "(Enter at the prompt).")
    return ""


def needs_fallback(names: list[str], result_lists: list[list[SearchHit]]) -> bool:
    """Ask the fallbacks when nothing was found, or when every web search asked found nothing or
    failed: Wikipedia nearly always returns something, and alone it misses most of the web."""
    if not any(result_lists):
        return True
    web = [found for name, found in zip(names, result_lists, strict=True) if name in (*WEB_PROVIDERS, "ddgs")]
    return bool(web) and not any(web)


SNIPPET_CHARS = 800  # of a provider's page text, shown to the page reranker as the snippet


def keep_provider_text(ctx: RunContext, result_lists: list[list[SearchHit]]) -> None:
    """Keep the page texts providers returned, by address, for when the page itself cannot be read
    (fetch.py, the "provider" fallback). The longest copy of a page wins."""
    store = ctx.extras.setdefault("provider_text", {})
    for results in result_lists:
        for hit in results:
            if hit.content:
                key = normalize_url(hit.url)
                if len(hit.content) > len(store.get(key, {}).get("text", "")):
                    store[key] = {"text": hit.content, "title": hit.title, "provider": hit.provider}


# What a provider is sent for a query, when it is not the query itself: Wikipedia's search gets the
# query's keywords (_wikipedia), so two queries with the same keywords are one Wikipedia search.
SENT_QUERY = {"wikipedia": keyword_query}


async def _shared(task: asyncio.Task) -> list[SearchHit]:
    """The results of a provider search another query started: the same hits, no second request.
    The search failing or stopped gives no hits here (its own query counts the failure); this
    query being stopped stops only this wait."""
    try:
        return list(await asyncio.shield(task))
    except asyncio.CancelledError:
        if task.cancelled() and not asyncio.current_task().cancelling():
            return []
        raise


def query_key(query: str) -> str:
    """Queries that differ only in case, spacing or end punctuation are the same search."""
    return " ".join(query.lower().split()).strip(" ?!.,;:")


async def web_search(ctx: RunContext, query: str, limit: int | None = None) -> list[SearchHit]:
    query = query.strip()
    key = query_key(query)
    if not key:
        return []
    if key in ctx.search_cache:
        return ctx.search_cache[key]
    s = ctx.settings
    # a run tries up to page_candidates pages, so a query keeps that many results whatever answered
    # (merged from every provider), and the free scrapers are asked for that many: they cost nothing
    # a result, and give links only, so a walled page needs a next one. The search APIs are asked for
    # search_results_per_query, so a paid search costs what it did.
    cut = limit or max(s.search_results_per_query, s.page_candidates)
    limit = limit or s.search_results_per_query
    from .searxng import engines_of

    names = primary_providers(ctx)
    if key in ctx.extras.get("scraping_only_queries", ()):
        names = [n for n in names if n in SCRAPING_PROVIDERS]  # keyword_query=scraping: the free engines only
    if "searxng" in names and not s.searxng_url and engines_of(s) and not searxng_engines_for(ctx, query):
        names = [n for n in names if n != "searxng"]  # every engine ticked rests, or takes the question alone
    if not names:
        return []
    if (note := scraping_note(s)) and not ctx.extras.get("scraping_note_said"):
        ctx.extras["scraping_note_said"] = True
        ctx.emit("warning", note)

    async def one(name: str) -> list[SearchHit]:
        # a provider that rewords the query (Wikipedia gets its keywords) is asked once for what it
        # is sent: the question and its keyword query send Wikipedia the same words
        sent = SENT_QUERY.get(name, str)(query)
        n = cut if name in SCRAPING_PROVIDERS else limit
        asked = ctx.extras.setdefault("provider_searches", {})
        if (name, query_key(sent), n) in asked:
            return await _shared(asked[name, query_key(sent), n])
        task = asyncio.ensure_future(ask(name, n))
        asked[name, query_key(sent), n] = task
        return await task

    async def ask(name: str, n: int) -> list[SearchHit]:
        with ctx.timed("search", provider=name, query=query) as t:
            try:
                found = await PROVIDERS[name](ctx, query, n)
            except Exception as exc:  # one failing provider must not sink the search
                logger.warning("search provider %s failed for %r: %s", name, query, exc)
                t["outcome"], t["error"] = type(exc).__name__, str(exc)[:200]
                ctx.provider_failures[name] = ctx.provider_failures.get(name, 0) + 1
                return []
            ctx.provider_failures[name] = 0
            t["outcome"], t["results"] = ("results" if found else "empty"), len(found)
            return found

    result_lists = list(await asyncio.gather(*(one(n) for n in names)))
    if needs_fallback(names, result_lists):
        # nothing found, or no web search found anything (a throttled engine often returns an empty
        # page, a key's quota can run out): ask the free fallbacks before settling for less
        backup = fallback_providers(s, names)
        if backup:
            logger.info("no web results from %s for %r; trying %s", names, query, backup)
            result_lists += await asyncio.gather(*(one(n) for n in backup))
    keep_provider_text(ctx, result_lists)
    hits = merge_results(result_lists, s, cut)
    ctx.stats.searches += 1
    ctx.search_cache[key] = hits
    return hits
