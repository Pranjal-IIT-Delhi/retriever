"""Searching an engine in a browser window the person can see, for engine_check=solve.

When an engine refuses SearXNG or asks for a human check, its page is opened here instead. If it shows
a check, the person solves it (checks.py counts how many may be shown); retriever never does. The
engine is then searched in the same tab for the rest of the session, one search at a time, as a site
that has seen the check solved seldom asks again in the same window. The profile is retriever's own
(the `browser` folder of its data folder), kept between sessions, never the person's.

Nothing hides that a program drives the browser: a site that does not want that can keep asking, and
the limits then make the engine rest.

Needs the `browser` extra (playwright) and a browser: Brave, playwright's Chromium, Chrome or Edge.
Playwright's plain API belongs to the one thread it was started in, so one worker thread owns the
window; searches wait their turn there.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import queue
import re
import shutil
import sys
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote_plus, urlsplit

from .models import SearchHit

logger = logging.getLogger(__name__)

LOAD_WAIT = 12.0  # seconds for a page to show results or a check
LOOK_EVERY = 0.4
SETTLE = 1.5
# a check whose page changed: its words, looked for only when no results have come after CHECK_WORDS_AFTER
CHECK_WORDS = r"captcha|unusual traffic|not a (ro)?bot|bots use duckduckgo|you.?re (a )?human"
CHECK_WORDS_AFTER = 5.0
NEEDS_EXTRA = "Solving checks yourself needs the browser add-on: close retriever and run uv sync --inexact --extra browser"


@dataclass(frozen=True)
class Engine:
    url: str  # its search page, {q} the query
    results: str  # one result, as a CSS selector
    title: str  # inside a result: its title; the link is the title's, or around it
    text: str  # inside a result: its description ("" the whole result's text)
    check: str  # what only the page of a human check has
    check_urls: tuple[str, ...] = ()


# Brave is not here yet: it checked every second search or so in a window too (2026-12-27), and the parts
# of its results are not confirmed.
ENGINES = {
    "google": Engine("https://www.google.com/search?q={q}", "#rso a:has(h3)", "h3", "",
                     "form#captcha-form, iframe[src*='recaptcha']", ("/sorry/", "consent.google.")),
    "duckduckgo": Engine("https://duckduckgo.com/?q={q}&ia=web", "article[data-testid='result']",
                         "[data-testid='result-title-a']", "[data-result='snippet']",
                         ".anomaly-modal__modal, [data-testid='anomaly-modal']"),
}

# [[title, url, description]] of the results shown
READ_RESULTS = """([results, title, text]) => [...document.querySelectorAll(results)].map(r => {
  const t = r.querySelector(title), a = r.closest('a') || t?.closest('a') || r.querySelector('a[href]');
  let box = r;  // a result that is only the link: its description is beside it, in the largest box of its own
  if (!text) while (box.parentElement && box.parentElement.querySelectorAll(results).length < 2) box = box.parentElement;
  const d = text ? r.querySelector(text)?.innerText : box.innerText.replace(r.innerText, '');
  return [t?.innerText || '', a?.href || '', (d || '').replace(/\\s+/g, ' ').replace(/^ ?Web results /, '').trim()];
}).filter(([t, u]) => t && /^https?:/.test(u))"""


# Google's links are its own redirects (/goto?url=..., the address not readable in them): the first few
# are followed as a click would be, only as far as the address they lead to. From the fourth on Google
# answers with a page of its own instead (2026-12-27), so no more are asked
REDIRECT = "https://www.google.com/goto?"
FOLLOWED = 3


class CheckNotSolved(RuntimeError):
    """A check was shown and the engine gave no results: it was not solved in time, or the window closed."""


class ChecksUsedUp(CheckNotSolved):
    """A check came up that the limits (checks.py) did not allow to show."""


def available() -> bool:
    from .fetch import browser_available

    return browser_available()


def brave() -> str | None:
    """Where Brave is installed, None when it is not."""
    if sys.platform == "win32":
        places = [Path(base) / "BraveSoftware/Brave-Browser/Application/brave.exe"
                  for name in ("LOCALAPPDATA", "PROGRAMFILES") if (base := os.environ.get(name))]
    elif sys.platform == "darwin":
        places = [Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")]
    else:
        places = [Path(found) for name in ("brave-browser", "brave") if (found := shutil.which(name))]
    return next((str(p) for p in places if p.is_file()), None)


def browsers() -> dict[str, dict[str, Any]]:
    """What to start, by name, in the order tried. Brave comes with no computer: who has it chose it, so
    no other browser is started then. Else playwright's own Chromium, then an installed browser."""
    if path := brave():
        return {"Brave": {"executable_path": path}}
    return {"Chromium": {}, "Chrome": {"channel": "chrome"}, "Edge": {"channel": "msedge"}}


