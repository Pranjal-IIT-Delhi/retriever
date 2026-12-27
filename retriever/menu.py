"""The console's menu: settings, the model and question sets picked with the arrow keys.

Press Enter on an empty line (or type `guide`) and the menu opens in place: each setting with its
current value. Up and Down move, Enter (or Right) opens a setting's choices just below it, Enter picks
one, Esc closes them. A pick is saved to the config file at once, so there is no save step.

- search with: what each search asks, each ticked on or off and all ticked ones asked at once:
  Wikipedia (always), SearXNG (free: a server on this computer, searxng.py; ticking it when it is
  not installed asks first, and yes installs it there and then with uv), and the search APIs whose
  key is set (brave, exa, tavily, jina). Nothing else is asked: free search through ddgs is
  deprecated and left out. Paid search (paid_search) follows the ticks: on with any of the search
  APIs ticked, off with none.
- searxng (just below search with, while SearXNG is ticked): the engines SearXNG asks.
- model: mock (search only, no model call; the default with no model key set or model picked) and the
  models the model server lists for your key, each with its limits, to pick from.
- cross-check (just below sources, while it is auto or local): yes or no. Yes: when your files
  answer, the question as typed is also searched on the web, and where they disagree both quotes are
  shown side by side (rounds.discover, rounds.keep_conflicts).
- your files: the files and folders searched before the web. Enter lists them under "add files or
  folders", which closes the menu for the picker (browse.py) and opens it again after; Enter on one
  of them stops searching it.
- model fallback: yes or no. Yes: a part of the question no source answered gets one plain call to the
  fallback model set in .env (fallback.py), shown as not checked against a source; with none set, the
  row says so.
- cores: how many worker processes turn downloaded pages into text (extract_workers): auto, a
  number up to this computer's logical CPUs, or off (in the program's own process, one page at a time).
- Tests: test set (Enter lists them to pick one), how many of its questions (a number from 1 to all of
  them, typed or changed with Left and Right), which ones (the first ones, or picked at random), then
  start, which names the run it starts, say random10_verified. A run follows the settings above.
  Resume lists the runs that stopped early by that name: Enter goes on with one, with the settings it
  started with and only the questions it has no result for; x takes it off the list (its results stay).

Esc leaves the menu for the prompt, where any line is still a question to research and every typed
command still works. The reranker is not in the menu: it keeps its saved value (`set rerank ...` still
changes it).

Keys are read without a dependency: msvcrt on Windows (PowerShell, Windows Terminal, the old
console), termios on Linux and macOS. The menu is drawn with rich's Live display, so it redraws in
place. `Menu` itself only knows keys and state, so tests drive it with a list of keys.
"""

from __future__ import annotations

import asyncio
import os
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from rich.console import Group
from rich.table import Table
from rich.text import Text

from . import settings_edit as edit

if TYPE_CHECKING:
    from .repl import Repl

# the lines of the open Tests row, in order
TEST_LINES = (TEST_SET, HOW_MANY, WHICH, RESUME, START) = ("test set", "how many", "which ones", "resume", "start")
SHOWN_OPTIONS = 12  # a longer list of choices scrolls
API_KEYS = {"brave": "brave_api_key", "exa": "exa_api_key", "tavily": "tavily_api_key", "jina": "jina_api_key"}

# (label, key, kind) of the menu's rows, in order
ROWS = [
    ("search with", "search_with", "providers"),
    ("searxng", "searxng_engines", "searxng"),  # shown while SearXNG is ticked in search with
    ("human checks", "engine_check", "checks"),  # shown while the SearXNG on this computer is ticked
    ("model", "llm_model", "models"),
    ("model fallback", "model_fallback", "yesno"),
    ("mode", "mode", "setting"),
    ("budget", "budget", "setting"),
    ("sources", "sources", "setting"),
    ("cross-check", "cross_check", "yesno"),  # shown while sources is auto or local
    ("your files", "folders", "folders"),
    ("session", "question_session", "setting"),
    ("cores", "extract_workers", "cores"),
    ("Tests", "tests", "tests"),
]
YES_NO = {key for _, key, kind in ROWS if kind == "yesno"}  # switches the menu shows as yes or no
NOTES = {
    "sources": {"auto": "your files, then the web", "local": "your files only", "web": "the web only"},
    "model_fallback": {"yes": "what no source answers is asked of the fallback model, labelled as not checked",
                       "no": "what no source answers stays unanswered"},
    "cross_check": {"yes": "your files' answers checked on the web; disagreements shown side by side",
                    "no": "your files are not checked against the web"},
    "question_session": {"same": "all questions in one session, an open model connection is reused",
                         "new": "each question in its own session, with its own model connection"},
    "budget": {"small": "up to 20 model calls a question", "standard": "up to 50 model calls a question",
               "large": "up to 120 model calls a question"},
}


