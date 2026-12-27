import pytest
from pydantic import ValidationError

from retriever import grounding
from retriever.config import Settings
from retriever.grounding import _mark_result, check_answer, copied, premise, without_calculation
from retriever.llm import STAGES
from retriever.models import AnswerDraft, RunStats, VerifiedClaim
from retriever.render import render_html, render_markdown
from retriever.verify import check_support
from retriever.writer import NO_DIRECT_ANSWER, sanitize


def fact(**fields) -> VerifiedClaim:
    """A verified fact as verify.py makes it: its passage holds its quote (the quote check passes)."""
    fields.setdefault("passage", f"Earlier text. {fields['quote']} Later text.")
    return VerifiedClaim(**fields)


class FakeHHEM:
    """Stands in for HHEM-2.1-Open: scores 0.1 (unsupported) when the hypothesis holds any of
    `failing`, else 0.9, and records every (premise, hypothesis) it was given."""

    def __init__(self, *failing: str, score: float | None = None):
        self.failing = failing
        self.fixed = score
        self.pairs: list[tuple[str, str]] = []

    def score(self, pairs):
        self.pairs += pairs
        if self.fixed is not None:
            return [self.fixed for _ in pairs]
        return [0.1 if any(f in hyp for f in self.failing) else 0.9 for _, hyp in pairs]


@pytest.fixture
def hhem(monkeypatch):
    """Install a fake HHEM; returns a setter so a test can choose what it fails."""
    holder = {}

    def use(model):
        holder["model"] = model
        monkeypatch.setattr("retriever.hhem.load_hhem", lambda *args: holder["model"])
        return model

    return use


def claims_ctx(ctx):
    ctx.question = "When was the Eiffel Tower completed?"
    ctx.settings.answer_check = "hhem"
    ctx.settings.hhem_model = "fake"
    ctx.add_claim(fact(claim="It was completed in 1889.", quote="The tower was completed in March 1889", url="https://a.org"))
    ctx.add_claim(fact(claim="It is 330 m tall.", quote="The tower is 330 metres tall", url="https://b.org"))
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
async def test_every_statement_that_is_not_a_copy_is_judged_by_hhem(ctx, hhem):
    claims_ctx(ctx)
    model = hhem(FakeHHEM("7.8 million"))
    draft = answer(tldr={"text": "The tower was completed in March 1889.", "claims": ["C1"]})
    draft = await check_answer(ctx, draft)
    judged = [hyp for _, hyp in model.pairs]
    assert judged == ["Height: It is about 1,083 feet tall.", "Cost: It cost 7.8 million francs."]  # the copy is skipped
    assert ctx.stats.answer_check == "hhem on 2, 1 copied from quotes"
    assert (ctx.stats.statements_checked, ctx.stats.statements_removed, ctx.stats.statements_agent_claim) == (3, 0, 1)


@pytest.mark.asyncio
async def test_a_low_hhem_score_keeps_the_statement_marked_as_the_agents_claim_with_its_score(ctx, hhem):
    """HHEM is a flag, never a gate (2026-12-15): it caught 74% of unsupported statements against
    whole passages, too few to undo a statement whose quotes were found."""
    claims_ctx(ctx)
    hhem(FakeHHEM("7.8 million"))
    draft = await check_answer(ctx, answer())
    cost = draft.key_points[1]
    assert [k.term for k in draft.key_points] == ["Height", "Cost"]  # kept, with its citation
    assert (cost.support, cost.support_score, cost.claims) == ("agent_claim", 0.1, ["C1"])
    assert ctx.stats.statements_removed == 0 and ctx.stats.statements_agent_claim == 1


@pytest.mark.asyncio
async def test_a_high_hhem_score_marks_the_statement_as_sourced(ctx, hhem):
    claims_ctx(ctx)
    hhem(FakeHHEM())
    draft = await check_answer(ctx, answer())
    assert [(s.support, s.support_score) for s in (draft.tldr, *draft.key_points)] == [("source", 0.9)] * 3
    assert ctx.stats.statements_agent_claim == 0


