"""Search by meaning for the user's folders: small static word vectors (Model2Vec).

Keyword search (FTS5/BM25) finds exact names and codes but misses synonyms: a file that says
"span" does not match a question about "wingspan". A static embedding model fixes that cheaply:
about 30 MB, no PyTorch, thousands of passages a second on a CPU. Files are split into passages,
each passage gets a vector, and a search compares the query with every passage
(retriever/local.py fuses this ranking with the keyword one).

The model downloads once from Hugging Face. Without it (offline, or `RETRIEVER_EMBEDDING_MODEL`
set to empty) search falls back to keywords only.

The same vectors rank passages inside pages and files (retriever/evidence.py), next to BM25.
"""

from __future__ import annotations

import logging
import re
import threading
from functools import cache

import numpy as np

logger = logging.getLogger("retriever.semantic")

CHUNK_CHARS = 600
MAX_CHUNKS_PER_FILE = 5000
_PARAGRAPH_RE = re.compile(r"[^\n]*\S[^\n]*(?:\n[^\n]*\S[^\n]*)*")  # a run of non-blank lines


class Embedder:
    """Turns texts into unit-length vectors. Subclass `_encode` for another model (tests use a fake)."""

    name = ""

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = np.asarray(self._encode(texts), dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.where(norms == 0, 1, norms)

    def _encode(self, texts: list[str]):
        raise NotImplementedError


class StaticEmbedder(Embedder):
    def __init__(self, name: str, model) -> None:
        self.name = name
        self.model = model

    def _encode(self, texts: list[str]):
        return self.model.encode(texts)


_LOADING = threading.Lock()


def load_embedder(name: str) -> Embedder | None:
    """The named Model2Vec model, or None (with one warning) if it cannot be loaded. Callers at once
    (a warm-up and a search) share one load."""
    with _LOADING:
        return _load_embedder(name)


load_embedder.cache_clear = lambda: _load_embedder.cache_clear()  # type: ignore[attr-defined]


def _cached_snapshot(name: str) -> str:
    """The local folder of a Hugging Face model already downloaded, or `name` itself: loading from
    the folder skips the network check Hugging Face makes on every load (0.3 to 0.8 s)."""
    try:
        from huggingface_hub import snapshot_download

        return snapshot_download(name, local_files_only=True)
    except Exception:  # not downloaded yet, or a local path: load as named
        return name


@cache
def _load_embedder(name: str) -> Embedder | None:
    if not name:
        return None
    try:
        from model2vec import StaticModel

        return StaticEmbedder(name, StaticModel.from_pretrained(_cached_snapshot(name)))
    except Exception as exc:  # no network, no package, a bad name: fall back to keywords
        logger.warning("search by meaning is off (could not load %s: %s); using keywords only", name, exc)
        return None


RRF_K = 60  # the usual constant for reciprocal rank fusion (Cormack, Clarke and Buettcher, 2009)


def fuse(*rankings: list) -> list:
    """Reciprocal rank fusion: items ranked high in any list come first; ties keep first-seen order."""
    scores: dict = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking):
            scores[item] = scores.get(item, 0.0) + 1 / (RRF_K + rank)
    return sorted(scores, key=lambda item: -scores[item])


def chunks(text: str) -> list[tuple[int, str]]:
    """(start offset, passage) pairs: paragraphs, merged up to about CHUNK_CHARS and split when longer."""
    out: list[tuple[int, str]] = []
    start, current = 0, ""
    for m in _PARAGRAPH_RE.finditer(text):
        para = m.group(0)
        if current and len(current) + len(para) > CHUNK_CHARS:
            out.append((start, current))
            current = ""
        if not current:
            start = m.start()
        current = f"{current}\n\n{para}" if current else para
        while len(current) > CHUNK_CHARS * 2:  # one very long paragraph: cut at a space
            cut = current.rfind(" ", 0, CHUNK_CHARS) + 1 or CHUNK_CHARS
            out.append((start, current[:cut]))
            start += cut
            current = current[cut:]
    if current:
        out.append((start, current))
    return out[:MAX_CHUNKS_PER_FILE]
