"""Human checks of search engines: the limits on how many are shown, resting engines, and the browser
window's search, with a stand-in tab (no browser and no network here)."""

from __future__ import annotations

import io
import json
import signal
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

import httpx
import pytest
import respx
from pydantic import ValidationError
from rich.console import Console

from retriever import browser_search, checks, search, searxng, suites
from retriever.config import Settings
from retriever.context import RunContext


def solving(**changes) -> Settings:
    return Settings(_env_file=None, engine_check="solve", **changes)


def runs(settings, *wanted: int) -> list[int]:
    """How many checks each run gets when it would take as many as `wanted`."""
    got = []
    for want in wanted:
        checks.begin_run()
        got.append(sum(checks.take_check(settings) for _ in range(want)))
    return got


def test_the_limits_given_two_a_run_two_in_two_three_in_five():
    s = solving()
    assert (s.checks_per_run, s.checks_per_2_runs, s.checks_per_5_runs) == (2, 2, 3)
    got = runs(s, *[9] * 12)
    assert got == [2, 0, 1, 0, 0, 2, 0, 1, 0, 0, 2, 0]
    assert max(got) == 2 and all(sum(got[i:i + 2]) <= 2 for i in range(11)) and all(sum(got[i:i + 5]) <= 3 for i in range(8))


@pytest.mark.parametrize("wanted", [[1] * 12, [1, 2, 0, 9, 1, 1, 0, 0, 3, 2, 2, 1], [0, 0, 9, 0, 9, 9, 9, 1, 0, 9]])
def test_no_pattern_of_runs_gets_past_a_limit(wanted):
    got = runs(solving(), *wanted)
    for span, most in ((1, 2), (2, 2), (5, 3)):
        assert all(sum(got[i:i + span]) <= most for i in range(len(got)))


def test_the_limits_can_be_raised_and_the_strictest_wins():
    assert runs(solving(checks_per_run=4, checks_per_2_runs=5, checks_per_5_runs=20), 9, 9, 9) == [4, 1, 4]
    checks.state_file().unlink()
    assert runs(solving(checks_per_run=9), 9) == [2]  # two runs in a row still allow 2


@pytest.mark.parametrize(("name", "least"), checks.LEAST.items())
def test_no_limit_goes_under_its_least(name, least):
    assert getattr(solving(**{name: least}), name) == least
    with pytest.raises(ValidationError):
        solving(**{name: least - 1})


@pytest.mark.parametrize(("name", "value", "becomes"), [
    ("checks_per_run", 5, (5, 5, 5)), ("checks_per_2_runs", 4, (2, 4, 4)), ("checks_per_5_runs", 8, (2, 2, 8)),
    ("checks_per_run", 0, (2, 2, 3))])
def test_changing_one_limit_moves_those_it_would_contradict(name, value, becomes):
    assert tuple(checks.with_limit(solving(), name, value).values()) == becomes


def test_a_question_set_is_one_run_and_the_count_outlives_the_session():
    s = solving()
    with checks.question_set():
        taken = []
        for _ in range(40):  # its questions
            checks.begin_run()
            taken.append(checks.take_check(s))
    assert sum(taken) == 2 and json.loads(checks.state_file().read_text())["runs"] == [2]
    checks.begin_run()  # a new session reads the same file
    assert checks.checks_left(s) == 0


def test_a_broken_state_file_counts_as_none():
    checks.state_file().write_text("{not json")
    assert checks.checks_left(solving()) == 2 and checks.resting_until("google") is None


@pytest.mark.parametrize(("error", "seconds"), [("CAPTCHA", 3600), ("access denied", 180), ("too many requests", 180),
                                                ("timeout", None), ("Suspended: CAPTCHA", None)])
def test_how_long_a_refusal_rests(error, seconds):
    assert checks.refusal(error) == seconds


# --- through the search -------------------------------------------------------------------------


def answer(engines: list[str], refused: list[list[str]]) -> httpx.Response:
    return httpx.Response(200, json={"results": [
        {"title": "S", "url": "https://s.example/1", "content": "c", "engines": engines}], "unresponsive_engines": refused})


