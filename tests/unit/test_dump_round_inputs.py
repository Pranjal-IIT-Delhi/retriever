"""The round 1 input dump (evals/dump_round_inputs.py), offline: fake search and pages, and the real
model client with a transport that records and refuses, so no model is called."""

import asyncio
import importlib.util
import itertools
import json
import sys
from pathlib import Path

import pytest

from retriever.context import wikimedia_user_agent
from retriever.pipeline import ResearchPipeline
from tests.conftest import FakeTools
from tests.unit.test_rounds import PAGES, hits

EVALS = Path(__file__).resolve().parents[2] / "evals"
QUESTION = "When was the Alpha Engine first released?"
RESULTS = {QUESTION: hits("https://a.org/alpha", "https://n.org/northwind")}


def load():
    sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location("dump_round_inputs", EVALS / "dump_round_inputs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def rounds(settings):
    settings.mode = "rounds"
    settings.max_rounds = 2
    return settings


class Recorder:
    """What run_rounds passes to the model client, recorded; the call then fails like a server error."""

    def __init__(self):
        self.calls = []

    async def structured(self, ctx, *, system, user, schema, max_tokens=1500, reserved=False, light=False):
        self.calls.append({"system": system, "user": user, "schema": schema.__name__, "max_tokens": max_tokens})
        raise RuntimeError("stop")


@pytest.fixture
def no_endpoint(monkeypatch):
    """Finding a model server would mean the run looks for a model: fail the test if it does."""
    from retriever import pipeline

    async def refuse(*args, **kwargs):
        raise AssertionError("the dump looked for a model server")

    monkeypatch.setattr(pipeline, "resolve_endpoint", refuse)


@pytest.mark.asyncio
async def test_the_dumped_prompt_is_byte_for_byte_what_rounds_mode_sends(rounds, no_endpoint):
    dump = load()
    counter = dump.TokenCounter("fake/model", load=False)
    record = await dump.dump_question({"id": "q1", "question": QUESTION, "category": "long_tail"}, rounds,
                                      "fake/model", counter, tools=FakeTools(RESULTS, PAGES))

    recorder = Recorder()
    await ResearchPipeline(rounds, llm=recorder, tools=FakeTools(RESULTS, PAGES)).run(QUESTION)

    assert len(recorder.calls) == 1 and recorder.calls[0]["schema"] == "RoundReply"
    assert record["prompt"]["system"] == recorder.calls[0]["system"]
    assert record["prompt"]["user"] == recorder.calls[0]["user"]
    assert record["prompt"]["user"].encode("utf-8") == recorder.calls[0]["user"].encode("utf-8")
    assert record["request"]["max_tokens"] == recorder.calls[0]["max_tokens"]
    # the markdown holds both texts unchanged, inside fences that cannot close early
    md = dump.to_markdown(record)
    assert record["prompt"]["system"] in md and record["prompt"]["user"] in md


@pytest.mark.asyncio
async def test_no_model_is_called_and_the_one_request_stops_at_the_stand_in(rounds, no_endpoint, monkeypatch):
    dump = load()
    import httpx

    real_send = httpx.AsyncHTTPTransport.handle_async_request

    async def no_network(self, request):
        raise AssertionError(f"a real HTTP request was made: {request.url}")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", no_network)
    try:
        record = await dump.dump_question({"id": "q1", "question": QUESTION}, rounds, "fake/model",
                                          dump.TokenCounter("fake/model", load=False), tools=FakeTools(RESULTS, PAGES))
    finally:
        monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", real_send)
    assert record["model_called"] == 1  # one round 1 request, refused by the stand-in, never sent
    assert record["request"]["model"] == "fake/model"
    assert not any("418" in e for e in record["errors"])  # the planned stop is not reported as an error


@pytest.mark.asyncio
async def test_the_record_lists_queries_pages_with_verdicts_and_passages(rounds, no_endpoint):
    dump = load()
    results = {QUESTION: hits("https://a.org/alpha", "https://n.org/northwind", "https://b.org/beta")}
    pages = {**PAGES, "https://b.org/beta": None}  # this one cannot be read
    rounds.pages_per_subquestion = 2
    record = await dump.dump_question({"id": "q1", "question": QUESTION}, rounds, "fake/model",
                                      dump.TokenCounter("fake/model", load=False), tools=FakeTools(results, pages))
    assert record["queries"][0] == QUESTION
    verdicts = {p["url"]: p["verdict"] for p in record["pages"]}
    assert verdicts["https://a.org/alpha"] == "read"
    assert record["passages"] and record["passages"][0]["id"] == "P1"
    assert any("Alpha Engine was first released" in p["text"] for p in record["passages"])
    for p in record["passages"]:
        assert f"[{p['id']}]" in record["prompt"]["user"]


@pytest.mark.asyncio
async def test_no_passages_means_no_round_call_and_no_prompt(rounds, no_endpoint):
    dump = load()
    record = await dump.dump_question({"id": "q2", "question": "Something nobody wrote about?"}, rounds, "fake/model",
                                      dump.TokenCounter("fake/model", load=False), tools=FakeTools({}, PAGES))
    assert record["model_called"] == 0 and record["passages"] == []
    assert "No prompt" in dump.to_markdown(record)


def test_tokens_are_estimated_at_four_characters_when_no_tokenizer_loads(monkeypatch):
    dump = load()
    import tokenizers

    def fail(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(tokenizers.Tokenizer, "from_pretrained", fail)
    counter = dump.TokenCounter("some/model")
    assert counter.method == dump.ESTIMATED and "offline" in counter.error
    assert counter.count("x" * 40) == 10 and counter.count("") == 0


def test_a_loaded_tokenizer_counts_without_special_tokens():
    dump = load()

    class Encoding:
        ids = (1, 2, 3)

    class Tok:
        def encode(self, text, add_special_tokens=True):
            assert add_special_tokens is False
            return Encoding()

    counter = dump.TokenCounter("m", load=False)
    counter.tokenizer = Tok()
    assert counter.count("anything") == 3 and "tokenizer of m" in counter.method


def _record(rid, tokens, calls=2, called=1, category="long_tail"):
    """`tokens`: the question's material (the user text); the system prompt and schema are fixed."""
    return {"id": rid, "category": category, "input_tokens": 552 + tokens, "input_tokens_system": 552,
            "input_tokens_user": tokens, "schema_tokens": 1782, "model_called": called, "pages": [
        {"verdict": "read"}, {"verdict": "blocked"}], "passages": [{}] * 3, "search_calls": [{}] * calls,
        "search_calls_by_provider": {"exa": calls}, "errors": [], "seconds": 1.0, "tokens_method": "m"}


def test_summary_gives_min_median_max_over_the_questions_with_a_prompt(tmp_path):
    dump = load()
    for rec in [_record("a", 1000), _record("b", 3000, calls=4), _record("c", 2000, category="table"),
                _record("d", 0, called=0)]:
        (tmp_path / f"{rec['id']}.json").write_text(json.dumps(rec), encoding="utf-8")
    text = dump.write_summary(tmp_path)
    assert text.startswith("# Round 1 inputs: summary\n\nThe system assumes you cache the prompt and schema where "
                           "you host the model: tokens are the question's material")
    assert ("Question tokens: min 1000, median 2000, max 3000; under 2,000: 1 of 3 (m). Fixed apart, not in those "
            "counts: system prompt 552 + schema 1782.") in text
    assert "| a | long_tail | 1000 |" in text  # the user text alone, not 552 + 1000
    assert "Search calls a question: min 2, median 2, max 4" in text
    assert "| d | long_tail | no call |" in text
    assert "| table | 1 | 2000 | 2000 | 2000 |" in text
    assert (tmp_path / "summary.md").read_text(encoding="utf-8") == text


def test_a_dump_page_gives_the_question_tokens_and_the_fixed_part_apart():
    dump = load()
    rec = {**_record("q", 1632), "question": "?", "as_of": "", "mode": "rounds", "budget": "standard",
           "search_calls": [], "pages": [], "passages": [], "search_retries": 0,
           "queries": [], "search_results": {}, "not_picked": [], "finding": None, "prompt": {"system": "", "user": ""},
           "request": {}, "wikimedia_429": 0}
    head = dump.to_markdown(rec).split("## Queries")[0]
    assert ("The system assumes you cache the prompt and schema where you host the model. Tokens: 1632 of question "
            "material; fixed apart, not in that count: system prompt 552 + schema 1782 (m).") in head
    old = {k: v for k, v in rec.items() if k != "input_tokens_user"}  # a record without the split
    assert dump.question_tokens(old) == old["input_tokens"]


def test_fences_outlast_backticks_in_the_text():
    dump = load()
    block = dump.fence("a ````` b")
    assert block.startswith("``````text\n") and block.endswith("\n``````")


def test_questions_load_only_id_question_category_and_as_of(tmp_path):
    dump = load()
    path = tmp_path / "q.jsonl"
    path.write_text("\n".join(json.dumps(q) for q in [
        {"id": "a", "question": "A?", "category": "recent", "as_of": "2026-12-01", "expected": ["x"]},
        {"id": "b", "kind": "fact", "question": "B?", "expected_any": ["y"]},
        {"id": "c", "kind": "open", "question": "C?"},
    ]), encoding="utf-8")
    items = dump.load_questions([path], exclude={"c"})
    assert items == [{"id": "a", "question": "A?", "category": "recent", "as_of": "2026-12-01"},
                     {"id": "b", "question": "B?", "category": "fact", "as_of": None}]
    assert [q["id"] for q in dump.load_questions([path], ids={"b"})] == ["b"]


def test_round_settings_are_rounds_mode_at_the_standard_budget(monkeypatch):
    dump = load()
    monkeypatch.setenv("RETRIEVER_MODE", "plan")
    monkeypatch.setenv("RETRIEVER_BUDGET", "large")
    s = dump.round_settings()
    assert s.mode == "rounds" and s.budget == "standard" and s.max_rounds == 2


# --- Wikimedia pacing: 10 requests a minute, a 429 waited out ----------------------------------------


class FakeTime:
    """A clock that moves only when the code sleeps."""

    def __init__(self):
        self.now = 1000.0
        self.slept = []

    def clock(self):
        return self.now

    async def sleep(self, seconds):
        self.slept.append(round(seconds, 3))
        self.now += seconds


async def test_wikimedia_requests_start_at_least_the_gap_apart():
    dump = load()
    t = FakeTime()
    pacer = dump.WikimediaPacer(6.0, clock=t.clock, sleep=t.sleep)
    starts = []
    for pause in (0.0, 0.0, 10.0, 2.0):
        t.now += pause
        await pacer.turn()
        starts.append(t.now)
    assert [b - a for a, b in itertools.pairwise(starts)] == [6.0, 10.0, 6.0]
    assert t.slept == [6.0, 4.0]


def wikimedia_ctx(settings, handler):
    import httpx

    from retriever.context import RunContext

    ctx = RunContext(settings=settings, question="q")
    ctx.http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return ctx


async def test_a_429_is_waited_out_as_retry_after_asks_then_sent_again(settings, monkeypatch):
    import httpx

    from retriever import search, trust

    dump = load()
    monkeypatch.setattr(trust, "wikimedia_get", trust.wikimedia_get)  # put back after the test
    t = FakeTime()
    dump.install_wikimedia_pacing(dump.WikimediaPacer(6.0, clock=t.clock, sleep=t.sleep))
    sent = []

    def handler(request):
        sent.append((t.now, request.headers["user-agent"]))
        if len(sent) == 1:
            return httpx.Response(429, headers={"retry-after": "43"}, text="too many")
        return httpx.Response(200, json={"query": {"search": [{"title": "Taipei 101", "snippet": "a tower"}]}})

    ctx = wikimedia_ctx(settings, handler)
    holder = {}
    token = dump._captured.set(holder)
    try:
        hits = await search._wikipedia(ctx, "Taipei 101 height", 3)  # retriever's own search, unchanged
    finally:
        dump._captured.reset(token)
        await ctx.http.aclose()
    assert [h.title for h in hits] == ["Taipei 101"]
    assert [round(when - sent[0][0], 3) for when, _ in sent] == [0.0, 43.0]  # Retry-After, not the 6 s gap
    assert sent[0][1] == wikimedia_user_agent(settings)  # retriever's own Wikimedia User-Agent
    assert holder["wikimedia_429"] == 1 and holder["wikimedia_wait_seconds"] == 43.0


async def test_wikimedia_gives_up_after_three_429s_and_the_search_error_is_kept(settings, monkeypatch):
    import httpx

    from retriever import trust

    dump = load()
    monkeypatch.setattr(trust, "wikimedia_get", trust.wikimedia_get)
    t = FakeTime()
    dump.install_wikimedia_pacing(dump.WikimediaPacer(6.0, clock=t.clock, sleep=t.sleep))
    sent = []

    def handler(request):
        sent.append(t.now)
        return httpx.Response(429, text="too many")  # no Retry-After: 5 s, as Wikimedia asks

    ctx = wikimedia_ctx(settings, handler)
    try:
        with pytest.raises(httpx.HTTPStatusError):
            await trust.wikimedia_get(ctx, "https://en.wikipedia.org/w/api.php", {"action": "query"})
    finally:
        await ctx.http.aclose()
    assert [round(s - sent[0], 3) for s in sent] == [0.0, 6.0, 12.0]  # the gap is longer than 5 s


async def test_wikimedia_tries_sets_how_many_429s_are_waited_out(settings, monkeypatch):
    import httpx

    from retriever import trust

    dump = load()
    monkeypatch.setattr(trust, "wikimedia_get", trust.wikimedia_get)
    t = FakeTime()
    dump.install_wikimedia_pacing(dump.WikimediaPacer(6.0, clock=t.clock, sleep=t.sleep), tries=5)
    sent = []

    def handler(request):
        sent.append(t.now)
        if len(sent) < 5:
            return httpx.Response(429, headers={"retry-after": "30"}, text="too many")
        return httpx.Response(200, json={"query": {"search": []}})

    ctx = wikimedia_ctx(settings, handler)
    try:
        assert await trust.wikimedia_get(ctx, "https://en.wikipedia.org/w/api.php", {"action": "query"}) == {
            "query": {"search": []}}
    finally:
        await ctx.http.aclose()
    assert [round(s - sent[0], 3) for s in sent] == [0.0, 30.0, 60.0, 90.0, 120.0]


def test_the_summary_counts_wikimedia_429s(tmp_path):
    dump = load()
    base = {"category": "recent", "pages": [], "passages": [], "search_calls": [], "search_calls_by_provider": {},
            "errors": [], "seconds": 1.0, "model_called": 1, "input_tokens": 100, "tokens_method": "m"}
    records = [{**base, "id": "a", "wikimedia_429": 2}, {**base, "id": "b", "wikimedia_429": 0},
               {**base, "id": "c"}]  # dumped before the pacing
    assert "Wikimedia HTTP 429 (waited out, then sent again): 2 in 1 of 2 questions." in dump.summary(records)


def _fake_run(log):
    async def fake_dump(item, settings, model, counter, show=None):
        log.append(("start", item["id"]))
        await asyncio.sleep(0)
        log.append(("end", item["id"]))
        return _record(item["id"], 100)

    async def fake_sleep(seconds):
        log.append(("pause", seconds))

    return fake_dump, fake_sleep


@pytest.mark.asyncio
async def test_a_pause_runs_one_question_at_a_time_and_waits_between_them(tmp_path, monkeypatch):
    dump = load()
    monkeypatch.setattr(dump, "write_record", lambda r, out: (out / f"{r['id']}.json").write_text("{}"))
    log: list = []
    fake_dump, fake_sleep = _fake_run(log)
    items = [{"id": f"q{i}", "question": "?"} for i in range(3)]
    await dump.dump_all(items, tmp_path, "m", None, concurrency=4, pause=20, dump=fake_dump, sleep=fake_sleep)
    assert log == [("start", "q0"), ("end", "q0"), ("pause", 20), ("start", "q1"), ("end", "q1"), ("pause", 20),
                   ("start", "q2"), ("end", "q2")]
    assert sorted(p.name for p in tmp_path.glob("*.json")) == ["q0.json", "q1.json", "q2.json"]


@pytest.mark.asyncio
async def test_no_pause_keeps_questions_running_side_by_side(tmp_path, monkeypatch):
    dump = load()
    monkeypatch.setattr(dump, "write_record", lambda r, out: None)
    log: list = []
    fake_dump, fake_sleep = _fake_run(log)
    items = [{"id": f"q{i}", "question": "?"} for i in range(2)]
    await dump.dump_all(items, tmp_path, "m", None, concurrency=2, dump=fake_dump, sleep=fake_sleep)
    assert log[:2] == [("start", "q0"), ("start", "q1")]
    assert not any(e[0] == "pause" for e in log)


@pytest.mark.asyncio
async def test_each_question_prints_its_search_calls_by_provider(tmp_path, monkeypatch, capsys):
    dump = load()
    monkeypatch.setattr(dump, "write_record", lambda r, out: None)
    log: list = []
    fake_dump, fake_sleep = _fake_run(log)
    await dump.dump_all([{"id": "q0", "question": "?"}], tmp_path, "m", None, dump=fake_dump, sleep=fake_sleep)
    assert ("q0: 100 tokens of question material (system prompt 552 + schema 1782 apart, assumed cached), "
            "2 search calls (exa 2),") in capsys.readouterr().out


class _Board:
    """Records what the dump tells the progress board."""

    def __init__(self, log):
        self.log = log

    def start(self, qid, question):
        self.log.append(("board start", qid))
        return lambda kind, message: self.log.append(("event", qid, kind))

    def finish(self, qid, line, ok=True):
        self.log.append(("board finish", qid, ok))

    def close(self):
        self.log.append(("board closed",))


@pytest.mark.parametrize("concurrency, pause", [(2, 0.0), (1, 5.0)])
@pytest.mark.asyncio
async def test_every_question_shows_on_the_board_one_at_a_time_or_side_by_side(tmp_path, monkeypatch, concurrency,
                                                                                pause):
    """The live grid was drawn only when questions ran one at a time: with the default of two at a
    time the screen stayed blank until the first question ended (2026-12-17)."""
    dump = load()
    monkeypatch.setattr(dump, "write_record", lambda r, out: None)
    log: list = []

    async def fake_dump(item, settings, model, counter, show=None):
        show("pages", "{}")
        return _record(item["id"], 100)

    async def fake_sleep(seconds):
        pass

    items = [{"id": f"q{i}", "question": "?"} for i in range(2)]
    await dump.dump_all(items, tmp_path, "m", None, concurrency=concurrency, pause=pause, dump=fake_dump,
                        sleep=fake_sleep, board=_Board(log))
    for qid in ("q0", "q1"):
        assert log.index(("board start", qid)) < log.index(("event", qid, "pages")) < log.index(("board finish", qid, True))
    assert log[-1] == ("board closed",)


@pytest.mark.asyncio
async def test_a_question_that_fails_is_marked_failed_on_the_board(tmp_path):
    dump = load()
    log: list = []

    async def broken(item, settings, model, counter, show=None):
        raise RuntimeError("search down")

    with pytest.raises(RuntimeError):
        await dump.dump_all([{"id": "q0", "question": "?"}], tmp_path, "m", None, dump=broken, board=_Board(log))
    assert ("board finish", "q0", False) in log and log[-1] == ("board closed",)


def test_only_the_grid_steps_and_warnings_are_shown_live_and_every_event_is_kept():
    dump = load()
    events, shown = [], []
    steps = json.dumps([{"id": "R1", "text": "Who?", "kind": "planned", "state": "reading"}])
    for kind in ("pages", "checklist", "warning", "error", "stage"):
        dump._event(events, lambda k, m: shown.append(k), kind, steps if kind == "checklist" else "x")
    assert [k for k, _ in events] == ["pages", "checklist", "warning", "error", "stage"]
    assert shown == ["pages", "checklist", "warning"]


@pytest.mark.asyncio
async def test_the_board_draws_the_cards_and_keeps_them_when_the_question_ends(rounds, no_endpoint):
    import io

    from rich.console import Console

    from retriever.cli import Board

    dump = load()
    out = io.StringIO()
    board = Board(Console(file=out, force_terminal=True, legacy_windows=False, width=160), total=1)
    show = board.start("q1", QUESTION)
    await dump.dump_question({"id": "q1", "question": QUESTION}, rounds, "m", dump.TokenCounter("m", load=False),
                             tools=FakeTools(RESULTS, PAGES), show=show)
    live = io.StringIO()
    Console(file=live, width=160, legacy_windows=False).print(board._view())
    assert "0 of 1 done · 1 running" in live.getvalue() and "a.org" in live.getvalue()
    board.finish("q1", "done")
    board.close()
    kept = out.getvalue()  # printed above the live view, so it stays when the view goes
    assert "R1 pages:" in kept and "[1/1] q1: done" in kept and "a.org" in kept


def test_the_stand_in_refusal_is_not_printed_as_a_failure_but_other_warnings_are(caplog):
    import logging

    dump = load()
    logger = logging.getLogger("retriever.rounds")
    dump.hide_the_stand_in_refusal()
    dump.hide_the_stand_in_refusal()  # once is enough, however often it is called
    ours = [f for f in logger.filters if isinstance(f, dump.HideTheStandInRefusal)]
    try:
        assert len(ours) == 1
        with caplog.at_level(logging.WARNING, logger="retriever.rounds"):
            logger.warning("round %d failed: %s", 1, f"Error code: 418 - {dump.STOP_MESSAGE}")
            logger.warning("round %d failed: %s", 2, "Error code: 500 - upstream")
        assert [r.getMessage() for r in caplog.records] == ["round 2 failed: Error code: 500 - upstream"]
    finally:
        for f in ours:
            logger.removeFilter(f)


def test_the_board_shows_the_step_the_refusal_ended_as_the_dumps_stop_and_real_failures_as_failures():
    dump = load()
    shown = []
    steps = [{"id": "R1", "text": "Who?", "kind": "planned", "state": "error",
              "note": f"APIStatusError: Error code: 418 - {dump.STOP_MESSAGE}"},
             {"id": "R2", "text": "When?", "kind": "planned", "state": "error", "note": "ReadTimeout: page"}]
    events = []
    dump._event(events, lambda k, m: shown.append((k, json.loads(m))), "checklist", json.dumps(steps))
    assert [(i["state"], i["note"]) for i in shown[0][1]] == [("skipped", dump.STOPPED_NOTE),
                                                              ("error", "ReadTimeout: page")]
    assert json.loads(events[0][1]) == steps  # the record keeps what happened
