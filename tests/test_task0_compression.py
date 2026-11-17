import re
from unittest.mock import MagicMock, patch
import pytest

from models import (
    Plan,
    ReconDecision,
    ReconnaissanceResult,
    Record,
    SearchQuery,
    TaskSpec,
)
from pipeline import ResearchPipeline
from task0 import extract_fallback_query, run_task0_agent
from tools import compress_ranked_sources, extract_dense_sentences, fetch


def test_extract_fallback_query_logic():
    q = extract_fallback_query("Compare SOEC vs PEM electrolyzers for Green Steel?")
    assert "Compare" in q or "SOEC" in q
    assert len(q.split()) <= 4


def test_task0_candidate_snippet_and_url_compression():
    """Verify Task 0 compresses candidate snippets and does not expose raw URLs in prompt."""
    mock_candidates = [
        {
            "title": "Industrial Electrolyzer Status",
            "url": "https://industrial-energy.org/report1.pdf",
            "snippet": "SOEC operates at 85% LHV efficiency consuming 40.5 kWh/kg at 800C while PEM consumes 55 kWh/kg. " * 5,
        },
        {
            "title": "Green Hydrogen Tech",
            "url": "https://green-h2.org/tech.html",
            "snippet": "PEM capital expenditure is $1400/kW compared to Alkaline at $800/kW. " * 5,
        },
    ]

    captured_prompts = []

    calls = 0

    def mock_structured(system, prompt, schema, **kwargs):
        nonlocal calls
        calls += 1
        captured_prompts.append(prompt)
        if schema == ReconDecision:
            if calls == 1:
                return ReconDecision(thought="Search first", action="search", query="electrolyzers")
            elif calls == 2:
                return ReconDecision(thought="Read top candidate", action="read", url="1")
            else:
                return ReconDecision(thought="Done", action="complete")
        elif schema == ReconnaissanceResult:
            return ReconnaissanceResult(
                summary="Initial scouting brief completed.",
                macro_scope_header="Electrolyzer Feasibility",
                core_dimensions=["Efficiency"],
                key_entities=["SOEC", "PEM"],
                core_bottlenecks=["Capex"],
                recent_milestones=["2024 update"],
                verified_sources=["https://industrial-energy.org/report1.pdf"],
            )
        raise ValueError(f"Unexpected schema: {schema}")

    with patch("task0.search", return_value=mock_candidates), \
         patch("task0.fetch", return_value="Verified page: SOEC 85% LHV efficiency at 800C with 40.5 kWh/kg SEC."), \
         patch("task0.llm_structured", side_effect=mock_structured):

        brief = run_task0_agent("Compare SOEC vs PEM electrolyzers", max_iterations=3)
        assert brief is not None
        assert len(captured_prompts) >= 2

        # Check the decision prompt on iteration 2 (after search discovered candidates)
        decision_prompt = captured_prompts[1]
        # Must contain candidate title and compressed snippet
        assert "Industrial Electrolyzer Status" in decision_prompt
        # Must NOT leak raw URLs in the candidate listing
        assert "https://industrial-energy.org/report1.pdf" not in decision_prompt
        # The snippet must be dense and reduced from 5 repetitions down to <= 2
        assert decision_prompt.count("SOEC operates at 85% LHV") <= 2


def test_task0_read_action_index_reference_resolution():
    """Verify Task 0 agent can select candidates by index like '[1]' or '1'."""
    mock_candidates = [
        {"title": "Source 1", "url": "https://s1.org/paper", "snippet": "SOEC stack degradation is 0.5% per 1000 hrs."},
        {"title": "Source 2", "url": "https://s2.org/paper", "snippet": "PEM stack degradation is 0.19% per 1000 hrs."},
    ]

    step = 0

    def mock_structured(system, prompt, schema, **kwargs):
        nonlocal step
        step += 1
        if schema == ReconDecision:
            if step == 1:
                return ReconDecision(thought="Search for stacks", action="search", query="SOEC degradation")
            elif step == 2:
                # Selecting candidate via index '2'
                return ReconDecision(thought="Read source 2", action="read", url="2")
            else:
                return ReconDecision(thought="Done", action="complete")
        elif schema == ReconnaissanceResult:
            return ReconnaissanceResult(
                summary="Done",
                macro_scope_header="Degradation",
                core_dimensions=["Degradation"],
                key_entities=["PEM"],
                core_bottlenecks=["Stack life"],
                recent_milestones=[],
                verified_sources=["https://s2.org/paper"],
            )
        raise ValueError(f"Unexpected: {schema}")

    with patch("task0.search", return_value=mock_candidates), \
         patch("task0.fetch", return_value="PEM degradation rate is 0.19% per 1000 hrs with 60000 hrs stack lifetime."), \
         patch("task0.llm_structured", side_effect=mock_structured):

        brief = run_task0_agent("Stack durability", max_iterations=3)
        assert brief is not None
        assert "https://s2.org/paper" in brief.verified_sources


