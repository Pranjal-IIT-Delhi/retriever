"""The local SearXNG (searxng.py) and SearXNG searches, offline: no download, no server."""

import io
import json
import subprocess
import sys
import zipfile

import httpx
import pytest
import respx

from retriever import searxng
from retriever.context import RunContext


def test_its_settings_ask_only_the_ticked_engines_answer_json_and_listen_only_here():
    text = searxng.settings_text(["duckduckgo", "yandex"], 8899, "s3cret")
    data = json.loads(text)  # JSON is YAML: SearXNG reads it
    assert data["use_default_settings"] == {"engines": {"keep_only": ["duckduckgo", "yandex"]}}
    assert "json" in data["search"]["formats"]
    server = data["server"]
    assert server["bind_address"] == "127.0.0.1" and server["port"] == 8899 and server["limiter"] is False
    assert server["secret_key"] == "s3cret"


def test_the_engines_are_the_known_ones_in_the_menus_order(settings):
    settings.searxng_engines = ["DuckDuckGo", "nosuch", "bing", "yandex", "duckduckgo"]  # bing: saved before it was dropped
    assert searxng.engines_of(settings) == ["yandex", "duckduckgo"]


def test_it_lives_in_the_local_data_folder_not_the_roaming_profile(monkeypatch, tmp_path, settings):
    monkeypatch.delenv("RETRIEVER_DATA_DIR", raising=False)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert searxng.home(settings) == tmp_path / "Local" / "retriever" / "searxng"
    settings.searxng_dir = str(tmp_path / "mine")
    assert searxng.home(settings) == tmp_path / "mine"


def fake_source() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("searxng-master/searx/webapp.py", "")
        zf.writestr("searxng-master/requirements.txt", "flask\n")
    return buf.getvalue()


@pytest.mark.parametrize("uv", ["/usr/bin/uv", None])
def test_install_unpacks_the_source_and_installs_its_requirements_apart(monkeypatch, tmp_path, uv):
    ran = []

    def run(cmd, log, say=None):
        ran.append(cmd)
        if "venv" in cmd:
            python = searxng.venv_python(tmp_path)
            python.parent.mkdir(parents=True, exist_ok=True)
            python.write_text("")

    monkeypatch.setattr(searxng, "_run", run)
    monkeypatch.setattr(searxng, "find_uv", lambda: uv)
    assert not searxng.installed(tmp_path)
    searxng.install(tmp_path, download=fake_source)
    assert (tmp_path / "src" / "searx" / "webapp.py").is_file() and searxng.installed(tmp_path)
    assert ran[0][0] == (uv or sys.executable) and "venv" in ran[0]
    assert ran[1][-2:] == ["-r", str(tmp_path / "src" / "requirements.txt")]  # its own pinned requirements
    assert str(searxng.venv_python(tmp_path)) in ran[1]  # into its own environment, not retriever's


class FakeProc:
    def __init__(self):
        self.alive = True

    def poll(self):
        return None if self.alive else 0

    def terminate(self):
        self.alive = False

    def wait(self, timeout=None):
        return 0


def test_the_server_starts_once_restarts_for_new_engines_and_a_failure_is_not_retried(monkeypatch, tmp_path,
                                                                                      settings):
    started = []

    def start(self, folder, engines):
        started.append(engines)
        self.proc = FakeProc()
        return f"http://127.0.0.1:{9000 + len(started)}"

    monkeypatch.setattr(searxng.LocalSearxng, "_start", start)
    monkeypatch.setattr(searxng, "installed", lambda folder: True)
    settings.searxng_dir = str(tmp_path)
    local = searxng.LocalSearxng()
    assert local.url(settings) == local.url(settings) == "http://127.0.0.1:9001"
    settings.searxng_engines = ["duckduckgo"]
    assert local.url(settings) == "http://127.0.0.1:9002" and started == [searxng.engines_of(settings.model_copy(
        update={"searxng_engines": ["yandex", "duckduckgo"]})), ["duckduckgo"]]
    local.stop()

    broken = searxng.LocalSearxng()
    monkeypatch.setattr(searxng.LocalSearxng, "_start", lambda self, folder, engines: (_ for _ in ()).throw(
        RuntimeError("port in use")))
    for _ in range(2):
        with pytest.raises(RuntimeError, match="SearXNG could not start: port in use"):
            broken.url(settings)
    settings.searxng_engines = []
    with pytest.raises(RuntimeError, match="no SearXNG engine"):
        searxng.LocalSearxng().url(settings)


