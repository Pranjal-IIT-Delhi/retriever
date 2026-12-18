"""The console's menu: settings and question sets picked with the arrow keys.

Press Enter on an empty line (or type `guide`) and the menu opens in place: each setting with its
current value. Up and Down move, Enter (or Right) opens a setting's choices just below it, Enter picks
one, Esc closes it. `Tests` opens the question sets, with a choice of model on or off and how many
questions; Enter on a set runs it with the live grid. Esc leaves the menu for the prompt, where any
line is still a question to research and every typed command still works.

Keys are read without a dependency: msvcrt on Windows (PowerShell, Windows Terminal, the old
console), termios on Linux and macOS. The menu is drawn with rich's Live display, so it redraws in
place. `Menu` itself only knows keys and state, so tests drive it with a list of keys.
"""

from __future__ import annotations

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

# (label, setting) of the settings the menu changes, in order; their choices come from the settings
SETTINGS = [
    ("web scraping", "web_scraping"),
    ("paid search", "paid_search"),
    ("mock llm", "mock_llm"),
    ("mode", "mode"),
    ("budget", "budget"),
    ("reranker", "rerank"),
    ("free engines", "ddgs_backends"),
    ("sources", "sources"),
]
INFO = [("search", "search"), ("model", "model")]  # shown, changed with a typed command
ACTIONS = [
    ("save", "Save changes"),
    ("undo", "Undo changes"),
    ("providers", "Search providers"),
    ("doctor", "Check setup"),
    ("back", "Back"),
]
NOTES = {
    "paid_search": {"on": "exa, tavily, jina, brave if keyed", "off": "no API that charges is asked"},
    "mock_llm": {"on": "search only, no model call", "off": "the model writes the answer"},
    "rerank": {"onnx": "fast, on this computer", "auto": "sentence-transformers if installed", "off": "no re-scoring"},
    "sources": {"auto": "your folders, then the web", "local": "your folders only", "web": "the web only"},
}


@dataclass
class Row:
    kind: str  # setting, info, tests, action
    key: str  # setting name, info name, action id
    label: str


