"""Ollama on Windows: the local account ``neutrino_ollama``, a scheduled task under its login, the publisher's app.

The module makes the account (:class:`WindowsServiceAccount`). The program
is unpacked under ``ollama\\`` in the module's directory, which the Users
group reads, and the models live in ``ollama_data`` under the state root,
the account's to change by inheritance beside SYSTEM and the
administrators; its access list is set on its handle, and a data directory
an earlier build kept to SYSTEM is given to the account. ``ollama.exe`` is
no service program, so the task ``neutrino_ollama``, registered under the
account's login through the agent's PowerShell host, runs ``cmd.exe`` on a
script beside the program that sets the module's environment and appends
the server's output to its log. The task starts at boot and again a minute
after it stops, and its description carries a digest of the script and the
login, so an unchanged task is left running. The account lists the state
root and the agent's folder above it. A stop ends the task and every
process of the module's program. A person's Ollama here is the publisher's per-user app, which the module
is taken over while the module is installed: its Startup shortcut kept
aside under ``kept/``, its processes ended, both given back at the
uninstall. The shortcut is moved on handles no reparse point led to
(:class:`WindowsPlainFiles`): the account owns its Startup folder and can
put a junction there between a check and a move.

Not pure: writes under ``%ProgramData%``, drives the Task Scheduler, makes
and removes the account and ends processes.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import errno
import hashlib
import ntpath
import os
import stat
import subprocess
import time

from neutrino_agent.modules.ollama.constants import (
    OLLAMA_DATA_DIR_NAME,
    OLLAMA_ENVIRONMENT,
    OLLAMA_HOST,
    OLLAMA_MODELS_DIR_NAME,
    OLLAMA_NAME,
    OLLAMA_PERSON_UNIT,
    OLLAMA_PORT,
    OLLAMA_PROGRAM_DIR_NAME,
    OLLAMA_SERVE_ARGUMENTS,
    OLLAMA_KEPT_DIR_NAME,
    OLLAMA_KEPT_RECORD_NAME,
    OLLAMA_WINDOWS_ACCOUNT,
    OLLAMA_WINDOWS_ACCOUNT_FULL_NAME,
    OLLAMA_WINDOWS_APP_DIR_PARTS,
    OLLAMA_WINDOWS_APP_PROGRAM_NAME,
    OLLAMA_WINDOWS_LOG_NAME,
    OLLAMA_WINDOWS_PROGRAM_NAME,
    OLLAMA_WINDOWS_REMOVE_RETRY_S,
    OLLAMA_WINDOWS_REMOVE_TRIES,
    OLLAMA_WINDOWS_SCRIPT_PARTS,
    OLLAMA_WINDOWS_STOP_RETRY_S,
    OLLAMA_WINDOWS_STOP_TRIES,
    OLLAMA_WINDOWS_TASK,
    OLLAMA_WINDOWS_OPEN_TASK,
    OLLAMA_WINDOWS_STARTUP_NAME,
    OLLAMA_WINDOWS_STARTUP_PARTS,
    OLLAMA_WINDOWS_TASK_MARKER,
    OLLAMA_WINDOWS_TASK_PRIORITY,
)
from neutrino_agent.modules.ollama.kept_apps import read_kept, write_kept
from neutrino_agent.modules.shared.account_service import write_if_changed
from neutrino_agent.modules.shared.subprocess_run import run
from neutrino_agent.modules.shared.unpacked_tree import remove_tree
from neutrino_agent.modules.shared.windows_acl import (
    let_account_list,
    take_account_off,
)
from neutrino_agent.platforms.windows_accounts import account_sid
from neutrino_agent.platforms.windows_folder import (
    WindowsFolderAccess,
    WindowsPlainFiles,
)
from neutrino_agent.platforms.windows_service_account import WindowsServiceAccount

# The shell the task runs the script with, and the state of a running task.
WINDOWS_SHELL = "cmd.exe"
TASK_RUNNING = "Running"


def render_script(
    *, program: str, data_dir: str, log: str, environment: "dict | None" = None
) -> str:
    """The script the task runs. Pure.

    Args:
        program: ``ollama.exe``.
        data_dir: The data directory.
        log: The file the server's output is appended to.
        environment: The settings' variables, beside the module's own.

    Returns:
        The ``.cmd`` text, CRLF line ends: the environment set, then the
        server run with its output appended to the log.
    """
    environment = {
        **(environment or {}),
        "OLLAMA_HOST": f"{OLLAMA_HOST}:{OLLAMA_PORT}",
        "OLLAMA_MODELS": ntpath.join(data_dir, OLLAMA_MODELS_DIR_NAME),
        **OLLAMA_ENVIRONMENT,
    }
    lines = ["@echo off"]
    lines += [f'set "{name}={value}"' for name, value in sorted(environment.items())]
    command = subprocess.list2cmdline([program, *OLLAMA_SERVE_ARGUMENTS])
    lines.append(f'{command} >> "{log}" 2>&1')
    return "\r\n".join(lines) + "\r\n"


def task_description(script: str, account: str, password: str) -> str:
    """The description the task carries: a digest of the script it runs and its login. Pure.

    Args:
        script: The script's text.
        account: The account the task runs as.
        password: Its password.

    Returns:
        ``neutrino:`` and 16 hex digits.
    """
    material = "\0".join((script, account, password))
    return (
        OLLAMA_WINDOWS_TASK_MARKER
        + hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]
    )


def is_plain_folder(path: str) -> bool:
    """Whether a folder is no junction or link, nor any folder above it up to its drive.

    Args:
        path: The folder.

    Returns:
        True while every level is a plain folder.
    """
    while True:
        try:
            held = os.lstat(path)
        except OSError:
            return False
        reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        if getattr(held, "st_file_attributes", 0) & reparse or stat.S_ISLNK(
            held.st_mode
        ):
            return False
        parent = os.path.dirname(path)
        if parent == path:
            return True
        path = parent


class OllamaWindowsApplier:
    """Runs Ollama as a scheduled task under the login of its own local account, and takes the publisher's app over.

    Attributes:
        account: The local account the server runs as.
    """

    account = OLLAMA_WINDOWS_ACCOUNT

    def __init__(
        self,
        *,
        state_dir: str,
        platform=None,
        powershell=None,
        processes=None,
        users_dir: str = "",
        join=ntpath.join,
        sleep=time.sleep,
        run_command=run,
        is_plain=is_plain_folder,
        files=None,
        folder_access=None,
        account_sid_of=account_sid,
        service_account=None,
    ):
        """
        Args:
            state_dir: The agent's state root.
            platform: The machine's platform, whose PowerShell host and
                process table are used when none is given.
            powershell: The agent's PowerShell host; None takes the
                platform's.
            processes: The machine's process table; None takes the
                platform's.
            users_dir: The folder that holds the profiles; empty reads it
                from ``PUBLIC``'s parent.
            join: Joins path parts, Windows' way unless told otherwise.
            sleep: Waits a number of seconds.
            run_command: Runs one command as :func:`subprocess_run.run` does.
            is_plain: Called with a folder; whether it and every folder
                above it are no junction or link.
            files: Moves a shortcut out of a Startup folder and back, as
                :class:`WindowsPlainFiles`; None is the real one.
            folder_access: Sets access lists on handles, as
                :class:`WindowsFolderAccess`; None is the real one.
            account_sid_of: Called with an account; its SID as text.
            service_account: The account the server runs as, as
                :class:`WindowsServiceAccount`; None is the real one.
        """
        self._join = join
        self.module_dir = join(state_dir, OLLAMA_NAME)
        self._listed_dirs = [state_dir, ntpath.dirname(state_dir)]
        self.data_dir = join(state_dir, OLLAMA_DATA_DIR_NAME)
        self.program_path = join(
            self.module_dir, OLLAMA_PROGRAM_DIR_NAME, OLLAMA_WINDOWS_PROGRAM_NAME
        )
        self.script_path = join(self.module_dir, *OLLAMA_WINDOWS_SCRIPT_PARTS)
        self.log_path = join(self.data_dir, OLLAMA_WINDOWS_LOG_NAME)
        self._powershell = (
            powershell
            if powershell is not None
            else getattr(platform, "powershell_host", None)
        )
        self._processes = (
            processes
            if processes is not None
            else getattr(platform, "process_table", None)
        )
        self._users_dir = users_dir or ntpath.dirname(
            os.environ.get("PUBLIC", "C:\\Users\\Public")
        )
        self._sleep = sleep
        self._run = run_command
        self._is_plain = is_plain
        self._files = files if files is not None else WindowsPlainFiles()
        self._kept_dir = join(self.module_dir, OLLAMA_KEPT_DIR_NAME)
        self._folder_access = folder_access
        self._account_sid_of = account_sid_of
        self._service_account = (
            service_account
            if service_account is not None
            else WindowsServiceAccount(
                name=OLLAMA_WINDOWS_ACCOUNT,
                full_name=OLLAMA_WINDOWS_ACCOUNT_FULL_NAME,
                state_dir=state_dir,
                powershell=self._powershell,
                run_command=run_command,
                sleep=sleep,
                join=join,
            )
        )

    def person_unit_path(self) -> str:
        """Empty: a person's unit is Linux's."""
        return ""

    def person_unit_name(self) -> str:
        """The name a person's unit has on Linux."""
        return OLLAMA_PERSON_UNIT

    def person_unit_state(self) -> dict:
        """Nothing: there is no person's unit here."""
        return {}

    def apply_person(
        self, *, environment: "dict | None" = None, is_started: bool = True
    ) -> str:
        """Nothing: a person's app takes no setting.

        Args:
            environment: Unread.
            is_started: Unread.

        Returns:
            Empty.
        """
        return ""

    def remove_person_settings(self) -> bool:
        """Nothing: a person's app was given no setting.

        Returns:
            Always False.
        """
        return False

    def stop_person(self) -> None:
        """Nothing: a person's unit is Linux's."""

    def restore_person(self, found: dict) -> None:
        """Nothing: a person's unit is Linux's.

        Args:
            found: Unread.
        """

    def take_over_apps(self) -> list:
        """Take the publisher's app of each profile over once: its Startup shortcut kept aside.

        A profile already in the record is not taken again. A Startup
        folder that is a junction, or under one, and a shortcut that is a
        link or has a second name, are left as they are. Whether
        the profile's app runs now is recorded; the caller ends the app's
        processes after.

        Returns:
            The profiles taken over now, by name.

        Raises:
            OSError: When the record or a shortcut cannot be moved.
        """
        record = self._join(self._kept_dir, OLLAMA_KEPT_RECORD_NAME)
        records = read_kept(record)
        fresh = [
            (name, profile)
            for name, profile in self._app_profiles()
            if name not in records
        ]
        if not fresh:
            return []
        running = {self._app_profile(pid) for pid in self._app_pids()}
        taken = []
        for name, profile in fresh:
            startup = self._join(profile, *OLLAMA_WINDOWS_STARTUP_PARTS)
            shortcut = self._join(startup, OLLAMA_WINDOWS_STARTUP_NAME)
            is_kept = os.path.isfile(shortcut) and self._is_plain(startup)
            if is_kept:
                kept = self._join(self._kept_dir, name)
                os.makedirs(kept, exist_ok=True)
                is_kept = self._move_out(
                    shortcut, self._join(kept, OLLAMA_WINDOWS_STARTUP_NAME)
                )
            records[name] = {
                "profile": profile,
                "is_autostart_kept": is_kept,
                "was_running": profile in running,
            }
            taken.append(name)
        write_kept(record, records)
        return taken

    def watch_login_jobs(self) -> None:
        """Nothing: the app's login job is macOS's."""

    def stop_apps(self) -> list:
        """End every process of the publisher's app in any profile.

        Returns:
            The processes ended.
        """
        pids = self._app_pids()
        if pids:
            self._processes.end(pids)
        return pids

    def give_back_apps(self) -> list:
        """Move each kept Startup shortcut back, and open the app again as an account whose app ran.

        A shortcut goes back only while no file of its name stands there.
        The app is opened by a task of the account's, interactive only, so
        it runs while the account is logged on and not otherwise.

        Returns:
            The profiles given back, by name.
        """
        records = read_kept(self._join(self._kept_dir, OLLAMA_KEPT_RECORD_NAME))
        given = []
        for name, held in sorted(records.items()):
            profile = str(held.get("profile", "") or "")
            startup = self._join(profile, *OLLAMA_WINDOWS_STARTUP_PARTS)
            kept = self._join(self._kept_dir, name, OLLAMA_WINDOWS_STARTUP_NAME)
            shortcut = self._join(startup, OLLAMA_WINDOWS_STARTUP_NAME)
            if (
                held.get("is_autostart_kept")
                and os.path.isfile(kept)
                and os.path.isdir(startup)
                and not os.path.exists(shortcut)
                and self._is_plain(startup)
            ):
                self._move_in(kept, startup)
            program = self._join(
                profile, *OLLAMA_WINDOWS_APP_DIR_PARTS, OLLAMA_WINDOWS_APP_PROGRAM_NAME
            )
            if held.get("was_running") and os.path.isfile(program):
                self._open_as(name, program)
            given.append(name)
        remove_tree(self._kept_dir)
        return given

    def _move_out(self, shortcut: str, kept: str) -> bool:
        """Move one Startup shortcut aside; False when a reparse point or a
        second name stood in the way and it was left.

        Raises:
            OSError: When it cannot be moved for any other reason.
        """
        try:
            self._files.move_out(shortcut, kept)
        except OSError as error:
            if error.errno in (errno.ELOOP, errno.EMLINK):
                return False
            raise
        return True

    def _move_in(self, kept: str, startup: str) -> None:
        """Put one kept shortcut back; nothing is put where a reparse point
        or a file of that name stood in the way.

        Raises:
            OSError: When it cannot be put back for any other reason.
        """
        try:
            self._files.move_in(kept, startup, OLLAMA_WINDOWS_STARTUP_NAME)
        except OSError as error:
            if error.errno not in (errno.ELOOP, errno.EEXIST):
                raise

    def ensure_account(self, *, log=None) -> bool:
        """Make the account when it is missing and read it back, then give it the data directory where it is not its own.

        The data directory's access list is set whole on its handle: the
        account's modify, SYSTEM's and the administrators' full control,
        each inherited. The account lists the state root and the agent's
        folder above it, an entry inherited by nothing.

        Args:
            log: Unused: nothing is left outside the data directory.

        Returns:
            Whether the data directory changed hands.

        Raises:
            ModuleApplyError: ``user_create_failed {user, detail}`` when the
                account cannot be made or does not read back.
            OSError: When the data directory cannot be made or its access
                list set.
        """
        self._service_account.ensure()
        for directory in self._listed_dirs:
            let_account_list(self._run, directory, OLLAMA_WINDOWS_ACCOUNT)
        access = (
            self._folder_access
            if self._folder_access is not None
            else WindowsFolderAccess()
        )
        if not os.path.isdir(self.data_dir):
            os.makedirs(self.data_dir)
            access.leave_to(self.data_dir, OLLAMA_WINDOWS_ACCOUNT, "M")
            return False
        sid = self._account_sid_of(OLLAMA_WINDOWS_ACCOUNT)
        if sid in access.allowed_sids(self.data_dir):
            return False
        access.leave_to(self.data_dir, OLLAMA_WINDOWS_ACCOUNT, "M")
        return True

    def apply(
        self, *, environment: "dict | None" = None, is_started: bool = True
    ) -> str:
        """Write the script and register the task under the account's login; with ``is_started``, run it.

        A task whose description names another script or login is
        registered again, a running one stopped first. A task to be started
        that does not run is registered again with the login before its
        start.

        Args:
            environment: The settings' variables.
            is_started: Whether the task is enabled and started.

        Returns:
            ``unchanged``, ``written``, ``restarted`` or ``started``.

        Raises:
            ModuleApplyError: When the PowerShell host refuses.
            OSError: When a file cannot be written.
        """
        os.makedirs(self._join(self.data_dir, OLLAMA_MODELS_DIR_NAME), exist_ok=True)
        os.makedirs(ntpath.dirname(self.script_path), exist_ok=True)
        script = render_script(
            program=self.program_path,
            data_dir=self.data_dir,
            log=self.log_path,
            environment=environment,
        )
        write_if_changed(self.script_path, script, 0o644)
        password = self._service_account.password()
        description = task_description(script, OLLAMA_WINDOWS_ACCOUNT, password)
        held = self._powershell.call("task_read", {"task": OLLAMA_WINDOWS_TASK})
        is_running = held.get("state") == TASK_RUNNING
        is_changed = (
            not held.get("is_present") or held.get("description") != description
        )
        if is_changed or (is_started and not is_running):
            if is_running:
                self._end()
            self._powershell.call(
                "task_write",
                {
                    "task": OLLAMA_WINDOWS_TASK,
                    "account": OLLAMA_WINDOWS_ACCOUNT,
                    "password": password,
                    "description": description,
                    "program": WINDOWS_SHELL,
                    "arguments": subprocess.list2cmdline(["/c", self.script_path]),
                    "priority": OLLAMA_WINDOWS_TASK_PRIORITY,
                },
            )
        if not is_started:
            if is_changed:
                self._powershell.call("task_stop", {"task": OLLAMA_WINDOWS_TASK})
            return "written" if is_changed else "unchanged"
        if is_running and not is_changed:
            return "unchanged"
        self._powershell.call("task_start", {"task": OLLAMA_WINDOWS_TASK})
        return "restarted" if is_running else "started"

    def stop(self) -> None:
        """Stop and disable the task and end the program's processes; it stays stopped across a reboot."""
        self._end()

    def is_active(self) -> bool:
        """Whether the task runs now."""
        try:
            held = self._powershell.call("task_read", {"task": OLLAMA_WINDOWS_TASK})
        except Exception:  # noqa: BLE001 - a read that fails reads as not running
            return False
        return held.get("state") == TASK_RUNNING

    def uninstall(self) -> str:
        """Unregister the task, delete the program and its script, and remove the account; the data directory stays.

        Returns:
            Empty.

        Raises:
            OSError: When the host, icacls or the policy fails.
        """
        self._end()
        self._powershell.call("task_remove", {"task": OLLAMA_WINDOWS_TASK})
        self.give_back_apps()
        for _turn in range(OLLAMA_WINDOWS_REMOVE_TRIES):
            remove_tree(self.module_dir)
            if not os.path.exists(self.module_dir):
                break
            self._sleep(OLLAMA_WINDOWS_REMOVE_RETRY_S)
        if self._service_account.read()["is_present"]:
            for directory in self._listed_dirs:
                take_account_off(self._run, directory, OLLAMA_WINDOWS_ACCOUNT)
        self._service_account.remove()
        return ""

    def journal_units(self) -> list:
        """No journal: Windows runs no unit."""
        return []

    def output_path(self) -> str:
        """The log the server's output is appended to."""
        return self.log_path

    def _end(self) -> None:
        """Stop and disable the task, then end every process of the module's program and wait for them."""
        self._powershell.call("task_stop", {"task": OLLAMA_WINDOWS_TASK})
        if self._processes is None:
            return
        for _turn in range(OLLAMA_WINDOWS_STOP_TRIES):
            pids = self._own_pids()
            if not pids:
                return
            self._processes.end(pids)
            self._sleep(OLLAMA_WINDOWS_STOP_RETRY_S)

    def _app_profiles(self) -> list:
        """Each profile that holds the publisher's app: ``(name, folder)``, by name."""
        try:
            names = sorted(os.listdir(self._users_dir))
        except OSError:
            return []
        found = []
        for name in names:
            profile = self._join(self._users_dir, name)
            program = self._join(
                profile, *OLLAMA_WINDOWS_APP_DIR_PARTS, OLLAMA_WINDOWS_APP_PROGRAM_NAME
            )
            if os.path.isfile(program):
                found.append((name, profile))
        return found

    def _app_pids(self) -> list:
        """The processes started from the publisher's app in any profile."""
        if self._processes is None or not self._app_profiles():
            return []
        try:
            entries = self._processes.entries()
        except OSError:
            return []
        return [
            entry.pid for entry in entries if entry.pid and self._app_profile(entry.pid)
        ]

    def _app_profile(self, pid: int) -> str:
        """The profile whose app a process was started from, empty for none."""
        image = ntpath.normcase(self._processes.image_path(pid))
        for _name, profile in self._app_profiles():
            folder = ntpath.normcase(self._join(profile, *OLLAMA_WINDOWS_APP_DIR_PARTS))
            if image.startswith(folder + ntpath.sep) or image.startswith(folder + "/"):
                return profile
        return ""

    def _open_as(self, account: str, program: str) -> None:
        """Open the app once as an account, interactive only, then delete the task."""
        self._run(
            [
                "schtasks",
                "/create",
                "/tn",
                OLLAMA_WINDOWS_OPEN_TASK,
                "/tr",
                f'"{program}"',
                "/sc",
                "once",
                "/st",
                "00:00",
                "/ru",
                account,
                "/it",
                "/f",
            ],
            is_checked=False,
        )
        self._run(
            ["schtasks", "/run", "/tn", OLLAMA_WINDOWS_OPEN_TASK], is_checked=False
        )
        self._run(
            ["schtasks", "/delete", "/tn", OLLAMA_WINDOWS_OPEN_TASK, "/f"],
            is_checked=False,
        )

    def _own_pids(self) -> list:
        """The processes started from the module's program folder."""
        folder = ntpath.normcase(ntpath.dirname(self.program_path)) + "\\"
        try:
            entries = self._processes.entries()
        except OSError:
            return []
        return [
            entry.pid
            for entry in entries
            if entry.pid
            and ntpath.normcase(self._processes.image_path(entry.pid)).startswith(
                folder
            )
        ]
