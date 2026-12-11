"""Web search across several providers at once.

All configured providers run concurrently. Their result lists are merged by taking the
first result of each provider, then the second of each, and so on, so no single engine
dominates. Duplicate URLs are dropped. Providers that need a key are skipped without one;
DuckDuckGo (via `ddgs`) needs no key.
"""

from __future__ import annotations

import asyncio
import logging
from urllib.parse import urlsplit, urlunsplit

import httpx

from .config import Settings
from .context import RunContext, domain_of
from .models import SearchHit

logger = logging.getLogger("retriever.search")


def normalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower().removeprefix("www."), path, parts.query, ""))


def is_skipped(url: str, settings: Settings) -> bool:
    domain = domain_of(url)
    return any(domain == d or domain.endswith("." + d) for d in settings.skip_domains)


def merge_results(result_lists: list[list[SearchHit]], settings: Settings, limit: int) -> list[SearchHit]:
    merged: list[SearchHit] = []
    seen: set[str] = set()
    depth = max((len(r) for r in result_lists), default=0)
    for rank in range(depth):
        for results in result_lists:
            if rank >= len(results):
                continue
            hit = results[rank]
            if not hit.url.startswith(("http://", "https://")) or is_skipped(hit.url, settings):
                continue
            key = normalize_url(hit.url)
            if key in seen:
                continue
            seen.add(key)
            merged.append(hit)
            if len(merged) >= limit:
                return merged
    return merged


async def _exa(http: httpx.AsyncClient, s: Settings, query: str, limit: int) -> list[SearchHit]:
    resp = await http.post(
        "https://api.exa.ai/search",
        headers={"x-api-key": s.exa_api_key},
        json={"query": query, "numResults": limit, "type": "auto", "contents": {"text": {"maxCharacters": 800}}},
        timeout=s.search_timeout,
    )
    resp.raise_for_status()
    return [
        SearchHit(title=r.get("title") or "", url=r.get("url") or "", snippet=r.get("text") or "", provider="exa")
        for r in resp.json().get("results", [])
    ]


async def _tavily(http: httpx.AsyncClient, s: Settings, query: str, limit: int) -> list[SearchHit]:
    resp = await http.post(
        "https://api.tavily.com/search",
        headers={"Authorization": f"Bearer {s.tavily_api_key}"},
        json={"query": query, "max_results": limit, "search_depth": "basic"},
        timeout=s.search_timeout,
    )
    resp.raise_for_status()
    return [
        SearchHit(title=r.get("title") or "", url=r.get("url") or "", snippet=r.get("content") or "", provider="tavily")
        for r in resp.json().get("results", [])
    ]


async def _jina(http: httpx.AsyncClient, s: Settings, query: str, limit: int) -> list[SearchHit]:
    resp = await http.get(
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


async def _searxng(http: httpx.AsyncClient, s: Settings, query: str, limit: int) -> list[SearchHit]:
    resp = await http.get(
        s.searxng_url.rstrip("/") + "/search", params={"q": query, "format": "json"}, timeout=s.search_timeout
    )
    resp.raise_for_status()
    return [
        SearchHit(title=r.get("title") or "", url=r.get("url") or "", snippet=r.get("content") or "", provider="searxng")
        for r in resp.json().get("results", [])[:limit]
    ]


async def _ddgs(_http: httpx.AsyncClient, s: Settings, query: str, limit: int) -> list[SearchHit]:
    from ddgs import DDGS

    def run() -> list[dict]:
        return list(DDGS(timeout=int(s.search_timeout)).text(query, max_results=limit))

    raw = await asyncio.to_thread(run)
    return [
        SearchHit(title=r.get("title") or "", url=r.get("href") or r.get("url") or "", snippet=r.get("body") or "", provider="ddgs")
        for r in raw
    ]


PROVIDERS = {"exa": _exa, "tavily": _tavily, "jina": _jina, "searxng": _searxng, "ddgs": _ddgs}


def enabled_providers(s: Settings) -> list[str]:
    available = {
        "exa": bool(s.exa_api_key),
        "tavily": bool(s.tavily_api_key),
        "jina": bool(s.jina_api_key),
        "searxng": bool(s.searxng_url),
        "ddgs": True,
    }
    return [p for p in s.search_providers if available.get(p)]


async def web_search(ctx: RunContext, query: str, limit: int | None = None) -> list[SearchHit]:
    query = query.strip()
    if not query:
        return []
    if query in ctx.search_cache:
        return ctx.search_cache[query]
    s = ctx.settings
    limit = limit or s.search_results_per_query
    names = enabled_providers(s)

    async def one(name: str) -> list[SearchHit]:
        try:
            return await asyncio.wait_for(PROVIDERS[name](ctx.http, s, query, limit), timeout=s.search_timeout + 5)
        except Exception as exc:  # one failing provider must not sink the search
            logger.warning("search provider %s failed for %r: %s", name, query, exc)
            return []

    result_lists = await asyncio.gather(*(one(n) for n in names))
    hits = merge_results(list(result_lists), s, limit)
    ctx.stats.searches += 1
    ctx.search_cache[query] = hits
    return hits
