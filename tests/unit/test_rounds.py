"""Rounds mode end to end, with a mocked model, fake search and fake pages (retriever/rounds.py).

One model call a round copies quotes, writes or extends the answer, states the assumption and asks
follow-ups; code finds the passages, keeps a quote only when it is in the passage it names, runs
the follow-ups' discovery and stops at the round limit."""

import re

import pytest

from retriever.models import (
    AnswerDraft,
    Cited,
    Document,
    Passage,
    RoundFact,
    RoundSentenceFact,
    SearchHit,
    VerifiedClaim,
)
from retriever.pipeline import ResearchPipeline
from retriever.rounds import Shown, cite_verified, keep_facts, passage_claims
from tests.conftest import FakeLLM, FakeTools
from tests.unit.test_grounding import FakeHHEM

ALPHA = ("Alpha Engine overview.\n"
         "The Alpha Engine was first released in March 2019 by the Northwind group after four years of work.\n"
         "It is written mostly in Rust and is used by several game studios for physics simulation.")
NORTHWIND = ("Northwind group history.\n"
             "The Northwind group was founded by Ada Lindqvist in Uppsala in 2009.\n"
             "It makes tools for game studios and employs about forty people.")
BETA = ("Beta Engine history.\n"
        "Beta Engine version 1.0 shipped in 2021 and focuses on rendering large open worlds efficiently.")
MARS_A = ("Mars exploration.\n"
          "No human has ever walked on Mars; only robotic rovers have explored its surface so far.")
MARS_B = ("Crewed missions.\n"
          "Astronauts have walked on the Moon, but no crewed mission has landed on Mars yet.")
PAGES = {url: Document(url=url, title=title, text=text) for url, title, text in [
    ("https://a.org/alpha", "Alpha", ALPHA),
    ("https://n.org/northwind", "Northwind", NORTHWIND),
    ("https://b.org/beta", "Beta", BETA),
    ("https://mars.org/explore", "Mars", MARS_A),
    ("https://space.net/crewed", "Crewed", MARS_B),
]}


def hits(*urls):
    return [SearchHit(url=u, title=PAGES[u].title) for u in urls]


def passage_ids(user: str) -> dict[str, str]:
    """P id -> passage text, as the round's prompt shows them."""
    return {m.group(1): m.group(2) for m in re.finditer(r"^\[(P\d+)\] \(from [^)]*\)\n(.*?)(?=\n\n\[P|\Z)", user,
                                                       flags=re.MULTILINE | re.DOTALL)}


def pid(user: str, words: str) -> str:
    return next(p for p, text in passage_ids(user).items() if words in text)


def reply(facts=(), tldr="", tldr_claims=(), key_points=(), assumption="", follow_ups=()):
    return {
        "facts": [{"id": f, "passage_id": p, "quote": q} for f, p, q in facts],
        "answer": {"title": "Answer", "tldr": {"text": tldr, "claims": list(tldr_claims)},
                   "key_points": [{"term": t, "text": x, "claims": list(c)} for t, x, c in key_points]},
        "assumption": assumption,
        "follow_ups": list(follow_ups),
    }


@pytest.fixture
def rounds(settings):
    settings.mode = "rounds"
    settings.max_rounds = 2
    return settings


class WalledTools(FakeTools):
    """Pages under walled.com refuse us, as a site that blocks readers would."""

    async def fetch(self, ctx, url, title_hint=""):
        from retriever.pages import PageVerdict

        if "walled.com" in url:
            ctx.page_verdicts[url] = PageVerdict(state="blocked", reason="HTTP 403")
        return await super().fetch(ctx, url, title_hint)


async def run(settings, handler, results, question, default=None):
    llm = FakeLLM({"RoundReply": handler})
    tools = WalledTools(results, PAGES, default=default)
    events = []
    report = await ResearchPipeline(settings, llm=llm, tools=tools, on_event=lambda k, m: events.append((k, m))).run(
        question)
    return report, llm, tools, events


