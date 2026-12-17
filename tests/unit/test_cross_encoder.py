"""The ONNX cross-encoder reranker (retriever/cross_encoder.py) and where it is used: the pages
before the cut (search.pick_pages) and the passages before the cut (evidence.rerank).

No model is downloaded: a tiny word-level tokenizer and a fake session stand in for it. To try a
real export, run evals/rerank_bench.py on saved fixtures."""

import numpy as np
import pytest
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace
from tokenizers.processors import TemplateProcessing

from retriever import evidence, search
from retriever.cross_encoder import CrossEncoder, load_cross_encoder
from retriever.models import Passage, SearchHit

WORDS = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "who", "chief", "minister", "13", "khokhar", "rain", "the", "name"]


def tiny_tokenizer() -> Tokenizer:
    tok = Tokenizer(WordLevel({w: i for i, w in enumerate(WORDS)}, unk_token="[UNK]"))
    tok.pre_tokenizer = Whitespace()
    tok.post_processor = TemplateProcessing(
        single="[CLS] $A [SEP]", pair="[CLS] $A [SEP] $B:1 [SEP]:1", special_tokens=[("[CLS]", 2), ("[SEP]", 3)]
    )
    return tok


class Input:
    def __init__(self, name):
        self.name = name


class FakeSession:
    """Scores a pair by how often "khokhar" (id 8) appears; `classes` 2 gives a two-logit head."""

    def __init__(self, inputs=("input_ids", "attention_mask", "token_type_ids"), classes=1):
        self.input_names = inputs
        self.classes = classes
        self.feeds = []

    def get_inputs(self):
        return [Input(n) for n in self.input_names]

    def run(self, _outputs, feed):
        self.feeds.append(feed)
        hits = (feed["input_ids"] == 8).sum(axis=1).astype(np.float32)
        if self.classes == 1:
            return [hits[:, None]]
        return [np.stack([-hits, hits], axis=1)]


def test_scores_pairs_in_batches_with_padding_and_only_the_declared_inputs():
    session = FakeSession(inputs=("input_ids", "attention_mask"))
    model = CrossEncoder(session, tiny_tokenizer(), batch=2)
    scores = model.score([("who", "khokhar khokhar"), ("who", "rain"), ("who the name", "khokhar")])
    assert scores == [2.0, 0.0, 1.0]
    assert len(session.feeds) == 2  # two batches
    first = session.feeds[0]
    assert set(first) == {"input_ids", "attention_mask"}  # no token_type_ids: the model does not take them
    assert first["input_ids"].shape == first["attention_mask"].shape  # padded to one length
    assert first["input_ids"].dtype == np.int64


def test_token_type_ids_are_fed_when_declared_and_mark_the_second_text():
    session = FakeSession()
    CrossEncoder(session, tiny_tokenizer()).score([("who", "khokhar rain")])
    types = session.feeds[0]["token_type_ids"][0].tolist()
    assert types == [0, 0, 0, 1, 1, 1]  # [CLS] who [SEP] | khokhar rain [SEP]


def test_a_two_logit_head_gives_the_probability_of_the_second_class():
    scores = CrossEncoder(FakeSession(classes=2), tiny_tokenizer()).score([("who", "khokhar"), ("who", "rain")])
    assert scores[0] == pytest.approx(1 / (1 + np.exp(-2)))
    assert scores[1] == pytest.approx(0.5)


def test_long_pairs_are_cut_to_the_token_limit():
    session = FakeSession()
    CrossEncoder(session, tiny_tokenizer(), max_tokens=8).score([("who", " ".join(["rain"] * 50))])
    assert session.feeds[0]["input_ids"].shape == (1, 8)


def test_a_model_that_cannot_load_is_none_with_one_warning(tmp_path, caplog):
    load_cross_encoder.cache_clear()
    assert load_cross_encoder(str(tmp_path / "missing.onnx"), "model.onnx", str(tmp_path)) is None
    assert "unavailable" in caplog.text


