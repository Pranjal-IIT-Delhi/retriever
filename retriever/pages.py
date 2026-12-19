"""Which pages a sub-question reads, and what became of each one (ROADMAP, Phase 6).

Search results are tried best first, many at once. A page that is a bot wall, a duplicate of a page
already read, too short or unreadable gives its slot to the next result. Reading stops when
`pages_per_subquestion` good pages are in, or when `page_budget_seconds` has passed and at least one
good page is in. A better-ranked result still downloading then is not waited for: its page counts only
if it has arrived by the time reading ends. A better-ranked result already downloaded and being turned
into text is waited for, up to `page_rank_wait_seconds` more. Every good page that arrived goes to
passage selection, so pages are chosen by their best passages, not by their snippets.

Why not wait for the better-ranked downloads: on one PC run of older48 (search only), the 5th good page
was in a median 6.2 s before reading ended; the rest went on waiting for a few slow better-ranked pages.

Why wait for the better-ranked pages being turned into text: small pages are read fastest, so the five
that finished first were often small low-ranked ones. On the PC SearXNG run of older48 (6dd43750), 38
pages that state the answer, in 32 questions, were cancelled while being turned into text, mostly
Wikipedia articles of 1-2 MB (about 1 s each here). On simpleqa-295 the rank-1 result, Wikipedia's
Black_hole, which names Robert H. Dicke, lost its slot to five "Marcia" name pages and missed the answer.
That extraction is bounded work on a page already in hand; a download can hang on a slow server.

Why: in the saved fixtures, 8 SimpleQA and 14 web30 pages were bot walls of 233-670 characters
("Just a moment...", "Access Denied") that passed the 200-character rule and took a slot; on
simpleqa-1715, 4 of the 5 pages picked were such walls. And 4 of 20 SimpleQA and 4 of 28 web30
questions spent 2-3 of their 5 slots on one page under several addresses (percent-encoding,
http and https, doi.org and the publisher, /seasons and /seasons/en/).

Bot walls are recognised by facts, not by judging what a page means: an HTTP status that refuses
(401, 403, 429, 503...), a challenge header (Cloudflare's `cf-mitigated: challenge`), or a short page
whose text is one of the known interstitials. Pages are never fetched in a way meant to slip past a
wall; a walled page is read from another route instead (pages.py's caller, fetch.py: the search
provider's own copy, an open-access copy, an archived copy).

The page board feeds the live page cards (web page and terminal): one card per result tried, with
its state as it changes.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import Any, Protocol
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

from .models import Document, SearchHit

# --- the same page under several addresses -------------------------------------------------------

TRACKING_PARAMS = {"fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "igshid", "ref", "ref_src",
                   "_hsenc", "_hsmi", "spm", "cmpid", "ocid", "src"}
MOBILE_PREFIXES = ("www.", "m.", "mobile.")
INDEX_PAGES = ("/index.html", "/index.htm", "/index.php", "/default.aspx")
# Other views of one MediaWiki page (Wikipedia, Fandom...): the raw wikitext, the printable page.
# simpleqa-2904 (2026-12-15) read `?action=raw` beside the article itself as two pages.
VIEW_PARAMS = {"printable", "mobileaction", "useskin", "redirect"}
VIEW_ACTIONS = {"raw", "render", "view"}


def url_key(url: str) -> str:
    """One key for one page: percent-encoding decoded, http and https alike, no `www.` or `m.`, no
    trailing slash or index page, no fragment, no tracking parameters, the rest sorted. Only for
    comparing addresses; the page is still fetched at the address found."""
    url = url.strip()
    if url.startswith("file:"):
        return url
    parts = urlsplit(url)
    host = parts.netloc.lower().rsplit("@", 1)[-1]
    if host.endswith((":80", ":443")):
        host = host.rsplit(":", 1)[0]
    for prefix in MOBILE_PREFIXES:
        if host.startswith(prefix):
            host = host[len(prefix):]
            break
    labels = host.split(".")
    if len(labels) > 3 and labels[1] in ("m", "mobile"):  # en.m.wikipedia.org is en.wikipedia.org
        host = ".".join(labels[:1] + labels[2:])
    path = unquote(parts.path)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    title = next((v for k, v in pairs if k == "title"), "")
    if title and path.lower().endswith("/index.php"):  # MediaWiki: /w/index.php?title=X is /wiki/X
        path = "/wiki/" + title.replace(" ", "_")
        pairs = [(k, v) for k, v in pairs if k != "title"]
    for index in INDEX_PAGES:
        if path.lower().endswith(index):
            path = path[: -len(index)]
    path = path.rstrip("/") or "/"
    params = sorted((k, v) for k, v in pairs
                    if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
                    and k.lower() not in VIEW_PARAMS and not (k.lower() == "action" and v.lower() in VIEW_ACTIONS))
    query = unquote(urlencode(params)) if params else ""
    return host + path + (f"?{query}" if query else "")


def fingerprint(text: str) -> str:
    """The same text served at two addresses has the same fingerprint (case, spacing and punctuation
    ignored). Only the first 4,000 characters count, so a different footer does not hide a copy."""
    words = re.sub(r"[\W_]+", " ", text.casefold()).split()
    return hashlib.md5(" ".join(words)[:4000].encode()).hexdigest()


# --- bot walls -----------------------------------------------------------------------------------

BLOCK_STATUS = {401, 403, 407, 429, 451, 503}
WALL_MAX_CHARS = 2000  # a wall is a short page; a long article that mentions "captcha" is not one
# Known interstitial pages: Cloudflare, Akamai, Imperva, PerimeterX, DataDome, AWS WAF and sites' own.
WALL_PHRASES = (
    "just a moment", "performing security verification", "checking your browser", "checking if the site connection",
    "verify you are human", "verifying you are human", "confirm you are human", "let's confirm you are human",
    "are you a robot", "not a robot", "security check required", "security verification", "attention required",
    "access denied", "access to this page has been denied", "you have been blocked", "you've been blocked",
    "request blocked", "request unsuccessful", "pardon our interruption", "enable javascript and cookies to continue",
    "please enable cookies", "unusual traffic", "ddos protection by", "complete the security check",
    "press & hold", "press and hold", "one more step", "why have i been blocked", "bot detection",
)


def wall_reason(status: int, headers: dict[str, str] | None, text: str, title: str = "") -> str:
    """Why a response is a bot wall or a refusal, or "" when it is not one."""
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    if status in BLOCK_STATUS:
        return f"HTTP {status}"
    if headers.get("cf-mitigated", "").lower() == "challenge":
        return "Cloudflare challenge"
    if headers.get("x-amzn-waf-action", "").lower() in ("challenge", "captcha"):
        return "AWS WAF challenge"
    # 202 Accepted to a page request is a challenge, not a page (degruyterbrill.com, 2026-12-15:
    # three such pages showed as failed, so the site was never counted as blocking)
    if status == 202 and len(text) <= WALL_MAX_CHARS:
        return "HTTP 202 (challenge)"
    if len(text) <= WALL_MAX_CHARS:
        head = f"{title}\n{text[:1200]}".casefold().replace("’", "'")
        for phrase in WALL_PHRASES:
            if phrase in head:
                return f"bot wall (“{phrase}”)"
    return ""


# A short page that only says it needs JavaScript is not the page (scribd.com, 2026-12-15: a
# 286-character notice was kept as a page read). Unlike a wall, a browser can read it.
JS_MAX_CHARS = 1000
JS_PHRASES = (
    "javascript is disabled", "enable javascript", "javascript is required", "requires javascript",
    "javascript must be enabled", "turn on javascript", "javascript is not enabled", "javascript to run this app",
    "browser does not support javascript", "javascript is turned off", "activate javascript",
)


def needs_javascript(text: str, title: str = "") -> bool:
    if len(text) > JS_MAX_CHARS:
        return False
    head = f"{title}\n{text}".casefold()
    return any(phrase in head for phrase in JS_PHRASES)


# --- what happened to each page ------------------------------------------------------------------

READ_STATES = {"read", "used"}
FINAL_STATES = READ_STATES | {"blocked", "duplicate", "short", "failed", "skipped", "not needed"}


@dataclass
class Card:
    """One search result tried for a sub-question, as the page cards show it."""

    url: str
    rank: int
    site: str
    title: str = ""
    state: str = "waiting"  # waiting, downloading, reading, fallback, then one of FINAL_STATES
    note: str = ""
    via: str = ""
    chars: int = 0
    preview: str = ""


@dataclass
class PageVerdict:
    """What fetching one address came to, kept for the run (fixtures and stats read it)."""

    state: str  # read, blocked, short, failed, skipped
    reason: str = ""
    via: str = ""
    status: int | None = None
    final_url: str = ""
    chars: int = 0


class PageBoard:
    """Cards per sub-question; each change sends that sub-question's grid as a "pages" event (JSON)."""

    def __init__(self, emit: Callable[[str, str], None] | None = None, enabled: bool = True):
        self._emit = emit if enabled else None
        self.grids: dict[str, dict[str, Any]] = {}
        self._by_url: dict[str, list[tuple[str, Card]]] = {}

    def start(self, grid: str, title: str, hits: list[SearchHit]) -> None:
        from .context import domain_of

        cards = [Card(url=h.url, rank=i + 1, site=domain_of(h.url), title=h.title) for i, h in enumerate(hits)]
        old = self.grids.get(grid)
        if old:  # a sub-question that reads twice (files, then the web): the new results go after
            offset = len(old["cards"])
            for card in cards:
                card.rank += offset
            cards = old["cards"] + cards
        self.grids[grid] = {"grid": grid, "title": title, "cards": cards}
        for card in cards:
            self._by_url.setdefault(card.url, []).append((grid, card))
        self._send(grid)

    def update(self, url: str, grid: str | None = None, **changes: Any) -> None:
        """Change a card (every grid holding that address, or only `grid`)."""
        touched = set()
        for g, card in self._by_url.get(url, []):
            if grid is not None and g != grid:
                continue
            if card.state in FINAL_STATES and changes.get("state") not in FINAL_STATES:
                continue  # a page shared with another grid does not go back to loading
            for name, value in changes.items():
                setattr(card, name, value)
            touched.add(g)
        for g in touched:
            self._send(g)

    def cards(self, grid: str) -> list[Card]:
        return list(self.grids.get(grid, {}).get("cards", []))

    def state(self, url: str, grid: str) -> str:
        """The state of `url`'s card in `grid` ("" when there is none)."""
        return next((card.state for g, card in self._by_url.get(url, []) if g == grid), "")

    def _send(self, grid: str) -> None:
        if self._emit is None or grid not in self.grids:
            return
        g = self.grids[grid]
        self._emit("pages", json.dumps({"grid": grid, "title": g["title"], "cards": [asdict(c) for c in g["cards"]]}))


