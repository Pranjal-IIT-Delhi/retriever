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
import itertools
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
    """A passage's identity: its page and offset; a caption keeps its own offset once widened."""
    return (p.url, p.start if p.caption_start is None else p.caption_start)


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


def _cell_words(text: str) -> int:
    """Words in table text, the "|" between cells not counted."""
    return len(text.replace("|", " ").split())


def _table_blocks(text: str) -> list[tuple[int, int, list[tuple[int, int]]]]:
    """Each table (a run of "| ... |" lines, as trafilatura writes them): (start, end, row spans)."""
    blocks: list[tuple[int, int, list[tuple[int, int]]]] = []
    rows: list[tuple[int, int]] = []
    for line in _LINE_RE.finditer(text):
        if line.group().lstrip().startswith("|"):
            rows.append((line.start(), line.end()))
            continue
        if rows:
            blocks.append((rows[0][0], rows[-1][1], rows))
            rows = []
    if rows:
        blocks.append((rows[0][0], rows[-1][1], rows))
    return blocks


def _table_units(text: str, rows: list[tuple[int, int]], max_words: int) -> list[tuple[int, int]]:
    """A table as passages: whole when it has at most `max_words`; else windows of rows of about
    `max_words`, one row shared between neighbours. The first window starts at the table's top, so
    it shows the header; the others get it as context (`block_context`)."""
    if _cell_words(text[rows[0][0] : rows[-1][1]]) <= max_words:
        return [(rows[0][0], rows[-1][1])]
    units: list[tuple[int, int]] = []
    first = 0
    while first < len(rows):
        last, words = first, 0
        while last < len(rows):
            n = _cell_words(text[rows[last][0] : rows[last][1]])
            if words and words + n > max_words:
                break
            words += n
            last += 1
        units.append((rows[first][0], rows[last - 1][1]))
        if last >= len(rows):
            break
        first = last - 1 if last - 1 > first else last  # share a row, unless the window is one row
    return units


