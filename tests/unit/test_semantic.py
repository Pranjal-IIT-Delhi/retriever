"""Search by meaning: passages, rank fusion, the hybrid file search and passage ranking.

Most tests use a tiny fake model whose vectors are concepts, so they run offline and say
exactly what is expected. The last test uses the real model on the eval folder (it downloads
once, about 30 MB, and is skipped when it cannot).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from retriever import evidence, local
from retriever.config import Settings
from retriever.evidence import hybrid_rank, split_passages
from retriever.local import LocalIndex
from retriever.models import Document
from retriever.semantic import CHUNK_CHARS, Embedder, chunks, fuse, load_embedder

ROOT = Path(__file__).resolve().parents[2]

# Words that mean the same thing share a dimension; any other word gets no vector.
CONCEPTS = {
    "car": 0, "automobile": 0, "vehicle": 0,
    "cost": 1, "price": 1, "purchased": 1, "paid": 1,
    "relocate": 2, "moved": 2, "relocation": 2,
    "headquarters": 3, "office": 3,
    "bread": 4, "sourdough": 4, "rise": 4,
}


class ConceptEmbedder(Embedder):
    name = "concepts"

    def __init__(self) -> None:
        self.calls = 0

    def _encode(self, texts):
        self.calls += 1
        out = np.zeros((len(texts), 8), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in text.lower().replace(".", " ").replace("?", " ").split():
                if word in CONCEPTS:
                    out[row, CONCEPTS[word]] += 1
        return out


@pytest.fixture
def concepts(monkeypatch):
    embedder = ConceptEmbedder()

    def fake_load(name):
        return embedder if name else None

    monkeypatch.setattr(local, "load_embedder", fake_load)
    monkeypatch.setattr(evidence, "load_embedder", fake_load)
    return embedder


@pytest.fixture
def notes(tmp_path):
    root = tmp_path / "notes"
    root.mkdir()
    (root / "garage.md").write_text("# Garage\n\nThe automobile was purchased for 12,000 euros.\n", encoding="utf-8")
    (root / "move.md").write_text("# Company news\n\nIn 2019 we moved our main office to Oslo.\n", encoding="utf-8")
    (root / "bread.md").write_text("# Baking\n\nSourdough needs a long rise overnight.\n", encoding="utf-8")
    return root


def meaning_settings(settings):
    return settings.model_copy(update={"embedding_model": "concepts"})


# --- passages and fusion ---------------------------------------------------------------------


def test_every_paragraph_becomes_a_passage_including_the_last():
    text = "Title line\n\nFirst paragraph.\n\nLast paragraph, and the file ends with a newline.\n"
    parts = chunks(text)
    joined = " ".join(part for _, part in parts)
    assert "Last paragraph" in joined  # a bug once dropped it
    for start, part in parts:
        assert text[start:].startswith(part[:10])


def test_long_text_is_cut_into_passages_that_point_back_into_it():
    text = "\n\n".join(f"Paragraph {i}. " + "word " * 60 for i in range(20)) + "\n\n" + "x " * 2000
    parts = chunks(text)
    assert len(parts) > 10
    assert all(len(part) <= CHUNK_CHARS * 2 for _, part in parts)
    for start, part in parts:
        assert text[start : start + len(part)] == part


def test_rank_fusion_rewards_agreement_between_rankings():
    assert fuse(["a", "b"], ["b", "c"])[0] == "b"  # second and first beats first and missing
    assert set(fuse(["a"], ["z"])) == {"a", "z"}


# --- the file search -------------------------------------------------------------------------


def test_a_file_saying_it_in_other_words_is_found(settings, concepts, notes, tmp_path):
    index = LocalIndex(tmp_path / "i.sqlite3", meaning_settings(settings))
    index.update([str(notes)])
    hits = index.search("What did the car cost?", [str(notes)], 5)  # no word in common with garage.md
    assert [Path(h.url).name for h in hits] == ["garage.md"]
    assert "12,000" in hits[0].snippet
    hits = index.search("When did the headquarters relocate?", [str(notes)], 5)
    assert [Path(h.url).name for h in hits] == ["move.md"]


def test_keywords_alone_miss_it(settings, notes, tmp_path):
    index = LocalIndex(tmp_path / "i.sqlite3", settings)  # the tests' settings have no model
    index.update([str(notes)])
    assert index.search("What did the car cost?", [str(notes)], 5) == []


def test_an_unrelated_question_finds_no_file(settings, concepts, notes, tmp_path):
    index = LocalIndex(tmp_path / "i.sqlite3", meaning_settings(settings))
    index.update([str(notes)])
    assert index.search("What is the capital of Portugal?", [str(notes)], 5) == []


def test_exact_words_still_find_a_file_the_model_cannot_place(settings, concepts, notes, tmp_path):
    (notes / "pump.md").write_text("# Pump\n\nThe pump shows ERR-4521 when the filter is blocked.\n", encoding="utf-8")
    index = LocalIndex(tmp_path / "i.sqlite3", meaning_settings(settings))
    index.update([str(notes)])
    assert [Path(h.url).name for h in index.search("pump ERR-4521", [str(notes)], 5)] == ["pump.md"]


def test_files_outside_the_searched_folders_are_not_returned(settings, concepts, notes, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    (other / "van.md").write_text("A vehicle was paid for in cash.\n", encoding="utf-8")
    index = LocalIndex(tmp_path / "i.sqlite3", meaning_settings(settings))
    index.update([str(notes), str(other)])
    assert [Path(h.url).name for h in index.search("car cost", [str(notes)], 5)] == ["garage.md"]


def test_vectors_follow_changes_deletions_and_the_model(settings, concepts, notes, tmp_path):
    path = tmp_path / "i.sqlite3"
    index = LocalIndex(path, settings)  # indexed before search by meaning was turned on
    index.update([str(notes)])
    assert index.db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 0

    index = LocalIndex(path, meaning_settings(settings))
    index.update([str(notes)])  # nothing changed on disk, but the vectors are made now
    assert index.search("car price", [str(notes)], 5)

    (notes / "garage.md").unlink()
    index.update([str(notes)])
    assert index.search("car price", [str(notes)], 5) == []
    files = index.db.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    docs_with_vectors = index.db.execute("SELECT COUNT(DISTINCT doc_id) FROM chunks").fetchone()[0]
    assert files == docs_with_vectors == 2

    concepts.name = "another model"  # vectors from another model cannot be compared: made again
    index = LocalIndex(path, meaning_settings(settings))
    calls = concepts.calls
    index.update([str(notes)])
    assert concepts.calls > calls
    assert index.db.execute("SELECT value FROM meta WHERE key = 'embedding_model'").fetchone()[0] == "another model"


def test_without_the_model_search_falls_back_to_keywords(settings, notes, tmp_path, monkeypatch):
    monkeypatch.setattr(local, "load_embedder", lambda name: None)  # e.g. offline on first use
    index = LocalIndex(tmp_path / "i.sqlite3", meaning_settings(settings))
    index.update([str(notes)])
    assert [Path(h.url).name for h in index.search("sourdough rise", [str(notes)], 5)] == ["bread.md"]


def test_a_model_that_cannot_be_loaded_is_reported_once_and_skipped(caplog):
    load_embedder.cache_clear()
    with caplog.at_level("WARNING"):
        assert load_embedder("no-such-org/no-such-model-for-retriever-tests") is None
        assert load_embedder("no-such-org/no-such-model-for-retriever-tests") is None
    assert sum("keywords only" in r.message for r in caplog.records) == 1
    assert load_embedder("") is None


# --- passages inside pages and files ---------------------------------------------------------


def test_a_passage_in_other_words_reaches_the_candidates(settings, concepts):
    filler = "\n\n".join(f"The garage door was painted in {1990 + i} and the garage roof repaired." for i in range(30))
    doc = Document(url="https://example.org/a", title="A", text=filler + "\n\nThe automobile was purchased for 12,000 euros.")
    passages = split_passages(doc, 20)
    settings = meaning_settings(settings).model_copy(update={"bm25_candidates": 3})
    by_words = hybrid_rank("garage car cost", passages, settings.model_copy(update={"embedding_model": ""}))
    assert not any("12,000" in p.text for p in by_words)  # BM25 sees only "garage"
    assert any("12,000" in p.text for p in hybrid_rank("garage car cost", passages, settings))


# --- the real model on the eval folder -------------------------------------------------------

EXPECTED_FILE = {
    "local-founded": "history.html",
    "local-budget": "2026-q3-budget.md",
    "local-wingspan": "falcon-kite.md",
    "local-trip": "november-trade-fair.txt",
    "local-wingspan-feet": "falcon-kite.md",
    "both-country": "history.html",
    "both-trip-country": "november-trade-fair.txt",
    "both-nylon": "falcon-kite.md",
    "both-moon-years": "history.html",
}


@pytest.mark.slow
def test_the_real_model_finds_the_right_file_first_and_none_for_web_questions(settings, tmp_path):
    name = Settings.model_fields["embedding_model"].default
    if load_embedder(name) is None:
        pytest.skip(f"{name} could not be downloaded")
    folder = str((ROOT / "evals" / "folder").resolve())
    index = LocalIndex(tmp_path / "i.sqlite3", settings.model_copy(update={"embedding_model": name}))
    index.update([folder])
    questions = [json.loads(line) for line in (ROOT / "evals" / "folder_questions.jsonl").open(encoding="utf-8")]
    for q in questions:
        hits = index.search(q["question"], [folder], 5)
        if q["kind"] == "web":
            assert hits == [], q["id"]
        else:
            assert hits and Path(hits[0].url).name == EXPECTED_FILE[q["id"]], (q["id"], [h.title for h in hits])
