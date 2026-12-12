import pytest

from retriever import grounding
from retriever.grounding import ANSWER_CHECK_SYSTEM, check_answer, copied, resolve_mode
from retriever.models import AnswerDraft, RunStats, VerifiedClaim
from retriever.render import render_html, render_markdown
from retriever.verify import check_support
from retriever.writer import NO_DIRECT_ANSWER, sanitize
from tests.conftest import FakeLLM


def claims_ctx(ctx):
    ctx.question = "When was the Eiffel Tower completed?"
    ctx.settings.answer_check = "llm"
    ctx.add_claim(VerifiedClaim(claim="It was completed in 1889.", quote="The tower was completed in March 1889", url="https://a.org"))
    ctx.add_claim(VerifiedClaim(claim="It is 330 m tall.", quote="The tower is 330 metres tall", url="https://b.org"))
    return ctx


def answer(**kwargs) -> AnswerDraft:
    base = {
        "title": "Eiffel Tower",
        "tldr": {"text": "It was completed on 31 March 1889.", "claims": ["C1"]},
        "key_points": [
            {"term": "Height", "text": "It is about 1,083 feet tall.", "claims": ["C2"]},
            {"term": "Cost", "text": "It cost 7.8 million francs.", "claims": ["C1"]},
        ],
    }
    base.update(kwargs)
    return sanitize(AnswerDraft.model_validate(base), {"C1", "C2"})


def judge(*failing: int, seen: list | None = None):
    def reply(user):
        if seen is not None:
            seen.append(user)
        return {"unsupported": [str(i) for i in failing]}
    return FakeLLM({"UnsupportedStatements": reply})


@pytest.mark.parametrize(
    ("sentence", "quote", "is_copy"),
    [
        ("The tower was completed in March 1889.", "The tower was completed in March 1889", True),
        ("the  Tower was completed in march 1889", "The tower was completed in March 1889", True),
        ("The tower was completed in 1889.", "The tower was completed in March 1889", False),  # reworded: judged
        ("It is about 1,083 feet tall.", "The tower is 330 metres tall", False),  # converted: judged, not removed
        ("in March", "The tower was completed in March 1889", False),  # too short to mean anything alone
    ],
)
def test_only_word_for_word_copies_skip_the_check(sentence, quote, is_copy):
    assert copied(sentence, [quote]) is is_copy


@pytest.mark.asyncio
async def test_every_statement_that_is_not_a_copy_is_judged_by_meaning(ctx):
    claims_ctx(ctx)
    seen = []
    draft = answer(tldr={"text": "The tower was completed in March 1889.", "claims": ["C1"]})
    draft = await check_answer(ctx, judge(2, seen=seen), draft)
    # sent: the converted height (1) and the cost (2); the copied direct answer was not sent
    assert "The tower was completed in March 1889." not in seen[0].split("STATEMENTS:")[1]
    assert "1,083 feet" in seen[0] and "7.8 million" in seen[0]
    assert [k.term for k in draft.key_points] == ["Height"]  # the conversion stays; the made-up cost goes
    assert ctx.stats.answer_check == "llm on 2, 1 copied from quotes"
    assert (ctx.stats.statements_checked, ctx.stats.statements_removed) == (3, 1)


def test_the_judge_is_told_that_inference_and_conversion_are_supported():
    assert "unit conversion" in ANSWER_CHECK_SYSTEM and "arithmetic" in ANSWER_CHECK_SYSTEM


@pytest.mark.asyncio
async def test_a_failed_direct_answer_is_replaced_by_a_statement_that_passed(ctx):
    claims_ctx(ctx)
    draft = await check_answer(ctx, judge(1, 3), answer())
    assert draft.tldr.text == "Height: It is about 1,083 feet tall."
    assert [k.term for k in draft.key_points] == ["Height"]


@pytest.mark.asyncio
async def test_nothing_supported_gives_a_fixed_sentence_not_model_text(ctx):
    claims_ctx(ctx)
    draft = await check_answer(ctx, judge(1), answer(key_points=[]))
    assert draft.tldr.text == NO_DIRECT_ANSWER and draft.tldr.claims == []
    markdown = render_markdown(ctx.question, draft, ctx.claims, [], ctx.stats)
    assert "31 March" not in markdown


@pytest.mark.asyncio
async def test_failed_model_check_keeps_the_answer_and_says_so(ctx):
    claims_ctx(ctx)
    events = []
    ctx.on_event = lambda kind, message: events.append(kind)
    draft = await check_answer(ctx, FakeLLM({}), answer())
    assert [k.term for k in draft.key_points] == ["Height", "Cost"]
    assert ctx.stats.answer_check == "not checked" and ctx.stats.statements_removed == 0
    assert "warning" in events


def test_auto_mode_uses_minicheck_when_installed(ctx, monkeypatch):
    ctx.settings.answer_check = "auto"
    monkeypatch.setattr("retriever.verify.minicheck_installed", lambda: False)
    assert resolve_mode(ctx) == "llm"
    monkeypatch.setattr("retriever.verify.minicheck_installed", lambda: True)
    assert resolve_mode(ctx) == "minicheck"


