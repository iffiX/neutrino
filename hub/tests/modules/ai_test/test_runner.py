"""A test from its start to its stored result, its failure or its cancel."""

import asyncio
import threading
import time

import pytest

from neutrino_hub.exceptions import AiAccountRefusedError, AiTestRefusedError
from neutrino_hub.modules.ai_test.prompts import token_estimates
from neutrino_hub.modules.ai_test.readings import TimedAnswer
from neutrino_hub.modules.ai_test.results import read_results
from neutrino_hub.modules.ai_test.runner import AiTest, AiTestRunner

ENGINE = {"origin": "engine", "id": "ollama:d1", "name": "shelf", "module": "ollama"}
ACCOUNT = {
    "origin": "account",
    "id": "claude-a.json",
    "name": "claude",
    "account_label": "a@example.com",
    "module": "",
}
WAIT_S = 10


class FakeApplier:
    """The gateway's prefix, as the runner gives and takes it."""

    def __init__(self):
        self.marked = ""
        self.calls: list = []
        self.unmark_failures = 0

    def mark_tested_source(self, source_id, *, is_account):
        self.marked = source_id
        self.calls.append((source_id, is_account))

    def unmark_tested_source(self):
        if self.marked and self.unmark_failures:
            self.unmark_failures -= 1
            raise AiAccountRefusedError("gateway_unreachable")
        self.marked = ""


class FakeSender:
    """Answers each request at once, or as its class is told to.

    Attributes:
        bodies: Every request, in the order sent.
        failure: Raised at the request of that number, counted from 1.
        gate: While set, each request waits until it is cancelled.
    """

    bodies: list = []
    at_once: list = []
    failure: "tuple | None" = None
    gate = False
    was_cancelled = False

    def __init__(self, *, port, client_key):
        del port, client_key
        self._now = 0

    async def close(self):
        """Nothing is open."""

    async def send(self, body):
        cls = type(self)
        cls.bodies.append(body)
        self._now += 1
        cls.at_once.append(self._now)
        try:
            if cls.failure is not None and len(cls.bodies) == cls.failure[0]:
                raise cls.failure[1]
            if cls.gate:
                await asyncio.sleep(3600)
            await asyncio.sleep(0.01)
        except asyncio.CancelledError:
            cls.was_cancelled = True
            raise
        finally:
            self._now -= 1
        return TimedAnswer(
            sent_at=0.0,
            first_token_at=10.0,
            last_token_at=20.0,
            prompt_tokens=100,
            answer_tokens=11,
        )


@pytest.fixture
def bench(monkeypatch, tmp_path):
    """A running runner with its applier and its sender."""
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path)
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(
        "neutrino_hub.modules.ai_test.runner.AI_TEST_UNMARK_RETRY_S", 0.05
    )
    sender = type("Sender", (FakeSender,), {"bodies": [], "at_once": []})
    applier = FakeApplier()
    runner = AiTestRunner(applier=applier, sender_of=sender)
    runner.start()
    yield runner, applier, sender
    runner.stop()


def _until(is_reached) -> None:
    deadline = time.monotonic() + WAIT_S
    while not is_reached():
        assert time.monotonic() < deadline
        time.sleep(0.005)


def _ended(runner) -> dict:
    _until(lambda: runner.view()["run"] is None)
    return runner.view()


def _test(source=ENGINE, kinds=("speed", "tool_calls", "parallel")) -> AiTest:
    return AiTest(
        model="m",
        source=source,
        kinds=list(kinds),
        settings=[{"name": "version", "parameter": "", "value": "1"}],
    )


def test_a_whole_test_is_stored_and_its_prefix_taken_away(bench):
    runner, applier, sender = bench
    runner.begin(_test())
    assert _ended(runner)["failure"] is None
    (result,) = read_results()

    assert applier.calls == [("ollama:d1", False)]
    _until(lambda: applier.marked == "")
    assert {body["model"] for body in sender.bodies} == {"neutrino_test/m"}
    assert len(sender.bodies) == 1 + 3 + 10 + 1 + 2 + 4
    assert max(sender.at_once[:15]) == 1 and max(sender.at_once) == 4
    assert (result["model"], result["source"]) == ("m", ENGINE)
    assert result["first_token_s"] == 10.0
    assert (result["read_per_s"], result["write_per_s"]) == (10.0, 1.0)
    assert result["tool_calls"] == {"right": 0, "total": 10}
    assert result["parallel"] == [
        {"agents": agents, "write_per_s": float(agents)} for agents in (1, 2, 4)
    ]
    assert result["settings"] == [{"name": "version", "parameter": "", "value": "1"}]
    assert set(result) == {
        "id",
        "ended_at",
        "model",
        "source",
        "first_token_s",
        "read_per_s",
        "write_per_s",
        "tool_calls",
        "parallel",
        "settings",
    }