def test_a_server_that_stops_while_starting_says_why(tmp_path):
    log = tmp_path / "server.log"
    with log.open("w") as out:
        proc = subprocess.Popen([sys.executable, "-c", "print('ModuleNotFoundError: flask'); raise SystemExit(3)"],
                                stdout=out, stderr=subprocess.STDOUT)
    proc.wait()
    with pytest.raises(RuntimeError, match="exit 3.*ModuleNotFoundError: flask"):
        searxng.wait_until_up("http://127.0.0.1:9", proc, log, wait=5)


ANSWER = {
    "results": [{"title": "Eiffel Tower", "url": "https://en.wikipedia.org/wiki/Eiffel_Tower",
                 "content": "completed in 1889", "engines": ["duckduckgo", "yandex"]},
                {"title": "Brave's redirect", "url": "http:///go/v1/AaDVR7Cs", "engines": ["brave"]},
                {"title": "History", "url": "https://www.toureiffel.paris/en", "engines": ["duckduckgo"]}],
    "unresponsive_engines": [["google", "Suspended: access denied"], ["qwant", "too many requests"]],
}


@pytest.mark.asyncio
async def test_a_local_searxng_search_records_each_engine_for_the_report(monkeypatch, settings):
    from retriever import search
    from retriever.suites import engine_counts

    settings.searxng_local, settings.search_providers = True, ["searxng"]
    settings.searxng_engines = ["duckduckgo", "google", "brave", "yandex", "qwant"]
    assert search.enabled_providers(settings) == ["searxng"]
    monkeypatch.setattr(searxng.local, "url", lambda s: "http://127.0.0.1:9123")
    monkeypatch.setattr(searxng, "installed", lambda folder: True)
    ctx = RunContext(settings=settings, question="q")
    with respx.mock:
        route = respx.get("http://127.0.0.1:9123/search").mock(return_value=httpx.Response(200, json=ANSWER))
        hits = await search.web_search(ctx, "When was the Eiffel Tower completed?")
    params = route.calls[0].request.url.params
    assert params["format"] == "json" and params["engines"] == "yandex,duckduckgo,google,brave,qwant"
    assert [h.url for h in hits] == ["https://en.wikipedia.org/wiki/Eiffel_Tower", "https://www.toureiffel.paris/en"]
    counts = engine_counts([{"timings": ctx.stats.timings}])
    assert counts["searxng/duckduckgo"]["results"] == 1 and counts["searxng/yandex"]["results"] == 1
    assert dict(counts["searxng/google"]["failed"]) == {"Suspended: access denied": 1}
    assert counts["searxng/brave"]["results"] == 1  # it answered, though its link is dropped
    assert dict(counts["searxng/qwant"]["failed"]) == {"too many requests": 1}
    assert counts["searxng"]["results"] == 1  # SearXNG itself answered


async def rounds_searches(monkeypatch, settings, questions, engines):
    """What the local SearXNG is asked for `questions` searched together, as (engines, query), and the
    most searches each engine had in flight at once."""
    import asyncio
    from collections import Counter

    from retriever import rounds, search

    settings.searxng_local, settings.search_providers, settings.search_fallback = True, ["searxng"], []
    settings.searxng_engines = engines
    monkeypatch.setattr(searxng.local, "url", lambda s: "http://127.0.0.1:9123")
    monkeypatch.setattr(searxng, "installed", lambda folder: True)
    ctx = RunContext(settings=settings, question=questions[0])
    asked, flying, most = [], Counter(), Counter()

    async def answer(request):
        names = request.url.params["engines"].split(",")
        asked.append((request.url.params["engines"], request.url.params["q"]))
        flying.update(names)
        for name in names:
            most[name] = max(most[name], flying[name])
        await asyncio.sleep(0.02)
        flying.subtract(names)
        return httpx.Response(200, json={"results": [
            {"title": "t", "url": "https://a.example/x", "content": "c", "engines": names}]})

    with respx.mock:
        respx.get("http://127.0.0.1:9123/search").mock(side_effect=answer)
        await asyncio.wait_for(asyncio.gather(*(
            search.web_search(ctx, q) for question in questions
            for q in (question, *rounds.keyword_queries(ctx, question)))), 5)
    return asked, dict(most), ctx


