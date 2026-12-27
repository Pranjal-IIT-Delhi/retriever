import json
from types import SimpleNamespace

import httpx
import openai
import pytest

from retriever import llm as llm_module
from retriever.config import Settings
from retriever.context import BudgetExceeded
from retriever.llm import (
    OpenAICompatibleLLM,
    RateLimited,
    extract_json,
    fixed_share,
    invented_fields,
    parse_duration,
    reasoning_text,
    token_count,
)
from retriever.models import FollowUpReply, QueryRewrite, Review, RoundSentenceReply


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
    def __init__(self, replies, usage=None, message=None):
        self.replies = list(replies)
        self.requests = []
        self.usage = usage or {"prompt_tokens": 10, "completion_tokens": 5}
        self.message = message or {}  # extra reply fields, such as the reasoning text

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        reply, finish = reply if isinstance(reply, tuple) else (reply, "stop")
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=reply, **self.message), finish_reason=finish)],
            usage=SimpleNamespace(**self.usage),
        )


def make_llm(settings, replies, model=None, usage=None, message=None):
    completions = FakeCompletions(replies, usage, message)
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return OpenAICompatibleLLM(settings, client=client, model=model), completions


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
async def test_tokens_are_recorded_per_stage_with_the_fixed_prompt_and_schema_apart(ctx):
    usage = {"prompt_tokens": 1000, "completion_tokens": 50}
    llm, _ = make_llm(ctx.settings, ['{"search_queries": "oops"}', '{"search_queries": ["fixed"]}',
                                     '{"done": true, "missing": ""}'], usage=usage)
    await llm.structured(ctx, system="s" * 300, user="u" * 100, schema=QueryRewrite)  # a repair is the same stage
    system, user = "Review the facts. " * 20, "The facts found so far. " * 60
    await llm.structured(ctx, system=system, user=user, schema=Review)
    rewrite, review = ctx.stats.stages["rewrite"], ctx.stats.stages["review"]
    assert (rewrite.calls, rewrite.prompt_tokens, rewrite.completion_tokens) == (2, 2000, 100)
    assert (review.calls, review.prompt_tokens, review.total) == (1, 1000, 1050)
    # json_schema mode: the fixed part is the system prompt and the schema sent beside the messages
    fixed = system + "\n" + json.dumps(Review.model_json_schema())
    assert review.instruction_tokens == round(1000 * fixed_share(fixed, user))
    assert review.instruction_tokens > round(1000 * fixed_share(system, user))  # the schema counts too
    assert review.used == 1050 - review.instruction_tokens
    s = ctx.stats
    assert s.instruction_tokens == sum(st.instruction_tokens for st in s.stages.values())
    assert (s.input_used, s.tokens_used) == (3000 - s.instruction_tokens, 3150 - s.instruction_tokens)
    assert sum(st.calls for st in s.stages.values()) == s.llm_calls == 3


@pytest.mark.asyncio
async def test_in_json_mode_the_schema_is_counted_once_inside_the_system_prompt(ctx):
    ctx.settings.structured_output = "json_object"
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'], usage={"prompt_tokens": 1000,
                                                                                "completion_tokens": 5})
    await llm.structured(ctx, system="Write queries.", user="the question " * 50, schema=QueryRewrite)
    sent_system = completions.requests[0]["messages"][0]["content"]
    assert json.dumps(QueryRewrite.model_json_schema()) in sent_system
    assert ctx.stats.instruction_tokens == round(1000 * fixed_share(sent_system, "the question " * 50))


def test_the_fixed_share_counts_words_and_runs_of_punctuation():
    assert fixed_share("one two three", "four") == 0.75
    assert fixed_share('{"a": {"b": 1}}', "x y z") == 8 / 11  # {" a ": {" b ": 1 }}, then x y z
    assert fixed_share("", "") == 0.0
    assert fixed_share("the system prompt", "") == 1.0


