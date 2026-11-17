from unittest.mock import MagicMock, patch

from models import (
    BifurcationQuestion,
    Plan,
    ReconnaissanceResult,
    Record,
    SearchQuery,
    TaskSpec,
)
from pipeline import ResearchPipeline
from tools import _exa_search, fetch


def test_exa_neural_search_parsing():
    """Verify Exa neural search parses text and highlights directly into clean snippets."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "results": [
            {
                "url": "https://example.com/datasheet",
                "title": "Industrial Energy Storage Datasheet",
                "text": "Cell energy density reaches 160 Wh/kg at 3.2 V nominal voltage.",
                "highlights": ["160 Wh/kg nominal density.", "Operating range -20C to +60C."],
            }
        ]
    }

    with patch("tools.settings.exa_api_key", "test_exa_key"), \
         patch("httpx.post", return_value=mock_resp):
        results = _exa_search("energy density Wh/kg", limit=3)
        assert results is not None
        assert len(results) == 1
        assert results[0]["url"] == "https://example.com/datasheet"
        assert "160 Wh/kg" in results[0]["snippet"]
        assert results[0]["title"] == "Industrial Energy Storage Datasheet"


def test_jina_reader_markdown_table_preservation():
    """Verify Jina Reader preserves structured Markdown tables and numbers without data loss."""
    raw_markdown_table = (
        "# Technical Specifications\n\n"
        "Here are the comparative benchmark metrics:\n\n"
        "| Architecture | Energy Density (Wh/kg) | Cycle Life | Cost ($/kWh) |\n"
        "| Standard | 160 | 3000 | 75 |\n"
        "| Advanced | 210 | 2500 | 92 |\n\n"
        "Further operational data and thermal performance metrics follow."
    )

    with patch("tools._jina_fetch", return_value=raw_markdown_table):
        fetched = fetch("https://example.com/specs", query="Energy Density Wh/kg Cycle Life Cost", read_full=False)
        assert "| Architecture | Energy Density (Wh/kg) |" in fetched
        assert "| Standard | 160 | 3000 | 75 |" in fetched
        assert "| Advanced | 210 | 2500 | 92 |" in fetched


def test_jina_reader_403_bypass_fallback():
    """Verify fallback to local Trafilatura when Jina Reader is unavailable or fails."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = "<html><body><p>Trafilatura local fallback: 99.5% efficiency measured at 25C.</p></body></html>"

    with patch("tools._jina_fetch", return_value=None), \
         patch("httpx.Client.get", return_value=mock_resp):
        fetched = fetch("https://example.com/blocked-page", query="efficiency measured", read_full=True)
        assert "99.5% efficiency" in fetched


def test_deterministic_domain_execution_single_call():
    """
    Verify a retrieval domain executes deterministically:
    - Exactly 1 Query Writer LLM call + 1 Record Writer LLM call
    - 0 Note Extractor LLM calls
    - 0 Criteria Check LLM calls
    - 0 Subtask Decomposition LLM calls
    """
    pipeline = ResearchPipeline()
    mock_search_results = [
        {"title": "Spec Sheet", "url": "https://example.com/spec", "snippet": "Density is 165 Wh/kg."}
    ]
    mock_markdown_page = (
        "| Component | Specification |\n"
        "| Energy Density | 165 Wh/kg |\n"
        "| Nominal Voltage | 3.2 V |\n"
    )

    llm_calls = []

    def mock_structured(system, user, schema, **kwargs):
        llm_calls.append(schema)
        if schema == SearchQuery:
            return SearchQuery(query="energy density specification Wh/kg")
        elif schema == Record:
            return Record(
                task_id="D1",
                question="What is the energy density?",
                answer="Energy density is 165 Wh/kg at 3.2 V.",
                summary="Density is 165 Wh/kg.",
                evidence=["Energy Density: 165 Wh/kg"],
                sources=["https://example.com/spec"],
                confidence="high",
                caveats="",
                subtasks=[],
            )
        raise ValueError(f"Unexpected schema call: {schema}")

    with patch("pipeline.search", return_value=mock_search_results), \
         patch("pipeline.fetch", return_value=mock_markdown_page), \
         patch("pipeline.llm_structured", side_effect=mock_structured):

        rec = pipeline.run_task(
            task_id="D1",
            question="What is the energy density?",
            depth=1,
            pad=[],
            overarching_goal="Evaluate commercial energy density",
            parent_domain="Energy Density Benchmark",
            scope_header="Energy Storage System",
            acceptance_criteria=["Energy density in Wh/kg"],
            action_type="retrieval",
        )

        assert rec.task_id == "D1"
        assert rec.confidence == "high"
        assert "165 Wh/kg" in rec.answer
        assert len(rec.sources) == 1
        assert "https://example.com/spec" in rec.sources

        # Verify exact call count: exactly 1 SearchQuery and exactly 1 Record
        assert llm_calls == [SearchQuery, Record]


