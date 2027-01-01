"""The temporary file a download arrives in, with the byte ranges it holds.

Not pure: writes and deletes a file.
"""

import contextlib
import os
import tempfile
from pathlib import Path

PARTIAL_PREFIX = ".partial_"


class PartialFile:
    """One file while it arrives, its ranges written in any order.

    Attributes:
        size: The whole file's size in bytes, 0 while no source named it.
    """

    def __init__(self, *, directory: Path):
        """
        Args:
            directory: Where the file is made, beside the place it goes to.

        Raises:
            OSError: When no file can be made there.
        """
        self.size = 0
        # The held ranges as [start, end), in order, none touching the next.
        self._ranges: list = []
        handle, path = tempfile.mkstemp(prefix=PARTIAL_PREFIX, dir=directory)
        self._path = Path(path)
        self._stream = os.fdopen(handle, "r+b", buffering=0)

    @property
    def path(self) -> Path:
        """Where the file is."""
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
        """Take the size a source named. A size other than the one the held
        bytes belong to empties the file.

        Args:
            size: The whole file's size in bytes.

        Raises:
            OSError: When the file cannot be emptied.
        """
        if size == self.size:
            return
        if self.size or (self._ranges and self._ranges[-1][1] > size):
            self.clear()
        self.size = size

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
        self._stream.truncate(0)

    def finish(self) -> Path:
        """Close the finished file.

        Returns:
            Where it is.
        """
        self._stream.close()
        return self._path

    def discard(self) -> None:
        """Close and delete the file of a download that did not finish."""
        self._stream.close()
        with contextlib.suppress(OSError):
            os.unlink(self._path)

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
