"""The recipe ``openidea_server``: OpenIDEA's server program, out of the gzip file it is published in.

OpenIDEA publishes ``openidea-server`` for each system as one program gzipped
alone, ``openidea-server-<system>-<arch>.gz``. The recipe writes it as
``dist/openidea-server``, ``dist/openidea-server.exe`` from a Windows file,
mode ``0755`` with time 0, in a gzip tarball.

Pure: reads the gzip file and writes the tarball and one scratch file beside it.
"""

import gzip
import shutil
import tarfile
import zlib
from pathlib import Path

from neutrino_hub.modules.devices.constants import (
    DEVICE_MADE_TOP_DIRECTORY,
    DEVICE_OPENIDEA_SERVER_NAME,
    DEVICE_OPENIDEA_SERVER_WINDOWS_MARK,
)

PROGRAM_MODE = 0o755
FOLDER_MODE = 0o755
WINDOWS_SUFFIX = ".exe"
READ_CHUNK_BYTES = 1 << 20
# The tarball's gzip level, zlib's default.
GZIP_LEVEL = 6


def make_openidea_server(source: Path, target: Path) -> int:
    """Write the program a gzip file holds as a gzip tarball.

    Args:
        source: The gzip file, its name as OpenIDEA's release names it.
        target: The tarball to write; a scratch copy of the program is
            written beside it and removed.

    Returns:
        How many files the tarball holds, 1.

    Raises:
        ValueError: For a file that is no gzip stream or ends early.
        OSError: When a file cannot be read or written.
    """
    name = DEVICE_OPENIDEA_SERVER_NAME
    if DEVICE_OPENIDEA_SERVER_WINDOWS_MARK in source.name:
        name += WINDOWS_SUFFIX
    program = target.with_name(target.name + ".program")
    try:
        try:
            with gzip.open(source, "rb") as packed, open(program, "wb") as out:
                shutil.copyfileobj(packed, out, READ_CHUNK_BYTES)
        except (gzip.BadGzipFile, EOFError, zlib.error) as error:
            raise ValueError(f"{source.name} is no gzip file: {error}") from error
        with tarfile.open(
            target, "w:gz", compresslevel=GZIP_LEVEL, format=tarfile.PAX_FORMAT
        ) as archive:
            archive.addfile(_member(DEVICE_MADE_TOP_DIRECTORY, None))
            member = _member(
                f"{DEVICE_MADE_TOP_DIRECTORY}/{name}", program.stat().st_size
            )
            with open(program, "rb") as stream:
                archive.addfile(member, stream)
    finally:
        program.unlink(missing_ok=True)
    return 1


def _member(name: str, size: "int | None") -> tarfile.TarInfo:
    """A tarball member owned by root with time 0: a folder when ``size`` is None."""
    member = tarfile.TarInfo(name)
    member.mtime = 0
    member.uid = member.gid = 0
    member.uname = member.gname = ""
    member.mode = PROGRAM_MODE if size is not None else FOLDER_MODE
    if size is None:
        member.type = tarfile.DIRTYPE
    else:
        member.size = size
    return member
