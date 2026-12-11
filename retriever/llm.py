"""Async client for any OpenAI-compatible chat endpoint, with validated structured output.

Structured calls ask the server for JSON matching a Pydantic schema. Servers that do not
support `json_schema` response formats are detected on the first failure and switched to
plain JSON mode with the schema in the prompt.

Token savings:
* Output that fails validation is repaired with a small call that carries only the broken
  JSON and the error, not the original prompt (which can hold thousands of tokens of
  passages). Only a reply with no JSON at all, or one cut off by the token limit, is retried
  with the full prompt.
* "Light" calls (extraction, query rewriting, support checks) ask the server to skip hidden
  reasoning, which thinking models otherwise spend on simple, mechanical steps. Ollama reads
  `reasoning_effort`; vLLM and llama.cpp read `chat_template_kwargs`. A server that rejects
  these settings is detected on the first failure and never sent them again.
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Protocol, TypeVar

import openai
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from .config import Settings
from .context import RunContext

logger = logging.getLogger("retriever.llm")
T = TypeVar("T", bound=BaseModel)

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_REASONING_WORDS = ("reasoning", "chat_template", "enable_thinking", "think")
MAX_REPAIR_CHARS = 12_000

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


class OpenAICompatibleLLM:
    def __init__(
        self,
        settings: Settings,
        client: AsyncOpenAI | None = None,
        *,
        base_url: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
    ):
        self.settings = settings
        self.model = model or settings.llm_model
        self.client = client or AsyncOpenAI(
            base_url=base_url or settings.llm_base_url,
            api_key=api_key or settings.llm_api_key or "not-needed",
            timeout=settings.llm_timeout,
            max_retries=3,  # the SDK backs off on 429 / 5xx by itself
        )
        self.mode = "json_schema" if settings.structured_output in ("auto", "json_schema") else "json_object"
        self.reasoning_hints = settings.llm_reasoning == "auto"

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
                return schema.model_validate_json(extract_json(raw))
            except (ValidationError, ValueError) as exc:
                invalid_replies += 1
                last_error = exc
                logger.warning("invalid %s output (%s), retrying: %s", schema.__name__, finish, exc)
                if finish == "length" or "{" not in raw:
                    # Nothing usable to repair: ask again with the full prompt.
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
                message = str(exc).lower()
                if light and self.reasoning_hints and (any(w in message for w in _REASONING_WORDS) or self.mode != "json_schema"):
                    logger.info("server rejected reasoning settings; not sending them again")
                    self.reasoning_hints = False
                    continue
                if self.mode == "json_schema" and self.settings.structured_output == "auto":
                    logger.info("server rejected json_schema output; switching to json_object mode")
                    self.mode = "json_object"
                    continue
                if light and self.reasoning_hints:
                    self.reasoning_hints = False
                    continue
                raise
        raise RuntimeError(f"model did not return a valid {schema.__name__}: {last_error}")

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
            system_prompt = (
                f"{system}\n\nReply with one JSON object that matches this JSON Schema:\n{json.dumps(schema_json)}"
            )
        extra: dict = {}
        if light and self.reasoning_hints:
            extra = {"reasoning_effort": "none", "extra_body": {"chat_template_kwargs": {"enable_thinking": False}}}

        started = time.monotonic()
        async with ctx.llm_slots:
            response = await self.client.chat.completions.create(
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
        choice = response.choices[0]
        content = choice.message.content or ""
        usage = response.usage
        ctx.stats.llm_calls += 1
        if usage:
            ctx.stats.prompt_tokens += usage.prompt_tokens or 0
            ctx.stats.completion_tokens += usage.completion_tokens or 0
        self._log(schema.__name__, system_prompt, user, content, time.monotonic() - started)
        return content, getattr(choice, "finish_reason", None)

    def _log(self, name: str, system: str, user: str, output: str, seconds: float) -> None:
        if not self.settings.llm_log_file:
            return
        entry = {"ts": time.time(), "schema": name, "seconds": round(seconds, 2), "system": system, "user": user, "output": output}
        try:
            with open(self.settings.llm_log_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError as exc:
            logger.warning("could not write model log: %s", exc)


def _retry_note(schema: type[BaseModel], error: Exception, truncated: bool) -> str:
    if truncated:
        return f"\n\nYour previous reply was cut off. Reply again with a shorter {schema.__name__} JSON object."
    return (
        f"\n\nYour previous reply was not valid for the {schema.__name__} schema:\n"
        f"{str(error)[:600]}\nReply again with one corrected JSON object only."
    )
