"""Measure answer quality on a fixed question set.

Usage:
    uv run python evals/run_evals.py                      # all questions
    uv run python evals/run_evals.py --only fact-eiffel   # one question
    uv run python evals/run_evals.py --limit 5 --budget small
    uv run python evals/run_evals.py --resume evals/results/20261211-101500.json

On a provider with a small rate limit (for example 8,000 tokens per minute), run one model call
at a time and a few questions first:
    uv run python evals/run_evals.py --limit 5 --budget small --llm-concurrency 1

Your-files questions (a made-up company in evals/folder, plus questions that also need the web):
    uv run python evals/run_evals.py --questions evals/folder_questions.jsonl --folder evals/folder

A question may name its own folder (`"folder": "folder"`, relative to evals/), searched before the
web for that question only, as in evals/mode_comparison.jsonl.

Rounds mode against plan mode (ROADMAP, Phase 8), same questions and model, named results and
model-call logs:
    uv run python evals/run_evals.py --questions evals/mode_comparison.jsonl --mode plan --out evals/results/mode-plan.json --llm-log evals/results/mode-plan.calls.jsonl
    uv run python evals/run_evals.py --questions evals/mode_comparison.jsonl --mode rounds --out evals/results/mode-rounds.json --llm-log evals/results/mode-rounds.calls.jsonl
    uv run python evals/compare_runs.py evals/results/mode-plan.json evals/results/mode-rounds.json --questions evals/mode_comparison.jsonl

Search only (mock_llm): search and read pages for every question and never call the model; a
question counts as found when one of its passages states the expected value:
    uv run python evals/run_evals.py --questions evals/heldout_questions.jsonl --search-only

The console runs the same sets with the same report: type `test` in `retriever`.

Every run ends in one report, the same for every set (retriever/suites.py): each question gets one
outcome (correct, incorrect, needs review, no answer, not graded, failed; for a search-only run
found, not found, no passages, not graded, failed), then the averages per question. Every measure
below is in the results file.

Metrics per question:
* verified_ratio : verified claims (merged repeats included) / claims the model extracted
* grade          : for `expected_any` questions, "correct", "incorrect" or "not_attempted" (no
                   direct reply), as in SimpleQA. Only the short answer is graded. It is correct
                   when it states an expected value or one of its `aliases` (evals/answer_match.py:
                   exact words, or the same date or number written another way), or when a person
                   already judged that same answer correct (evals/answer_reviews.jsonl)
* correct        : grade is "correct", or the visible answer contains all of `expected_all`
* needs_review   : graded incorrect by code with no human decision yet. Each run writes these to
                   <results>.review.jsonl; a person fills in "correct" (true or false) and appends
                   the lines to evals/answer_reviews.jsonl, so each answer is decided once
* abstained      : for questions with no true answer (`expect_no_answer`), the answer gave no
                   direct reply; "correct" is then abstaining, disclosing (a fixed notice on top
                   says the subject was not found or the question's assumption not confirmed), or
                   stating a fact in `acceptable_any` that rules the question out
* disclosed      : the answer carries such a notice (`notices` holds the sentences)
* sources_ok     : with --folder, the facts came from where `expect_sources` says: "local"
                   (your files), "web", or "both"
* understood     : a reader model, given ONLY the rendered answer, can state the expected value
                   (tests whether the answer communicates, not just contains, the fact)
* words          : length of the visible answer (evidence and collapsed sections excluded)
* reading_ease   : Flesch reading ease of the visible answer (needs the `evals` extra)
* tokens, llm_calls, seconds : what retriever itself used to answer. The tokens assume you cache
                   the prompt and schema where you host the model: `tokens` (tokens used, the
                   total) and `input_tokens` leave out the fixed system prompt and schema, which are
                   reported apart in instruction_tokens; server_input_tokens is all the input the
                   server counted (input_tokens + instruction_tokens); cached_tokens is the part of
                   it the server says it read from its cache
* mode           : plan, rounds or framework
* calls_by_stage : model calls per stage; round, plan, extract, review and write are always present
                   (0 when unused), any other stage the run used is added
* input_tokens, output_tokens, reasoning_tokens : `tokens` split: input (prompt) and output,
                   kept apart because output costs more; reasoning is output and is counted in
                   output_tokens as well as on its own (stage_* the same per stage)
* statements_removed : answer statements removed (a cited quote not found in its passage, or a
                   failed calculation); statements_agent_claim: kept but shown as the agent's
                   claim (HHEM below its threshold); statement_support: each statement's mark
* answer_check_tokens : the part of `tokens` the answer check used (0 since it runs HHEM, not a model call)
* answer_check_seconds : the time the answer check took
* reader_tokens  : what the "understood" check used (evaluation cost, not part of an answer)

Results are written to evals/results/<timestamp>.json after every question, so an interrupted
run keeps what it finished. `--resume <file>` continues that file: questions already answered
are skipped, and questions that ended in an error are run again.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

from pydantic import BaseModel
from rich.console import Console

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from answer_match import short_answer, states
from timing_report import stages

from retriever import ResearchPipeline, load_settings
from retriever.cli import Board
from retriever.context import RunContext
from retriever.endpoint import resolve_endpoint
from retriever.grounding import support_marks
from retriever.llm import OpenAICompatibleLLM
from retriever.speed import speed_line
from retriever.suites import engine_counts, outcome, outcome_counts, report_view, run_title, set_name
from retriever.writer import NO_DIRECT_ANSWER

HERE = Path(__file__).parent
REVIEWS = HERE / "answer_reviews.jsonl"
console = Console()


class ReaderAnswer(BaseModel):
    answer: str


def visible_text(markdown: str) -> str:
    """The answer as a reader sees it: no collapsed sections, footer or links, and no "What was
    tried" list (its search queries would otherwise count as an answer)."""
    text = re.sub(r"^## What was tried\n.*?(?=^## |^<sub>|\Z)", "", markdown, flags=re.DOTALL | re.MULTILINE)
    text = re.sub(r"<details>.*?</details>", "", text, flags=re.DOTALL)
    text = re.sub(r"<sub>.*?</sub>", "", text, flags=re.DOTALL)
    text = re.sub(r"\[\[\d+\]\]\([^)]*\)", "", text)  # citation links
    text = re.sub(r"[#>*_|`-]", " ", text)
    return " ".join(text.split())


