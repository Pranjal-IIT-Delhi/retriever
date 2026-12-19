"""Research sub-questions: search, read pages, select passages, extract and verify claims.

Sub-questions whose dependencies are finished run concurrently. Inside one sub-question,
all searches run concurrently and all pages are fetched concurrently (bounded by the
fetch and per-host limits in the settings).

Follow-up questions from the reviewer skip passages the model has already read *for a similar
question* in this run. A rephrased follow-up then reads only new text instead of paying again
for passages that already failed to answer it. A passage read for a different question is still
shown, because it may hold the answer that the earlier question did not ask for.
"""

from __future__ import annotations

import asyncio
import logging
from collections import Counter
from typing import Protocol

from rapidfuzz import fuzz

from .context import BudgetExceeded, RunContext
from .evidence import numbered_sentences, passage_key, select_passages, shown_text, source_label
from .models import (
    ClaimExtraction,
    Document,
    Finding,
    Passage,
    PlannedQuestion,
    QueryRewrite,
    SearchHit,
    SentenceExtraction,
    VerifiedClaim,
)
from .pages import mark_used, read_pages
from .planner import dependency_levels
from .prompts import EXTRACT_SENTENCES_SYSTEM, EXTRACT_SYSTEM, EXTRACT_USER, QUERY_REWRITE_SYSTEM
from .search import choose_pages, query_key
from .verify import check_quotes, check_support, claims_from_sentences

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
        waiting: Counter = ctx.extras.setdefault("fetch_waiters", Counter())
        task = inflight.get(url)
        if task is None:
            task = inflight[url] = asyncio.ensure_future(fetch_document(ctx, url, title_hint))
        waiting[url] += 1
        try:
            # shielded: a sub-question that stops waiting (pages.read_pages) does not cancel a page
            # another one is still waiting for
            return await asyncio.shield(task)
        finally:
            waiting[url] -= 1
            if waiting[url] <= 0 and not task.done():
                # nobody waits for this page any more: stop its download, its other routes and its
                # queued extraction, so the passage step gets the CPU and the connection
                task.cancel()
                if inflight.get(url) is task:
                    del inflight[url]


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
    domains = {d for c in finding.claim_ids for d in ctx.claims[c].domains}
    searched = f" (searched: {'; '.join(finding.queries)})" if finding.queries else ""
    head = f"[{finding.subquestion_id}] {finding.question}{searched}"
    if finding.status == "answered":
        gap = f"; not found: {finding.missing}" if finding.missing else ""
        return f"{head} -> {len(finding.claim_ids)} verified fact(s) from {len(domains)} source(s){gap}"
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
            light=True,
        )
        queries = [q.strip() for q in rewrite.search_queries if q.strip()][:3]
        return queries or sq.search_queries
    except BudgetExceeded:
        raise
    except Exception as exc:
        logger.info("query rewrite failed for %s (%s); using planned queries", sq.id, exc)
        return sq.search_queries


def with_question(ctx: RunContext, queries: list[str]) -> list[str]:
    """The planned queries plus the question as the user wrote it. The planner rewrites the
    question, and rewriting can drop the very words that find the page: in the 2026-12-13
    baseline, two SimpleQA answers were in the results for the question as written but not for
    the planner's queries (evals/baseline/2026-12-13/trace.md). The question was already searched
    once before planning, so the results come from the run's search cache, with no new request."""
    question = ctx.question.strip()
    if not question or query_key(question) in {query_key(q) for q in queries}:
        return queries
    return [*queries, question]


SIMILAR_QUESTION = 85  # rapidfuzz token_set_ratio


def seen_passages(ctx: RunContext) -> dict[tuple[str, int], list[str]]:
    """Passages already shown to the model in this run, with the questions they were read for."""
    return ctx.extras.setdefault("seen_passages", {})


def read_for_similar_question(ctx: RunContext, question: str) -> set[tuple[str, int]]:
    q = question.lower()
    return {
        key
        for key, questions in seen_passages(ctx).items()
        if any(fuzz.token_set_ratio(q, earlier.lower()) >= SIMILAR_QUESTION for earlier in questions)
    }


