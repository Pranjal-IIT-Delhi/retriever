import logging
import random
import re
import time
from urllib.parse import urlparse, urlsplit

import httpx
import trafilatura
from ddgs import DDGS

from config import settings

logger = logging.getLogger("research_agent.tools")

_search_cache: dict[str, list[dict[str, str]]] = {}
_fetch_cache: dict[str, str] = {}

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

UNSCRAPABLE_DOMAINS = {
    "youtube.com", "www.youtube.com", "youtu.be",
    "facebook.com", "www.facebook.com",
    "instagram.com", "www.instagram.com",
    "tiktok.com", "www.tiktok.com",
    "twitter.com", "www.twitter.com",
    "x.com", "www.x.com",
    "vimeo.com", "www.vimeo.com",
}


def is_scrapable_url(url: str) -> bool:
    """Check if URL belongs to a scrapeable domain."""
    try:
        domain = urlparse(url).netloc.lower()
        return not any(domain == d or domain.endswith("." + d) for d in UNSCRAPABLE_DOMAINS)
    except Exception:
        return False


def _exa_search(query: str, limit: int) -> list[dict[str, str]] | None:
    """Execute neural search via Exa AI API with built-in text and highlights."""
    api_key = (settings.exa_api_key or "").strip()
    if not api_key:
        return None

    try:
        logger.info("Exa neural search for query: '%s' (limit=%d)", query, limit)
        resp = httpx.post(
            "https://api.exa.ai/search",
            headers={
                "x-api-key": api_key,
                "Content-Type": "application/json",
            },
            json={
                "query": query,
                "num_results": limit,
                "type": "neural",
                "use_autoprompt": True,
                "contents": {
                    "text": {"max_characters": 3000},
                    "highlights": {"num_sentences": 3},
                },
            },
            timeout=settings.http_timeout,
        )
        if resp.status_code == 200:
            data = resp.json()
            raw_results = data.get("results", [])
            results: list[dict[str, str]] = []
            for r in raw_results:
                url = (r.get("url") or "").strip()
                if not url or not is_scrapable_url(url):
                    continue
                snippet = r.get("text") or " ".join(r.get("highlights", [])) or ""
                results.append({
                    "title": (r.get("title") or "").strip(),
                    "url": url,
                    "snippet": snippet.strip(),
                })
            logger.info("Exa returned %d neural results for '%s'", len(results), query)
            return results
        else:
            logger.warning("Exa search returned HTTP %d: %s", resp.status_code, resp.text[:200])
            return None
    except Exception as e:
        logger.warning("Exa search exception for query '%s': %s", query, e)
        return None


def _jina_search(query: str, limit: int) -> list[dict[str, str]] | None:
    """Execute markdown search via Jina Search (s.jina.ai). Free tier supported."""
    try:
        logger.info("Jina Search for query: '%s' (limit=%d)", query, limit)
        headers = {
            "Accept": "application/json",
            "X-Return-Format": "markdown",
        }
        if settings.jina_api_key:
            headers["Authorization"] = f"Bearer {settings.jina_api_key.strip()}"

        resp = httpx.get(
            f"https://s.jina.ai/{query}",
            headers=headers,
            timeout=settings.http_timeout,
        )
        if resp.status_code == 200:
            data = resp.json()
            items = data.get("data", [])
            results: list[dict[str, str]] = []
            for item in items[:limit]:
                url = (item.get("url") or "").strip()
                if not url or not is_scrapable_url(url):
                    continue
                snippet = item.get("content") or item.get("description") or ""
                results.append({
                    "title": (item.get("title") or "").strip(),
                    "url": url,
                    "snippet": snippet.strip(),
                })
            logger.info("Jina Search returned %d results for '%s'", len(results), query)
            return results
        else:
            logger.warning("Jina Search returned HTTP %d", resp.status_code)
            return None
    except Exception as e:
        logger.warning("Jina Search exception for query '%s': %s", query, e)
        return None


