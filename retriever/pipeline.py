"""The research run, end to end.

    scout -> plan -> (ask the user, if the planner needs clarification)
          -> research sub-questions in parallel -> review -> follow-ups ... -> write -> render
"""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable

import httpx

from .config import Settings, load_settings
from .context import BudgetExceeded, EventHandler, RunContext
from .executor import Tools, WebTools, run_questions
from .llm import OpenAICompatibleLLM
from .models import Plan, Report
from .planner import make_plan
from .render import render_markdown
from .reviewer import review
from .writer import write_answer

logger = logging.getLogger("retriever.pipeline")

AskUser = Callable[[str], Awaitable[str]]


class ResearchPipeline:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        llm=None,
        tools: Tools | None = None,
        on_event: EventHandler | None = None,
        ask_user: AskUser | None = None,
    ):
        self.settings = settings or load_settings()
        self.llm = llm or OpenAICompatibleLLM(self.settings)
        self.tools = tools or WebTools()
        self.on_event = on_event
        self.ask_user = ask_user

    async def run(self, question: str) -> Report:
        started = time.monotonic()
        ctx = RunContext(settings=self.settings, question=question.strip(), on_event=self.on_event)
        headers = {"User-Agent": self.settings.user_agent}
        async with httpx.AsyncClient(headers=headers, follow_redirects=True) as http:
            ctx.http = http
            plan = await self._plan(ctx)
            await self._research(ctx, plan)
            try:
                draft = await write_answer(ctx, self.llm, plan)
            except Exception as exc:
                logger.warning("writing failed: %s", exc)
                ctx.emit("error", f"could not write the answer: {exc}")
                draft = None

        ctx.stats.seconds = time.monotonic() - started
        findings = list(ctx.findings.values())
        markdown = render_markdown(ctx.question, draft, ctx.claims, findings, ctx.stats)
        return Report(
            question=ctx.question,
            markdown=markdown,
            draft=draft,
            plan=plan,
            findings=findings,
            claims=list(ctx.claims.values()),
            stats=ctx.stats,
        )

    async def _plan(self, ctx: RunContext) -> Plan:
        ctx.emit("stage", "Scouting the web")
        scout = await self.tools.search(ctx, ctx.question)
        ctx.emit("stage", "Planning")
        plan = await make_plan(ctx, self.llm, scout)
        if plan.clarification_question.strip() and self.ask_user:
            answer = (await self.ask_user(plan.clarification_question.strip())).strip()
            if answer:
                plan = await make_plan(ctx, self.llm, scout, clarification=answer)
        plan.clarification_question = ""
        ctx.emit("plan", "\n".join(f"{q.id}: {q.question}" for q in plan.sub_questions))
        return plan

    async def _research(self, ctx: RunContext, plan: Plan) -> None:
        s = ctx.settings
        ctx.emit("stage", f"Researching {len(plan.sub_questions)} sub-question(s)")
        await run_questions(ctx, self.llm, self.tools, plan.sub_questions)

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
            await run_questions(ctx, self.llm, self.tools, follow_ups)


async def research(question: str, settings: Settings | None = None, **kwargs) -> Report:
    """Convenience wrapper: `report = await research("...")`."""
    return await ResearchPipeline(settings, **kwargs).run(question)