@pytest.mark.asyncio
async def test_a_one_round_answer_takes_one_model_call_and_nothing_else(rounds):
    question = "When was the Alpha Engine released?"

    def handler(user):
        return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                     tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"])

    report, llm, tools, _ = await run(rounds, handler, {question: hits("https://a.org/alpha")}, question)
    assert [name for name, _ in llm.calls] == ["RoundReply"]  # no plan, extraction, review or writing call
    assert tools.searched == [question, "Alpha Engine released"]  # the question and its keyword query (free engines only)
    first = llm.calls[0][1]
    assert "ANSWER SO FAR:\n(none yet)" in first and "[P1] (from Alpha)" in first
    assert report.draft.tldr.text == "Only one source says this (a.org): The Alpha Engine was released in March 2019."
    assert report.draft.tldr.claims == ["C1"]
    (claim,) = report.claims
    assert (claim.url, claim.quote) == ("https://a.org/alpha", "first released in March 2019 by the Northwind group")
    assert claim.start == ALPHA.index("first released")  # placed on the page, for the highlight link
    assert report.stats.review_rounds == 0 and report.stats.llm_calls == 1
    assert report.findings[0].subquestion_id == "R1" and report.findings[0].claim_ids == ["C1"]
    assert "March 2019" in report.markdown


@pytest.mark.asyncio
async def test_a_two_round_multi_hop_question_researches_the_follow_up_and_extends_the_answer(rounds):
    question = "Who founded the group that released the Alpha Engine?"
    follow_up = "Who founded the Northwind group?"

    def handler(user):
        if "founded by Ada" not in user:  # round 1: the Alpha page names the group, not its founder
            return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                         tldr="The Alpha Engine was released by the Northwind group.", tldr_claims=["F1"],
                         follow_ups=[follow_up])
        return reply(facts=[("F1", pid(user, "founded by Ada"), "The Northwind group was founded by Ada Lindqvist")],
                     tldr="Ada Lindqvist founded the Northwind group, which released the Alpha Engine.",
                     tldr_claims=["F1", "C1"])

    results = {question: hits("https://a.org/alpha"), follow_up: hits("https://n.org/northwind", "https://a.org/alpha")}
    report, llm, tools, _ = await run(rounds, handler, results, question)
    assert [name for name, _ in llm.calls] == ["RoundReply", "RoundReply"]
    assert follow_up in tools.searched and "founded Northwind group" in tools.searched  # its keyword query, free engines only
    second = llm.calls[1][1]
    assert "C1 [a.org]: “first released in March 2019 by the Northwind group”" in second
    assert '"text":"The Alpha Engine was released by the Northwind group."' in second  # the answer so far
    assert list(passage_ids(second)) == ["P2"]  # ids run on, and the Alpha passage is not shown again
    assert report.draft.tldr.claims == ["C2", "C1"]
    assert [f.subquestion_id for f in report.findings] == ["R1", "R2.1"]
    assert report.findings[1].claim_ids == ["C2"] and report.stats.review_rounds == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(("score", "answered"), [(0.1, False), (0.9, True)])
async def test_a_false_premise_is_not_answered_with_the_fixed_sentence(rounds, monkeypatch, score, answered):
    """The model states what the question assumes; HHEM judges it against every passage shown, and
    without two independent sites supporting it the question is not answered."""
    question = "Who was the first person to walk on Mars?"
    rounds.assumption_check, rounds.hhem_model = "hhem", "fake"
    hhem = FakeHHEM(score=score)
    monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: hhem)

    def handler(user):
        return reply(facts=[("F1", pid(user, "No human"), "No human has ever walked on Mars")],
                     tldr="No human has walked on Mars.", tldr_claims=["F1"], assumption="A human has walked on Mars.")

    results = {question: hits("https://mars.org/explore", "https://space.net/crewed")}
    report, llm, _, _ = await run(rounds, handler, results, question)
    assert len(llm.calls) == 1
    assert {hyp for _, hyp in hhem.pairs} == {"A human has walked on Mars."}
    assert {premise for premise, _ in hhem.pairs} == {MARS_A, MARS_B}  # every passage shown, as HHEM reads it
    if answered:
        assert report.draft is not None and report.stats.assumption_check == "confirmed by 2 of 2 sources"
    else:
        assert report.draft is None
        assert report.notices == [("No source found confirms what the question assumes: “A human has walked on "
                                   "Mars.” So it is not answered.")]
        assert report.notices[0] in report.markdown and "No human has walked" not in report.markdown


