from types import SimpleNamespace

import httpx
import openai
import pytest

from retriever import llm as llm_module
from retriever.context import BudgetExceeded
from retriever.llm import OpenAICompatibleLLM, RateLimited, extract_json, parse_duration
from retriever.models import QueryRewrite, Review


@pytest.fixture(autouse=True)
def no_real_waiting(monkeypatch):
    """Record rate-limit sleeps instead of sleeping, and start every test with no pause pending."""
    slept = []

    async def fake_sleep(seconds):
        slept.append(seconds)
        llm_module._RESUME_AT.clear()

    monkeypatch.setattr(llm_module.asyncio, "sleep", fake_sleep)
    llm_module._RESUME_AT.clear()
    yield slept
    llm_module._RESUME_AT.clear()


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
async def test_tokens_are_recorded_per_stage_with_the_instruction_share(ctx):
    llm, _ = make_llm(ctx.settings, ['{"search_queries": "oops"}', '{"search_queries": ["fixed"]}', '{"done": true, "missing": ""}'])
    await llm.structured(ctx, system="s" * 300, user="u" * 100, schema=QueryRewrite)  # a repair is the same stage
    await llm.structured(ctx, system="s" * 100, user="u" * 300, schema=Review)
    rewrite, review = ctx.stats.stages["rewrite"], ctx.stats.stages["review"]
    assert (rewrite.calls, rewrite.prompt_tokens, rewrite.completion_tokens) == (2, 20, 10)
    assert (review.calls, review.prompt_tokens, review.total) == (1, 10, 15)
    assert review.instruction_tokens == round(10 * 100 / 400)  # the system prompt's share of the prompt
    assert sum(st.calls for st in ctx.stats.stages.values()) == ctx.stats.llm_calls == 3


@pytest.mark.asyncio
async def test_invalid_reply_is_repaired_with_error_feedback(ctx):
    llm, completions = make_llm(ctx.settings, ['{"search_queries": "oops"}', '{"search_queries": ["fixed"]}'])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == ["fixed"]
    assert "not valid" in completions.requests[1]["messages"][1]["content"]


@pytest.mark.asyncio
async def test_server_without_json_schema_switches_to_json_object(ctx):
    llm, completions = make_llm(ctx.settings, [bad_request(), bad_request("unknown field: schema"), '{"search_queries": ["x"]}'])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == ["x"]
    # first JSON mode with the schema attached (a grammar on llama-cpp-python), then plain JSON mode
    assert completions.requests[1]["response_format"] == {"type": "json_object", "schema": QueryRewrite.model_json_schema()}
    assert completions.requests[2]["response_format"] == {"type": "json_object"}
    assert "JSON Schema" in completions.requests[2]["messages"][0]["content"]
    assert llm.mode == "json_object"


def server_error(status: int, message: str):
    request = httpx.Request("POST", "http://localhost/v1/chat/completions")
    error = openai.InternalServerError if status >= 500 else openai.UnprocessableEntityError
    return error(message, response=httpx.Response(status, request=request), body=None)


LLAMA_CPP_PYTHON_REPLY = (
    "Error code: 500 - 1 validation error: {'type': 'literal_error', 'loc': ('body', 'response_format', 'type'), "
    "'msg': \"Input should be 'text' or 'json_object'\", 'input': 'json_schema'}"
)


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [500, 422])
async def test_a_server_refusing_json_schema_with_another_status_also_switches(ctx, status):
    llm, completions = make_llm(ctx.settings, [server_error(status, LLAMA_CPP_PYTHON_REPLY), '{"search_queries": ["x"]}'])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == ["x"]
    assert completions.requests[1]["response_format"]["type"] == "json_object"
    assert "schema" in completions.requests[1]["response_format"]  # llama-cpp-python enforces it
    assert llm.mode == "json_object_schema"


