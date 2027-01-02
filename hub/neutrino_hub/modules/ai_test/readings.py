"""What the timed answers of a test come to.

Each number is defined in hub_components/ai.md, "Testing a source". A number
its answers do not give, such as a rate from an answer with no usage figures,
is None.

Pure.
"""

import statistics
from dataclasses import dataclass, field


@dataclass
class TimedAnswer:
    """One streamed answer, its times on the monotonic clock.

    Attributes:
        sent_at: When the request was sent.
        first_token_at: When the first part of the answer came, a thought, a
            word or a call; None for an answer with none.
        last_token_at: When the last part came.
        has_thoughts: Whether a thought was among the parts.
        prompt_tokens: The source's own count of the prompt.
        cached_tokens: How many of them a cache of the source answered.
        answer_tokens: Its own count of the answer, thoughts among it.
        thought_tokens: How many of them it names as thoughts.
        calls: The tool calls, ``{name, arguments}`` each.
    """

    sent_at: float
    first_token_at: "float | None" = None
    last_token_at: "float | None" = None
    has_thoughts: bool = False
    prompt_tokens: int = 0
    cached_tokens: int = 0
    answer_tokens: int = 0
    thought_tokens: int = 0
    calls: list = field(default_factory=list)

    @property
    def tokens(self) -> int:
        """Every token the request took."""
        return self.prompt_tokens + self.answer_tokens

    @property
    def written_tokens(self) -> int:
        """The tokens that came between the first part and the last.

        The first part's own token is left out, and so are thoughts the
        source counts and does not send.
        """
        hidden = 0 if self.has_thoughts else self.thought_tokens
        return max(0, self.answer_tokens - hidden - 1)


def speed_reading(answers: list, *, is_engine: bool) -> dict:
    """The speed test's three numbers, each the middle one of its rounds.

    Args:
        answers: One answer per round.
        is_engine: Whether the source is a machine's engine; any other has no
            reading speed.

    Returns:
        ``{first_token_s, read_per_s, write_per_s}``.
    """
    return {
        "first_token_s": _middle([_first_token_s(answer) for answer in answers]),
        "read_per_s": (
            _middle([_read_per_s(answer) for answer in answers]) if is_engine else None
        ),
        "write_per_s": _middle([written_per_s([answer]) for answer in answers]),
    }


def written_per_s(answers: list) -> "float | None":
    """How many tokens per second the answers wrote together.

    Args:
        answers: The answers of requests sent at once.

    Returns:
        Their written tokens over the time from the first part of any to the
        last part of any.
    """
    started = [answer for answer in answers if answer.first_token_at is not None]
    written = sum(answer.written_tokens for answer in started)
    if not written or len(started) < len(answers):
        return None
    lasted = max(answer.last_token_at for answer in started) - min(
        answer.first_token_at for answer in started
    )
    return written / lasted if lasted > 0 else None


def _first_token_s(answer: TimedAnswer) -> "float | None":
    """How long the first part of an answer took."""
    if answer.first_token_at is None:
        return None
    return answer.first_token_at - answer.sent_at


def _read_per_s(answer: TimedAnswer) -> "float | None":
    """How many tokens per second of the prompt the source read."""
    first_token_s = _first_token_s(answer)
    read = answer.prompt_tokens - answer.cached_tokens
    return read / first_token_s if first_token_s and read > 0 else None


def _middle(values: list) -> "float | None":
    """The middle value of those that are there."""
    known = [value for value in values if value is not None]
    return statistics.median(known) if known else None
