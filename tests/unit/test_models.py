import json

import pytest

from retriever.models import AnswerDraft, ClaimExtraction, Plan, Review
from tests.unit.test_llm import make_llm


def test_null_for_unused_answer_blocks_is_read_as_empty():
    # The reply gpt-oss on Groq gave, which used to fail validation and cost a repair call.
    draft = AnswerDraft.model_validate({
        "title": "Eiffel Tower",
        "tldr": {"text": "Completed in 1889.", "claims": ["C1"]},
        "sections": ["key_points"],
        "key_points": [{"term": "Year", "text": "1889.", "claims": None}],
        "numbers": None, "steps": None, "caveats": None, "details": None, "glossary": None,
        "table": None, "tradeoffs": None, "example": None,
    })
    assert draft.numbers == [] and draft.steps == [] and draft.glossary == []
    assert draft.key_points[0].claims == []  # nested replies are tolerant too
    assert draft.table is None and draft.example is None  # optional blocks stay None


def test_null_text_is_read_as_empty_text():
    review = Review.model_validate({"done": True, "missing": None, "follow_ups": None})
    assert review.missing == "" and review.follow_ups == []
    plan = Plan.model_validate({"understanding": "u", "language": "English", "clarification_question": None,
                                "sub_questions": [{"id": "S1", "question": "q", "search_queries": None, "depends_on": None}]})
    assert plan.clarification_question == "" and plan.sub_questions[0].search_queries == []
    claims = ClaimExtraction.model_validate({"claims": [{"claim": None, "quote": "q", "passage_id": "P1"}]})
    assert claims.claims[0].claim == ""  # dropped later: an empty claim is never verified


def test_real_type_errors_are_still_rejected():
    with pytest.raises(ValueError):
        Review.model_validate({"done": True, "missing": "", "follow_ups": "none"})


@pytest.mark.asyncio
async def test_null_lists_cost_no_repair_call(ctx):
    reply = json.dumps({"title": "T", "tldr": {"text": "x", "claims": ["C1"]}, "sections": None, "numbers": None})
    llm, completions = make_llm(ctx.settings, [reply])
    draft = await llm.structured(ctx, system="s", user="u", schema=AnswerDraft)
    assert draft.sections == [] and draft.numbers == []
    assert len(completions.requests) == 1
