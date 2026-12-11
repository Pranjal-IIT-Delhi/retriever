"""Command-line interface: `retriever "your question"` or `retriever` for interactive mode."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from rich.console import Console
from rich.markdown import Markdown

from .config import load_settings
from .pipeline import ResearchPipeline
from .render import render_markdown

console = Console()


def _on_event(kind: str, message: str) -> None:
    style = {"stage": "bold cyan", "plan": "cyan", "error": "bold red"}.get(kind, "dim")
    console.print(f"[{style}]{message}[/{style}]", highlight=False)


async def _ask_user(question: str) -> str:
    console.print(f"\n[bold yellow]Before researching:[/bold yellow] {question}")
    return await asyncio.to_thread(console.input, "[yellow]Your answer (Enter to skip): [/yellow]")


async def _run_once(pipeline: ResearchPipeline, question: str, args: argparse.Namespace) -> None:
    report = await pipeline.run(question)
    if args.json:
        print(report.model_dump_json(indent=2))
    else:
        terminal_md = render_markdown(
            report.question, report.draft, {c.id: c for c in report.claims}, report.findings, report.stats, collapsible=False
        )
        console.print()
        console.print(Markdown(terminal_md, hyperlinks=True))
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(report.markdown)
        console.print(f"\n[green]Saved to {args.output}[/green]")


def main(argv: list[str] | None = None) -> None:
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(prog="retriever", description="Answers backed by verified, highlighted quotes.")
    parser.add_argument("question", nargs="*", help="Question to research (omit for interactive mode)")
    parser.add_argument("-o", "--output", help="Write the Markdown answer to this file")
    parser.add_argument("--json", action="store_true", help="Print the full report as JSON")
    parser.add_argument("--no-clarify", action="store_true", help="Never stop to ask a clarifying question")
    parser.add_argument("-q", "--quiet", action="store_true", help="Hide progress messages")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show debug logs")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    settings = load_settings()
    pipeline = ResearchPipeline(
        settings,
        on_event=None if (args.quiet or args.json) else _on_event,
        ask_user=None if (args.no_clarify or args.json) else _ask_user,
    )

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


if __name__ == "__main__":
    main()
