"""Waits that count their time on the monotonic clock.

What these pin: an event's wait, a timer and a queue's get each end on time
when the wall clock is set back during them, and the watch wakes waiters on
a setting back alone. The conditions under test time their waits by a fake
wall clock, as CPython's do by the real one.
"""

import functools
import queue
import threading
import time

import pytest

from neutrino_hub.utils import monotonic_wait
from neutrino_hub.utils.monotonic_wait import (
    MonotonicEvent,
    MonotonicQueue,
    MonotonicTimer,
    WallClockWatch,
)

# Each wait under test, the time into it the wall clock is set back, and by
# how much.
WAIT_S = 0.5
SET_BACK_AT_S = 0.1
SET_BACK_BY_S = 3600.0
# The watch's interval here, so a wake comes soon after the setting.
WATCH_S = 0.05
# The most a wait may run past its time on a loaded test machine.
SLACK_S = 1.5


class _WallClock:
    """A wall clock that runs with the monotonic clock until it is set."""

    def __init__(self) -> None:
        self.offset = 0.0

    def now(self) -> float:
        return time.monotonic() + self.offset

    def set_back_later(self, by_s: float) -> None:
        def set_back() -> None:
            time.sleep(SET_BACK_AT_S)
            self.offset -= by_s

        threading.Thread(target=set_back, daemon=True).start()


class _WallTimedCondition(threading.Condition):
    """A condition whose timed wait ends at a time on the fake wall clock.

    A notify is counted, so one that lands between two polls still ends the
    wait.
    """

    def __init__(self, wall: _WallClock, lock=None) -> None:
        super().__init__(lock)
        self._wall = wall
        self._notified = 0

    def notify(self, n=1) -> None:
        self._notified += 1
        super().notify(n)

    def wait(self, timeout=None) -> bool:
        if timeout is None:
            return super().wait()
        seen = self._notified
        deadline = self._wall.now() + timeout
        while self._wall.now() < deadline:
            if super().wait(0.01) or self._notified != seen:
                return True
        return False


@pytest.fixture
def wall(monkeypatch) -> _WallClock:
    clock = _WallClock()
    monkeypatch.setattr(monotonic_wait, "_WATCH", WallClockWatch(wall=clock.now))
    monkeypatch.setattr(monotonic_wait, "UTILS_WALL_CLOCK_WATCH_S", WATCH_S)
    return clock


def _made_on(wall: _WallClock, build):
    """Build an object whose conditions time their waits by ``wall``."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            threading, "Condition", functools.partial(_WallTimedCondition, wall)
        )
        return build()


def _took(wait) -> float:
    started = time.monotonic()
    wait()
    return time.monotonic() - started


def test_the_fake_wall_clock_stretches_a_threading_event_as_the_real_one_does(
    wall,
):
    event = _made_on(wall, threading.Event)
    wall.set_back_later(1.0)
    assert _took(lambda: event.wait(WAIT_S)) >= WAIT_S + 0.9


def test_an_event_wait_ends_on_time_when_the_wall_clock_is_set_back(wall):
    event = _made_on(wall, MonotonicEvent)
    wall.set_back_later(SET_BACK_BY_S)
    results = []
    took = _took(lambda: results.append(event.wait(WAIT_S)))
    assert results == [False]
    assert WAIT_S - 0.01 <= took < WAIT_S + SLACK_S


def test_an_event_set_during_the_wait_wakes_it(wall):
    event = _made_on(wall, MonotonicEvent)
    threading.Timer(SET_BACK_AT_S, event.set).start()
    results = []
    took = _took(lambda: results.append(event.wait(SET_BACK_BY_S)))
    assert results == [True]
    assert took < SET_BACK_AT_S + SLACK_S
    event.clear()
    assert not event.is_set()


def test_a_timer_fires_on_time_when_the_wall_clock_is_set_back(wall):
    fired = threading.Event()
    timer = _made_on(wall, lambda: MonotonicTimer(WAIT_S, fired.set))
    wall.set_back_later(SET_BACK_BY_S)

    def start_and_wait() -> None:
        timer.start()
        fired.wait(WAIT_S + SLACK_S)

    took = _took(start_and_wait)
    assert fired.is_set()
    assert WAIT_S - 0.01 <= took < WAIT_S + SLACK_S


def test_a_cancelled_timer_does_not_fire(wall):
    fired = threading.Event()
    timer = _made_on(wall, lambda: MonotonicTimer(WAIT_S, fired.set))
    timer.start()
    timer.cancel()
    timer.join(SLACK_S)
    assert not timer.is_alive()
    assert not fired.is_set()


def test_a_queue_get_gives_up_on_time_when_the_wall_clock_is_set_back(wall):
    items = _made_on(wall, MonotonicQueue)
    wall.set_back_later(SET_BACK_BY_S)

    def get() -> None:
        with pytest.raises(queue.Empty):
            items.get(timeout=WAIT_S)

    assert WAIT_S - 0.01 <= _took(get) < WAIT_S + SLACK_S


def test_a_queue_get_takes_an_item_put_during_the_wait(wall):
    items = _made_on(wall, MonotonicQueue)
    threading.Timer(SET_BACK_AT_S, items.put, args=("change",)).start()
    assert items.get(timeout=SET_BACK_BY_S) == "change"


def test_the_watch_wakes_waiters_on_a_setting_back_alone():
    clock = _WallClock()
    watch = WallClockWatch(wall=clock.now)
    condition = threading.Condition()
    watch.add(condition)
    woken = threading.Event()

    def wait() -> None:
        with condition:
            condition.wait()
        woken.set()

    threading.Thread(target=wait, daemon=True).start()
    time.sleep(SET_BACK_AT_S)
    clock.offset += 60.0
    assert not watch.check()
    clock.offset -= 0.2
    assert not watch.check()
    assert not woken.wait(SET_BACK_AT_S)
    clock.offset -= 5.0
    assert watch.check()
    assert woken.wait(SLACK_S)
    assert not watch.check()
