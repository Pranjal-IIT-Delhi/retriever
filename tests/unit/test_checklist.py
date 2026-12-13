"""Phase 1c: the live plan checklist (decision 8), in the pipeline, the terminal and the web page."""

from __future__ import annotations

import io
import json

import pytest
from rich.console import Console

from retriever import framework
from retriever.checklist import Checklist, describe, summary
from retriever.models import Finding
from retriever.pipeline import ResearchPipeline
from tests.conftest import FakeLLM, FakeTools
from tests.unit.test_framework import PAGES as KITE_PAGES
from tests.unit.test_framework import FakeReader, frame, framework_settings, hits, writer  # noqa: F401
from tests.unit.test_pipeline import PAGES, RESULTS, handlers, plan_handler

# --- the checklist itself --------------------------------------------------------------------------


def test_items_are_added_once_in_order_and_follow_ups_go_before_writing():
    events = []
    c = Checklist(lambda kind, message: events.append((kind, json.loads(message))))
    c.add("S1", "When?", "planned")
    c.add("write", "Write", "writing")
    c.add("S1", "When, again?", "planned")  # already there: ignored
    c.add("R1.1", "Which language?", "follow-up", before="write")
    assert [i.id for i in c.items] == ["S1", "R1.1", "write"]
    assert c.items[0].text == "When?"
    assert len(events) == 3 and all(kind == "checklist" for kind, _ in events)
    assert [i["id"] for i in events[-1][1]] == ["S1", "R1.1", "write"]  # each event carries the whole list


@pytest.mark.parametrize(("finding", "state", "facts"), [
    (Finding(subquestion_id="S1", question="When?", status="answered", claim_ids=["C1", "C2"], queries=["q"], pages_read=["u"]), "done", 2),
    (Finding(subquestion_id="S1", question="When?", status="no_evidence", note="nothing found"), "nothing", 0),
    (Finding(subquestion_id="S1", question="When?", status="error", note="budget"), "error", 0),
])
def test_a_research_step_ends_in_the_state_its_finding_records(finding, state, facts):
    c = Checklist()
    c.add("S1", "When?", "planned")
    c.update("S1", state="searching")
    c.finish_research(finding)
    item = c.items[0]
    assert (item.state, item.facts, item.searches, item.pages, item.note) == (
        state, facts, finding.queries, len(finding.pages_read), finding.note)


def test_closing_marks_what_never_ran_as_skipped_and_the_summary_counts_research_steps():
    c = Checklist()
    for i, kind in (("S1", "planned"), ("S2", "planned"), ("S3", "planned"), ("write", "writing")):
        c.add(i, i, kind)
    c.update("S1", state="done", facts=1)
    c.update("S2", state="nothing")
    c.update("write", state="done")
    c.close()
    assert [i.state for i in c.items] == ["done", "nothing", "skipped", "done"]
    assert c.summary() == "1 of 3 research steps found verified facts · 1 found nothing · 1 skipped"
    assert summary([]) == "0 of 0 research steps found verified facts"


def test_unknown_ids_and_unchanged_closes_send_nothing():
    events = []
    c = Checklist(lambda kind, message: events.append(kind))
    c.update("missing", state="done")
    c.close()
    c.clear()
    assert events == []


def test_each_state_reads_as_one_line():
    c = Checklist()
    c.add("S1", "When was Alpha released?", "planned")
    c.update("S1", state="searching", searches=["alpha release", "alpha 2019"])
    assert describe(c.items[0]) == ("◔", "S1: When was Alpha released?", "searching: alpha release; alpha 2019")
    c.update("S1", state="done", facts=1, pages=2)
    assert describe(c.items[0].model_dump()) == ("✓", "S1: When was Alpha released?", "1 verified fact from 2 read")
    c.add("R1.1", "Which language?", "follow-up")
    c.update("R1.1", state="nothing")
    assert describe(c.items[1]) == ("–", "R1.1: Which language? (follow-up)", "nothing verified found")
    c.add("check", "Check each statement", "checking")
    c.update("check", state="done", note="hhem")
    assert describe(c.items[2]) == ("✓", "Check each statement", "hhem")