@pytest.mark.asyncio
async def test_other_server_errors_are_not_mistaken_for_it(ctx):
    llm, _ = make_llm(ctx.settings, [server_error(500, "CUDA out of memory")])
    with pytest.raises(openai.InternalServerError):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert llm.mode == "json_schema"


@pytest.mark.asyncio
async def test_budget_is_enforced_and_reserve_kept_for_the_answer(ctx):
    ctx.budget.max_llm_calls = 4  # 3 are reserved for writing and checking the answer
    llm, _ = make_llm(ctx.settings, ['{"search_queries": []}'] * 3)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    with pytest.raises(BudgetExceeded):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, reserved=True)


@pytest.mark.asyncio
async def test_token_budget_stops_research_and_keeps_a_share_for_the_answer(ctx):
    """Phase 1: a token budget next to the call budget. Each fake call uses 15 tokens."""
    ctx.budget.max_tokens = 40  # research may use 75%: 30 tokens
    llm, _ = make_llm(ctx.settings, ['{"search_queries": []}'] * 4)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert ctx.budget.tokens == 30
    with pytest.raises(BudgetExceeded, match="token budget"):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, reserved=True)  # 30 < 40: the answer runs
    with pytest.raises(BudgetExceeded, match="token budget"):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, reserved=True)  # 45 >= 40


