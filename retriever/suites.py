"""The question sets in evals/, run from the console (`test`), and one report for every run.

    test                 the sets, with how many questions each holds
    test simpleqa        run one set: the live board (each question's steps and page grid, 5 cards
                         a row), then the report
    test simpleqa 5      its first 5 questions
    test simpleqa 5 random   5 questions picked at random from the set
    test resume          go on with the newest run that did not finish

A run that stops early (Ctrl+C, a closed window, or the model provider's limit used up) can be
continued: beside its results a small `.unfinished` file keeps which questions were picked and the
settings they ran with. Continuing runs the questions that are missing or failed, with those same
settings, into the same results file; the file goes away once every question has a result.

Each question is run and measured by evals/run_evals.py (the same code as
`uv run python evals/run_evals.py`), with the console's settings as they are now, so `mock_llm on`
runs a set search-only and `budget small` a cheaper run. Results are saved to
evals/results/<set>-<time>.json after every question.

Every run, whatever its set, ends in the same report: each question gets exactly one outcome,
counted in the same rows in the same order (OUTCOMES, or SEARCH_OUTCOMES for a search-only run),
then the averages per question, then each search engine over the whole run (engine_table): how often
it was asked, answered, came back empty or failed, and why it failed. A question's own box never
shows these, nor its speed line: both stay in the results file. A set with no expected answers (the held-out set) counts its
answers as "not graded"; a question with no true answer (the unanswerable set) is correct when the
answer says so.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import json
import os
import random
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any

from rich.console import Console, Group
from rich.table import Table
from rich.text import Text

from . import checks
from .boxes import row_tokens, token_split

# One outcome per question: (name, mark, style, what it means).
OUTCOMES = [
    ("correct", "✓", "green", "the answer states the expected value (or says no answer, when none exists)"),
    ("incorrect", "✗", "red", "the answer states something else"),
    ("needs review", "?", "yellow", "graded incorrect by code; a person decides"),
    ("no answer", "–", "yellow", "no direct reply"),
    ("not graded", "·", "", "answered, but the set has no expected value"),
    ("failed", "!", "bold red", "the run broke (model, search or page reading)"),
]
SEARCH_OUTCOMES = [
    ("found", "✓", "green", "a passage states the expected value"),
    ("not found", "✗", "red", "passages were found, none states it"),
    ("no passages", "–", "yellow", "nothing relevant was found"),
    ("not graded", "·", "", "passages found, but the set has no expected value"),
    ("failed", "!", "bold red", "the run broke (search or page reading)"),
]

ABOUT = {
    "questions": "web questions with expected answers",
    "simpleqa": "short facts from SimpleQA",
    "frames": "multi-hop questions from FRAMES",
    "verified": "141 web questions, answers checked against their sources",
    "older48": "the older 48: web questions and SimpleQA facts",
    "mode_comparison": "the plan-against-rounds comparison set",
    "folder": "a made-up company's files, and the web",
    "unanswerable": "no true answer: the right reply says so",
}
# Files in evals/ that hold questions but are not tests: heldout is the 141 verified questions with
# their answers taken out, the input evals/dump_round_inputs.py sends; listed, it was picked for the
# verified set and graded nothing (2026-12-19).
HIDDEN_SETS = {"heldout"}
FOLDERS = {"folder": "folder"}  # a set whose questions read a folder of evals/ before the web
FIRST, RANDOM = "the first ones", "random"  # which questions a run takes when it does not take all
# What a continued run keeps from the run it continues, so that one report never mixes two setups.
# Keys are never written: they are read from the settings again.
RUN_SETTINGS = ("llm_model", "mock_llm", "mode", "budget", "sources", "cross_check", "model_fallback",
                "search_providers", "searxng_engines", "paid_search", "web_scraping")


def evals_dir() -> Path | None:
    """The evals folder: RETRIEVER_EVALS_DIR, ./evals, or the one beside the package (a checkout)."""
    candidates = [os.environ.get("RETRIEVER_EVALS_DIR", ""), Path.cwd() / "evals",
                  Path(__file__).resolve().parents[1] / "evals"]
    for c in candidates:
        if c and (Path(c) / "run_evals.py").is_file():
            return Path(c)
    return None


def set_name(path: Path) -> str:
    return path.stem.removesuffix("_questions").removesuffix("_sample")


def question_sets(folder: Path | None = None) -> dict[str, Path]:
    """name -> file, for every JSONL file in evals/ whose lines are questions (an id and a question)."""
    folder = folder or evals_dir()
    if folder is None:
        return {}
    sets = {}
    for path in sorted(folder.glob("*.jsonl")):
        try:
            first = next(line for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
            row = json.loads(first)
        except (StopIteration, ValueError, OSError):
            continue
        if isinstance(row, dict) and "id" in row and "question" in row and set_name(path) not in HIDDEN_SETS:
            sets[set_name(path)] = path
    return sets


def count_questions(path: Path) -> int:
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def sets_table(sets: dict[str, Path]) -> Table:
    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold", no_wrap=True)
    table.add_column(justify="right", no_wrap=True)
    table.add_column(style="dim")
    for name, path in sets.items():
        table.add_row(name, str(count_questions(path)), ABOUT.get(name, ""))
    return table


# --- one report for every run -------------------------------------------------------------------


def outcome(row: dict) -> str:
    """The one outcome of a question's row (a row of evals/run_evals.py)."""
    if "error" in row:
        return "failed"
    if row.get("search_only"):
        if not row.get("passages"):
            return "no passages"
        if row.get("found") is None:
            return "not graded"
        return "found" if row["found"] else "not found"
    if row.get("correct") is True:
        return "correct"
    if row.get("needs_review"):
        return "needs review"
    if not row.get("answered") or row.get("grade") == "not_attempted":
        return "no answer"
    if row.get("correct") is False:
        return "incorrect"
    return "not graded"


