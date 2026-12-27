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
- Tests: the question sets, under how many questions to run (Left and Right, or type any number) and
  which ones (the first ones, or picked at random). A run follows the settings above. One that
  stopped early is offered first, as continue: it goes on with the settings it started with, and x
  takes it off the list (its results stay).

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

QUESTION_COUNTS = (None, 1, 5, 10, 25)  # Tests, how many: what Left and Right step through; None is all
MOST_QUESTIONS = 9999  # the largest number that can be typed there
HOW_MANY, WHICH = "how many", "which ones"
CONTINUE = "continue "  # an unfinished run's choice: this, then its results file's name
SHOWN_RUNS = 3  # the unfinished runs offered, newest first
SHOWN_OPTIONS = 12  # a longer list of choices scrolls
API_KEYS = {"brave": "brave_api_key", "exa": "exa_api_key", "tavily": "tavily_api_key", "jina": "jina_api_key"}

# (label, key, kind) of the menu's rows, in order
ROWS = [
    ("search with", "search_with", "providers"),
    ("searxng", "searxng_engines", "searxng"),  # shown while SearXNG is ticked in search with
    ("model", "llm_model", "models"),
    ("model fallback", "model_fallback", "yesno"),
    ("mode", "mode", "setting"),
    ("budget", "budget", "setting"),
    ("sources", "sources", "setting"),
    ("cross-check", "cross_check", "yesno"),  # shown while sources is auto or local
    ("your files", "folders", "folders"),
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
    "budget": {"small": "up to 20 model calls a question", "standard": "up to 50 model calls a question",
               "large": "up to 120 model calls a question"},
}


# search with's choices, in order; and the order providers are listed in search_providers
PROVIDER_CHOICES = ("wikipedia", "searxng", *API_KEYS)
PROVIDER_ORDER = ("brave", "searxng", "exa", "tavily", "jina", "wikipedia")
INSTALL_LINE = "About 120 MB, in its own environment, with uv; it then starts with each session."
SEARXNG_NOTE = "free: SearXNG on this computer, asking the engines in the row below"
SEARXNG_ENGINE_NOTES = {  # PC run of 2026-12-19 through SearXNG, older48 (48 searches an engine)
    "bing": "answered 48 of 48 on a home PC", "yandex": "answered 48 of 48 on a home PC",
    "duckduckgo": "a CAPTCHA 45 times of 48 there", "brave": "too many requests 38 times of 48 there",
    "google": "refused there (access denied)", "qwant": "refused there (access denied)",
    "mojeek": "no results there", "startpage": "no results there"}