@pytest.mark.asyncio
async def test_yandex_gets_both_searches_of_a_question_and_the_others_one(monkeypatch, settings):
    from retriever.suites import engine_counts

    question = "When was the Eiffel Tower completed?"
    asked, most, ctx = await rounds_searches(monkeypatch, settings, [question],
                                             ["yandex", "duckduckgo", "google", "brave", "qwant"])
    assert sorted(asked) == [("yandex", "Eiffel Tower completed"), ("yandex,duckduckgo,google,brave,qwant", question)]
    assert most == {"yandex": 2, "duckduckgo": 1, "google": 1, "brave": 1, "qwant": 1}
    counts = engine_counts([{"timings": ctx.stats.timings}])
    assert counts["searxng/yandex"]["searches"] == 2 and counts["searxng/duckduckgo"]["searches"] == 1


@pytest.mark.asyncio
async def test_follow_ups_searched_together_keep_to_each_engines_limit(monkeypatch, settings):
    questions = ["When was the Eiffel Tower completed?", "Who designed the Sydney Opera House?",
                 "What is the capital of Bhutan?"]
    asked, most, _ = await rounds_searches(monkeypatch, settings, questions, ["yandex", "duckduckgo"])
    assert most == {"yandex": 2, "duckduckgo": 1}
    assert sum("duckduckgo" in engines for engines, _ in asked) == 3 and len(asked) == 6


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["scraping", "all"])
async def test_without_yandex_the_keyword_search_is_not_sent(monkeypatch, settings, mode):
    settings.keyword_query = mode
    question = "When was the Eiffel Tower completed?"
    asked, _, _ = await rounds_searches(monkeypatch, settings, [question], ["duckduckgo"])
    assert asked == [("duckduckgo", question)]


@pytest.mark.asyncio
async def test_a_server_of_your_own_picks_its_engines(monkeypatch, settings):
    from retriever import rounds, search

    settings.searxng_url, settings.search_providers = "http://searx.example", ["searxng"]
    ctx = RunContext(settings=settings, question="q")
    ctx.http = httpx.AsyncClient()
    question = "When was the Eiffel Tower completed?"
    with respx.mock:
        route = respx.get("http://searx.example/search").mock(return_value=httpx.Response(200, json=ANSWER))
        for q in (question, *rounds.keyword_queries(ctx, question)):
            await search.web_search(ctx, q)
    assert len(route.calls) == 2 and all("engines" not in c.request.url.params for c in route.calls)


@pytest.mark.asyncio
async def test_a_search_never_installs_searxng_it_says_how_to_once(monkeypatch, settings, tmp_path):
    from retriever import search

    settings.searxng_local, settings.search_providers, settings.searxng_dir = True, ["searxng"], str(tmp_path)

    def must_not_install(*args, **kwargs):
        raise AssertionError("a search installed SearXNG")

    monkeypatch.setattr(searxng, "install", must_not_install)
    events = []
    ctx = RunContext(settings=settings, question="q", on_event=lambda kind, message: events.append((kind, message)))
    assert await search.web_search(ctx, "one") == []
    assert await search.web_search(ctx, "two") == []
    said = [m for k, m in events if "not installed" in m]
    assert len(said) == 1 and "engine row" in said[0]
    failed = [t for t in ctx.stats.timings if t["step"] == "search" and t["provider"] == "searxng"]
    assert failed and "not installed" in failed[0]["error"]
    assert not list(tmp_path.iterdir())  # nothing was downloaded


