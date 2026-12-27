"""The console: `retriever` with no question.

Type a question to research it, or press Enter on an empty line for the arrow-key menu of settings
and question sets (menu.py). Commands change the same settings by typing; `commands` lists them, and
`guide` prints that list where the input is piped. Commands are plain words, no slash
(`scraping off`, `budget large`, `save`); `/scraping off` works too.

A line is a command only when its first word is a command and the rest has that command's shape
(`scraping` alone or with one word, `set` followed by a real setting's name, `write` followed by a
file name...), and it does not end with "?". Anything else is a question: "set theory in one
paragraph" and "mode of transport in Delhi?" are researched. `ask` in front forces a question.

A question asked after an answer is a follow-up in one conversation (conversation.py): "when was it
built?" is read with the questions before it. `new` starts a new conversation; the conversation
lasts for the session only.

`test` lists the question sets in evals/ and `test NAME` runs one with the live board and the one
report every run ends in (suites.py); `test NAME 5 random` picks the questions at random, and
`test resume` goes on with a run that stopped early.

A change lasts for the session until `save` writes it to the user config file (the one
`retriever setup` writes). Line editing and Tab completion come from the standard library's readline
where it exists (Linux, macOS); Windows gets the same console without completion.
"""

from __future__ import annotations

import asyncio
import re
import signal
from collections.abc import Callable
from pathlib import Path
from typing import Any

from rich.console import Console, Group
from rich.markup import escape
from rich.padding import Padding
from rich.table import Table
from rich.text import Text

from . import settings_edit as edit
from .config import Settings, config_file

# The settings `guide` changes by name: command, setting, the choices shown, what it does.
SHORTCUTS = {"scraping": "web_scraping", "paid": "paid_search", "mock_llm": "mock_llm", "engines": "ddgs_backends",
             "budget": "budget", "mode": "mode", "rerank": "rerank"}
CHANGE = [
    ("scraping", "on | off | auto", "may search scrape engines' result pages"),
    ("paid", "on | off", "may search use APIs that charge"),
    ("mock_llm", "on | off", "on: search only, no model call"),
    ("engines", "yandex, bing, ...", "the free search engines"),
    ("budget", "small | standard | large", "how much the model may do"),
    ("mode", "plan | rounds | framework", "how research runs"),
    ("rerank", "onnx | auto | off", "the passage reranker"),
    ("set", "NAME VALUE", "any other setting"),
]
MORE = [
    ("guide", "the menu: pick settings and tests with the arrow keys"),
    ("new", "start a new conversation: the questions before are forgotten"),
    ("commands", "this list"),
    ("test [SET] [N] [random]", "run a question set, or N of its questions, then its report"),
    ("test resume", "go on with the newest run that did not finish"),
    ("settings [WORD]", "every setting (or those whose name holds WORD)"),
    ("show NAME", "one setting in full"),
    ("providers", "which search providers run first, which wait"),
    ("save", "keep this session's changes for next time"),
    ("reset [NAME]", "undo this session's changes"),
    ("unset NAME", "remove a saved value, back to the default"),
    ("add [PATH]", "add files or folders to search first: alone, a picker walks this computer"),
    ("remove [PATH]", "stop searching a file or folder: alone, pick one in the menu"),
    ("folders", "the files and folders searched before the web"),
    ("doctor", "check the model, search and page reading"),
    ("write FILE", "save the last answer as Markdown"),
    ("config", "where your settings are saved"),
    ("quit", "leave (or Ctrl+C)"),
]
SCRAPING_SHORT = {
    "auto": "free engines join under 2 working API keys",
    "on": "free engines first, API keys as the fallback",
    "off": "API keys and Wikipedia only, no scraping",
}
ALONE = {"guide", "help", "menu", "commands", "new", "save", "providers", "folders", "doctor", "config", "quit", "exit", "q", "?"}
WORDS = sorted(ALONE | set(SHORTCUTS) | {"settings", "show", "get", "set", "reset", "unset", "write", "ask", "test", "tests",
                                       "mock", "paid_search", "add", "remove"})
COMMANDS = WORDS  # Tab completion
NAME_COMMANDS = ("show", "get", "set", "reset", "unset", "settings")
ALIASES = {"help": "guide", "?": "guide", "menu": "guide", "get": "show", "exit": "quit", "q": "quit", "tests": "test",
           "mock": "mock_llm", "paid_search": "paid"}
