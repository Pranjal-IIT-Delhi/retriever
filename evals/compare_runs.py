"""Compare two eval runs on the same questions, scored the same way (Phase 2's token test, ROADMAP).

    uv run python evals/compare_runs.py BEFORE.json AFTER.json [--questions evals/questions.jsonl]

Runs made by different commits may have scored "correct" differently (older runs matched a
value anywhere inside a word, so "1889" matched "18890"). This script scores both runs again
with today's grading, on what both saved: the short answer for `expected_any` (run_evals.regrade:
exact words, the same date or number, or a person's earlier decision in evals/answer_reviews.jsonl),
the whole visible answer for `expected_all`. Questions with no expected value keep their own score.

Prints one row per question and the totals: correct before and after, tokens, model calls,
and the change in tokens over all questions and over the questions both runs answered
correctly. Phase 2's bar: at least 30% fewer tokens with no loss in correctness.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _run_evals():
    spec = importlib.util.spec_from_file_location("run_evals", HERE / "run_evals.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rescore(row: dict, item: dict, contains_any, visible_text, grade_row=None) -> bool | None:
    """Today's "correct" for a saved row, from its saved answer. `grade_row(row, item)` grades the
    short answer of `expected_any` questions; without it, the first 600 visible characters are read."""
    if "error" in row and not row.get("markdown"):
        return False
    visible = visible_text(row.get("markdown") or "")
    if item.get("expected_any"):
        if grade_row is not None:
            return grade_row(row, item)[0] == "correct"
        return contains_any(visible[:600], item["expected_any"])
    if item.get("expected_all"):
        return all(contains_any(visible, [e]) for e in item["expected_all"])
    return row.get("correct")


def compare(before: list[dict], after: list[dict], questions: dict[str, dict], contains_any, visible_text,
            grade_row=None) -> dict:
    b = {r["id"]: r for r in before}
    a = {r["id"]: r for r in after}
    ids = [i for i in questions if i in b and i in a]
    rows = []
    for i in ids:
        rows.append({
            "id": i,
            "correct_before": rescore(b[i], questions[i], contains_any, visible_text, grade_row),
            "correct_after": rescore(a[i], questions[i], contains_any, visible_text, grade_row),
            "tokens_before": b[i].get("tokens") or 0,
            "tokens_after": a[i].get("tokens") or 0,
            "calls_before": b[i].get("llm_calls") or 0,
            "calls_after": a[i].get("llm_calls") or 0,
            "error_before": "error" in b[i],
            "error_after": "error" in a[i],
        })

    def change(rs: list[dict]) -> float | None:
        before_tokens = sum(r["tokens_before"] for r in rs)
        return round(100 * (sum(r["tokens_after"] for r in rs) - before_tokens) / before_tokens, 1) if before_tokens else None

    both = [r for r in rows if r["correct_before"] and r["correct_after"]]
    return {
        "questions": len(rows),
        "correct_before": sum(bool(r["correct_before"]) for r in rows),
        "correct_after": sum(bool(r["correct_after"]) for r in rows),
        "lost": [r["id"] for r in rows if r["correct_before"] and not r["correct_after"]],
        "gained": [r["id"] for r in rows if r["correct_after"] and not r["correct_before"]],
        "tokens_before": sum(r["tokens_before"] for r in rows),
        "tokens_after": sum(r["tokens_after"] for r in rows),
        "token_change_pct": change(rows),
        "token_change_pct_both_correct": change(both),
        "calls_before": sum(r["calls_before"] for r in rows),
        "calls_after": sum(r["calls_after"] for r in rows),
        "rows": rows,
    }


def table(result: dict) -> str:
    def mark(v):
        return "yes" if v else "no"

    lines = ["| Question | Correct before | Correct after | Tokens before | Tokens after | Calls before | Calls after |",
             "|---|---|---|---|---|---|---|"]
    for r in result["rows"]:
        lines.append(f"| {r['id']} | {mark(r['correct_before'])} | {mark(r['correct_after'])} | {r['tokens_before']:,} "
                     f"| {r['tokens_after']:,} | {r['calls_before']} | {r['calls_after']} |")
    n = result["questions"]
    lines.append(f"| **All {n}** | **{result['correct_before']}/{n}** | **{result['correct_after']}/{n}** "
                 f"| **{result['tokens_before']:,}** | **{result['tokens_after']:,}** | **{result['calls_before']}** "
                 f"| **{result['calls_after']}** |")
    lines.append("")
    lines.append(f"Token change: {result['token_change_pct']}% over all questions, "
                 f"{result['token_change_pct_both_correct']}% over the questions both runs answered correctly.")
    lines.append(f"Lost: {', '.join(result['lost']) or 'none'}. Gained: {', '.join(result['gained']) or 'none'}.")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--questions", default=str(HERE / "questions.jsonl"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    run_evals = _run_evals()
    with open(args.questions, encoding="utf-8") as fh:
        questions = {q["id"]: q for q in (json.loads(line) for line in fh if line.strip())}
    runs = [json.loads(Path(p).read_text(encoding="utf-8"))["rows"] for p in (args.before, args.after)]
    reviews = run_evals.load_reviews()
    result = compare(*runs, questions, run_evals.contains_any, run_evals.visible_text,
                     grade_row=lambda row, item: run_evals.regrade(row, item, reviews))
    print(json.dumps(result, indent=2) if args.json else table(result))


if __name__ == "__main__":
    main()
