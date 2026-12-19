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
    settings.searxng_engines = ["Yandex", "nosuch", "duckduckgo", "yandex"]
    assert searxng.engines_of(settings) == ["duckduckgo", "yandex"]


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

    def run(cmd, log):
        ran.append(cmd)
        if "venv" in cmd:
            python = searxng.venv_python(tmp_path)
            python.parent.mkdir(parents=True, exist_ok=True)
            python.write_text("")

    monkeypatch.setattr(searxng, "_run", run)
    monkeypatch.setattr(searxng.shutil, "which", lambda name: uv)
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
        update={"searxng_engines": ["duckduckgo", "google", "brave", "mojeek", "yandex"]})), ["duckduckgo"]]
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
    settings.searxng_engines = ["duckduckgo", "google", "brave", "mojeek", "yandex", "qwant"]
    assert search.enabled_providers(settings) == ["searxng"]
    monkeypatch.setattr(searxng.local, "url", lambda s: "http://127.0.0.1:9123")
    monkeypatch.setattr(searxng, "installed", lambda folder: True)
    ctx = RunContext(settings=settings, question="q")
    with respx.mock:
        route = respx.get("http://127.0.0.1:9123/search").mock(return_value=httpx.Response(200, json=ANSWER))
        hits = await search.web_search(ctx, "When was the Eiffel Tower completed?")
    params = route.calls[0].request.url.params
    assert params["format"] == "json" and params["engines"] == "duckduckgo,google,brave,mojeek,yandex,qwant"
    assert [h.url for h in hits] == ["https://en.wikipedia.org/wiki/Eiffel_Tower", "https://www.toureiffel.paris/en"]
    counts = engine_counts([{"timings": ctx.stats.timings}])
    assert counts["searxng/duckduckgo"]["results"] == 1 and counts["searxng/yandex"]["results"] == 1
    assert counts["searxng/mojeek"]["empty"] == 1
    assert dict(counts["searxng/google"]["failed"]) == {"Suspended: access denied": 1}
    assert counts["searxng/brave"]["results"] == 1  # it answered, though its link is dropped
    assert dict(counts["searxng/qwant"]["failed"]) == {"too many requests": 1}
    assert counts["searxng"]["results"] == 1  # SearXNG itself answered


@pytest.mark.asyncio
async def test_the_first_search_says_searxng_is_being_installed_once(monkeypatch, settings, tmp_path):
    from retriever import search

    settings.searxng_local, settings.search_providers, settings.searxng_dir = True, ["searxng"], str(tmp_path)
    monkeypatch.setattr(searxng.local, "url", lambda s: "http://127.0.0.1:9124")
    events = []
    ctx = RunContext(settings=settings, question="q", on_event=lambda kind, message: events.append((kind, message)))
    with respx.mock:
        respx.get("http://127.0.0.1:9124/search").mock(return_value=httpx.Response(200, json=ANSWER))
        await search.web_search(ctx, "one")
        await search.web_search(ctx, "two")
    said = [m for k, m in events if "Installing SearXNG" in m]
    assert len(said) == 1 and str(tmp_path) in said[0]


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
