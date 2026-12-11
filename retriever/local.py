"""Your own folders as a source: an on-disk index, searched before the web.

Files are read into the same `Document` shape as web pages (plain text, with page offsets for
PDFs), so passage selection, extraction, quote checks and answer checks work unchanged. A quote
from a file is checked against that file's text, and its citation names the file, the page
(PDF) or the line (text and Markdown).

The index is one SQLite file with a full-text (FTS5) table, both in Python's standard library.
Only files whose size or modification time changed are read again; unchanged content (same
hash) is not re-indexed.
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
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from .config import Settings, config_dir
from .context import RunContext
from .models import Document, SearchHit

logger = logging.getLogger("retriever.local")

TEXT_SUFFIXES = {".txt", ".text", ".md", ".markdown", ".rst", ".org", ".tex"}
HTML_SUFFIXES = {".html", ".htm"}
SUPPORTED = TEXT_SUFFIXES | HTML_SUFFIXES | {".pdf", ".docx"}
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


def iter_files(folder: str, max_bytes: int) -> Iterator[Path]:
    """Supported files under `folder`, skipping hidden folders and build or package folders."""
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
    kind: str  # "text", "html", "pdf" or "docx"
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


def read_file(path: Path, data: bytes, max_pdf_pages: int) -> FileText:
    from .fetch import html_to_text, pdf_to_text

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text, offsets = pdf_to_text(data, max_pdf_pages)
        return FileText("pdf", path.name, text, offsets)
    if suffix == ".docx":
        text, title = docx_to_text(data)
        return FileText("docx", title or path.name, text)
    if suffix in HTML_SUFFIXES:
        text, title = html_to_text(_decode(data), file_url(str(path)))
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

    @property
    def changed(self) -> int:
        return self.added + self.updated + self.removed

    def summary(self) -> str:
        parts = [f"{self.files} file" if self.files == 1 else f"{self.files} files"]
        if self.changed:
            parts.append(f"{self.added} new, {self.updated} changed, {self.removed} removed")
        if self.failed:
            parts.append(f"{len(self.failed)} could not be read")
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
            """
        )

    def close(self) -> None:
        self.db.close()

    # --- updating -----------------------------------------------------------

    def update(self, folders: list[str], on_file: Callable[[str], None] | None = None) -> IndexReport:
        report = IndexReport()
        max_bytes = int(self.settings.max_file_mb * 1_000_000)
        for folder in (normalize_folder(f) for f in folders):
            if not Path(folder).is_dir():
                report.failed.append(f"{folder} (folder not found)")
                continue
            seen = set()
            for path in iter_files(folder, max_bytes):
                key = str(path)
                seen.add(key)
                report.files += 1
                try:
                    outcome = self._update_file(path, folder)
                except Exception as exc:  # one unreadable file must not stop indexing
                    logger.info("could not index %s: %s", path, exc)
                    report.failed.append(f"{path} ({type(exc).__name__})")
                    continue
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
        return report

    def _update_file(self, path: Path, folder: str) -> str | None:
        stat = path.stat()
        key = str(path)
        with self._lock:
            row = self.db.execute("SELECT mtime, size, sha1 FROM files WHERE path = ?", (key,)).fetchone()
        if row and row[0] == stat.st_mtime and row[1] == stat.st_size:
            return None
        data = path.read_bytes()
        digest = hashlib.sha1(data).hexdigest()
        if row and row[2] == digest:  # touched but not changed
            with self._lock, self.db:
                self.db.execute("UPDATE files SET mtime = ?, size = ? WHERE path = ?", (stat.st_mtime, stat.st_size, key))
            return None
        content = read_file(path, data, self.settings.local_max_pdf_pages)
        with self._lock, self.db:
            if row:
                self._delete_locked(key)
            cursor = self.db.execute("INSERT INTO docs (title, text) VALUES (?, ?)", (content.title, content.text))
            self.db.execute(
                "INSERT INTO files VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (key, folder, stat.st_mtime, stat.st_size, digest, content.kind, json.dumps(content.page_offsets),
                 cursor.lastrowid, time.time()),
            )
        return "updated" if row else "added"

    def _delete(self, key: str) -> None:
        with self._lock, self.db:
            self._delete_locked(key)

    def _delete_locked(self, key: str) -> None:
        row = self.db.execute("SELECT doc_id FROM files WHERE path = ?", (key,)).fetchone()
        if row:
            self.db.execute("DELETE FROM docs WHERE rowid = ?", (row[0],))
            self.db.execute("DELETE FROM files WHERE path = ?", (key,))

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
        """Files matching the query, best first. A file must contain at least half of the query's
        words (`local_min_match`): matching one common word is not a reason to read it."""
        terms = query_terms(query)
        if not terms or not folders:
            return []
        folders = [normalize_folder(f) for f in folders]
        inside = " OR ".join(["f.path LIKE ? ESCAPE '\\'"] * len(folders))
        patterns = [_like_prefix(f.rstrip(os.sep) + os.sep) for f in folders]
        sql = (
            "SELECT f.path, d.title, d.text, snippet(docs, 1, '', '', ' ... ', 20) FROM docs d "
            f"JOIN files f ON f.doc_id = d.rowid WHERE docs MATCH ? AND ({inside}) "
            "ORDER BY bm25(docs, 2.0, 1.0) LIMIT ?"
        )
        with self._lock:
            try:
                rows = self.db.execute(sql, (fts_query(terms), *patterns, limit * 4)).fetchall()
            except sqlite3.OperationalError as exc:
                logger.info("local search failed for %r: %s", query, exc)
                return []
        hits = []
        for path, title, text, snippet in rows:
            if coverage(terms, f"{title} {text}") < self.settings.local_min_match:
                continue
            label = self._label(path, folders, title)
            hits.append(SearchHit(url=file_url(path), title=label, snippet=" ".join(snippet.split()), provider="local"))
            if len(hits) >= limit:
                break
        return hits

    @staticmethod
    def _label(path: str, folders: list[str], title: str) -> str:
        for folder in folders:
            if under(path, folder):
                relative = Path(os.path.relpath(path, folder)).as_posix()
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
