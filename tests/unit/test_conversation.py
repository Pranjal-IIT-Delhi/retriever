"""Follow-up questions (conversation.py, ROADMAP Phase 12), offline with a mocked model: one small call
rewrites a follow-up and decides search, rework or answered; only the top few verified facts are
carried in; pages read earlier compete for the passage slots, the cache capped; the model's input
stays the same size over many turns; citations still come only from verified facts."""

from __future__ import annotations

import io
import re
from collections import OrderedDict

import pytest
from rich.console import Console

from retriever.conversation import (
    ANSWER_WORDS,
    SUMMARY_WORDS,
    Conversation,
    Turn,
    rank_facts,
)
from retriever.models import Document, Report, SearchHit, VerifiedClaim
from retriever.pipeline import ResearchPipeline
from tests.conftest import FakeLLM, FakeTools
from tests.unit.test_rounds import PAGES, hits, pid, reply

FIRST = "When was the Alpha Engine released?"
TYPED = "who founded the group that made it?"
REWRITTEN = "Who founded the Northwind group?"


@pytest.fixture
def rounds(settings):
    settings.mode = "rounds"
    settings.max_rounds = 1
    settings.single_source = "off"  # no "Only one source says this" before the direct answers compared here
    return settings


def follow(action, question, tldr="", claims=(), summary=""):
    answer = None
    if action != "search":
        answer = {"title": "Answer", "tldr": {"text": tldr, "claims": list(claims)}}
    return {"question": question, "action": action, "answer": answer, "summary": summary}


def alpha_round(user):
    passages = user.split("PASSAGES:\n", 1)[1]
    if "Ada Lindqvist" in passages:
        return reply(facts=[("F1", pid(user, "Ada Lindqvist"), "founded by Ada Lindqvist in Uppsala in 2009")],
                     tldr="Ada Lindqvist founded the Northwind group.", tldr_claims=["F1"])
    if "March 2019" in passages:
        return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                     tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"])
    return reply()


class Talk:
    """One conversation: the same tools and the same fake model across turns."""

    def __init__(self, settings, follow_up, results, rounds_handler=alpha_round, pages=PAGES):
        self.llm = FakeLLM({"RoundReply": rounds_handler, "FollowUpReply": follow_up})
        self.tools = FakeTools(results, pages)
        self.pipeline = ResearchPipeline(settings, llm=self.llm, tools=self.tools)
        self.conversation = Conversation()

    async def ask(self, question) -> Report:
        return await self.pipeline.run(question, self.conversation)

    def prompts(self, schema):
        return [user for name, user in self.llm.calls if name == schema]


def section(user, name):
    return user.split(f"{name}:\n", 1)[1].split("\n\n", 1)[0]


@pytest.mark.asyncio
async def test_a_follow_up_is_rewritten_to_stand_alone_and_searched_as_that(rounds):
    talk = Talk(rounds, lambda user: follow("search", REWRITTEN),
                {FIRST: hits("https://a.org/alpha"), REWRITTEN: hits("https://n.org/northwind")})
    first = await talk.ask(FIRST)
    assert first.follow_up == "" and [n for n, _ in talk.llm.calls] == ["RoundReply"]  # a first question: no extra call
    report = await talk.ask(TYPED)
    assert [n for n, _ in talk.llm.calls] == ["RoundReply", "FollowUpReply", "RoundReply"]
    assert REWRITTEN in talk.tools.searched and TYPED not in talk.tools.searched
    assert report.question == TYPED and report.asked == REWRITTEN
    assert f"searched as: “{REWRITTEN}”" in report.markdown
    decision = talk.prompts("FollowUpReply")[0]
    assert FIRST in decision and "The Alpha Engine was released in March 2019." in decision and TYPED in decision
    round_1 = talk.prompts("RoundReply")[1]
    assert section(round_1, "QUESTION") == REWRITTEN
    assert section(round_1, "ANSWER SO FAR") == "(none yet)"  # the answer so far starts empty
    assert "March 2019" in section(round_1, "FACTS ALREADY VERIFIED")  # the earlier fact, carried in
    assert report.draft.tldr.text == "Ada Lindqvist founded the Northwind group."
    assert report.stats.facts_carried == 1 and report.stats.claims_verified == 1  # carried facts are not new ones
    assert [t.action for t in talk.conversation.turns] == ["first", "search"]