def _table_lead(text: str, group: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """The line just above a table when it is short (a heading such as "List of Deputy Speakers"):
    it starts the table's passage instead of ending the prose before it. Alone, such a heading
    was a passage of its own and outranked the table (simpleqa-2904, 2026-12-15)."""
    if group and len(text[group[-1][0] : group[-1][1]].split()) <= MAX_HEADING_WORDS:
        return group[-1:]
    return []


# A caption line, as PDFs and pages lay them out: "Figure 5: ...", "Fig. 2. ...", "TABLE 3: ...". A
# layout marker, as the "|" of a table row is, not a judgement of what the line means.
_CAPTION_RE = re.compile(r"\s*(?:Figure|FIGURE|Fig\.|FIG\.|Table|TABLE)\s+\d+(?:\.\d+)*\s*[:.]")


def _caption_line(text: str, at: int) -> int | None:
    """The end of the line at offset `at` when that line is a caption and `at` is its start; else None."""
    line_start = text.rfind("\n", 0, at) + 1
    if text[line_start:at].strip():
        return None
    end = text.find("\n", at)
    end = len(text) if end < 0 else end
    return end if _CAPTION_RE.match(text, line_start, end) else None


def split_passages(
    doc: Document, target_words: int, headers: bool = True, table_words: int = 0, whole_page_words: int = 0,
    caption_words: int = 0,
) -> list[Passage]:
    """Passages of about `target_words`. No text is dropped: a short piece (a heading, a one-line
    fact such as "Total: 184,000 euros.") joins the next passage, or the previous one at the end.
    With `headers`, a passage that starts inside a table or list carries its heading and header row
    as `context` (a table row alone, "| 13 | Mohammad Nawaz Khokhar | 1993 |", says nothing of what
    the numbers are).

    `table_words` (0: off): a table is a passage of its own, whole up to that many words, else in
    windows of rows, never cut in the middle of a row or merged with the prose around it; the short
    line just above it (its heading) starts its first passage, so no heading is a passage alone.
    simpleqa-2904 (2026-12-15): the Deputy Speakers table was cut after row 9, and the passage with
    row 13 ranked 8th, behind three passages of the same page. `whole_page_words` (0: off): a page
    of at most that many words is one passage.

    `caption_words` (0: off): a caption line ("Figure 5: A MDS solution ...") is a passage of its
    own, ranked on its own words; `select_passages` widens a chosen one with up to that many words
    before it (`caption_window`). simpleqa-1715: the caption that answered closed a 131-word PDF
    passage about other things, which ranked 27th of 37."""
    if whole_page_words and doc.text.strip() and _cell_words(doc.text) <= whole_page_words:
        raw = doc.text
        return [Passage(url=doc.url, title=doc.title, text=raw.strip(), start=_lstrip_len(raw))]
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

    tables = _table_blocks(doc.text) if table_words else []
    done_tables: set[int] = set()
    caption_end = -1
    for span in _segments(doc.text, max_words=target_words * 2):
        if span[0] < caption_end:  # the rest of a caption line already taken
            continue
        end = _caption_line(doc.text, span[0]) if caption_words else None
        if end is not None and not any(a <= span[0] < b for a, b, _ in tables):
            lead = group if words < MIN_PASSAGE_WORDS else []  # a short heading goes with the caption
            if lead:
                group, words = [], 0
            flush()
            unit = passage(lead[0][0] if lead else span[0], end)
            unit.caption_start = unit.start
            passages.append(unit)
            caption_end = end
            continue
        table = next((i for i, (a, b, _) in enumerate(tables) if a <= span[0] < b), None)
        if table is not None:
            if table not in done_tables:
                done_tables.add(table)
                lead = _table_lead(doc.text, group)
                group = group[: len(group) - len(lead)]
                words = sum(len(doc.text[a:b].split()) for a, b in group)
                if group and words < MIN_PASSAGE_WORDS:  # too little left on its own: it goes too
                    lead, group = group + lead, []
                flush()
                units = _table_units(doc.text, tables[table][2], table_words)
                if lead:
                    units[0] = (lead[0][0], units[0][1])
                passages.extend(passage(a, b) for a, b in units)
            continue
        n = len(doc.text[span[0] : span[1]].split())
        if group and words >= MIN_PASSAGE_WORDS and words + n > target_words * 1.5:
            flush()
        group.append(span)
        words += n
        if words >= target_words:
            flush()
    if group and words < MIN_PASSAGE_WORDS and passages:  # a short end joins the passage before it
        joined = passage(passages[-1].start, group[-1][1])
        joined.caption_start = passages[-1].caption_start
        passages[-1] = joined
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


def _lines(text: str) -> list[tuple[int, str]]:
    """(offset, line) for every line of `text`."""
    lines: list[tuple[int, str]] = []
    offset = 0
    for line in text.split("\n"):
        lines.append((offset, line))
        offset += len(line) + 1
    return lines


_BRACKETED_RE = re.compile(r"\[[^\]]*\]")


def _heading_above(lines: list[tuple[int, str]], first: int) -> str:
    """The short line (no sentence end) among the 3 lines above line `first`, nearest first. Not a
    table row (an empty "|  |  |" row above a table), nor a line of brackets only (Wikipedia's
    "[edit]" link on a line of its own)."""
    before = [line.strip() for _, line in lines[max(0, first - 3) : first]
              if _BRACKETED_RE.sub("", line).strip() and _line_kind(line) != "table"]
    return next((b for b in reversed(before)
                 if len(b.split()) <= MAX_HEADING_WORDS and not b.endswith((".", ":", ";", ","))), "")


def block_context(text: str, start: int) -> str:
    """The heading above, and for a table the header row of, the table or list that the text at
    `start` sits inside; "" when it is not inside one or starts at the block's first line (so the
    passage already shows the header). Structure only: trafilatura writes tables as "| a | b |" rows
    with a "|---|" row under the header, and list items as "- item"."""
    lines = _lines(text)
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
    heading = _heading_above(lines, first)
    if heading:
        parts.append(heading)
    if kind == "table":
        parts += _table_header(lines, first, at)
    return "; ".join(parts)


def _filled_cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|") if c.strip()]


def _header_rows(lines: list[tuple[int, str]], first: int) -> tuple[list[str], int | None]:
    """The title cells and the line index of the header row of the table whose first line is
    `first`; ([], None) without a header. The header is the first row with two or more cells
    filled, at the top or just under the first "|---|" row (trafilatura marks the header with it):
    a Wikipedia table can open with a one-cell title row ("| Deputy Speakers of the National
    Assembly | | | |") above the real header ("| Order | Deputy Speaker | Time Duration | Party |")."""
    top = lines[first : first + 4]
    separator = next((first + k for k, (_, line) in enumerate(top) if _is_separator(line)), None)
    if separator is None:
        return [], None
    title = []
    for i in range(first, min(separator + 2, len(lines))):
        line = lines[i][1]
        if _is_separator(line):
            continue
        cells = _filled_cells(line)
        if len(cells) >= 2:
            return title, i
        if cells:
            title.append(cells[0])
    return [], None


def _table_header(lines: list[tuple[int, str]], first: int, at: int) -> list[str]:
    """The table's title and header row, when the passage starts below the header."""
    title, header = _header_rows(lines, first)
    return [*title, lines[header][1].strip()] if header is not None and header < at else []


def _cells(line: str, offset: int) -> list[tuple[str, int, int]]:
    """Each cell of a "| a | b |" row, empty ones too (they keep the columns aligned): (text, start,
    end), the offsets in the page text."""
    bars = [i for i, ch in enumerate(line) if ch == "|"]
    if not line.rstrip().endswith("|"):
        bars.append(len(line))
    return [(line[a + 1 : b].strip(), offset + a + 1, offset + b) for a, b in itertools.pairwise(bars)]


def table_sentence(text: str, start: int, end: int) -> str:
    """The text at `start:end` of a page, when it lies in table rows, as a sentence the meaning
    checks can read: each cell it covers named by its column, with the table's heading and title
    in front ("Deputy Speakers. Order: 13; Deputy Speaker: Mohammad Nawaz Khokhar; Time Duration:
    1993–1996."). "" when the text is not in a table. A row alone ("| 13 | Mohammad Nawaz Khokhar
    | 1993–1996 |") says nothing of what its values are: on simpleqa-2904 (2026-12-15) the row that
    answered was dropped and the question's assumption was not confirmed. Structure only: the
    header row is found as `block_context` finds it."""
    lines = _lines(text)
    touched = [i for i, (o, line) in enumerate(lines) if o < end and o + len(line) > start and line.strip()]
    if not touched or any(_line_kind(lines[i][1]) != "table" for i in touched):
        return ""
    first = touched[0]
    while first > 0 and _line_kind(lines[first - 1][1]) == "table":
        first -= 1
    title, header_at = _header_rows(lines, first)
    names = [c for c, _, _ in _cells(lines[header_at][1], 0)] if header_at is not None else []
    rows = []
    for i in touched:
        offset, line = lines[i]
        if _is_separator(line) or i == header_at:
            continue
        said = []
        for k, (value, a, b) in enumerate(_cells(line, offset)):
            if not value or b <= start or a >= end:
                continue
            name = names[k] if k < len(names) else ""
            said.append(f"{name}: {value}" if name and name != value else value)
        if said:
            rows.append("; ".join(said))
    if not rows:
        return ""
    context = list(dict.fromkeys(x for x in (_heading_above(lines, first), *title) if x))
    body = ". ".join(rows) + "."
    return f"{'; '.join(context)}. {body}" if context else body


def passage_text(p: Passage, title: bool = False) -> str:
    """What the rankers read: the passage with its table or list context in front, and with
    `title`, its page's title before that (settings.rank_with_title). Never what the extractor reads."""
    return "\n".join(x for x in (p.title if title else "", p.context, p.text) if x)


def source_label(p: Passage) -> str:
    """How a passage is introduced to the extractor: its page, and its table or list context."""
    return f"(from {p.title or p.url}; {p.context})" if p.context else f"(from {p.title or p.url})"


def _lstrip_len(s: str) -> int:
    return len(s) - len(s.lstrip())


_ORDINAL_WORDS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
                  "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth",
                  "eighteenth", "nineteenth", "twentieth"]
