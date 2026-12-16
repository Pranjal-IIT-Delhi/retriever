"""Per-run state.

Every research run gets its own `RunContext`: budget, caches, verified claims and
statistics. Nothing is shared between runs, so an interactive session can answer
any number of questions without one run's usage leaking into the next.
"""

from __future__ import annotations

import asyncio
import re
import time
from collections import defaultdict
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from urllib.parse import unquote, urlsplit

import httpx
from rapidfuzz import fuzz

from .config import Settings
from .models import Document, Finding, RunStats, SearchHit, SourceRef, VerifiedClaim
from .privacy import web_safe, words_of

EventHandler = Callable[[str, str], None]

# Wikimedia refuses browser-like User-Agents from programs (its robot policy, https://w.wiki/4wJS,
# treats bot traffic under a browser's name as malicious): its sites are told plainly what is asking
# and how to reach whoever runs it.
WIKIMEDIA_SITES = ("wikipedia.org", "wikidata.org", "wikimedia.org", "wiktionary.org", "wikisource.org",
                   "wikibooks.org", "wikiquote.org", "wikinews.org", "wikiversity.org", "wikivoyage.org",
                   "mediawiki.org")
PROJECT_URL = "https://github.com/Pranjal-IIT-Delhi/retriever"


def is_wikimedia(url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    return any(host == site or host.endswith("." + site) for site in WIKIMEDIA_SITES)


def wikimedia_user_agent(settings: Settings) -> str:
    """`retriever-bot/0.2.0 (you@example.org; https://github.com/...) httpx/0.28.1`: the format the
    Wikimedia User-Agent policy asks for (https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy):
    name/version with "bot" in it, a way to reach whoever runs it (`wikimedia_contact`, first), the
    program's page, library/version. Wikimedia rate-limits by tier (https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits):
    10 API requests a minute without identification, 200 with a compliant User-Agent. The project's
    page is shared by everyone who runs retriever, so the operator's own contact is what identifies a run."""
    from . import __version__

    contact = "; ".join(c for c in (settings.wikimedia_contact.strip(), PROJECT_URL) if c)
    return f"retriever-bot/{__version__} ({contact}) httpx/{httpx.__version__}"


class BudgetExceeded(RuntimeError):
    """Raised when a run has used up its model-call or token budget."""


RESEARCH_TOKEN_SHARE = 0.75  # the rest of the token budget is kept for writing and checking the answer


@dataclass
class Budget:
    max_llm_calls: int
    reserved_for_answer: int = 3  # writing (with one retry) and checking the answer
    llm_calls: int = 0
    max_tokens: int = 0  # 0: no token limit
    tokens: int = 0  # prompt and reply tokens used so far, as the server reports them

    def charge(self, *, reserved: bool = False) -> None:
        """Count one model call. Research steps cannot use the calls, or the share of the token budget,
        reserved for writing the answer. Checked before each call: the call that crosses a limit runs."""
        limit = self.max_llm_calls if reserved else self.max_llm_calls - self.reserved_for_answer
        if self.llm_calls >= limit:
            raise BudgetExceeded(f"model-call budget used up ({self.llm_calls}/{self.max_llm_calls})")
        if self.max_tokens:
            token_limit = self.max_tokens if reserved else int(self.max_tokens * RESEARCH_TOKEN_SHARE)
            if self.tokens >= token_limit:
                raise BudgetExceeded(f"token budget used up ({self.tokens:,}/{self.max_tokens:,})")
        self.llm_calls += 1

    @property
    def research_calls_left(self) -> int:
        return max(0, self.max_llm_calls - self.reserved_for_answer - self.llm_calls)


_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")
_NEGATIONS = {"not", "no", "never", "none", "without", "cannot", "isn't", "wasn't", "doesn't", "don't", "didn't"}


def same_fact(a: str, b: str, threshold: float = 90) -> bool:
    """True when two claim sentences state the same fact in nearly the same words.

    Conservative on purpose: claims with different numbers, or where only one is negated,
    are never merged, because those differences are exactly what a reader needs to see.
    """
    a_low, b_low = a.lower(), b.lower()
    if _NUMBER_RE.findall(a_low) != _NUMBER_RE.findall(b_low):
        return False
    if bool(_NEGATIONS & set(re.findall(r"[\w']+", a_low))) != bool(_NEGATIONS & set(re.findall(r"[\w']+", b_low))):
        return False
    return fuzz.token_sort_ratio(a_low, b_low) >= threshold


def domain_of(url: str) -> str:
    """The site of a web page; for a local file, its file name (each file is its own source)."""
    if url.startswith("file:"):
        return unquote(urlsplit(url).path.rsplit("/", 1)[-1])
    host = urlsplit(url).netloc.lower()
    return host.removeprefix("www.")


@dataclass
class RunContext:
    settings: Settings
    question: str
    today: str = field(default_factory=lambda: date.today().isoformat())
    on_event: EventHandler | None = None
    http: httpx.AsyncClient | None = None

    budget: Budget = field(init=False)
    stats: RunStats = field(default_factory=RunStats)
    search_cache: dict[str, list[SearchHit]] = field(default_factory=dict)
    fetch_cache: dict[str, Document | None] = field(default_factory=dict)
    claims: dict[str, VerifiedClaim] = field(default_factory=dict)
    findings: dict[str, Finding] = field(default_factory=dict)
    ledger: list[str] = field(default_factory=list)
    extras: dict[str, Any] = field(default_factory=dict)
    # Search providers' failures in a row during this run (a success resets it): one that keeps
    # failing, such as a key whose quota ran out, no longer counts as working (see search.py)
    provider_failures: dict[str, int] = field(default_factory=dict)
    # Words seen in the user's files during this run, and the words the user typed: web searches
    # may not carry the first unless they are also in the second (see privacy.py).
    private_words: set[str] = field(default_factory=set)
    user_words: set[str] = field(init=False)

    def __post_init__(self) -> None:
        from .checklist import Checklist

        self.checklist = Checklist(self.emit)
        from .pages import PageBoard

        self.pages = PageBoard(self.emit, enabled=self.settings.page_grid == "on")
        self.page_verdicts: dict[str, Any] = {}  # address -> pages.PageVerdict
        self.user_words = words_of(self.question)
        self.budget = Budget(max_llm_calls=self.settings.max_llm_calls, max_tokens=self.settings.max_run_tokens)
        self.started_at = time.monotonic()
        self.llm_slots = asyncio.Semaphore(self.settings.llm_concurrency)
        self.fetch_slots = asyncio.Semaphore(self.settings.fetch_concurrency)
        self.wikimedia_slots = asyncio.Semaphore(self.settings.wikimedia_concurrency)
        self._host_slots: dict[str, asyncio.Semaphore] = defaultdict(
            lambda: asyncio.Semaphore(self.settings.per_host_concurrency)
        )

    def record(self, step: str, seconds: float, started: float | None = None, **fields: Any) -> None:
        """Add one timed step to the run's stats (`timings`): what ran, when, for how long."""
        begun = (time.monotonic() - seconds) if started is None else started
        entry = {"step": step, "start": round(begun - self.started_at, 3), "seconds": round(seconds, 3), **fields}
        self.stats.timings.append(entry)

    @contextmanager
    def timed(self, step: str, **fields: Any) -> Iterator[dict]:
        """Time a block as one step. The block may add fields (an `outcome`, a count) to the yielded
        dict; an exception leaving the block is recorded as the outcome and raised again."""
        extra: dict = dict(fields)
        begun = time.monotonic()
        try:
            yield extra
        except BaseException as exc:
            extra.setdefault("outcome", type(exc).__name__)
            raise
        finally:
            self.record(step, time.monotonic() - begun, started=begun, **extra)

    def host_slot(self, url: str) -> asyncio.Semaphore:
        return self._host_slots[domain_of(url)]

    def saw_file_text(self, *texts: str) -> None:
        """Record text from the user's files that a model may have read."""
        for text in texts:
            self.private_words |= words_of(text)

    def web_queries(self, queries: list[str]) -> list[str]:
        """The searches that may go to the web: with `file_privacy` strict, without words seen in
        the user's files (unless the user typed them); a search with too little left is dropped."""
        if self.settings.file_privacy == "off" or not self.private_words:
            out = [q.strip() for q in queries]
        else:
            out = [web_safe(q, self.user_words, self.private_words) for q in queries]
        return list(dict.fromkeys(q for q in out if q))

    def emit(self, kind: str, message: str) -> None:
        if self.on_event:
            self.on_event(kind, message)

    def add_claim(self, claim: VerifiedClaim) -> VerifiedClaim:
        """Register a verified claim and give it a stable id (C1, C2, ...).

        A claim that repeats a fact already registered is not added again: its source is
        attached to the existing claim instead. One fact with several sources keeps the
        prompts for the reviewer and the writer short, and shows the reader how many sites agree.
        """
        # Every repeat is counted as merged: it was verified, so the eval's verified ratio must
        # not read it as lost (two claims from one quote once showed as 1 of 2 verified).
        for existing in self.claims.values():
            if existing.url == claim.url and existing.quote == claim.quote:
                self.stats.claims_merged += 1
                return existing
        for existing in self.claims.values():
            if same_fact(existing.claim, claim.claim):
                if claim.url != existing.url and all(ref.url != claim.url for ref in existing.also):
                    existing.also.append(
                        SourceRef(
                            quote=claim.quote, url=claim.url, title=claim.title, domain=claim.domain,
                            page=claim.page, line=claim.line, row_sentence=claim.row_sentence,
                        )
                    )
                self.stats.claims_merged += 1
                return existing
        claim.id = f"C{len(self.claims) + 1}"
        self.claims[claim.id] = claim
        return claim