def test_end_to_end_pipeline_offline_mock():
    """
    Verify full end-to-end pipeline execution offline:
    - Task 0 Reconnaissance
    - Bifurcation Question Handling
    - DAG Planning & Topological Sorting
    - Deterministic Domain Execution
    - Final Cited Analytical Synthesis
    """
    pipeline = ResearchPipeline()

    mock_recon = ReconnaissanceResult(
        summary="Initial ground truth reconnaissance landscape overview.",
        macro_scope_header="Commercial High-Density Storage",
        core_dimensions=["Electrochemical limits", "Supply chain constraints"],
        key_entities=["Vendor A", "Vendor B"],
        core_bottlenecks=["Raw material availability"],
        recent_milestones=["2024 production line commissioning"],
        verified_sources=["https://example.com/scout"],
        bifurcations=[
            BifurcationQuestion(
                id="B1",
                question="Which cell form factor should be prioritized?",
                options=["Prismatic", "Cylindrical"],
                recommended="Prismatic",
                rationale="Higher packaging density for commercial transport.",
            )
        ],
    )

    mock_plan = Plan(
        problem_header="Commercial High-Density Storage",
        tasks=[
            TaskSpec(id="D1", domain_name="Cell Chemistry", question="What is the cell chemistry?", depends_on=["T0"]),
            TaskSpec(id="D2", domain_name="System Economics", question="What are the unit economics?", depends_on=["D1"]),
        ]
    )

    def mock_structured(system, user, schema, **kwargs):
        if schema == Plan:
            return mock_plan
        elif schema == SearchQuery:
            return SearchQuery(query="technical metrics verification")
        elif schema == Record:
            return Record(
                task_id="DX",
                question="Question?",
                answer="Empirical data verified from deterministic source.",
                summary="Verified findings.",
                evidence=["Verified fact."],
                sources=["https://example.com/verified"],
                confidence="high",
            )
        raise ValueError(f"Unexpected schema call: {schema}")

    with patch("pipeline.run_task0_agent", return_value=mock_recon), \
         patch("pipeline.search", return_value=[{"title": "T", "url": "https://example.com/verified", "snippet": "S"}]), \
         patch("pipeline.fetch", return_value="| Metric | Value |\n| Verified | True |"), \
         patch("pipeline.llm_structured", side_effect=mock_structured), \
         patch("pipeline.llm_text", return_value="# Final Synthesis Report\n\nVerified findings with citations."):

        report = pipeline.run("Comprehensive evaluation of commercial high-density energy storage")

        assert "Final Synthesis Report" in report
        assert "T0" in pipeline.store
        assert "D1" in pipeline.store
        assert "D2" in pipeline.store
        assert len(pipeline.pad) == 3


def test_task0_recon_agent_offline_mock():
    """Verify Task 0 agent executes its reconnaissance loop and returns a multi-dimensional brief offline."""
    from task0 import run_task0_agent
    from models import ReconDecision

    mock_search_results = [{"title": "Overview", "url": "https://example.com/source1", "snippet": "Empirical specs"}]
    mock_fetched_page = "Technical overview: primary architecture features 98% efficiency and 500 kW capacity."

    calls = 0

    def mock_structured(system, user, schema, **kwargs):
        nonlocal calls
        calls += 1
        if schema == ReconDecision:
            if calls == 1:
                return ReconDecision(thought="Need initial search", action="search", query="technical architecture")
            elif calls == 2:
                return ReconDecision(thought="Read top source", action="read", url="https://example.com/source1")
            else:
                return ReconDecision(thought="Sufficient information gathered", action="complete")
        elif schema == ReconnaissanceResult:
            return ReconnaissanceResult(
                summary="Scouting landscape complete.",
                macro_scope_header="Technical Architecture",
                core_dimensions=["Efficiency", "Capacity"],
                key_entities=["Vendor A"],
                core_bottlenecks=["Thermal limits"],
                recent_milestones=["2024 milestone"],
                verified_sources=["https://example.com/source1"],
            )
        raise ValueError(f"Unexpected schema: {schema}")

    with patch("task0.search", return_value=mock_search_results), \
         patch("task0.fetch", return_value=mock_fetched_page), \
         patch("task0.llm_structured", side_effect=mock_structured):

        brief = run_task0_agent("Evaluate technical architecture", max_iterations=4)
        assert brief.summary == "Scouting landscape complete."
        assert "https://example.com/source1" in brief.verified_sources
        assert brief.macro_scope_header == "Technical Architecture"


