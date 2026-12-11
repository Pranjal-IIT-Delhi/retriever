"""Scout and plan.

The scout is one search on the raw question (no model call): the web, and the user's folders
when added, with file results marked as such. Its titles and snippets let the planner see current
information, and what the files cover, before deciding how to split the research.
The planner (one model call) decides everything else: how many sub-questions, whether
they depend on each other, which queries to run, and whether to ask the user first.
A one-item plan is the "fast path"; there is no separate mode.
"""

from __future__ import annotations

import logging

from .context import RunContext
from .models import Plan, PlannedQuestion, SearchHit
from .prompts import PLANNER_SYSTEM, PLANNER_USER

logger = logging.getLogger("retriever.planner")


def format_scout(hits: list[SearchHit], max_chars: int = 240) -> str:
    if not hits:
        return "(no results)"
    return "\n".join(
        f"- {'[your file] ' if h.provider == 'local' else ''}{h.title.strip()}: {' '.join(h.snippet.split())[:max_chars]}"
        for h in hits
    )


async def make_plan(ctx: RunContext, llm, scout_hits: list[SearchHit], clarification: str = "") -> Plan:
    s = ctx.settings
    note = f"\nTHE USER CLARIFIED: {clarification}\n" if clarification else ""
    try:
        plan = await llm.structured(
            ctx,
            system=PLANNER_SYSTEM.format(today=ctx.today, max_subquestions=s.max_subquestions),
            user=PLANNER_USER.format(question=ctx.question, clarification=note, scout=format_scout(scout_hits)),
            schema=Plan,
            max_tokens=1200,
        )
    except Exception as exc:
        logger.warning("planning failed (%s); researching the question as a single unit", exc)
        plan = Plan(understanding=ctx.question, language="the user's language", clarification_question="")
    if clarification:
        plan.clarification_question = ""
    plan.sub_questions = normalize_questions(plan.sub_questions, ctx.question, s.max_subquestions)
    return plan


def normalize_questions(
    items: list[PlannedQuestion],
    fallback_question: str,
    limit: int,
    prefix: str = "S",
    finished_ids: set[str] | None = None,
) -> list[PlannedQuestion]:
    """Give every sub-question a unique id, at least one query, and only valid, acyclic dependencies.

    `finished_ids` are sub-questions from earlier rounds; follow-ups may depend on them.
    """
    finished = set(finished_ids or ())
    cleaned: list[PlannedQuestion] = []
    renamed: dict[str, str] = {}
    for item in items:
        if not item.question.strip() or len(cleaned) >= limit:
            continue
        new_id = f"{prefix}{len(cleaned) + 1}"
        renamed.setdefault(item.id.strip(), new_id)
        queries = [q.strip() for q in item.search_queries if q.strip()][:3] or [item.question.strip()]
        cleaned.append(
            PlannedQuestion(id=new_id, question=item.question.strip(), search_queries=queries, depends_on=item.depends_on)
        )
    if not cleaned and fallback_question:
        cleaned = [PlannedQuestion(id=f"{prefix}1", question=fallback_question, search_queries=[fallback_question])]

    valid = {q.id for q in cleaned}
    for q in cleaned:
        deps = [d.strip() if d.strip() in finished else renamed.get(d.strip(), d.strip()) for d in q.depends_on]
        q.depends_on = [d for d in dict.fromkeys(deps) if (d in valid or d in finished) and d != q.id]
    _break_cycles(cleaned, finished)
    return cleaned


def _break_cycles(items: list[PlannedQuestion], finished: set[str]) -> None:
    """Drop dependencies that would make the plan impossible to order."""
    done: set[str] = set(finished)
    remaining = list(items)
    while remaining:
        ready = [q for q in remaining if all(d in done for d in q.depends_on)]
        if not ready:  # cycle: free the earliest remaining item
            stuck = remaining[0]
            logger.info("dropping cyclic dependencies of %s", stuck.id)
            stuck.depends_on = [d for d in stuck.depends_on if d in done]
            ready = [stuck]
        for q in ready:
            done.add(q.id)
            remaining.remove(q)


def dependency_levels(items: list[PlannedQuestion], already_done: set[str] | None = None) -> list[list[PlannedQuestion]]:
    """Group sub-questions into levels; everything in one level can run in parallel."""
    done = set(already_done or ())
    remaining = list(items)
    levels: list[list[PlannedQuestion]] = []
    while remaining:
        level = [q for q in remaining if all(d in done for d in q.depends_on)]
        if not level:  # unknown dependency: run what is left rather than stall
            level = list(remaining)
        levels.append(level)
        for q in level:
            done.add(q.id)
            remaining.remove(q)
    return levels