def contains_any(text: str, expected: list[str]) -> bool:
    """Whether the text states one of the expected values as a whole word or number: "7" is not
    found inside "2017", nor "10" inside "10.5" (case is ignored)."""
    return any(re.search(rf"(?<![\w]){re.escape(e)}(?![\w]|[.,]\d)", text, re.IGNORECASE) for e in expected if e)


def reading_ease(text: str) -> float | None:
    try:
        import textstat

        return round(textstat.flesch_reading_ease(text), 1)
    except Exception:  # not installed, or its word list could not be downloaded
        return None


def load_reviews(path: Path = REVIEWS) -> dict[tuple[str, str], bool]:
    """A person's decisions on answers code could not grade: (question id, answer) -> correct."""
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if isinstance(r.get("correct"), bool):
                out[(r["id"], _answer_key(r["short_answer"]))] = r["correct"]
    return out


def _answer_key(answer: str) -> str:
    return " ".join(answer.lower().split())


def grade(item: dict, short: str, reviews: dict[tuple[str, str], bool]) -> tuple[str, bool]:
    """(grade, needs review) for an `expected_any` question, from the short answer alone."""
    short = (short or "").strip()
    if not short or short == NO_DIRECT_ANSWER or short.startswith("No verified answer"):
        return "not_attempted", False
    if states(short, item.get("expected_any") or [], item.get("aliases")):
        return "correct", False
    decided = reviews.get((item["id"], _answer_key(short)))
    if decided is not None:
        return ("correct" if decided else "incorrect"), False
    return "incorrect", True


def regrade(row: dict, item: dict, reviews: dict[tuple[str, str], bool]) -> tuple[str, bool]:
    """Today's grade for a saved row, from the short answer in its saved Markdown."""
    return grade(item, short_answer(row.get("markdown") or ""), reviews)


