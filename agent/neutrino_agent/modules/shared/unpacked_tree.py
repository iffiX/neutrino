"""A module's software from the hub, unpacked under the module's own directory.

The archive comes down a package stream, a tarball or a zip as its
publisher ships it, a macOS disk image whose one folder is copied out of it
while it is attached read-only, or a Windows NSIS installer whose 7z archive
the agent reads itself. It is unpacked whole into a directory, refusing any
member that would land outside it, then sealed: owned by the agent's own
account with every write bit taken away, so every account may read and run
it and none may change it. An artifact's archive lands under the artifact's
own directory, without the one top directory its publisher may have wrapped
it in, unless that directory is a macOS bundle, whose name ends ``.app``;
an artifact that names no directory puts its files directly in the
module's directory, beside what else is there. A zip's symbolic links,
which a macOS bundle's frameworks hold, are unpacked as links.

Not pure: writes files.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import os
import secrets
import shutil
import stat
import subprocess
import tarfile
import tempfile
import time
import zipfile

from neutrino_agent.constants import (
    AGENT_ARTIFACT_KIND_DMG,
    AGENT_ARTIFACT_KIND_NSIS,
    AGENT_ARTIFACT_KIND_TAR_GZ,
    AGENT_ARTIFACT_KIND_TAR_ZST,
    AGENT_ARTIFACT_KIND_ZIP,
)
from neutrino_agent.modules.shared.seven_zip import extract_embedded
from neutrino_agent.platforms import win32

# How long attaching, copying out of and detaching a disk image may take.
DMG_STEP_TIMEOUT_S = 600
# What a directory an archive is unpacked into before it moves is named after.
STAGING_PREFIX = ".unpack_"
# What a macOS bundle's directory name ends with, the one top directory an
# unpack keeps, a disk image's bundle copied out included.
BUNDLE_SUFFIX = ".app"
# The system's zstd, which writes a ``tar_zst`` archive's tar for the unpack,
# and the most of its errors a failure names.
ZSTD_COMMAND = ("zstd", "-dcq")
ZSTD_ERROR_BYTES = 400
# How often, and how far apart, a rename is tried while another process holds
# a file in the tree.
RENAME_BUSY_ATTEMPTS = 5
RENAME_BUSY_WAIT_S = 1.0


def extract_archive(path: str, kind: str, directory: str, *, member: str = "") -> None:
    """Unpack an archive whole into a directory, refusing a path outside it.

    A ``tar_zst`` is read through the system's ``zstd``, which only its
    module's runner asks for.

    Args:
        path: The archive on disk.
        kind: ``tar_gz``, ``zip``, ``dmg``, ``nsis`` or ``tar_zst``.
        directory: Where it is unpacked.
        member: The folder a ``dmg`` holds the program in, relative to the
            image's root, or the folder of a ``zip`` whose files alone are
            unpacked; unread for the other kinds.

    Raises:
        ValueError: For an unknown kind, a member outside the directory, an
            image that does not attach or holds no such folder, an
            installer whose archive does not read, or a ``zstd`` that fails.
        tarfile.TarError: When a tarball cannot be read.
        zipfile.BadZipFile: When a zip cannot be read.
        OSError: When the directory cannot be written or a tool cannot run.
    """
    if kind == AGENT_ARTIFACT_KIND_TAR_ZST:
        extract_zstd_tar(path, directory)
        return
    if kind == AGENT_ARTIFACT_KIND_NSIS:
        extract_embedded(path, directory)
        return
    if kind == AGENT_ARTIFACT_KIND_DMG:
        copy_out_of_image(path, member, directory)
        return
    if kind == AGENT_ARTIFACT_KIND_TAR_GZ:
        with tarfile.open(path, "r:*") as archive:
            if hasattr(tarfile, "data_filter"):
                # _data_member checks every member.
                archive.extractall(directory, filter=_data_member)  # nosec B202
                return
            for member in archive.getmembers():
                _check_member(member.name, directory)
                if member.issym() or member.islnk():
                    _check_member(
                        os.path.join(os.path.dirname(member.name), member.linkname),
                        directory,
                    )
            # Every member and link target is checked above.
            archive.extractall(directory)  # nosec B202
    elif kind == AGENT_ARTIFACT_KIND_ZIP:
        with zipfile.ZipFile(path) as archive:
            if member:
                _extract_zip_folder(archive, member, directory)
                return
            links = {}
            for info in archive.infolist():
                _check_member(info.filename, directory)
                if _is_zip_link(info):
                    target = archive.read(info).decode("utf-8")
                    _check_member(
                        os.path.join(os.path.dirname(info.filename), target),
                        directory,
                    )
                    links[info.filename] = target
            archive.extractall(
                directory,
                members=[
                    info for info in archive.infolist() if info.filename not in links
                ],
            )
            for name, target in links.items():
                path = os.path.join(directory, name.rstrip("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                _check_real_path(os.path.dirname(path), directory, name)
                _check_real_path(
                    os.path.join(os.path.dirname(path), target), directory, name
                )
                os.symlink(target, path)
            _keep_zip_modes(archive, directory)
    else:
        raise ValueError(f"unknown archive kind {kind!r}")


def extract_zstd_tar(path: str, directory: str) -> None:
    """Unpack a zstd-compressed tar whole into a directory through the system's ``zstd``.

    ``zstd -dc`` writes the tar to a pipe, which ``tarfile`` reads as a
    stream with the checks of every tarball, so no member lands outside the
    directory and no copy of the tar is written.

    Args:
        path: The archive on disk.
        directory: Where it is unpacked.

    Raises:
        ValueError: For a member outside the directory, or a ``zstd`` that
            exits other than 0.
        tarfile.TarError: When the tar cannot be read.
        OSError: When ``zstd`` cannot run or the directory cannot be written.
    """
    process = subprocess.Popen(
        [*ZSTD_COMMAND, path], stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    try:
        with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
            if hasattr(tarfile, "data_filter"):
                archive.extractall(directory, filter="data")
            else:
                for member in archive:
                    _check_member(member.name, directory)
                    if member.issym() or member.islnk():
                        _check_member(
                            os.path.join(os.path.dirname(member.name), member.linkname),
                            directory,
                        )
                    archive.extract(member, directory)
        while process.stdout.read(1 << 16):
            pass
    except BaseException:
        process.kill()
        process.wait()
        process.stderr.close()
        raise
    finally:
        process.stdout.close()
    said = process.stderr.read()[-ZSTD_ERROR_BYTES:]
    process.stderr.close()
    if process.wait() != 0:
        detail = said.decode("utf-8", "replace").strip()
        raise ValueError(f"zstd failed: {detail or process.returncode}")


def copy_out_of_image(path: str, member: str, directory: str) -> None:
    """Copy one folder out of a macOS disk image attached read-only.

    The image is attached at a mount point of its own with ``hdiutil
    attach -nobrowse -readonly``, the folder's contents are copied with
    ``ditto``, and the image is detached whatever happened. An app bundle,
    a folder whose name ends in ``.app``, is copied whole under its own
    name: macOS opens a bundle by that name.

    Args:
        path: The disk image.
        member: The folder, relative to the image's root.
        directory: Where its contents go, or the bundle.

    Raises:
        ValueError: For a member outside the image, an image that does not
            attach, or a copy that fails.
        OSError: When a tool cannot run.
    """
    parts = [part for part in member.split("/") if part]
    if not parts or any(part in (".", "..") for part in parts):
        raise ValueError(f"the image's folder {member!r} is outside it")
    mount = tempfile.mkdtemp(prefix="neutrino_dmg_")
    try:
        _run_image_tool(
            ["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", mount, path]
        )
        try:
            source = os.path.join(mount, *parts)
            if not os.path.isdir(source):
                raise ValueError(f"the image holds no folder {member}")
            target = directory
            if is_bundle_member(member):
                target = os.path.join(directory, parts[-1])
            _run_image_tool(["ditto", source, target])
        finally:
            with contextlib.suppress(ValueError, OSError):
                _run_image_tool(["hdiutil", "detach", mount])
    finally:
        with contextlib.suppress(OSError):
            os.rmdir(mount)


def unpack_into(path: str, kind: str, directory: str, *, member: str = "") -> None:
    """Unpack an artifact's archive under its directory and seal it.

    An archive whose members all sit under one top directory is unpacked
    without it, so the artifact's files sit directly under the directory;
    one with files at its top, or whose one top directory is a macOS
    bundle, is unpacked as it is. What the directory held before is
    replaced.

    Args:
        path: The archive on disk.
        kind: ``tar_gz``, ``zip``, ``dmg`` or ``nsis``.
        directory: The artifact's directory.
        member: The folder a ``dmg`` holds the program in, or the folder of
            a ``zip`` whose files alone are unpacked.

    Raises:
        ValueError: For an unknown kind or a member outside the directory.
        tarfile.TarError: When a tarball cannot be read.
        zipfile.BadZipFile: When a zip cannot be read.
        OSError: When the directory cannot be written.
    """
    parent = os.path.dirname(directory) or "."
    os.makedirs(parent, mode=0o755, exist_ok=True)
    staging = make_staging(parent)
    try:
        source = _unpacked_top(path, kind, staging, member)
        remove_tree(directory)
        replace_when_free(source, directory)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    seal_tree(directory)


def unpack_beside(path: str, kind: str, directory: str, *, member: str = "") -> list:
    """Unpack an archive's files directly into a directory, each sealed.

    The archive's single top directory is dropped as :func:`unpack_into`
    drops it. Each file or directory it holds replaces its namesake in the
    directory, and everything else the directory holds stays.

    Args:
        path: The archive on disk.
        kind: ``tar_gz``, ``zip``, ``dmg`` or ``nsis``.
        directory: The module's directory, made readable by every account.
        member: The folder a ``dmg`` holds the program in, or the folder of
            a ``zip`` whose files alone are unpacked.

    Returns:
        The paths placed, in name order.

    Raises:
        ValueError: For an unknown kind or a member outside the directory.
        tarfile.TarError: When a tarball cannot be read.
        zipfile.BadZipFile: When a zip cannot be read.
        OSError: When the directory cannot be written.
    """
    os.makedirs(directory, mode=0o755, exist_ok=True)
    os.chmod(directory, 0o755)
    staging = make_staging(directory)
    placed = []
    try:
        source = _unpacked_top(path, kind, staging, member)
        for name in sorted(os.listdir(source)):
            target = os.path.join(directory, name)
            if os.path.isdir(target) and not os.path.islink(target):
                remove_tree(target)
            elif os.path.lexists(target):
                _unseal_file(target)
                os.unlink(target)
            replace_when_free(os.path.join(source, name), target)
            placed.append(target)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    for target in placed:
        if os.path.isdir(target) and not os.path.islink(target):
            seal_tree(target)
        else:
            _seal_file(target)
    return placed


def replace_when_free(source: str, target: str) -> None:
    """Rename a path over another, tried again while another process holds a file in it.

    Args:
        source: The path moved.
        target: Where it goes.

    Raises:
        OSError: When the rename fails, the last try's error once a file
            stayed held through every try.
    """
    for attempt in range(1, RENAME_BUSY_ATTEMPTS + 1):
        try:
            os.replace(source, target)
            return
        except OSError as error:
            is_held = getattr(error, "winerror", None) == win32.ERROR_SHARING_VIOLATION
            if not is_held or attempt == RENAME_BUSY_ATTEMPTS:
                raise
        time.sleep(RENAME_BUSY_WAIT_S)


def make_staging(parent: str) -> str:
    """A new directory to unpack into, beside where the files go.

    It is made with the default mode, so on Windows it takes the access list
    its parent passes down to what is moved out of it.

    Args:
        parent: The directory it is made in.

    Returns:
        Its path.

    Raises:
        OSError: When it cannot be made.
    """
    while True:
        staging = os.path.join(parent, STAGING_PREFIX + secrets.token_hex(8))
        try:
            os.mkdir(staging)
        except FileExistsError:
            continue
        return staging


def is_bundle_member(member: str) -> bool:
    """Whether the folder a disk image's artifact names is an app bundle. Pure.

    Args:
        member: The folder, relative to the image's root.

    Returns:
        True when its last part ends in ``.app``.
    """
    parts = [part for part in str(member or "").split("/") if part]
    return bool(parts) and parts[-1].endswith(BUNDLE_SUFFIX)


def _unpacked_top(path: str, kind: str, staging: str, member: str = "") -> str:
    """Unpack into staging and answer where the archive's files sit there."""
    extract_archive(path, kind, staging, member=member)
    names = os.listdir(staging)
    if len(names) == 1 and not names[0].endswith(BUNDLE_SUFFIX):
        top = os.path.join(staging, names[0])
        if os.path.isdir(top) and not os.path.islink(top):
            return top
    return staging


