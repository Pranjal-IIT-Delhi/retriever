"""Async client for any OpenAI-compatible chat endpoint, with validated structured output.

Structured calls ask the server for JSON matching a Pydantic schema. How a model has to be given it
is found by a short check when it is first connected to (`check_format`) and kept in the settings
(`model_formats`): beside the messages, beside them and enforced (`strict`), or in the prompt. What the
check missed is detected on the first failure, and the format steps down: from `json_schema` to `strict`
when the server took the schema and the model never saw it, else JSON mode with the schema attached (llama-cpp-python's server then enforces it with a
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
import ipaddress
import json
import logging
import random
import re
import time
from dataclasses import dataclass
from typing import Any, Protocol, TypeVar, get_args
from urllib.parse import urlsplit

import httpx
import openai
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from .config import Settings, load_settings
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


_LIMIT_HIT = re.compile(r"\b(tokens|requests) per (day|hour|minute)\b[^:]*:\s*limit\s+(\d+),\s*used\s+(\d+)", re.IGNORECASE)


def limit_hit(exc: Exception) -> str:
    """Which limit a refusal names, as Groq words it: " (200,000 tokens a day, 199,663 used)"; "" when it
    names none. A wait for the minute's limit is short; one for the day's comes back with every question."""
    found = _LIMIT_HIT.search(str(exc))
    if not found:
        return ""
    what, period, limit, used = found.groups()
    return f" ({int(limit):,} {what.lower()} {'an' if period.lower() == 'hour' else 'a'} {period.lower()}, {int(used):,} used)"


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
    them itself. With `deep`, in the objects inside it too. It happens where the server does not show the
    model the schema (see `check_format`): Groq with qwen3.8-27b wrote facts_list for facts, or
    answer.sections_list and no facts at all (6 of 6 replies; with the schema in the prompt 0 of 5)."""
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


def strict_schema(node: Any) -> Any:
    """A schema as strict mode takes it: every object closed and all its fields required (an unused one
    comes back empty), without the titles and defaults it does not know."""
    if isinstance(node, list):
        return [strict_schema(n) for n in node]
    if not isinstance(node, dict):
        return node
    out = {k: strict_schema(v) for k, v in node.items() if k not in ("title", "default") or isinstance(v, dict)}
    if out.get("type") == "object" and "properties" in out:
        out["required"], out["additionalProperties"] = list(out["properties"]), False
    return out


# The order in which reply formats are tried. json_object_schema: in the prompt, and attached for servers
# that make a grammar of it.
MODES = ["json_schema", "strict", "json_object_schema", "json_object"]

# The connection check. Its field that matters is optional, with a name no model would think of: a reply
# that fills it has seen the schema, or was held to all of it. (Required fields alone prove nothing: Groq
# holds qwen3.8-27b to those without showing it the schema.) Small, since servers count a schema they show.
CHECK_MESSAGE = "Fill in every field of your reply schema, for this sentence: The sky is blue. Reply in JSON."
CHECK_SCHEMA = {
    "$defs": {"ZqItem": {"type": "object", "properties": {"zq_text": {"type": "string"}}, "required": ["zq_text"]}},
    "type": "object", "required": ["title"],
    "properties": {
        "title": {"type": "string"},
        "zq_items": {"type": "array", "items": {"$ref": "#/$defs/ZqItem"}, "default": [],
                     "description": "Always filled: the sentence"},
    },
}


# How a request can limit the length of a reply, in the order tried: the newer OpenAI models refuse the first
# and name the second, which many other servers do not know. Refused both, a request has no limit.
LENGTH_FIELDS = ("max_tokens", "max_completion_tokens")
# max_completion_tokens is what reasoning models take, and their hidden reasoning is counted in it.
REASONING_ALLOWANCE = 1500
# A field the server does not take, as opposed to a value it does not like: "max_tokens is too large" is no
# reason to stop sending it. (Both lists after bilingual_book_maker, see THIRD_PARTY_NOTICES.md.)
_REFUSED = ("unsupported parameter", "unsupported_parameter", "unknown parameter", "unrecognized", "unrecognised",
            "not supported", "no longer supported", "extra inputs are not permitted", "extra_forbidden")
_BAD_VALUE = re.compile(r"unsupported value|invalid value|must be (?:greater|less|at least|no more)|too large|too small"
                        r"|maximum|minimum|greater than|less than")
# An error about the output format; any other (a prompt that is too long) says nothing about it.
_FORMAT_WORDS = ("response_format", "response format", "schema", "json", "structured output", "grammar")

