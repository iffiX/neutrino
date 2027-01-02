"""One request of a test against a stand-in gateway on the loopback."""

import asyncio
import http.server
import json
import threading
import time

import pytest

from neutrino_hub.exceptions import AiTestRefusedError
from neutrino_hub.modules.ai_test.sender import GatewayTestSender


class StandInGateway(http.server.ThreadingHTTPServer):
    """Answers every request with the parts it was given.

    Attributes:
        parts: What the stream holds: a ``dict`` is sent as one part, a
            number is a wait in seconds, a text is sent as it is.
        status: The answer's status.
        requests: Each request's headers and body.
    """

    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), StandInHandler)
        self.parts: list = []
        self.status = 200
        self.requests: list = []
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def handle_error(self, request, client_address):
        """A connection the sender ended is nothing to report."""


class StandInHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *arguments):
        """Nothing is logged."""

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        body = json.loads(self.rfile.read(length))
        self.server.requests.append((self.path, dict(self.headers), body))
        self.send_response(self.server.status)
        self.end_headers()
        for part in self.server.parts:
            if isinstance(part, (int, float)):
                time.sleep(part)
                continue
            text = part if isinstance(part, str) else f"data: {json.dumps(part)}\n\n"
            self.wfile.write(text.encode())
            self.wfile.flush()


@pytest.fixture
def gateway():
    server = StandInGateway()
    yield server
    server.shutdown()
    server.server_close()


def _send(gateway, *, timeout_s=10.0, body=None):
    async def send():
        sender = GatewayTestSender(
            port=gateway.server_address[1], client_key="key", timeout_s=timeout_s
        )
        try:
            return await sender.send(body or {"model": "neutrino_test/m"})
        finally:
            await sender.close()

    return asyncio.run(send())


def _delta(**delta) -> dict:
    return {"choices": [{"index": 0, "delta": delta}]}


def test_an_answer_is_timed_from_its_first_part_to_its_last(gateway):
    usage = {
        "prompt_tokens": 1000,
        "completion_tokens": 50,
        "prompt_tokens_details": {"cached_tokens": 20},
        "completion_tokens_details": {"reasoning_tokens": 30},
    }
    gateway.parts = [
        _delta(role="assistant", content=""),
        0.2,
        _delta(reasoning_content="hm"),
        0.1,
        _delta(content="word"),
        ": a comment\n\n",
        0.1,
        {"choices": [], "usage": usage},
        "data: [DONE]\n\n",
    ]
    answer = _send(gateway)

    assert 0.19 < answer.first_token_at - answer.sent_at < 0.3
    assert 0.09 < answer.last_token_at - answer.first_token_at < 0.2
    assert answer.has_thoughts
    assert (answer.prompt_tokens, answer.cached_tokens) == (1000, 20)
    assert (answer.answer_tokens, answer.thought_tokens) == (50, 30)
    path, headers, body = gateway.requests[0]
    assert path == "/v1/chat/completions"
    assert headers["Authorization"] == "Bearer key"
    assert body["stream"] is True
    assert body["stream_options"] == {"include_usage": True}


def test_a_call_is_put_together_from_its_parts(gateway):
    gateway.parts = [
        _delta(tool_calls=[{"index": 0, "function": {"name": "read_file"}}]),
        _delta(tool_calls=[{"index": 0, "function": {"arguments": '{"path": '}}]),
        _delta(tool_calls=[{"index": 1, "function": {"name": "edit_file"}}]),
        _delta(tool_calls=[{"index": 0, "function": {"arguments": '"a"}'}}]),
        "data: [DONE]\n\n",
    ]
    answer = _send(gateway)
    assert answer.calls == [
        {"name": "read_file", "arguments": '{"path": "a"}'},
        {"name": "edit_file", "arguments": ""},
    ]
    assert answer.first_token_at is not None


def test_an_answer_with_no_usage_has_no_counts(gateway):
    gateway.parts = [_delta(content="word"), "data: [DONE]\n\n"]
    answer = _send(gateway)
    assert answer.tokens == 0


@pytest.mark.parametrize(
    ("status", "text", "detail"),
    [
        (429, '{"error": {"message": "limit reached"}}', "429 limit reached"),
        (400, '{"error": "no such model"}', "400 no such model"),
        (502, "bad gateway", "502 bad gateway"),
        (
            503,
            '{"error": {"message": "neutrino_test/m rests"}}',
            "503 m rests",
        ),
        (200, 'data: {"error": {"message": "broke"}}\n\n', "broke"),
    ],
)
def test_a_refusal_is_its_status_and_its_message(gateway, status, text, detail):
    gateway.status = status
    gateway.parts = [text]
    with pytest.raises(AiTestRefusedError) as refused:
        _send(gateway)
    assert refused.value.code == "ai_test_request_failed"
    assert refused.value.params == {"detail": detail}


def test_a_source_that_says_nothing_is_ended_at_the_limit(gateway):
    gateway.parts = [30]
    started = time.monotonic()
    with pytest.raises(AiTestRefusedError) as refused:
        _send(gateway, timeout_s=0.3)
    assert time.monotonic() - started < 2
    assert refused.value.code == "ai_test_timed_out"


def test_a_gateway_that_is_away_is_a_failed_request():
    async def send():
        sender = GatewayTestSender(port=1, client_key="key")
        try:
            await sender.send({"model": "m"})
        finally:
            await sender.close()

    with pytest.raises(AiTestRefusedError) as refused:
        asyncio.run(send())
    assert refused.value.code == "ai_test_request_failed"
    assert refused.value.params["detail"]