def test_cached_input_tokens_are_read_as_each_server_reports_them():
    openai_style = {"prompt_tokens": 2000, "completion_tokens": 10, "prompt_tokens_details": {"cached_tokens": 1920}}
    deepseek = {"prompt_tokens": 2000, "completion_tokens": 10, "prompt_cache_hit_tokens": 1792}
    assert token_count(openai_style).cached == 1920
    assert token_count(deepseek).cached == 1792
    assert token_count({"prompt_tokens": 2000, "completion_tokens": 10}).cached == 0
    assert token_count({"prompt_tokens": 9, "completion_tokens": 1, "prompt_tokens_details": None}).cached == 0
    assert token_count({"prompt_tokens": 9, "completion_tokens": 1,
                        "prompt_tokens_details": {"cached_tokens": None}}).cached == 0


@pytest.mark.asyncio
async def test_cached_input_is_counted_per_run_and_stage_and_logged(ctx, tmp_path):
    ctx.settings.llm_log_file = str(tmp_path / "calls.jsonl")
    usage = {"prompt_tokens": 2000, "completion_tokens": 10, "prompt_tokens_details": {"cached_tokens": 1536}}
    llm, _ = make_llm(ctx.settings, ['{"search_queries": []}'] * 2, usage=usage)
    for _ in range(2):
        await llm.structured(ctx, system="Write queries.", user="the question", schema=QueryRewrite)
    assert ctx.stats.cached_tokens == ctx.stats.stages["rewrite"].cached_tokens == 3072
    entry = json.loads((tmp_path / "calls.jsonl").read_text().splitlines()[0])
    assert entry["cached_tokens"] == 1536 and 0 < entry["instruction_tokens"] < 2000


def _hint(request: dict):
    body = request.get("extra_body") or {}
    return {k: body[k] for k in ("prompt_cache_key", "cache_prompt") if k in body}


@pytest.mark.asyncio
async def test_openai_gets_a_prompt_cache_key_per_schema(ctx):
    ctx.settings.llm_base_url = "https://api.openai.com/v1"
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}', '{"done": true, "missing": ""}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    await llm.structured(ctx, system="s", user="u", schema=Review)
    assert [_hint(r) for r in completions.requests] == [{"prompt_cache_key": "retriever-QueryRewrite"},
                                                        {"prompt_cache_key": "retriever-Review"}]


@pytest.mark.asyncio
async def test_a_detected_llama_cpp_gets_cache_prompt_beside_the_reasoning_settings(ctx):
    client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions(['{"search_queries": []}'])))
    llm = OpenAICompatibleLLM(ctx.settings, client=client, server_name="detected llama.cpp")
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    body = client.chat.completions.requests[0]["extra_body"]
    assert body == {"chat_template_kwargs": {"enable_thinking": False}, "cache_prompt": True}
    assert llm_module.REASONING_HINTS[0]["extra_body"] == {"chat_template_kwargs": {"enable_thinking": False}}


@pytest.mark.parametrize("base_url", ["https://api.groq.com/openai/v1", "https://openrouter.ai/api/v1",
                                      "http://localhost:11434/v1", "https://api.deepseek.com/v1"])
@pytest.mark.asyncio
async def test_no_other_server_is_sent_a_cache_hint(ctx, base_url):
    ctx.settings.llm_base_url = base_url
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert _hint(completions.requests[0]) == {}


@pytest.mark.asyncio
async def test_prompt_cache_off_sends_no_hint(ctx):
    ctx.settings.llm_base_url = "https://api.openai.com/v1"
    ctx.settings.prompt_cache = "off"
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert _hint(completions.requests[0]) == {}


@pytest.mark.asyncio
async def test_a_rejected_cache_hint_is_dropped_once_and_the_call_goes_on(ctx):
    ctx.settings.llm_base_url = "https://api.openai.com/v1"
    llm, completions = make_llm(ctx.settings, [bad_request("Unrecognized request argument: prompt_cache_key"),
                                               '{"search_queries": ["a"]}', '{"search_queries": ["b"]}'])
    assert (await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)).search_queries == ["a"]
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert [_hint(r) for r in completions.requests] == [{"prompt_cache_key": "retriever-QueryRewrite"}, {}, {}]
    assert llm.mode == "json_schema"  # not taken for a refused output format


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