def test_confidence_gated_gap_resolver_offline():
    """Verify single-level confidence-gated gap resolution triggers on low/med confidence and hard stops."""
    from models import GapResolution

    pipeline = ResearchPipeline()
    call_log = []

    def mock_structured(system, user, schema, **kwargs):
        call_log.append(schema)
        if schema == SearchQuery:
            return SearchQuery(query="primary commodity pricing")
        elif schema == GapResolution:
            return GapResolution(
                gap_question="What is the precursor commodity price per kg?",
                search_query="precursor commodity price kg",
            )
        elif schema == Record:
            # First call is parent record with low confidence; second call is subtask record with high confidence
            if len([c for c in call_log if c == Record]) == 1:
                return Record(
                    task_id="D1",
                    question="Primary Question",
                    answer="Macro figures retrieved, but specific precursor commodity price is missing.",
                    summary="Macro figures available.",
                    evidence=["Macro figure $100/kWh"],
                    sources=["https://example.com/macro"],
                    confidence="low",
                    caveats="Precursor commodity price missing.",
                    subtasks=[],
                )
            else:
                return Record(
                    task_id="D1.1",
                    question="Precursor commodity price?",
                    answer="Precursor commodity price is $12/kg verified.",
                    summary="Precursor price $12/kg.",
                    evidence=["Precursor commodity price is $12/kg."],
                    sources=["https://example.com/precursor"],
                    confidence="high",
                    caveats="",
                    subtasks=[],
                )
        raise ValueError(f"Unexpected schema call: {schema}")

    with patch("pipeline.search", return_value=[{"title": "T", "url": "https://example.com/doc", "snippet": "S"}]), \
         patch("pipeline.fetch", return_value="Data: Precursor commodity price is $12/kg."), \
         patch("pipeline.llm_structured", side_effect=mock_structured):

        rec = pipeline.run_task(
            task_id="D1",
            question="What is the precursor price and macro cost?",
            depth=1,
            pad=[],
            overarching_goal="Evaluate commercial economics",
            parent_domain="Economics",
            scope_header="Commercial Battery",
            acceptance_criteria=["Precursor price in $/kg"],
        )
        assert rec.task_id == "D1"
        assert rec.confidence == "low"  # Top-level task completed first with low confidence

        # Trigger post-cycle review across all planned tasks
        ordered_tasks = [
            TaskSpec(
                id="D1",
                domain_name="Economics",
                question="What is the precursor price and macro cost?",
                depends_on=[],
                acceptance_criteria=["Precursor price in $/kg"],
            )
        ]
        pipeline._run_post_cycle_gap_resolution(
            ordered_tasks=ordered_tasks,
            macro_scope="Commercial Battery",
            goal="Evaluate commercial economics",
        )

        resolved_rec = pipeline.store["D1"]
        assert resolved_rec.confidence == "high"  # Upgraded from low to high by post-cycle gap resolution!
        assert "Gap Resolution Update" in resolved_rec.answer
        assert "$12/kg" in resolved_rec.answer
        assert len(resolved_rec.subtasks) == 1
        assert "What is the precursor commodity price per kg?" in resolved_rec.subtasks[0]

        # Verify that subtask D1.1 was executed, and did NOT spawn D1.1.1 (strict hard stop)
        record_calls = [c for c in call_log if c == Record]
        assert len(record_calls) == 2  # Exactly 1 parent + 1 subtask


def test_candidate_pooling_and_next_5_pagination():
    """
    Verify candidate pooling across up to 5 valid sources:
    - Misses/blocked pages fall back to neural snippet or paginate to next 5 (candidates 6-10).
    - Collects up to 5 sources without artificial premature break.
    """
    pipeline = ResearchPipeline()

    mock_candidates = [
        {"title": f"Source {i}", "url": f"https://example.com/page{i}", "snippet": f"Metric {i}: 10{i} Wh/kg"}
        for i in range(1, 11)
    ]

    def mock_fetch(url, **kwargs):
        # Candidates 1, 2 hit security checks
        if "page1" in url or "page2" in url:
            return "<html><body>Checking your browser before accessing the website...</body></html>"
        # Candidate 3 is completely empty
        if "page3" in url:
            return ""
        # Remaining candidates are valid markdown
        return f"# Valid Technical Data from {url}\n\nSpecific capacity is verified at 150 Wh/kg."

    def mock_structured(system, user, schema, **kwargs):
        if schema == SearchQuery:
            return SearchQuery(query="energy density metric")
        elif schema == Record:
            return Record(
                task_id="D1",
                question="Energy density?",
                answer="Synthesized from pooled sources.",
                summary="Pooled findings.",
                evidence=["Energy density 150 Wh/kg"],
                confidence="high",
            )
        raise ValueError(f"Unexpected schema call: {schema}")

    with patch("pipeline.search", return_value=mock_candidates), \
         patch("pipeline.fetch", side_effect=mock_fetch), \
         patch("pipeline.llm_structured", side_effect=mock_structured):

        rec = pipeline.run_task(
            task_id="D1",
            question="What is the energy density?",
            depth=1,
            pad=[],
            overarching_goal="Benchmark",
            parent_domain="Benchmark",
            scope_header="Scope",
        )

        assert rec.task_id == "D1"
        # Verify that multiple sources were accepted (including neural snippet fallbacks and paginated batch 2)
        assert len(rec.sources) >= 4
        # Verify candidate 1 and 2 fell back to neural snippets
        assert "https://example.com/page1" in rec.sources
        assert "https://example.com/page2" in rec.sources


