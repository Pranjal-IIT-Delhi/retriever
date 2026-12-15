"""Where an answer was lost on the way to the extractor (evals/why_lost.py), offline: a fake embedder,
a fake cross-encoder and a tiny word-level tokenizer stand in for the models."""

import asyncio
import importlib.util
import sys
from pathlib import Path

from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace
from tokenizers.processors import TemplateProcessing

from retriever import evidence
from retriever.semantic import Embedder

EVALS = Path(__file__).resolve().parents[2] / "evals"


def load():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("why_lost", EVALS / "why_lost.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WORDS = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "who", "was", "the", "13th", "chief", "minister", "khokhar", "rain"]


def tiny_tokenizer() -> Tokenizer:
    tok = Tokenizer(WordLevel({w: i for i, w in enumerate(WORDS)}, unk_token="[UNK]"))
    tok.pre_tokenizer = Whitespace()
    tok.post_processor = TemplateProcessing(
        single="[CLS] $A [SEP]", pair="[CLS] $A [SEP] $B:1 [SEP]:1", special_tokens=[("[CLS]", 2), ("[SEP]", 3)]
    )
    return tok


class Model:
    """Scores a pair by whether the text names Khokhar; reads with the tiny tokenizer."""

    tokenizer = tiny_tokenizer()

    def score(self, pairs):
        return [float("Khokhar" in text) for _, text in pairs]


class RainEmbedder(Embedder):
    """A stand-in for a model: the more a text says "rain", the further it is from a query without it."""

    def _encode(self, texts):
        return [[t.lower().count("rain") + 0.01, 1.0] for t in texts]


QUESTION = "Who was the 13th chief minister?"
FILLER = [f"Paragraph {i} is about the weather and rain in the hills, with nothing on ministers at all." for i in range(6)]
ANSWER = "The 13th chief minister was Mohammad Nawaz Khokhar, who served one term in the assembly."
FIXTURE = {
    "id": "q13",
    "question": QUESTION,
    "expected": ["Khokhar"],
    "logged_queries": ["13th chief minister"],
    "searches": {
        "13th chief minister": [{"title": "Ministers", "url": "https://example.org/m", "snippet": "A list."}],
        QUESTION: [],
    },
    "pages": {"https://example.org/m": {
        "url": "https://example.org/m", "title": "Ministers", "text": "\n\n".join([*FILLER, ANSWER]),
    }},
}


def test_in_both_counts_the_passages_both_rankers_list():
    why = load()
    assert why.in_both([("a", 0), ("a", 5), ("b", 0)], [("b", 0), ("a", 5), ("c", 1)]) == 2
    assert why.in_both([("a", 0)], []) == 0


def test_pair_tokens_counts_each_side_and_says_whether_the_answer_survives_the_cut():
    why = load()
    text = " ".join(["rain"] * 20) + " khokhar"
    whole = why.pair_tokens(tiny_tokenizer(), "who was the chief minister", text, 512, ["Khokhar"])
    assert (whole["query"], whole["passage"], whole["pair"]) == (5, 21, 29)  # 3 special tokens
    assert whole["kept_chars"] == len(text) and whole["answer_kept"]
    cut = why.pair_tokens(tiny_tokenizer(), "who was the chief minister", text, 16, ["Khokhar"])
    assert cut["pair"] == 29  # counted before the cut
    assert cut["kept_chars"] < len(text) and not cut["answer_kept"]  # longest_first cut the passage's end


def test_ranked_lists_replay_hybrid_rank(settings, monkeypatch):
    why = load()
    monkeypatch.setattr(evidence, "load_embedder", lambda name: RainEmbedder())
    s = settings.model_copy(update={"bm25_candidates": 3, "passage_words": 30, "whole_page_words": 0})
    doc = evidence.Document(**FIXTURE["pages"]["https://example.org/m"])
    passages = why.split_all([doc], s)
    words, meaning, fused = why.ranked_lists(QUESTION, passages, s)
    assert len(words) == len(meaning) == 3
    assert fused == [evidence.passage_key(p) for p in evidence.hybrid_rank(QUESTION, passages, s)]
    both = why.in_both(words, meaning)
    assert set(fused[:both]) == set(words) & set(meaning)  # with RRF_K = 60, the shared ones come first


def test_without_an_embedder_the_lists_are_bm25_alone(settings):
    why = load()
    doc = evidence.Document(**FIXTURE["pages"]["https://example.org/m"])
    passages = why.split_all([doc], settings)
    words, meaning, fused = why.ranked_lists(QUESTION, passages, settings)
    assert meaning == [] and fused == words


def test_trace_ranks_the_answer_at_each_step_and_scores_every_passage(settings, monkeypatch):
    why = load()
    monkeypatch.setattr(evidence, "load_embedder", lambda name: RainEmbedder())
    s = settings.model_copy(update={"bm25_candidates": 2, "passage_words": 30, "rerank_candidates": 1, "whole_page_words": 0})
    t = asyncio.run(why.trace(FIXTURE, s, Model()))
    doc = evidence.Document(**FIXTURE["pages"]["https://example.org/m"])
    assert t["passages"] == len(why.split_all([doc], s)) > 2 and t["candidates"] <= 4 and t["rerank_candidates"] == 1
    [answer] = t["answers"]
    passages = why.split_all([doc], s)
    key = next(evidence.passage_key(p) for p in passages if "Khokhar" in p.text)
    words, meaning, fused = why.ranked_lists(t_focus := f"{QUESTION} 13th chief minister {QUESTION}", passages, s)
    assert t_focus and answer["bm25"] == words.index(key) + 1 == 1
    assert answer["meaning"] == (meaning.index(key) + 1 if key in meaning else None)
    assert answer["fused"] == fused.index(key) + 1
    assert answer["cross_encoder_in_all"] == 1 and answer["cross_encoder_in_candidates"] == 1
    assert answer["tokens"]["answer_kept"] and not answer["caption"]
    assert f"ranks: BM25 1, meaning {answer['meaning'] or '-'}, fused {answer['fused']}" in why.trace_report(t)


def test_trace_scores_against_the_query_the_run_uses(settings, monkeypatch):
    why = load()
    seen = []

    class Recording(Model):
        def score(self, pairs):
            seen.extend(q for q, _ in pairs)
            return super().score(pairs)

    s = settings.model_copy(update={"rerank_query": "question"})
    asyncio.run(why.trace(FIXTURE, s, Recording()))
    assert set(seen) == {QUESTION}
    seen.clear()
    asyncio.run(why.trace(FIXTURE, settings, Recording()))  # joined: the question and its queries
    assert set(seen) == {f"{QUESTION} 13th chief minister {QUESTION}"}


def test_both_sizes_lists_each_question(settings, monkeypatch):
    why = load()
    monkeypatch.setattr(evidence, "load_embedder", lambda name: RainEmbedder())
    s = settings.model_copy(update={"bm25_candidates": 3, "passage_words": 30, "whole_page_words": 0})
    [row] = asyncio.run(why.both_sizes([FIXTURE], s))
    doc = evidence.Document(**FIXTURE["pages"]["https://example.org/m"])
    assert row["id"] == "q13" and row["passages"] == len(why.split_all([doc], s)) and 0 <= row["in_both"] <= 3


def test_an_answer_that_reaches_the_extractor_is_not_reported(settings):
    why = load()
    assert asyncio.run(why.diagnose(FIXTURE, settings)) is None


def test_split_all_uses_the_caption_setting(settings):
    why = load()
    text = "\n\n".join([*FILLER, "Figure 5: Rain in the hills by month.", ANSWER])
    doc = evidence.Document(url="https://example.org/f", title="F", text=text)
    s = settings.model_copy(update={"passage_words": 30, "whole_page_words": 0})
    off = why.split_all([doc], s)
    on = why.split_all([doc], s.model_copy(update={"caption_context_words": 30}))
    assert not any(p.caption_start is not None for p in off)
    assert any(p.caption_start is not None and p.text.startswith("Figure 5:") for p in on)


def test_trace_scores_what_the_run_scores_with_the_page_title(settings):
    why = load()
    seen = []

    class Recording(Model):
        def score(self, pairs):
            seen.extend(t for _, t in pairs)
            return super().score(pairs)

    asyncio.run(why.trace(FIXTURE, settings.model_copy(update={"rank_with_title": True}), Recording()))
    assert seen and all(t.startswith("Ministers\n") for t in seen)
    seen.clear()
    asyncio.run(why.trace(FIXTURE, settings, Recording()))
    assert seen and not any(t.startswith("Ministers\n") for t in seen)
