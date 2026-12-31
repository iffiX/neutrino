"""The file a download arrives in, kept so a later start can go on with it.

A partial of a checked download is ``.partial_<digest>``, and beside it the
record ``.partial_<digest>.json`` names the file, its size and the ranges it
holds. Both have mode 0600 and are opened without following a link. The
record stays locked while a download writes the partial, so a second download
of the same digest writes a temporary file of its own.

Not pure: reads, writes and deletes files.
"""

import contextlib
import errno
import json
import os
import secrets
import shutil
import stat
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from neutrino_hub.platforms.detect import hub_platform
from neutrino_hub.utils.constants import (
    UTILS_PARTIAL_KEEP_S,
    UTILS_PARTIAL_PREFIX,
    UTILS_PARTIAL_RECORD_INTERVAL_S,
    UTILS_PARTIAL_RECORD_LIMIT_BYTES,
    UTILS_PARTIAL_RECORD_SUFFIX,
)

PARTIAL_MODE = 0o600
# A plain open follows no link at the name and stays out of child processes.
# Windows has no O_NOFOLLOW and opens as text without O_BINARY.
OPEN_FLAGS = (
    os.O_RDWR
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_CLOEXEC", 0)
    | getattr(os, "O_BINARY", 0)
)
# How often a record that another download deletes meanwhile is opened again.
OPEN_TRIES = 5


