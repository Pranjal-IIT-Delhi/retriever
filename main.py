import argparse
import json
import sys
from datetime import datetime

# Ensure UTF-8 output encoding on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from llm import telemetry
from models import BifurcationQuestion
from pipeline import ResearchPipeline

console = Console()


def display_ledger_pad(pad_lines: list[str]):
    table = Table(title="Research Agent Task Ledger Pad", border_style="cyan", show_lines=True)
    table.add_column("Task ID", style="bold yellow", width=10)
    table.add_column("Question", style="cyan")
    table.add_column("Summary / Finding", style="green")
    table.add_column("Src", justify="right", width=6)
    table.add_column("Conf", style="magenta", width=8)
    table.add_column("Caveat", style="dim", width=25)

    for line in pad_lines:
        parts = [p.strip() for p in line.split("|")]
        tid = parts[0] if len(parts) > 0 else ""
        q = parts[1].removeprefix("Q:").strip() if len(parts) > 1 else ""
        a = parts[2].removeprefix("A:").strip() if len(parts) > 2 else ""
        src = parts[3].removeprefix("src:").strip() if len(parts) > 3 else "0"
        conf = parts[4].removeprefix("conf:").strip() if len(parts) > 5 else (parts[4].removeprefix("conf:").strip() if len(parts) > 4 else "")
        caveat = parts[5].removeprefix("caveat:").strip() if len(parts) > 5 else ""

        table.add_row(tid, q, a, src, conf, caveat)

    console.print(table)


def prompt_user_bifurcations(bifurcations: list[BifurcationQuestion]) -> dict[str, str]:
    if not bifurcations:
        return {}

    decisions: dict[str, str] = {}
    console.print("\n")
    console.print(Panel(
        "[bold yellow]Task 0 Scout Identified Critical Architectural Bifurcations[/bold yellow]\n"
        "[dim]Please resolve the key design forks below before decomposition proceeds.[/dim]",
        border_style="yellow"
    ))

    is_interactive = sys.stdin.isatty()

    for idx, b in enumerate(bifurcations, 1):
        console.print(f"\n[bold cyan]Fork {idx}/{len(bifurcations)}: [{b.id}] {b.question}[/bold cyan]")
        console.print(f"[dim]Rationale: {b.rationale}[/dim]")
        
        for o_idx, opt in enumerate(b.options, 1):
            is_rec = (opt.strip().lower() == b.recommended.strip().lower())
            rec_tag = " [bold green](Recommended)[/bold green]" if is_rec else ""
            console.print(f"  [white][{o_idx}][/white] {opt}{rec_tag}")

        if not is_interactive:
            console.print(f"[dim]Non-interactive environment detected. Auto-selecting recommended: '{b.recommended}'[/dim]")
            decisions[b.id] = b.recommended
            continue

        while True:
            try:
                choice = console.input(f"\n[yellow]Select option [1-{len(b.options)}] (Press Enter for recommended): [/yellow]").strip()
            except (KeyboardInterrupt, EOFError):
                console.print(f"[dim]Defaulting to recommended: {b.recommended}[/dim]")
                decisions[b.id] = b.recommended
                break

            if not choice:
                decisions[b.id] = b.recommended
                console.print(f"[green]Selected:[/green] {b.recommended}")
                break

            if choice.isdigit():
                val = int(choice)
                if 1 <= val <= len(b.options):
                    chosen_opt = b.options[val - 1]
                    decisions[b.id] = chosen_opt
                    console.print(f"[green]Selected:[/green] {chosen_opt}")
                    break

            # User typed custom text or matched option substring
            matches = [opt for opt in b.options if choice.lower() in opt.lower()]
            if matches:
                decisions[b.id] = matches[0]
                console.print(f"[green]Selected:[/green] {matches[0]}")
                break
            else:
                decisions[b.id] = choice
                console.print(f"[green]Custom input accepted:[/green] {choice}")
                break

    console.print("\n[bold green]✔ All architectural forks aligned. Proceeding to domain decomposition...[/bold green]\n")
    return decisions


def main():
    parser = argparse.ArgumentParser(description="Retrieval-First Research Agent")
    parser.add_argument("goal", nargs="?", default="", help="The analytical research question or goal")
    parser.add_argument("--out", "-o", default="", help="Path to save markdown report")
    parser.add_argument("--read-full", action="store_true", help="Read full pages (capped at 5k tokens) instead of targeted snippets (capped at 2k tokens)")
    args = parser.parse_args()

    goal = args.goal.strip()
    if not goal:
        console.print(Panel("[bold cyan]Retrieval-First Research Agent[/bold cyan]\nDeterministic analytical pipeline using small-footprint models.", border_style="cyan"))
        try:
            goal = console.input("[bold yellow]Enter your research question / goal:[/bold yellow] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Aborted by user.[/dim]")
            sys.exit(0)

    if not goal:
        console.print("[red]No goal provided. Exiting.[/red]")
        sys.exit(1)

    console.print(f"\n[bold green]Initializing research for goal:[/bold green] {goal}\n")

    def progress_callback(msg: str):
        if msg.startswith("[PAD UPDATED]"):
            console.print(f"[bold green]✔[/bold green] {msg}")
        elif "Starting task" in msg:
            console.print(f"[bold cyan]▶[/bold cyan] {msg}")
        elif "Planner:" in msg or "Synthesizer:" in msg or "[Router]" in msg or "[Fast-Path]" in msg:
            console.print(f"[bold magenta]★[/bold magenta] {msg}")
        else:
            console.print(f"[dim]{msg}[/dim]")

    pipeline = ResearchPipeline(
        on_progress=progress_callback,
        read_full=args.read_full,
        on_bifurcations=prompt_user_bifurcations,
    )

    try:
        report = pipeline.run(goal)
    except Exception as e:
        console.print(f"\n[bold red]Pipeline Error:[/bold red] {e}")
        console.print_exception()
        sys.exit(1)

    console.print("\n")
    display_ledger_pad(pipeline.pad)

    console.print("\n")
    console.print(Panel(Markdown(report), title="[bold green]Final Research Synthesis Report[/bold green]", border_style="green"))

    # Display telemetry
    console.print(f"\n[dim]Telemetry: {telemetry.total_tasks_run} tasks executed, {telemetry.total_llm_calls} LLM calls, {telemetry.total_prompt_tokens + telemetry.total_completion_tokens} total tokens.[/dim]")

    # Save to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = args.out or f"report_{timestamp}.md"
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            if not report.strip().startswith("# Research Report"):
                f.write(f"# Research Report: {goal}\n\n")
            f.write(report)
            f.write("\n")
        console.print(f"\n[green]Report and records saved to:[/green] {out_path}")
    except Exception as e:
        console.print(f"[yellow]Could not write report to file: {e}[/yellow]")


if __name__ == "__main__":
    main()