async def research_subquestion(
    ctx: RunContext, llm, tools: Tools, sq: PlannedQuestion, follow_up: bool = False, local: Tools | None = None,
    question_too: bool = False,
) -> tuple[Finding, list[VerifiedClaim]]:
    """Research one sub-question. With `local` (the user's folders), those are read first and
    the web only for what they do not answer (unless the sources are set to local only).
    `question_too`: the web search also uses the question as written (`with_question`)."""
    finding = Finding(subquestion_id=sq.id, question=sq.question)
    ctx.emit("subquestion", f"{sq.id}: {sq.question}")

    ctx.checklist.add(sq.id, sq.question, "follow-up" if follow_up else "planned")
    ctx.checklist.update(sq.id, state="searching", searches=list(sq.search_queries))
    queries = await _queries_for(ctx, llm, sq)
    finding.queries = queries
    ctx.checklist.update(sq.id, searches=list(queries))
    web_queries_for = (lambda qs: with_question(ctx, qs)) if question_too else (lambda qs: qs)
    if local is None:
        return finding, await _read_and_extract(ctx, llm, tools, sq, web_queries_for(queries), finding, follow_up, "pages")

    claims = await _read_and_extract(ctx, llm, local, sq, queries, finding, follow_up, "files")
    if ctx.settings.sources == "local":
        return finding, claims
    if claims and not finding.missing:  # the model reading the files judged them enough
        return finding, claims

    # Go to the web: for the whole sub-question if the files gave nothing, otherwise only for the
    # part they did not answer (the model's `missing`). Every search is first stripped of words
    # seen in the files (privacy.py); one with too little left is not made.
    if not claims:
        web_queries, why = ctx.web_queries(web_queries_for(queries)), "not answered by your files"
    else:
        web_queries = ctx.web_queries([finding.missing]) or ctx.web_queries(queries)
        why = f"your files do not say: {finding.missing}"
    if not web_queries:
        ctx.emit("read", f"{sq.id}: {why}; no web search, as each one would carry words from your files")
        if not claims:
            finding.note = "not in your files; a web search would have carried words from them"
        return finding, claims
    ctx.emit("read", f"{sq.id}: {why}; searching the web for: {'; '.join(web_queries)}")
    web = Finding(subquestion_id=sq.id, question=sq.question)
    web_claims = await _read_and_extract(ctx, llm, tools, sq, web_queries, web, follow_up, "pages")
    finding.queries += [q for q in web_queries if q not in finding.queries]
    finding.pages_read += web.pages_read
    finding.missing = web.missing
    if not claims:
        finding.status, finding.note = web.status, web.note
    return finding, claims + web_claims


MAX_GAP_WORDS = 12


async def _read_and_extract(
    ctx: RunContext,
    llm,
    tools: Tools,
    sq: PlannedQuestion,
    queries: list[str],
    finding: Finding,
    follow_up: bool,
    what: str,
) -> list[VerifiedClaim]:
    """Search, read, select passages, extract and verify claims; records the outcome in `finding`."""
    s = ctx.settings
    hit_lists = await asyncio.gather(*(tools.search(ctx, q) for q in queries))
    focus = " ".join([sq.question, *queries])
    model_query = sq.question if s.rerank_query == "question" else focus  # what the cross-encoder scores against
    hits = await choose_pages(ctx, model_query, list(hit_lists))
    if not hits:
        finding.status, finding.note = "no_pages", f"no matching {what}" if what == "files" else "search returned nothing"
        return []

    reading = await read_pages(ctx, tools, hits, grid=sq.id, title=sq.question)
    docs = {d.url: d for d in reading.docs}
    finding.pages_read = list(docs)
    ctx.emit("read", f"{sq.id}: read {len(docs)} of {len(hits)} {what}")
    if docs:
        ctx.checklist.update(sq.id, state="reading")
    if not docs:
        finding.status, finding.note = "no_pages", f"no {what[:-1]} could be read"
        return []

    exclude = read_for_similar_question(ctx, sq.question) if follow_up else None
    with ctx.timed("passages", pages=len(docs)) as t:
        passages = await select_passages(focus, list(docs.values()), s, exclude=exclude, rerank_query=model_query)
        t["passages"] = len(passages)
    if not passages:
        finding.status = "no_evidence"
        finding.note = "only passages already read for a similar question" if exclude else f"{what} had no relevant passages"
        return []
    mark_used(ctx, sq.id, {p.url for p in passages})
    seen = seen_passages(ctx)
    for p in passages:
        seen.setdefault(passage_key(p), []).append(sq.question)

    quoted, extracted, missing = await _extract(ctx, llm, sq, passages, docs)
    finding.missing = " ".join(missing.split()[:MAX_GAP_WORDS])
    supported = await check_support(ctx, llm, quoted)
    ctx.emit("verified", f"{sq.id}: {len(supported)} of {extracted} claims verified")
    if not supported:
        finding.status = "no_verified_claims"
        finding.note = "no extracted claim matched its source" if extracted else f"{what} did not answer it"
    return supported


