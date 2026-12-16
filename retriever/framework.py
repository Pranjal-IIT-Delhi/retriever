"""Framework mode (experimental, `RETRIEVER_MODE=framework`): fixed question templates.

The current pipeline lets the model plan the research, extract facts and review them. Here the
model is asked twice: once to classify the question into a fixed template and fill its slots
(a small schema), and once to write the answer. In between, code does the work:

    classify (model) -> slot questions and searches (code) -> files first, then the web (code)
        -> passages (BM25 + meaning) -> extractive reader fills each slot with a span (small local model)
        -> one extraction call for what the reader could not fill (model) -> write (model) -> check

A reader's answer is a span copied from a passage, so a slot value is a quote by construction;
the quote kept is the sentence around it. Questions that fit no template go to the planner.

The templates come from existing frameworks, not invented ones:

* Li and Roth's answer types (TREC question classification): the answer type says what a valid
  answer looks like, a number (quantity), a date, an entity or a description (definition,
  reason, manner).
* Wikidata's item-property-value model: one fact about one thing is (entity, attribute); a
  quantity adds a unit and qualifiers for time and place (Wikidata's "point in time" and
  "location" qualifiers).
* 5W1H: when (date), why (cause), how (how-to).
* HotpotQA's two multi-hop question types: comparison (several items, the same attributes,
  like an issue tree whose branches do not overlap: MECE) and bridge (find X, then ask about X).

PICO (population, intervention, comparison, outcome) was considered: its slots are a comparison of
an intervention with an alternative on an outcome, so it is covered by `comparison` and `cause`
rather than a type of its own (a small model classifies better with fewer types).
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Literal

from pydantic import Field

from .context import RunContext
from .evidence import select_passages
from .executor import Tools, _register, ledger_line, run_questions
from .models import Document, Finding, ModelReply, Plan, PlannedQuestion, VerifiedClaim
from .reader import Reader, load_reader, sentence_around
from .search import choose_pages
from .verify import _verified

logger = logging.getLogger("retriever.framework")

FrameType = Literal["quantity", "date", "attribute", "definition", "comparison", "cause", "how_to", "bridge", "other"]


class QuestionFrame(ModelReply):
    """The classify call's reply: a template type and its slots, in words from the question."""

    type: FrameType
    language: str = "English"
    entity: str = ""
    attribute: str = ""
    event: str = ""
    unit: str = ""
    when: str = ""
    where: str = ""
    topic: str = ""
    items: list[str] = Field(default_factory=list)
    attributes: list[str] = Field(default_factory=list)
    first: str = ""
    then: str = ""


CLASSIFY_SYSTEM = """Classify the question into one type and fill that type's slots with words from the question. \
Do not answer it.
- quantity: a number or amount. entity, attribute (what is measured), unit (only if the user asks for one), when, where
- date: when something happened. entity, event (a noun phrase: "founding", "first Moon landing")
- attribute: one fact about one thing (who, where, which, what kind). entity, attribute
- definition: what something is. topic
- comparison: things compared on the same points. items, attributes
- cause: why something is so. topic (what to explain)
- how_to: how to do something. topic (the goal)
- bridge: one fact is needed to ask about another ("the country of the city where X was founded"). \
first (the question that finds the middle thing), then (the question about it, with {X} where it goes)
- other: anything else, or several questions at once.
Leave unused slots empty. language: the language of the question."""

READER_TYPES = {"quantity", "date", "attribute", "comparison", "bridge"}
SHORT_ANSWER_TYPES = {"quantity", "date", "attribute", "bridge"}  # one fact (or two, for a bridge): a short answer
MAX_ITEMS = 4  # comparison: items x attributes reader questions, at most 16


@dataclass
class Slot:
    id: str
    question: str  # what the reader (or the extraction call) is asked
    queries: list[str]
    claim: VerifiedClaim | None = None
    tried: list[str] = field(default_factory=list)


async def classify(ctx: RunContext, llm) -> QuestionFrame:
    return await llm.structured(
        ctx, system=CLASSIFY_SYSTEM, user=ctx.question, schema=QuestionFrame, max_tokens=300, light=True
    )


def _join(*parts: str) -> str:
    return " ".join(p.strip() for p in parts if p and p.strip())


def _of(attribute: str, entity: str, *qualifiers: str) -> str:
    extra = "".join(f" in {q.strip()}" for q in qualifiers if q and q.strip())
    return f"What is the {attribute.strip()} of {entity.strip()}{extra}?"


def slots_for(frame: QuestionFrame) -> list[Slot] | None:
    """The slot questions and their searches, built by code; None if the frame is unusable."""
    f = frame
    if f.type == "quantity" and f.entity and f.attribute:
        return [Slot("S1", _of(f.attribute, f.entity, f.where, f.when), [_join(f.entity, f.attribute, f.where, f.when)])]
    if f.type == "attribute" and f.entity and f.attribute:
        return [Slot("S1", _of(f.attribute, f.entity), [_join(f.entity, f.attribute)])]
    if f.type == "date" and f.event:
        question = f"When was the {f.event.strip()}" + (f" of {f.entity.strip()}?" if f.entity else "?")
        return [Slot("S1", question, [_join(f.entity, f.event)])]
    if f.type == "comparison" and len(f.items) >= 2 and f.attributes:
        return [
            Slot(f"S{i}", _of(attribute, item), [_join(item, attribute)])
            for i, (item, attribute) in enumerate(
                ((item, a) for item in f.items[:MAX_ITEMS] for a in f.attributes[:MAX_ITEMS]), 1
            )
        ]
    if f.type == "bridge" and f.first and f.then:
        then = f.then if "{X}" in f.then else f"{f.then} ({{X}})"
        return [Slot("S1", f.first, [f.first]), Slot("S2", then, [then])]
    if f.type in ("definition", "cause", "how_to") and f.topic:
        question = {"definition": "What is {}?", "cause": "Why {}?", "how_to": "How to {}?"}[f.type].format(f.topic.strip())
        return [Slot("S1", question, [question])]
    return None


