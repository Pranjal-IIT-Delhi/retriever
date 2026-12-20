"""The fallback model (fallback.py, Phase 10): one plain call for each part no source answered, shown
as "From an external model, not checked against a source", never a citation, never counted as
verified, never checked; off with model_fallback no, and silent when the premise does not hold."""

from __future__ import annotations

import pytest

from retriever.fallback import LABEL
from retriever.models import ExternalAnswer, RunStats
from retriever.pipeline import ResearchPipeline
from retriever.render import render_html, render_markdown
from tests.conftest import FakeLLM, FakeTools
from tests.unit.test_grounding import FakeHHEM
from tests.unit.test_rounds import PAGES, hits, pid, reply

ANSWER = "The Gamma Engine was released in 2031, as far as I know."


@pytest.fixture
def rounds(settings):
    settings.mode = "rounds"
    settings.max_rounds = 2
    settings.fallback_llm_base_url = "https://fallback.example/v1"
    settings.fallback_llm_model = "small-model"
    settings.fallback_llm_api_key = "key"
    return settings


class FakeAsk:
    def __init__(self, text=ANSWER, fail=False):
        self.text, self.fail, self.asked = text, fail, []

    async def __call__(self, system, question):
        self.asked.append((system, question))
        if self.fail:
            raise RuntimeError("server down")
        return self.text


async def run(settings, handler, results, question, ask):
    llm = FakeLLM({"RoundReply": handler})
    tools = FakeTools(results, PAGES)
    return await ResearchPipeline(settings, llm=llm, tools=tools, fallback_ask=ask).run(question)


def nothing(user):
    return reply()  # the passages do not answer: no fact, no answer


@pytest.mark.asyncio
async def test_a_question_no_source_answers_gets_one_labelled_plain_answer_never_cited_or_verified(rounds):
    question = "When was the Gamma Engine released?"
    ask = FakeAsk()
    report = await run(rounds, nothing, {question: hits("https://a.org/alpha")}, question, ask)
    assert [q for _, q in ask.asked] == [question]  # the question alone: no passages, nothing from files
    assert "Today's date is" in ask.asked[0][0]
    assert report.draft is None and report.claims == []
    assert report.stats.claims_verified == 0 and report.stats.fallback_calls == 1
    assert report.stats.llm_calls == 1  # the round's call; the fallback is counted apart
    assert [(a.unit, a.question, a.text, a.model) for a in report.external] == [("R1", question, ANSWER, "small-model")]
    md = report.markdown
    assert f"> _{LABEL} (small-model):_" in md and f"> {ANSWER}" in md
    block = md[md.index(LABEL):md.index(ANSWER) + len(ANSWER)]
    assert "](" not in block and "[1]" not in block  # no citation, no link
    assert md.index("No verified answer.") < md.index(LABEL)  # the sources' verdict comes first


@pytest.mark.asyncio
async def test_a_verified_answer_asks_no_fallback_but_an_unanswered_follow_up_does(rounds):
    question = "When was the Alpha Engine released, and who founded Northwind?"
    follow_up = "Who founded the Northwind group?"

    def handler(user):
        if "ANSWER SO FAR:\n(none yet)" in user:
            return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                         tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"],
                         follow_ups=[follow_up])
        return reply()  # the follow-up's passages say nothing about the founder

    ask = FakeAsk("Ada Lindqvist founded it.")
    results = {question: hits("https://a.org/alpha"), follow_up: hits("https://b.org/beta")}
    report = await run(rounds, handler, results, question, ask)
    assert report.draft is not None
    assert [q for _, q in ask.asked] == [follow_up]  # not the question: the answer covers it
    assert "Ada Lindqvist founded it." not in report.draft.model_dump_json()
    assert all("Ada" not in c.quote for c in report.claims)
    assert report.markdown.index("March 2019") < report.markdown.index(LABEL)


