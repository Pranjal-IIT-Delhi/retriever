"""Dump what round 1 of rounds mode hands the model, with no model call (Phase 6, held-out review).

For each question this runs a real rounds-mode research run (RETRIEVER_MODE=rounds, the standard
budget, your search providers and page reading) up to the first model call, and stops there:

    the code-made queries -> the search calls -> the pages picked and read, each with its verdict
    -> the passages selected -> the round 1 prompt, as the model client would send it

The model client is the real one (retriever.llm.OpenAICompatibleLLM), so the prompt is built by
the real prompt builder and sent through the real request code. Its HTTP transport is a local
stand-in that records the request and refuses it, so nothing reaches a model server. The round
fails on that refusal as it would on a server error, and the run ends without an answer.

Per question it writes <out>/<id>.md (readable: question, queries, search calls, pages with
verdicts, passages, then the prompt exactly as sent) and <out>/<id>.json (the same data, the
request body and the input token count). <out>/summary.md lists every question dumped in <out>,
with the token minimum, median and maximum.

    uv run python evals/dump_round_inputs.py --questions evals/heldout_questions.jsonl --out evals/round_inputs/heldout
    uv run python evals/dump_round_inputs.py --questions evals/simpleqa_sample.jsonl evals/questions.jsonl \\
        --exclude open-rag open-monolith --out evals/round_inputs/old
    uv run python evals/dump_round_inputs.py --summary-only --out evals/round_inputs/heldout

--pause SECONDS runs one question at a time and waits that long between questions, for search
providers with a rate limit (Wikipedia answers 429 when calls come back to back).

The system assumes you cache the prompt and schema where you host the model, so the tokens shown
are the question's material: the user text (the question and the passages). The fixed system
prompt and the JSON schema the request carries in response_format are counted and shown apart,
never added in. Tokens are counted with the tokenizer of the configured model
(RETRIEVER_LLM_MODEL, or --model), loaded from Hugging Face (no chat template). If no tokenizer
loads, tokens are "estimated at 4 characters a token".
"""

from __future__ import annotations

import argparse
import asyncio
import contextvars
import json
import logging
import os
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

DEFAULT_MODEL = "openai/gpt-oss-120b"
ESTIMATED = "estimated at 4 characters a token"
STOP_STATUS = 418  # the stand-in transport's refusal: not retried by the client, not a format step-down
STOP_URL = "http://round-input-dump.invalid/v1"
STOP_MESSAGE = "round input dump: not sent to a model"

# The rounds result of the run in progress (one per asyncio task, so questions can run in parallel).
_captured: contextvars.ContextVar[dict | None] = contextvars.ContextVar("round_dump", default=None)


# --- the model client: real request code, a transport that records and refuses ------------------


class RecordingTransport(httpx.AsyncBaseTransport):
    """Records every request body and answers 418, so no request leaves this process."""

    def __init__(self) -> None:
        self.requests: list[dict] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        body = await request.aread()
        self.requests.append({"url": str(request.url), "body": json.loads(body or b"{}")})
        return httpx.Response(STOP_STATUS, json={"error": {"message": STOP_MESSAGE}},
                              request=request)


class HideTheStandInRefusal(logging.Filter):
    """The rounds pipeline logs "round 1 failed: Error code: 418 ..." when the stand-in transport
    refuses the model call. That refusal is how every dump ends, not a failure, so it is not printed;
    every other warning (a search provider's 429, a page that failed) still is."""

    def filter(self, record: logging.LogRecord) -> bool:
        return STOP_MESSAGE not in record.getMessage()


def hide_the_stand_in_refusal() -> None:
    logger = logging.getLogger("retriever.rounds")
    if not any(isinstance(f, HideTheStandInRefusal) for f in logger.filters):
        logger.addFilter(HideTheStandInRefusal())