async def _read(ctx: RunContext, tools: Tools, question: str, queries: list[str], grid: str = "") -> dict[str, Document]:
    from .pages import read_pages

    hit_lists = await asyncio.gather(*(tools.search(ctx, q) for q in queries))
    hits = await choose_pages(ctx, question if ctx.settings.rerank_query == "question" else _join(question, *queries),
                              list(hit_lists))
    reading = await read_pages(ctx, tools, hits, grid=grid or question, title=question)
    return {d.url: d for d in reading.docs}


async def fill_by_reader(ctx: RunContext, reader: Reader, slot: Slot, tools: Tools, local: Tools | None) -> None:
    """Files first, then the web: the first source whose passages hold an answer span fills the slot."""
    s = ctx.settings
    sources = [("files", local, slot.queries)] if local is not None else []
    if s.sources != "local":
        sources.append(("pages", tools, ctx.web_queries(slot.queries)))
    for what, source, queries in sources:
        if source is None or not queries:
            continue
        slot.tried += [q for q in queries if q not in slot.tried]
        ctx.checklist.update(slot.id, state="searching", searches=list(slot.tried))
        docs = await _read(ctx, source, slot.question, queries, grid=slot.id)
        if docs:
            ctx.checklist.update(slot.id, state="reading")
        passages = await select_passages(_join(slot.question, *queries), list(docs.values()), s,
                                         rerank_query=slot.question if s.rerank_query == "question" else "")
        if not passages:
            continue
        spans = await asyncio.to_thread(reader.read, slot.question, [p.text for p in passages], s.reader_min_score)
        ctx.stats.reader_calls += 1
        if not spans:
            ctx.emit("read", f"{slot.id}: no answer in {len(docs)} {what}")
            continue
        best = spans[0]
        passage = passages[best.passage]
        a, b = sentence_around(passage.text, best.start, best.end)
        claim, _ = _verified(
            f"{slot.question} {best.text}", passage, docs[passage.url], passage.start + a, passage.start + b, 100.0, slot.id
        )
        ctx.stats.claims_extracted += 1
        ctx.emit("verified", f"{slot.id}: {best.text!r} from {passage.title or passage.url} (reader {best.score:.1f})")
        slot.claim = claim
        return


def _finding(ctx: RunContext, slot: Slot) -> None:
    finding = Finding(subquestion_id=slot.id, question=slot.question, queries=slot.tried)
    if slot.claim is None:
        finding.status, finding.note = "no_evidence", "the reader found no answer"
    _register(ctx, finding, [slot.claim] if slot.claim else [])
    ctx.findings[slot.id] = finding
    ctx.ledger.append(ledger_line(finding, ctx))
    ctx.checklist.finish_research(finding)


async def run_framework(
    ctx: RunContext, llm, frame: QuestionFrame, slots: list[Slot], tools: Tools, local: Tools | None
) -> Plan | None:
    """Fill the slots and register the verified facts. Returns a plan for the writer (only its language
    is used), or None when the question should go to the planner after all."""
    ctx.emit("plan", f"{frame.type}: " + "; ".join(f"{s.id}: {s.question}" for s in slots))
    for slot in slots:
        ctx.checklist.add(slot.id, slot.question, "planned")
    reader = load_reader(ctx.settings.reader_model, ctx.settings.reader_file) if frame.type in READER_TYPES else None
    if frame.type in READER_TYPES and reader is None:
        ctx.emit("warning", "No reader (install retriever[framework]); the model extracts the slots instead")
    if reader is not None:
        if frame.type == "bridge":  # the second question needs the first one's answer
            first, then = slots
            await fill_by_reader(ctx, reader, first, tools, local)
            if first.claim is None:
                ctx.checklist.clear()  # the planner makes its own plan
                return None  # without the middle fact, the planner handles the question as a whole
            if first.claim:
                answer = first.claim.claim.removeprefix(first.question).strip()
                then.question = then.question.replace("{X}", answer)
                ctx.checklist.update(then.id, text=then.question)
                then.queries = [then.question]
                await fill_by_reader(ctx, reader, then, tools, local)
        else:
            await asyncio.gather(*(fill_by_reader(ctx, reader, slot, tools, local) for slot in slots))
        for slot in slots:
            if slot.claim:
                _finding(ctx, slot)

    # One extraction call covers everything the reader did not fill (or every slot without a reader).
    open_slots = [slot for slot in slots if slot.claim is None and "{X}" not in slot.question]
    if open_slots:
        queries = list(dict.fromkeys(q for slot in open_slots for q in slot.queries))[:3]
        question = " ".join(slot.question for slot in open_slots)
        for slot in open_slots:  # one extraction step (F) covers them; it gets its own line
            ctx.checklist.update(slot.id, state="skipped", note="covered by one extraction step (F)")
        await run_questions(ctx, llm, tools, [PlannedQuestion(id="F", question=question, search_queries=queries)], local=local)
    return Plan(understanding=ctx.question, language=frame.language or "English", clarification_question="")