@pytest.mark.asyncio
async def test_fields_the_model_named_itself_are_not_dropped_without_a_word(ctx):
    """Qwen on Groq wrote its facts under facts_list: a correct answer was read as one without facts."""
    good = '{"facts": [{"id": "F1", "sentences": ["P1.1"]}], "answer": {"title": "t", "tldr": {"text": "2011", "claims": ["F1"]}}}'
    llm, completions = make_llm(ctx.settings, [good.replace('"facts"', '"facts_list"'), good, good])
    for _ in range(2):
        out = await llm.structured(ctx, system="s", user="u", schema=RoundSentenceReply)
        assert [f.id for f in out.facts] == ["F1"]
    assert len(completions.requests) == 3  # asked again once, then strict stays
    assert completions.requests[1]["response_format"]["json_schema"]["strict"] is True
    assert completions.requests[1]["messages"][1]["content"] == "u"  # the whole question again, not a repair
    assert completions.requests[2]["response_format"]["json_schema"]["strict"] is True


@pytest.mark.asyncio
async def test_in_json_mode_invented_fields_are_repaired(ctx):
    ctx.settings.structured_output = "json_object"
    llm, completions = make_llm(ctx.settings, ['{"queries": ["x"]}', '{"search_queries": ["x"]}'])
    out = await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert out.search_queries == ["x"] and "queries" in completions.requests[1]["messages"][1]["content"]


def test_a_field_too_many_in_a_complete_reply_is_no_reason_to_ask_again():
    assert invented_fields({"search_queries": ["x"], "note": "y"}, QueryRewrite) == []
    assert invented_fields({"queries": ["x"]}, QueryRewrite) == ["queries"]
    fact = {"id": "F1", "sentences": ["P1.1"], "text": "complete, and one too many"}
    assert invented_fields({"facts": [fact], "answer": {"title": "t", "tldr": {"text": "a"}}}, RoundSentenceReply) == []


@pytest.mark.asyncio
async def test_invented_fields_inside_the_answer_are_noticed_too(ctx):
    """Another reply of Qwen's: no facts at all, and the answer's blocks under a name of its own."""
    lost = '{"answer": {"title": "t", "tldr": {"text": "2011"}, "sections_list": []}}'
    good = '{"facts": [{"id": "F1", "sentences": ["P1.1"]}], "answer": {"title": "t", "tldr": {"text": "2011", "claims": ["F1"]}}}'
    llm, completions = make_llm(ctx.settings, [lost, good])
    out = await llm.structured(ctx, system="s", user="u", schema=RoundSentenceReply)
    assert [f.id for f in out.facts] == ["F1"] and len(completions.requests) == 2


@pytest.mark.asyncio
async def test_an_empty_reply_is_asked_again_with_the_question_not_repaired_without_it(ctx):
    llm, completions = make_llm(ctx.settings, ["{}", '{"question": "x", "action": "search"}'])
    out = await llm.structured(ctx, system="s", user="the question", schema=FollowUpReply)
    assert out.question == "x"
    assert "the question" in completions.requests[1]["messages"][1]["content"]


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


def test_each_budget_has_a_token_limit():
    from retriever.config import Settings

    budgets = [Settings(_env_file=None, budget=b).max_run_tokens for b in ("small", "standard", "large")]
    assert budgets == [40_000, 120_000, 300_000]
    assert Settings(_env_file=None, budget="small", max_run_tokens=5).max_run_tokens == 5  # an explicit setting wins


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
async def test_a_wait_says_which_limit_was_reached(ctx, no_real_waiting):
    """A wait of minutes for the day's limit looked like a slow one for the minute's (2026-12-27)."""
    def refused(period, limit, used):
        exc = rate_limited({"retry-after": "191"})
        said = f"tokens per {period}: Limit {limit}, Used {used}, Requested 3409. Please try again in 3m11s."
        exc.args = ("Error code: 429 - Rate limit reached for model `m` in organization `o` service tier "
                    "`on_demand` on " + said,)
        return exc

    said = []
    ctx.on_event = lambda kind, message: said.append(message)
    llm, _ = make_llm(ctx.settings, [refused("day (TPD)", 200000, 199663), '{"search_queries": []}'])
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert any("rate-limiting (200,000 tokens a day, 199,663 used); waiting 19" in m for m in said)
    assert llm_module.limit_hit(refused("minute (TPM)", 8000, 7000)) == " (8,000 tokens a minute, 7,000 used)"
    assert llm_module.limit_hit(rate_limited({})) == ""

    llm_module._RESUME_AT.clear()
    ctx.settings.llm_rate_limit_wait = 60
    llm, _ = make_llm(ctx.settings, [refused("day (TPD)", 200000, 199663)])
    with pytest.raises(RateLimited, match="200,000 tokens a day"):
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


