"""Draw fixed random samples of public question sets into evals/*.jsonl, so anyone can rebuild them.

    uv run python evals/make_question_samples.py

* SimpleQA (OpenAI, MIT; basicv8vc/SimpleQA): short fact questions with one answer.
* FRAMES (Google, Apache-2.0; google/frames-benchmark): questions that need several facts.
  Only answers of four words or fewer are drawn, so "correct" can be checked by matching the
  answer text.

The seed is fixed: the samples change only if this file changes. Matching text undercounts
answers worded differently from the gold answer, so "correct" on these sets is a lower bound;
dates and numbers get their usual other spellings to narrow that gap.
"""

from __future__ import annotations

import csv
import json
import random
import re
from pathlib import Path

HERE = Path(__file__).parent
SEED = 20261213
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def spellings(answer: str) -> list[str]:
    """The gold answer plus other usual spellings: a date written the other way round, a large
    number with or without thousands commas (not years), a small number as a word or digits, no trailing full stop, no leading "The",
    and for "Calgary, Alberta, Canada" the first part."""
    gold = answer.strip().rstrip(".").strip()
    out = [gold]
    month = "|".join(MONTHS)
    if m := re.fullmatch(rf"({month}) (\d{{1,2}}), (\d{{4}})", gold):
        out.append(f"{m[2]} {m[1]} {m[3]}")
    if m := re.fullmatch(rf"(\d{{1,2}}) ({month}),? (\d{{4}})", gold):
        out.append(f"{m[2]} {m[1]}, {m[3]}")
    if re.fullmatch(r"\d{1,3}(,\d{3})+", gold):
        out.append(gold.replace(",", ""))
    elif re.fullmatch(r"\d{5,}", gold):
        out.append(f"{int(gold):,}")
    if gold.lower() in NUMBER_WORDS:
        out.append(str(NUMBER_WORDS.index(gold.lower())))
    elif gold.isdigit() and int(gold) < len(NUMBER_WORDS):
        out.append(NUMBER_WORDS[int(gold)])
    if gold.lower().startswith("the ") and len(gold.split()) > 2:
        out.append(gold[4:])
    if "," in gold and not re.search(r"\d", gold):
        out.append(gold.split(",")[0].strip())
    return list(dict.fromkeys(o for o in out if o))


def simpleqa(rows: list[dict], n: int, rng: random.Random) -> list[dict]:
    picked = rng.sample(rows, n)
    return [{"id": f"simpleqa-{rows.index(r)}", "kind": "simpleqa", "question": r["problem"].strip(),
             "expected_any": spellings(r["answer"])} for r in picked]


def frames(rows: list[dict], n: int, rng: random.Random) -> list[dict]:
    short = [r for r in rows if len(r["Answer"].split()) <= 4]
    picked = rng.sample(short, n)
    return [{"id": f"frames-{rows.index(r)}", "kind": "frames", "question": r["Prompt"].strip(),
             "expected_any": spellings(r["Answer"])} for r in picked]


def main() -> None:
    from huggingface_hub import hf_hub_download

    rng = random.Random(SEED)
    sq = list(csv.DictReader(open(hf_hub_download("basicv8vc/SimpleQA", "simple_qa_test_set.csv", repo_type="dataset"),
                                  encoding="utf-8")))
    fr = list(csv.DictReader(open(hf_hub_download("google/frames-benchmark", "test.tsv", repo_type="dataset"),
                                  encoding="utf-8"), delimiter="\t"))
    for name, items in [("simpleqa_sample.jsonl", simpleqa(sq, 20, rng)), ("frames_sample.jsonl", frames(fr, 10, rng))]:
        (HERE / name).write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
        print(name, len(items))


if __name__ == "__main__":
    main()
