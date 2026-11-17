import logging
import re
from typing import Callable, Dict, List, Set

from config import settings
from llm import llm_structured, telemetry
from models import ReconDecision, ReconnaissanceResult
from prompts import RECON_DECISION_SYSTEM, RECON_EXTRACT_SYSTEM
from tools import extract_dense_sentences, fetch, search

logger = logging.getLogger("research_agent.task0")


def extract_fallback_query(goal: str) -> str:
    """Generate a clean, generic fallback search query purely from the user's goal without domain bias."""
    clean_words = [w.strip("?,.:;\"'()[]{}") for w in goal.split()]
    meaningful = [w for w in clean_words if len(w) > 3 and not w.lower().startswith("http")]
    if meaningful:
        return " ".join(meaningful[:4])
    return goal[:30]


def extract_entity_chunks(goal: str) -> list[str]:
    """
    Detects if a goal contains multiple comparison entities (e.g. 'fable 5.2, gemini 4 carbon, and gpt 6 astra' or 'A vs B').
    Returns a list of targeted sub-questions for each entity if found.
    """
    g = goal.strip()
    # Check for ' vs ' or ' versus '
    if re.search(r"\b(?:vs\.?|versus)\b", g, re.IGNORECASE):
        parts = re.split(r"\b(?:vs\.?|versus)\b", g, flags=re.IGNORECASE)
        clean_parts = [p.strip().strip("?,.") for p in parts if len(p.strip()) > 2]
        if len(clean_parts) >= 2:
            return clean_parts

    # Check for lists with commas and 'and'/'or' (e.g., 'fable 5.2, gemini 4 carbon, and gpt 6 astra')
    if "," in g and re.search(r"\b(?:and|or)\b", g, re.IGNORECASE):
        lead_match = re.match(r"^(.*?\b(?:is|are|of|for|between|in)\b\s*)(.+)$", g, re.IGNORECASE)
        prefix = lead_match.group(1).strip() if lead_match else ""
        entities_str = lead_match.group(2).strip() if lead_match else g

        raw_entities = re.split(r",\s*(?:and\s+|or\s+)?|\s+(?:and|or)\s+", entities_str, flags=re.IGNORECASE)
        clean_entities = [e.strip().strip("?,.") for e in raw_entities if len(e.strip()) > 2]
        if len(clean_entities) >= 2:
            if prefix:
                return [f"{prefix} {e}?" for e in clean_entities]
            return clean_entities

    return []


