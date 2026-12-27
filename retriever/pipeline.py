"""The research run, end to end.

    scout -> plan -> (ask the user, if the planner needs clarification)
          -> subject check (Wikidata) -> assumption check (researched first; HHEM)
          -> research sub-questions in parallel -> review -> follow-ups ... -> write -> check
          -> single-source note -> render (with the fixed notices of trust.py on top)

With folders added (`retriever add`), each sub-question reads the user's files first and the
web only for what they do not answer (`RETRIEVER_SOURCES`).

Rounds mode (the default since 2026-12-18; `RETRIEVER_MODE=plan` runs the path above) replaces
plan, extraction, review and writing with one model call a round (rounds.py):

    discovery (code) -> round: quotes, answer, assumption, follow-ups (one call) -> quote check
          -> follow-ups: discovery and the next round ... -> assumption check (HHEM on the passages)
          -> answer check -> single-source note -> render

A follow-up question in a conversation (conversation.py, `follow_ups`) first goes through one small
call that rewrites it to stand alone and decides: search (the run above, with the conversation's
best facts and its recent pages carried in), or rework / answered (the answer written from facts
already verified, checked as any answer, no search).

`RETRIEVER_MOCK_LLM=true` (search only) runs round 1's discovery and extraction and stops there:
no model is looked for or called, and the report lists the passages found (rounds.search_only).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

import httpx

from . import checks
from .config import Settings, load_settings
from .context import BudgetExceeded, EventHandler, RunContext
from .conversation import Conversation, Decision, decide, rank_facts
from .endpoint import Endpoint, resolve_endpoint
from .executor import Tools, WebTools, run_questions
from .fallback import run_fallback
from .fetch import close_browser
from .framework import SHORT_ANSWER_TYPES, classify, run_framework, slots_for
from .grounding import check_answer, statements
from .llm import OpenAICompatibleLLM
from .local import LocalTools, is_local_server
from .models import Plan, PlannedQuestion, Report
from .planner import make_plan
from .privacy import words_of
from .render import render_markdown, render_passages
from .reviewer import review
from .rounds import cite_verified, passage_claims, run_rounds, search_only
from .trust import (
    AssumptionCheck,
    KnowledgeBase,
    SubjectCheck,
    Wikidata,
    answer_sites,
    assumed_from_sources,
    assumption_notice,
    check_assumption,
    check_subject,
    cite_other_sites,
    single_source_prefix,
    subject_notice,
    subject_question,
)
from .writer import NO_DIRECT_ANSWER, write_answer

logger = logging.getLogger("retriever.pipeline")

AskUser = Callable[[str], Awaitable[str]]


class NoFolders(RuntimeError):
    """Local-only research was asked for, but no folder has been added."""


class ResearchPipeline:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        llm=None,
        tools: Tools | None = None,
        on_event: EventHandler | None = None,
        ask_user: AskUser | None = None,
        local: Tools | None = None,
        knowledge: KnowledgeBase | None = None,
        fallback_ask=None,
    ):
        self.settings = settings or load_settings()
        self.llm = llm  # resolved on first run when not given
        self.endpoint: Endpoint | None = None
        self.tools = tools or WebTools()
        self.local = local  # the user's folders; created from the settings when not given
        self.on_event = on_event
        self.ask_user = ask_user
        self.knowledge = knowledge or Wikidata()
        self.fallback_ask = fallback_ask  # the fallback model's call (fallback.py); from the settings when not given

    async def close(self) -> None:
        """Close the model connection (from the loop it was used in); the next question opens a new one."""
        if isinstance(self.llm, OpenAICompatibleLLM):
            await self.llm.close()

    async def ensure_model(self, http: httpx.AsyncClient) -> None:
        """Find the model server and model (raises NoModelServer with setup help)."""
        if self.llm is None:
            self.endpoint = await resolve_endpoint(self.settings, http)
            ep = self.endpoint
            self.llm = OpenAICompatibleLLM(self.settings, base_url=ep.base_url, model=ep.model, api_key=ep.api_key,
                                           server_name=ep.source)
            await self.llm.check_format()  # once for each model; read from the settings after that

    async def run(self, question: str, conversation: Conversation | None = None) -> Report:
        """Research `question`. With a `conversation` that has turns, it is a follow-up
        (conversation.py); the finished turn is added to the conversation either way."""
        from .extract import check_not_importing_main

        check_not_importing_main()  # a script without a main guard, re-imported by an extraction worker
        from .searxng import warm

        warm(self.settings)  # the local SearXNG, if ticked and not up yet, starts while the run begins
        if self.settings.engine_check == "solve":
            checks.begin_run()
        started = time.monotonic()
        ctx = RunContext(settings=self.settings, question=question.strip(), on_event=self.on_event)
        typed = ctx.question
        talking = conversation is not None and self.settings.follow_ups and not self.settings.mock_llm
        headers = {"User-Agent": self.settings.user_agent}
        async with httpx.AsyncClient(headers=headers, follow_redirects=True) as http:
            ctx.http = http
            if self.settings.mock_llm:
                return await self._search_only(ctx, started)
            await self.ensure_model(http)
            if self.endpoint:
                ctx.emit("stage", f"Model: {self.endpoint.model} ({self.endpoint.source})")
            subject: SubjectCheck | None = None
            assumption: AssumptionCheck | None = None
            draft = None
            plan = None
            decision: Decision | None = None
            try:
                if talking and conversation.turns:
                    decision = await decide(ctx, self.llm, conversation, typed)
                    draft = await self._follow_up(ctx, conversation, decision)
                if decision is not None and decision.action != "search":
                    pass  # answered from facts already verified: no search
                elif self.settings.mode == "rounds":
                    local = await self._prepare_local(ctx)
                    draft, assumption = await self._rounds(ctx, local, conversation.earlier_pages() if talking else None)
                else:
                    local = await self._prepare_local(ctx)
                    plan = await self._framework(ctx, local) if self.settings.mode == "framework" else None
                    if plan is None:
                        plan, subject = await self._plan(ctx, local)
                        assumption = await self._check_assumption(ctx, plan, local)
                        # the question is researched either way: its own pages often confirm what it
                        # assumes (simpleqa-2904: the assumption's search found nothing, while the
                        # Deputy Speakers table on Wikipedia lists the 13th); then the assumption is
                        # judged again against every verified fact
                        await self._research(ctx, plan, local)
                        if assumption is not None and not assumption.confirmed:
                            assumption = await self._recheck_assumption(ctx, assumption)
                    if assumption is None or assumption.confirmed:
                        draft = await self._write_and_check(ctx, plan)
                if subject is not None:
                    await assumed_from_sources(ctx, self.knowledge, subject, draft.tldr.claims if draft else [])
                    ctx.stats.subject_check = subject.status
            finally:
                ctx.checklist.close()
                for task in ctx.extras.get("inflight_fetches", {}).values():
                    task.cancel()  # pages still loading that no step waited for
                await close_browser(ctx)

        notices = [n for n in (assumption_notice(assumption), subject_notice(subject, draft is not None)) if n]
        if not notices:  # a premise that does not hold, or a subject not found, is said, never answered from memory
            ctx.extras["external"] = await run_fallback(ctx, draft, self.fallback_ask)
        ctx.stats.seconds = time.monotonic() - started
        findings = list(ctx.findings.values())
        sites = ctx.extras.get("more_sites", [])
        remarks = ctx.extras.get("remarks", [])
        conflicts = ctx.extras.get("conflicts", [])
        external = ctx.extras.get("external", [])
        note = follow_up_note(decision, typed)
        markdown = render_markdown(typed, draft, ctx.claims, findings, ctx.stats, notices=notices,
                                   more_sites=sites, remarks=remarks, conflicts=conflicts, external=external,
                                   follow_up=note)
        report = Report(
            question=typed,
            markdown=markdown,
            draft=draft,
            plan=plan,
            findings=findings,
            claims=list(ctx.claims.values()),
            stats=ctx.stats,
            checklist=ctx.checklist.items,
            notices=notices,
            more_sites=sites,
            remarks=remarks,
            conflicts=conflicts,
            external=external,
            asked=ctx.question,
            follow_up=note,
        )
        if talking:
            conversation.record(typed, report, asked=ctx.question, action=decision.action if decision else "first",
                                read=ctx.extras.get("pages_read", {}), summary=decision.summary if decision else None,
                                settings=self.settings)
        return report

    async def _follow_up(self, ctx: RunContext, conversation: Conversation, decision: Decision):
        """After the follow-up call: a rework or answered turn's answer, cited from the facts it was
        shown and checked as any answer; None to search, with the question rewritten and, in rounds
        mode, the conversation's facts that rank highest against it carried in. An answer that cites
        none of the facts shown searches after all."""
        from .privacy import words_of

        s = self.settings
        ctx.user_words = words_of(ctx.question) | conversation.user_words  # only words the user typed go to the web
        ctx.emit("stage", f"Follow-up ({decision.action}): {decision.question}")
        ctx.question = decision.question
        if decision.action != "search":
            ids = {f"C{n}": ctx.add_claim(c.model_copy(deep=True)).id for n, c in enumerate(decision.facts, 1)}
            draft, dropped = (cite_verified(decision.answer, ids, set(ctx.claims)) if decision.answer is not None
                              else (None, 0))
            if draft is not None and statements(draft):
                ctx.stats.facts_carried = len(ctx.claims)
                ctx.checklist.add("check", "Check each statement against its quotes", "checking")
                draft = await self._check(ctx, draft)
                ctx.stats.statements_checked += dropped
                ctx.stats.statements_removed += dropped
                return draft
            ctx.claims.clear()
            ctx.emit("stage", "That answer cited no verified fact: searching instead")
            decision.action = "search"
        if s.mode == "rounds" and s.carried_facts:
            for claim in await rank_facts(decision.question, conversation.facts, s, s.carried_facts):
                ctx.add_claim(claim.model_copy(deep=True))
            ctx.stats.facts_carried = len(ctx.claims)
        return None

    async def _search_only(self, ctx: RunContext, started: float) -> Report:
        """`mock_llm`: discovery and extraction only; the model is never looked for or called."""
        ctx.emit("stage", "Search only: the model is not called (mock_llm)")
        passages = []
        try:
            local = await self._prepare_local(ctx)
            passages = await search_only(ctx, self.tools, local)
        finally:
            ctx.checklist.close()
            for task in ctx.extras.get("inflight_fetches", {}).values():
                task.cancel()
            await close_browser(ctx)
        ctx.stats.seconds = time.monotonic() - started
        findings = list(ctx.findings.values())
        return Report(question=ctx.question, markdown=render_passages(ctx.question, passages, findings, ctx.stats),
                      findings=findings, stats=ctx.stats, checklist=ctx.checklist.items, passages=passages)

    async def _write_and_check(self, ctx: RunContext, plan: Plan):
        """Write the answer, check each statement against its quotes, and say so when the direct
        answer rests on one web site only."""
        ctx.checklist.add("write", "Write the answer from the verified facts", "writing")
        ctx.checklist.add("check", "Check each statement against its quotes", "checking")
        ctx.checklist.update("write", state="working")
        try:
            draft = await write_answer(ctx, self.llm, plan, short=ctx.stats.frame in SHORT_ANSWER_TYPES)
            ctx.checklist.update("write", state="done")
        except Exception as exc:  # still render what was verified
            logger.warning("writing failed: %s", exc)
            ctx.emit("error", f"could not write the answer: {exc}")
            ctx.checklist.update("write", state="error", note=str(exc))
            return None
        if draft is None:
            return None
        return await self._check(ctx, draft)

    async def _rounds(self, ctx: RunContext, local: Tools | None, earlier_pages=None):
        """Rounds mode: research and write in rounds of one model call, then judge the question's
        assumption against every passage shown and check the answer."""
        result = await run_rounds(ctx, self.llm, self.tools, local=local, earlier_pages=earlier_pages)
        ctx.extras["pages_read"] = result.shown.fresh
        ctx.extras["more_sites"] = result.more_sites
        ctx.extras["remarks"] = result.remarks
        ctx.extras["conflicts"] = result.conflicts
        assumption = None
        if result.assumption and self.settings.assumption_check != "off":
            ctx.checklist.add("A1", f"Check the question's assumption: {result.assumption}", "planned")
            assumption = await check_assumption(ctx, result.assumption, passage_claims(result.shown))
            ctx.stats.assumption_check = assumption.status
            ctx.checklist.update("A1", state="done" if assumption.confirmed else "nothing", note=assumption.status)
            ctx.emit("stage", f"Assumption {assumption.status}")
        if result.draft is None or (assumption is not None and not assumption.confirmed):
            return None, assumption
        ctx.checklist.add("check", "Check each statement against its quotes", "checking")
        draft = await self._check(ctx, result.draft)
        # items that cited only quotes not found in their passages were dropped before the check
        ctx.stats.statements_checked += result.dropped
        ctx.stats.statements_removed += result.dropped
        return draft, assumption

    async def _check(self, ctx: RunContext, draft):
        """Check each statement against its quotes, and say so when the direct answer rests on one
        web site only."""
        ctx.emit("stage", "Checking the answer against its sources")
        ctx.checklist.update("check", state="working")
        before = ctx.stats.prompt_tokens + ctx.stats.completion_tokens
        draft = await check_answer(ctx, draft)
        ctx.stats.answer_check_tokens = ctx.stats.prompt_tokens + ctx.stats.completion_tokens - before
        s = ctx.stats
        if self.settings.answer_check == "off":
            note = "answer check off"
        elif s.answer_check.startswith("not checked"):
            note = "not checked: the checker is not available"
        else:
            note = (f"{s.statements_checked} statement{'s' * (s.statements_checked != 1)} checked, "
                    f"{s.statements_removed} removed")
            if s.statements_agent_claim:
                note += f", {s.statements_agent_claim} shown as the agent's claim"
        ctx.checklist.update("check", state="done", note=note)
        if draft.tldr.claims and draft.tldr.text != NO_DIRECT_ANSWER:
            if self.settings.single_source == "note":
                try:
                    await cite_other_sites(ctx, draft)
                except Exception as exc:
                    logger.warning("could not check the answer's other sites: %s", exc)
            sites = answer_sites(ctx, draft.tldr.claims)
            ctx.stats.answer_sites = None if sites is None else len(sites)
            if self.settings.single_source == "note":
                draft.tldr.text = single_source_prefix(sites) + draft.tldr.text
        return draft

    async def _prepare_local(self, ctx: RunContext) -> Tools | None:
        """The folder tools for this run (index brought up to date), or None for web only."""
        s = self.settings
        if s.sources == "web":
            return None
        if self.local is None and s.folders:
            self.local = LocalTools(s, s.folders)
        if self.local is None:
            if s.sources == "local":
                raise NoFolders("No folders to search. Add one with `retriever add <folder>`, or use --folder.")
            return None
        if isinstance(self.local, LocalTools):
            await self.local.refresh(ctx)
        base_url = self.endpoint.base_url if self.endpoint else ""
        if base_url and not is_local_server(base_url):
            ctx.emit(
                "warning",
                f"Excerpts from your files will be sent to the model at {urlsplit(base_url).hostname}. "
                "Use a model on this computer to keep them private.",
            )
        return self.local

    async def _framework(self, ctx: RunContext, local: Tools | None) -> Plan | None:
        """Framework mode: a template and slots instead of a plan; None sends the question to the planner."""
        ctx.emit("stage", "Classifying the question")
        try:
            frame = await classify(ctx, self.llm)
        except Exception as exc:
            logger.warning("classifying failed (%s); planning instead", exc)
            return None
        slots = slots_for(frame)
        ctx.stats.frame = frame.type if slots else "other"
        if not slots:
            ctx.emit("stage", "No template fits; planning instead")
            return None
        plan = await run_framework(ctx, self.llm, frame, slots, self.tools, local)
        if plan is None:
            ctx.stats.frame = f"{frame.type} (planner)"
            ctx.emit("stage", "The template could not be filled; planning instead")
        return plan

    async def _plan(self, ctx: RunContext, local: Tools | None = None) -> tuple[Plan, SubjectCheck | None]:
        scout = []
        if local is not None:
            ctx.emit("stage", "Scouting your folders")
            scout += await local.search(ctx, ctx.question)
        if self.settings.sources != "local":
            ctx.emit("stage", "Scouting the web")
            scout += await self.tools.search(ctx, ctx.question)
        ctx.emit("stage", "Planning")
        plan = await make_plan(ctx, self.llm, scout)
        if plan.clarification_question.strip() and self.ask_user:
            answer = (await self.ask_user(plan.clarification_question.strip())).strip()
            ctx.user_words |= words_of(answer)  # the user's own words may go to the web
            if answer:
                plan = await make_plan(ctx, self.llm, scout, clarification=answer)
        plan.clarification_question = ""
        subject = await self._check_subject(ctx, plan, local)
        if subject is not None and subject.exists is False and subject.assumed and self.ask_user:
            asked = subject_question(subject)
            answer = (await self.ask_user(asked)).strip()
            if answer:  # the user settled it; no note is needed
                ctx.user_words |= words_of(answer)
                plan = await make_plan(ctx, self.llm, scout, clarification=f"{asked} The user answered: {answer}")
                subject.confirmed_by_user = True
        ctx.emit("plan", "\n".join(f"{q.id}: {q.question}" for q in plan.sub_questions))
        if plan.assumption.strip() and self.settings.assumption_check != "off":
            ctx.checklist.add("A1", f"Check the question's assumption: {plan.assumption.strip()}", "planned")
        for q in plan.sub_questions:
            ctx.checklist.add(q.id, q.question, "planned")
        return plan, subject

    async def _check_subject(self, ctx: RunContext, plan: Plan, local: Tools | None) -> SubjectCheck | None:
        """Is the question's subject in Wikidata? Not for runs over the user's folders, whose
        subjects (a company, a project) are rarely there."""
        if self.settings.subject_check == "off" or local is not None:
            return None
        check = await check_subject(ctx, self.knowledge, plan)
        if check is not None:
            ctx.stats.subject_check = check.status
            ctx.emit("stage", f"Subject “{check.asked}”: {check.status}")
        return check

    async def _recheck_assumption(self, ctx: RunContext, first: AssumptionCheck) -> AssumptionCheck:
        """The assumption judged again by HHEM, against every quote the research verified."""
        check = await check_assumption(ctx, first.statement, list(ctx.claims.values()))
        ctx.stats.assumption_check = check.status
        ctx.emit("stage", f"Assumption, after the research: {check.status}")
        return check

    async def _check_assumption(self, ctx: RunContext, plan: Plan, local: Tools | None) -> AssumptionCheck | None:
        """Research what the question takes for granted, before anything else; HHEM judges it."""
        statement = plan.assumption.strip()
        if not statement or self.settings.assumption_check == "off":
            return None
        ctx.emit("stage", f"Checking the question's assumption: {statement}")
        step = PlannedQuestion(
            id="A1", question=f"Is this true: {statement}",
            search_queries=[q for q in plan.assumption_queries if q.strip()][:2] or [statement],
        )
        await run_questions(ctx, self.llm, self.tools, [step], local=local)
        finding = ctx.findings.get("A1")
        claims = [ctx.claims[c] for c in (finding.claim_ids if finding else []) if c in ctx.claims]
        check = await check_assumption(ctx, statement, claims)
        ctx.stats.assumption_check = check.status
        ctx.emit("stage", f"Assumption {check.status}")
        return check

    async def _research(self, ctx: RunContext, plan: Plan, local: Tools | None = None) -> None:
        s = ctx.settings
        ctx.emit("stage", f"Researching {len(plan.sub_questions)} sub-question(s)")
        await run_questions(ctx, self.llm, self.tools, plan.sub_questions, local=local, question_too=True)

        for round_number in range(1, s.max_review_rounds + 1):
            if ctx.budget.research_calls_left < 2:
                break
            try:
                result, follow_ups = await review(ctx, self.llm, round_number)
            except BudgetExceeded:
                break
            except Exception as exc:
                logger.warning("review failed (%s); writing with what we have", exc)
                break
            ctx.stats.review_rounds = round_number
            if result.done or not follow_ups:
                ctx.emit("stage", "Review: enough verified facts to answer")
                break
            ctx.emit("stage", f"Review: {result.missing or 'gaps found'}; {len(follow_ups)} follow-up(s)")
            for q in follow_ups:
                ctx.checklist.add(q.id, q.question, "follow-up", before="write")
            await run_questions(ctx, self.llm, self.tools, follow_ups, follow_up=True, local=local)


def follow_up_note(decision: Decision | None, typed: str) -> str:
    """The line under a follow-up's heading: how it was read, and whether it was searched."""
    if decision is None:
        return ""
    if decision.action == "search":
        if " ".join(decision.question.split()).lower() == " ".join(typed.split()).lower():
            return ""
        return f"Follow-up, searched as: “{decision.question}”"
    how = "the last answer reworked" if decision.action == "rework" else "answered"
    return f"Follow-up, {how} from facts verified earlier in this conversation; no new search"


async def research(question: str, settings: Settings | None = None, **kwargs) -> Report:
    """Convenience wrapper: `report = await research("...")`."""
    return await ResearchPipeline(settings, **kwargs).run(question)
