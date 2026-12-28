"""A module's own local account on Windows, which the tasks of its service run as.

The agent makes the account through its PowerShell host with a random
password it keeps under the state root, in a file SYSTEM and the
administrators alone read. The account's password never expires and the
account cannot change it. The sign-in screen hides it, and it is in no
local group: its token holds the Users group through Authenticated Users.
The local security policy grants it "Log on as a batch job", which a task
under its login signs in with, and denies it the console, RDP and the
network. Each setting is read back before the account counts as made. An
account of the name whose description is not the agent's is refused. The
removal takes the rights, the profile Windows made for the account, found
by its SID in ``ProfileList``, the account itself and its password file; a
profile Windows keeps loaded is removed by a task of SYSTEM's at the next
start, tried again at each start until it is gone.

Not pure: drives the PowerShell host, logs the account on, changes the
local security policy and writes the password file.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import ctypes
import contextlib
import ntpath
import os
import re
import secrets
import time

from neutrino_agent.constants import (
    AGENT_SERVICE_ACCOUNT_DESCRIPTION,
    AGENT_SERVICE_ACCOUNT_DIR_NAME,
    AGENT_SERVICE_ACCOUNT_PASSWORD_BYTES,
    AGENT_SERVICE_ACCOUNT_PASSWORD_CLASSES,
    AGENT_SERVICE_ACCOUNT_PASSWORD_SUFFIX,
    AGENT_SERVICE_ACCOUNT_PROFILE_TASK_PREFIX,
    AGENT_SERVICE_ACCOUNT_REMOVE_RETRY_S,
    AGENT_SERVICE_ACCOUNT_REMOVE_TRIES,
    AGENT_SERVICE_ACCOUNT_RIGHTS,
)
from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.shared.subprocess_run import run
from neutrino_agent.modules.shared.windows_acl import leave_to_system
from neutrino_agent.platforms import win32
from neutrino_agent.platforms.windows_accounts import check_password

# The SID of a local account, as Windows writes it.
WINDOWS_LOCAL_ACCOUNT_SID = re.compile(r"S-1-5-21(-\d+)+")


def make_password() -> str:
    """A new random password that meets Windows' complexity rule.

    Returns:
        At least 43 characters.
    """
    return (
        secrets.token_urlsafe(AGENT_SERVICE_ACCOUNT_PASSWORD_BYTES)
        + AGENT_SERVICE_ACCOUNT_PASSWORD_CLASSES
    )


class WindowsAccountRights:
    """The rights the local security policy grants an account, by the account's SID."""

    def __init__(self, *, libraries=None):
        """
        Args:
            libraries: The bound Win32 libraries; None binds them on first use.
        """
        self._libraries = libraries

    def read(self, sid: str) -> set:
        """The names of the rights the policy grants the SID.

        Raises:
            OSError: When the policy refuses.
        """
        libraries = self._bound()
        with self._policy() as policy, self._sid(sid) as buffer:
            rights = ctypes.c_void_p()
            count = win32.DWORD(0)
            status = libraries.advapi32.LsaEnumerateAccountRights(
                policy, buffer, ctypes.byref(rights), ctypes.byref(count)
            )
            if status == win32.STATUS_OBJECT_NAME_NOT_FOUND:
                return set()
            self._check(status, "LsaEnumerateAccountRights")
            try:
                names = (win32.LsaUnicodeString * count.value).from_address(
                    rights.value
                )
                return {
                    ctypes.wstring_at(name.Buffer, name.Length // 2) for name in names
                }
            finally:
                libraries.advapi32.LsaFreeMemory(rights)

    def add(self, sid: str, names: tuple) -> None:
        """Grant the SID each right named.

        Raises:
            OSError: When the policy refuses.
        """
        libraries = self._bound()
        buffers = [ctypes.create_unicode_buffer(name) for name in names]
        rights = (win32.LsaUnicodeString * len(names))()
        for index, (name, buffer) in enumerate(zip(names, buffers)):
            rights[index].Length = len(name) * 2
            rights[index].MaximumLength = (len(name) + 1) * 2
            rights[index].Buffer = ctypes.cast(buffer, ctypes.c_void_p)
        with self._policy() as policy, self._sid(sid) as buffer:
            status = libraries.advapi32.LsaAddAccountRights(
                policy, buffer, rights, len(names)
            )
            self._check(status, "LsaAddAccountRights")

    def remove_all(self, sid: str) -> None:
        """Take every right off the SID; a SID with none is left.

        Raises:
            OSError: When the policy refuses.
        """
        libraries = self._bound()
        with self._policy() as policy, self._sid(sid) as buffer:
            status = libraries.advapi32.LsaRemoveAccountRights(
                policy, buffer, 1, None, 0
            )
            if status != win32.STATUS_OBJECT_NAME_NOT_FOUND:
                self._check(status, "LsaRemoveAccountRights")

    @contextlib.contextmanager
    def _policy(self):
        """The local security policy, opened to look accounts up and change them."""
        libraries = self._bound()
        attributes = win32.LsaObjectAttributes()
        attributes.Length = ctypes.sizeof(win32.LsaObjectAttributes)
        policy = ctypes.c_void_p()
        status = libraries.advapi32.LsaOpenPolicy(
            None,
            ctypes.byref(attributes),
            win32.POLICY_CREATE_ACCOUNT | win32.POLICY_LOOKUP_NAMES,
            ctypes.byref(policy),
        )
        self._check(status, "LsaOpenPolicy")
        try:
            yield policy
        finally:
            libraries.advapi32.LsaClose(policy)

    @contextlib.contextmanager
    def _sid(self, text: str):
        """A SID's buffer from its text, freed when the block ends."""
        libraries = self._bound()
        sid = ctypes.c_void_p()
        if not libraries.advapi32.ConvertStringSidToSidW(text, ctypes.byref(sid)):
            raise win32.last_error()
        try:
            yield sid
        finally:
            libraries.kernel32.LocalFree(sid)

    def _check(self, status: int, verb: str) -> None:
        """Raise the Win32 error of a status other than success."""
        if status:
            code = self._bound().advapi32.LsaNtStatusToWinError(status)
            raise OSError(code, f"{verb} refused: error {code}")

    def _bound(self):
        if self._libraries is None:
            self._libraries = win32.libraries()
        return self._libraries


class WindowsServiceAccount:
    """One module's own local account on Windows: made, read back and removed.

    Attributes:
        name: The account's name.
    """

    def __init__(
        self,
        *,
        name: str,
        full_name: str,
        state_dir: str,
        powershell,
        rights=None,
        check=check_password,
        password_maker=make_password,
        run_command=run,
        sleep=time.sleep,
        join=ntpath.join,
    ):
        """
        Args:
            name: The account's name.
            full_name: Its full name.
            state_dir: The agent's state root, under whose
                ``service_accounts`` the password is kept.
            powershell: The agent's PowerShell host.
            rights: The policy's rights, as :class:`WindowsAccountRights`;
                None is the real one.
            check: Called with the account and a password; raises
                ``credential_invalid`` when Windows refuses the password, as
                :func:`check_password` does.
            password_maker: Makes a new password.
            run_command: Runs one command as :func:`subprocess_run.run` does.
            sleep: Waits a number of seconds.
            join: Joins path parts, Windows' way unless told otherwise.
        """
        self.name = name
        self._full_name = full_name
        self._folder = join(state_dir, AGENT_SERVICE_ACCOUNT_DIR_NAME)
        self._password_path = join(
            self._folder, name + AGENT_SERVICE_ACCOUNT_PASSWORD_SUFFIX
        )
        self._powershell = powershell
        self._rights = rights if rights is not None else WindowsAccountRights()
        self._check = check
        self._make_password = password_maker
        self._run = run_command
        self._sleep = sleep

    def ensure(self) -> bool:
        """Make the account when it is missing, set each of its settings and read each back.

        A kept password Windows refuses, or none kept, is replaced by a new
        one, written to its file before the account takes it.

        Returns:
            Whether the account was made now.

        Raises:
            ModuleApplyError: ``user_create_failed {user, detail}`` for an
                account of the name that is not the agent's, and for a
                setting that does not read back.
            OSError: When the password file, the host or the policy fails.
        """
        held = self.read()
        if held["is_present"] and held["description"] != (
            AGENT_SERVICE_ACCOUNT_DESCRIPTION
        ):
            self._refuse("the account is not the agent's")
        password = self._kept()
        is_new_password = not password
        if held["is_present"] and password:
            try:
                self._check(self.name, password)
            except ModuleApplyError:
                is_new_password = True
        if is_new_password:
            password = self._make_password()
            self._keep(password)
        self._powershell.call(
            "service_account_write",
            {
                "account": self.name,
                "full_name": self._full_name,
                "description": AGENT_SERVICE_ACCOUNT_DESCRIPTION,
                "password": password if is_new_password else "",
            },
        )
        written = self.read()
        if not written["is_present"]:
            self._refuse("the account is not there")
        self._rights.add(written["sid"], AGENT_SERVICE_ACCOUNT_RIGHTS)
        problems = self._problems(written, self._rights.read(written["sid"]))
        try:
            self._check(self.name, password)
        except ModuleApplyError:
            problems.append("its password is refused")
        if problems:
            self._refuse(", ".join(problems))
        return not held["is_present"]

    def read(self) -> dict:
        """The account as Windows keeps it.

        Returns:
            ``{is_present}``, and for an account that is there ``sid``,
            ``full_name``, ``description``, ``is_enabled``,
            ``is_password_expiring``, ``can_change_password``,
            ``is_hidden`` and ``groups``, the SIDs of its local groups.

        Raises:
            OSError: When the host fails.
        """
        held = self._powershell.call("service_account_read", {"account": self.name})
        return {"is_present": bool(held.get("is_present")), **held}

    def password(self) -> str:
        """The account's kept password.

        Raises:
            OSError: When none is kept.
        """
        password = self._kept()
        if not password:
            raise OSError(f"no password is kept for {self.name}")
        return password

    def remove(self) -> bool:
        """Remove the account's rights, its profile, the account and its password file.

        An account of the name that is not the agent's stays. The profile's
        removal is tried again while Windows keeps it loaded; at the last
        try the account goes anyway, and a task of SYSTEM's removes the
        profile at the next start.

        Returns:
            Whether the profile's removal waits for the next start.

        Raises:
            OSError: When the host or the policy fails.
        """
        is_deferred = False
        held = self.read()
        if held["is_present"] and held["description"] == (
            AGENT_SERVICE_ACCOUNT_DESCRIPTION
        ):
            sid = str(held.get("sid", "") or "")
            if not WINDOWS_LOCAL_ACCOUNT_SID.fullmatch(sid):
                raise OSError(f"{self.name} has no local SID: {sid!r}")
            self._rights.remove_all(sid)
            for turn in range(AGENT_SERVICE_ACCOUNT_REMOVE_TRIES):
                if turn:
                    self._sleep(AGENT_SERVICE_ACCOUNT_REMOVE_RETRY_S)
                is_last = turn == AGENT_SERVICE_ACCOUNT_REMOVE_TRIES - 1
                answer = self._powershell.call(
                    "service_account_remove",
                    {
                        "account": self.name,
                        "sid": sid,
                        "is_deferred": is_last,
                        "task_prefix": AGENT_SERVICE_ACCOUNT_PROFILE_TASK_PREFIX,
                    },
                )
                is_deferred = bool(answer.get("is_profile_left"))
                if not is_deferred:
                    break
        with contextlib.suppress(FileNotFoundError):
            os.unlink(self._password_path)
        return is_deferred

    def _problems(self, held: dict, rights: set) -> list:
        """What of the account does not read back as set."""
        problems = []
        if not held.get("is_enabled"):
            problems.append("it is disabled")
        if held.get("full_name") != self._full_name:
            problems.append("its full name differs")
        if held.get("is_password_expiring"):
            problems.append("its password expires")
        if held.get("can_change_password"):
            problems.append("it can change its password")
        if not held.get("is_hidden"):
            problems.append("the sign-in screen shows it")
        if held.get("groups"):
            problems.append(f"it is in the groups {', '.join(held['groups'])}")
        missing = [
            right for right in AGENT_SERVICE_ACCOUNT_RIGHTS if right not in rights
        ]
        if missing:
            problems.append(f"it lacks {', '.join(missing)}")
        return problems

    def _refuse(self, detail: str) -> None:
        raise ModuleApplyError(
            "user_create_failed", {"user": self.name, "detail": detail}
        )

    def _kept(self) -> str:
        """The password in the account's file; empty for none."""
        try:
            with open(self._password_path, "r", encoding="utf-8") as stream:
                return stream.read().strip()
        except FileNotFoundError:
            return ""

    def _keep(self, password: str) -> None:
        """Write the password to its file, SYSTEM's and the administrators' alone.

        Raises:
            OSError: When the file cannot be written or its access list set.
        """
        os.makedirs(self._folder, exist_ok=True)
        staged = self._password_path + ".new"
        with contextlib.suppress(FileNotFoundError):
            os.unlink(staged)
        with open(staged, "x", encoding="utf-8") as stream:
            stream.write(password)
        leave_to_system(self._run, staged)
        os.replace(staged, self._password_path)