def _tavily_search(query: str, limit: int) -> list[dict[str, str]] | None:
    """Execute search against Tavily REST API."""
    api_key = (settings.tavily_api_key or "").strip()
    if not api_key:
        return None
    try:
        logger.info("Tavily search for query: '%s' (limit=%d)", query, limit)
        resp = httpx.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "max_results": limit,
                "search_depth": "basic",
                "include_answer": False,
            },
            timeout=settings.http_timeout,
        )
        if resp.status_code == 200:
            data = resp.json()
            raw_results = data.get("results", [])
            results: list[dict[str, str]] = []
            for r in raw_results:
                url = (r.get("url") or "").strip()
                if not url or not is_scrapable_url(url):
                    continue
                results.append({
                    "title": (r.get("title") or "").strip(),
                    "url": url,
                    "snippet": (r.get("content") or "").strip(),
                })
            logger.info("Tavily returned %d results for '%s'", len(results), query)
            return results
        else:
            logger.warning("Tavily returned HTTP %d", resp.status_code)
            return None
    except Exception as e:
        logger.warning("Tavily search exception for query '%s': %s", query, e)
        return None


def _ddgs_search(query: str, limit: int) -> list[dict[str, str]]:
    """Search DuckDuckGo with exponential backoff retry."""
    for attempt in range(1, settings.search_max_retries + 1):
        try:
            logger.info("DDG search attempt %d/%d for query: '%s'", attempt, settings.search_max_retries, query)
            ddgs = DDGS()
            raw_results = list(ddgs.text(query, max_results=limit))

            results: list[dict[str, str]] = []
            for r in raw_results:
                url = (r.get("href") or r.get("url") or "").strip()
                if not url or not is_scrapable_url(url):
                    continue
                results.append({
                    "title": r.get("title", "").strip(),
                    "url": url,
                    "snippet": (r.get("body") or r.get("snippet") or "").strip(),
                })
            return results
        except Exception as e:
            err_msg = str(e).lower()
            if any(term in err_msg for term in ["no results", "not found", "0 results", "empty", "no search results"]):
                return []
            wait_time = (settings.search_backoff_factor ** attempt) + random.uniform(0.5, 1.0)
            time.sleep(wait_time)

    return []


def search(query: str, max_results: int | None = None) -> list[dict[str, str]]:
    """
    Deterministic hierarchical search:
    1. Primary: Exa AI neural search (if configured)
    2. Secondary: Jina Search (s.jina.ai)
    3. Tertiary: Tavily Search API
    4. Quaternary: DuckDuckGo (DDGS)
    """
    q = query.strip()
    if not q:
        return []

    if q in _search_cache:
        return _search_cache[q]

    limit = max_results or settings.search_max_results

    # 1. Primary: Exa AI Neural Search
    exa_results = _exa_search(q, limit)
    if exa_results is not None and exa_results:
        _search_cache[q] = exa_results
        return exa_results

    # 2. Secondary: Jina Search API
    jina_results = _jina_search(q, limit)
    if jina_results is not None and jina_results:
        _search_cache[q] = jina_results
        return jina_results

    # 3. Tertiary: Tavily Search API
    tavily_results = _tavily_search(q, limit)
    if tavily_results is not None and tavily_results:
        _search_cache[q] = tavily_results
        return tavily_results

    # 4. Fallback: DuckDuckGo
    ddgs_results = _ddgs_search(q, limit)
    _search_cache[q] = ddgs_results
    return ddgs_results


def _jina_fetch(url: str) -> str | None:
    """Fetch high-fidelity Markdown representation of URL using Jina Reader (r.jina.ai)."""
    try:
        headers = {
            "Accept": "text/markdown",
            "X-Return-Format": "markdown",
            "X-With-Generated-Alt": "true",
        }
        if settings.jina_api_key:
            headers["Authorization"] = f"Bearer {settings.jina_api_key.strip()}"

        jina_url = f"https://r.jina.ai/{url}"
        logger.info("Jina Reader fetching: %s", jina_url)
        resp = httpx.get(
            jina_url,
            headers=headers,
            timeout=settings.http_timeout,
            follow_redirects=True,
        )
        if resp.status_code == 200 and resp.text.strip():
            logger.info("Jina Reader successfully converted %s to markdown (%d chars)", url, len(resp.text))
            return resp.text.strip()
        else:
            logger.warning("Jina Reader returned HTTP %d for %s", resp.status_code, url)
            return None
    except Exception as e:
        logger.warning("Jina Reader exception for %s: %s", url, e)
        return None


METADATA_BLACKLIST = re.compile(
    r"\b(?:doi:|10\.\d{4,9}/|downloaded from|issn|isbn|et al\.|chemrev|journal of|"
    r"volume \d+|issue \d+|bibcode|open access|published by|received:|accepted:|"
    r"virtual meetings?|workshops?|teams meetings?|acknowledg(?:e)?ments?|grant number|"
    r"all rights reserved|terms of (?:use|service)|cookie policy|privacy policy|"
    r"newsletter|subscribe to|welcome to our)\b",
    re.IGNORECASE,
)