async def _extract(
    ctx: RunContext, llm, sq: PlannedQuestion, passages: list[Passage], docs: dict[str, Document]
) -> tuple[list[tuple[VerifiedClaim, str]], int, str]:
    """Ask the model for claims; keep those whose quotes are found.

    Returns (kept, number extracted, what the passages did not answer)."""
    by_sentence = ctx.settings.extraction_citations == "sentence"
    if by_sentence:
        passages_text = "\n\n".join(f"[{p.id}] {source_label(p)}\n{shown_text(p, numbered_sentences(p))}" for p in passages)
    else:
        passages_text = "\n\n".join(f"[{p.id}] {source_label(p)}\n{shown_text(p)}" for p in passages)
    extraction = await llm.structured(
        ctx,
        system=(EXTRACT_SENTENCES_SYSTEM if by_sentence else EXTRACT_SYSTEM).format(max_claims=MAX_CLAIMS_PER_SUBQUESTION),
        user=EXTRACT_USER.format(question=ctx.question, subquestion=sq.question, passages=passages_text),
        schema=SentenceExtraction if by_sentence else ClaimExtraction,
        max_tokens=1200 if by_sentence else 2000,
        light=True,
    )
    extracted = extraction.claims[:MAX_CLAIMS_PER_SUBQUESTION]
    ctx.stats.claims_extracted += len(extracted)
    if by_sentence:
        quoted = claims_from_sentences(ctx, extracted, passages, docs, sq.id)
    else:
        quoted = check_quotes(ctx, extracted, passages, docs, sq.id)
    return quoted, len(extracted), extraction.missing.strip()


def _register(ctx: RunContext, finding: Finding, claims: list[VerifiedClaim]) -> None:
    for claim in claims:
        registered = ctx.add_claim(claim)
        if registered.id not in finding.claim_ids:
            finding.claim_ids.append(registered.id)
    ctx.stats.claims_verified = len(ctx.claims)


async def _safe_research(
    ctx: RunContext, llm, tools: Tools, sq: PlannedQuestion, follow_up: bool = False, local: Tools | None = None,
    question_too: bool = False,
) -> tuple[Finding, list[VerifiedClaim]]:
    try:
        return await research_subquestion(ctx, llm, tools, sq, follow_up, local, question_too)
    except BudgetExceeded as exc:
        return Finding(subquestion_id=sq.id, question=sq.question, status="error", note=str(exc)), []
    except Exception as exc:  # one failing sub-question must not sink the run
        logger.exception("sub-question %s failed", sq.id)
        note = f"{type(exc).__name__}: {exc}"
        return Finding(subquestion_id=sq.id, question=sq.question, status="error", note=note), []


async def run_questions(
    ctx: RunContext,
    llm,
    tools: Tools,
    questions: list[PlannedQuestion],
    follow_up: bool = False,
    local: Tools | None = None,
    question_too: bool = False,
) -> list[Finding]:
    """Run sub-questions level by level; each level runs in parallel.

    `follow_up` marks the reviewer's follow-up questions: they skip passages already read for a
    similar question. `question_too` (the planned sub-questions) also searches the web for the
    question as written.

    Claims are registered after each level, in plan order, so claim ids (and therefore
    citation numbers) do not depend on which request happened to finish first.
    """
    results: list[Finding] = []
    for level in dependency_levels(questions, already_done=set(ctx.findings)):
        outcomes = await asyncio.gather(
            *(_safe_research(ctx, llm, tools, sq, follow_up, local, question_too) for sq in level)
        )
        for finding, claims in outcomes:
            _register(ctx, finding, claims)
            ctx.findings[finding.subquestion_id] = finding
            ctx.checklist.finish_research(finding)
            ctx.ledger.append(ledger_line(finding, ctx))
            results.append(finding)
    return results