# --- the checklist in a run ------------------------------------------------------------------------


def research(report):
    return {i.id: i for i in report.checklist if i.kind in ("planned", "follow-up")}


@pytest.mark.asyncio
async def test_the_final_checklist_matches_the_findings_and_the_stats(settings):
    events = []
    report = await ResearchPipeline(
        settings, llm=FakeLLM(handlers()), tools=FakeTools(RESULTS, PAGES), on_event=lambda k, m: events.append((k, m))
    ).run("Which came first, Alpha or Beta engine?")
    assert [i.id for i in report.checklist] == ["S1", "S2", "S3", "write", "check"]
    items = research(report)
    for f in report.findings:
        assert items[f.subquestion_id].state == "done"
        assert items[f.subquestion_id].facts == len(f.claim_ids)
        assert items[f.subquestion_id].searches == f.queries
    assert sum(i.facts for i in items.values()) == len(report.claims)
    assert [i.state for i in report.checklist[-2:]] == ["done", "done"]
    assert report.checklist[-1].note == "answer check off"  # the unit-test settings turn the check off
    # the run sent the checklist as it changed, and every state it passed through is a known one
    lists = [json.loads(m) for k, m in events if k == "checklist"]
    seen = {(i["id"], i["state"]) for items in lists for i in items}
    assert {("S1", "waiting"), ("S1", "searching"), ("S1", "done"), ("write", "working"), ("check", "working")} <= seen
    assert lists[-1] == [i.model_dump() for i in report.checklist]


@pytest.mark.asyncio
async def test_follow_ups_appear_before_writing(settings):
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
    assert [(i.id, i.kind) for i in report.checklist] == [
        ("S1", "planned"), ("S2", "planned"), ("R1.1", "follow-up"), ("write", "writing"), ("check", "checking")]
    assert research(report)["R1.1"].state == "done"


@pytest.mark.asyncio
async def test_a_budget_cut_shows_as_failed_steps_not_as_waiting(settings):
    settings.max_llm_calls = 6
    report = await ResearchPipeline(settings, llm=FakeLLM(handlers()), tools=FakeTools(RESULTS, PAGES)).run("Alpha vs Beta?")
    assert {i.id: i.state for i in research(report).values()} == {"S1": "done", "S2": "done", "S3": "error"}
    assert not [i for i in report.checklist if i.state not in ("done", "nothing", "error", "skipped")]


@pytest.mark.asyncio
async def test_nothing_verified_leaves_no_step_marked_done(settings):
    llm = FakeLLM(handlers(ClaimExtraction=lambda u: {"claims": []}))
    report = await ResearchPipeline(settings, llm=llm, tools=FakeTools(RESULTS, PAGES)).run("Alpha vs Beta?")
    assert {i.state for i in research(report).values()} == {"nothing"}
    assert summary(report.checklist).startswith("0 of 3 research steps")


@pytest.mark.asyncio
async def test_framework_slots_are_checklist_items(framework_settings, monkeypatch):  # noqa: F811
    monkeypatch.setattr(framework, "load_reader", lambda *a: FakeReader(["3.2 metres"]))
    llm = FakeLLM({"QuestionFrame": frame(entity="the Falcon kite", attribute="wingspan"), "ShortAnswer": writer})
    tools = FakeTools({"the Falcon kite wingspan": hits("https://kites.example/falcon")}, KITE_PAGES)
    report = await ResearchPipeline(framework_settings, llm=llm, tools=tools).run("How wide is the Falcon kite?")
    items = research(report)
    assert len(items) == 1
    (item,) = items.values()
    assert item.state == "done" and item.facts == 1 and item.searches == ["the Falcon kite wingspan"]
    assert {f.subquestion_id for f in report.findings} == set(items)