_ORDINAL_RE = re.compile(r"\b(?:(\d+)(?:st|nd|rd|th)|(" + "|".join(_ORDINAL_WORDS) + r"))\b", re.IGNORECASE)
# bm25s's own pattern keeps words of two or more characters; a lone digit ("| 1 |") counts too
_BM25_TOKEN_PATTERN = r"(?u)\b\w\w+\b|\b\d\b"


def bm25_text(text: str) -> str:
    """Text as BM25 indexes it, for passages and queries alike: an ordinal also gives its number
    ("13th" -> "13th 13", "first" -> "first 1"), so "the 13th Deputy Speaker" finds the table row
    "| 13 | Mohammad Nawaz Khokhar |" (simpleqa-2904). Token normalisation, as stemming is."""

    def number(m: re.Match) -> str:
        n = m.group(1) or str(_ORDINAL_WORDS.index(m.group(2).lower()) + 1)
        return f"{m.group(0)} {n}"

    return _ORDINAL_RE.sub(number, text)


def bm25_rank(query: str, passages: list[Passage], k: int, title: bool = False) -> list[Passage]:
    if not passages:
        return []
    import bm25s

    logging.getLogger("bm25s").setLevel(logging.WARNING)  # bm25s sets its own logger to DEBUG on import
    stemmer = _stemmer()

    def tokenize(texts: list[str]):
        return bm25s.tokenize([bm25_text(t) for t in texts], token_pattern=_BM25_TOKEN_PATTERN, stopwords="en",
                              stemmer=stemmer, show_progress=False)

    corpus = tokenize([passage_text(p, title) for p in passages])
    retriever = bm25s.BM25()
    retriever.index(corpus, show_progress=False)
    query_tokens = tokenize([query])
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