@pytest.mark.asyncio
async def test_a_copy_and_a_code_checked_calculation_are_sourced_without_a_score(ctx, hhem):
    claims_ctx(ctx)
    hhem(FakeHHEM(score=0.0))
    draft = await check_answer(ctx, answer(tldr={"text": "The tower was completed in March 1889.", "claims": ["C1"]}))
    assert (draft.tldr.support, draft.tldr.support_score) == ("source", None)


@pytest.mark.asyncio
@pytest.mark.parametrize("score", [0.99, 0.1])
async def test_a_quote_not_found_in_its_passage_fails_the_citation_whatever_hhem_says(ctx, hhem, score):
    claims_ctx(ctx)
    ctx.claims["C2"].passage = "The tower is 300 metres tall, the guide says."  # not the quote
    model = hhem(FakeHHEM(score=score))
    draft = await check_answer(ctx, answer())
    assert [k.term for k in draft.key_points] == ["Cost"]  # Height cites C2: removed
    assert all("1,083" not in hyp for _, hyp in model.pairs)  # and never judged
    assert ctx.stats.statements_removed == 1
    assert ctx.stats.answer_check.endswith("1 with a quote not found")


@pytest.mark.parametrize(
    ("quote", "passage", "found"),
    [
        ("The tower is 330 metres tall", "Intro. The tower is 330\n metres   tall. More.", True),  # whitespace
        ("the \u201cIron Lady\u201d was built", 'the "Iron Lady" was built in 1889', True),  # quote marks
        ("13 Mohammad Nawaz Khokhar 1990", "| 13 | **Mohammad Nawaz Khokhar** | 1990 |", True),  # layout markers
        ("Built in Paris", "## Built\n- in Paris", True),  # heading and list marks
        # a verified quote has its line breaks collapsed, so its list marks sit mid-line (web30 how-compound)
        ("Where: - A = future value - P = principal", "Where:\n- A = future value\n- P = principal", True),
        ("Where: A = future value", "Where:\n\u2022 A = future value", True),
        ("the tower is 330 metres tall", "The tower is 330 metres tall", False),  # case is not normalised
        ("The tower is 330 metres tall", "The tower is 330 meters tall", False),  # nor spelling
        ("The tower is 330 metres tall", "", False),  # no passage held: not found
        ("", "The tower is 330 metres tall", False),
    ],
)
def test_the_quote_check_normalises_whitespace_quote_marks_and_layout_markers_only(quote, passage, found):
    assert grounding.quote_found(quote, passage) is found


@pytest.mark.asyncio
async def test_the_premise_is_the_question_the_cited_quotes_and_the_statement_before(ctx, hhem):
    """RAGTruth (2026-12-12): judged alone, a sentence like "It is 330 m tall" has no subject, and
    HHEM removed 14% of supported sentences; with the question and the previous one, 10%."""
    claims_ctx(ctx)
    model = hhem(FakeHHEM())
    await check_answer(ctx, answer())
    (first, _), (second, _), _ = model.pairs
    assert first == "Question: When was the Eiffel Tower completed?\n\nThe tower was completed in March 1889"
    assert second == ("Question: When was the Eiffel Tower completed?\n\nThe tower is 330 metres tall"
                      "\n\nEarlier in the answer: It was completed on 31 March 1889.")


def test_a_statement_citing_two_facts_gets_both_quotes(ctx):
    claims_ctx(ctx)
    st = grounding.Statement("tldr", "Done in 1889, 330 m tall.", ["C1", "C2"], hypothesis="Done in 1889, 330 m tall.")
    assert "March 1889" in premise(ctx, st, "") and "330 metres" in premise(ctx, st, "")


@pytest.mark.asyncio
async def test_the_threshold_is_a_setting(ctx, hhem):
    claims_ctx(ctx)
    hhem(FakeHHEM(score=0.55))
    draft = await check_answer(ctx, answer())
    assert ctx.stats.statements_agent_claim == 0 and draft.tldr.support == "source"
    ctx.settings.hhem_threshold = 0.6
    draft = await check_answer(ctx, answer())
    assert ctx.stats.statements_agent_claim == 3 and ctx.stats.statements_removed == 0 and len(draft.key_points) == 2


