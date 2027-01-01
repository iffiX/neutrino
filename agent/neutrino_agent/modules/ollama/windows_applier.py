"""Ollama on Windows: the local account ``neutrino_ollama``, a scheduled task under its login, a person's app.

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
process of the module's program. A person's Ollama here is the publisher's
per-user app, a conflict: its removal ends the app, moves the profile's
models into the module's models folder, and deletes the app from the
profile: its folder, its own data, its Start menu and Startup shortcuts,
each entry on a handle no junction or link led to, and its uninstall entry
and ``PATH`` part from the account's hive. Nothing of the profile's runs. A
path in a profile is touched only while no level of it is a junction or a
link.

Not pure: writes under ``%ProgramData%``, drives the Task Scheduler, makes
and removes the account and ends processes.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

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
    OLLAMA_OWN_DIR_NAME,
    OLLAMA_PROGRAM_DIR_NAME,
    OLLAMA_SERVE_ARGUMENTS,
    OLLAMA_WINDOWS_ACCOUNT,
    OLLAMA_WINDOWS_ACCOUNT_FULL_NAME,
    OLLAMA_WINDOWS_APP_DATA_PARTS,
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
    OLLAMA_WINDOWS_PROGRAMS_PARTS,
    OLLAMA_WINDOWS_STARTUP_NAME,
    OLLAMA_WINDOWS_STARTUP_PARTS,
    OLLAMA_WINDOWS_TASK_MARKER,
    OLLAMA_WINDOWS_TASK_PRIORITY,
)
from neutrino_agent.modules.ollama.models_move import merge_models
from neutrino_agent.modules.shared.account_service import write_if_changed
from neutrino_agent.modules.shared.conflict import (
    CONFLICT_SOURCE_APP,
    file_version,
    remove_user_traces,
)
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
    *,
    program: str,
    data_dir: str,
    log: str,
    port: int,
    environment: "dict | None" = None,
) -> str:
    """The script the task runs. Pure.

    Args:
        program: ``ollama.exe``.
        data_dir: The data directory.
        log: The file the server's output is appended to.
        port: The port it listens on.
        environment: The settings' variables, beside the module's own.

    Returns:
        The ``.cmd`` text, CRLF line ends: the environment set, then the
        server run with its output appended to the log.
    """
    environment = {
        **(environment or {}),
        "OLLAMA_HOST": f"{OLLAMA_HOST}:{port}",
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
    """Runs Ollama as a scheduled task under the login of its own local account, and finds and removes a person's app.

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
        folder_access=None,
        account_sid_of=account_sid,
        service_account=None,
        read_file_version=file_version,
        user_traces=remove_user_traces,
        plain_files=None,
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
            is_plain: Called with a path; whether it and every folder
                above it are no junction or link.
            folder_access: Sets access lists on handles, as
                :class:`WindowsFolderAccess`; None is the real one.
            account_sid_of: Called with an account; its SID as text.
            service_account: The account the server runs as, as
                :class:`WindowsServiceAccount`; None is the real one.
            read_file_version: Called with a program; its version resource's
                version.
            user_traces: Called with a profile and the app's removed folder
                to delete what the app left in the account's hive.
            plain_files: Deletes a tree or a file in a profile on handles no
                junction led to, as :class:`WindowsPlainFiles`; None is the
                real one.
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
        self._folder_access = folder_access
        self._account_sid_of = account_sid_of
        self._file_version = read_file_version
        self._user_traces = user_traces
        self._plain_files = (
            plain_files if plain_files is not None else WindowsPlainFiles()
        )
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

    def person_copy(self) -> dict:
        """The publisher's app in any profile.

        Returns:
            ``{profiles, version}``, ``profiles`` the ``(name, folder)`` of
            each profile that holds it and ``version`` the first one's
            program's; empty when no profile does.
        """
        profiles = self._app_profiles()
        if not profiles:
            return {}
        program = self._join(
            profiles[0][1], *OLLAMA_WINDOWS_APP_DIR_PARTS, OLLAMA_WINDOWS_PROGRAM_NAME
        )
        try:
            version = self._file_version(program) if os.path.isfile(program) else ""
        except OSError:
            version = ""
        return {"profiles": profiles, "version": version}

    def copy_source(self, copy: dict) -> str:
        """Where a person's copy came from: the publisher's app. Pure.

        Args:
            copy: The copy, as :meth:`person_copy` gives it.

        Returns:
            ``app``.
        """
        return CONFLICT_SOURCE_APP

    def remove_person_copy(self, copy: dict, *, log=print) -> None:
        """End the publisher's app, move each profile's models into the module's, and delete the app.

        Per profile: its ``.ollama\\models`` moved, then the app's folder,
        its own data and its Start menu and Startup shortcuts deleted where
        they stand, each entry on a handle no junction or link led to, and
        its uninstall entry and ``PATH`` part taken out of the account's
        hive. The app's own uninstaller lies in the profile and is not run.
        The moved models are given the models folder's inherited access.

        Args:
            copy: The copy, as :meth:`person_copy` gives it.
            log: Called with a line for each thing done.

        Raises:
            OSError: When a file cannot be moved or deleted.
        """
        target = self._join(self.data_dir, OLLAMA_MODELS_DIR_NAME)
        self.stop_apps()
        moved = 0
        for name, profile in copy.get("profiles") or []:
            models = self._join(profile, OLLAMA_OWN_DIR_NAME, OLLAMA_MODELS_DIR_NAME)
            if self._is_plain(models):
                moved += merge_models(models, target)
            folder = self._join(profile, *OLLAMA_WINDOWS_APP_DIR_PARTS)
            self.stop_apps()
            for leftover in (
                folder,
                self._join(profile, *OLLAMA_WINDOWS_APP_DATA_PARTS),
            ):
                if self._is_plain(leftover):
                    self._remove_leftover(leftover)
            for parts in (OLLAMA_WINDOWS_PROGRAMS_PARTS, OLLAMA_WINDOWS_STARTUP_PARTS):
                shortcut = self._join(profile, *parts, OLLAMA_WINDOWS_STARTUP_NAME)
                if self._is_plain(shortcut) and os.path.isfile(shortcut):
                    self._plain_files.remove(shortcut)
            self._user_traces(
                profile,
                folder,
                run=self._run,
                log=lambda line: log(f"ollama: {line}"),
            )
            log(f"ollama: removed the publisher's app of {name}")
        if moved:
            self._run(
                ["icacls", target, "/reset", "/T", "/C", "/L", "/Q"], is_checked=False
            )
            log(f"ollama: moved {moved} model files into {target}")

    def _remove_leftover(self, path: str) -> None:
        """Delete one folder of the app's, trying again while a file of it is held."""
        for _turn in range(OLLAMA_WINDOWS_REMOVE_TRIES):
            self._plain_files.remove_tree(path, left=[])
            if not os.path.exists(path):
                return
            self._sleep(OLLAMA_WINDOWS_REMOVE_RETRY_S)

    def stop_apps(self) -> list:
        """End every process of the publisher's app in any profile.

        Returns:
            The processes ended.
        """
        pids = self._app_pids()
        if pids:
            self._processes.end(pids)
        return pids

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
        self,
        *,
        port: int,
        environment: "dict | None" = None,
        is_started: bool = True,
    ) -> str:
        """Write the script and register the task under the account's login; with ``is_started``, run it.

        A task whose description names another script or login is
        registered again, a running one stopped first. A task to be started
        that does not run is registered again with the login before its
        start.

        Args:
            port: The port the server listens on.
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
            port=port,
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

    def has_account(self) -> bool:
        """Whether the account the server runs as stands.

        Returns:
            True while Windows lists it; False when the read fails.
        """
        try:
            return bool(self._service_account.read()["is_present"])
        except OSError:
            return False

    def remove_account(self) -> None:
        """Take the account off the folders it lists, then remove it.

        Raises:
            OSError: When the host, icacls or the policy fails.
        """
        if self._service_account.read()["is_present"]:
            for directory in self._listed_dirs:
                take_account_off(self._run, directory, OLLAMA_WINDOWS_ACCOUNT)
        self._service_account.remove()

    def uninstall(self) -> str:
        """Unregister the task and delete the program and its script; the data directory and the account stay.

        Returns:
            Empty.

        Raises:
            OSError: When the host fails.
        """
        self._end()
        self._powershell.call("task_remove", {"task": OLLAMA_WINDOWS_TASK})
        for _turn in range(OLLAMA_WINDOWS_REMOVE_TRIES):
            remove_tree(self.module_dir)
            if not os.path.exists(self.module_dir):
                break
            self._sleep(OLLAMA_WINDOWS_REMOVE_RETRY_S)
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