NO_BROWSER = "no browser could be started (install Brave, Chrome or Edge, or run: uv run playwright install chromium)"


@contextlib.contextmanager
def out_of_reach_of_ctrl_c():
    """Programs started inside do not get the terminal's Ctrl+C: it goes to every program of the
    terminal, and ended playwright's driver, and the window with it, when a question was stopped."""
    if sys.platform == "win32":
        import ctypes

        ignore = ctypes.windll.kernel32.SetConsoleCtrlHandler  # what is started inherits it
        ignore(None, True)
        try:
            yield
        finally:
            ignore(None, False)
    else:
        import signal

        before = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT})  # this thread's, and what it starts
        try:
            yield
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, before)


class Window:
    """The browser window, used only from the worker thread."""

    def __init__(self) -> None:
        self.playwright = self.context = None
        self.tabs: dict[str, Any] = {}

    def tab(self, engine: str):
        if self.context is None:
            self._start()
        tab = self.tabs.get(engine)
        if tab is None or tab.is_closed():
            tab = self.tabs[engine] = self.context.new_page()
        return tab

    def _start(self) -> None:
        from playwright.sync_api import Error, sync_playwright

        from .searxng import data_dir

        with out_of_reach_of_ctrl_c():
            self.playwright = sync_playwright().start()
        why = None
        for browser in browsers().values():
            try:
                self.context = self.playwright.chromium.launch_persistent_context(
                    str(data_dir() / "browser"), headless=False, no_viewport=True, **browser)
                self.context.on("close", lambda _: self._gone())
                return
            except Error as exc:
                why = exc
        self.close()
        raise RuntimeError(f"{NO_BROWSER}: {why}")

    def _gone(self) -> None:  # the person closed it: the next search opens it again
        self.context, self.tabs = None, {}
        playwright, self.playwright = self.playwright, None
        if playwright is not None:
            _worker.later(playwright.stop)

    def close(self) -> None:
        context, playwright = self.context, self.playwright
        self.context, self.playwright, self.tabs = None, None, {}
        for end in (context and context.close, playwright and playwright.stop):
            if end:
                try:
                    end()
                except Exception as exc:
                    logger.debug("closing the search browser: %s", exc)


def look(tab, engine: Engine, query: str) -> tuple[str, list[list[str]]]:
    """What the tab shows now: ("results", them), ("check", []) or ("loading", [])."""
    if any(part in tab.url for part in engine.check_urls) or any(e.is_visible() for e in tab.query_selector_all(engine.check)):
        return "check", []
    if parse_qs(urlsplit(tab.url).query).get("q") != [query]:  # still the last search's page
        return "loading", []
    found = tab.evaluate(READ_RESULTS, [engine.results, engine.title, engine.text])
    return ("results", found) if found else ("loading", [])


def direct(tab, found: list[list[str]]) -> list[list[str]]:
    """The results with their pages' own addresses; a redirect that does not lead to one is left out."""
    results, followed = [], 0
    for title, url, text in found:
        if url.startswith(REDIRECT):
            if followed == FOLLOWED:
                continue
            followed += 1
            try:
                answer = tab.context.request.get(url, max_redirects=0, timeout=LOAD_WAIT * 1000)
                url = answer.headers.get("location", "") if 300 <= answer.status < 400 else ""
            except Exception as exc:
                logger.debug("a result's redirect was not followed: %s", exc)
                url = ""
            if not url.startswith("http") or ".google." in urlsplit(url).netloc:  # refused: ask no more
                followed = FOLLOWED
                continue
        results.append([title, url, text])
    return results