# Limits on a schema's size, as a refusal states them (after Hercules, see THIRD_PARTY_NOTICES.md).
_MOST_PROPERTIES = re.compile(r"maximum\s+(\d+)\s+object\s+properties", re.IGNORECASE)
_MOST_CHARACTERS = re.compile(r"cannot\s+exceed\s+(\d+)\s+characters", re.IGNORECASE)


def schema_size(node: Any) -> tuple[int, int]:
    """A schema's object properties, and the characters of its names and enum values, as servers count them."""
    if isinstance(node, list):
        sizes = [schema_size(n) for n in node]
    elif isinstance(node, dict):
        sizes = [schema_size(v) for v in node.values()]
        if isinstance(names := node.get("properties"), dict):
            sizes.append((len(names), sum(map(len, names))))
        if isinstance(names := node.get("$defs"), dict):
            sizes.append((0, sum(map(len, names))))
        if isinstance(values := node.get("enum"), list):
            sizes.append((0, sum(len(str(v)) for v in values)))
    else:
        return 0, 0
    return sum(s[0] for s in sizes), sum(s[1] for s in sizes)


def _about_the_format(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(w in text for w in _FORMAT_WORDS)


async def server_version(base_url: str, api_key: str = "") -> str:
    """The version of a model server on this computer or network, "" when it does not say. Ollama, vLLM and
    llama.cpp do; a hosted provider is not asked. Uses no tokens."""
    host = (urlsplit(base_url).hostname or "").lower()
    try:
        near = host == "localhost" or ipaddress.ip_address(host).is_private
    except ValueError:
        near = False
    if not near:
        return ""
    root = base_url.rstrip("/").removesuffix("/v1")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    async with httpx.AsyncClient(timeout=2, headers=headers) as http:
        for path, name in (("/api/version", "version"), ("/version", "version"), ("/props", "build_info")):
            try:
                found = (await http.get(root + path)).json()
            except httpx.TransportError:
                return ""  # nothing answers: the next path would not either
            except ValueError:
                continue
            if isinstance(found, dict) and isinstance(found.get(name), str) and found[name]:
                return found[name]
    return ""


def format_key(server: str, model: str) -> str:
    """A model's name in `model_formats`: the same model can behave differently on another server."""
    parts = urlsplit(server)
    return f"{parts.netloc or server} {model}"


class _Client(AsyncOpenAI):
    """The SDK waits out a rate limit silently, for up to two minutes; here `_complete` does, and says so."""

    def _should_retry(self, response) -> bool:
        return response.status_code != 429 and super()._should_retry(response)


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
        self.check_tokens = 0  # what the connection check used
        self.cache_hint = settings.prompt_cache == "auto"  # turned off if the server rejects the hint
        self.model = model or settings.llm_model
        self._given = client is not None
        self._key = api_key or settings.llm_api_key
        self._connect = lambda: _Client(
            base_url=base_url or settings.llm_base_url,
            api_key=api_key or settings.llm_api_key or "not-needed",
            timeout=settings.llm_timeout,
            max_retries=2,  # the SDK retries 5xx and lost connections; rate limits are handled below
        )
        self.client: AsyncOpenAI | None = client or self._connect()
        self._loop: asyncio.AbstractEventLoop | None = None  # the loop the client's connections are open in
        self.mode = "json_schema" if settings.structured_output == "auto" else settings.structured_output
        self.hint_level = 0 if settings.llm_reasoning == "auto" else len(REASONING_HINTS)
        # gpt-oss: low effort on every call (it rejects "none", so light calls start at "low" too)
        self.low_effort = settings.llm_reasoning == "auto" and is_gpt_oss(self.model)
        if self.low_effort:
            self.hint_level = REASONING_HINTS.index(LOW_EFFORT)
        self.server = str(getattr(self.client, "base_url", "") or base_url or settings.llm_base_url)
        self.format_key = format_key(self.server, self.model)
        self.format_known = False  # checked, or read from the settings
        self.new_version = ""  # of a local server that was upgraded since the last check
        if settings.structured_output == "auto" and self.format_key in settings.model_formats:
            self.mode, self.format_known = settings.model_formats[self.format_key], True
        self._recall()

    @property
    def notes(self) -> dict[str, str | int]:
        """What was learned about this model besides its format (`model_notes`)."""
        return self.settings.model_notes.get(self.format_key, {})

    def _note(self, **changes: str | int | None) -> None:
        """Keep what was learned, now and in the settings for the next start; None removes it."""
        from .settings_edit import save

        kept = {k: v for k, v in {**self.notes, **changes}.items() if v is not None}
        if kept == self.notes:
            return
        self.settings.model_notes[self.format_key] = kept
        try:
            save({"model_notes": {**load_settings().model_notes, self.format_key: kept}})
        except Exception as exc:  # it is learned again next time
            logger.warning("could not save what was learned about %s: %s", self.format_key, exc)

    def _recall(self) -> None:
        """Start from what the model refused before."""
        self.refused = {w for w in str(self.notes.get("refuses", "")).split(", ") if w}
        if "reasoning" in self.refused:
            self.hint_level, self.low_effort = len(REASONING_HINTS), False
        elif "reasoning none" in self.refused:
            self.hint_level = max(self.hint_level, REASONING_HINTS.index(LOW_EFFORT))

    def _refuse(self, option: str) -> None:
        self.refused.add(option)
        logger.info("%s refuses %s; not sending it again", self.format_key, option)
        self._note(refuses=", ".join(sorted(self.refused)))

    def _learn_refusal(self, exc: Exception, sent: dict) -> bool:
        """Whether the server refused an option of those `sent`, which is left out from now on. Only one that
        this call sent: a call beside it may have been refused the same one, and moved on to the next."""
        text = str(exc).lower()
        field = next((f for f in LENGTH_FIELDS if f in sent), None)
        if "temperature" in sent and "temperature" in text:
            refused = "temperature"
        elif field and re.search(rf"\b{field}\b", text) and any(w in text for w in _REFUSED) and not _BAD_VALUE.search(text):
            refused = field
        else:
            return False
        if refused not in self.refused:
            self._refuse(refused)
        return True

    def _length_field(self) -> str | None:
        return next((f for f in LENGTH_FIELDS if f not in self.refused), None)

    def _options(self, max_tokens: int) -> dict[str, int]:
        """Temperature and reply length, as far as the model takes them."""
        out = {} if "temperature" in self.refused else {"temperature": 0}
        if field := self._length_field():
            out[field] = max_tokens + (REASONING_ALLOWANCE if field == "max_completion_tokens" else 0)
        return out

    def _mode_for(self, schema: type[BaseModel]) -> str:
        """The format for this schema: in the prompt where the server has said it takes none this large."""
        most = [self.notes.get(k) for k in ("schema_properties", "schema_characters")]
        if self.mode in ("json_schema", "strict") and self.settings.structured_output == "auto" and any(most):
            size = schema_size(schema.model_json_schema())
            if any(m and n > int(m) for n, m in zip(size, most)):
                return "json_object"
        return self.mode

    def _learn_limit(self, exc: Exception, schema: type[BaseModel]) -> bool:
        """Whether the server refused a schema for its size. The size is kept, so that only schemas this
        large go in the prompt: the model's format still works for the others."""
        if self.settings.structured_output != "auto":
            return False
        size, learned = schema_size(schema.model_json_schema()), {}
        for name, pattern, own in zip(("schema_properties", "schema_characters"),
                                      (_MOST_PROPERTIES, _MOST_CHARACTERS), size):
            if found := pattern.search(str(exc)):
                learned[name] = min(int(found[1]), max(own - 1, 1))  # this one was refused, however it is counted
        if learned:
            logger.info("%s takes no schema this large: %s", self.format_key, learned)
            self._note(**learned)
        return bool(learned)

    async def _forget_after_upgrade(self) -> None:
        """A local server's new version can do what the old one could not: have the model checked again."""
        try:
            version = await server_version(self.server, self._key)
        except Exception as exc:
            logger.info("no version from %s: %s", self.server, exc)
            return
        before = self.notes.get("server")
        if version and before and version != before:
            logger.info("%s went from version %s to %s", self.format_key, before, version)
            self._note(**{**dict.fromkeys(self.notes), "server": before})  # until the check has been made
            self._recall()
            self.format_known, self.new_version = False, version
        elif version:
            self._note(server=version)

    async def check_format(self) -> str:
        """On connecting to a model for the first time: how it must be given the shape of its replies.
        Being accepted says nothing: Groq takes a json_schema for qwen3.8-27b, holds it to the required fields
        and never shows it the rest (57 input tokens where gpt-oss-120b was counted 1,950), so optional ones,
        such as a reply's facts, came back renamed or not at all; strict made it right (2026-12-27). So a very
        short reply is asked for and read. "" when the check could not be made; no format is kept then, and the
        first question finds out as before."""
        if self.settings.structured_output != "auto":
            return self.mode
        await self._forget_after_upgrade()
        if self.format_known:
            return self.mode
        for mode in ("json_schema", "strict"):
            strict = mode == "strict"
            shape = {"name": "check", "schema": strict_schema(CHECK_SCHEMA) if strict else CHECK_SCHEMA, "strict": strict}
            try:
                response = await self._ask_check(shape)
            except (openai.BadRequestError, openai.UnprocessableEntityError, openai.InternalServerError) as exc:
                if not _about_the_format(exc):  # a server that is failing, a model it does not have
                    logger.info("no connection check for %s: %s", self.format_key, exc)
                    return ""
                logger.info("the server refused %s in the connection check: %s", mode, exc)
                continue
            except Exception as exc:  # no connection, a rate limit, a client without options: not an answer
                logger.info("no connection check for %s: %s", self.format_key, exc)
                return ""
            usage = getattr(response, "usage", None)
            self.check_tokens += (getattr(usage, "prompt_tokens", 0) or 0) + (getattr(usage, "completion_tokens", 0) or 0)
            try:
                items = json.loads(extract_json(response.choices[0].message.content or ""))["zq_items"]
                if items and all(isinstance(i["zq_text"], str) for i in items):
                    return self._keep_format(mode)
            except (ValueError, KeyError, TypeError, IndexError):
                pass
        return self._keep_format("json_object_schema")

    async def _ask_check(self, shape: dict) -> Any:
        """The check's call, again without each option the server refuses."""
        while True:
            effort = {"reasoning_effort": "low"} if self.low_effort else {}
            options = self._options(300)
            try:
                return await self._live_client().with_options(max_retries=0, timeout=30).chat.completions.create(
                    model=self.model, messages=[{"role": "user", "content": CHECK_MESSAGE}],
                    response_format={"type": "json_schema", "json_schema": shape}, **options, **effort)
            except (openai.BadRequestError, openai.UnprocessableEntityError) as exc:
                if not self._learn_refusal(exc, options):
                    raise

    def _keep_format(self, mode: str) -> str:
        """Use this format from now on, and write it to the settings for the next start."""
        self.mode, self.format_known = mode, True
        self._note(**{k: None for k in self.notes if k.startswith("failed ")},
                   **({"server": self.new_version} if self.new_version else {}))
        self.new_version = ""
        from .settings_edit import save

        self.settings.model_formats[self.format_key] = mode
        try:
            save({"model_formats": {**load_settings().model_formats, self.format_key: mode}})
        except Exception as exc:  # it is checked again next time
            logger.warning("could not save how %s takes its reply format: %s", self.format_key, exc)
        return mode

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

    def _drop_reasoning_hint(self, exc: Exception, sent: int) -> None:
        """Leave out the reasoning settings of level `sent`, unless a call beside this one has done it."""
        if self.hint_level != sent:
            return
        logger.info("server rejected reasoning settings %s; trying the next option", self.reasoning_hints)
        self.hint_level += 1
        if any(w in str(exc).lower() for w in _REASONING_WORDS):  # not a guess: keep it for the next start
            self._refuse("reasoning" if self.hint_level >= len(REASONING_HINTS) else "reasoning none")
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
        once: str | None = None  # another format for this call alone
        while invalid_replies < 2:
            mode = once or self._mode_for(schema)
            options, level = self._options(max_tokens), self.hint_level
            ctx.budget.charge(reserved=reserved)
            raw, finish = "", None
            try:
                raw, finish = await self._complete(ctx, prompt[0], prompt[1], schema, max_tokens, light, mode)
                reply = extract_json(raw)
                own_names = invented_fields(json.loads(reply), schema, deep=mode in ("json_schema", "strict"))
                if own_names:
                    # its content would be dropped without a word: not one fact of a correct answer was read
                    wrong = ValueError(f"unknown fields {own_names}: use exactly the names of the schema")
                    if mode in ("json_schema", "strict") and (after := self._ignored(wrong, schema, mode, once)):
                        once = after if after != self.mode else None
                        prompt = (system, user)
                        continue
                    raise wrong
                valid = schema.model_validate_json(reply)
                if once is None and mode == self.mode:
                    self._note(**{f"failed {schema.__name__}": None})
                return valid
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
                if self._learn_refusal(exc, options):
                    continue
                if mode in ("json_schema", "strict") and self._learn_limit(exc, schema):
                    once = "json_object"
                    continue
                message = str(exc).lower()
                if self.cache_hint and ("prompt_cache_key" in message or "cache_prompt" in message):
                    self.cache_hint = False
                    logger.info("server rejected the prompt cache hint (%s); sending none", exc)
                    continue
                sent = (light or self.low_effort) and self.reasoning_hints
                if sent and (any(w in message for w in _REASONING_WORDS) or mode not in ("json_schema", "strict")):
                    self._drop_reasoning_hint(exc, level)
                    continue
                if after := self._step_down(exc, mode, once):
                    once = after if after != self.mode else None
                    continue
                if sent:
                    self._drop_reasoning_hint(exc, level)
                    continue
                raise
            except (openai.UnprocessableEntityError, openai.InternalServerError) as exc:
                # Not every server says 400 for an output format it does not know: llama-cpp-python's
                # answers 500 ("Input should be 'text' or 'json_object'"), others 422.
                last_error = exc
                if exc.status_code == 422 and self._learn_refusal(exc, options):
                    continue
                if ("response_format" in str(exc) or "schema" in str(exc)) and (after := self._step_down(exc, mode, once)):
                    once = after if after != self.mode else None
                    continue
                raise
        raise RuntimeError(f"model did not return a valid {schema.__name__}: {last_error}")

    def _ignored(self, exc: Exception, schema: type[BaseModel], sent: str, once: str | None) -> str | None:
        """The format to ask again in after the server took `sent` and did not hold the model to it. A format
        that is known to work is given up at the second such reply in a row to the same schema (small schemas
        come out right even then): one garbled reply must not cost a model its format for good. The count is
        kept in the settings, since `retriever ask` answers one question a start."""
        if self.format_known and once is None and sent == self.mode and self.settings.structured_output == "auto":
            name = f"failed {schema.__name__}"
            if not self.notes.get(name):
                self._note(**{name: 1})
                return MODES[MODES.index(sent) + 1]
        return self._step_down(exc, sent, once, shown=False)

    def _step_down(self, exc: Exception, sent: str, once: str | None, shown: bool = True) -> str | None:
        """The format to ask again in after the server refused `sent`, or (`shown` False) took it and did not
        hold the model to it; None when there is no other (auto only). It is used from now on, unless `sent`
        was for one call. A server that refuses json_schema has no strict one."""
        if self.settings.structured_output != "auto" or sent == MODES[-1]:
            return None
        after = MODES[MODES.index(sent) + 1]
        if shown and after == "strict":
            after = "json_object_schema"
        if once is not None:
            return after
        if sent != self.mode:  # another call has changed it since
            return self.mode
        logger.info("server refused the output format (%s); switching to %s", exc, after)
        self.mode = after
        if self.format_known and (not shown or _about_the_format(exc)):
            self._keep_format(after)  # what was kept no longer works
        return after

    async def _complete(
        self, ctx: RunContext, system: str, user: str, schema: type[BaseModel], max_tokens: int, light: bool = False,
        mode: str = "",
    ) -> tuple[str, str | None]:
        mode = mode or self.mode
        schema_json = schema.model_json_schema()
        if mode in ("json_schema", "strict"):
            strict = mode == "strict"
            response_format = {
                "type": "json_schema",
                "json_schema": {"name": schema.__name__, "schema": strict_schema(schema_json) if strict else schema_json,
                                "strict": strict},
            }
            system_prompt = system
        else:
            response_format = {"type": "json_object"}
            if mode == "json_object_schema":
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
        fixed = system_prompt + ("\n" + json.dumps(schema_json) if mode in ("json_schema", "strict") else "")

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
                        **self._options(max_tokens),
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
                limit, hit = self.settings.llm_rate_limit_wait, limit_hit(exc)
                if waited + wait > limit:
                    raise RateLimited(
                        f"{LIMIT_REACHED} {wait:.0f}s wait, beyond the "
                        f"{limit:.0f}s allowed (RETRIEVER_LLM_RATE_LIMIT_WAIT). "
                        + (f"The limit reached:{hit}." if hit else "A daily quota may be used up.")
                    ) from exc
                _RESUME_AT[self.server] = max(_RESUME_AT.get(self.server, 0.0), time.monotonic() + wait)
                ctx.emit("warning", f"The model provider is rate-limiting{hit}; waiting {wait:.0f}s")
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