# search with's choices, in order; and the order providers are listed in search_providers
PROVIDER_CHOICES = ("wikipedia", "searxng", *API_KEYS)
PROVIDER_ORDER = ("brave", "searxng", "exa", "tavily", "jina", "wikipedia")
INSTALL_LINE = "About 120 MB, in its own environment, with uv; it then starts with each session."
SEARXNG_NOTE = "free: SearXNG on this computer, asking the engines in the row below"
SEARXNG_ENGINE_NOTES = {  # PC runs of 2026-12-19 (48 searches an engine) and 2026-12-27, through SearXNG
    "yandex": "2 searches a question; answered 48 of 48 on a home PC",
    "duckduckgo": "1 a question; works, then a CAPTCHA after many in a row",
    "google": "1 a question; refused there (access denied)",
    "brave": "1 a question; too many requests after about 7 there",
    "qwant": "1 a question; refused there (access denied)"}
ADD_FILES = "add files or folders"
FALLBACK_UNSET = "no fallback model set in .env (see .env.example)"
# the open human checks row: what to do, then the three limits (checks.LIMITS)
CHECK_CHOICES = ("rest", "solve")
CHECK_LABELS = {"rest": "rest the engine", "solve": "let me solve it"}
CHECK_NOTES = {"rest": "it is skipped for a while: 3 minutes, an hour after a CAPTCHA",
               "solve": "a browser window opens for you (google, duckduckgo); light personal use"}
CORES_HINT = ("logical CPUs, which can be more than the physical cores; each worker uses about 100 MB of "
              "memory")


def core_choices(cpus: int) -> list[str]:
    """The cores row's choices: auto, 1, 2, 4, 6, ... up to the CPUs (and the CPUs themselves), off."""
    numbers = [n for n in (1, 2, *range(4, cpus + 1, 2)) if n <= cpus]
    if cpus not in numbers:
        numbers.append(cpus)
    return ["auto", *map(str, numbers), "off"]


def core_value(setting: int) -> str:
    return "auto" if setting < 0 else "off" if setting == 0 else str(setting)


def core_setting(choice: str) -> int:
    return -1 if choice == "auto" else 0 if choice == "off" else int(choice)


def core_note(choice: str, cpus: int) -> str:
    from .extract import worker_count

    if choice == "auto":
        return f"{worker_count(-1)} of {cpus} (one fewer than the CPUs, at most 4)"
    if choice == "off":
        return "pages turned into text in this process, one at a time"
    return f"{choice} of {cpus}"


@dataclass
class Row:
    kind: str  # setting, providers, models, tests
    key: str
    label: str


