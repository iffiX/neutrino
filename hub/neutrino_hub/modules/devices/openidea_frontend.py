"""The recipe ``openidea_frontend``: OpenIDEA's web front end, read out of its Linux deb.

Tauri builds the front end into the desktop program ``/usr/bin/openidea`` as
a table of entries, each four words: the path's address and length, then the
data's address and length. In the x86-64 PIE program each address is an
``R_X86_64_RELATIVE`` relocation. Each file is Brotli bytes. The recipe reads
the deb's ``data.tar``, finds the longest run of entries that holds
``/index.html``, and writes every file under ``dist/`` in a gzip tarball.

Pure: reads the deb and writes the tarball and one scratch file beside it.
"""

import gzip
import io
import mmap
import shutil
import struct
import tarfile
from pathlib import Path

from neutrino_hub.modules.devices.constants import (
    DEVICE_MADE_TOP_DIRECTORY,
    DEVICE_OPENIDEA_ASSET_LIMIT_BYTES,
    DEVICE_OPENIDEA_PROGRAM_MEMBER,
)
from neutrino_hub.utils.brotli_decode import brotli_decompress

# The ar archive a deb is.
AR_MAGIC = b"!<arch>\n"
AR_HEADER_BYTES = 60
AR_DATA_PREFIX = "data.tar"
# The ELF header fields read: a 64-bit little-endian x86-64 program.
ELF_MAGIC = b"\x7fELF"
ELF_CLASS_64 = 2
ELF_DATA_LITTLE = 1
ELF_MACHINE_X86_64 = 62
ELF_SEGMENT_LOAD = 1
ELF_SECTION_RELA = 4
ELF_RELA_BYTES = 24
ELF_RELOCATION_RELATIVE = 8
# A table entry, and the path a front end table holds.
ENTRY_BYTES = 32
ENTRY_PATH_MAX = 512
ENTRY_INDEX = "/index.html"
# The tarball's file and folder modes.
MADE_FILE_MODE = 0o644
MADE_FOLDER_MODE = 0o755
READ_CHUNK_BYTES = 1 << 20


def make_openidea_frontend(source: Path, target: Path) -> int:
    """Write OpenIDEA's front end from its Linux deb as a gzip tarball.

    The files sit under ``dist/`` in name order, each ``0644`` with time 0.

    Args:
        source: The deb, ``OpenIDEA_<version>_amd64.deb``.
        target: The tarball to write; a scratch copy of the program is
            written beside it and removed.

    Returns:
        How many files the tarball holds.

    Raises:
        ValueError: For a deb with no ``data.tar`` or no ``usr/bin/openidea``,
            a program that is no x86-64 ELF or holds no table with
            ``/index.html``, a path outside the tree, and a file whose
            Brotli bytes do not decode.
        OSError: When a file cannot be read or written.
    """
    program = target.with_name(target.name + ".program")
    try:
        _copy_program(source, program)
        with (
            open(program, "rb") as stream,
            mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as image,
        ):
            entries = front_end_entries(image)
            _write_tarball(image, entries, target)
    finally:
        program.unlink(missing_ok=True)
    return len(entries)


