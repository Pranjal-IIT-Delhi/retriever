"""Command line.

    retriever "your question"          research and print the answer
    retriever                          interactive mode
    retriever web                      open the local web interface
    retriever setup                    choose a model and search options
    retriever doctor                   check that everything works
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from rich.console import Console
from rich.markdown import Markdown

from .config import load_settings
from .endpoint import NoModelServer
from .pipeline import ResearchPipeline
from .render import render_markdown

console = Console()
COMMANDS = ("web", "setup", "doctor")


def _on_event(kind: str, message: str) -> None:
    style = {"stage": "bold cyan", "plan": "cyan", "error": "bold red", "warning": "yellow"}.get(kind, "dim")
    console.print(f"[{style}]{message}[/{style}]", highlight=False)


async def _ask_user(question: str) -> str:
    console.print(f"\n[bold yellow]Before researching:[/bold yellow] {question}")
    return await asyncio.to_thread(console.input, "[yellow]Your answer (Enter to skip): [/yellow]")


async def _run_once(pipeline: ResearchPipeline, question: str, args: argparse.Namespace) -> None:
    report = await pipeline.run(question)
    if args.json:
        print(report.model_dump_json(indent=2))
    else:
        claims = {c.id: c for c in report.claims}
        terminal_md = render_markdown(report.question, report.draft, claims, report.findings, report.stats, collapsible=False)
        console.print()
        console.print(Markdown(terminal_md, hyperlinks=True))
    if args.output:
        await asyncio.to_thread(_write, args.output, report.markdown)
        console.print(f"\n[green]Saved to {args.output}[/green]")


def _write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _ask(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="retriever",
        description="Answers where every sentence links to a verified, highlighted quote.",
        epilog="Other commands: `retriever web`, `retriever setup`, `retriever doctor`.",
    )
    parser.add_argument("question", nargs="*", help="Question to research (omit for interactive mode)")
    parser.add_argument("-d", "--depth", choices=["quick", "standard", "thorough"], help="How much research to do")
    parser.add_argument("-o", "--output", help="Also save the Markdown answer to this file")
    parser.add_argument("--json", action="store_true", help="Print the full report as JSON")
    parser.add_argument("--no-clarify", action="store_true", help="Never stop to ask a clarifying question")
    parser.add_argument("-q", "--quiet", action="store_true", help="Hide progress messages")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show debug logs")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.ERROR, format="%(levelname)s %(name)s: %(message)s")
    pipeline = ResearchPipeline(
        load_settings(depth=args.depth),
        on_event=None if (args.quiet or args.json) else _on_event,
        ask_user=None if (args.no_clarify or args.json) else _ask_user,
    )
    try:
        if args.question:
            asyncio.run(_run_once(pipeline, " ".join(args.question), args))
            return
        console.print("[bold]retriever[/bold]: ask a question (Ctrl+C to quit)")
        while True:
            try:
                question = console.input("\n[bold green]> [/bold green]").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if question:
                asyncio.run(_run_once(pipeline, question, args))
    except NoModelServer as exc:
        console.print(f"[red]{exc}[/red]", highlight=False)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit(130)


def _command(name: str, argv: list[str]) -> None:
    if name == "web":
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
    # `retriever setup` is a command; `retriever setup a vpn on linux?` is a question.
    if argv and argv[0] in COMMANDS and (len(argv) == 1 or argv[1].startswith("-")):
        _command(argv[0], argv[1:])
    else:
        _ask(argv)


if __name__ == "__main__":
    main()