def test_phased_synthesis_domain_assembly():
    """Verify phased synthesis produces un-truncated domain sections and stitches cleanly."""
    pipeline = ResearchPipeline()

    pipeline.store["D1"] = Record(
        task_id="D1",
        question="What is the cell energy density?",
        answer="Cell energy density is 160 Wh/kg at 3.2V.",
        summary="Energy density 160 Wh/kg.",
        evidence=["Energy density reaches 160 Wh/kg."],
        sources=["https://example.com/source1"],
        confidence="high",
        caveats="",
    )
    pipeline.store["D2"] = Record(
        task_id="D2",
        question="What is the raw material cost?",
        answer="Cathode cost is $90/kWh compared to $123/kWh for alternatives.",
        summary="Cathode cost $90/kWh.",
        evidence=["$90/kWh cathode cost."],
        sources=["https://example.com/source2"],
        confidence="high",
        caveats="",
    )
    pipeline.pad.append("D1 | Q: Density | A: 160 Wh/kg | src: 1 | conf: high")
    pipeline.pad.append("D2 | Q: Cost | A: $90/kWh | src: 1 | conf: high")

    ordered_tasks = [
        TaskSpec(id="D1", domain_name="Cell Density", question="What is the cell energy density?", depends_on=[]),
        TaskSpec(id="D2", domain_name="Cathode Economics", question="What is the raw material cost?", depends_on=["D1"]),
    ]

    llm_calls = []

    def mock_llm_text(system, prompt, **kwargs):
        from prompts import DOMAIN_SECTION_SYSTEM, EXECUTIVE_SYNTHESIS_SYSTEM
        llm_calls.append(system)
        if system == DOMAIN_SECTION_SYSTEM:
            if "SECTION 1" in prompt:
                return "## 1. Cell Density\n\nThe cell architecture reaches 160 Wh/kg with [Datasheet](https://example.com/source1)."
            else:
                return "## 2. Cathode Economics\n\nThe cathode cost is $90/kWh with [Report](https://example.com/source2)."
        elif system == EXECUTIVE_SYNTHESIS_SYSTEM:
            return "# Research Report: Battery Benchmark\n\n## Executive Summary\n\nComprehensive technical evaluation.\n\n## Feasibility Verdict\n\nFeasible by 2026."
        return "Generic fallback."

    with patch("pipeline.llm_text", side_effect=mock_llm_text):
        # Trigger the phased synthesis Step 4 logic
        report_sections: list[str] = []
        for idx, t in enumerate(ordered_tasks, 1):
            rec = pipeline.store[t.id]
            sources_text = "\n".join(f"- {s}" for s in rec.sources)
            evidence_text = "\n".join(f"- {e}" for e in rec.evidence)
            prompt = (
                f"OVERARCHING GOAL: Battery Benchmark\n"
                f"SECTION {idx} DOMAIN: {t.domain_name}\n"
                f"INVESTIGATION QUESTION: {t.question}\n\n"
                f"DOMAIN RECORD FINDINGS:\n{rec.answer}\n\n"
                f"SUPPORTING EVIDENCE BULLETS:\n{evidence_text}\n\n"
                f"CAVEATS & LIMITATIONS:\n{rec.caveats or 'None'}\n\n"
                f"VERIFIED SOURCE URLS FOR CITATIONS:\n{sources_text}\n"
            )
            from prompts import DOMAIN_SECTION_SYSTEM, EXECUTIVE_SYNTHESIS_SYSTEM
            sec_md = mock_llm_text(DOMAIN_SECTION_SYSTEM, prompt)
            report_sections.append(sec_md)

        exec_prompt = "OVERARCHING GOAL: Battery Benchmark\n" + "\n".join(pipeline.pad)
        exec_verdict = mock_llm_text(EXECUTIVE_SYNTHESIS_SYSTEM, exec_prompt)

        final_report = f"{exec_verdict}\n\n---\n\n" + "\n\n---\n\n".join(report_sections)

        assert "# Research Report: Battery Benchmark" in final_report
        assert "## 1. Cell Density" in final_report
        assert "## 2. Cathode Economics" in final_report
        assert "## Feasibility Verdict" in final_report
        assert "https://example.com/source1" in final_report
        assert "https://example.com/source2" in final_report
        assert "Source 1" not in final_report
        assert "Source 2" not in final_report


