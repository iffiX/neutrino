"""Moving a person's Ollama models into the module's own models folder.

Both folders hold Ollama's one layout, ``blobs/`` and ``manifests/``, so a
model moves as its files. Each file is renamed where both folders share a
filesystem, and copied then deleted where they do not; each folder the
target lacks is made anew in it. A file of the same name already in the
module's folder stays, and the person's is dropped: a blob's name is its
digest, and a manifest the module already holds is the module's. A link or
junction is never followed: it is skipped, and what it points at stays
where it is, and a file with a second name is skipped too.

The person's folder is one its account can change while the move runs, so
nothing in it is reached by path. On Linux and macOS each folder is opened
with ``O_NOFOLLOW`` below the descriptor of the one above it, and each file
is renamed, read and deleted by name inside its folder's descriptor; an
entry that is no plain file once it stands in the target is deleted there.
On Windows each entry is opened on a handle Windows resolves to the path
asked and moved on that handle (:class:`WindowsPlainFiles`). The emptied
folder is deleted the same way.

Not pure: moves and deletes files.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import errno
import os
import shutil
import stat

from neutrino_agent.modules.shared.data_paths import remove_data_tree
from neutrino_agent.modules.shared.handle_walk import (
    WALK_DIR_FLAGS,
    WALK_FILE_FLAGS,
    open_dir,
    remove_entry_at,
)

# The attribute Windows marks a junction or a link with.
REPARSE_ATTRIBUTE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
# The mode of a folder made in the target, and how a copied file is made.
MODELS_DIR_MODE = 0o755
COPY_FLAGS = (
    os.O_WRONLY
    | os.O_CREAT
    | os.O_EXCL
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_CLOEXEC", 0)
)
COPY_CHUNK_BYTES = 1 << 20


def is_link(status) -> bool:
    """Whether an entry's ``lstat`` is a link or a junction. Pure."""
    return stat.S_ISLNK(status.st_mode) or bool(
        getattr(status, "st_file_attributes", 0) & REPARSE_ATTRIBUTE
    )


def merge_models(source: str, target: str, *, owner=None, rename=os.rename) -> int:
    """Move every model file from one folder into another, the target's own winning.

    Args:
        source: The person's models folder.
        target: The module's models folder, made when missing.
        owner: ``(uid, gid)`` each moved file and each folder made is given,
            on its own descriptor; None leaves the owner as it is.
        rename: Renames one entry as ``os.rename`` does with ``src_dir_fd``
            and ``dst_dir_fd``, raising ``OSError`` with ``EXDEV`` across
            filesystems; ``os.rename`` unless told otherwise.

    Returns:
        How many files moved.

    Raises:
        OSError: When a file cannot be moved or the source not removed.
    """
    try:
        held = os.lstat(source)
    except FileNotFoundError:
        return 0
    if is_link(held) or not stat.S_ISDIR(held.st_mode):
        return 0
    os.makedirs(target, exist_ok=True)
    if os.name == "nt":
        from neutrino_agent.platforms.windows_folder import WindowsPlainFiles

        moved = WindowsPlainFiles().merge_into(source, target)
    else:
        try:
            source_fd = open_dir(os.path.abspath(source))
        except OSError as error:
            if error.errno in (errno.ELOOP, errno.ENOTDIR):
                return 0
            raise
        try:
            target_fd = open_dir(os.path.abspath(target))
            try:
                moved = _merge(source_fd, target_fd, owner, rename)
            finally:
                os.close(target_fd)
        finally:
            os.close(source_fd)
    with contextlib.suppress(OSError):
        remove_data_tree(source, left=[])
    return moved


def _merge(source_fd: int, target_fd: int, owner, rename) -> int:
    """One level of the merge, both folders held open."""
    moved = 0
    for name in sorted(os.listdir(source_fd)):
        try:
            held = os.stat(name, dir_fd=source_fd, follow_symlinks=False)
        except FileNotFoundError:
            continue
        found = _status_at(target_fd, name)
        if stat.S_ISDIR(held.st_mode):
            if found is not None and not stat.S_ISDIR(found.st_mode):
                continue
            moved += _merge_folder(name, source_fd, target_fd, owner, rename, found)
        elif stat.S_ISREG(held.st_mode) and found is None:
            moved += _move_file(name, source_fd, target_fd, owner, rename)
    return moved


def _merge_folder(name, source_fd, target_fd, owner, rename, found) -> int:
    """Merge one folder of the source into the target's folder of its name, made when missing."""
    try:
        below_source = os.open(name, WALK_DIR_FLAGS, dir_fd=source_fd)
    except OSError:
        return 0
    try:
        if found is None:
            os.mkdir(name, MODELS_DIR_MODE, dir_fd=target_fd)
        below_target = os.open(name, WALK_DIR_FLAGS, dir_fd=target_fd)
        try:
            count = _merge(below_source, below_target, owner, rename)
            if found is None and owner is not None:
                os.fchown(below_target, owner[0], owner[1])
        finally:
            os.close(below_target)
    finally:
        os.close(below_source)
    return count


def _move_file(name: str, source_fd: int, target_fd: int, owner, rename) -> int:
    """Move one file by name between two open folders; 0 when what arrived is no plain file of one name."""
    try:
        rename(name, name, src_dir_fd=source_fd, dst_dir_fd=target_fd)
    except FileNotFoundError:
        return 0
    except OSError as error:
        if error.errno != errno.EXDEV:
            raise
        if not _copy_file(name, source_fd, target_fd):
            return 0
        os.unlink(name, dir_fd=source_fd)
    try:
        descriptor = os.open(name, WALK_FILE_FLAGS, dir_fd=target_fd)
    except OSError:
        remove_entry_at(target_fd, name)
        return 0
    try:
        arrived = os.fstat(descriptor)
        if not stat.S_ISREG(arrived.st_mode) or arrived.st_nlink > 1:
            remove_entry_at(target_fd, name)
            return 0
        if owner is not None:
            os.fchown(descriptor, owner[0], owner[1])
    finally:
        os.close(descriptor)
    return 1


def _copy_file(name: str, source_fd: int, target_fd: int) -> bool:
    """Copy one file by name between two open folders; False when it is no plain file of one name."""
    try:
        source = os.open(name, WALK_FILE_FLAGS, dir_fd=source_fd)
    except OSError:
        return False
    try:
        held = os.fstat(source)
        if not stat.S_ISREG(held.st_mode) or held.st_nlink > 1:
            return False
        copy = os.open(name, COPY_FLAGS, stat.S_IMODE(held.st_mode), dir_fd=target_fd)
        with open(source, "rb", closefd=False) as reading, open(copy, "wb") as writing:
            shutil.copyfileobj(reading, writing, COPY_CHUNK_BYTES)
            writing.flush()
            os.utime(writing.fileno(), ns=(held.st_atime_ns, held.st_mtime_ns))
    finally:
        os.close(source)
    return True


def _status_at(folder: int, name: str):
    """An entry's own status inside an open folder; None when it is not there."""
    try:
        return os.stat(name, dir_fd=folder, follow_symlinks=False)
    except FileNotFoundError:
        return None