@pytest.mark.asyncio
async def test_a_statement_citing_the_wrong_passage_is_dropped(rounds):
    question = "When did the Alpha and Beta engines come out?"

    def handler(user):
        alpha, beta = pid(user, "March 2019"), pid(user, "shipped in 2021")
        assert alpha != beta  # the quote below is in alpha's passage, cited as beta's
        return reply(
            facts=[("F1", beta, "first released in March 2019 by the Northwind group"),  # the Alpha quote, Beta's id
                   ("F2", beta, "Beta Engine version 1.0 shipped in 2021")],
            tldr="Beta 1.0 shipped in 2021.", tldr_claims=["F2"],
            key_points=[("Alpha", "Alpha came out in March 2019.", ["F1"]), ("Beta", "Beta shipped in 2021.", ["F2"])],
        )

    results = {question: hits("https://a.org/alpha", "https://b.org/beta")}
    report, _, _, _ = await run(rounds, handler, results, question)
    assert [k.term for k in report.draft.key_points] == ["Beta"]
    assert report.stats.claims_extracted == 2 and report.stats.claims_quote_not_found == 1
    assert [c.quote for c in report.claims] == ["Beta Engine version 1.0 shipped in 2021"]
    assert report.stats.statements_removed == 1  # counted with the answer check's removals
    assert "Alpha came out" not in report.markdown


@pytest.mark.asyncio
async def test_the_round_limit_stops_the_follow_ups(rounds):
    rounds.max_rounds = 3
    pages = ["https://a.org/alpha", "https://n.org/northwind", "https://b.org/beta", "https://mars.org/explore"]
    results = {f"engine detail {n}": hits(url) for n, url in enumerate(pages, 1)}
    calls = []

    def handler(user):
        calls.append(user)
        n = len(calls)
        (first, text), *_ = passage_ids(user).items()
        quote = text.splitlines()[1][:60].rsplit(" ", 1)[0]
        return reply(facts=[("F1", first, quote)], tldr=f"Round {n} answer.", tldr_claims=["F1"],
                     follow_ups=[f"engine detail {n + 1}"])

    report, llm, tools, events = await run(rounds, handler, results, "engine detail 1")
    assert len(llm.calls) == 3 and report.stats.review_rounds == 2
    assert "engine detail 4" not in tools.searched  # the last round's follow-up is not researched
    assert ("stage", "Round limit (3) reached; not researched: engine detail 4") in events
    assert report.draft.tldr.text.endswith(": Round 3 answer.")
    assert [f.subquestion_id for f in report.findings] == ["R1", "R2.1", "R3.1"]


@pytest.mark.asyncio
@pytest.mark.parametrize(("score", "note"), [(0.9, False), (0.2, True)])
async def test_one_source_is_said_only_when_no_other_cited_site_supports_the_answer(rounds, monkeypatch, score, note):
    """simpleqa-2904's shape: the direct answer cites one site, and a quote from another site that
    names the same answer is cited by a key point. HHEM decides whether it supports the answer."""
    question = "Who was the first person to walk on the Moon?"
    rounds.answer_check, rounds.hhem_model = "hhem", "fake"
    monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: FakeHHEM(score=score))
    pages = {"https://mars.org/explore": PAGES["https://mars.org/explore"],
             "https://space.net/crewed": PAGES["https://space.net/crewed"]}

    def handler(user):
        return reply(facts=[("F1", pid(user, "Astronauts"), "Astronauts have walked on the Moon"),
                            ("F2", pid(user, "No human"), "only robotic rovers have explored its surface")],
                     tldr="Astronauts have walked on the Moon.", tldr_claims=["F1"],
                     key_points=[("Mars", "Only rovers have explored Mars.", ["F2"])])

    report, _, _, _ = await run(rounds, handler, {question: hits(*pages)}, question)
    assert report.stats.answer_sites == (1 if note else 2)
    assert report.draft.tldr.claims == (["C1"] if note else ["C1", "C2"])
    assert ("Only one source says this (space.net)" in report.markdown) is note