ADD_FILES = "add files or folders"
FALLBACK_UNSET = "no fallback model set in .env (see .env.example)"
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
    count: int | None = None  # Tests: how many questions; None is all
    typing: bool = False  # Tests: the number is being typed, so the next digit is added to it
    at_random: bool = False  # Tests: which ones
    unfinished: list[Any] = field(default_factory=list)  # Tests: the runs to continue (suites.Run)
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
                if (kind != "searxng" or self.searxng_on()) and (key != "cross_check" or self.settings.sources != "web")]

    def choices(self, row: Row) -> list[str]:
        if row.kind == "setting":
            return edit.choices(row.key)
        if row.kind == "providers":
            return list(PROVIDER_CHOICES)
        if row.kind == "models":
            return ["mock", *(m for m, _ in self.models or [])]
        if row.kind == "tests":
            return [HOW_MANY, WHICH, *(CONTINUE + run.out_file.stem for run in self.unfinished), *self.sets()]
        if row.kind == "cores":
            return core_choices(self.cpus())
        if row.kind == "folders":
            return [ADD_FILES, *self.settings.folders]
        if row.kind == "yesno":
            return ["yes", "no"]
        if row.kind == "searxng":
            from .searxng import SEARXNG_ENGINES

            return list(SEARXNG_ENGINES)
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
        options = self.choices(row)
        if row.kind == "tests" and self.test_key(key, options):
            return
        if key in ("esc", "ctrl-c", "backspace") or (key == "left" and not self.cycles(row)):
            self.open = None
        elif key in ("up", "k"):
            self.sub = (self.sub - 1) % max(len(options), 1)
        elif key in ("down", "j"):
            self.sub = (self.sub + 1) % max(len(options), 1)
        elif key in ("left", "right") and self.cycles(row):
            self.cycle(1 if key == "right" else -1)
        elif key == "space" and row.kind == "providers":
            self.tick(options[self.sub])
        elif key == "space" and row.kind == "searxng":
            self.ticked ^= {options[self.sub]}
        elif key in ("enter", "space") or (key == "right" and row.kind != "tests"):
            self.pick(row, options)

    def cycles(self, row: Row) -> bool:
        """On the Tests rows how many and which ones, Left and Right change the value."""
        return row.kind == "tests" and self.sub in (0, 1)

    def cycle(self, step: int) -> None:
        if self.sub == 1:
            self.at_random = not self.at_random
            return
        # a typed number steps to its neighbour in the list; all comes before 1 and after the largest
        numbers = [n for n in QUESTION_COUNTS if n]
        now = self.count or 0
        nearest = [n for n in numbers if n > now] if step > 0 else [n for n in reversed(numbers) if n < now]
        self.count = nearest[0] if nearest else None if now else numbers[-1]

    def test_key(self, key: str, options: list[str]) -> bool:
        """The keys only the open Tests row has: digits type how many (from any line of it, so
        `20` then Enter runs 20 of the set under the cursor), Backspace corrects the number, x takes an
        unfinished run off the list. True when the key was one of them."""
        if len(key) == 1 and key.isascii() and key.isdigit():
            number = (self.count or 0) * 10 + int(key) if self.typing else int(key)
            if 0 < number <= MOST_QUESTIONS:
                self.count, self.typing = number, True
            return True
        if key == "backspace" and self.typing:
            self.count = (self.count or 0) // 10 or None
            self.typing = self.count is not None
            return True
        typed, self.typing = self.typing, False
        if key == "x" and options[self.sub].startswith(CONTINUE):
            self.unfinished.pop(self.sub - 2).forget()
            self.status = [("Taken off the list. Its results are kept in evals/results.", "dim")]
            return True
        if key == "enter" and typed and self.sub == 0:  # the number is typed: on to what to run
            self.sub = min(2, len(options) - 1)
            return True
        return False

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

            self.unfinished, self.typing = unfinished_runs()[:SHOWN_RUNS], False
        options = self.choices(row)
        self.open = row.key
        if row.kind == "tests":
            self.sub = 2 if len(options) > 2 else 0  # the run to continue, else the first set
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
        if row.kind == "tests":
            from .suites import FIRST, RANDOM

            if self.cycles(row):
                self.cycle(1)
                return
            if options[self.sub].startswith(CONTINUE):
                self.outcome = ("continue", self.unfinished[self.sub - 2])
            else:
                self.outcome = ("run", options[self.sub], self.count, not self.settings.mock_llm,
                                RANDOM if self.at_random else FIRST)
            self.done = True
            return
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
        if row.kind == "folders":
            if self.sub == 0:
                self.outcome = ("browse",)  # the picker at the prompt, then the menu again
                self.done = True
                return
            self.status = [(line, "green") for line in self.repl.remove([options[self.sub]])]
            self.sub = min(self.sub, len(self.choices(row)) - 1)
            return
        self.keep({row.key: edit.parse_value(row.key, options[self.sub])})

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
        table.add_column(style="dim", overflow="ellipsis", no_wrap=True, ratio=1)  # a long note gives way first
        for i, row in enumerate(self.rows):
            if row.kind == "tests":
                table.add_row("", "", "", "")
            here = i == self.cursor and self.open is None
            pointer = Text("›", style="bold cyan") if i == self.cursor else Text(" ")
            label = Text(row.label, style="reverse bold" if here else ("bold" if i == self.cursor or row.kind == "tests"
                                                                         else ""))
            value, note = self.row_value(row)
            table.add_row(pointer, label, Text(value, style="cyan"), note)
            if self.open == row.key:
                for line in self.option_rows(row):
                    table.add_row(*line)
        parts: list = [Text("Settings", style="bold cyan"), table]
        if self.open == "extract_workers":
            parts.append(Text(f"  Counted in {CORES_HINT}.", style="dim"))
        parts += [Text("  " + line, style=style) for line, style in self.status]
        parts.append(Text(self.keys_line(), style="dim"))
        return Group(*parts)

    def option_rows(self, row: Row) -> list[tuple]:
        """The open row's choices, each (mark, label, value, note); a long list scrolls around the cursor."""
        options = self.choices(row)
        lines: list[tuple] = []
        if row.kind == "tests":
            from .suites import ABOUT, FIRST, RANDOM, count_questions, question_sets

            found = question_sets()
            lines = [
                (Text(HOW_MANY, style=self._chosen(0)), Text(f"‹ {self.count or 'all'} ›", style="cyan"),
                 "type any number, or change it with ← →"),
                (Text(WHICH, style=self._chosen(1)), Text(f"‹ {RANDOM if self.at_random else FIRST} ›", style="cyan"),
                 "every question is run while how many is all" if not self.count
                 else "a different pick each run" if self.at_random else "in the set's own order"),
            ]
            for j, run in enumerate(self.unfinished, start=2):
                model = "search only" if run.settings.get("mock_llm") else run.settings.get("llm_model") or "the model"
                lines.append((Text("continue", style=self._chosen(j) or "green"),
                              Text(f"{run.name}, {run.done} of {len(run.ids)} done", style="green"),
                              f"stopped early · {model} · x takes it off this list"))
            lines += [(Text(name, style=self._chosen(j)), Text(str(count_questions(found[name])), style="dim"),
                       ABOUT.get(name, "")) for j, name in enumerate(self.sets(), start=2 + len(self.unfinished))]
        elif row.kind == "providers":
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
        rows = [(Text("▸", style="bold cyan") if j == self.sub else Text(" "), *line) for j, line in enumerate(lines)]
        if len(rows) <= SHOWN_OPTIONS or row.kind == "tests":  # how many stays in sight above the sets
            return rows
        start = min(max(self.sub - SHOWN_OPTIONS // 2, 0), len(rows) - SHOWN_OPTIONS)
        shown = rows[start:start + SHOWN_OPTIONS]
        if start:
            shown.insert(0, (Text(" "), "", Text(f"↑ {start} more", style="dim"), ""))
        if start + SHOWN_OPTIONS < len(rows):
            shown.append((Text(" "), "", Text(f"↓ {len(rows) - start - SHOWN_OPTIONS} more", style="dim"), ""))
        return shown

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
            return "  ↑↓ move · type a number or ←→ to change how many · Enter run or continue · Esc close"
        if self.open == "folders":
            return "  ↑↓ move · Enter add, or stop searching the one picked · Esc close"
        if self.open:
            return "  ↑↓ move · Enter choose and save · Esc close"
        return "  ↑↓ move · Enter open · Esc back to the prompt, where you type a question"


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
