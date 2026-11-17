import collections
import json
import logging
import re
from typing import Any, Callable, Dict, List, Set

from config import settings
from hydrator import hydrate_citations
from llm import llm_structured, llm_text, telemetry
from models import (
    BifurcationQuestion,
    GapResolution,
    Plan,
    Record,
    RouteDecision,
    RouteTier,
    SearchQuery,
    TaskSpec,
)
from router import AdaptiveRouter
from task0 import extract_entity_chunks, run_task0_agent
from prompts import (
    DOMAIN_SECTION_SYSTEM,
    EXECUTIVE_SYNTHESIS_SYSTEM,
    FAST_SYNTHESIZER_SYSTEM,
    GAP_RESOLVER_SYSTEM,
    PLANNER_SYSTEM,
    QUERY_WRITER_SYSTEM,
    RECORD_WRITER_SYSTEM,
    SYNTHESIZER_SYSTEM,
)
from tools import compress_ranked_sources, extract_relevant_snippets, fetch, search

logger = logging.getLogger("research_agent.pipeline")


def pad_line(rec: Record) -> str:
    """Format a 30-40 token line for the tiny ledger pad."""
    caveat_part = f" | caveat: {rec.caveats[:60]}" if rec.caveats else ""
    return (
        f"{rec.task_id} | Q: {rec.question[:60]} | A: {rec.summary[:120]} "
        f"| src: {len(rec.sources)} | conf: {rec.confidence}{caveat_part}"
    )


def topological_sort_tasks(tasks: List[TaskSpec]) -> List[TaskSpec]:
    """
    Sort top-level tasks topologically according to their declared dependencies.
    Falls back gracefully if cycles or missing dependencies exist.
    """
    task_map: Dict[str, TaskSpec] = {t.id: t for t in tasks}
    in_degree: Dict[str, int] = collections.defaultdict(int)
    adj: Dict[str, List[str]] = collections.defaultdict(list)

    # Initialize nodes
    for t in tasks:
        if t.id not in in_degree:
            in_degree[t.id] = 0

    # Build graph edges
    for t in tasks:
        for dep in t.depends_on:
            if dep in task_map and dep != t.id:
                adj[dep].append(t.id)
                in_degree[t.id] += 1
            else:
                logger.debug("Prerequisite task '%s' not in plan for '%s', ignoring", dep, t.id)

    # Kahn's algorithm
    queue = collections.deque([tid for tid, deg in in_degree.items() if deg == 0])
    ordered_ids: List[str] = []

    while queue:
        curr = queue.popleft()
        ordered_ids.append(curr)
        for neighbor in adj[curr]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    if len(ordered_ids) == len(tasks):
        return [task_map[tid] for tid in ordered_ids]

    logger.warning("Cycle or unresolvable dependencies detected in task plan. Falling back to planner order.")
    return tasks


