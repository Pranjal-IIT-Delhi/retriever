import pytest

from retriever.models import PlannedQuestion as Q
from retriever.planner import dependency_levels, make_plan, normalize_questions
from tests.conftest import FakeLLM


def test_ids_are_renumbered_and_dependencies_follow():
    items = [Q(id="a", question="First?", search_queries=["one"]), Q(id="b", question="Second?", depends_on=["a"])]
    out = normalize_questions(items, "fallback", limit=5)
    assert [q.id for q in out] == ["S1", "S2"]
    assert out[1].depends_on == ["S1"]
    assert out[1].search_queries == ["Second?"]  # a question with no queries searches for itself


def test_unknown_self_and_cyclic_dependencies_are_removed():
    items = [
        Q(id="S1", question="A?", depends_on=["S2", "S9", "S1"]),
        Q(id="S2", question="B?", depends_on=["S1"]),
    ]
    out = normalize_questions(items, "fallback", limit=5)
    levels = dependency_levels(out)
    assert sum(len(level) for level in levels) == 2
    assert out[0].depends_on == []


def test_limit_and_empty_fallback():
    items = [Q(id=str(i), question=f"Q{i}?") for i in range(10)]
    assert len(normalize_questions(items, "fallback", limit=3)) == 3
    only = normalize_questions([], "What is X?", limit=3)
    assert only[0].question == "What is X?" and only[0].search_queries == ["What is X?"]


def test_follow_ups_may_depend_on_finished_questions():
    items = [Q(id="x", question="Follow up?", depends_on=["S1", "S7"])]
    out = normalize_questions(items, "", limit=2, prefix="R1.", finished_ids={"S1"})
    assert out[0].id == "R1.1"
    assert out[0].depends_on == ["S1"]


def test_levels_run_independent_questions_together():
    items = [Q(id="S1", question="a"), Q(id="S2", question="b"), Q(id="S3", question="c", depends_on=["S1", "S2"])]
    levels = dependency_levels(items)
    assert [[q.id for q in level] for level in levels] == [["S1", "S2"], ["S3"]]


@pytest.mark.asyncio
async def test_planner_failure_falls_back_to_single_question(ctx):
    llm = FakeLLM({})  # no handler: the call raises
    plan = await make_plan(ctx, llm, [])
    assert [q.question for q in plan.sub_questions] == ["test question"]
