"""The hub's making of a chosen version's made files ahead of the machine's install.

What these pin: each unmade file of the version is made, with its lines in
the log when the machine has no session, and the agents are then handed
their states; a version being made is not made twice at once; a failed make
hands no state and is not asked again until the wait is over; a task's lines
end with the failure's code and a failed exit.
"""

import asyncio
import queue

import pytest

from neutrino_hub.exceptions import AgentArtifactFetchError, TaskExitStatusError
from neutrino_hub.web import module_making
from neutrino_hub.web.constants import WEB_MODULE_MAKE_RETRY_S
from neutrino_hub.web.module_making import ModuleMaking

PLATFORM = {"os": "linux", "family": "debian", "arch": "amd64"}


class Cache:
    """The module cache: each make recorded, the first ``failures`` refused."""

    def __init__(self, failures=0):
        self.made: list = []
        self.failures = failures

    def make(self, *, module, artifact, platform, version, on_progress):
        self.made.append((module, artifact, version))
        on_progress(f"hub: making {artifact}")
        if self.failures:
            self.failures -= 1
            raise AgentArtifactFetchError("module_make_failed", file="f", detail="d")
        return "git-tree:" + "1" * 40


class Sessions:
    def get(self, key):
        return None


class Runtime:
    def __init__(self, cache):
        self.agent_modules = cache
        self.agent_sessions = Sessions()


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def making(cache, clock=None, start=None):
    pushed: list = []
    held = ModuleMaking(
        runtime=Runtime(cache),
        clock=clock or Clock(),
        start=start or (lambda run: run()),
        push=lambda: pushed.append(True),
    )
    return held, pushed


def test_each_unmade_file_is_made_then_the_agents_get_their_states():
    cache = Cache()
    held, pushed = making(cache)

    held.ask("one", PLATFORM, "openidea", "0.1.70", ["server", "frontend"])

    assert cache.made == [
        ("openidea", "server", "0.1.70"),
        ("openidea", "frontend", "0.1.70"),
    ]
    assert pushed == [True]


def test_a_version_being_made_is_not_made_twice_at_once():
    started: list = []
    held, _ = making(Cache(), start=started.append)

    held.ask("one", PLATFORM, "openidea", "0.1.70", ["server"])
    held.ask("two", PLATFORM, "openidea", "0.1.70", ["server"])

    assert len(started) == 1


def test_a_failed_make_waits_before_it_is_asked_again():
    cache = Cache(failures=1)
    clock = Clock()
    held, pushed = making(cache, clock=clock)

    held.ask("one", PLATFORM, "openidea", "0.1.70", ["server"])
    held.ask("one", PLATFORM, "openidea", "0.1.70", ["server"])
    clock.now += WEB_MODULE_MAKE_RETRY_S
    held.ask("one", PLATFORM, "openidea", "0.1.70", ["server"])

    assert len(cache.made) == 2
    assert pushed == [True]


class BrokenCache(Cache):
    """A cache whose make fails with no fetch error of its own."""

    def make(self, *, module, artifact, platform, version, on_progress):
        self.made.append((module, artifact, version))
        raise RuntimeError("unexpected")


def test_an_unexpected_failure_ends_the_lines_and_lets_the_version_go(
    monkeypatch,
):
    lines: queue.Queue = queue.Queue()
    monkeypatch.setattr(ModuleMaking, "_task_lines", lambda self, key, module: lines)
    cache = BrokenCache()
    clock = Clock()
    held, pushed = making(cache, clock=clock)

    with pytest.raises(RuntimeError):
        held.ask("one", PLATFORM, "openidea", "0.1.70", ["server"])
    clock.now += WEB_MODULE_MAKE_RETRY_S
    with pytest.raises(RuntimeError):
        held.ask("one", PLATFORM, "openidea", "0.1.70", ["server"])

    assert lines.get_nowait() is None
    assert len(cache.made) == 2
    assert pushed == []


def test_a_task_s_lines_end_with_the_failure_s_code():
    lines: queue.Queue = queue.Queue()
    for line in ("hub: making server", '{"code": "module_make_failed"}', None):
        lines.put(line)

    async def drain():
        seen = []
        with pytest.raises(TaskExitStatusError):
            async for chunk in module_making._task_source(lines):
                seen.append(chunk)
        return seen

    assert asyncio.run(drain()) == [
        "hub: making server\n",
        '{"code": "module_make_failed"}\n',
    ]