def outcome_counts(rows: list[dict]) -> dict[str, int]:
    """Every outcome of the run's kind, in order, zeros included, so every report has the same rows."""
    names = [o[0] for o in (SEARCH_OUTCOMES if any(r.get("search_only") for r in rows) else OUTCOMES)]
    counts = dict.fromkeys(names, 0)
    for row in rows:
        counts[outcome(row)] = counts.get(outcome(row), 0) + 1
    return counts


def _avg(rows: list[dict], key: str) -> float | None:
    values = [r[key] for r in rows if isinstance(r.get(key), (int, float)) and not isinstance(r.get(key), bool)]
    return sum(values) / len(values) if values else None


def _token_totals(rows: list[dict]) -> tuple[int, int, int, int, int] | None:
    """token_split's four numbers summed over the rows that count them, and how many rows that is."""
    counted = [t for r in rows if (t := row_tokens(r)) is not None]
    if not counted:
        return None
    return (*(sum(t[i] for t in counted) for i in range(4)), len(counted))


def totals_line(rows: list[dict]) -> str:
    """The whole run's tokens, input and output apart, for its cost."""
    t = _token_totals([r for r in rows if "error" not in r])
    if t is None or any(r.get("search_only") for r in rows):
        return ""
    return f"total: {token_split(*t[:4])} ({t[4]} question{'s' * (t[4] != 1)}, every model call)"


def averages_line(rows: list[dict]) -> str:
    """Per question: time, then tokens and model calls (or pages and passages for a search-only run)."""
    done = [r for r in rows if "error" not in r]
    parts = []
    if (s := _avg(done, "seconds")) is not None:
        parts.append(f"{s:.0f} s")
    if any(r.get("search_only") for r in rows):
        if (p := _avg(done, "pages_read")) is not None:
            parts.append(f"{p:.1f} pages read")
        if (p := _avg(done, "passages")) is not None:
            parts.append(f"{p:.1f} passages")
        parts.append("0 model calls")
    else:
        if (t := _token_totals(done)) is not None:
            parts.append(token_split(*(v / t[4] for v in t[:4])))
        elif (t := _avg(done, "tokens")) is not None:
            parts.append(f"{t:,.0f} tokens")
        if (c := _avg(done, "llm_calls")) is not None:
            parts.append(f"{c:.1f} model calls")
    return "per question: " + " · ".join(parts) if parts else ""