def front_end_entries(image) -> list:
    """The front end table of a Tauri program, each file's path and Brotli bytes' place.

    Args:
        image: The program's bytes, a ``bytes`` or an ``mmap``.

    Returns:
        ``[(path, offset, size)]`` in name order, ``path`` without its
        leading ``/``, ``offset`` and ``size`` the Brotli bytes' place in the
        file.

    Raises:
        ValueError: For a program that is no 64-bit little-endian x86-64
            ELF, holds no table with ``/index.html``, or names a path
            outside the tree or twice.
    """
    segments = _load_segments(image)
    relocations = _relative_relocations(image)
    found = {}
    for slot, path_address in relocations.items():
        data_address = relocations.get(slot + 16)
        if data_address is None:
            continue
        entry = _entry_at(image, segments, slot, path_address, data_address)
        if entry is not None:
            found[slot] = entry
    runs = []
    run: list = []
    for slot in sorted(found):
        if run and slot != run[-1] + ENTRY_BYTES:
            runs.append(run)
            run = []
        run.append(slot)
    if run:
        runs.append(run)
    runs = [run for run in runs if any(found[slot][0] == ENTRY_INDEX for slot in run)]
    if not runs:
        raise ValueError(f"the program holds no front end table with {ENTRY_INDEX}")
    entries = [found[slot] for slot in max(runs, key=len)]
    names = set()
    for path, _, _ in entries:
        parts = path.split("/")[1:]
        if not parts or any(part in ("", ".", "..") for part in parts):
            raise ValueError(f"the front end table names {path!r}")
        if path in names:
            raise ValueError(f"the front end table names {path!r} twice")
        names.add(path)
    return sorted((path[1:], offset, size) for path, offset, size in entries)


def _copy_program(source: Path, program: Path) -> None:
    """Copy the program out of the deb's ``data.tar`` into ``program``.

    Raises:
        ValueError: For a deb with no ``data.tar`` or no program in it.
        OSError: When a file cannot be read or written.
    """
    with open(source, "rb") as deb:
        if deb.read(len(AR_MAGIC)) != AR_MAGIC:
            raise ValueError(f"{source.name} is no deb")
        while True:
            header = deb.read(AR_HEADER_BYTES)
            if len(header) < AR_HEADER_BYTES:
                raise ValueError(f"{source.name} holds no {AR_DATA_PREFIX}")
            name = header[:16].decode("ascii", "replace").strip().rstrip("/")
            size = int(header[48:58].decode("ascii").strip() or "0")
            if size < 0:
                raise ValueError(f"{source.name} names a member of size {size}")
            if not name.startswith(AR_DATA_PREFIX):
                deb.seek(size + (size & 1), io.SEEK_CUR)
                continue
            with tarfile.open(fileobj=_BoundedReader(deb, size), mode="r|*") as archive:
                for member in archive:
                    if member.name.lstrip("./") != DEVICE_OPENIDEA_PROGRAM_MEMBER:
                        continue
                    stream = archive.extractfile(member)
                    if stream is None:
                        break
                    with open(program, "wb") as out:
                        shutil.copyfileobj(stream, out, READ_CHUNK_BYTES)
                    return
            raise ValueError(f"{source.name} holds no {DEVICE_OPENIDEA_PROGRAM_MEMBER}")


def _load_segments(image) -> list:
    """The program's loaded segments as ``(address, offset, size)``.

    Raises:
        ValueError: For a file that is no 64-bit little-endian x86-64 ELF.
    """
    is_elf = (
        image[:4] == ELF_MAGIC
        and image[4] == ELF_CLASS_64
        and image[5] == ELF_DATA_LITTLE
        and struct.unpack_from("<H", image, 0x12)[0] == ELF_MACHINE_X86_64
    )
    if not is_elf:
        raise ValueError("the program is no x86-64 ELF")
    table = struct.unpack_from("<Q", image, 0x20)[0]
    entry_size, count = struct.unpack_from("<HH", image, 0x36)
    segments = []
    for index in range(count):
        kind, _, offset, address, _, size, _, _ = struct.unpack_from(
            "<IIQQQQQQ", image, table + index * entry_size
        )
        if kind == ELF_SEGMENT_LOAD:
            segments.append((address, offset, size))
    return segments


