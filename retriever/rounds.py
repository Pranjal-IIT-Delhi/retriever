"""Rounds mode: discovery is code, and the model is called once a round (ROADMAP, Design and Phase 7).

    round 1: code searches the question as written, and the free engines its keyword query too
             (keyword_query), picks pages, reads them and selects passages
    later rounds: each follow-up the same way, but choosing its passages from the pages earlier
             rounds read as well as its own (`rerank_earlier_pages`), and reading again a page that
             failed before if its search returns it (`retry_failed_pages`, fetch.forget_failures)
    each round: ONE model call gets the question, the new passages (P ids), and the answer so far
             with the facts it cites (C ids). In one reply it cites the facts it relies on, writes
             or extends the answer citing them, states what the question takes for granted, and
             asks follow-up questions. With `round_citations` sentence (the default) each passage's
             sentences are numbered ({3}) and a fact lists 1 to 3 of them (P2.3); with quote it copies the
             words (passage id and quote), which costs more output tokens
    code:    keeps a fact only when the sentences it cites were shown (the quote is then the page's
             own sentences), or when its quote is in the passage it names (grounding.quote_found:
             whitespace, quote marks and layout markers normalised, nothing else), registers it as
             a verified fact, and drops answer items that cite no kept fact. Follow-ups go through
             discovery into the next round, until there are none, nothing new is found, or the
             round limit (`max_rounds`) or the model budget is reached.

The answer of the last round that kept a statement is the answer. It is then checked as in plan
mode (grounding.check_answer: calculations, the quote check, HHEM marks), and the question's
assumption is judged by HHEM against every passage shown (trust.check_assumption; a table row as
its row sentence). An assumption without enough independent sites still means no answer.

The statement-to-passage benchmark (evals/statement_bench.py, 2026-12-15) fell short of its accept
rule, so a fact cites sentences or a quote, never a whole passage.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from .context import BudgetExceeded, RunContext
from .evidence import (
    PassageScores,
    passage_body,
    passage_key,
    select_passages,
    sentence_spans,
    shown_text,
    source_label,
    warm_soon,
)
from .fetch import forget_failures
from .grounding import quote_found, statements
from .local import is_file_url
from .models import (
    AnswerDraft,
    Conflict,
    Document,
    Finding,
    Passage,
    RoundFact,
    RoundReply,
    RoundSentenceFact,
    RoundSentenceReply,
    SiteRef,
    VerifiedClaim,
)
from .pages import mark_used, read_pages
from .prompts import (
    BLOCKED_SITES,
    ROUND_CARRIED,
    ROUND_CONFLICTS_STEP,
    ROUND_FILES_ONLY,
    ROUND_QUOTE_FACTS,
    ROUND_SENTENCE_FACTS,
    ROUND_SYSTEM,
    ROUND_USER,
)
from .search import choose_pages, code_queries, query_key
from .verify import _sentence_refs, _verified, locate_quote
from .writer import sanitize

logger = logging.getLogger("retriever.rounds")

NOTHING_YET = "(none yet)"


@dataclass
class Shown:
    """The passages shown to the model in a run, with their pages and the research step of each."""

    passages: dict[str, Passage] = field(default_factory=dict)  # P id -> passage
    docs: dict[str, Document] = field(default_factory=dict)  # url -> page
    unit: dict[str, str] = field(default_factory=dict)  # P id -> research step (R1, R2.1, ...)
    # every page or file read, by kind ("pages", "files"): `read` holds earlier rounds', `reading`
    # this round's until the round ends (end_round), so parallel follow-ups see the same earlier set
    read: dict[str, dict[str, Document]] = field(default_factory=dict)
    reading: dict[str, dict[str, Document]] = field(default_factory=dict)
    # the web pages that blocked us (blocked, or skipped because their site blocked earlier pages):
    # S id -> site; ids run on through the run, and every round lists them all again
    sites: dict[str, SiteRef] = field(default_factory=dict)
    site_ids: int = 0  # S ids given out so far (a site read in a later round leaves the list, not its id)
    earlier_turns: bool = False  # `read` starts with the pages earlier turns of a conversation read
    fresh: dict[str, dict[str, Document]] = field(default_factory=dict)  # the pages this run read, by kind

    def end_round(self) -> None:
        for what, docs in self.reading.items():
            self.read.setdefault(what, {}).update(docs)
            self.fresh.setdefault(what, {}).update(docs)
        self.reading = {}

    def keys(self) -> set[tuple[str, int]]:
        return {passage_key(p) for p in self.passages.values()}


@dataclass
class RoundsResult:
    draft: AnswerDraft | None
    assumption: str  # what the question takes for granted, as the model last stated it ("" for none)
    shown: Shown
    dropped: int = 0  # items of the answer that cited no fact whose quote was found
    rounds: int = 0
    more_sites: list[SiteRef] = field(default_factory=list)  # sites the last reply pointed the reader to
    remarks: list[str] = field(default_factory=list)  # the model's notes about the sources, with the answer kept
    conflicts: list[Conflict] = field(default_factory=list)  # cross_check: where the files and the web disagree


# --- discovery: code only ------------------------------------------------------------------------


def keyword_queries(ctx: RunContext, question: str) -> list[str]:
    """The question without its question words, as a second search (`keyword_query`). With "scraping"
    only the free engines are sent it: on 172 held-out questions (Yandex, 2026-12-19) the two queries
    found a page known to hold the answer for 8 questions the question alone missed, 1 the other way;
    the search APIs, which charge a search, find it with the question alone almost every time."""
    mode = ctx.settings.keyword_query
    extra = code_queries(question) if mode != "off" else []
    ctx.extras.setdefault("keyword_searches", set()).update(query_key(q) for q in extra)
    if extra and mode == "scraping":
        ctx.extras.setdefault("scraping_only_queries", set()).update(query_key(q) for q in extra)
    return extra


async def discover(ctx: RunContext, tools, unit: str, question: str, shown: Shown, local=None,
                   follow_up: bool = False) -> tuple[Finding, list[Passage]]:
    """Search the question as written, read the best pages and select the
    passages not shown before. With the user's folders, they are read first. The question itself
    goes to the web only when the files give nothing; a follow-up question goes to the web as
    well, after the files: the model asked it because what it was shown did not answer, and code
    cannot tell whether the files' new passages do (plan mode searches the web for what its
    extraction found missing). Never with the sources set to local only; with `file_privacy`
    strict, web searches carry no word seen in the files (privacy.py). With `cross_check`, files that gave
    passages are checked against the web: the question as written is searched there too, also with
    the sources set to local (the web pages then only check the files)."""
    queries = [question, *keyword_queries(ctx, question)]
    finding = Finding(subquestion_id=unit, question=question, queries=queries)
    ctx.checklist.update(unit, state="searching", searches=list(queries))
    files: list[Passage] = []
    if local is not None:
        files = await _passages(ctx, local, unit, question, queries, shown, finding, "files", follow_up)
        checking = bool(files) and ctx.settings.cross_check
        if ((files and not follow_up) or ctx.settings.sources == "local") and not checking:
            return finding, files
        queries = ctx.web_queries(queries)
        if not queries:
            if not files:
                finding.note = "not in your files; a web search would have carried words from them"
            return finding, files
        status, note = finding.status, finding.note
        web = await _passages(ctx, tools, unit, question, queries, shown, finding, "pages", follow_up)
        if files and not web:  # the files answered with passages; the web adding none is no failure
            finding.status, finding.note = status, note
        return finding, files + web
    return finding, await _passages(ctx, tools, unit, question, queries, shown, finding, "pages", follow_up)


async def _passages(ctx, tools, unit: str, question: str, queries: list[str], shown: Shown, finding: Finding,
                    what: str, follow_up: bool = False) -> list[Passage]:
    """Search, read and select. A follow-up also chooses from the pages earlier rounds read
    (`rerank_earlier_pages`), ranked against the follow-up question: round 1 often reads the page that
    answers a follow-up (a multi-hop question's second hop, a comparison's other side) without
    choosing the passage, which the first question's wording ranks low."""
    s = ctx.settings
    warm_soon(s)  # models and extraction processes get ready while the search runs
    hit_lists = await asyncio.gather(*(tools.search(ctx, q) for q in queries))
    focus = " ".join([question, *queries])
    model_query = question if s.rerank_query == "question" else focus
    hits = await choose_pages(ctx, model_query, list(hit_lists))
    earlier = (dict(shown.read.get(what, {})) if (follow_up or shown.earlier_turns) and s.rerank_earlier_pages
               else {})
    if not hits and not earlier:
        finding.status, finding.note = "no_pages", "search returned nothing" if what == "pages" else "no matching files"
        return []
    scores = PassageScores(focus, model_query, s, ctx=ctx)  # passages scored as each page arrives
    try:
        return await _read_and_select(ctx, tools, unit, question, focus, model_query, hits, earlier, shown, finding,
                                      what, scores)
    finally:
        scores.close()