# --- input, output and reasoning tokens ------------------------------------------------------------


def test_token_count_keeps_input_and_output_apart_with_the_reasoning_inside_the_output():
    usage = SimpleNamespace(prompt_tokens=2000, completion_tokens=700,
                            completion_tokens_details=SimpleNamespace(reasoning_tokens=500))
    c = token_count(usage)
    assert (c.input, c.output, c.reasoning, c.estimated) == (2000, 700, 500, False)
    # a server whose output count leaves the reasoning out: it is added to the output
    c = token_count({"prompt_tokens": 100, "completion_tokens": 40, "completion_tokens_details": {"reasoning_tokens": 60}})
    assert (c.output, c.reasoning) == (100, 60)
    # no count but the reasoning text: estimated by its share of the output's characters
    c = token_count(SimpleNamespace(prompt_tokens=100, completion_tokens=300), thinking="t" * 600, content="a" * 300)
    assert (c.output, c.reasoning, c.estimated) == (300, 200, True)
    c = token_count(SimpleNamespace(prompt_tokens=100, completion_tokens=300,
                                    completion_tokens_details=SimpleNamespace(reasoning_tokens=0)),
                    thinking="t" * 300, content="a" * 300)
    assert (c.reasoning, c.estimated) == (150, True)  # a 0 count beside reasoning text is not believed
    # neither: none shown, and None says it is unknown
    c = token_count(SimpleNamespace(prompt_tokens=100, completion_tokens=30))
    assert (c.output, c.reasoning, c.estimated) == (30, None, False)
    assert not token_count(None).reported


def test_reasoning_text_is_read_from_the_field_the_server_uses_or_a_think_block():
    assert reasoning_text(SimpleNamespace(reasoning_content="step 1"), "{}") == "step 1"
    assert reasoning_text(SimpleNamespace(reasoning="step 2"), "{}") == "step 2"
    assert reasoning_text(SimpleNamespace(), "<think>step 3</think>{}") == "<think>step 3</think>"
    assert reasoning_text(SimpleNamespace(), "{}") == ""


@pytest.mark.asyncio
async def test_a_run_counts_input_output_and_reasoning_per_stage_and_in_the_log(ctx, tmp_path):
    import json

    ctx.settings.llm_log_file = str(tmp_path / "calls.jsonl")
    usage = {"prompt_tokens": 1000, "completion_tokens": 400, "completion_tokens_details": {"reasoning_tokens": 300}}
    llm, _ = make_llm(ctx.settings, ['{"search_queries": []}'] * 2, model="openai/gpt-oss-120b", usage=usage,
                      message={"reasoning": "The user wants..."})
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    s, stage = ctx.stats, ctx.stats.stages["rewrite"]
    assert (s.prompt_tokens, s.completion_tokens, s.reasoning_tokens, s.reasoning_estimated_calls) == (2000, 800, 600, 0)
    assert (stage.prompt_tokens, stage.completion_tokens, stage.reasoning_tokens) == (2000, 800, 600)
    assert ctx.budget.tokens == 2800  # the budget counts input and output (reasoning is already in the output)
    entry = json.loads((tmp_path / "calls.jsonl").read_text().splitlines()[0])
    assert (entry["prompt_tokens"], entry["completion_tokens"], entry["reasoning_tokens"]) == (1000, 400, 300)
    assert (entry["reasoning_estimated"], entry["reasoning"], entry["reasoning_effort"]) == (False, "The user wants...",
                                                                                             "low")