@dataclass
class Menu:
    """The menu's state; `press` moves it, `view` draws it. `outcome` is set when the menu closes
    with something to do at the prompt: ("run", set, limit, llm, which), llm being the model row's
    choice, or ("continue", run)."""

    repl: Repl
    open: str | None = None  # the key of the row whose choices are shown
    cursor: int = 0
    sub: int = 0
    ticked: set[str] = field(default_factory=set)  # search APIs, or engines, being picked
    models: list[tuple[str, str]] | None = None  # (id, limits) from the model server
    models_from: str = ""  # the server they came from
    test_set: str = ""  # Tests: the set picked
    count: int | None = None  # Tests: how many of its questions; None is all
    typing: bool = False  # Tests: the number is being typed, so the next digit is added to it
    at_random: bool = False  # Tests: which ones
    unfinished: list[Any] = field(default_factory=list)  # Tests: the runs to resume (suites.Run)
    listing: str = ""  # Tests: the line whose list is open, test set or resume
    at: int = 0  # Tests: the cursor in that list
    status: list[tuple[str, str]] = field(default_factory=list)
    done: bool = False
    outcome: tuple | None = None
    fetch_models: Callable[[Any], tuple[str, list[tuple[str, str]] | None]] | None = None
    asking: str = ""  # a yes-or-no question waiting for y or n: "install_searxng"

    def __post_init__(self) -> None:
        self.fetch_models = self.fetch_models or fetch_models

    @property
    def settings(self):
        return self.repl.settings

    @property
    def rows(self) -> list[Row]:
        return [Row(kind, key, label) for label, key, kind in ROWS
                if (kind != "searxng" or self.searxng_on())
                and (kind != "checks" or (self.searxng_on() and not self.settings.searxng_url))
                and (key != "cross_check" or self.settings.sources != "web")]

    def choices(self, row: Row) -> list[str]:
        if row.kind == "setting":
            return edit.choices(row.key)
        if row.kind == "providers":
            return list(PROVIDER_CHOICES)
        if row.kind == "models":
            return ["mock", *(m for m, _ in self.models or [])]
        if row.kind == "tests":
            return list(TEST_LINES)
        if row.kind == "cores":
            return core_choices(self.cpus())
        if row.kind == "folders":
            return [ADD_FILES, *self.settings.folders]
        if row.kind == "yesno":
            return ["yes", "no"]
        if row.kind == "searxng":
            from .searxng import SEARXNG_ENGINES

            return list(SEARXNG_ENGINES)
        if row.kind == "checks":
            from .checks import LIMITS

            return [*CHECK_CHOICES, *(name for name, _ in LIMITS)]
        return []

    def searxng_on(self) -> bool:
        """SearXNG is searched: listed in search_providers, with a server of the user's or our own."""
        s = self.settings
        return "searxng" in s.search_providers and bool(s.searxng_url or s.searxng_local)

    def searxng_engines(self) -> list[str]:
        from .searxng import engines_of

        return engines_of(self.settings)

    def cpus(self) -> int:
        from .extract import cpu_count

        return cpu_count()

    def sets(self) -> list[str]:
        from .suites import question_sets

        return list(question_sets())

    def value(self, name: str) -> str:
        current = getattr(self.settings, name)
        if name in YES_NO:
            return "yes" if current else "no"
        return edit.show(name, current)

    def keyed(self) -> list[str]:
        """The search APIs whose key is set."""
        return [p for p, key in API_KEYS.items() if getattr(self.settings, key)]

    def searched_apis(self) -> list[str]:
        """The search APIs ticked on: listed in search_providers, keyed, and paid search on."""
        if not self.settings.paid_search:
            return []
        return [p for p in API_KEYS if p in self.settings.search_providers and p in self.keyed()]

    def searched(self) -> list[str]:
        """What search with asks now, in its order: Wikipedia, SearXNG when on, the ticked search APIs."""
        return ["wikipedia", *(["searxng"] if self.searxng_on() else []), *self.searched_apis()]

    # --- keys ---

    def press(self, key: str) -> None:
        if self.asking:
            self.answer(key)
            return
        self.status = []
        rows = self.rows
        row = rows[self.cursor]
        if self.open is None:
            if key in ("up", "k"):
                self.cursor = (self.cursor - 1) % len(rows)
            elif key in ("down", "j"):
                self.cursor = (self.cursor + 1) % len(rows)
            elif key in ("enter", "right", "space"):
                self.choose_row(row)
            elif key in ("esc", "q", "ctrl-c", "left", "backspace"):
                self.done = True
            return
        if row.kind == "tests":
            self.press_list(key) if self.listing else self.press_tests(key)
            return
        options = self.choices(row)
        if row.kind == "checks" and self.sub >= len(CHECK_CHOICES) and key in ("left", "right", "enter", "space"):
            self.change_limit(options[self.sub], key)
        elif key in ("esc", "ctrl-c", "backspace", "left"):
            self.open = None
        elif key in ("up", "k"):
            self.sub = (self.sub - 1) % max(len(options), 1)
        elif key in ("down", "j"):
            self.sub = (self.sub + 1) % max(len(options), 1)
        elif key == "space" and row.kind == "providers":
            self.tick(options[self.sub])
        elif key == "space" and row.kind == "searxng":
            self.ticked ^= {options[self.sub]}
        elif key in ("enter", "space", "right"):
            self.pick(row, options)

    # --- the open Tests row ---

    def total(self) -> int:
        """How many questions the picked set has; 0 with none picked."""
        from .suites import count_questions, question_sets

        path = question_sets().get(self.test_set)
        return count_questions(path) if path else 0

    def which(self) -> str:
        from .suites import FIRST, RANDOM

        return RANDOM if self.at_random else FIRST

    def label(self) -> str:
        from .suites import run_label

        total = self.total()
        return run_label(self.test_set, self.count or total, self.which(), total)

    def press_tests(self, key: str) -> None:
        line, typed, self.typing = TEST_LINES[self.sub], self.typing, False
        if len(key) == 1 and key in "-0123456789":
            self.type_count(key, typed)
        elif key == "backspace" and line == HOW_MANY:  # empty is all of them
            self.count = (self.count or self.total()) // 10 or None
            self.typing = self.count is not None
        elif key in ("up", "k", "down", "j"):
            self.sub = (self.sub + (1 if key in ("down", "j") else -1)) % len(TEST_LINES)
        elif key in ("left", "right") and line == HOW_MANY:
            self.set_count((self.count or self.total()) + (1 if key == "right" else -1))
        elif key in ("left", "right", "enter", "space") and line == WHICH:
            self.at_random = not self.at_random
        elif key in ("esc", "ctrl-c", "backspace", "left"):
            self.open = None
        elif key not in ("enter", "space", "right"):
            return
        elif line == HOW_MANY:
            self.sub += 1
        elif line == RESUME and not self.unfinished:
            self.status = [("No run stopped early, so there is nothing to resume.", "dim")]
        elif line == START and self.test_set:
            self.outcome = ("run", self.test_set, self.count, not self.settings.mock_llm, self.which())
            self.done = True
        else:
            self.open_list(RESUME if line == RESUME else TEST_SET)

    def type_count(self, key: str, typed: bool) -> None:
        """A digit typed on any line of Tests: `20` is twenty questions. Only 1 to all of the set's
        questions is taken; anything else says so and changes nothing, but for a number past the
        last question, which becomes all of them."""
        total = self.total()
        if not total:
            self.status = [("Pick a test set first: how many depends on it.", "yellow")]
            return
        self.sub, self.typing = TEST_LINES.index(HOW_MANY), typed
        number = -1 if key == "-" else (self.count or total) * 10 + int(key) if typed else int(key)
        if number > 0:
            self.set_count(number)
            self.typing = True
        if not 0 < number <= total:
            self.status = [(f"{self.test_set} has {total} questions: type a number from 1 to {total}.", "yellow")]

    def set_count(self, number: int) -> None:
        total = self.total()
        if total:
            self.count = None if number >= total else max(number, 1)

    def open_list(self, line: str) -> None:
        self.listing, self.sub = line, TEST_LINES.index(line)
        sets = self.sets()
        self.at = sets.index(self.test_set) if line == TEST_SET and self.test_set in sets else 0

    def press_list(self, key: str) -> None:
        """A key while the question sets, or the runs to resume, are listed."""
        options = self.sets() if self.listing == TEST_SET else self.unfinished
        if key in ("esc", "ctrl-c", "backspace", "left") or not options:
            self.listing = ""
        elif key in ("up", "k", "down", "j"):
            self.at = (self.at + (1 if key in ("down", "j") else -1)) % len(options)
        elif key == "x" and self.listing == RESUME:
            options.pop(self.at).forget()
            self.at = min(self.at, max(len(options) - 1, 0))
            self.listing = self.listing if options else ""
            self.status = [("Taken off the list. Its results are kept in evals/results.", "dim")]
        elif key in ("enter", "space", "right") and self.listing == RESUME:
            self.outcome, self.done = ("continue", options[self.at]), True
        elif key in ("enter", "space", "right"):
            self.test_set, self.listing = options[self.at], ""
            self.set_count(self.count or self.total())  # a number the new set does not have becomes all
            self.sub = TEST_LINES.index(HOW_MANY)

    def choose_row(self, row: Row) -> None:
        if row.kind == "providers":
            self.open_providers()
            return
        if row.kind == "searxng":
            self.open = row.key
            self.ticked = set(self.searxng_engines())
            self.sub = 0
            return
        if row.kind == "models":
            self.models_from, self.models = self.fetch_models(self.settings)
            if not self.models:  # mock is still there to pick
                self.status = [((f"Could not list the models at {self.models_from}. Check the address and key "
                                 "with `retriever setup`, or type set llm_model NAME.") if self.models_from else
                                ("No model server was found: start a local one (Ollama, LM Studio), or set an "
                                 "address and key with `retriever setup`."), "yellow")]
        if row.kind == "tests":
            from .suites import unfinished_runs

            self.unfinished, self.typing, self.listing = unfinished_runs(), False, ""
        options = self.choices(row)
        self.open = row.key
        if row.kind == "tests":
            self.sub = 0
            if not self.sets():
                from .suites import no_sets_line

                self.status = [(no_sets_line(), "yellow")]
            return
        if row.kind == "folders":
            self.sub = 0
            return
        if row.kind == "cores":
            current = core_value(self.settings.extract_workers)
        else:
            current = "mock" if row.kind == "models" and self.settings.mock_llm else self.value(row.key)
        self.sub = options.index(current) if current in options else 0

    def open_providers(self) -> None:
        """Wikipedia (always), SearXNG and the search APIs with a key, to tick."""
        self.open = "search_with"
        self.cursor = next(i for i, row in enumerate(self.rows) if row.key == "search_with")
        self.ticked = set(self.searched())
        self.sub = 1

    def tick(self, name: str) -> None:
        if name == "wikipedia":
            self.status = [("Wikipedia is always searched.", "dim")]
        elif name == "searxng":
            self.ticked ^= {name}
        elif name not in self.keyed():
            self.status = [(f"No {name} key is set: add one with `retriever setup`.", "dim")]
        else:
            self.ticked ^= {name}

    def pick(self, row: Row, options: list[str]) -> None:
        if row.kind == "providers":  # Enter keeps the ticks
            if "searxng" in self.ticked and not self.settings.searxng_url and not self.searxng_installed():
                self.asking = "install_searxng"
                self.status = [(f"SearXNG is not installed. Install it now? {INSTALL_LINE}", "yellow"),
                               ("y install now · n not now (SearXNG stays off)", "bold")]
            else:
                self.keep_providers()
            return
        if row.kind == "searxng":  # Enter keeps the ticks
            if not self.ticked & set(options):
                self.status = [("Tick at least one engine (Space), or Esc to keep the ones you had.", "yellow")]
                return
            self.keep({"searxng_engines": [e for e in options if e in self.ticked]})
            return
        if row.kind == "models":
            if self.sub == 0:
                self.keep({"mock_llm": True})
                return
            changes: dict[str, Any] = {"llm_model": options[self.sub], "mock_llm": False}
            if not self.settings.llm_base_url and self.models_from:
                changes["llm_base_url"] = self.models_from  # the local server the list came from
            self.keep(changes)
            return
        if row.kind == "cores":
            self.keep({"extract_workers": core_setting(options[self.sub])})
            return
        if row.kind == "yesno":
            self.keep({row.key: options[self.sub] == "yes"})
            return
        if row.kind == "checks":
            self.choose_check(options[self.sub])
            return
        if row.kind == "folders":
            if self.sub == 0:
                self.outcome = ("browse",)  # the picker at the prompt, then the menu again
                self.done = True
                return
            self.status = [(line, "green") for line in self.repl.remove([options[self.sub]])]
            self.sub = min(self.sub, len(self.choices(row)) - 1)
            return
        self.keep({row.key: edit.parse_value(row.key, options[self.sub])})

    def choose_check(self, choice: str) -> None:
        from . import browser_search, checks

        if not self.keep({"engine_check": choice}) or choice != "solve":
            return
        for engine in browser_search.ENGINES:  # one that rests is what it was chosen for: ask it again
            checks.wake(engine)
        if not browser_search.available():
            self.status.append((browser_search.NEEDS_EXTRA + ".", "yellow"))

    def change_limit(self, name: str, key: str) -> None:
        """Left and Right on a limit: one check less or more, never under its least (checks.LEAST)."""
        from .checks import LEAST, with_limit

        now = getattr(self.settings, name)
        if key not in ("left", "right"):
            self.status = [("← → change it.", "dim")]
        elif key == "left" and now <= LEAST[name]:
            self.status = [(f"{LEAST[name]} is the least: with fewer, solving checks makes no sense.", "yellow")]
        else:
            at = self.open
            changed = with_limit(self.settings, name, now + (1 if key == "right" else -1))
            self.keep({n: v for n, v in changed.items() if v != getattr(self.settings, n)})
            self.open = at

    def keep_providers(self) -> None:
        self.keep(provider_changes(self.settings, self.ticked))

    def answer(self, key: str) -> None:
        """y or n to the question waiting (installing SearXNG); any other key asks again."""
        if key in ("y", "Y"):
            self.asking = ""
            self.outcome = ("install_searxng", set(self.ticked))  # installed at the prompt, then the menu again
            self.done = True
        elif key in ("n", "N", "esc", "ctrl-c"):
            self.asking = ""
            self.ticked.discard("searxng")
            self.status = [("SearXNG left off. Tick it again to install it.", "dim")]
        else:
            self.status = self.status[:2]

    def searxng_installed(self) -> bool:
        from .searxng import home, installed

        return installed(home(self.settings))

    def keep(self, changes: dict[str, Any]) -> bool:
        """Save these settings to the config file now; False (and the reason shown) when refused."""
        try:
            self.status = self.repl.keep(changes)
        except edit.SettingError as exc:
            self.status = [(str(exc), "red")]
            return False
        self.open = None
        return True

    # --- drawing ---

    def row_value(self, row: Row) -> tuple[str, str]:
        """The value shown for a row, and the note after it."""
        s = self.settings
        if row.kind == "providers":
            searched = self.searched()
            if searched == ["wikipedia"]:
                return "wikipedia", "only Wikipedia: Enter to tick SearXNG (free) or a search API"
            return ", ".join(searched), "all asked at once, their results merged"
        if row.kind == "models":
            model = s.llm_model or "found automatically"
            limits = dict(self.models or []).get(s.llm_model, "")
            where = s.llm_base_url.split("//")[-1].split("/")[0] if s.llm_base_url else "a local server"
            if s.mock_llm:
                return "mock", "search only, no model call"
            return model, " · ".join(p for p in (limits, where) if p)
        if row.kind == "tests":
            return f"{len(self.sets())} question sets", "run one with the settings above, then its report"
        if row.kind == "cores":
            value = core_value(s.extract_workers)
            return value, core_note(value, self.cpus())
        if row.kind == "folders":
            n = len(s.folders)
            value = f"{n} added" if n else "none"
            if n and s.sources == "web":
                return value, "not searched while sources is web"
            return value, "searched before the web; Enter to add or remove"
        if row.kind == "searxng":
            if s.searxng_url:
                return "your server", f"{s.searxng_url}: its own settings pick the engines"
            return ", ".join(self.searxng_engines()), "the engines SearXNG asks, all at once"
        if row.kind == "checks":
            if s.engine_check == "rest":
                return CHECK_LABELS["rest"], "when an engine asks for a CAPTCHA, it is skipped for a while"
            return CHECK_LABELS["solve"], (f"at most {s.checks_per_run} in a run, {s.checks_per_2_runs} in 2, "
                                           f"{s.checks_per_5_runs} in 5 in a row")
        value = self.value(row.key)
        notes = NOTES.get(row.key, {})
        if row.key == "model_fallback" and not (s.fallback_llm_base_url and s.fallback_llm_model):
            return value, FALLBACK_UNSET
        if row.key == "mode":
            from .repl import MODES

            notes = MODES
        return value, notes.get(value, "")

    def view(self) -> Group:
        table = Table.grid(padding=(0, 2))
        table.add_column(no_wrap=True, min_width=1)
        table.add_column(no_wrap=True, min_width=max(len(label) for label, _, _ in ROWS))
        table.add_column(no_wrap=True, min_width=16, max_width=46, overflow="ellipsis")  # fits "[x] wikipedia"
        # The only column that may wrap, so the only one a narrow window makes narrower; its notes are
        # one line all the same (note_text), cut with an ellipsis.
        table.add_column(style="dim")
        for i, row in enumerate(self.rows):
            if row.kind == "tests":
                table.add_row("", "", "", "")
            here = i == self.cursor and self.open is None
            pointer = Text("›", style="bold cyan") if i == self.cursor else Text(" ")
            label = Text(row.label, style="reverse bold" if here else ("bold" if i == self.cursor or row.kind == "tests"
                                                                         else ""))
            value, note = self.row_value(row)
            table.add_row(pointer, label, Text(value, style="cyan"), note_text(note))
            if self.open == row.key:
                for *line, note in self.option_rows(row):
                    table.add_row(*line, note_text(note))
        parts: list = [Text("Settings", style="bold cyan"), table]
        if self.open == "extract_workers":
            parts.append(Text(f"  Counted in {CORES_HINT}.", style="dim"))
        parts += [Text("  " + line, style=style) for line, style in self.status]
        parts.append(Text(self.keys_line(), style="dim"))
        return Group(*parts)

    def option_rows(self, row: Row) -> list[tuple]:
        """The open row's choices, each (mark, label, value, note); a long list scrolls around the cursor."""
        if row.kind == "tests":
            return self.test_rows()
        options = self.choices(row)
        lines: list[tuple] = []
        if row.kind == "providers":
            keyed = self.keyed()
            for j, name in enumerate(options):
                box = "[x]" if name in self.ticked else "[ ]"
                note = ("always searched" if name == "wikipedia" else self.searxng_note() if name == "searxng"
                        else "key set" if name in keyed else "no key set")
                style = self._chosen(j) or ("" if name in keyed or name in ("wikipedia", "searxng") else "dim")
                lines.append(("", Text(f"{box} {name}", style=style), note))
        elif row.kind == "searxng":
            for j, name in enumerate(options):
                box = "[x]" if name in self.ticked else "[ ]"
                lines.append(("", Text(f"{box} {name}", style=self._chosen(j)), SEARXNG_ENGINE_NOTES.get(name, "")))
        elif row.kind == "checks":
            from .checks import LEAST, LIMITS

            for j, choice in enumerate(CHECK_CHOICES):
                mark = "●" if choice == self.settings.engine_check else "○"
                lines.append(("", Text(f"{mark} {CHECK_LABELS[choice]}", style=self._chosen(j)), CHECK_NOTES[choice]))
            for j, (name, span) in enumerate(LIMITS, start=len(CHECK_CHOICES)):
                of = "a run is one question, or one whole question set" if span == 1 else f"{span} runs in a row"
                lines.append((Text("most in a run" if span == 1 else f"most in {span} runs", style=self._chosen(j)),
                              Text(f"‹ {getattr(self.settings, name)} ›", style="cyan"), f"at least {LEAST[name]}; {of}"))
        elif row.kind == "folders":
            lines.append(("", Text(f"+ {ADD_FILES}", style=self._chosen(0) or "green"),
                          "a picker walks this computer's drives and folders"))
            for j, path in enumerate(options[1:], start=1):
                missing = "" if Path(path).expanduser().exists() else "not found · "
                lines.append(("", Text(path, style=self._chosen(j)), f"{missing}Enter stops searching it"))
        elif row.kind == "cores":
            cpus, current = self.cpus(), core_value(self.settings.extract_workers)
            for j, option in enumerate(options):
                lines.append(("", Text(f"{'●' if option == current else '○'} {option}", style=self._chosen(j)),
                              core_note(option, cpus)))
        elif row.kind == "models":
            mock = self.settings.mock_llm
            current = None if mock else self.settings.llm_model
            lines.append(("", Text(f"{'●' if mock else '○'} mock", style=self._chosen(0)),
                          "search only, no model call"))
            for j, (name, limits) in enumerate(self.models or [], start=1):
                mark = "●" if name == current else "○"
                lines.append(("", Text(f"{mark} {name}", style=self._chosen(j)), limits))
        else:
            notes = NOTES.get(row.key, {})
            if row.key == "mode":
                from .repl import MODES

                notes = MODES
            current = self.value(row.key)
            for j, option in enumerate(options):
                lines.append(("", Text(f"{'●' if option == current else '○'} {option}",
                                       style=self._chosen(j)), notes.get(option, "")))
        return scrolled(lines, self.sub)

    def test_rows(self) -> list[tuple]:
        """The open Tests row: its lines, and below test set or resume the list opened there."""
        s, total = self.settings, self.total()
        count = self.count or total
        uses = "search only, no model call" if s.mock_llm else f"{s.llm_model or 'the model found'}, budget {s.budget}"
        if apis := self.searched_apis():
            uses += f" · paid search: {', '.join(apis)}"
        waiting = len(self.unfinished)
        values = {
            TEST_SET: (self.test_set or "pick one", f"{total} questions" if total else "Enter lists them"),
            HOW_MANY: (f"‹ {count} ›" if total else "–",
                       "" if not total else f"all of them; type a number from 1 to {total}" if not self.count
                       else f"of {total}; type a number, or ← → for one less or more"),
            WHICH: (f"‹ {self.which()} ›", "every question is run while how many is all" if total and not self.count
                    else "a different pick each run" if self.at_random else "in the set's own order"),
            RESUME: (f"{waiting} stopped early" if waiting else "none", "Enter lists them, to go on with one"
                     if waiting else "a run that stops early is listed here, to go on without repeating questions"),
            START: (self.label() if total else "–", uses if total else "pick a test set first"),
        }
        rows: list[tuple] = []
        for j, name in enumerate(TEST_LINES):
            here = j == self.sub and not self.listing
            value, note = values[name]
            style = "green" if name == RESUME and waiting else "cyan"
            rows.append((Text("▸", style="bold cyan") if here else Text(" "),
                         Text(name, style="reverse bold" if here else ""), Text(value, style=style), note))
            if name == self.listing:
                rows += scrolled(self.list_lines(), self.at)
        return rows

    def list_lines(self) -> list[tuple]:
        """The open list's lines, each (label, value, note): the question sets, or the runs to resume."""
        def marked(j: int) -> str:
            return "reverse bold" if j == self.at else ""

        if self.listing == TEST_SET:
            from .suites import ABOUT, count_questions, question_sets

            return [("", Text(f"{'●' if name == self.test_set else '○'} {name}", style=marked(j)),
                     " · ".join(p for p in (f"{count_questions(path)} questions", ABOUT.get(name, "")) if p))
                    for j, (name, path) in enumerate(question_sets().items())]
        lines: list[tuple] = []
        for j, run in enumerate(self.unfinished):
            model = "search only" if run.settings.get("mock_llm") else run.settings.get("llm_model") or "the model"
            lines.append(("", Text(run.label, style=marked(j)),
                          f"{run.done} of {len(run.ids)} done · {model} · {run.when}"))
        return lines

    def searxng_note(self) -> str:
        from .searxng import INSTALL_SIZE, home, installed

        s = self.settings
        if s.searxng_url:
            return f"your SearXNG server, {s.searxng_url}"
        return SEARXNG_NOTE + ("; installed" if installed(home(s)) else f"; asks to install ({INSTALL_SIZE})")

    def _chosen(self, j: int) -> str:
        return "reverse bold" if j == self.sub else ""

    def keys_line(self) -> str:
        if self.asking:
            return "  y yes · n no"
        if self.open in ("search_with", "searxng_engines"):
            return "  ↑↓ move · Space tick · Enter keep · Esc cancel"
        if self.open == "tests":
            return "  ↑↓ move · " + {
                TEST_SET: "Enter pick · Esc back", RESUME: "Enter go on with it · x take it off the list · Esc back",
            }.get(self.listing, {HOW_MANY: "type a number, or ←→ · Enter next · Esc close",
                                 WHICH: "←→ change · Esc close", START: "Enter start · Esc close",
                                 }.get(TEST_LINES[self.sub], "Enter open · Esc close"))
        if self.open == "engine_check":
            return "  ↑↓ move · " + ("Enter choose and save" if self.sub < len(CHECK_CHOICES) else "←→ change") + " · Esc close"
        if self.open == "folders":
            return "  ↑↓ move · Enter add, or stop searching the one picked · Esc close"
        if self.open:
            return "  ↑↓ move · Enter choose and save · Esc close"
        return "  ↑↓ move · Enter open · Esc back to the prompt, where you type a question"