def test_a_kind_left_out_has_no_reading(bench):
    runner, applier, sender = bench
    runner.begin(_test(ACCOUNT, ["tool_calls"]))
    _ended(runner)
    (result,) = read_results()
    assert applier.calls == [("claude-a.json", True)]
    assert len(sender.bodies) == 11
    assert result["first_token_s"] is None and result["write_per_s"] is None
    assert result["parallel"] == []


def test_the_view_follows_the_steps():
    test = _test()
    estimates = token_estimates()
    whole = sum(estimates.values())
    first = test.view()
    assert (first["step"], first["done"], first["total"]) == ("request", 0, 1)
    assert first["share"] == 0
    test.step, test.done = "tool_calls", 5
    later = test.view()
    assert (later["done"], later["total"]) == (5, 10)
    assert later["share"] == pytest.approx(
        (estimates["speed"] + estimates["tool_calls"] / 2) / whole
    )


@pytest.mark.parametrize("number", [1, 4])
def test_a_request_that_fails_ends_the_test_with_its_reason_and_no_result(
    bench, number
):
    runner, applier, sender = bench
    refusal = AiTestRefusedError("ai_test_request_failed", detail="429 limit")
    sender.failure = (number, refusal)
    runner.begin(_test())
    assert _ended(runner)["failure"] == {
        "model": "m",
        "source": ENGINE,
        "code": "ai_test_request_failed",
        "params": {"detail": "429 limit"},
    }
    assert len(sender.bodies) == number
    assert read_results() == []
    _until(lambda: applier.marked == "")


def test_one_of_several_at_once_ends_the_others(bench):
    runner, _, sender = bench
    sender.failure = (3, AiTestRefusedError("ai_test_timed_out", seconds=600))
    runner.begin(_test(kinds=["parallel"]))
    assert _ended(runner)["failure"]["code"] == "ai_test_timed_out"
    assert sender.was_cancelled


def test_a_cancel_ends_the_requests_at_once_and_says_nothing(bench):
    runner, applier, sender = bench
    sender.gate = True
    runner.begin(_test())
    _until(lambda: sender.bodies)
    started = time.monotonic()
    runner.cancel()
    assert runner.view() == {"run": None, "failure": None}
    _until(lambda: sender.was_cancelled and applier.marked == "")
    assert time.monotonic() - started < 1
    assert read_results() == []


def test_one_test_runs_at_a_time_and_the_next_follows_a_cancel(bench):
    runner, _, sender = bench
    sender.gate = True
    runner.begin(_test())
    with pytest.raises(AiTestRefusedError) as refused:
        runner.begin(_test())
    assert refused.value.code == "ai_test_running"
    _until(lambda: sender.bodies)
    runner.cancel()
    sender.gate = False
    runner.begin(_test(ACCOUNT, ["speed"]))
    _ended(runner)
    (result,) = read_results()
    assert result["source"] == ACCOUNT


def test_a_prefix_left_behind_is_taken_away_at_the_start_and_tried_until_it_is(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        "neutrino_hub.modules.ai_test.runner.AI_TEST_UNMARK_RETRY_S", 0.02
    )
    applier = FakeApplier()
    applier.marked = "claude-a.json"
    applier.unmark_failures = 3
    runner = AiTestRunner(applier=applier, sender_of=FakeSender)
    runner.start()
    _until(lambda: applier.marked == "")
    assert runner.view() == {"run": None, "failure": None}
    runner.stop()


def test_a_stop_of_the_panel_ends_the_test_and_takes_the_prefix_away(bench):
    runner, applier, sender = bench
    sender.gate = True
    runner.begin(_test())
    _until(lambda: sender.bodies)
    runner.stop()
    assert applier.marked == ""
    assert not any(thread.name == "ai_test" for thread in threading.enumerate())


def test_a_prefix_the_gateway_does_not_take_is_the_failure(bench, monkeypatch):
    runner, applier, _ = bench

    def refuse(source_id, *, is_account):
        del source_id, is_account
        raise AiAccountRefusedError("gateway_unreachable", reason="refused")

    monkeypatch.setattr(applier, "mark_tested_source", refuse)
    runner.begin(_test(ACCOUNT, ["speed"]))
    assert _ended(runner)["failure"]["code"] == "gateway_unreachable"