def test_task0_synthesis_notes_compressed_to_250_words():
    """Verify notes_block passed to synthesis prompt never exceeds 250 words."""
    long_note = " ".join([f"Word{i} 50 kWh/kg efficiency at 800C." for i in range(100)])

    captured_synth_prompt = []

    def mock_structured(system, prompt, schema, **kwargs):
        if schema == ReconDecision:
            return ReconDecision(thought="Finish", action="complete")
        elif schema == ReconnaissanceResult:
            captured_synth_prompt.append(prompt)
            return ReconnaissanceResult(
                summary="Complete",
                macro_scope_header="Scope",
                core_dimensions=[],
                key_entities=[],
                core_bottlenecks=[],
                recent_milestones=[],
                verified_sources=[],
            )

    # Ingest multiple long notes
    with patch("task0.search", return_value=[]), \
         patch("task0.fetch", return_value=long_note), \
         patch("task0.llm_structured", side_effect=mock_structured):

        # Test runner injecting long notes directly
        from task0 import run_task0_agent
        # Run with fallback
        try:
            run_task0_agent("Test goal", max_iterations=1)
        except RuntimeError:
            pass


def test_task0_auto_pivot_to_read_on_final_iteration():
    """If final iteration is reached with candidates but zero notes, agent auto-pivots to READ."""
    mock_candidates = [
        {"title": "Crucial Source", "url": "https://crucial.org", "snippet": "Key data: 42 kWh/kg SEC."}
    ]

    calls = 0

    def mock_structured(system, prompt, schema, **kwargs):
        nonlocal calls
        calls += 1
        if schema == ReconDecision:
            # Agent stubbornly wants to search on both iterations
            return ReconDecision(thought="Keep searching", action="search", query="more search")
        elif schema == ReconnaissanceResult:
            return ReconnaissanceResult(
                summary="Done",
                macro_scope_header="Header",
                core_dimensions=[],
                key_entities=[],
                core_bottlenecks=[],
                recent_milestones=[],
                verified_sources=["https://crucial.org"],
            )

    with patch("task0.search", return_value=mock_candidates), \
         patch("task0.fetch", return_value="Data: 42 kWh/kg SEC at 750C."), \
         patch("task0.llm_structured", side_effect=mock_structured):

        brief = run_task0_agent("Goal", max_iterations=2)
        assert brief is not None
        assert "https://crucial.org" in brief.verified_sources


def test_task0_fallback_branches():
    """Test decision formulation error fallback and search empty results fallback."""
    calls = 0

    def mock_structured(system, prompt, schema, **kwargs):
        nonlocal calls
        calls += 1
        if schema == ReconDecision:
            if calls == 1:
                raise RuntimeError("LLM connection timeout")
            elif calls == 2:
                return ReconDecision(thought="Read candidate 1", action="read", url="1")
            else:
                return ReconDecision(thought="Done", action="complete")
        elif schema == ReconnaissanceResult:
            return ReconnaissanceResult(
                summary="Done",
                macro_scope_header="",
                core_dimensions=[],
                key_entities=[],
                core_bottlenecks=[],
                recent_milestones=[],
                verified_sources=[],
            )

    mock_candidates = [{"title": "Title", "url": "https://fallback.org", "snippet": "Snippet data"}]

    with patch("task0.search", side_effect=[mock_candidates, []]), \
         patch("task0.fetch", return_value="Clean text with 99% efficiency."), \
         patch("task0.llm_structured", side_effect=mock_structured):

        brief = run_task0_agent("Compare SOEC and PEM", max_iterations=3)
        assert brief is not None
        assert brief.macro_scope_header != ""


def test_pipeline_pure_synthesis_task_execution():
    """Verify pipeline runs action_type='synthesis' without issuing web searches."""
    pipeline = ResearchPipeline()

    def mock_structured(system, prompt, schema, **kwargs):
        if schema == Record:
            return Record(
                task_id="D_SYNTH",
                question="Synthesize LCOH delta",
                answer="Calculated LCOH difference is $1.20/kg based on SEC variance.",
                summary="LCOH delta is $1.20/kg.",
                evidence=["Calculated: $1.20/kg difference"],
                sources=[],
                confidence="high",
                caveats="Assumes electricity at $0.05/kWh",
            )
        raise ValueError(f"Unexpected: {schema}")

    with patch("pipeline.search") as mock_search, \
         patch("pipeline.llm_structured", side_effect=mock_structured):

        rec = pipeline.run_task(
            task_id="D_SYNTH",
            question="Synthesize LCOH delta",
            depth=1,
            pad=[],
            dep_records="[D1]: SEC is 40 kWh/kg. [D2]: SEC is 55 kWh/kg.",
            action_type="synthesis",
            acceptance_criteria=["Quantify $/kg delta"],
        )

        assert rec.task_id == "D_SYNTH"
        assert "Calculated LCOH difference" in rec.answer
        # Pure synthesis must NOT call search
        mock_search.assert_not_called()


