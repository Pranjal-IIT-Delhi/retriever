"""Follow-up questions (ROADMAP Phase 12): a conversation whose model input stays the same size.

    memory   the last 3 turns, each the question and its answer cut to 25 words, and one summary of
             the older turns (at most 100 words) that the follow-up call rewrites as a turn leaves the
             window. Full answers are shown to the user, never sent to the model again.
    decide   one small call (FollowUpReply) gets the memory, the facts this conversation verified
             that rank highest against the new question, and the new question. It rewrites the
             question to stand alone and says what it needs: search (the rewritten question goes
             through the normal run), rework (the last answer changed from its own facts) or
             answered (the facts listed answer it). Rework and answered write their answer in the
             same reply, citing those facts; an answer that cites none of them searches after all.
    facts    every verified fact stays in memory; the cross-encoder ranks them against the question
             and only the top `carried_facts` (8) are sent: to the decision, then to round 1 under
             FACTS ALREADY VERIFIED. The answer so far still starts empty.
    pages    the pages read in the last `page_cache_turns` turns (at most `page_cache_pages`, oldest
             dropped first) stay in memory, never in a prompt: their passages compete with the new
             search's for the same passage slots (rounds.rerank_earlier_pages across the conversation).

Citation numbers restart with each answer: each turn's answer lists its own sources, and a fact
carried from an earlier turn is verified again as this turn's C id. One session only: nothing is
saved between sessions.
"""

from __future__ import annotations

import asyncio
import logging
from collections import OrderedDict
from dataclasses import dataclass, field

from .config import Settings
from .context import RunContext
from .models import AnswerDraft, Document, FollowUpReply, Report, VerifiedClaim
from .prompts import FOLLOW_UP_NO_SUMMARY, FOLLOW_UP_SUMMARY, FOLLOW_UP_SYSTEM, FOLLOW_UP_USER

logger = logging.getLogger("retriever.conversation")

TURNS_KEPT = 3  # the last turns sent as question and short answer
ANSWER_WORDS = 25  # of each kept turn's answer
QUESTION_WORDS = 40  # of each kept turn's question
SUMMARY_WORDS = 100  # the older turns' summary
QUOTE_WORDS = 60  # of each fact shown to the follow-up call
PINNED_FACTS = 16  # at most this many of the last answer's own facts are shown for a rework
NO_ANSWER = "No verified answer."


def cut(text: str, words: int) -> str:
    """At most `words` words of `text`, "..." marking a cut."""
    parts = text.split()
    return " ".join(parts) if len(parts) <= words else " ".join(parts[:words]) + " ..."


def fact_key(claim: VerifiedClaim) -> tuple[str, str]:
    return claim.url, claim.quote


@dataclass
class Turn:
    question: str  # as the user typed it
    asked: str  # the question as researched or answered: rewritten to stand alone
    action: str  # "first", "search", "rework" or "answered"
    answer: str  # the answer in at most ANSWER_WORDS words (its direct answer), what the model sees again
    facts: list[VerifiedClaim] = field(default_factory=list)  # the facts the answer cites, in order
    report: Report | None = None  # the whole answer: shown to the user, never sent to the model


@dataclass
class Decision:
    action: str  # "search", "rework" or "answered"
    question: str  # standalone
    answer: AnswerDraft | None = None
    facts: list[VerifiedClaim] = field(default_factory=list)  # the facts it was shown, as C1, C2, ... in order
    summary: str = ""


@dataclass
class Conversation:
    """One session's conversation, in memory only."""

    turns: list[Turn] = field(default_factory=list)
    summary: str = ""  # the turns before the last TURNS_KEPT, at most SUMMARY_WORDS words
    facts: list[VerifiedClaim] = field(default_factory=list)  # every fact verified in it, oldest first
    pages: dict[str, OrderedDict[str, tuple[int, Document]]] = field(default_factory=dict)  # kind -> url -> (turn, page)
    user_words: set[str] = field(default_factory=set)  # every word the user typed: these may go to the web

    def clear(self) -> None:
        self.turns, self.summary, self.facts, self.pages = [], "", [], {}
        self.user_words = set()

    @property
    def leaving(self) -> Turn | None:
        """The turn that leaves the window when the next one is added."""
        return self.turns[-TURNS_KEPT] if len(self.turns) >= TURNS_KEPT else None

    def memory_text(self) -> str:
        lines = [f"SUMMARY OF OLDER TURNS: {self.summary or '(none)'}"]
        first = len(self.turns) - min(TURNS_KEPT, len(self.turns))
        for n, turn in enumerate(self.turns[first:], first + 1):
            mark = " (leaving)" if turn is self.leaving else ""
            lines.append(f"Turn {n}{mark}. Q: {cut(turn.asked, QUESTION_WORDS)}\n   A: {cut(turn.answer, ANSWER_WORDS)}")
        return "\n".join(lines)

    def last_facts(self) -> list[VerifiedClaim]:
        return list(self.turns[-1].facts) if self.turns else []

    def add_facts(self, claims) -> None:
        known = {fact_key(c) for c in self.facts}
        for claim in claims:
            if fact_key(claim) not in known:
                known.add(fact_key(claim))
                self.facts.append(_bare(claim))

    def earlier_pages(self) -> dict[str, dict[str, Document]]:
        return {kind: {url: doc for url, (_, doc) in docs.items()} for kind, docs in self.pages.items() if docs}

    def keep_pages(self, read: dict[str, dict[str, Document]], settings: Settings) -> None:
        """This turn's pages join the cache (a page read again moves to the newest); then pages older
        than `page_cache_turns` turns go, and the oldest go past `page_cache_pages`."""
        turn = len(self.turns)
        for kind, docs in read.items():
            cache = self.pages.setdefault(kind, OrderedDict())
            for url, doc in docs.items():
                cache.pop(url, None)
                cache[url] = (turn, doc)
        oldest = turn - settings.page_cache_turns + 1
        for cache in self.pages.values():
            for url in [u for u, (t, _) in cache.items() if t < oldest]:
                del cache[url]
        while sum(len(c) for c in self.pages.values()) > settings.page_cache_pages:
            kind = min((k for k, c in self.pages.items() if c), key=lambda k: next(iter(self.pages[k].values()))[0])
            self.pages[kind].popitem(last=False)

    def record(self, question: str, report: Report, *, asked: str = "", action: str = "first",
               read: dict[str, dict[str, Document]] | None = None, summary: str | None = None,
               settings: Settings | None = None) -> Turn:
        """Add a finished turn: its short answer, its facts (every verified one joins the conversation's
        facts), the pages it read, and the rewritten summary when a turn left the window."""
        from .privacy import words_of

        leaving = self.leaving
        if leaving is not None:
            self.summary = cut(summary, SUMMARY_WORDS) if summary else _summary_without_model(self.summary, leaving)
        claims = {c.id: c for c in report.claims}
        cited = [claims[c] for c in cited_ids(report.draft) if c in claims]
        answer = report.draft.tldr.text if report.draft is not None else (report.notices[0] if report.notices
                                                                           else NO_ANSWER)
        turn = Turn(question=question, asked=asked or question, action=action, answer=cut(answer, ANSWER_WORDS),
                    facts=[_bare(c) for c in cited], report=report)
        self.turns.append(turn)
        self.add_facts(report.claims)
        self.user_words |= words_of(question)
        if read is not None and settings is not None:
            self.keep_pages(read, settings)
        return turn