def recording_llm(settings, model: str):
    """The real model client with the recording transport. Returns (llm, transport)."""
    from openai import AsyncOpenAI

    from retriever.llm import OpenAICompatibleLLM

    transport = RecordingTransport()
    client = AsyncOpenAI(base_url=STOP_URL, api_key="not-sent", max_retries=0,
                         http_client=httpx.AsyncClient(transport=transport))
    return OpenAICompatibleLLM(settings, client=client, model=model), transport


class RecordingTools:
    """The pipeline's tools, with each search's merged results kept (to list the pages not picked)."""

    def __init__(self, inner) -> None:
        self.inner = inner
        self.results: dict[str, list[dict]] = {}

    async def search(self, ctx, query: str, limit: int | None = None):
        hits = await self.inner.search(ctx, query, limit)
        self.results[query] = [{"rank": i + 1, "url": h.url, "title": h.title, "provider": h.provider}
                               for i, h in enumerate(hits)]
        return hits

    async def fetch(self, ctx, url: str, title_hint: str = ""):
        return await self.inner.fetch(ctx, url, title_hint)


def install_capture() -> None:
    """Keep what run_rounds returns (the passages shown) for the dump, without changing it."""
    from retriever import pipeline

    global _captured
    if getattr(pipeline.run_rounds, "_round_dump", None) is not None:
        _captured = pipeline.run_rounds._round_dump  # installed by an earlier import of this file
        return
    real = pipeline.run_rounds

    async def capturing(ctx, llm, tools, local=None):
        result = await real(ctx, llm, tools, local=local)
        holder = _captured.get()
        if holder is not None:
            holder["result"] = result
        return result

    capturing._round_dump = _captured
    pipeline.run_rounds = capturing


# --- Wikimedia pacing ----------------------------------------------------------------------------
# Wikimedia's API gateway lets a client it does not identify make 10 requests a minute per IP
# (mediawiki.org, Wikimedia APIs/Rate_limits, 2026), and the IP a run goes out on can be shared. With
# no pause, 15 of 20 and then 7 of 20 Wikipedia searches of the first 10 held-out questions got
# HTTP 429 with a Retry-After of 43-52 s, longer than retriever waits (30 s), so they failed.
# So the dump sends every Wikimedia API request (Wikipedia search, Wikidata) at least
# WIKIMEDIA_GAP seconds after the one before, across all questions in flight: 10 a minute.
# A 429 that still comes (other traffic on the IP) is waited out as its Retry-After asks
# (5 s with none, as the page says), and the request is sent again; each one is counted.

WIKIMEDIA_GAP = 6.0  # seconds: 60 / 10 requests a minute
WIKIMEDIA_TRIES = 3  # sends of one request, the first included
WIKIMEDIA_MAX_WAIT = 120.0  # seconds: the longest Retry-After waited out
WIKIMEDIA_DEFAULT_WAIT = 5.0  # seconds, when a 429 has no Retry-After


class WikimediaPacer:
    """One Wikimedia API request at a time, at least `gap` seconds apart (start to start)."""

    def __init__(self, gap: float = WIKIMEDIA_GAP, clock=time.monotonic, sleep=asyncio.sleep) -> None:
        self.gap, self.clock, self.sleep = gap, clock, sleep
        self.next_at = 0.0
        self.lock = asyncio.Lock()

    async def turn(self) -> float:
        """Wait for this request's turn; returns the seconds waited."""
        async with self.lock:
            delay = self.next_at - self.clock()
            if delay > 0:
                await self.sleep(delay)
            self.next_at = self.clock() + self.gap
            return max(0.0, delay)

    def hold(self, seconds: float) -> None:
        """No request before `seconds` from now (Wikimedia asked for a pause)."""
        self.next_at = max(self.next_at, self.clock() + seconds)


def retry_after(resp: httpx.Response) -> float:
    wait = resp.headers.get("retry-after", "").strip()
    return min(float(wait), WIKIMEDIA_MAX_WAIT) if wait.isdigit() else WIKIMEDIA_DEFAULT_WAIT


def _note_wikimedia(key: str, amount: float) -> None:
    holder = _captured.get()
    if holder is not None:
        holder[key] = holder.get(key, 0) + amount


