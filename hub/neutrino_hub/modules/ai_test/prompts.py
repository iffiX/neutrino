"""What the tests send, and about how many tokens each one takes.

A prompt of notes is made from a list of plain words in an order that differs
at every request, from its first word on, so no cache of the source holds it.

Pure but for the random order.
"""

import random
import re

from neutrino_hub.modules.ai_test.constants import (
    AI_TEST_CONTEXT_SHARE,
    AI_TEST_FIRST_ANSWER_TOKENS,
    AI_TEST_KIND_PARALLEL,
    AI_TEST_KIND_SPEED,
    AI_TEST_KIND_TOOL_CALLS,
    AI_TEST_PARALLEL_AGENTS,
    AI_TEST_PARALLEL_ANSWER_TOKENS,
    AI_TEST_PARALLEL_PROMPT_TOKENS,
    AI_TEST_SPEED_ACCOUNT_LIMIT_TOKENS,
    AI_TEST_SPEED_ANSWER_TOKENS,
    AI_TEST_SPEED_PROMPT_TOKENS,
    AI_TEST_SPEED_ROUNDS,
    AI_TEST_TOOL_ANSWER_ESTIMATE,
    AI_TEST_TOOL_ANSWER_TOKENS,
)
from neutrino_hub.modules.ai_test.tool_questions import (
    TOOL_QUESTIONS,
    TOOL_SYSTEM_PROMPT,
    TOOLS,
    ToolQuestion,
)

FIRST_PROMPT = "Answer with the one word: ready"
NOTES_TASK = (
    "These are notes about a town. Write a story of {length} that uses some of "
    "them. Start with the story at once."
)
# More than a request lets a source write, so the limit ends the answer.
LENGTH_PAST_LIMIT = "at least 400 words"
# Long enough to time a source that sends its answer in large parts, for a
# limit that leaves room for thoughts.
LENGTH_OF_ANSWER = "about 400 words"
# What a tokenizer counts as about one token each.
TOKEN_PATTERN = re.compile(r"[A-Za-z]+|\d|[^\sA-Za-z\d]")
SUBJECTS = (
    "The baker,The old doctor,A young teacher,The boat captain,The night guard,"
    "Her brother,The new judge,A quiet farmer,The bus driver,His neighbor,"
    "The piano player,A tired nurse,The town clerk,The gardener,A street artist"
).split(",")
ACTIONS = (
    "found,sold,painted,lost,repaired,counted,carried,borrowed,cleaned,hid,"
    "opened,moved,watched,measured,bought,followed,remembered,returned"
).split(",")
THINGS = (
    "a green door,the long ladder,two silver coins,the broken clock,a small boat,"
    "the red lamp,an empty box,the last map,a wooden chair,the heavy key,"
    "three white birds,the winter coat,a glass bottle,the church bell,a black horse"
).split(",")
PLACES = (
    "near the river,behind the school,at the market,under the bridge,in the garden,"
    "on the hill,beside the station,outside the library,by the old mill,"
    "across the square,inside the theater,at the edge of the forest"
).split(",")
TIMES = (
    "before the rain,on Monday,late at night,after lunch,in early spring,"
    "last summer,during the storm,at noon,after the concert,just before dawn"
).split(",")


def first_body(model: str) -> dict:
    """The short request a test starts with.

    Args:
        model: The name the gateway is asked for.

    Returns:
        A chat completions body.
    """
    return _body(model, FIRST_PROMPT, AI_TEST_FIRST_ANSWER_TOKENS)


def speed_body(model: str, context_length: int, *, is_engine: bool) -> dict:
    """One request of the speed test.

    Args:
        model: The name the gateway is asked for.
        context_length: The most tokens the source takes; 0 for no limit.
        is_engine: Whether the source is a machine's engine. Any other may
            think unseen, and has room for it.

    Returns:
        A chat completions body.
    """
    return _notes_body(
        model,
        context_length,
        AI_TEST_SPEED_PROMPT_TOKENS,
        (
            AI_TEST_SPEED_ANSWER_TOKENS
            if is_engine
            else AI_TEST_SPEED_ACCOUNT_LIMIT_TOKENS
        ),
        LENGTH_PAST_LIMIT if is_engine else LENGTH_OF_ANSWER,
    )


def parallel_body(model: str, context_length: int) -> dict:
    """One request of the parallel test.

    Args:
        model: The name the gateway is asked for.
        context_length: The most tokens the source takes; 0 for no limit.

    Returns:
        A chat completions body.
    """
    return _notes_body(
        model,
        context_length,
        AI_TEST_PARALLEL_PROMPT_TOKENS,
        AI_TEST_PARALLEL_ANSWER_TOKENS,
        LENGTH_PAST_LIMIT,
    )


def tool_body(model: str, question: ToolQuestion) -> dict:
    """One question of the tool call test.

    Args:
        model: The name the gateway is asked for.
        question: The question.

    Returns:
        A chat completions body.
    """
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": TOOL_SYSTEM_PROMPT},
            *question.messages,
        ],
        "tools": list(TOOLS),
        "max_tokens": AI_TEST_TOOL_ANSWER_TOKENS,
    }


def token_estimates() -> dict:
    """About how many tokens each kind takes, prompts and answers together.

    Thoughts a source does not send are not in it.

    Returns:
        Kind to tokens.
    """
    return {
        AI_TEST_KIND_SPEED: AI_TEST_SPEED_ROUNDS
        * (AI_TEST_SPEED_PROMPT_TOKENS + AI_TEST_SPEED_ANSWER_TOKENS),
        AI_TEST_KIND_TOOL_CALLS: sum(
            estimated_tokens(str(tool_body("", question)))
            + AI_TEST_TOOL_ANSWER_ESTIMATE
            for question in TOOL_QUESTIONS
        ),
        AI_TEST_KIND_PARALLEL: sum(AI_TEST_PARALLEL_AGENTS)
        * (AI_TEST_PARALLEL_PROMPT_TOKENS + AI_TEST_PARALLEL_ANSWER_TOKENS),
    }


def estimated_tokens(text: str) -> int:
    """About how many tokens a text takes: one per word, digit and sign.

    Args:
        text: The text.

    Returns:
        The count.
    """
    return len(TOKEN_PATTERN.findall(text))


def _notes_body(
    model: str,
    context_length: int,
    prompt_tokens: int,
    answer_tokens: int,
    length: str,
) -> dict:
    """A request with notes to read and a story to write."""
    if context_length:
        room = int(context_length * AI_TEST_CONTEXT_SHARE) - answer_tokens
        prompt_tokens = min(prompt_tokens, room)
    task = NOTES_TASK.format(length=length)
    notes = _notes(prompt_tokens - estimated_tokens(task))
    return _body(model, f"{notes}\n\n{task}", answer_tokens)


def _notes(tokens: int) -> str:
    """Notes of about so many tokens, in a new order at every call."""
    order = random.SystemRandom()
    lines = []
    while tokens > 0:
        line = " ".join(
            order.choice(part) for part in (SUBJECTS, ACTIONS, THINGS, PLACES, TIMES)
        )
        lines.append(f"{line}.")
        tokens -= estimated_tokens(lines[-1])
    return " ".join(lines)


def _body(model: str, text: str, answer_tokens: int) -> dict:
    """A chat completions body with one message."""
    return {
        "model": model,
        "messages": [{"role": "user", "content": text}],
        "max_tokens": answer_tokens,
    }