def search_tab(tab, engine: Engine, query: str, may_show: Callable[[], bool], tell: Callable[[], None], wait: float,
               stop: threading.Event) -> list[list[str]]:
    """Search in this tab, giving the person `wait` seconds for a check if one comes and `may_show` allows it."""
    from playwright.sync_api import Error

    box = None
    if urlsplit(tab.url).netloc == urlsplit(engine.url).netloc and look(tab, engine, query)[0] != "check":
        box = tab.query_selector("textarea[name=q], input[name=q]")
    if box is not None and box.is_visible():  # the search page is open: the next search is typed there
        box.fill(query)
        box.press("Enter")
    else:
        tab.goto(engine.url.format(q=quote_plus(query)), wait_until="domcontentloaded", timeout=LOAD_WAIT * 1000)
    started, shown = time.monotonic(), False
    until = started + LOAD_WAIT
    while time.monotonic() < until and not stop.is_set():
        try:
            state, found = look(tab, engine, query)
            if state == "loading" and not shown and time.monotonic() - started > CHECK_WORDS_AFTER and re.search(
                    CHECK_WORDS, tab.inner_text("body"), re.IGNORECASE):
                state = "check"
        except Error as exc:
            if tab.is_closed():
                raise CheckNotSolved("the browser window was closed") from exc
            state, found = "loading", []  # the page is changing
        if state == "results":  # the rest of the page may still be coming: as many as there are a moment later
            tab.wait_for_timeout(SETTLE * 1000)
            try:
                later = look(tab, engine, query)[1]
            except Error:
                later = []
            return direct(tab, max(found, later, key=len))
        if state == "check" and not shown:
            if not may_show():
                raise ChecksUsedUp("it asks for a check, and the limit of checks is reached")
            shown, until = True, time.monotonic() + wait
            tab.bring_to_front()
            tell()
        tab.wait_for_timeout(LOOK_EVERY * 1000)
    if shown:
        raise CheckNotSolved(f"its check was not solved in {wait:.0f} s")
    return []


class Worker:
    """The thread that owns the window."""

    def __init__(self) -> None:
        self.jobs: queue.SimpleQueue = queue.SimpleQueue()
        self.thread: threading.Thread | None = None
        self.window = Window()
        self.lock = threading.Lock()

    def later(self, job: Callable[[], Any]) -> Future:
        done: Future = Future()
        self.jobs.put((job, done))
        with self.lock:
            if self.thread is None:
                self.thread = threading.Thread(target=self._work, name="search-browser", daemon=True)
                self.thread.start()
        return done

    def _work(self) -> None:
        while True:
            job, done = self.jobs.get()
            if not done.set_running_or_notify_cancel():
                continue
            try:
                done.set_result(job())
            except BaseException as exc:
                done.set_exception(exc)


# Nothing to do on exit: playwright's driver closes the browser, its profile saved, when we are gone.
# Waiting for that here kept the terminal for 5 seconds.
_worker = Worker()
leads: set[str] = set()  # engines searched in the window for the rest of this session


async def search(name: str, query: str, limit: int, *, may_show: Callable[[], bool], tell: Callable[[], None],
                 wait: float) -> list[SearchHit]:
    """`query` on this engine in the window. `tell` is called when a check is on screen. CheckNotSolved
    when a check stood in the way to the end."""
    loop, stop, engine = asyncio.get_running_loop(), threading.Event(), ENGINES[name]
    job = _worker.later(lambda: search_tab(_worker.window.tab(name), engine, query, may_show,
                                           lambda: loop.call_soon_threadsafe(tell), wait, stop))
    try:
        found = await asyncio.wrap_future(job)
    except asyncio.CancelledError:
        stop.set()  # Ctrl+C on the question: the thread stops waiting too
        raise
    leads.add(name)
    seen: dict[str, SearchHit] = {}
    for title, url, text in found:
        seen.setdefault(url, SearchHit(title=title, url=url, snippet=text[:500], provider="searxng"))
    return list(seen.values())[:limit]