def engine_counts(rows: list[dict]) -> dict[str, dict]:
    """Each search engine over the run, from the rows' timings: searches, answered, empty, and the
    failures by reason. A free engine is counted on its own (the search_engine steps); the ddgs
    search that merges them is not counted again. Failures of one kind (one error type) count
    together: messages that differ only in a number ("a pause of 23s", "of 17s") are one reason."""
    counts: dict[str, dict] = {}
    kinds: dict[str, dict[str, Counter]] = {}
    for row in rows:
        for t in row.get("timings") or []:
            if t.get("step") == "search_engine":
                name = t.get("engine") or "ddgs"
            elif t.get("step") == "search" and t.get("provider") != "ddgs":
                name = t.get("provider") or "search"
            else:
                continue
            c = counts.setdefault(name, {"searches": 0, "results": 0, "empty": 0, "failed": Counter()})
            c["searches"] += 1
            if t.get("outcome") in ("results", "empty"):
                c[t["outcome"]] += 1
            else:
                kind = str(t.get("outcome") or "failed")
                kinds.setdefault(name, {}).setdefault(kind, Counter())[_message(name, t)] += 1
    for name, by_kind in kinds.items():
        for kind, messages in by_kind.items():
            counts[name]["failed"][_reason(kind, messages)] += sum(messages.values())
    return counts


def _message(name: str, timing: dict) -> str:
    """A failed search's error, without the engine's name in front ("brave: HTTP 429" → "HTTP 429")."""
    error = " ".join(str(timing.get("error") or "").split())
    if error.lower().startswith(f"{name.lower()}:"):
        error = error[len(name) + 1:].strip()
    return error


def _reason(kind: str, messages: Counter) -> str:
    """One label for failures of one kind: their message when they share one, else the words their
    messages start with, then "…"; the error type when they share none."""
    texts = [m for m in messages if m]
    if len(texts) == 1 and len(messages) == 1:
        label = texts[0]
    else:
        common = os.path.commonprefix(texts) if texts else ""
        common = common[:common.rfind(" ") + 1].strip() if " " in common else ""
        label = f"{common} …" if common else kind
    return label if len(label) <= REASON_CHARS else label[:REASON_CHARS - 1] + "…"


REASON_CHARS = 48
REASONS_SHOWN = 2  # the commonest reasons an engine failed; the rest are counted as "other"


def engine_table(rows: list[dict]) -> Table | None:
    """One line per search engine over the whole run: searches, answered, empty, failed and why."""
    counts = engine_counts(rows)
    if not counts:
        return None
    table = Table.grid(padding=(0, 2))
    for justify in ("left", "right", "right", "right", "right"):
        table.add_column(justify=justify, no_wrap=True)
    table.add_column(ratio=1, overflow="fold")  # the reasons wrap: the counts stay whole in a narrow console
    for name, c in sorted(counts.items(), key=lambda kv: (-kv[1]["searches"], kv[0])):
        failed = sum(c["failed"].values())
        reasons = [f"{why} ×{k}" for why, k in c["failed"].most_common(REASONS_SHOWN)]
        if other := failed - sum(k for _, k in c["failed"].most_common(REASONS_SHOWN)):
            reasons.append(f"other ×{other}")
        table.add_row(Text(name, style="red" if failed else ""), Text(f"{c['searches']} searches", style="dim"),
                      Text(f"{c['results']} answered", style="green" if c["results"] else "dim"),
                      Text(f"{c['empty']} empty", style="yellow" if c["empty"] else "dim"),
                      Text(f"{failed} failed", style="red" if failed else "dim"),
                      Text(", ".join(reasons), style="red"))
    return table