@pytest.mark.asyncio
async def test_rework_rewrites_the_last_answer_from_its_own_facts_in_one_call_and_no_search(rounds):
    def decide(user):
        assert "C1 [a.org]: “first released in March 2019" in user  # the last answer's fact, shown
        return follow("rework", "Say in five words when the Alpha Engine was released.", tldr="Released March 2019.",
                      claims=["C1"])

    talk = Talk(rounds, decide, {FIRST: hits("https://a.org/alpha")})
    await talk.ask(FIRST)
    searched, fetched = list(talk.tools.searched), list(talk.tools.fetched)
    report = await talk.ask("shorter please")
    assert talk.tools.searched == searched and talk.tools.fetched == fetched  # no search, no page read
    assert report.stats.llm_calls == 1  # the one small call
    assert report.draft.tldr.text == "Released March 2019."
    cited = {c.id: c for c in report.claims}[report.draft.tldr.claims[0]]
    assert cited.quote == "first released in March 2019 by the Northwind group" and cited.url == "https://a.org/alpha"
    assert "reworked from facts verified earlier in this conversation; no new search" in report.markdown
    assert talk.conversation.turns[-1].action == "rework"


@pytest.mark.asyncio
async def test_answered_needs_no_search_and_an_answer_citing_no_fact_shown_searches_instead(rounds):
    replies = iter([follow("answered", "Who made the Alpha Engine?", tldr="The Northwind group made it.",
                           claims=["C1"]),
                    follow("answered", REWRITTEN, tldr="Ada Lindqvist founded it.", claims=["C7"])])
    talk = Talk(rounds, lambda user: next(replies),
                {FIRST: hits("https://a.org/alpha"), REWRITTEN: hits("https://n.org/northwind")})
    await talk.ask(FIRST)
    report = await talk.ask("who made it?")
    assert report.draft.tldr.text == "The Northwind group made it." and REWRITTEN not in talk.tools.searched
    assert "answered from facts verified earlier" in report.markdown
    report = await talk.ask(TYPED)  # cites C7, which it was never shown: not an answer, so it searches
    assert REWRITTEN in talk.tools.searched
    assert report.draft.tldr.text == "Ada Lindqvist founded the Northwind group."
    assert "Ada Lindqvist founded it." not in report.markdown
    assert talk.conversation.turns[-1].action == "search"


@pytest.mark.asyncio
async def test_a_failed_follow_up_call_searches_the_last_question_with_the_new_one(rounds):
    def broken(user):
        raise RuntimeError("server down")

    talk = Talk(rounds, broken, {FIRST: hits("https://a.org/alpha")})
    await talk.ask(FIRST)
    report = await talk.ask(TYPED)
    assert f"{FIRST} {TYPED}" in talk.tools.searched
    assert report.asked == f"{FIRST} {TYPED}"


@pytest.mark.asyncio
async def test_follow_ups_off_asks_every_question_alone(rounds):
    rounds.follow_ups = False
    talk = Talk(rounds, lambda user: pytest.fail("no follow-up call"), {FIRST: hits("https://a.org/alpha")})
    await talk.ask(FIRST)
    report = await talk.ask(TYPED)
    assert TYPED in talk.tools.searched and report.follow_up == "" and talk.conversation.turns == []


def fact(n: int, about: str) -> VerifiedClaim:
    return VerifiedClaim(claim=f"{about} fact {n}", quote=f"{about} fact number {n} is stated here",
                         url=f"https://{about.lower()}.org/{n}", domain=f"{about.lower()}.org", passage="")


def fake_scorer(word):
    async def scorer(settings):
        return lambda pairs: [1.0 if word in text else 0.0 for _, text in pairs]
    return scorer


@pytest.mark.asyncio
async def test_only_the_top_ranked_facts_are_carried_and_unrelated_ones_left_out(settings, monkeypatch):
    facts = [fact(n, "Rome") for n in range(10)] + [fact(n, "Northwind") for n in range(3)] + \
            [fact(n, "Paris") for n in range(10, 17)]
    monkeypatch.setattr("retriever.evidence._scorer", fake_scorer("Northwind"))
    top = await rank_facts("Who founded Northwind?", facts, settings, 3)
    assert {c.url for c in top} == {f"https://northwind.org/{n}" for n in range(3)}
    top = await rank_facts("Who founded Northwind?", facts, settings, 8, pinned=[facts[0]])
    assert top[0] is facts[0] and len(top) == 8  # the last answer's own facts first, for a rework
    assert sum("northwind" in c.url for c in top) == 3
    monkeypatch.undo()
    top = await rank_facts("anything", facts, settings, 2)  # no cross-encoder (rerank off): the newest
    assert [c.url for c in top] == ["https://paris.org/16", "https://paris.org/15"]


