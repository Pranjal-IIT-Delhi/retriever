import re

import pytest

from retriever.models import Document, SearchHit
from retriever.pipeline import ResearchPipeline
from tests.conftest import FakeLLM, FakeTools

A_TEXT = (
    "Alpha Engine overview.\n"
    "The Alpha Engine was first released in March 2019 by the Northwind group after four years of work.\n"
    "It is written mostly in Rust and is used by several game studios for physics simulation."
)
B_TEXT = (
    "Beta Engine history.\n"
    "Beta Engine version 1.0 shipped in 2021 and focuses on rendering large open worlds efficiently.\n"
    "Its licence is permissive and it runs on consoles as well as desktop computers."
)
PAGES = {
    "https://a.org/alpha": Document(url="https://a.org/alpha", title="Alpha", text=A_TEXT),
    "https://b.org/beta": Document(url="https://b.org/beta", title="Beta", text=B_TEXT),
}
RESULTS = {
    "alpha engine release": [SearchHit(url="https://a.org/alpha", title="Alpha")],
    "beta engine release": [SearchHit(url="https://b.org/beta", title="Beta")],
    "alpha engine language": [SearchHit(url="https://a.org/alpha", title="Alpha")],
}


def plan_handler(user):
    return {
        "understanding": "Compare release years",
        "language": "English",
        "clarification_question": "",
        "sub_questions": [
            {"id": "a", "question": "When was the Alpha Engine released?", "search_queries": ["alpha engine release"]},
            {"id": "b", "question": "When was the Beta Engine released?", "search_queries": ["beta engine release"]},
            {"id": "c", "question": "What language is Alpha written in?", "search_queries": ["x"], "depends_on": ["a"]},
        ],
    }


def extract_handler(user):
    if "When was the Alpha Engine released" in user:
        return {"claims": [
            {"claim": "Alpha Engine was released in March 2019.", "quote": "first released in March 2019 by the Northwind group", "passage_id": "P1"},
            {"claim": "Alpha Engine won an award in 2020.", "quote": "the engine won the golden award in 2020", "passage_id": "P1"},
        ]}
    if "When was the Beta Engine released" in user:
        return {"claims": [{"claim": "Beta Engine 1.0 shipped in 2021.", "quote": "Beta Engine version 1.0 shipped in 2021", "passage_id": "P1"}]}
    if "What language is Alpha" in user:
        return {"claims": [{"claim": "Alpha Engine is written mostly in Rust.", "quote": "It is written mostly in Rust", "passage_id": "P1"}]}
    return {"claims": []}


def writer_handler(user):
    ids = re.findall(r"^(C\d+) \[", user, flags=re.MULTILINE)
    return {
        "title": "Alpha vs Beta",
        "tldr": {"text": "Alpha came first (2019); Beta followed in 2021.", "claims": ids[:2]},
        "sections": ["table", "key_points"],
        "table": {"title": "Release years", "columns": ["Engine", "Released"], "rows": [
            {"cells": ["Alpha", "2019"], "claims": [ids[0]]},
            {"cells": ["Beta", "2021"], "claims": [ids[1]]},
        ]},
        "key_points": [
            {"term": "Language", "text": "Alpha is written in Rust.", "claims": [ids[-1]]},
            {"term": "Invented", "text": "Gamma is faster.", "claims": ["C99"]},
        ],
    }


def handlers(**overrides):
    h = {
        "Plan": plan_handler,
        "QueryRewrite": lambda u: {"search_queries": ["alpha engine language"]},
        "ClaimExtraction": extract_handler,
        "Review": lambda u: {"done": True, "missing": "", "follow_ups": []},
        "AnswerDraft": writer_handler,
    }
    h.update(overrides)
    return h