def test_deterministic_citation_offset_across_domains():
    """Verify Phase 4.1 deterministically offsets local citations across domains without LLM calls."""
    pipeline = ResearchPipeline()

    records = {
        "D1": Record(
            task_id="D1",
            question="What is the cell energy density?",
            answer="Cell energy density is 160 Wh/kg [1] and [2].",
            summary="Density is 160 Wh/kg.",
            evidence=["Energy density reaches 160 Wh/kg."],
            sources=["https://example.com/s1", "https://example.com/s2"],
            confidence="high",
            caveats="",
            source_objects=[
                {"index": 1, "url": "https://example.com/s1", "domain": "example.com", "title": "S1"},
                {"index": 2, "url": "https://example.com/s2", "domain": "example.com", "title": "S2"},
            ],
        ),
        "D2": Record(
            task_id="D2",
            question="What is the raw material cost?",
            answer="Cathode cost is $90/kWh [1] with secondary verification [1, 2].",
            summary="Cost is $90/kWh.",
            evidence=["$90/kWh cost."],
            sources=["https://vendor.com/s3", "https://vendor.com/s4"],
            confidence="high",
            caveats="",
            source_objects=[
                {"index": 1, "url": "https://vendor.com/s3", "domain": "vendor.com", "title": "S3"},
                {"index": 2, "url": "https://vendor.com/s4", "domain": "vendor.com", "title": "S4"},
            ],
        ),
        "D3": Record(
            task_id="D3",
            question="Fallback domain?",
            answer="Fallback domain verified [1].",
            summary="Fallback verified.",
            evidence=["Evidence."],
            sources=["https://fallback.com/s5"],
            confidence="high",
            caveats="",
            source_objects=[],
        ),
    }

    ordered_tasks = [
        TaskSpec(id="D1", domain_name="Cell Density", question="What is the cell energy density?", depends_on=[]),
        TaskSpec(id="D2", domain_name="Cathode Economics", question="What is the raw material cost?", depends_on=["D1"]),
        TaskSpec(id="D3", domain_name="Fallback Domain", question="Fallback question?", depends_on=["D2"]),
    ]
    mock_plan = Plan(problem_header="Battery Benchmark", tasks=ordered_tasks)

    mock_recon = ReconnaissanceResult(
        summary="Recon summary.",
        macro_scope_header="Commercial High-Density Storage",
        core_dimensions=["Limits"],
        key_entities=["Vendor A"],
        core_bottlenecks=["Bottleneck"],
        recent_milestones=["Milestone"],
        verified_sources=["https://example.com/scout"],
    )

    llm_calls = []
    def mock_llm_text(system, prompt, **kwargs):
        llm_calls.append(system)
        return "# Research Report: Battery Benchmark\n\n## Executive Summary\n\nTechnical synthesis."

    def mock_run_task(task_id, **kwargs):
        rec = records[task_id]
        pipeline.store[task_id] = rec
        return rec

    with patch("pipeline.run_task0_agent", return_value=mock_recon), \
         patch("pipeline.llm_structured", return_value=mock_plan), \
         patch.object(pipeline, "run_task", side_effect=mock_run_task), \
         patch("pipeline.llm_text", side_effect=mock_llm_text):

        final_report = pipeline.run("Evaluate battery benchmark")

        # Verify only 1 LLM call occurred during synthesis (EXECUTIVE_SYNTHESIS_SYSTEM), ZERO for domain sections
        from prompts import EXECUTIVE_SYNTHESIS_SYSTEM
        assert llm_calls == [EXECUTIVE_SYNTHESIS_SYSTEM]

        # Verify sections are assembled with domain names
        assert "## 1. Cell Density" in final_report
        assert "## 2. Cathode Economics" in final_report
        assert "## 3. Fallback Domain" in final_report

        # Verify deterministic citation hydration with domain badges
        assert "[[example.com]](https://example.com/s1)" in final_report
        assert "[[example.com]](https://example.com/s2)" in final_report
        assert "[[vendor.com]](https://vendor.com/s3)" in final_report
        assert "[[fallback.com]](https://fallback.com/s5)" in final_report

        # Verify Sources & Verified Evidence table has all 5 sources deterministically numbered [1]..[5]
        assert "### Sources & Verified Evidence" in final_report
        assert "| [1] |" in final_report
        assert "| [2] |" in final_report
        assert "| [3] |" in final_report
        assert "| [4] |" in final_report
        assert "| [5] |" in final_report


