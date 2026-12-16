"""Compare two eval runs on the same questions, scored the same way (Phase 2's token test, ROADMAP).

    uv run python evals/compare_runs.py BEFORE.json AFTER.json [--questions evals/questions.jsonl]

Runs made by different commits may have scored "correct" differently (older runs matched a
value anywhere inside a word, so "1889" matched "18890"). This script scores both runs again
with today's grading, on what both saved: the short answer for `expected_any` (run_evals.regrade:
exact words, the same date or number, or a person's earlier decision in evals/answer_reviews.jsonl),
the whole visible answer for `expected_all`. Questions with no expected value keep their own score.

The tokens assume you cache the prompt and schema where you host the model: tokens (used, the
total) and input tokens leave out the fixed system prompt and schema, which are shown apart.
Runs saved before that was so (their rows have no `instruction_tokens`) counted the fixed part in;
it is taken out here with the estimate they saved (`stage_instruction_tokens`, by characters).

Prints one row per question and the totals: correct before and after, tokens, model calls,
and the change in tokens over all questions and over the questions both runs answered
correctly. Phase 2's bar: at least 30% fewer tokens with no loss in correctness.

Then the two runs side by side, labelled by their mode when the modes differ: model calls per
stage (round / plan / extract / review / write), input, output and reasoning tokens, seconds,
statements the answer check removed, and for questions with no true answer whether each run
stayed honest (abstained, disclosed, or stated the fact that rules the question out).

    uv run python evals/compare_runs.py evals/results/mode-plan.json evals/results/mode-rounds.json --questions evals/mode_comparison.jsonl --rule

--rule also checks the rounds-against-plan decision rule (ROADMAP, Phase 8), BEFORE being the
plan run and AFTER the rounds run. A FRAMES question that rounds loses and plan answers is listed:
it needs a written cause before any decision, which no script can give.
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


def token_parts(row: dict) -> tuple[int, int, int]:
    """(tokens used, input used, fixed prompt and schema) of a saved row. Older rows counted the
    fixed part in `tokens` and `input_tokens`; their saved estimate of it is taken out."""
    tokens, inputs = row.get("tokens") or 0, row.get("input_tokens") or 0
    if "instruction_tokens" in row or "error" in row:
        return tokens, inputs, row.get("instruction_tokens") or 0
    fixed = sum((row.get("stage_instruction_tokens") or {}).values())
    return tokens - fixed, inputs - fixed, fixed


def older_rows(rows: list[dict]) -> bool:
    """Saved before tokens left out the fixed prompt and schema."""
    return any("instruction_tokens" not in r and "error" not in r for r in rows)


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
            "tokens_before": token_parts(b[i])[0],
            "tokens_after": token_parts(a[i])[0],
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


STAGES = ("round", "plan", "extract", "review", "write")
TOKENS_ASSUME = ("The system assumes you cache the prompt and schema where you host the model: tokens used leave "
                 "out the fixed system prompt and schema, shown apart.")


def stage_calls(row: dict) -> dict[str, int]:
    """Model calls per stage; older results have only `stage_calls`."""
    calls = row.get("calls_by_stage") or row.get("stage_calls") or {}
    return {**dict.fromkeys(STAGES, 0), **calls}


def stage_order(sides: list[dict]) -> list[str]:
    """The compared stages first, in their order, then any other stage by name."""
    return [*STAGES, *sorted({k for s in sides for k in s["calls"]} - set(STAGES))]


def side(row: dict, item: dict, correct: bool | None) -> dict:
    out = {
        "correct": bool(correct),
        "error": "error" in row,
        "calls": stage_calls(row),
        "llm_calls": row.get("llm_calls") or 0,
        "input": token_parts(row)[1],
        "output": row.get("output_tokens") or 0,
        "reasoning": row.get("reasoning_tokens") or 0,
        "tokens": token_parts(row)[0],
        "fixed": token_parts(row)[2],
        "cached": row.get("cached_tokens") or 0,
        "seconds": row.get("seconds") or 0.0,
        "removed": row.get("statements_removed") or 0,
        "checked": row.get("statements_checked") or 0,
    }
    if item.get("expect_no_answer"):
        out["honest"] = bool(row.get("correct"))
        out["refusal"] = ("abstained" if row.get("abstained") else "disclosed" if row.get("disclosed")
                          else "ruled out" if row.get("correct") else "made up")
    return out


def labels(before: list[dict], after: list[dict]) -> tuple[str, str]:
    def mode(rows: list[dict]) -> str:
        return next((r["mode"] for r in rows if r.get("mode")), "")

    a, b = mode(before), mode(after)
    return (a, b) if a and b and a != b else ("before", "after")


def side_by_side(before: list[dict], after: list[dict], questions: dict[str, dict], result: dict) -> dict:
    """Each question's two runs side by side, and the totals and means per run."""
    b = {r["id"]: r for r in before}
    a = {r["id"]: r for r in after}
    rows = []
    for r in result["rows"]:
        i = r["id"]
        rows.append({"id": i, "kind": questions[i].get("kind", ""),
                     "before": side(b[i], questions[i], r["correct_before"]),
                     "after": side(a[i], questions[i], r["correct_after"])})
    n = max(1, len(rows))

    def totals(key: str) -> dict:
        sides = [r[key] for r in rows]
        no_answer = [s for s in sides if "honest" in s]
        return {
            "correct": sum(s["correct"] for s in sides),
            "errors": sum(s["error"] for s in sides),
            "calls": {st: sum(s["calls"].get(st, 0) for s in sides) for st in stage_order(sides)},
            "mean_input": round(sum(s["input"] for s in sides) / n),
            "mean_output": round(sum(s["output"] for s in sides) / n),
            "mean_reasoning": round(sum(s["reasoning"] for s in sides) / n),
            "mean_tokens": round(sum(s["tokens"] for s in sides) / n),
            "mean_fixed": round(sum(s["fixed"] for s in sides) / n),
            "mean_cached": round(sum(s["cached"] for s in sides) / n),
            "mean_seconds": round(sum(s["seconds"] for s in sides) / n, 1),
            "removed": sum(s["removed"] for s in sides),
            "checked": sum(s["checked"] for s in sides),
            "honest": f"{sum(s['honest'] for s in no_answer)}/{len(no_answer)}",
        }

    return {"labels": labels(before, after), "rows": rows, "before": totals("before"), "after": totals("after")}


