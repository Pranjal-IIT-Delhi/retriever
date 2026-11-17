import logging
import re
from typing import List, Optional, Tuple
from models import RouteTier, RouteDecision

logger = logging.getLogger("research_agent")

ROUTER_PROMPT_SYSTEM = """You are an expert query complexity router for an AI research system.
Your job is to analyze the user request and classify it into one of two execution tiers:
1. 'fast_path': Direct factual lookups, specification queries, pricing, parameter counts, release dates, or comparative summaries across 1 to 4 explicit entities where the required information can be synthesized in a single focused retrieval pass.
2. 'deep_research': Broad, exploratory, architectural, or multi-hop technical investigations (e.g., system design, trade-off analysis, root cause debugging, or complex multi-subsystem engineering problems) requiring autonomous reconnaissance, task decomposition, and iterative multi-agent investigation.

Output a valid JSON object conforming to the RouteDecision schema."""

# Factual lookup metrics
METRIC_PATTERNS = r"(?i)\b(parameters?(?:\s+counts?)?|parameter counts?|context windows?|pricing|prices?|costs?|release dates?|launch dates?|token limits?|latenc(?:y|ies)|throughput|specs?|specifications?|headquarters|ceo|founder|revenue|valuation|funding|version)\b"

# Direct interrogative prefixes
LOOKUP_PREFIXES = r"(?i)^(?:how many|how much|what is the|what are the|what is|what are|when was|when is|who is|who are|tell me the|show me the|list the|compare the|compare)\s+"

# Strong indicators of exploratory deep research
DEEP_RESEARCH_PATTERNS = r"(?i)\b(architecture|system design|trade-?offs?|feasibility(?: study)?|investigat(?:e|ion)|root cause|deep dive|comprehensive|survey|evaluat(?:e|ion|ing)|assessment|landscape analysis|roadmap|implementation plan|end-to-end pipeline|byzantine|consensus protocol|chemistry|unreliable)\b"


def extract_entities_and_metric(query: str) -> Tuple[List[str], Optional[str]]:
    """
    Deterministically parses explicit entities and target metrics from lookup queries.
    Example: 'how many parameter model is fable 5.2, gemini 4 carbon, and gpt 6 astra?'
    Returns: (['fable 5.2', 'gemini 4 carbon', 'gpt 6 astra'], 'parameter')
    """
    clean = query.strip().rstrip("?.,!;")

    # Detect metric
    metric_match = re.search(METRIC_PATTERNS, clean)
    metric = metric_match.group(0).lower() if metric_match else None

    # Strip interrogative prefixes
    subject_part = re.sub(LOOKUP_PREFIXES, "", clean).strip()

    # Strip metric tokens and boilerplate from subject part to isolate candidate entities
    if metric:
        subject_part = re.sub(rf"(?i)\b(?:model\s+)?{re.escape(metric)}(?:\s+model|\s+count)?\b", "", subject_part)

    # Strip filler prepositions
    subject_part = re.sub(r"(?i)\b(?:of|for|is|are|between)\b", " ", subject_part).strip()

    # Check for 'vs' or 'versus'
    if re.search(r"(?i)\s+(?:vs\.?|versus)\s+", subject_part):
        raw_entities = re.split(r"(?i)\s+(?:vs\.?|versus)\s+", subject_part)
    else:
        # Split on commas or 'and'
        raw_entities = re.split(r"(?i),\s*(?:and\s+)?|\s+and\s+", subject_part)

    entities: List[str] = []
    for raw in raw_entities:
        e = raw.strip()
        # Clean trailing remnants like 'model', 'count'
        e = re.sub(r"(?i)\b(?:model|count|specs?|parameter)\b", "", e).strip()
        e = re.sub(r"\s+", " ", e).strip()
        if e and len(e) >= 2 and e.lower() not in ["the", "a", "an", "all", "each"]:
            entities.append(e)

    return entities, metric