def meaning_rank(query: str, passages: list[Passage], k: int, embedder, title: bool = False) -> list[Passage]:
    """Passages closest in meaning to the query (cosine of static embeddings), best first."""
    if not passages:
        return []
    vectors = embedder.encode([passage_text(p, title) for p in passages])
    similarities = vectors @ embedder.encode([query])[0]
    return [passages[int(i)] for i in similarities.argsort()[::-1][:k]]


def hybrid_rank(query: str, passages: list[Passage], settings: Settings) -> list[Passage]:
    """BM25 candidates, fused with candidates by meaning when the embedding model is available.

    BM25 alone misses a passage that answers in other words ("span" for "wingspan")."""
    k = settings.bm25_candidates
    by_words = bm25_rank(query, passages, k, settings.rank_with_title)
    embedder = load_embedder(settings.embedding_model)
    if embedder is None or len(passages) <= 1:
        return by_words
    by_meaning = meaning_rank(query, passages, k, embedder, settings.rank_with_title)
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
    scores = await asyncio.to_thread(score, [(query, passage_text(p, s.rank_with_title)) for p in passages])
    rescored = []
    for passage, score in zip(passages, scores):
        p = passage.model_copy()
        p.score = float(score)
        rescored.append(p)
    return sorted(rescored, key=lambda p: p.score, reverse=True) + rest


def diversify(passages: list[Passage], limit: int, per_source: int) -> list[Passage]:
    """Up to `limit` passages, best first, at most `per_source` from one page and no near copies.
    Slots still empty after that go to the next best passages over the per-page cap (still no
    near copies): the cap spreads the slots over pages, it must not leave them empty. simpleqa-1715
    (2026-12-15): 4 of 8 slots were filled, while the answer waited further down one page."""
    chosen: list[Passage] = []
    per_url: dict[str, int] = {}

    def take(p: Passage, capped: bool) -> None:
        if (capped and per_url.get(p.url, 0) >= per_source) or any(p is c for c in chosen):
            return
        if any(fuzz.token_set_ratio(p.text, c.text) >= 92 for c in chosen):
            return
        chosen.append(p)
        per_url[p.url] = per_url.get(p.url, 0) + 1

    for capped in (True, False):
        for p in passages:
            if len(chosen) >= limit:
                break
            take(p, capped)
    rank = {id(p): i for i, p in enumerate(passages)}
    return sorted(chosen, key=lambda p: rank[id(p)])  # best first, as ranked


def caption_window(text: str, p: Passage, words: int, taken: list[tuple[int, int]]) -> Passage:
    """A chosen caption as the extractor reads it: with up to `words` words of the page text before
    it, never across a table row nor into the text of another passage chosen from the page (`taken`,
    (start, end) spans), so nothing is sent twice. The text is the page's own, from its real offset."""
    floor = max([e for s, e in taken if s < p.start and e <= p.start] + [0])
    pos, counted = p.start, 0
    while pos > floor and counted < words:  # line by line, back to a table, the floor or enough words
        line_start = max(text.rfind("\n", 0, pos - 1) + 1, floor)
        if _line_kind(text[line_start:pos]) == "table":
            floor = pos
            break
        counted += len(text[line_start:pos].split())
        pos = line_start
    before = list(re.finditer(r"\S+", text[max(pos, floor) : p.start]))[-words:] if words else []
    start = max(pos, floor) + before[0].start() if before else p.start
    end = p.start + len(p.text)
    return p.model_copy(update={"text": text[start:end].rstrip(), "start": start})


async def select_passages(
    query: str, docs: list[Document], settings: Settings, exclude: set[tuple[str, int]] | None = None,
    rerank_query: str = "",
) -> list[Passage]:
    """The best passages for `query`. Passages whose key is in `exclude` are left out. The
    cross-encoder scores against `rerank_query` when given (settings.rerank_query)."""
    passages = [p for doc in docs for p in split_passages(doc, settings.passage_words, settings.table_headers,
                                                       settings.table_passage_words, settings.whole_page_words,
                                                       settings.caption_context_words)]
    if exclude:
        passages = [p for p in passages if passage_key(p) not in exclude]
    candidates = await asyncio.to_thread(hybrid_rank, query, passages, settings)
    ranked = await rerank(rerank_query or query, candidates, settings)
    selected = diversify(ranked, settings.passages_per_subquestion, settings.max_passages_per_source)
    if settings.caption_context_words:
        texts = {d.url: d.text for d in docs}
        for i, p in enumerate(selected):
            if p.caption_start is not None:
                taken = [(q.start, q.start + len(q.text)) for q in selected if q.url == p.url and q is not p]
                selected[i] = caption_window(texts[p.url], p, settings.caption_context_words, taken)
    for i, p in enumerate(selected, 1):
        p.id = f"P{i}"
    return selected