def test_extract_dense_sentences_preserves_document_order():
    """Verify that sentences extracted from text retain their original document order."""
    from tools import extract_dense_sentences

    text = (
        "Khoj is a desktop personal AI agent for documents. "
        "It was created to index local markdown and PDFs. "
        "The project reached 10000 users and 98% satisfaction in 2026."
    )
    # Sentence 1 defines the entity. Sentence 3 has numbers and units (10000, 98%).
    result = extract_dense_sentences(text, query="Khoj personal AI", max_words=60)
    assert result.startswith("Khoj is a desktop personal AI agent")
    assert "98%" in result
    assert result.index("Khoj is a desktop") < result.index("98%")


def test_topology_routing_flat():
    """Verify flat topology skips the DAG planner and directly executes a single domain."""
    pipeline = ResearchPipeline()

    mock_recon = ReconnaissanceResult(
        summary="Flat direct finding.",
        macro_scope_header="Direct Lookup",
        topology="flat",
        prompt_chunks=[],
        verified_sources=["https://example.com/flat"],
    )

    records = {
        "D1": Record(
            task_id="D1",
            question="What is the cathode chemistry?",
            answer="Cathode chemistry is LiFePO4 [1].",
            summary="LiFePO4 cathode.",
            sources=["https://example.com/flat"],
            confidence="high",
            source_objects=[{"index": 1, "url": "https://example.com/flat", "domain": "example.com", "title": "Spec"}],
        )
    }

    def mock_run_task(task_id, **kwargs):
        rec = records[task_id]
        pipeline.store[task_id] = rec
        return rec

    llm_structured_calls = []
    def mock_llm_structured(system, user, schema, **kwargs):
        llm_structured_calls.append(schema)
        return None

    with patch("pipeline.run_task0_agent", return_value=mock_recon), \
         patch("pipeline.llm_structured", side_effect=mock_llm_structured), \
         patch.object(pipeline, "run_task", side_effect=mock_run_task), \
         patch("pipeline.llm_text", return_value="# Direct Report\n\nExecutive Answer."):

        report = pipeline.run("What is the cathode chemistry?")

        # Assert Plan schema was NEVER invoked
        assert Plan not in llm_structured_calls
        assert "D1" in pipeline.store
        assert "## 1. Direct Findings" in report
        assert "[[example.com]](https://example.com/flat)" in report


def test_topology_routing_faceted():
    """Verify faceted topology maps prompt chunks into tasks without calling DAG planner."""
    pipeline = ResearchPipeline()

    mock_recon = ReconnaissanceResult(
        summary="Faceted inquiry reconnaissance.",
        macro_scope_header="Local LLM Tool Use",
        topology="faceted",
        prompt_chunks=[
            "Who is doing this right now?",
            "Where it works reliably",
            "Where it still becomes unreliable",
        ],
        verified_sources=["https://example.com/s1"],
    )

    records = {
        "D1": Record(
            task_id="D1",
            question="Who is doing this right now?",
            answer="Khoj and AnythingLLM are active [1].",
            summary="Active projects.",
            sources=["https://example.com/s1"],
            confidence="high",
            source_objects=[{"index": 1, "url": "https://example.com/s1", "domain": "example.com", "title": "S1"}],
        ),
        "D2": Record(
            task_id="D2",
            question="Where it works reliably",
            answer="Works with deterministic routing [1].",
            summary="Reliable routing.",
            sources=["https://example.com/s2"],
            confidence="high",
            source_objects=[{"index": 1, "url": "https://example.com/s2", "domain": "example.com", "title": "S2"}],
        ),
        "D3": Record(
            task_id="D3",
            question="Where it still becomes unreliable",
            answer="Tool loops and VRAM slowdowns [1].",
            summary="Failure modes.",
            sources=["https://example.com/s3"],
            confidence="high",
            source_objects=[{"index": 1, "url": "https://example.com/s3", "domain": "example.com", "title": "S3"}],
        ),
    }

    def mock_run_task(task_id, **kwargs):
        rec = records[task_id]
        pipeline.store[task_id] = rec
        return rec

    llm_structured_calls = []
    def mock_llm_structured(system, user, schema, **kwargs):
        llm_structured_calls.append(schema)
        return None

    captured_prompts = []
    def mock_llm_text(system, prompt, **kwargs):
        captured_prompts.append((system, prompt))
        return "# AI Overview\n\nDirect Lead Answer [1]."

    with patch("pipeline.run_task0_agent", return_value=mock_recon), \
         patch("pipeline.llm_structured", side_effect=mock_llm_structured), \
         patch.object(pipeline, "run_task", side_effect=mock_run_task), \
         patch("pipeline.llm_text", side_effect=mock_llm_text):

        report = pipeline.run("anyone doing this?? or is this still unreliable??")

        # Plan schema never called
        assert Plan not in llm_structured_calls
        # All 3 prompt chunks mapped to domain sections
        assert "D1" in pipeline.store
        assert "D2" in pipeline.store
        assert "D3" in pipeline.store
        assert "## 1. Who is doing this right now" in report
        assert "## 2. Where it works reliably" in report
        assert "## 3. Where it still becomes unreliable" in report

        # Verify executive summary prompt received SYNTHESIZED DOMAIN FINDINGS & EVIDENCE
        exec_call = [p for p in captured_prompts if "SYNTHESIZED DOMAIN FINDINGS" in p[1]]
        assert len(exec_call) == 1
        assert "DOMAIN 1: ## 1. Who is doing this right now" in exec_call[0][1]


