"""The data a module holds, which an uninstall deletes only where the person checked it.

A module's row reports ``data_paths``, one ``{id, kind, path, account}``
each, ``size_bytes`` beside where the agent knows it without a walk:

| ``kind`` | ``path`` | Deleted |
| --- | --- | --- |
| ``data`` | the module's data directory under the state root, ``<module>_data``, what its parts leave; a part of it a module offers apart, as Ollama's models; or a container's named volume | by root, following no link or junction out of it |
| ``account_data`` | an account's Neutrino folder for the module, ``account`` the account | as the account on Linux and macOS; on Windows by SYSTEM once no level of the path is a junction or a link |
| ``service_account`` | the home of an account the module made, ``account`` the account | by the runner, the system's own tool |

Nothing else is ever reported, so an uninstall deletes nothing outside
Neutrino's own folders and accounts.

Not pure: reads the account database and deletes folders.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import functools
import os
import shutil
import stat
import sys
import time

from neutrino_agent.modules.shared.conflict import is_plain_path
from neutrino_agent.modules.shared.subprocess_run import run as run_command

try:
    import pwd
except ImportError:  # Windows has no account database module.
    pwd = None

DATA_KIND_DATA = "data"
DATA_KIND_ACCOUNT = "account_data"
DATA_KIND_SERVICE_ACCOUNT = "service_account"
# The id of the module's data directory, and the prefixes of the other ids.
DATA_ID_DIR = "data"
DATA_ID_ACCOUNT_PREFIX = "account:"
DATA_ID_SERVICE_ACCOUNT_PREFIX = "service_account:"
DATA_ID_VOLUME_PREFIX = "volume:"
# The module's data directory's name under the state root: its own name and
# this suffix.
DATA_DIR_SUFFIX = "_data"
# The most entries a removal names, in its failure or in the log.
DATA_LEFT_LINES = 10
# Each system's per-account Neutrino tree below the home.
ACCOUNT_TREE_PARTS = {
    "linux": (".local", "share", "neutrino", "agent"),
    "darwin": ("Library", "Application Support", "Neutrino", "agent"),
    "windows": ("AppData", "Local", "Neutrino", "agent"),
}
# The least uid of a person's account, by system.
FIRST_UIDS = {"linux": 1000, "darwin": 501}
# The uid of nobody, which is no person's.
NOBODY_UID = 65534
# How long Windows' answer that a service's account stands is believed.
ACCOUNT_READ_TTL_S = 60.0
# The shells of an account nobody logs in with.
NO_LOGIN_SHELLS = ("false", "nologin")
# The folders under Windows' profiles folder that are no account's.
WINDOWS_SHARED_PROFILES = ("All Users", "Default", "Default User", "Public")


def data_path(
    path_id: str, kind: str, path: str, *, account: str = "", size_bytes=None
) -> dict:
    """One entry of a row's ``data_paths``. Pure.

    Args:
        path_id: The id the uninstall names it by.
        kind: ``data``, ``account_data`` or ``service_account``.
        path: The folder, the volume or the account's name.
        account: The account an ``account_data`` entry belongs to.
        size_bytes: Its size, None when unknown.

    Returns:
        ``{id, kind, path, account}``, with ``size_bytes`` when known.
    """
    held = {"id": path_id, "kind": kind, "path": path, "account": account}
    if size_bytes is not None:
        held["size_bytes"] = int(size_bytes)
    return held


def account_data_dir(home: str, os_name: str, module: str, join=os.path.join) -> str:
    """An account's Neutrino folder for one module. Pure.

    Args:
        home: The account's home.
        os_name: ``linux``, ``darwin`` or ``windows``.
        module: The module's name.
        join: Joins path parts the system's way.

    Returns:
        The folder.
    """
    return join(home, *ACCOUNT_TREE_PARTS[os_name], module)


def people_homes(os_name: str, users_dir: str = "") -> list:
    """Every account a person logs in with, and its home.

    Args:
        os_name: ``linux``, ``darwin`` or ``windows``.
        users_dir: Windows' profiles folder; empty reads it from
            ``PUBLIC``'s parent.

    Returns:
        ``(account, home)`` pairs, by account.
    """
    if os_name == "windows":
        root = users_dir or os.path.dirname(
            os.environ.get("PUBLIC", "C:\\Users\\Public")
        )
        try:
            names = sorted(os.listdir(root))
        except OSError:
            return []
        return [
            (name, os.path.join(root, name))
            for name in names
            if name not in WINDOWS_SHARED_PROFILES
            and os.path.isdir(os.path.join(root, name))
        ]
    if pwd is None:
        return []
    first = FIRST_UIDS.get(os_name, FIRST_UIDS["linux"])
    return sorted(
        (entry.pw_name, entry.pw_dir)
        for entry in pwd.getpwall()
        if entry.pw_uid >= first
        and entry.pw_uid != NOBODY_UID
        and not entry.pw_shell.endswith(NO_LOGIN_SHELLS)
        and entry.pw_dir
    )


def is_service_account(account: str) -> bool:
    """Whether an account stands in the account database. Off Windows only.

    Args:
        account: The account's name.

    Returns:
        True while it stands; False on Windows.
    """
    if pwd is None:
        return False
    try:
        pwd.getpwnam(account)
    except KeyError:
        return False
    return True


def delete_service_account(os_name: str, account: str, run=run_command) -> None:
    """Delete an account a module made, and its group on Linux.

    Args:
        os_name: ``linux`` or ``darwin``.
        account: The account's name.
        run: Runs one command as :func:`subprocess_run.run` does.

    Raises:
        OSError: When the account stands afterwards.
    """
    if os_name == "darwin":
        run(["dscl", ".", "-delete", f"/Users/{account}"], is_checked=False)
    else:
        run(["userdel", account], is_checked=False)
        run(["groupdel", account], is_checked=False)
    if is_service_account(account):
        raise OSError(f"the account {account} stays")


class ServiceAccountData:
    """What a runner whose service runs as an account of its own reports and deletes of that account.

    The runner holds ``_platform`` and ``_applier``, whose ``account`` names
    the account, and on Windows whose ``has_account`` and ``remove_account``
    read and delete it.
    """

    def service_accounts(self) -> list:
        """The service's account while it stands, and its home.

        Returns:
            ``[(account, home)]``, the home empty on Windows; empty while the
            account is not there.
        """
        account = str(getattr(self._applier, "account", "") or "")
        if not account:
            return []
        if self._platform.os_name == "windows":
            now = time.monotonic()
            held = getattr(self, "_account_read", None)
            if held is None or now - held[0] >= ACCOUNT_READ_TTL_S:
                held = (now, bool(self._applier.has_account()))
                self._account_read = held
            return [(account, "")] if held[1] else []
        if not is_service_account(account):
            return []
        return [(account, pwd.getpwnam(account).pw_dir)]

    def remove_service_account(self, account: str) -> None:
        """Delete the service's account.

        Args:
            account: Its name.

        Raises:
            OSError: When the account stands afterwards.
        """
        if account != getattr(self._applier, "account", ""):
            return
        if self._platform.os_name == "windows":
            self._applier.remove_account()
            self._account_read = None
            return
        if is_service_account(account):
            delete_service_account(self._platform.os_name, account)


def is_plain_dir(path: str) -> bool:
    """Whether a path is a folder that is no link and no junction."""
    try:
        held = os.lstat(path)
    except OSError:
        return False
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return (
        stat.S_ISDIR(held.st_mode)
        and not stat.S_ISLNK(held.st_mode)
        and not getattr(held, "st_file_attributes", 0) & reparse
    )


def remove_data_tree(path: str, *, keep=(), left=None) -> None:
    """Delete one folder of a module's data, following no link or junction out of it.

    A link or a junction inside is deleted as itself, never what it points
    at; a folder that is itself one, or stands below one, is left. A file
    the read-only attribute keeps is given its owner's write bit and deleted
    again. Each folder ``keep`` names below it stays, with the folders that
    lead to it.

    Args:
        path: The folder; nothing happens when it is not there.
        keep: Folders below it that stay.
        left: A list that takes ``(path, error)`` for each entry the system
            refuses to delete, the rest deleted all the same; None raises at
            the first.

    Raises:
        OSError: When the folder stands below a link or a junction, or, with
            no ``left``, an entry cannot be deleted.
    """
    if not os.path.lexists(path):
        return
    if not is_plain_path(path) or not is_plain_dir(path):
        raise OSError(f"{path} is a link or stands below one")
    kept = [os.path.normcase(os.path.abspath(folder)) for folder in keep]
    _remove_less(os.path.abspath(path), kept, left)


def innermost_left(left: list) -> list:
    """The entries of a removal's ``left`` that no other entry lies inside. Pure.

    Args:
        left: ``(path, error)`` pairs, as :func:`remove_data_tree` fills them.

    Returns:
        The pairs whose path holds none of the others' paths, in their order.
    """
    paths = [held for held, _error in left]
    return [
        (held, error)
        for held, error in left
        if not any(other.startswith(held + os.sep) for other in paths)
    ]


def _remove_less(path: str, kept: list, left) -> None:
    """Delete one folder, or, where a kept folder lies below it, everything in it but the way to that folder."""
    here = os.path.normcase(path)
    if here in kept:
        return
    handler = functools.partial(_writable_again, left=left)
    if not any(folder.startswith(here + os.sep) for folder in kept):
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=handler)
        else:
            shutil.rmtree(path, onerror=handler)
        return
    for name in os.listdir(path):
        child = os.path.join(path, name)
        if is_plain_dir(child):
            _remove_less(child, kept, left)
            continue
        try:
            _remove_entry(child)
        except OSError as error:
            if left is None:
                raise
            left.append((child, str(error)))


def _remove_entry(path: str) -> None:
    """Delete one file, link or junction, as itself."""
    held = os.lstat(path)
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    is_reparse = stat.S_ISLNK(held.st_mode) or bool(
        getattr(held, "st_file_attributes", 0) & reparse
    )
    try:
        os.unlink(path)
    except (IsADirectoryError, PermissionError):
        if is_reparse:
            os.rmdir(path)
            return
        os.chmod(path, stat.S_IMODE(held.st_mode) | stat.S_IWRITE)
        os.unlink(path)


def _writable_again(function, path: str, _error, *, left=None) -> None:
    """Give one entry rmtree could not delete its owner's write bit, by its own link, and delete it again; with ``left``, note what still stays."""
    try:
        held = os.lstat(path)
        if stat.S_ISLNK(held.st_mode):
            raise OSError(f"could not delete {path}")
        os.chmod(path, stat.S_IMODE(held.st_mode) | stat.S_IWRITE)
        function(path)
    except OSError as error:
        if left is None:
            raise
        left.append((path, str(error)))
