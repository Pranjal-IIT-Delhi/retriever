"""Your files and folders: a picker that walks the whole computer in the terminal, and adding and
removing what it picks.

Nothing is uploaded: a picked file or folder stays where it is, and its text goes into the local
index (local.py), which is kept up to date as files change. `add` in the console, or `retriever add`
with no path, opens the picker:

- Up and Down move (Home, End, Page Up and Page Down jump); a letter jumps to the next name starting
  with it.
- Enter or Right opens a folder; Left or Backspace goes up one. Above a drive's top folder on
  Windows, the drives are listed.
- Space ticks the highlighted file or folder, and Enter ticks a file. Once something is ticked, the
  first row adds the ticked ones (Enter).
- Esc leaves; with something ticked it asks first whether to add it.

Only folders and files of a kind we read are listed (local.SUPPORTED); hidden ones (a name starting
with a dot, or hidden or system on Windows) are left out. `Browser` itself only knows keys and state,
so tests drive it with a list of keys, as with the menu.
"""

from __future__ import annotations

import json
import os
import stat
import string
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from rich.console import Console, Group
from rich.markup import escape
from rich.table import Table
from rich.text import Text

from .local import SUPPORTED, normalize_folder, readable

SHOWN = 15  # rows of a folder shown at once; a longer folder scrolls
HIDDEN_FLAGS = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 2) | getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 4)
KINDS = ", ".join(sorted(s.lstrip(".") for s in SUPPORTED))


@dataclass
class Entry:
    path: Path
    name: str
    folder: bool
    size: int = 0


def drives() -> list[Path]:
    """Windows: the drives there are (C:\\, D:\\, ...)."""
    if hasattr(os, "listdrives"):
        try:
            return [Path(d) for d in os.listdrives()]
        except OSError:
            pass
    return [Path(f"{c}:\\") for c in string.ascii_uppercase if os.path.exists(f"{c}:\\")]


def list_folder(folder: Path) -> tuple[list[Entry], int]:
    """The folders and readable files in `folder`, folders first, each by name; and how many other
    files were left out. Raises OSError when the folder cannot be opened."""
    folders, files, other = [], [], 0
    with os.scandir(folder) as found:
        for item in found:
            try:
                info = item.stat(follow_symlinks=False)
                if item.name.startswith(".") or getattr(info, "st_file_attributes", 0) & HIDDEN_FLAGS:
                    continue
                if item.is_dir():
                    folders.append(Entry(Path(item.path), item.name, True))
                elif item.is_file() and readable(Path(item.name)):
                    files.append(Entry(Path(item.path), item.name, False, item.stat().st_size))
                else:
                    other += 1
            except OSError:
                continue
    return sorted(folders, key=_name) + sorted(files, key=_name), other


def _name(e: Entry) -> str:
    return e.name.lower()