def grid_summary(cards: list[dict] | list[Card]) -> str:
    """One line for a finished grid: "6 pages read (3 used), 2 blocked, 1 duplicate"."""
    states = Counter((c["state"] if isinstance(c, dict) else c.state) for c in cards)
    read = states["read"] + states["used"]
    parts = [f"{read} page{'s' * (read != 1)} read" + (f" ({states['used']} used)" if states["used"] else "")]
    for state in ("blocked", "duplicate", "short", "failed", "skipped", "not needed"):
        if states[state]:
            parts.append(f"{states[state]} {state}")
    return ", ".join(parts)


def preview(text: str, chars: int = 160) -> str:
    return " ".join(text.split())[:chars]


# --- reading a sub-question's pages --------------------------------------------------------------

class Fetcher(Protocol):
    async def fetch(self, ctx, url: str, title_hint: str = "") -> Document | None: ...


@dataclass
class Reading:
    """The outcome of `read_pages`: the good pages in rank order, and what happened to the rest."""

    docs: list[Document] = field(default_factory=list)
    states: dict[str, str] = field(default_factory=dict)


async def read_pages(ctx, tools: Fetcher, hits: list[SearchHit], grid: str, title: str = "",
                     on_page: Callable[[Document], None] | None = None) -> Reading:
    """Try `hits` (best first) until enough good, distinct pages are in; see the module docstring.
    `on_page` is told of each good page as it arrives (evidence.PassageScores starts on it)."""
    from .context import domain_of

    s = ctx.settings
    want = s.pages_per_subquestion
    blocked_sites: Counter = ctx.extras.setdefault("blocked_sites", Counter())
    # the slow fallbacks (another route to a walled page) are for the best-ranked results only
    ctx.extras.setdefault("fallback_ok", set()).update(h.url for h in hits[:want])
    ctx.pages.start(grid, title, hits)

    tasks: dict[asyncio.Task, tuple[int, SearchHit]] = {}
    out = Reading()
    for rank, hit in enumerate(hits):
        if blocked_sites[domain_of(hit.url)] >= s.blocked_site_limit:
            out.states[hit.url] = "skipped"
            ctx.pages.update(hit.url, grid, state="skipped", note="this site blocked earlier pages")
            continue
        tasks[asyncio.ensure_future(tools.fetch(ctx, hit.url, hit.title))] = (rank, hit)

    kept: dict[int, Document] = {}  # rank -> page
    seen: dict[str, int] = {}  # address, canonical address or text fingerprint -> rank of the page kept with it
    deadline = time.monotonic() + s.page_budget_seconds

    def take(done) -> None:
        for task in sorted(done, key=lambda t: tasks[t][0]):
            rank, hit = tasks[task]
            try:
                doc = task.result()
            except Exception:  # a fetch must not end the step
                doc = None
            verdict: PageVerdict | None = ctx.page_verdicts.get(hit.url)
            if doc is None:
                state = verdict.state if verdict and verdict.state in FINAL_STATES else "failed"
                out.states[hit.url] = state
                ctx.pages.update(hit.url, grid, state=state, note=verdict.reason if verdict else "")
                continue
            keys = [url_key(hit.url), url_key(doc.url), fingerprint(doc.text)]
            if verdict and verdict.final_url:
                keys.append(url_key(verdict.final_url))
            if doc.canonical:
                keys.append(url_key(doc.canonical))
            same = next((seen[k] for k in keys if k in seen and seen[k] in kept), None)
            if same is not None:
                ctx.stats.pages_duplicate += 1
                loser, winner = (rank, same) if same < rank else (same, rank)
                if loser == same:  # the copy that arrived first is ranked lower: the better-ranked one keeps the slot
                    del kept[same]
                    seen.update({k: rank for k, r in seen.items() if r == same})
                    for k in keys:
                        seen[k] = rank
                    kept[rank] = doc
                    if on_page is not None:
                        on_page(doc)
                    out.states[hit.url] = "read"
                    ctx.pages.update(hit.url, grid, state="read", chars=len(doc.text), preview=preview(doc.text),
                                     via=verdict.via if verdict else "")
                lost = hits[loser].url
                out.states[lost] = "duplicate"
                ctx.pages.update(lost, grid, state="duplicate", note=f"same page as {hits[winner].url}")
                continue
            for k in keys:
                seen[k] = rank
            kept[rank] = doc
            if on_page is not None:
                on_page(doc)
            out.states[hit.url] = "read"
            ctx.pages.update(hit.url, grid, state="read", chars=len(doc.text), preview=preview(doc.text),
                             via=verdict.via if verdict else "")

    def outranking() -> set[asyncio.Task]:
        """Pending pages ranked above the last of the `want` best pages kept, already downloaded and
        being turned into text (their card reads "reading")."""
        if len(kept) < want:
            return set()
        cutoff = sorted(kept)[want - 1]
        return {t for t in pending if tasks[t][0] < cutoff and ctx.pages.state(tasks[t][1].url, grid) == "reading"}

    pending = set(tasks)
    rank_wait_until: float | None = None
    while pending:
        now = time.monotonic()
        left = deadline - now
        if left <= 0 and kept:
            break
        wait_for = pending
        if len(kept) >= want:
            if rank_wait_until is None:
                rank_wait_until = now + s.page_rank_wait_seconds
            wait_for = outranking()
            left = min(left, rank_wait_until - now)
            if not wait_for or left <= 0:
                break
        done, _ = await asyncio.wait(wait_for, timeout=left if left > 0 else None,
                                     return_when=asyncio.FIRST_COMPLETED)
        pending -= done
        take(done)
    # better-ranked pages still loading are not waited for; one that has arrived by now still counts
    await asyncio.sleep(0)
    take({t for t in pending if t.done()})
    pending = {t for t in pending if not t.done()}

    for task in pending:  # results not needed: stop waiting (WebTools lets a shared download finish)
        rank, hit = tasks[task]
        task.cancel()
        out.states[hit.url] = "not needed"
        ctx.pages.update(hit.url, grid, state="not needed")
    out.docs = [kept[r] for r in sorted(kept)]
    return out