def _seal_file(path: str) -> None:
    """Make one file the agent's own account's and take away its write bits."""
    if os.path.islink(path):
        return
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        os.chown(path, 0, 0)
    os.chmod(path, stat.S_IMODE(os.stat(path).st_mode) & ~0o222)


def seal_tree(directory: str) -> None:
    """Make a tree the agent's own account's and take away every write bit.

    Args:
        directory: The tree's root.

    Raises:
        OSError: When an owner or a mode cannot be changed.
    """
    is_root = hasattr(os, "geteuid") and os.geteuid() == 0
    for parent, directories, files in os.walk(directory):
        for name in [*directories, *files]:
            path = os.path.join(parent, name)
            if os.path.islink(path):
                if is_root:
                    os.lchown(path, 0, 0)
                continue
            if is_root:
                os.chown(path, 0, 0)
            mode = stat.S_IMODE(os.stat(path).st_mode)
            os.chmod(path, mode & ~0o222)
    if is_root:
        os.chown(directory, 0, 0)
    os.chmod(directory, 0o555)


def remove_tree(path: str) -> None:
    """Delete a tree, giving its owner the write bits sealing took first.

    On Windows a file with no write bit has the read-only attribute and
    cannot be deleted, so each file gets its owner's write bit back first.
    A folder whose mode the system will not change is removed as it is: on
    macOS an app bundle a person opened carries ``com.apple.macl``, which
    refuses a chmod even to root and lets the removal through.

    Args:
        path: The tree's root; nothing happens when it is not there.
    """
    for parent, directories, files in os.walk(path):
        for name in directories:
            child = os.path.join(parent, name)
            if not os.path.islink(child):
                _unseal_folder(child)
        for name in files:
            _unseal_file(os.path.join(parent, name))
    if os.path.isdir(path) and not os.path.islink(path):
        _unseal_folder(path)
    shutil.rmtree(path, ignore_errors=True)


