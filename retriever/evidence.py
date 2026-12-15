"""Turn fetched pages into a small set of the most relevant passages.

1. Split every page into passages of roughly `PASSAGE_WORDS` words, along line and
   sentence boundaries. Each passage remembers where it sits in its page.
2. Rank all passages with BM25 (keyword relevance) and keep the best `BM25_CANDIDATES`.
3. Re-score those with a cross-encoder reranker: an ONNX model (rerank=onnx,
   retriever/cross_encoder.py) or sentence-transformers when that extra is installed.
4. Keep the top `PASSAGES_PER_SUBQUESTION`, at most `MAX_PASSAGES_PER_SOURCE` from one page,
   skipping near-duplicates.

All of this runs locally and costs no model tokens: only the final passages are shown
to the language model. Passages the model has already read in this run can be excluded,
so follow-up research spends tokens only on new text.
"""

from __future__ import annotations

import asyncio
import logging
import re
from functools import lru_cache

from rapidfuzz import fuzz

from .config import Settings
from .cross_encoder import load_cross_encoder
from .models import Document, Passage
from .semantic import fuse, load_embedder

logger = logging.getLogger("retriever.evidence")

_LINE_RE = re.compile(r"[^\n]+")
_SENTENCE_RE = re.compile(r"[^.!?\n]+(?:[.!?]+|$)")
# A sentence ends at . ! or ? followed by a space or the end (so "3.2" and "U.S" stay whole), or at
# the end of a line (so headings, list items and table rows without a full stop are sentences too).
_SENTENCE_SPLIT_RE = re.compile(r"(?:[^.!?\n]|[.!?]+(?=[^\s.!?\"'”’)\]]))+(?:[.!?]+[\"'”’)\]]*|(?=\n)|\Z)")


def passage_key(p: Passage) -> tuple[str, int]:
    return (p.url, p.start)


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """(start, end) of each sentence in `text`, without surrounding spaces."""
    spans = []
    for m in _SENTENCE_SPLIT_RE.finditer(text):
        chunk = m.group()
        if not chunk.strip():
            continue
        start = m.start() + (len(chunk) - len(chunk.lstrip()))
        end = m.end() - (len(chunk) - len(chunk.rstrip()))
        spans.append((start, end))
    return spans


def numbered_sentences(p: Passage) -> str:
    """Passage text with each sentence prefixed by its id, e.g. [P2.3]."""
    return " ".join(f"[{p.id}.{i}] {p.text[a:b]}" for i, (a, b) in enumerate(sentence_spans(p.text), 1))


def _segments(text: str, max_words: int) -> list[tuple[int, int]]:
    """(start, end) spans of lines, with over-long lines split into sentences."""
    spans: list[tuple[int, int]] = []
    for line in _LINE_RE.finditer(text):
        if not line.group().strip():
            continue
        if len(line.group().split()) <= max_words:
            spans.append((line.start(), line.end()))
            continue
        for sentence in _SENTENCE_RE.finditer(line.group()):
            if sentence.group().strip():
                spans.append((line.start() + sentence.start(), line.start() + sentence.end()))
    return spans


MIN_PASSAGE_WORDS = 8


def split_passages(doc: Document, target_words: int, headers: bool = True) -> list[Passage]:
    """Passages of about `target_words`. No text is dropped: a short piece (a heading, a one-line
    fact such as "Total: 184,000 euros.") joins the next passage, or the previous one at the end.
    With `headers`, a passage that starts inside a table or list carries its heading and header row
    as `context` (a table row alone, "| 13 | Mohammad Nawaz Khokhar | 1993 |", says nothing of what
    the numbers are)."""
    passages: list[Passage] = []
    group: list[tuple[int, int]] = []
    words = 0

    def passage(start: int, end: int) -> Passage:
        raw = doc.text[start:end]
        return Passage(url=doc.url, title=doc.title, text=raw.strip(), start=start + _lstrip_len(raw))

    def flush() -> None:
        nonlocal group, words
        if group:
            passages.append(passage(group[0][0], group[-1][1]))
        group, words = [], 0

    for span in _segments(doc.text, max_words=target_words * 2):
        n = len(doc.text[span[0] : span[1]].split())
        if group and words >= MIN_PASSAGE_WORDS and words + n > target_words * 1.5:
            flush()
        group.append(span)
        words += n
        if words >= target_words:
            flush()
    if group and words < MIN_PASSAGE_WORDS and passages:  # a short end joins the passage before it
        passages[-1] = passage(passages[-1].start, group[-1][1])
        group = []
    flush()
    if headers:
        for p in passages:
            p.context = block_context(doc.text, p.start)
    return passages