@pytest.fixture
def server(monkeypatch, settings):
    settings.searxng_local, settings.search_providers = True, ["searxng"]
    settings.searxng_engines = ["yandex", "google"]
    monkeypatch.setattr(searxng.local, "url", lambda s: "http://127.0.0.1:9123")
    monkeypatch.setattr(searxng, "installed", lambda folder: True)
    monkeypatch.setattr(browser_search, "leads", set())
    monkeypatch.setattr(browser_search, "available", lambda: True)
    with respx.mock:
        yield respx.get("http://127.0.0.1:9123/search")


def asked(route) -> list[str]:
    return [c.request.url.params["engines"] for c in route.calls]


@pytest.mark.asyncio
async def test_by_default_an_engine_that_refuses_rests_also_in_the_next_session(server, settings, monkeypatch):
    async def never(*args, **kwargs):
        raise AssertionError("a window opened")

    monkeypatch.setattr(browser_search, "search", never)
    server.mock(return_value=answer(["yandex"], [["google", "CAPTCHA"]]))
    await search.web_search(RunContext(settings=settings, question="q"), "one")
    said = []
    ctx = RunContext(settings=settings, question="q", on_event=lambda kind, message: said.append(message))
    await search.web_search(ctx, "two")
    await search.web_search(ctx, "three")
    assert asked(server) == ["yandex,google", "yandex", "yandex"]
    assert sum("google is resting until" in m for m in said) == 1
    later = time.time() + 3700
    monkeypatch.setattr(time, "time", lambda: later)
    await search.web_search(RunContext(settings=settings, question="q"), "four")
    assert asked(server)[-1] == "yandex,google"


@pytest.mark.asyncio
async def test_a_solved_check_adds_its_results_and_the_window_keeps_the_engine(server, settings, monkeypatch):
    settings.engine_check = "solve"
    window = []

    async def solved(name, query, limit, **kwargs):
        window.append((name, query))
        browser_search.leads.add(name)
        return [search.SearchHit(title="G", url=f"https://g.example/{query}", snippet="", provider="searxng")]

    monkeypatch.setattr(browser_search, "search", solved)
    server.mock(return_value=answer(["yandex"], [["google", "access denied"]]))
    ctx = RunContext(settings=settings, question="q")
    hits = await search.web_search(ctx, "one")
    assert [h.url for h in hits] == ["https://s.example/1", "https://g.example/one"]
    hits = await search.web_search(ctx, "two")
    assert {h.url for h in hits} == {"https://s.example/1", "https://g.example/two"}
    assert asked(server) == ["yandex,google", "yandex"] and window == [("google", "one"), ("google", "two")]
    assert checks.resting_until("google") is None


@pytest.mark.asyncio
@pytest.mark.parametrize(("error", "seconds"), [(browser_search.CheckNotSolved("not solved in 60 s"), 3600),
                                                (browser_search.ChecksUsedUp("the limit is reached"), 180)])
async def test_a_check_not_solved_rests_the_engine_and_the_search_goes_on(server, settings, monkeypatch, error, seconds):
    settings.engine_check = "solve"

    async def unsolved(*args, **kwargs):
        raise error

    monkeypatch.setattr(browser_search, "search", unsolved)
    server.mock(return_value=answer(["yandex"], [["google", "CAPTCHA"]]))
    hits = await search.web_search(RunContext(settings=settings, question="q"), "one")
    assert [h.url for h in hits] == ["https://s.example/1"]
    assert seconds - 5 < checks.resting_until("google") - time.time() <= seconds


@pytest.mark.asyncio
async def test_without_the_browser_add_on_it_says_how_to_get_it_and_rests(server, settings, monkeypatch):
    settings.engine_check = "solve"
    monkeypatch.setattr(browser_search, "available", lambda: False)
    server.mock(return_value=answer(["yandex"], [["google", "CAPTCHA"]]))
    said = []
    await search.web_search(RunContext(settings=settings, question="q", on_event=lambda k, m: said.append(m)), "one")
    assert any("--extra browser" in m for m in said) and checks.resting_until("google")


# --- the window ---------------------------------------------------------------------------------


class Box:
    def __init__(self, tab):
        self.tab = tab

    def is_visible(self):
        return True

    def fill(self, text):
        self.text = text

    def press(self, key):
        self.tab.visits.append(("typed", self.text))
        self.tab.query = self.text
        self.tab.show()


