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

from .config import Settings
from .cross_encoder import MAX_TOKENS, QUERY_ROOM, TokenEstimate, load_cross_encoder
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


def _header_end(text: str, rows: list[tuple[int, int]]) -> int | None:
    """Index in `rows` of the last line of the table's header: the header row (as `_header_rows`
    finds it, with any one-cell title rows above it) and the "|---|" line under it. None without
    a header row."""
    lines = [(a, text[a:b]) for a, b in rows]
    _, header = _header_rows(lines, 0)
    if header is None:
        return None
    return header + 1 if header + 1 < len(lines) and _is_separator(lines[header + 1][1]) else header


def _table_sections(text: str, rows: list[tuple[int, int]], heading: str, ruler) -> list[tuple[int, int, str]]:
    """A table as sections: its header (header row, its "|---|" line and any title row above;
    the heading line above the table comes as `heading`) taken off, and its other rows in windows
    of whole rows, one row shared between neighbours, each sized so the heading, the header and
    its rows fit in what the cross-encoder reads (MAX_TOKENS less QUERY_ROOM for the query),
    counted in the cross-encoder's own tokens (`ruler`). Each section is (start, end, header): its
    rows' span in the page and the header shown above them, to the cross-encoder and to the model
    alike. A table that fits is one section. A header taking more than half the room is cut to
    that half, so rows still fit; a row longer than the room is a section of its own (the
    cross-encoder reads its start). A table that is all header is one section of its own text.

    gen-066 (2026-12-17): tables were whole up to 400 words, and 400 words of table run to 800 or
    more tokens; the cross-encoder, reading 512, never saw Japan's row in three of the five
    passages that held it (at tokens 503, 788 and 866)."""
    end = _header_end(text, rows)
    head, body = (rows[: end + 1], rows[end + 1 :]) if end is not None else ([], rows)
    if not body:
        return [(rows[0][0], rows[-1][1], "")]
    header = text[head[0][0] : head[-1][1]].strip() if head else ""
    budget = MAX_TOKENS - QUERY_ROOM
    heading_tokens = ruler.count(heading)
    if heading_tokens + ruler.count(header) > budget // 2:
        header = ruler.cut(header, max(0, budget // 2 - heading_tokens)).rstrip()
    room = budget - heading_tokens - ruler.count(header)
    sizes = [ruler.count(text[a:b]) for a, b in body]
    sections: list[tuple[int, int, str]] = []
    first = 0
    while first < len(body):
        last, used = first, 0
        while last < len(body):
            if used and used + sizes[last] > room:
                break
            used += sizes[last]
            last += 1
        sections.append((body[first][0], body[last - 1][1], header))
        if last >= len(body):
            break
        first = last - 1 if last - 1 > first else last  # share a row, unless the window is one row
    return sections


def _heading_lines(text: str, group: list[tuple[int, int]], heading: str) -> list[tuple[int, int]]:
    """The lines at the end of `group` (the prose just above a table) that are the table's heading
    or brackets only (Wikipedia's "[edit]"): they go with the table, not the prose."""
    taken: list[tuple[int, int]] = []
    for a, b in reversed(group):
        line = text[a:b].strip()
        if (heading and line == heading) or not _BRACKETED_RE.sub("", line).strip():
            taken.insert(0, (a, b))
            continue
        break
    return taken


_warming: set[tuple] = set()


def warm_models(settings: Settings) -> None:
    """Load the models a search will use: the cross-encoder (page and passage reranking) and the
    embedding model. Both are cached after the first load."""
    if settings.rerank == "onnx" or settings.page_rerank == "onnx":
        load_cross_encoder(settings.rerank_onnx_model, settings.rerank_onnx_file, settings.rerank_onnx_tokenizer)
    if settings.embedding_model:
        load_embedder(settings.embedding_model)


def warm_soon(settings: Settings) -> None:
    """Start loading the models and the page extraction processes in the background, once per
    process, so they are ready when the search results arrive instead of loading one after another
    after them (about 1.5 s on the first question, 2026-12-18)."""
    from . import extract

    extract.warm(settings.extract_workers)
    key = (settings.rerank, settings.page_rerank, settings.rerank_onnx_model, settings.rerank_onnx_file,
           settings.rerank_onnx_tokenizer, settings.embedding_model)
    if key in _warming or not (settings.rerank == "onnx" or settings.page_rerank == "onnx" or settings.embedding_model):
        return
    _warming.add(key)
    asyncio.get_running_loop().run_in_executor(None, warm_models, settings)


def table_ruler(settings: Settings):
    """What table sections are measured with: the cross-encoder's own tokenizer when it reranks
    (rerank=onnx), else an estimate; None when `table_sections` is off."""
    if not settings.table_sections:
        return None
    if settings.rerank == "onnx":
        model = load_cross_encoder(settings.rerank_onnx_model, settings.rerank_onnx_file, settings.rerank_onnx_tokenizer)
        counter = getattr(model, "counter", None)  # a stand-in model in tests may have none
        if counter is not None:
            return counter
    return TokenEstimate()


def split_passages(
    doc: Document, target_words: int, headers: bool = True, tables=None, whole_page_words: int = 0,
    titles: bool = False,
) -> list[Passage]:
    """Passages of about `target_words`. No text is dropped, but for a table's header and the
    heading line above it, which every section of the table shows instead: a short piece (a
    heading, a one-line fact such as "Total: 184,000 euros.") joins the next passage, or the
    previous one at the end. With `headers`, a passage that starts inside a list (or a table, when
    tables are split like prose) carries its heading and header row as `context` (a table row
    alone, "| 13 | Mohammad Nawaz Khokhar | 1993 |", says nothing of what the numbers are).

    `tables` (None: tables are split like prose): a ruler from `table_ruler`. Every table, small or
    large, is then split by `_table_sections`, never cut in the middle of a row or merged with the
    prose around it: each section is a passage of its rows, with the table's header as `header` and
    the heading above the table as `context`. simpleqa-2904 (2026-12-15): the Deputy Speakers table
    was cut after row 9, and the passage with row 13 ranked 8th, behind three passages of the same
    page. `whole_page_words` (0: off): a page of at most that many words is one passage, unless it
    holds a table and `tables` is set."""
    lines = _lines(doc.text)
    tables_found = _table_blocks(doc.text) if tables is not None else []
    if (whole_page_words and doc.text.strip() and not tables_found
            and _cell_words(doc.text) <= whole_page_words):
        raw = doc.text
        return [Passage(url=doc.url, title=doc.title, text=raw.strip(), start=_lstrip_len(raw))]
    passages: list[Passage] = []
    sections: set[int] = set()  # indexes in `passages` of table sections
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

    def joins_previous() -> bool:
        """Whether the prose gathered is too short alone and can join the passage before it."""
        return bool(group) and words < MIN_PASSAGE_WORDS and bool(passages) and len(passages) - 1 not in sections

    line_at = {offset: i for i, (offset, _) in enumerate(lines)}
    done_tables: set[int] = set()
    for span in _segments(doc.text, max_words=target_words * 2):
        table = next((i for i, (a, b, _) in enumerate(tables_found) if a <= span[0] < b), None)
        if table is not None:
            if table not in done_tables:
                done_tables.add(table)
                start, _, rows = tables_found[table]
                heading = _heading_above(lines, line_at[start])
                taken = _heading_lines(doc.text, group, heading)
                group = group[: len(group) - len(taken)]
                words = sum(len(doc.text[a:b].split()) for a, b in group)
                if joins_previous():
                    passages[-1] = passage(passages[-1].start, group[-1][1])
                    group, words = [], 0
                flush()
                title = doc.title.strip() if titles else ""
                lead = "\n".join(x for x in (title, heading) if x)  # read by the cross-encoder before the header
                for a, b, header in _table_sections(doc.text, rows, lead, tables):
                    section = passage(a, b)
                    section.context, section.header, section.scored_title = heading, header, title
                    sections.add(len(passages))
                    passages.append(section)
            continue
        n = len(doc.text[span[0] : span[1]].split())
        if group and words >= MIN_PASSAGE_WORDS and words + n > target_words * 1.5:
            flush()
        group.append(span)
        words += n
        if words >= target_words:
            flush()
    if joins_previous():  # a short end joins the passage before it
        passages[-1] = passage(passages[-1].start, group[-1][1])
        group = []
    flush()
    if headers:
        for i, p in enumerate(passages):
            if i not in sections:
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


def passage_body(doc_text: str, p: Passage) -> tuple[str, bool]:
    """The passage as HHEM reads it (evals/statement_bench.py, the round loop's assumption check), and whether it holds table rows. Each table row becomes
    its row sentence (`table_sentence`: each cell named by its column, the table's heading in
    front); "|---|" rows and the header row (its names are in every row sentence) go. The table or
    list context goes in front, unless the rows already carry it."""
    end = p.start + len(p.text)
    out, rows = [], False
    for offset, line in _lines(doc_text):
        if offset + len(line) <= p.start or offset >= end or not line.strip():
            continue
        a, b = max(offset, p.start), min(offset + len(line), end)
        if _line_kind(line) == "table":
            sentence = "" if _is_separator(line) else table_sentence(doc_text, a, b)
            if sentence:
                out.append(sentence)
                rows = True
            continue
        out.append(doc_text[a:b].strip())
    body = "\n".join(out)
    return ("\n".join(x for x in (p.context, body) if x) if not rows else body), rows


def passage_text(p: Passage) -> str:
    """What the rankers read: the passage with its table or list context and its table header in front."""
    return "\n".join(x for x in (p.context, p.header, p.text) if x)


def scored_text(p: Passage) -> str:
    """What the cross-encoder reads: `passage_text`, and for a table section its page's title in
    front (simpleqa-4223: rows of years and names, with nothing naming the award, scored -1.67;
    with the page title, 2.50)."""
    return "\n".join(x for x in (p.scored_title, passage_text(p)) if x)


def shown_text(p: Passage, text: str = "") -> str:
    """The passage as the model reads it under its source label: a table section's header above
    its rows. `text`: the passage text in another form (its numbered sentences)."""
    return "\n".join(x for x in (p.header, text or p.text) if x)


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


def bm25_rank(query: str, passages: list[Passage], k: int) -> list[Passage]:
    if not passages:
        return []
    import bm25s

    logging.getLogger("bm25s").setLevel(logging.WARNING)  # bm25s sets its own logger to DEBUG on import
    stemmer = _stemmer()

    def tokenize(texts: list[str]):
        return bm25s.tokenize([bm25_text(t) for t in texts], token_pattern=_BM25_TOKEN_PATTERN, stopwords="en",
                              stemmer=stemmer, show_progress=False)

    corpus = tokenize([passage_text(p) for p in passages])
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


def meaning_rank(query: str, passages: list[Passage], k: int, embedder) -> list[Passage]:
    """Passages closest in meaning to the query (cosine of static embeddings), best first."""
    if not passages:
        return []
    vectors = embedder.encode([passage_text(p) for p in passages])
    similarities = vectors @ embedder.encode([query])[0]
    return [passages[int(i)] for i in similarities.argsort()[::-1][:k]]


def hybrid_rank(query: str, passages: list[Passage], settings: Settings) -> list[Passage]:
    """BM25 candidates, fused with candidates by meaning when the embedding model is available.

    BM25 alone misses a passage that answers in other words ("span" for "wingspan").

    With `rerank_every_page`, each page also sends its best passage by each ranker, after the
    fused candidates, so no page read goes unheard by the cross-encoder because other pages filled
    both top lists."""
    k = settings.bm25_candidates
    every_page = settings.rerank_every_page
    words_all = bm25_rank(query, passages, len(passages) if every_page else k)
    by_words = words_all[:k]
    embedder = load_embedder(settings.embedding_model)
    if embedder is None or len(passages) <= 1:
        return _each_page_best(by_words, [words_all]) if every_page else by_words
    meaning_all = meaning_rank(query, passages, len(passages) if every_page else k, embedder)
    by_meaning = meaning_all[:k]
    copies = {passage_key(p): p for p in words_all}  # carry the BM25 score where there is one
    keys = fuse([passage_key(p) for p in by_words], [passage_key(p) for p in by_meaning])  # up to 2k
    originals = {passage_key(p): p for p in passages}
    fused = [copies.get(key) or originals[key] for key in keys]
    return _each_page_best(fused, [words_all, meaning_all]) if every_page else fused


def _each_page_best(candidates: list[Passage], rankings: list[list[Passage]]) -> list[Passage]:
    """The candidates, then each page's best passage in each ranking that is not among them."""
    out = list(candidates)
    heard = {passage_key(p) for p in out}
    for ranking in rankings:
        pages: set[str] = set()
        for p in ranking:
            if p.url in pages:
                continue
            pages.add(p.url)
            if passage_key(p) not in heard:
                heard.add(passage_key(p))
                out.append(p)
    return out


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
    scores = await asyncio.to_thread(score, [(query, scored_text(p)) for p in passages])
    rescored = []
    for passage, score in zip(passages, scores):
        p = passage.model_copy()
        p.score = float(score)
        rescored.append(p)
    return sorted(rescored, key=lambda p: p.score, reverse=True) + rest


_WORD = re.compile(r"\w+")


def _word_set(text: str) -> set[str]:
    return set(_WORD.findall(text.casefold()))


def diversify(passages: list[Passage], limit: int, per_source: int) -> list[Passage]:
    """Up to `limit` passages, best first, at most `per_source` from one page and no copies: a
    passage is a copy when every word of it is already in one chosen passage, so it adds nothing.
    (Until 2026-12-16 a near copy was anything scoring 92 on rapidfuzz's token_set_ratio, which
    also dropped a passage adding a few words to text already chosen: simpleqa-1715's figure
    caption, glued to the paper's abstract, scored 95 against the abstract from another site.)
    Slots left empty by the cap stay empty: refilling them past the cap (2026-12-15, for
    simpleqa-1715) gained no answer on the fixtures and added words, so it was removed (2026-12-16)."""
    chosen: list[Passage] = []
    chosen_words: list[set[str]] = []
    per_url: dict[str, int] = {}
    for p in passages:
        if len(chosen) >= limit:
            break
        if per_url.get(p.url, 0) >= per_source:
            continue
        words = _word_set(p.text)
        if any(words <= kept for kept in chosen_words):
            continue
        chosen.append(p)
        chosen_words.append(words)
        per_url[p.url] = per_url.get(p.url, 0) + 1
    return chosen


async def select_passages(
    query: str, docs: list[Document], settings: Settings, exclude: set[tuple[str, int]] | None = None,
    rerank_query: str = "",
) -> list[Passage]:
    """The best passages for `query`. Passages whose key is in `exclude` are left out. The
    cross-encoder scores against `rerank_query` when given (settings.rerank_query)."""
    ruler = await asyncio.to_thread(table_ruler, settings)
    passages = [p for doc in docs for p in split_passages(doc, settings.passage_words, settings.table_headers,
                                                       ruler, settings.whole_page_words, settings.table_section_titles)]
    if exclude:
        passages = [p for p in passages if passage_key(p) not in exclude]
    candidates = await asyncio.to_thread(hybrid_rank, query, passages, settings)
    ranked = await rerank(rerank_query or query, candidates, settings)
    selected = diversify(ranked, settings.passages_per_subquestion, settings.max_passages_per_source)
    for i, p in enumerate(selected, 1):
        p.id = f"P{i}"
    return selected
