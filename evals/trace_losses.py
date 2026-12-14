"""Where was each answer lost? Reads saved eval results and their model-call log; no model run,
no network (ROADMAP, Phase 6, step 1).

    uv run python evals/trace_losses.py evals/baseline/2026-12-13/simpleqa.json \\
        evals/baseline/2026-12-13/simpleqa.llm.jsonl.gz --questions evals/simpleqa_sample.jsonl
    uv run python evals/trace_losses.py RESULTS LOG --questions QUESTIONS --all --json

For each wrong or empty answer (every answer with --all) it shows, stage by stage, whether the
expected answer was there, and names the last stage that still held it. Stages, in order:

* ``search``: the quick search results the planner saw (titles and snippets). The results of the
  planner's own queries are not in the log, nor are the pages read: the discovery fixtures
  (Phase 6, step 2) save those.
* ``passages``: the passages sent to the extractor;
* ``extracted``: the claims and quotes the extractor returned;
* ``verified``: the facts that passed the quote check (what the writer was given);
* ``answer``: the short answer of the saved result.

A stage reads "exact", "equivalent" (same date or number written another way), "partial" (a date
without its year, part of a name) or "-" (not there), as decided by evals/answer_match.py. The
planner's queries are listed next to each question.
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from answer_match import match

STAGES = ["search", "passages", "extracted", "verified", "answer"]
RANK = {"exact": 3, "equivalent": 2, "partial": 1, None: 0}


def read_jsonl(path: Path) -> list[dict]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _section(text: str, start: str, end: str | None = None) -> str:
    i = text.find(start)
    if i < 0:
        return ""
    body = text[i + len(start):]
    if end:
        j = body.find(end)
        body = body if j < 0 else body[:j]
    return body.strip()


def _question_of(entry: dict) -> str | None:
    user = entry.get("user") or ""
    m = re.search(r"OVERALL QUESTION: (.*)", user)
    if m:
        return m.group(1).strip()
    m = re.match(r"QUESTION:\n(.*?)\n", user)
    return m.group(1).strip() if m else None


def _json(output) -> dict:
    if isinstance(output, dict):
        return output
    try:
        return json.loads(output)
    except (TypeError, ValueError):
        return {}


def short_answer(markdown: str) -> str:
    """The direct reply of a rendered answer: its first bold quote line that is not a notice."""
    for line in (markdown or "").splitlines():
        m = re.match(r"> \*\*(.+?)\*\*", line)
        if m and not m.group(1).startswith("Note:"):
            return m.group(1).strip()
    return ""


def stage_texts(entries: list[dict], markdown: str) -> tuple[dict[str, str], list[str]]:
    """The text each stage held for one question, and the planner's search queries."""
    texts = {s: "" for s in STAGES}
    queries: list[str] = []
    for e in entries:
        stage, user = e.get("stage"), e.get("user") or ""
        if stage == "plan":
            texts["search"] += "\n" + _section(user, "QUICK SEARCH RESULTS (titles and snippets):")
            for sq in _json(e.get("output")).get("sub_questions") or []:
                queries += sq.get("search_queries") or []
        elif stage == "extract":
            texts["passages"] += "\n" + _section(user, "PASSAGES:")
            for c in _json(e.get("output")).get("claims") or []:
                texts["extracted"] += "\n" + f"{c.get('claim', '')} | {c.get('quote', '')}"
        elif stage == "write":
            texts["verified"] += "\n" + _section(user, "VERIFIED FACTS:")
    texts["answer"] = short_answer(markdown)
    if texts["search"].strip() == "(no results)":
        texts["search"] = ""
    return texts, queries


def trace(results: dict, log: list[dict], questions: dict[str, dict], everything: bool = False) -> list[dict]:
    by_question: dict[str, list[dict]] = {}
    for e in log:
        q = _question_of(e)
        if q:
            by_question.setdefault(q, []).append(e)
    out = []
    for row in results.get("rows", []):
        item = questions.get(row["id"])
        expected = (item or {}).get("expected_any") or []
        if not expected or (row.get("correct") and not everything):
            continue
        entries = by_question.get(item["question"], [])
        texts, queries = stage_texts(entries, row.get("markdown") or "")
        found = {s: match(texts[s], expected, item.get("aliases")) for s in STAGES}
        held = [s for s in STAGES if RANK[found[s]] >= RANK["equivalent"]]
        last = held[-1] if held else None
        out.append({
            "id": row["id"],
            "correct": bool(row.get("correct")),
            "question": item["question"],
            "expected": expected,
            "stages": found,
            "last_stage_with_answer": last,
            "lost_after": None if last == "answer" else (last or "not found"),
            "logged": bool(entries),
            "no_quick_results": any("(no results)" in (e.get("user") or "") for e in entries if e.get("stage") == "plan"),
            "queries": queries,
            "short_answer": texts["answer"],
        })
    return out


def table(rows: list[dict]) -> str:
    head = "| Question | " + " | ".join(STAGES) + " | Last stage with it |"
    lines = [head, "|" + "---|" * (len(STAGES) + 2)]
    for r in rows:
        cells = [r["stages"][s] or "-" for s in STAGES]
        lines.append(f"| {r['id']} | " + " | ".join(cells) + f" | {r['last_stage_with_answer'] or 'none'} |")
    lines.append("")
    for r in rows:
        lines.append(f"- **{r['id']}**: {r['question']}")
        lines.append(f"  - expected: {'; '.join(r['expected'])}; answered: {r['short_answer'] or '(nothing)'}")
        if r["no_quick_results"]:
            lines.append("  - the quick search returned no results")
        for q in r["queries"]:
            lines.append(f"  - planner query: {q}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("results", type=Path, help="saved eval results (.json)")
    parser.add_argument("log", type=Path, help="the run's model-call log (.jsonl or .jsonl.gz)")
    parser.add_argument("--questions", type=Path, required=True, help="the question file the run used")
    parser.add_argument("--all", action="store_true", help="trace correct answers too")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args()
    results = json.loads(args.results.read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in read_jsonl(args.questions)}
    rows = trace(results, read_jsonl(args.log), questions, args.all)
    print(json.dumps(rows, indent=1, ensure_ascii=False) if args.json else table(rows))


if __name__ == "__main__":
    main()
