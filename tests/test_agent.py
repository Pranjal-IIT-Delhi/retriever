import pytest
from pydantic import ValidationError

from models import (
    Plan,
    Record,
    SearchQuery,
    TaskSpec,
)
from pipeline import pad_line, topological_sort_tasks
from tools import extract_relevant_snippets


def test_task_spec_and_plan_validation():
    t1 = TaskSpec(id="T1", question="What is EV market share in 2024?", depends_on=[])
    t2 = TaskSpec(id="T2", question="What are the battery cost trends?", depends_on=["T1"])
    plan = Plan(tasks=[t1, t2])

    assert len(plan.tasks) == 2
    assert plan.tasks[0].id == "T1"
    assert plan.tasks[1].depends_on == ["T1"]


def test_record_validation():
    rec = Record(
        task_id="T1",
        question="What is EV market share?",
        answer="Global EV sales reached approximately 17 million in 2024.",
        summary="EV sales reached ~17M in 2024 (~20% market share).",
        evidence=["IEA Global EV Outlook 2024 shows 17M electric car sales."],
        sources=["https://example.com/reports/global-ev-outlook-2024"],
        confidence="high",
        caveats="Data includes both BEV and PHEV.",
        subtasks=["European regional analysis"],
    )
    assert rec.task_id == "T1"
    assert rec.confidence == "high"
    assert len(rec.evidence) == 1

    # Invalid confidence value must fail Pydantic validation
    with pytest.raises(ValidationError):
        Record(
            task_id="T2",
            question="Q?",
            answer="A",
            summary="S",
            confidence="super_high",  # invalid literal
        )


def test_search_query_validation():
    sq = SearchQuery(query="commercial electric truck payload kg")
    assert sq.query == "commercial electric truck payload kg"

    with pytest.raises(ValidationError):
        SearchQuery(query="")


def test_topological_sort_linear():
    tasks = [
        TaskSpec(id="T3", question="Q3", depends_on=["T2"]),
        TaskSpec(id="T1", question="Q1", depends_on=[]),
        TaskSpec(id="T2", question="Q2", depends_on=["T1"]),
    ]
    sorted_tasks = topological_sort_tasks(tasks)
    sorted_ids = [t.id for t in sorted_tasks]
    assert sorted_ids == ["T1", "T2", "T3"]


def test_topological_sort_diamond():
    tasks = [
        TaskSpec(id="T4", question="Q4", depends_on=["T2", "T3"]),
        TaskSpec(id="T2", question="Q2", depends_on=["T1"]),
        TaskSpec(id="T3", question="Q3", depends_on=["T1"]),
        TaskSpec(id="T1", question="Q1", depends_on=[]),
    ]
    sorted_tasks = topological_sort_tasks(tasks)
    sorted_ids = [t.id for t in sorted_tasks]
    assert sorted_ids[0] == "T1"
    assert sorted_ids[-1] == "T4"
    assert set(sorted_ids[1:3]) == {"T2", "T3"}


def test_topological_sort_cycle_fallback():
    # Mutual dependency: T1 depends on T2, T2 depends on T1
    tasks = [
        TaskSpec(id="T1", question="Q1", depends_on=["T2"]),
        TaskSpec(id="T2", question="Q2", depends_on=["T1"]),
    ]
    sorted_tasks = topological_sort_tasks(tasks)
    assert len(sorted_tasks) == 2


def test_pad_line_formatting():
    rec = Record(
        task_id="T2",
        question="EV battery cost trend",
        answer="Falling approx 10% per year",
        summary="falling ~10%/yr 2015-2024",
        sources=["https://example.com/1", "https://example.com/2", "https://example.com/3"],
        confidence="med",
        caveats="global avg",
    )
    line = pad_line(rec)
    assert "T2" in line
    assert "falling ~10%/yr" in line
    assert "src: 3" in line
    assert "conf: med" in line
    assert "caveat: global avg" in line


def test_extract_relevant_snippets():
    full_text = (
        "Welcome to our blog about clean energy.\n"
        "Lithium carbonate prices in 2024 dropped sharply to $14,000 per metric ton.\n"
        "Our team has been writing reviews for over twenty years in our London office.\n"
        "Global battery production reached 4 GWh in 2024, expanding rapidly.\n"
        "Subscribe to our newsletter for more updates."
    )

    snippets = extract_relevant_snippets(full_text, query="lithium carbonate price 2024", max_chars=300)
    assert "Lithium carbonate prices in 2024" in snippets
    assert "Subscribe to our newsletter" not in snippets


def test_fetch_read_full_vs_snippet_lengths():
    article = (
        "Section 1: General introductory remarks with no numbers.\n" * 10 +
        "Section 2: High density storage capacity reached 4 GWh in 2024.\n" +
        "Section 3: Concluding remarks and legal disclaimers.\n" * 10
    )

    snippet_result = extract_relevant_snippets(article, query="storage capacity 2024", max_chars=400)
    assert len(snippet_result) <= 400
    assert "High density storage capacity reached 4 GWh in 2024" in snippet_result
