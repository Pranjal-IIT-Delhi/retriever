"""Async client for any OpenAI-compatible chat endpoint, with validated structured output.

Structured calls ask the server for JSON matching a Pydantic schema. Servers that do not
support `json_schema` response formats are detected on the first failure and step down:
first to JSON mode with the schema attached (llama-cpp-python's server then enforces it with a
grammar, so even a small model returns the right shape), then to plain JSON mode. Either way
the schema is also in the prompt.

Token savings:
* Output that fails validation is repaired with a small call that carries only the broken
  JSON and the error, not the original prompt (which can hold thousands of tokens of
  passages). Only a reply with no JSON at all, or one cut off by the token limit, is retried
  with the full prompt.
* "Light" calls (extraction, query rewriting, support checks) ask the server to skip hidden
  reasoning, which thinking models otherwise spend on simple, mechanical steps. First
  `reasoning_effort: "none"` (Ollama) with `chat_template_kwargs` (vLLM, llama.cpp); if the
  server rejects that, `reasoning_effort: "low"` (gpt-oss and other models that only accept
  low / medium / high); if that is rejected too, nothing. Each rejection happens once.
* gpt-oss (any model whose name holds "gpt-oss") reasons at "medium" unless told otherwise,
  on every call. It is sent `reasoning_effort: "low"` on every call, light or not, unless
  `llm_reasoning` is `default` or the server rejects the setting.

Token counts: input (prompt) and output tokens are kept apart, because output costs more.
Hidden reasoning is output: it is counted inside the output tokens and also on its own. The
server's own count is used when it gives one (`completion_tokens_details.reasoning_tokens`);
otherwise, when the reply carries its reasoning text (`reasoning_content`, `reasoning`, or a
`<think>` block), its share of the output tokens is estimated by characters, and the call is
counted as estimated. A server that hides its reasoning and does not count it shows none.

Prompt caching: the system assumes you cache the prompt and schema wherever you host the
model. Every call sends its fixed part first (the system prompt, then the schema) and the
question's material (the question, the answer so far, passages, facts) after it, so a server
with prefix caching reuses the fixed part. With `prompt_cache` at `auto`, servers known to take
a cache hint get one: OpenAI `prompt_cache_key` (one key per schema), a detected llama.cpp
`cache_prompt`. No hint goes to any other server, so none can reject one it does not know; many
cache a repeated prefix on their own (DeepSeek, vLLM, Ollama). Cached input tokens are
counted as the server reports them (`prompt_tokens_details.cached_tokens`; DeepSeek's
`prompt_cache_hit_tokens`).

Tokens used (total) leave the fixed part out: it is reported apart (`instruction_tokens`).
Servers report only a call's total input, so the fixed part's share of it is estimated by
counting words and runs of punctuation in the fixed text and in the question's material
(`fixed_share`).

Rate limits: when the provider answers 429, every call to that server waits the time the
provider asks for (`retry-after`, or the token-limit reset time), so parallel calls do not
keep hitting the limit. A wait longer than `RETRIEVER_LLM_RATE_LIMIT_WAIT` gives up with a
clear message (for example when a daily quota is used up).
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import time
from dataclasses import dataclass
from typing import Any, Protocol, TypeVar, get_args
from urllib.parse import urlsplit

import openai
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from .config import Settings
from .context import RunContext
from .models import StageTokens

logger = logging.getLogger("retriever.llm")
T = TypeVar("T", bound=BaseModel)

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
# The stage each structured reply belongs to, for the per-stage token counts (repairs included).
STAGES = {
    "Plan": "plan",
    "QueryRewrite": "rewrite",
    "ClaimExtraction": "extract",
    "SentenceExtraction": "extract",
    "SlotExtraction": "extract",
    "SupportJudgement": "support_check",
    "Review": "review",
    "QuestionFrame": "classify",
    "AnswerDraft": "write",
    "ShortAnswer": "write",
    "RoundReply": "round",
    "RoundSentenceReply": "round",
    "FollowUpReply": "follow-up",
}

_REASONING_WORDS = ("reasoning", "chat_template", "enable_thinking", "think")
MAX_REPAIR_CHARS = 12_000

# Settings tried in order on light calls; a server that rejects one gets the next.
REASONING_HINTS: list[dict] = [
    {"reasoning_effort": "none", "extra_body": {"chat_template_kwargs": {"enable_thinking": False}}},
    {"reasoning_effort": "low"},
]

# When each model server may be called again after a rate limit (monotonic clock), shared by
# every client in this process so parallel calls and later runs all respect it.
_RESUME_AT: dict[str, float] = {}
_DURATION_RE = re.compile(r"(\d+(?:\.\d+)?)(ms|h|m|s)")


LOW_EFFORT = {"reasoning_effort": "low"}


def is_gpt_oss(model: str) -> bool:
    """gpt-oss by its model name ("openai/gpt-oss-120b", "gpt-oss:20b", ...)."""
    return "gpt-oss" in (model or "").lower()


@dataclass
class TokenCount:
    """One call's tokens. `output` includes the reasoning; `reasoning` is None when the server
    neither counted it nor returned its text."""

    input: int = 0
    output: int = 0
    reasoning: int | None = None
    estimated: bool = False  # reasoning estimated from its share of the output's characters
    reported: bool = False  # the server reported usage at all
    cached: int = 0  # input tokens the server read from its prompt cache
    instructions: int = 0  # input tokens that are the fixed system prompt and schema (estimated)


def _field(obj, name: str):
    return obj.get(name) if isinstance(obj, dict) else getattr(obj, name, None)


def reasoning_text(message, content: str) -> str:
    """The reply's reasoning as text, where the server returns it: a separate field
    (`reasoning_content` from llama.cpp, vLLM and DeepSeek; `reasoning` from Groq and Ollama)
    or a `<think>` block in the content."""
    for name in ("reasoning_content", "reasoning"):
        text = _field(message, name)
        if isinstance(text, str) and text.strip():
            return text
    return "\n".join(m.group(0) for m in _THINK_RE.finditer(content or ""))


def token_count(usage, thinking: str = "", content: str = "") -> TokenCount:
    """Input and output tokens as the server reports them, and the reasoning inside the output.
    Output tokens include reasoning on OpenAI-compatible servers; a server whose reasoning count
    is larger than its output count left it out, so it is added."""
    if not usage:
        return TokenCount()
    count = TokenCount(input=_field(usage, "prompt_tokens") or 0, output=_field(usage, "completion_tokens") or 0,
                       reported=True, cached=cached_tokens(usage))
    details = _field(usage, "completion_tokens_details")
    reported = _field(details, "reasoning_tokens") if details is not None else None
    if isinstance(reported, int) and (reported > 0 or not thinking):
        count.reasoning = reported
        if reported > count.output:
            count.output += reported
    elif thinking:
        answer = _THINK_RE.sub("", content or "")
        count.reasoning = round(count.output * len(thinking) / max(1, len(thinking) + len(answer)))
        count.estimated = True
    return count


def cached_tokens(usage) -> int:
    """Input tokens the server read from its prompt cache: `prompt_tokens_details.cached_tokens`
    (OpenAI's field, which other OpenAI-compatible servers copy) or `prompt_cache_hit_tokens`
    (DeepSeek); 0 when the server says nothing."""
    details = _field(usage, "prompt_tokens_details")
    cached = _field(details, "cached_tokens") if details is not None else None
    if not isinstance(cached, int):
        cached = _field(usage, "prompt_cache_hit_tokens")
    return cached if isinstance(cached, int) and cached > 0 else 0


_PIECE = re.compile(r"\w+|[^\w\s]+")


def fixed_share(fixed: str, material: str) -> float:
    """The fixed part's share of a prompt's tokens. Servers report only the total, so it is
    estimated by counting words and runs of punctuation on each side, which tokenizers split
    alike for prose and for JSON schemas; counting characters would not, since a schema has
    fewer characters a token than prose. On the 58 round-1 prompts dumped on 2026-12-15, with
    five tokenizers (gpt-oss, Qwen 2.5, DeepSeek V3, Mistral Nemo, Llama 3.1), the question's
    material came out 2.6% to 5.0% low on average (at worst 19.2% low); by characters it came out
    9.8% to 12.5% high (at worst 23.3% high)."""
    f, m = len(_PIECE.findall(fixed)), len(_PIECE.findall(material))
    return f / max(1, f + m)


def cache_hints(base_url: str, server_name: str, schema_name: str) -> dict:
    """The cache hint for a server known to take one, else nothing (no server is sent a field it
    may not know). OpenAI: `prompt_cache_key`, one key per schema, so calls with the same fixed
    part go to the same cache. llama.cpp (detected on this computer): `cache_prompt`."""
    host = (urlsplit(base_url).hostname or "").lower()
    if host == "api.openai.com":
        return {"prompt_cache_key": f"retriever-{schema_name}"}
    if "llama.cpp" in server_name:
        return {"cache_prompt": True}
    return {}


# how the message of RateLimited starts; a question set stops on it (suites.limit_reached)
LIMIT_REACHED = "The model provider is rate-limiting and asks for a"


class RateLimited(RuntimeError):
    """The model provider's rate limit needs a longer wait than allowed."""


def parse_duration(text: str) -> float | None:
    """Seconds in "7.66s", "2m59.5s", "1h2m", "250ms" or a plain number of seconds."""
    text = text.strip().lower()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        pass
    parts = _DURATION_RE.findall(text)
    if not parts:
        return None
    scale = {"ms": 0.001, "s": 1, "m": 60, "h": 3600}
    return sum(float(n) * scale[unit] for n, unit in parts)


def retry_after(exc: openai.RateLimitError) -> float | None:
    headers = getattr(getattr(exc, "response", None), "headers", None) or {}
    if (ms := headers.get("retry-after-ms")) and (value := parse_duration(ms)) is not None:
        return value / 1000
    for name in ("retry-after", "x-ratelimit-reset-tokens"):
        if (raw := headers.get(name)) and (value := parse_duration(raw)) is not None:
            return value
    return None

REPAIR_SYSTEM = """You fix JSON so that it is valid for a schema.
Keep the content. Change only what the error requires. Reply with one JSON object only."""

REPAIR_USER = """This JSON is not valid for the {schema} schema.

ERROR:
{error}

JSON:
{raw}
"""


class LanguageModel(Protocol):
    async def structured(
        self,
        ctx: RunContext,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_tokens: int = 1500,
        reserved: bool = False,
        light: bool = False,
    ) -> T: ...


def extract_json(text: str) -> str:
    """Pull the JSON object out of a model reply (drops reasoning tags and code fences)."""
    cleaned = _THINK_RE.sub("", text).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object in model output")
    return cleaned[start : end + 1]


def invented_fields(data: Any, schema: type[BaseModel], deep: bool = True) -> list[str]:
    """Fields the schema does not have, where a reply also leaves out some it does have: the model named
    them itself. With `deep`, in the objects inside it too. Not every server holds the model to a
    json_schema: Groq with qwen3.8-27b wrote facts_list for facts, or answer.sections_list and no facts at
    all (4 of 4 replies; with the schema in the prompt 0 of 3, 2026-12-27)."""
    if not isinstance(data, dict):
        return []
    known = {name for field, info in schema.model_fields.items() for name in (field, info.alias) if name}
    found = sorted(set(data) - known) if set(schema.model_fields) - set(data) else []
    for field, info in schema.model_fields.items() if deep else ():
        inner = next((a for a in (info.annotation, *get_args(info.annotation))
                      if isinstance(a, type) and issubclass(a, BaseModel)), None)
        if inner is not None:
            value = data.get(field)
            for item in value if isinstance(value, list) else [value]:
                found += [f"{field}.{name}" for name in invented_fields(item, inner)]
    return list(dict.fromkeys(found))


class OpenAICompatibleLLM:
    def __init__(
        self,
        settings: Settings,
        client: AsyncOpenAI | None = None,
        *,
        base_url: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
        server_name: str = "",
    ):
        """`server_name` is how the server was found (endpoint.Endpoint.source, e.g. "detected
        llama.cpp"), for the cache hint."""
        self.settings = settings
        self.server_name = server_name
        self.cache_hint = settings.prompt_cache == "auto"  # turned off if the server rejects the hint
        self.model = model or settings.llm_model
        self._given = client is not None
        self._connect = lambda: AsyncOpenAI(
            base_url=base_url or settings.llm_base_url,
            api_key=api_key or settings.llm_api_key or "not-needed",
            timeout=settings.llm_timeout,
            max_retries=2,  # the SDK retries 5xx and short 429s; longer rate limits are handled below
        )
        self.client: AsyncOpenAI | None = client or self._connect()
        self._loop: asyncio.AbstractEventLoop | None = None  # the loop the client's connections are open in
        self.mode = "json_schema" if settings.structured_output in ("auto", "json_schema") else "json_object"
        self.hint_level = 0 if settings.llm_reasoning == "auto" else len(REASONING_HINTS)
        # gpt-oss: low effort on every call (it rejects "none", so light calls start at "low" too)
        self.low_effort = settings.llm_reasoning == "auto" and is_gpt_oss(self.model)
        if self.low_effort:
            self.hint_level = REASONING_HINTS.index(LOW_EFFORT)
        self.server = str(getattr(self.client, "base_url", "") or base_url or settings.llm_base_url)

    def _live_client(self) -> AsyncOpenAI:
        """The client, a new one when the last was used in another asyncio loop: its open connections
        belong to that loop, and once it has ended the first call failed with "Event loop is closed"."""
        loop = asyncio.get_running_loop()
        if self.client is None or not self._given and self._loop not in (None, loop):
            self.client = self._connect()
        self._loop = loop
        return self.client

    async def close(self) -> None:
        """Close the open connections; the next call opens new ones. A client that was given is left alone."""
        if self._given or self.client is None:
            return
        client, self.client = self.client, None
        if self._loop in (None, asyncio.get_running_loop()):
            await client.close()

    @property
    def reasoning_hints(self) -> dict | None:
        """The reasoning settings sent on light calls now, or None."""
        return REASONING_HINTS[self.hint_level] if self.hint_level < len(REASONING_HINTS) else None

    def _drop_reasoning_hint(self) -> None:
        logger.info("server rejected reasoning settings %s; trying the next option", self.reasoning_hints)
        self.hint_level += 1
        if self.hint_level >= len(REASONING_HINTS):
            self.low_effort = False

    def reasoning_settings(self, light: bool) -> dict:
        """What a call sends about reasoning: the light-call hints, or for gpt-oss low effort on every call."""
        if light or self.low_effort:
            return dict(self.reasoning_hints or {})
        return {}

    async def structured(
        self,
        ctx: RunContext,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_tokens: int = 1500,
        reserved: bool = False,
        light: bool = False,
    ) -> T:
        """One validated structured reply. `light` marks mechanical steps that need no reasoning."""
        last_error: Exception | None = None
        prompt = (system, user)
        invalid_replies = 0
        while invalid_replies < 2:
            ctx.budget.charge(reserved=reserved)
            raw, finish = "", None
            try:
                raw, finish = await self._complete(ctx, prompt[0], prompt[1], schema, max_tokens, light)
                reply = extract_json(raw)
                own_names = invented_fields(json.loads(reply), schema, deep=self.mode == "json_schema")
                if own_names:
                    # its content would be dropped without a word: not one fact of a correct answer was read
                    wrong = ValueError(f"unknown fields {own_names}: use exactly the names of the schema")
                    if self.mode == "json_schema" and self._step_down(wrong):
                        prompt = (system, user)  # the schema goes in the prompt from now on
                        continue
                    raise wrong
                return schema.model_validate_json(reply)
            except (ValidationError, ValueError) as exc:
                invalid_replies += 1
                last_error = exc
                logger.warning("invalid %s output (%s), retrying: %s", schema.__name__, finish, exc)
                if finish == "length" or "{" not in raw or not re.search(r"\w", raw[raw.find("{"):]):
                    # Nothing usable to repair ("{}" too: qwen3.8-27b, not shown the question again, filled it
                    # with "No question provided"): ask again with the full prompt.
                    prompt = (system, user + _retry_note(schema, exc, truncated=finish == "length"))
                    if finish == "length":
                        max_tokens = int(max_tokens * 1.5)
                else:
                    # Repair only the reply; the original prompt is not needed for that.
                    prompt = (
                        REPAIR_SYSTEM,
                        REPAIR_USER.format(schema=schema.__name__, error=str(exc)[:600], raw=raw[:MAX_REPAIR_CHARS]),
                    )
                    light = True
            except openai.BadRequestError as exc:
                last_error = exc
                if _generation_rejected(exc):
                    # The server checked the model's reply and refused it (Groq: json_validate_failed),
                    # usually because hidden reasoning used up max_tokens. This is a bad reply, not an
                    # unsupported setting: keep the mode and reasoning settings.
                    failed = _failed_generation(exc)
                    try:
                        return schema.model_validate_json(extract_json(failed))  # our check may accept it
                    except (ValidationError, ValueError):
                        pass
                    invalid_replies += 1
                    logger.warning("server rejected the %s reply (%s); retrying with more tokens", schema.__name__, exc)
                    prompt = (system, user + _retry_note(schema, exc, truncated=True))
                    max_tokens *= 2
                    continue
                message = str(exc).lower()
                if self.cache_hint and ("prompt_cache_key" in message or "cache_prompt" in message):
                    self.cache_hint = False
                    logger.info("server rejected the prompt cache hint (%s); sending none", exc)
                    continue
                sent = (light or self.low_effort) and self.reasoning_hints
                if sent and (any(w in message for w in _REASONING_WORDS) or self.mode != "json_schema"):
                    self._drop_reasoning_hint()
                    continue
                if self._step_down(exc):
                    continue
                if sent:
                    self._drop_reasoning_hint()
                    continue
                raise
            except (openai.UnprocessableEntityError, openai.InternalServerError) as exc:
                # Not every server says 400 for an output format it does not know: llama-cpp-python's
                # answers 500 ("Input should be 'text' or 'json_object'"), others 422.
                last_error = exc
                if ("response_format" in str(exc) or "schema" in str(exc)) and self._step_down(exc):
                    continue
                raise
        raise RuntimeError(f"model did not return a valid {schema.__name__}: {last_error}")

    def _step_down(self, exc: Exception) -> bool:
        """Use the next simpler output format after the server refused this one (auto only)."""
        modes = ["json_schema", "json_object_schema", "json_object"]
        if self.settings.structured_output != "auto" or self.mode == modes[-1]:
            return False
        self.mode = modes[modes.index(self.mode) + 1]
        logger.info("server refused the output format (%s); switching to %s", exc, self.mode)
        return True

    async def _complete(
        self, ctx: RunContext, system: str, user: str, schema: type[BaseModel], max_tokens: int, light: bool = False
    ) -> tuple[str, str | None]:
        schema_json = schema.model_json_schema()
        if self.mode == "json_schema":
            response_format = {
                "type": "json_schema",
                "json_schema": {"name": schema.__name__, "schema": schema_json, "strict": False},
            }
            system_prompt = system
        else:
            response_format = {"type": "json_object"}
            if self.mode == "json_object_schema":
                response_format["schema"] = schema_json  # llama-cpp-python turns this into a grammar
            system_prompt = (
                f"{system}\n\nReply with one JSON object that matches this JSON Schema:\n{json.dumps(schema_json)}"
            )
        extra = self.reasoning_settings(light)
        hint = cache_hints(self.server, self.server_name, schema.__name__) if self.cache_hint else {}
        if hint:
            extra["extra_body"] = {**extra.get("extra_body", {}), **hint}
        # The fixed part, first in every call: the system prompt, and the schema (in the system
        # prompt in the JSON modes, beside the messages in json_schema mode).
        fixed = system_prompt + ("\n" + json.dumps(schema_json) if self.mode == "json_schema" else "")

        started = time.monotonic()
        waited = 0.0
        slept = 0.0  # time spent waiting out rate limits, this call's or another's
        attempt = 0
        while True:
            pause = _RESUME_AT.get(self.server, 0.0) - time.monotonic()
            if pause > 0:
                await asyncio.sleep(pause)
                slept += pause
            try:
                async with ctx.llm_slots:
                    response = await self._live_client().chat.completions.create(
                        model=self.model,
                        temperature=0,
                        max_tokens=max_tokens,
                        response_format=response_format,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user},
                        ],
                        **extra,
                    )
                break
            except openai.RateLimitError as exc:
                wait = retry_after(exc)
                wait = min(60.0, 5.0 * 2**attempt) if wait is None else wait + random.uniform(0.2, 1.5)
                limit = self.settings.llm_rate_limit_wait
                if waited + wait > limit:
                    raise RateLimited(
                        f"{LIMIT_REACHED} {wait:.0f}s wait, beyond the "
                        f"{limit:.0f}s allowed (RETRIEVER_LLM_RATE_LIMIT_WAIT). A daily quota may be used up."
                    ) from exc
                _RESUME_AT[self.server] = max(_RESUME_AT.get(self.server, 0.0), time.monotonic() + wait)
                ctx.emit("warning", f"The model provider is rate-limiting; waiting {wait:.0f}s")
                waited += wait
                attempt += 1
        choice = response.choices[0]
        content = choice.message.content or ""
        usage = response.usage
        ctx.stats.llm_calls += 1
        stage = ctx.stats.stages.setdefault(STAGES.get(schema.__name__, schema.__name__), StageTokens())
        stage.calls += 1
        thinking = reasoning_text(choice.message, content)
        count = token_count(usage, thinking, content)
        if count.reported:
            ctx.budget.tokens += count.input + count.output
            ctx.stats.prompt_tokens += count.input
            ctx.stats.completion_tokens += count.output
            ctx.stats.reasoning_tokens += count.reasoning or 0
            ctx.stats.reasoning_estimated_calls += count.estimated
            count.instructions = round(count.input * fixed_share(fixed, user))
            ctx.stats.instruction_tokens += count.instructions
            ctx.stats.cached_tokens += count.cached
            stage.prompt_tokens += count.input
            stage.completion_tokens += count.output
            stage.reasoning_tokens += count.reasoning or 0
            stage.instruction_tokens += count.instructions
            stage.cached_tokens += count.cached
        seconds = time.monotonic() - started
        ctx.record("model", seconds, started=started, stage=STAGES.get(schema.__name__, schema.__name__),
                   rate_limit_wait=round(slept, 2), prompt_tokens=count.input if count.reported else None,
                   completion_tokens=count.output if count.reported else None, reasoning_tokens=count.reasoning)
        self._log(schema.__name__, system_prompt, user, content, seconds, count,
                  getattr(choice, "finish_reason", None), thinking, extra)
        return content, getattr(choice, "finish_reason", None)

    def _log(self, name: str, system: str, user: str, output: str, seconds: float, count: TokenCount,
             finish=None, thinking: str = "", sent: dict | None = None) -> None:
        if not self.settings.llm_log_file:
            return
        entry = {"ts": time.time(), "schema": name, "stage": STAGES.get(name, name), "seconds": round(seconds, 2),
                 "prompt_tokens": count.input if count.reported else None,
                 "completion_tokens": count.output if count.reported else None,
                 "reasoning_tokens": count.reasoning, "reasoning_estimated": count.estimated,
                 "instruction_tokens": count.instructions if count.reported else None,
                 "cached_tokens": count.cached if count.reported else None,
                 "reasoning_effort": (sent or {}).get("reasoning_effort"),
                 "cache_hint": (sent or {}).get("extra_body", {}).get("prompt_cache_key")
                 or (sent or {}).get("extra_body", {}).get("cache_prompt"),
                 "finish": finish, "system": system, "user": user, "output": output, "reasoning": thinking}
        try:
            with open(self.settings.llm_log_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError as exc:
            logger.warning("could not write model log: %s", exc)


def _generation_rejected(exc: openai.BadRequestError) -> bool:
    """The server refused the model's own reply (as opposed to a request setting)."""
    text = str(exc).lower()
    return exc.code == "json_validate_failed" or "failed to validate json" in text or "failed_generation" in text


def _failed_generation(exc: openai.BadRequestError) -> str:
    body = exc.body if isinstance(exc.body, dict) else {}
    value = body.get("failed_generation")
    return value if isinstance(value, str) else ""


def _retry_note(schema: type[BaseModel], error: Exception, truncated: bool) -> str:
    if truncated:
        return f"\n\nYour previous reply was cut off. Reply again with a shorter {schema.__name__} JSON object."
    return (
        f"\n\nYour previous reply was not valid for the {schema.__name__} schema:\n"
        f"{str(error)[:600]}\nReply again with one corrected JSON object only."
    )