FILE_LIKE = re.compile(r"[\\/]|\.(md|markdown|txt)$", re.IGNORECASE)


def _is_name(word: str) -> bool:
    try:
        edit.check_name(word)
    except edit.SettingError:
        return False
    return True


def split_paths(text: str, known: list[str] | tuple[str, ...] = ()) -> list[str] | None:
    """The paths in `text` when every one exists (or is in `known`), else None. A path with spaces
    is written in quotes, as a file dropped onto the terminal or Windows' "Copy as path" gives it;
    one path with spaces also works unquoted."""
    from .local import normalize_folder

    known = {normalize_folder(k) for k in known}

    def found(path: str) -> bool:
        try:
            return Path(path).expanduser().exists() or normalize_folder(path) in known
        except (OSError, ValueError):
            return False

    words = [a or b or c for a, b, c in re.findall(r'"([^"]+)"|\'([^\']+)\'|(\S+)', text)]
    if words and all(found(w) for w in words):
        return words
    whole = text.strip().strip("\"'")
    return [whole] if whole and found(whole) else None


def parse_command(line: str) -> tuple[str, list[str]] | None:
    """(command, its words) when `line` is a command, None when it is a question (module docstring)."""
    line = line.strip()
    forced = line.startswith("/")
    words = line.lstrip("/").split()  # not shlex: a Windows path keeps its backslashes
    if not words:
        return None
    word, rest = words[0].lower(), words[1:]
    if word == "ask":
        return None
    if word not in WORDS:
        return (word, rest) if forced else None
    command = ALIASES.get(word, word)
    if forced:
        return command, rest
    if line.endswith("?") and word != "?":
        return None
    if word in ("add", "remove"):
        text = line.lstrip("/").split(None, 1)[1] if len(words) > 1 else ""
        if not text:
            return word, []
        from .browse import configured_sources

        paths = split_paths(text, configured_sources() if word == "remove" else ())
        return (word, paths) if paths else None
    if word in ALONE:
        fits = not rest
    elif command == "test":
        # `test`, `test SET`, `test SET N` or `test SET N random`; one word is taken as a set (an unknown
        # one is refused with the names)
        fits = len(rest) <= 1 or (re.fullmatch(r"-?[0-9]+", rest[1]) is not None and (len(rest) == 2 or [r.lower() for r in rest[2:]] == ["random"]))
    elif command in SHORTCUTS:
        if word == "engines":
            from .search import DDGS_ENGINES

            parts = [p for p in re.split(r"[,\s]+", " ".join(rest).strip("[]")) if p.strip("\"'")]
            # one word is taken as a command (an unknown engine is then refused with the names that work)
            fits = len(rest) <= 1 or all(p.strip("\"'").lower() in (*DDGS_ENGINES, "auto") for p in parts)
        else:
            fits = len(rest) <= 1
    elif word == "settings":
        fits = len(rest) <= 1
    elif word in ("show", "get"):
        fits = len(rest) == 1 and _is_name(rest[0])
    elif word == "set":
        fits = len(rest) >= 2 and _is_name(rest[0])
    elif word == "reset":
        fits = all(_is_name(r) for r in rest)
    elif word == "unset":
        fits = bool(rest) and all(_is_name(r) for r in rest)
    elif word == "write":
        fits = bool(rest) and bool(FILE_LIKE.search(" ".join(rest).strip("\"'")))
    else:
        fits = False
    return (command, rest) if fits else None