class Tab:
    """A search page: asks for a check until `solved_after` waits have passed, then shows results."""

    def __init__(self, solved_after: int = 0):
        self.url, self.query, self.visits, self.waits, self.solved_after = "about:blank", "", [], 0, solved_after

    def goto(self, url, **kwargs):
        self.visits.append(("opened", url))
        self.query = search.urlsplit(url).query.removeprefix("q=").split("&")[0].replace("+", " ")
        self.show()

    def show(self):
        checking = self.waits < self.solved_after
        self.url = "https://www.google.com/" + ("sorry/index" if checking else f"search?q={self.query.replace(' ', '+')}")

    def query_selector(self, selector):
        return Box(self)

    def query_selector_all(self, selector):
        return []

    def evaluate(self, script, arg):
        return [["T", f"https://r.example/{self.query}", "text"]]

    def bring_to_front(self):
        self.visits.append(("front", ""))

    def wait_for_timeout(self, ms):
        self.waits += 1
        self.show()

    def is_closed(self):
        return False


def in_tab(tab, query, may_show=lambda: True, wait=5.0):
    pytest.importorskip("playwright")
    told = []
    found = browser_search.search_tab(tab, browser_search.ENGINES["google"], query, may_show, lambda: told.append(1), wait,
                                      threading.Event())
    return found, told


def test_a_check_is_shown_once_and_the_next_search_is_typed_in_the_same_tab():
    tab = Tab(solved_after=4)
    found, told = in_tab(tab, "first one")
    assert found and told == [1]
    found, told = in_tab(tab, "second one")
    assert found == [["T", "https://r.example/second one", "text"]] and told == []
    assert tab.visits[-1] == ("typed", "second one")


def test_past_the_limit_the_check_is_not_shown_and_unsolved_it_ends():
    with pytest.raises(browser_search.ChecksUsedUp):
        in_tab(Tab(solved_after=99), "q", may_show=lambda: False)
    with pytest.raises(browser_search.CheckNotSolved, match="not solved"):
        in_tab(Tab(solved_after=10**9), "q", wait=0.05)


def test_googles_redirects_become_the_pages_own_addresses_for_the_first_few():
    asked = []

    class Request:
        def get(self, url, **kwargs):
            asked.append(url)
            to = "https://www.google.com/sorry/index" if url.endswith("refused") else "https://page.example/" + url[-1]
            return SimpleNamespace(status=302, headers={"location": to})

    tab = SimpleNamespace(context=SimpleNamespace(request=Request()))
    redirects = [[str(n), f"{browser_search.REDIRECT}url={n}", ""] for n in range(8)]
    found = browser_search.direct(tab, [["own", "https://own.example/", ""], *redirects])
    assert [url for _, url, _ in found] == ["https://own.example/", *(f"https://page.example/{n}" for n in range(3))]
    asked.clear()
    refused = [["x", browser_search.REDIRECT + "url=refused", ""], *redirects]
    assert browser_search.direct(tab, refused) == [] and len(asked) == 1  # it stops at a refusal


@pytest.mark.skipif(sys.platform == "win32", reason="Windows sends Ctrl+C to a console, not to a process")
def test_ctrl_c_does_not_reach_what_the_window_starts():
    code = "import time; print('up', flush=True); time.sleep(1.5); print('still up', flush=True)"
    with browser_search.out_of_reach_of_ctrl_c():
        child = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    assert child.stdout.readline() == "up\n"
    child.send_signal(signal.SIGINT)
    assert child.communicate(timeout=20)[0] == "still up\n" and child.returncode == 0


def test_running_a_question_set_counts_as_one_run(monkeypatch, tmp_path):
    s, taken = solving(), []

    async def questions(runner, items, *rest):
        for _ in items:
            checks.begin_run()  # what every question's pipeline does
            taken.append(checks.take_check(s))
        return True

    monkeypatch.setattr(suites, "run_items", questions)
    run = suites.Run("alpha", ["q1", "q2", "q3"], suites.FIRST, tmp_path / "alpha.json", {})
    suites._run(Console(file=io.StringIO()), s, run, None, [{"id": i} for i in run.ids], [])
    assert taken == [True, True, False] and json.loads(checks.state_file().read_text())["runs"] == [2]