_LIST_MARKERS = ("- ", "* ", "• ")
MAX_HEADING_WORDS = 12


def _line_kind(line: str) -> str:
    line = line.lstrip()
    if line.startswith("|"):
        return "table"
    return "list" if line.startswith(_LIST_MARKERS) else ""


def _is_separator(line: str) -> bool:
    return bool(line.strip()) and not line.strip().strip("|-: ")


def block_context(text: str, start: int) -> str:
    """The heading above, and for a table the header row of, the table or list that the text at
    `start` sits inside; "" when it is not inside one or starts at the block's first line (so the
    passage already shows the header). Structure only: trafilatura writes tables as "| a | b |" rows
    with a "|---|" row under the header, and list items as "- item"."""
    lines: list[tuple[int, str]] = []
    offset = 0
    for line in text.split("\n"):
        lines.append((offset, line))
        offset += len(line) + 1
    at = max(i for i, (o, _) in enumerate(lines) if o <= start)
    kind = _line_kind(lines[at][1])
    if not kind:
        return ""
    first = at
    while first > 0 and _line_kind(lines[first - 1][1]) == kind:
        first -= 1
    if first == at:
        return ""
    parts = []
    before = [line.strip() for _, line in lines[max(0, first - 3) : first] if line.strip()]
    heading = next((b for b in reversed(before)
                    if len(b.split()) <= MAX_HEADING_WORDS and not b.endswith((".", ":", ";", ","))), "")
    if heading:
        parts.append(heading)
    if kind == "table" and first + 1 < len(lines) and _is_separator(lines[first + 1][1]) and first + 1 < at:
        parts.append(lines[first][1].strip())
    return "; ".join(parts)


def passage_text(p: Passage) -> str:
    """What the rankers read: the passage with its table or list context in front."""
    return f"{p.context}\n{p.text}" if p.context else p.text


def source_label(p: Passage) -> str:
    """How a passage is introduced to the extractor: its page, and its table or list context."""
    return f"(from {p.title or p.url}; {p.context})" if p.context else f"(from {p.title or p.url})"


def _lstrip_len(s: str) -> int:
    return len(s) - len(s.lstrip())


def bm25_rank(query: str, passages: list[Passage], k: int) -> list[Passage]:
    if not passages:
        return []
    import bm25s

    logging.getLogger("bm25s").setLevel(logging.WARNING)  # bm25s sets its own logger to DEBUG on import
    stemmer = _stemmer()
    corpus = bm25s.tokenize([passage_text(p) for p in passages], stopwords="en", stemmer=stemmer, show_progress=False)
    retriever = bm25s.BM25()
    retriever.index(corpus, show_progress=False)
    query_tokens = bm25s.tokenize([query], stopwords="en", stemmer=stemmer, show_progress=False)
    k = min(k, len(passages))
    try:
        indices, scores = retriever.retrieve(query_tokens, k=k, show_progress=False)
    except Exception as exc:  # e.g. a query made only of stopwords
        logger.info("bm25 retrieval failed (%s); keeping page order", exc)
        return passages[:k]
    ranked = []
    for idx, score in zip(indices[0], scores[0]):
        passage = passages[int(idx)].model_copy()
        passage.score = float(score)
        ranked.append(passage)
    return ranked