@pytest.mark.asyncio
async def test_a_follow_up_that_finds_nothing_new_ends_the_rounds(rounds):
    question = "When was the Alpha Engine released?"

    def handler(user):
        return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                     tldr="March 2019.", tldr_claims=["F1"], follow_ups=["Alpha Engine release date"])

    results = {question: hits("https://a.org/alpha"), "Alpha Engine release date": hits("https://a.org/alpha")}
    report, llm, _, _ = await run(rounds, handler, results, question)
    assert len(llm.calls) == 1  # the follow-up found only the passage already shown
    assert report.draft.tldr.text.endswith(": March 2019.") and report.findings[-1].status == "no_evidence"


@pytest.mark.asyncio
async def test_a_later_round_that_keeps_no_statement_leaves_the_last_answer(rounds):
    question = "When was the Alpha Engine released?"

    def handler(user):
        if "[P1]" in user:
            return reply(facts=[("F1", "P1", "first released in March 2019 by the Northwind group")],
                         tldr="March 2019.", tldr_claims=["F1"], follow_ups=["Who founded the Northwind group?"])
        return reply(facts=[("F1", "P2", "words that are on no page at all")], tldr="Made up.", tldr_claims=["F1"])

    results = {question: hits("https://a.org/alpha"), "Who founded the Northwind group?": hits("https://n.org/northwind")}
    report, llm, _, _ = await run(rounds, handler, results, question)
    assert len(llm.calls) == 2 and report.draft.tldr.text.endswith(": March 2019.")


@pytest.mark.asyncio
async def test_no_passages_at_all_gives_the_honest_empty_answer(rounds):
    report, llm, _, _ = await run(rounds, lambda user: reply(), {}, "What is zorbium?")
    assert llm.calls == [] and report.draft is None and "No verified answer" in report.markdown


def test_keep_facts_registers_only_quotes_found_in_the_passage_they_name(ctx):
    doc = PAGES["https://a.org/alpha"]
    shown = Shown(passages={"P1": Passage(id="P1", url=doc.url, title="Alpha", text=ALPHA, start=0)},
                  docs={doc.url: doc}, unit={"P1": "R1"})
    from retriever.models import RoundFact

    facts = [RoundFact(id="F1", passage_id="P1", quote="“written  mostly in Rust”"),  # quote marks, spacing
             RoundFact(id="F2", passage_id="P9", quote="written mostly in Rust"),  # no such passage
             RoundFact(id="f3", passage_id="[p1]", quote="written in Rust")]  # not the page's words
    kept = keep_facts(ctx, facts, shown, {})
    assert kept == {"F1": "C1"} and ctx.stats.claims_quote_not_found == 2
    assert ctx.claims["C1"].passage == ALPHA and ctx.claims["C1"].subquestion_id == "R1"


def test_cite_verified_maps_fact_ids_and_counts_the_items_it_drops():
    from retriever.models import AnswerDraft

    draft = AnswerDraft.model_validate(reply(tldr="A.", tldr_claims=["f1"],
                                             key_points=[("x", "B.", ["F2"]), ("y", "C.", ["F1", "C3"])])["answer"])
    draft.tldr.support = "agent_claim"  # whatever the model wrote there, the answer check decides
    cited, dropped = cite_verified(draft, {"F1": "C1"}, {"C1", "C3"})
    assert cited.tldr.claims == ["C1"] and cited.tldr.support == ""
    assert [(k.term, k.claims) for k in cited.key_points] == [("y", ["C1", "C3"])] and dropped == 1


def test_the_assumption_reads_a_table_passage_as_row_sentences():
    page = "Deputy Speakers\n\n| Order | Name |\n|---|---|\n| 13 | Mohammad Nawaz Khokhar |\n"
    doc = Document(url="https://w.org/t", title="T", text=page)
    row = "| 13 | Mohammad Nawaz Khokhar |"
    shown = Shown(passages={"P1": Passage(id="P1", url=doc.url, title="T", text=row, start=page.index(row))},
                  docs={doc.url: doc})
    (claim,) = passage_claims(shown)
    assert claim.row_sentence == claim.quote and "Order: 13; Name: Mohammad Nawaz Khokhar" in claim.quote


