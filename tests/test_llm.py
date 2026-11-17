from unittest.mock import MagicMock, patch
import openai
import pytest
from pydantic import BaseModel

from llm import CallTelemetry, get_client, llm_structured, llm_text, log_telemetry, telemetry


class DummySchema(BaseModel):
    name: str
    value: int


def test_call_telemetry():
    t = CallTelemetry()
    assert t.total_llm_calls == 0
    t.record_call(100, 50)
    assert t.total_llm_calls == 1
    assert t.total_prompt_tokens == 100
    assert t.total_completion_tokens == 50


def test_get_client():
    client = get_client()
    assert client is not None


def test_llm_text_success():
    mock_resp = MagicMock()
    mock_resp.choices = [MagicMock()]
    mock_resp.choices[0].message.content = "Text output from mock."
    mock_resp.usage = MagicMock(prompt_tokens=15, completion_tokens=8)

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_resp

    with patch("llm.get_client", return_value=mock_client):
        result = llm_text("System", "User prompt", max_tokens=100)
        assert result == "Text output from mock."
        assert mock_client.chat.completions.create.called


def test_llm_structured_parse_success():
    dummy = DummySchema(name="Test", value=42)
    mock_resp = MagicMock()
    mock_resp.choices = [MagicMock()]
    mock_resp.choices[0].message.parsed = dummy
    mock_resp.usage = MagicMock(prompt_tokens=25, completion_tokens=10)

    mock_client = MagicMock()
    mock_client.beta.chat.completions.parse.return_value = mock_resp

    with patch("llm.get_client", return_value=mock_client):
        res = llm_structured("Sys", "Prompt", DummySchema)
        assert res.name == "Test"
        assert res.value == 42


def test_llm_structured_json_fallback_success():
    mock_client = MagicMock()
    # beta parse throws exception
    mock_client.beta.chat.completions.parse.side_effect = Exception("Beta parse unsupported")

    mock_fallback_resp = MagicMock()
    mock_fallback_resp.choices = [MagicMock()]
    mock_fallback_resp.choices[0].message.content = '```json\n{"name": "Fallback", "value": 99}\n```'
    mock_fallback_resp.usage = MagicMock(prompt_tokens=30, completion_tokens=15)
    mock_client.chat.completions.create.return_value = mock_fallback_resp

    with patch("llm.get_client", return_value=mock_client):
        res = llm_structured("Sys", "Prompt", DummySchema)
        assert res.name == "Fallback"
        assert res.value == 99


def test_log_telemetry_file_write():
    with patch("builtins.open", create=True) as mock_open:
        log_telemetry("sys", "user", "out", 10, 20, 0.5, "DummySchema")
        assert mock_open.called


def test_llm_text_rate_limit_retry():
    mock_client = MagicMock()
    mock_resp = MagicMock()
    mock_resp.choices = [MagicMock()]
    mock_resp.choices[0].message.content = "Success after retry."
    mock_resp.usage = MagicMock(prompt_tokens=10, completion_tokens=5)

    # First attempt raises RateLimitError, second succeeds
    rate_err = openai.RateLimitError("Rate limit exceeded. Please try again in 0.1s", response=MagicMock(status_code=429), body={})
    mock_client.chat.completions.create.side_effect = [rate_err, mock_resp]

    with patch("llm.get_client", return_value=mock_client), \
         patch("time.sleep", return_value=None):
        ans = llm_text("sys", "user", retries=2)
        assert ans == "Success after retry."


def test_llm_structured_bad_request_retry():
    mock_client = MagicMock()
    dummy = DummySchema(name="Recovered", value=100)
    mock_resp = MagicMock()
    mock_resp.choices = [MagicMock()]
    mock_resp.choices[0].message.parsed = dummy
    mock_resp.usage = MagicMock(prompt_tokens=15, completion_tokens=10)

    bad_req_err = openai.BadRequestError("Failed to generate JSON", response=MagicMock(status_code=400), body={"failed_generation": "{ bad"})
    # First attempt raises BadRequestError, second succeeds
    mock_client.beta.chat.completions.parse.side_effect = [bad_req_err, mock_resp]

    with patch("llm.get_client", return_value=mock_client):
        res = llm_structured("sys", "user", DummySchema, retries=2)
        assert res.name == "Recovered"
        assert res.value == 100