def _bare(claim: VerifiedClaim) -> VerifiedClaim:
    """A copy without this turn's id, to be registered again in a later turn."""
    return claim.model_copy(update={"id": ""}, deep=True)


def _summary_without_model(summary: str, leaving: Turn) -> str:
    """When the follow-up call gave no summary (it failed, or the turn was the first ones): the
    leaving turn's question and short answer added to it, the oldest words cut at SUMMARY_WORDS."""
    words = f"{summary} {leaving.asked} {leaving.answer}".split()
    return " ".join(words[-SUMMARY_WORDS:])


def cited_ids(draft: AnswerDraft | None) -> list[str]:
    """The claim ids an answer cites, in the order they first appear."""
    if draft is None:
        return []
    from .rounds import _items

    return list(dict.fromkeys(c for item in _items(draft) for c in item.claims))


async def rank_facts(query: str, facts: list[VerifiedClaim], settings: Settings, limit: int,
                     pinned: list[VerifiedClaim] = ()) -> list[VerifiedClaim]:
    """The facts to send: `pinned` first (the last answer's own, for a rework), then the others the
    cross-encoder ranks highest against `query`, `limit` in all (at least the pinned ones, up to
    PINNED_FACTS). Without the cross-encoder (rerank off, or it cannot load): the newest first."""
    pinned = list(pinned)[:PINNED_FACTS]
    keys = {fact_key(c) for c in pinned}
    rest = [c for c in facts if fact_key(c) not in keys]
    room = max(0, limit - len(pinned))
    if not room or not rest:
        return pinned
    from .evidence import _scorer

    score = await _scorer(settings)
    if score is None:
        return pinned + rest[::-1][:room]
    values = await asyncio.to_thread(score, [(query, c.quote) for c in rest])
    order = sorted(range(len(rest)), key=lambda i: -float(values[i]))
    return pinned + [rest[i] for i in order[:room]]


def facts_text(facts: list[VerifiedClaim]) -> str:
    if not facts:
        return "(none)"
    return "\n".join(f"C{n} [{'; '.join(x for x in (c.domain, c.dated) if x)}]: “{cut(c.quote, QUOTE_WORDS)}”" for n, c in enumerate(facts, 1))


def follow_up_prompt(conversation: Conversation, question: str, facts: list[VerifiedClaim]) -> str:
    return FOLLOW_UP_USER.format(memory=conversation.memory_text(), facts=facts_text(facts),
                                 question=cut(question, 200))


async def decide(ctx: RunContext, llm, conversation: Conversation, question: str) -> Decision:
    """The follow-up call. On a failed call: search, with the last question and the new one together
    (the weaker way, which needs no model)."""
    s = ctx.settings
    last = conversation.turns[-1]
    shown = await rank_facts(f"{last.asked} {question}", conversation.facts, s, s.carried_facts,
                             pinned=conversation.last_facts())
    system = FOLLOW_UP_SYSTEM.format(
        today=ctx.today, summary_step=FOLLOW_UP_SUMMARY if conversation.leaving else FOLLOW_UP_NO_SUMMARY)
    try:
        reply = await llm.structured(ctx, system=system, user=follow_up_prompt(conversation, question, shown),
                                     schema=FollowUpReply, max_tokens=2000)
    except Exception as exc:
        logger.warning("follow-up call failed: %s", exc)
        ctx.emit("warning", f"Could not rewrite the follow-up ({exc}); searching it with the last question")
        return Decision(action="search", question=f"{last.asked} {question}")
    rewritten = " ".join(reply.question.split()) or question
    return Decision(action=reply.action, question=rewritten, answer=reply.answer, facts=shown,
                    summary=" ".join(reply.summary.split()))


__all__ = ["Conversation", "Decision", "Turn", "cited_ids", "cut", "decide", "facts_text", "follow_up_prompt",
           "rank_facts"]
