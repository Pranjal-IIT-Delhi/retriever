"""Async client for any OpenAI-compatible chat endpoint, with validated structured output.

Structured calls ask the server for JSON matching a Pydantic schema. Servers that do not
support `json_schema` response formats are detected on the first failure and switched to
plain JSON mode with the schema in the prompt. Output that fails validation is retried once,
with the validation error shown to the model so it can repair its answer.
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

    async def structured(
        self,
        ctx: RunContext,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_tokens: int = 1500,
        reserved: bool = False,
    ) -> T:
        last_error: Exception | None = None
        repair_note = ""
        invalid_replies = 0
        while invalid_replies < 2:
            ctx.budget.charge(reserved=reserved)
            try:
                raw = await self._complete(ctx, system, user + repair_note, schema, max_tokens)
                return schema.model_validate_json(extract_json(raw))
            except (ValidationError, ValueError) as exc:
                invalid_replies += 1
                last_error = exc
                repair_note = (
                    f"\n\nYour previous reply was not valid for the {schema.__name__} schema:\n"
                    f"{str(exc)[:600]}\nReply again with one corrected JSON object only."
                )
                logger.warning("invalid %s output, retrying: %s", schema.__name__, exc)
            except openai.BadRequestError as exc:
                last_error = exc
                if self.mode == "json_schema" and self.settings.structured_output == "auto":
                    logger.info("server rejected json_schema output; switching to json_object mode")
                    self.mode = "json_object"
                    continue
                raise
        raise RuntimeError(f"model did not return a valid {schema.__name__}: {last_error}")

    async def _complete(self, ctx: RunContext, system: str, user: str, schema: type[BaseModel], max_tokens: int) -> str:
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
            )
        content = response.choices[0].message.content or ""
        usage = response.usage
        ctx.stats.llm_calls += 1
        if usage:
            ctx.stats.prompt_tokens += usage.prompt_tokens or 0
            ctx.stats.completion_tokens += usage.completion_tokens or 0
        self._log(schema.__name__, system_prompt, user, content, time.monotonic() - started)
        return content

    def _log(self, name: str, system: str, user: str, output: str, seconds: float) -> None:
        if not self.settings.llm_log_file:
            return
        entry = {"ts": time.time(), "schema": name, "seconds": round(seconds, 2), "system": system, "user": user, "output": output}
        try:
            with open(self.settings.llm_log_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError as exc:
            logger.warning("could not write model log: %s", exc)
