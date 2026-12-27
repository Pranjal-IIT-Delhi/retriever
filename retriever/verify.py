"""Check every claim against the source text before it can be shown to the reader.

Two checks:

1. **The quote exists.** The quote the model copied must be found in the page text
   (fuzzy match, default >= 90/100 after normalising case, whitespace, quotes and dashes).
   The exact matching span of the *source* is kept, not the model's copy, so the
   highlight link points at real page text.
2. **The quote supports the claim.** Every number in the claim must appear in the quote (free,
   always on). Optionally, with `RETRIEVER_SUPPORT_CHECK=minicheck` the
   MiniCheck fact-checking model scores whether the passage entails the claim; with
   `RETRIEVER_SUPPORT_CHECK=llm` the language model judges it in one batched call.

With `RETRIEVER_EXTRACTION_CITATIONS=sentence` the model cites numbered sentences instead of
copying quotes, and code builds each quote from the cited sentences, so check 1 holds by
construction and fewer output tokens are spent. Check 2 then matters more.

Claims failing either check are dropped and counted in the run statistics.
"""

from __future__ import annotations

import asyncio
import bisect
import logging
import unicodedata
from functools import lru_cache

from rapidfuzz import fuzz

from .context import RunContext, domain_of
from .evidence import sentence_spans, table_sentence
from .models import Document, ExtractedClaim, Passage, SentenceClaim, SupportJudgement, VerifiedClaim

logger = logging.getLogger("retriever.verify")

_CHAR_MAP = {
    "‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'",
    "“": '"', "”": '"', "„": '"', "″": '"',
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "―": "-", "−": "-",
    " ": " ", "…": "...",
}


def normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Normalise text for matching and remember, for each output char, its index in the input.
    The "|" between table cells counts as a space: a quote of a table row matches with or without
    them ("13 Mohammad Nawaz Khokhar" in "| 13 | Mohammad Nawaz Khokhar |")."""
    out: list[str] = []
    index: list[int] = []
    previous_space = True
    for i, ch in enumerate(text):
        if ch.isspace() or ch == "|":
            if not previous_space:
                out.append(" ")
                index.append(i)
                previous_space = True
            continue
        mapped = _CHAR_MAP.get(ch) or unicodedata.normalize("NFKC", ch)
        for m in mapped.lower():
            out.append(m)
            index.append(i)
        previous_space = False
    while out and out[-1] == " ":
        out.pop()
        index.pop()
    return "".join(out), index


def _expand_to_words(text: str, start: int, end: int) -> tuple[int, int]:
    while start > 0 and text[start - 1].isalnum() and text[start].isalnum():
        start -= 1
    while end < len(text) and text[end - 1].isalnum() and text[end].isalnum():
        end += 1
    return start, end


def locate_quote(quote: str, text: str, threshold: float) -> tuple[int, int, float] | None:
    """Find `quote` in `text`. Returns (start, end, score) in `text` coordinates, or None."""
    needle, _ = normalize_with_map(quote)
    haystack, index = normalize_with_map(text)
    if not needle or not haystack:
        return None
    pos = haystack.find(needle)
    if pos != -1:
        start, end, score = pos, pos + len(needle), 100.0
    else:
        if len(needle) > len(haystack):
            return None
        alignment = fuzz.partial_ratio_alignment(needle, haystack, score_cutoff=threshold)
        if alignment is None or alignment.dest_end <= alignment.dest_start:
            return None
        start, end, score = alignment.dest_start, alignment.dest_end, alignment.score
    original_start = index[start]
    original_end = index[end - 1] + 1
    original_start, original_end = _expand_to_words(text, original_start, original_end)
    return original_start, original_end, score


def line_for_offset(doc: Document, offset: int) -> int | None:
    """Line number of a quote in a local text or Markdown file (its text is the file, unchanged)."""
    if doc.kind != "text" or not doc.url.startswith("file:"):
        return None
    return doc.text.count("\n", 0, offset) + 1


def page_for_offset(doc: Document, offset: int) -> int | None:
    if doc.kind != "pdf" or not doc.page_offsets:
        return None
    return bisect.bisect_right(doc.page_offsets, offset)  # 1-based page number


def check_quotes(
    ctx: RunContext,
    extracted: list[ExtractedClaim],
    passages: list[Passage],
    docs: dict[str, Document],
    subquestion_id: str,
) -> list[tuple[VerifiedClaim, str]]:
    """Return (claim, context passage text) pairs whose quotes were found in the source."""
    s = ctx.settings
    by_id = {p.id: p for p in passages}
    results: list[tuple[VerifiedClaim, str]] = []
    for item in extracted:
        quote = item.quote.strip().strip('"').strip()
        if len(quote.split()) < s.min_quote_words or not item.claim.strip():
            ctx.stats.claims_quote_not_found += 1
            continue
        candidates = [by_id[item.passage_id]] if item.passage_id in by_id else []
        candidates += [p for p in passages if p not in candidates]
        found = None
        for passage in candidates:
            hit = locate_quote(quote, passage.text, s.quote_match_threshold)
            if hit:
                found = (passage, passage.start + hit[0], passage.start + hit[1], hit[2])
                break
        if found is None:  # the quote may span two passages: try the whole page of the cited passage
            cited = by_id.get(item.passage_id)
            doc = docs.get(cited.url) if cited else None
            hit = locate_quote(quote, doc.text, s.quote_match_threshold) if doc else None
            if hit and cited:
                found = (cited, hit[0], hit[1], hit[2])
        if found is None:
            ctx.stats.claims_quote_not_found += 1
            continue
        passage, start, end, score = found
        results.append(_verified(item.claim, passage, docs[passage.url], start, end, score, subquestion_id))
    return results


def _verified(
    claim_text: str, passage: Passage, doc: Document, start: int, end: int, score: float, subquestion_id: str
) -> tuple[VerifiedClaim, str]:
    claim = VerifiedClaim(
        claim=claim_text.strip(),
        quote=" ".join(doc.text[start:end].split()),
        url=passage.url,
        title=passage.title or doc.title,
        dated=passage.dated,
        domain=domain_of(passage.url),
        page=page_for_offset(doc, start),
        line=line_for_offset(doc, start),
        start=start,
        subquestion_id=subquestion_id,
        quote_score=round(score, 1),
        row_sentence=table_sentence(doc.text, start, end),
        passage=_passage_around(passage, doc, start, end),
    )
    return claim, doc.text[max(0, start - 600) : end + 600]


def _passage_around(passage: Passage, doc: Document, start: int, end: int) -> str:
    """The cited passage's text; for a quote that runs past it (found in the whole page), the
    page text from the passage's start to the quote's end, so the quote is in it."""
    p_end = passage.start + len(passage.text)
    if passage.start <= start and end <= p_end and doc.text[passage.start:p_end] == passage.text:
        return passage.text
    return doc.text[min(start, passage.start) : max(end, p_end)]


def _sentence_refs(ids: list[str]) -> list[tuple[str, int]]:
    refs = []
    for raw in ids:
        cleaned = raw.strip().strip("[]").upper().replace("-", ".").replace(":", ".").replace("_", ".")
        pid, _, num = cleaned.partition(".")
        if pid and num.isdigit():
            refs.append((pid, int(num)))
    return refs


def claims_from_sentences(
    ctx: RunContext,
    extracted: list[SentenceClaim],
    passages: list[Passage],
    docs: dict[str, Document],
    subquestion_id: str,
) -> list[tuple[VerifiedClaim, str]]:
    """Build quotes from cited sentence ids. Up to 3 consecutive sentences of one passage form a quote."""
    by_id = {p.id: p for p in passages}
    results: list[tuple[VerifiedClaim, str]] = []
    for item in extracted:
        refs = _sentence_refs(item.sentences)
        passage = by_id.get(refs[0][0]) if refs else None
        if passage is None or not item.claim.strip():
            ctx.stats.claims_quote_not_found += 1
            continue
        spans = sentence_spans(passage.text)
        numbers = sorted({n for pid, n in refs if pid == passage.id and 1 <= n <= len(spans)})
        if not numbers:
            ctx.stats.claims_quote_not_found += 1
            continue
        first, last = numbers[0], numbers[-1]
        if last - first > 2:  # not one short run of sentences: keep the first one only
            last = first
        start = passage.start + spans[first - 1][0]
        end = passage.start + spans[last - 1][1]
        doc = docs[passage.url]
        if len(doc.text[start:end].split()) < ctx.settings.min_quote_words:
            ctx.stats.claims_quote_not_found += 1
            continue
        results.append(_verified(item.claim, passage, doc, start, end, 100.0, subquestion_id))
    return results


@lru_cache(maxsize=2)
def _minicheck(model_name: str):
    try:
        from minicheck.minicheck import MiniCheck
    except ImportError:
        return None
    try:
        return MiniCheck(model_name=model_name, cache_dir=None)
    except Exception as exc:
        logger.warning("MiniCheck model %s unavailable (%s); skipping support check", model_name, exc)
        return None


def minicheck_installed() -> bool:
    try:
        import minicheck.minicheck  # noqa: F401
    except ImportError:
        return False
    return True


SUPPORT_SYSTEM = """You check whether a source excerpt supports a claim.
For each item, answer supported=true only if the excerpt itself states the claim (no outside knowledge, no guessing).
A claim that adds numbers, dates, names or conclusions not present in the excerpt is NOT supported."""


async def check_support(ctx: RunContext, llm, pairs: list[tuple[VerifiedClaim, str]]) -> list[VerifiedClaim]:
    """Drop claims whose source does not support them. Returns the surviving claims."""
    mode = ctx.settings.support_check
    if mode == "auto":
        mode = "minicheck" if minicheck_installed() else "off"
    if mode == "off" or not pairs:
        return [c for c, _ in pairs]

    if mode == "minicheck":
        scorer = await asyncio.to_thread(_minicheck, ctx.settings.minicheck_model)
        if scorer is None:
            return [c for c, _ in pairs]
        _, probs, _, _ = await asyncio.to_thread(
            scorer.score, docs=[context for _, context in pairs], claims=[c.claim for c, _ in pairs]
        )
        scores = [float(p) for p in probs]
    else:  # llm
        lines = "\n\n".join(
            f"[{i}] CLAIM: {c.claim}\nEXCERPT: {context}" for i, (c, context) in enumerate(pairs)
        )
        judgement = await llm.structured(
            ctx,
            system=SUPPORT_SYSTEM,
            user=f"{lines}\n\nReturn one item per claim, using the number in brackets as claim_id.",
            schema=SupportJudgement,
            max_tokens=60 + 25 * len(pairs),
            light=True,
        )
        verdicts = {item.claim_id.strip("[] "): item.supported for item in judgement.items}
        scores = [1.0 if verdicts.get(str(i), False) else 0.0 for i in range(len(pairs))]

    kept: list[VerifiedClaim] = []
    for (claim, _), score in zip(pairs, scores):
        claim.support_score = round(score, 3)
        if score >= ctx.settings.support_threshold:
            kept.append(claim)
        else:
            ctx.stats.claims_unsupported += 1
    return kept
