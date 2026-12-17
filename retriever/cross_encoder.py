"""A small cross-encoder reranker run as ONNX: onnxruntime and `tokenizers`, no PyTorch.

A cross-encoder reads a query and a text together and scores how well the text answers the query.
It is slower than BM25 or embeddings (it reads every pair) but much better at ordering a short list,
so it runs only on candidates already picked: the merged search results before the page cut, and
the BM25 and meaning candidates before the passage cut (retriever/evidence.py).

    model = load_cross_encoder("jinaai/jina-reranker-v1-turbo-en", "onnx/model_int8.onnx", "")
    model.score([("Who was the 13th chief minister?", "| 13 | Mohammad Nawaz Khokhar | 1993 |")])

Any Hugging Face cross-encoder with an ONNX export and a tokenizer.json works: the session is fed
only the inputs it declares, and a one-logit head (MS MARCO MiniLM, mxbai, jina) is used as is while
a two-logit head gives the probability of the second class. Scores order a list; they are not
comparable across models. evals/rerank_bench.py compares models on the saved discovery fixtures.
"""

from __future__ import annotations

import itertools
import logging
import re
import threading
from functools import cache
from pathlib import Path

import numpy as np

from .hhem import _resolve

logger = logging.getLogger("retriever.cross_encoder")

MAX_TOKENS = 512  # pairs longer than this lose words from the longer side (passages are ~120 words)
# A table section (retriever/evidence.py) leaves this many of MAX_TOKENS for the query and the pair's
# special tokens: the joined query of a question and its two searches is about 70 tokens, a
# follow-up's up to about 120.
QUERY_ROOM = 128
# One pair a run. The int8 export quantizes its activations dynamically: each DynamicQuantizeLinear
# sets its scale from the whole input tensor, so in a batch a pair's score depends on the other pairs
# and their padding (up to 0.18 apart against batches of 16 on the fixtures, and the top 8 passages
# changed on 6 of 8 questions). Alone, a score depends only on its own pair. On 2 cores, all
# candidates of a choice take 1.26 s like this, 0.83 s in batches of 4 (12 fixture questions); the
# unquantized export, which batches without the effect, takes 1.65 s even in batches of 4.
BATCH = 1


class CrossEncoder:
    def __init__(self, session, tokenizer, name: str = "", max_tokens: int = MAX_TOKENS, batch: int = BATCH) -> None:
        self.session = session
        self.tokenizer = tokenizer
        self.name = name
        self.batch = batch
        self.inputs = [i.name for i in session.get_inputs()]
        self.pad_id = _pad_id(tokenizer)
        self.counter = TokenCounter(tokenizer)  # a copy made before truncation is set on the original
        tokenizer.enable_truncation(max_tokens, strategy="longest_first")
        tokenizer.no_padding()  # batches are padded here, after sorting by length
        self._running = threading.Lock()

    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        """A relevance score for each (query, text) pair; higher is more relevant.

        Pairs are scored one at a time by default (BATCH: a dynamically quantized model's score
        would otherwise depend on the other pairs in its batch). With a larger `batch`, pairs of
        similar length go together, so a short pair is not padded to the length of a long one; for a
        model without dynamic quantization padding is masked and the scores are the same in any
        order. One batch runs at a time, because sub-questions that score at once would only share
        the same CPU cores."""
        if not pairs:
            return []
        encodings = self.tokenizer.encode_batch(pairs)
        order = sorted(range(len(encodings)), key=lambda i: len(encodings[i].ids))
        scores = [0.0] * len(pairs)
        for start in range(0, len(order), self.batch):
            chunk = order[start : start + self.batch]
            width = max(len(encodings[i].ids) for i in chunk)
            arrays = {
                "input_ids": [_pad(encodings[i].ids, width, self.pad_id) for i in chunk],
                "attention_mask": [_pad(encodings[i].attention_mask, width, 0) for i in chunk],
                "token_type_ids": [_pad(encodings[i].type_ids, width, 0) for i in chunk],
            }
            feed = {name: np.array(arrays[name], dtype=np.int64) for name in self.inputs if name in arrays}
            with self._running:
                logits = np.asarray(self.session.run(None, feed)[0], dtype=np.float64)
            for i, value in zip(chunk, _relevance(logits.reshape(len(chunk), -1))):
                scores[i] = value
        return scores