class Repl:
    """One console session: the settings changed in it, the last answer, and the commands."""

    def __init__(self, out: Console, session: dict[str, Any] | None = None,
                 run_question: Callable[[Settings, str, Any], Any] | None = None) -> None:
        from .conversation import Conversation

        self.out = out
        self.conversation = Conversation()  # this session's questions and answers, for follow-ups
        self.session: dict[str, Any] = dict(session or {})
        self.run_question = run_question
        self.last_report = None
        self.settings = edit.build(self.session)
        self.interactive = False  # set by run() when both ends are a terminal: the arrow-key menu

    # --- the loop ---

    def say(self, text: str, style: str = "") -> None:
        self.out.print(f"[{style}]{text}[/{style}]" if style else text, highlight=False)

    def handle(self, line: str) -> bool:
        """Run one line: a command or a question. False when the console should close."""
        line = line.strip()
        if not line:
            if self.interactive:
                self.cmd_menu([])
            return True
        parsed = parse_command(line)
        if parsed is None:
            self.ask(line[4:].strip() if line.lower().startswith("ask ") else line)
            return True
        command, rest = parsed
        if command == "quit":
            return False
        handler = getattr(self, "cmd_" + command.replace("-", "_"), None)
        if handler is None:
            self.say(f"Unknown command {escape(command)}. Type guide to see the commands.", "yellow")
            return True
        try:
            handler(rest)
        except edit.SettingError as exc:
            self.say(escape(str(exc)), "red")
        return True

    def ask(self, question: str) -> None:
        if self.run_question is None:
            self.say("Questions cannot be run here.", "yellow")
            return
        report = self.run_question(self.settings, question, self.conversation)
        if report is not None:
            self.last_report = report

    # --- settings ---

    def apply(self, name: str, value: Any) -> list[tuple[str, str]]:
        """Change a setting for this session; the lines that say what it did, (text, style)."""
        from .search import scraping_note

        check_known(name, value)
        trial = {**self.session, name: value}
        self.settings = edit.build(trial)  # raises SettingError before anything changes
        self.session = trial
        lines = []
        if name in ("web_scraping", "paid_search"):
            lines.append((SCRAPING_SHORT[self.settings.web_scraping]
                          + ("" if self.settings.paid_search else " · paid search off"), "dim"))
            if scraping_note(self.settings):
                lines.append((no_web_line(self.settings), "yellow"))
        elif name == "mock_llm":
            lines.append(("search only: questions search and read pages, and the model is never called" if value
                          else "the model reads the passages and writes the answer", "dim"))
        return [(f"{name} → {edit.show(name, getattr(self.settings, name))} for this session", ""), *lines]

    def _change(self, name: str, value: Any) -> None:
        lines = self.apply(name, value)
        self.say(f"[bold]{name}[/bold] → {escape(edit.show(name, getattr(self.settings, name)))}   "
                 "[dim]for this session · type save to keep it[/dim]")
        for text, style in lines[1:]:
            self.say(escape(text), style)

    def save(self) -> tuple[Path, list[str]]:
        """Write this session's changes to the config file; the file, and a line for each change
        an environment variable or .env will still override."""
        path = edit.save(self.session)
        overridden = [f"{name}: {where} is set too and wins over the config file next time."
                      for name in self.session if (where := edit.overridden(name))]
        self.session = {}
        self.settings = edit.build(self.session)
        return path, overridden

    def keep(self, changes: dict[str, Any]) -> list[tuple[str, str]]:
        """Save these settings to the config file now (the menu's picks); the lines that say what it did."""
        from .search import scraping_note

        for name, value in changes.items():
            check_known(name, value)
        edit.build({**self.session, **changes})  # raises SettingError before anything is written
        edit.save(changes)
        for name in changes:
            self.session.pop(name, None)
        self.settings = edit.build(self.session)
        lines = [(f"{name} → {edit.show(name, getattr(self.settings, name))}, saved", "green") for name in changes]
        lines += [(f"{name}: {where} is set too and wins over the config file.", "yellow")
                  for name in changes if (where := edit.overridden(name))]
        if changes.keys() & {"web_scraping", "paid_search", "search_providers"} and scraping_note(self.settings):
            lines.append((no_web_line(self.settings), "yellow"))
        return lines

    def cmd_menu(self, rest: list[str], start: str | None = None) -> None:
        """The arrow-key menu (menu.py) where the terminal allows it, else the typed guide."""
        from . import menu

        if not self.interactive:
            self.cmd_commands(rest)
            return
        outcome = menu.open_menu(self, start=start).outcome
        if self.session:
            self.say(f"{len(self.session)} changed this session: {', '.join(self.session)}", "dim")
        if outcome is None:
            return
        if outcome[0] == "run":
            self.run_set(*outcome[1:])
        elif outcome[0] == "continue":
            self.continue_run(outcome[1])
        elif outcome[0] == "install_searxng":
            if self.install_searxng(outcome[1]):
                self.cmd_menu([], start="search_with")
        elif outcome[0] == "providers":
            self.cmd_providers([])
        elif outcome[0] == "browse":
            self.cmd_add([])
            self.cmd_menu([], start="folders")
        elif outcome[0] == "doctor":
            self.cmd_doctor([])

    def install_searxng(self, ticked: set[str]) -> bool:
        """The menu's yes to installing SearXNG: install and start it, each step said with its time,
        then keep the engine row's ticks. False (and why) when it failed: SearXNG stays off."""
        from . import searxng
        from .menu import provider_changes

        self.say(f"Installing SearXNG in {searxng.home(self.settings)} ({searxng.INSTALL_SIZE})", "bold")
        try:
            with self.out.status("SearXNG", spinner="dots") as status:
                def say(line: str) -> None:
                    status.update(f"SearXNG: {line}")
                    self.say(f"  {line}", "dim")

                seconds = searxng.setup(self.settings.model_copy(update={"searxng_local": True}), say)
        except Exception as exc:
            self.say(f"SearXNG was not installed: {exc}", "red")
            self.say(f"The steps it ran are in {searxng.home(self.settings) / 'install.log'}.", "dim")
            return False
        self.say(f"SearXNG is ready ({seconds:.0f} s).", "green")
        for line, style in self.keep(provider_changes(self.settings, ticked)):
            self.say(line, style)
        return True

    def cmd_guide(self, rest: list[str]) -> None:
        self.cmd_menu(rest)

    def cmd_new(self, rest: list[str]) -> None:
        had = len(self.conversation.turns)
        self.conversation.clear()
        self.say("New conversation: the next question starts fresh." if had else "Nothing to forget yet: no question "
                 "asked.", "green" if had else "")

    def cmd_commands(self, rest: list[str]) -> None:
        self.out.print(guide_view(self.settings, self.session))

    def cmd_settings(self, rest: list[str]) -> None:
        word = " ".join(rest).lower().replace("-", "_")
        table = Table(box=None, pad_edge=False, show_edge=False)
        table.add_column("setting", style="bold", no_wrap=True)
        table.add_column("value", overflow="fold")
        table.add_column("from", style="dim", no_wrap=True)
        shown = 0
        for name in edit.names():
            if word and word not in name:
                continue
            where = edit.source(name, self.session, self.settings)
            style = "green" if where == "session" else ("" if where != "default" and not where.startswith("budget")
                                                         else "dim")
            table.add_row(name, Text(edit.show(name, getattr(self.settings, name)), style=style), Text(where))
            shown += 1
        if not shown:
            self.say(f"No setting has {word!r} in its name.", "yellow")
            return
        self.out.print(table)
        if self.session:
            self.say(f"{len(self.session)} changed this session: type save to keep them.", "dim")

    def cmd_show(self, rest: list[str]) -> None:
        if not rest:
            raise edit.SettingError("Usage: show NAME")
        name = edit.check_name(rest[0])
        self.say(f"[bold]{name}[/bold] = {escape(edit.show(name, getattr(self.settings, name)))}")
        self.say(f"from: {edit.source(name, self.session, self.settings)} · env: {edit.env_name(name)} · default: "
                 f"{escape(edit.show(name, edit.default(name)))}", "dim")
        if allowed := edit.choices(name):
            self.say(f"takes: {', '.join(allowed)}", "dim")
        if text := edit.description(name):
            self.say(escape(text))

    def cmd_set(self, rest: list[str]) -> None:
        if len(rest) < 2:
            raise edit.SettingError("Usage: set NAME VALUE  (a list: a,b or JSON; an empty text: \"\")")
        name = edit.check_name(rest[0])
        self._change(name, edit.parse_value(name, " ".join(rest[1:])))

    def cmd_save(self, rest: list[str]) -> None:
        if not self.session:
            self.say("Nothing changed this session.", "dim")
            return
        names = ", ".join(self.session)
        path, overridden = self.save()
        self.say(f"Saved {names} to {escape(str(path))}", "green")
        for line in overridden:
            self.say(escape(line), "yellow")

    def cmd_reset(self, rest: list[str]) -> None:
        if not rest:
            dropped, self.session = list(self.session), {}
        else:
            dropped = []
            for name in (edit.check_name(r) for r in rest):
                if name in self.session:
                    del self.session[name]
                    dropped.append(name)
        self.settings = edit.build(self.session)
        self.say(f"Back to the saved value: {', '.join(dropped)}" if dropped else "Nothing changed this session.", "dim")

    def cmd_unset(self, rest: list[str]) -> None:
        if not rest:
            raise edit.SettingError("Usage: unset NAME")
        names = [edit.check_name(r) for r in rest]
        for name in names:
            self.session.pop(name, None)
        path = edit.unset(names)
        self.settings = edit.build(self.session)
        for name in names:
            self.say(f"Removed {name} from {escape(str(path))}: now {escape(edit.show(name, getattr(self.settings, name)))} "
                     f"[dim]({edit.source(name, self.session, self.settings)})[/dim]")

    def _shortcut(self, name: str, rest: list[str]) -> None:
        if rest:
            self._change(name, edit.parse_value(name, " ".join(rest)))
        else:
            self.cmd_show([name])

    def cmd_scraping(self, rest: list[str]) -> None:
        if rest:
            self._shortcut("web_scraping", rest)
            return
        self.say(f"[bold]web_scraping[/bold] = {self.settings.web_scraping}  "
                 f"[dim]({edit.source('web_scraping', self.session, self.settings)})[/dim]")
        self._scraping_line()

    def _scraping_line(self) -> None:
        from .search import scraping_note

        self.say(SCRAPING_SHORT[self.settings.web_scraping]
                 + ("" if self.settings.paid_search else " · paid search off"), "dim")
        if scraping_note(self.settings):
            self.say(no_web_line(self.settings), "yellow")

    def cmd_paid(self, rest: list[str]) -> None:
        self._shortcut("paid_search", rest)

    def cmd_mock_llm(self, rest: list[str]) -> None:
        self._shortcut("mock_llm", rest)

    def cmd_test(self, rest: list[str]) -> None:
        from . import suites

        sets = suites.question_sets()
        if not sets:
            self.say(suites.no_sets_line(), "yellow")
            return
        if not rest and self.interactive:
            self.cmd_menu(rest, start="tests")
            return
        if not rest:
            self.out.print(_heading("Question sets"))
            self.out.print(Padding(suites.sets_table(sets), (0, 0, 0, 2)))
            self.say("Type test NAME to run one, test NAME 5 for its first 5, test NAME 5 random for any 5, and test "
                     "resume to go on with a run that stopped early. It runs with your settings as they "
                     "are now" + (": mock_llm is on, so search only." if self.settings.mock_llm
                                  else "; mock_llm on runs it search only, with no model call."), "dim")
            return
        name = rest[0].lower()
        if name in ("resume", "continue") and name not in sets:
            unfinished = suites.unfinished_runs()
            if unfinished:
                self.continue_run(unfinished[0])
            else:
                self.say("No run stopped early, so there is nothing to resume.", "yellow")
            return
        if name not in sets:
            raise edit.SettingError(f"No question set named {name}. The sets: {', '.join(sets)}")
        total = suites.count_questions(sets[name])
        if len(rest) > 1 and not (rest[1].isdigit() and 0 < int(rest[1]) <= total):
            raise edit.SettingError(f"{name} has {total} questions: give a number from 1 to {total}, not {rest[1]}.")
        self.run_set(name, int(rest[1]) if len(rest) > 1 else None,
                     which=suites.RANDOM if len(rest) > 2 else suites.FIRST)

    def continue_run(self, run: Any) -> None:
        """Go on with a run that stopped early, with the settings it started with (not saved)."""
        from . import suites
        from .endpoint import NoModelServer

        self.say(f"Resuming {run.label}: {run.done} of {len(run.ids)} done, with the settings it started with.", "dim")
        try:
            suites.continue_run(self.out, edit.build({**self.session, **run.settings}), run)
        except NoModelServer as exc:
            self.say(escape(str(exc)), "red")

    def run_set(self, name: str, limit: int | None, llm: bool | None = None, which: str = "the first ones") -> None:
        """Run a question set with these settings; `llm` False runs it search only (mock_llm)."""
        from . import suites
        from .endpoint import NoModelServer

        settings = self.settings if llm is None else self.settings.model_copy(update={"mock_llm": not llm})
        try:
            suites.run_set(self.out, settings, name, limit, which)
        except NoModelServer as exc:
            self.say(escape(str(exc)), "red")

    def cmd_engines(self, rest: list[str]) -> None:
        self._shortcut("ddgs_backends", rest)

    def cmd_budget(self, rest: list[str]) -> None:
        self._shortcut("budget", rest)

    def cmd_mode(self, rest: list[str]) -> None:
        self._shortcut("mode", rest)

    def cmd_rerank(self, rest: list[str]) -> None:
        self._shortcut("rerank", rest)

    def cmd_providers(self, rest: list[str]) -> None:
        self.out.print(providers_table(self.settings))
        self._scraping_line()

    def cmd_folders(self, rest: list[str]) -> None:
        folders = self.settings.folders
        if not folders:
            self.say("No files or folders yet. Type add to pick some, or add PATH.")
            return
        for folder in folders:
            missing = "" if Path(folder).expanduser().exists() else "  [red](not found)[/red]"
            self.say(f"{escape(folder)}{missing}")

    def cmd_add(self, rest: list[str]) -> None:
        """`add PATH ...` adds those; `add` alone opens the picker (browse.py)."""
        from .browse import add_sources, pick

        if not rest:
            if not self.interactive:
                self.say("Name the files or folders: add PATH ... (the picker needs a terminal).", "yellow")
                return
            rest = pick(self.out, self.settings.folders)
            if not rest:
                self.say("Nothing added.", "dim")
                return
        if not add_sources(self.out, rest, self.settings):
            return
        self._sources_changed(added=rest)
        if self.settings.sources == "web":
            self.say("sources is web, so your files are not searched: type set sources auto to search them first.",
                     "yellow")

    def cmd_remove(self, rest: list[str]) -> None:
        """`remove PATH ...` stops searching those; `remove` alone opens the menu at your files."""
        if not rest:
            if self.interactive:
                self.cmd_menu([], start="folders")
            else:
                self.cmd_folders([])
                self.say("Name the one to stop searching: remove PATH", "dim")
            return
        for line in self.remove(rest):
            self.say(escape(line))

    def remove(self, targets: list[str]) -> list[str]:
        """Stop searching these files or folders; the lines that say what was done."""
        from .browse import remove_sources

        lines = remove_sources(targets, self.settings)
        self._sources_changed(removed=targets)
        return lines

    def _sources_changed(self, added: list[str] = (), removed: list[str] = ()) -> None:
        """The config file's list changed: read it again (and this session's own list, if it has one)."""
        from .local import normalize_folder

        if "folders" in self.session:
            gone = {normalize_folder(t) for t in removed}
            kept = [f for f in self.session["folders"] if normalize_folder(f) not in gone]
            self.session["folders"] = list(dict.fromkeys([*kept, *(normalize_folder(t) for t in added)]))
        self.settings = edit.build(self.session)

    def cmd_doctor(self, rest: list[str]) -> None:
        from .doctor import print_checks, run_checks

        print_checks(asyncio.run(run_checks(self.settings)))

    def cmd_write(self, rest: list[str]) -> None:
        if not rest:
            raise edit.SettingError("Usage: write FILE")
        if self.last_report is None:
            self.say("No answer yet this session.", "yellow")
            return
        target = " ".join(rest).strip("\"'")
        Path(target).expanduser().write_text(self.last_report.markdown, encoding="utf-8")
        self.say(f"Saved to {escape(target)}", "green")

    def cmd_config(self, rest: list[str]) -> None:
        path = config_file()
        self.say(escape(str(path)) + ("" if path.exists() else "  [dim](not written yet)[/dim]"))


