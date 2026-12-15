"""Can code check a statement against the whole passage it cites? (ROADMAP Phase 6, TO DO step 3.)

In the new design the round's one model call cites passage ids, not quotes, so the answer check
must judge each statement against a whole passage. This scores HHEM-2.1-Open on (statement, cited
passage) cases, the way the answer check was validated on RAGTruth (answer_check_ragtruth.py: the
same loader, metrics and AUROC, threshold 0.5 fixed).

    uv run python evals/statement_bench.py passages      # code picks the passages from the fixtures
    uv run python evals/statement_bench.py score         # HHEM on evals/statement_cases.jsonl

`passages` writes, per question, the first passage sent (defaults, "both" query set) that states the
expected answer, and up to 10 passages that do not, for the wrong citations: those sent first, then
the next ones by hybrid rank that were not sent. Each comes with the premise code would build.
The cases (evals/statement_cases.jsonl, one per line: id, kind, statement, the cited passage's url
and start) were written by hand from that file before any score: S1 supported in close wording, S2
a supported paraphrase, U1 a near-miss value on the right subject, U2 S1 citing a passage that does
not support it. The case rules and the accept rule are in ROADMAP.md, Phase 6.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from answer_check_ragtruth import auroc, metrics
from answer_match import states

from retriever.context import domain_of
from retriever.evidence import _is_separator, _line_kind, _lines, table_sentence
from retriever.models import Passage

CASES = Path(__file__).with_name("statement_cases.jsonl")
PASSAGES = Path(__file__).with_name("fixtures") / "statement-passages.json"
FOLDERS = ("simpleqa-cloud", "web30-cloud")
KINDS = {"S1": False, "S2": False, "U1": True, "U2": True}  # kind -> unsupported
WRONG_CANDIDATES = 10


def passage_body(doc_text: str, p: Passage) -> tuple[str, bool]:
    """The passage as the check reads it, and whether it holds table rows. Each table row becomes
    its row sentence (`table_sentence`: each cell named by its column, the table's heading in
    front); "|---|" rows and the header row (its names are in every row sentence) go. The table or
    list context goes in front, unless the rows already carry it."""
    end = p.start + len(p.text)
    out, rows = [], False
    for offset, line in _lines(doc_text):
        if offset + len(line) <= p.start or offset >= end or not line.strip():
            continue
        a, b = max(offset, p.start), min(offset + len(line), end)
        if _line_kind(line) == "table":
            sentence = "" if _is_separator(line) else table_sentence(doc_text, a, b)
            if sentence:
                out.append(sentence)
                rows = True
            continue
        out.append(doc_text[a:b].strip())
    body = "\n".join(out)
    return ("\n".join(x for x in (p.context, body) if x) if not rows else body), rows


def premise(question: str, label: str, body: str, with_question: bool = True) -> str:
    """What HHEM judges a statement against: the user's question, then the cited passage labelled
    with its page (as grounding._source_text labels a quote)."""
    text = f"({label[:80]}) {body}" if label else body
    return f"Question: {question}\n\n{text}" if with_question and question.strip() else text


def passage_record(doc_text: str, p: Passage) -> dict:
    body, table = passage_body(doc_text, p)
    return {"url": p.url, "start": p.start, "title": p.title, "text": p.text, "context": p.context,
            "body": body, "table": table}


def pick(sent: list[Passage], expected: list[str], aliases: list[str] | None) -> tuple[Passage | None, list[Passage]]:
    """The first passage sent that states the answer (a value match), and the ones that do not."""
    answer = next((p for p in sent if states(p.text, expected, aliases)), None)
    return answer, [p for p in sent if not states(p.text, expected, aliases)]


def stating(passages: list[Passage], expected: list[str], aliases: list[str] | None) -> list[Passage]:
    return [p for p in passages if states(p.text, expected, aliases)]


async def dump_passages(settings, out: Path) -> int:
    from discovery_fixtures import load_fixtures, queries_for, read_pages

    from retriever.evidence import hybrid_rank, select_passages, split_passages

    records = []
    for folder in FOLDERS:
        for f in load_fixtures(Path(__file__).with_name("fixtures") / folder):
            if folder == "web30-cloud" and not f["id"].startswith("fact-"):
                continue
            focus, model_query, _, docs = await read_pages(f, queries_for(f, "both"), settings)
            sent = await select_passages(focus, docs, settings, rerank_query=model_query)
            texts = {d.url: d.text for d in docs}
            answer, others = pick(sent, f["expected"], f.get("aliases"))
            others = [(p, True) for p in others]
            taken = {(p.url, p.start) for p in sent}
            split = [p for d in docs for p in split_passages(d, settings.passage_words, settings.table_headers,
                                                             settings.table_passage_words, settings.whole_page_words)]
            ranked = [p for p in hybrid_rank(focus, split, settings) if (p.url, p.start) not in taken]
            if len(others) < WRONG_CANDIDATES:  # then the next ones by rank that were not sent
                others += [(p, False) for p in pick(ranked, f["expected"], f.get("aliases"))[1]]
            tables = [passage_record(texts[p.url], p) | {"sent": (p.url, p.start) in taken}
                      for p in stating([*sent, *ranked], f["expected"], f.get("aliases"))]
            tables = [t for t in tables if t["table"]]
            records.append({
                "id": f["id"], "question": f["question"], "expected": f["expected"],
                "answer_candidates": [passage_record(texts[p.url], p) | {"sent": True}
                                      for p in stating(sent, f["expected"], f.get("aliases"))[1:WRONG_CANDIDATES]],
                "tables": tables[:3],
                "answer": answer and passage_record(texts[answer.url], answer) | {"sent": True},
                "others": [passage_record(texts[p.url], p) | {"sent": was_sent}
                           for p, was_sent in others[:WRONG_CANDIDATES]],
            })
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(records)


def load_cases(path: Path) -> list[dict]:
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for c in cases:
        if c["kind"] not in KINDS or not c["statement"].strip():
            raise ValueError(f"bad case: {c}")
    return cases


def cited(case: dict, records: dict[str, dict]) -> dict:
    """The passage record a case cites, by url and start."""
    rec = records[case["id"]]
    for p in [rec["answer"], *rec["others"], *rec.get("answer_candidates", []), *rec.get("tables", [])]:
        if p and p["url"] == case["url"] and p["start"] == case["start"]:
            return p
    raise KeyError(f"{case['id']} {case['kind']}: cited passage not in the passages file")


def evaluate(cases: list[dict], records: dict[str, dict], hhem, threshold: float = 0.5) -> dict:
    """Scores with and without the question, overall, per kind and on table passages."""
    pairs_q, pairs_alone, table = [], [], []
    for c in cases:
        p = cited(c, records)
        label = p["title"] or domain_of(p["url"])
        pairs_q.append((premise(records[c["id"]]["question"], label, p["body"]), c["statement"]))
        pairs_alone.append((premise("", label, p["body"], with_question=False), c["statement"]))
        table.append(p["table"])
    started = time.perf_counter()
    with_q = hhem.score(pairs_q)
    seconds = time.perf_counter() - started
    alone = hhem.score(pairs_alone)
    truth = [KINDS[c["kind"]] for c in cases]

    def block(scores: list[float]) -> dict:
        removed = [s < threshold for s in scores]
        m = metrics(truth, removed)
        m["supported_kept"] = round(100 - m["supported_wrongly_removed"], 2)
        m["auroc"] = auroc(truth, scores)
        per_kind = {}
        for kind, bad in KINDS.items():
            idx = [i for i, c in enumerate(cases) if c["kind"] == kind]
            right = sum(removed[i] == bad for i in idx)
            per_kind[kind] = f"{right} of {len(idx)}"
        m["per_kind"] = per_kind
        t = [i for i, x in enumerate(table) if x]
        m["table"] = metrics([truth[i] for i in t], [removed[i] for i in t]) | {"cases": len(t)} if t else {}
        return m

    wrong = [{"id": c["id"], "kind": c["kind"], "score": round(s, 3), "statement": c["statement"]}
             for c, s in zip(cases, with_q, strict=True) if (s < threshold) != KINDS[c["kind"]]]
    return {"cases": len(cases), "threshold": threshold, "with_question": block(with_q),
            "passage_alone": block(alone), "seconds_per_case": round(seconds / max(len(cases), 1), 3),
            "wrong": wrong}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    pas = sub.add_parser("passages", help="pick the passages from the fixtures")
    pas.add_argument("--out", type=Path, default=PASSAGES)
    sc = sub.add_parser("score", help="run HHEM on the cases")
    sc.add_argument("--cases", type=Path, default=CASES)
    sc.add_argument("--passages", type=Path, default=PASSAGES)
    sc.add_argument("--threshold", type=float, default=0.5)
    args = parser.parse_args()

    from retriever import load_settings

    settings = load_settings()
    if args.command == "passages":
        print(f"{asyncio.run(dump_passages(settings, args.out))} questions -> {args.out}")
        return
    from retriever.hhem import load_hhem

    hhem = load_hhem(settings.hhem_model, settings.hhem_file, settings.hhem_tokenizer)
    if hhem is None:
        sys.exit("HHEM is not available")
    records = {r["id"]: r for r in json.loads(args.passages.read_text(encoding="utf-8"))}
    print(json.dumps(evaluate(load_cases(args.cases), records, hhem, args.threshold), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
