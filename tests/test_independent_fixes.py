import sys
from pathlib import Path
from unittest.mock import patch

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from models import Plan, Record, SearchQuery
from prompts import PLANNER_SYSTEM, RECORD_WRITER_SYSTEM
from tools import extract_relevant_snippets, is_scrapable_url


def test_independent_token_budget_capacity():
    """Verify that snippet extraction delivers dense metrics within budget."""
    paragraphs = [
        f"Paragraph {i}: Detailed engineering specifications with metric {i * 10} kWh, motor {i * 50} hp, and payload {i * 100} kg."
        for i in range(1, 100)
    ]
    long_article = "\n\n".join(paragraphs)
    assert len(long_article) > 8000

    extracted = extract_relevant_snippets(long_article, query="metric kWh motor hp payload", max_chars=settings.snippet_max_chars)

    assert len(extracted) > 800
    assert len(extracted) <= settings.snippet_max_chars
    assert "kWh" in extracted
    assert "payload" in extracted


def test_independent_snippet_scoring_on_technical_data():
    """Verify snippet scoring prioritizes technical data and tables over introductory fluff."""
    text = (
        "Welcome to our automotive blog! We have been reviewing vehicles for 20 years from our office.\n\n"
        "Introduction: Cargo vans are very useful vehicles for delivery and commercial transportation in cities.\n\n"
        "Technical Specifications Table:\n"
        "| Model | Battery Capacity | Peak Power | Payload |\n"
        "| Model A | 100 kWh | 320 hp | 2663 lbs |\n"
        "| Model B | 135 kWh | 320 hp | 2513 lbs |\n\n"
        "Concluding Remarks: We hope you enjoyed this overview. Please subscribe to our email newsletter!"
    )

    query = "Model battery kWh payload hp"
    snippet = extract_relevant_snippets(text, query=query, max_chars=2000)

    # Must extract the technical specifications table
    assert "Model A" in snippet
    assert "100 kWh" in snippet
    assert "320 hp" in snippet
    # Introductory fluff should not crowd out the table
    assert "Please subscribe to our email newsletter" not in snippet


def test_independent_unscrapable_url_filtering():
    """Verify video and social media URLs are identified as unscrapable to prevent 429/empty blocks."""
    assert is_scrapable_url("https://www.caranddriver.com/commercial-van") is True
    assert is_scrapable_url("https://example.com/products/cam") is True
    assert is_scrapable_url("https://www.youtube.com/watch?v=atDqamHn2ks") is False
    assert is_scrapable_url("https://youtu.be/xyz123") is False
    assert is_scrapable_url("https://www.facebook.com/post/123") is False


def test_independent_architecture_intact():
    """Verify Plan schema and prompts preserve the 12-subsystem capacity without hardcoded reductions."""
    assert "maximum 12" in PLANNER_SYSTEM
    plan_field_desc = Plan.model_fields["tasks"].description
    assert "maximum 12" in plan_field_desc


def test_independent_url_handling_and_attention_preservation():
    """Verify sources are automatically tracked and preserved by the system."""
    assert "sources are tracked automatically by the system" in RECORD_WRITER_SYSTEM


def test_hierarchical_scope_header_propagation():
    """Verify that macro problem scope header is propagated from planner to query writer and record synthesizer."""
    from pipeline import ResearchPipeline

    pipeline = ResearchPipeline()
    prompts_captured = []

    def mock_structured(system, user, schema, **kwargs):
        prompts_captured.append((system, user, schema))
        if schema == SearchQuery:
            return SearchQuery(query="commercial storage capacity specs")
        elif schema == Record:
            return Record(
                task_id="D2",
                question="Storage capacity",
                answer="Capacity is 135 Wh/kg.",
                summary="Capacity 135 Wh/kg.",
                evidence=["Measured storage capacity is 135 Wh/kg."],
                sources=["https://example.com/specs"],
                confidence="high",
            )
        raise ValueError(f"Unexpected schema: {schema}")

    with patch("pipeline.search", return_value=[{"title": "Specs", "url": "https://example.com/specs", "snippet": "na"}]), \
         patch("pipeline.fetch", return_value="Measured storage capacity is 135 Wh/kg."), \
         patch("pipeline.llm_structured", side_effect=mock_structured):

        rec = pipeline.run_task(
            task_id="D2",
            question="What is the storage capacity?",
            depth=1,
            pad=[],
            overarching_goal="Commercial fleet energy evaluation",
            parent_domain="Storage Benchmarking",
            scope_header="Commercial High-Density Storage Chemistry",
            acceptance_criteria=["Storage capacity in Wh/kg"],
            action_type="retrieval",
        )

        assert rec.task_id == "D2"
        assert rec.confidence == "high"

        # Check Query Writer user prompt received scope_header as secondary filter
        qw_call = [p for p in prompts_captured if p[2] == SearchQuery][0]
        assert "GLOBAL PROBLEM SCOPE HEADER (SECONDARY FILTER): Commercial High-Density Storage Chemistry" in qw_call[1]
        assert "PRIMARY TARGET QUESTION: What is the storage capacity?" in qw_call[1]

        # Check Record Writer received scope_header
        rw_call = [p for p in prompts_captured if p[2] == Record][0]
        assert "GLOBAL PROBLEM SCOPE: Commercial High-Density Storage Chemistry" in rw_call[1]