@pytest.mark.asyncio
async def test_answered_questions_and_model_fallback_no_ask_nothing(rounds):
    question = "When was the Alpha Engine released?"

    def answered(user):
        return reply(facts=[("F1", pid(user, "March 2019"), "first released in March 2019 by the Northwind group")],
                     tldr="The Alpha Engine was released in March 2019.", tldr_claims=["F1"])

    ask = FakeAsk()
    report = await run(rounds, answered, {question: hits("https://a.org/alpha")}, question, ask)
    assert ask.asked == [] and report.external == [] and LABEL not in report.markdown
    rounds.model_fallback = False
    report = await run(rounds, nothing, {question: hits("https://a.org/alpha")}, question, ask)
    assert ask.asked == [] and report.external == [] and report.stats.fallback_calls == 0
    rounds.model_fallback, rounds.fallback_llm_model = True, ""  # on, but no model set in .env
    report = await run(rounds, nothing, {question: hits("https://a.org/alpha")}, question, ask)
    assert ask.asked == []


@pytest.mark.asyncio
async def test_a_premise_that_does_not_hold_is_said_never_answered_from_memory(rounds, monkeypatch):
    question = "Who was the first person to walk on Mars?"
    rounds.assumption_check, rounds.hhem_model = "hhem", "fake"
    monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: FakeHHEM(score=0.1))

    def handler(user):
        return reply(facts=[("F1", pid(user, "No human"), "No human has ever walked on Mars")],
                     tldr="No human has walked on Mars.", tldr_claims=["F1"], assumption="A human has walked on Mars.")

    ask = FakeAsk("Mark Watney, in 2035.")
    report = await run(rounds, handler, {question: hits("https://mars.org/explore", "https://space.net/crewed")},
                       question, ask)
    assert report.draft is None and report.notices and ask.asked == [] and "Watney" not in report.markdown


@pytest.mark.asyncio
async def test_a_failed_fallback_call_costs_only_its_block_and_the_calls_are_capped(rounds):
    question = "When was the Gamma Engine released?"
    report = await run(rounds, nothing, {question: hits("https://a.org/alpha")}, question, FakeAsk(fail=True))
    assert report.external == [] and LABEL not in report.markdown and report.stats.fallback_calls == 0

    from retriever.context import RunContext
    from retriever.fallback import run_fallback
    from retriever.models import Finding

    rounds.fallback_max_calls = 2
    ctx = RunContext(settings=rounds, question=question)
    for n in range(1, 5):
        ctx.findings[f"R2.{n}"] = Finding(subquestion_id=f"R2.{n}", question=f"part {n}?")
    ask = FakeAsk()
    out = await run_fallback(ctx, None, ask)
    assert [q for _, q in ask.asked] == ["part 1?", "part 2?"] and len(out) == 2


def test_the_html_page_shows_the_block_in_its_own_style():
    external = [ExternalAnswer(question="Q?", text="An unchecked answer.", model="small-model")]
    page = render_html("Q?", None, {}, [], RunStats(), external=external)
    assert f"<div class=external><p class=unchecked>{LABEL} (small-model):</p>" in page
    assert "An unchecked answer." in page
    md = render_markdown("Q?", None, {}, [], RunStats(), external=external)
    assert f"> _{LABEL} (small-model):_" in md


def test_the_menu_row_turns_it_on_and_off_and_says_when_no_model_is_set(tmp_path, monkeypatch):
    import io
    import os

    from rich.console import Console

    from retriever.menu import FALLBACK_UNSET, Menu
    from retriever.repl import Repl

    for key in list(os.environ):
        if key.startswith("RETRIEVER_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    repl = Repl(Console(file=io.StringIO(), width=120, color_system=None), run_question=lambda s, q, c=None: None)
    m = Menu(repl)
    keys = [row.key for row in m.rows]
    assert keys[keys.index("llm_model") + 1] == "model_fallback"
    m.cursor = keys.index("model_fallback")
    assert m.row_value(m.rows[m.cursor]) == ("yes", FALLBACK_UNSET)
    m.press("enter")
    m.press("down")
    m.press("enter")  # no
    assert repl.settings.model_fallback is False
    assert "RETRIEVER_MODEL_FALLBACK=false" in (tmp_path / "cfg" / "config.env").read_text()
    monkeypatch.setenv("RETRIEVER_FALLBACK_LLM_BASE_URL", "https://fallback.example/v1")
    monkeypatch.setenv("RETRIEVER_FALLBACK_LLM_MODEL", "small-model")
    repl.keep({"model_fallback": True})
    assert Menu(repl).row_value(m.rows[m.cursor])[1].startswith("what no source answers is asked")
