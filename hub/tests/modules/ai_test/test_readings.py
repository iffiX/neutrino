"""The numbers of a result, from answers whose times and counts are known."""

import pytest

from neutrino_hub.modules.ai_test.readings import (
    TimedAnswer,
    speed_reading,
    written_per_s,
)


def _answer(
    *, sent=0.0, first=10.0, last=20.0, prompt=8000, cached=0, written=101, **more
):
    return TimedAnswer(
        sent_at=sent,
        first_token_at=first,
        last_token_at=last,
        prompt_tokens=prompt,
        cached_tokens=cached,
        answer_tokens=written,
        **more,
    )


def test_each_number_is_the_middle_one_of_the_rounds():
    answers = [
        _answer(first=10.0, last=20.0),
        _answer(first=8.0, last=13.0),
        _answer(first=40.0, last=60.0),
    ]
    assert speed_reading(answers, is_engine=True) == {
        "first_token_s": 10.0,
        "read_per_s": 800.0,
        "write_per_s": 10.0,
    }


def test_an_account_or_a_provider_has_no_reading_speed():
    assert speed_reading([_answer()], is_engine=False)["read_per_s"] is None


def test_what_a_cache_answered_was_not_read():
    reading = speed_reading([_answer(cached=3000)], is_engine=True)
    assert reading["read_per_s"] == 500.0


def test_thoughts_that_came_count_as_written_and_hidden_ones_do_not():
    shown = _answer(written=101, thought_tokens=60, has_thoughts=True)
    hidden = _answer(written=161, thought_tokens=60)
    assert written_per_s([shown]) == written_per_s([hidden]) == 10.0


def test_answers_at_once_are_counted_over_the_time_they_share():
    answers = [_answer(first=1.0, last=11.0), _answer(first=2.0, last=21.0)]
    assert written_per_s(answers) == 10.0


@pytest.mark.parametrize(
    "answer",
    [
        TimedAnswer(sent_at=0.0),
        _answer(prompt=0, written=0),
        _answer(first=10.0, last=10.0),
    ],
)
def test_an_answer_with_no_part_no_count_or_no_time_has_no_rate(answer):
    assert written_per_s([answer]) is None


def test_a_hidden_thought_is_waited_for_and_not_written():
    """300 tokens of thought, then 251 visible ones in five seconds."""
    answer = _answer(first=6.0, last=11.0, written=551, thought_tokens=300)
    assert speed_reading([answer], is_engine=False) == {
        "first_token_s": 6.0,
        "read_per_s": None,
        "write_per_s": 50.0,
    }


def test_a_round_that_shows_nothing_leaves_the_others():
    blank = TimedAnswer(
        sent_at=0.0, prompt_tokens=8000, answer_tokens=2304, thought_tokens=2304
    )
    shown = _answer(first=5.0, last=15.0)
    nothing = {"first_token_s": None, "read_per_s": None, "write_per_s": None}
    assert speed_reading([blank, shown, blank], is_engine=False) == {
        "first_token_s": 5.0,
        "read_per_s": None,
        "write_per_s": 10.0,
    }
    assert speed_reading([blank] * 3, is_engine=True) == nothing


def test_a_round_with_no_count_leaves_the_others():
    reading = speed_reading(
        [_answer(prompt=0, written=0), _answer(first=5.0, last=15.0)], is_engine=True
    )
    assert reading == {"first_token_s": 7.5, "read_per_s": 1600.0, "write_per_s": 10.0}
