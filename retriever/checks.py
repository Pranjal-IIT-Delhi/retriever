"""What to do when a search engine asks for a human check (a CAPTCHA, "unusual traffic"), and the two
things retriever remembers about it between sessions, in one small file (engine_checks.json in
retriever's data folder):

- resting: until when an engine that refused is left alone. SearXNG does the same, but forgets it when
  it stops, so a new session asked a blocking engine again at once.
- runs: how many checks each of the last five runs put in front of the person. A run is one question
  asked, or one whole question set, however many questions it has.

With engine_check=rest (the default) an engine that refuses rests. With engine_check=solve the person
solves the check in a browser window (browser_search.py), at most checks_per_run times in a run,
checks_per_2_runs in two runs in a row and checks_per_5_runs in five; the strictest limit wins. Past it,
or when nobody solves the check in time, the engine rests.
"""

from __future__ import annotations

import contextlib
import json
import logging
import threading
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

REST_AFTER_CAPTCHA = 3600.0  # seconds; the same rests SearXNG gives an engine
REST_AFTER_REFUSAL = 180.0
LONGEST = 5  # runs remembered: the widest limit
# (setting, runs in a row it covers), and with it the least each may be set to
LIMITS = (("checks_per_run", 1), ("checks_per_2_runs", 2), ("checks_per_5_runs", 5))
LEAST = {"checks_per_run": 2, "checks_per_2_runs": 2, "checks_per_5_runs": 3}

_lock = threading.Lock()
_in_set = False


def state_file() -> Path:
    from .searxng import data_dir

    return data_dir() / "engine_checks.json"


def _read() -> dict[str, Any]:
    try:
        data = json.loads(state_file().read_text(encoding="utf-8"))
        return {"resting": {str(k): float(v) for k, v in data["resting"].items()},
                "runs": [int(n) for n in data["runs"]][-LONGEST:]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"resting": {}, "runs": []}


def _write(data: dict[str, Any]) -> None:
    path = state_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    except OSError as exc:  # it only remembers less
        logger.info("could not write %s: %s", path, exc)


# --- runs and their limits ----------------------------------------------------------------------


def begin_run() -> None:
    """A question starts a run, unless it is one of a question set's (question_set)."""
    if not _in_set:
        _add_run()


def _add_run() -> None:
    with _lock:
        data = _read()
        data["runs"] = [*data["runs"], 0][-LONGEST:]
        _write(data)


@contextlib.contextmanager
def question_set():
    """Everything inside is one run."""
    global _in_set
    _add_run()
    _in_set = True
    try:
        yield
    finally:
        _in_set = False


def checks_left(settings) -> int:
    """How many more checks this run may show: the strictest of the three limits."""
    runs = _read()["runs"]
    return max(0, min(getattr(settings, name) - sum(runs[-span:]) for name, span in LIMITS))


def take_check(settings) -> bool:
    """Count a check about to be shown; False, and nothing counted, when the limits allow no more."""
    with _lock:
        if checks_left(settings) < 1:
            return False
        data = _read()
        runs = data["runs"] or [0]
        data["runs"] = [*runs[:-1], runs[-1] + 1]
        _write(data)
        return True


def with_limit(settings, name: str, value: int) -> dict[str, int]:
    """The three limits with one changed: never under its least, and the others moved along when they
    would contradict it (two runs in a row cannot allow fewer checks than one of them)."""
    names = [n for n, _ in LIMITS]
    at, value = names.index(name), max(value, LEAST[name])
    return {n: value if i == at else max(getattr(settings, n), value) if i > at else min(getattr(settings, n), value)
            for i, n in enumerate(names)}


# --- resting ------------------------------------------------------------------------------------


def refusal(error: str) -> float | None:
    """How long an engine that gave this error rests; None when it is no refusal (a timeout), or
    SearXNG only repeats an earlier one ("Suspended: ...")."""
    why = error.lower()
    if why.startswith("suspended"):
        return None
    if "captcha" in why:
        return REST_AFTER_CAPTCHA
    return REST_AFTER_REFUSAL if "access denied" in why or "too many requests" in why else None


def rest(engine: str, seconds: float) -> None:
    with _lock:
        data = _read()
        data["resting"][engine] = max(data["resting"].get(engine, 0.0), time.time() + seconds)
        _write(data)


def wake(engine: str) -> None:
    with _lock:
        data = _read()
        if data["resting"].pop(engine, None) is not None:
            _write(data)


def resting_until(engine: str) -> float | None:
    """When a resting engine is asked again (a time.time()), or None when it is not resting."""
    until = _read()["resting"].get(engine, 0.0)
    # never longer than the longest rest: a clock that was set back would keep an engine out for good
    return until if 0 < until - time.time() <= REST_AFTER_CAPTCHA else None
