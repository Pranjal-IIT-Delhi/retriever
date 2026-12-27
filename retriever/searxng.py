"""A SearXNG server of our own, on this computer: downloaded on first use, started when a search needs
it, stopped when retriever exits.

SearXNG is a metasearch engine: one search asks the engines it is set to (searxng_engines), each with
a parser its project keeps up to date and requests that look like a browser's (curl_cffi), and merges
their results. It is no other address: an engine that blocks this computer's address blocks it
through SearXNG too. Probe of 2026-12-19 from a cloud container, 4 questions an engine: DuckDuckGo,
Yandex and Mojeek answered (DuckDuckGo and Mojeek were blocked there through ddgs); Google, Brave,
Qwant and Startpage were refused; Bing answered with unrelated pages (a months calendar for a wedding
date), as it does through ddgs. On a home PC (2026-12-27, about 30 searches) Yandex and DuckDuckGo gave
the answer, DuckDuckGo until a CAPTCHA after several searches in a row, so they are the default (config.py,
searxng_engines); Google, Brave and Qwant refused the first search. Left out of the list: Bing, whose
results were unrelated to nearly every search (dictionary pages, adult sites), and Mojeek and Startpage, which SearXNG itself has switched off (they ask for a proof-of-work CAPTCHA).

- install (setup, from the menu when SearXNG is ticked, after asking; never by a search): SearXNG's
  source from GitHub (its newest, as its engines' parsers are fixed there; it is
  not on PyPI), and its requirements in an environment of its own: they are pinned to exact versions
  that retriever's own packages need not match. With uv the packages are linked from uv's cache, so a
  package both use is stored once. About 120 MB in all; nothing is trimmed, as SearXNG reads its
  templates and static folders when it starts.
- start: a settings file written each time from the settings (the engines ticked, JSON output, no
  rate limiter, only 127.0.0.1, a free port), then `python -m searx.webapp`, waited for until
  /healthz answers. Its own process group, so Ctrl+C on a question does not stop it. The server is
  restarted when the engines change.

The folder: searxng_dir, else retriever's data folder (LOCALAPPDATA on Windows, not the roaming
profile). Delete its `src` folder to get SearXNG's newest on the next start.
"""

from __future__ import annotations

import atexit
import io
import json
import logging
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

logger = logging.getLogger(__name__)

SOURCE_ZIP = "https://codeload.github.com/searxng/searxng/zip/refs/heads/master"
START_WAIT = 60.0  # seconds for the server to answer /healthz: it loads every engine first
INSTALL_SIZE = "about 120 MB"
# the engines the menu offers; SearXNG's wikipedia engine is left out (the wikipedia provider covers it)
SEARXNG_ENGINES = ("yandex", "duckduckgo", "google", "brave", "qwant")
# How many of a question's two searches (as written, then its keywords) an engine is sent, and how many
# it has in flight at once. Yandex takes both; the others block a computer that asks often, so they get
# the question as written, one at a time.
ENGINE_REQUESTS = {"yandex": 2}


def engine_requests(name: str) -> int:
    return ENGINE_REQUESTS.get(name, 1)


def data_dir() -> Path:
    """Retriever's folder for downloaded programs: per machine, never the roaming profile."""
    if override := os.environ.get("RETRIEVER_DATA_DIR"):
        return Path(override)
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "retriever"


def home(settings) -> Path:
    return Path(settings.searxng_dir).expanduser() if settings.searxng_dir else data_dir() / "searxng"


def venv_python(folder: Path) -> Path:
    return folder / "venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def installed(folder: Path) -> bool:
    return (folder / "src" / "searx" / "webapp.py").is_file() and venv_python(folder).is_file() \
        and (folder / "installed.json").is_file()


def engines_of(settings) -> list[str]:
    """The engines named in searxng_engines, known ones only, in the menu's order."""
    asked = {e.strip().lower() for e in settings.searxng_engines}
    return [e for e in SEARXNG_ENGINES if e in asked]