async def _read_and_select(ctx, tools, unit: str, question: str, focus: str, model_query: str, hits, earlier: dict,
                           shown: Shown, finding: Finding, what: str, scores: PassageScores) -> list[Passage]:
    s = ctx.settings
    docs: dict[str, Document] = {}
    if hits:
        reading = await read_pages(ctx, tools, hits, grid=unit, title=question, on_page=scores.add)
        docs = {d.url: d for d in reading.docs}
        if what == "pages":
            note_sites(shown, hits, reading.states, docs)
        finding.pages_read += [u for u in docs if u not in finding.pages_read]
        shown.reading.setdefault(what, {}).update(docs)
        ctx.emit("read", f"{unit}: read {len(docs)} of {len(hits)} {what}")
    pool = {**earlier, **docs}  # this round's copy of a page read again wins
    if not pool:
        finding.status, finding.note = "no_pages", f"no {what[:-1]} could be read"
        return []
    ctx.checklist.update(unit, state="reading")
    with ctx.timed("passages", pages=len(pool), earlier_pages=len(pool) - len(docs)) as t:
        passages = await select_passages(focus, list(pool.values()), s, exclude=shown.keys(), rerank_query=model_query,
                                         scores=scores)
        t["passages"] = len(passages)
        t["scored_early"], t["scored_late"] = scores.counts["early"], scores.counts["late"]
    if not passages:
        finding.status, finding.note = "no_evidence", f"{what} had no new relevant passages"
        return []
    mark_used(ctx, unit, {p.url for p in passages})
    for p in passages:  # ids run on through the whole run, so a later round never reuses one
        p.id = f"P{len(shown.passages) + 1}"
        shown.passages[p.id] = p
        shown.unit[p.id] = unit
        shown.docs.setdefault(p.url, pool[p.url])
    return passages


