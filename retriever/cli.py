"""Command line.

    retriever "your question"          research and print the answer
    retriever                          the console: questions, and /commands to see and change settings
    retriever config [get|set|unset]   list, show or change settings in the config file
    retriever add <folder>...          search these folders before the web
    retriever remove <folder>...       stop searching these folders
    retriever folders                  list the folders and how many files each holds
    retriever web                      open the local web interface
    retriever setup                    choose a model and search options
    retriever doctor                   check that everything works
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

from rich.console import Console, Group
from rich.live import Live
from rich.markdown import Markdown
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .boxes import (
    CARD_ICONS,
    CARD_STYLES,
    box_width,
    chars_label,
    line_box,
    live_box,
    passages_box,
    result_box,
    sources_part,
    stats_tokens,
    step_line,
    token_split,
)
from .checklist import describe
from .config import load_settings
from .endpoint import NoModelServer
from .local import LocalIndex, index_path, normalize_folder
from .pages import FINAL_STATES, grid_summary
from .pipeline import NoFolders, ResearchPipeline
from .render import render_markdown

console = Console()
COMMANDS = ("web", "setup", "doctor", "folders", "config")
CONFIG_ACTIONS = ("list", "get", "set", "unset", "path")
FOLDER_COMMANDS = ("add", "remove")


STYLES = {"stage": "bold cyan", "plan": "cyan", "error": "bold red", "warning": "yellow"}
ITEM_STYLES = {"done": "green", "nothing": "yellow", "error": "red", "skipped": "dim", "waiting": "dim"}


GRID_COLUMNS = 5


def page_grid(grid: dict) -> Table:
    """The page cards of one sub-question as a 5-column table: site, then state (and why)."""
    table = Table.grid(padding=(0, 2))
    for _ in range(GRID_COLUMNS):
        table.add_column(ratio=1, overflow="ellipsis", no_wrap=True)
    cells = []
    for c in grid["cards"]:
        style = CARD_STYLES.get(c["state"], "")
        detail = c["note"] if c["state"] in ("blocked", "duplicate", "short", "failed", "fallback", "skipped") else (
            (chars_label(c["chars"]) + (f" · {c['via']}" if c["via"] else "")) if c["chars"] else c["state"])
        cells.append(Text.assemble((f"{CARD_ICONS.get(c['state'], '')} {c['site']}", style), "\n", (detail, "dim")))
    for start in range(0, len(cells), GRID_COLUMNS):
        row = cells[start:start + GRID_COLUMNS]
        table.add_row(*row, *[""] * (GRID_COLUMNS - len(row)))
    return table


def checklist_table(items: list[dict]) -> Table:
    """The plan checklist: icon, step and detail, one row a step."""
    table = Table.grid(padding=(0, 1))
    for item in items:
        icon, label, detail = describe(item)
        style = ITEM_STYLES.get(item["state"], "bold")
        table.add_row(Text(icon, style=style), Text(label, style="bold" if style == "bold" else ""),
                      Text(detail, style="dim"))
    return table


def question_box(question: str, parts: list, *, label: str = "", note: str = "", style: str = "cyan",
                 width: int | None = None) -> Panel:
    """One question's box: the question in bold on top, then its steps, page cards and answer, so
    the next question starts a new box below it."""
    body = [Text(question, style="bold"), Text(""), *parts] if parts else [Text(question, style="bold"),
                                                                           Text("searching…", style="dim")]
    return Panel(Group(*body), title=Text(label, style="dim") if label else None, title_align="left",
                 subtitle=Text(note, style="dim") if note else None, subtitle_align="right", border_style=style,
                 padding=(0, 1), width=width)


def step_lines(items: list[dict], question: str = "") -> list[Text]:
    """The plan checklist, one line a step, cut to the width (never wrapped). A step that searches
    the question itself is named by its id only: the question is already on top of the box."""
    lines = []
    for item in items:
        _, label, _ = describe(item)
        if question and item.get("text") == question:
            label = item["id"]
            item = {**item, "searches": [q for q in item.get("searches") or [] if q != question]}
        icon, _, detail = describe(item)
        lines.append(step_line(icon, label, detail, item["state"]))
    return lines


def view_parts(table: Table | None, grids: dict[str, dict]) -> list:
    """The checklist, then each sub-question's page cards; a finished grid keeps its cards under a
    line that sums them up."""
    parts: list = [table] if table is not None else []
    for grid in grids.values():
        if all(c["state"] in FINAL_STATES for c in grid["cards"]):
            parts += [Text(f"{grid['grid']} pages: {grid_summary(grid['cards'])}", style="bold"), page_grid(grid)]
        else:
            parts += [Text(f"{grid['grid']}: reading pages", style="bold"), page_grid(grid)]
    return parts


class Progress:
    """Progress in the terminal: the question's box, its steps one line each and the live page cards
    redrawn in place, with other messages above it. When the output is piped, one plain line per
    checklist change, and one line per sub-question when its pages are done, instead (decision 8)."""

    def __init__(self, out: Console):
        self.console = out
        self.live: Live | None = None
        self.question = ""  # shown on top of the box (_run_once sets it)
        self.final: list = []  # what the box held when the search ended: printed with the answer
        self.final_grids: dict[str, dict] = {}  # the page cards when the search ended
        self.states: dict[str, str] = {}
        self.items: list[dict] = []
        self.table: Table | None = None
        self.grids: dict[str, dict] = {}
        self.grids_said: set[str] = set()

    def on_event(self, kind: str, message: str) -> None:
        if kind == "checklist":
            self._checklist(json.loads(message))
            return
        if kind == "pages":
            self._pages(json.loads(message))
            return
        if kind in ("plan", "subquestion"):
            return  # the checklist shows the plan and which step is running
        style = STYLES.get(kind, "dim")
        (self.live.console if self.live else self.console).print(f"[{style}]{message}[/{style}]", highlight=False)

    def _checklist(self, items: list[dict]) -> None:
        if not self.console.is_terminal:
            for item in items:
                if self.states.get(item["id"]) != item["state"]:
                    icon, label, detail = describe(item)
                    self.console.print(f"{icon} {label}" + (f" — {detail}" if detail else ""), highlight=False, markup=False,
                                       soft_wrap=True)  # one line per change, however long
            self.states = {i["id"]: i["state"] for i in items}
            return
        self.items = items
        self.table = checklist_table(items)
        self._draw()

    def _pages(self, grid: dict) -> None:
        self.grids[grid["grid"]] = grid
        done = all(c["state"] in FINAL_STATES for c in grid["cards"])
        if not self.console.is_terminal:
            if done and grid["grid"] not in self.grids_said:
                self.grids_said.add(grid["grid"])
                self.console.print(f"  {grid['grid']} pages: {grid_summary(grid['cards'])}", highlight=False,
                                   markup=False, soft_wrap=True)
            return
        self._draw()

    def _view(self):
        if self.question:  # the box: every line cut to its width, so a redraw always covers the last
            return live_box(self.question, step_lines(self.items, self.question), self.grids,
                            width=box_width(self.console.width))
        parts = view_parts(self.table, self.grids)
        return Group(*parts) if parts else None

    def _draw(self) -> None:
        """The checklist, then each sub-question's page cards. A finished grid keeps its cards, under a
        line that sums them up, so what happened to every page stays on screen after the search."""
        view = self._view()
        if view is None:
            return
        if self.live is None:
            self.live = Live(view, console=self.console, auto_refresh=False, transient=bool(self.question))
            self.live.start()
        self.live.update(view, refresh=True)

    def stop(self) -> None:
        self.final = view_parts(self.table, self.grids)
        self.final_grids = dict(self.grids)
        if self.live is not None:
            self.live.stop()
            self.live = None
        self.states = {}
        self.items = []
        self.table = None
        self.grids = {}
        self.grids_said = set()


class Board:
    """Progress of a script that runs many questions one at a time (the console's tests,
    evals/run_evals.py, evals/dump_round_inputs.py), in one live view: the running question in its
    own box, its steps one line each and its page cards redrawn as pages are tried, and how many are
    done below it. When a question ends, its result box (the question, the sites, the passage picked,
    the expected answer and whether it was found, the model's answer) is printed above the live view
    and stays on screen, so the next question starts a new box below it. When the output is not a
    terminal: one line when a question starts, one when each of its page grids is done, one when it
    ends. With `grids` off, only the start and end lines and the count."""

    def __init__(self, out: Console, total: int, grids: bool = True) -> None:
        self.console = out
        self.total = total
        self.grids_on = grids
        self.done = 0
        self.failed = 0
        self.started = 0
        self.running: dict[str, dict] = {}
        self.live: Live | None = None

    def start(self, qid: str, question: str):
        """Mark `qid` running; returns the event handler to give its pipeline."""
        import time

        self.started += 1
        self.running[qid] = {"question": question, "since": time.monotonic(), "items": [], "grids": {},
                             "said": set(), "n": self.started}
        if self.console.is_terminal and self.grids_on:
            self._draw()
        else:
            self.console.print(f"[{self.started}/{self.total}] {qid} started: {question}", highlight=False,
                               markup=False, soft_wrap=True)
        return lambda kind, message: self.on_event(qid, kind, message)

    def on_event(self, qid: str, kind: str, message: str) -> None:
        state = self.running.get(qid)
        if state is None:
            return
        if kind == "checklist":
            state["items"] = json.loads(message)
        elif kind == "pages":
            grid = json.loads(message)
            state["grids"][grid["grid"]] = grid
            finished = all(c["state"] in FINAL_STATES for c in grid["cards"])
            if finished and not (self.console.is_terminal and self.grids_on) and grid["grid"] not in state["said"]:
                state["said"].add(grid["grid"])
                self.console.print(f"  {qid} {grid['grid']} pages: {grid_summary(grid['cards'])}", highlight=False,
                                   markup=False, soft_wrap=True)
        elif kind in ("warning", "error"):
            style = STYLES.get(kind, "dim")
            (self.live.console if self.live else self.console).print(f"[{style}]{qid}: {message}[/{style}]",
                                                                     highlight=False)
            return
        else:
            return
        if self.console.is_terminal and self.grids_on:
            self._draw()

    def finish(self, qid: str, line: str, ok: bool = True, row: dict | None = None) -> None:
        """`qid` ended: its result box goes above the live view, and the count moves on. With `row`
        (a row of evals/run_evals.py) the box shows what was picked and the expected answer;
        without, `line` is its result."""
        state = self.running.pop(qid, None)
        self.done += 1
        self.failed += not ok
        head = f"[{self.done}/{self.total}] {qid}: {line}"
        style = "green" if ok else "bold red"
        if self.console.is_terminal and self.grids_on:
            if state:
                import time

                seconds = int(time.monotonic() - state["since"])
                label = f"{state['n']}/{self.total} · {qid}"
                width = box_width(self.console.width)
                if row is not None:
                    from .suites import outcome

                    shown = {"question": state["question"], "seconds": seconds, **row}
                    box = result_box(shown, state["grids"], label=label, outcome=outcome(row), width=width)
                else:
                    box = line_box(state["question"], state["grids"], line, label=label, ok=ok, seconds=seconds,
                                   width=width)
            else:
                box = Text(head, style=style)
            (self.live.console if self.live else self.console).print(box)
            self._draw()
        else:
            self.console.print(head, highlight=False, markup=False, soft_wrap=True)

    def _view(self) -> Group:
        import time

        now = time.monotonic()
        width = box_width(self.console.width)
        parts: list = []
        for qid, state in self.running.items():
            parts.append(live_box(state["question"], step_lines(state["items"], state["question"]), state["grids"],
                                  label=f"{state['n']}/{self.total} · {qid}", seconds=int(now - state["since"]),
                                  width=width))
        parts.append(Text(f"{self.done} of {self.total} done" + (f", {self.failed} failed" if self.failed else "")
                          + " · Ctrl+C stops", style="dim", no_wrap=True, overflow="ellipsis"))
        return Group(*parts)

    def _draw(self) -> None:
        if self.live is None:
            self.live = Live(self._view(), console=self.console, auto_refresh=True, refresh_per_second=2,
                             transient=True, get_renderable=self._view)
            self.live.start()
        else:
            self.live.refresh()

    def close(self) -> None:
        if self.live is not None:
            self.live.stop()
            self.live = None


def quiet_model_downloads() -> None:
    """Hugging Face's own log lines (the "unauthenticated requests" warning when a model is fetched)
    would print into the middle of the live view; -v shows them."""
    import os
    import warnings

    os.environ.setdefault("HF_HUB_VERBOSITY", "error")  # read when huggingface_hub is first imported
    logging.getLogger("huggingface_hub").setLevel(logging.ERROR)  # and if it already was
    warnings.filterwarnings("ignore", message=".*(unauthenticated requests|HF_TOKEN).*")


async def _ask_user(question: str) -> str:
    console.print(f"\n[bold yellow]Before researching:[/bold yellow] {question}")
    return await asyncio.to_thread(console.input, "[yellow]Your answer (Enter to skip): [/yellow]")


async def _run_once(pipeline: ResearchPipeline, question: str, args: argparse.Namespace, conversation=None):
    progress = getattr(pipeline.on_event, "__self__", None)
    progress = progress if isinstance(progress, Progress) else None
    boxed = progress is not None and console.is_terminal
    if progress is not None:
        progress.question = question if boxed else ""
    try:
        report = await pipeline.run(question, conversation)
    except BaseException:
        if progress is not None:
            progress.stop()
            if boxed and progress.final_grids:
                console.print(question_box(question, sources_part(progress.final_grids), note="stopped", style="yellow",
                                           width=box_width(console.width)))
        raise
    if progress is not None:
        progress.stop()
    if args.json:
        print(report.model_dump_json(indent=2))
    else:
        claims = {c.id: c for c in report.claims}
        width = box_width(console.width)
        if boxed and pipeline.settings.mock_llm:  # search only: the passages picked, not the whole page
            console.print(passages_box(question, report.passages, progress.final_grids, width=width,
                                       seconds=report.stats.seconds, searches=report.stats.searches))
        else:
            terminal_md = report.markdown if pipeline.settings.mock_llm else render_markdown(
                report.question, report.draft, claims, report.findings, report.stats, collapsible=False,
                link_files=False, notices=report.notices, more_sites=report.more_sites, remarks=report.remarks,
                conflicts=report.conflicts, external=report.external,
            )
            answer = Markdown(terminal_md, hyperlinks=True)
            earlier = earlier_turns(conversation, report)
            if earlier is not None:
                console.print(earlier)
            if boxed:
                parts = [*sources_part(progress.final_grids), Text("")] if progress.final_grids else []
                stats = report.stats
                note = (f"{token_split(*stats_tokens(stats))} · "
                        f"{stats.llm_calls} model calls · {stats.seconds:.0f} s")
                console.print(question_box(question, [*parts, answer], note=note, style="green", width=width))
            else:
                console.print()
                console.print(answer)
    if args.output:
        await asyncio.to_thread(_write, args.output, report.markdown)
        console.print(f"\n[green]Saved to {args.output}[/green]")
    return report


EARLIER_SHOWN = 5  # earlier turns listed above a follow-up's answer


def earlier_turns(conversation, report) -> Text | None:
    """The conversation's earlier turns, one dim line each (question, then its answer in short),
    above a follow-up's answer; their full answers are higher up in the terminal. None for a first question."""
    turns = conversation.turns if conversation is not None else []
    if turns and turns[-1].report is report:
        turns = turns[:-1]
    if not turns:
        return None
    from .conversation import cut

    text = Text("Earlier in this conversation", style="dim bold")
    if len(turns) > EARLIER_SHOWN:
        text.append(f" ({len(turns) - EARLIER_SHOWN} more above)", style="dim")
    for n, turn in enumerate(turns[-EARLIER_SHOWN:], len(turns) - min(EARLIER_SHOWN, len(turns)) + 1):
        text.append(f"\n {n}. {cut(turn.question, 14)}", style="dim")
        text.append(f"  → {cut(turn.answer, 18)}", style="dim italic")
    return text


def _write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _ask(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="retriever",
        description="Answers where every sentence links to a verified, highlighted quote.",
        epilog="With no question: the console, where `guide` shows your settings and how to change them. "
        "Other commands: `retriever add <folder>`, `retriever folders`, `retriever config`, `retriever web`, "
        "`retriever setup`, `retriever doctor`.",
    )
    parser.add_argument("question", nargs="*", help="Question to research (omit for the console)")
    parser.add_argument("-b", "--budget", choices=["small", "standard", "large"],
                        help="How much the model may do: calls, tokens, sub-questions, rounds (search reads the same)")
    parser.add_argument("-o", "--output", help="Also save the Markdown answer to this file")
    parser.add_argument("--json", action="store_true", help="Print the full report as JSON")
    parser.add_argument(
        "-f", "--folder", action="append", default=[], metavar="PATH", help="Also search this folder or file (repeatable)"
    )
    parser.add_argument(
        "--sources",
        choices=["auto", "local", "web"],
        help="auto: your folders first, then the web; local: folders only; web: web only",
    )
    parser.add_argument("--no-clarify", action="store_true", help="Never stop to ask a clarifying question")
    parser.add_argument("-q", "--quiet", action="store_true", help="Hide progress messages")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show debug logs")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.ERROR, format="%(levelname)s %(name)s: %(message)s")
    if not args.verbose:
        quiet_model_downloads()
    from .browse import refuse

    for folder in args.folder:
        if why := refuse(normalize_folder(folder)):
            console.print(f"[red]{escape(why)}[/red]", highlight=False)
            sys.exit(2)
    # flags are this session's changes: in the console, guide marks them and save keeps them
    session = {k: v for k, v in (("budget", args.budget), ("sources", args.sources)) if v is not None}
    if args.folder:
        session["folders"] = [*load_settings().folders, *(normalize_folder(f) for f in args.folder)]

    def make_pipeline(settings) -> ResearchPipeline:
        return ResearchPipeline(
            settings,
            on_event=None if (args.quiet or args.json) else Progress(console).on_event,
            # ask only someone at a terminal: piped runs get the note at the top of the answer instead
            ask_user=None if (args.no_clarify or args.json or not sys.stdin.isatty()) else _ask_user,
        )

    if args.question:
        try:
            asyncio.run(_run_once(make_pipeline(load_settings(**session)), " ".join(args.question), args))
        except (NoModelServer, NoFolders) as exc:
            console.print(f"[red]{exc}[/red]", highlight=False)
            sys.exit(2)
        except KeyboardInterrupt:
            sys.exit(130)
        return

    held: dict = {"key": None, "pipeline": None}

    def run_question(settings, question: str, conversation=None):
        """One question in the console. The pipeline (and the model it found) is kept until a setting changes."""
        key = settings.model_dump_json()
        if held["key"] != key:
            held["key"], held["pipeline"] = key, make_pipeline(settings)
        try:
            return asyncio.run(_run_once(held["pipeline"], question, args, conversation))
        except (NoModelServer, NoFolders) as exc:
            console.print(f"[red]{exc}[/red]", highlight=False)
        except KeyboardInterrupt:
            console.print("[yellow]Stopped.[/yellow]")
        return None

    from .repl import run as run_console
    from .settings_edit import SettingError

    try:
        run_console(console, session, run_question)
    except SettingError as exc:  # a broken value in the config file or the environment
        console.print(f"[red]{exc}[/red]", highlight=False)
        sys.exit(2)


def _configured_folders() -> list[str]:
    from .browse import configured_sources

    return configured_sources()


def _folders_command(name: str, argv: list[str]) -> None:
    settings = load_settings()
    if name == "folders":
        argparse.ArgumentParser(prog="retriever folders",
                                description="List the files and folders searched before the web.").parse_args(argv)
        folders = settings.folders
        if not folders:
            console.print("No files or folders yet. Add some with [bold]retriever add[/bold] (it opens a picker) or "
                          "[bold]retriever add <path>[/bold].")
            return
        counts = LocalIndex(index_path(settings), settings).stats()
        for folder in folders:
            folder = normalize_folder(folder)
            missing = "" if Path(folder).exists() else "  [red](not found)[/red]"
            console.print(f"{folder}  [dim]{counts.get(folder, 0)} files indexed[/dim]{missing}", highlight=False)
        console.print(f"[dim]Index: {index_path(settings)}[/dim]", highlight=False)
        return

    from .browse import add_sources, pick, remove_sources
    from .menu import can_open

    parser = argparse.ArgumentParser(
        prog=f"retriever {name}", description="Add files or folders to search before the web; with no path, a "
        "picker opens to walk this computer's folders." if name == "add" else "Stop searching these files or folders.")
    parser.add_argument("path", nargs="*" if name == "add" else "+")
    targets = parser.parse_args(argv).path
    if name == "add":
        if not targets:
            if not can_open():
                console.print("[red]The picker needs a terminal. Name the files or folders: retriever add PATH ...[/red]",
                              highlight=False)
                sys.exit(2)
            targets = pick(console, _configured_folders())
            if not targets:
                console.print("Nothing added.")
                return
        if not add_sources(console, targets, settings):
            sys.exit(2)
    else:
        for line in remove_sources(targets, settings):
            console.print(escape(line), highlight=False)


def _config_command(argv: list[str]) -> None:
    """`retriever config`: list the settings, or show, set or remove one in the user config file."""
    from . import settings_edit as edit
    from .repl import Repl, check_known

    parser = argparse.ArgumentParser(
        prog="retriever config", description="List, show or change settings in the user config file.",
        epilog="Examples: `retriever config set web_scraping off`, `retriever config get ddgs_backends`, "
        "`retriever config set ddgs_backends yandex,bing`, `retriever config unset web_scraping`.")
    parser.add_argument("action", nargs="?", default="list", choices=CONFIG_ACTIONS)
    parser.add_argument("name", nargs="?", help="A setting (for list: only those whose name holds it)")
    parser.add_argument("value", nargs="*", help="The new value (a list: a,b or JSON; a switch: on or off)")
    args = parser.parse_args(argv)
    try:
        repl = Repl(console)
        if args.action == "list":
            repl.cmd_settings([args.name] if args.name else [])
        elif args.action == "path":
            repl.cmd_config([])
        elif not args.name:
            raise edit.SettingError(f"Usage: retriever config {args.action} NAME" + (" VALUE" if args.action == "set" else ""))
        elif args.action == "get":
            repl.cmd_show([args.name])
        elif args.action == "unset":
            repl.cmd_unset([args.name])
        else:
            if not args.value:
                raise edit.SettingError("Usage: retriever config set NAME VALUE")
            name = edit.check_name(args.name)
            value = edit.parse_value(name, " ".join(args.value))
            check_known(name, value)
            edit.build({name: value})  # checked before it is written
            path = edit.save({name: value})
            console.print(f"[green]{name} = {escape(edit.show(name, value))}[/green]  [dim](saved to {escape(str(path))})[/dim]",
                          highlight=False)
            if where := edit.overridden(name):
                console.print(f"[yellow]{where} is set too and wins over the config file.[/yellow]", highlight=False)
    except edit.SettingError as exc:
        console.print(f"[red]{exc}[/red]", highlight=False)
        sys.exit(2)


def is_command(argv: list[str]) -> bool:
    """`retriever setup` is a command; `retriever setup a vpn on linux?` is a question. Likewise
    `retriever add ~/notes` is a command only when every argument is a file or folder; `retriever add`
    alone opens the picker."""
    if not argv:
        return False
    if argv[0] == "config" and len(argv) > 1 and argv[1] in CONFIG_ACTIONS:
        return True  # `retriever config set ...`; a question rarely starts with "config get"
    if argv[0] in COMMANDS:
        return len(argv) == 1 or argv[1].startswith("-")
    if argv == ["add"]:
        return True
    if argv[0] in FOLDER_COMMANDS and len(argv) > 1:
        targets = argv[1:]
        if argv[0] == "remove":
            known = {normalize_folder(f) for f in _configured_folders()}
            return all(Path(t).expanduser().exists() or normalize_folder(t) in known for t in targets)
        return all(Path(t).expanduser().exists() for t in targets)
    return False


def _command(name: str, argv: list[str]) -> None:
    if name in ("add", "remove", "folders"):
        _folders_command(name, argv)
    elif name == "config":
        _config_command(argv)
    elif name == "web":
        parser = argparse.ArgumentParser(prog="retriever web", description="Open the local web interface.")
        parser.add_argument("--port", type=int, default=8765)
        parser.add_argument("--no-open", action="store_true", help="Do not open a browser tab")
        args = parser.parse_args(argv)
        from .web import serve

        serve(port=args.port, open_browser=not args.no_open)
    elif name == "setup":
        argparse.ArgumentParser(prog="retriever setup", description="Choose a model and search options.").parse_args(argv)
        from .wizard import run_setup

        run_setup()
    elif name == "doctor":
        argparse.ArgumentParser(prog="retriever doctor", description="Check that everything works.").parse_args(argv)
        from .doctor import print_checks, run_checks

        ok = print_checks(asyncio.run(run_checks(load_settings())))
        sys.exit(0 if ok else 1)


def main(argv: list[str] | None = None) -> None:
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argv = list(sys.argv[1:] if argv is None else argv)
    if is_command(argv):
        _command(argv[0], argv[1:])
    else:
        _ask(argv)


if __name__ == "__main__":
    main()
