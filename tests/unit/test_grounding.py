from decimal import Decimal

import pytest

from retriever import grounding
from retriever.grounding import check_answer, find_numbers, new_words, resolve_mode, unsupported_numbers
from retriever.models import AnswerDraft, RunStats, VerifiedClaim
from retriever.render import render_html, render_markdown
from retriever.verify import check_support
from retriever.writer import NO_DIRECT_ANSWER, sanitize
from tests.conftest import FakeLLM


def test_numbers_are_read_with_separators_and_not_from_words():
    values = [n.value for n in find_numbers("299,792,458 m/s or 299 792 458; CO2 and km2; Python 3.12 in 1889.")]
    assert values == [Decimal(299792458), Decimal(299792458), Decimal("3.12"), Decimal(1889)]


@pytest.mark.parametrize(
    ("text", "sources", "extra"),
    [
        ("Completed in 1889.", ["finished in 1889"], []),
        ("Completed in 1890.", ["finished in 1889"], ["1890"]),  # years must match exactly
        ("About 8,849 m tall.", ["8,848.86 metres"], []),  # rounded
        ("About 300,000 km/s.", ["299,792 kilometres per second"], []),
        ("About 400,000 km/s.", ["299,792 kilometres per second"], ["400,000"]),
        ("Tilted 23.5 degrees.", ["the tilt of the axis is 23 1/2 degrees"], []),
        ("It has 3 parts.", ["it has several parts"], []),  # small counts are left to the model check
        ("Blue light is about 450 nm.", ["blue light scatters more"], ["450"]),
        ("Twelve moons, 12 in all.", ["it has twelve moons"], []),
    ],
)
def test_numbers_must_come_from_the_sources(text, sources, extra):
    assert unsupported_numbers(text, sources) == extra


def test_numbers_from_the_question_are_allowed():
    assert unsupported_numbers("Python 3.12 adds this.", ["this release adds it"], ["What is new in Python 3.12?"]) == []


def claims_ctx(ctx):
    ctx.question = "When was the Eiffel Tower completed?"
    ctx.add_claim(VerifiedClaim(claim="It was completed in 1889.", quote="The tower was completed in March 1889", url="https://a.org"))
    ctx.add_claim(VerifiedClaim(claim="It is 330 m tall.", quote="The tower is 330 metres tall", url="https://b.org"))
    return ctx


def answer(**kwargs) -> AnswerDraft:
    base = {
        "title": "Eiffel Tower",
        "tldr": {"text": "It was completed on 31 March 1889.", "claims": ["C1"]},
        "key_points": [
            {"term": "Height", "text": "It is 330 metres tall.", "claims": ["C2"]},
            {"term": "Cost", "text": "It cost 7.8 million francs.", "claims": ["C1"]},
        ],
    }
    base.update(kwargs)
    return sanitize(AnswerDraft.model_validate(base), {"C1", "C2"})


@pytest.mark.asyncio
async def test_statements_with_numbers_not_in_their_quotes_are_removed(ctx):
    claims_ctx(ctx)
    draft = await check_answer(ctx, None, answer())
    # "31" is not in the quote: the direct answer is replaced by the first statement that passed.
    assert draft.tldr.text == "Height: It is 330 metres tall."
    assert [k.term for k in draft.key_points] == ["Height"]
    assert (ctx.stats.statements_checked, ctx.stats.statements_removed) == (3, 2)
    assert ctx.stats.answer_check == "numbers"


@pytest.mark.asyncio
async def test_nothing_supported_gives_a_fixed_sentence_not_model_text(ctx):
    claims_ctx(ctx)
    draft = await check_answer(ctx, None, answer(key_points=[]))
    assert draft.tldr.text == NO_DIRECT_ANSWER and draft.tldr.claims == []
    markdown = render_markdown(ctx.question, draft, ctx.claims, [], ctx.stats)
    assert "31 March" not in markdown


COMPLETED = "(Paris landmarks) The tower was completed in March 1889"
PAINTED = "(Paris landmarks) The tower is not painted gold"