BLOCKED = ("blocked", "skipped")  # read_pages states of a page that blocked us ("skipped": its site did earlier)


def note_sites(shown: Shown, hits, states: dict[str, str], docs: dict[str, Document]) -> None:
    """Give each page that blocked us an S id, once a run; one read after all leaves the list."""
    listed = {site.url: sid for sid, site in shown.sites.items()}
    for hit in hits:
        if hit.url in docs:
            shown.sites.pop(listed.pop(hit.url, ""), None)
            continue
        if hit.url in listed or states.get(hit.url, "") not in BLOCKED:
            continue
        shown.site_ids += 1
        sid = f"S{shown.site_ids}"
        shown.sites[sid] = SiteRef(url=hit.url, title=" ".join((hit.title or "").split()), blocked=True)
        listed[hit.url] = sid


def sites_text(shown: Shown) -> str:
    """The sites that blocked us so far, one short line each; "" when none did."""
    from .context import domain_of

    lines = []
    for sid, site in shown.sites.items():
        title = site.title if len(site.title) <= 60 else site.title[:57].rsplit(" ", 1)[0] + "..."
        lines.append(f"{sid} {title} ({domain_of(site.url)})")
    return "\n".join(lines)


def round_user(question: str, draft: str, facts: str, sites: str, passages: str) -> str:
    """One round's user message; the blocked-sites section only when a site blocked us."""
    blocked = BLOCKED_SITES.format(sites=sites) if sites else ""
    return ROUND_USER.format(question=question, draft=draft, facts=facts, blocked_sites=blocked, passages=passages)