def test_a_quote_with_no_title_or_site_gets_no_empty_label(ctx):
    claims_ctx(ctx)
    assert grounding._source_text(ctx.claims["C1"]) == "The tower was completed in March 1889"
    ctx.claims["C1"].title = "Tower history"
    assert grounding._source_text(ctx.claims["C1"]) == "(Tower history) The tower was completed in March 1889"


@pytest.mark.asyncio
async def test_a_removed_direct_answer_is_replaced_by_a_statement_that_passed(ctx, hhem):
    claims_ctx(ctx)
    ctx.add_claim(fact(claim="Opened 31 March 1889.", quote="It opened on 31 March 1889", url="https://c.org",
                       passage="It opened in May 1889"))  # C3: its quote is not in its passage
    hhem(FakeHHEM("1,083"))
    draft = await check_answer(ctx, answer(tldr={"text": "It was completed on 31 March 1889.", "claims": ["C3"]}))
    assert draft.tldr.text == "Height: It is about 1,083 feet tall."
    assert (draft.tldr.support, draft.tldr.support_score) == ("agent_claim", 0.1)  # its mark comes with it
    assert [k.term for k in draft.key_points] == ["Height", "Cost"]


@pytest.mark.asyncio
async def test_a_direct_answer_hhem_scores_low_stays_the_direct_answer(ctx, hhem):
    claims_ctx(ctx)
    hhem(FakeHHEM("31 March", "7.8 million"))
    draft = await check_answer(ctx, answer())
    assert draft.tldr.text == "It was completed on 31 March 1889." and draft.tldr.support == "agent_claim"


@pytest.mark.asyncio
async def test_nothing_supported_gives_a_fixed_sentence_not_model_text(ctx, hhem):
    claims_ctx(ctx)
    ctx.claims["C1"].passage = "Nothing about the tower here."
    hhem(FakeHHEM())
    draft = await check_answer(ctx, answer(key_points=[]))
    assert draft.tldr.text == NO_DIRECT_ANSWER and draft.tldr.claims == []
    markdown = render_markdown(ctx.question, draft, ctx.claims, [], ctx.stats)
    assert "31 March" not in markdown


@pytest.mark.asyncio
@pytest.mark.parametrize("broken", ["missing", "raises"])
async def test_without_the_model_the_answer_is_shown_not_checked(ctx, hhem, broken):
    """No fallback to the LLM: check_answer has no model client to call."""
    claims_ctx(ctx)
    events = []
    ctx.on_event = lambda kind, message: events.append(kind)

    class Broken:
        def score(self, pairs):
            raise RuntimeError("onnxruntime failed")

    hhem(None if broken == "missing" else Broken())
    draft = await check_answer(ctx, answer())
    assert [k.term for k in draft.key_points] == ["Height", "Cost"]
    assert ctx.stats.answer_check == "not checked" and ctx.stats.statements_removed == 0
    assert {k.support for k in draft.key_points} == {"not_checked"} and ctx.stats.statements_agent_claim == 0
    assert "warning" in events
    assert "answer not checked against its sources" in render_markdown(ctx.question, draft, ctx.claims, [], ctx.stats)


def test_load_hhem_without_a_model_set_returns_none():
    from retriever.hhem import load_hhem

    assert load_hhem("", "x.onnx", "google/flan-t5-base") is None


def test_the_llm_answer_check_is_gone():
    assert "answer_check" not in STAGES.values()
    assert not hasattr(grounding, "ANSWER_CHECK_SYSTEM") and not hasattr(grounding, "_by_model")
    import retriever.models

    assert not hasattr(retriever.models, "UnsupportedStatements")
    for gone in ("llm", "auto"):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, answer_check=gone)
    assert Settings(_env_file=None).answer_check == "hhem"