def _unseal_folder(path: str) -> None:
    """Give one folder its owner's bits back; a folder that refuses keeps its mode."""
    with contextlib.suppress(PermissionError):
        os.chmod(path, stat.S_IMODE(os.stat(path).st_mode) | 0o700)


def _unseal_file(path: str) -> None:
    """Give one file its owner's write bit back, which clears Windows' read-only attribute."""
    if os.path.islink(path):
        return
    with contextlib.suppress(OSError):
        os.chmod(path, stat.S_IMODE(os.stat(path).st_mode) | stat.S_IWRITE)


def _extract_zip_folder(archive: zipfile.ZipFile, member: str, directory: str) -> None:
    """Unpack the files directly in one folder of a zip into a directory, and nothing else of it.

    Raises:
        ValueError: For a folder that holds no file, or a name outside the
            directory.
        OSError: When a file cannot be written.
    """
    folder = member.strip("/") + "/"
    infos = [
        info
        for info in archive.infolist()
        if info.filename.startswith(folder)
        and info.filename[len(folder) :]
        and "/" not in info.filename[len(folder) :]
    ]
    if not infos:
        raise ValueError(f"the archive holds no files in {member}")
    for info in infos:
        name = info.filename[len(folder) :]
        _check_member(name, directory)
        target = os.path.join(directory, name)
        with archive.open(info) as source, open(target, "wb") as written:
            shutil.copyfileobj(source, written)
        mode = (info.external_attr >> 16) & 0o777
        if mode:
            os.chmod(target, mode)