class AdaptiveRouter:
    """
    Adaptive Tiered Router implementing production-grade query routing (Adaptive-RAG).
    Classifies incoming requests into FAST_PATH (single-pass factual extraction)
    or DEEP_RESEARCH (autonomous reconnaissance & multi-agent DAG).
    """

    def __init__(self, use_micro_llm_fallback: bool = True):
        self.use_micro_llm_fallback = use_micro_llm_fallback

    def classify(self, query: str) -> RouteDecision:
        query_strip = query.strip()

        # Level 0: Explicit User Directives / Overrides
        if query_strip.lower().startswith(("/deep", "deep:", "[deep]")):
            clean_q = re.sub(r"(?i)^(?:\/deep|deep:|\[deep\])\s*", "", query_strip).strip()
            ents, metric = extract_entities_and_metric(clean_q)
            return RouteDecision(
                tier=RouteTier.DEEP_RESEARCH,
                confidence=1.0,
                method="user_override",
                target_entities=ents,
                target_metric=metric,
                reasoning="User explicitly commanded deep research execution via override prefix.",
            )

        if query_strip.lower().startswith(("/fast", "fast:", "[fast]", "/lookup", "lookup:", "[lookup]")):
            clean_q = re.sub(r"(?i)^(?:\/fast|fast:|\[fast\]|\/lookup|lookup:|\[lookup\])\s*", "", query_strip).strip()
            ents, metric = extract_entities_and_metric(clean_q)
            return RouteDecision(
                tier=RouteTier.FAST_PATH,
                confidence=1.0,
                method="user_override",
                target_entities=ents,
                target_metric=metric,
                reasoning="User explicitly commanded fast-path execution via override prefix.",
            )

        # Level 1: Deterministic Heuristic Classification (0ms, 0 tokens)
        ents, metric = extract_entities_and_metric(query_strip)
        has_deep_signal = bool(re.search(DEEP_RESEARCH_PATTERNS, query_strip))
        has_metric = bool(metric)
        has_multi_entities = len(ents) >= 2 and any(k in query_strip.lower() for k in [",", " and ", " vs ", " versus "])
        word_count = len(query_strip.split())

        # If strong deep research signals are detected:
        if has_deep_signal:
            return RouteDecision(
                tier=RouteTier.DEEP_RESEARCH,
                confidence=0.95,
                method="deterministic_rule",
                target_entities=ents,
                target_metric=metric,
                reasoning=f"Query matched deep research indicators with exploratory scope ({word_count} words).",
            )

        # Fast-Path: Specific metric/property inquiry OR explicit multi-entity comparison
        if not has_deep_signal:
            if has_metric:
                return RouteDecision(
                    tier=RouteTier.FAST_PATH,
                    confidence=0.95,
                    method="deterministic_rule",
                    target_entities=ents,
                    target_metric=metric,
                    reasoning=f"Query is a direct metric/factual lookup for '{metric}' across {len(ents)} entities.",
                )
            if has_multi_entities and word_count <= 25:
                return RouteDecision(
                    tier=RouteTier.FAST_PATH,
                    confidence=0.90,
                    method="deterministic_rule",
                    target_entities=ents,
                    target_metric=metric,
                    reasoning=f"Query is an explicit comparison across {len(ents)} named entities.",
                )

        # Level 2: Micro-LLM Structured Fallback for Ambiguous Queries
        if self.use_micro_llm_fallback:
            try:
                from llm import llm_structured
                logger.info(f"[Router] Invoking micro-LLM router for ambiguous query: '{query_strip}'")
                decision = llm_structured(
                    system=ROUTER_PROMPT_SYSTEM,
                    user=f"Classify this user research request:\n\"{query_strip}\"",
                    schema=RouteDecision,
                    max_tokens=250,
                )
                decision.method = "micro_llm"
                if not decision.target_entities and ents:
                    decision.target_entities = ents
                if not decision.target_metric and metric:
                    decision.target_metric = metric
                return decision
            except Exception as e:
                logger.warning(f"[Router] Micro-LLM routing failed ({e}), falling back to deterministic heuristic.")

        # Default fallback: safe heuristic based on length and entity structure
        if word_count > 30:
            return RouteDecision(
                tier=RouteTier.DEEP_RESEARCH,
                confidence=0.7,
                method="default_fallback",
                target_entities=ents,
                target_metric=metric,
                reasoning="Fallback: long complex query routed to deep research.",
            )
        else:
            return RouteDecision(
                tier=RouteTier.FAST_PATH,
                confidence=0.7,
                method="default_fallback",
                target_entities=ents,
                target_metric=metric,
                reasoning="Fallback: concise query routed to fast-path.",
            )