def test_the_minicheck_answer_check_is_gone():
    """Measured on the 715 RAGTruth sentences (2026-12-13), MiniCheck ranked worse than HHEM and
    removed 23% of supported sentences, so only hhem and off remain."""
    assert not hasattr(grounding, "_by_minicheck")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, answer_check="minicheck")
    assert Settings(_env_file=None, answer_check="off").answer_check == "off"


@pytest.mark.asyncio
async def test_claims_are_not_dropped_for_numbers_their_quote_states_another_way(ctx):
    """The removed number rule dropped a height in metres whose quote gave feet (2026-12-12)."""
    feet = fact(claim="It is 5,895 m tall.", quote="At 19,340 feet, it is the tallest mountain in Africa.", url="u")
    assert await check_support(ctx, None, [(feet, "")]) == [feet]
    assert ctx.stats.claims_unsupported == 0


def years_ctx(ctx):
    ctx.question = "How many years after the first Moon landing was the company founded?"
    ctx.settings.answer_check = "hhem"
    ctx.settings.hhem_model = "fake"
    ctx.add_claim(fact(claim="Founded in 2011.", quote="The company was founded in Bergen in 2011", url="file:///h"))
    ctx.add_claim(fact(claim="Landed in 1969.", quote="Apollo 11 landed on the moon in 1969.", url="https://n"))
    return ctx


@pytest.mark.asyncio
async def test_a_calculation_is_worked_out_by_code_and_kept_out_of_the_model(ctx, hhem):
    """both-moon-years (2026-12-12): every statement held "42" and was removed, emptying the answer.
    Now code checks the number and HHEM never sees it, nor the "(calculated: ...)" note."""
    years_ctx(ctx)
    model = hhem(FakeHHEM("42"))
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Gap",
        "tldr": {"text": "It was founded {result} years after the first Moon landing.", "claims": ["C1", "C2"],
                 "calc": "2011 - 1969"},
        "numbers": [{"label": "Years between", "value": "{result}", "unit": "years", "claims": ["C1", "C2"],
                     "calc": "2011 - 1969"}],
    }), {"C1", "C2"})
    draft = await check_answer(ctx, draft)
    assert draft.tldr.text == "It was founded 42 years after the first Moon landing. (calculated: 2011 − 1969 = 42)"
    assert draft.numbers[0].value == "42" and "(calculated: 2011 − 1969 = 42)" in draft.numbers[0].label
    assert model.pairs == []  # both statements are the calculation itself: code checked them
    assert ctx.stats.calculations == 2 and ctx.stats.statements_removed == 0
    assert ctx.stats.answer_check == "2 calculations checked by code"


@pytest.mark.asyncio
async def test_the_wingspan_conversion_is_judged_without_the_converted_value(ctx, hhem):
    """local-wingspan-feet (2026-12-12): the 4B judge removed a correct 3.2 m = 10.5 ft answer."""
    ctx.question = "What is the wingspan of the Halvorsen Falcon kite in feet?"
    ctx.settings.answer_check, ctx.settings.hhem_model = "hhem", "fake"
    ctx.add_claim(fact(claim="Wingspan 3.2 m.", quote="The Falcon kite has a wingspan of 3.2 metres and weighs 640 grams.",
                                url="file:///kites/falcon-kite.md", title="Falcon kite"))
    model = hhem(FakeHHEM("10.5", "calculated"))
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Wingspan",
        "tldr": {"text": "The Halvorsen Falcon kite has a wingspan of 3.2 metres, which is equivalent to {result} feet.",
                 "claims": ["C1"], "calc": "3.2 m to ft"},
    }), {"C1"})
    draft = await check_answer(ctx, draft)
    expected_premise = ("Question: What is the wingspan of the Halvorsen Falcon kite in feet?\n\n"
                        "(Falcon kite) The Falcon kite has a wingspan of 3.2 metres and weighs 640 grams.")
    assert model.pairs == [(expected_premise, "The Halvorsen Falcon kite has a wingspan of 3.2 metres.")]
    assert "10.5 feet" in draft.tldr.text and ctx.stats.statements_removed == 0