# One page, two facts: the passage answering the follow-up sits on the page round 1 read
STUDIO = ("Alpha Engine history.\n\n"
          "The Alpha Engine was first released in March 2019 by the Northwind group after four years of work "
          "on its physics core, and it is written mostly in Rust for game studios.\n\n"
          "Northwind group background.\n\n"
          "The Northwind group was founded by Ada Lindqvist in Uppsala in 2009 and it makes tools for "
          "game studios, employing about forty people across two offices today.")
STUDIO_PAGES = {**PAGES, "https://s.org/studio": Document(url="https://s.org/studio", title="Studio", text=STUDIO),
                "https://other.org/misc": Document(url="https://other.org/misc", title="Misc",
                                                   text="Misc notes.\nNothing about engines or founders here at all.")}


async def run_studio(settings, handler, results, question):
    llm = FakeLLM({"RoundReply": handler})
    tools = FakeTools(results, STUDIO_PAGES)
    report = await ResearchPipeline(settings, llm=llm, tools=tools, on_event=lambda k, m: None).run(question)
    return report, llm, tools


def studio_handler(follow_up):
    def handler(user):
        if "founded by Ada" in user:
            return reply(facts=[("F1", pid(user, "founded by Ada"), "The Northwind group was founded by Ada Lindqvist")],
                         tldr="Ada Lindqvist founded the Northwind group.", tldr_claims=["F1", "C1"])
        if "[P1]" in user:
            return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                         tldr="The Northwind group released the Alpha Engine.", tldr_claims=["F1"],
                         follow_ups=[follow_up])
        return reply()  # shown nothing that answers
    return handler


@pytest.mark.asyncio
@pytest.mark.parametrize("earlier", [True, False])
async def test_a_follow_up_chooses_from_the_pages_an_earlier_round_read(rounds, earlier):
    """gen-027/107/126 (2026-12-17): round 1 read the second hop's page (Röntgen's, Pelli's, Utzon's
    biography) but ranked the birthplace passage low against the first question. The follow-up ranks
    that page's passages against its own question, even when its search brings nothing new."""
    rounds.passages_per_subquestion = 1  # round 1 shows one passage of the page
    rounds.whole_page_words = 0
    rounds.passage_words = 40
    rounds.rerank_earlier_pages = earlier
    question = "When was the Alpha Engine released, and who founded its maker?"
    follow_up = "Who founded the Northwind group?"
    results = {question: [SearchHit(url="https://s.org/studio", title="Studio")],
               follow_up: [SearchHit(url="https://other.org/misc", title="Misc")]}  # the follow-up's search misses
    report, llm, _ = await run_studio(rounds, studio_handler(follow_up), results, question)
    first = llm.calls[0][1]
    assert "March 2019" in first and "founded by Ada" not in first  # round 1 exactly as before
    if earlier:
        assert len(llm.calls) == 2 and "founded by Ada" in llm.calls[1][1]
        assert report.draft.tldr.claims == ["C2", "C1"]
        assert report.findings[1].pages_read == ["https://other.org/misc"]  # pages read in that round only
    else:  # as before: the follow-up chooses from its own page only, which does not answer
        assert len(llm.calls) == 2 and "founded by Ada" not in llm.calls[1][1] and "Misc notes" in llm.calls[1][1]
        assert report.draft.tldr.claims == ["C1"]


@pytest.mark.asyncio
async def test_a_follow_up_whose_search_returns_nothing_still_chooses_from_earlier_pages(rounds):
    rounds.passages_per_subquestion = 1
    rounds.whole_page_words = 0
    rounds.passage_words = 40
    question = "When was the Alpha Engine released, and who founded its maker?"
    follow_up = "Who founded the Northwind group?"
    results = {question: [SearchHit(url="https://s.org/studio", title="Studio")]}  # no results for the follow-up
    report, llm, _ = await run_studio(rounds, studio_handler(follow_up), results, question)
    assert len(llm.calls) == 2 and "founded by Ada" in llm.calls[1][1]
    assert report.findings[1].status == "answered"