def meaning_rank(query: str, passages: list[Passage], k: int, embedder) -> list[Passage]:
    """Passages closest in meaning to the query (cosine of static embeddings), best first."""
    if not passages:
        return []
    vectors = embedder.encode([passage_text(p) for p in passages])
    similarities = vectors @ embedder.encode([query])[0]
    return [passages[int(i)] for i in similarities.argsort()[::-1][:k]]


def hybrid_rank(query: str, passages: list[Passage], settings: Settings) -> list[Passage]:
    """BM25 candidates, fused with candidates by meaning when the embedding model is available.

    BM25 alone misses a passage that answers in other words ("span" for "wingspan")."""
    k = settings.bm25_candidates
    by_words = bm25_rank(query, passages, k)
    embedder = load_embedder(settings.embedding_model)
    if embedder is None or len(passages) <= 1:
        return by_words
    by_meaning = meaning_rank(query, passages, k, embedder)
    copies = {passage_key(p): p for p in by_words}  # carry the BM25 score where there is one
    keys = fuse([passage_key(p) for p in by_words], [passage_key(p) for p in by_meaning])  # up to 2k
    originals = {passage_key(p): p for p in passages}
    return [copies.get(key) or originals[key] for key in keys]


@lru_cache(maxsize=1)
def _stemmer():
    try:
        import Stemmer

        return Stemmer.Stemmer("english")
    except ImportError:
        return None


@lru_cache(maxsize=2)
def _cross_encoder(model_name: str):
    try:
        from sentence_transformers import CrossEncoder
    except ImportError:
        return None
    try:
        return CrossEncoder(model_name)
    except Exception as exc:  # model download blocked, no disk, ...
        logger.warning("reranker %s unavailable (%s); using BM25 order", model_name, exc)
        return None


async def rerank(query: str, passages: list[Passage], settings: Settings) -> list[Passage]:
    s = settings
    if s.rerank == "off" or len(passages) < 2:
        return passages
    if s.rerank == "onnx":
        model = await asyncio.to_thread(load_cross_encoder, s.rerank_onnx_model, s.rerank_onnx_file, s.rerank_onnx_tokenizer)
        score = model.score if model is not None else None
    else:
        model = await asyncio.to_thread(_cross_encoder, s.rerank_model)
        score = model.predict if model is not None else None
    if score is None:
        return passages
    passages, rest = (passages[: s.rerank_candidates], passages[s.rerank_candidates :]) if s.rerank_candidates else (passages, [])
    scores = await asyncio.to_thread(score, [(query, passage_text(p)) for p in passages])
    rescored = []
    for passage, score in zip(passages, scores):
        p = passage.model_copy()
        p.score = float(score)
        rescored.append(p)
    return sorted(rescored, key=lambda p: p.score, reverse=True) + rest


def diversify(passages: list[Passage], limit: int, per_source: int) -> list[Passage]:
    chosen: list[Passage] = []
    per_url: dict[str, int] = {}
    for p in passages:
        if per_url.get(p.url, 0) >= per_source:
            continue
        if any(fuzz.token_set_ratio(p.text, c.text) >= 92 for c in chosen):
            continue
        chosen.append(p)
        per_url[p.url] = per_url.get(p.url, 0) + 1
        if len(chosen) >= limit:
            break
    return chosen


async def select_passages(
    query: str, docs: list[Document], settings: Settings, exclude: set[tuple[str, int]] | None = None
) -> list[Passage]:
    """The best passages for `query`. Passages whose key is in `exclude` are left out."""
    passages = [p for doc in docs for p in split_passages(doc, settings.passage_words, settings.table_headers)]
    if exclude:
        passages = [p for p in passages if passage_key(p) not in exclude]
    candidates = await asyncio.to_thread(hybrid_rank, query, passages, settings)
    ranked = await rerank(query, candidates, settings)
    selected = diversify(ranked, settings.passages_per_subquestion, settings.max_passages_per_source)
    for i, p in enumerate(selected, 1):
        p.id = f"P{i}"
    return selected