class TokenCounter:
    """Text measured in a tokenizer's own tokens, never truncated: how much of a passage the
    cross-encoder reads (retriever/evidence.py sizes table sections with it)."""

    def __init__(self, tokenizer) -> None:
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_str(tokenizer.to_str())
        self._tokenizer.no_truncation()
        self._tokenizer.no_padding()

    def count(self, text: str) -> int:
        return len(self._tokenizer.encode(text, add_special_tokens=False).ids) if text else 0

    def cut(self, text: str, tokens: int) -> str:
        """The start of `text` that holds its first `tokens` tokens."""
        offsets = self._tokenizer.encode(text, add_special_tokens=False).offsets if text else []
        if len(offsets) <= tokens:
            return text
        return text[: offsets[tokens - 1][1]] if tokens > 0 else ""


class TokenEstimate:
    """A stand-in for TokenCounter when no cross-encoder tokenizer is loaded (rerank off, or the
    model unavailable): every run of letters or digits and every other character counts as one
    token, about what a WordPiece tokenizer gives for table text."""

    _PIECE = re.compile(r"\w+|[^\w\s]")

    def count(self, text: str) -> int:
        return len(self._PIECE.findall(text))

    def cut(self, text: str, tokens: int) -> str:
        if tokens <= 0:
            return ""
        ends = [m.end() for m in itertools.islice(self._PIECE.finditer(text), tokens)]
        return text if len(ends) < tokens else text[: ends[-1]]


def _pad(values: list[int], width: int, pad: int) -> list[int]:
    return list(values) + [pad] * (width - len(values))


def _relevance(logits: np.ndarray) -> list[float]:
    if logits.shape[1] == 1:
        return [float(x) for x in logits[:, 0]]
    exp = np.exp(logits - logits.max(axis=1, keepdims=True))
    return [float(x) for x in exp[:, -1] / exp.sum(axis=1)]


_PAD_TOKENS = ("[PAD]", "<pad>")


def _pad_token(tokenizer) -> str:
    padding = tokenizer.padding
    if padding:
        return padding["pad_token"]
    return next((t for t in _PAD_TOKENS if tokenizer.token_to_id(t) is not None), "[PAD]")


def _pad_id(tokenizer) -> int:
    padding = tokenizer.padding
    if padding:
        return padding["pad_id"]
    token_id = tokenizer.token_to_id(_pad_token(tokenizer))
    return 0 if token_id is None else token_id


_LOADING = threading.Lock()


def load_cross_encoder(model: str, filename: str, tokenizer: str = "") -> CrossEncoder | None:
    """The model, downloaded once; None (with one warning) if it cannot be loaded. `model` and
    `tokenizer` are a local file or folder, "owner/name" or "owner/name@commit"; an empty
    `tokenizer` means the model's own tokenizer.json. Sub-questions running at once share one load."""
    with _LOADING:
        return _load(model, filename, tokenizer)


load_cross_encoder.cache_clear = lambda: _load.cache_clear()  # type: ignore[attr-defined]


@cache
def _load(model: str, filename: str, tokenizer: str) -> CrossEncoder | None:
    try:
        import onnxruntime
        from tokenizers import Tokenizer

        model_file = _resolve(model, filename)
        if not tokenizer:  # the model's own: beside a local file, or in the same folder or repository
            tokenizer = str(Path(model).expanduser().parent) if Path(model).expanduser().is_file() else model
        tokenizer_file = _resolve(tokenizer, "tokenizer.json")
        options = onnxruntime.SessionOptions()
        options.log_severity_level = 3
        session = onnxruntime.InferenceSession(model_file, options, providers=["CPUExecutionProvider"])
        return CrossEncoder(session, Tokenizer.from_file(tokenizer_file), name=f"{model}/{filename}")
    except Exception as exc:  # no network, a bad name, a file that is not a cross-encoder
        logger.warning("reranker %s/%s unavailable (%s); keeping the order without it", model, filename, exc)
        return None
