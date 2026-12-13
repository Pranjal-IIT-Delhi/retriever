"""HHEM-2.1-Open as the answer checker: prompt, scoring and loading (retriever/hhem.py).

The model itself is not downloaded in these tests. To run the last test against the real
export, set RETRIEVER_TEST_HHEM to the .onnx file (the tokenizer comes from Hugging Face)."""

import os
import re

import numpy as np
import pytest

from retriever import hhem
from retriever.config import Settings
from retriever.hhem import HHEM, PROMPT, load_hhem


class FakeTokenizer:
    def __init__(self):
        self.texts = []

    def no_padding(self):
        pass

    def no_truncation(self):
        pass

    def encode(self, text):
        self.texts.append(text)

        class Encoding:
            def __init__(self):
                self.ids = [0, 5, 6, 1]

        return Encoding()


class FakeSession:
    def __init__(self, logits):
        self.logits = np.array(logits, dtype=np.float32)
        self.feeds = []

    def run(self, _outputs, feed):
        self.feeds.append(feed)
        return [self.logits]


def test_the_prompt_is_hhems_own_template_with_the_pad_token():
    assert PROMPT.startswith("<pad> Determine if the hypothesis is true given the premise?")
    assert PROMPT.format(premise="P", hypothesis="H").endswith("Premise: P\n\nHypothesis: H")


@pytest.mark.parametrize("shape", ["first-token", "every-token"])
def test_the_score_is_the_probability_of_consistent(shape):
    # logits (hallucinated, consistent) = (0, ln 3): P(consistent) = 0.75
    first = [[0.0, np.log(3.0)]]
    logits = first if shape == "first-token" else [[first[0], [5.0, -5.0]]]  # [batch, seq, 2]: token 0 counts
    tokenizer, session = FakeTokenizer(), FakeSession(logits)
    scores = HHEM(session, tokenizer).score([("The kite is 3.2 m wide.", "It is 3.2 m wide.")])
    assert scores == pytest.approx([0.75])
    assert tokenizer.texts == [PROMPT.format(premise="The kite is 3.2 m wide.", hypothesis="It is 3.2 m wide.")]
    feed = session.feeds[0]
    assert feed["input_ids"].tolist() == [[0, 5, 6, 1]] and feed["attention_mask"].tolist() == [[1, 1, 1, 1]]


def test_a_missing_model_or_package_gives_none_not_an_error(tmp_path, caplog):
    load_hhem.cache_clear()
    assert load_hhem("", "x.onnx", "google/flan-t5-base") is None
    assert load_hhem(str(tmp_path), "absent.onnx", str(tmp_path)) is None
    assert "answer check is off" in caplog.text


def test_local_files_and_folders_are_used_as_they_are(tmp_path):
    (tmp_path / "m.onnx").write_bytes(b"")
    assert hhem._resolve(str(tmp_path / "m.onnx"), "ignored") == str(tmp_path / "m.onnx")
    assert hhem._resolve(str(tmp_path), "m.onnx") == str(tmp_path / "m.onnx")


def test_a_repository_can_be_pinned_to_one_revision(monkeypatch):
    calls = []
    monkeypatch.setattr("huggingface_hub.hf_hub_download", lambda repo, filename, revision=None: calls.append((repo, filename, revision)) or "x")
    hhem._resolve("owner/name@0123abc", "m.onnx")
    hhem._resolve("owner/name", "m.onnx")
    assert calls == [("owner/name", "m.onnx", "0123abc"), ("owner/name", "m.onnx", None)]


def test_the_default_model_and_tokenizer_are_the_checked_ones_pinned():
    """Hosted 2026-12-13 at huggingface.co/pranjal278/hhem-2.1-open-onnx: the file there has the same
    sha256 as the one measured (948809bc...99c9). Pinned, so the repository cannot change it."""
    settings = Settings(_env_file=None)
    repo, _, revision = settings.hhem_model.partition("@")
    assert repo == "pranjal278/hhem-2.1-open-onnx" and re.fullmatch(r"[0-9a-f]{40}", revision)
    assert settings.hhem_file == "hhem-2.1-open-fp16.onnx"
    assert settings.hhem_tokenizer == "google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2"


@pytest.mark.skipif(not os.environ.get("RETRIEVER_TEST_HHEM"), reason="set RETRIEVER_TEST_HHEM to the HHEM .onnx file")
def test_the_real_model_on_the_kite_file():
    """Measured 2026-12-12 with the fp16 export: 0.955, 0.16 and 0.011."""
    load_hhem.cache_clear()
    model = load_hhem(os.environ["RETRIEVER_TEST_HHEM"], "", "google/flan-t5-base")
    assert model is not None
    tokens = model.tokenizer.encode(PROMPT.format(premise="a", hypothesis="b")).ids
    assert tokens[0] == 0 and tokens[-1] == 1  # "<pad>" became the pad token; T5 ends with </s>
    premise = ("Question: What is the wingspan of the Halvorsen Falcon kite in feet?\n\n"
               "(Falcon kite) The Falcon kite has a wingspan of 3.2 metres and weighs 640 grams.")
    right, wrong, added = model.score([
        (premise, "The Halvorsen Falcon kite has a wingspan of 3.2 metres."),
        (premise, "The Halvorsen Falcon kite has a wingspan of 4.2 metres."),
        (premise, "The Halvorsen Falcon kite has a wingspan of 3.2 metres and is made of polyester."),
    ])
    assert right > 0.5 > wrong and added < 0.5