TOC_PATTERN = re.compile(
    r"(?:\.{3,}\s*\d+|\b[A-Z][a-z]+ \d+ [A-Z][a-z]+ \d+\b)",
    re.IGNORECASE,
)

UNIT_BOUND_PATTERN = re.compile(
    r"(?:[$€¥£]\s*\d+(?:\.\d+)?|\b\d+(?:\.\d+)?\s*[%°]|"
    r"\b\d+(?:\.\d+)?\s*(?:kwh|kw|mw|gw|wh|mwh|kg|ton|tonne|bar|v|mv|ma|hz|hours?|hrs?|lcoh|capex|opex|lhv|hhv|retention|cycles?|c|k)\b)",
    re.IGNORECASE,
)


def jaccard_similarity(a: str, b: str) -> float:
    """Compute token word-set Jaccard similarity between two texts without LLM overhead."""
    words_a = set(re.findall(r"\w+", a.lower()))
    words_b = set(re.findall(r"\w+", b.lower()))
    if not words_a or not words_b:
        return 0.0
    return len(words_a & words_b) / len(words_a | words_b)


def extract_dense_sentences(text: str, query: str = "", max_words: int = 70) -> str:
    """
    Extract highest-signal sentences containing empirical numbers, technical units, or query terms.
    Filters out academic metadata (DOIs, volume/issue, affiliations), TOC fragments, and administrative text.
    """
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    query_words = {w.lower().strip("?,.:;\"'()[]{}") for w in query.split() if len(w) > 2} if query else set()

    scored: list[tuple[float, int, str]] = []
    for idx, s in enumerate(sentences):
        s_clean = s.strip()
        if len(s_clean) < 15 or len(s_clean.split()) < 3:
            continue
        if METADATA_BLACKLIST.search(s_clean):
            continue
        if TOC_PATTERN.search(s_clean):
            continue

        s_lower = s_clean.lower()
        score = 0.0

        # Empirical data & unit-bound specifications boosting
        if UNIT_BOUND_PATTERN.search(s_clean):
            score += 5.0
        # Markdown table boosting
        if "|" in s_clean and s_clean.count("|") >= 2:
            score += 8.0
        # Query relevance
        if query_words:
            matched = sum(1 for kw in query_words if kw in s_lower)
            score += matched * 2.5

        if score >= 4.0:
            scored.append((score, idx, s_clean))

    if not scored:
        # Fallback to initial factual sentences without metadata/TOC noise
        for idx, s in enumerate(sentences):
            s_clean = s.strip()
            if len(s_clean) >= 15 and not METADATA_BLACKLIST.search(s_clean) and not TOC_PATTERN.search(s_clean):
                scored.append((1.0, idx, s_clean))
                if len(scored) >= 2:
                    break

    # Pick highest-scoring sentences that fit the budget
    scored.sort(key=lambda x: x[0], reverse=True)

    selected: list[tuple[int, str]] = []
    word_count = 0
    for _, idx, s in scored:
        words = s.split()
        if word_count + len(words) > max_words and word_count >= 25:
            break
        selected.append((idx, s))
        word_count += len(words)
        if word_count >= max_words:
            break

    # Restore natural document order among the selected sentences
    selected.sort(key=lambda x: x[0])
    return " ".join(s for _, s in selected).strip()