def report_view(rows: list[dict], *, title: str, total: int | None = None, saved: Path | None = None) -> Group:
    """The report: a heading, one row per outcome (always the same rows), the averages, the file."""
    search = any(r.get("search_only") for r in rows)
    counts = outcome_counts(rows)
    n = len(rows)
    head = f"{title} · {n} question{'s' * (n != 1)}"
    if total is not None and total != n:
        head += f" of {total} (stopped)"
    table = Table.grid(padding=(0, 2))
    for justify in ("left", "left", "right", "right", "left"):
        table.add_column(justify=justify, no_wrap=justify != "left" or None)
    for name, mark, style, meaning in (SEARCH_OUTCOMES if search else OUTCOMES):
        k = counts.get(name, 0)
        row_style = style if k else "dim"
        share = f"{100 * k / n:.0f}%" if n else ""
        table.add_row(Text(mark, style=row_style), Text(name, style=row_style), Text(str(k), style=row_style),
                      Text(share, style="dim"), Text(meaning, style="dim"))
    parts: list = [Text(head, style="bold cyan"), table]
    if line := averages_line(rows):
        parts.append(Text(line, style="dim"))
    if (engines := engine_table(rows)) is not None:
        parts += [Text("search engines, over the whole run:", style="dim"), engines]
    if line := totals_line(rows):
        parts.append(Text(line, style="dim"))
    if saved is not None:
        parts.append(Text(f"saved to {saved}", style="dim"))
        if counts.get("needs review"):
            parts.append(Text(f"to decide: {saved.with_suffix('.review.jsonl')}", style="yellow"))
    return Group(*parts)


def run_title(name: str, settings) -> str:
    if settings.mock_llm:
        return f"{name} · search only (mock_llm)"
    return f"{name} · {settings.mode} mode · budget {settings.budget} · {settings.llm_model or 'model'}"


# --- running a set ------------------------------------------------------------------------------