def size_text(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1000 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1000
    return ""


def whole_place(path: Path) -> bool:
    """A drive's top folder or the home folder: indexing it reads a great many files."""
    return path.parent == path or path == Path.home()


@dataclass
class Browser:
    """The picker's state; `press` moves it, `view` draws it. When it closes, `chosen` holds the
    paths to add (empty when nothing is to be added)."""

    where: Path | None = None  # None: the drive list (Windows)
    known: set[str] = field(default_factory=set)  # sources already added, normalized
    ticked: list[str] = field(default_factory=list)  # normalized paths, in the order ticked
    cursor: int = 0
    done: bool = False
    chosen: list[str] = field(default_factory=list)
    status: list[tuple[str, str]] = field(default_factory=list)
    asking: bool = False  # Esc with something ticked: add it, y or n?
    windows: bool = os.name == "nt"
    entries: list[Entry] = field(default_factory=list)
    other: int = 0

    def __post_init__(self) -> None:
        self.where = self.where or Path.home()
        self.known = {normalize_folder(k) for k in self.known}
        self.load(self.where)

    # --- moving around ---

    def load(self, where: Path | None, select: str | None = None) -> bool:
        """Show `where` (None: the drives); False, and why, when it cannot be opened."""
        try:
            if where is None:
                self.entries, self.other = [Entry(d, str(d), True) for d in drives()], 0
            else:
                self.entries, self.other = list_folder(where)
        except OSError as exc:
            reason = "no permission" if isinstance(exc, PermissionError) else (exc.strerror or type(exc).__name__)
            self.status = [(f"Cannot open {where}: {reason}.", "yellow")]
            return False
        self.where = where
        names = [str(e.path) for e in self.entries]
        self.cursor = self.top() + (names.index(select) if select in names else 0)
        return True

    def top(self) -> int:
        """Rows before the folder's entries: the add row, once something is ticked."""
        return 1 if self.ticked else 0

    def rows(self) -> int:
        return self.top() + len(self.entries)

    def up(self) -> None:
        if self.where is None:
            return
        parent = self.where.parent
        if parent != self.where:
            self.load(parent, select=str(self.where))
        elif self.windows:
            self.load(None, select=str(self.where))

    def entry(self) -> Entry | None:
        i = self.cursor - self.top()
        return self.entries[i] if 0 <= i < len(self.entries) else None

    def jump(self, letter: str) -> None:
        """To the next entry whose name starts with `letter`, after the cursor, wrapping around."""
        n = len(self.entries)
        start = self.cursor - self.top() + 1
        for k in range(n):
            e = self.entries[(start + k) % n]
            if e.name.lower().startswith(letter):
                self.cursor = self.top() + (start + k) % n
                return

    # --- ticking ---

    def tick(self, e: Entry) -> None:
        path = normalize_folder(str(e.path))
        had = bool(self.ticked)
        if path in self.ticked:
            self.ticked.remove(path)
        else:
            self.ticked.append(path)
            if path in self.known:
                self.status = [(f"{e.name} is added already; it is indexed again.", "dim")]
            elif e.folder and whole_place(e.path):
                warning = f"{e.path} is a whole drive or your home folder: every {KINDS} file in it is read, which can take long."
                self.status = [(warning, "yellow")]
        self.cursor += self.top() - had  # the add row came or went above

    def finish(self) -> None:
        self.chosen, self.done = list(self.ticked), True

    def press(self, key: str) -> None:
        if self.asking:
            if key in ("y", "enter"):
                self.finish()
            elif key in ("n", "esc", "ctrl-c"):
                self.chosen, self.done = [], True
            return
        self.status = []
        n = self.rows()
        e = self.entry()
        if key == "up":
            self.cursor = (self.cursor - 1) % max(n, 1)
        elif key == "down":
            self.cursor = (self.cursor + 1) % max(n, 1)
        elif key in ("home", "end", "pageup", "pagedown"):
            step = {"home": -n, "end": n, "pageup": -SHOWN, "pagedown": SHOWN}[key]
            self.cursor = min(max(self.cursor + step, 0), max(n - 1, 0))
        elif key in ("left", "backspace"):
            self.up()
        elif key == "enter" and self.ticked and self.cursor == 0:
            self.finish()
        elif key in ("enter", "right") and e and e.folder:
            self.load(e.path)
        elif (key == "space" and e) or (key == "enter" and e and not e.folder):
            self.tick(e)
        elif key in ("esc", "ctrl-c"):
            if self.ticked and key == "esc":
                self.asking = True
                self.status = [(f"Add the {self.count()} ticked? y add · n leave without adding", "bold")]
            else:
                self.done = True
        elif len(key) == 1 and key.isalnum():
            self.jump(key)

    def count(self) -> str:
        return f"{len(self.ticked)} item{'s' if len(self.ticked) != 1 else ''}"

    # --- drawing ---

    def view(self) -> Group:
        table = Table.grid(padding=(0, 2))
        table.add_column(no_wrap=True, min_width=1)
        table.add_column(no_wrap=True, overflow="ellipsis", max_width=64)
        table.add_column(style="dim", no_wrap=True, overflow="ellipsis", ratio=1)
        lines: list[tuple] = []
        if self.ticked:
            lines.append((Text(f"Add the {self.count()} ticked", style="bold green"),
                          "Enter: index them and search them before the web"))
        for e in self.entries:
            path = normalize_folder(str(e.path))
            box = "[x]" if path in self.ticked else "[ ]"
            name = Text(f"{box} {e.name}{os.sep if e.folder and self.where is not None else ''}",
                        style="bold" if e.folder else "")
            note = "added" if path in self.known else ("" if e.folder else size_text(e.size))
            lines.append((name, note))
        rows = [(Text("›", style="bold cyan") if j == self.cursor else Text(" "), *line) for j, line in enumerate(lines)]
        start = min(max(self.cursor - SHOWN // 2, 0), max(len(rows) - SHOWN, 0))
        shown = rows[start:start + SHOWN]
        for j, row in enumerate(shown):
            if start + j == self.cursor:
                row = (row[0], Text(row[1].plain, style="reverse bold"), row[2])
            table.add_row(*row)
        place = "This PC: the drives" if self.where is None else str(self.where)
        parts: list = [Text("Add files or folders", style="bold cyan"), Text("  " + place, style="cyan")]
        if start:
            parts.append(Text(f"  ↑ {start} more", style="dim"))
        parts.append(table if rows else Text("  (nothing here we can read)", style="dim"))
        if start + SHOWN < len(rows):
            parts.append(Text(f"  ↓ {len(rows) - start - SHOWN} more", style="dim"))
        if self.other:
            parts.append(Text(f"  {self.other} other file{'s' if self.other != 1 else ''} not listed: we read "
                              f"{KINDS}", style="dim"))
        parts += [Text("  " + line, style=style) for line, style in self.status]
        parts.append(Text("  y add · n leave" if self.asking else
                          "  ↑↓ move · Enter open folder or tick file · Space tick · ← up · a letter jumps · Esc leave",
                          style="dim"))
        return Group(*parts)


def pick(out: Console, known: list[str], keys: Iterator[str] | None = None, start: Path | None = None) -> list[str]:
    """Open the picker; the paths ticked to add (empty when left without adding). `keys` stands in
    for the terminal in tests."""
    from .menu import _loop, run_in_terminal

    browser = Browser(where=start, known=set(known))
    if keys is not None:
        _loop(browser, keys, lambda view: None)
    else:
        run_in_terminal(browser, out)
    return browser.chosen


# --- the saved list, and adding and removing ---

def configured_sources() -> list[str]:
    """The files and folders saved in the config file (RETRIEVER_FOLDERS)."""
    from .config import config_file
    from .wizard import read_config

    raw = read_config(config_file()).get("RETRIEVER_FOLDERS") or "[]"
    try:
        found = json.loads(raw)
    except json.JSONDecodeError:
        return []
    return [str(f) for f in found] if isinstance(found, list) else []


def save_sources(sources: list[str]) -> None:
    from .config import config_file
    from .wizard import write_config

    write_config(config_file(), {"RETRIEVER_FOLDERS": json.dumps(sources) if sources else None})


def refuse(target: str) -> str:
    """Why `target` cannot be added, or "" when it can."""
    path = Path(target)
    if path.is_dir():
        return ""
    if not path.exists():
        return f"Not found: {target}"
    if not readable(path):
        return f"Cannot read this kind of file: {target} (we read {KINDS})"
    return ""


def add_sources(out: Console, targets: list[str], settings: Any) -> bool:
    """Save these files and folders and index them, saying what was done; False when one is refused
    (then nothing is added)."""
    from .local import LocalIndex, index_path

    targets = list(dict.fromkeys(normalize_folder(t) for t in targets))
    refused = [why for t in targets if (why := refuse(t))]
    for why in refused:
        out.print(f"[red]{escape(why)}[/red]", highlight=False)
    if refused:
        return False
    current = [normalize_folder(f) for f in configured_sources()]
    save_sources(current + [t for t in targets if t not in current])
    index = LocalIndex(index_path(settings), settings)
    try:
        with out.status("Indexing..."):
            report = index.update(targets)
    finally:
        index.close()
    out.print(f"[green]Added[/green] {escape(', '.join(targets))}: {report.summary()}", highlight=False)
    for failure in report.failed[:10]:
        out.print(f"[yellow]  could not read {escape(failure)}[/yellow]", highlight=False)
    for path in report.empty[:10]:
        out.print(f"[yellow]  no text in {escape(path)}[/yellow]", highlight=False)
    return True


def remove_sources(targets: list[str], settings: Any) -> list[str]:
    """Take these off the list and out of the index; the lines that say what was done."""
    from .local import LocalIndex, index_path

    targets = [normalize_folder(t) for t in targets]
    save_sources([f for f in (normalize_folder(f) for f in configured_sources()) if f not in targets])
    index = LocalIndex(index_path(settings), settings)
    try:
        return [f"Removed {t} ({index.forget_folder(t)} files dropped from the index)" for t in targets]
    finally:
        index.close()
