"""The icon an AppImage carries, read out of its image by the agent itself.

An AppImage of type 2 is a small ELF program with a squashfs image after
its section headers. The image's root holds ``.DirIcon``, the program's
icon, as a file or as a link to one inside the image. The reader finds the
image, walks its tables to ``.DirIcon`` and reads the file: blocks
compressed with gzip through the standard library's zlib, with zstd through
the system's ``zstd``. A link that names an absolute path or ``..``, a path
that is no file, and a file that is no PNG or SVG are refused. A block size
outside squashfs's own, a metadata block of no bytes, a metadata read past
its limit and a block that unpacks past its size are refused, and any bytes the reader cannot parse
are a ``ValueError``. Nothing in the AppImage runs.

Not pure: reads the AppImage, and runs the system's ``zstd``.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import struct
import subprocess
import tempfile
import threading
import zlib

from neutrino_agent.modules.shared.unpacked_tree import ZSTD_COMMAND

# The ELF file's first bytes, and its two classes.
ELF_MAGIC = b"\x7fELF"
ELF_CLASS_32 = 1
ELF_CLASS_64 = 2
# The squashfs image's first bytes, the size of its superblock, and the
# compressions the reader decodes, by squashfs's id.
SQUASHFS_MAGIC = b"hsqs"
SQUASHFS_SUPERBLOCK_BYTES = 96
SQUASHFS_GZIP = 1
SQUASHFS_ZSTD = 6
# The data block sizes squashfs makes: a power of two from 4 KiB to 1 MiB.
SQUASHFS_BLOCK_BYTES_MIN = 4096
SQUASHFS_BLOCK_BYTES_MAX = 1 << 20
# A metadata block's header: its size in the low 15 bits, the top bit set
# for a block stored whole; the largest block unpacked.
METADATA_STORED = 0x8000
METADATA_SIZE_MASK = 0x7FFF
METADATA_BLOCK_BYTES = 8192
# A data block's size word: the bit set for a block stored whole.
DATA_STORED = 1 << 24
DATA_SIZE_MASK = DATA_STORED - 1
# The inode types the reader follows.
INODE_DIRECTORY = 1
INODE_FILE = 2
INODE_SYMLINK = 3
INODE_LONG_DIRECTORY = 8
INODE_LONG_FILE = 9
INODE_LONG_SYMLINK = 10
# The fragment index of a file whose tail is a block of its own.
NO_FRAGMENT = 0xFFFFFFFF
# The entries of one fragment table block, and the bytes of one entry.
FRAGMENTS_PER_BLOCK = 512
FRAGMENT_ENTRY_BYTES = 16
# The icon's name at the image's root, the links followed at most, and the
# largest icon read.
DIR_ICON_NAME = ".DirIcon"
LINK_LIMIT = 8
ICON_LIMIT_BYTES = 4 << 20
# The most one metadata read takes: a directory's listing or a link's target.
METADATA_LIMIT_BYTES = 1 << 20
# How long the system's zstd may take for one block, in seconds.
ZSTD_TIMEOUT_S = 30
# What a PNG starts with, and the tag an SVG holds near its start.
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
SVG_TAG = b"<svg"
SVG_HEAD_BYTES = 4096


def read_appimage_icon(path: str) -> tuple:
    """The icon an AppImage carries.

    Args:
        path: The AppImage.

    Returns:
        ``(data, extension)``: the icon's bytes and ``.png`` or ``.svg``.

    Raises:
        ValueError: For a file with no squashfs image, a compression the
            reader does not decode, no ``.DirIcon``, a link that leaves the
            image, an icon that is no PNG or SVG, or any bytes the reader
            cannot parse.
        OSError: When the file cannot be read, or the system's ``zstd``
            cannot run or fails.
    """
    with open(path, "rb") as stream:
        try:
            image = SquashfsImage(stream, image_offset(stream))
            data = image.read_file(DIR_ICON_NAME)
        except (struct.error, ZeroDivisionError, OverflowError) as error:
            raise ValueError(f"the image cannot be parsed: {error}") from error
    return data, icon_extension(data)


def image_offset(stream) -> int:
    """Where an AppImage's squashfs image starts: after the ELF section headers.

    Args:
        stream: The AppImage, open for reading.

    Returns:
        The image's offset.

    Raises:
        ValueError: When the file is no ELF program or no image is there.
    """
    stream.seek(0)
    head = stream.read(64)
    if len(head) < 52 or head[:4] != ELF_MAGIC:
        raise ValueError("not an ELF program")
    order = "<" if head[5] == 1 else ">"
    if head[4] == ELF_CLASS_64:
        (table,) = struct.unpack_from(order + "Q", head, 0x28)
        entry_bytes, count = struct.unpack_from(order + "HH", head, 0x3A)
    elif head[4] == ELF_CLASS_32:
        (table,) = struct.unpack_from(order + "I", head, 0x20)
        entry_bytes, count = struct.unpack_from(order + "HH", head, 0x2E)
    else:
        raise ValueError("an ELF class the reader does not know")
    offset = table + entry_bytes * count
    stream.seek(offset)
    if stream.read(4) != SQUASHFS_MAGIC:
        raise ValueError("no squashfs image after the ELF program")
    return offset


def icon_extension(data: bytes) -> str:
    """The extension an icon's bytes call for.

    Args:
        data: The icon.

    Returns:
        ``.png`` or ``.svg``.

    Raises:
        ValueError: For bytes that are neither.
    """
    if data.startswith(PNG_MAGIC):
        return ".png"
    if SVG_TAG in data[:SVG_HEAD_BYTES].lower():
        return ".svg"
    raise ValueError("the icon is no PNG and no SVG")


class SquashfsImage:
    """One squashfs image inside a file, read for one file by its path."""

    def __init__(self, stream, offset: int):
        """
        Args:
            stream: The file, open for reading.
            offset: Where the image starts in it.

        Raises:
            ValueError: For an image whose compression the reader does not
                decode, or whose block size squashfs does not make.
        """
        self._stream = stream
        self._offset = offset
        stream.seek(offset)
        block = stream.read(SQUASHFS_SUPERBLOCK_BYTES)
        if len(block) < SQUASHFS_SUPERBLOCK_BYTES or block[:4] != SQUASHFS_MAGIC:
            raise ValueError("no squashfs superblock")
        (self._block_bytes,) = struct.unpack_from("<I", block, 12)
        if (
            not SQUASHFS_BLOCK_BYTES_MIN
            <= self._block_bytes
            <= SQUASHFS_BLOCK_BYTES_MAX
            or self._block_bytes & (self._block_bytes - 1)
        ):
            raise ValueError(f"squashfs block size {self._block_bytes}")
        (self._compression,) = struct.unpack_from("<H", block, 20)
        if self._compression not in (SQUASHFS_GZIP, SQUASHFS_ZSTD):
            raise ValueError(f"squashfs compression {self._compression}")
        (self._root,) = struct.unpack_from("<Q", block, 32)
        (
            self._inode_table,
            self._directory_table,
            self._fragment_table,
        ) = struct.unpack_from("<QQQ", block, 64)

    def read_file(self, name: str) -> bytes:
        """One file's bytes by its path from the root, each link followed inside the image.

        Args:
            name: The path, its parts joined by ``/``.

        Returns:
            The file's bytes.

        Raises:
            ValueError: For a path that is not there, a link that leaves the
                image or loops, or a file over the reader's limit.
            OSError: When the system's ``zstd`` cannot run or fails.
        """
        parts = _parts(name)
        for _link in range(LINK_LIMIT + 1):
            inode = self._walk(parts)
            kind = inode["type"]
            if kind in (INODE_FILE, INODE_LONG_FILE):
                return self._file_bytes(inode)
            if kind not in (INODE_SYMLINK, INODE_LONG_SYMLINK):
                raise ValueError(f"{'/'.join(parts)} is no file")
            target = inode["target"]
            if target.startswith("/"):
                raise ValueError(f"{'/'.join(parts)} links outside the image")
            parts = _parts("/".join(parts[:-1] + [target]))
        raise ValueError(f"{name} links more than {LINK_LIMIT} times")

    def _walk(self, parts: list) -> dict:
        """The inode at a path of directories from the root; no link is followed on the way."""
        inode = self._inode(self._root)
        for part in parts:
            if inode["type"] not in (INODE_DIRECTORY, INODE_LONG_DIRECTORY):
                raise ValueError(f"{part} is under no directory")
            reference = self._entries(inode).get(part)
            if reference is None:
                raise ValueError(f"{part} is not in the image")
            inode = self._inode(reference)
        return inode

    def _inode(self, reference: int) -> dict:
        """One inode by its reference: the block above the low 16 bits, the offset in them."""
        data = self._metadata(
            self._inode_table + (reference >> 16), reference & 0xFFFF, 64
        )
        (kind,) = struct.unpack_from("<H", data, 0)
        if kind == INODE_DIRECTORY:
            block, _links, size, offset = struct.unpack_from("<IIHH", data, 16)
            return {"type": kind, "block": block, "size": size, "offset": offset}
        if kind == INODE_LONG_DIRECTORY:
            _links, size, block = struct.unpack_from("<III", data, 16)
            (offset,) = struct.unpack_from("<H", data, 34)
            return {"type": kind, "block": block, "size": size, "offset": offset}
        if kind in (INODE_SYMLINK, INODE_LONG_SYMLINK):
            _links, length = struct.unpack_from("<II", data, 16)
            raw = self._metadata(
                self._inode_table + (reference >> 16),
                (reference & 0xFFFF) + 24,
                length,
            )
            return {"type": kind, "target": raw.decode("utf-8", "replace")}
        if kind == INODE_FILE:
            start, fragment, tail, size = struct.unpack_from("<IIII", data, 16)
            header = 32
        elif kind == INODE_LONG_FILE:
            start, size = struct.unpack_from("<QQ", data, 16)
            _sparse, _links, fragment, tail = struct.unpack_from("<QIII", data, 32)
            header = 56
        else:
            return {"type": kind}
        if size > ICON_LIMIT_BYTES:
            raise ValueError(f"a file of {size} bytes is over the icon's limit")
        whole = size // self._block_bytes
        if fragment == NO_FRAGMENT and size % self._block_bytes:
            whole += 1
        sizes = self._metadata(
            self._inode_table + (reference >> 16),
            (reference & 0xFFFF) + header,
            4 * whole,
        )
        return {
            "type": kind,
            "start": start,
            "size": size,
            "fragment": fragment,
            "tail": tail,
            "blocks": list(struct.unpack(f"<{whole}I", sizes)),
        }

    def _entries(self, directory: dict) -> dict:
        """A directory's names, each to its inode's reference."""
        listing = self._metadata(
            self._directory_table + directory["block"],
            directory["offset"],
            max(0, directory["size"] - 3),
        )
        entries = {}
        at = 0
        while at + 12 <= len(listing):
            count, start, _number = struct.unpack_from("<III", listing, at)
            at += 12
            for _entry in range(count + 1):
                offset, _delta, _kind, length = struct.unpack_from("<HhHH", listing, at)
                name = listing[at + 8 : at + 9 + length].decode("utf-8", "replace")
                at += 9 + length
                entries[name] = (start << 16) | offset
        return entries

    def _file_bytes(self, inode: dict) -> bytes:
        """A file's whole blocks, then its tail from its fragment."""
        data = bytearray()
        position = self._offset + inode["start"]
        for word in inode["blocks"]:
            length = word & DATA_SIZE_MASK
            if length == 0:
                data += bytes(self._block_bytes)
                continue
            data += self._data(position, length, bool(word & DATA_STORED))
            position += length
        if inode["fragment"] != NO_FRAGMENT:
            fragment = self._fragment(inode["fragment"])
            data += fragment[inode["tail"] : inode["tail"] + inode["size"] - len(data)]
        return bytes(data[: inode["size"]])

    def _fragment(self, index: int) -> bytes:
        """One fragment block, unpacked."""
        self._stream.seek(
            self._offset + self._fragment_table + 8 * (index // FRAGMENTS_PER_BLOCK)
        )
        (block,) = struct.unpack("<Q", self._stream.read(8))
        entry = self._metadata(
            block,
            FRAGMENT_ENTRY_BYTES * (index % FRAGMENTS_PER_BLOCK),
            FRAGMENT_ENTRY_BYTES,
        )
        start, word = struct.unpack_from("<QI", entry, 0)
        return self._data(
            self._offset + start, word & DATA_SIZE_MASK, bool(word & DATA_STORED)
        )

    def _metadata(self, block: int, offset: int, length: int) -> bytes:
        """``length`` bytes of a metadata stream from ``offset`` into the block at ``block`` in the image."""
        if offset + length > METADATA_LIMIT_BYTES:
            raise ValueError(f"a metadata read of {offset + length} bytes")
        position = self._offset + block
        data = bytearray()
        while len(data) < offset + length:
            self._stream.seek(position)
            head = self._stream.read(2)
            if len(head) < 2:
                raise ValueError("a metadata block past the image's end")
            (word,) = struct.unpack("<H", head)
            size = word & METADATA_SIZE_MASK
            if not size:
                raise ValueError("a metadata block of no bytes")
            data += self._data(
                position + 2, size, bool(word & METADATA_STORED), METADATA_BLOCK_BYTES
            )
            position += 2 + size
        return bytes(data[offset : offset + length])

    def _data(
        self, position: int, length: int, is_stored: bool, limit: int = 0
    ) -> bytes:
        """One block's bytes, unpacked unless stored whole."""
        self._stream.seek(position)
        raw = self._stream.read(length)
        if len(raw) < length:
            raise ValueError("a block past the image's end")
        if is_stored:
            return raw
        bound = limit or self._block_bytes
        if self._compression == SQUASHFS_GZIP:
            unpacked = zlib.decompressobj()
            data = unpacked.decompress(raw, bound)
        else:
            data = _unzstd(raw, bound)
        return data


def _unzstd(raw: bytes, bound: int) -> bytes:
    """One zstd block unpacked by the system's ``zstd``, its output read up to ``bound`` bytes.

    Raises:
        ValueError: When the block unpacks past ``bound``.
        OSError: When ``zstd`` cannot run, fails or takes longer than
            ``ZSTD_TIMEOUT_S``.
    """
    with tempfile.TemporaryFile() as packed:
        packed.write(raw)
        packed.seek(0)
        process = subprocess.Popen(
            list(ZSTD_COMMAND),
            stdin=packed,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        timer = threading.Timer(ZSTD_TIMEOUT_S, process.kill)
        timer.start()
        try:
            data = process.stdout.read(bound + 1)
            if len(data) > bound:
                process.kill()
                raise ValueError(f"a block unpacks past {bound} bytes")
            code = process.wait()
        finally:
            timer.cancel()
            process.stdout.close()
            if process.poll() is None:
                process.kill()
                process.wait()
    if code != 0:
        raise OSError(f"zstd exited {code}")
    return data


def _parts(path: str) -> list:
    """A path's parts inside the image, ``.`` dropped.

    Raises:
        ValueError: For a path with ``..``, which can leave the image.
    """
    parts = [part for part in path.split("/") if part and part != "."]
    if ".." in parts:
        raise ValueError(f"{path} leaves the image")
    return parts
