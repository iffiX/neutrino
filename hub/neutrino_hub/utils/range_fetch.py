"""One slow download over several connections, each serving a range.

The connections are spread over the network addresses of one source's server
and stay open from one range to the next. A range that breaks goes on from
its byte on another connection. A connection far under the usual speed is
closed, and its range goes on the same way. Connections are added while they
raise the total speed, and one with no range left takes half of the range
that needs the longest.

Not pure: opens network connections and writes the partial.
"""

import collections
import contextlib
import http.client
import socket
import threading
import time
import urllib.error
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass

from neutrino_hub.exceptions import DownloadTooLargeError
from neutrino_hub.utils.constants import (
    UTILS_FETCH_CHUNK_BYTES,
    UTILS_FETCH_CONNECT_S,
    UTILS_FETCH_CONNECTIONS_MAX,
    UTILS_FETCH_CONNECTIONS_START,
    UTILS_FETCH_HEADERS,
    UTILS_FETCH_LOOK_IDLE_S,
    UTILS_FETCH_LOOK_S,
    UTILS_FETCH_RAMP_FACTOR,
    UTILS_FETCH_RAMP_HOLD_S,
    UTILS_FETCH_RAMP_S,
    UTILS_FETCH_RAMP_WINDOW_S,
    UTILS_FETCH_RANGE_MAX_BYTES,
    UTILS_FETCH_RANGE_MIN_BYTES,
    UTILS_FETCH_RANGE_S,
    UTILS_FETCH_REFUSALS_MAX,
    UTILS_FETCH_REFUSED_S,
    UTILS_FETCH_RETRY_MAX_S,
    UTILS_FETCH_SLOW_SHARE,
    UTILS_FETCH_SPEED_WINDOW_S,
    UTILS_FETCH_SPLIT_MIN_BYTES,
    UTILS_FETCH_STALL_S,
    UTILS_FETCH_TICK_S,
)
from neutrino_hub.utils.download_route import REDIRECT_STATUSES, DownloadRoute
from neutrino_hub.utils.partial_file import PartialFile

# The statuses of an address whose signature ran out.
STALE_STATUSES = (401, 403, *REDIRECT_STATUSES)
# The pause before a broken connection opens again, doubled each time.
RETRY_FIRST_S = 0.1


@dataclass
class _Range:
    """A range a connection serves: its next byte and its end, not included."""

    position: int
    end: int

    @property
    def left(self) -> int:
        """How many bytes it lacks."""
        return self.end - self.position


@dataclass(eq=False)
class _Address:
    """What one network address did so far."""

    address: str
    active: int = 0
    # Failures since its last answer.
    failures: int = 0


@dataclass(eq=False)
class _Line:
    """One connection with the thread that reads it."""

    connection: "http.client.HTTPConnection | None" = None
    link: str = ""
    address: "_Address | None" = None
    range: "_Range | None" = None
    # Whether it waits for a range.
    is_idle: bool = False
    # Whether an answer is being read.
    is_receiving: bool = False
    is_closed: bool = False
    has_answered: bool = False
    failures: int = 0
    received: int = 0
    looked_at: float = 0.0
    looked_received: int = 0


