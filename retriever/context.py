"""Per-run state.

Every research run gets its own `RunContext`: budget, caches, verified claims and
statistics. Nothing is shared between runs, so an interactive session can answer
any number of questions without one run's usage leaking into the next.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from urllib.parse import urlsplit

import httpx

from .config import Settings
from .models import Document, Finding, RunStats, SearchHit, VerifiedClaim

EventHandler = Callable[[str, str], None]


class BudgetExceeded(RuntimeError):
    """Raised when a run has used up its model-call budget."""


@dataclass
class Budget:
    max_llm_calls: int
    reserved_for_answer: int = 2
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


def domain_of(url: str) -> str:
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
        """Register a verified claim and give it a stable id (C1, C2, ...)."""
        for existing in self.claims.values():
            if existing.url == claim.url and existing.quote == claim.quote:
                return existing
        claim.id = f"C{len(self.claims) + 1}"
        self.claims[claim.id] = claim
        return claim