def install_wikimedia_pacing(pacer: WikimediaPacer, tries: int = WIKIMEDIA_TRIES) -> None:
    """Send retriever's Wikimedia API requests through `pacer`, without changing retriever: the
    same request (its User-Agent, its slots, its timeout), paced, with a 429 waited out (`tries`
    sends of one request at most, the first included)."""
    tries = max(1, tries)
    from retriever import trust
    from retriever.context import wikimedia_user_agent

    async def paced_wikimedia_get(ctx, url: str, params: dict) -> dict:
        headers = {"User-Agent": wikimedia_user_agent(ctx.settings)}
        for attempt in range(tries):
            _note_wikimedia("wikimedia_wait_seconds", await pacer.turn())
            async with ctx.wikimedia_slots:
                resp = await ctx.http.get(url, params=params, headers=headers, timeout=ctx.settings.search_timeout)
            if resp.status_code == 429:
                _note_wikimedia("wikimedia_429", 1)
                if attempt + 1 < tries:
                    pacer.hold(retry_after(resp))  # the next turn waits it out (and counts it)
                    continue
            resp.raise_for_status()
            return resp.json()
        raise RuntimeError("unreachable")

    trust.wikimedia_get = paced_wikimedia_get  # search.py imports it at call time, Wikidata looks it up in trust


# --- tokens --------------------------------------------------------------------------------------


class TokenCounter:
    """The configured model's tokenizer from Hugging Face, or 4 characters a token."""

    def __init__(self, model: str, load: bool = True) -> None:
        self.model = model
        self.tokenizer = None
        self.error = ""
        if load:
            try:
                from tokenizers import Tokenizer

                self.tokenizer = Tokenizer.from_pretrained(model)
            except Exception as exc:  # no tokenizer for this name, or no network: estimate
                self.error = f"{type(exc).__name__}: {str(exc)[:160]}"

    @property
    def method(self) -> str:
        if self.tokenizer is None:
            return ESTIMATED
        return f"tokenizer of {self.model} (system and user texts, no chat template)"

    def count(self, text: str) -> int:
        if not text:
            return 0
        if self.tokenizer is None:
            return round(len(text) / 4)
        return len(self.tokenizer.encode(text, add_special_tokens=False).ids)


# --- one question --------------------------------------------------------------------------------


def _verdict(state: str) -> str:
    return {"waiting": "not tried", "downloading": "not finished", "reading": "not finished",
            "fallback": "not finished", "used": "read"}.get(state, state)


LIVE_KINDS = ("pages", "checklist", "warning")  # shown live: the page grid, the steps, and warnings


STOPPED_NOTE = "inputs recorded; stopped before the model call, as every dump does"


def shown_steps(message: str) -> str:
    """The checklist as the board shows it: a step the stand-in refusal ended reads as the dump's
    normal stop, not as a failed step (the record keeps the event as it was)."""
    items = json.loads(message)
    for item in items:
        if item.get("state") == "error" and STOP_MESSAGE in item.get("note", ""):
            item["state"], item["note"] = "skipped", STOPPED_NOTE
    return json.dumps(items)


def _event(events: list, show, kind: str, message: str) -> None:
    events.append((kind, message))
    if show is not None and kind in LIVE_KINDS:
        show(kind, shown_steps(message) if kind == "checklist" else message)