def _relative_relocations(image) -> dict:
    """Each relative relocation's place, mapped to the address it writes there."""
    table = struct.unpack_from("<Q", image, 0x28)[0]
    entry_size, count = struct.unpack_from("<HH", image, 0x3A)
    relocations = {}
    for index in range(count):
        header = table + index * entry_size
        if struct.unpack_from("<I", image, header + 4)[0] != ELF_SECTION_RELA:
            continue
        offset, size = struct.unpack_from("<QQ", image, header + 0x18)
        size -= size % ELF_RELA_BYTES
        for place, info, addend in struct.iter_unpack(
            "<QQq", image[offset : offset + size]
        ):
            if info & 0xFFFFFFFF == ELF_RELOCATION_RELATIVE:
                relocations[place] = addend
    return relocations


def _file_offset(segments: list, address: int) -> "int | None":
    """Where an address's byte sits in the file, None outside every segment."""
    for start, offset, size in segments:
        if start <= address < start + size:
            return offset + address - start
    return None


def _entry_at(image, segments, slot, path_address, data_address) -> "tuple | None":
    """The table entry at ``slot`` as ``(path, offset, size)``, None when it reads as no entry."""
    place = _file_offset(segments, slot)
    path_offset = _file_offset(segments, path_address)
    data_offset = _file_offset(segments, data_address)
    if place is None or path_offset is None or data_offset is None:
        return None
    path_size = struct.unpack_from("<Q", image, place + 8)[0]
    data_size = struct.unpack_from("<Q", image, place + 24)[0]
    if not 1 < path_size < ENTRY_PATH_MAX or not 0 < data_size:
        return None
    if data_offset + data_size > len(image):
        return None
    path = bytes(image[path_offset : path_offset + path_size])
    if not path.startswith(b"/") or not all(32 < byte < 127 for byte in path):
        return None
    return path.decode("ascii"), data_offset, data_size


def _write_tarball(image, entries: list, target: Path) -> None:
    """Write each entry's decoded bytes under ``dist/`` into a gzip tarball.

    Raises:
        ValueError: For Brotli bytes that do not decode.
        OSError: When the tarball cannot be written.
    """
    folders = set()
    for path, _, _ in entries:
        parts = path.split("/")[:-1]
        for depth in range(1, len(parts) + 1):
            folders.add("/".join(parts[:depth]))
    with (
        open(target, "wb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped,
        tarfile.open(fileobj=zipped, mode="w", format=tarfile.PAX_FORMAT) as archive,
    ):
        archive.addfile(_member(DEVICE_MADE_TOP_DIRECTORY, None))
        for folder in sorted(folders):
            archive.addfile(_member(f"{DEVICE_MADE_TOP_DIRECTORY}/{folder}", None))
        for path, offset, size in entries:
            try:
                data = brotli_decompress(
                    image[offset : offset + size],
                    limit=DEVICE_OPENIDEA_ASSET_LIMIT_BYTES,
                )
            except ValueError as error:
                raise ValueError(f"/{path} does not decode: {error}") from error
            member = _member(f"{DEVICE_MADE_TOP_DIRECTORY}/{path}", len(data))
            archive.addfile(member, io.BytesIO(data))


def _member(name: str, size: "int | None") -> tarfile.TarInfo:
    """A tarball member owned by root with time 0: a folder when ``size`` is None."""
    member = tarfile.TarInfo(name)
    member.mtime = 0
    member.uid = member.gid = 0
    member.uname = member.gname = ""
    if size is None:
        member.type = tarfile.DIRTYPE
        member.mode = MADE_FOLDER_MODE
    else:
        member.size = size
        member.mode = MADE_FILE_MODE
    return member


class _BoundedReader:
    """Reads at most ``size`` bytes of a stream, from where it stands."""

    def __init__(self, stream, size: int):
        """
        Args:
            stream: The stream.
            size: The most bytes read.
        """
        self._stream = stream
        self._left = size

    def read(self, size: int = -1) -> bytes:
        """The next bytes, at most ``size`` and at most what is left.

        Args:
            size: The most bytes; -1 reads what is left.

        Returns:
            The bytes; empty at the end.
        """
        if size < 0 or size > self._left:
            size = self._left
        data = self._stream.read(size)
        self._left -= len(data)
        return data
