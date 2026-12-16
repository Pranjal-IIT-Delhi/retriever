"""The answer-passage benchmark (evals/answer_passage_bench.py): its numbers, offline."""

import asyncio
import importlib.util
import json
import sys
from pathlib import Path

import pytest

EVALS = Path(__file__).resolve().parents[2] / "evals"


@pytest.fixture
def bench():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("answer_passage_bench", EVALS / "answer_passage_bench.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["answer_passage_bench"] = module  # dataclasses look their module up there
    spec.loader.exec_module(module)
    return module


def test_the_threshold_keeps_95_percent_of_the_yes_passages(bench):
    yes = [float(i) for i in range(20)]  # 20 yes passages scoring 0..19
    labels = ["yes"] * 20 + ["no"] * 4
    scores = yes + [-5.0, -4.0, 0.5, 30.0]
    t = bench.threshold_for(scores, labels)
    assert t == 1.0  # 19 of 20 kept
    r = bench.rates(scores, labels, t)
    assert r["recall"] == 0.95 and r["no_dropped"] == 0.75 and r["balanced"] == pytest.approx(0.85)
    assert r["precision"] == pytest.approx(19 / 20)
    assert bench.threshold_for([1.0, 2.0], ["no", "no"]) is None


def test_always_no_does_not_look_good(bench):
    """With 1 yes in 40, saying no to everything is 97.5% accurate; balanced accuracy says 50%."""
    labels = ["yes"] + ["no"] * 39
    scores = [0.0] * 40
    report = bench.slice_report(scores, labels)
    assert report["at_threshold"]["balanced"] == 0.5


def test_a_scorer_passes_only_on_all_passages_and_on_tables(bench):
    def cand(i, label, table):
        return bench.Candidate("q1" if i < 6 else "q2", "Who was the 13th Deputy Speaker?", f"https://a.org/{i}", 0,
                               f"text {i}", label, table)

    cands = [cand(0, "yes", True), cand(1, "no", True), cand(2, "no", True),
             cand(3, "yes", False), cand(4, "no", False), cand(5, "no", False), cand(6, "no", False)]
    perfect = [5.0, 0.0, 0.0, 5.0, 0.0, 0.0, 0.0]
    r = bench.report(cands, perfect)
    assert r["passes"] and r["tables"]["at_threshold"]["no_dropped"] == 1.0
    assert r["ordinal questions"]["yes"] == 2  # "13th" is an ordinal question
    assert r["per question"] == {"questions": 2, "top_is_yes": 1, "with_answer": 1, "without_answer": 1,
                                 "read_further_right": 1, "read_further_wrong": 0}
    blind_on_tables = [0.0, 5.0, 5.0, 5.0, 0.0, 0.0, 0.0]  # ranks the table's yes passage below its no ones
    assert not bench.report(cands, blind_on_tables)["passes"]


def test_it_runs_on_a_fixture_with_stand_in_models_and_hand_labels(bench, settings, tmp_path, monkeypatch):
    from tests.unit.test_discovery_fixtures import FIXTURE

    folder = tmp_path / "fx"
    folder.mkdir()
    fixture = json.loads(json.dumps(FIXTURE))
    page = fixture["pages"]["https://example.org/parade"]
    page["text"] = "\n\n".join([page["text"]] + [f"The parade route in year {y} went along the river and the old market "
                                                   f"square, with bands and floats from every district of the city."
                                                   for y in range(1990, 2000)])
    (folder / "q1.json").write_text(json.dumps(fixture), encoding="utf-8")
    settings.whole_page_words = 0
    settings.passage_words = 30
    monkeypatch.setitem(bench.SCORERS, "rerank", lambda s, cands: [float("1983" in c.text) for c in cands])
    monkeypatch.setitem(bench.SCORERS, "squad2", lambda s, cands: None)
    labels = tmp_path / "labels.jsonl"
    assert asyncio.run(bench.run([folder], settings, ["rerank"], None, labels)).startswith("wrote ")
    rows = [json.loads(line) for line in labels.read_text(encoding="utf-8").splitlines()]
    assert {r["label"] for r in rows} <= {"yes", "no"} and any(r["label"] == "yes" for r in rows)
    for r in [r for r in rows if r["label"] == "no"][:3]:  # a person marks three as helpful
        r["label"] = "ok"
    labels.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    out = asyncio.run(bench.run([folder], settings, ["rerank", "squad2"], labels, None))
    assert "### rerank" in out and "ok kept 0%" in out and "**Passes**" in out
    assert "no table passage has the answer" in out
    assert "### squad2\n\nthe model did not load" in out