@pytest.mark.asyncio
async def test_a_written_out_result_that_code_confirms_is_kept_out_of_the_model(ctx, hhem):
    """local-wingspan-feet, plan mode (2026-12-12): the writer gave calc "3.2 m to ft" but wrote
    "is 10.5 feet" instead of {result}. HHEM saw "10.5 feet", which no quote states, and removed
    the correct direct answer (score 0.116). The number is what code computed, so code checks it."""
    ctx.question = "What is the wingspan of the Halvorsen Falcon kite in feet?"
    ctx.settings.answer_check, ctx.settings.hhem_model = "hhem", "fake"
    ctx.add_claim(fact(claim="Wingspan 3.2 m.", quote="The Falcon kite has a wingspan of 3.2 metres and weighs 640 grams.",
                                url="file:///kites/falcon-kite.md", title="Falcon kite"))
    model = hhem(FakeHHEM("10.5"))
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Wingspan",
        "tldr": {"text": "The wingspan of the Halvorsen Falcon kite is 10.5 feet.", "claims": ["C1"], "calc": "3.2 m to ft"},
        "key_points": [{"term": "Wingspan", "text": "The kite has a wingspan of 3.2 metres, which converts to approximately 10.5 feet.",
                        "claims": ["C1"], "calc": "3.2 m to ft"}],
    }), {"C1"})
    draft = await check_answer(ctx, draft)
    assert [hypothesis for _, hypothesis in model.pairs] == ["Wingspan: The kite has a wingspan of 3.2 metres."]
    assert draft.tldr.text == "The wingspan of the Halvorsen Falcon kite is 10.5 feet. (calculated: 3.2 m = 10.5 ft)"
    assert ctx.stats.statements_removed == 0
    assert ctx.stats.answer_check == "hhem on 1, 1 calculations checked by code"


@pytest.mark.asyncio
async def test_a_written_out_number_that_differs_from_the_calculation_is_still_judged(ctx, hhem):
    ctx.settings.answer_check, ctx.settings.hhem_model = "hhem", "fake"
    ctx.add_claim(fact(claim="Wingspan 3.2 m.", quote="The Falcon kite has a wingspan of 3.2 metres.",
                                url="file:///kites/falcon-kite.md", title="Falcon kite"))
    model = hhem(FakeHHEM("11"))
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Wingspan",
        "tldr": {"text": "The wingspan of the Falcon kite is 11 feet.", "claims": ["C1"], "calc": "3.2 m to ft"},
    }), {"C1"})
    draft = await check_answer(ctx, draft)
    assert [hypothesis for _, hypothesis in model.pairs] == ["The wingspan of the Falcon kite is 11 feet."]
    assert ctx.stats.statements_removed == 0 and draft.tldr.support == "agent_claim"


@pytest.mark.parametrize(
    ("text", "result", "marked"),
    [
        ("The wingspan is 10.5 feet.", "10.5", "The wingspan is {result} feet."),
        ("It was 110.5 feet, or 10.5 m.", "10.5", "It was 110.5 feet, or {result} m."),  # not inside another number
        ("It is 10.55 feet.", "10.5", "It is 10.55 feet."),
        ("It is 1,042 feet.", "42", "It is 1,042 feet."),
        ("Founded 42 years later.", "42", "Founded {result} years later."),
    ],
)
def test_only_the_exact_number_code_computed_is_marked_as_the_result(text, result, marked):
    assert _mark_result(text, result) == marked


@pytest.mark.parametrize(
    ("written", "judged"),
    [
        ("The kite has a wingspan of 3.2 metres, which is equivalent to {result} feet.", "The kite has a wingspan of 3.2 metres."),
        ("It is 330 m tall, about {result} feet, and opened in 1889.", "It is 330 m tall, and opened in 1889."),
        ("The wingspan is 3.2 metres ({result} feet).", "The wingspan is 3.2 metres."),
        ("Its height is 330 m \u2014 roughly {result} ft \u2014 and it opened in 1889.", "Its height is 330 m, and it opened in 1889."),
        ("Founded in Bergen in 2011, {result} years after the Moon landing.", "Founded in Bergen in 2011."),
        # the result is in the main clause: the sentence is the calculation, and code alone checks it
        ("The wingspan of the Halvorsen Falcon kite is {result} feet.", ""),  # was judged as "... is feet."
        ("It was founded {result} years after the first Moon landing.", ""),
        ("About {result} feet.", ""),
        ("{result} years later.", ""),
    ],
)
def test_the_calculated_value_is_taken_out_before_the_model_sees_the_statement(written, judged):
    assert without_calculation(written) == judged


