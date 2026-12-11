from types import SimpleNamespace

import httpx
import openai
import pytest

from retriever.context import BudgetExceeded
from retriever.llm import OpenAICompatibleLLM, extract_json
from retriever.models import QueryRewrite


class FakeCompletions:
    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=reply))],
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
        )


def make_llm(settings, replies):
    completions = FakeCompletions(replies)
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return OpenAICompatibleLLM(settings, client=client), completions


def bad_request():
    request = httpx.Request("POST", "http://localhost/v1/chat/completions")
    return openai.BadRequestError("response_format not supported", response=httpx.Response(400, request=request), body=None)


def test_extract_json_strips_reasoning_and_fences():
    assert extract_json('<think>{"no": 1}</think>\n```json\n{"a": 1}\n```') == '{"a": 1}'
    with pytest.raises(ValueError):
        extract_json("no json here")


@pytest.mark.asyncio
async def test_valid_reply_is_parsed_and_counted(ctx):
    llm, completions = make_llm(ctx.settings, ['{"search_queries": ["a", "b"]}'])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == ["a", "b"]
    assert completions.requests[0]["response_format"]["type"] == "json_schema"
    assert ctx.stats.llm_calls == 1 and ctx.stats.prompt_tokens == 10


@pytest.mark.asyncio
async def test_invalid_reply_is_repaired_with_error_feedback(ctx):
    llm, completions = make_llm(ctx.settings, ['{"search_queries": "oops"}', '{"search_queries": ["fixed"]}'])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == ["fixed"]
    assert "not valid" in completions.requests[1]["messages"][1]["content"]


@pytest.mark.asyncio
async def test_server_without_json_schema_switches_to_json_object(ctx):
    llm, completions = make_llm(ctx.settings, [bad_request(), '{"search_queries": ["x"]}'])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == ["x"]
    assert completions.requests[1]["response_format"] == {"type": "json_object"}
    assert "JSON Schema" in completions.requests[1]["messages"][0]["content"]
    assert llm.mode == "json_object"


@pytest.mark.asyncio
async def test_budget_is_enforced_and_reserve_kept_for_the_answer(ctx):
    ctx.budget.max_llm_calls = 3  # 2 are reserved for writing the answer
    llm, _ = make_llm(ctx.settings, ['{"search_queries": []}'] * 3)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    with pytest.raises(BudgetExceeded):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, reserved=True)