class RangeFetch:
    """Fetches what a partial lacks from one source over several connections."""

    def __init__(
        self,
        *,
        route: DownloadRoute,
        partial: PartialFile,
        limit: int,
        speed: float = 0.0,
        clock: Callable[[], float] = time.monotonic,
        connections_start: int = UTILS_FETCH_CONNECTIONS_START,
        connections_max: int = UTILS_FETCH_CONNECTIONS_MAX,
        stall_s: float = UTILS_FETCH_STALL_S,
        speed_window_s: float = UTILS_FETCH_SPEED_WINDOW_S,
    ):
        """
        Args:
            route: The ways to the source's bytes.
            partial: The file the ranges are written into.
            limit: The largest file taken, in bytes.
            speed: Bytes per second one connection measured, which sizes the
                first ranges; 0 when none did.
            clock: Monotonic seconds; injected by tests.
            connections_start: How many connections open at first.
            connections_max: The most connections open at once.
            stall_s: How long the source may send no byte before it fails.
            speed_window_s: The span the total speed is taken over.
        """
        self._route = route
        self._partial = partial
        self._limit = limit
        self._clock = clock
        self._max = connections_max
        self._target = connections_start
        self._stall_s = stall_s
        self._speed_window_s = speed_window_s
        # The usual speed of one connection, in bytes per second.
        self._usual_speed = speed
        # Guards everything below and the partial. Idle connections wait on it.
        self._changed = threading.Condition()
        self._queue: list = []
        self._lines: list = []
        # Each network address of the server, by address.
        self._addresses: dict = {}
        self._received = 0
        self._received_at = 0.0
        # The total received at each tick, the oldest first.
        self._samples: collections.deque = collections.deque()
        # The range asked for before the size is known.
        self._opening = (0, 0)
        # Refused requests, and the last error, since the last byte.
        self._refusals = 0
        self._last_error: "BaseException | None" = None
        self._fatal: "BaseException | None" = None
        self._is_stopped = False
        self._looked_at = 0.0
        self._ramp_at = 0.0
        # The target and the total speed before the running ramp.
        self._before_ramp: tuple = (connections_start, 0.0)

    @property
    def connections(self) -> int:
        """How many connections are open or opening."""
        return len(self._lines)

    def speed(self, window_s: "float | None" = None) -> float:
        """The total speed.

        Args:
            window_s: The span it is taken over; None is the fetch's own.

        Returns:
            Bytes per second.
        """
        if len(self._samples) < 2:
            return 0.0
        window_s = self._speed_window_s if window_s is None else window_s
        last_at, last = self._samples[-1]
        first_at, first = self._samples[0]
        for at, received in self._samples:
            if last_at - at < window_s:
                break
            first_at, first = at, received
        return (last - first) / max(last_at - first_at, UTILS_FETCH_TICK_S)

    def run(self, *, on_tick: "Callable[[RangeFetch], bool]") -> "BaseException | None":
        """Fetch until the partial is complete, the source fails or the caller stops it.

        Args:
            on_tick: Called with this fetch several times a second; True
                stops it.

        Returns:
            None when the partial is complete or the caller stopped it, else
            the error the source failed with: a ``TimeoutError`` when it sent
            no byte in time, an ``HTTPError`` when it refused.

        Raises:
            DownloadTooLargeError: When the source names a size past the limit.
            OSError: When the partial cannot be written.
        """
        now = self._clock()
        self._received_at = self._looked_at = now
        self._ramp_at = now + UTILS_FETCH_RAMP_S
        self._samples.append((now, 0))
        self._queue = self._partial.gaps()
        if not self._partial.size:
            start = self._partial.offset
            self._opening = (start, start + UTILS_FETCH_RANGE_MIN_BYTES)
            self._queue = [self._opening]
        try:
            while True:
                with self._changed:
                    if self._fatal is not None:
                        raise self._fatal
                    if self._partial.is_complete:
                        return None
                    failure = self._failure()
                    if failure is not None:
                        return failure
                    self._tend()
                if on_tick(self):
                    return None
                time.sleep(UTILS_FETCH_TICK_S)
        finally:
            self._stop()

    # --- the coordinator, called with the lock held ---

    def _tend(self) -> None:
        """Note the speed, close slow connections, and open the ones wanted."""
        now = self._clock()
        self._samples.append((now, self._received))
        while (
            len(self._samples) > 2 and now - self._samples[1][0] >= self._speed_window_s
        ):
            self._samples.popleft()
        has_idle = any(line.is_idle for line in self._lines)
        look_s = UTILS_FETCH_LOOK_IDLE_S if has_idle else UTILS_FETCH_LOOK_S
        if now - self._looked_at >= look_s:
            self._looked_at = now
            self._close_slow(now, has_idle)
        if now >= self._ramp_at:
            self._ramp(now)
        while len(self._lines) < self._target and self._has_work():
            line = _Line(looked_at=now)
            self._lines.append(line)
            threading.Thread(target=self._serve, args=(line,), daemon=True).start()

    def _failure(self) -> "BaseException | None":
        """The error the source failed with, None while it has not."""
        now = self._clock()
        silent_s = now - self._received_at
        if self._refusals >= UTILS_FETCH_REFUSALS_MAX and (
            silent_s >= UTILS_FETCH_REFUSED_S
        ):
            return self._last_error
        if silent_s < self._stall_s or self._route.is_asking:
            return None
        return self._last_error or TimeoutError(f"no byte in {self._stall_s:.0f} s")

    def _ramp(self, now: float) -> None:
        """Open more connections while the last ones raised the total speed."""
        speed = self.speed(UTILS_FETCH_RAMP_WINDOW_S)
        before, speed_before = self._before_ramp
        if speed < speed_before * UTILS_FETCH_RAMP_FACTOR:
            self._target = before
            self._before_ramp = (before, 0.0)
            self._ramp_at = now + UTILS_FETCH_RAMP_HOLD_S
            return
        self._before_ramp = (self._target, speed)
        self._ramp_at = now + UTILS_FETCH_RAMP_S
        if self._target >= self._max:
            self._before_ramp = (self._target, 0.0)
        self._target = min(self._target * 2, self._max)

    def _close_slow(self, now: float, has_idle: bool) -> None:
        """Close each connection far under the usual speed; its range goes on."""
        speeds = {}
        for line in self._lines:
            span = now - line.looked_at
            if line.is_receiving and span >= UTILS_FETCH_LOOK_IDLE_S:
                speeds[line] = (line.received - line.looked_received) / span
            line.looked_at, line.looked_received = now, line.received
        if not speeds:
            return
        mean = sum(speeds.values()) / len(speeds)
        # Near the end the few connections left say little about the usual.
        self._usual_speed = max(mean, self._usual_speed) if has_idle else mean
        if len(speeds) < 2 and not has_idle:
            return
        for line, speed in speeds.items():
            if speed < self._usual_speed * UTILS_FETCH_SLOW_SHARE:
                if line.address is not None:
                    line.address.failures += 1
                self._close(line)

    def _close(self, line: _Line) -> None:
        """End a connection from outside its thread."""
        line.is_closed = True
        sock = getattr(line.connection, "stream_sock", None)
        if sock is not None:
            # The plain socket's shutdown leaves the TLS object to its reader.
            with contextlib.suppress(OSError):
                socket.socket.shutdown(sock, socket.SHUT_RDWR)

    def _stop(self) -> None:
        """End every connection; nothing is written after it returns."""
        with self._changed:
            self._is_stopped = True
            for line in self._lines:
                self._close(line)
            self._changed.notify_all()

    # --- the ranges, called with the lock held ---

    def _has_work(self) -> bool:
        """Whether a connection more would find a range."""
        return bool(self._queue) or self._longest() is not None

    def _next_range(self) -> "_Range | None":
        """The next range to serve: the first one waiting, or half of the
        range that needs the longest."""
        if self._queue:
            start, end = self._queue.pop(0)
            cut = min(end, start + self._range_bytes())
            if cut < end:
                self._queue.insert(0, (cut, end))
            return _Range(start, cut)
        slowest = self._longest()
        if slowest is None:
            return None
        middle = slowest.position + slowest.left // 2
        taken = _Range(middle, slowest.end)
        slowest.end = middle
        return taken

    def _longest(self) -> "_Range | None":
        """The running range with the most bytes left, None when no range is
        worth splitting."""
        running = [line.range for line in self._lines if line.range is not None]
        longest = max(running, key=_left_of, default=None)
        if longest is None or longest.left < 2 * UTILS_FETCH_SPLIT_MIN_BYTES:
            return None
        return longest

    def _range_bytes(self) -> int:
        """How large the next range is: some seconds of the usual speed, and no
        more than one connection's share of what is left."""
        left = self._partial.size - self._partial.held
        wanted = min(self._usual_speed * UTILS_FETCH_RANGE_S, left / self._target)
        return int(
            min(
                max(wanted, UTILS_FETCH_RANGE_MIN_BYTES),
                UTILS_FETCH_RANGE_MAX_BYTES,
            )
        )

    def _pick_address(self) -> _Address:
        """The address with the fewest connections, each failure since its last
        answer counting for two."""
        for address in self._route.addresses():
            self._addresses.setdefault(address, _Address(address))
        return min(self._addresses.values(), key=_load_of)

    # --- one connection, on its own thread ---

    def _serve(self, line: _Line) -> None:
        """Serve ranges until none is left or the connection is one too many."""
        while True:
            with self._changed:
                self._put_back(line)
                while True:
                    if self._is_stopped or len(self._lines) > self._target:
                        self._lines.remove(line)
                        self._disconnect(line)
                        self._changed.notify_all()
                        return
                    line.range = self._next_range()
                    if line.range is not None:
                        break
                    line.is_idle = True
                    self._changed.wait()
                    line.is_idle = False
            try:
                self._receive(line, line.range)
            except (OSError, http.client.HTTPException, ValueError) as error:
                self._note_break(line, error)

    def _put_back(self, line: _Line) -> None:
        """Queue what a broken range lacks, before every other range."""
        broken, line.range = line.range, None
        if broken is not None and broken.left > 0:
            self._queue.insert(0, (broken.position, broken.end))
            self._changed.notify_all()

    def _receive(self, line: _Line, wanted: _Range) -> None:
        """Ask for one range and write its bytes in place.

        Raises:
            DownloadTooLargeError: When the answer names a size past the limit.
            OSError: When the connection fails, the server refuses, the
                answer ends early, or the partial cannot be written.
            ValueError: When the socket was closed under the read.
        """
        link = self._route.link()
        is_open = line.connection is not None and line.connection.sock is not None
        if not is_open or line.link != link:
            self._connect(line, link)
        connection = line.connection
        parts = urllib.parse.urlsplit(link)
        path = urllib.parse.urlunsplit(("", "", parts.path or "/", parts.query, ""))
        headers = dict(UTILS_FETCH_HEADERS)
        headers["Range"] = f"bytes={wanted.position}-{wanted.end - 1}"
        connection.stream_sock.settimeout(UTILS_FETCH_CONNECT_S)
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        self._check(line, link, response, wanted)
        connection.stream_sock.settimeout(self._stall_s)
        try:
            while wanted.left > 0:
                chunk = response.read1(UTILS_FETCH_CHUNK_BYTES)
                if not chunk:
                    raise ConnectionError(
                        f"the transfer broke off at {wanted.position} of a range "
                        f"to {wanted.end}"
                    )
                with self._changed:
                    if self._is_stopped or line.is_closed:
                        raise ConnectionError("the connection was closed")
                    self._take(line, wanted, chunk)
        finally:
            line.is_receiving = False
        # A range another connection took half of leaves bytes unread.
        if response.length != 0 or response.read(1):
            with self._changed:
                self._disconnect(line)

    def _take(self, line: _Line, wanted: _Range, chunk: bytes) -> None:
        """Write one chunk of a range, and count it."""
        chunk = chunk[: wanted.left]
        try:
            self._partial.write(wanted.position, chunk)
        except OSError as error:
            self._fatal = error
            raise
        wanted.position += len(chunk)
        line.received += len(chunk)
        self._received += len(chunk)
        self._received_at = self._clock()
        self._last_error = None
        line.failures = 0

    def _connect(self, line: _Line, link: str) -> None:
        """Open a connection to the address with the most room."""
        with self._changed:
            self._disconnect(line)
            line.address = self._pick_address()
            line.address.active += 1
            line.is_closed = line.has_answered = False
            line.link = link
            address = line.address.address
        connection = self._route.connection(link, address)
        connection.connect()
        with self._changed:
            if self._is_stopped:
                connection.close()
                raise ConnectionError("the fetch ended")
            line.connection = connection

    def _check(self, line: _Line, link: str, response, wanted: _Range) -> None:
        """Take an answer's status, range and size.

        Raises:
            DownloadTooLargeError: When it names a size past the limit.
            OSError: For any answer but the range asked for, or when the disk
                has no room for the file.
        """
        if response.status in STALE_STATUSES and self._route.drop_link(link):
            self._refuse(link, response.status, is_counted=True)
        if response.status != 206:
            self._refuse(
                link, response.status, is_counted=response.status not in STALE_STATUSES
            )
        start, size = _named_range(response)
        with self._changed:
            if start != wanted.position or not size:
                raise ConnectionError(f"another range came for {wanted.position}")
            if not self._partial.size:
                self._take_size(size)
            elif size != self._partial.size:
                self._refusals += 1
                raise ConnectionError(f"the file is named {size} bytes long")
            self._refusals = 0
            line.address.failures = 0
            line.is_receiving = line.has_answered = True
            line.looked_at, line.looked_received = self._clock(), line.received

    def _take_size(self, size: int) -> None:
        """Take the size the first answer named, and queue the other ranges.

        Raises:
            DownloadTooLargeError: When the size is past the limit.
            OSError: When the disk has no room for the file.
        """
        try:
            if size > self._limit:
                raise DownloadTooLargeError(self._limit)
            self._partial.set_size(size)
        except (DownloadTooLargeError, OSError) as error:
            self._fatal = error
            raise
        for line in self._lines:
            if line.range is not None:
                line.range.end = min(line.range.end, max(size, line.range.position))
        asked_start, asked_end = self._opening
        self._queue = [
            (start, min(end, size)) for start, end in self._queue if start < size
        ]
        for start, end in self._partial.gaps():
            if start < asked_start:
                self._queue.append((start, min(end, asked_start)))
            if end > asked_end:
                self._queue.append((max(start, asked_end), end))
        self._changed.notify_all()

    def _refuse(self, link: str, status: int, *, is_counted: bool) -> None:
        """Count a refusal and raise it.

        Raises:
            urllib.error.HTTPError: Always.
        """
        with self._changed:
            self._refusals += is_counted
        raise urllib.error.HTTPError(
            link, status, http.client.responses.get(status, ""), None, None
        )

    def _note_break(self, line: _Line, error: BaseException) -> None:
        """Count a broken connection, close it, and wait before the next one."""
        with self._changed:
            is_own = not (line.is_closed or self._is_stopped)
            if is_own:
                self._last_error = error
                line.failures += 1
                # A server may close a connection kept from the range before.
                if line.address is not None and not line.has_answered:
                    line.address.failures += 1
            self._put_back(line)
            self._disconnect(line)
            pause_s = RETRY_FIRST_S * 2 ** min(line.failures, 10) if is_own else 0.0
        time.sleep(min(pause_s, UTILS_FETCH_RETRY_MAX_S))

    def _disconnect(self, line: _Line) -> None:
        """Close a connection from its own thread, with the lock held."""
        line.is_receiving = False
        if line.address is not None:
            line.address.active -= 1
            line.address = None
        if line.connection is not None:
            line.connection.close()
            line.connection = None


def _left_of(wanted: _Range) -> int:
    """How many bytes a range lacks, for picking the longest."""
    return wanted.left


def _load_of(address: _Address) -> int:
    """How busy or broken an address is, for picking the best."""
    return address.active + 2 * address.failures


def _named_range(response) -> tuple:
    """The first offset and the whole size a 206 answer names, ``(-1, 0)`` for
    an answer that names none."""
    unit, _, span = str(response.headers.get("Content-Range", "") or "").partition(" ")
    place, _, total = span.partition("/")
    start = place.partition("-")[0]
    if unit != "bytes" or not start.isdigit() or not total.isdigit():
        return -1, 0
    return int(start), int(total)