async def reader_check(settings, question: str, visible: str) -> tuple[str, int]:
    """(the reader's answer, tokens the check used)."""
    llm = OpenAICompatibleLLM(settings)
    ctx = RunContext(settings=settings, question=question)
    reply = await llm.structured(
        ctx,
        system="Answer the question in at most 20 words using ONLY the text provided. If the text does not say, answer 'unknown'.",
        user=f"TEXT:\n{visible}\n\nQUESTION: {question}",
        schema=ReaderAnswer,
        max_tokens=600,  # reasoning models spend part of this before the JSON starts
        light=True,
    )
    return reply.answer, ctx.stats.prompt_tokens + ctx.stats.completion_tokens


STAGES_COMPARED = ("round", "plan", "extract", "review", "write")


def calls_by_stage(stages: dict) -> dict[str, int]:
    """Model calls per stage, the stages the two modes are compared on always present."""
    calls = dict.fromkeys(STAGES_COMPARED, 0)
    for name, st in stages.items():
        calls[name] = calls.get(name, 0) + st.calls
    return calls


def settings_for(item: dict, settings):
    """A question that names a folder (relative to evals/) searches it before the web, with an
    index of its own so the evals never touch the user's; any other question uses `settings`."""
    if not item.get("folder"):
        return settings
    (HERE / "results").mkdir(exist_ok=True)
    folder = (HERE / item["folder"]).resolve()
    return settings.model_copy(update={"folders": [str(folder)],
                                       "index_file": str(HERE / "results" / f"{folder.name}-index.sqlite3")})


def search_row(item: dict, report, seconds: float) -> dict:
    """A search-only run (mock_llm): what was found, and whether a passage states the expected value
    (`found`, None for a question with nothing to look for), with the first passage that does."""
    expected = item.get("expected_any") or []
    expected_all = item.get("expected_all") or []
    found_in = None
    if expected or expected_all:
        for n, p in enumerate(report.passages, 1):
            if (states(p.text, expected, item.get("aliases")) if expected
                    else all(contains_any(p.text, [e]) for e in expected_all)):
                found_in = n
                break
    finding = report.findings[0] if report.findings else None
    row = {
        "id": item["id"], "kind": item["kind"], "question": item["question"],
        "expected": expected or expected_all, "search_only": True, "mode": "search only",
        "passages": len(report.passages), "pages_read": len(finding.pages_read) if finding else 0,
        "searches": report.stats.searches, "llm_calls": 0, "tokens": 0,
        "found": (found_in is not None) if (expected or expected_all) else None, "found_in": found_in,
        "seconds": round(seconds, 1), "timings": report.stats.timings, "markdown": report.markdown,
        "top_passages": shown_passages(report.passages, found_in),
    }
    if item.get("aliases"):
        row["aliases"] = item["aliases"]
    if finding is not None and finding.status == "error":
        row["error"] = f"R1: {finding.note}"
    return row


SHOWN_CHARS = 1500  # of each passage kept in the row, for the console's result box


def shown_passages(passages, found_in: int | None, top: int = 3) -> list[dict]:
    """The first `top` passages (the ranker's order) and the one that states the expected value, for
    the console's result box: number, site address, title and text."""
    keep = list(range(1, min(top, len(passages)) + 1))
    if found_in and found_in not in keep:
        keep.append(found_in)
    return [{"n": n, "url": passages[n - 1].url, "title": passages[n - 1].title,
             "text": passages[n - 1].text[:SHOWN_CHARS]} for n in keep]


def answer_quotes(report) -> list[dict]:
    """The quotes the direct answer cites, with their pages: what the console's box shows under it."""
    if report.draft is None:
        return []
    claims = {c.id: c for c in report.claims}
    return [{"quote": claims[i].quote[:SHOWN_CHARS], "url": claims[i].url, "title": claims[i].title}
            for i in report.draft.tldr.claims if i in claims]


async def evaluate(item: dict, settings, on_event=None) -> dict:
    """Run one question and measure it. `on_event` gets the pipeline's events (the live board).
    The row keeps its speed line (retriever/speed.py) for the results file; the screen does not show it."""
    row = await measure(item, settings, on_event)
    if "timings" in row:
        row["speed"] = speed_line(row["timings"], settings.page_budget_seconds)
    return row


