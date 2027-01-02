"""What the tests send: the prompts' sizes, their first words and the estimate."""

from neutrino_hub.modules.ai_test.prompts import (
    estimated_tokens,
    first_body,
    parallel_body,
    speed_body,
    token_estimates,
    tool_body,
)
from neutrino_hub.modules.ai_test.tool_questions import TOOL_QUESTIONS


def _prompt(body) -> str:
    return body["messages"][0]["content"]


def test_a_prompt_has_its_size_and_differs_from_its_first_words_on():
    prompts = [_prompt(speed_body("m", 0, is_engine=True)) for _ in range(3)]
    for prompt in prompts:
        assert 7900 <= estimated_tokens(prompt) <= 8100
    assert len({" ".join(prompt.split()[:20]) for prompt in prompts}) == 3
    assert 950 <= estimated_tokens(_prompt(parallel_body("m", 0))) <= 1050


def test_a_source_with_a_short_context_gets_a_shorter_prompt():
    body = speed_body("m", 4096, is_engine=True)
    assert estimated_tokens(_prompt(body)) + body["max_tokens"] <= 0.76 * 4096
    assert estimated_tokens(_prompt(speed_body("m", 200000, is_engine=True))) > 7900


def test_an_account_has_room_to_think_unseen_and_is_asked_for_a_short_answer():
    engine = speed_body("m", 0, is_engine=True)
    account = speed_body("m", 0, is_engine=False)
    assert (engine["max_tokens"], account["max_tokens"]) == (256, 256 + 2048)
    assert "a story of at least 400 words" in _prompt(engine)
    assert "a story of three short paragraphs" in _prompt(account)
    assert 7900 <= estimated_tokens(_prompt(account)) <= 8100


def test_every_request_has_an_upper_limit_and_names_no_temperature():
    bodies = [
        first_body("m"),
        speed_body("m", 0, is_engine=True),
        parallel_body("m", 0),
    ]
    bodies.append(speed_body("m", 0, is_engine=False))
    bodies += [tool_body("m", question) for question in TOOL_QUESTIONS]
    for body in bodies:
        assert body["model"] == "m"
        assert body["max_tokens"] > 0
        assert "temperature" not in body


def test_the_estimate_adds_up_what_the_tests_send():
    estimates = token_estimates()
    assert estimates["speed"] == 3 * (8000 + 256)
    assert estimates["parallel"] == (1 + 2 + 4) * (1000 + 128)
    assert 15000 < estimates["tool_calls"] < 25000
