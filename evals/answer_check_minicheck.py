"""Score MiniCheck on the RAGTruth sentences HHEM is measured on (evals/answer_check_ragtruth.py).

This is how MiniCheck was measured before it was removed from the answer check (docs/history.md, "Answer
check: HHEM", 2026-12-13). It needs the `verify` extra (MiniCheck and PyTorch) and NLTK's sentence
data, which MiniCheck uses to split long sources:

    uv run --extra verify --with pyarrow python evals/answer_check_minicheck.py

The same two premises are scored as for HHEM: the sources alone, and the sources with the question
and the answer's previous sentence.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from answer_check_ragtruth import auroc, context_premise, labelled_sentences, metrics, pick


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--model", default="flan-t5-large", help="MiniCheck model: flan-t5-large, roberta-large, ...")
    parser.add_argument("--answers", type=int, default=0, help="0: the measured 100 answers; else a new random set")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--out", type=Path, help="write the scores per sentence here (JSON)")
    args = parser.parse_args()

    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download
    from minicheck.minicheck import MiniCheck

    data = hf_hub_download("wandb/RAGTruth-processed", "data/test-00000-of-00001.parquet", repo_type="dataset")
    rows = pq.read_table(data).to_pylist()
    scorer = MiniCheck(model_name=args.model, cache_dir=None)
    truth, per_sentence = [], []
    started = time.monotonic()
    for row in pick(rows, args.answers, args.seed):
        sentences = labelled_sentences(row["output"], json.loads(row["hallucination_labels"]))
        texts = [text for text, _ in sentences]
        with_context = [context_premise(row["query"], row["context"], texts[i - 1] if i else "") for i in range(len(texts))]
        _, alone, _, _ = scorer.score(docs=[row["context"]] * len(texts), claims=texts)
        _, context, _, _ = scorer.score(docs=with_context, claims=texts)
        for (text, bad), a, c in zip(sentences, alone, context, strict=True):
            truth.append(bad)
            per_sentence.append({"id": row["id"], "sentence": text, "unsupported": bad, "alone": round(float(a), 4),
                                 "context": round(float(c), 4)})
    alone_scores = [s["alone"] for s in per_sentence]
    context_scores = [s["context"] for s in per_sentence]
    result = {"model": args.model, "answers": args.answers or "measured set", "threshold": args.threshold,
              "seconds_per_check": round((time.monotonic() - started) / max(2 * len(truth), 1), 3),
              "alone": metrics(truth, [s < args.threshold for s in alone_scores]),
              "with_question_and_previous": metrics(truth, [s < args.threshold for s in context_scores]),
              "auroc": {"alone": auroc(truth, alone_scores), "with_question_and_previous": auroc(truth, context_scores)}}
    print(json.dumps(result, indent=1))
    if args.out:
        args.out.write_text(json.dumps({"summary": result, "sentences": per_sentence}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