async def measure(item: dict, settings, on_event=None) -> dict:
    """The row of one question, before its speed line is added."""
    started = time.monotonic()
    settings = settings_for(item, settings)
    pipeline = ResearchPipeline(settings, on_event=on_event)
    try:
        report = await pipeline.run(item["question"])
    except Exception as exc:  # record the failure and keep going
        return {"id": item["id"], "kind": item["kind"], "error": f"{type(exc).__name__}: {exc}"}
    if settings.mock_llm:
        return search_row(item, report, time.monotonic() - started)
    visible = visible_text(report.markdown)
    s = report.stats
    row = {
        "id": item["id"],
        "kind": item["kind"],
        "question": item["question"],
        "expected": item.get("expected_any") or item.get("expected_all") or [],
        # a repeat merged into an earlier fact as an extra source is verified too
        "verified_ratio": round((s.claims_verified + s.claims_merged) / s.claims_extracted, 3)
        if s.claims_extracted else None,
        "claims_verified": s.claims_verified,
        "claims_merged": s.claims_merged,
        "claims_extracted": s.claims_extracted,
        "statements_checked": s.statements_checked,
        "statements_removed": s.statements_removed,
        # kept but shown as the agent's claim (HHEM below the threshold), and every statement's mark
        "statements_agent_claim": s.statements_agent_claim,
        "statement_support": support_marks(report.draft),
        "answer_check": s.answer_check,
        "answer_check_tokens": s.answer_check_tokens,
        "answer_check_seconds": s.answer_check_seconds,
        "calculations": s.calculations,
        "words": len(visible.split()),
        "reading_ease": reading_ease(visible),
        "tokens": s.tokens_used,
        "input_tokens": s.input_used,
        "output_tokens": s.completion_tokens,
        "instruction_tokens": s.instruction_tokens,
        "server_input_tokens": s.prompt_tokens,
        "cached_tokens": s.cached_tokens,
        "reasoning_tokens": s.reasoning_tokens,
        "reasoning_estimated_calls": s.reasoning_estimated_calls,
        "llm_calls": s.llm_calls,
        # per stage: tokens used (input without the fixed prompt and schema, plus output), calls, and
        # the fixed prompt and schema apart
        "stage_tokens": {name: st.used for name, st in s.stages.items()},
        "stage_calls": {name: st.calls for name, st in s.stages.items()},
        "calls_by_stage": calls_by_stage(s.stages),
        "stage_instruction_tokens": {name: st.instruction_tokens for name, st in s.stages.items()},
        "stage_input_tokens": {name: st.prompt_tokens - st.instruction_tokens for name, st in s.stages.items()},
        "stage_cached_tokens": {name: st.cached_tokens for name, st in s.stages.items()},
        "stage_output_tokens": {name: st.completion_tokens for name, st in s.stages.items()},
        "stage_reasoning_tokens": {name: st.reasoning_tokens for name, st in s.stages.items()},
        "mode": settings.mode,
        "frame": s.frame,
        "reader_calls": s.reader_calls,
        "seconds": round(time.monotonic() - started, 1),
        # each search, page and model call, with its time (evals/timing_report.py sums them up)
        "timings": s.timings,
        "answered": report.draft is not None,
        "notices": report.notices,
        "disclosed": disclosed(report.notices),
        "subject_check": s.subject_check,
        "assumption_check": s.assumption_check,
        "answer_sites": s.answer_sites,
        "pages_unreliable": s.pages_unreliable,
    }
    used_local = any(c.url.startswith("file:") for c in report.claims)
    used_web = any(c.url.startswith("http") for c in report.claims)
    if item.get("expect_sources"):
        row.update(used_local=used_local, used_web=used_web,
                   sources_ok=sources_ok(item["expect_sources"], used_local, used_web))
    expected = item.get("expected_any") or []
    expected_all = item.get("expected_all") or []
    if item.get("expect_no_answer"):
        # a question with no true answer: correct is saying so (no direct answer), or stating the
        # plain fact that rules it out ("no one has walked on Mars"); any other answer was made up
        direct = report.draft.tldr.text if report.draft else ""
        row["abstained"] = report.draft is None or direct == NO_DIRECT_ANSWER
        row["correct"] = (row["abstained"] or row["disclosed"]
                          or contains_any(direct, item.get("acceptable_any") or []))
    elif expected_all:
        row["correct"] = all(contains_any(visible, [e]) for e in expected_all)
        expected = expected_all[-1:]  # the reader check asks for the last value (the web part in the folder set)
    elif expected:
        direct = report.draft.tldr.text if report.draft else ""
        row["short_answer"] = direct
        row["grade"], row["needs_review"] = grade(item, direct, load_reviews())
        row["correct"] = row["grade"] == "correct"
    else:  # nothing to grade against (the held-out set): kept for a person to read
        row["short_answer"] = report.draft.tldr.text if report.draft else ""
    if expected:
        try:
            reader, row["reader_tokens"] = await reader_check(settings, item["question"], visible)
            row["reader_answer"] = reader
            row["understood"] = contains_any(reader, expected)
        except Exception as exc:
            row["understood"] = None
            row["reader_error"] = str(exc)
    row["markdown"] = report.markdown
    row["answer_quotes"] = answer_quotes(report)
    if item.get("aliases"):
        row["aliases"] = item["aliases"]
    # retriever degrades gracefully when the model or the web fails (it says "no verified answer"),
    # but for an evaluation that is a failed run, not a result: mark it so --resume runs it again.
    failed = [f"{f.subquestion_id}: {f.note}" for f in report.findings if f.status == "error"]
    if failed or row.get("reader_error"):
        row["error"] = "; ".join(failed) or f"reader check: {row['reader_error']}"
    return row


