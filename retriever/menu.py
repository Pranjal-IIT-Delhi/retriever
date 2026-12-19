"""The console's menu: settings, the model and question sets picked with the arrow keys.

Press Enter on an empty line (or type `guide`) and the menu opens in place: each setting with its
current value. Up and Down move, Enter (or Right) opens a setting's choices just below it, Enter picks
one, Esc closes them. A pick is saved to the config file at once, so there is no save step.

- search with: Wikipedia, always, and the search APIs whose key is set, each ticked on or off. The
  free search engines step in only while fewer than 2 ticked APIs answer. With none ticked (or no key
  set), web scraping does the search: free search engines, no API that charges.
- model: mock (search only, no model call; the default with no model key set or model picked) and the
  models the model server lists for your key, each with its limits, to pick from.
- engine: what web scraping searches with, each ticked on or off; all ticked ones are asked at once
  and their results fused. First SearXNG (recommended): a server on this computer (searxng.py);
  ticking it when it is not installed asks first, and yes installs it there and then (uv), each
  step shown with its time. It asks the engines ticked in the searxng row just below it (shown while
  SearXNG is ticked). Then the free engines ddgs asks (ddgs_backends). Yandex alone is the default:
  from a cloud address the others were blocked (2026-12-17); from a home address they may answer.
- cores: how many worker processes turn downloaded pages into text (extract_workers): auto, a
  number up to this computer's logical CPUs, or off (in the program's own process, one page at a time).
- Tests: the question sets and how many questions; a run follows the settings above.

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
from typing import TYPE_CHECKING, Any

from rich.console import Group
from rich.table import Table
from rich.text import Text

from . import settings_edit as edit

if TYPE_CHECKING:
    from .repl import Repl

QUESTION_COUNTS = (None, 1, 5, 10, 25)  # the Tests menu's "how many" choice; None is all
SHOWN_OPTIONS = 12  # a longer list of choices scrolls
API_KEYS = {"brave": "brave_api_key", "exa": "exa_api_key", "tavily": "tavily_api_key", "jina": "jina_api_key"}

# (label, key, kind) of the menu's rows, in order
ROWS = [
    ("search with", "search_with", "providers"),
    ("model", "llm_model", "models"),
    ("mode", "mode", "setting"),
    ("budget", "budget", "setting"),
    ("sources", "sources", "setting"),
    ("engine", "ddgs_backends", "engines"),
    ("searxng", "searxng_engines", "searxng"),  # shown while SearXNG is ticked in the engine row
    ("cores", "extract_workers", "cores"),
    ("Tests", "tests", "tests"),
]
NOTES = {
    "sources": {"auto": "your folders, then the web", "local": "your folders only", "web": "the web only"},
    "budget": {"small": "up to 20 model calls a question", "standard": "up to 50 model calls a question",
               "large": "up to 120 model calls a question"},
}


# the free engines the engine row offers after SearXNG; ddgs's wikipedia engine is left out (the wikipedia provider
# covers it), and so is grokipedia (its pages are in skip_domains)
SCRAPER_ENGINES = ("yandex", "brave", "bing", "duckduckgo", "google", "mojeek", "yahoo", "startpage")
ENGINE_NOTES = {"yandex": "the default; answered every search from a cloud address",
                "brave": "blocked from a cloud address (HTTP 429)", "bing": "searched one word of each query there",
                "duckduckgo": "results from Bing; blocked there (HTTP 202)", "google": "blocked there (HTTP 403)",
                "mojeek": "blocked there (HTTP 403)", "yahoo": "results from Bing; HTTP 500 there",
                "startpage": "results from Google"}
INSTALL_LINE = "About 120 MB, in its own environment, with uv; it then starts with each session."
SEARXNG_NOTE = "recommended: SearXNG on this computer, asking the engines in the row below"
SEARXNG_ENGINE_NOTES = {  # probe of 2026-12-19 through SearXNG, from a cloud address, 4 questions an engine
    "duckduckgo": "answered 4 of 4 from a cloud address", "yandex": "answered 4 of 4 there",
    "mojeek": "answered 3 of 4 there, then a CAPTCHA", "google": "refused there (access denied)",
    "brave": "refused there (too many requests)", "bing": "answered with unrelated pages there",
    "startpage": "a CAPTCHA there", "qwant": "refused there (access denied)"}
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
    with something to do at the prompt: ("run", set, limit, llm), llm being the llm row's choice."""

    repl: Repl
    open: str | None = None  # the key of the row whose choices are shown
    cursor: int = 0
    sub: int = 0
    ticked: set[str] = field(default_factory=set)  # search APIs, or engines, being picked
    models: list[tuple[str, str]] | None = None  # (id, limits) from the model server
    models_from: str = ""  # the server they came from
    count: int = 0  # Tests: index in QUESTION_COUNTS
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
        return [Row(kind, key, label) for label, key, kind in ROWS if kind != "searxng" or self.searxng_on()]

    def choices(self, row: Row) -> list[str]:
        if row.kind == "setting":
            return edit.choices(row.key)
        if row.kind == "providers":
            return ["wikipedia", *API_KEYS]
        if row.kind == "models":
            return ["mock", *(m for m, _ in self.models or [])]
        if row.kind == "tests":
            return ["how many", *self.sets()]
        if row.kind == "cores":
            return core_choices(self.cpus())
        if row.kind == "engines":
            return ["searxng", *SCRAPER_ENGINES]
        if row.kind == "searxng":
            from .searxng import SEARXNG_ENGINES

            return list(SEARXNG_ENGINES)
        return []

    def searxng_on(self) -> bool:
        """SearXNG is searched: listed in search_providers, with a server of the user's or our own."""
        s = self.settings
        return "searxng" in s.search_providers and bool(s.searxng_url or s.searxng_local)

    def engines(self) -> list[str]:
        """What the engine row asks now, in its order: SearXNG, then ddgs's engines."""
        from .search import ddgs_engines

        asked = ddgs_engines(self.settings)
        free = [e for e in SCRAPER_ENGINES if e in asked] if asked != ["auto"] else ["auto"]
        if "ddgs" not in self.settings.search_providers:
            free = []
        return ["searxng", *free] if self.searxng_on() else free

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
        return edit.show(name, getattr(self.settings, name))

    def keyed(self) -> list[str]:
        """The search APIs whose key is set."""
        return [p for p, key in API_KEYS.items() if getattr(self.settings, key)]

    def searched_apis(self) -> list[str]:
        """The search APIs ticked on: listed in search_providers, keyed, and paid search on."""
        if not self.settings.paid_search:
            return []
        return [p for p in self.settings.search_providers if p in API_KEYS and p in self.keyed()]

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
        elif key == "space" and row.kind in ("engines", "searxng"):
            self.ticked ^= {options[self.sub]}
        elif key in ("enter", "space") or (key == "right" and row.kind != "tests"):
            self.pick(row, options)

    def cycles(self, row: Row) -> bool:
        """On the Tests row how many, Left and Right change the value."""
        return row.kind == "tests" and self.sub == 0

    def cycle(self, step: int) -> None:
        self.count = (self.count + step) % len(QUESTION_COUNTS)

    def choose_row(self, row: Row) -> None:
        if row.kind == "providers":
            self.open_providers()
            return
        if row.kind in ("engines", "searxng"):
            self.open = row.key
            self.ticked = set(self.engines() if row.kind == "engines" else self.searxng_engines()) - {"auto"}
            self.sub = 0
            return
        if row.kind == "models":
            self.models_from, self.models = self.fetch_models(self.settings)
            if not self.models:  # mock is still there to pick
                self.status = [((f"Could not list the models at {self.models_from}. Check the address and key "
                                 "with `retriever setup`, or type set llm_model NAME.") if self.models_from else
                                ("No model server was found: start a local one (Ollama, LM Studio), or set an "
                                 "address and key with `retriever setup`."), "yellow")]
        options = self.choices(row)
        self.open = row.key
        if row.kind == "tests":
            self.sub = 1 if len(options) > 1 else 0
            if not self.sets():
                from .suites import no_sets_line

                self.status = [(no_sets_line(), "yellow")]
            return
        if row.kind == "cores":
            current = core_value(self.settings.extract_workers)
        else:
            current = "mock" if row.kind == "models" and self.settings.mock_llm else self.value(row.key)
        self.sub = options.index(current) if current in options else 0

    def open_providers(self) -> None:
        """The search APIs with a key, to tick; Wikipedia is always searched."""
        if not self.keyed():
            self.status = [(("No search API key is set (brave, exa, tavily, jina), so web scraping does the search, "
                             "with Wikipedia. Add a key with `retriever setup` to pick search APIs here."), "yellow")]
            return
        self.open = "search_with"
        self.cursor = next(i for i, row in enumerate(self.rows) if row.key == "search_with")
        self.ticked = {"wikipedia", *self.searched_apis()}
        self.sub = 1

    def tick(self, name: str) -> None:
        if name == "wikipedia":
            self.status = [("Wikipedia is always searched.", "dim")]
        elif name not in self.keyed():
            self.status = [(f"No {name} key is set: add one with `retriever setup`.", "dim")]
        else:
            self.ticked ^= {name}

    def pick(self, row: Row, options: list[str]) -> None:
        if row.kind == "tests":
            if self.sub == 0:
                self.cycle(1)
                return
            self.outcome = ("run", options[self.sub], QUESTION_COUNTS[self.count], not self.settings.mock_llm)
            self.done = True
            return
        if row.kind == "providers":  # Enter keeps the ticks
            self.keep_providers()
            return
        if row.kind in ("engines", "searxng"):  # Enter keeps the ticks
            if not self.ticked & set(options):
                self.status = [("Tick at least one engine (Space), or Esc to keep the ones you had.", "yellow")]
                return
            if row.kind == "searxng":
                self.keep({"searxng_engines": [e for e in options if e in self.ticked]})
            elif "searxng" in self.ticked and not self.settings.searxng_url and not self.searxng_installed():
                self.asking = "install_searxng"
                self.status = [(f"SearXNG is not installed. Install it now? {INSTALL_LINE}", "yellow"),
                               ("y install now · n not now (SearXNG stays off)", "bold")]
            else:
                self.keep_engines()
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
        self.keep({row.key: edit.parse_value(row.key, options[self.sub])})

    def keep_providers(self) -> None:
        """The ticked search APIs and Wikipedia, nothing else; none ticked: web scraping and Wikipedia."""
        apis = [p for p in API_KEYS if p in self.ticked]
        if not apis:
            self.keep({"paid_search": False, "web_scraping": "on"})
            return
        current = list(self.settings.search_providers)
        keyed = self.keyed()  # a provider with no key stays listed, so adding its key later turns it on
        chosen = [p for p in current if p not in keyed or p in self.ticked]
        chosen += [p for p in apis if p not in chosen]
        if "wikipedia" not in chosen:
            chosen.append("wikipedia")
        # web scraping auto: the free engines join only while fewer than 2 of these answer
        self.keep({"search_providers": chosen, "paid_search": True, "web_scraping": "auto"})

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

    def keep_engines(self) -> None:
        self.keep(engine_changes(self.settings, self.ticked))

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
            apis = self.searched_apis()
            if not apis:
                return "web scraping, wikipedia", ("Enter to pick search APIs instead" if self.keyed()
                                                   else "no search API key is set")
            value = ", ".join([*apis, "wikipedia"]) + (" + web scraping" if s.web_scraping == "on" else "")
            return value, ("web scraping steps in when under 2 of them answer" if s.web_scraping == "auto"
                           else "Enter to tick search APIs on or off")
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
        if row.kind == "engines":
            engines = self.engines()
            note = "what web scraping searches with, all at once"
            if s.web_scraping != "on" and self.searched_apis():
                note = "asked only when under 2 search APIs answer"
            return ", ".join(engines), note
        if row.kind == "searxng":
            if s.searxng_url:
                return "your server", f"{s.searxng_url}: its own settings pick the engines"
            return ", ".join(self.searxng_engines()), "the engines SearXNG asks, all at once"
        value = self.value(row.key)
        notes = NOTES.get(row.key, {})
        if row.key == "mode":
            from .repl import MODES

            notes = MODES
        return value, notes.get(value, "")

    def view(self) -> Group:
        table = Table.grid(padding=(0, 2))
        table.add_column(no_wrap=True, min_width=1)
        table.add_column(no_wrap=True, min_width=max(len(label) for label, _, _ in ROWS))
        table.add_column(no_wrap=True, max_width=46, overflow="ellipsis")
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
            from .suites import ABOUT, count_questions, question_sets

            found = question_sets()
            count = QUESTION_COUNTS[self.count]
            lines = [
                (Text("how many", style=self._chosen(0)), Text(f"‹ {count or 'all'} ›", style="cyan"),
                 "the first of each set" if count else "every question in the set"),
            ]
            lines += [(Text(name, style=self._chosen(j)), Text(str(count_questions(found[name])), style="dim"),
                       ABOUT.get(name, "")) for j, name in enumerate(options[1:], start=1)]
        elif row.kind == "providers":
            keyed = self.keyed()
            for j, name in enumerate(options):
                box = "[x]" if name in self.ticked else "[ ]"
                note = "always searched" if name == "wikipedia" else "key set" if name in keyed else "no key set"
                style = self._chosen(j) or ("" if name in keyed or name == "wikipedia" else "dim")
                lines.append(("", Text(f"{box} {name}", style=style), note))
        elif row.kind in ("engines", "searxng"):
            notes = ENGINE_NOTES if row.kind == "engines" else SEARXNG_ENGINE_NOTES
            for j, name in enumerate(options):
                box = "[x]" if name in self.ticked else "[ ]"
                note = self.searxng_note() if name == "searxng" and row.kind == "engines" else notes.get(name, "")
                lines.append(("", Text(f"{box} {name}", style=self._chosen(j)), note))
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
        if len(rows) <= SHOWN_OPTIONS:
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
        if self.open in ("search_with", "ddgs_backends", "searxng_engines"):
            return "  ↑↓ move · Space tick · Enter keep · Esc cancel"
        if self.open == "tests":
            return "  ↑↓ move · ←→ change how many · Enter run a set · Esc close"
        if self.open:
            return "  ↑↓ move · Enter choose and save · Esc close"
        return "  ↑↓ move · Enter open · Esc back to the prompt, where you type a question"


