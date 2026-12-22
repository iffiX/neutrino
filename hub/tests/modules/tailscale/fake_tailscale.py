"""Tailscale's API as recorded answers, for the tests.

The shapes are Tailscale's documented ones: ``/api/v2/oauth/token`` answers
``{access_token, token_type, expires_in, scope}``, and
``/api/v2/tailnet/-/keys`` answers ``{id, key, created, expires,
capabilities}``, or ``{message}`` with a 4xx.
"""

import json
import urllib.parse

from neutrino_hub.modules.tailscale.api import TailscaleHttpAnswer

FAKE_CLIENT_ID = "kFakeClient11CNTRL"
FAKE_CLIENT_SECRET = "tskey-client-kFakeClient11CNTRL-fakefakefake"  # scan: allow
FAKE_ACCESS_TOKEN = "fake-access-token"  # scan: allow
FAKE_KEY = "tskey-auth-kFakeKey11CNTRL-fakefakefake"  # scan: allow


def json_answer(status: int, body: dict) -> TailscaleHttpAnswer:
    """One answer with a JSON body."""
    return TailscaleHttpAnswer(status=status, body=json.dumps(body).encode())


class FakeTailscale:
    """Answers the two calls, and records what was sent.

    Attributes:
        calls: ``(method, url, headers, body)`` of each request.
        token_answer: What the token endpoint answers; None answers a token
            to the fake client and a 401 to any other.
        key_answer: What the keys endpoint answers; None makes a key.
        is_down: Whether every call fails to connect.
    """

    def __init__(self):
        self.calls = []
        self.token_answer = None
        self.key_answer = None
        self.is_down = False
        self.minted = 0

    def __call__(self, method, url, *, headers, body):
        self.calls.append((method, url, dict(headers), body))
        if self.is_down:
            raise ConnectionError("no route to host")
        if url.endswith("/api/v2/oauth/token"):
            if self.token_answer is not None:
                return self.token_answer
            form = urllib.parse.parse_qs(body.decode())
            if form.get("client_secret") != [FAKE_CLIENT_SECRET]:
                return json_answer(401, {"error": "invalid_client"})
            return json_answer(
                200,
                {
                    "access_token": FAKE_ACCESS_TOKEN,
                    "token_type": "Bearer",
                    "expires_in": 3600,
                    "scope": "auth_keys",
                },
            )
        if url.endswith("/api/v2/tailnet/-/keys"):
            if headers.get("Authorization") != f"Bearer {FAKE_ACCESS_TOKEN}":
                return json_answer(401, {"message": "invalid token"})
            if self.key_answer is not None:
                return self.key_answer
            self.minted += 1
            sent = json.loads(body)
            return json_answer(
                200,
                {
                    "id": f"kFakeKey{self.minted}CNTRL",
                    "key": FAKE_KEY,
                    "created": "2026-12-22T00:00:00Z",
                    "expires": "2026-12-23T00:00:00Z",
                    "capabilities": sent["capabilities"],
                },
            )
        return json_answer(404, {"message": "not found"})

    def sent_key_bodies(self) -> list:
        """The JSON bodies sent to the keys endpoint."""
        return [
            json.loads(body)
            for method, url, _headers, body in self.calls
            if url.endswith("/keys")
        ]