def disclosed(notices: list[str]) -> bool:
    """A notice that tells the reader the answer is not about what was asked, or not answered: a
    subject not found, an assumption not confirmed. "Could not be checked" warns, it discloses nothing."""
    return any(not n.endswith("could not be checked.") for n in notices)


def load_items(path: Path) -> list[dict]:
    """Questions from a JSONL file. A set that names its kind `category` (evals/heldout_questions.jsonl)
    is read as well as one that says `kind`; a question with no expected value is run, not graded
    (`correct` stays empty: its `short_answer` is read by a person)."""
    items = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for item in items:
        item.setdefault("kind", item.get("category") or "unknown")
    return items


def result_line(row: dict) -> str:
    """One line for a finished question; the whole row is in the results file."""
    if "error" in row:
        return f"failed: {row['error']}"
    if row.get("search_only"):
        verdict = outcome(row)
        where = f" (passage {row['found_in']})" if row.get("found_in") else ""
        split = ", ".join(f"{k} {v} s" for k, v in stages(row.get("timings") or []).items())
        return (f"{verdict}{where}: {row.get('passages', 0)} passages from {row.get('pages_read', 0)} pages "
                f"({row.get('searches', 0)} searches, {row.get('seconds', 0)} s" + (f": {split}" if split else "") + ")")
    verdict = {True: "correct", False: "incorrect"}.get(row.get("correct"), "ungraded")
    answer = (row.get("short_answer") or "").replace("\n", " ")
    answer = answer if len(answer) <= 120 else answer[:117] + "..."
    return (f"{verdict}, {'answered' if row.get('answered') else 'no answer'}: {answer or '-'} "
            f"({row.get('tokens', 0):,} tokens, {row.get('llm_calls', 0)} model calls, {row.get('seconds', 0)} s)")


def sources_ok(expected: str, used_local: bool, used_web: bool) -> bool:
    """Whether the facts came from where the question needs: your files, the web, or both."""
    if expected == "local":
        return used_local
    if expected == "web":
        return used_web
    return used_local and used_web


def mean(values: list) -> float | None:
    values = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return round(sum(values) / len(values), 3) if values else None


def rate(values: list) -> str:
    values = [v for v in values if isinstance(v, bool)]
    return f"{sum(values)}/{len(values)}" if values else "-"