async def dump_question(item: dict, settings, model: str, counter: TokenCounter, tools=None, knowledge=None,
                        show=None) -> dict:
    """Run round 1 for one question up to the model call; returns the record written to disk.
    `show`, if given, also gets every event as it happens (the live page grid)."""
    from retriever.executor import WebTools
    from retriever.pipeline import ResearchPipeline

    install_capture()
    holder: dict[str, Any] = {}
    token = _captured.set(holder)
    llm, transport = recording_llm(settings, model)
    recording = RecordingTools(tools if tools is not None else WebTools())
    events: list[tuple[str, str]] = []
    started = time.monotonic()
    try:
        report = await ResearchPipeline(settings, llm=llm, tools=recording, knowledge=knowledge,
                                        on_event=lambda k, m: _event(events, show, k, m)).run(item["question"])
    finally:
        _captured.reset(token)
        await llm.client.close()
    seconds = round(time.monotonic() - started, 1)

    sent = transport.requests
    body = sent[0]["body"] if sent else {}
    messages = {m["role"]: m["content"] for m in body.get("messages", [])}
    system, user = messages.get("system", ""), messages.get("user", "")
    request = {k: v for k, v in body.items() if k != "messages"}

    finding = next((f for f in report.findings if f.subquestion_id == "R1"), None)
    queries = list(finding.queries) if finding else []
    grids = {}
    for kind, message in events:
        if kind == "pages":
            g = json.loads(message)
            grids[g["grid"]] = g
    cards = grids.get("R1", {}).get("cards", [])
    pages = [{"rank": c["rank"], "url": c["url"], "site": c["site"], "title": c["title"],
              "verdict": _verdict(c["state"]), "note": c["note"], "via": c["via"], "chars": c["chars"]}
             for c in cards]
    in_grid = {c["url"] for c in cards}
    not_picked: dict[str, dict] = {}
    for query, hits in recording.results.items():
        for h in hits:
            if h["url"] not in in_grid and h["url"] not in not_picked:
                not_picked[h["url"]] = {**h, "query": query, "verdict": "not picked"}

    result = holder.get("result")
    passages = []
    if result is not None:
        for pid, p in result.shown.passages.items():
            passages.append({"id": pid, "url": p.url, "title": p.title, "start": p.start, "context": p.context, "header": p.header,
                             "words": len(p.text.split()), "text": p.text})

    searches = [t for t in report.stats.timings if t.get("step") == "search"]
    calls = [{"provider": t.get("provider", ""), "query": t.get("query", ""), "outcome": t.get("outcome", ""),
              "results": t.get("results"), "seconds": t.get("seconds"), "error": t.get("error", "")}
             for t in searches]
    retries = [t for t in report.stats.timings if t.get("step") == "search_backoff"]
    stop_note = f"round 1 failed: Error code: {STOP_STATUS}"
    errors = [f"search {c['provider']} ({c['query'][:60]}): {c['outcome']} {c['error']}".strip()
              for c in calls if c["outcome"] not in ("results", "empty")]
    errors += [f"{kind}: {message}" for kind, message in events
               if kind in ("error", "warning") and not message.startswith(stop_note)]

    return {
        "id": item["id"], "question": item["question"], "category": item.get("category", ""),
        "as_of": item.get("as_of"),
        "mode": settings.mode, "budget": settings.budget, "model": model,
        "model_called": len(sent),  # requests that reached the stand-in transport: 1, or 0 with no passages
        "queries": queries,
        "search_calls": calls,
        "search_calls_by_provider": dict(Counter(c["provider"] for c in calls)),
        "search_retries": len(retries),
        "wikimedia_429": holder.get("wikimedia_429", 0),  # answers of HTTP 429, each waited out and sent again
        "wikimedia_wait_seconds": round(holder.get("wikimedia_wait_seconds", 0.0), 1),  # pacing and Retry-After
        "search_results": recording.results,
        "pages": pages,
        "not_picked": list(not_picked.values()),
        "passages": passages,
        "finding": {"status": finding.status, "note": finding.note} if finding else None,
        "prompt": {"system": system, "user": user},
        "request": request,
        "input_tokens": counter.count(system) + counter.count(user),
        "input_tokens_system": counter.count(system),
        "input_tokens_user": counter.count(user),
        "schema_tokens": counter.count(json.dumps(request.get("response_format"))) if request else 0,
        "tokens_method": counter.method,
        "errors": errors,
        "seconds": seconds,
    }


# --- writing -------------------------------------------------------------------------------------