def _keep_zip_modes(archive: zipfile.ZipFile, directory: str) -> None:
    """Give each unpacked member the permission bits its zip entry names.

    An entry with no Unix mode keeps the mode the unpack gave it, and a
    link keeps its own; no mode reaches what a link names. Setuid, setgid
    and sticky bits are dropped.
    """
    for info in archive.infolist():
        mode = (info.external_attr >> 16) & 0o777
        path = os.path.join(directory, info.filename)
        if not mode or _is_zip_link(info) or os.path.islink(path.rstrip("/")):
            continue
        _check_real_path(path, directory, info.filename)
        os.chmod(path, mode)


def _is_zip_link(info: zipfile.ZipInfo) -> bool:
    """Whether a zip entry is a symbolic link, by the Unix mode a macOS zip writes."""
    return stat.S_ISLNK(info.external_attr >> 16)


def _data_member(member, path: str):
    """``tarfile``'s data filter, a relative link's target judged from the link's own folder.

    The data filter of some Python releases, Ubuntu 22.04's 3.10.12 among
    them, judges a relative link's target from the archive's top.

    Raises:
        ValueError: For a link whose target lands outside the directory.
        tarfile.FilterError: For a member the data filter refuses.
    """
    if not member.issym() or os.path.isabs(member.linkname):
        return tarfile.data_filter(member, path)
    _check_member(os.path.join(os.path.dirname(member.name), member.linkname), path)
    filtered = tarfile.data_filter(member.replace(linkname=""), path)
    return filtered.replace(linkname=member.linkname) if filtered is not None else None


def _check_member(name: str, directory: str) -> None:
    """Refuse an archive member that would land outside the directory."""
    root = os.path.realpath(directory)
    target = os.path.realpath(os.path.join(directory, name))
    if target != root and not target.startswith(root + os.sep):
        raise ValueError(f"the archive names a path outside it: {name}")


def _check_real_path(path: str, directory: str, name: str) -> None:
    """Refuse a path whose real place, its links followed, is outside the directory.

    Raises:
        ValueError: When it is.
    """
    root = os.path.realpath(directory)
    target = os.path.realpath(path)
    if target != root and not target.startswith(root + os.sep):
        raise ValueError(f"the archive names a path outside it: {name}")


def _run_image_tool(command: list) -> None:
    """Run one of macOS's disk image tools; a failure is a ValueError with its last words.

    Raises:
        ValueError: When the tool exits other than 0 or does not finish.
        OSError: When it cannot run.
    """
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=DMG_STEP_TIMEOUT_S
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"{command[0]} did not finish") from error
    if result.returncode != 0:
        said = (result.stderr or result.stdout or "").strip()[-200:]
        raise ValueError(
            f"{command[0]} {command[1]} failed: {said or result.returncode}"
        )
