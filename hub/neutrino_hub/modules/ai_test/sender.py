"""One streamed request of a test through the gateway, timed.

Not pure: talks to the running gateway.
"""

import asyncio
import json
import time

import httpx

from neutrino_hub.exceptions import AiTestRefusedError
from neutrino_hub.modules.ai_test.constants import (
    AI_TEST_DETAIL_CHARS,
    AI_TEST_REQUEST_TIMEOUT_S,
)
from neutrino_hub.modules.ai_test.readings import TimedAnswer
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_LISTEN_HOST
from neutrino_hub.modules.cliproxyapi.tested_source import marked_name

CHAT_PATH = "/v1/chat/completions"
STREAM_PREFIX = "data:"
STREAM_END = "[DONE]"
# The fields of an answer's part that hold a thought, by engine and vendor.
THOUGHT_FIELDS = ("reasoning_content", "reasoning")


class GatewayTestSender:
    """Sends a test's requests over connections it keeps open."""

    def __init__(
        self,
        *,
        port: int,
        client_key: str,
        timeout_s: float = AI_TEST_REQUEST_TIMEOUT_S,
    ):
        """
        Args:
            port: Where the gateway listens.
            client_key: The key the requests are counted under.
            timeout_s: The longest one request may take.
        """
        self._timeout_s = timeout_s
        self._client = httpx.AsyncClient(
            base_url=f"http://{CLIPROXYAPI_LISTEN_HOST}:{port}",
            headers={"Authorization": f"Bearer {client_key}"},
            timeout=None,
            trust_env=False,
        )

    async def close(self) -> None:
        """End every connection."""
        await self._client.aclose()

    async def send(self, body: dict) -> TimedAnswer:
        """Send one request and read its answer to the end.

        Args:
            body: A chat completions body.

        Returns:
            The answer's times, counts and tool calls.

        Raises:
            AiTestRefusedError: ``ai_test_request_failed {detail}`` for a
                refusal, an error inside the answer or a connection that
                breaks, and ``ai_test_timed_out {seconds}``.
        """
        try:
            async with asyncio.timeout(self._timeout_s):
                return await self._answer(body)
        except TimeoutError as error:
            raise AiTestRefusedError(
                "ai_test_timed_out", seconds=round(self._timeout_s)
            ) from error
        except httpx.HTTPError as error:
            raise _failed(str(error) or type(error).__name__) from error

    async def _answer(self, body: dict) -> TimedAnswer:
        """Read one answer's stream into its times, counts and calls."""
        content = {
            **body,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        answer = TimedAnswer(sent_at=time.monotonic())
        calls: dict = {}
        async with self._client.stream("POST", CHAT_PATH, json=content) as response:
            if not response.is_success:
                await response.aread()
                raise _failed(f"{response.status_code} {_reason(response.text)}")
            async for line in response.aiter_lines():
                if not line.startswith(STREAM_PREFIX):
                    continue
                text = line.removeprefix(STREAM_PREFIX).strip()
                if text == STREAM_END:
                    break
                _read_part(answer, calls, text)
        answer.calls = [calls[index] for index in sorted(calls)]
        return answer


def _read_part(answer: TimedAnswer, calls: dict, text: str) -> None:
    """Add one part of a stream to the answer."""
    try:
        part = json.loads(text)
    except ValueError:
        return
    if not isinstance(part, dict):
        return
    if part.get("error"):
        raise _failed(_reason(text))
    _read_usage(answer, part.get("usage"))
    for choice in part.get("choices") or []:
        delta = choice.get("delta") or {}
        has_thought = any(delta.get(name) for name in THOUGHT_FIELDS)
        answer.has_thoughts = answer.has_thoughts or has_thought
        for call in delta.get("tool_calls") or []:
            held = calls.setdefault(call.get("index", 0), {"name": "", "arguments": ""})
            function = call.get("function") or {}
            held["name"] += function.get("name") or ""
            held["arguments"] += function.get("arguments") or ""
        if has_thought or delta.get("content") or delta.get("tool_calls"):
            now = time.monotonic()
            if answer.first_token_at is None:
                answer.first_token_at = now
            answer.last_token_at = now


def _read_usage(answer: TimedAnswer, usage) -> None:
    """Take the source's own counts from a part that has them."""
    if not isinstance(usage, dict):
        return
    answer.prompt_tokens = _count(usage, "prompt_tokens")
    answer.answer_tokens = _count(usage, "completion_tokens")
    answer.cached_tokens = _count(usage.get("prompt_tokens_details"), "cached_tokens")
    answer.thought_tokens = _count(
        usage.get("completion_tokens_details"), "reasoning_tokens"
    )


def _count(held, name: str) -> int:
    """A count of a usage block, 0 where it names none."""
    value = held.get(name) if isinstance(held, dict) else None
    return value if isinstance(value, int) and value > 0 else 0


def _reason(text: str) -> str:
    """What a refusal says: its message, else its text."""
    try:
        held = json.loads(text)
    except ValueError:
        return text.strip()
    error = held.get("error", held) if isinstance(held, dict) else held
    if isinstance(error, dict):
        error = error.get("message") or error
    return error if isinstance(error, str) else json.dumps(error)


def _failed(detail: str) -> AiTestRefusedError:
    """A failed request, its reason with the served name in place of the tested one."""
    return AiTestRefusedError(
        "ai_test_request_failed",
        detail=detail.replace(marked_name(""), "")[:AI_TEST_DETAIL_CHARS],
    )