# --- gpt-oss: low reasoning effort on every call -----------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("model", ["openai/gpt-oss-120b", "gpt-oss:20b", "GPT-OSS-20B"])
async def test_gpt_oss_is_asked_for_low_reasoning_effort_on_every_call(ctx, model):
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'] * 2, model=model)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)  # not light: plan, write, round
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    for request in completions.requests:
        assert request["reasoning_effort"] == "low" and "extra_body" not in request  # never "none": gpt-oss rejects it
    assert len(completions.requests) == 2  # no rejected request first


@pytest.mark.asyncio
async def test_other_models_get_no_reasoning_setting_on_calls_that_are_not_light(ctx):
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'], model="qwen3-4b")
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert "reasoning_effort" not in completions.requests[0]


@pytest.mark.asyncio
async def test_gpt_oss_low_effort_is_dropped_when_the_server_rejects_it_or_reasoning_settings_are_off(ctx):
    llm, completions = make_llm(ctx.settings, [bad_request("Unsupported parameter: reasoning_effort"),
                                               '{"search_queries": []}', '{"search_queries": []}'], model="gpt-oss-20b")
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite, light=True)
    assert completions.requests[0]["reasoning_effort"] == "low"
    assert all("reasoning_effort" not in r for r in completions.requests[1:]) and llm.mode == "json_schema"

    ctx.settings.llm_reasoning = "default"
    llm, completions = make_llm(ctx.settings, ['{"search_queries": []}'], model="gpt-oss-20b")
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert "reasoning_effort" not in completions.requests[0]


@pytest.mark.asyncio
async def test_the_pipeline_tells_the_model_client_how_the_server_was_found(settings, monkeypatch):
    from retriever import pipeline as pipeline_module
    from retriever.endpoint import Endpoint

    async def found(s, http):
        return Endpoint("http://localhost:8080/v1", "qwen", "", "detected llama.cpp")

    monkeypatch.setattr(pipeline_module, "resolve_endpoint", found)
    research = pipeline_module.ResearchPipeline(settings)
    await research.ensure_model(None)
    assert research.llm.server_name == "detected llama.cpp" and research.llm.cache_hint


# --- the connection check -------------------------------------------------------------------------

CHECKED = '{"zq_items": [{"zq_text": "The sky is blue."}]}'
OWN = '{"title": "The sky is blue", "content": "The sky is blue."}'  # what qwen3.8-27b sent: only the required field right


def connect(settings, replies):
    llm, completions = make_llm(settings, replies, model="m")
    llm.client.with_options = lambda **_: llm.client
    return llm, completions


@pytest.fixture
def config(monkeypatch, tmp_path):
    monkeypatch.setenv("RETRIEVER_CONFIG_DIR", str(tmp_path / "cfg"))
    return tmp_path / "cfg" / "config.env"


@pytest.mark.asyncio
@pytest.mark.parametrize(("replies", "mode", "calls"), [
    ([CHECKED], "json_schema", 1),
    ([OWN, CHECKED], "strict", 2),  # Groq with qwen3.8-27b: takes the schema and does not show it
    ([OWN, OWN], "json_object_schema", 2),
    ([bad_request(), bad_request()], "json_object_schema", 2),  # refused: no tokens used
])
async def test_the_connection_check_finds_the_format_once_and_keeps_it(ctx, config, replies, mode, calls):
    llm, completions = connect(ctx.settings, replies)
    assert await llm.check_format() == llm.mode == mode and len(completions.requests) == calls
    from retriever.config import load_settings

    saved = load_settings()
    assert saved.model_formats == {llm.format_key: mode}
    again, completions = connect(saved, [])
    assert await again.check_format() == again.mode == mode and completions.requests == []  # the next start: free


@pytest.mark.asyncio
async def test_a_check_that_could_not_be_made_keeps_nothing(ctx, config):
    llm, _ = connect(ctx.settings, [RuntimeError("no connection")])
    assert await llm.check_format() == "" and llm.mode == "json_schema" and not config.exists()


