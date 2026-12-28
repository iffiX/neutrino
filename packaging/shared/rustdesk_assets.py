"""The RustDesk release a package carries, pinned by hash and unpacked.

Every asset comes from upstream's own release and is checked against the
SHA-256 recorded here, so a build either carries the RustDesk this project
was tested against or fails. On Windows the client takes the executable as
it is, and the agent takes the files it packs: upstream's executable is
RustDesk's portable packer, a program with every file of the installed
RustDesk appended to it, each compressed with Brotli and named with its path
and the MD5 of its contents, which is what its own install copies into
``Program Files``. macOS takes the app bundle out of the disk image, attached
with ``hdiutil`` on the Mac the package is built on. The Linux ``.deb``
assets are pinned here too and unpacked by the package that carries them.

Not pure: downloads, attaches disk images, writes files.
"""

import hashlib
import importlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from shared.download import read_url

# The Flutter builds of one release. The same release publishes `-sciter`
# assets of the old frontend, which are carried nowhere.
RUSTDESK_VERSION = "1.5.5"
RUSTDESK_URL = (
    "https://github.com/rustdesk/rustdesk/releases/download/"
    "{version}/rustdesk-{version}{suffix}"
)
RUSTDESK_ASSETS = {
    ("linux", "x86_64"): (
        "-x86_64.deb",
        "351ad84e10042e061170287ef5332c9fd8d2c8a41596441ea1fefbc452f4f26f",  # scan: allow
    ),
    ("linux", "aarch64"): (
        "-aarch64.deb",
        "3d9e5f106b7844a306f6b7041075c47510693b62b3aff3b37d69edb99e5d2520",  # scan: allow
    ),
    ("windows", "x86_64"): (
        "-x86_64.exe",
        "24102101febd3cecd44a31b015c36221bb21bd5369a580435252b43353888cd9",  # scan: allow
    ),
    ("darwin", "aarch64"): (
        "-aarch64.dmg",
        "9ba7e31579d205f8e45aa2701f476f0bd42800f816a98167adec51202c98eb0a",  # scan: allow
    ),
    ("darwin", "x86_64"): (
        "-x86_64.dmg",
        "394f9951c073bc5c6e26a99fe91da84f97287fb4ba933f626bd1afeb90a0120c",  # scan: allow
    ),
}
RUSTDESK_WINDOWS_BINARY_NAME = "rustdesk.exe"
# The portable packer's appended files: the identifier they start after, then
# for each file a big-endian length and its path, a big-endian length and
# its Brotli-compressed contents, and the MD5 of the contents as 32 hex
# digits. The decompressor is the one Python package the build needs for it.
RUSTDESK_PACKED_IDENTIFIER = b"rustdesk"
RUSTDESK_PACKED_LENGTH_BYTES = 4
RUSTDESK_PACKED_DIGEST_BYTES = 32
RUSTDESK_PACKED_PATH_BYTES_MAX = 260
RUSTDESK_PACKED_DECOMPRESSOR = "brotli"
RUSTDESK_PACKED_DECOMPRESSOR_VERSION = "1.2.0"
# The app bundle the disk image carries, and its binary inside.
RUSTDESK_APP_NAME = "RustDesk.app"
RUSTDESK_APP_BINARY = "Contents/MacOS/RustDesk"


def asset_url(os_name: str, machine: str) -> str:
    """Where upstream publishes the asset for one platform.

    Args:
        os_name: ``linux``, ``windows`` or ``darwin``.
        machine: ``x86_64`` or ``aarch64``.

    Returns:
        The asset's URL.

    Raises:
        SystemExit: When there is no pin for that machine.
    """
    suffix, _digest = _asset(os_name, machine)
    return RUSTDESK_URL.format(version=RUSTDESK_VERSION, suffix=suffix)


def download(os_name: str, machine: str) -> bytes:
    """Download the asset for one platform and check it against its pin.

    Args:
        os_name: ``linux``, ``windows`` or ``darwin``.
        machine: ``x86_64`` or ``aarch64``.

    Returns:
        The asset's bytes.

    Raises:
        SystemExit: When there is no pin for that machine, or what arrived
            is not what was pinned.
    """
    _suffix, digest = _asset(os_name, machine)
    return _fetch(asset_url(os_name, machine), digest)