def settings_text(engines: list[str], port: int, secret: str) -> str:
    """SearXNG's settings.yml: its defaults, only these engines, JSON output, no rate limiter, only
    127.0.0.1. Written as JSON, which YAML reads."""
    return json.dumps({
        "use_default_settings": {"engines": {"keep_only": engines}},
        "general": {"instance_name": "retriever"},
        "search": {"formats": ["html", "json"]},
        "server": {"secret_key": secret, "limiter": False, "image_proxy": False, "public_instance": False,
                   "bind_address": "127.0.0.1", "port": port},
        "outgoing": {"request_timeout": 6.0},
    }, indent=2)


# uv's (and pip's) lines worth showing while it works: what it downloads, and each phase's time
PROGRESS = ("Resolved", "Downloading", "Downloaded", "Prepared", "Installed", "Uninstalled", "Audited",
            "Successfully installed")  # the last: pip's


def _run(cmd: list[str], log: Path, say=None) -> None:
    """Run a step, its output into the log as it comes; uv's progress lines also to `say`."""
    with log.open("a", encoding="utf-8") as out:
        out.write(f"$ {' '.join(cmd)}\n")
        out.flush()
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")
        for line in proc.stdout:
            out.write(line)
            out.flush()
            if say and line.strip().startswith(PROGRESS):
                say(line.strip())
        code = proc.wait()
    if code:
        raise RuntimeError(f"{Path(cmd[0]).name} failed (exit {code}); see {log}")


# SearXNG imports the Unix-only pwd module (searx/valkeydb.py), only to word an error about a Valkey
# server, which these settings never use: on Windows a stand-in lets it start.
PWD_SHIM = '''"""Stand-in for the Unix-only pwd module, written by retriever (searxng.py): SearXNG imports it,
and uses it only to word an error about a Valkey server, which retriever's settings never use."""


def getpwuid(uid):
    raise KeyError(uid)
'''


def windows_shims(folder: Path) -> None:
    """On Windows, the stand-in pwd module in SearXNG's environment (also mending an older install)."""
    if sys.platform != "win32":
        return
    shim = folder / "venv" / "Lib" / "site-packages" / "pwd.py"
    if shim.parent.is_dir() and not shim.is_file():
        shim.write_text(PWD_SHIM, encoding="utf-8")


def find_uv() -> str | None:
    """uv: the one running retriever (`uv run` sets UV), else on the PATH."""
    if (uv := os.environ.get("UV")) and Path(uv).is_file():
        return uv
    return shutil.which("uv")


def install(folder: Path, download=None, say=None) -> None:
    """SearXNG's source and an environment with its requirements, in `folder`. `download` gives the
    source zip's bytes (tests pass their own); `say` gets each step and what it took."""
    say = say or (lambda line: None)
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / "install.log"
    if not (folder / "src" / "searx" / "webapp.py").is_file():
        say("downloading SearXNG's source from GitHub")
        started = time.monotonic()
        data = (download or _download)()
        say(f"downloaded {len(data) / 1e6:.1f} MB in {time.monotonic() - started:.1f} s")
        unpacked = folder / "src.new"
        shutil.rmtree(unpacked, ignore_errors=True)
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            zf.extractall(unpacked)
        top = next(p for p in unpacked.iterdir() if p.is_dir())  # searxng-master
        shutil.rmtree(folder / "src", ignore_errors=True)
        top.rename(folder / "src")
        shutil.rmtree(unpacked, ignore_errors=True)
    python = venv_python(folder)
    requirements = str(folder / "src" / "requirements.txt")
    uv = find_uv()
    say(f"installing its packages {'with uv' if uv else 'with pip (uv not found: slower)'}")
    started = time.monotonic()
    if uv:
        if not python.is_file():
            _run([uv, "venv", "--quiet", "--python", sys.executable, str(folder / "venv")], log)
        _run([uv, "pip", "install", "--python", str(python), "-r", requirements], log, say)
    else:
        if not python.is_file():
            _run([sys.executable, "-m", "venv", str(folder / "venv")], log)
        _run([str(python), "-m", "pip", "install", "--progress-bar", "off", "-r", requirements], log, say)
    say(f"installed in {time.monotonic() - started:.1f} s")
    (folder / "installed.json").write_text(json.dumps({"source": SOURCE_ZIP, "when": time.strftime("%Y-%m-%d %H:%M")}),
                                           encoding="utf-8")