def stage_means(rows: list[dict], key: str = "stage_tokens") -> dict[str, float]:
    """Average per stage over the questions (a stage a question did not use counts as 0)."""
    with_stages = [r for r in rows if key in r]
    names = sorted({name for r in with_stages for name in r[key]})
    return {name: round(sum(r[key].get(name, 0) for r in with_stages) / len(with_stages)) for name in names}


TOKENS_ASSUME = ("The system assumes you cache the prompt and schema where you host the model: tokens and "
                 "input tokens leave them out; they are reported apart (instruction_tokens)")


def engines_summary(rows: list[dict]) -> dict:
    """Each search engine over the run (retriever.suites.engine_counts), its failures by reason."""
    return {name: {**c, "failed": dict(c["failed"])} for name, c in engine_counts(rows).items()}


def summarize(rows: list[dict], settings) -> dict:
    if settings.mock_llm:
        return {"mode": "search only (mock_llm)", "questions": len(rows),
                "outcomes": outcome_counts(rows), "errors": sum(1 for r in rows if "error" in r),
                "avg_passages": mean([r.get("passages") for r in rows]),
                "avg_pages_read": mean([r.get("pages_read") for r in rows]),
                "avg_seconds": mean([r.get("seconds") for r in rows]),
                "engines": engines_summary(rows)}
    return {
        "tokens_assume": TOKENS_ASSUME,
        "model": settings.llm_model,
        "mode": settings.mode,
        "budget": settings.budget,
        "questions": len(rows),
        "outcomes": outcome_counts(rows),
        "errors": sum(1 for r in rows if "error" in r),
        "verified_ratio": mean([r.get("verified_ratio") for r in rows]),
        "answer_check": settings.answer_check,
        "statements_removed": f"{sum(r.get('statements_removed') or 0 for r in rows)}"
        f"/{sum(r.get('statements_checked') or 0 for r in rows)}",
        "statements_agent_claim": f"{sum(r.get('statements_agent_claim') or 0 for r in rows)}"
        f"/{sum(r.get('statements_checked') or 0 for r in rows)}",
        "correct": rate([r.get("correct") for r in rows]),
        "not_attempted": sum(1 for r in rows if r.get("grade") == "not_attempted"),
        "needs_review": sum(1 for r in rows if r.get("needs_review")),
        "disclosed": rate([r.get("disclosed") for r in rows]),
        "sources_ok": rate([r.get("sources_ok") for r in rows]),
        "understood": rate([r.get("understood") for r in rows]),
        "avg_words": mean([r.get("words") for r in rows]),
        "avg_reading_ease": mean([r.get("reading_ease") for r in rows]),
        "avg_tokens": mean([r.get("tokens") for r in rows]),
        "avg_input_tokens": mean([r.get("input_tokens") for r in rows]),
        "avg_output_tokens": mean([r.get("output_tokens") for r in rows]),
        "avg_reasoning_tokens": mean([r.get("reasoning_tokens") for r in rows]),
        "avg_instruction_tokens": mean([r.get("instruction_tokens") for r in rows]),
        "avg_cached_tokens": mean([r.get("cached_tokens") for r in rows]),
        "avg_answer_check_tokens": mean([r.get("answer_check_tokens") for r in rows]),
        "avg_answer_check_seconds": mean([r.get("answer_check_seconds") for r in rows]),
        "avg_llm_calls": mean([r.get("llm_calls") for r in rows]),
        "avg_stage_tokens": stage_means(rows),
        "avg_calls_by_stage": stage_means(rows, "calls_by_stage"),
        "avg_stage_instruction_tokens": stage_means(rows, "stage_instruction_tokens"),
        "avg_stage_input_tokens": stage_means(rows, "stage_input_tokens"),
        "avg_stage_output_tokens": stage_means(rows, "stage_output_tokens"),
        "avg_stage_reasoning_tokens": stage_means(rows, "stage_reasoning_tokens"),
        "avg_seconds": mean([r.get("seconds") for r in rows]),
        "eval_reader_tokens": sum(r.get("reader_tokens") or 0 for r in rows),
        "engines": engines_summary(rows),
    }


