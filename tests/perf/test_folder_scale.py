"""Folder search at scale: is "searching your files is fast" true for a big folder?

Measured 2026-12-11 on 20,000 small notes: first index ~20 s, check for changes ~0.4 s, a search
0.05 s (73 s before files.doc_id was indexed). With search by meaning (2026-12-12): first index
39 s (25 s keywords only), check for changes 0.44 s, first search 0.22 s (loads the vectors),
then 0.08 s. The limits below are several times those, so a slower machine passes and a
regression like the missing index does not.
"""

from __future__ import annotations

import time

import pytest

from retriever.config import Settings
from retriever.local import LocalIndex
from retriever.semantic import load_embedder

FILES = 20_000

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def big_folder(tmp_path_factory):
    root = tmp_path_factory.mktemp("big") / "notes"
    for i in range(FILES):
        folder = root / f"d{i // 500}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"note{i}.md").write_text(
            f"# Note {i}\n\n" + f"Meeting {i} about budget item {i * 7} and the falcon kite {i % 97}.\n" * 20,
            encoding="utf-8",
        )
    return root


def timed(fn):
    started = time.perf_counter()
    result = fn()
    return result, time.perf_counter() - started


@pytest.mark.parametrize("search", ["keywords", "hybrid"])
def test_a_big_folder_is_indexed_refreshed_and_searched_in_time(big_folder, settings, tmp_path, search):
    if search == "hybrid":
        settings = settings.model_copy(update={"embedding_model": Settings.model_fields["embedding_model"].default})
        if load_embedder(settings.embedding_model) is None:
            pytest.skip("the embedding model could not be downloaded")
    index = LocalIndex(tmp_path / "index.sqlite3", settings)
    report, first = timed(lambda: index.update([str(big_folder)]))
    assert report.added == FILES
    _, refresh = timed(lambda: index.update([str(big_folder)]))
    hits, search_time = timed(lambda: index.search("falcon kite budget", [str(big_folder)], 8))
    _, again = timed(lambda: index.search("meeting about the kite", [str(big_folder)], 8))
    print(f"\n{FILES} files, {search}: first index {first:.1f} s, refresh {refresh:.2f} s, "
          f"first search {search_time:.3f} s, next search {again:.3f} s")
    assert len(hits) == 8
    assert first < (240 if search == "hybrid" else 120), f"first index took {first:.0f} s"
    assert refresh < 5, f"checking {FILES} files for changes took {refresh:.1f} s"
    assert search_time < 3, f"the first search took {search_time:.2f} s"
    assert again < 1, f"a search took {again:.2f} s"