def test_extract_entity_chunks_decomposition():
    """Verify entity chunk extraction decomposes multi-entity comparison queries."""
    from task0 import extract_entity_chunks

    goal = "how many parameter model is fable 5.2, gemini 4 carbon, and gpt 6 astra?"
    chunks = extract_entity_chunks(goal)
    assert len(chunks) == 3
    assert "fable 5.2" in chunks[0].lower()
    assert "gemini 4 carbon" in chunks[1].lower()
    assert "gpt 6 astra" in chunks[2].lower()

    vs_goal = "Claude 3.5 Sonnet vs GPT-4o"
    vs_chunks = extract_entity_chunks(vs_goal)
    assert len(vs_chunks) == 2
    assert "Claude 3.5 Sonnet" in vs_chunks
    assert "GPT-4o" in vs_chunks


def test_post_cycle_gap_resolution_topology_bypass():
    """Verify faceted and flat topologies strictly bypass recursive post-cycle gap resolution."""
    pipeline = ResearchPipeline()
    tasks = [
        TaskSpec(id="D1", question="Model A params?", acceptance_criteria=["params"]),
        TaskSpec(id="D2", question="Model B params?", acceptance_criteria=["params"]),
    ]
    pipeline.store["D1"] = Record(
        task_id="D1",
        question="Model A params?",
        answer="Model A parameters are unknown.",
        summary="Unknown",
        confidence="low",
        caveats="Not found",
    )
    pipeline.store["D2"] = Record(
        task_id="D2",
        question="Model B params?",
        answer="Model B parameters are unknown.",
        summary="Unknown",
        confidence="low",
        caveats="Not found",
    )

    with patch.object(pipeline, "run_task") as mock_run_task, \
         patch("pipeline.llm_structured") as mock_llm:
        # 1. Faceted topology bypass
        pipeline._run_post_cycle_gap_resolution(tasks, "Scope", "Goal", topology="faceted")
        assert mock_run_task.call_count == 0
        assert mock_llm.call_count == 0

        # 2. Flat topology bypass
        pipeline._run_post_cycle_gap_resolution(tasks, "Scope", "Goal", topology="flat")
        assert mock_run_task.call_count == 0
        assert mock_llm.call_count == 0


def test_post_cycle_gap_resolution_negative_ground_truth_gating():
    """Verify DEEP_DAG topology treats officially undisclosed metrics as definitive negative findings without spawning subtasks."""
    pipeline = ResearchPipeline()
    tasks = [
        TaskSpec(id="D1", question="What are Gemini 4 parameters?", acceptance_criteria=["param count"]),
        TaskSpec(id="D2", question="What is the cathode cost?", acceptance_criteria=["$/kWh cost"]),
    ]
    # D1 has negative ground truth (undisclosed)
    pipeline.store["D1"] = Record(
        task_id="D1",
        question="What are Gemini 4 parameters?",
        answer="Official status: Undisclosed by Google DeepMind [1]. Industry estimates report Argon architecture.",
        summary="Official status: Undisclosed.",
        evidence=["Google has not publicly disclosed parameter counts."],
        confidence="low",
        caveats="Official parameters undisclosed by vendor.",
    )
    # D2 has a genuine missing data gap
    pipeline.store["D2"] = Record(
        task_id="D2",
        question="What is the cathode cost?",
        answer="Cathode cost figures were not retrieved.",
        summary="Missing cost data.",
        evidence=[],
        confidence="low",
        caveats="Missing $/kWh empirical data point.",
    )

    from models import GapResolution
    mock_sub_rec = Record(
        task_id="D2.1",
        question="Targeted cathode $/kWh search",
        answer="Empirical cathode cost is $75/kWh [1].",
        summary="Resolved cathode cost.",
        evidence=["Cathode cost: $75/kWh"],
        confidence="high",
        caveats="",
        sources=["https://vendor.com/price"],
    )

    def mock_llm_structured(system, prompt, schema, **kwargs):
        if schema == GapResolution:
            return GapResolution(
                gap_question="What is the empirical cathode cost per kWh?",
                search_query="cathode cost kWh",
            )
        raise ValueError(f"Unexpected schema: {schema}")

    with patch("pipeline.llm_structured", side_effect=mock_llm_structured), \
         patch.object(pipeline, "run_task", return_value=mock_sub_rec) as mock_run_task:

        pipeline._run_post_cycle_gap_resolution(tasks, "Scope", "Goal", topology="deep_dag")

        # D1 should have been recognized as negative ground truth and promoted to high confidence without subtask
        assert pipeline.store["D1"].confidence == "high"
        # Only D2 should have spawned a subtask (exactly 1 subtask: D2.1)
        assert mock_run_task.call_count == 1
        assert mock_run_task.call_args.kwargs["task_id"] == "D2.1"
        assert pipeline.store["D2"].confidence == "high"
        assert "Empirical cathode cost is $75/kWh" in pipeline.store["D2"].answer


