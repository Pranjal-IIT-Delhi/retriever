"""The console's questions in one session or each in its own (sessions.py), with a model server on this
computer that keeps its connections open, as real ones do: that is what broke every second question."""

from __future__ import annotations

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from retriever.config import Settings
from retriever.context import RunContext
from retriever.llm import OpenAICompatibleLLM
from retriever.models import FollowUpReply
from retriever.pipeline import ResearchPipeline
from retriever.sessions import QuestionSession


@pytest.fixture
def server():
    connections = []

    class Model(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers["content-length"]))
            if self.client_address not in connections:
                connections.append(self.client_address)
            reply = json.dumps({"question": "When was Shivalik Hostel established?", "action": "search"})
            body = json.dumps({"id": "1", "object": "chat.completion", "created": 1, "model": "m", "choices": [
                {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": reply}}]}).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}/v1", connections
    httpd.shutdown()
    httpd.server_close()


def settings_for(base: str, **changes) -> Settings:
    return Settings(_env_file=None, llm_base_url=base, llm_model="m", llm_api_key="test", **changes)


def pipeline(settings) -> ResearchPipeline:
    return ResearchPipeline(settings, llm=OpenAICompatibleLLM(settings))


async def ask(p: ResearchPipeline) -> str:
    ctx = RunContext(settings=p.settings, question="q")
    return (await p.llm.structured(ctx, system="s", user="u", schema=FollowUpReply)).question


@pytest.mark.parametrize(("session", "connected"), [("same", 1), ("new", 4)])
def test_every_question_reaches_the_model_in_either_session(server, session, connected):
    base, connections = server
    questions = QuestionSession(pipeline)
    settings = settings_for(base, question_session=session)
    assert [questions.run(settings, ask) for _ in range(4)] == ["When was Shivalik Hostel established?"] * 4
    assert len(connections) == connected  # one kept open, or one each
    questions.close()


def test_the_session_can_be_changed_between_questions(server):
    base, _ = server
    questions = QuestionSession(pipeline)
    for session in ("same", "same", "new", "new", "same"):
        assert questions.run(settings_for(base, question_session=session), ask)
    questions.close()


def test_a_client_used_from_a_loop_that_ended_connects_again(server):
    p = pipeline(settings_for(server[0]))  # a script calling asyncio.run for each question
    assert [asyncio.run(ask(p)) for _ in range(3)] == ["When was Shivalik Hostel established?"] * 3


@pytest.mark.parametrize("session", ["same", "new"])
def test_a_stopped_question_leaves_nothing_running_into_the_next(server, session):
    ended = []

    async def background():
        try:
            await asyncio.sleep(60)
        finally:
            ended.append("background")

    async def stopped(p):
        await ask(p)
        p.left = asyncio.create_task(background())
        await asyncio.sleep(0)
        raise KeyboardInterrupt

    questions, settings = QuestionSession(pipeline), settings_for(server[0], question_session=session)
    with pytest.raises(KeyboardInterrupt):
        questions.run(settings, stopped)
    assert ended == ["background"]
    assert questions.run(settings, ask)
    questions.close()