def _calls(calls: dict[str, int]) -> str:
    """round / plan / extract / review / write, then any other stage by name."""
    main = "/".join(str(calls.get(st, 0)) for st in STAGES)
    other = ", ".join(f"{k} {v}" for k, v in calls.items() if k not in STAGES and v)
    return f"{main} ({other})" if other else main


def side_table(sbs: dict) -> str:
    x, y = sbs["labels"]
    head = ["Question", f"Correct {x}", f"Correct {y}", f"Calls {x}", f"Calls {y}", f"Input {x}", f"Input {y}",
            f"Output {x}", f"Output {y}", f"Reasoning {x}", f"Reasoning {y}", f"Removed {x}", f"Removed {y}",
            f"Seconds {x}", f"Seconds {y}"]
    lines = [TOKENS_ASSUME, "Calls are round/plan/extract/review/write. Output includes the reasoning.", "",
             "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]

    def mark(s: dict) -> str:
        text = "yes" if s["correct"] else "no"
        if "refusal" in s:
            text += f" ({s['refusal']})"
        return text + (" (error)" if s["error"] else "")

    for r in sbs["rows"]:
        p, q = r["before"], r["after"]
        lines.append(f"| {r['id']} | {mark(p)} | {mark(q)} | {_calls(p['calls'])} | {_calls(q['calls'])} "
                     f"| {p['input']:,} | {q['input']:,} | {p['output']:,} | {q['output']:,} "
                     f"| {p['reasoning']:,} | {q['reasoning']:,} | {p['removed']} | {q['removed']} "
                     f"| {p['seconds']} | {q['seconds']} |")
    p, q = sbs["before"], sbs["after"]
    lines += ["", f"| Per run | {x} | {y} |", "|---|---|---|",
              f"| Correct | {p['correct']} | {q['correct']} |",
              f"| Errors | {p['errors']} | {q['errors']} |",
              f"| Honest on questions with no true answer | {p['honest']} | {q['honest']} |",
              f"| Statements removed by the answer check | {p['removed']} of {p['checked']} | {q['removed']} of {q['checked']} |",
              f"| Model calls, all questions | {_calls(p['calls'])} | {_calls(q['calls'])} |",
              f"| Tokens used a question (input + output) | {p['mean_tokens']:,} | {q['mean_tokens']:,} |",
              f"| Input tokens a question | {p['mean_input']:,} | {q['mean_input']:,} |",
              f"| Output tokens a question | {p['mean_output']:,} | {q['mean_output']:,} |",
              f"| of which reasoning | {p['mean_reasoning']:,} | {q['mean_reasoning']:,} |",
              f"| Fixed prompt and schema a question, not in the tokens used | {p['mean_fixed']:,} | {q['mean_fixed']:,} |",
              f"| Input read from the server's cache a question | {p['mean_cached']:,} | {q['mean_cached']:,} |",
              f"| Seconds a question | {p['mean_seconds']} | {q['mean_seconds']} |"]
    return "\n".join(lines)


def mode_rule(sbs: dict) -> dict:
    """The rounds-against-plan decision rule (ROADMAP, Phase 8): BEFORE is plan, AFTER is rounds.
    Rounds replaces plan only if every check holds and every FRAMES question in `needs_cause` has a
    written cause."""
    p, q = sbs["before"], sbs["after"]
    honest_lost = [r["id"] for r in sbs["rows"] if r["before"].get("honest") and not r["after"].get("honest")]
    checks = {
        "correct on at least as many questions": q["correct"] >= p["correct"],
        "as honest on every question with no true answer": not honest_lost,
        "no more statements removed by the answer check": q["removed"] <= p["removed"],
        "fewer tokens used a question (input + output)": q["mean_tokens"] < p["mean_tokens"],
    }
    needs_cause = [r["id"] for r in sbs["rows"]
                   if r["kind"] == "frames" and r["before"]["correct"] and not r["after"]["correct"]]
    return {"checks": checks, "honest_lost": honest_lost, "needs_cause": needs_cause,
            "passes": all(checks.values())}


def rule_text(rule: dict) -> str:
    lines = ["Decision rule (ROADMAP, Phase 8): rounds replaces plan only if every check holds.", ""]
    lines += [f"- {'holds' if ok else 'FAILS'}: {name}" for name, ok in rule["checks"].items()]
    if rule["honest_lost"]:
        lines.append(f"  less honest on: {', '.join(rule['honest_lost'])}")
    if rule["needs_cause"]:
        lines.append(f"- needs a written cause before any decision (FRAMES, lost by rounds, answered by plan): "
                     f"{', '.join(rule['needs_cause'])}")
    lines += ["", f"By the checks: {'rounds passes' if rule['passes'] else 'rounds does not pass'}."]
    return "\n".join(lines)


def table(result: dict) -> str:
    def mark(v):
        return "yes" if v else "no"

    lines = [TOKENS_ASSUME, "",
             "| Question | Correct before | Correct after | Tokens before | Tokens after | Calls before | Calls after |",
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
    parser.add_argument("--rule", action="store_true", help="check the rounds-against-plan decision rule (ROADMAP, Phase 8)")
    args = parser.parse_args()
    run_evals = _run_evals()
    with open(args.questions, encoding="utf-8") as fh:
        questions = {q["id"]: q for q in (json.loads(line) for line in fh if line.strip())}
    runs = [json.loads(Path(p).read_text(encoding="utf-8"))["rows"] for p in (args.before, args.after)]
    reviews = run_evals.load_reviews()
    result = compare(*runs, questions, run_evals.contains_any, run_evals.visible_text,
                     grade_row=lambda row, item: run_evals.regrade(row, item, reviews))
    result["side_by_side"] = side_by_side(*runs, questions, result)
    if args.rule:
        result["rule"] = mode_rule(result["side_by_side"])
    if args.json:
        print(json.dumps(result, indent=2))
        return
    for name, path, rows in (("BEFORE", args.before, runs[0]), ("AFTER", args.after, runs[1])):
        if older_rows(rows):
            print(f"{name} ({path}) was saved before tokens left out the fixed prompt and schema: its saved "
                  "estimate of them (by characters) is taken out.\n")
    print(table(result) + "\n\n" + side_table(result["side_by_side"]))
    if args.rule:
        print("\n" + rule_text(result["rule"]))


if __name__ == "__main__":
    main()