@pytest.mark.asyncio
async def test_parallel_follow_ups_see_the_same_earlier_pages_not_each_others(rounds):
    """Follow-ups of one round run together: each chooses from the earlier rounds' pages and its own,
    never from a sibling's, so what it sees does not depend on which one finished reading first."""
    rounds.max_followups_per_round = 2
    question = "Who made the Alpha and Beta engines?"
    ups = ["Who founded the Northwind group?", "When did Beta Engine ship?"]

    def handler(user):
        if "[P1]" in user:
            return reply(facts=[("F1", "P1", "first released in March 2019 by the Northwind group")],
                         tldr="Northwind made Alpha.", tldr_claims=["F1"], follow_ups=ups)
        return reply()

    results = {question: hits("https://a.org/alpha"), ups[0]: hits("https://n.org/northwind"),
               ups[1]: hits("https://b.org/beta")}
    report, _, _, _ = await run(rounds, handler, results, question)
    steps = [t for t in report.stats.timings if t["step"] == "passages"]
    assert [t["pages"] for t in steps] == [1, 2, 2]  # round 1; each follow-up: its own page + round 1's
    assert [t["earlier_pages"] for t in steps] == [0, 1, 1]


@pytest.mark.asyncio
async def test_failed_pages_are_forgotten_only_before_a_later_round(rounds, monkeypatch):
    import retriever.rounds as rounds_module

    calls = []
    monkeypatch.setattr(rounds_module, "forget_failures", lambda ctx: calls.append(ctx.stats.llm_calls) or [])
    question = "Who founded the group that released the Alpha Engine?"
    follow_up = "Who founded the Northwind group?"

    def handler(user):
        if "founded by Ada" not in user:
            return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                         tldr="Northwind.", tldr_claims=["F1"], follow_ups=[follow_up])
        return reply(facts=[("F1", pid(user, "founded by Ada"), "The Northwind group was founded by Ada Lindqvist")],
                     tldr="Ada Lindqvist.", tldr_claims=["F1"])

    results = {question: hits("https://a.org/alpha"), follow_up: hits("https://n.org/northwind")}
    await run(rounds, handler, results, question)
    assert calls == [1]  # once, after round 1's model call: never before round 1


@pytest.mark.asyncio
async def test_with_numbered_sentences_the_model_cites_ids_and_code_builds_the_quote(rounds):
    rounds.round_citations = "sentence"
    question = "When was the Alpha Engine released?"
    seen = []

    def handler(user):
        seen.append(user)
        assert re.search(r"\[P1\] \(from Alpha\)\n\{1\} Alpha Engine overview\.\n\{2\} The Alpha Engine was first", user)
        return {"facts": [{"id": "F1", "sentences": ["P1.2"]}],
                "answer": {"title": "Answer", "tldr": {"text": "The Alpha Engine was released in March 2019.",
                                                       "claims": ["F1"]}}}

    llm = FakeLLM({"RoundSentenceReply": handler})
    report = await ResearchPipeline(rounds, llm=llm, tools=FakeTools({question: hits("https://a.org/alpha")}, PAGES)
                                    ).run(question)
    assert [name for name, _ in llm.calls] == ["RoundSentenceReply"]
    assert len(seen) == 1
    (claim,) = report.claims
    sentence = "The Alpha Engine was first released in March 2019 by the Northwind group after four years of work."
    assert claim.quote == sentence and claim.start == ALPHA.index(sentence)  # the page's own words, placed
    assert report.draft.tldr.claims == ["C1"]


def test_keep_facts_with_sentence_ids_keeps_only_sentences_shown(ctx):
    from retriever.models import RoundSentenceFact

    doc = PAGES["https://a.org/alpha"]
    shown = Shown(passages={"P1": Passage(id="P1", url=doc.url, title="Alpha", text=ALPHA, start=0)},
                  docs={doc.url: doc}, unit={"P1": "R1"})
    facts = [RoundSentenceFact(id="F1", sentences=["P1.2", "[P1.3]"]),  # a run of two sentences
             RoundSentenceFact(id="F2", sentences=["P1.9"]),  # no such sentence
             RoundSentenceFact(id="F3", sentences=["P7.1"]),  # no such passage
             RoundSentenceFact(id="F4", sentences=["P1.1", "P1.4"]),  # out of range end: the first is kept
             RoundSentenceFact(id="F5", sentences=[])]
    kept = keep_facts(ctx, facts, shown, {})
    assert kept == {"F1": "C1", "F4": "C2"} and ctx.stats.claims_quote_not_found == 3
    assert ctx.claims["C1"].quote == " ".join(ALPHA.split("\n", 1)[1].split())  # layout folded, as for quotes
    assert ctx.claims["C2"].quote == "Alpha Engine overview."


