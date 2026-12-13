"""A small extractive reader: finds the span of a passage that answers a short question.

Used by the framework mode (retriever/framework.py) to fill template slots without the main
model. The reader is a SQuAD 2.0 model, trained to answer "not in this passage" too, run with
onnxruntime (no PyTorch). Its answer is a span of the passage, so a slot value is copied from
the source by construction; the quote shown is the sentence around it.

    reader = load_reader(settings)
    spans = reader.read("What is the wingspan of the Falcon kite?", ["The Falcon kite has a wingspan of 3.2 metres."])

Install with `pip install "retriever[framework]"`; the model downloads once from Hugging Face.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import cache

import numpy as np

logger = logging.getLogger("retriever.reader")

MAX_TOKENS = 384  # the window the SQuAD models were trained with
STRIDE = 128  # overlap between windows of a long passage
MAX_ANSWER_TOKENS = 30


@dataclass
class Span:
    text: str
    passage: int  # index into the passages given to `read`
    start: int  # character offsets in that passage
    end: int
    score: float  # best span logit minus the "no answer" logit: above 0, the model thinks the passage answers


class Reader:
    def __init__(self, session, tokenizer, name: str = "") -> None:
        self.session = session
        self.tokenizer = tokenizer
        self.name = name
        self.inputs = {i.name for i in session.get_inputs()}
        tokenizer.enable_truncation(MAX_TOKENS, stride=STRIDE, strategy="only_second")
        tokenizer.no_padding()

    def read(self, question: str, passages: list[str], min_score: float = 0.0, batch: int = 8) -> list[Span]:
        """The best span of each passage that answers the question, best first (none below `min_score`)."""
        windows = []  # (passage index, encoding)
        for i, text in enumerate(passages):
            encoding = self.tokenizer.encode(question, text)
            windows += [(i, e) for e in [encoding, *encoding.overflowing]]
        best: dict[int, Span] = {}
        for k in range(0, len(windows), batch):
            group = windows[k : k + batch]
            start_logits, end_logits = self._run([e for _, e in group])
            for (i, encoding), starts, ends in zip(group, start_logits, end_logits, strict=True):
                span = self._best_span(passages[i], i, encoding, starts, ends)
                if span and span.score >= min_score and (i not in best or span.score > best[i].score):
                    best[i] = span
        return sorted(best.values(), key=lambda s: -s.score)

    def _run(self, encodings) -> tuple[np.ndarray, np.ndarray]:
        width = max(len(e.ids) for e in encodings)
        pad = self.tokenizer.padding["pad_id"] if self.tokenizer.padding else (self.tokenizer.token_to_id("<pad>") or 0)
        ids = np.full((len(encodings), width), pad, dtype=np.int64)
        mask = np.zeros((len(encodings), width), dtype=np.int64)
        for row, e in enumerate(encodings):
            ids[row, : len(e.ids)] = e.ids
            mask[row, : len(e.ids)] = 1
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        start, end = self.session.run(None, {k: v for k, v in feed.items() if k in self.inputs})[:2]
        return start, end

    @staticmethod
    def _best_span(text: str, index: int, encoding, starts: np.ndarray, ends: np.ndarray) -> Span | None:
        n = len(encoding.ids)
        context = [t for t in range(n) if encoding.sequence_ids[t] == 1]
        if not context:
            return None
        null = float(starts[0] + ends[0])  # the first token stands for "no answer"
        lo, hi = context[0], context[-1]
        s, e = starts[lo : hi + 1], ends[lo : hi + 1]
        scores = s[:, None] + e[None, :]  # every (start, end) pair in the context
        length = np.arange(len(s))
        valid = (length[None, :] >= length[:, None]) & (length[None, :] - length[:, None] < MAX_ANSWER_TOKENS)
        scores = np.where(valid, scores, -np.inf)
        i, j = np.unravel_index(int(np.argmax(scores)), scores.shape)
        a, b = encoding.offsets[lo + i][0], encoding.offsets[lo + j][1]
        answer = text[a:b].strip()
        if not answer:
            return None
        return Span(text=answer, passage=index, start=a, end=b, score=float(scores[i, j]) - null)


@cache
def load_reader(repo: str, filename: str) -> Reader | None:
    """The reader model, downloaded once; None (with one warning) if it cannot be loaded."""
    if not repo:
        return None
    try:
        import onnxruntime
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        model = hf_hub_download(repo, filename)
        tokenizer_file = hf_hub_download(repo, "tokenizer.json")
        options = onnxruntime.SessionOptions()
        options.log_severity_level = 3
        session = onnxruntime.InferenceSession(model, options, providers=["CPUExecutionProvider"])
        return Reader(session, Tokenizer.from_file(tokenizer_file), name=f"{repo}/{filename}")
    except Exception as exc:  # no package, no network, a bad name: the caller falls back to the model
        logger.warning("the reader is off (could not load %s/%s: %s)", repo, filename, exc)
        return None


def sentence_around(text: str, start: int, end: int) -> tuple[int, int]:
    """Offsets of the sentence (or line) holding text[start:end], so a span is quoted with its context."""
    from .evidence import sentence_spans

    for a, b in sentence_spans(text):
        if a <= start < b:
            return a, max(b, end)
    return start, end