def note_text(note: str) -> Text:
    return Text(note, no_wrap=True, overflow="ellipsis")


def scrolled(lines: list[tuple], at: int) -> list[tuple]:
    """A list's lines with the cursor's mark on line `at`; a long list scrolls around it."""
    rows = [(Text("▸", style="bold cyan") if j == at else Text(" "), *line) for j, line in enumerate(lines)]
    if len(rows) <= SHOWN_OPTIONS:
        return rows
    start = min(max(at - SHOWN_OPTIONS // 2, 0), len(rows) - SHOWN_OPTIONS)
    shown = rows[start:start + SHOWN_OPTIONS]
    if start:
        shown.insert(0, (Text(" "), "", Text(f"↑ {start} more", style="dim"), ""))
    if start + SHOWN_OPTIONS < len(rows):
        shown.append((Text(" "), "", Text(f"↓ {len(rows) - start - SHOWN_OPTIONS} more", style="dim"), ""))
    return shown


def provider_changes(s, ticked: set[str]) -> dict[str, Any]:
    """The settings for search with's ticks: exactly the ticked providers are asked, all at once,
    with Wikipedia always (free search through ddgs is deprecated and left out, the fallback too);
    SearXNG is a server of our own unless searxng_url is set. Paid search is on while a search API is
    ticked and off with none, so no paid key is used then, the Jina Reader's for pages included."""
    sx, apis = "searxng" in ticked, [p for p in API_KEYS if p in ticked]
    providers = [p for p in PROVIDER_ORDER if p in apis or (p == "searxng" and sx) or p == "wikipedia"]
    return {"search_providers": providers, "search_fallback": ["wikipedia"], "web_scraping": "auto",
            "searxng_local": sx and not s.searxng_url, "paid_search": bool(apis)}


def fetch_models(settings) -> tuple[str, list[tuple[str, str]] | None]:
    """(the server's address, its chat models with their limits): the configured server with your
    key, else the first local server that answers."""
    from .endpoint import detect_local_servers, list_model_details

    async def go() -> tuple[str, list[tuple[str, str]] | None]:
        if settings.llm_base_url:
            return settings.llm_base_url, await list_model_details(settings.llm_base_url, settings.llm_api_key)
        import httpx

        async with httpx.AsyncClient() as http:
            servers = await detect_local_servers(http)
        if not servers:
            return "", None
        url = servers[0][1]
        return url, await list_model_details(url, "")

    return asyncio.run(go())


# --- keys from the terminal ---

WINDOWS_KEYS = {"H": "up", "P": "down", "M": "right", "K": "left", "G": "home", "O": "end", "I": "pageup",
                "Q": "pagedown"}
POSIX_KEYS = {"[A": "up", "[B": "down", "[C": "right", "[D": "left", "OA": "up", "OB": "down", "OC": "right",
              "OD": "left", "[H": "home", "[F": "end", "OH": "home", "OF": "end", "[1": "home", "[4": "end",
              "[5": "pageup", "[6": "pagedown"}
PLAIN_KEYS = {"\r": "enter", "\n": "enter", "\x1b": "esc", " ": "space", "\x03": "ctrl-c", "\x7f": "backspace",
              "\x08": "backspace", "\t": "down"}


def name_key(text: str) -> str:
    """One key as the menu names it, from the characters the terminal sent."""
    if text.startswith("\x1b") and len(text) > 1:
        return POSIX_KEYS.get(text[1:3], "esc")
    return PLAIN_KEYS.get(text, text.lower())


def windows_keys() -> Iterator[str]:
    import msvcrt

    while True:
        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            yield WINDOWS_KEYS.get(msvcrt.getwch(), "")
        else:
            yield name_key(char)


def posix_keys(fd: int) -> Iterator[str]:
    import select

    while True:
        text = os.read(fd, 1).decode(errors="ignore")
        if text == "\x1b":
            while select.select([fd], [], [], 0.03)[0]:
                text += os.read(fd, 1).decode(errors="ignore")
                if len(text) >= 3 and not text[-1].isdigit() or len(text) >= 6:  # ESC [ 5 ~ is Page Up
                    break
        yield name_key(text)


def can_open() -> bool:
    """The menu needs a terminal on both ends; piped input gets the typed commands only."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def open_menu(repl: Repl, keys: Iterator[str] | None = None, show: Callable[[Any], None] | None = None,
              start: str | None = None) -> Menu:
    """Run the menu until it closes; `keys` and `show` stand in for the terminal in tests."""
    menu = Menu(repl)
    if start:
        menu.cursor = next(i for i, row in enumerate(menu.rows) if row.key == start)
        menu.choose_row(menu.rows[menu.cursor])
    if keys is not None:
        _loop(menu, keys, show or (lambda view: None))
        return menu
    run_in_terminal(menu, repl.out)
    return menu


def run_in_terminal(screen: Any, out: Any) -> None:
    """Draw `screen` in place and feed it keys until it is done. Anything with `press(key)`, `view()`
    and `done` works: the menu, and the file picker (browse.py)."""
    from rich.live import Live

    with Live(screen.view(), console=out, auto_refresh=False, transient=True) as live:
        def draw(view: Any) -> None:
            live.update(view, refresh=True)

        if os.name == "nt":
            _loop(screen, windows_keys(), draw)
        else:
            import termios
            import tty

            fd = sys.stdin.fileno()
            saved = termios.tcgetattr(fd)
            try:
                tty.setcbreak(fd)
                _loop(screen, posix_keys(fd), draw)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, saved)


def _loop(menu: Any, keys: Iterator[str], show: Callable[[Any], None]) -> None:
    show(menu.view())
    try:
        for key in keys:
            if not key:
                continue
            menu.press(key)
            if menu.done:
                break
            show(menu.view())
    except KeyboardInterrupt:  # Ctrl+C where the terminal sends it as a signal: leave the menu, not the console
        menu.done = True
