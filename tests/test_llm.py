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
        reply, finish = reply if isinstance(reply, tuple) else (reply, "stop")
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=reply), finish_reason=finish)],
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
        )


def make_llm(settings, replies):
    completions = FakeCompletions(replies)
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return OpenAICompatibleLLM(settings, client=client), completions


def bad_request(message="response_format not supported"):
    request = httpx.Request("POST", "http://localhost/v1/chat/completions")
    return openai.BadRequestError(message, response=httpx.Response(400, request=request), body=None)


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


PASSAGES = "PASSAGES: " + "long source text " * 200


@pytest.mark.asyncio
async def test_repair_sends_only_the_broken_reply_not_the_original_prompt(ctx):
    llm, completions = make_llm(ctx.settings, ['{"search_queries": "oops"}', '{"search_queries": ["fixed"]}'])
    out = await llm.structured(ctx, system="s", user=PASSAGES, schema=QueryRewrite)
    assert out.search_queries == ["fixed"]
    repair = completions.requests[1]["messages"][1]["content"]
    assert '"oops"' in repair and "long source text" not in repair
    assert len(repair) < len(PASSAGES) / 5


@pytest.mark.asyncio
async def test_reply_without_json_is_asked_again_with_the_full_prompt(ctx):
    llm, completions = make_llm(ctx.settings, ["Sorry, here is my answer in prose.", '{"search_queries": ["x"]}'])
    await llm.structured(ctx, system="s", user=PASSAGES, schema=QueryRewrite)
    assert completions.requests[1]["messages"][1]["content"].startswith(PASSAGES)


@pytest.mark.asyncio
async def test_truncated_reply_is_asked_again_with_more_room(ctx):
    llm, completions = make_llm(ctx.settings, [('{"search_queries": ["a", "b', "length"), '{"search_queries": ["a"]}'])
    await llm.structured(ctx, system="s", user=PASSAGES, schema=QueryRewrite, max_tokens=200)
    assert completions.requests[1]["max_tokens"] == 300
    assert "cut off" in completions.requests[1]["messages"][1]["content"]


@pytest.mark.asyncio
async def test_light_calls_ask_the_server_to_skip_reasoning(ctx):
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'] * 2)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    light, normal = completions.requests
    assert light["reasoning_effort"] == "none"
    assert light["extra_body"] == {"chat_template_kwargs": {"enable_thinking": False}}
    assert "reasoning_effort" not in normal and "extra_body" not in normal


@pytest.mark.asyncio
async def test_server_that_rejects_reasoning_settings_is_not_sent_them_again(ctx):
    llm, completions = make_llm(
        ctx.settings,
        [bad_request("Unrecognized request argument supplied: chat_template_kwargs"), '{"search_queries": []}', '{"search_queries": []}'],
    )
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    assert "reasoning_effort" not in completions.requests[1] and "reasoning_effort" not in completions.requests[2]
    assert llm.mode == "json_schema"  # the json_schema mode was not blamed


@pytest.mark.asyncio
async def test_reasoning_settings_can_be_turned_off(ctx):
    ctx.settings.llm_reasoning = "default"
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    assert "reasoning_effort" not in completions.requests[0]