class ResearchPipeline:
    def __init__(
        self,
        on_progress: Callable[[str], None] | None = None,
        read_full: bool = False,
        on_bifurcations: Callable[[List[BifurcationQuestion]], Dict[str, str]] | None = None,
        router: AdaptiveRouter | None = None,
        enable_router: bool = True,
    ):
        self.store: Dict[str, Record] = {}
        self.pad: List[str] = []
        self.visited_urls_global: Set[str] = set()
        self.on_progress = on_progress or (lambda msg: None)
        self.read_full = read_full or settings.read_full
        self.on_bifurcations = on_bifurcations
        self.router = router or AdaptiveRouter()
        self.enable_router = enable_router

    def log(self, message: str):
        logger.info(message)
        self.on_progress(message)

    def run_task(
        self,
        task_id: str,
        question: str,
        depth: int,
        pad: List[str],
        dep_records: str = "",
        overarching_goal: str = "",
        parent_domain: str = "",
        scope_header: str = "",
        acceptance_criteria: List[str] | None = None,
        action_type: str = "retrieval",
        read_full: bool | None = None,
        topology: str = "deep_dag",
    ) -> Record:
        """
        Execute an isolated research task in a single deterministic cycle:
        1. Action Type: If 'synthesis', calculates/models using sibling/dependency records (zero web search).
        2. Direct Deterministic Ingestion: If 'retrieval', searches web via neural/markdown tools (Exa/Jina)
           and ingests clean markdown tables and text directly (0 intermediate note-extraction calls).
        3. Single-Shot Factual Record Synthesis: Direct synthesis via RECORD_WRITER_SYSTEM.
        4. Confidence-Gated Gap Resolver: If confidence is low/med, executes max 1 targeted subtask (hard stop).
        """
        effective_read_full = self.read_full if read_full is None else read_full
        criteria = list(acceptance_criteria) if acceptance_criteria else []
        domain_name = parent_domain or task_id
        effective_scope = scope_header or domain_name or overarching_goal[:60]

        if telemetry.total_tasks_run >= settings.global_max_tasks:
            self.log(f"[{task_id}] Global task budget reached ({settings.global_max_tasks}). Returning low confidence stub.")
            stub = Record(
                task_id=task_id,
                question=question,
                answer="Global task budget reached before task could be executed.",
                summary="Skipped due to global task budget limit.",
                evidence=[],
                sources=[],
                confidence="low",
                caveats="Global budget cap hit.",
                subtasks=[],
            )
            self.store[task_id] = stub
            return stub

        telemetry.total_tasks_run += 1
        task_start_p = telemetry.total_prompt_tokens
        task_start_c = telemetry.total_completion_tokens

        def log_task_tokens(stage: str):
            in_t = telemetry.total_prompt_tokens - task_start_p
            out_t = telemetry.total_completion_tokens - task_start_c
            tot_t = in_t + out_t
            self.log(
                f"[{task_id}] ({stage}) Cycle Tokens -> Input: {in_t} | Output: {out_t} | Total: {tot_t} "
                f"(Cumulative: Input={telemetry.total_prompt_tokens}, Output={telemetry.total_completion_tokens}, Total={telemetry.total_prompt_tokens + telemetry.total_completion_tokens})"
            )

        self.log(f"[{task_id}] (Depth {depth} | {action_type.upper()}) Starting: '{question}' [Domain: '{domain_name}']")

        # Action Type == 'synthesis'
        if action_type == "synthesis":
            self.log(f"[{task_id}] Executing pure computational/synthesis domain (Zero web search).")
            crit_text = "\n".join(f"- {c}" for c in criteria) if criteria else "None specified"
            pad_context = "\n".join(pad) if pad else "No prior tasks completed."
            synth_prompt = (
                f"OVERARCHING GOAL: {overarching_goal}\n"
                f"PARENT DOMAIN: {domain_name}\n"
                f"TARGET TASK ID: {task_id}\n"
                f"TARGET QUESTION: {question}\n\n"
                f"ACCEPTANCE CRITERIA (DEFINITION OF DONE):\n{crit_text}\n\n"
                f"DEPENDENCY & SIBLING RECORDS:\n{dep_records if dep_records else 'None'}\n\n"
                f"LEDGER PAD OF COMPLETED FINDINGS:\n{pad_context}\n\n"
                f"Synthesize the final Record strictly using the findings above. "
                f"Perform any necessary calculations, reconciliations, or comparative modeling to directly fulfill the acceptance criteria."
            )
            try:
                rec = llm_structured(RECORD_WRITER_SYSTEM, synth_prompt, Record, max_tokens=2000)
                rec.task_id = task_id
                rec.question = question
            except Exception as e:
                self.log(f"[{task_id}] Synthesis failed: {e}")
                rec = Record(
                    task_id=task_id,
                    question=question,
                    answer=f"Synthesis calculation failed: {e}",
                    summary="Synthesis failure",
                    evidence=[],
                    sources=[],
                    confidence="low",
                    caveats=str(e),
                    subtasks=[],
                )
            self.store[task_id] = rec
            log_task_tokens("Synthesis Completed")
            return rec

        # Action Type == 'retrieval'
        # Step 1: Query Formulation
        pad_context = "\n".join(pad) if pad else "No prior tasks completed yet."
        crit_context = "\n".join(f"- {c}" for c in criteria) if criteria else "General comprehensive evidence."

        if topology in ("flat", "faceted"):
            stop_words = {
                "what", "how", "many", "is", "are", "the", "of", "for", "in", "and", "a", "an",
                "does", "overall", "feasibility", "assessment", "analysis", "evaluate", "to", "domain",
            }
            raw_target = question if question else domain_name
            clean_words = []
            seen = set()
            for w in raw_target.split():
                w_clean = w.strip("?,.:;\"'()[]{}")
                w_lower = w_clean.lower()
                if len(w_clean) > 1 and w_lower not in stop_words and w_lower not in seen:
                    clean_words.append(w_clean)
                    seen.add(w_lower)

            generic = {"parameter", "parameters", "model", "models", "count", "size"}
            entity_words = [w for w in clean_words if w.lower() not in generic]
            metric_words = [w for w in clean_words if w.lower() in generic]
            ordered = (entity_words + metric_words)[:5]
            search_query = " ".join(ordered) or " ".join(clean_words[:5]) or raw_target[:40]
            self.log(f"[{task_id}] Deterministic Query Formulated -> '{search_query}' (0 LLM tokens)")
        else:
            query_user_prompt = (
                f"GLOBAL PROBLEM SCOPE HEADER (SECONDARY FILTER): {effective_scope}\n"
                f"PRIMARY TARGET QUESTION: {question}\n"
                f"PARENT DOMAIN: {domain_name}\n"
                f"ACCEPTANCE CRITERIA:\n{crit_context}\n"
                f"PAD (LEDGER OF PRIOR FINDINGS):\n{pad_context}\n"
                f"Formulate a precise search query prioritizing primary entities, technical specifications, and key metrics."
            )

            try:
                query_obj = llm_structured(
                    QUERY_WRITER_SYSTEM,
                    query_user_prompt,
                    SearchQuery,
                    max_tokens=300,
                )
                search_query = query_obj.query.strip()
            except Exception as e:
                self.log(f"[{task_id}] Query writer failed: {e}. Falling back to clean question keywords.")
                stop_words = {
                    "what", "overall", "feasibility", "assessment", "analysis", "evaluate",
                    "properties", "intrinsic", "direct", "findings", "investigation", "domain",
                    "many", "much", "does", "have", "with", "from", "that", "this", "model",
                }
                source_text = f"{domain_name} {question}" if domain_name and domain_name.lower() not in ("direct findings", "findings", "general") else question
                clean_words = [
                    w.strip("?,.:;\"'()[]{}") for w in source_text.split()
                    if len(w.strip("?,.:;\"'()[]{}")) > 2 and w.lower() not in stop_words
                ]
                search_query = " ".join(clean_words[:5]) or question[:40]

            self.log(f"[{task_id}] Formulated Query -> '{search_query}'")

        # Step 2: Intelligent 250-Word Grounded Snippet Ingestion
        results = search(search_query, max_results=settings.search_max_results)
        unvisited = [r for r in results if r["url"] not in self.visited_urls_global]
        candidate_results = unvisited if unvisited else results
        for r in candidate_results:
            self.visited_urls_global.add(r["url"])

        # Intelligently compress ranked candidate snippets to ~250 words total (preserving neural rank)
        compressed_sources = compress_ranked_sources(
            candidate_results, query=search_query, target_total_words=250
        )
        total_words = sum(int(c.get("word_count", 0)) for c in compressed_sources)
        self.log(
            f"[{task_id}] Ingested {len(compressed_sources)} source(s) compressed to "
            f"{total_words} words (Target: ~250 words)"
        )

        if not compressed_sources:
            self.log(f"[{task_id}] Direct retrieval yielded 0 sources. Formulating transparent low-confidence fallback.")
            rec = Record(
                task_id=task_id,
                question=question,
                answer=f"No verified empirical facts could be retrieved from open web sources for '{question}'.",
                summary=f"No public web facts verified for {task_id}.",
                evidence=[],
                sources=[r["url"] for r in candidate_results[:2]],
                confidence="low",
                caveats="Empirical data absent from open web sources; requires theoretical modeling or vendor disclosure.",
                subtasks=[],
                source_objects=[],
            )
            self.store[task_id] = rec
            log_task_tokens("Distillation 0 Facts Fallback")
            return rec

        # Step 3: Single-Shot Record Synthesis (1 LLM Call)
        dep_str = f"\nDEPENDENCY FINDINGS:\n{dep_records}\n" if dep_records else ""
        sources_xml = "\n".join(
            f'<result index="{c["index"]}">{c["dense_text"]}</result>'
            for c in compressed_sources
        )

        record_prompt = (
            f"GLOBAL PROBLEM SCOPE: {effective_scope}\n"
            f"PRIMARY TARGET QUESTION: {question}\n"
            f"PARENT DOMAIN: {domain_name}\n"
            f"{dep_str}"
            f"ACCEPTANCE CRITERIA:\n{crit_context}\n\n"
            f"<sources>\n{sources_xml}\n</sources>\n\n"
            f"Synthesize the final Record strictly adhering to the schema. "
            f"Strict Grounding: Rely ONLY on empirical facts and metrics explicitly stated in <sources>. Do NOT extrapolate or speculate. "
            f"Keep 'answer' concise (150-250 words) structured with clear, cited bullet points. "
            f"Every single statement in 'answer' must end with an explicit [number] citation (e.g. [1] or [1, 2]) matching the source index. "
            f"Do not write raw URLs."
        )

        try:
            rec = llm_structured(RECORD_WRITER_SYSTEM, record_prompt, Record, max_tokens=1800)
            rec.task_id = task_id
            rec.question = question
            rec.sources = [str(c["url"]) for c in compressed_sources]
            rec.source_objects = compressed_sources
        except Exception as e:
            self.log(f"[{task_id}] Record synthesis failed ({e}). Creating clean fallback.")
            rec = Record(
                task_id=task_id,
                question=question,
                answer="Could not synthesize a confident answer from retrieval evidence.",
                summary="Insufficient retrieval data.",
                evidence=[],
                sources=[str(c["url"]) for c in compressed_sources],
                confidence="low",
                caveats=str(e),
                subtasks=[],
                source_objects=compressed_sources,
            )

        self.store[task_id] = rec
        log_task_tokens("Deterministic Domain Execution Completed")
        return rec

    def _run_post_cycle_gap_resolution(
        self,
        ordered_tasks: List[TaskSpec],
        macro_scope: str,
        goal: str,
        topology: str = "deep_dag",
    ) -> None:
        """
        Step 3.5: Post-Cycle Gap Resolution for Low/Med Confidence Domains.
        Runs strictly AFTER all top-level domains are completed and evaluated.
        For each domain marked with 'low' or 'med' confidence, spawns exactly ONE targeted
        subtask (D.1) to resolve the identified caveat/gap. Strict single-level hard stop.
        """
        if topology in ("flat", "faceted"):
            self.log(f"Post-Cycle Review: Topology '{topology.upper()}' bypasses recursive gap resolution.")
            return

        NEGATIVE_GROUND_TRUTH_PATTERNS = re.compile(
            r"\b(?:undisclosed|not publicly disclosed|not disclosed|proprietary|unannounced|not published|confidential|withheld)\b",
            re.IGNORECASE,
        )

        low_med_tasks = [
            t for t in ordered_tasks
            if self.store.get(t.id) and self.store[t.id].confidence in ("low", "med")
        ]
        if not low_med_tasks:
            return

        self.log(
            f"Post-Cycle Review: {len(low_med_tasks)} task(s) with low/med confidence "
            f"({[t.id for t in low_med_tasks]}). Running targeted gap resolution..."
        )
        for t in low_med_tasks:
            if telemetry.total_tasks_run >= settings.global_max_tasks:
                self.log("Global max tasks reached during post-cycle gap resolution. Stopping subtasks.")
                break

            rec = self.store[t.id]
            # Check for definitive negative ground truth (e.g. officially undisclosed parameter counts)
            content_to_check = f"{rec.answer} {rec.caveats} {' '.join(rec.evidence)}"
            if NEGATIVE_GROUND_TRUTH_PATTERNS.search(content_to_check):
                self.log(
                    f"[{t.id}] Definitive negative finding verified ('{rec.summary[:60]}'). "
                    f"Marking as resolved negative ground truth; skipping gap resolution to avoid hallucination loop."
                )
                rec.confidence = "high"
                continue
            crit_context = (
                "\n".join(f"- {c}" for c in t.acceptance_criteria)
                if t.acceptance_criteria
                else "General empirical evidence."
            )
            gap_prompt = (
                f"GLOBAL SCOPE: {t.scope_header or macro_scope}\n"
                f"PRIMARY QUESTION: {t.question}\n"
                f"PARENT DOMAIN: {t.domain_name or t.id}\n"
                f"CURRENT FINDINGS: {rec.answer}\n"
                f"IDENTIFIED CAVEATS / DATA GAPS: {rec.caveats}\n"
                f"ACCEPTANCE CRITERIA:\n{crit_context}\n\n"
                f"Formulate ONE targeted follow-up question and 2 to 5 search keywords to directly resolve the missing data gap."
            )
            try:
                gap = llm_structured(GAP_RESOLVER_SYSTEM, gap_prompt, GapResolution, max_tokens=300)
                sub_id = f"{t.id}.1"
                self.log(f"[{t.id}] Spawning targeted subtask {sub_id} to resolve gap: '{gap.gap_question}'")
                sub_rec = self.run_task(
                    task_id=sub_id,
                    question=gap.gap_question,
                    depth=2,
                    pad=self.pad,
                    dep_records=f"[{t.id}] (Preliminary): {rec.answer}",
                    overarching_goal=goal,
                    parent_domain=f"{t.domain_name or t.id} -> Gap Resolution",
                    scope_header=t.scope_header or macro_scope,
                    acceptance_criteria=[f"Resolve gap: {rec.caveats[:80]}"],
                    action_type="retrieval",
                    read_full=self.read_full,
                )
                if sub_rec.evidence:
                    rec.answer = f"{rec.answer}\n\n[Gap Resolution Update]: {sub_rec.answer}"
                    rec.evidence = list(dict.fromkeys(rec.evidence + sub_rec.evidence))
                    rec.sources = list(dict.fromkeys(rec.sources + sub_rec.sources))
                    if sub_rec.confidence == "high":
                        rec.confidence = "high"
                    elif sub_rec.confidence == "med" and rec.confidence == "low":
                        rec.confidence = "med"
                    rec.caveats = f"Resolved specific gap via {sub_id}; remaining: {sub_rec.caveats}".strip("; ")
                    rec.subtasks = [gap.gap_question]
                    self.pad.append(pad_line(sub_rec))
                    self.log(f"[PAD UPDATED] {pad_line(sub_rec)}")
            except Exception as e:
                self.log(f"[{t.id}] Gap resolution skipped: {e}")

    def _run_fast_path(self, goal: str, route: RouteDecision) -> str:
        """
        Executes Tier 1: Fast-Path Single-Pass Factual / Comparative Synthesis.
        Bypasses Task 0 and the multi-agent DAG.
        1. Formulates targeted entity queries.
        2. Retrieves and deduplicates top search sources.
        3. Invokes FAST_SYNTHESIZER_SYSTEM in a single LLM call.
        4. Hydrates sentence citations and builds source favicon table.
        5. Saves final report and logs token telemetry.
        """
        self.log(f"[Fast-Path] Initiating single-pass factual synthesis for: '{goal}'")
        fast_start_p = telemetry.total_prompt_tokens
        fast_start_c = telemetry.total_completion_tokens

        # 1. Targeted search formulation
        search_queries: List[str] = []
        if route.target_entities:
            for ent in route.target_entities[:4]:
                if route.target_metric:
                    search_queries.append(f"{ent} {route.target_metric}".strip())
                else:
                    search_queries.append(ent)
            if len(route.target_entities) > 1:
                search_queries.append(f"{' '.join(route.target_entities[:3])} {route.target_metric or ''}".strip())
        else:
            search_queries.append(goal)

        # 2. Targeted search and deduplication
        raw_candidates: List[Dict[str, Any]] = []
        visited: Set[str] = set()
        for q in search_queries[:4]:
            self.log(f"[Fast-Path] Executing search: '{q}'")
            try:
                results = search(q, max_results=4)
            except Exception as e:
                self.log(f"[Fast-Path] Search failed for '{q}': {e}")
                results = []
            for r in results:
                url = r.get("url", "")
                if url and url not in visited:
                    visited.add(url)
                    raw_candidates.append(r)

        # 3. Dense compression and indexing
        compressed_sources = compress_ranked_sources(raw_candidates, query=goal, target_total_words=250)
        source_objects: List[Dict[str, Any]] = []
        source_text_blocks: List[str] = []
        for i, s in enumerate(compressed_sources[:8], 1):
            domain = str(s.get("domain", ""))
            title = str(s.get("title", ""))
            url = str(s.get("url", ""))
            dense = str(s.get("dense_text", ""))
            source_objects.append({
                "index": i,
                "domain": domain,
                "title": title,
                "url": url,
                "dense_text": dense,
            })
            source_text_blocks.append(f"Source [{i}]: \"{title}\" (Domain: {domain}, URL: {url})\n{dense}")

        sources_context = "\n\n".join(source_text_blocks)
        user_prompt = f"Target Inquiry: {goal}\n\n<sources>\n{sources_context}\n</sources>"

        # 4. Single-Pass LLM Call to FAST_SYNTHESIZER_SYSTEM
        self.log(f"[Fast-Path] Invoking single-pass synthesizer ({len(source_objects)} sources)...")
        try:
            raw_synthesis = llm_text(FAST_SYNTHESIZER_SYSTEM, user_prompt, max_tokens=1800, temperature=0.1)
        except Exception as e:
            self.log(f"[Fast-Path] Synthesis LLM call failed ({e}). Returning fallback.")
            raw_synthesis = f"Could not complete synthesis: {e}"

        # 5. Citation Hydration
        hydrated_body, sources_table = hydrate_citations(raw_synthesis, source_objects)

        # Record fast-path record for auditability
        fast_rec = Record(
            task_id="FAST_1",
            question=goal,
            answer=hydrated_body[:1000],
            summary=f"Fast-path single-pass synthesis across {len(route.target_entities)} entities.",
            evidence=[f"Entities: {', '.join(route.target_entities)}"] if route.target_entities else [],
            sources=[s["url"] for s in source_objects if s.get("url")],
            confidence="high" if len(source_objects) >= 2 else "med",
            caveats="Synthesized via Fast-Path Tier 1 single-pass.",
            subtasks=[],
            source_objects=source_objects,
        )
        self.store["FAST_1"] = fast_rec
        self.pad.append(pad_line(fast_rec))

        all_records_json = [r.model_dump() for r in self.store.values()]
        archive_block = (
            f"<details>\n<summary><b>Technical Provenance & Ledger Records Archive</b> (Click to expand)</summary>\n\n"
            f"```json\n{json.dumps(all_records_json, indent=2)}\n```\n</details>"
        )

        # Standardize report heading
        body_content = hydrated_body.strip()
        if not body_content.startswith("# Research Report:"):
            body_content = f"# Research Report: {goal}\n\n{body_content}"

        if sources_table:
            final_report = f"{body_content}\n\n---\n\n{sources_table}\n\n---\n\n{archive_block}"
        else:
            final_report = f"{body_content}\n\n---\n\n{archive_block}"

        fast_in = telemetry.total_prompt_tokens - fast_start_p
        fast_out = telemetry.total_completion_tokens - fast_start_c
        self.log(
            f"[Fast-Path] Synthesis Complete -> Input: {fast_in} | Output: {fast_out} | Total: {fast_in + fast_out} "
            f"(Cumulative: Input={telemetry.total_prompt_tokens}, Output={telemetry.total_completion_tokens}, Total={telemetry.total_prompt_tokens + telemetry.total_completion_tokens})"
        )
        return final_report

    def run(self, goal: str) -> str:
        """
        Execute the full research pipeline on the input goal.
        Returns the final synthesized cited report.
        """
        self.log(f"Research Goal: {goal}")
        self.store.clear()
        self.pad.clear()
        self.visited_urls_global.clear()

        # Step -1: Adaptive Tiered Routing
        if self.enable_router:
            route_decision = self.router.classify(goal)
            self.log(
                f"[Router] Query classified as: '{route_decision.tier.value.upper()}' "
                f"(Method: {route_decision.method}, Confidence: {route_decision.confidence:.2f})"
            )
            if route_decision.target_entities:
                self.log(f"[Router] Target Entities: {route_decision.target_entities} | Metric: {route_decision.target_metric}")

            if route_decision.tier == RouteTier.FAST_PATH:
                return self._run_fast_path(goal, route_decision)

        # Step 0: Autonomous Task 0 Grounded Reconnaissance (Tier 2: DEEP_RESEARCH)
        self.log("[Task 0] Initiating autonomous reconnaissance to gather real-world ground truth...")
        t0_start_p = telemetry.total_prompt_tokens
        t0_start_c = telemetry.total_completion_tokens
        chunks = extract_entity_chunks(goal)
        is_faceted_or_flat = bool(chunks) or (
            len(goal.split()) <= 10
            and not any(k in goal.lower() for k in ["compare", "vs", "versus", "architecture", "system", "trade-off", "feasibility"])
        )
        recon_max_iterations = 2 if is_faceted_or_flat else 4
        recon_brief = run_task0_agent(goal, max_iterations=recon_max_iterations, on_progress=self.log)
        t0_in = telemetry.total_prompt_tokens - t0_start_p
        t0_out = telemetry.total_completion_tokens - t0_start_c
        self.log(
            f"[Task 0] Cycle Tokens -> Input: {t0_in} | Output: {t0_out} | Total: {t0_in + t0_out} "
            f"(Cumulative: Input={telemetry.total_prompt_tokens}, Output={telemetry.total_completion_tokens}, Total={telemetry.total_prompt_tokens + telemetry.total_completion_tokens})"
        )

        # Record T0 on ledger pad (isolated context, max ~30-40 tokens)
        t0_rec = Record(
            task_id="T0",
            question="Autonomous Ground Truth Reconnaissance",
            answer=recon_brief.summary,
            summary=recon_brief.summary[:140],
            evidence=[f"Dimensions: {', '.join(recon_brief.core_dimensions[:3])}"] if recon_brief.core_dimensions else [],
            sources=recon_brief.verified_sources[:3],
            confidence="high" if recon_brief.core_dimensions else "med",
            caveats="Initial scouting baseline.",
            subtasks=[],
        )
        self.store["T0"] = t0_rec
        self.pad.append(pad_line(t0_rec))
        self.log(f"[PAD UPDATED] {pad_line(t0_rec)}")

        # Step 0.5: Alignment on Architectural Bifurcations (Forks in the road)
        user_decisions_text = ""
        if recon_brief.bifurcations:
            self.log(f"[Task 0] Identified {len(recon_brief.bifurcations)} critical architectural bifurcations.")
            if self.on_bifurcations:
                decisions = self.on_bifurcations(recon_brief.bifurcations)
            else:
                decisions = {b.id: b.recommended for b in recon_brief.bifurcations}

            lines = []
            for b in recon_brief.bifurcations:
                chosen = decisions.get(b.id, b.recommended)
                lines.append(f"- [{b.id}] {b.question}\n  User Selected Option: '{chosen}' (Rationale: {b.rationale})")
            user_decisions_text = "USER ARCHITECTURAL DECISIONS & SCOPE ALIGNMENT:\n" + "\n".join(lines)
            self.log(f"User Alignment Confirmed:\n{user_decisions_text}")

        macro_scope = recon_brief.macro_scope_header or goal
        topology = getattr(recon_brief, "topology", "deep_dag") or "deep_dag"
        prompt_chunks = getattr(recon_brief, "prompt_chunks", []) or []

        self.log(f"[Task 0] Inferred Topology: '{topology.upper()}' | Prompt Chunks: {len(prompt_chunks)}")

        if topology == "flat":
            # Path A: Flat Question (Single Direct Domain)
            self.log("Planner: Flat topology selected. Formulating direct single-domain investigation...")
            ordered_tasks = [
                TaskSpec(
                    id="D1",
                    domain_name="Direct Findings",
                    question=goal,
                    scope_header=macro_scope,
                    acceptance_criteria=["Empirical answer with direct citations"],
                )
            ]
        elif topology == "faceted" and prompt_chunks:
            # Path B: Multi-Facet Inquiry (Prompt Chunking - No Over-Engineered DAG)
            self.log(f"Planner: Faceted topology selected. Mapping {len(prompt_chunks)} prompt chunks directly into tasks...")
            ordered_tasks = []
            for i, chunk in enumerate(prompt_chunks, 1):
                clean_chunk = chunk.strip().lstrip("0123456789.- ")
                domain_title = clean_chunk.rstrip("?:.,")
                if len(domain_title) > 50:
                    domain_title = " ".join(domain_title.split()[:6])
                ordered_tasks.append(
                    TaskSpec(
                        id=f"D{i}",
                        domain_name=domain_title,
                        question=clean_chunk,
                        scope_header=macro_scope,
                        acceptance_criteria=[f"Empirical verification of {domain_title}"],
                    )
                )
        else:
            # Path C: Deep Macro Research (Full Multi-Domain DAG Planning)
            self.log("Planner: Decomposing goal into autonomous bounded domains...")
            recon_brief_json = recon_brief.model_dump_json(indent=2)
            planner_prompt = (
                f"OVERARCHING GOAL:\n{goal}\n\n"
                f"TASK 0 GROUNDED RECONNAISSANCE BRIEF:\n{recon_brief_json}\n\n"
            )
            if user_decisions_text:
                planner_prompt += f"{user_decisions_text}\n\n"
            planner_prompt += (
                "Decompose this goal into an executable Directed Acyclic Graph (DAG) of autonomous bounded domains or subsystems, "
                "adhering to the core architectural directives and user alignment decisions."
            )
            plan_start_p = telemetry.total_prompt_tokens
            plan_start_c = telemetry.total_completion_tokens
            plan = llm_structured(PLANNER_SYSTEM, planner_prompt, Plan, max_tokens=2500)
            plan_in = telemetry.total_prompt_tokens - plan_start_p
            plan_out = telemetry.total_completion_tokens - plan_start_c
            self.log(
                f"[Planner] Cycle Tokens -> Input: {plan_in} | Output: {plan_out} | Total: {plan_in + plan_out} "
                f"(Cumulative: Input={telemetry.total_prompt_tokens}, Output={telemetry.total_completion_tokens}, Total={telemetry.total_prompt_tokens + telemetry.total_completion_tokens})"
            )
            top_tasks = plan.tasks
            macro_scope = plan.problem_header or recon_brief.macro_scope_header or goal
            self.log(f"[Planner] Macro Problem Scope Header: '{macro_scope}'")

            if not top_tasks:
                self.log("Planner returned no tasks. Generating default task.")
                top_tasks = [TaskSpec(id="T1", question=goal, depends_on=["T0"], scope_header=macro_scope)]

            # Step 2: Topologically sort tasks to respect dependencies
            ordered_tasks = topological_sort_tasks(top_tasks)

        self.log(f"Planned {len(ordered_tasks)} top-level tasks: {[t.id for t in ordered_tasks]}")

        # Step 3: Run top-level tasks in topological order
        for t in ordered_tasks:
            task_scope = t.scope_header or macro_scope
            deps_answers = [
                f"[{d}] (Q: {self.store[d].question}): {self.store[d].answer}"
                for d in t.depends_on
                if d in self.store
            ]
            dep_records_str = "\n".join(deps_answers)

            rec = self.run_task(
                task_id=t.id,
                question=t.question,
                depth=1,
                pad=self.pad,
                dep_records=dep_records_str,
                overarching_goal=goal,
                parent_domain=t.domain_name or t.id,
                scope_header=task_scope,
                acceptance_criteria=t.acceptance_criteria,
                action_type="retrieval",
                read_full=self.read_full,
                topology=topology,
            )
            self.pad.append(pad_line(rec))
            self.log(f"[PAD UPDATED] {pad_line(rec)}")

        # Step 3.5: Post-Cycle Gap Resolution for Low/Med Confidence Domains
        # Runs strictly AFTER all top-level domains are completed and evaluated.
        self._run_post_cycle_gap_resolution(ordered_tasks, macro_scope, goal, topology=topology)

        # Step 4: Phased Synthesis - Domain-Wise Generation Followed by Executive Verdict
        self.log("Synthesizer: Generating publication-grade report in domain-wise phases...")
        synth_start_p = telemetry.total_prompt_tokens
        synth_start_c = telemetry.total_completion_tokens

        # Phase 4.1: Deterministically assemble domain sections and offset local citations
        domain_sections: List[str] = []
        all_report_sources: List[Dict[str, Any]] = []
        global_offset = 0

        for idx, t in enumerate(ordered_tasks, 1):
            rec = self.store.get(t.id)
            if not rec:
                continue

            # Deterministically offset local citations [1], [2], [1, 2] to global unified indices
            def offset_citation(m: re.Match) -> str:
                nums = [int(n) for n in re.findall(r"\d+", m.group(1))]
                offset_nums = [str(n + global_offset) for n in nums]
                return f"[{', '.join(offset_nums)}]"

            offset_answer = re.sub(
                r"\[(?:Source\s*)?(\d+(?:\s*,\s*\d+)*)\](?!\()",
                offset_citation,
                rec.answer,
            )

            domain_sections.append(f"## {idx}. {t.domain_name or t.id}\n\n{offset_answer}")

            # Collect sources with globally offset indices
            if rec.source_objects:
                for local_i, s in enumerate(rec.source_objects, 1):
                    s_copy = dict(s)
                    s_copy["index"] = int(s.get("index", local_i)) + global_offset
                    all_report_sources.append(s_copy)
                global_offset += len(rec.source_objects)
            elif rec.sources:
                for local_i, u in enumerate(rec.sources, 1):
                    all_report_sources.append({
                        "index": local_i + global_offset,
                        "url": u,
                        "title": f"Source {local_i + global_offset}",
                        "domain": u.split("/")[2] if "/" in u else "source",
                    })
                global_offset += len(rec.sources)

            self.log(f"[Synthesizer] Assembled domain section {idx}/{len(ordered_tasks)}: {t.domain_name or t.id}")

        # Phase 4.2: Generate Executive Summary & Strategic Feasibility Verdict grounded in findings
        pad_text = "\n".join(self.pad)
        sections_summary = "\n\n".join(
            f"DOMAIN {i}: {s[:450]}..." if len(s) > 450 else f"DOMAIN {i}: {s}"
            for i, s in enumerate(domain_sections, 1)
        )
        exec_prompt = (
            f"OVERARCHING GOAL: {goal}\n"
            f"MACRO PROBLEM SCOPE: {macro_scope}\n\n"
            f"SYNTHESIZED DOMAIN FINDINGS & EVIDENCE:\n{sections_summary}\n\n"
            f"LEDGER PAD FINDINGS ACROSS DOMAINS:\n{pad_text}\n\n"
            f"Write the Executive Summary and Strategic Feasibility Verdict for this research report. "
            f"Strict Grounding: Rely strictly on the synthesized domain findings above. Cite facts using [number] notation matching the sources."
        )
        try:
            exec_verdict = llm_text(EXECUTIVE_SYNTHESIS_SYSTEM, exec_prompt, max_tokens=1500, temperature=0.2)
        except Exception as e:
            self.log(f"[Synthesizer] Executive synthesis failed ({e}). Using clean fallback.")
            exec_verdict = f"# Research Report: {goal}\n\n## Executive Summary\n\nResearch completed across {len(ordered_tasks)} domains."

        # Phase 4.3: Assemble complete document
        all_records_json = [r.model_dump() for r in self.store.values()]
        archive_block = (
            f"<details>\n<summary><b>Technical Provenance & Ledger Records Archive</b> (Click to expand)</summary>\n\n"
            f"```json\n{json.dumps(all_records_json, indent=2)}\n```\n</details>"
        )

        assembled_body = (
            f"{exec_verdict.strip()}\n\n"
            f"---\n\n"
            + "\n\n---\n\n".join(domain_sections)
        )

        # Phase 4.4: Deterministic Citation Hydration & Favicon Table Assembly
        hydrated_report, sources_table = hydrate_citations(assembled_body, all_report_sources)
        if sources_table:
            final_report = f"{hydrated_report}\n\n---\n\n{sources_table}\n\n---\n\n{archive_block}"
        else:
            final_report = f"{hydrated_report}\n\n---\n\n{archive_block}"

        synth_in = telemetry.total_prompt_tokens - synth_start_p
        synth_out = telemetry.total_completion_tokens - synth_start_c
        self.log(
            f"[Synthesizer] Phased Synthesis Complete -> Input: {synth_in} | Output: {synth_out} | Total: {synth_in + synth_out} "
            f"(Cumulative: Input={telemetry.total_prompt_tokens}, Output={telemetry.total_completion_tokens}, Total={telemetry.total_prompt_tokens + telemetry.total_completion_tokens})"
        )

        self.log("Synthesis complete.")
        return final_report