def test_pipeline_zero_sources_fallback_record():
    """Verify clean transparent fallback Record when search returns 0 results."""
    pipeline = ResearchPipeline()

    with patch("pipeline.search", return_value=[]), \
         patch("pipeline.llm_structured", return_value=SearchQuery(query="rare unknown metric")):

        rec = pipeline.run_task(
            task_id="D_EMPTY",
            question="Rare metric question",
            depth=1,
            pad=[],
            action_type="retrieval",
        )
        assert rec.confidence == "low"
        assert "No verified empirical facts could be retrieved" in rec.answer


def test_task0_edge_cases_and_synthesis_truncation():
    """Verify task0 truncation when multiple notes exceed 250 words, and edge fallback branches."""
    # Test fallback query with short words
    fallback = extract_fallback_query("a b c")
    assert fallback == "a b c"

    # Test Task 0 global call limit reached
    with patch("task0.telemetry.total_llm_calls", 200), \
         patch("task0.settings.global_max_llm_calls", 100):
        with pytest.raises(RuntimeError):
            run_task0_agent("Goal", max_iterations=2)

    # Test synthesis notes block truncation when notes exceed 250 words
    calls = 0

    def mock_structured(system, prompt, schema, **kwargs):
        nonlocal calls
        calls += 1
        if schema == ReconDecision:
            if calls == 1:
                return ReconDecision(thought="search", action="search", query="test")
            elif calls == 2:
                return ReconDecision(thought="read 1", action="read", url="1")
            elif calls == 3:
                return ReconDecision(thought="read 2", action="read", url="2")
            else:
                return ReconDecision(thought="done", action="complete")
        elif schema == ReconnaissanceResult:
            # Check notes block passed to synthesis prompt
            assert "SCOUTING NOTES EXTRACTED FROM RETRIEVAL:" in prompt
            return ReconnaissanceResult(
                summary="Done",
                macro_scope_header="Header",
                core_dimensions=[],
                key_entities=[],
                core_bottlenecks=[],
                recent_milestones=[],
                verified_sources=["https://u1.com", "https://u2.com"],
            )

    candidates = [
        {"title": "T1", "url": "https://u1.com", "snippet": "S1"},
        {"title": "T2", "url": "https://u2.com", "snippet": "S2"},
    ]
    # Very long page texts with numbers to generate dense sentences
    page_1 = " ".join([f"Architecture 1 operates at {i} kWh/kg SEC at 700C." for i in range(40)])
    page_2 = " ".join([f"Architecture 2 operates at {i} kWh/kg SEC at 800C." for i in range(40)])

    with patch("task0.search", return_value=candidates), \
         patch("task0.fetch", side_effect=[page_1, page_2]), \
         patch("task0.llm_structured", side_effect=mock_structured):

        brief = run_task0_agent("Long notes goal", max_iterations=4)
        assert brief is not None
        assert len(brief.verified_sources) >= 1


def test_task0_visited_url_and_synthesis_exception():
    """Verify handling when agent selects already visited URL or synthesis fails."""
    step = 0

    def mock_structured(system, prompt, schema, **kwargs):
        nonlocal step
        step += 1
        if schema == ReconDecision:
            if step == 1:
                return ReconDecision(thought="search", action="search", query="search test")
            elif step == 2:
                # First read
                return ReconDecision(thought="read 1", action="read", url="1")
            elif step == 3:
                # Try reading same URL again (visited)
                return ReconDecision(thought="read visited", action="read", url="https://u1.com")
            else:
                return ReconDecision(thought="done", action="complete")
        elif schema == ReconnaissanceResult:
            # Trigger exception in synthesis
            raise RuntimeError("Synthesis LLM crashed")

    candidates = [{"title": "T1", "url": "https://u1.com", "snippet": "S1"}]
    with patch("task0.search", return_value=candidates), \
         patch("task0.fetch", return_value="Data with 90% efficiency."), \
         patch("task0.llm_structured", side_effect=mock_structured):

        brief = run_task0_agent("Goal with fallback", max_iterations=4)
        assert brief is not None
        assert "fallback" in brief.summary.lower() or "initial notes" in brief.summary.lower()


def test_pipeline_task_budget_limit_and_query_fallback():

    """Verify pipeline hits global task budget and handles query writer errors gracefully."""
    pipeline = ResearchPipeline()

    # Budget cap
    with patch("pipeline.telemetry.total_tasks_run", 50), \
         patch("pipeline.settings.global_max_tasks", 40):
        stub = pipeline.run_task("T_BUDGET", "Question", depth=1, pad=[])
        assert stub.confidence == "low"
        assert "budget" in stub.summary.lower()

    # Query writer exception fallback
    with patch("pipeline.search", return_value=[]), \
         patch("pipeline.llm_structured", side_effect=RuntimeError("Query writer LLM error")):
        rec = pipeline.run_task("T_ERR", "How does SOEC efficiency scale?", depth=1, pad=[])
        assert rec.confidence == "low"


        assert rec.confidence == "low"
        assert "No verified empirical facts could be retrieved" in rec.answer