def check_known(name: str, value: Any) -> None:
    """Search providers and free search engines are free text in the settings, and an unknown name
    is skipped quietly at run time: here it is refused, with the names that work."""
    from .search import DDGS_ENGINES, PROVIDERS

    known = {"search_providers": tuple(PROVIDERS), "search_fallback": ("wikipedia", "ddgs"),
             "ddgs_backends": (*DDGS_ENGINES, "auto")}.get(name)
    if known is None:
        return
    unknown = [v for v in value if str(v).strip().lower() not in known]
    if unknown:
        raise edit.SettingError(f"{name}: unknown {', '.join(map(str, unknown))}; known: {', '.join(known)}")


PROVIDER_KINDS = {"brave": "API key", "exa": "API key", "tavily": "API key", "jina": "API key",
                  "searxng": "your server (scrapes engines)", "ddgs": "free (scrapes engines)",
                  "wikipedia": "free (Wikipedia API)"}


def providers_table(settings: Settings) -> Table:
    """Each provider in search_providers: what it is, and whether it is asked first, as the
    fallback, or not at all (and why), under the current web_scraping."""
    from .context import RunContext
    from .search import API_PROVIDERS, SCRAPING_PROVIDERS, enabled_providers, fallback_providers, primary_providers

    first = primary_providers(RunContext(settings=settings, question=""))
    backup = fallback_providers(settings, first)
    enabled = enabled_providers(settings)
    table = Table(box=None, pad_edge=False, show_edge=False)
    for column in ("provider", "kind", "asked"):
        table.add_column(column, no_wrap=column != "asked")
    for name in dict.fromkeys(settings.search_providers):
        if name in first:
            role = "[green]first[/green]"
        elif name in backup:
            role = "[cyan]fallback[/cyan]"
        elif name in enabled:
            role = "[dim]not asked[/dim]"
        elif not settings.paid_search and name in API_PROVIDERS:
            role = "[yellow]off: paid search is off[/yellow]"
        elif settings.web_scraping == "off" and name in SCRAPING_PROVIDERS:
            role = "[yellow]off: web scraping is off[/yellow]"
        elif name in PROVIDER_KINDS:
            role = "[dim]off: no key or server set[/dim]"
        else:
            role = "[red]unknown provider[/red]"
        table.add_row(name, PROVIDER_KINDS.get(name, "?"), role)
    for name in backup:
        if name not in settings.search_providers:
            table.add_row(name, PROVIDER_KINDS.get(name, "?"), "[cyan]fallback[/cyan]")
    return table


