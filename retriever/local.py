"""Your own folders as a source: an on-disk index, searched before the web.

Files are read into the same `Document` shape as web pages (plain text, with page offsets for
PDFs), so passage selection, extraction, quote checks and answer checks work unchanged. A quote
from a file is checked against that file's text, and its citation names the file, the page
(PDF) or the line (text and Markdown).

The index is one SQLite file with a full-text (FTS5) table, both in Python's standard library.
Only files whose size or modification time changed are read again; unchanged content (same
hash) is not re-indexed.

Search is hybrid: keywords (FTS5, BM25) find exact names and codes, and passage vectors from a
small static model (retriever/semantic.py) find files that say the same thing in other words.
The two rankings are fused with reciprocal rank fusion. Without the model, search uses keywords
only.
"""

from __future__ import annotations

import asyncio
import bisect
import hashlib
import ipaddress
import json
import logging
import os
import re
import sqlite3
import threading
import time
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import url2pathname

import numpy as np

from .config import Settings, config_dir
from .context import RunContext
from .models import Document, SearchHit
from .semantic import RRF_K, Embedder, chunks, load_embedder

logger = logging.getLogger("retriever.local")

TEXT_SUFFIXES = {".txt", ".text", ".md", ".markdown", ".rst", ".org", ".tex", ".csv", ".tsv"}
HTML_SUFFIXES = {".html", ".htm"}
OFFICE_SUFFIXES = {".pptx", ".xlsx", ".xls", ".epub"}  # through MarkItDown (the formats extra)
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}  # through RapidOCR (the ocr extra)


def installed(module: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(module) is not None


def supported_suffixes(office: bool | None = None, ocr: bool | None = None) -> set[str]:
    """The kinds of file read: the base ones, office files with MarkItDown installed, pictures with RapidOCR."""
    office = installed("markitdown") if office is None else office
    ocr = installed("rapidocr") if ocr is None else ocr
    return TEXT_SUFFIXES | HTML_SUFFIXES | {".pdf", ".docx"} | (OFFICE_SUFFIXES if office else set()) | (
        IMAGE_SUFFIXES if ocr else set())


SUPPORTED = supported_suffixes()
SKIP_DIRS = {"node_modules", "__pycache__", "site-packages", "venv", "env", "dist", "build", "target"}


# ---------------------------------------------------------------------------
# Paths and URLs
# ---------------------------------------------------------------------------


def normalize_folder(folder: str) -> str:
    return str(Path(folder).expanduser().resolve())


def file_url(path: str) -> str:
    return Path(path).as_uri()


def is_file_url(url: str) -> bool:
    return url.startswith("file:")


def path_of(url: str) -> str:
    return url2pathname(urlsplit(url).path)


def under(path: str, folder: str) -> bool:
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def readable(path: Path) -> bool:
    """A file of a kind we read (by its suffix), not hidden."""
    return not path.name.startswith(".") and path.suffix.lower() in SUPPORTED


def iter_files(folder: str, max_bytes: int) -> Iterator[Path]:
    """Supported files under `folder`, skipping hidden folders and build or package folders. A source
    can also be one file: then it is the only file."""
    if Path(folder).is_file():
        path = Path(folder)
        try:
            if path.suffix.lower() in SUPPORTED and path.stat().st_size <= max_bytes:
                yield path
        except OSError:
            pass
        return
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS)
        for name in sorted(files):
            path = Path(root) / name
            if name.startswith(".") or path.suffix.lower() not in SUPPORTED:
                continue
            try:
                if path.is_file() and path.stat().st_size <= max_bytes:
                    yield path
            except OSError:
                continue


# ---------------------------------------------------------------------------
# Reading files
# ---------------------------------------------------------------------------


@dataclass
class FileText:
    kind: str  # "text", "html", "pdf", "docx", "office" or "image"
    title: str
    text: str
    page_offsets: list[int] = field(default_factory=list)


def _normalize_lines(text: str) -> str:
    # Unlike web pages, nothing is stripped: line numbers must match the file.
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")


