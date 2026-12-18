"""The step timings a run records (RunContext.timed) and their summary (evals/timing_report.py)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

EVALS = Path(__file__).resolve().parents[2] / "evals"


def load():
    spec = importlib.util.spec_from_file_location("timing_report", EVALS / "timing_report.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["timing_report"] = module
    spec.loader.exec_module(module)
    return module


def test_a_timed_step_records_its_fields_and_a_failure_as_its_outcome(ctx):
    with ctx.timed("search", provider="ddgs") as t:
        t["outcome"] = "results"
    with pytest.raises(TimeoutError), ctx.timed("download", url="https://x.org"):
        raise TimeoutError
    ok, failed = ctx.stats.timings
    assert (ok["step"], ok["provider"], ok["outcome"]) == ("search", "ddgs", "results")
    assert (failed["step"], failed["outcome"]) == ("download", "TimeoutError")
    assert ok["start"] >= 0 and ok["seconds"] >= 0 and failed["start"] >= ok["start"]


def test_busy_time_counts_overlapping_steps_once():
    tr = load()
    spans = [{"start": 0, "seconds": 10}, {"start": 5, "seconds": 10}, {"start": 30, "seconds": 2}, {"start": 31, "seconds": 0.5}]
    assert tr.busy_seconds(spans) == 17  # 0-15 and 30-32


def run(qid, timings, seconds):
    return {"id": qid, "seconds": seconds, "timings": timings}


def test_the_summary_splits_wall_clock_by_step_provider_and_page():
    tr = load()
    runs = [run("q1", [
        {"step": "search", "provider": "ddgs", "start": 0, "seconds": 45, "outcome": "TimeoutException"},
        {"step": "search", "provider": "wikipedia", "start": 0, "seconds": 1, "outcome": "results"},
        {"step": "fetch_wait", "url": "https://a.org", "start": 45, "seconds": 0},
        {"step": "download", "url": "https://a.org", "start": 45, "seconds": 15, "outcome": "TimeoutException"},
        {"step": "reader", "url": "https://a.org", "start": 60, "seconds": 30},
        {"step": "page", "url": "https://a.org", "start": 45, "seconds": 45, "outcome": "ok", "chars": 900},
        {"step": "model", "stage": "plan", "start": 90, "seconds": 3, "rate_limit_wait": 2},
    ], 93)]
    s = tr.summarize(runs)
    assert s["busy"]["search"]["seconds"] == 45 and s["busy"]["page"]["share_of_wall_clock"] == pytest.approx(45 / 93, abs=1e-3)
    assert s["search_providers"]["ddgs"]["outcomes"] == {"TimeoutException": 1}
    assert s["model_stages"]["plan"]["rate_limit_wait"] == 2
    page = s["slowest_pages"][0]
    assert (page["url"], page["download"], page["reader"]) == ("https://a.org", 15, 30)
    assert "ddgs" in tr.markdown(s)


def test_fixtures_and_eval_results_are_both_read(tmp_path):
    tr = load()
    entry = [{"step": "search", "provider": "ddgs", "start": 0, "seconds": 1, "outcome": "results"}]
    (tmp_path / "fixtures").mkdir()
    (tmp_path / "fixtures" / "q1.json").write_text(json.dumps({"id": "q1", "seconds": 2, "timings": entry}))
    (tmp_path / "fixtures" / "old.json").write_text(json.dumps({"id": "old"}))  # captured before timings: skipped
    (tmp_path / "results.json").write_text(json.dumps({"rows": [{"id": "w1", "seconds": 3, "timings": entry}]}))
    runs = tr.load_runs([tmp_path / "fixtures", tmp_path / "results.json"])
    assert [r["id"] for r in runs] == ["q1", "w1"]


def test_stages_split_a_search_only_question():
    stages = load().stages
    timings = [
        {"step": "search", "start": 10.0, "seconds": 1.5, "provider": "ddgs"},
        {"step": "search", "start": 10.0, "seconds": 0.5, "provider": "wikipedia"},
        {"step": "page_rerank", "start": 11.5, "seconds": 0.2},
        {"step": "page", "start": 11.7, "seconds": 2.0},
        {"step": "passages", "start": 13.9, "seconds": 0.8},
    ]
    assert stages(timings) == {"search": 1.5, "pick": 0.2, "read": 2.2, "passages": 0.8}
    assert stages([]) == {}
