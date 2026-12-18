"""The console: `retriever` with no question.

Type a question to research it, or a command that starts with `/` to see and change settings
without editing files. A change lasts for the session until `/save` writes it to the user config
file (the one `retriever setup` writes). Line editing and Tab completion of commands and setting
names come from the standard library's readline where it exists (Linux, macOS); Windows gets the
same console without completion.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.markup import escape
from rich.table import Table
from rich.text import Text

from . import settings_edit as edit
from .config import Settings, config_file

HELP = [
    ("/help", "this list"),
    ("/settings [WORD]", "every setting, or those whose name holds WORD: value and where it comes from"),
    ("/get NAME", "one setting: value, where it comes from, default and what it does"),
    ("/set NAME VALUE", "change a setting for this session (a list: a,b or JSON; a switch: on or off)"),
    ("/save", "keep this session's changes in the config file"),
    ("/reset [NAME]", "drop this session's change to NAME (or every change)"),
    ("/unset NAME", "also remove NAME from the config file: back to its default"),
    ("/scraping [on|off|auto]", "show or set web scraping (free search engines and SearXNG)"),
    ("/providers", "the search providers: which can run, and which are asked first or as the fallback"),
    ("/engines [NAMES]", "show or set the free search engines (ddgs_backends), e.g. /engines yandex,bing"),
    ("/budget [small|standard|large]", "show or set how much the model may do"),
    ("/mode [plan|rounds|framework]", "show or set how research runs"),
    ("/rerank [onnx|auto|off]", "show or set the passage reranker"),
    ("/folders", "the folders searched before the web"),
    ("/doctor", "check the model, search and page reading"),
    ("/write FILE", "save the last answer as Markdown"),
    ("/config", "where the config file is"),
    ("/quit", "leave (also Ctrl+D or Ctrl+C)"),
]
SHORTCUTS = {"scraping": "web_scraping", "engines": "ddgs_backends", "budget": "budget", "mode": "mode",
             "rerank": "rerank"}
COMMANDS = sorted({h[0].split()[0] for h in HELP} | {"/exit", "/q", "/?"})
NAME_COMMANDS = ("/get", "/set", "/reset", "/unset", "/settings")


class Repl:
    """One console session: the settings changed in it, the last answer, and the commands."""

    def __init__(self, out: Console, session: dict[str, Any] | None = None,
                 run_question: Callable[[Settings, str], Any] | None = None) -> None:
        self.out = out
        self.session: dict[str, Any] = dict(session or {})
        self.run_question = run_question
        self.last_report = None
        self.settings = edit.build(self.session)

    # --- the loop ---

    def say(self, text: str, style: str = "") -> None:
        self.out.print(f"[{style}]{text}[/{style}]" if style else text, highlight=False)

    def handle(self, line: str) -> bool:
        """Run one line: a command or a question. False when the console should close."""
        line = line.strip()
        if not line:
            return True
        if not line.startswith("/"):
            self.ask(line)
            return True
        words = line.split()  # not shlex: a Windows path keeps its backslashes
        command, rest = words[0].lower(), words[1:]
        if command in ("/quit", "/exit", "/q"):
            return False
        handler = getattr(self, "cmd_" + command[1:].replace("-", "_"), None)
        if command == "/?":
            handler = self.cmd_help
        if handler is None:
            self.say(f"Unknown command {command}. /help lists them.", "yellow")
            return True
        try:
            handler(rest)
        except edit.SettingError as exc:
            self.say(str(exc), "red")
        return True

    def ask(self, question: str) -> None:
        if self.run_question is None:
            self.say("Questions cannot be run here.", "yellow")
            return
        report = self.run_question(self.settings, question)
        if report is not None:
            self.last_report = report

    # --- settings ---

    def _change(self, name: str, value: Any) -> None:
        check_known(name, value)
        trial = {**self.session, name: value}
        self.settings = edit.build(trial)  # raises SettingError before anything changes
        self.session = trial
        self.say(f"{name} = {escape(edit.show(name, getattr(self.settings, name)))}  [dim](this session; /save keeps it)[/dim]")
        if name == "web_scraping":
            self._scraping_line()

    def cmd_help(self, rest: list[str]) -> None:
        table = Table.grid(padding=(0, 2))
        for command, what in HELP:
            table.add_row(f"[bold]{escape(command)}[/bold]", escape(what))
        self.out.print(table)
        self.say("Anything else is a question to research.", "dim")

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
            self.say(f"{len(self.session)} changed this session: /save keeps them.", "dim")

    def cmd_get(self, rest: list[str]) -> None:
        if not rest:
            raise edit.SettingError("Usage: /get NAME")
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
            raise edit.SettingError("Usage: /set NAME VALUE  (a list: a,b or JSON; an empty text: \"\")")
        name = edit.check_name(rest[0])
        self._change(name, edit.parse_value(name, " ".join(rest[1:])))

    def cmd_save(self, rest: list[str]) -> None:
        if not self.session:
            self.say("Nothing changed this session.", "dim")
            return
        path = edit.save(self.session)
        self.say(f"Saved {', '.join(self.session)} to {escape(str(path))}", "green")
        for name in self.session:
            if where := edit.overridden(name):
                self.say(f"{name}: {where} is set too and wins over the config file next time.", "yellow")
        self.session = {}
        self.settings = edit.build(self.session)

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
            raise edit.SettingError("Usage: /unset NAME")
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
            self.cmd_get([name])

    def cmd_scraping(self, rest: list[str]) -> None:
        if rest:
            self._shortcut("web_scraping", rest)
            return
        self.say(f"[bold]web_scraping[/bold] = {self.settings.web_scraping}  "
                 f"[dim]({edit.source('web_scraping', self.session, self.settings)})[/dim]")
        self._scraping_line()

    def _scraping_line(self) -> None:
        from .doctor import SCRAPING_MODES
        from .search import scraping_note

        self.say(SCRAPING_MODES[self.settings.web_scraping], "dim")
        if note := scraping_note(self.settings):
            self.say(note, "yellow")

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
            self.say("No folders yet. Add one with `retriever add <folder>`, or /set folders PATH,PATH.")
            return
        for folder in folders:
            missing = "" if Path(folder).expanduser().is_dir() else "  [red](not found)[/red]"
            self.say(f"{escape(folder)}{missing}")

    def cmd_doctor(self, rest: list[str]) -> None:
        from .doctor import print_checks, run_checks

        print_checks(asyncio.run(run_checks(self.settings)))

    def cmd_write(self, rest: list[str]) -> None:
        if not rest:
            raise edit.SettingError("Usage: /write FILE")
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
    from .search import SCRAPING_PROVIDERS, enabled_providers, fallback_providers, primary_providers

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


def install_completion() -> None:
    """Tab completion of commands, setting names and their values, where readline exists."""
    try:
        import readline
    except ImportError:  # Windows: the console works the same, without completion
        return

    def complete(text: str, state: int) -> str | None:
        line = readline.get_line_buffer()
        words = line.split()
        if len(words) <= 1 and not line.endswith(" "):
            options = [c for c in COMMANDS if c.startswith(text)]
        elif words[0] in NAME_COMMANDS and (len(words) == 1 or (len(words) == 2 and not line.endswith(" "))):
            options = [n for n in edit.names() if n.startswith(text)]
        elif words[0] == "/set" and len(words) >= 2 and words[1] in edit.names():
            options = [c for c in edit.choices(words[1]) if c.startswith(text)]
        elif words[0][1:] in SHORTCUTS:
            options = [c for c in edit.choices(SHORTCUTS[words[0][1:]]) if c.startswith(text)]
        else:
            options = []
        return options[state] if state < len(options) else None

    readline.set_completer_delims(" \t")
    readline.set_completer(complete)
    readline.parse_and_bind("bind ^I rl_complete" if "libedit" in (readline.__doc__ or "") else "tab: complete")


def run(out: Console, session: dict[str, Any], run_question: Callable[[Settings, str], Any]) -> None:
    """The console loop, until /quit, Ctrl+D or Ctrl+C."""
    repl = Repl(out, session, run_question)
    if out.is_terminal:
        install_completion()
    out.print("[bold]retriever[/bold]: ask a question, or type /help for commands (/quit to leave)", highlight=False)
    out.print(f"[dim]web scraping {repl.settings.web_scraping} · budget {repl.settings.budget} · "
              f"mode {repl.settings.mode}[/dim]", highlight=False)
    out.print(f"[dim]config file: {escape(str(config_file()))}[/dim]", highlight=False, soft_wrap=True)
    while True:
        try:
            line = out.input("\n[bold green]> [/bold green]")
        except (EOFError, KeyboardInterrupt):
            break
        if not repl.handle(line):
            break