@pytest.mark.asyncio
async def test_claims_are_not_dropped_for_numbers_their_quote_states_another_way(ctx):
    """The removed number rule dropped a height in metres whose quote gave feet (2026-12-12)."""
    feet = VerifiedClaim(claim="It is 5,895 m tall.", quote="At 19,340 feet, it is the tallest mountain in Africa.", url="u")
    assert await check_support(ctx, None, [(feet, "")]) == [feet]
    assert ctx.stats.claims_unsupported == 0


def years_ctx(ctx):
    ctx.question = "How many years after the first Moon landing was the company founded?"
    ctx.settings.answer_check = "llm"
    ctx.add_claim(VerifiedClaim(claim="Founded in 2011.", quote="The company was founded in Bergen in 2011", url="file:///h"))
    ctx.add_claim(VerifiedClaim(claim="Landed in 1969.", quote="Apollo 11 landed on the moon in 1969.", url="https://n"))
    return ctx


@pytest.mark.asyncio
async def test_a_calculation_is_worked_out_by_code_shown_and_judged(ctx):
    """both-moon-years (2026-12-12): every statement held "42" and was removed, emptying the answer."""
    years_ctx(ctx)
    seen = []
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Gap",
        "tldr": {"text": "It was founded {result} years after the first Moon landing.", "claims": ["C1", "C2"],
                 "calc": "2011 - 1969"},
        "numbers": [{"label": "Years between", "value": "{result}", "unit": "years", "claims": ["C1", "C2"],
                     "calc": "2011 - 1969"}],
    }), {"C1", "C2"})
    draft = await check_answer(ctx, judge(seen=seen), draft)
    assert draft.tldr.text == "It was founded 42 years after the first Moon landing. (calculated: 2011 − 1969 = 42)"
    assert draft.numbers[0].value == "42" and "(calculated: 2011 − 1969 = 42)" in draft.numbers[0].label
    assert "(calculated: 2011 − 1969 = 42)" in seen[0]  # the judge sees how the number was reached
    assert ctx.stats.calculations == 2 and ctx.stats.statements_removed == 0


@pytest.mark.asyncio
async def test_a_calculation_on_a_number_no_quote_gives_removes_its_statement(ctx):
    years_ctx(ctx)
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Gap",
        "tldr": {"text": "Founded in 2011.", "claims": ["C1"]},
        "key_points": [
            {"term": "Gap", "text": "{result} years later.", "claims": ["C1", "C2"], "calc": "2011 - 1968"},
            {"term": "No calc", "text": "{result} years.", "claims": ["C1"]},
        ],
    }), {"C1", "C2"})
    draft = await check_answer(ctx, judge(), draft)
    assert draft.key_points == [] and ctx.stats.statements_removed == 2 and ctx.stats.calculations == 0


@pytest.mark.asyncio
async def test_calculations_are_worked_out_even_with_the_answer_check_off(ctx):
    years_ctx(ctx)
    ctx.settings.answer_check = "off"
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Gap", "tldr": {"text": "{result} years.", "claims": ["C1", "C2"], "calc": "2011 - 1969"},
    }), {"C1", "C2"})
    draft = await check_answer(ctx, None, draft)
    assert draft.tldr.text.startswith("42 years.")


def test_uncited_glossary_entries_are_marked_as_not_from_the_sources(ctx):
    claims_ctx(ctx)
    draft = answer(
        sections=["glossary"],
        glossary=[
            {"term": "Wrought iron", "definition": "Iron with little carbon."},
            {"term": "Tower", "definition": "It is 330 metres tall.", "claims": ["C2"]},
        ],
    )
    markdown = render_markdown(ctx.question, draft, ctx.claims, [], RunStats())
    assert "Iron with little carbon. _(general definition, not from the sources)_" in markdown
    assert "330 metres tall. [[" in markdown
    assert "class=unchecked" in render_html(ctx.question, draft, ctx.claims, [], RunStats())


def test_statements_cover_every_block():
    draft = AnswerDraft.model_validate(
        {
            "title": "T",
            "tldr": {"text": "a", "claims": ["C1"]},
            "numbers": [{"label": "n", "value": "1", "claims": ["C1"]}],
            "table": {"title": "t", "columns": ["x", "y"], "rows": [{"cells": ["1", "2"], "claims": ["C1"]}]},
            "steps": [{"text": "s", "claims": ["C1"]}],
            "tradeoffs": {"pros": [{"text": "p", "claims": ["C1"]}], "cons": [{"text": "c", "claims": ["C1"]}]},
            "example": {"text": "e", "claims": ["C1"]},
            "glossary": [{"term": "g", "definition": "d", "claims": ["C1"]}, {"term": "u", "definition": "d"}],
        }
    )
    keys = [s.key for s in grounding.statements(draft)]
    assert keys == ["tldr", "numbers.0", "table.0", "steps.0", "pros.0", "cons.0", "example", "glossary.0"]