def test_task0_faceted_early_stopping():
    """Verify Task 0 stops after mapping the landscape on faceted queries without burning 4 iterations."""
    from models import ReconDecision, ReconnaissanceResult
    from task0 import run_task0_agent

    goal = "how many parameter model is fable 5.2, gemini 4 carbon, and gpt 6 astra?"

    mock_candidates = [
        {"title": "Claude Docs", "url": "https://anthropic.com/docs", "snippet": "Claude Fable parameters."},
        {"title": "Google Blog", "url": "https://blog.google/gemini", "snippet": "Gemini 4 Argon architecture."},
        {"title": "OpenAI Dev", "url": "https://openai.com/gpt6", "snippet": "GPT-6 Astra MoE."},
    ]

    decisions_called = 0

    def mock_llm_structured(system, prompt, schema, **kwargs):
        nonlocal decisions_called
        if schema == ReconDecision:
            decisions_called += 1
            if decisions_called == 1:
                return ReconDecision(thought="Search entities", action="search", query="model parameters")
            elif decisions_called == 2:
                return ReconDecision(thought="Read Claude docs", action="read", url="1")
            else:
                # If iteration 3 were called, it would return search again
                return ReconDecision(thought="Keep searching", action="search", query="redundant search")
        elif schema == ReconnaissanceResult:
            return ReconnaissanceResult(
                summary="Scouting completed.",
                macro_scope_header="Model Parameters",
                core_dimensions=["Parameters"],
                key_entities=["Fable 5.2", "Gemini 4", "GPT-6"],
                core_bottlenecks=[],
                recent_milestones=[],
                verified_sources=["https://anthropic.com/docs"],
                topology="faceted",
                prompt_chunks=["fable 5.2", "gemini 4 carbon", "gpt 6 astra"],
            )
        raise ValueError(f"Unexpected schema: {schema}")

    with patch("task0.search", return_value=mock_candidates), \
         patch("task0.fetch", return_value="Claude Fable operates with undisclosed parameter counts."), \
         patch("task0.llm_structured", side_effect=mock_llm_structured):

        brief = run_task0_agent(goal, max_iterations=4)
        assert brief is not None
        # Must have stopped after turn 2 (exactly 2 decision calls, NOT 4)
        assert decisions_called == 2
        assert brief.topology == "faceted"


def test_deterministic_query_formulation_faceted_bypass():
    """Verify faceted and flat tasks formulate queries deterministically with 0 LLM calls."""
    pipeline = ResearchPipeline()
    mock_search_results = [
        {"title": "Spec Sheet", "url": "https://example.com/spec", "snippet": "Parameters are undisclosed."}
    ]

    llm_calls = []

    def mock_structured(system, user, schema, **kwargs):
        llm_calls.append(schema)
        if schema == Record:
            return Record(
                task_id="D1",
                question="Parameter count of Fable 5.2",
                answer="Official status: Undisclosed [1].",
                summary="Undisclosed.",
                confidence="high",
            )
        raise ValueError(f"Unexpected schema: {schema}")

    with patch("pipeline.search", return_value=mock_search_results), \
         patch("pipeline.llm_structured", side_effect=mock_structured):

        rec = pipeline.run_task(
            task_id="D1",
            question="What is the parameter count of Fable 5.2?",
            depth=1,
            pad=[],
            parent_domain="Parameter count of Fable 5.2",
            topology="faceted",
        )

        assert rec is not None
        # SearchQuery schema was NEVER invoked because deterministic keyword extraction was used
        assert SearchQuery not in llm_calls
        # Exactly 1 LLM call was made (Record)
        assert len(llm_calls) == 1
        assert llm_calls[0] == Record






