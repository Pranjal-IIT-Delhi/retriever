"""Score the answer checker (HHEM-2.1-Open) on RAGTruth, sentence by sentence.

RAGTruth (wandb/RAGTruth-processed, MIT) holds answers written by language models over given
passages, with the spans human annotators marked as unsupported. Each answer sentence becomes one
check: unsupported if it overlaps a marked span. The model runs through retriever's own loader
(retriever/hhem.py: onnxruntime and the tokenizers library), so this also tests what ships.

    uv run --with pyarrow python evals/answer_check_ragtruth.py --model path/to/hhem-2.1-open-fp16.onnx

Two premises are scored: the sentence's passages alone, and the passages with the question and the
answer's previous sentence, as retriever's answer check builds it (retriever/grounding.py). The
default set is the one measured on 2026-12-12 (docs/history.md, "Answer check: HHEM"): the 100 question-
answering answers listed in evals/ragtruth_answer_ids.txt, 50 with a marked span and 50 without.
The language-model baseline from that day is not rerun here (it needs a model server).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from retriever.evidence import sentence_spans
from retriever.hhem import load_hhem


def labelled_sentences(output: str, spans: list[dict]) -> list[tuple[str, bool]]:
    """Each sentence of an answer (two words or more) and whether it overlaps a marked span."""
    out = []
    for start, end in sentence_spans(output):
        text = output[start:end]
        if len(text.split()) < 2:
            continue
        out.append((text, any(sp["start"] < end and sp["end"] > start for sp in spans)))
    return out


def context_premise(question: str, passages: str, previous: str) -> str:
    """The premise retriever's answer check uses: question, sources, the statement before."""
    text = f"Question: {question}\n\n{passages}"
    return f"{text}\n\nEarlier in the answer: {previous}" if previous else text


def metrics(truth: list[bool], removed: list[bool]) -> dict:
    """Unsupported is the positive class: a removed sentence is a predicted 'unsupported'."""
    pos = sum(truth)
    neg = len(truth) - pos
    caught = sum(t and r for t, r in zip(truth, removed, strict=True))
    wrongly = sum(r and not t for t, r in zip(truth, removed, strict=True))
    recall = caught / pos if pos else 0.0
    false_rate = wrongly / neg if neg else 0.0
    return {"sentences": len(truth), "unsupported": pos, "balanced_accuracy": round(100 * (recall + 1 - false_rate) / 2, 2),
            "unsupported_caught": round(100 * recall, 2), "supported_wrongly_removed": round(100 * false_rate, 2)}


def auroc(truth: list[bool], scores: list[float]) -> float:
    """Chance that an unsupported sentence scores below a supported one (ties count half): how
    well a checker ranks, whatever its threshold."""
    bad = [s for s, t in zip(scores, truth, strict=True) if t]
    good = [s for s, t in zip(scores, truth, strict=True) if not t]
    if not bad or not good:
        return 0.0
    return round(sum((b < g) + 0.5 * (b == g) for b in bad for g in good) / (len(bad) * len(good)), 4)


IDS = Path(__file__).with_name("ragtruth_answer_ids.txt")


def pick(rows: list[dict], n: int, seed: int) -> list[dict]:
    """The measured answers (n=0), or n/2 answers with a marked span and n/2 without, at random."""
    if not n:
        wanted = IDS.read_text().split()
        by_id = {str(r["id"]): r for r in rows}
        return [by_id[i] for i in wanted]
    qa = [r for r in rows if r["task_type"] == "QA"]
    rng = random.Random(seed)
    bad = [r for r in qa if r["hallucination_labels"] != "[]"]
    good = [r for r in qa if r["hallucination_labels"] == "[]"]
    return rng.sample(bad, n // 2) + rng.sample(good, n // 2)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--model", required=True, help="HHEM ONNX: a file, a folder or a Hugging Face repository")
    parser.add_argument("--file", default="hhem-2.1-open-fp16.onnx", help="the file in that folder or repository")
    parser.add_argument("--tokenizer", default="google/flan-t5-base")
    parser.add_argument("--answers", type=int, default=0, help="0: the measured 100 answers; else a new random set")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--out", type=Path, help="write the scores per sentence here (JSON)")
    args = parser.parse_args()

    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download

    data = hf_hub_download("wandb/RAGTruth-processed", "data/test-00000-of-00001.parquet", repo_type="dataset")
    rows = pq.read_table(data).to_pylist()
    model = load_hhem(args.model, args.file, args.tokenizer)
    if model is None:
        sys.exit("could not load HHEM (see the warning above)")
    truth, alone, with_context, per_sentence = [], [], [], []
    started = time.monotonic()
    for row in pick(rows, args.answers, args.seed):
        sentences = labelled_sentences(row["output"], json.loads(row["hallucination_labels"]))
        for i, (text, bad) in enumerate(sentences):
            previous = sentences[i - 1][0] if i else ""
            a, c = model.score([(row["context"], text), (context_premise(row["query"], row["context"], previous), text)])
            truth.append(bad)
            alone.append(a < args.threshold)
            with_context.append(c < args.threshold)
            per_sentence.append({"id": row["id"], "sentence": text, "unsupported": bad, "alone": round(a, 4), "context": round(c, 4)})
    result = {"answers": args.answers or "measured set", "seed": args.seed, "threshold": args.threshold,
              "seconds_per_check": round((time.monotonic() - started) / max(2 * len(truth), 1), 3),
              "alone": metrics(truth, alone), "with_question_and_previous": metrics(truth, with_context),
              "auroc": {"alone": auroc(truth, [s["alone"] for s in per_sentence]),
                        "with_question_and_previous": auroc(truth, [s["context"] for s in per_sentence])}}
    print(json.dumps(result, indent=1))
    if args.out:
        args.out.write_text(json.dumps({"summary": result, "sentences": per_sentence}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