@pytest.mark.asyncio
async def test_end_to_end_answer_contains_only_verified_facts(settings):
    llm = FakeLLM(handlers())
    tools = FakeTools(RESULTS, PAGES)
    events = []
    report = await ResearchPipeline(settings, llm=llm, tools=tools, on_event=lambda k, m: events.append(k)).run(
        "Which came first, Alpha or Beta engine?"
    )
    md = report.markdown
    assert [c.claim for c in report.claims] == [
        "Alpha Engine was released in March 2019.",
        "Beta Engine 1.0 shipped in 2021.",
        "Alpha Engine is written mostly in Rust.",
    ]
    assert "golden award" not in md and "Gamma" not in md
    assert report.stats.claims_extracted == 4 and report.stats.claims_quote_not_found == 1
    assert "| Alpha | 2019 |" in md and "#:~:text=" in md
    # the dependent sub-question used facts from its dependency to rewrite its queries
    assert "alpha engine language" in tools.searched
    rewrite_prompt = next(u for name, u in llm.calls if name == "QueryRewrite")
    assert "March 2019" in rewrite_prompt
    assert {f.status for f in report.findings} == {"answered"}
    assert "plan" in events and "verified" in events


@pytest.mark.asyncio
async def test_clarification_question_is_asked_and_used(settings):
    asked = []
    first = {"value": True}

    def plan(user):
        if first["value"]:
            first["value"] = False
            return {"understanding": "?", "language": "English", "clarification_question": "Which Alpha do you mean?", "sub_questions": []}
        assert "THE USER CLARIFIED: the game engine" in user
        return plan_handler(user)

    async def ask(q):
        asked.append(q)
        return "the game engine"

    llm = FakeLLM(handlers(Plan=plan))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, PAGES), ask_user=ask).run("Alpha?")
    assert asked == ["Which Alpha do you mean?"]
    assert len(report.claims) == 3


@pytest.mark.asyncio
async def test_reviewer_follow_ups_are_researched(settings):
    reviews = iter([
        {"done": False, "missing": "language", "follow_ups": [
            {"id": "new", "question": "What language is Alpha written in?", "search_queries": ["alpha engine language"]}
        ]},
        {"done": True, "missing": "", "follow_ups": []},
    ])

    def plan(user):
        p = plan_handler(user)
        p["sub_questions"] = p["sub_questions"][:2]
        return p

    llm = FakeLLM(handlers(Plan=plan, Review=lambda u: next(reviews)))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, PAGES)).run("Alpha vs Beta?")
    assert [f.subquestion_id for f in report.findings] == ["S1", "S2", "R1.1"]
    assert report.stats.review_rounds == 2
    assert any("Rust" in c.claim for c in report.claims)


@pytest.mark.asyncio
async def test_no_verified_claims_gives_honest_empty_answer(settings):
    llm = FakeLLM(handlers(ClaimExtraction=lambda u: {"claims": []}))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, PAGES)).run("Alpha vs Beta?")
    assert report.draft is None
    assert "No verified answer" in report.markdown
    assert "AnswerDraft" not in [name for name, _ in llm.calls]


@pytest.mark.asyncio
async def test_budget_runs_out_but_answer_is_still_written(settings):
    settings.max_llm_calls = 6  # 3 for research (plan + 2 extractions), 3 reserved for the answer
    llm = FakeLLM(handlers())
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, PAGES)).run("Alpha vs Beta?")
    statuses = {f.subquestion_id: f.status for f in report.findings}
    assert statuses == {"S1": "answered", "S2": "answered", "S3": "error"}
    assert report.draft is not None
    assert "Review" not in [name for name, _ in llm.calls]


@pytest.mark.asyncio
async def test_runs_do_not_share_state(settings):
    pipeline = ResearchPipeline(settings, llm=FakeLLM(handlers()), tools=FakeTools(RESULTS, PAGES))
    first = await pipeline.run("Alpha vs Beta?")
    second = await pipeline.run("Alpha vs Beta?")
    assert first.stats.llm_calls == second.stats.llm_calls
    assert [c.id for c in second.claims] == ["C1", "C2", "C3"]


def test_cli_treats_command_words_inside_questions_as_questions(monkeypatch):
    from retriever import cli

    seen = []
    monkeypatch.setattr(cli, "_command", lambda name, argv: seen.append(("cmd", name)))
    monkeypatch.setattr(cli, "_ask", lambda argv: seen.append(("ask", argv)))
    cli.main(["doctor"])
    cli.main(["web", "--port", "9000"])
    cli.main(["setup", "a", "vpn", "on", "linux?"])
    assert seen == [("cmd", "doctor"), ("cmd", "web"), ("ask", ["setup", "a", "vpn", "on", "linux?"])]