def _rows(rows: list[tuple[str, ...]]) -> Table:
    """Rows of a guide section: the first column bold, the last dim, any between plain."""
    table = Table.grid(padding=(0, 2))
    width = len(rows[0])
    for i in range(width):
        table.add_column(no_wrap=i < width - 1, style="bold" if i == 0 else ("dim" if i == width - 1 else ""))
    for row in rows:
        table.add_row(*row)
    return table


def _heading(text: str) -> Text:
    return Text(text, style="bold cyan")


def no_web_line(settings: Settings) -> str:
    """What to type when the web is not searched (search.scraping_note says why)."""
    if settings.web_scraping != "off":
        return "Only Wikipedia is searched: tick SearXNG (free) or a search API in search with."
    if not settings.paid_search:
        return "Only Wikipedia is searched: type paid on, or scraping on."
    return "Only Wikipedia is searched: add a search API key, or type scraping on."


MODES = {"plan": "the model plans", "rounds": "one model call a round",
         "framework": "templates, experimental"}


def current_rows(settings: Settings, session: dict[str, Any]) -> list[tuple[str, str, str]]:
    """The settings `guide` shows: what they are now, in a few words each."""
    from .context import RunContext
    from .search import fallback_providers, primary_providers

    first = primary_providers(RunContext(settings=settings, question=""))
    backup = fallback_providers(settings, first)
    search = ", ".join(first) or "none"
    model = settings.llm_model or "found automatically"
    if settings.llm_base_url:
        model += f" at {settings.llm_base_url}"
    where = edit.source("mode", session, settings)
    mode_note = MODES[settings.mode] + {"default": " · default", "session": ""}.get(where, f" · from {where}")
    folders = f"{len(settings.folders)} folder{'s' if len(settings.folders) != 1 else ''}" if settings.folders else "no folders"

    def mark(name: str) -> str:
        return " •" if name in session else ""

    return [
        ("web scraping", settings.web_scraping + mark("web_scraping"), SCRAPING_SHORT[settings.web_scraping]),
        ("paid search", ("on" if settings.paid_search else "off") + mark("paid_search"),
         "exa, tavily, jina, brave if keyed" if settings.paid_search else "no API that charges is asked"),
        ("search", search, f"then {', '.join(backup)} if nothing is found" if backup else "asked on every search"),
        ("budget", settings.budget + mark("budget"), f"up to {settings.max_llm_calls} model calls a question"),
        ("mode", settings.mode + mark("mode"), mode_note),
        ("mock llm", ("on" if settings.mock_llm else "off") + mark("mock_llm"),
         "search only, no model call" if settings.mock_llm else "the model writes the answer"),
        ("model", model + mark("llm_model"), "not called: mock llm is on" if settings.mock_llm else ""),
        ("sources", settings.sources + mark("sources"), folders),
    ]