@pytest.mark.asyncio
async def test_a_framework_hand_over_to_the_planner_restarts_the_checklist(framework_settings, monkeypatch):  # noqa: F811
    monkeypatch.setattr(framework, "load_reader", lambda *a: FakeReader([]))
    llm = FakeLLM(handlers(QuestionFrame=lambda user: {"type": "other"}))
    report = await ResearchPipeline(framework_settings, llm=llm, tools=FakeTools(RESULTS, PAGES)).run(
        "Which came first, Alpha or Beta engine?")
    assert [i.id for i in report.checklist] == ["S1", "S2", "S3", "write", "check"]


# --- where people see it ---------------------------------------------------------------------------


def test_piped_output_prints_one_plain_line_per_change():
    from retriever.cli import Progress

    out = io.StringIO()
    progress = Progress(Console(file=out, force_terminal=False, width=40))  # long lines are not wrapped
    c = Checklist(progress.on_event)
    c.add("S1", "When was Alpha released?", "planned")
    c.add("S2", "When was Beta released?", "planned")
    c.update("S1", state="searching", searches=["alpha release"])
    progress.on_event("plan", "Plan: 2 steps")  # the checklist shows the plan and the running step: not printed twice
    progress.on_event("subquestion", "S1: When was Alpha released?")
    progress.on_event("verified", "2 facts verified")
    c.update("S1", state="done", facts=2)
    progress.stop()
    assert out.getvalue().splitlines() == [
        "○ S1: When was Alpha released?",
        "○ S2: When was Beta released?",
        "◔ S1: When was Alpha released? — searching: alpha release",
        "2 facts verified",
        "✓ S1: When was Alpha released? — 2 verified facts",
    ]


def test_a_terminal_redraws_the_checklist_in_place():
    from retriever.cli import Progress

    out = io.StringIO()
    progress = Progress(Console(file=out, force_terminal=True, width=100))
    c = Checklist(progress.on_event)
    c.add("S1", "When was Alpha released?", "planned")
    c.update("S1", state="done", facts=1)
    assert progress.live is not None
    progress.stop()
    assert progress.live is None
    assert "1 verified fact" in out.getvalue()


def test_the_web_page_draws_the_checklist_and_folds_it_under_the_answer(settings, monkeypatch):
    from retriever import web
    from tests.unit.test_web import get

    class Pipeline(ResearchPipeline):
        def __init__(self, s, on_event=None):
            super().__init__(s, llm=FakeLLM(handlers()), tools=FakeTools(RESULTS, PAGES), on_event=on_event)

    monkeypatch.setattr(web, "ResearchPipeline", Pipeline)
    srv = web.ResearchServer(0, settings_factory=lambda depth: settings)
    import threading

    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        status, page = get(srv, "/")
        assert status == 200
        assert "id=\"plan\"" in page and "data.kind === 'checklist'" in page and "<details>" not in page
        assert "createElement('details')" in page
        status, body = get(srv, f"/api/ask?q=Alpha%20or%20Beta%3F&token={srv.token}")
    finally:
        srv.shutdown()
        srv.server_close()
    events = [block.split("\n", 1) for block in body.strip().split("\n\n")]
    progress = [json.loads(data.removeprefix("data: ")) for head, data in events if head == "event: progress"]
    assert any(p["kind"] == "checklist" for p in progress)
    answer = json.loads(next(data.removeprefix("data: ") for head, data in events if head == "event: answer"))
    assert [i["id"] for i in answer["checklist"]] == ["S1", "S2", "S3", "write", "check"]
    assert answer["checklist_summary"] == "3 of 3 research steps found verified facts"


@pytest.mark.asyncio
async def test_the_check_step_says_how_many_statements_were_checked_and_removed(settings, monkeypatch):
    from retriever import pipeline

    async def check(ctx, draft):
        ctx.stats.answer_check, ctx.stats.statements_checked, ctx.stats.statements_removed = "hhem", 6, 2
        return draft

    monkeypatch.setattr(pipeline, "check_answer", check)
    settings.answer_check = "hhem"
    report = await ResearchPipeline(settings, llm=FakeLLM(handlers()), tools=FakeTools(RESULTS, PAGES)).run("Alpha vs Beta?")
    assert report.checklist[-1].note == "6 statements checked, 2 removed"
    assert (report.stats.statements_checked, report.stats.statements_removed) == (6, 2)