def more_sites(ids: list[str], shown: Shown) -> list[SiteRef]:
    """The listed sites the reply points to, at most 2, in its order."""
    out = []
    for raw in ids:
        site = shown.sites.get(raw.strip().strip("[]").upper())
        if site is not None and site not in out:
            out.append(site)
    return out[:2]


# --- the model's reply, checked by code ----------------------------------------------------------


def verified_already(fact: RoundFact | RoundSentenceFact, known: set[str]) -> str:
    """The id of the verified fact this one names where a passage or sentence id belongs (the first, when
    it names only such facts), else ""."""
    named = fact.sentences if isinstance(fact, RoundSentenceFact) else [fact.passage_id]
    ids = [n.strip().strip("[]").upper() for n in named]
    return ids[0] if ids and all(i in known for i in ids) else ""


def keep_facts(ctx: RunContext, facts: list[RoundFact] | list[RoundSentenceFact], shown: Shown,
               findings: dict[str, Finding]) -> dict[str, str]:
    """Register each fact whose quote is in the passage it names, or that cites sentences shown;
    returns F id -> verified fact id (C1, ...). A fact naming a passage not shown, quoting words that
    are not in its passage, or citing no sentence shown is not kept. That is the only reason a fact
    fails. A fact that names one already verified (C1, ..., shown under FACTS ALREADY VERIFIED) instead
    of a passage is that fact: gpt-oss-120b did so in 2 of 5 replies to a follow-up (2026-12-27), and
    what it answered from those facts was lost."""
    kept: dict[str, str] = {}
    known = set(ctx.claims)
    for fact in facts:
        earlier = verified_already(fact, known)
        if earlier:
            kept[fact.id.strip().strip("[]").upper()] = earlier
            continue
        ctx.stats.claims_extracted += 1
        if isinstance(fact, RoundSentenceFact):
            pid, quote = cited_sentences(fact, shown)
            passage = shown.passages.get(pid)
            if passage is None:
                ctx.stats.claims_quote_not_found += 1
                logger.info("fact %s: no shown sentence in %s", fact.id, fact.sentences)
                continue
        else:
            pid = fact.passage_id.strip().strip("[]").upper()
            passage = shown.passages.get(pid)
            quote = " ".join(fact.quote.split()).strip().strip('"“”').strip()
            if passage is None or not quote_found(quote, passage.text):
                ctx.stats.claims_quote_not_found += 1
                logger.info("fact %s: quote not in %s: %r", fact.id, pid, quote[:80])
                continue
        claim = _claim(quote, passage, shown.docs.get(passage.url), shown.unit[pid])
        registered = ctx.add_claim(claim)
        kept[fact.id.strip().strip("[]").upper()] = registered.id
        finding = findings.get(shown.unit[pid])
        if finding is not None and registered.id not in finding.claim_ids:
            finding.claim_ids.append(registered.id)
    ctx.stats.claims_verified = len(ctx.claims) - ctx.stats.facts_carried
    return kept