class PartialFile:
    """One file while it arrives, with the byte ranges it holds.

    Attributes:
        file: The name of the file it becomes.
        size: The whole file's size in bytes, 0 while no source named it.
        is_resumed: Whether it holds bytes of an earlier start.
    """

    def __init__(
        self,
        *,
        directory: Path,
        file: str,
        name: str = "",
        clock: Callable[[], float] = time.monotonic,
    ):
        """Open the partial of an earlier start, or a new one.

        Args:
            directory: Where it is kept, beside the file's own place.
            file: The name of the file it becomes.
            name: The digest it is kept under, in hex; empty makes a
                temporary file no later start goes on with.
            clock: Monotonic seconds, which pace the record's writes.

        Raises:
            OSError: When no file can be made in the directory.
        """
        self.file = file
        self.size = 0
        self.is_resumed = False
        self._directory = directory
        self._name = name
        self._clock = clock
        self._saved_at = clock()
        # The held ranges as [start, end), in order, none touching the next.
        self._ranges: list = []
        self._record = -1
        self._record_length = 0
        self._stream = None
        if name:
            drop_partials(directory, is_dropped=self._is_superseded)
            self._open_kept(name)
        if self._stream is None:
            handle, path = tempfile.mkstemp(prefix=UTILS_PARTIAL_PREFIX, dir=directory)
            self._path = Path(path)
            self._stream = os.fdopen(handle, "r+b", buffering=0)

    @property
    def path(self) -> Path:
        """Where the partial is."""
        return self._path

    @property
    def held(self) -> int:
        """How many of the file's bytes it holds."""
        return sum(end - start for start, end in self._ranges)

    @property
    def offset(self) -> int:
        """The first byte it lacks."""
        return self._ranges[0][1] if self._ranges and self._ranges[0][0] == 0 else 0

    @property
    def is_complete(self) -> bool:
        """Whether it holds every byte of a file whose size is known."""
        return self.size > 0 and self.offset >= self.size

    def gaps(self) -> list:
        """The ranges it lacks.

        Returns:
            Each as ``(start, end)`` in order, the end not included; the last
            ends at 0 while the size is unknown.
        """
        found = []
        position = 0
        for start, end in self._ranges:
            if start > position:
                found.append((position, start))
            position = end
        if not self.size:
            found.append((position, 0))
        elif position < self.size:
            found.append((position, self.size))
        return found

    def set_size(self, size: int) -> None:
        """Take the size a source named, and check the disk has the room.

        A size other than the one the held bytes belong to empties the
        partial.

        Args:
            size: The whole file's size in bytes.

        Raises:
            OSError: ``ENOSPC`` when the disk has no room for what is left.
        """
        if size == self.size:
            return
        if self.size or (self._ranges and self._ranges[-1][1] > size):
            self.clear()
        self.size = size
        self.check_room()

    def check_room(self) -> None:
        """Check that the disk has room for the bytes not held.

        Raises:
            OSError: ``ENOSPC`` when it has not.
        """
        free = shutil.disk_usage(self._directory).free
        if free < self.size - self.held:
            raise OSError(
                errno.ENOSPC,
                f"{self.file} needs {self.size - self.held} bytes, {free} are free",
                str(self._directory),
            )

    def write(self, start: int, data: bytes) -> None:
        """Write bytes in place.

        Args:
            start: The offset of the first one.
            data: The bytes.

        Raises:
            OSError: When they cannot be written.
        """
        self._stream.seek(start)
        left = memoryview(data)
        while left:
            left = left[self._stream.write(left) :]
        self._hold(start, start + len(data))
        if self._clock() - self._saved_at >= UTILS_PARTIAL_RECORD_INTERVAL_S:
            self._save()

    def read_chunks(self, chunk_bytes: int):
        """Read the file from its start.

        Args:
            chunk_bytes: The most bytes read at once.

        Yields:
            Its bytes, in order.

        Raises:
            OSError: When it cannot be read.
        """
        self._stream.seek(0)
        while chunk := self._stream.read(chunk_bytes):
            yield chunk

    def clear(self) -> None:
        """Drop every byte and the size.

        Raises:
            OSError: When the file cannot be emptied.
        """
        self._ranges = []
        self.size = 0
        self.is_resumed = False
        self._stream.truncate(0)
        self._save()

    def finish(self) -> Path:
        """Give the finished file a name no other download opens.

        Returns:
            The file, closed, in the same directory. Its record is gone.

        Raises:
            OSError: When it cannot be renamed.
        """
        self._stream.truncate(self.size)
        self._save()
        self._stream.close()
        if self._record < 0:
            return self._path
        finished = self._directory / f"{UTILS_PARTIAL_PREFIX}{secrets.token_hex(8)}"
        try:
            os.replace(self._path, finished)
        except OSError:
            with contextlib.suppress(OSError):
                os.unlink(self._path)
            raise
        finally:
            self._drop_record()
        return finished

    def close(self, *, is_kept: bool) -> None:
        """Close the partial of a download that did not finish.

        Args:
            is_kept: Whether a later start goes on with it. One that holds
                nothing, or has no record, is deleted either way.
        """
        if self._stream.closed:
            return
        is_left = is_kept and self._record >= 0 and bool(self._ranges)
        if is_left:
            self._save()
        self._stream.close()
        if is_left:
            os.close(self._record)
            self._record = -1
            return
        with contextlib.suppress(OSError):
            os.unlink(self._path)
        self._drop_record()

    def _is_superseded(self, name: str, file: str) -> bool:
        """Whether a partial is of the same file at another digest."""
        return file == self.file and name != self._name

    def _open_kept(self, name: str) -> None:
        """Lock the record of one digest and open its partial; leaves both
        closed when another download has them."""
        self._path = self._directory / f"{UTILS_PARTIAL_PREFIX}{name}"
        self._record_path = Path(f"{self._path}{UTILS_PARTIAL_RECORD_SUFFIX}")
        for _ in range(OPEN_TRIES):
            descriptor = _open_own(self._record_path)
            if not hub_platform().try_lock(descriptor):
                os.close(descriptor)
                return
            if _is_at(descriptor, self._record_path):
                break
            # The download before deleted the record after this open.
            os.close(descriptor)
        else:
            return
        self._record = descriptor
        saved = _read_record(descriptor)
        self._record_length = os.fstat(descriptor).st_size
        self._stream = os.fdopen(_open_own(self._path), "r+b", buffering=0)
        length = os.fstat(self._stream.fileno()).st_size
        ranges = _ranges_of(saved, length)
        if not ranges:
            self._stream.truncate(0)
            return
        self.size = saved["size"]
        self._ranges = ranges
        self.is_resumed = True

    def _hold(self, start: int, end: int) -> None:
        """Add one range to the held ones, joined with those it touches."""
        kept = []
        for held in self._ranges:
            if held[1] < start or held[0] > end:
                kept.append(held)
            else:
                start, end = min(start, held[0]), max(end, held[1])
        kept.append((start, end))
        self._ranges = sorted(kept)

    def _save(self) -> None:
        """Write the record in place, padded over the longer one before it."""
        self._saved_at = self._clock()
        if self._record < 0:
            return
        text = json.dumps(
            {"file": self.file, "size": self.size, "ranges": self._ranges}
        ).encode("utf-8")
        data = text.ljust(self._record_length)
        self._record_length = len(data)
        os.lseek(self._record, 0, os.SEEK_SET)
        os.write(self._record, data)

    def _drop_record(self) -> None:
        """Delete the record, then unlock it; Windows deletes no open file."""
        if self._record < 0:
            return
        descriptor, self._record = self._record, -1
        with contextlib.suppress(OSError):
            os.unlink(self._record_path)
        os.close(descriptor)
        with contextlib.suppress(OSError):
            if os.name == "nt":
                os.unlink(self._record_path)