def fence(text: str, lang: str = "text") -> str:
    """A fenced block whose fence is longer than any run of backticks in the text."""
    longest = run = 0
    for ch in text:
        run = run + 1 if ch == "`" else 0
        longest = max(longest, run)
    ticks = "`" * max(4, longest + 1)
    return f"{ticks}{lang}\n{text}\n{ticks}"


def _cell(text: Any) -> str:
    return " ".join(str(text if text is not None else "").split()).replace("|", "\\|")


CACHE_ASSUMED = "The system assumes you cache the prompt and schema where you host the model"
TARGET = 2000  # the question's material in a round's input stays under this (ROADMAP, Design)


def question_tokens(r: dict) -> int:
    """The question's material: the user text, without the fixed system prompt and schema."""
    return r.get("input_tokens_user", r["input_tokens"])


def fixed_note(r: dict) -> str:
    return f"system prompt {r.get('input_tokens_system', 0)} + schema {r.get('schema_tokens', 0)}"


def to_markdown(r: dict) -> str:
    out = [f"# {r['id']}", "", f"**Question:** {r['question']}", "",
           f"Category: {r['category'] or '-'} · as_of: {r['as_of'] or '-'} · mode {r['mode']}, budget {r['budget']}",
           (f"{CACHE_ASSUMED}. Tokens: {question_tokens(r)} of question material; fixed apart, not in that "
            f"count: {fixed_note(r)} ({r['tokens_method']})."),
           f"Model requests stopped before sending: {r['model_called']}. Seconds: {r['seconds']}.", ""]
    out += ["## Queries", ""] + [f"{i}. {q}" for i, q in enumerate(r["queries"], 1)] + [""]
    out += ["## Search calls", "", "| provider | query | outcome | results | seconds | error |", "|---|---|---|---|---|---|"]
    out += [f"| {c['provider']} | {_cell(c['query'])} | {c['outcome']} | {_cell(c['results'])} | {c['seconds']} | "
            f"{_cell(c['error'])} |" for c in r["search_calls"]]
    out += ["", f"Retries after rate limits: {r['search_retries']}.", ""]
    out += ["## Pages picked", "", "| rank | verdict | site | title | note | url |", "|---|---|---|---|---|---|"]
    out += [f"| {p['rank']} | {p['verdict']} | {p['site']} | {_cell(p['title'])} | {_cell(p['note'])}"
            f"{' (via ' + p['via'] + ')' if p['via'] else ''} | {p['url']} |" for p in r["pages"]]
    out += ["", "## Search results not picked", ""]
    out += [f"- {_cell(h['title'])}: {h['url']}" for h in r["not_picked"]] or ["(none)"]
    finding = r.get("finding") or {}
    out += ["", "## Passages selected", "", f"Finding: {finding.get('status', '-')} {finding.get('note', '')}".strip(), ""]
    for p in r["passages"]:
        out += [f"### {p['id']}: {_cell(p['title'])} ({p['words']} words)", "", p["url"] + "  "]
        if p["context"]:
            out += [f"Context: {_cell(p['context'])}"]
        out += ["", fence(p["text"]), ""]
    out += ["## Prompt as sent", ""]
    if r["model_called"]:
        out += ["### System", "", fence(r["prompt"]["system"]), "", "### User", "", fence(r["prompt"]["user"]), ""]
    else:
        out += ["(No prompt: discovery found no passages, so a real run makes no round call.)", ""]
    out += ["## Errors and warnings", ""] + ([f"- {e}" for e in r["errors"]] or ["(none)"])
    return "\n".join(out) + "\n"