@pytest.mark.asyncio
async def test_a_format_the_user_chose_is_not_checked(ctx, config):
    ctx.settings.structured_output = "strict"
    llm, completions = connect(ctx.settings, ['{"search_queries": ["x"]}'])
    assert await llm.check_format() == "strict" and completions.requests == []
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    sent = completions.requests[0]["response_format"]["json_schema"]
    assert sent["strict"] is True and sent["schema"]["additionalProperties"] is False
    assert sent["schema"]["required"] == list(QueryRewrite.model_fields)


@pytest.mark.asyncio
async def test_a_kept_format_that_stops_working_is_replaced(ctx, config):
    llm, _ = connect(ctx.settings, [CHECKED])
    await llm.check_format()
    good, wrong = '{"search_queries": ["x"]}', '{"queries": ["x"]}'
    llm.client.chat.completions.replies = [wrong, good, wrong, good, good]
    from retriever.config import load_settings

    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    kept = load_settings()  # one bad reply: the question was asked again in strict, and nothing else changed
    assert kept.model_formats[llm.format_key] == llm.mode == "json_schema"
    assert kept.model_notes[llm.format_key] == {"failed QueryRewrite": 1}
    again, completions = connect(kept, [wrong, good, good])  # the second comes after a restart
    for _ in range(2):
        await again.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert [strictly(r) for r in completions.requests] == [False, True, True]
    assert load_settings().model_formats[llm.format_key] == "strict" and load_settings().model_notes[llm.format_key] == {}


def test_strict_schemas_close_every_object_and_keep_every_field():
    schema = llm_module.strict_schema(RoundSentenceReply.model_json_schema())
    objects = [schema, *(d for d in schema["$defs"].values() if d["type"] == "object")]
    assert all(o["required"] == list(o["properties"]) and o["additionalProperties"] is False for o in objects)
    assert list(schema["$defs"]["AnswerDraft"]["properties"]) == list(RoundSentenceReply.model_json_schema()["$defs"]["AnswerDraft"]["properties"])


def test_the_sdk_leaves_rate_limits_to_us_so_the_wait_is_shown():
    client = llm_module._Client(api_key="x", base_url="http://localhost/v1")
    request = httpx.Request("POST", "http://localhost/v1")
    assert not client._should_retry(httpx.Response(429, headers={"retry-after": "20"}, request=request))
    assert client._should_retry(httpx.Response(503, request=request))


def strictly(request):
    return request["response_format"].get("json_schema", {}).get("strict")


@pytest.mark.asyncio
async def test_a_right_reply_clears_the_failure_of_its_own_schema_only(ctx, config):
    llm, completions = connect(ctx.settings, [CHECKED])
    await llm.check_format()
    good, wrong = '{"search_queries": ["x"]}', '{"queries": ["x"]}'
    completions.replies = [wrong, good, '{"done": true, "missing": ""}']
    await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    await llm.structured(ctx, system="s", user="u", schema=Review)  # small schemas come out right regardless
    assert llm.notes == {"failed QueryRewrite": 1}
    completions.replies = [good, wrong, good]
    for _ in range(2):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert llm.mode == "json_schema"  # wrong, right, wrong: never twice in a row


@pytest.mark.asyncio
async def test_an_error_about_something_else_does_not_change_the_kept_format(ctx, config):
    from retriever.config import load_settings

    llm, completions = connect(ctx.settings, [CHECKED])
    await llm.check_format()
    completions.replies = [bad_request("the prompt is too long")] * 3
    with pytest.raises(openai.BadRequestError):
        await llm.structured(ctx, system="s", user="u", schema=QueryRewrite)
    assert load_settings().model_formats[llm.format_key] == "json_schema"
    unknown, _ = connect(Settings(_env_file=None), [bad_request("no such model")])
    assert await unknown.check_format() == ""  # not taken for a model without formats


NO_MAX_TOKENS = "Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens' instead."
NO_TEMPERATURE = "Unsupported value: 'temperature' does not support 0 with this model. Only the default (1) value is supported."