@pytest.mark.asyncio
async def test_a_calculation_on_a_number_no_quote_gives_removes_its_statement(ctx, hhem):
    years_ctx(ctx)
    hhem(FakeHHEM())
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Gap",
        "tldr": {"text": "Founded in 2011.", "claims": ["C1"]},
        "key_points": [
            {"term": "Gap", "text": "{result} years later.", "claims": ["C1", "C2"], "calc": "2011 - 1968"},
            {"term": "No calc", "text": "{result} years.", "claims": ["C1"]},
        ],
    }), {"C1", "C2"})
    draft = await check_answer(ctx, draft)
    assert draft.key_points == [] and ctx.stats.statements_removed == 2 and ctx.stats.calculations == 0


@pytest.mark.asyncio
async def test_calculations_are_worked_out_even_with_the_answer_check_off(ctx):
    years_ctx(ctx)
    ctx.settings.answer_check = "off"
    draft = sanitize(AnswerDraft.model_validate({
        "title": "Gap", "tldr": {"text": "{result} years.", "claims": ["C1", "C2"], "calc": "2011 - 1969"},
    }), {"C1", "C2"})
    draft = await check_answer(ctx, draft)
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


@pytest.mark.asyncio
async def test_a_table_row_is_judged_as_a_sentence_with_its_column_names(ctx, hhem):
    """simpleqa-2904 (2026-12-15): a bare row ("| 13 | Mohammad Nawaz Khokhar | 1990 |") says
    nothing of what 13 is. The reader still sees the row; HHEM reads it with the header's names."""
    ctx.question = "Who was the 13th Deputy Speaker?"
    ctx.settings.answer_check, ctx.settings.hhem_model = "hhem", "fake"
    ctx.add_claim(fact(claim="Khokhar was 13th.", quote="| 13 | Mohammad Nawaz Khokhar | 1990–1993 |",
                                url="https://en.wikipedia.org/wiki/DS", title="Deputy Speaker",
                                row_sentence="Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration: 1990–1993."))
    model = hhem(FakeHHEM())
    draft = sanitize(AnswerDraft.model_validate({"title": "DS", "tldr": {
        "text": "The 13th Deputy Speaker was Mohammad Nawaz Khokhar.", "claims": ["C1"]}}), {"C1"})
    await check_answer(ctx, draft)
    assert model.pairs[0][0] == ("Question: Who was the 13th Deputy Speaker?\n\n(Deputy Speaker) Order: 13; "
                                 "Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration: 1990–1993.")


def test_values_with_units_in_calc_do_not_cost_the_answer(ctx):
    """gen-009, 2026-12-27: qwen3.8-27b in strict mode put the page's own numbers in every calc."""
    ctx.claims = {"C1": fact(id="C1", claim="heights", url="https://a.example", quote="Taipei 101 rises 508.2 m (1,667 ft), above the Petronas Towers at 451.9 m (1,483 ft).")}
    draft = answer(tldr={"text": "Taipei 101 is taller by {result}.", "calc": "508.2 m - 451.9 m", "claims": ["C1"]},
                   key_points=[{"term": "Height", "text": "It is {result} high.", "calc": "508.2 m (1,667 ft)", "claims": ["C1"]}])
    failed, judged = grounding.calculate(ctx, draft)
    assert not failed and "key_points.0" not in judged  # the copied value is judged as a statement
    assert draft.tldr.text == "Taipei 101 is taller by 56.3 m. (calculated: 508.2 − 451.9 = 56.3 m)"
    assert draft.key_points[0].text == "It is 508.2 m (1,667 ft) high."