def guide_view(settings: Settings, session: dict[str, Any]) -> Group:
    """`guide`: the settings that matter as they are now, then the commands that change them."""
    from .search import scraping_note

    parts: list = [_heading("Your settings"), Padding(_rows(current_rows(settings, session)), (0, 0, 0, 2))]
    if session:
        parts.append(Padding(Text(f"• changed this session ({len(session)}): type save to keep "
                                  f"{'it' if len(session) == 1 else 'them'}", style="green"), (0, 0, 0, 2)))
    if scraping_note(settings):
        parts.append(Padding(Text(no_web_line(settings), style="yellow"), (0, 0, 0, 2)))
    parts += ["", _heading("Change them"), Padding(_rows(CHANGE), (0, 0, 0, 2)),
              "", _heading("More"), Padding(_rows(MORE), (0, 0, 0, 2)),
              "", Text("Anything else you type is a question to research.", style="dim")]
    return Group(*parts)


def install_completion() -> None:
    """Tab completion of commands, setting names and their values, where readline exists."""
    try:
        import readline
    except ImportError:  # Windows: the console works the same, without completion
        return

    def complete(text: str, state: int) -> str | None:
        line = readline.get_line_buffer()
        words = line.lstrip("/").split()
        first = words[0].lower() if words else ""
        if len(words) <= 1 and not line.endswith(" "):
            options = [c for c in COMMANDS if c.startswith(text.lstrip("/"))]
        elif first in NAME_COMMANDS and (len(words) == 1 or (len(words) == 2 and not line.endswith(" "))):
            options = [n for n in edit.names() if n.startswith(text)]
        elif first == "set" and len(words) >= 2 and words[1] in edit.names():
            options = [c for c in edit.choices(words[1]) if c.startswith(text)]
        elif ALIASES.get(first, first) in SHORTCUTS:
            options = [c for c in edit.choices(SHORTCUTS[ALIASES.get(first, first)]) if c.startswith(text)]
        elif ALIASES.get(first, first) == "test" and len(words) <= 2:
            from .suites import question_sets

            options = [n for n in [*question_sets(), "resume"] if n.startswith(text)]
        else:
            options = []
        return options[state] if state < len(options) else None

    readline.set_completer_delims(" \t")
    readline.set_completer(complete)
    readline.parse_and_bind("bind ^I rl_complete" if "libedit" in (readline.__doc__ or "") else "tab: complete")