def mark_used(ctx, grid: str, passage_urls: set[str]) -> None:
    """Cards whose page gave a passage to the extractor turn from "read" to "used"."""
    for card in ctx.pages.cards(grid):
        if card.state == "read" and card.url in passage_urls:
            ctx.pages.update(card.url, grid, state="used")


def first_good(hits: list[SearchHit], pages: dict[str, Document], verdicts: dict[str, dict], want: int) -> list[Document]:
    """Offline replay of `read_pages` on saved fixtures (no timing): the first `want` good, distinct
    pages in rank order. A page missing from `pages`, or saved with a verdict other than read, gives
    its slot to the next result."""
    out: list[Document] = []
    seen: set[str] = set()
    for hit in hits:
        doc = pages.get(hit.url)
        verdict = verdicts.get(hit.url) or {}
        if doc is None or verdict.get("state", "read") != "read":
            continue
        # a page read through another route (a search provider's copy, an archive...) kept the status the
        # site refused with; its text is what was read, so only the text is checked (a run keeps it too)
        status = 200 if verdict.get("via") else verdict.get("status") or 200
        if wall_reason(status, None, doc.text, doc.title) or needs_javascript(doc.text, doc.title):
            continue  # fixtures saved before walls were recognised
        keys = {url_key(hit.url), url_key(doc.url), fingerprint(doc.text)}
        if verdict.get("final_url"):
            keys.add(url_key(verdict["final_url"]))
        if doc.canonical:
            keys.add(url_key(doc.canonical))
        if keys & seen:
            continue
        seen |= keys
        out.append(doc)
        if len(out) == want:
            break
    return out