def _download() -> bytes:
    import httpx

    with httpx.stream("GET", SOURCE_ZIP, follow_redirects=True, timeout=120) as resp:
        resp.raise_for_status()
        return b"".join(resp.iter_bytes(1 << 16))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LocalSearxng:
    """The one local server of this process. `url` installs and starts it when needed (blocking: call
    it in a thread), and restarts it when the engines change."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.proc: subprocess.Popen | None = None
        self.engines: list[str] = []
        self.base = ""
        self.broken = ""  # why it could not start: not tried again in this process

    def url(self, settings) -> str:
        engines = engines_of(settings)
        if not engines:
            raise RuntimeError("no SearXNG engine is ticked (searxng_engines)")
        with self.lock:
            if self.broken:
                raise RuntimeError(self.broken)
            if self.proc is not None and self.proc.poll() is None and engines == self.engines:
                return self.base
            self.stop()
            folder = home(settings)
            if not installed(folder):  # a search never installs: the menu asks first (setup)
                raise RuntimeError(NOT_INSTALLED)
            try:
                self.base = self._start(folder, engines)
            except Exception as exc:
                self.stop()
                self.broken = f"SearXNG could not start: {exc}"
                raise RuntimeError(self.broken) from exc
            self.engines = engines
            return self.base

    def _start(self, folder: Path, engines: list[str]) -> str:
        windows_shims(folder)
        secret_file = folder / "secret"
        if not secret_file.is_file():
            secret_file.write_text(secrets.token_hex(24), encoding="utf-8")
        port = free_port()
        settings_file = folder / "settings.yml"
        settings_file.write_text(settings_text(engines, port, secret_file.read_text(encoding="utf-8").strip()),
                                 encoding="utf-8")
        env = {**os.environ, "SEARXNG_SETTINGS_PATH": str(settings_file)}
        apart = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform == "win32"
                 else {"start_new_session": True})  # Ctrl+C on a question does not reach it
        log = (folder / "server.log").open("w", encoding="utf-8")
        self.proc = subprocess.Popen([str(venv_python(folder)), "-m", "searx.webapp"], cwd=folder / "src", env=env,
                                     stdout=log, stderr=subprocess.STDOUT, **apart)
        log.close()
        base = f"http://127.0.0.1:{port}"
        wait_until_up(base, self.proc, folder / "server.log")
        logger.info("SearXNG started at %s with %s", base, ", ".join(engines))
        return base

    def stop(self) -> None:
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None


def wait_until_up(base: str, proc: subprocess.Popen, log: Path, wait: float = START_WAIT) -> None:
    import httpx

    until = time.monotonic() + wait
    while time.monotonic() < until:
        if proc.poll() is not None:
            tail = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-3:]
            raise RuntimeError(f"the server stopped (exit {proc.returncode}): {' / '.join(tail)}")
        try:
            if httpx.get(base + "/healthz", timeout=2).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"no answer from {base} in {wait:.0f} s; see {log}")


NOT_INSTALLED = "SearXNG is not installed: tick it in the menu's engine row (Enter at the prompt) to install it"


def setup(settings, say=None, download=None) -> float:
    """Install SearXNG (when it is not) and start it, saying each step: the menu's install, after the
    person said yes. The server stays up for this session. The seconds it took."""
    say = say or (lambda line: None)
    started = time.monotonic()
    folder = home(settings)
    if not installed(folder):
        install(folder, download, say)
    local.broken = ""  # an earlier failure in this session is tried again
    say("starting it")
    t = time.monotonic()
    local.url(settings)
    say(f"started in {time.monotonic() - t:.1f} s, at {local.base}")
    return time.monotonic() - started


def warm(settings) -> None:
    """Start the installed server in the background, so a run's first search does not wait for it."""
    if (settings.searxng_local and not settings.searxng_url and "searxng" in settings.search_providers
            and installed(home(settings))):
        threading.Thread(target=_warm, args=(settings,), daemon=True).start()


def _warm(settings) -> None:
    try:
        local.url(settings)
    except Exception as exc:  # the search reports it
        logger.info("SearXNG did not start in the background: %s", exc)


local = LocalSearxng()
atexit.register(local.stop)