@pytest.mark.asyncio
async def test_a_follow_up_round_sees_only_the_carried_few(rounds, monkeypatch):
    rounds.carried_facts = 1
    monkeypatch.setattr("retriever.evidence._scorer", fake_scorer("Uppsala"))
    talk = Talk(rounds, lambda user: follow("search", REWRITTEN),
                {FIRST: hits("https://a.org/alpha"), REWRITTEN: hits("https://n.org/northwind")})
    await talk.ask(FIRST)
    talk.conversation.add_facts([fact(n, "Unrelated") for n in range(5)])
    talk.conversation.add_facts([VerifiedClaim(claim="x", quote="Northwind is in Uppsala", url="https://u.org/x",
                                               domain="u.org", passage="Northwind is in Uppsala")])
    await talk.ask(TYPED)
    facts = section(talk.prompts("RoundReply")[-1], "FACTS ALREADY VERIFIED")
    assert facts == "C1 [u.org]: “Northwind is in Uppsala”"


@pytest.mark.asyncio
async def test_pages_read_earlier_compete_for_passages_without_being_read_again(rounds):
    talk = Talk(rounds, lambda user: follow("search", REWRITTEN),
                {FIRST: hits("https://a.org/alpha", "https://n.org/northwind")})  # turn 2's search finds nothing
    await talk.ask(FIRST)
    assert "https://n.org/northwind" in talk.tools.fetched
    fetched = len(talk.tools.fetched)
    report = await talk.ask(TYPED)
    assert len(talk.tools.fetched) == fetched  # nothing read again
    assert "Ada Lindqvist" in talk.prompts("RoundReply")[-1]  # the cached page's passage was shown
    assert report.draft.tldr.text == "Ada Lindqvist founded the Northwind group."


def test_the_page_cache_keeps_the_last_turns_and_drops_the_oldest_past_its_size(settings):
    settings.page_cache_turns, settings.page_cache_pages = 2, 3
    talk = Conversation()

    def turn(*urls, kind="pages"):
        talk.turns.append(Turn(question="q", asked="q", action="search", answer="a"))
        talk.keep_pages({kind: {u: Document(url=u, text=u) for u in urls}}, settings)
        return {k: list(v) for k, v in talk.pages.items() if v}

    assert turn("a", "b") == {"pages": ["a", "b"]}
    assert turn("c") == {"pages": ["a", "b", "c"]}
    assert turn("a") == {"pages": ["c", "a"]}  # turn 1's b is too old; a was read again, so it is new
    assert turn("d", "e") == {"pages": ["a", "d", "e"]}  # c (turn 2) too old
    assert turn("f", kind="files") == {"pages": ["d", "e"], "files": ["f"]}  # a too old
    assert turn("g", "h") == {"pages": ["g", "h"], "files": ["f"]}  # size cap: the oldest page goes first
    settings.page_cache_turns = 0
    assert turn("i") == {}