def _decode(data: bytes) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_to_text(data: bytes) -> tuple[str, str]:
    """(text, title) of a Word file, one paragraph per line, using only the standard library."""
    import io

    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
        title = ""
        if "docProps/core.xml" in zf.namelist():
            core = ET.fromstring(zf.read("docProps/core.xml"))
            node = core.find("{http://purl.org/dc/elements/1.1/}title")
            title = (node.text or "").strip() if node is not None else ""
    paragraphs = []
    for p in root.iter(f"{_W}p"):
        parts = []
        for node in p.iter():
            if node.tag == f"{_W}t":
                parts.append(node.text or "")
            elif node.tag == f"{_W}tab":
                parts.append("\t")
            elif node.tag in (f"{_W}br", f"{_W}cr"):
                parts.append("\n")
        paragraphs.append("".join(parts))
    return "\n".join(paragraphs).strip("\n"), title


def html_plain_text(html: str) -> str:
    """Every piece of visible text in an HTML file, one block per line, for the files trafilatura
    returns nothing for (a fragment such as `<p>...</p>`, a page that is mostly script)."""
    import lxml.html
    from lxml.etree import ParserError

    try:
        root = lxml.html.fromstring(html)
    except (ParserError, ValueError):
        return ""
    for node in root.xpath("//script|//style|//noscript|//template"):
        node.drop_tree()
    lines = (" ".join(line.split()) for line in root.text_content().splitlines())
    return "\n".join(line for line in lines if line)


_OCR: dict[str, Any] = {}
_OCR_LOCK = threading.Lock()


def ocr_image(image: Any) -> str:
    """The text RapidOCR reads in a picture (a rendered page as a numpy array, or a file's bytes), one line per text box;
    "" when RapidOCR is not installed. One engine, loaded once, used by one thread at a time."""
    if not installed("rapidocr"):
        return ""
    with _OCR_LOCK:
        if "engine" not in _OCR:
            import logging as _logging

            from rapidocr import RapidOCR

            _logging.getLogger("RapidOCR").setLevel(_logging.WARNING)
            _OCR["engine"] = RapidOCR()
        result = _OCR["engine"](image)
    return "\n".join(t for t in (result.txts or ()) if t.strip())


def office_to_text(path: Path) -> tuple[str, str]:
    """(text, title) of a PowerPoint, Excel or EPUB file, through MarkItDown, as Markdown."""
    from markitdown import MarkItDown

    result = MarkItDown().convert(str(path))
    return _normalize_lines(result.text_content or ""), (getattr(result, "title", None) or "").strip()


def read_file(path: Path, data: bytes, max_pdf_pages: int, ocr: bool = True) -> FileText:
    """A file's text. With `ocr`, a PDF page with no text layer (a scan) and a picture are read with
    RapidOCR when it is installed; office files need MarkItDown (local.SUPPORTED lists only what can be read)."""
    from .fetch import html_to_text, pdf_to_text

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text, offsets = pdf_to_text(data, max_pdf_pages, ocr=ocr_image if ocr and installed("rapidocr") else None)
        return FileText("pdf", path.name, text, offsets)
    if suffix in IMAGE_SUFFIXES:
        return FileText("image", path.name, ocr_image(data) if ocr else "")
    if suffix in OFFICE_SUFFIXES:
        text, title = office_to_text(path)
        return FileText("office", title or path.name, text)
    if suffix == ".docx":
        text, title = docx_to_text(data)
        return FileText("docx", title or path.name, text)
    if suffix in HTML_SUFFIXES:
        html = _decode(data)
        text, title = html_to_text(html, file_url(str(path)))
        if not text.strip():  # a fragment, or a page trafilatura cannot parse: its plain text, not nothing
            text = html_plain_text(html)
        return FileText("html", title or path.name, text)
    text = _normalize_lines(_decode(data))
    heading = re.search(r"^#\s+(.+)$", text, re.MULTILINE) if suffix in (".md", ".markdown") else None
    return FileText("text", heading.group(1).strip() if heading else path.name, text)


# ---------------------------------------------------------------------------
# The index
# ---------------------------------------------------------------------------


def index_path(settings: Settings) -> Path:
    return Path(settings.index_file).expanduser() if settings.index_file else config_dir() / "index.sqlite3"


