"""Can a small model tell which passages answer the question? Offline, on saved discovery fixtures
(ROADMAP, Phase 6). No language model runs; the models download once.

    uv run python evals/answer_passage_bench.py evals/fixtures/simpleqa-timed evals/fixtures/web30
    uv run python evals/answer_passage_bench.py evals/fixtures/simpleqa-timed --export labels.jsonl
    uv run python evals/answer_passage_bench.py evals/fixtures/simpleqa-timed --labels labels.jsonl

The candidates are the passages a run would give the cross-encoder: the pages a run reads (the
question as written, today's settings), split, the BM25 and meaning candidates. Each is labelled
"yes" when it states one of the question's expected answers (the same check as `recall`), else
"no". The check is automatic: a passage can state the answer in other words and be labelled no, or
hold the value by chance and be labelled yes; --export writes the candidates to a file to check by
hand, and to mark the passages that help without answering as "ok"; --labels reads it back.

Scorers:
- rerank: the cross-encoder's score (rerank_onnx_model, today jina-turbo int8), already computed in
  every run, so it costs nothing more;
- squad2: the extractive reader (reader_model, SQuAD 2.0): its best span's score over its "no
  answer" score.

For each scorer and slice (all passages, table passages, prose, questions with an ordinal such as
"13th"), it reports the threshold that keeps 95% of the yes passages, and at that threshold the
share of no passages dropped, the precision and the balanced accuracy, then the best balanced
accuracy at any threshold. Plain accuracy is not shown: with 1 yes in 40 passages, a model that
always says no scores 97.5%. A scorer passes when it keeps 95% of the yes passages with a
balanced accuracy of 90% or more, on all passages and on table passages. With --labels, the
share of "ok" passages each threshold keeps is shown too.

Per question it reports how often the top-scored passage is a yes, and whether "no passage
scores above the threshold" picks out the questions whose candidates hold no answer (the signal
for reading further before the extractor runs).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from answer_match import states
from discovery_fixtures import load_fixtures

KEEP_YES = 0.95  # the share of yes passages a threshold must keep
PASS_BALANCED = 0.90
ORDINAL = re.compile(r"\b\d+(st|nd|rd|th)\b|\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\b",
                     re.IGNORECASE)  # only to report a slice, never to choose a passage


@dataclass
class Candidate:
    question_id: str
    question: str
    url: str
    start: int
    text: str  # what the scorers read: the passage with its table or list context (scored_text)
    label: str  # yes, ok or no
    table: bool


async def candidates(fixtures: list[dict], settings) -> list[Candidate]:
    from retriever.evidence import hybrid_rank, scored_text, split_passages, table_ruler
    from retriever.models import Document, SearchHit
    from retriever.pages import first_good
    from retriever.search import pick_pages

    out = []
    for f in fixtures:
        q = f["question"]
        lists = [[SearchHit(**h) for h in f["searches"].get(q, [])]]
        hits = await pick_pages(q, lists, settings, max(settings.page_candidates, settings.pages_per_subquestion))
        pages = {u: Document(**p) for u, p in f["pages"].items()}
        docs = first_good(hits, pages, f.get("verdicts") or {}, settings.pages_per_subquestion)
        passages = [p for d in docs for p in split_passages(d, settings.passage_words, settings.table_headers,
                                                             table_ruler(settings), settings.whole_page_words,
                                                             settings.table_section_titles)]
        for p in hybrid_rank(q, passages, settings):
            label = "yes" if states(p.text, f["expected"], f.get("aliases")) else "no"
            out.append(Candidate(f["id"], q, p.url, p.start, scored_text(p), label,
                                 any(line.lstrip().startswith("|") for line in p.text.splitlines())))
    return out


def read_labels(path: Path, cands: list[Candidate]) -> None:
    """Hand labels (yes, ok, no) by question id, address and start, over the automatic ones."""
    labels = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            labels[(row["id"], row["url"], row["start"])] = row["label"]
    for c in cands:
        c.label = labels.get((c.question_id, c.url, c.start), c.label)


def export(path: Path, cands: list[Candidate]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for c in cands:
            fh.write(json.dumps({"id": c.question_id, "question": c.question, "url": c.url, "start": c.start,
                                 "label": c.label, "text": c.text}, ensure_ascii=False) + "\n")


def score_rerank(settings, cands: list[Candidate]) -> list[float] | None:
    from retriever.cross_encoder import load_cross_encoder

    model = load_cross_encoder(settings.rerank_onnx_model, settings.rerank_onnx_file, settings.rerank_onnx_tokenizer)
    if model is None:
        return None
    return [float(s) for s in model.score([(c.question, c.text) for c in cands])]


def score_squad2(settings, cands: list[Candidate]) -> list[float] | None:
    from retriever.reader import load_reader

    reader = load_reader(settings.reader_model, settings.reader_file)
    if reader is None:
        return None
    out = []
    for c in cands:
        spans = reader.read(c.question, [c.text], min_score=float("-inf"))
        out.append(spans[0].score if spans else float("-inf"))
    return out


SCORERS = {"rerank": score_rerank, "squad2": score_squad2}


def threshold_for(scores: list[float], labels: list[str], keep: float = KEEP_YES) -> float | None:
    """The highest threshold that keeps at least `keep` of the yes passages (score >= threshold)."""
    yes = sorted((s for s, lab in zip(scores, labels, strict=True) if lab == "yes"), reverse=True)
    if not yes:
        return None
    need = max(1, math.ceil(keep * len(yes) - 1e-9))
    return yes[need - 1]


def rates(scores: list[float], labels: list[str], t: float) -> dict[str, float]:
    """At threshold t: yes kept (recall), no dropped, precision, balanced accuracy, ok kept."""
    def kept(lab: str) -> tuple[int, int]:
        group = [s for s, x in zip(scores, labels, strict=True) if x == lab]
        return sum(s >= t for s in group), len(group)

    yes_kept, yes_n = kept("yes")
    no_kept, no_n = kept("no")
    ok_kept, ok_n = kept("ok")
    recall = yes_kept / yes_n if yes_n else 0.0
    no_dropped = (no_n - no_kept) / no_n if no_n else 0.0
    out = {"recall": recall, "no_dropped": no_dropped,
           "precision": yes_kept / (yes_kept + no_kept) if yes_kept + no_kept else 0.0,
           "balanced": (recall + no_dropped) / 2}
    if ok_n:
        out["ok_kept"] = ok_kept / ok_n
    return out


def slice_report(scores: list[float], labels: list[str]) -> dict:
    n_yes, n_no = labels.count("yes"), labels.count("no")
    out: dict = {"yes": n_yes, "no": n_no, "ok": labels.count("ok")}
    t = threshold_for(scores, labels)
    if t is None:
        return out
    out["threshold"] = t
    out["at_threshold"] = rates(scores, labels, t)
    best_t = max(sorted(set(scores)), key=lambda x: rates(scores, labels, x)["balanced"])
    out["best"] = {"threshold": best_t, **rates(scores, labels, best_t)}
    return out


def question_report(cands: list[Candidate], scores: list[float], t: float | None) -> dict:
    by_q: dict[str, list[tuple[float, str]]] = {}
    for c, s in zip(cands, scores, strict=True):
        by_q.setdefault(c.question_id, []).append((s, c.label))
    top_yes = sum(max(rows)[1] == "yes" for rows in by_q.values())
    with_answer = [rows for rows in by_q.values() if any(lab == "yes" for _, lab in rows)]
    without = [rows for rows in by_q.values() if not any(lab == "yes" for _, lab in rows)]
    out = {"questions": len(by_q), "top_is_yes": top_yes, "with_answer": len(with_answer), "without_answer": len(without)}
    if t is not None:
        # "nothing passes" should be true for questions without an answer and false for the others
        out["read_further_right"] = sum(all(s < t for s, _ in rows) for rows in without)
        out["read_further_wrong"] = sum(all(s < t for s, _ in rows) for rows in with_answer)
    return out


def report(cands: list[Candidate], scores: list[float]) -> dict:
    labels = [c.label for c in cands]
    slices = {
        "all": list(range(len(cands))),
        "tables": [i for i, c in enumerate(cands) if c.table],
        "prose": [i for i, c in enumerate(cands) if not c.table],
        "ordinal questions": [i for i, c in enumerate(cands) if ORDINAL.search(c.question)],
    }
    out = {name: slice_report([scores[i] for i in idx], [labels[i] for i in idx]) for name, idx in slices.items()}
    out["per question"] = question_report(cands, scores, out["all"].get("threshold"))
    # judged on tables too, when the fixtures hold a table passage with the answer
    judged = ["all"] + (["tables"] if out["tables"]["yes"] else [])
    keeps = [out[s].get("at_threshold", {}) for s in judged]
    out["passes"] = all(k and k["recall"] >= KEEP_YES and k["balanced"] >= PASS_BALANCED for k in keeps)
    out["judged_on_tables"] = "tables" in judged
    return out


def markdown(name: str, r: dict, seconds: float) -> str:
    header = ("| Slice | yes / no / ok | threshold (keeps 95% of yes) | no dropped | precision | balanced | "
              "best balanced (yes kept, no dropped) |")
    lines = [f"### {name} ({seconds:.2f} s per question)", "", header, "|---|---|---|---|---|---|---|"]
    for s in ("all", "tables", "prose", "ordinal questions"):
        x = r[s]
        counts = f"{x['yes']} / {x['no']} / {x['ok']}"
        if "threshold" not in x:
            lines.append(f"| {s} | {counts} | no yes passage | | | | |")
            continue
        a, b = x["at_threshold"], x["best"]
        ok = f", ok kept {a['ok_kept']:.0%}" if "ok_kept" in a else ""
        lines.append(f"| {s} | {counts} | {x['threshold']:.3f} | {a['no_dropped']:.0%}{ok} | {a['precision']:.0%} | "
                     f"{a['balanced']:.0%} | {b['balanced']:.0%} ({b['recall']:.0%}, {b['no_dropped']:.0%}) |")
    q = r["per question"]
    lines += ["", (f"Top passage is a yes on {q['top_is_yes']} of {q['questions']} questions. "
                   f"{q['without_answer']} questions have no yes candidate.")]
    if "read_further_right" in q:
        lines.append(f"\"Nothing passes the threshold\" on {q['read_further_right']} of those (right to read further) "
                     f"and on {q['read_further_wrong']} of the {q['with_answer']} with an answer (wrongly).")
    where = "on all passages and on tables" if r["judged_on_tables"] else "on all passages; no table passage has the answer"
    lines.append(f"\n**{'Passes' if r['passes'] else 'Does not pass'}** (95% of yes kept with balanced accuracy of "
                 f"90% or more, {where}).")
    return "\n".join(lines)


async def run(folders: list[Path], settings, scorers: list[str], labels: Path | None, export_to: Path | None) -> str:
    fixtures = [f for folder in folders for f in load_fixtures(folder)]
    cands = await candidates(fixtures, settings)
    if export_to:
        export(export_to, cands)
        return f"wrote {len(cands)} candidates to {export_to}"
    if labels:
        read_labels(labels, cands)
    parts = [f"{len(cands)} candidate passages from {len(fixtures)} questions in {', '.join(map(str, folders))}"]
    for name in scorers:
        started = time.monotonic()
        scores = SCORERS[name](settings, cands)
        seconds = (time.monotonic() - started) / max(1, len(fixtures))
        if scores is None:
            parts.append(f"### {name}\n\nthe model did not load")
            continue
        parts.append(markdown(name, report(cands, scores), seconds))
    return "\n\n".join(parts)


def main() -> None:
    from retriever.config import Settings

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--scorers", nargs="+", default=list(SCORERS), choices=list(SCORERS))
    parser.add_argument("--labels", type=Path, help="hand labels (JSONL from --export, label edited to yes, ok or no)")
    parser.add_argument("--export", type=Path, help="write the candidates to label by hand, and stop")
    args = parser.parse_args()
    print(asyncio.run(run(args.folders, Settings(), args.scorers, args.labels, args.export)))


if __name__ == "__main__":
    main()
