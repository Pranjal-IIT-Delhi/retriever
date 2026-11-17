from unittest.mock import MagicMock, patch
import pytest

from models import Record, RouteDecision, RouteTier
from pipeline import ResearchPipeline
from router import AdaptiveRouter, extract_entities_and_metric


def test_extract_entities_and_metric():
    # Test 3-entity lookup
    q1 = "how many parameter model is fable 5.2, gemini 4 carbon, and gpt 6 astra?"
    ents, metric = extract_entities_and_metric(q1)
    assert "fable 5.2" in ents
    assert "gemini 4 carbon" in ents
    assert "gpt 6 astra" in ents
    assert metric == "parameter"

    # Test vs comparison
    q2 = "pricing of gpt-4o vs claude 3.5 sonnet vs gemini 1.5 pro"
    ents, metric = extract_entities_and_metric(q2)
    assert len(ents) == 3
    assert "gpt-4o" in ents
    assert metric == "pricing"

    # Test single entity context window
    q3 = "what is the context window of deepseek r1?"
    ents, metric = extract_entities_and_metric(q3)
    assert ents == ["deepseek r1"]
    assert metric == "context window"


def test_deterministic_router_factual():
    router = AdaptiveRouter(use_micro_llm_fallback=False)

    decision = router.classify("how many parameter model is fable 5.2, gemini 4 carbon, and gpt 6 astra?")
    assert decision.tier == RouteTier.FAST_PATH
    assert decision.method == "deterministic_rule"
    assert len(decision.target_entities) == 3

    decision2 = router.classify("pricing of aws vs azure vs gcp")
    assert decision2.tier == RouteTier.FAST_PATH
    assert decision2.method == "deterministic_rule"

    decision3 = router.classify("release date of llama 3.3 70b")
    assert decision3.tier == RouteTier.FAST_PATH
    assert decision3.method == "deterministic_rule"


def test_deterministic_router_deep_research():
    router = AdaptiveRouter(use_micro_llm_fallback=False)

    decision = router.classify("Design an eBPF distributed tracing engine in Rust with Raft consensus architecture")
    assert decision.tier == RouteTier.DEEP_RESEARCH
    assert decision.method == "deterministic_rule"

    decision2 = router.classify("Investigate memory leak regressions in Linux kernel 6.8 eBPF subsystem and synthesize root cause")
    assert decision2.tier == RouteTier.DEEP_RESEARCH
    assert decision2.method == "deterministic_rule"


def test_router_user_overrides():
    router = AdaptiveRouter(use_micro_llm_fallback=False)

    # Force deep research on simple lookup
    d1 = router.classify("/deep how many parameter model is fable 5.2")
    assert d1.tier == RouteTier.DEEP_RESEARCH
    assert d1.method == "user_override"

    # Force fast path on complex query
    d2 = router.classify("/fast investigate byzantine fault tolerance trade-offs")
    assert d2.tier == RouteTier.FAST_PATH
    assert d2.method == "user_override"


@patch("pipeline.run_task0_agent")
@patch("pipeline.search")
@patch("pipeline.llm_text")
def test_pipeline_fast_path_execution(mock_llm_text, mock_search, mock_task0):
    # Mock search results
    mock_search.return_value = [
        {"title": "Fable 5.2 Launch", "url": "https://example.com/fable", "snippet": "Fable 5.2 details."},
        {"title": "Gemini 4 Carbon", "url": "https://example.com/gemini", "snippet": "Gemini 4 Carbon overview."},
    ]
    # Mock LLM synthesis
    mock_llm_text.return_value = (
        "## Summary\n"
        "Claude Fable 5.2 and Gemini 4 Carbon parameter counts are undisclosed [1].\n\n"
        "| Model | Status |\n"
        "| Fable 5.2 | Undisclosed [1] |\n"
    )

    pipeline = ResearchPipeline()
    goal = "how many parameter model is fable 5.2 and gemini 4 carbon?"
    report = pipeline.run(goal)

    # Task 0 MUST NOT be called for Fast-Path
    mock_task0.assert_not_called()

    # Exactly 1 synthesis LLM call should be made
    assert mock_llm_text.call_count == 1

    # Report must contain the synthesized text and provenance
    assert "Fable 5.2" in report
    assert "FAST_1" in pipeline.store
    assert pipeline.store["FAST_1"].confidence == "high"


@patch("pipeline.run_task0_agent")
@patch("pipeline.search")
@patch("pipeline.llm_structured")
@patch("pipeline.llm_text")
def test_pipeline_deep_research_execution(mock_llm_text, mock_llm_structured, mock_search, mock_task0):
    from models import ReconnaissanceResult

    # Mock Task 0
    mock_task0.return_value = ReconnaissanceResult(
        summary="Scouting baseline for architecture.",
        macro_scope_header="Distributed Observability Engine",
        topology="flat",
        prompt_chunks=[],
        bifurcations=[],
        verified_sources=["https://example.com/arch"],
    )

    mock_search.return_value = [{"title": "Arch Doc", "url": "https://example.com/arch", "snippet": "Text"}]
    mock_llm_structured.return_value = Record(
        task_id="D1",
        question="Design",
        answer="Architecture design details [1].",
        summary="Design summary",
        evidence=["Evidence 1"],
        sources=["https://example.com/arch"],
        confidence="high",
    )
    mock_llm_text.return_value = "# Final Executive Report\n\nDesign completed."

    pipeline = ResearchPipeline()
    goal = "Design an eBPF distributed tracing engine in Rust with Raft consensus architecture"
    report = pipeline.run(goal)

    # Task 0 MUST be called for Deep Research
    mock_task0.assert_called_once()
    assert "Final Executive Report" in report
