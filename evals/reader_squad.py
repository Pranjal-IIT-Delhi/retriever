"""How good is an extractive reader? Exact match and F1 on a fixed sample of SQuAD 2.0 dev questions.

About half of SQuAD 2.0's questions have no answer in their passage, so the score also says
whether the reader keeps quiet when it should (framework mode relies on that).

    uv run --extra framework --with pyarrow python evals/reader_squad.py 600 \\
        onnx-community/roberta-base-squad2-ONNX:onnx/model_fp16.onnx \\
        onnx-community/tinyroberta-squad2-ONNX:onnx/model.onnx

Each model is given as repo:file on Hugging Face. The sample is the same every run (seed 0).
Measured 2026-12-12 on a 4-core CPU, 600 questions (F1 / ms per question): roberta-base fp16
84.0 / 274, roberta-base fp32 84.0 / 235, roberta-base int8 83.5 / 90, tinyroberta fp32 82.2 /
144, tinyroberta int8 82.7 / 35, deberta-v3-base fp32 (holisticon export, 736 MB) 86.8 / 248.
"""

from __future__ import annotations

import collections
import re
import string
import sys
import time

DATASET = ("rajpurkar/squad_v2", "squad_v2/validation-00000-of-00001.parquet")


def normalize(text: str) -> str:
    """The official SQuAD normalisation: lower case, no punctuation, no articles, single spaces."""
    text = "".join(ch for ch in text.lower() if ch not in set(string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", text).split())


def f1(prediction: str, gold: str) -> float:
    p, g = normalize(prediction).split(), normalize(gold).split()
    if not p or not g:
        return float(p == g)  # "no answer" is right only when there is none
    common = sum((collections.Counter(p) & collections.Counter(g)).values())
    if not common:
        return 0.0
    precision, recall = common / len(p), common / len(g)
    return 2 * precision * recall / (precision + recall)


def score(prediction: str, golds: list[str]) -> tuple[float, float]:
    golds = golds or [""]
    return max(float(normalize(prediction) == normalize(g)) for g in golds), max(f1(prediction, g) for g in golds)


def main() -> None:
    import numpy as np
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download

    from retriever.reader import load_reader

    n, models = int(sys.argv[1]), sys.argv[2:]
    rows = pq.read_table(hf_hub_download(DATASET[0], DATASET[1], repo_type="dataset")).to_pylist()
    sample = [rows[i] for i in np.random.default_rng(0).choice(len(rows), n, replace=False)]
    for spec in models:
        repo, file = spec.split(":", 1)
        reader = load_reader(repo, file)
        if reader is None:
            print(f"{spec}: could not be loaded")
            continue
        em = f = 0.0
        started = time.perf_counter()
        for ex in sample:
            spans = reader.read(ex["question"], [ex["context"]])
            e, s = score(spans[0].text if spans else "", ex["answers"]["text"])
            em, f = em + e, f + s
        ms = 1000 * (time.perf_counter() - started) / n
        print(f"{spec:60} EM {100 * em / n:5.1f}  F1 {100 * f / n:5.1f}  {ms:5.0f} ms/question", flush=True)


if __name__ == "__main__":
    main()