@pytest.mark.parametrize("fact", [RoundSentenceFact(id="F1", sentences=["[c1]"]),
                                  RoundFact(id="F1", passage_id="C1", quote="established around 1961")])
def test_a_fact_that_names_one_already_verified_is_that_fact(ctx, fact):
    """A follow-up answered from an earlier answer's fact: it was thrown out, and the answer with it."""
    quote = "The oldest hostel is Shivalik Hostel, established around 1961."
    ctx.add_claim(VerifiedClaim(claim=quote, quote=quote, url="https://old.example/", domain="old.example"))
    kept = keep_facts(ctx, [fact], Shown(), {})
    assert kept == {"F1": "C1"} and list(ctx.claims) == ["C1"]
    assert ctx.stats.claims_extracted == 0  # nothing new was read out of a page
    draft = AnswerDraft(title="t", tldr=Cited(text="Shivalik Hostel was established around 1961.", claims=["F1"]))
    answer, dropped = cite_verified(draft, kept, set(ctx.claims))
    assert answer.tldr.claims == ["C1"] and dropped == 0


def test_a_fact_naming_an_id_never_verified_is_still_thrown_out(ctx):
    facts = [RoundSentenceFact(id="F1", sentences=["C1"]), RoundSentenceFact(id="F2", sentences=[]),
             RoundSentenceFact(id="F3", sentences=["P9.1"])]
    assert keep_facts(ctx, facts, Shown(), {}) == {} and ctx.stats.claims_quote_not_found == 3


def test_the_round_prompt_asks_for_quotes_or_sentence_ids():
    from retriever.prompts import ROUND_QUOTE_FACTS, ROUND_SENTENCE_FACTS, ROUND_SYSTEM

    for facts in (ROUND_QUOTE_FACTS, ROUND_SENTENCE_FACTS):
        text = ROUND_SYSTEM.format(today="2026-12-18", max_followups=2, sentence_note="", facts_step=facts)
        assert facts in text and "{facts_step}" not in text and "{today}" not in text


@pytest.mark.asyncio
async def test_blocked_sites_are_listed_and_the_model_can_point_the_reader_to_one(rounds):
    question = "When was the Alpha Engine released?"
    blocked = SearchHit(url="https://walled.com/alpha", title="Alpha Engine news")

    def handler(user):
        assert "SITES THAT BLOCKED US (could not be read):\nS1 Alpha Engine news (walled.com)\n\nPASSAGES:" in user
        assert "a.org" not in user.split("PASSAGES:")[0]  # a site that was read is not listed
        return {**reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                        tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"]),
                "more_sites": ["S1", "S9"]}  # S9 was never listed

    report, *_ = await run(rounds, handler, {question: [*hits("https://a.org/alpha"), blocked]}, question)
    assert [(s.url, s.blocked) for s in report.more_sites] == [("https://walled.com/alpha", True)]
    assert ("- [Alpha Engine news](https://walled.com/alpha) (we were blocked from reading this site; you can open "
            "it to read about it)") in report.markdown