@pytest.mark.asyncio
async def test_refused_options_are_refused_once_and_do_not_cost_the_format(ctx, config):
    from retriever.config import load_settings

    llm, completions = connect(ctx.settings, [bad_request(NO_MAX_TOKENS), bad_request(NO_TEMPERATURE), CHECKED])
    assert await llm.check_format() == "json_schema"
    assert load_settings().model_notes[llm.format_key] == {"refuses": "max_tokens, temperature"}
    again, completions = connect(load_settings(), ['{"search_queries": []}'])  # the next start: not sent at all
    await again.structured(ctx, system="s", user="u", schema=QueryRewrite, max_tokens=200)
    sent = completions.requests[0]
    assert "temperature" not in sent and "max_tokens" not in sent
    assert sent["max_completion_tokens"] == 200 + llm_module.REASONING_ALLOWANCE


@pytest.mark.asyncio
async def test_a_value_too_large_is_no_refused_option_and_parallel_refusals_count_once(ctx, config):
    llm, _ = connect(ctx.settings, [])
    sent = llm._options(100)
    assert not llm._learn_refusal(bad_request("max_tokens is too large: 9000 is not supported"), sent)
    assert llm._learn_refusal(bad_request(NO_MAX_TOKENS), sent) and llm._learn_refusal(bad_request(NO_MAX_TOKENS), sent)
    assert llm.refused == {"max_tokens"}  # the message names the other field too
    llm._drop_reasoning_hint(bad_request("reasoning_effort none"), 0)
    llm._drop_reasoning_hint(bad_request("reasoning_effort none"), 0)
    assert llm.hint_level == 1 and connect(ctx.settings, [])[0].hint_level == 1  # and after a restart


@pytest.mark.asyncio
async def test_a_schema_too_large_goes_in_the_prompt_and_the_others_keep_their_format(ctx, config):
    size = llm_module.schema_size(RoundSentenceReply.model_json_schema())[0]
    good = '{"facts": [], "answer": {"title": "t", "tldr": {"text": "a"}}}'
    refusal = bad_request(f"schema is too large: maximum {size - 5} object properties")
    llm, completions = connect(ctx.settings, [CHECKED, refusal, good, good, '{"search_queries": []}'])
    await llm.check_format()
    for schema in (RoundSentenceReply, RoundSentenceReply, QueryRewrite):
        await llm.structured(ctx, system="s", user="u", schema=schema)
    kinds = [r["response_format"]["type"] for r in completions.requests[1:]]
    assert kinds == ["json_schema", "json_object", "json_object", "json_schema"]  # refused once
    assert llm.notes == {"schema_properties": size - 5} and llm.mode == "json_schema"


@pytest.mark.asyncio
async def test_an_upgraded_local_server_is_checked_again(ctx, config, monkeypatch):
    from retriever.config import load_settings

    version = "0.12.0"

    async def say(*_):
        return version

    monkeypatch.setattr(llm_module, "server_version", say)
    llm, _ = connect(ctx.settings, [OWN, OWN])
    assert await llm.check_format() == "json_object_schema"
    same, completions = connect(load_settings(), [])
    await same.check_format()
    assert completions.requests == []
    version = "0.13.0"
    failed, _ = connect(load_settings(), [RuntimeError("still starting")])
    assert await failed.check_format() == "" and failed.mode == "json_object_schema"  # asked again next time
    new, _ = connect(load_settings(), [CHECKED])
    assert await new.check_format() == "json_schema"
    assert load_settings().model_notes[new.format_key] == {"server": "0.13.0"}


@pytest.mark.asyncio
async def test_only_a_server_nearby_is_asked_its_version(monkeypatch):
    asked = []

    def answer(request):
        asked.append(str(request.url))
        return httpx.Response(200, json={"build_info": "b7000"}) if request.url.path == "/props" else httpx.Response(404, text="no")

    real = httpx.AsyncClient
    monkeypatch.setattr(llm_module.httpx, "AsyncClient", lambda **k: real(transport=httpx.MockTransport(answer), **k))
    assert await llm_module.server_version("https://api.groq.com/openai/v1", "key") == "" and asked == []
    assert await llm_module.server_version("http://localhost:8080/v1") == "b7000"
    assert asked == [f"http://localhost:8080{p}" for p in ("/api/version", "/version", "/props")]