@pytest.mark.asyncio
async def test_the_call_log_records_tokens_stage_and_why_the_reply_ended(ctx, tmp_path):
    import json

    ctx.settings.llm_log_file = str(tmp_path / "calls.jsonl")
    llm, _ = make_llm(ctx.settings, ['{"search_queries": []}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    entry = json.loads((tmp_path / "calls.jsonl").read_text())
    assert (entry["schema"], entry["stage"], entry["prompt_tokens"], entry["completion_tokens"], entry["finish"]) == (
        "QueryRewrite", "rewrite", 10, 5, "stop")


@pytest.mark.asyncio
async def test_a_token_budget_of_zero_means_no_limit(ctx):
    ctx.budget.max_tokens = 0
    ctx.budget.tokens = 10**9
    llm, _ = make_llm(ctx.settings, ['{"search_queries": []}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)


def test_each_depth_has_a_token_budget():
    from retriever.config import Settings

    budgets = [Settings(_env_file=None, depth=d).max_run_tokens for d in ("quick", "standard", "thorough")]
    assert budgets == [40_000, 120_000, 300_000]
    assert Settings(_env_file=None, depth="quick", max_run_tokens=5).max_run_tokens == 5  # an explicit setting wins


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
async def test_server_that_rejects_none_gets_low_reasoning(ctx):
    # gpt-oss accepts only low / medium / high.
    llm, completions = make_llm(
        ctx.settings,
        [bad_request("reasoning_effort must be one of low, medium, high"), '{"search_queries": []}', '{"search_queries": []}'],
    )
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    for request in completions.requests[1:]:
        assert request["reasoning_effort"] == "low" and "extra_body" not in request
    assert llm.mode == "json_schema"  # the json_schema mode was not blamed


@pytest.mark.asyncio
async def test_server_that_rejects_all_reasoning_settings_is_sent_none(ctx):
    llm, completions = make_llm(
        ctx.settings,
        [
            bad_request("Unrecognized request argument supplied: chat_template_kwargs"),
            bad_request("Unsupported parameter: reasoning_effort"),
            '{"search_queries": []}',
            '{"search_queries": []}',
        ],
    )
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    assert "reasoning_effort" not in completions.requests[2] and "reasoning_effort" not in completions.requests[3]


@pytest.mark.asyncio
async def test_reasoning_settings_can_be_turned_off(ctx):
    ctx.settings.llm_reasoning = "default"
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    assert "reasoning_effort" not in completions.requests[0]


def rate_limited(headers):
    request = httpx.Request("POST", "http://localhost/v1/chat/completions")
    response = httpx.Response(429, headers=headers, request=request)
    return openai.RateLimitError("Rate limit reached: tokens per minute", response=response, body=None)


def test_parse_duration():
    assert parse_duration("7.66s") == 7.66
    assert parse_duration("2m59.5s") == 179.5
    assert parse_duration("250ms") == 0.25
    assert parse_duration("12") == 12.0
    assert parse_duration("soon") is None


@pytest.mark.asyncio
async def test_rate_limit_waits_as_long_as_the_provider_asks(ctx, no_real_waiting):
    events = []
    ctx.on_event = lambda kind, message: events.append(kind)
    llm, _ = make_llm(ctx.settings, [rate_limited({"x-ratelimit-reset-tokens": "20s"}), '{"search_queries": ["ok"]}'])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == ["ok"]
    assert len(no_real_waiting) == 1 and 20 < no_real_waiting[0] < 22
    assert "warning" in events
    assert ctx.stats.llm_calls == 1  # the refused request is not counted as a model call


@pytest.mark.asyncio
async def test_rate_limit_longer_than_allowed_gives_up_clearly(ctx):
    ctx.settings.llm_rate_limit_wait = 60
    llm, _ = make_llm(ctx.settings, [rate_limited({"retry-after": "3600"})])
    with pytest.raises(RateLimited, match="daily quota"):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)


@pytest.mark.asyncio
async def test_rate_limit_pause_is_shared_by_parallel_calls(ctx, no_real_waiting):
    llm, _ = make_llm(ctx.settings, ['{"search_queries": []}'])
    llm_module._RESUME_AT[llm.server] = llm_module.time.monotonic() + 30
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    # (now + 30) - now can come out a hair above 30 in floating point when the clock has not moved
    assert len(no_real_waiting) == 1 and 29 < no_real_waiting[0] <= 30 + 1e-6


def generation_rejected(failed: str):
    request = httpx.Request("POST", "http://localhost/v1/chat/completions")
    body = {"message": "Failed to validate JSON. Please adjust your prompt.", "code": "json_validate_failed",
            "failed_generation": failed}
    return openai.BadRequestError(
        "Error code: 400 - Failed to validate JSON", response=httpx.Response(400, request=request), body=body
    )


@pytest.mark.asyncio
async def test_rejected_generation_retries_with_more_tokens_and_keeps_settings(ctx):
    llm, completions = make_llm(ctx.settings, [generation_rejected('{"search_q'), '{"search_queries": ["a"]}'])
    hints = llm.reasoning_hints
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, max_tokens=200, light=True)
    assert out.search_queries == ["a"]
    assert [r["max_tokens"] for r in completions.requests] == [200, 400]
    assert llm.mode == "json_schema" and llm.reasoning_hints == hints
    assert completions.requests[1]["response_format"]["type"] == "json_schema"


@pytest.mark.asyncio
async def test_rejected_generation_that_we_accept_needs_no_second_call(ctx):
    llm, completions = make_llm(ctx.settings, [generation_rejected('{"search_queries": null}')])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == []
    assert len(completions.requests) == 1


@pytest.mark.asyncio
async def test_rejected_generation_twice_gives_up(ctx):
    llm, _ = make_llm(ctx.settings, [generation_rejected(""), generation_rejected("")])
    with pytest.raises(RuntimeError, match="valid QueryRewrite"):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)


@pytest.mark.asyncio
async def test_each_model_call_is_timed_with_its_stage_and_rate_limit_wait(ctx):
    import time

    llm, _ = make_llm(ctx.settings, ['{"search_queries": ["a"]}', '{"search_queries": ["b"]}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    llm_module._RESUME_AT[llm.server] = time.monotonic() + 5  # another call was told to pause
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    first, second = [t for t in ctx.stats.timings if t["step"] == "model"]
    assert first["stage"] == "rewrite" and first["rate_limit_wait"] == 0 and first["prompt_tokens"] == 10
    assert 4 < second["rate_limit_wait"] <= 5