def load_runner(folder: Path) -> ModuleType:
    """evals/run_evals.py as a module (it is a script, not part of the package)."""
    if "run_evals" in sys.modules and Path(sys.modules["run_evals"].__file__ or "").parent == folder:
        return sys.modules["run_evals"]
    spec = importlib.util.spec_from_file_location("run_evals", folder / "run_evals.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["run_evals"] = module
    spec.loader.exec_module(module)
    return module


@dataclass
class Run:
    """One run of a set: the questions it took, and where its results go. While it has questions left
    it is also a file beside the results (`unfinished_file`), which `unfinished_runs` reads back."""

    name: str
    ids: list[str]
    which: str
    out_file: Path
    settings: dict[str, Any] = field(default_factory=dict)
    done: int = 0  # questions with a result, when it was read back
    total: int = 0  # questions in the set, and
    when: str = ""  # when it last ran, both read back too

    @property
    def label(self) -> str:
        return run_label(self.name, len(self.ids), self.which, self.total)

    @property
    def unfinished_file(self) -> Path:
        return self.out_file.with_suffix(".unfinished")

    def keep(self) -> None:
        data = {"set": self.name, "which": self.which, "ids": self.ids, "settings": self.settings}
        self.unfinished_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def forget(self) -> None:
        """Do not offer it again; its results stay."""
        self.unfinished_file.unlink(missing_ok=True)


def run_label(name: str, count: int, which: str, total: int) -> str:
    """What the menu calls a run: first5_simpleqa, random10_verified, all20_simpleqa."""
    return f"{'all' if count >= total > 0 else 'random' if which == RANDOM else 'first'}{count}_{name}"


def pick_items(items: list[dict], limit: int | None, which: str = FIRST) -> list[dict]:
    if not limit or limit >= len(items):
        return items
    return random.sample(items, limit) if which == RANDOM else items[:limit]


def finished_rows(out_file: Path) -> list[dict]:
    """The results a run has so far, without the questions that failed: those are run again."""
    try:
        rows = json.loads(out_file.read_text(encoding="utf-8")).get("rows", [])
    except (OSError, ValueError, AttributeError):
        return []
    return [r for r in rows if "error" not in r]


def unfinished_runs(folder: Path | None = None) -> list[Run]:
    """The runs that stopped before every question had a result, the newest first."""
    folder = folder or evals_dir()
    if folder is None:
        return []
    sets, runs = question_sets(folder), []
    for path in (folder / "results").glob("*.unfinished"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            run = Run(data["set"], data["ids"], data["which"], path.with_suffix(".json"), data["settings"])
            started = path.stat().st_mtime
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if run.name in sets:
            run.done = len({r.get("id") for r in finished_rows(run.out_file)} & set(run.ids))
            run.total = count_questions(sets[run.name])
            run.when = time.strftime("%d %b %H:%M", time.localtime(started))
            runs.append((started, run))
    return [run for _, run in sorted(runs, key=lambda pair: pair[0], reverse=True)]


def limit_reached(row: dict) -> bool:
    """The question failed because the model provider's limit is used up: the next ones would too."""
    from .llm import LIMIT_REACHED

    return LIMIT_REACHED in str(row.get("error") or "")


async def run_items(runner: ModuleType, items: list[dict], settings, out: Console, out_file: Path,
                    rows: list[dict]) -> bool:
    """Run each question with the live board, saving the results after each; `rows` fills as they end.
    False when it stopped because the model provider's limit is used up."""
    from .cli import Board

    if not settings.mock_llm:
        from .endpoint import resolve_endpoint

        endpoint = await resolve_endpoint(settings)  # one model for every question
        settings.llm_base_url, settings.llm_model, settings.llm_api_key = endpoint.base_url, endpoint.model, endpoint.api_key
    board = Board(out, len(items))
    try:
        for item in items:
            row = await runner.evaluate(item, settings, board.start(item["id"], item["question"]))
            stop = limit_reached(row)
            if not stop:  # a question the limit cut off has no result: it is run when the run continues
                rows.append(row)
                runner.save(out_file, rows, settings)
            board.finish(item["id"], runner.result_line(row), ok="error" not in row, row=row)
            if stop:
                return False
    finally:
        board.close()
    return True


def _load(name: str) -> tuple[Path, ModuleType, list[dict]]:
    folder = evals_dir()
    sets = question_sets(folder)
    if folder is None or name not in sets:
        raise KeyError(name)
    runner = load_runner(folder)
    items = runner.load_items(sets[name])
    for item in items:
        if name in FOLDERS:
            item.setdefault("folder", FOLDERS[name])
    return folder, runner, items


def run_set(out: Console, settings, name: str, limit: int | None = None, which: str = FIRST) -> list[dict[str, Any]]:
    """Run a set, or `limit` of its questions (the first ones, or picked at random), with the live
    board, then print the report. Ctrl+C stops it and reports what ended."""
    folder, runner, items = _load(name)
    items = pick_items(items, limit, which)
    results = folder / "results"
    results.mkdir(exist_ok=True)
    run = Run(name, [i["id"] for i in items], which, results / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}.json",
              {key: getattr(settings, key) for key in RUN_SETTINGS})
    return _run(out, settings, run, runner, items, [])


def continue_run(out: Console, settings, run: Run) -> list[dict[str, Any]]:
    """Run the questions `run` has no result for, into the same results file, then print the report
    over all of them. `settings` are the console's with run.settings on top (repl.continue_run)."""
    _, runner, items = _load(run.name)
    by_id = {item["id"]: item for item in items}
    return _run(out, settings, run, runner, [by_id[i] for i in run.ids if i in by_id], finished_rows(run.out_file))


def _run(out: Console, settings, run: Run, runner: ModuleType, items: list[dict], rows: list[dict]) -> list[dict]:
    settings = settings.model_copy()
    done = {r.get("id") for r in rows}
    run.keep()
    try:
        with checks.question_set() if settings.engine_check == "solve" else contextlib.nullcontext():
            ended = asyncio.run(run_items(runner, [i for i in items if i["id"] not in done], settings, out,
                                          run.out_file, rows))
        if not ended:
            out.print("[yellow]The model provider's limit is used up for now.[/yellow]")
    except KeyboardInterrupt:
        out.print("[yellow]Stopped.[/yellow]")
    left = len({i["id"] for i in items} - {r.get("id") for r in rows if "error" not in r})
    if not left:
        run.forget()
    out.print()
    out.print(report_view(rows, title=run_title(run.name, settings), total=len(items),
                          saved=run.out_file if rows else None))
    if left:
        out.print(f"[yellow]{left} of {len(items)} questions left.[/yellow] To go on, now or another day: press Enter, "
                  "open Tests and pick resume (or type test resume).")
    return rows


def no_sets_line() -> str:
    return ("No question sets here: they are in the evals folder of retriever's source. Run retriever from "
            "that checkout, or set RETRIEVER_EVALS_DIR to its evals folder.")


__all__ = ["FIRST", "OUTCOMES", "RANDOM", "SEARCH_OUTCOMES", "Run", "continue_run", "engine_counts", "engine_table", "evals_dir",
           "outcome", "outcome_counts", "question_sets", "report_view", "run_set", "sets_table", "unfinished_runs"]