def test_setup_installs_then_starts_saying_each_step(monkeypatch, tmp_path, settings):
    said = []
    monkeypatch.setattr(searxng, "_run", lambda cmd, log, say=None: (searxng.venv_python(tmp_path).parent.mkdir(
        parents=True, exist_ok=True), searxng.venv_python(tmp_path).write_text("")) if "venv" in cmd else None)
    monkeypatch.setattr(searxng, "find_uv", lambda: "/usr/bin/uv")

    def start(self, folder, engines):
        self.proc = FakeProc()
        return "http://127.0.0.1:9555"

    monkeypatch.setattr(searxng.LocalSearxng, "_start", start)
    settings.searxng_dir, settings.searxng_local = str(tmp_path), True
    searxng.local.broken = "SearXNG could not start: an earlier try"  # tried again after a yes
    seconds = searxng.setup(settings, said.append, download=fake_source)
    assert seconds >= 0 and searxng.installed(tmp_path) and searxng.local.base == "http://127.0.0.1:9555"
    assert said[0] == "downloading SearXNG's source from GitHub" and said[1].startswith("downloaded ")
    assert said[2] == "installing its packages with uv" and said[3].startswith("installed in ")
    assert said[-1].startswith("started in ") and "9555" in said[-1]
    searxng.local.stop()


def test_warm_starts_an_installed_searxng_in_the_background_only_when_ticked(monkeypatch, settings, tmp_path):
    import threading

    started = threading.Event()
    monkeypatch.setattr(searxng.local, "url", lambda s: started.set())
    monkeypatch.setattr(searxng, "installed", lambda folder: True)
    settings.searxng_local, settings.search_providers = False, ["searxng"]
    searxng.warm(settings)
    assert not started.wait(0.2)
    settings.searxng_local = True
    searxng.warm(settings)
    assert started.wait(2)


@pytest.mark.asyncio
async def test_a_searxng_that_cannot_start_fails_the_provider_not_the_search(monkeypatch, settings):
    from retriever import search
    from retriever.models import SearchHit

    settings.searxng_local, settings.search_providers = True, ["searxng", "wikipedia"]

    def broken(s):
        raise RuntimeError("SearXNG could not start: pip failed")

    async def wiki(ctx, query, limit):
        return [SearchHit(title="W", url="https://en.wikipedia.org/wiki/W", provider="wikipedia")]

    monkeypatch.setattr(searxng.local, "url", broken)
    monkeypatch.setattr(searxng, "installed", lambda folder: True)
    monkeypatch.setitem(search.PROVIDERS, "wikipedia", wiki)
    ctx = RunContext(settings=settings, question="q")
    hits = await search.web_search(ctx, "q")
    assert [h.provider for h in hits] == ["wikipedia"] and ctx.provider_failures["searxng"] == 1
    failed = [t for t in ctx.stats.timings if t["step"] == "search" and t["provider"] == "searxng"]
    assert "pip failed" in failed[0]["error"]


def test_a_step_logs_everything_and_shows_uvs_progress_lines(tmp_path):
    said = []
    script = ("print('Resolved 17 packages in 1.20s'); print('some detail'); "
              "print('Downloading curl-cffi (5.2MiB)'); print('Prepared 17 packages in 9.81s'); "
              "print('Installed 17 packages in 2.04s')")
    log = tmp_path / "install.log"
    searxng._run([sys.executable, "-c", script], log, said.append)
    assert said == ["Resolved 17 packages in 1.20s", "Downloading curl-cffi (5.2MiB)",
                    "Prepared 17 packages in 9.81s", "Installed 17 packages in 2.04s"]
    assert "some detail" in log.read_text(encoding="utf-8")
    with pytest.raises(RuntimeError, match="exit 4"):
        searxng._run([sys.executable, "-c", "raise SystemExit(4)"], log, said.append)


def test_on_windows_a_stand_in_pwd_module_lets_searxng_start(monkeypatch, tmp_path):
    site = tmp_path / "venv" / "Lib" / "site-packages"
    site.mkdir(parents=True)
    monkeypatch.setattr(sys, "platform", "linux")
    searxng.windows_shims(tmp_path)
    assert not (site / "pwd.py").exists()  # Linux and macOS have pwd
    monkeypatch.setattr(sys, "platform", "win32")
    searxng.windows_shims(tmp_path)
    shim = site / "pwd.py"
    assert shim.is_file()
    import importlib.util

    spec = importlib.util.spec_from_file_location("pwd_shim", shim)  # Linux's own pwd is built in
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with pytest.raises(KeyError):
        module.getpwuid(0)
    shim.write_text("# mine", encoding="utf-8")
    searxng.windows_shims(tmp_path)
    assert shim.read_text(encoding="utf-8") == "# mine"  # written once, never over a file there