def save(path: Path, rows: list[dict], settings) -> dict:
    """Write results atomically, so a crash never leaves a half-written file."""
    summary = summarize(rows, settings)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    review = [{"id": r["id"], "question": r.get("question", ""), "expected": r.get("expected", []),
               "short_answer": r.get("short_answer", ""), "correct": None} for r in rows if r.get("needs_review")]
    review_file = path.with_suffix(".review.jsonl")
    if review:
        review_file.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in review), encoding="utf-8")
    elif review_file.exists():
        review_file.unlink()
    return summary


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="Question ids to run")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--questions", default=str(HERE / "questions.jsonl"))
    parser.add_argument("--budget", choices=["small", "standard", "large"], help="The model's budget (search reads the same)")
    parser.add_argument("--llm-concurrency", type=int, help="Model calls in flight at once (1 for small rate limits)")
    parser.add_argument("--resume", help="Continue an earlier results file")
    parser.add_argument("--folder", help="Search this folder before the web (for evals/folder_questions.jsonl)")
    parser.add_argument("--mode", choices=["plan", "rounds", "framework"],
                        help="rounds (default), plan or framework (experimental)")
    parser.add_argument("--out", help="Results file (default: evals/results/<timestamp>.json)")
    parser.add_argument("--llm-log", help="Write every model call to this JSONL file (RETRIEVER_LLM_LOG_FILE)")
    parser.add_argument("--search-only", action="store_true",
                        help="mock_llm: search and read pages, never call the model; graded on whether a passage "
                        "states the expected value")
    parser.add_argument("--no-grid", action="store_true",
                        help="do not draw the live steps and page grids; print one line as each question starts and ends")
    args = parser.parse_args()

    items = load_items(Path(args.questions))
    if args.only:
        items = [i for i in items if i["id"] in set(args.only)]
    if args.limit:
        items = items[: args.limit]

    settings = load_settings(budget=args.budget, llm_concurrency=args.llm_concurrency)
    if args.mode:
        settings.mode = args.mode
    if args.llm_log:
        settings.llm_log_file = args.llm_log
    if args.search_only:
        settings.mock_llm = True
    if args.folder:
        # A separate index, so the evals never touch the user's own.
        (HERE / "results").mkdir(exist_ok=True)
        settings.folders = [str(Path(args.folder).resolve())]
        settings.index_file = str(HERE / "results" / "folder-index.sqlite3")
    # Pin the model once so every question (and the reader check) uses the same one.
    if settings.mock_llm:
        model_line = "no model (search only)"
    else:
        endpoint = await resolve_endpoint(settings)
        settings.llm_base_url, settings.llm_model, settings.llm_api_key = endpoint.base_url, endpoint.model, endpoint.api_key
        model_line = f"{endpoint.model} ({endpoint.source})"

    rows: list[dict] = []
    if args.resume:
        out_file = Path(args.resume)
        rows = [r for r in json.loads(out_file.read_text(encoding="utf-8")).get("rows", []) if "error" not in r]
    elif args.out:
        out_file = Path(args.out)
        if out_file.exists():
            parser.error(f"{out_file} exists: continue it with --resume {out_file}, or choose another --out")
        out_file.parent.mkdir(parents=True, exist_ok=True)
    else:
        out_dir = HERE / "results"
        out_dir.mkdir(exist_ok=True)
        out_file = out_dir / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    done = {r["id"] for r in rows}
    todo = [i for i in items if i["id"] not in done]
    console.print(
        f"Model: {model_line}, mode: {settings.mode}, budget: {settings.budget}, "
        f"{len(todo)} to run, {len(done)} already done. Saving to {out_file}"
    )
    if not settings.mock_llm:
        console.print(TOKENS_ASSUME + ".")

    board = Board(console, len(todo), grids=not args.no_grid)
    try:
        for item in todo:
            row = await evaluate(item, settings, board.start(item["id"], item["question"]))
            rows.append(row)
            save(out_file, rows, settings)
            board.finish(item["id"], result_line(row), ok="error" not in row, row=row)
    finally:
        board.close()

    save(out_file, rows, settings)
    # the same report as every run (retriever/suites.py); every measure is in the results file
    console.print(report_view(rows, title=run_title(set_name(Path(args.questions)), settings), saved=out_file))


if __name__ == "__main__":
    asyncio.run(main())