def run_task0_agent(
    goal: str,
    max_iterations: int = 4,
    on_progress: Callable[[str], None] | None = None,
) -> ReconnaissanceResult:
    """
    Task 0: Autonomous Domain-Agnostic Reconnaissance Agent.
    Runs an exploratory loop:
    1. Evaluates current understanding against the broad goal.
    2. Actively guards against confirmation bias / single-source capture.
    3. Formulates targeted searches or selects candidate URLs to read.
    4. Deterministically ingests clean text / markdown directly from sources (0 extra LLM calls).
    5. Clears internal working memory and synthesizes a multi-dimensional brief.
    """
    log = on_progress or (lambda msg: None)
    log("[Task 0 Agent] Initiating autonomous reconnaissance to map landscape...")

    recon_notes: List[str] = []
    visited_urls: Set[str] = set()
    accepted_urls: Set[str] = set()
    search_history: List[Dict[str, object]] = []
    available_candidates: List[Dict[str, str]] = []

    entity_chunks = extract_entity_chunks(goal)
    is_faceted_or_flat = bool(entity_chunks) or (
        len(goal.split()) <= 10
        and not any(k in goal.lower() for k in ["compare", "vs", "versus", "architecture", "system", "trade-off", "feasibility"])
    )

    for iteration in range(1, max_iterations + 1):
        iter_start_p = telemetry.total_prompt_tokens
        iter_start_c = telemetry.total_completion_tokens
        if telemetry.total_llm_calls >= settings.global_max_llm_calls:
            log("[Task 0 Agent] Global LLM call limit reached during reconnaissance.")
            break

        # Early-exit heuristic: if faceted/flat inquiry and we already have verified notes and candidate sources
        if is_faceted_or_flat and iteration >= 2 and recon_notes and (len(accepted_urls) + len(available_candidates)) >= 2:
            log(
                f"[Task 0 Agent] Early stopping condition met: Landscape mapped with {len(accepted_urls)} verified source(s) "
                f"and {len(available_candidates)} candidate(s). Bypassing further exploratory cycling."
            )
            break

        notes_summary = "\n".join(f"- {n}" for n in recon_notes[-3:]) if recon_notes else "No notes collected yet."
        history_summary = (
            "\n".join(f"- Query '{h['query']}': {h['hits']} hits" for h in search_history)
            if search_history else "No searches executed yet."
        )
        candidates_summary = (
            "\n".join(
                f"- [{i}] {c.get('title', 'Source')}: {extract_dense_sentences(c.get('snippet', ''), query=goal, max_words=25)}"
                for i, c in enumerate(available_candidates[:5], 1)
            )
            if available_candidates else "No unread candidates available. Action 'search' is required to discover sources."
        )

        decision_prompt = (
            f"OVERARCHING RESEARCH GOAL:\n{goal}\n\n"
            f"SCOUTING NOTES COLLECTED SO FAR:\n{notes_summary}\n\n"
            f"SEARCH HISTORY & OUTCOMES:\n{history_summary}\n\n"
            f"UNREAD CANDIDATE SOURCES:\n{candidates_summary}\n\n"
            f"Current iteration: {iteration}/{max_iterations}.\n\n"
            f"Evaluate your current understanding: What fundamental dimensions (key players, technical mechanisms, "
            f"economic drivers, regulatory constraints) are still unknown? Are your notes biased toward a single entity?\n"
            f"Rules: Keep 'thought' under 15 words stating the missing dimension. If 'search', formulate 2 to 5 keywords prioritizing primary entities, technical specifications, and units.\n"
            f"Decide your next action: 'search', 'read', or 'complete'."
        )

        try:
            decision = llm_structured(
                RECON_DECISION_SYSTEM,
                decision_prompt,
                ReconDecision,
                max_tokens=300,
            )
        except Exception as e:
            logger.warning("Task 0 decision formulation error: %s. Using fallback search.", e)
            decision = ReconDecision(
                thought="Decision formulation failed; falling back to broad objective search.",
                action="search",
                query=extract_fallback_query(goal),
            )

        log(f"[Task 0 Agent] Iteration {iteration}/{max_iterations} -> {decision.action.upper()}")
        if decision.thought:
            log(f"[Task 0 Agent] Reflection: {decision.thought[:100]}...")

        # Guard: If on final iteration with zero notes but unread candidates exist, enforce reading
        if decision.action == "search" and iteration == max_iterations and available_candidates and not recon_notes:
            log("[Task 0 Agent] Final iteration with zero notes collected: auto-pivoting to READ top candidate.")
            decision.action = "read"
            decision.url = available_candidates[0]["url"]

        # Action 1: SEARCH
        if decision.action == "search":
            query = decision.query.strip().strip('"\'')
            words = [w for w in query.split() if w.lower() not in ("what", "are", "the", "for", "and", "with", "evaluation", "feasibility")]
            if len(words) > 5:
                query = " ".join(words[:5])
            if not query or any(h["query"] == query for h in search_history):
                query = extract_fallback_query(goal)

            log(f"[Task 0 Agent] Executing Search: '{query}'")
            results = search(query, max_results=settings.search_max_results)
            search_history.append({"query": query, "hits": len(results)})

            if not results:
                log(f"[Task 0 Agent] Search '{query}' returned 0 results. Will pivot in next iteration.")
            else:
                new_candidates = [
                    r for r in results
                    if r["url"] not in visited_urls
                    and "aclick" not in r["url"]
                    and "adclick" not in r["url"]
                    and not any(c["url"] == r["url"] for c in available_candidates)
                ]
                available_candidates.extend(new_candidates)
                log(f"[Task 0 Agent] Discovered {len(new_candidates)} new candidate sources for agent to review.")

        # Action 2: READ (Deterministic ingestion - 0 LLM extraction calls)
        elif decision.action == "read":
            target_url = decision.url.strip()
            matched_candidate = None
            # Support both index reference (e.g. "1", "[1]", "candidate 1") and URL
            idx_match = re.search(r"\b(\d+)\b", target_url)
            if idx_match:
                idx = int(idx_match.group(1)) - 1
                if 0 <= idx < len(available_candidates):
                    matched_candidate = available_candidates[idx]
                    target_url = matched_candidate["url"]
            if not matched_candidate:
                matched_candidate = next((c for c in available_candidates if c["url"] == target_url or c.get("title") == target_url), None)
            if not matched_candidate and available_candidates:
                matched_candidate = available_candidates[0]
                target_url = matched_candidate["url"]

            if not target_url or target_url in visited_urls:
                log("[Task 0 Agent] No valid unread URL selected. Pivoting to search.")
                continue

            visited_urls.add(target_url)
            available_candidates = [c for c in available_candidates if c["url"] != target_url]

            log(f"[Task 0 Agent] Reading source: {target_url}")
            page_text = fetch(target_url, query=goal, read_full=False)
            if not page_text and matched_candidate and matched_candidate.get("snippet"):
                log(f"[Task 0 Agent] Full page blocked or empty for {target_url}; utilizing search snippet.")
                page_text = f"Title: {matched_candidate.get('title', '')}\nSnippet: {matched_candidate.get('snippet', '')}"

            if not page_text:
                log(f"[Task 0 Agent] Unable to fetch readable text from {target_url}.")
                continue

            accepted_urls.add(target_url)
            dense_note = extract_dense_sentences(page_text, query=goal, max_words=60)
            if not dense_note:
                cleaned_lines = [
                    line.strip() for line in page_text.splitlines()
                    if line.strip() and not line.strip().startswith(("http", "Copyright", "Cookie", "Navigation"))
                ]
                dense_note = " ".join(cleaned_lines[:4])[:300]

            recon_notes.append(f"[Source {len(accepted_urls)}] {dense_note}")
            log(f"[Task 0 Agent] Ingested verified source content ({len(dense_note.split())} words) from {target_url}")

        # Action 3: COMPLETE
        elif decision.action == "complete":
            log("[Task 0 Agent] Reconnaissance deemed sufficiently comprehensive by agent.")
            iter_in = telemetry.total_prompt_tokens - iter_start_p
            iter_out = telemetry.total_completion_tokens - iter_start_c
            log(f"[Task 0 Agent] Iteration {iteration} Cycle Tokens -> Input: {iter_in} | Output: {iter_out} | Total: {iter_in + iter_out}")
            break

        iter_in = telemetry.total_prompt_tokens - iter_start_p
        iter_out = telemetry.total_completion_tokens - iter_start_c
        log(f"[Task 0 Agent] Iteration {iteration} Cycle Tokens -> Input: {iter_in} | Output: {iter_out} | Total: {iter_in + iter_out}")

    # Synthesize multi-dimensional baseline brief
    if not recon_notes:
        log("[Task 0 Agent] Internet distillation failed: 0 verified facts extracted from sources.")
        raise RuntimeError(
            f"Internet reconnaissance failed: Unable to extract verified facts for goal '{goal}'. "
            "Pipeline aborted to prevent ungrounded hallucinations."
        )

    log("[Task 0 Agent] Synthesizing objective, multi-dimensional reconnaissance brief...")
    # Ensure notes_block is compressed to <= 250 words total
    total_words = 0
    compressed_notes: List[str] = []
    for n in recon_notes:
        words = n.split()
        if total_words + len(words) > 250:
            remaining = 250 - total_words
            if remaining > 15:
                compressed_notes.append(" ".join(words[:remaining]))
            break
        compressed_notes.append(n)
        total_words += len(words)
    notes_block = "\n".join(f"- {n}" for n in compressed_notes) if compressed_notes else "\n".join(f"- {n}" for n in recon_notes[:2])

    synth_prompt = (
        f"OVERARCHING RESEARCH GOAL:\n{goal}\n\n"
        f"SCOUTING NOTES EXTRACTED FROM RETRIEVAL:\n{notes_block}\n\n"
        f"Synthesize an objective, multi-dimensional baseline brief representing the actual landscape, "
        f"deduce the execution topology ('flat', 'faceted', or 'deep_dag'), and deconstruct the prompt into constituent chunks if faceted."
    )
    try:
        brief = llm_structured(
            RECON_EXTRACT_SYSTEM,
            synth_prompt,
            ReconnaissanceResult,
            max_tokens=1200,
        )
        if not brief.macro_scope_header:
            words = [w for w in goal.replace("(", " ").replace(")", " ").split() if len(w) > 3 and not w.lower().startswith("http")]
            brief.macro_scope_header = " ".join(words[:4]) or "Core Technical Assessment"
        log(f"[Task 0 Agent] Identified Macro Problem Scope: '{brief.macro_scope_header}'")
        # Check if goal contains multiple entity targets requiring entity-aware prompt chunking
        entity_chunks = extract_entity_chunks(goal)
        if entity_chunks and (brief.topology == "flat" or not brief.prompt_chunks):
            brief.topology = "faceted"
            brief.prompt_chunks = entity_chunks
            log(f"[Task 0 Agent] Entity Decomposition Applied -> {len(entity_chunks)} entities: {entity_chunks}")
        elif brief.topology == "faceted" and not brief.prompt_chunks:
            chunks = [p.strip() for p in re.split(r"\?+|\band\b|\bor\b", goal) if len(p.strip()) > 5]
            brief.prompt_chunks = chunks if len(chunks) >= 2 else [goal]
        log(f"[Task 0 Agent] Inferred Topology: '{brief.topology.upper()}' | Prompt Chunks: {len(brief.prompt_chunks)}")
        all_sources = list(dict.fromkeys(brief.verified_sources + list(accepted_urls if accepted_urls else visited_urls)))
        brief.verified_sources = all_sources
    except Exception as e:
        logger.error("Task 0 synthesis failed: %s. Using structured fallback.", e)
        words = [w for w in goal.replace("(", " ").replace(")", " ").split() if len(w) > 3 and not w.lower().startswith("http")]
        brief = ReconnaissanceResult(
            summary="Landscape reconnaissance gathered initial notes across core entities.",
            macro_scope_header=" ".join(words[:4]) or "Core Technical Assessment",
            core_dimensions=[],
            key_entities=[],
            core_bottlenecks=[],
            recent_milestones=[],
            verified_sources=list(accepted_urls if accepted_urls else visited_urls),
            topology="faceted" if any(sep in goal for sep in ["?", "vs", "or", "and", ";"]) and len(goal.split()) > 6 else "deep_dag",
            prompt_chunks=[goal],
        )

    # Purge working memory
    recon_notes.clear()
    visited_urls.clear()
    accepted_urls.clear()
    search_history.clear()
    available_candidates.clear()

    log("[Task 0 Agent] Reconnaissance complete. Internal working memory completely purged.")
    return brief
