"""Waits that count their time on the monotonic clock.

CPython ends a lock's timed wait at a time on the wall clock, so a wall clock
set back stretches it. Every condition here is registered with one
``WallClockWatch``, whose thread sleeps on the monotonic clock and wakes the
waiters when the wall clock went back; each then waits again for what is left
on the monotonic clock.
"""

import queue
import threading
import time
import weakref
from typing import Any, Callable

from neutrino_hub.utils.constants import (
    UTILS_WALL_CLOCK_BACK_MIN_S,
    UTILS_WALL_CLOCK_WATCH_S,
)


class WallClockWatch:
    """The thread that wakes registered conditions when the wall clock goes back."""

    def __init__(self, wall: Callable[[], float] = time.time) -> None:
        """Make a watch whose thread is not started yet.

        Args:
            wall: Reads the wall clock.
        """
        self._wall = wall
        self._lock = threading.Lock()
        self._conditions: "weakref.WeakSet[threading.Condition]" = weakref.WeakSet()
        self._offset = wall() - time.monotonic()
        self._thread: "threading.Thread | None" = None

    def add(self, condition: threading.Condition) -> None:
        """Wake a condition's waiters on every setting back from now on.

        Args:
            condition: The condition, held weakly.
        """
        with self._lock:
            self._conditions.add(condition)

    def start(self) -> None:
        """Start the thread unless it runs in this process."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._offset = self._wall() - time.monotonic()
            self._thread = threading.Thread(
                target=self._watch_forever, name="wall_clock_watch", daemon=True
            )
            self._thread.start()

    def check(self) -> bool:
        """Compare the two clocks once, waking every registered waiter on a setting back.

        Returns:
            True when the wall clock went back since the last check.
        """
        offset = self._wall() - time.monotonic()
        with self._lock:
            is_set_back = offset <= self._offset - UTILS_WALL_CLOCK_BACK_MIN_S
            self._offset = offset
            conditions = list(self._conditions) if is_set_back else []
        for condition in conditions:
            with condition:
                condition.notify_all()
        return is_set_back

    def _watch_forever(self) -> None:
        """Check the clocks every ``UTILS_WALL_CLOCK_WATCH_S``."""
        while True:
            time.sleep(UTILS_WALL_CLOCK_WATCH_S)
            self.check()


class MonotonicEvent:
    """A ``threading.Event`` whose timed wait runs on the monotonic clock."""

    def __init__(self) -> None:
        """Make an event that is not set."""
        self._condition = threading.Condition()
        self._is_set = False
        _WATCH.add(self._condition)

    def is_set(self) -> bool:
        """Whether the event is set.

        Returns:
            True once set and not cleared since.
        """
        return self._is_set

    def set(self) -> None:
        """Set the event and wake every waiter."""
        with self._condition:
            self._is_set = True
            self._condition.notify_all()

    def clear(self) -> None:
        """Clear the event."""
        with self._condition:
            self._is_set = False

    def wait(self, timeout: "float | None" = None) -> bool:
        """Wait until the event is set or ``timeout`` passed on the monotonic clock.

        Args:
            timeout: How long to wait in seconds; None waits until set.

        Returns:
            True when the event is set.
        """
        if timeout is not None:
            _WATCH.start()
        with self._condition:
            return self._condition.wait_for(self.is_set, timeout)


class MonotonicTimer(threading.Timer):
    """A ``threading.Timer`` whose interval runs on the monotonic clock."""

    def __init__(
        self,
        interval: float,
        function: Callable[..., Any],
        args: "tuple | None" = None,
        kwargs: "dict | None" = None,
    ) -> None:
        """Make a timer that is not started yet.

        Args:
            interval: Seconds from the start to the call.
            function: What is called.
            args: Its positional arguments.
            kwargs: Its keyword arguments.
        """
        super().__init__(interval, function, args=args, kwargs=kwargs)
        self.finished = MonotonicEvent()


class MonotonicQueue(queue.Queue):
    """A ``queue.Queue`` whose timed ``get`` runs on the monotonic clock."""

    def __init__(self, maxsize: int = 0) -> None:
        """Make an empty queue.

        Args:
            maxsize: The most items it holds; 0 holds any number.
        """
        super().__init__(maxsize)
        _WATCH.add(self.not_empty)

    def get(self, block: bool = True, timeout: "float | None" = None) -> Any:
        """Take the next item, waiting at most ``timeout`` on the monotonic clock.

        Args:
            block: Whether to wait for an item.
            timeout: How long to wait in seconds; None waits for one.

        Returns:
            The item.

        Raises:
            queue.Empty: When no item came in time.
        """
        if block and timeout is not None:
            _WATCH.start()
        return super().get(block, timeout)


# The one watch of this process.
_WATCH = WallClockWatch()
