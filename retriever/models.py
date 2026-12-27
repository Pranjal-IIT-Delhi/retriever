"""Data shapes.

Two kinds live here:

* **Model-facing schemas** (`Plan`, `ClaimExtraction`, `Review`, `AnswerDraft`, ...) are what
  the language model must return. They are kept shallow and explicit so small local
  models can fill them reliably.
* **Internal records** (`SearchHit`, `Document`, `Passage`, `VerifiedClaim`, ...) are built
  by code and never produced by the model directly.
"""

from __future__ import annotations

from typing import Any, Literal, get_origin

from pydantic import BaseModel, Field, model_validator
from pydantic.json_schema import SkipJsonSchema

# ---------------------------------------------------------------------------
# Model-facing schemas
# ---------------------------------------------------------------------------


class ModelReply(BaseModel):
    """Base for everything the language model fills in.

    Models often write `null` for "nothing" where the schema has an empty list or empty text,
    and not every server enforces the schema. Reading `null` as empty here avoids a whole
    repair call for a difference that means nothing.
    """

    @model_validator(mode="before")
    @classmethod
    def _null_means_empty(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        cleaned = dict(data)
        for name, field in cls.model_fields.items():
            if name in cleaned and cleaned[name] is None:
                if get_origin(field.annotation) is list or field.annotation is list:
                    cleaned[name] = []
                elif field.annotation is str:
                    cleaned[name] = ""
        return cleaned


class PlannedQuestion(ModelReply):
    id: str = Field(description="Short id such as S1, S2")
    question: str = Field(description="A standalone question, no unexplained acronyms")
    search_queries: list[str] = Field(
        default_factory=list, description="1 to 3 plain-language web search queries"
    )
    depends_on: list[str] = Field(
        default_factory=list, description="Ids of sub-questions whose answers are needed first"
    )


class Plan(ModelReply):
    understanding: str = Field(description="One sentence: what the user wants to know")
    language: str = Field(description="Language the user wrote in, e.g. English")
    clarification_question: str = Field(
        description="A question to ask the user ONLY if the request is too ambiguous to research; otherwise empty"
    )
    asked_subject: str = Field(
        default="",
        description="The name of the main thing the question is about, copied exactly as the user wrote it "
        "(e.g. 'zorbium', 'Eiffel Tower'); empty if the question names no particular thing",
    )
    researched_subject: str = Field(
        default="",
        description="The name of what the sub-questions will research, if it differs from asked_subject "
        "(e.g. a spelling you think was meant); otherwise empty",
    )
    assumption: str = Field(
        default="",
        description="If the question takes for granted something unusual that may be false (that a thing exists, "
        "that an event happened), that assumption as one plain sentence, e.g. 'A human has walked on Mars.'; "
        "otherwise empty",
    )
    assumption_queries: list[str] = Field(default_factory=list, description="1 or 2 searches that would confirm it")
    sub_questions: list[PlannedQuestion] = Field(default_factory=list)


class QueryRewrite(ModelReply):
    search_queries: list[str] = Field(default_factory=list)


class SentenceClaim(ModelReply):
    claim: str = Field(description="One self-contained factual sentence")
    sentences: list[str] = Field(
        default_factory=list, description="Ids of the 1-3 consecutive sentences that state this fact, e.g. P2.3"
    )


class SentenceExtraction(ModelReply):
    claims: list[SentenceClaim] = Field(default_factory=list)
    missing: str = Field(
        default="",
        description="If the passages do not fully answer the sub-question: a short web search query for the "
        "missing part, in the sub-question's own words; empty if nothing is missing",
    )


class ExtractedClaim(ModelReply):
    claim: str = Field(description="One self-contained factual sentence")
    quote: str = Field(description="Exact words copied from the passage that state this fact")
    passage_id: str = Field(description="Id of the passage the quote was copied from, e.g. P3")


class ClaimExtraction(ModelReply):
    claims: list[ExtractedClaim] = Field(default_factory=list)
    missing: str = Field(
        default="",
        description="If the passages do not fully answer the sub-question: a short web search query for the "
        "missing part, in the sub-question's own words; empty if nothing is missing",
    )


class SupportItem(ModelReply):
    claim_id: str
    supported: bool


class SupportJudgement(ModelReply):
    items: list[SupportItem] = Field(default_factory=list)


class Review(ModelReply):
    done: bool = Field(description="True if the verified facts already answer the question well")
    missing: str = Field(description="What is still unknown, or empty if done")
    follow_ups: list[PlannedQuestion] = Field(default_factory=list)


# --- Answer blocks -----------------------------------------------------------

SectionName = Literal[
    "key_points", "numbers", "table", "steps", "tradeoffs", "example", "caveats", "details", "glossary"
]


CALC_HELP = (
    "Only for a number the facts do not state but give the inputs for: the calculation, using numbers from the "
    "cited facts, e.g. '2011 - 1969' or '3.2 m to ft'. Code works it out; put {result} in the text where it goes"
)


# Set by the answer check (grounding.py) on every statement that cites a fact, never by the writer:
# both fields are left out of the schema the writer is given, and the check overwrites them.
# "source": its quotes were found and HHEM (or a copy, or code) backs it; "agent_claim": its quotes
# were found but HHEM scored it below the threshold, so it is shown as the agent's claim (kept,
# never removed); "not_checked": the meaning check did not run.
Support = Literal["", "source", "agent_claim", "not_checked"]


class Marked(ModelReply):
    support: SkipJsonSchema[Support] = ""
    support_score: SkipJsonSchema[float | None] = None


class Cited(Marked):
    text: str
    claims: list[str] = Field(default_factory=list, description="Ids of the verified facts used, e.g. C1")
    calc: str = Field(default="", description=CALC_HELP)


class KeyPoint(Marked):
    term: str = Field(description="The 1-4 word idea this point is about (shown in bold)")
    text: str
    claims: list[str] = Field(default_factory=list)
    calc: str = Field(default="", description=CALC_HELP)


class NumberFact(Marked):
    label: str
    value: str
    unit: str = ""
    as_of: str = Field(default="", description="Date or period the figure applies to, if stated")
    claims: list[str] = Field(default_factory=list)
    calc: str = Field(default="", description=CALC_HELP)


class TableRow(Marked):
    cells: list[str]
    claims: list[str] = Field(default_factory=list)


class Table(ModelReply):
    title: str
    columns: list[str]
    rows: list[TableRow] = Field(default_factory=list)


class Tradeoffs(ModelReply):
    pros: list[Cited] = Field(default_factory=list)
    cons: list[Cited] = Field(default_factory=list)


class Term(Marked):
    term: str
    definition: str
    claims: list[str] = Field(
        default_factory=list, description="Ids of facts that define the term; empty if the definition is general knowledge"
    )


class ShortAnswer(ModelReply):
    """The answer to a fact question (framework mode): the shape is known, so the schema is small."""

    title: str = Field(description="Short title")
    tldr: Cited = Field(description="The direct answer in at most 25 words")
    key_points: list[KeyPoint] = Field(default_factory=list, description="Up to 3 other facts that help")
    caveats: list[Cited] = Field(default_factory=list, description="Only if sources disagree or the answer is partial")


class AnswerDraft(ModelReply):
    title: str = Field(description="Short title for the answer")
    tldr: Cited = Field(description="The direct answer in at most 25 words")
    sections: list[SectionName] = Field(
        default_factory=list, description="Blocks to show, in display order. Only blocks that help."
    )
    key_points: list[KeyPoint] = Field(default_factory=list)
    numbers: list[NumberFact] = Field(default_factory=list)
    table: Table | None = None
    steps: list[Cited] = Field(default_factory=list)
    tradeoffs: Tradeoffs | None = None
    example: Cited | None = None
    caveats: list[Cited] = Field(default_factory=list)
    details: list[Cited] = Field(default_factory=list)
    glossary: list[Term] = Field(default_factory=list)


class RoundFact(ModelReply):
    id: str = Field(description="A new id for this fact: F1, F2, ...")
    passage_id: str = Field(description="The passage the quote is copied from: P1, P2, ...")
    quote: str = Field(description="The exact words of that passage that state the fact, 6 to 40 words, copied "
                       "character for character")


class RoundSentenceFact(ModelReply):
    id: str = Field(description="A new id for this fact: F1, F2, ...")
    sentences: list[str] = Field(description="Ids of the 1 to 3 consecutive sentences of ONE passage that state the "
                                 "fact, e.g. [\"P2.3\"] or [\"P2.3\", \"P2.4\"]")


class RoundReply(ModelReply):
    """Rounds mode: everything the model does in one round, in one reply (rounds.py)."""

    facts: list[RoundFact] = Field(default_factory=list, description="The quotes the answer relies on")
    answer: AnswerDraft = Field(description="The whole answer so far; each item cites fact ids (F1, or C1 from "
                                "earlier rounds) in `claims`")
    assumption: str = Field(
        default="",
        description="If the question takes for granted something unusual that may be false (that a thing exists, "
        "that an event happened), that assumption as one plain sentence, e.g. 'A human has walked on Mars.'; "
        "otherwise empty",
    )
    follow_ups: list[str] = Field(
        default_factory=list, description="Standalone questions for what is still missing; empty when nothing is")
    more_sites: list[str] = Field(
        default_factory=list, description="Ids (S1, ...) of at most 2 listed sites that blocked us, for the reader to open "
        "for what the facts do not answer; usually empty")
    remarks: list[str] = Field(
        default_factory=list, description="Notes about the sources themselves, one plain sentence each: what they do "
        "not say or where they disagree ('The sources do not give the 2024 figure.'). Never a fact about the subject. "
        "Shown apart as your note, never cited; usually empty")
    conflicts: list[RoundConflict] = Field(
        default_factory=list, description="Only when asked to cross-check: pairs of a fact from the user's files "
        "and a fact from a web page that cannot both be true; usually empty")


class FollowUpReply(ModelReply):
    """A follow-up question (conversation.py): rewritten to stand alone, and what it needs."""

    question: str = Field(description="The new question rewritten to stand alone: every 'it', 'that one', 'they' "
                          "replaced by what it means in the conversation, names spelled out")
    action: Literal["search", "rework", "answered"] = Field(
        description="rework: change the last answer itself (shorter, another form, explain a point) and ask nothing "
        "new; answered: the facts listed fully answer the new question; search: anything else")
    answer: AnswerDraft | None = Field(
        default=None, description="For rework and answered only: the answer, each item citing in `claims` the C ids "
        "of the facts it relies on; null for search")
    summary: str = Field(default="", description="Only when asked: the summary of older turns, rewritten to cover "
                         "the turn marked (leaving), at most 100 words; otherwise empty")


class RoundConflict(BaseModel):
    """Rounds mode with cross_check: a fact from the user's files and a fact from a web page that
    cannot both be true, as the model names them; code keeps the pair only when both quotes were found."""

    file_fact: str = Field(description="Id of the fact from a passage of the user's files (F1, ... or C1, ...)")
    web_fact: str = Field(description="Id of the fact from a web page's passage that disagrees with it")
    about: str = Field(default="", description="What they disagree on, in a few words")


class Conflict(BaseModel):
    """Your files and the web disagree: the two verified facts (claim ids), shown side by side."""

    file_claim: str
    web_claim: str
    about: str = ""


class SiteRef(BaseModel):
    """A site that blocked a round, offered to the reader to open (`more_sites`)."""

    url: str
    title: str = ""
    blocked: bool = Field(default=False, description="The page blocked us (blocked, or its site blocked earlier pages)")


class RoundSentenceReply(RoundReply):
    """Rounds mode with `round_citations` sentence: facts cite numbered sentences instead of copying quotes."""

    facts: list[RoundSentenceFact] = Field(default_factory=list, description="The sentences the answer relies on")


# ---------------------------------------------------------------------------
# Internal records
# ---------------------------------------------------------------------------


class SearchHit(BaseModel):
    title: str = ""
    url: str
    snippet: str = ""
    provider: str = ""
    content: str = Field(default="", description="The page's text as the provider read it (Exa, Tavily), if it gave it")


class Document(BaseModel):
    url: str
    title: str = ""
    text: str
    kind: Literal["html", "pdf", "text", "docx"] = "html"
    page_offsets: list[int] = Field(default_factory=list, description="Start offset of each PDF page in text")
    canonical: str = Field(default="", description="The page's own canonical address (<link rel=canonical>), if any")
    dated: str = Field(
        default="", description="When the page says it was published (dates.py), e.g. 'published 8 June 2012, 20:45 IST' "
        "or 'dated 8 June 2012'; empty when it does not say")


class Passage(BaseModel):
    id: str = ""
    url: str
    title: str = ""
    text: str
    start: int = Field(description="Offset of the passage inside its document text")
    score: float = 0.0
    context: str = Field(
        default="",
        description="For a passage that starts inside a table or list: the heading above it and the table's "
        "header row. Used for ranking and shown beside the passage, never part of its quotable text",
    )
    scored_title: str = Field(
        default="",
        description="For a table section: its page's title, which the cross-encoder reads in front of the section "
        "(table rows rarely name their subject); the model sees the page under the source label instead",
    )
    header: str = Field(
        default="",
        description="For a table section: the table's header (title, header row and its |---| line), shown above "
        "the rows to the rankers and the model, never part of its quotable text",
    )
    dated: str = Field(default="", description="Its page's date (Document.dated), shown in the source label; not ranked on")


class SourceRef(BaseModel):
    """Another source stating the same fact as a verified claim."""

    quote: str
    url: str
    title: str = ""
    domain: str = ""
    page: int | None = None
    line: int | None = None
    row_sentence: str = ""


class VerifiedClaim(BaseModel):
    id: str = ""
    claim: str
    quote: str = Field(description="The exact span of source text that matched")
    url: str
    title: str = ""
    domain: str = ""
    page: int | None = None
    line: int | None = Field(default=None, description="Line of the quote in a local text or Markdown file")
    start: int | None = Field(default=None, description="Offset of the quote in the source text")
    subquestion_id: str = ""
    quote_score: float = 100.0
    support_score: float | None = None
    row_sentence: str = Field(
        default="", description="A quote from table rows as a sentence for the meaning checks: each cell named by its "
        "column ('Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar'); empty for other quotes")
    passage: str = Field(
        default="", exclude=True, repr=False,
        description="The text of the passage the quote was found in, for the answer check's quote check; not saved")
    dated: str = Field(default="", description="When its page says it was published (Document.dated): what 'today' in "
                       "the quote means")
    also: list[SourceRef] = Field(default_factory=list, description="Other sources that state the same fact")

    @property
    def domains(self) -> list[str]:
        out = [self.domain]
        for ref in self.also:
            if ref.domain not in out:
                out.append(ref.domain)
        return out


class Finding(BaseModel):
    subquestion_id: str
    question: str
    queries: list[str] = Field(default_factory=list)
    pages_read: list[str] = Field(default_factory=list)
    claim_ids: list[str] = Field(default_factory=list)
    status: Literal["answered", "no_pages", "no_evidence", "no_verified_claims", "error"] = "answered"
    note: str = ""
    missing: str = Field(default="", description="What the sources read did not answer, as the model judged it")


class ChecklistItem(BaseModel):
    """One line of the live plan checklist (checklist.py)."""

    id: str = Field(description="The sub-question id (S1, F1, ...), or 'write' / 'check'")
    text: str
    kind: Literal["planned", "follow-up", "writing", "checking"]
    state: Literal["waiting", "searching", "reading", "working", "done", "nothing", "error", "skipped"] = "waiting"
    facts: int = Field(default=0, description="Verified facts this step found")
    searches: list[str] = Field(default_factory=list)
    pages: int = Field(default=0, description="Pages or files read")
    note: str = ""


class StageTokens(BaseModel):
    """Model use of one stage of a run (plan, extract, write, ...)."""

    calls: int = 0
    prompt_tokens: int = Field(default=0, description="Input tokens")
    completion_tokens: int = Field(default=0, description="Output tokens, hidden reasoning included")
    reasoning_tokens: int = Field(default=0, description="The part of completion_tokens that is hidden reasoning")
    instruction_tokens: int = Field(
        default=0,
        description="The part of prompt_tokens that is the fixed system prompt and schema, the same on every call "
        "of the stage (estimated: servers report only totals; see llm.fixed_share)",
    )
    cached_tokens: int = Field(default=0, description="The part of prompt_tokens the server read from its cache")

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @property
    def used(self) -> int:
        """Tokens used, without the fixed system prompt and schema (assumed cached where you host)."""
        return self.prompt_tokens - self.instruction_tokens + self.completion_tokens


class ExternalAnswer(BaseModel):
    """The fallback model's plain answer to a part no source answered: never a citation, never verified."""

    unit: str = ""
    question: str
    text: str
    model: str = ""


class RunStats(BaseModel):
    stages: dict[str, StageTokens] = Field(default_factory=dict, description="Model use per stage")
    llm_calls: int = 0
    fallback_calls: int = Field(default=0, description="Plain calls to the fallback model (not in llm_calls)")
    facts_carried: int = Field(default=0, description="Facts verified earlier in the conversation and carried into "
                               "this follow-up (not in claims_verified)")
    prompt_tokens: int = Field(default=0, description="Input tokens of every model call")
    completion_tokens: int = Field(
        default=0, description="Output tokens of every model call, hidden reasoning included; kept apart from input "
        "because output costs more")
    reasoning_tokens: int = Field(default=0, description="The part of completion_tokens that is hidden reasoning")
    reasoning_estimated_calls: int = Field(
        default=0, description="Calls whose reasoning tokens were estimated from the reasoning text's share of the "
        "output (the server returned the text but no count)")
    instruction_tokens: int = Field(
        default=0, description="The part of prompt_tokens that is the fixed system prompts and schemas, sent again "
        "on every call and assumed cached where you host the model (estimated; see llm.fixed_share)")
    cached_tokens: int = Field(
        default=0, description="The part of prompt_tokens the server says it read from its prompt cache")
    searches: int = 0
    pages_fetched: int = 0
    pages_failed: int = 0
    pages_blocked: int = Field(default=0, description="Pages that were bot walls or refusals and no other route could read")
    pages_duplicate: int = Field(default=0, description="Pages that were the same page as one already read")
    pages_via_fallback: int = Field(default=0, description="Pages read from another route: provider copy, open access, archive...")
    pages_unreliable: int = Field(default=0, description="Pages skipped because their own tags mark them as satire or fiction")
    claims_extracted: int = 0
    claims_verified: int = 0
    claims_quote_not_found: int = 0
    claims_unsupported: int = 0
    claims_merged: int = Field(
        default=0, description="Verified claims that repeat a registered fact (same quote, or same fact) and were merged into it"
    )
    review_rounds: int = 0
    statements_checked: int = Field(default=0, description="Answer statements checked against their cited quotes")
    statements_removed: int = Field(
        default=0, description="Answer statements removed: a cited quote not found in its passage, or a failed calculation")
    statements_agent_claim: int = Field(
        default=0, description="Answer statements kept but marked as the agent's claim: HHEM scored them below the threshold")
    answer_check: str = Field(default="", description="Which answer checks ran, e.g. 'hhem on 3, 1 copied from quotes'")
    answer_check_seconds: float = Field(default=0.0, description="Time the answer check took")
    answer_check_tokens: int = Field(default=0, description="Tokens the answer check used (0 when no model was asked)")
    calculations: int = Field(default=0, description="Numbers in the answer worked out by code from cited numbers")
    frame: str = Field(default="", description="Framework mode: the question's template type, or 'other' (planner)")
    subject_check: str = Field(default="", description="The question's subject in Wikidata: found, not found (and what was assumed)")
    assumption_check: str = Field(default="", description="The question's assumption: confirmed or not, by how many sources")
    answer_sites: int | None = Field(default=None, description="Independent web sites behind the direct answer")
    reader_calls: int = Field(default=0, description="Framework mode: passages sets read by the extractive reader")
    seconds: float = 0.0
    timings: list[dict] = Field(
        default_factory=list,
        description="One entry per timed step (search per provider, page download, text extraction, browser, "
        "reader service, passage choice, model call): step, start (seconds after the run began), seconds, outcome",
    )

    @property
    def input_used(self) -> int:
        """Input tokens without the fixed system prompts and schemas: the question's own material."""
        return self.prompt_tokens - self.instruction_tokens

    @property
    def tokens_used(self) -> int:
        """Tokens used (total): input without the fixed system prompts and schemas, plus all output.
        The fixed part is reported apart (instruction_tokens), assumed cached where you host."""
        return self.input_used + self.completion_tokens


class Report(BaseModel):
    question: str
    markdown: str
    draft: AnswerDraft | None = None
    plan: Plan | None = None
    findings: list[Finding] = Field(default_factory=list)
    claims: list[VerifiedClaim] = Field(default_factory=list)
    stats: RunStats = Field(default_factory=RunStats)
    checklist: list[ChecklistItem] = Field(default_factory=list, description="The plan checklist as the run ended")
    notices: list[str] = Field(
        default_factory=list, description="Fixed sentences shown above the answer: a subject not found, an assumption not confirmed"
    )
    passages: list[Passage] = Field(
        default_factory=list, description="Search only (mock_llm): the passages found, best first; no answer is written"
    )
    more_sites: list[SiteRef] = Field(
        default_factory=list, description="Rounds mode: sites the model pointed the reader to for what the answer lacks"
    )
    remarks: list[str] = Field(
        default_factory=list, description="Rounds mode: the model's notes about the sources, shown apart as its note; "
        "never cited and not checked"
    )
    conflicts: list[Conflict] = Field(
        default_factory=list, description="Rounds mode with cross_check: where your files and the web disagree, "
        "each a pair of verified facts (claim ids)"
    )
    external: list[ExternalAnswer] = Field(
        default_factory=list, description="The fallback model's answers to parts no source answered; never "
        "citations, never verified"
    )
    asked: str = Field(default="", description="The question as researched: a follow-up rewritten to stand alone")
    follow_up: str = Field(default="", description="A follow-up's note under the heading: how it was read and "
                           "whether it was searched")
