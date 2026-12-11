"""Research sub-questions: search, read pages, select passages, extract and verify claims.

Sub-questions whose dependencies are finished run concurrently. Inside one sub-question,
all searches run concurrently and all pages are fetched concurrently (bounded by the
fetch and per-host limits in the settings).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Protocol

from .context import BudgetExceeded, RunContext
from .evidence import select_passages
from .models import ClaimExtraction, Document, Finding, PlannedQuestion, QueryRewrite, SearchHit, VerifiedClaim
from .planner import dependency_levels
from .prompts import EXTRACT_SYSTEM, EXTRACT_USER, QUERY_REWRITE_SYSTEM
from .search import merge_results
from .verify import check_quotes, check_support

logger = logging.getLogger("retriever.executor")

MAX_CLAIMS_PER_SUBQUESTION = 8


class Tools(Protocol):
    async def search(self, ctx: RunContext, query: str, limit: int | None = None) -> list[SearchHit]: ...
    async def fetch(self, ctx: RunContext, url: str, title_hint: str = "") -> Document | None: ...


class WebTools:
    """The real tools: live web search and page fetching."""

    async def search(self, ctx: RunContext, query: str, limit: int | None = None) -> list[SearchHit]:
        from .search import web_search

        return await web_search(ctx, query, limit)

    async def fetch(self, ctx: RunContext, url: str, title_hint: str = "") -> Document | None:
        from .fetch import fetch_document

        inflight: dict[str, asyncio.Task] = ctx.extras.setdefault("inflight_fetches", {})
        if url not in inflight:
            inflight[url] = asyncio.ensure_future(fetch_document(ctx, url, title_hint))
        return await inflight[url]


def facts_for(ctx: RunContext, subquestion_ids: list[str]) -> str:
    lines = []
    for sid in subquestion_ids:
        finding = ctx.findings.get(sid)
        if not finding:
            continue
        for cid in finding.claim_ids:
            lines.append(f"- {ctx.claims[cid].claim}")
    return "\n".join(lines)


def ledger_line(finding: Finding, ctx: RunContext) -> str:
    domains = {ctx.claims[c].domain for c in finding.claim_ids}
    head = f"[{finding.subquestion_id}] {finding.question}"
    if finding.status == "answered":
        return f"{head} -> {len(finding.claim_ids)} verified fact(s) from {len(domains)} site(s)"
    return f"{head} -> {finding.status.replace('_', ' ')}{': ' + finding.note if finding.note else ''}"


async def _queries_for(ctx: RunContext, llm, sq: PlannedQuestion) -> list[str]:
    known = facts_for(ctx, sq.depends_on)
    if not known:
        return sq.search_queries
    try:
        rewrite = await llm.structured(
            ctx,
            system=QUERY_REWRITE_SYSTEM.format(today=ctx.today),
            user=f"SUB-QUESTION: {sq.question}\n\nFACTS ALREADY FOUND:\n{known}\n\nCURRENT QUERIES: {sq.search_queries}",
            schema=QueryRewrite,
            max_tokens=300,
        )
        queries = [q.strip() for q in rewrite.search_queries if q.strip()][:3]
        return queries or sq.search_queries
    except BudgetExceeded:
        raise
    except Exception as exc:
        logger.info("query rewrite failed for %s (%s); using planned queries", sq.id, exc)
        return sq.search_queries


async def research_subquestion(
    ctx: RunContext, llm, tools: Tools, sq: PlannedQuestion
) -> tuple[Finding, list[VerifiedClaim]]:
    s = ctx.settings
    finding = Finding(subquestion_id=sq.id, question=sq.question)
    ctx.emit("subquestion", f"{sq.id}: {sq.question}")

    queries = await _queries_for(ctx, llm, sq)
    finding.queries = queries
    hit_lists = await asyncio.gather(*(tools.search(ctx, q) for q in queries))
    hits = merge_results(list(hit_lists), s, limit=s.pages_per_subquestion)
    if not hits:
        finding.status, finding.note = "no_pages", "search returned nothing"
        return finding, []

    docs_list = await asyncio.gather(*(tools.fetch(ctx, h.url, h.title) for h in hits))
    docs = {d.url: d for d in docs_list if d is not None}
    finding.pages_read = list(docs)
    ctx.emit("read", f"{sq.id}: read {len(docs)} of {len(hits)} pages")
    if not docs:
        finding.status, finding.note = "no_pages", "no page could be read"
        return finding, []

    focus = " ".join([sq.question, *queries])
    passages = await select_passages(focus, list(docs.values()), s)
    if not passages:
        finding.status, finding.note = "no_evidence", "pages had no relevant passages"
        return finding, []

    passages_text = "\n\n".join(f"[{p.id}] (from {p.title or p.url})\n{p.text}" for p in passages)
    extraction = await llm.structured(
        ctx,
        system=EXTRACT_SYSTEM.format(max_claims=MAX_CLAIMS_PER_SUBQUESTION),
        user=EXTRACT_USER.format(question=ctx.question, subquestion=sq.question, passages=passages_text),
        schema=ClaimExtraction,
        max_tokens=2000,
    )
    extracted = extraction.claims[:MAX_CLAIMS_PER_SUBQUESTION]
    ctx.stats.claims_extracted += len(extracted)

    quoted = check_quotes(ctx, extracted, passages, docs, sq.id)
    supported = await check_support(ctx, llm, quoted)
    ctx.emit("verified", f"{sq.id}: {len(supported)} of {len(extracted)} claims verified")
    if not supported:
        finding.status = "no_verified_claims"
        finding.note = "no extracted claim matched its source" if extracted else "pages did not answer it"
    return finding, supported


def _register(ctx: RunContext, finding: Finding, claims: list[VerifiedClaim]) -> None:
    for claim in claims:
        registered = ctx.add_claim(claim)
        if registered.id not in finding.claim_ids:
            finding.claim_ids.append(registered.id)
    ctx.stats.claims_verified = len(ctx.claims)


async def _safe_research(
    ctx: RunContext, llm, tools: Tools, sq: PlannedQuestion
) -> tuple[Finding, list[VerifiedClaim]]:
    try:
        return await research_subquestion(ctx, llm, tools, sq)
    except BudgetExceeded as exc:
        return Finding(subquestion_id=sq.id, question=sq.question, status="error", note=str(exc)), []
    except Exception as exc:  # one failing sub-question must not sink the run
        logger.exception("sub-question %s failed", sq.id)
        note = f"{type(exc).__name__}: {exc}"
        return Finding(subquestion_id=sq.id, question=sq.question, status="error", note=note), []


async def run_questions(ctx: RunContext, llm, tools: Tools, questions: list[PlannedQuestion]) -> list[Finding]:
    """Run sub-questions level by level; each level runs in parallel.

    Claims are registered after each level, in plan order, so claim ids (and therefore
    citation numbers) do not depend on which request happened to finish first.
    """
    results: list[Finding] = []
    for level in dependency_levels(questions, already_done=set(ctx.findings)):
        outcomes = await asyncio.gather(*(_safe_research(ctx, llm, tools, sq) for sq in level))
        for finding, claims in outcomes:
            _register(ctx, finding, claims)
            ctx.findings[finding.subquestion_id] = finding
            ctx.ledger.append(ledger_line(finding, ctx))
            results.append(finding)
    return results