def test_only_blocked_sites_are_numbered_and_every_round_lists_them():
    from retriever.rounds import note_sites, sites_text

    shown = Shown()
    doc = PAGES["https://a.org/alpha"]
    found = [SearchHit(url=doc.url, title="x"), SearchHit(url="https://b.org/gone", title="Gone"),
             SearchHit(url="https://c.org/unused", title="Unused"), SearchHit(url="https://d.org/down", title="Down"),
             SearchHit(url="https://b.org/more", title="More")]
    note_sites(shown, found, {doc.url: "read", "https://b.org/gone": "blocked", "https://c.org/unused": "not needed",
                              "https://d.org/down": "failed", "https://b.org/more": "skipped"}, {doc.url: doc})
    assert sites_text(shown) == "S1 Gone (b.org)\nS2 More (b.org)"  # read, not needed and failed pages stay out
    note_sites(shown, found[:2], {doc.url: "read", "https://b.org/gone": "blocked"}, {doc.url: doc})  # a later round
    assert sites_text(shown) == "S1 Gone (b.org)\nS2 More (b.org)" and list(shown.sites) == ["S1", "S2"]
    gone = Document(url="https://b.org/gone", title="Gone", text="Now readable.")
    note_sites(shown, found[1:2] + [SearchHit(url="https://e.org/x", title="X")],
               {gone.url: "read", "https://e.org/x": "blocked"}, {gone.url: gone})  # read after all: leaves the list
    assert sites_text(shown) == "S2 More (b.org)\nS3 X (e.org)"


def test_no_blocked_site_means_no_sites_section():
    from retriever.rounds import round_user

    assert "BLOCKED" not in round_user("Q?", "(none yet)", "(none yet)", "", "[P1] a\ntext")
    assert "SITES THAT BLOCKED US (could not be read):\nS1 X (e.org)\n\nPASSAGES:" in round_user(
        "Q?", "(none yet)", "(none yet)", "S1 X (e.org)", "[P1] a\ntext")


@pytest.mark.asyncio
async def test_a_remark_is_shown_apart_as_the_agents_note_and_never_as_a_sourced_statement(rounds):
    from retriever.render import REMARKS_TEXT, REMARKS_TITLE, render_html

    question = "When was the Alpha Engine released?"
    remark = "The sources do not say when version 2 came out."

    def handler(user):
        return {**reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                        tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"]),
                "remarks": [f"  {remark} ", remark, ""]}  # padded, repeated and empty: one remark is kept

    report, *_ = await run(rounds, handler, {question: hits("https://a.org/alpha")}, question)
    assert report.remarks == [remark]
    md = report.markdown
    assert f"**{REMARKS_TITLE}** ({REMARKS_TEXT}):\n\n- {remark}\n" in md  # its own block, a plain line, no mark
    assert md.count(remark) == 1  # not in the answer, not in the evidence list
    assert md.index(remark) > md.index("March 2019")  # under the answer
    assert all(remark not in c.model_dump_json() for c in report.claims)
    assert remark not in report.draft.model_dump_json()  # never a statement, so never cited or checked
    page = render_html(report.question, report.draft, {c.id: c for c in report.claims}, report.findings,
                       report.stats, report.notices, report.remarks)
    assert "<div class=remarks>" in page and f"<li>{remark}</li>" in page


@pytest.mark.asyncio
async def test_remarks_go_with_the_answer_they_came_with_and_show_when_there_is_no_answer(rounds):
    question = "When was the Alpha Engine released?"
    follow_up = "When did Alpha Engine 2 come out?"

    def handler(user):
        if "ANSWER SO FAR:\n(none yet)" in user:
            return {**reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                            tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"],
                            follow_ups=[follow_up]), "remarks": ["Version 2 is not covered yet."]}
        return {**reply(tldr="Unsupported."), "remarks": ["A remark of an answer that kept nothing."]}

    results = {question: hits("https://a.org/alpha"), follow_up: hits("https://a.org/alpha")}
    report, *_ = await run(rounds, handler, results, question)
    assert report.remarks == ["Version 2 is not covered yet."]  # the second answer kept no statement: not used

    def none(user):
        return {**reply(), "remarks": ["The pages read do not give a release date."]}

    report, *_ = await run(rounds, none, {question: hits("https://a.org/alpha")}, question)
    assert report.draft is None and report.remarks == ["The pages read do not give a release date."]
    assert "- The pages read do not give a release date." in report.markdown


def test_the_round_prompt_puts_what_the_facts_leave_out_in_remarks():
    from retriever.models import RoundReply
    from retriever.prompts import ROUND_SYSTEM

    assert "6. remarks:" in ROUND_SYSTEM and "say what they leave out in remarks, not in the answer" in ROUND_SYSTEM
    assert "remarks" in RoundReply.model_json_schema()["properties"]