@dataclass
class Menu:
    """The menu's state; `press` moves it, `view` draws it. `outcome` is set when the menu closes
    with something to do at the prompt: ("run", set, limit, llm), ("providers",), ("doctor",)."""

    repl: Repl
    open: str | None = None  # the key of the row whose choices are shown
    cursor: int = 0
    sub: int = 0
    ticked: set[str] = field(default_factory=set)  # free engines being picked
    llm: bool = True  # Tests: the model on or off for the run
    count: int = 0  # Tests: index in QUESTION_COUNTS
    status: list[tuple[str, str]] = field(default_factory=list)
    done: bool = False
    outcome: tuple | None = None

    def __post_init__(self) -> None:
        self.llm = not self.repl.settings.mock_llm

    # --- the rows ---

    @property
    def rows(self) -> list[Row]:
        return ([Row("setting", name, label) for label, name in SETTINGS] + [Row("info", k, label) for label, k in INFO]
                + [Row("tests", "tests", "Tests")] + [Row("action", k, label) for k, label in ACTIONS])

    def choices(self, row: Row) -> list[str]:
        if row.kind == "setting":
            if row.key == "ddgs_backends":
                from .search import DDGS_ENGINES

                return ["auto", *DDGS_ENGINES]
            return edit.choices(row.key)
        if row.kind == "tests":
            return ["llm", "questions", *self.sets()]
        return []

    def sets(self) -> list[str]:
        from .suites import question_sets

        return list(question_sets())

    def value(self, name: str) -> str:
        return edit.show(name, getattr(self.repl.settings, name)).strip("[]").replace('"', "")

    # --- keys ---

    def press(self, key: str) -> None:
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
        elif key == "space" and row.key == "ddgs_backends":
            self.tick(options[self.sub])
        elif key in ("enter", "space") or (key == "right" and row.kind != "tests"):
            self.pick(row, options)

    def cycles(self, row: Row) -> bool:
        """On the Tests rows llm and how many, Left and Right change the value."""
        return row.kind == "tests" and self.sub < 2

    def cycle(self, step: int) -> None:
        if self.sub == 0:
            self.llm = not self.llm
        else:
            self.count = (self.count + step) % len(QUESTION_COUNTS)

    def choose_row(self, row: Row) -> None:
        if row.kind == "action":
            self.act(row.key)
            return
        if row.kind == "info":
            self.status = [(line, "dim") for line in self.info_lines(row.key)]
            return
        self.open = row.key
        options = self.choices(row)
        if row.kind == "tests":
            self.sub = 2 if len(options) > 2 else 0
            if not self.sets():
                from .suites import no_sets_line

                self.status = [(no_sets_line(), "yellow")]
        elif row.key == "ddgs_backends":
            self.ticked = set(self.repl.settings.ddgs_backends)
            self.sub = 0
        else:
            current = self.value(row.key)
            self.sub = options.index(current) if current in options else 0

    def tick(self, engine: str) -> None:
        if engine == "auto":
            self.ticked = {"auto"}
        else:
            self.ticked.discard("auto")
            self.ticked ^= {engine}

    def pick(self, row: Row, options: list[str]) -> None:
        if row.kind == "tests":
            if self.sub < 2:
                self.cycle(1)
                return
            self.outcome = ("run", options[self.sub], QUESTION_COUNTS[self.count], self.llm)
            self.done = True
            return
        if row.key == "ddgs_backends":
            if not self.ticked:
                self.status = [("Tick at least one engine with Space, or auto.", "yellow")]
                return
            value: Any = [e for e in options if e in self.ticked]
        else:
            value = edit.parse_value(row.key, options[self.sub])
        try:
            self.status = self.repl.apply(row.key, value)
        except edit.SettingError as exc:
            self.status = [(str(exc), "red")]
            return
        self.open = None

    def act(self, action: str) -> None:
        repl = self.repl
        if action == "save":
            if not repl.session:
                self.status = [("Nothing changed this session.", "dim")]
                return
            names = ", ".join(repl.session)
            path, overridden = repl.save()
            self.status = [(f"Saved {names} to {path}", "green")] + [(line, "yellow") for line in overridden]
        elif action == "undo":
            dropped = list(repl.session)
            repl.session = {}
            repl.settings = edit.build(repl.session)
            self.llm = not repl.settings.mock_llm
            self.status = [(f"Back to the saved values: {', '.join(dropped)}" if dropped
                            else "Nothing changed this session.", "dim")]
        elif action == "back":
            self.done = True
        else:
            self.outcome = (action,)
            self.done = True

    def info_lines(self, key: str) -> list[str]:
        settings = self.repl.settings
        if key == "model":
            return ["Change it at the prompt: set llm_model NAME, set llm_base_url URL",
                    "or run `retriever setup` to pick a model again."]
        return ["Set by your API keys, paid search and web scraping above.",
                "Change the order at the prompt: set search_providers " + ",".join(settings.search_providers)]

    # --- drawing ---

    def view(self) -> Group:
        from .repl import current_rows

        repl = self.repl
        now = {label: (value, note) for label, value, note in current_rows(repl.settings, repl.session)}
        table = Table.grid(padding=(0, 2))
        table.add_column(no_wrap=True)
        table.add_column(no_wrap=True)
        table.add_column(no_wrap=True, max_width=46, overflow="ellipsis")
        table.add_column(style="dim", overflow="ellipsis", no_wrap=True)
        last = None
        for i, row in enumerate(self.rows):
            group = "setting" if row.kind == "info" else row.kind
            if group != last and last is not None:
                table.add_row("", "", "", "")
            last = group
            here = i == self.cursor and self.open is None
            pointer = Text("›", style="bold cyan") if i == self.cursor else Text(" ")
            label = Text(row.label, style="reverse bold" if here else ("bold" if i == self.cursor or row.kind == "tests"
                                                                     else ""))
            if row.kind == "action":
                notes_for = {"save": f"keep {len(repl.session)} change{'s' if len(repl.session) != 1 else ''} for "
                             "next time" if repl.session else "nothing changed yet",
                             "undo": "back to the saved values", "providers": "which run first, which wait",
                             "doctor": "check the model, search and page reading", "back": "or Esc: type a question"}
                table.add_row(pointer, label, "", notes_for[row.key])
            elif row.kind in ("setting", "info"):
                value, note = now.get(row.label, ("", ""))
                changed = value.endswith(" •")
                table.add_row(pointer, label, Text(value.removesuffix(" •"), style="green" if changed else "cyan"),
                              ("• changed  " if changed else "") + note)
            elif row.kind == "tests":
                sets = self.sets()
                table.add_row(pointer, label, Text(f"{len(sets)} question sets", style="cyan"),
                              "run one with the live grid, then its report")
            if self.open == row.key:
                for j, line in enumerate(self.option_rows(row)):
                    mark = Text("▸", style="bold cyan") if j == self.sub else Text(" ")
                    table.add_row(mark, *line)
        parts: list = [Text("Settings", style="bold cyan"), table]
        if self.repl.session:
            parts.append(Text(f"  {len(self.repl.session)} changed this session: Save changes keeps "
                              f"{'it' if len(self.repl.session) == 1 else 'them'} for next time", style="green"))
        parts += [Text("  " + line, style=style) for line, style in self.status]
        parts.append(Text(self.keys_line(), style="dim"))
        return Group(*parts)

    def option_rows(self, row: Row) -> list[tuple[Text, Text | str, str]]:
        from .repl import MODES, SCRAPING_SHORT

        options = self.choices(row)
        if row.kind == "tests":
            from .suites import ABOUT, count_questions, question_sets

            found = question_sets()
            count = QUESTION_COUNTS[self.count]
            lines: list[tuple[Text, Text | str, str]] = [
                (Text("llm", style=self._chosen(0)), Text("‹ on ›" if self.llm else "‹ off ›", style="cyan"),
                 "the model answers" if self.llm else "search only, no model call"),
                (Text("how many", style=self._chosen(1)), Text(f"‹ {count or 'all'} ›", style="cyan"),
                 "the first of each set" if count else "every question in the set"),
            ]
            for j, name in enumerate(options[2:], start=2):
                lines.append((Text(name, style=self._chosen(j)), Text(str(count_questions(found[name])), style="dim"),
                              ABOUT.get(name, "")))
            return lines
        notes = {"web_scraping": SCRAPING_SHORT, "mode": MODES, **NOTES}.get(row.key, {})
        if row.key == "ddgs_backends":
            current = self.ticked
        else:
            current = {self.value(row.key)}
        lines = []
        for j, option in enumerate(options):
            box = ("[x]" if option in current else "[ ]") if row.key == "ddgs_backends" else (
                "●" if option in current else "○")
            lines.append((Text(f"{box} {option}", style=self._chosen(j)), "", notes.get(option, "")))
        return lines

    def _chosen(self, j: int) -> str:
        return "reverse bold" if j == self.sub else ""

    def keys_line(self) -> str:
        if self.open == "ddgs_backends":
            return "  ↑↓ move · Space tick · Enter keep · Esc cancel"
        if self.open == "tests":
            return "  ↑↓ move · ←→ change llm and how many · Enter run a set · Esc close"
        if self.open:
            return "  ↑↓ move · Enter choose · Esc close"
        return "  ↑↓ move · Enter open · Esc back to the prompt, where you type a question"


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
