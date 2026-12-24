"""A share's CIFS mount on Linux, made by the client daemon for the holder.

One request is one JSON object with a ``verb``:

    {"verb": "mount", "share", "port", "location", "user", "password"}
    {"verb": "unmount", "location"}

The server is always ``127.0.0.1`` at the port given, the holder's forward:
a request names no host, and one carrying a field its verb does not take is
refused.
The login is written to a file only root reads in the daemon's run
directory and deleted once ``mount.cifs`` has ended. The options are fixed
words, the holder's uid and gid, the port and the file's path, and they end
with ``nosuid,nodev``. The location is opened from the holder's home one
directory at a time, never through a link, and must be an empty directory
the holder owns. ``mount.cifs`` is given the open directory, and the mount
table is read afterwards: a mount that is not a CIFS mount of that share on
that directory is unmounted at once. An unmount opens the location the same
way and unmounts only a CIFS mount of ``127.0.0.1`` there.

A refusal is ``{"code", "params"}``.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import ctypes
import datetime
import os
import re
import shutil
import stat
import subprocess
import threading

try:
    import pwd
except ImportError:  # Windows has no account database module.
    pwd = None

from neutrino_client.constants import (
    CLIENT_MOUNT_CREDENTIALS_NAME,
    CLIENT_MOUNT_SHARE_HOST,
    CLIENT_MOUNT_TIMEOUT_S,
)

VERB_MOUNT = "mount"
VERB_UNMOUNT = "unmount"
# The fields each request may carry. A request with any other, a ``host``
# among them, is refused.
MOUNT_FIELDS = ("verb", "share", "port", "location", "user", "password")
UNMOUNT_FIELDS = ("verb", "location")
CIFS_TYPE = "cifs"
CIFS_HELPER = "mount.cifs"
# Where the distributions put the helper; also the helper's whole PATH.
CIFS_HELPER_PATH = "/sbin:/usr/sbin:/bin:/usr/bin"
# The helper's environment: its messages in English, which the errno is
# read from.
CIFS_HELPER_ENVIRONMENT = {"PATH": CIFS_HELPER_PATH, "LC_ALL": "C"}
# The two options every mount ends with.
MOUNT_FIXED_OPTIONS = ("nosuid", "nodev")
PORT_MIN = 1
PORT_MAX = 65535
# What a share's name may be: no path separator, no control character and
# no comma. ``mount.cifs`` reads a comma as the start of an option.
SHARE_NAME_PATTERN = re.compile(r"[^\x00-\x1f\x7f/\\,]{1,255}")
# What a user name may be: no control character, and none of the three
# characters ``mount.cifs`` reads as the start of an option, a password or
# a value in its credentials file.
USER_PATTERN = re.compile(r"[^\x00-\x1f\x7f,%=]{1,255}")
# What a password may be: one line.
PASSWORD_PATTERN = re.compile(r"[^\x00\r\n]{0,1024}")
# What ``mount.cifs`` prints for a failure: ``mount error(13): Permission
# denied``. The number is the errno the kernel answered with.
MOUNT_ERROR_PATTERN = re.compile(r"mount error\((\d+)\)")
# The errnos the kernel answers a share mount with. EACCES is both a
# rejected login and a share this account may not use; the kernel log tells
# them apart.
ERRNO_ACCESS = 13
ERRNO_CODES = {
    6: "share_not_found",  # ENXIO: no share by that name
    2: "share_unreachable",  # ENOENT: the host did not answer
    110: "share_unreachable",  # ETIMEDOUT
    111: "share_unreachable",  # ECONNREFUSED
    113: "share_unreachable",  # EHOSTUNREACH
}
# The kernel's line for a session setup the server rejected, the result of
# a wrong user name or password.
KERNEL_LOGIN_REJECTED_MARK = "Send error in SessSetup"
KERNEL_LOG_COMMAND = ["journalctl", "-k", "-o", "cat", "--no-pager", "--since"]
KERNEL_LOG_TIMEOUT_S = 10
MOUNT_TABLE_PATH = "/proc/self/mountinfo"
# How the kernel names an open file's own path and its mount.
OPEN_FILE_PATH = "/proc/self/fd/{fd}"
OPEN_FILE_FACTS_PATH = "/proc/self/fdinfo/{fd}"
OPEN_FILE_MOUNT_KEY = "mnt_id:"
# The octal escapes the mount table writes a space, a tab, a line end and a
# backslash as.
MOUNT_TABLE_ESCAPE = re.compile(r"\\([0-7]{3})")
# umount2's flag that refuses a link as the last part of its path.
UMOUNT_NOFOLLOW = 8
# How a directory is opened: the home through its own path, every part
# below it never through a link, and a mounted share without reading it.
OPEN_DIRECTORY_FLAGS = getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0)
HOME_FLAGS = os.O_RDONLY | OPEN_DIRECTORY_FLAGS
PART_FLAGS = HOME_FLAGS | getattr(os, "O_NOFOLLOW", 0)
SHARE_ROOT_FLAGS = (
    getattr(os, "O_PATH", 0) | OPEN_DIRECTORY_FLAGS | getattr(os, "O_NOFOLLOW", 0)
)
# The most a refusal's detail carries.
DETAIL_LIMIT_CHARS = 200


def mount_options(*, credentials_path: str, uid: int, gid: int, port: int) -> str:
    """The option string of a mount.

    Args:
        credentials_path: The daemon's own credentials file.
        uid: The holder's uid.
        gid: The holder's gid.
        port: The port of the holder's forward.

    Returns:
        ``credentials=<file>,uid=<uid>,gid=<gid>,port=<port>,nosuid,nodev``.
    """
    words = [
        f"credentials={credentials_path}",
        f"uid={int(uid)}",
        f"gid={int(gid)}",
        f"port={int(port)}",
        *MOUNT_FIXED_OPTIONS,
    ]
    return ",".join(words)


def relative_parts(home: str, location: str) -> "list | None":
    """The directory names from a home down to a location inside it.

    Args:
        home: The holder's home, absolute.
        location: The location, absolute, as the home or the home's real
            path spells its start.

    Returns:
        The names in order; None for a location that is not absolute, is
        not below the home, or names ``.`` or ``..``.
    """
    if not isinstance(location, str) or not location.startswith("/"):
        return None
    if "\x00" in location:
        return None
    parts = [part for part in location.split("/") if part]
    if any(part in (".", "..") for part in parts):
        return None
    for root in (home, os.path.realpath(home)):
        root_parts = [part for part in root.split("/") if part]
        if len(parts) > len(root_parts) and parts[: len(root_parts)] == root_parts:
            return parts[len(root_parts) :]
    return None


def read_mount_table(path: str = MOUNT_TABLE_PATH) -> list:
    """The mount table of this process, as the kernel prints it.

    Args:
        path: The table's file.

    Returns:
        ``{"id", "parent_id", "location", "options", "type", "source"}`` per
        mount, in the table's order; empty when the file cannot be read.
    """
    try:
        with open(path, "r", encoding="utf-8", errors="surrogateescape") as stream:
            lines = stream.readlines()
    except OSError:
        return []
    rows = []
    for line in lines:
        fields = line.split()
        if "-" not in fields:
            continue
        tail = fields[fields.index("-") + 1 :]
        if len(fields) < 6 or len(tail) < 2:
            continue
        rows.append(
            {
                "id": fields[0],
                "parent_id": fields[1],
                "location": _unescaped(fields[4]),
                "options": fields[5].split(","),
                "type": tail[0],
                "source": _unescaped(tail[1]),
            }
        )
    return rows


def _unescaped(field: str) -> str:
    """A field of the mount table with its octal escapes turned back."""
    return MOUNT_TABLE_ESCAPE.sub(_escape_character, field)


def _escape_character(match) -> str:
    return chr(int(match.group(1), 8))


def _refusal(code: str, params: "dict | None" = None) -> dict:
    return {"code": code, "params": dict(params or {})}


def _close(*descriptors) -> None:
    """Close each open descriptor; -1 names none."""
    for descriptor in descriptors:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass


def _account_of(uid: int):
    """The ``pwd`` entry of a uid; None for an unknown one."""
    if pwd is None:
        return None
    try:
        return pwd.getpwuid(uid)
    except KeyError:
        return None


def _umount2(path: str, flags: int) -> None:
    """``umount2`` on a path.

    Raises:
        OSError: With the kernel's errno when it refuses.
    """
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.umount2(os.fsencode(path), ctypes.c_int(flags)) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


class ShareMountRoot:
    """CIFS mounts and unmounts for the holder, as root."""

    def __init__(
        self,
        *,
        run_dir: str,
        log=print,
        run_command=None,
        account_of=None,
        read_table=None,
        unmount_path=None,
    ):
        """
        Args:
            run_dir: The daemon's run directory, root's own, where the
                credentials file of a mount lives while it runs.
            log: Callable used for progress messages; it never sees a login.
            run_command: The ``subprocess.run`` that runs ``mount.cifs`` and
                reads the kernel log; None is the real one.
            account_of: ``account_of(uid)`` returns the account's ``pwd``
                entry, or None for an unknown uid; None reads the system's.
            read_table: Returns the mount table as :func:`read_mount_table`
                does; None is that function.
            unmount_path: ``unmount_path(path, flags)`` is ``umount2``,
                raising OSError for a refusal; None is the system's.
        """
        self._run_dir = run_dir
        self._credentials_path = os.path.join(run_dir, CLIENT_MOUNT_CREDENTIALS_NAME)
        self._log = log
        self._run_command = run_command if run_command is not None else subprocess.run
        self._account_of = account_of if account_of is not None else _account_of
        self._read_table = read_table if read_table is not None else read_mount_table
        self._unmount_path = unmount_path if unmount_path is not None else _umount2
        # One mount at a time: a mount owns the credentials file.
        self._lock = threading.Lock()

    def sweep(self) -> None:
        """Delete the credentials file a daemon that was killed left."""
        self._delete_credentials()

    def mount(self, request: dict, holder: dict) -> "dict | None":
        """Mount a share of the holder's forward at a location of the holder's.

        Args:
            request: ``{share, port, location, user, password}``.
            holder: The holding client's peer, with its ``uid``.

        Returns:
            None once the share is mounted; else a refusal:
            ``mount_request_invalid {field}``, ``mountpoint_invalid``,
            ``mountpoint_not_empty``, ``mount_tooling_missing``,
            ``share_login_rejected``, ``share_access_denied``,
            ``share_not_found``, ``share_unreachable`` or ``mount_failed
            {detail}``.
        """
        for field in request:
            if field not in MOUNT_FIELDS:
                return _refusal("mount_request_invalid", {"field": str(field)[:64]})
        share = request.get("share")
        port = request.get("port")
        user = request.get("user")
        password = request.get("password")
        if not isinstance(share, str) or not SHARE_NAME_PATTERN.fullmatch(share):
            return _refusal("mount_request_invalid", {"field": "share"})
        if (
            not isinstance(port, int)
            or isinstance(port, bool)
            or not PORT_MIN <= port <= PORT_MAX
        ):
            return _refusal("mount_request_invalid", {"field": "port"})
        if not isinstance(user, str) or not USER_PATTERN.fullmatch(user):
            return _refusal("mount_request_invalid", {"field": "user"})
        if not isinstance(password, str) or not PASSWORD_PATTERN.fullmatch(password):
            return _refusal("mount_request_invalid", {"field": "password"})
        account = self._holder_account(holder)
        if account is None:
            return _refusal("mountpoint_invalid")
        helper = shutil.which(CIFS_HELPER, path=CIFS_HELPER_PATH)
        if helper is None:
            return _refusal("mount_tooling_missing")
        source = f"//{CLIENT_MOUNT_SHARE_HOST}/{share}"
        with self._lock:
            parent, _name, directory = self._open_location(
                account, request.get("location"), PART_FLAGS
            )
            try:
                if directory < 0:
                    return _refusal("mountpoint_invalid")
                refusal = self._judge_directory(directory, account)
                if refusal is not None:
                    return refusal
                refusal = self._run_mount(
                    helper, source, directory, account, port, user, password
                )
                if refusal is not None:
                    return refusal
                if not self._is_mounted_on(directory, source):
                    self._log(f"{source} did not mount on the folder asked for")
                    self._unmount_on(directory)
                    return _refusal(
                        "mount_failed", {"detail": "the mount is not on the folder"}
                    )
            finally:
                _close(parent, directory)
        self._log(f"mounted {source} for {account.pw_name}")
        return None

    def unmount(self, request: dict, holder: dict) -> "dict | None":
        """Unmount the CIFS mount at a location of the holder's.

        Args:
            request: ``{location}``.
            holder: The holding client's peer, with its ``uid``.

        Returns:
            None once it is unmounted; else ``mount_request_invalid
            {field}``, ``mountpoint_invalid`` for a location that is not one
            of the holder's or holds no CIFS mount of ``127.0.0.1``, or
            ``unmount_failed {detail}``.
        """
        for field in request:
            if field not in UNMOUNT_FIELDS:
                return _refusal("mount_request_invalid", {"field": str(field)[:64]})
        account = self._holder_account(holder)
        if account is None:
            return _refusal("mountpoint_invalid")
        parent, name, directory = self._open_location(
            account, request.get("location"), SHARE_ROOT_FLAGS
        )
        try:
            if directory < 0:
                return _refusal("mountpoint_invalid")
            is_share = self._is_share_root(directory)
        finally:
            _close(directory)
        try:
            if not is_share:
                return _refusal("mountpoint_invalid")
            path = os.path.join(OPEN_FILE_PATH.format(fd=parent), name)
            try:
                self._unmount_path(path, UMOUNT_NOFOLLOW)
            except OSError as error:
                detail = str(error.strerror or error)[:DETAIL_LIMIT_CHARS]
                return _refusal("unmount_failed", {"detail": detail})
        finally:
            _close(parent)
        self._log(f"unmounted a share for {account.pw_name}")
        return None

    def _holder_account(self, holder: dict):
        """The holder's ``pwd`` entry; None for a holder with no uid or no account."""
        uid = (holder or {}).get("uid")
        if not isinstance(uid, int) or isinstance(uid, bool) or uid < 0:
            return None
        return self._account_of(uid)

    def _open_location(self, account, location, flags: int) -> "tuple[int, str, int]":
        """Open a location from the holder's home, one directory at a time.

        No part below the home is opened through a link. The home is opened
        by the path root wrote in the account database, and must be the
        holder's own.

        Args:
            account: The holder's ``pwd`` entry.
            location: The location, as the request named it.
            flags: How the location itself is opened.

        Returns:
            ``(parent, name, directory)``: the open directory that contains
            the location, the location's name in it, and the open location;
            ``(-1, "", -1)`` when a part cannot be opened.
        """
        nothing = (-1, "", -1)
        parts = relative_parts(account.pw_dir, location)
        if not parts:
            return nothing
        try:
            parent = os.open(account.pw_dir, HOME_FLAGS)
        except OSError:
            return nothing
        try:
            if os.fstat(parent).st_uid != account.pw_uid:
                _close(parent)
                return nothing
            for part in parts[:-1]:
                below = os.open(part, PART_FLAGS, dir_fd=parent)
                _close(parent)
                parent = below
            directory = os.open(parts[-1], flags, dir_fd=parent)
        except OSError:
            _close(parent)
            return nothing
        return parent, parts[-1], directory

    def _judge_directory(self, directory: int, account) -> "dict | None":
        """Refuse a location that is not the holder's own empty directory."""
        try:
            facts = os.fstat(directory)
            if not stat.S_ISDIR(facts.st_mode) or facts.st_uid != account.pw_uid:
                return _refusal("mountpoint_invalid")
            if os.listdir(directory):
                return _refusal("mountpoint_not_empty")
        except OSError:
            return _refusal("mountpoint_invalid")
        return None

    def _run_mount(
        self,
        helper: str,
        source: str,
        directory: int,
        account,
        port: int,
        user: str,
        password: str,
    ) -> "dict | None":
        """Run ``mount.cifs`` on the open directory; under the lock.

        Returns:
            None when it ended with 0, else the refusal.
        """
        try:
            self._write_credentials(user, password)
        except OSError as error:
            self._log(f"the credentials file could not be written: {error}")
            return _refusal("mount_failed", {"detail": "no credentials file"})
        options = mount_options(
            credentials_path=self._credentials_path,
            uid=account.pw_uid,
            gid=account.pw_gid,
            port=port,
        )
        command = [helper, source, OPEN_FILE_PATH.format(fd=directory), "-o", options]
        started_at = datetime.datetime.now()
        try:
            result = self._run_command(
                command,
                capture_output=True,
                text=True,
                timeout=CLIENT_MOUNT_TIMEOUT_S,
                env=dict(CIFS_HELPER_ENVIRONMENT),
                pass_fds=(directory,),
            )
        except (OSError, subprocess.SubprocessError) as error:
            return _refusal("mount_failed", {"detail": str(error)[:DETAIL_LIMIT_CHARS]})
        finally:
            self._delete_credentials()
        if result.returncode == 0:
            return None
        text = (result.stderr or result.stdout or "").strip()[-DETAIL_LIMIT_CHARS:]
        self._log(f"mount.cifs refused {source}: {text}")
        return self._judge_failure(text, started_at)

    def _judge_failure(self, text: str, started_at) -> dict:
        """The refusal for a mount the kernel refused, from the helper's errno."""
        match = MOUNT_ERROR_PATTERN.search(text)
        if match is None:
            return _refusal("mount_failed", {"detail": text})
        errno_value = int(match.group(1))
        if errno_value != ERRNO_ACCESS:
            code = ERRNO_CODES.get(errno_value)
            if code is None:
                return _refusal("mount_failed", {"detail": text})
            return _refusal(code)
        if KERNEL_LOGIN_REJECTED_MARK in self._kernel_log_since(started_at):
            return _refusal("share_login_rejected")
        return _refusal("share_access_denied")

    def _kernel_log_since(self, started_at) -> str:
        """The kernel's lines since a moment, empty when they cannot be read."""
        since = started_at.strftime("%Y-%m-%d %H:%M:%S")
        try:
            result = self._run_command(
                KERNEL_LOG_COMMAND + [since],
                capture_output=True,
                text=True,
                timeout=KERNEL_LOG_TIMEOUT_S,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
        if result.returncode != 0:
            return ""
        return result.stdout or ""

    def _write_credentials(self, user: str, password: str) -> None:
        """Write the login to the daemon's credentials file, root's alone.

        Raises:
            OSError: When the run directory is not root's own, or the file
                cannot be made new.
        """
        facts = os.lstat(self._run_dir)
        if (
            not stat.S_ISDIR(facts.st_mode)
            or facts.st_uid != os.geteuid()
            or facts.st_mode & 0o022
        ):
            raise PermissionError(f"{self._run_dir} is open to other accounts")
        self._delete_credentials()
        descriptor = os.open(
            self._credentials_path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(f"username={user}\npassword={password}\n")

    def _delete_credentials(self) -> None:
        """Delete the credentials file; one already gone is nothing."""
        try:
            os.unlink(self._credentials_path)
        except OSError:
            pass

    def _mount_on(self, directory: int) -> "dict | None":
        """The mount table's row of the mount on top of an open directory.

        The directory was opened before the mount, so the kernel names the
        covered directory's own path and mount for it.

        Returns:
            The last row whose parent mount and location are the
            directory's; None when nothing is mounted on it.
        """
        try:
            location = os.readlink(OPEN_FILE_PATH.format(fd=directory))
        except OSError:
            return None
        mount_id = self._mount_id(directory)
        found = None
        for row in self._read_table():
            if row["parent_id"] == mount_id and row["location"] == location:
                found = row
        return found

    def _is_mounted_on(self, directory: int, source: str) -> bool:
        """Whether the share is the CIFS mount on an open directory, with the fixed options."""
        row = self._mount_on(directory)
        return (
            row is not None
            and row["type"] == CIFS_TYPE
            and row["source"] == source
            and all(option in row["options"] for option in MOUNT_FIXED_OPTIONS)
        )

    def _unmount_on(self, directory: int) -> None:
        """Unmount what is mounted on top of an open directory. Best-effort."""
        if self._mount_on(directory) is None:
            return
        try:
            self._unmount_path(OPEN_FILE_PATH.format(fd=directory), 0)
        except OSError as error:
            self._log(f"the stray mount could not be unmounted: {error}")

    def _is_share_root(self, directory: int) -> bool:
        """Whether an open directory is the root of a CIFS mount of ``127.0.0.1``."""
        try:
            location = os.readlink(OPEN_FILE_PATH.format(fd=directory))
        except OSError:
            return False
        mount_id = self._mount_id(directory)
        prefix = f"//{CLIENT_MOUNT_SHARE_HOST}/"
        return any(
            row["id"] == mount_id
            and row["location"] == location
            and row["type"] == CIFS_TYPE
            and row["source"].startswith(prefix)
            for row in self._read_table()
        )

    def _mount_id(self, directory: int) -> str:
        """The id of the mount an open directory is in; empty when unreadable."""
        try:
            with open(
                OPEN_FILE_FACTS_PATH.format(fd=directory), "r", encoding="utf-8"
            ) as stream:
                for line in stream:
                    if line.startswith(OPEN_FILE_MOUNT_KEY):
                        return line[len(OPEN_FILE_MOUNT_KEY) :].strip()
        except OSError:
            pass
        return ""
