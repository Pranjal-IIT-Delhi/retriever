import http.client
import threading

import pytest

from retriever.web import ResearchServer


@pytest.fixture
def server(settings):
    srv = ResearchServer(0, settings_factory=lambda depth: settings)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv
    srv.shutdown()
    srv.server_close()


def get(srv, path, host=None):
    port = srv.server_address[1]
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request("GET", path, headers={"Host": host or f"127.0.0.1:{port}"})
    resp = conn.getresponse()
    body = resp.read().decode()
    conn.close()
    return resp.status, body


def test_page_embeds_token(server):
    status, body = get(server, "/")
    assert status == 200
    assert server.token in body and "__TOKEN__" not in body


def test_hidden_elements_stay_hidden(server):
    # .tools sets display:flex, which beats the hidden attribute unless the page says otherwise:
    # the copy and save buttons then showed while a run was still going (found in a real run)
    body = get(server, "/")[1]
    assert "[hidden]{display:none!important}" in body and 'id="tools" hidden' in body


def test_foreign_host_header_is_refused(server):
    assert get(server, "/", host="evil.example:80")[0] == 403


def test_ask_requires_the_token(server):
    assert get(server, "/api/ask?q=hi")[0] == 403
    assert get(server, "/api/ask?q=hi&token=wrong")[0] == 403


def test_bad_requests(server):
    t = server.token
    assert get(server, f"/api/ask?token={t}")[0] == 400
    assert get(server, f"/api/ask?q=hi&budget=extreme&token={t}")[0] == 400
    assert get(server, "/nope")[0] == 404


def test_ask_streams_a_failure_event_when_no_model(server, monkeypatch):
    from retriever import web
    from retriever.endpoint import NoModelServer

    class Broken:
        def __init__(self, *args, **kwargs):
            pass

        async def run(self, question, conversation=None):
            raise NoModelServer("No language model found.")

    monkeypatch.setattr(web, "ResearchPipeline", Broken)
    status, body = get(server, f"/api/ask?q=hi&token={server.token}")
    assert status == 200
    assert "event: failure" in body and "No language model found." in body