@pytest.mark.parametrize(
    ("text", "source", "new"),
    [
        ("The Eiffel Tower was completed in March 1889.", COMPLETED, []),  # names from the question count
        ("The tower's completion was in March 1889.", COMPLETED, []),  # word forms match
        ("The tower was finished in March 1889.", COMPLETED, ["finished"]),  # a synonym is a new word
        ("The tower was completed in Lyon.", COMPLETED, ["lyon"]),
        ("It was completed earlier than the Louvre.", COMPLETED, ["earlier", "louvre"]),
        ("The tower is safe.", COMPLETED, ["safe"]),  # echoing a question word is not a free pass
        ("The tower is never completed.", COMPLETED, ["never"]),  # a negation the quote lacks
        ("It is not painted gold.", PAINTED, []),
        ("The tower is painted gold.", PAINTED, ["not"]),  # the quote's negation was dropped
    ],
)
def test_word_check_finds_what_the_quotes_do_not_say(text, source, new):
    assert new_words(text, [source], ["Is the Eiffel Tower safe?"]) == new


@pytest.mark.asyncio
async def test_statements_settled_by_words_need_no_model_call(ctx):
    claims_ctx(ctx)
    ctx.settings.answer_check = "llm"
    llm = FakeLLM({})
    draft = await check_answer(ctx, llm, answer(tldr={"text": "It was completed in 1889.", "claims": ["C1"]}, key_points=[]))
    assert draft.tldr.text == "It was completed in 1889."
    assert llm.calls == []
    assert ctx.stats.answer_check == "numbers, words"


@pytest.mark.asyncio
async def test_model_checks_only_what_words_could_not_settle(ctx):
    claims_ctx(ctx)
    ctx.settings.answer_check = "llm"
    seen = []

    def judge(user):
        seen.append(user)
        return {"unsupported": ["1"]}

    llm = FakeLLM({"UnsupportedStatements": judge})
    draft = await check_answer(
        ctx,
        llm,
        answer(
            tldr={"text": "Completed in 1889.", "claims": ["C1"]},
            key_points=[
                {"term": "Why", "text": "Built to show off French steel.", "claims": ["C1"]},
                {"term": "Height", "text": "The tower stands 330 metres high.", "claims": ["C2"]},
            ],
        ),
    )
    assert [k.term for k in draft.key_points] == ["Height"]
    assert draft.tldr.text == "Completed in 1889."
    assert ctx.stats.answer_check == "numbers, words, llm on 2"
    assert llm.light == ["UnsupportedStatements"]
    assert "Completed in 1889" not in seen[0]  # settled for free, not sent
    assert "The tower was completed in March 1889" in seen[0]  # judged against the quote


@pytest.mark.asyncio
async def test_failed_model_check_keeps_the_answer_and_says_so(ctx):
    claims_ctx(ctx)
    ctx.settings.answer_check = "llm"
    events = []
    ctx.on_event = lambda kind, message: events.append(kind)
    draft = await check_answer(
        ctx, FakeLLM({}), answer(key_points=[{"term": "Why", "text": "Built to show off French steel.", "claims": ["C1"]}])
    )
    assert [k.term for k in draft.key_points] == ["Why"]
    assert ctx.stats.answer_check == "numbers, words"
    assert "warning" in events


def test_auto_mode_uses_minicheck_when_installed(ctx, monkeypatch):
    ctx.settings.answer_check = "auto"
    monkeypatch.setattr("retriever.verify.minicheck_installed", lambda: False)
    assert resolve_mode(ctx) == "llm"
    monkeypatch.setattr("retriever.verify.minicheck_installed", lambda: True)
    assert resolve_mode(ctx) == "minicheck"


@pytest.mark.asyncio
async def test_claims_with_numbers_not_in_their_quote_are_dropped_even_with_support_check_off(ctx):
    good = VerifiedClaim(claim="Completed in 1889.", quote="completed in March 1889", url="u")
    bad = VerifiedClaim(claim="Completed on 31 March 1889.", quote="completed in March 1889", url="u")
    kept = await check_support(ctx, None, [(good, ""), (bad, "")])
    assert kept == [good]
    assert ctx.stats.claims_unsupported == 1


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
