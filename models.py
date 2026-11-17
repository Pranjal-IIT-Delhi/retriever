from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field


class RouteTier(str, Enum):
    FAST_PATH = "fast_path"
    DEEP_RESEARCH = "deep_research"


class RouteDecision(BaseModel):
    tier: RouteTier = Field(description="Operational execution tier: fast_path for lookups/comparisons, deep_research for exploratory DAG")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    method: str = Field(description="Classification method: deterministic_rule, micro_llm, or user_override")
    target_entities: list[str] = Field(default_factory=list, description="Extracted distinct subject entities")
    target_metric: Optional[str] = Field(default=None, description="Primary metric or question subject")
    reasoning: str = Field(description="Brief explanation of routing decision")


class BifurcationQuestion(BaseModel):
    id: str = Field(description="Unique bifurcation id, e.g. B1, B2")
    question: str = Field(description="High-leverage architectural fork, trade-off, or scope boundary discovered during scouting.")
    options: list[str] = Field(description="2 to 3 distinct design options or paths.")
    recommended: str = Field(description="Recommended option based on best practices.")
    rationale: str = Field(description="Concise technical rationale for why this trade-off matters.")


class TaskSpec(BaseModel):
    id: str = Field(description="Unique domain or task id like D1, D2, or T1, T2")
    domain_name: str = Field(default="", description="Name of the bounded subsystem, functional module, or domain of inquiry")
    scope_header: str = Field(default="", description="Macro problem anchor / secondary filter defining the overarching problem space")
    question: str = Field(description="Clear architectural mandate or primary investigation question for this domain")
    depends_on: list[str] = Field(
        default_factory=list,
        description="IDs of prerequisite domains or tasks that must complete before this one, e.g. ['D1']"
    )
    acceptance_criteria: list[str] = Field(
        default_factory=list,
        description="1 to 2 concrete, verifiable conditions defining when this domain is complete."
    )


class Plan(BaseModel):
    problem_header: str = Field(
        default="",
        description="Macro problem header defining the scope boundary of the entire problem"
    )
    tasks: list[TaskSpec] = Field(
        default_factory=list,
        description="List of top-level tasks to execute, maximum 12"
    )


class SearchQuery(BaseModel):
    query: str = Field(min_length=1, description="A single targeted web search query to find missing empirical data")


class Record(BaseModel):
    task_id: str = Field(default="", description="Task ID (e.g. D1, D2)")
    question: str = Field(default="", description="Question addressed by this record")
    answer: str = Field(description="Detailed factual answer based on retrieved evidence")
    summary: str = Field(description="One line summary (~35 words max) for the ledger pad")
    evidence: list[str] = Field(default_factory=list, description="Key extracted factual quotes, metrics, or table values")
    sources: list[str] = Field(default_factory=list, description="List of source URLs utilized")
    confidence: Literal["low", "med", "high"] = Field(default="med", description="Confidence level: low, med, or high")
    caveats: str = Field(default="", description="Important caveats, disputed facts, or data limitations")
    subtasks: list[str] = Field(default_factory=list, description="Follow-up subtasks executed to resolve gaps if any")
    source_objects: list[dict[str, object]] = Field(default_factory=list, description="Indexed source objects with domain, title, url, index")


class ReconDecision(BaseModel):
    thought: str = Field(
        description="Concise gap statement under 15 words stating the missing dimension."
    )
    action: Literal["search", "read", "complete"] = Field(
        description="Next exploratory action: 'search' to find new sources, 'read' to inspect a selected candidate URL, or 'complete' if the domain landscape is well-mapped."
    )
    query: str = Field(
        default="",
        description="If action is 'search': 2 to 5 targeted keywords prioritizing primary entities, technical specifications, and units. Empty string otherwise."
    )
    url: str = Field(
        default="",
        description="If action is 'read': the exact URL from candidate search results to read. Empty string otherwise."
    )


class ReconnaissanceResult(BaseModel):
    summary: str = Field(description="2-3 sentence overview of the current state of knowledge, key players, and landscape.")
    macro_scope_header: str = Field(
        default="",
        description="Concise 3 to 6 word macro domain header defining the overarching technical problem scope."
    )
    core_dimensions: list[str] = Field(
        default_factory=list,
        description="Key structural dimensions, mechanisms, or pillars of the research topic."
    )
    key_entities: list[str] = Field(
        default_factory=list,
        description="Leading organizations, institutions, platforms, systems, or technologies discovered."
    )
    core_bottlenecks: list[str] = Field(
        default_factory=list,
        description="Major friction points, trade-offs, constraints, controversies, or disputed claims."
    )
    recent_milestones: list[str] = Field(
        default_factory=list,
        description="Notable recent developments, benchmark findings, regulatory decisions, or commercial milestones."
    )
    verified_sources: list[str] = Field(
        default_factory=list,
        description="Primary authoritative source URLs discovered during reconnaissance."
    )
    bifurcations: list[BifurcationQuestion] = Field(
        default_factory=list,
        description="1 to 3 critical design bifurcations or trade-off forks discovered during reconnaissance requiring user alignment."
    )
    topology: Literal["flat", "faceted", "deep_dag"] = Field(
        default="deep_dag",
        description="Execution topology deduced by Task 0: 'flat' for direct single-fact/lookup questions, 'faceted' for prompt-chunked multi-facet comparisons/inquiries, 'deep_dag' for complex macro-systems requiring multi-subsystem engineering DAGs."
    )
    prompt_chunks: list[str] = Field(
        default_factory=list,
        description="1 to 4 constituent question facets or prompt chunks decomposing the overarching inquiry (e.g. ['Who is doing this?', 'Where it works reliably', 'Where it remains unreliable'])."
    )


class GapResolution(BaseModel):
    gap_question: str = Field(description="Targeted follow-up question to directly resolve the missing data gap or caveat")
    search_query: str = Field(min_length=1, description="2 to 5 targeted search keywords for this gap")