def test_a_local_file_finds_the_tokenizer_beside_it(tmp_path, monkeypatch):
    (tmp_path / "model.onnx").write_bytes(b"")
    tiny_tokenizer().save(str(tmp_path / "tokenizer.json"))
    import onnxruntime

    monkeypatch.setattr(onnxruntime, "InferenceSession", lambda *a, **k: FakeSession())
    load_cross_encoder.cache_clear()
    model = load_cross_encoder(str(tmp_path / "model.onnx"), "model.onnx", "")
    load_cross_encoder.cache_clear()
    assert model is not None and model.score([("who", "khokhar")]) == [1.0]


class KeywordModel:
    """Scores a text by how often it says "Khokhar"."""

    def __init__(self):
        self.pairs = []

    def score(self, pairs):
        self.pairs += pairs
        return [float(text.lower().count("khokhar")) for _, text in pairs]


@pytest.fixture
def keyword_model(monkeypatch):
    model = KeywordModel()
    monkeypatch.setattr(search, "load_cross_encoder", lambda *a: model)
    monkeypatch.setattr(evidence, "load_cross_encoder", lambda *a: model)
    return model


def hits(n, answer_at=None):
    return [SearchHit(title=f"Page {i}", url=f"https://site{i}.org/p", snippet="Khokhar" if i == answer_at else "other",
                      provider="exa") for i in range(1, n + 1)]


async def test_pages_off_keeps_the_search_order_and_does_not_load_a_model(settings, monkeypatch):
    monkeypatch.setattr(search, "load_cross_encoder", lambda *a: pytest.fail("loaded a model"))
    settings.pages_per_subquestion = 3
    chosen = await search.pick_pages("q", [hits(10, answer_at=8)], settings)
    assert [h.title for h in chosen] == ["Page 1", "Page 2", "Page 3"]


async def test_page_rerank_brings_a_low_result_whose_snippet_answers_into_the_pages_read(settings, keyword_model):
    settings.pages_per_subquestion, settings.page_rerank, settings.page_rerank_candidates = 3, "onnx", 15
    chosen = await search.pick_pages("who was the 13th chief minister", [hits(10, answer_at=8)], settings)
    assert chosen[0].title == "Page 8" and len(chosen) == 3
    assert len(keyword_model.pairs) == 10  # every merged candidate, not only the first three
    assert "site8.org/p" in keyword_model.pairs[7][1] and "Khokhar" in keyword_model.pairs[7][1]


async def test_fused_page_order_keeps_the_top_search_result_and_moves_the_answer_up(settings, keyword_model):
    settings.pages_per_subquestion, settings.page_rerank = 5, "fuse"
    chosen = await search.pick_pages("q", [hits(10, answer_at=8)], settings)
    assert [h.title for h in chosen] == ["Page 1", "Page 2", "Page 3", "Page 8", "Page 4"]


async def test_page_rerank_scores_only_the_candidates_and_skips_a_single_result(settings, keyword_model):
    settings.pages_per_subquestion, settings.page_rerank, settings.page_rerank_candidates = 3, "onnx", 5
    await search.pick_pages("q", [hits(10, answer_at=8)], settings)
    assert len(keyword_model.pairs) == 5  # the answer at rank 8 is outside the candidates
    keyword_model.pairs.clear()
    assert len(await search.pick_pages("q", [hits(1)], settings)) == 1
    assert keyword_model.pairs == []  # nothing to order


async def test_page_rerank_without_a_model_keeps_the_search_order(settings, monkeypatch):
    monkeypatch.setattr(search, "load_cross_encoder", lambda *a: None)
    settings.pages_per_subquestion, settings.page_rerank = 2, "onnx"
    chosen = await search.pick_pages("q", [hits(10, answer_at=8)], settings)
    assert [h.title for h in chosen] == ["Page 1", "Page 2"]


