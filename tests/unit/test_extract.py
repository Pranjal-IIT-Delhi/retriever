"""Page extraction in worker processes (retriever.extract), and its fallback in this process."""

import asyncio
import threading
import time

import pytest

from retriever import extract
from retriever.fetch import html_to_text

PAGE = "<html><head><title>Eiffel Tower</title></head><body><article><h1>Eiffel Tower</h1>" + (
    "<p>The Eiffel Tower is a wrought-iron lattice tower in Paris. It is 330 metres tall.</p>" * 20
) + "</article></body></html>"


@pytest.fixture(autouse=True)
def fresh_pool():
    extract.shutdown()
    yield
    extract.shutdown()


def test_worker_count():
    assert extract.worker_count(0) == 0
    assert extract.worker_count(3) == 3
    assert 0 <= extract.worker_count(-1) <= 4


@pytest.mark.asyncio
async def test_pages_are_extracted_in_worker_processes():
    text, title = await extract.run(1, html_to_text, PAGE, "https://example.org/eiffel")
    assert "330 metres" in text and title == "Eiffel Tower"
    assert extract._pool is not None and not extract._pool_failed  # a worker did it, not the fallback
    texts = await asyncio.gather(*(extract.run(1, html_to_text, PAGE, f"https://example.org/{i}") for i in range(4)))
    assert all("330 metres" in t for t, _ in texts)


def _slow_square(x: int) -> int:
    time.sleep(0.05)
    return x * x


@pytest.mark.asyncio
async def test_without_workers_pages_take_turns(monkeypatch):
    """With no worker processes, extraction runs in threads one call at a time: pages read at once
    would otherwise fight for the GIL and every page would finish late."""
    running, most = 0, 0
    lock = threading.Lock()

    def counted(x: int) -> int:
        nonlocal running, most
        with lock:
            running += 1
            most = max(most, running)
        try:
            return _slow_square(x)
        finally:
            with lock:
                running -= 1

    assert await asyncio.gather(*(extract.run(0, counted, i) for i in range(5))) == [0, 1, 4, 9, 16]
    assert most == 1 and extract._pool is None


@pytest.mark.asyncio
async def test_a_pool_that_cannot_start_falls_back(monkeypatch):
    def broken(*args, **kwargs):
        raise OSError("no processes here")

    monkeypatch.setattr(extract, "ProcessPoolExecutor", broken)
    text, _ = await extract.run(2, html_to_text, PAGE, "https://example.org/eiffel")
    assert "330 metres" in text and extract._pool_failed