def keep_conflicts(named: list, kept: dict[str, str], ctx: RunContext, earlier: list[Conflict]) -> list[Conflict]:
    """The pairs the model says disagree, kept only when both facts were verified (their quotes found)
    and one is from the user's files and the other from a web page; earlier rounds' pairs stay."""
    out = list(earlier)
    for pair in named:
        ids = []
        for raw in (pair.file_fact, pair.web_fact):
            fid = raw.strip().strip("[]").upper()
            ids.append(kept.get(fid) or (fid if fid in ctx.claims else ""))
        file_id, web_id = ids
        if not file_id or not web_id:
            continue
        if is_file_url(ctx.claims[web_id].url) and not is_file_url(ctx.claims[file_id].url):
            file_id, web_id = web_id, file_id  # named the other way round
        if not is_file_url(ctx.claims[file_id].url) or is_file_url(ctx.claims[web_id].url):
            continue
        if not any(c.file_claim == file_id and c.web_claim == web_id for c in out):
            out.append(Conflict(file_claim=file_id, web_claim=web_id, about=" ".join(pair.about.split())))
    return out


def cited_sentences(fact: RoundSentenceFact, shown: Shown) -> tuple[str, str]:
    """(P id, the passage's own words) for a fact citing sentence ids: the sentences of the first
    passage it cites, as one run of up to 3 (a wider spread keeps its first sentence, as in plan mode,
    verify.claims_from_sentences). ("", "") when it cites no sentence shown."""
    refs = _sentence_refs(fact.sentences)
    passage = shown.passages.get(refs[0][0]) if refs else None
    if passage is None:
        return "", ""
    spans = sentence_spans(passage.text)
    numbers = sorted({n for pid, n in refs if pid == passage.id and 1 <= n <= len(spans)})
    if not numbers:
        return "", ""
    first, last = numbers[0], numbers[-1]
    if last - first > 2:
        last = first
    return passage.id, passage.text[spans[first - 1][0]:spans[last - 1][1]]


def numbered_text(p: Passage) -> str:
    """The passage with each sentence's number before it ({3}, cited as P2.3), keeping its line breaks,
    so a table keeps one row a line. Curly brackets, since square ones are often a page's own footnote
    marks ([3]: in 30% of the saved round-1 passages, curly in 0.3%); the number alone, without the
    passage id, adds about half the input tokens ([P2.3] added 463 a question on the 48 saved
    round-1 prompts of evals/round_inputs/old, {3} 255, counted with gpt-oss's tokenizer)."""
    out, at = [], 0
    for i, (a, b) in enumerate(sentence_spans(p.text), 1):
        out.append(p.text[at:a] + f"{{{i}}} " + p.text[a:b])
        at = b
    return "".join(out) + p.text[at:]


def _claim(quote: str, passage: Passage, doc: Document | None, unit: str) -> VerifiedClaim:
    """The verified fact of a quote found in its passage: the page's own words when they can be
    placed exactly (for the highlight link, page and row sentence), else the quote as copied."""
    hit = locate_quote(quote, passage.text, 100.0)
    if hit and doc is not None and doc.text[passage.start:passage.start + len(passage.text)] == passage.text:
        start, end = passage.start + hit[0], passage.start + hit[1]
        claim, _ = _verified(quote, passage, doc, start, end, 100.0, unit)
        claim.claim = claim.quote
        return claim
    from .context import domain_of

    return VerifiedClaim(claim=quote, quote=quote, url=passage.url, title=passage.title, dated=passage.dated,
                         domain=domain_of(passage.url),
                         subquestion_id=unit, passage=passage.text)


def _items(draft: AnswerDraft):
    yield draft.tldr
    yield from draft.key_points
    yield from draft.numbers
    if draft.table:
        yield from draft.table.rows
    for block in (draft.steps, draft.caveats, draft.details):
        yield from block
    if draft.tradeoffs:
        yield from draft.tradeoffs.pros
        yield from draft.tradeoffs.cons
    if draft.example:
        yield draft.example
    yield from draft.glossary