def stage_windows_exe(
    dest_dir: Path, *, name: str = RUSTDESK_WINDOWS_BINARY_NAME, machine: str = "x86_64"
) -> Path:
    """Put the pinned Windows executable into a directory.

    Args:
        dest_dir: The directory it belongs in.
        name: What the file is called there.
        machine: ``x86_64`` or ``aarch64``.

    Returns:
        The executable written.

    Raises:
        SystemExit: When there is no pin for that machine, or what arrived
            is not what was pinned.
    """
    content = download("windows", machine)
    target = dest_dir / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return target


def stage_windows_files(dest_dir: Path, *, machine: str = "x86_64") -> list:
    """Unpack the files upstream's pinned Windows executable packs.

    The executable is checked against its pin first; each file it packs is
    then checked against the MD5 the packer records for it.

    Args:
        dest_dir: The directory the files belong in, as upstream's own
            install lays them under ``Program Files\\RustDesk``.
        machine: ``x86_64``.

    Returns:
        The files written.

    Raises:
        SystemExit: When there is no pin, what arrived is not what was
            pinned, the decompressor is not installed, or the packed files
            are not whole.
    """
    written = []
    for path, content in packed_files(download("windows", machine)):
        target = dest_dir.joinpath(*path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        written.append(target)
    if not (dest_dir / RUSTDESK_WINDOWS_BINARY_NAME).is_file():
        raise SystemExit(
            f"RustDesk's Windows executable packs no {RUSTDESK_WINDOWS_BINARY_NAME}"
        )
    return written


def packed_files(executable: bytes) -> list:
    """The files RustDesk's portable packer carries, in the order it packs them.

    Args:
        executable: The packer's bytes.

    Returns:
        ``(parts, contents)`` for each file: its path as a tuple of names,
        and its decompressed bytes.

    Raises:
        SystemExit: When no packed files are found, the decompressor is not
            installed, or a file is not what its recorded MD5 says.
    """
    try:
        decompressor = importlib.import_module(RUSTDESK_PACKED_DECOMPRESSOR)
    except ImportError:
        raise SystemExit(
            "unpacking RustDesk's Windows files needs the Python package "
            f"{RUSTDESK_PACKED_DECOMPRESSOR}: pip install "
            f"{RUSTDESK_PACKED_DECOMPRESSOR}=={RUSTDESK_PACKED_DECOMPRESSOR_VERSION}"
        ) from None
    position = _packed_start(executable)
    files = []
    while True:
        entry = _packed_entry(executable, position)
        if entry is None:
            break
        path, blob, digest, position = entry
        content = decompressor.decompress(blob)
        # RustDesk's packing names each file's MD5; the download's sha256 is pinned.
        if hashlib.md5(content).hexdigest() != digest:  # nosec B324
            raise SystemExit(f"RustDesk's packed {path} is not what its MD5 says")
        parts = tuple(part for part in path.split("\\") if part not in ("", "."))
        if not parts or ".." in parts:
            raise SystemExit(f"RustDesk packs a file at a path it may not: {path}")
        files.append((parts, content))
    if not files:
        raise SystemExit("RustDesk's Windows executable packs no files")
    return files


def _packed_start(executable: bytes) -> int:
    """Where the first packed file begins: after the identifier that a
    well-formed entry follows.

    Raises:
        SystemExit: When there is none.
    """
    found = executable.find(RUSTDESK_PACKED_IDENTIFIER)
    while found >= 0:
        position = found + len(RUSTDESK_PACKED_IDENTIFIER)
        if _packed_entry(executable, position) is not None:
            return position
        found = executable.find(RUSTDESK_PACKED_IDENTIFIER, found + 1)
    raise SystemExit("RustDesk's Windows executable carries no packed files")


def _packed_entry(executable: bytes, position: int):
    """One packed file at a position, or None where the files end.

    Returns:
        ``(path, compressed bytes, md5, the next position)``, or None.
    """
    width = RUSTDESK_PACKED_LENGTH_BYTES
    path_length = int.from_bytes(executable[position : position + width], "big")
    if not 0 < path_length <= RUSTDESK_PACKED_PATH_BYTES_MAX:
        return None
    position += width
    try:
        path = executable[position : position + path_length].decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not path.startswith(".\\"):
        return None
    position += path_length
    blob_length = int.from_bytes(executable[position : position + width], "big")
    position += width
    blob = executable[position : position + blob_length]
    position += blob_length
    digest = executable[position : position + RUSTDESK_PACKED_DIGEST_BYTES]
    position += RUSTDESK_PACKED_DIGEST_BYTES
    if len(blob) != blob_length or len(digest) != RUSTDESK_PACKED_DIGEST_BYTES:
        return None
    return path, blob, digest.decode("ascii", errors="replace"), position


def stage_darwin_app(dest_dir: Path, *, machine: str = "aarch64") -> Path:
    """Copy the pinned app bundle out of upstream's disk image.

    Args:
        dest_dir: The directory the app bundle belongs in.
        machine: ``x86_64`` or ``aarch64``.

    Returns:
        The app bundle written.

    Raises:
        SystemExit: When there is no pin, what arrived is not what was
            pinned, hdiutil refuses, or the image carries no app.
    """
    suffix, _digest = _asset("darwin", machine)
    url = asset_url("darwin", machine)
    content = download("darwin", machine)
    with tempfile.TemporaryDirectory() as workdir:
        root = Path(workdir)
        image = root / f"rustdesk{suffix}"
        image.write_bytes(content)
        mountpoint = root / "opened"
        mountpoint.mkdir()
        _run(
            [
                "hdiutil",
                "attach",
                "-nobrowse",
                "-readonly",
                "-mountpoint",
                str(mountpoint),
                str(image),
            ]
        )
        try:
            carried = mountpoint / RUSTDESK_APP_NAME
            if not (carried / RUSTDESK_APP_BINARY).is_file():
                raise SystemExit(
                    f"{url} carries no {RUSTDESK_APP_NAME}/{RUSTDESK_APP_BINARY}"
                )
            dest_dir.mkdir(parents=True, exist_ok=True)
            target = dest_dir / RUSTDESK_APP_NAME
            shutil.copytree(carried, target, symlinks=True)
        finally:
            _run(["hdiutil", "detach", str(mountpoint)])
    return target


def _asset(os_name: str, machine: str) -> tuple:
    """One pinned asset, or the refusal naming the machines there are.

    Args:
        os_name: ``linux``, ``windows`` or ``darwin``.
        machine: ``x86_64`` or ``aarch64``.

    Returns:
        The asset's suffix and its pinned SHA-256.

    Raises:
        SystemExit: When there is no pin for that machine.
    """
    asset = RUSTDESK_ASSETS.get((os_name, machine))
    if asset is None:
        published = sorted(name for keyed, name in RUSTDESK_ASSETS if keyed == os_name)
        raise SystemExit(
            f"no RustDesk pinned for {os_name} {machine}; there is one for: "
            f"{', '.join(published)}"
        )
    return asset


def _fetch(url: str, digest: str) -> bytes:
    """Download one pinned file and check it against its hash.

    Args:
        url: Where it lives.
        digest: The pinned SHA-256.

    Returns:
        The file's bytes.

    Raises:
        SystemExit: When what arrived is not what was pinned.
        OSError: When the download fails, after its retries on a 5xx or a timeout.
    """
    name = url.rsplit("/", 1)[-1]
    print(f"  fetching {name}")
    downloaded = read_url(url, timeout=600, what=name)
    arrived = hashlib.sha256(downloaded).hexdigest()
    if arrived != digest:
        raise SystemExit(
            f"RustDesk at {url} hashes to {arrived}, not the pinned {digest}"
        )
    return downloaded


def _run(command: list) -> None:
    """Run one step, failing loudly.

    Args:
        command: The argument vector.

    Raises:
        SystemExit: If the command fails.
    """
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(
            f"{' '.join(command[:3])} failed:\n"
            f"{(result.stderr or result.stdout).strip()}"
        )
