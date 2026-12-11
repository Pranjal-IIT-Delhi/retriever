"""Per-run state.

Every research run gets its own `RunContext`: budget, caches, verified claims and
statistics. Nothing is shared between runs, so an interactive session can answer
any number of questions without one run's usage leaking into the next.
"""

from __future__ import annotations

import asyncio
import re
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from urllib.parse import unquote, urlsplit

import httpx
from rapidfuzz import fuzz

from .config import Settings
from .models import Document, Finding, RunStats, SearchHit, SourceRef, VerifiedClaim

EventHandler = Callable[[str, str], None]


class BudgetExceeded(RuntimeError):
    """Raised when a run has used up its model-call budget."""


@dataclass
class Budget:
    max_llm_calls: int
    reserved_for_answer: int = 3  # writing (with one retry) and checking the answer
    llm_calls: int = 0

    def charge(self, *, reserved: bool = False) -> None:
        """Count one model call. Research steps cannot use the calls reserved for writing the answer."""
        limit = self.max_llm_calls if reserved else self.max_llm_calls - self.reserved_for_answer
        if self.llm_calls >= limit:
            raise BudgetExceeded(f"model-call budget used up ({self.llm_calls}/{self.max_llm_calls})")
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

    def __post_init__(self) -> None:
        self.budget = Budget(max_llm_calls=self.settings.max_llm_calls)
        self.llm_slots = asyncio.Semaphore(self.settings.llm_concurrency)
        self.fetch_slots = asyncio.Semaphore(self.settings.fetch_concurrency)
        self._host_slots: dict[str, asyncio.Semaphore] = defaultdict(
            lambda: asyncio.Semaphore(self.settings.per_host_concurrency)
        )

    def host_slot(self, url: str) -> asyncio.Semaphore:
        return self._host_slots[domain_of(url)]

    def emit(self, kind: str, message: str) -> None:
        if self.on_event:
            self.on_event(kind, message)

    def add_claim(self, claim: VerifiedClaim) -> VerifiedClaim:
        """Register a verified claim and give it a stable id (C1, C2, ...).

        A claim that repeats a fact already registered is not added again: its source is
        attached to the existing claim instead. One fact with several sources keeps the
        prompts for the reviewer and the writer short, and shows the reader how many sites agree.
        """
        for existing in self.claims.values():
            if existing.url == claim.url and existing.quote == claim.quote:
                return existing
        for existing in self.claims.values():
            if same_fact(existing.claim, claim.claim):
                if claim.url != existing.url and all(ref.url != claim.url for ref in existing.also):
                    existing.also.append(
                        SourceRef(
                            quote=claim.quote, url=claim.url, title=claim.title, domain=claim.domain,
                            page=claim.page, line=claim.line,
                        )
                    )
                    self.stats.claims_merged += 1
                return existing
        claim.id = f"C{len(self.claims) + 1}"
        self.claims[claim.id] = claim
        return claim