@pytest.mark.asyncio
async def test_the_model_input_stays_the_same_size_over_twenty_turns(rounds, monkeypatch):
    monkeypatch.setattr("retriever.evidence._scorer", fake_scorer("Gadget"))
    pages = {f"https://g.org/{n}": Document(url=f"https://g.org/{n}", title=f"Gadget {n}",
                                            text=f"Gadget {n} history.\nGadget {n} was designed in {1900 + n} by "
                                                 f"the workshop of engineer number {n} in a small town.")
             for n in range(1, 21)}
    results = {f"When was Gadget {n} designed?": [SearchHit(url=f"https://g.org/{n}", title=f"Gadget {n}")]
               for n in range(1, 21)}

    def round_handler(user):
        n = re.search(r"QUESTION:\nWhen was Gadget (\d+)", user).group(1)
        p = pid(user, f"Gadget {n} was designed")
        return reply(facts=[("F1", p, f"Gadget {n} was designed in {1900 + int(n)}")],
                     tldr=f"Gadget {n} was designed in {1900 + int(n)}, " + "a long sentence " * 20, tldr_claims=["F1"])

    def decide(user):
        n = re.search(r"NEW QUESTION:\nand gadget (\d+)\?", user).group(1)
        return follow("search", f"When was Gadget {n} designed?", summary="older turns " * 300)

    talk = Talk(rounds, decide, results, rounds_handler=round_handler, pages=pages)
    await talk.ask("When was Gadget 1 designed?")
    for n in range(2, 21):
        await talk.ask(f"and gadget {n}?")
    assert len(talk.conversation.facts) == 20  # every fact stays in memory
    decisions = talk.prompts("FollowUpReply")
    sizes = [len(u) for u in decisions]
    # grows while the facts fill their 8 slots (turn 9 is the first to see 8), then flat to turn 20
    assert sizes[6] > sizes[2] and max(sizes[7:]) <= sizes[7] + 40
    assert max(sizes) < 8000  # well under 2,000 tokens of question material
    memory = section(decisions[-1], "CONVERSATION SO FAR")
    summary = memory.split("SUMMARY OF OLDER TURNS: ", 1)[1].split("\n", 1)[0]
    assert len(summary.split()) <= SUMMARY_WORDS + 1  # cut by code, whatever the model returned
    assert memory.count("Turn ") == 3 and "(leaving)" in memory
    for line in memory.split("\n"):
        if line.strip().startswith("A:"):
            assert len(line.split()) <= ANSWER_WORDS + 2
    rounds_1 = talk.prompts("RoundReply")
    carried = [section(u, "FACTS ALREADY VERIFIED").count("\n") + 1 for u in rounds_1[1:]]
    assert max(carried) == rounds.carried_facts  # at most 8 facts, at turn 20 as at turn 9
    assert max(len(u) for u in rounds_1[9:]) <= len(rounds_1[9]) + 40


@pytest.mark.asyncio
async def test_citations_restart_each_turn_and_earlier_answers_stay_as_they_were(rounds):
    replies = iter([follow("search", REWRITTEN),
                    follow("rework", REWRITTEN, tldr="Ada Lindqvist did.", claims=["C1", "C9"])])
    talk = Talk(rounds, lambda user: next(replies),
                {FIRST: hits("https://a.org/alpha"), REWRITTEN: hits("https://n.org/northwind")})
    first = await talk.ask(FIRST)
    before = first.model_dump_json()
    second = await talk.ask(TYPED)
    assert first.model_dump_json() == before  # the earlier answer is not touched
    # this turn's own list of sources, numbered from 1; the carried fact got this turn's C id
    assert "1. “founded by Ada Lindqvist" in second.markdown
    third = await talk.ask("shorter")
    assert third.draft.tldr.claims == ["C1"]  # C9 was never shown: not a citation
    assert all(c.quote and c.url for c in third.claims)
    assert talk.conversation.turns[0].report is first


def test_the_console_lists_earlier_turns_and_new_starts_over():
    from retriever.cli import earlier_turns
    from retriever.repl import Repl

    seen = []
    repl = Repl(Console(file=io.StringIO(), width=120, color_system=None),
                run_question=lambda s, q, c: seen.append(c))
    repl.handle("When was the Alpha Engine released?")
    assert seen == [repl.conversation]
    talk = repl.conversation
    talk.turns.append(Turn(question="When was the Alpha Engine released?", asked="", action="first",
                           answer="In March 2019."))
    latest = Report(question="who made it?", markdown="")
    talk.turns.append(Turn(question="who made it?", asked="", action="search", answer="Northwind.", report=latest))
    text = earlier_turns(talk, latest).plain
    assert "Earlier in this conversation" in text and "1. When was the Alpha Engine released?" in text
    assert "In March 2019." in text and "who made it?" not in text
    assert earlier_turns(Conversation(), latest) is None
    repl.handle("new")
    assert talk.turns == [] and talk.facts == [] and talk.pages == {}


def test_the_web_page_keeps_one_conversation_per_page():
    from retriever.web import CONVERSATIONS_KEPT, ResearchServer

    server = ResearchServer(0)
    try:
        a = server.conversation("page1")
        assert server.conversation("page1") is a and server.conversation("page2") is not a
        for n in range(CONVERSATIONS_KEPT + 1):
            server.conversation(f"other{n}")
        assert len(server.conversations) == CONVERSATIONS_KEPT and "page1" not in server.conversations
    finally:
        server.server_close()
    assert isinstance(server.conversations, OrderedDict)
