"""HHEM-2.1-Open: a small model that scores whether a premise supports a hypothesis.

Used by the answer check (retriever/grounding.py) in place of a model call. HHEM-2.1-Open is
Vectara's hallucination model (Apache-2.0): the FLAN-T5-base encoder with a two-way head, trained
to tell "consistent" from "hallucinated". It runs here as ONNX through onnxruntime, with the
FLAN-T5-base tokenizer through the `tokenizers` library, so no PyTorch is needed.

    hhem = load_hhem(settings.hhem_model, settings.hhem_file, settings.hhem_tokenizer)
    hhem.score([("The Falcon kite has a wingspan of 3.2 metres.", "The Falcon's wingspan is 3.2 m.")])  # [0.9...]

The score is the probability of "consistent", between 0 and 1. Measured on RAGTruth (2026-12-12,
docs/history.md): with the question and the previous statement in the premise, HHEM at 0.5 matched the
LLM answer check it replaced. The fp16 export agreed with the PyTorch model on 99.7% of verdicts.
"""

from __future__ import annotations

import logging
from functools import cache
from pathlib import Path

import numpy as np

logger = logging.getLogger("retriever.hhem")

# The template HHEM-2.1-Open was trained with (configuration_hhem_v2.py upstream). The leading
# "<pad>" is part of it: the tokenizer turns it into the pad token, id 0.
PROMPT = "<pad> Determine if the hypothesis is true given the premise?\n\nPremise: {premise}\n\nHypothesis: {hypothesis}"


class HHEM:
    def __init__(self, session, tokenizer, name: str = "") -> None:
        self.session = session
        self.tokenizer = tokenizer
        self.name = name
        tokenizer.no_padding()
        tokenizer.no_truncation()  # HHEM-2.1 has no length cap (T5's relative positions)

    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        """For each (premise, hypothesis), the probability that the premise supports the hypothesis.
        One pair at a time, as the model was measured; a pair takes about 0.2 s on four CPU cores."""
        scores = []
        for premise, hypothesis in pairs:
            ids = self.tokenizer.encode(PROMPT.format(premise=premise, hypothesis=hypothesis)).ids
            feed = {"input_ids": np.array([ids], dtype=np.int64), "attention_mask": np.ones((1, len(ids)), dtype=np.int64)}
            logits = np.asarray(self.session.run(None, feed)[0], dtype=np.float64).reshape(-1)[:2]
            exp = np.exp(logits - logits.max())
            scores.append(float(exp[1] / exp.sum()))
        return scores


def _resolve(name: str, filename: str) -> str:
    """A local file, a file inside a local folder, or a file in a Hugging Face repository, given as
    "owner/name" or pinned to one revision as "owner/name@commit" (the default is pinned, so a
    later change to the repository cannot change the model without a release of retriever)."""
    path = Path(name).expanduser()
    if path.is_file():
        return str(path)
    if path.is_dir():
        return str(path / filename)
    from huggingface_hub import hf_hub_download, try_to_load_from_cache

    repo, _, revision = name.partition("@")
    # a file already downloaded is used without asking Hugging Face first: that check costs 0.3 to
    # 0.8 s on every load, before the first passage can be ranked
    cached = try_to_load_from_cache(repo, filename, revision=revision or None)
    if isinstance(cached, str):
        return cached
    return hf_hub_download(repo, filename, revision=revision or None)


@cache
def load_hhem(model: str, filename: str, tokenizer: str) -> HHEM | None:
    """The model, downloaded once; None (with one warning) if it cannot be loaded. The caller then
    shows the answer as not checked: there is no fallback to another checker."""
    if not model:
        logger.warning("the answer check is off: no HHEM model is set (RETRIEVER_HHEM_MODEL)")
        return None
    try:
        import onnxruntime
        from tokenizers import Tokenizer

        model_file = _resolve(model, filename)
        tokenizer_file = _resolve(tokenizer, "tokenizer.json")
        options = onnxruntime.SessionOptions()
        options.log_severity_level = 3
        session = onnxruntime.InferenceSession(model_file, options, providers=["CPUExecutionProvider"])
        return HHEM(session, Tokenizer.from_file(tokenizer_file), name=f"{model}/{filename}")
    except Exception as exc:  # no package, no network, a bad name
        logger.warning("the answer check is off (could not load HHEM from %s/%s: %s)", model, filename, exc)
        return None