async def test_onnx_passage_rerank_reads_the_table_header_but_keeps_the_text(settings, keyword_model):
    settings.rerank = "onnx"
    plain = Passage(url="u", text="rain rain", start=0)
    row = Passage(url="u", text="| 13 | 1993 |", start=40, context="Chief ministers; | No. | Name Khokhar |")
    ranked = await evidence.rerank("who", [plain, row], settings)
    assert ranked[0].text == "| 13 | 1993 |" and ranked[0].context
    assert keyword_model.pairs[1][1].startswith("Chief ministers")


async def test_rerank_off_and_auto_without_sentence_transformers_leave_the_order(settings, monkeypatch):
    passages = [Passage(url="u", text="a", start=0), Passage(url="u", text="b", start=5)]
    assert await evidence.rerank("q", passages, settings) == passages  # off
    monkeypatch.setattr(evidence, "_cross_encoder", lambda name: None)
    settings.rerank = "auto"
    assert await evidence.rerank("q", passages, settings) == passages



def test_sub_questions_loading_at_once_share_one_load(tmp_path, monkeypatch):
    import threading
    import time

    (tmp_path / "model.onnx").write_bytes(b"")
    tiny_tokenizer().save(str(tmp_path / "tokenizer.json"))
    import onnxruntime

    loads = []

    def slow_session(*a, **k):
        loads.append(1)
        time.sleep(0.05)
        return FakeSession()

    monkeypatch.setattr(onnxruntime, "InferenceSession", slow_session)
    load_cross_encoder.cache_clear()
    threads = [threading.Thread(target=load_cross_encoder, args=(str(tmp_path / "model.onnx"), "model.onnx", ""))
               for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    load_cross_encoder.cache_clear()
    assert len(loads) == 1


def test_batches_group_pairs_of_similar_length_and_keep_the_scores_in_order():
    session = FakeSession()
    model = CrossEncoder(session, tiny_tokenizer(), batch=2)
    pairs = [("who", "khokhar " * 9), ("who", "rain"), ("who", "khokhar " * 8), ("who", "khokhar")]
    assert model.score(pairs) == [9.0, 0.0, 8.0, 1.0]
    widths = [feed["input_ids"].shape[1] for feed in session.feeds]
    assert widths == [5, 13]  # the two short pairs together, the two long ones together
    short = session.feeds[0]
    assert short["attention_mask"].tolist() == [[1, 1, 1, 1, 1]] * 2
    assert model.score([]) == [] and len(session.feeds) == 2


class BatchScaledSession(FakeSession):
    """Like a dynamically quantized model: a pair's score depends on the largest count in its batch."""

    def run(self, _outputs, feed):
        self.feeds.append(feed)
        hits = (feed["input_ids"] == 8).sum(axis=1).astype(np.float32)
        return [(hits / (1 + hits.max()))[:, None]]


def test_by_default_a_score_does_not_depend_on_the_other_pairs():
    pairs = [("who", "khokhar"), ("who", "khokhar " * 9), ("who", "rain")]
    together = CrossEncoder(BatchScaledSession(), tiny_tokenizer()).score(pairs)
    alone = [CrossEncoder(BatchScaledSession(), tiny_tokenizer()).score([pair])[0] for pair in pairs]
    assert together == alone
    batched = CrossEncoder(BatchScaledSession(), tiny_tokenizer(), batch=3).score(pairs)
    assert batched[0] != alone[0]  # what one batch of all three did


def test_padding_does_not_change_a_score():
    tok = tiny_tokenizer()
    alone = CrossEncoder(FakeSession(), tok).score([("who", "khokhar")])
    mixed = CrossEncoder(FakeSession(), tiny_tokenizer(), batch=4).score([("who", "khokhar"), ("who", "rain " * 30)])
    assert alone[0] == mixed[0]


async def test_rerank_candidates_scores_only_the_best_and_keeps_the_rest_after(settings, keyword_model):
    s = settings.model_copy(update={"rerank": "onnx", "rerank_candidates": 2})
    passages = [Passage(url=f"u{i}", text=t, start=0) for i, t in enumerate(["rain", "the khokhar", "khokhar khokhar", "khokhar khokhar khokhar"])]
    ranked = await evidence.rerank("who", passages, s)
    assert [p.url for p in ranked] == ["u1", "u0", "u2", "u3"]  # only the first two were scored


async def test_page_rerank_orders_the_results_even_when_all_of_them_are_tried(settings, keyword_model):
    """2026-12-15 fixtures: with page_candidates (15) passed as the cut, a search with 15 results or
    fewer skipped the reranker (15 of 20 SimpleQA, 17 of 28 web30 questions at standard depth), so
    pages were read in search order: 1715 lost its PDF at rank 8 of 9 at quick depth."""
    settings.page_rerank, settings.page_rerank_candidates = "onnx", 20
    chosen = await search.pick_pages("who", [hits(9, answer_at=8)], settings, limit=10)
    assert len(chosen) == 9 and chosen[0].title == "Page 8"
    assert len(keyword_model.pairs) == 9


async def test_by_default_the_cross_encoder_scores_every_candidate(settings, keyword_model):
    """2026-12-16, cmp-lfp-nmc: the fused order puts every passage both rankers list first, so a cut to
    the best 20 never let the cross-encoder hear the passage with both chemistries' cycle counts
    (24th of 35) or the one only BM25 listed (energy density, 27th)."""
    assert settings.rerank_candidates == 0
    s = settings.model_copy(update={"rerank": "onnx"})
    passages = [Passage(url=f"u{i}", text=t, start=0)
                for i, t in enumerate(["rain"] * 25 + ["khokhar khokhar khokhar"])]
    ranked = await evidence.rerank("who", passages, s)
    assert ranked[0].url == "u25"  # last of 26 candidates, scored and first


# --- counting what the cross-encoder reads (table sections, gen-066, 2026-12-17) ---------------


def test_the_token_counter_counts_past_the_limit_while_the_model_still_cuts():
    model = CrossEncoder(FakeSession(), tiny_tokenizer(), max_tokens=8)
    text = " ".join(["khokhar"] * 20)
    assert model.counter.count(text) == 20  # no special tokens, no truncation
    assert model.counter.count("") == 0
    assert len(model.tokenizer.encode("who", text).ids) == 8  # the model itself still reads 8
    assert model.counter.cut("who the name rain", 2) == "who the" and model.counter.cut("who", 5) == "who"
    assert model.counter.cut("who the", 0) == ""


def test_the_estimate_counts_words_and_marks():
    from retriever.cross_encoder import TokenEstimate

    ruler = TokenEstimate()
    assert ruler.count("| 13 | Mohammad Nawaz Khokhar | 1993–1996 |") == 11
    assert ruler.cut("| 13 | Mohammad Nawaz", 3) == "| 13 |" and ruler.cut("a b", 9) == "a b" and ruler.cut("a", 0) == ""


def test_tables_are_measured_with_the_cross_encoders_tokenizer_when_it_reranks(settings, monkeypatch):
    from retriever.cross_encoder import TokenEstimate

    model = CrossEncoder(FakeSession(), tiny_tokenizer())
    monkeypatch.setattr(evidence, "load_cross_encoder", lambda *a: model)
    assert isinstance(evidence.table_ruler(settings), TokenEstimate)  # rerank off: an estimate
    settings.rerank = "onnx"
    assert evidence.table_ruler(settings) is model.counter
    monkeypatch.setattr(evidence, "load_cross_encoder", lambda *a: None)
    assert isinstance(evidence.table_ruler(settings), TokenEstimate)  # the model would not load
    settings.table_sections = False
    assert evidence.table_ruler(settings) is None  # tables split like prose
