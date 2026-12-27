"""A fake OpenAI-compatible model server, SearXNG and web page, so the real command line can be run
end to end without a model, a search key or the internet.

The fake model also misbehaves the way real providers do: its first call is rate limited (429
with retry-after), and it refuses `reasoning_effort: none` (Groq's gpt-oss does). Its answer
draft carries two statements the quotes do not support, which the answer check must remove.
"""

from __future__ import annotations

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Self

PAGE = (
    "<html><head><title>Eiffel Tower</title></head><body><article><h1>Eiffel Tower</h1>"
    "<p>The Eiffel Tower is a wrought-iron lattice tower on the Champ de Mars in Paris, France. "
    "It is named after the engineer Gustave Eiffel, whose company designed and built the tower.</p>"
    "<p>The tower is 330 metres tall, about the same height as an 81-storey building, and is the tallest "
    "structure in Paris. It was the tallest man-made structure in the world until the Chrysler Building "
    "was finished in 1930.</p></article></body></html>"
)
WEB_QUOTE = "The tower is 330 metres tall, about the same height as an 81-storey building"
# The text of the user's file in the folder tests (see test_cli.py).
FILE_TEXT = "# Trip notes\n\nWe talked about the spring trip.\n\nOur group visit to the Eiffel Tower is booked for 14 March 2027.\n"
FILE_QUOTE = "Our group visit to the Eiffel Tower is booked for 14 March 2027"


def model_reply(schema: str, user: str) -> dict:
    if schema == "Plan":
        question = user.split("QUESTION:")[-1].strip().splitlines()[0] if "QUESTION:" in user else "eiffel tower"
        return {"understanding": "x", "language": "English", "clarification_question": "",
                "sub_questions": [{"id": "S1", "question": question, "search_queries": [question]}]}
    if schema == "ClaimExtraction":
        if FILE_QUOTE in user:
            return {"claims": [{"claim": "The group visit is booked for 14 March 2027.", "quote": FILE_QUOTE,
                                "passage_id": "P1"}], "missing": None}
        if "330 metres tall" in user:
            return {"claims": [{"claim": "The Eiffel Tower is 330 metres tall.", "quote": WEB_QUOTE,
                                "passage_id": "P1"}], "missing": None}
        return {"claims": []}
    if schema == "Review":
        return {"done": True, "missing": "", "follow_ups": []}
    if schema == "AnswerDraft":
        if "14 March 2027" in user:
            return {"title": "Visit", "tldr": {"text": "The group visit is booked for 14 March 2027.", "claims": ["C1"]}}
        return {"title": "Eiffel Tower height", "tldr": {"text": "The Eiffel Tower is 330 metres tall.", "claims": ["C1"]},
                "sections": ["key_points"], "key_points": [
                    {"term": "Height", "text": "330 metres, like an 81-storey building.", "claims": ["C1"]},
                    {"term": "In feet", "text": "About {result} feet.", "claims": ["C1"], "calc": "330 m to ft"},
                    {"term": "Opening", "text": "It opened in 1889 for the World's Fair.", "claims": ["C1"]},
                    {"term": "Builder", "text": "Gustave Eiffel designed it alone in Lyon.", "claims": ["C1"]}]}
    if schema in ("RoundReply", "RoundSentenceReply"):  # rounds mode, the default: one reply a round
        if "330 metres tall" in user:
            sentence = re.search(r"\{(\d+)\} [^{]*330 metres tall", user)
            fact = ({"id": "F1", "sentences": [f"P1.{sentence.group(1)}"]} if schema == "RoundSentenceReply"
                    else {"id": "F1", "passage_id": "P1", "quote": WEB_QUOTE})
            return {"facts": [fact],
                    "answer": {"title": "Eiffel Tower height",
                               "tldr": {"text": "The Eiffel Tower is 330 metres tall.", "claims": ["F1"]}},
                    "follow_ups": []}
        return {"answer": {"title": "Not found", "tldr": {"text": "", "claims": []}}, "follow_ups": []}
    if schema == "ReaderAnswer":
        return {"answer": "330 metres"}
    return {}


class FakeServices:
    """Run with `with FakeServices() as fake:`; `fake.base` is the server's URL."""

    def __init__(self) -> None:
        self.calls: list[str] = []  # model calls by schema name
        self.web: list[str] = []  # search and page requests
        self.refused: list[str] = []  # 429 and 400 replies sent
        services = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _json(self, code, obj, headers=None):
                body = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                for key, value in (headers or {}).items():
                    self.send_header(key, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.path.startswith("/v1/models"):
                    return self._json(200, {"data": [{"id": "fake-model"}]})
                if self.path == "/api/version":  # asked of the model server, not of the web
                    return self._json(200, {"version": "1.0"})
                services.web.append(self.path)
                if self.path.startswith("/search"):
                    hit = {"title": "Eiffel Tower", "url": f"{services.base}/eiffel", "content": "330 metres"}
                    return self._json(200, {"results": [hit]})
                if self.path.startswith("/eiffel"):
                    body = PAGE.encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    return self.wfile.write(body)
                return self._json(404, {})

            def do_POST(self):
                data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if data["response_format"]["json_schema"]["name"] == "check":  # the connection check
                    return self._json(200, {
                        "id": "x", "object": "chat.completion", "created": 0, "model": "fake-model",
                        "choices": [{"index": 0, "finish_reason": "stop", "message": {
                            "role": "assistant", "content": '{"zq_items": [{"zq_text": "The sky is blue."}]}'}}]})
                if not services.refused:
                    services.refused.append("429")
                    return self._json(429, {"error": {"message": "Rate limit reached: tokens per minute"}},
                                      {"retry-after": "1"})
                if data.get("reasoning_effort") == "none":
                    services.refused.append("reasoning_effort none")
                    return self._json(400, {"error": {"message": "reasoning_effort must be one of low, medium, high"}})
                schema = data["response_format"]["json_schema"]["name"]
                services.calls.append(schema)
                content = json.dumps(model_reply(schema, data["messages"][-1]["content"]))
                return self._json(200, {
                    "id": "x", "object": "chat.completion", "created": 0, "model": "fake-model",
                    "choices": [{"index": 0, "finish_reason": "stop",
                                 "message": {"role": "assistant", "content": content}}],
                    "usage": {"prompt_tokens": 1000, "completion_tokens": 100, "total_tokens": 1100},
                })

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def __enter__(self) -> Self:
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc) -> None:
        self.server.shutdown()
        self.server.server_close()
