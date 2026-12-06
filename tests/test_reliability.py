"""What happens when a model, Docker or Harbor fails. Local fake servers, no real calls."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from taskfactory import llm, pipeline
from taskfactory.config import variation_plan
from taskfactory.harbor import HarborFailed
from taskfactory.sandbox import DockerUnavailable


@pytest.fixture
def server(monkeypatch):
    """A fake model API. Put (status, body) pairs in `replies`; they are used in order."""
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            size = int(self.headers["content-length"])
            httpd.requests.append(json.loads(self.rfile.read(size)))
            status, body = httpd.replies.pop(0)
            kind = "text/event-stream" if body.startswith("event:") else "application/json"
            self.send_response(status)
            self.send_header("content-type", kind)
            self.send_header("x-should-retry", "false")
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    httpd.requests, httpd.replies = [], []
    httpd.url = f"http://127.0.0.1:{httpd.server_port}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setattr(llm, "RETRY_SECONDS", 0)
    for name in ("TF_MODEL", "TF_PROVIDER", "ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    yield httpd
    httpd.shutdown()


@pytest.fixture
def openai(server, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setenv("OPENAI_BASE_URL", server.url)
    return server


@pytest.fixture
def anthropic(server, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", server.url)
    return server


def chat(text, finish="stop"):
    return json.dumps({"choices": [{"message": {"content": text}, "finish_reason": finish}],
                       "usage": {"prompt_tokens": 3, "completion_tokens": 4}})


def stream(text, stop="end_turn"):
    events = [
        {"type": "message_start", "message": {
            "id": "m", "type": "message", "role": "assistant", "model": "x", "content": [],
            "stop_reason": None, "stop_sequence": None,
            "usage": {"input_tokens": 3, "output_tokens": 0}}},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
         "usage": {"output_tokens": 4}},
        {"type": "message_stop"}]
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)


def test_openai_compatible_reply(openai):
    openai.replies = [(200, chat("hello"))]
    assert llm.call("sys", "hi") == ("hello", {"input_tokens": 3, "output_tokens": 4})
    assert [m["role"] for m in openai.requests[0]["messages"]] == ["system", "user"]


def test_anthropic_reply(anthropic):
    anthropic.replies = [(200, stream("hello"))]
    assert llm.call("sys", "hi") == ("hello", {"input_tokens": 3, "output_tokens": 4})
    assert anthropic.requests[0]["system"] == "sys"


def test_a_temporary_failure_is_retried(openai):
    openai.replies = [(529, "{}"), (200, chat("cut", "length")), (200, chat("ok"))]
    assert llm.call("s", "p")[0] == "ok"


def test_a_cut_off_anthropic_reply_is_retried(anthropic):
    anthropic.replies = [(200, stream("cut", "max_tokens")), (200, stream("ok"))]
    assert llm.call("s", "p")[0] == "ok"


@pytest.mark.parametrize("api", ["openai", "anthropic"])
def test_a_bad_key_stops_at_once(api, request):
    fake = request.getfixturevalue(api)
    fake.replies = [(401, json.dumps({"error": {"type": "authentication_error", "message": "bad key"}}))]
    with pytest.raises(llm.ModelUnavailable):
        llm.call("s", "p")
    assert len(fake.requests) == 1


def test_endless_failures_end_in_unavailable(openai):
    openai.replies = [(500, "{}")] * 4
    with pytest.raises(llm.ModelUnavailable, match="after 4 tries"):
        llm.call("s", "p")


@pytest.fixture
def factory(tmp_path):
    f = object.__new__(pipeline.Factory)
    f.out, f.seed, f.replay, f.lock = tmp_path, 1, False, threading.Lock()
    return f


@pytest.mark.parametrize("error", [llm.ModelUnavailable("limit"), DockerUnavailable("gone"),
                                   HarborFailed("no reward")])
def test_lost_tools_interrupt_the_task_without_burning_ideas(factory, error):
    calls = []

    def build(*args):
        calls.append(1)
        raise error
    factory.build = build
    record = factory.slot(variation_plan(1, 1)[0])
    assert record["interrupted"] and not record["accepted"] and len(calls) == 1


def test_an_unexpected_error_only_costs_one_idea(factory):
    calls = []

    def build(*args):
        calls.append(1)
        raise KeyError("surprise")
    factory.build = build
    record = factory.slot(variation_plan(1, 1)[0])
    assert len(calls) == pipeline.MAX_PROPOSALS
    assert not record["accepted"] and "interrupted" not in record


def test_requests_skip_started_work_and_chores():
    from taskfactory.demand import select

    def issue(number, labels=(), **extra):
        return {"number": number, "title": "t", "html_url": "u", "body": None, "comments": 0,
                "labels": [{"name": x} for x in labels], "reactions": {"+1": number}, **extra}
    issues = [issue(1), issue(2), issue(3, ["docs"]), issue(4, pull_request={}), issue(5, ["docs", "parsing"])]
    pulls = [{"title": "Add x", "body": "fixes #2"}]
    assert [r["number"] for r in select(issues, pulls)] == [5, 1]
