"""Turning downloaded pages into text, off the event loop and without the pages fighting each other.

Extraction (trafilatura for HTML, pypdfium2 for PDFs) is CPU work that holds Python's GIL, so 15
pages extracted at once in threads do not run side by side: they take turns, every page finishes
late, and the first good page arrives only when nearly all are done. Measured on four cores with 8
large Wikipedia pages (2026-12-18): one after another 3.7 s in all (the first page done in 0.5 s);
8 threads at once 12.6 s, the first page done after 6.3 s, which used up the 10 s reading budget;
a pool of 4 processes 1.3 s.

So pages are extracted in a small pool of worker processes (`extract_workers`), started once per
process and warmed at the start of a search, and each page goes to the next free worker. If the
pool cannot be started or breaks, extraction falls back to this process, one page at a time, so
the first page is still done first.
"""

from __future__ import annotations

import asyncio
import logging
import multiprocessing
import os
import signal
import threading
from collections.abc import Callable
from concurrent.futures import Future, ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from typing import Any

logger = logging.getLogger("retriever.extract")

_pool: ProcessPoolExecutor | None = None
_pool_workers = 0
_pool_failed = False
_pool_lock = threading.Lock()
_one_at_a_time = threading.Lock()  # the fallback: pages extracted in this process take turns


class StartedWhileImporting(RuntimeError):
    """A run was started by a script's top-level code while an extraction worker imported it."""


def check_not_importing_main() -> None:
    """Refuse to start a run in a process that is still importing the main script to become an
    extraction worker (spawn re-imports the script that started the pool). A script without
    `if __name__ == "__main__":` would otherwise start its run again in every worker, each of which
    would then extract in its own process; with this, the worker fails to start and the pool's
    owner extracts in its own process instead."""
    if getattr(multiprocessing.current_process(), "_inheriting", False):
        raise StartedWhileImporting(
            "a run was started while an extraction worker was importing the main script: put the script's "
            'top-level code under `if __name__ == "__main__":`')


def _ignore_interrupt() -> None:
    """Workers leave Ctrl+C to the main process, which stops the run and then the pool."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)


AUTO_CAP = 4  # extract_workers -1: at most this many


def cpu_count() -> int:
    """The logical CPUs this process may use (os.process_cpu_count where there is one: it counts
    only the CPUs the process is allowed on), at least 1."""
    counter = getattr(os, "process_cpu_count", None) or os.cpu_count
    return counter() or 1


def worker_count(setting: int) -> int:
    """The number of extraction processes for `extract_workers`: as set, or for -1 one fewer than
    the CPUs (the event loop and the rerankers need one), at most AUTO_CAP; 0 means none."""
    if setting >= 0:
        return setting
    return max(0, min(AUTO_CAP, cpu_count() - 1))


def _warm() -> bool:
    """Run in each worker: import the extractors once, so the first page does not pay for it."""
    import pypdfium2  # noqa: F401
    import trafilatura  # noqa: F401

    return True


def _get_pool(workers: int) -> ProcessPoolExecutor | None:
    global _pool, _pool_workers
    if workers <= 0 or _pool_failed:
        return None
    with _pool_lock:
        if _pool is None or _pool_workers != workers:
            if _pool is not None:
                _pool.shutdown(wait=False, cancel_futures=True)
            # spawn everywhere: a forked child of a process with threads (asyncio, onnxruntime) can hang
            _pool = ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn"),
                                        initializer=_ignore_interrupt)
            _pool_workers = workers
            for _ in range(workers):  # start every worker now rather than on the first pages
                _pool.submit(_warm).add_done_callback(_note_warm_failure)
        return _pool


def _note_warm_failure(future: Future) -> None:
    if future.cancelled():
        return
    exc = future.exception()
    if exc is not None:
        _give_up(exc)


def _give_up(exc: BaseException) -> None:
    """The pool cannot be used here (no process can start, or one died): extract in this process."""
    global _pool, _pool_failed
    with _pool_lock:
        if not _pool_failed:
            logger.warning("page extraction in worker processes is off (%s); extracting one page at a time", exc)
        _pool_failed = True
        pool, _pool = _pool, None
    if pool is not None:
        # not here: this can run in the pool's own manager thread (a future's callback, while the pool
        # fails its futures), which holds the lock shutdown() takes, and would wait for itself forever
        threading.Thread(target=pool.shutdown, kwargs={"wait": False, "cancel_futures": True}, daemon=True).start()


def warm(setting: int) -> None:
    """Start the extraction processes, if not started yet, so they are ready when pages arrive."""
    check_not_importing_main()
    try:
        _get_pool(worker_count(setting))
    except Exception as exc:  # no processes here (a sandbox, a frozen app): extract in this process
        _give_up(exc)


def _in_turn[T](stopped: threading.Event, fn: Callable[..., T], *args: Any) -> T | None:
    with _one_at_a_time:
        if stopped.is_set():  # nobody waits for this page any more: let the next one have the turn
            return None
        return fn(*args)


async def run[T](setting: int, fn: Callable[..., T], *args: Any) -> T:
    """`fn(*args)` in an extraction process, or in a thread of this process one call at a time.
    `fn` must be a module-level function and `args` picklable. Cancelled, a call still waiting for a
    worker (or for its turn) is dropped; one already running finishes, unseen."""
    check_not_importing_main()
    try:
        pool = _get_pool(worker_count(setting))
    except Exception as exc:
        _give_up(exc)
        pool = None
    if pool is not None:
        try:
            future = pool.submit(fn, *args)
        except (BrokenProcessPool, RuntimeError) as exc:  # the pool broke or was shut down
            _give_up(exc)
        else:
            try:
                return await asyncio.wrap_future(future)
            except BrokenProcessPool as exc:  # a worker died: this page is extracted here instead
                _give_up(exc)
    stopped = threading.Event()
    try:
        return await asyncio.to_thread(_in_turn, stopped, fn, *args)  # type: ignore[return-value]
    except asyncio.CancelledError:
        stopped.set()
        raise


def shutdown() -> None:
    """Stop the extraction processes (tests; the pool also stops when the program exits)."""
    global _pool, _pool_failed
    with _pool_lock:
        if _pool is not None:
            _pool.shutdown(wait=True, cancel_futures=True)
        _pool = None
        _pool_failed = False