@pytest.mark.asyncio
async def test_pages_found_for_the_question_as_written_are_read(settings):
    """simpleqa-841 (2026-12-13 baseline): the planner's queries found nothing, the question as
    written found the answer, and no page was read. The planned sub-questions now also use the
    question's own results."""
    question = "In what year did the city parade first name a person of color as grand marshal?"
    page = Document(url="https://p.org/parade", title="Parade",
                    text="Parade history.\nIn 1983 the parade first named a person of color as grand marshal.")

    def plan(user):
        return {"understanding": "x", "language": "English", "clarification_question": "",
                "sub_questions": [{"id": "S1", "question": "First grand marshal of color?",
                                   "search_queries": ["grand marshal history"]}]}

    def extract(user):
        if "1983" not in user:
            return {"claims": []}
        return {"claims": [{"claim": "The first was named in 1983.",
                            "quote": "In 1983 the parade first named a person of color as grand marshal", "passage_id": "P1"}]}

    tools = FakeTools({question: [SearchHit(url=page.url, title="Parade")]}, {page.url: page})
    llm = FakeLLM(handlers(Plan=plan, ClaimExtraction=extract))
    report = await ResearchPipeline(settings, llm=llm, tools=tools).run(question)
    assert tools.searched == [question, "grand marshal history", question]
    assert page.url in tools.fetched
    assert [c.claim for c in report.claims] == ["The first was named in 1983."]


@pytest.mark.asyncio
async def test_follow_ups_do_not_repeat_the_question_as_written(settings):
    tools = FakeTools(RESULTS, PAGES)
    follow = {"done": False, "missing": "x", "follow_ups": [{"id": "f1", "question": "More?", "search_queries": ["more"]}]}
    llm = FakeLLM(handlers(Review=lambda u: follow))
    await ResearchPipeline(settings, llm=llm, tools=tools).run("Which came first, Alpha or Beta engine?")
    i = tools.searched.index("more")
    assert "Which came first, Alpha or Beta engine?" not in tools.searched[i:]


class FixedHHEM:
    """A fake HHEM that gives every statement the same score."""

    def __init__(self, score: float):
        self.value = score

    def score(self, pairs):
        return [self.value for _ in pairs]


@pytest.mark.asyncio
async def test_a_low_hhem_score_starts_no_new_search_read_or_round_and_the_mark_reaches_the_answer(settings, monkeypatch):
    """HHEM is a flag, never a gate (2026-12-15): a statement it scores low was already backed by
    a quote found in its passage, so it is kept and marked; nothing is searched, read or written
    again because of it."""
    import json

    settings.answer_check, settings.hhem_model = "hhem", "fake"
    runs = {}
    for value in (0.9, 0.1):
        model = FixedHHEM(value)
        monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args, model=model: model)
        llm, tools = FakeLLM(handlers()), FakeTools(RESULTS, PAGES)
        report = await ResearchPipeline(settings, llm=llm, tools=tools).run("Which came first, Alpha or Beta engine?")
        runs[value] = (report, [name for name, _ in llm.calls], tools.searched, tools.fetched)
    (high, *high_work), (low, *low_work) = runs[0.9], runs[0.1]
    assert low_work == high_work  # the same model calls, searches and page reads
    assert low_work[0].count("AnswerDraft") == 1 and low.stats.review_rounds == high.stats.review_rounds
    s = low.stats
    assert s.statements_checked == 4 and s.statements_removed == 0 and s.statements_agent_claim == 4
    assert high.stats.statements_agent_claim == 0
    # the final answer shows it: Markdown, HTML and the JSON report
    assert low.markdown.count("agent's claim, not confirmed by the cited source; HHEM 0.10") == 4
    assert "agent's claim" not in high.markdown
    assert "4 shown as the agent's claim" in low.markdown
    from retriever.render import render_html

    html = render_html(low.question, low.draft, {c.id: c for c in low.claims}, low.findings, low.stats)
    assert html.count('class="agent-claim"') == 4
    data = json.loads(low.model_dump_json())
    assert (data["draft"]["tldr"]["support"], data["draft"]["tldr"]["support_score"]) == ("agent_claim", 0.1)
    assert json.loads(high.model_dump_json())["draft"]["tldr"]["support"] == "source"
    assert "passage" not in data["claims"][0]  # the passage text is for the check only, not saved