def drop_partials(
    directory: Path,
    *,
    is_dropped: "Callable[[str, str], bool] | None" = None,
    keep_s: float = UTILS_PARTIAL_KEEP_S,
) -> None:
    """Delete the partials nothing goes on with; one a download writes stays.

    Args:
        directory: Where they are.
        is_dropped: Called with a partial's digest in hex and the name of the
            file it becomes; True deletes it whatever its age.
        keep_s: The age in seconds past which any partial is deleted.
    """
    try:
        names = [
            name
            for name in os.listdir(directory)
            if name.startswith(UTILS_PARTIAL_PREFIX)
        ]
    except OSError:
        return
    records = {name for name in names if name.endswith(UTILS_PARTIAL_RECORD_SUFFIX)}
    for name in names:
        path = Path(directory) / name
        if name in records:
            _drop_kept(path, is_dropped, keep_s)
        elif name + UTILS_PARTIAL_RECORD_SUFFIX not in records:
            with contextlib.suppress(OSError):
                if _age_s(os.lstat(path)) > keep_s:
                    os.unlink(path)


def partial_bytes(directory: Path) -> int:
    """The disk space the partials of one directory take.

    Args:
        directory: Where they are.

    Returns:
        Bytes; 0 for a directory that cannot be read.
    """
    total = 0
    with contextlib.suppress(OSError):
        for entry in os.scandir(directory):
            if entry.name.startswith(UTILS_PARTIAL_PREFIX):
                found = entry.stat(follow_symlinks=False)
                # Windows names no blocks.
                blocks = getattr(found, "st_blocks", None)
                total += found.st_size if blocks is None else blocks * 512
    return total


def _drop_kept(record_path: Path, is_dropped, keep_s: float) -> None:
    """Delete one recorded partial when it is old or no longer wanted."""
    try:
        descriptor = os.open(record_path, OPEN_FLAGS)
    except OSError:
        # A link or a folder at the name is no record of a download.
        with contextlib.suppress(OSError):
            os.unlink(record_path)
        return
    path = Path(str(record_path)[: -len(UTILS_PARTIAL_RECORD_SUFFIX)])
    is_deleted = False
    try:
        if hub_platform().try_lock(descriptor):
            saved = _read_record(descriptor)
            is_deleted = _age_s(os.fstat(descriptor)) > keep_s or (
                is_dropped is not None
                and is_dropped(
                    path.name[len(UTILS_PARTIAL_PREFIX) :], str(saved.get("file", ""))
                )
            )
            if is_deleted and os.name != "nt":
                with contextlib.suppress(OSError):
                    os.unlink(path)
                with contextlib.suppress(OSError):
                    os.unlink(record_path)
    finally:
        os.close(descriptor)
    if is_deleted and os.name == "nt":
        for item in (path, record_path):
            with contextlib.suppress(OSError):
                os.unlink(item)


def _open_own(path: Path) -> int:
    """Open a file this process owns, or make it; anything else at the name goes.

    Raises:
        OSError: When the name cannot be cleared or the file not made.
    """
    with contextlib.suppress(FileNotFoundError):
        if not _is_own(os.lstat(path)):
            os.unlink(path)
    descriptor = os.open(path, OPEN_FLAGS | os.O_CREAT, PARTIAL_MODE)
    if not _is_own(os.fstat(descriptor)):
        os.close(descriptor)
        raise PermissionError(errno.EPERM, "not a file of this hub", str(path))
    return descriptor


def _is_own(found: os.stat_result) -> bool:
    """Whether it is a plain file with one name, private to this account."""
    if not stat.S_ISREG(found.st_mode) or found.st_nlink > 1:
        return False
    if os.name == "nt":
        return True
    return found.st_uid == os.geteuid() and not found.st_mode & 0o077


def _is_at(descriptor: int, path: Path) -> bool:
    """Whether an open file is still the one its name leads to."""
    try:
        return os.path.samestat(os.fstat(descriptor), os.lstat(path))
    except OSError:
        return False


def _read_record(descriptor: int) -> dict:
    """What a record says, empty for one that is none."""
    os.lseek(descriptor, 0, os.SEEK_SET)
    try:
        saved = json.loads(os.read(descriptor, UTILS_PARTIAL_RECORD_LIMIT_BYTES))
    except (ValueError, OSError):
        return {}
    return saved if isinstance(saved, dict) else {}


def _ranges_of(saved: dict, length: int) -> list:
    """A record's ranges, empty when one is malformed or past the file's end."""
    size, ranges = saved.get("size"), saved.get("ranges")
    if type(size) is not int or size < 0 or not isinstance(ranges, list):
        return []
    found = []
    position = -1
    for item in ranges:
        if not isinstance(item, list) or len(item) != 2:
            return []
        start, end = item
        if type(start) is not int or type(end) is not int:
            return []
        if not position < start < end or end > length or (size and end > size):
            return []
        found.append((start, end))
        position = end
    return found


def _age_s(found: os.stat_result) -> float:
    """Seconds since a file was last written."""
    return time.time() - found.st_mtime
