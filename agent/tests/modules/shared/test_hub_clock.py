"""The hub's time on this machine: the welcome's offset, a set clock counted.

What these pin: the hub's time is this machine's clock plus the offset the
last welcome gave, and zero offset for a welcome naming none; a setting of
this machine's clock between two readings, told from the monotonic clock,
counts a jump and leaves the offset, and a difference under the jump counts
none; a token check after a setting waits for the next welcome and reads the
hub's time by its offset, and at most the settle time without one; a
welcome's ``time`` is read only as a positive number; and the process has
one hub clock.
"""

import threading
import time

import pytest

from neutrino_agent.constants import AGENT_HUB_CLOCK_JUMP_S
from neutrino_agent.modules.shared.hub_clock import (
    HubClock,
    hub_clock,
    hub_time,
    welcome_time,
)

HUB_NOW = 1_800_000_000.0
# How far behind the hub's clock nmxwin's was.
BEHIND_S = 13 * 3600.0


class Clocks:
    """This machine's clock and the monotonic clock, moved by hand."""

    def __init__(self, machine_now: float):
        self.machine_now = machine_now
        self.monotonic_now = 1000.0

    def machine(self) -> float:
        return self.machine_now

    def monotonic(self) -> float:
        return self.monotonic_now

    def run(self, seconds: float) -> None:
        """Both clocks move on together."""
        self.machine_now += seconds
        self.monotonic_now += seconds

    def set(self, seconds: float) -> None:
        """This machine's clock is set; the monotonic clock does not move."""
        self.machine_now += seconds


def clock_on(clocks: Clocks, settle_s: float = 5.0) -> HubClock:
    return HubClock(clock=clocks.machine, monotonic=clocks.monotonic, settle_s=settle_s)


def test_the_hubs_time_is_this_machines_clock_plus_the_welcomes_offset():
    clocks = Clocks(HUB_NOW - BEHIND_S)
    clock = clock_on(clocks)

    clock.take(HUB_NOW)
    clocks.run(30)

    assert clock.offset == BEHIND_S
    assert clock.now() == HUB_NOW + 30


def test_a_welcome_naming_no_time_leaves_this_machine_on_its_own_clock():
    clocks = Clocks(HUB_NOW - BEHIND_S)
    clock = clock_on(clocks)
    clock.take(HUB_NOW)

    clock.take(None)

    assert clock.offset == 0.0
    assert clock.now() == HUB_NOW - BEHIND_S


@pytest.mark.parametrize("step_s", [BEHIND_S, -BEHIND_S])
def test_a_clock_set_either_way_counts_a_jump_and_leaves_the_offset(step_s):
    clocks = Clocks(HUB_NOW - BEHIND_S)
    clock = clock_on(clocks)
    clock.take(HUB_NOW)
    clocks.run(5)
    assert clock.now() == HUB_NOW + 5
    assert clock.jumps == 0

    clocks.set(step_s)
    clocks.run(5)

    assert clock.now() == HUB_NOW + 10 + step_s
    assert clock.jumps == 1
    assert clock.offset == BEHIND_S
    clocks.run(5)
    clock.now()
    assert clock.jumps == 1


def test_a_difference_under_the_jump_counts_none():
    clocks = Clocks(HUB_NOW)
    clock = clock_on(clocks)
    clock.take(HUB_NOW)
    clocks.run(5)

    clocks.set(AGENT_HUB_CLOCK_JUMP_S / 2)

    assert clock.now() == HUB_NOW + 5 + AGENT_HUB_CLOCK_JUMP_S / 2
    assert clock.jumps == 0
    assert clock.settled_now() == HUB_NOW + 5 + AGENT_HUB_CLOCK_JUMP_S / 2


@pytest.mark.parametrize("step_s", [BEHIND_S, -BEHIND_S])
def test_a_check_after_a_setting_waits_for_the_next_welcome(step_s):
    """The next welcome's time gives the offset: here a hub on another
    machine, whose clock was not set."""
    clocks = Clocks(HUB_NOW)
    clock = clock_on(clocks)
    clock.take(HUB_NOW)
    clocks.set(step_s)
    clock.now()

    def welcome():
        time.sleep(0.2)
        clock.take(HUB_NOW)

    threading.Thread(target=welcome).start()
    read = clock.settled_now()

    assert read == HUB_NOW
    assert clock.offset == -step_s
    assert clock.settled_now() == HUB_NOW


def test_a_check_with_no_welcome_after_a_setting_waits_at_most_the_settle_time():
    clocks = Clocks(HUB_NOW)
    clock = clock_on(clocks, settle_s=0.2)
    clock.take(HUB_NOW)
    clocks.set(BEHIND_S)
    clock.now()

    started = time.monotonic()
    read = clock.settled_now()

    assert 0.15 < time.monotonic() - started < 3.0
    assert read == HUB_NOW + BEHIND_S


@pytest.mark.parametrize(
    "welcome, read",
    [
        ({"time": 1_800_000_000}, 1_800_000_000.0),
        ({"time": 1_800_000_000.25}, 1_800_000_000.25),
        ({}, None),
        ({"time": None}, None),
        ({"time": True}, None),
        ({"time": "1800000000"}, None),
        ({"time": 0}, None),
        ({"time": -5}, None),
        ({"time": float("inf")}, None),
        ({"time": float("nan")}, None),
    ],
)
def test_a_welcomes_time_is_read_only_as_a_positive_number(welcome, read):
    assert welcome_time(welcome) == read


def test_the_process_has_one_hub_clock_at_offset_zero_before_a_welcome():
    assert hub_clock() is hub_clock()
    assert hub_clock().offset == 0.0
    assert abs(hub_time() - time.time()) < 1.0