def compress_ranked_sources(results: list[dict[str, str]], query: str = "", target_total_words: int = 250) -> list[dict[str, object]]:
    """
    Intelligently compresses ranked search results into ~250 total words.
    Respects Exa/search engine ranking (Candidate 1 gets priority, then 2, 3, etc.).
    Deduplicates across candidates using Jaccard similarity.
    """
    compressed_sources: list[dict[str, object]] = []
    accumulated_texts: list[str] = []
    total_words = 0

    per_candidate_budget = max(45, target_total_words // max(1, min(len(results), 4)))

    for rank, r in enumerate(results, 1):
        if total_words >= target_total_words:
            break

        url = r.get("url", "")
        domain = urlsplit(url).netloc.replace("www.", "")
        title = r.get("title", "")
        raw_snippet = r.get("snippet", "")

        remaining_budget = target_total_words - total_words
        budget = min(per_candidate_budget, remaining_budget)

        dense_text = extract_dense_sentences(raw_snippet, query=query, max_words=budget)
        # If snippet is empty or yields no dense facts, fall back to fetching page text
        if not dense_text:
            fetched_text = fetch(url, query=query)
            if fetched_text:
                dense_text = extract_dense_sentences(fetched_text, query=query, max_words=budget)

        if not dense_text:
            continue

        # Jaccard deduplication against already selected sources (SOTA threshold: 0.60)
        if any(jaccard_similarity(dense_text, prev) > 0.60 for prev in accumulated_texts):
            continue

        accumulated_texts.append(dense_text)
        words = dense_text.split()
        total_words += len(words)

        compressed_sources.append({
            "index": len(compressed_sources) + 1,
            "rank": rank,
            "domain": domain,
            "title": title,
            "url": url,
            "dense_text": dense_text,
            "word_count": len(words),
        })

    return compressed_sources


def extract_relevant_snippets(text: str, query: str = "", max_chars: int = 1000) -> str:
    """
    Extract the most dense specification sections, tables, and empirical paragraphs.
    Prioritizes markdown tables (| col | col |), numbers, and technical units with zero LLM overhead.
    """
    if not text.strip():
        return ""

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(paragraphs) <= 1:
        paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    if not paragraphs:
        return text[:max_chars]

    query_words = {w.lower().strip("?,.:;\"'()[]{}") for w in query.split() if len(w) > 2} if query else set()

    scored: list[tuple[float, int, str]] = []
    for idx, p in enumerate(paragraphs):
        p_clean = p.strip()
        if len(p_clean) < 15:
            continue
        if METADATA_BLACKLIST.search(p_clean):
            continue
        if TOC_PATTERN.search(p_clean):
            continue

        p_lower = p_clean.lower()
        score = 0.0

        # Query keyword matching
        if query_words:
            matched = sum(1 for kw in query_words if kw in p_lower)
            score += matched * 3.0

        # Markdown table boosting
        if "|" in p_clean and p_clean.count("|") >= 3:
            score += 10.0

        # Unit-bound empirical quantities boosting
        if UNIT_BOUND_PATTERN.search(p_clean):
            score += 6.0

        scored.append((score, idx, p_clean))

    scored.sort(key=lambda x: x[0], reverse=True)

    chosen: list[tuple[int, str]] = []
    total = 0
    for score, orig_idx, p in scored:
        if score < 0 and chosen:
            continue
        if total + len(p) > max_chars:
            if not chosen:
                chosen.append((orig_idx, p[:max_chars]))
            break
        chosen.append((orig_idx, p))
        total += len(p) + 2

    chosen.sort(key=lambda x: x[0])
    return "\n\n".join(p for _, p in chosen).strip()


def fetch(url: str, query: str = "", read_full: bool = False) -> str:
    """
    Deterministic document fetching:
    1. Primary: Jina Reader (r.jina.ai) converts webpage to clean Markdown tables and text without 403 blocks.
    2. Fallback: Direct httpx fetch with Trafilatura text extraction.
    """
    u = url.strip()
    if not u:
        return ""

    cache_key = f"{u}:full={read_full}:q={query}"
    if cache_key in _fetch_cache:
        return _fetch_cache[cache_key]

    raw_char_limit = int((settings.token_cap_read_full if read_full else settings.token_cap_snippet) * 3.2)

    # 1. Primary: Jina Reader Markdown Extraction
    markdown = _jina_fetch(u)
    if markdown:
        if read_full:
            result = markdown[:raw_char_limit]
        else:
            result = extract_relevant_snippets(markdown, query=query, max_chars=settings.snippet_max_chars)
        _fetch_cache[cache_key] = result
        return result

    # 2. Fallback: Local Trafilatura Extraction
    try:
        with httpx.Client(
            timeout=settings.http_timeout,
            follow_redirects=True,
            headers=DEFAULT_HEADERS,
        ) as client:
            resp = client.get(u)
            if resp.status_code == 200:
                extracted = trafilatura.extract(
                    resp.text,
                    include_comments=False,
                    include_tables=True,
                    no_fallback=False,
                ) or ""
                raw_text = extracted.strip()[:raw_char_limit]
                if read_full:
                    result = raw_text
                else:
                    result = extract_relevant_snippets(raw_text, query=query, max_chars=settings.snippet_max_chars)
                _fetch_cache[cache_key] = result
                return result
    except Exception as e:
        logger.warning("Local fetch fallback failed for %s: %s", u, e)

    return ""