def engine_changes(s, ticked: set[str]) -> dict[str, Any]:
    """The settings for the engine row's ticks: SearXNG on or off (a server of our own unless
    searxng_url is set), and ddgs with the ticked engines, or left out (of the fallback too) when
    none is ticked."""
    sx, free = "searxng" in ticked, [e for e in SCRAPER_ENGINES if e in ticked]
    providers = [p for p in s.search_providers if p != "searxng" or sx]
    providers = [p for p in providers if p != "ddgs" or free]
    if sx and "searxng" not in providers:
        providers.insert(providers.index("wikipedia") if "wikipedia" in providers else len(providers), "searxng")
    if free and "ddgs" not in providers:
        providers.append("ddgs")
    fallback = [p for p in s.search_fallback if p != "ddgs" or free]
    if free and "ddgs" not in fallback:
        fallback.append("ddgs")
    changes: dict[str, Any] = {"search_providers": providers, "search_fallback": fallback,
                               "searxng_local": sx and not s.searxng_url}
    if free:
        changes["ddgs_backends"] = free
    return changes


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

WINDOWS_KEYS = {"H": "up", "P": "down", "M": "right", "K": "left"}
POSIX_KEYS = {"[A": "up", "[B": "down", "[C": "right", "[D": "left", "OA": "up", "OB": "down", "OC": "right",
              "OD": "left"}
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
                if len(text) >= 3:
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
    from rich.live import Live

    with Live(menu.view(), console=repl.out, auto_refresh=False, transient=True) as live:
        def draw(view: Any) -> None:
            live.update(view, refresh=True)

        if os.name == "nt":
            _loop(menu, windows_keys(), draw)
        else:
            import termios
            import tty

            fd = sys.stdin.fileno()
            saved = termios.tcgetattr(fd)
            try:
                tty.setcbreak(fd)
                _loop(menu, posix_keys(fd), draw)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, saved)
    return menu


def _loop(menu: Menu, keys: Iterator[str], show: Callable[[Any], None]) -> None:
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
