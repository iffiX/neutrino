"""Moving a person's Ollama models into the module's own models folder.

Both folders hold Ollama's one layout, ``blobs/`` and ``manifests/``, so a
model moves as its files. Each entry is renamed where both folders share a
filesystem, and copied then deleted where they do not. A file of the same
name already in the module's folder stays, and the person's is dropped: a
blob's name is its digest, and a manifest the module already holds is the
module's. A link or junction is never followed: it is skipped, and what it
points at stays where it is. The emptied folder is deleted entry by entry
inside each folder's open descriptor or on each entry's own handle.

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

# The attribute Windows marks a junction or a link with.
REPARSE_ATTRIBUTE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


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
        owner: ``(uid, gid)`` each moved entry is given, by its own link;
            None leaves the owner as it is.
        rename: Renames one entry, raising ``OSError`` with ``EXDEV`` across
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
    moved = _merge(source, target, owner, rename)
    with contextlib.suppress(OSError):
        remove_data_tree(source, left=[])
    return moved


def _merge(source: str, target: str, owner, rename) -> int:
    """One level of the merge."""
    moved = 0
    for name in sorted(os.listdir(source)):
        here = os.path.join(source, name)
        there = os.path.join(target, name)
        held = os.lstat(here)
        if is_link(held):
            continue
        try:
            found = os.lstat(there)
        except FileNotFoundError:
            found = None
        if stat.S_ISDIR(held.st_mode):
            if found is None:
                moved += _move(here, there, owner, rename, is_dir=True)
            elif stat.S_ISDIR(found.st_mode) and not is_link(found):
                moved += _merge(here, there, owner, rename)
            continue
        if stat.S_ISREG(held.st_mode) and found is None:
            moved += _move(here, there, owner, rename, is_dir=False)
    return moved


def _move(here: str, there: str, owner, rename, *, is_dir: bool) -> int:
    """Move one entry, a copy and a delete across filesystems; the files it held."""
    try:
        rename(here, there)
    except OSError as error:
        if error.errno != errno.EXDEV:
            raise
        if is_dir:
            os.makedirs(there)
            count = _merge(here, there, owner, rename)
            shutil.rmtree(here, ignore_errors=True)
            _give(there, owner)
            return count
        shutil.copy2(here, there, follow_symlinks=False)
        os.unlink(here)
    if is_dir:
        _drop_links(there)
    _give_tree(there, owner)
    return _count_files(there)


def _drop_links(path: str) -> None:
    """Delete every link and junction a moved folder carried, as itself."""
    for parent, directories, files in os.walk(path):
        for name in list(directories) + files:
            entry = os.path.join(parent, name)
            if not is_link(os.lstat(entry)):
                continue
            if name in directories:
                directories.remove(name)
            try:
                os.unlink(entry)
            except (IsADirectoryError, PermissionError):
                os.rmdir(entry)


def _give(path: str, owner) -> None:
    """Give one entry to the owner, by its own link."""
    if owner is not None and hasattr(os, "lchown"):
        os.lchown(path, owner[0], owner[1])


def _give_tree(path: str, owner) -> None:
    """Give an entry and everything under it to the owner, following no link."""
    if owner is None:
        return
    _give(path, owner)
    if not os.path.isdir(path) or os.path.islink(path):
        return
    for parent, directories, files in os.walk(path):
        for name in directories + files:
            _give(os.path.join(parent, name), owner)


def _count_files(path: str) -> int:
    """How many files an entry holds, itself when it is one."""
    if not os.path.isdir(path) or os.path.islink(path):
        return 1
    return sum(len(files) for _parent, _directories, files in os.walk(path))