@dataclass
class IndexReport:
    files: int = 0
    added: int = 0
    updated: int = 0
    removed: int = 0
    failed: list[str] = field(default_factory=list)
    empty: list[str] = field(default_factory=list)  # read, but no text in them (a scanned PDF has none)

    @property
    def changed(self) -> int:
        return self.added + self.updated + self.removed

    def summary(self) -> str:
        parts = [f"{self.files} file" if self.files == 1 else f"{self.files} files"]
        if self.changed:
            parts.append(f"{self.added} new, {self.updated} changed, {self.removed} removed")
        if self.failed:
            parts.append(f"{len(self.failed)} could not be read")
        if self.empty:
            why = "no text found" if installed("rapidocr") else "a scanned PDF needs OCR: uv sync --extra ocr"
            parts.append(f"{len(self.empty)} with no text ({why})")
        return ", ".join(parts)


class LocalIndex:
    """Full-text index of files in the user's folders. Thread-safe; call it from worker threads."""

    def __init__(self, path: Path, settings: Settings):
        self.path = path
        self.settings = settings
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS files (
                path TEXT PRIMARY KEY, folder TEXT, mtime REAL, size INTEGER, sha1 TEXT,
                kind TEXT, page_offsets TEXT, doc_id INTEGER, indexed_at REAL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(
                title, text, tokenize = 'unicode61 remove_diacritics 2'
            );
            -- without it, a search compares every match with every file (minutes for big folders)
            CREATE INDEX IF NOT EXISTS files_doc_id ON files(doc_id);
            -- passage vectors for search by meaning (float32, unit length)
            CREATE TABLE IF NOT EXISTS chunks (doc_id INTEGER, start INTEGER, vec BLOB);
            CREATE INDEX IF NOT EXISTS chunks_doc ON chunks(doc_id);
            CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
            """
        )
        self._vectors: tuple | None = None  # (doc_ids, starts, matrix), loaded on the first search

    @cached_property
    def embedder(self) -> Embedder | None:
        """The model, loaded on first use (never while holding the lock)."""
        embedder = load_embedder(self.settings.embedding_model)
        if embedder:
            self._use_model(embedder.name)
        return embedder

    def _use_model(self, name: str) -> None:
        """Vectors from another model cannot be compared: drop them (update() makes new ones)."""
        with self._lock, self.db:
            row = self.db.execute("SELECT value FROM meta WHERE key = 'embedding_model'").fetchone()
            if row and row[0] == name:
                return
            self.db.execute("DELETE FROM chunks")
            self.db.execute("INSERT OR REPLACE INTO meta VALUES ('embedding_model', ?)", (name,))
            self._vectors = None

    def _embed(self, title: str, text: str) -> list[tuple[int, bytes]]:
        """(start, vector) for each passage; a file with no text gets one vector for its title."""
        if not self.embedder:
            return []
        parts = chunks(text) or [(0, "")]
        vectors = self.embedder.encode([f"{title}\n{part}" for _, part in parts])
        return [(start, vec.tobytes()) for (start, _), vec in zip(parts, vectors, strict=True)]

    def _store_vectors(self, doc_id: int, vectors: list[tuple[int, bytes]]) -> None:
        self.db.executemany("INSERT INTO chunks VALUES (?, ?, ?)", [(doc_id, start, vec) for start, vec in vectors])
        self._vectors = None

    def close(self) -> None:
        self.db.close()

    # --- updating -----------------------------------------------------------

    def update(self, folders: list[str], on_file: Callable[[str], None] | None = None) -> IndexReport:
        report = IndexReport()
        max_bytes = int(self.settings.max_file_mb * 1_000_000)
        for folder in (normalize_folder(f) for f in folders):
            if not Path(folder).exists():
                report.failed.append(f"{folder} (not found)")
                continue
            seen = set()
            for path in iter_files(folder, max_bytes):
                key = str(path)
                seen.add(key)
                report.files += 1
                try:
                    outcome, empty = self._update_file(path, folder)
                except Exception as exc:  # one unreadable file must not stop indexing
                    logger.info("could not index %s: %s", path, exc)
                    report.failed.append(f"{path} ({type(exc).__name__})")
                    continue
                if empty:
                    report.empty.append(key)
                if outcome == "added":
                    report.added += 1
                elif outcome == "updated":
                    report.updated += 1
                if outcome and on_file:
                    on_file(key)
            with self._lock:
                rows = self.db.execute("SELECT path FROM files WHERE folder = ?", (folder,)).fetchall()
            for (key,) in rows:
                if key not in seen:
                    self._delete(key)
                    report.removed += 1
        self._embed_missing()
        return report

    def _embed_missing(self) -> None:
        """Vectors for files indexed before search by meaning existed, or under another model."""
        if not self.embedder:
            return
        with self._lock:
            missing = self.db.execute(
                "SELECT doc_id FROM files WHERE doc_id NOT IN (SELECT DISTINCT doc_id FROM chunks)"
            ).fetchall()
        for (doc_id,) in missing:
            with self._lock:
                row = self.db.execute("SELECT title, text FROM docs WHERE rowid = ?", (doc_id,)).fetchone()
            if not row:
                continue
            vectors = self._embed(*row)
            with self._lock, self.db:
                self._store_vectors(doc_id, vectors)

    def _update_file(self, path: Path, folder: str) -> tuple[str | None, bool]:
        """("added", "updated" or None when unchanged; whether the file was read and had no text)."""
        stat = path.stat()
        key = str(path)
        with self._lock:
            row = self.db.execute("SELECT mtime, size, sha1 FROM files WHERE path = ?", (key,)).fetchone()
        if row and row[0] == stat.st_mtime and row[1] == stat.st_size:
            return None, False
        data = path.read_bytes()
        digest = hashlib.sha1(data).hexdigest()
        if row and row[2] == digest:  # touched but not changed
            with self._lock, self.db:
                self.db.execute("UPDATE files SET mtime = ?, size = ? WHERE path = ?", (stat.st_mtime, stat.st_size, key))
            return None, False
        content = read_file(path, data, self.settings.local_max_pdf_pages, ocr=self.settings.ocr == "auto")
        vectors = self._embed(content.title, content.text)  # outside the lock: searches go on meanwhile
        with self._lock, self.db:
            if row:
                self._delete_locked(key)
            cursor = self.db.execute("INSERT INTO docs (title, text) VALUES (?, ?)", (content.title, content.text))
            self._store_vectors(cursor.lastrowid, vectors)
            self.db.execute(
                "INSERT INTO files VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (key, folder, stat.st_mtime, stat.st_size, digest, content.kind, json.dumps(content.page_offsets),
                 cursor.lastrowid, time.time()),
            )
        return ("updated" if row else "added"), not content.text.strip()

    def _delete(self, key: str) -> None:
        with self._lock, self.db:
            self._delete_locked(key)

    def _delete_locked(self, key: str) -> None:
        row = self.db.execute("SELECT doc_id FROM files WHERE path = ?", (key,)).fetchone()
        if row:
            self.db.execute("DELETE FROM docs WHERE rowid = ?", (row[0],))
            self.db.execute("DELETE FROM chunks WHERE doc_id = ?", (row[0],))
            self.db.execute("DELETE FROM files WHERE path = ?", (key,))
            self._vectors = None

    def forget_folder(self, folder: str) -> int:
        folder = normalize_folder(folder)
        with self._lock:
            keys = [k for (k,) in self.db.execute("SELECT path FROM files WHERE folder = ?", (folder,))]
        for key in keys:
            self._delete(key)
        return len(keys)

    def stats(self) -> dict[str, int]:
        with self._lock:
            return dict(self.db.execute("SELECT folder, COUNT(*) FROM files GROUP BY folder").fetchall())

    # --- reading ------------------------------------------------------------

    def search(self, query: str, folders: list[str], limit: int) -> list[SearchHit]:
        """Files for the query, best first.

        A file qualifies when it contains at least half of the query's words (`local_min_match`)
        or, with the model, when one of its passages is close in meaning to the query
        (`local_min_similarity`): matching one common word is not a reason to read it. Qualifying
        files are ranked by reciprocal rank fusion of the keyword and meaning rankings.
        """
        terms = query_terms(query)
        if not folders or not (terms or self.embedder):
            return []
        folders = [normalize_folder(f) for f in folders]
        files = [Path(f).is_file() for f in folders]  # a source that is one file matches only itself
        inside = " OR ".join("path = ?" if one else "path LIKE ? ESCAPE '\\'" for one in files)
        patterns = [f if one else _like_prefix(f.rstrip(os.sep) + os.sep) for f, one in zip(folders, files, strict=True)]

        keyword_rank: dict[int, int] = {}
        snippets: dict[int, str] = {}
        coverages: dict[int, float] = {}
        qualifies: set[int] = set()
        if terms:
            sql = (
                "SELECT f.doc_id, d.title, d.text, snippet(docs, 1, '', '', ' ... ', 20) FROM docs d "
                f"JOIN files f ON f.doc_id = d.rowid WHERE docs MATCH ? AND ({inside.replace('path', 'f.path')}) "
                "ORDER BY bm25(docs, 2.0, 1.0) LIMIT ?"
            )
            with self._lock:
                try:
                    rows = self.db.execute(sql, (fts_query(terms), *patterns, limit * 10)).fetchall()
                except sqlite3.OperationalError as exc:
                    logger.info("local search failed for %r: %s", query, exc)
                    rows = []
            for rank, (doc_id, title, text, snippet) in enumerate(rows):
                keyword_rank[doc_id] = rank
                snippets[doc_id] = " ".join(snippet.split())
                coverages[doc_id] = coverage(terms, f"{title} {text}")
                if coverages[doc_id] >= self.settings.local_min_match:
                    qualifies.add(doc_id)

        meaning_rank: dict[int, int] = {}
        passages: dict[int, int] = {}  # doc_id -> start of its closest passage
        if self.embedder:
            with self._lock:
                allowed = [d for (d,) in self.db.execute(f"SELECT doc_id FROM files WHERE {inside}", patterns)]
            for rank, (doc_id, start, similarity) in enumerate(self._closest(query, allowed, limit * 10)):
                meaning_rank[doc_id] = rank
                passages[doc_id] = start
                if similarity >= self.settings.local_min_similarity:
                    qualifies.add(doc_id)

        def fused(doc_id: int) -> tuple[float, float]:
            score = sum(1 / (RRF_K + ranks[doc_id]) for ranks in (keyword_rank, meaning_rank) if doc_id in ranks)
            return score, coverages.get(doc_id, 0.0)  # a tie goes to the file with more of the query's words

        best = sorted(qualifies, key=fused, reverse=True)[:limit]
        hits = []
        for doc_id in best:
            with self._lock:
                path, title, text = self.db.execute(
                    "SELECT f.path, d.title, d.text FROM files f JOIN docs d ON d.rowid = f.doc_id WHERE f.doc_id = ?",
                    (doc_id,),
                ).fetchone()
            snippet = snippets.get(doc_id) or _excerpt(text, passages.get(doc_id, 0))
            label = self._label(path, folders, title)
            hits.append(SearchHit(url=file_url(path), title=label, snippet=snippet, provider="local"))
        return hits

    def _closest(self, query: str, allowed: list[int], n: int) -> list[tuple[int, int, float]]:
        """(doc_id, passage start, cosine similarity) of the files with the passages closest to the query."""
        with self._lock:
            if self._vectors is None:
                rows = self.db.execute("SELECT doc_id, start, vec FROM chunks").fetchall()
                dim = len(rows[0][2]) // 4 if rows else 0
                self._vectors = (
                    np.array([r[0] for r in rows], dtype=np.int64),
                    np.array([r[1] for r in rows], dtype=np.int64),
                    np.frombuffer(b"".join(r[2] for r in rows), dtype=np.float32).reshape(len(rows), dim),
                )
            doc_ids, starts, matrix = self._vectors
        if not len(doc_ids):
            return []
        similarities = matrix @ self.embedder.encode([query])[0]
        similarities[~np.isin(doc_ids, allowed)] = -1
        out, seen = [], set()
        for i in np.argsort(-similarities):
            if similarities[i] < 0 or len(out) >= n:
                break
            if doc_ids[i] not in seen:
                seen.add(doc_ids[i])
                out.append((int(doc_ids[i]), int(starts[i]), float(similarities[i])))
        return out

    @staticmethod
    def _label(path: str, folders: list[str], title: str) -> str:
        for folder in folders:
            if under(path, folder):
                relative = Path(path).name if path == folder else Path(os.path.relpath(path, folder)).as_posix()
                return relative if title in ("", Path(path).name) else f"{title} ({relative})"
        return title or Path(path).name

    def load(self, url: str) -> Document | None:
        key = path_of(url)
        with self._lock:
            row = self.db.execute(
                "SELECT f.kind, f.page_offsets, f.folder, d.title, d.text FROM files f JOIN docs d ON d.rowid = f.doc_id "
                "WHERE f.path = ?",
                (key,),
            ).fetchone()
        if not row:
            return None
        kind, offsets, folder, title, text = row
        return Document(
            url=url,
            title=self._label(key, [folder], title),
            text=text,
            kind=kind,
            page_offsets=json.loads(offsets or "[]"),
        )


_TERM_RE = re.compile(r"[^\W_]+", re.UNICODE)
_QUERY_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how", "in", "is", "it", "of", "on", "or",
        "that", "the", "this", "to", "was", "what", "when", "where", "which", "who", "why", "with", "do", "does",
        "did", "i", "my", "me", "we", "our", "you", "your",
    }
)


def _excerpt(text: str, start: int, chars: int = 300) -> str:
    return " ".join(text[start : start + chars].split())


def _like_prefix(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def query_terms(query: str) -> list[str]:
    """The query's words as prefixes, so "released" also finds "release" and "releases"."""
    terms = []
    for word in _TERM_RE.findall(query.lower()):
        if word in _QUERY_STOPWORDS or (len(word) < 2 and not word.isdigit()):
            continue
        terms.append(word[: max(4, len(word) - 3)] if len(word) >= 6 else word)
    return list(dict.fromkeys(terms))[:16]


def fts_query(terms: list[str]) -> str:
    """A safe FTS5 query: any of the terms, as prefixes (ranked by BM25)."""
    return " OR ".join(f'"{t}"*' for t in terms)


def coverage(terms: list[str], text: str) -> float:
    """Share of the terms (prefixes) that occur in the text."""
    words = sorted(set(_TERM_RE.findall(text.lower())))

    def present(term: str) -> bool:
        i = bisect.bisect_left(words, term)
        return i < len(words) and words[i].startswith(term)

    return sum(map(present, terms)) / len(terms) if terms else 0.0


# ---------------------------------------------------------------------------
# Tools for the research pipeline
# ---------------------------------------------------------------------------


class LocalTools:
    """Search and read the user's folders, with the same interface as the web tools."""

    def __init__(self, settings: Settings, folders: list[str], index: LocalIndex | None = None):
        self.settings = settings
        self.folders = [normalize_folder(f) for f in folders]
        self.index = index or LocalIndex(index_path(settings), settings)
        self._updated = False

    async def refresh(self, ctx: RunContext) -> IndexReport:
        """Bring the index up to date with the folders (once per pipeline)."""
        ctx.emit("stage", "Checking your folders for changes")
        report = await asyncio.to_thread(self.index.update, self.folders)
        self._updated = True
        ctx.emit("stage", f"Your folders: {report.summary()}")
        return report

    async def search(self, ctx: RunContext, query: str, limit: int | None = None) -> list[SearchHit]:
        hits = await asyncio.to_thread(
            self.index.search, query, self.folders, limit or self.settings.search_results_per_query
        )
        ctx.stats.searches += 1
        ctx.saw_file_text(*(f"{h.title} {h.snippet}" for h in hits))  # the planner sees these
        return hits

    async def fetch(self, ctx: RunContext, url: str, title_hint: str = "") -> Document | None:
        doc = await asyncio.to_thread(self.index.load, url)
        if doc:
            ctx.stats.pages_fetched += 1
            ctx.saw_file_text(doc.title, doc.text)
        return doc


def is_local_server(base_url: str) -> bool:
    """True when a model server runs on this machine or the local network."""
    host = urlsplit(base_url).hostname or ""
    if host in ("localhost", "") or host.endswith((".local", ".lan", ".internal")):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_loopback or ip.is_private or ip.is_link_local