def cite_verified(draft: AnswerDraft, kept: dict[str, str], valid: set[str]) -> tuple[AnswerDraft, int]:
    """The answer with each F id replaced by its verified fact's id; items left citing no verified
    fact are dropped (writer.sanitize). Returns the answer and how many items were dropped."""
    for item in _items(draft):
        item.claims = [kept.get(c.strip().strip("[]").upper(), c) for c in item.claims]
        item.support, item.support_score = "", None  # the answer check sets these
    dropped = sum(1 for item in _items(draft)
                  if item.claims and not any(c.strip().strip("[]").upper() in valid for c in item.claims))
    return sanitize(draft, valid), dropped


# --- the loop ------------------------------------------------------------------------------------


def draft_text(draft: AnswerDraft | None) -> str:
    if draft is None:
        return NOTHING_YET
    return draft.model_dump_json(exclude_defaults=True, exclude={"sections"})


def facts_text(ctx: RunContext) -> str:
    if not ctx.claims:
        return NOTHING_YET
    return "\n".join(f"{c.id} [{'; '.join(x for x in (c.domain, c.dated) if x)}]: “{c.quote}”" for c in ctx.claims.values())


def passages_text(passages: list[Passage], sentences: bool = False) -> str:
    return "\n\n".join(f"[{p.id}] {source_label(p)}\n{shown_text(p, numbered_text(p) if sentences else '')}"
                       for p in passages)


async def run_rounds(ctx: RunContext, llm, tools, local=None,
                     earlier_pages: dict[str, dict[str, Document]] | None = None) -> RoundsResult:
    """`earlier_pages`, in a follow-up question of a conversation: the pages its earlier turns read
    (conversation.py), by kind; round 1 chooses passages from them as well as from its own pages."""
    s = ctx.settings
    shown = Shown()
    if earlier_pages:
        shown.read = {kind: dict(docs) for kind, docs in earlier_pages.items()}
        shown.earlier_turns = True
    result = RoundsResult(draft=None, assumption="", shown=shown)
    by_sentence = s.round_citations == "sentence"
    system = ROUND_SYSTEM.format(
        today=ctx.today, max_followups=s.max_followups_per_round,
        sentence_note=", each sentence numbered {1}, {2}, ...: sentence 3 of P2 is P2.3" if by_sentence else "",
        facts_step=ROUND_SENTENCE_FACTS if by_sentence else ROUND_QUOTE_FACTS)
    checking = local is not None and s.cross_check
    files_only = local is not None and s.sources == "local"
    if checking:
        system += ROUND_CONFLICTS_STEP + (ROUND_FILES_ONLY if files_only else "")
    if ctx.stats.facts_carried:
        system += ROUND_CARRIED
    steps = [("R1", ctx.question)]
    for n in range(1, s.max_rounds + 1):
        for unit, question in steps:
            ctx.checklist.add(unit, question, "planned" if n == 1 else "follow-up")
        if n > 1:
            forget_failures(ctx)  # a page that failed before is read again if this round's search returns it
        found = await asyncio.gather(*(discover(ctx, tools, unit, q, shown, local, follow_up=n > 1)
                                       for unit, q in steps))
        shown.end_round()
        findings = {f.subquestion_id: f for f, _ in found}
        new = [p for _, passages in found for p in passages]
        if not new:  # nothing new to read: another round could only repeat the last
            _finish(ctx, findings)
            break
        ctx.emit("stage", f"Round {n}: writing from {len(new)} passages")
        try:
            reply = await llm.structured(
                ctx,
                system=system,
                user=round_user(ctx.question, draft_text(result.draft), facts_text(ctx), sites_text(shown),
                                passages_text(new, by_sentence)),
                schema=RoundSentenceReply if by_sentence else RoundReply,
                max_tokens=3000,
                reserved=n == 1,  # the first round writes the answer; later ones stop at the research share
            )
        except BudgetExceeded as exc:
            ctx.emit("warning", f"Round {n} not run: {exc}")
            _finish(ctx, findings)
            break
        except Exception as exc:  # keep what earlier rounds verified
            logger.warning("round %d failed: %s", n, exc)
            ctx.emit("error", f"round {n} failed: {exc}")
            for finding in findings.values():
                finding.status, finding.note = "error", f"{type(exc).__name__}: {exc}"
            _finish(ctx, findings)
            break
        result.rounds = n
        ctx.stats.review_rounds = n - 1
        kept = keep_facts(ctx, reply.facts, shown, findings)
        how = "cite sentences shown" if by_sentence else "quotes found in their passages"
        ctx.emit("verified", f"Round {n}: {len(kept)} of {len(reply.facts)} {how}")
        usable = set(ctx.claims)
        if files_only:  # web pages only checked the files: their facts never enter the answer
            usable = {c for c in usable if is_file_url(ctx.claims[c].url)}
        draft, dropped = cite_verified(reply.answer, {f: c for f, c in kept.items() if c in usable}, usable)
        if checking:
            result.conflicts = keep_conflicts(reply.conflicts, kept, ctx, result.conflicts)
        remarks = list(dict.fromkeys(r.strip() for r in reply.remarks if r.strip()))
        if statements(draft):  # an answer that kept a statement replaces the last one, with its remarks
            result.draft, result.dropped, result.remarks = draft, dropped, remarks
        elif result.draft is None:
            result.remarks = remarks
        if reply.assumption.strip():
            result.assumption = reply.assumption.strip()
        result.more_sites = more_sites(reply.more_sites, shown)
        _finish(ctx, findings)
        follow_ups = list(dict.fromkeys(q.strip() for q in reply.follow_ups if q.strip()))[: s.max_followups_per_round]
        if not follow_ups:
            break
        if n == s.max_rounds:
            ctx.emit("stage", f"Round limit ({s.max_rounds}) reached; not researched: {'; '.join(follow_ups)}")
            break
        steps = [(f"R{n + 1}.{i}", q) for i, q in enumerate(follow_ups, 1)]
    return result