def write_record(r: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{r['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    (out / f"{r['id']}.md").write_text(to_markdown(r), encoding="utf-8", newline="\n")


def spread(values: list[int]) -> tuple[int, float, int] | None:
    if not values:
        return None
    return min(values), statistics.median(values), max(values)


def summary(records: list[dict]) -> str:
    records = sorted(records, key=lambda r: r["id"])
    lines = ["# Round 1 inputs: summary", "",
             (f"{CACHE_ASSUMED}: tokens are the question's material; the fixed system prompt and schema are "
              "shown apart, never added in."), "",
             ("| id | category | question tokens | pages read | pages tried | passages | search calls | by provider "
              "| errors | seconds |"), "|---|---|---|---|---|---|---|---|---|---|"]
    for r in records:
        read = sum(1 for p in r["pages"] if p["verdict"] == "read")
        by = ", ".join(f"{k} {v}" for k, v in sorted(r["search_calls_by_provider"].items()))
        tokens = question_tokens(r) if r["model_called"] else "no call"
        lines.append(f"| {r['id']} | {r['category']} | {tokens} | {read} | {len(r['pages'])} | {len(r['passages'])} | "
                     f"{len(r['search_calls'])} | {by} | {len(r['errors'])} | {r['seconds']} |")
    called = [r for r in records if r["model_called"]]
    tokens = spread([question_tokens(r) for r in called])
    calls = spread([len(r["search_calls"]) for r in records])
    methods = sorted({r["tokens_method"] for r in records})
    lines += ["", (f"Questions: {len(records)}; with a round 1 prompt: {len(called)}; "
                   f"with errors or warnings: {sum(1 for r in records if r['errors'])}.")]
    if tokens:
        under = sum(1 for r in called if question_tokens(r) < TARGET)
        fixed = sorted({fixed_note(r) for r in called})
        lines.append(f"Question tokens: min {tokens[0]}, median {tokens[1]:g}, max {tokens[2]}; under {TARGET:,}: "
                     f"{under} of {len(called)} ({'; '.join(methods)}). Fixed apart, not in those counts: "
                     f"{'; '.join(fixed)}.")
    if calls:
        lines.append(f"Search calls a question: min {calls[0]}, median {calls[1]:g}, max {calls[2]}.")
    paced = [r for r in records if "wikimedia_429" in r]  # dumps made before the pacing have no count
    if paced:
        limited = [r for r in paced if r["wikimedia_429"]]
        lines.append(f"Wikimedia HTTP 429 (waited out, then sent again): {sum(r['wikimedia_429'] for r in paced)} "
                     f"in {len(limited)} of {len(paced)} questions.")
    by_cat: dict[str, list[int]] = {}
    for r in called:
        by_cat.setdefault(r["category"] or "-", []).append(question_tokens(r))
    if by_cat:
        lines += ["", "| category | questions | min | median | max |", "|---|---|---|---|---|"]
        for cat, vals in sorted(by_cat.items()):
            lo, mid, hi = spread(vals)
            lines.append(f"| {cat} | {len(vals)} | {lo} | {mid:g} | {hi} |")
    return "\n".join(lines) + "\n"


def write_summary(out: Path) -> str:
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(out.glob("*.json"))]
    text = summary(records)
    (out / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    return text


# --- questions and the command line --------------------------------------------------------------


def load_questions(paths: list[Path], exclude: set[str] = frozenset(), ids: set[str] | None = None) -> list[dict]:
    """id, question, category (the `kind` of the older files) and as_of; nothing else is read."""
    out = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            q = json.loads(line)
            if q["id"] in exclude or (ids is not None and q["id"] not in ids):
                continue
            out.append({"id": q["id"], "question": q["question"], "category": q.get("category") or q.get("kind", ""),
                        "as_of": q.get("as_of")})
    return out


def round_settings(**overrides):
    """The settings of a real rounds-mode run at the standard budget."""
    from retriever.config import load_settings

    return load_settings(mode="rounds", budget="standard", **overrides)


async def dump_all(items: list[dict], out: Path, model: str, counter: TokenCounter, *, concurrency: int = 2,
                   pause: float = 0.0, dump=None, sleep=asyncio.sleep, board=None) -> None:
    """Dump each question into `out`. With a pause, questions run one at a time and the script waits
    `pause` seconds after each one before the next starts, so search providers with a rate limit
    (Wikipedia) are not sent the next question's calls back to back. `board` (retriever.cli.Board)
    shows the progress: the count, each running question's steps and page grid, and a line as each
    one ends, whether questions run one at a time or side by side."""
    dump = dump or dump_question
    hide_the_stand_in_refusal()
    if board is None:
        from rich.console import Console

        from retriever.cli import Board

        board = Board(Console(), len(items))

    async def one(item: dict) -> None:
        show = board.start(item["id"], item["question"])
        try:
            record = await dump(item, round_settings(), model, counter, show=show)
        except BaseException as exc:
            board.finish(item["id"], f"failed: {type(exc).__name__}: {exc}", ok=False)
            raise
        write_record(record, out)
        by_provider = ", ".join(f"{k} {v}" for k, v in sorted(record.get("search_calls_by_provider", {}).items()))
        board.finish(item["id"],
                     f"{question_tokens(record)} tokens of question material ({fixed_note(record)} apart, assumed "
                     f"cached), {len(record['search_calls'])} search calls ({by_provider or 'none'}), "
                     f"{len(record['passages'])} passages, {len(record['errors'])} errors, "
                     f"Wikimedia 429 {record.get('wikimedia_429', 0)} (waited {record.get('wikimedia_wait_seconds', 0)}s), "
                     f"{record['seconds']}s")

    try:
        if pause > 0:
            for i, item in enumerate(items):
                if i:
                    await sleep(pause)
                await one(item)
            return
        slots = asyncio.Semaphore(max(1, concurrency))

        async def held(item: dict) -> None:
            async with slots:
                await one(item)

        await asyncio.gather(*(held(q) for q in items))
    finally:
        board.close()


async def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--questions", nargs="*", type=Path, default=[])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ids", nargs="*", help="only these question ids")
    ap.add_argument("--exclude", nargs="*", default=[])
    ap.add_argument("--skip-existing", action="store_true", help="leave questions already dumped in --out")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--pause", type=float, default=0.0,
                    help="seconds to wait between questions; with a pause, questions run one at a time")
    ap.add_argument("--wikimedia-gap", type=float, default=WIKIMEDIA_GAP,
                    help="seconds between Wikimedia API requests (Wikipedia search, Wikidata); 0: no pause")
    ap.add_argument("--wikimedia-tries", type=int, default=WIKIMEDIA_TRIES,
                    help="sends of one Wikimedia API request answered HTTP 429, the first included (a"
                         " network whose address Wikimedia already limits needs more)")
    ap.add_argument("--no-grid", action="store_true",
                    help="do not draw the live page grids; print one line as each question starts and ends")
    ap.add_argument("--model", default="", help="the model whose tokenizer counts (default: RETRIEVER_LLM_MODEL)")
    ap.add_argument("--summary-only", action="store_true")
    args = ap.parse_args(argv)

    if not args.summary_only:
        os.environ["RETRIEVER_MODE"] = "rounds"
        settings = round_settings()
        model = args.model or settings.llm_model or DEFAULT_MODEL
        counter = TokenCounter(model)
        if counter.error:
            print(f"tokenizer for {model} not loaded ({counter.error}); {ESTIMATED}", file=sys.stderr)
        items = load_questions(args.questions, set(args.exclude), set(args.ids) if args.ids else None)
        if args.skip_existing:
            items = [q for q in items if not (args.out / f"{q['id']}.json").exists()]
        install_wikimedia_pacing(WikimediaPacer(max(0.0, args.wikimedia_gap)), args.wikimedia_tries)
        from rich.console import Console

        from retriever.cli import Board

        at_once = 1 if args.pause > 0 else max(1, args.concurrency)
        print(f"Dumping {len(items)} questions to {args.out}, {at_once} at a time. The first one also loads the "
              f"search, ranking and tokenizer models, so its first lines can take a minute.", flush=True)
        await dump_all(items, args.out, model, counter, concurrency=args.concurrency, pause=args.pause,
                       board=Board(Console(), len(items), grids=not args.no_grid))
    print(write_summary(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