def welcome(interactive: bool = False) -> Group:
    """What the console says when it opens: two short lines."""
    return Group(
        Text.assemble(("retriever", "bold cyan"), ("  every sentence linked to its source", "dim")),
        Text.assemble("Ask a question, press ", ("Enter", "bold"), " for your settings and tests, or ", ("Ctrl+C", "bold"),
                      " to leave.") if interactive
        else Text.assemble("Ask a question, type ", ("guide", "bold"), " to see and change your settings, or ",
                           ("Ctrl+C", "bold"), " to leave."),
    )


def run(out: Console, session: dict[str, Any], run_question: Callable[[Settings, str, Any], Any]) -> None:
    """The console loop, until quit, Ctrl+D or Ctrl+C."""
    from .menu import can_open

    repl = Repl(out, session, run_question)
    repl.interactive = out.is_terminal and can_open()
    if out.is_terminal:
        install_completion()
    out.print(welcome(repl.interactive))
    from .searxng import warm

    warm(repl.settings)  # the local SearXNG, if ticked, starts now: the first question does not wait for it
    while True:
        try:
            line = out.input("\n[bold green]›[/bold green] ")
        except (EOFError, KeyboardInterrupt):  # Ctrl+C on every system, Ctrl+D on Linux and macOS
            if out.is_terminal:  # leaving already: another Ctrl+C would only print an error
                signal.signal(signal.SIGINT, signal.SIG_IGN)
            out.print()  # the shell's prompt starts on a line of its own, not after "› ^C"
            break
        if not repl.handle(line):
            break