async def search_only(ctx: RunContext, tools, local=None) -> list[Passage]:
    """Search only (`mock_llm`): round 1's discovery and extraction (code's queries, search, pages
    read, passages selected), and no model call; returns the passages, best first."""
    ctx.checklist.add("R1", ctx.question, "planned")
    finding, passages = await discover(ctx, tools, "R1", ctx.question, Shown(), local)
    if passages:
        finding.note = f"{len(passages)} passage{'s' * (len(passages) != 1)} found, no model called"
    ctx.findings["R1"] = finding
    state = "done" if passages else ("error" if finding.status == "error" else "nothing")
    ctx.checklist.update("R1", state=state, searches=list(finding.queries), pages=len(finding.pages_read),
                         note=finding.note)
    return passages


def _finish(ctx: RunContext, findings: dict[str, Finding]) -> None:
    for unit, finding in findings.items():
        if finding.status == "answered" and not finding.claim_ids:
            finding.status = "no_verified_claims"
            finding.note = finding.note or "no quote from these passages was used"
        ctx.findings[unit] = finding
        ctx.checklist.finish_research(finding)


def passage_claims(shown: Shown) -> list[VerifiedClaim]:
    """Every passage shown, as HHEM reads it for the assumption check (a table row as its row sentence)."""
    out = []
    for p in shown.passages.values():
        doc = shown.docs.get(p.url)
        body, rows = passage_body(doc.text, p) if doc is not None else (p.text, False)
        out.append(VerifiedClaim(claim=body, quote=body, url=p.url, title=p.title, row_sentence=body if rows else ""))
    return out


__all__ = ["RoundsResult", "Shown", "cite_verified", "discover", "keep_facts", "more_sites", "note_sites",
           "passage_claims", "round_user", "run_rounds", "search_only", "sites_text"]
