"""The runner every command line program shares, and each account's way to a program.

A command line program runs nothing of its own. Its copy is unpacked under
the module's directory, or npm installs it into each enabled account's own
directory with the module's own Node.js, and the module's launcher starts
it; each enabled account's ``PATH`` names the launcher's folder first. A
task installs the module's copy, or its Node.js, as any ``hub`` module's
install does, then ``configure`` writes the launcher and lets go of every
account no longer enabled, then per enabled account ``npm {account}`` where
npm installs the program, and ``account {account}``, which puts the
launcher's folder first on the account's ``PATH`` at its first enabling:
through ``env.sh`` and a marked line in each startup file on Linux and
macOS, and an entry at the front of the user ``PATH`` on Windows, and
writes what the module keeps in the account's own settings. The
module's :class:`ProgramHooks` names what differs: the program's name,
where the program sits, how npm installs it, what the launcher sets, and
what the account's settings hold.
:class:`ProgramWayIn` is the launcher and the ways in alone, which a program
run as an account that also puts its command on ``PATH`` holds too.

Not pure: runs commands as the accounts and writes files.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import functools
import json
import os
import re
import shlex
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field

from neutrino_agent.constants import (
    AGENT_PROGRAM_JOURNAL_SCAN_LINES,
    AGENT_PROGRAM_LAUNCHER_DIR_NAME,
    AGENT_PROGRAM_PACKAGE_DIR_NAME,
    AGENT_PROGRAM_RECORD_NAME,
    AGENT_PROGRAM_VERIFY_HOME_DIR_NAME,
    AGENT_PROGRAM_WINDOWS_PATH_PARTS,
    AGENT_PROGRAM_WINDOWS_POWERSHELL,
    AGENT_SERVICE_NAME,
    AGENT_STEP_ACCOUNT,
    AGENT_STEP_CONFIGURE,
    AGENT_STEP_NPM,
    AGENT_TASK_LINE_PATTERN,
)
from neutrino_agent.exceptions import ModuleApplyError, ModuleInstallPending
from neutrino_agent.modules.shared import subprocess_run
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    ServiceMachine,
    write_if_changed,
)
from neutrino_agent.modules.shared.base import ModuleRunner, ModuleStep
from neutrino_agent.modules.shared.instances import machine_for
from neutrino_agent.modules.shared.package import joiner, unpacked_paths
from neutrino_agent.modules.shared.program_path import (
    ProgramPathApplier,
    file_stamp,
)
from neutrino_agent.modules.shared.unpacked_tree import remove_tree
from neutrino_agent.modules.shared.windows_acl import leave_to_system

# An account name that survives a command line, a path and a task name.
ACCOUNT_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}\Z")
# The first dotted number of a version.
VERSION_PATTERN = re.compile(r"\d+(?:\.\d+)+")
# How many times, and how often, an uninstall deletes the module's directory.
# Windows refuses to delete a program file for a moment after its process ended.
REMOVE_TRIES = 30
REMOVE_RETRY_S = 1.0
# What a Windows PATH entry step prints.
ENTRY_ADDED = "added"
ENTRY_PRESENT = "present"
ENTRY_MOVED = "moved"
# The verbs of the Windows PATH entry script: the entry moved or put at
# the front, and taken out.
ENTRY_VERB_FIRST = "first"
ENTRY_VERB_REMOVE = "remove"
# How much of a failed command's words an ``apply_failed`` keeps.
DETAIL_CHARS = 500
# How long a program may take to print its version.
VERSION_TIMEOUT_S = 30
# What an account launcher names the account's home by, by system.
HOME_REFERENCES = {"windows": "%USERPROFILE%"}
HOME_REFERENCE = "$HOME"


@dataclass
class ProgramAccount:
    """One enabled account of a command line program.

    Attributes:
        account: The account.
        password: The account's password; Windows only.
    """

    account: str
    password: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "ProgramAccount":
        return cls(
            account=str(data.get("account", "") or ""),
            password=str(data.get("password", "") or ""),
        )


@dataclass
class ProgramConfig:
    """Everything a command line program's desired configuration holds.

    Attributes:
        accounts: The enabled accounts, in the order they were enabled.
    """

    accounts: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "ProgramConfig":
        accounts = data.get("accounts")
        return cls(
            accounts=[
                ProgramAccount.from_dict(entry)
                for entry in (accounts if isinstance(accounts, list) else [])
                if isinstance(entry, dict)
            ]
        )

    def validate(self, *, os_name: str = "linux") -> None:
        """Check the configuration holds together.

        Args:
            os_name: The system; on ``windows`` every account needs its
                password.

        Raises:
            ModuleApplyError: ``account_invalid`` or ``account_duplicate``,
                naming the first problem found, and on Windows
                ``credential_missing`` for an account with no password.
        """
        accounts: set = set()
        for held in self.accounts:
            if not ACCOUNT_PATTERN.match(held.account):
                raise ModuleApplyError("account_invalid", {"account": held.account})
            if held.account.lower() in accounts:
                raise ModuleApplyError("account_duplicate", {"account": held.account})
            accounts.add(held.account.lower())
            if os_name == "windows" and not held.password:
                raise ModuleApplyError("credential_missing", {"account": held.account})


def first_version(text: str) -> str:
    """The first dotted number in a version's words. Pure.

    Args:
        text: The words, such as a package's ``version``.

    Returns:
        The number, such as ``2.1.311``; empty when it prints none.
    """
    found = VERSION_PATTERN.search(str(text or ""))
    return found.group(0) if found else ""


def launcher_text(program: str, variables, os_name: str, runtime: str = "") -> str:
    """The launcher a module writes for its unpacked copy. Pure.

    Args:
        program: The unpacked program, by its full path.
        variables: ``(name, value)`` pairs the launcher sets.
        os_name: The system.
        runtime: The interpreter that runs the program, by its full path;
            empty for a program that runs itself.

    Returns:
        A ``sh`` script on Linux and macOS; on Windows a ``.cmd`` script
        with CRLF line ends.
    """
    started = [runtime, program] if runtime else [program]
    if os_name == "windows":
        started = [part.replace("%", "%%") for part in started]
    return _launcher([f'"{part}"' for part in started], variables, os_name)


def account_launcher_text(
    node: str, entry_parts: tuple, variables, os_name: str
) -> str:
    """The launcher a module writes for a program npm installs into each account. Pure.

    Args:
        node: The module's Node.js, which runs the account's file; empty for
            a file that is a program of the platform's own.
        entry_parts: The file under the account's home.
        variables: ``(name, value)`` pairs the launcher sets.
        os_name: The system.

    Returns:
        A ``sh`` script on Linux and macOS that names the file under
        ``$HOME``; on Windows a ``.cmd`` script with CRLF line ends that
        names it under ``%USERPROFILE%``.
    """
    separator = "\\" if os_name == "windows" else "/"
    reference = HOME_REFERENCES.get(os_name, HOME_REFERENCE)
    words = ['"{}"'.format(separator.join([reference, *entry_parts]))]
    if node:
        quoted = node.replace("%", "%%") if os_name == "windows" else node
        words.insert(0, f'"{quoted}"')
    return _launcher(words, variables, os_name)


def _launcher(words: list, variables, os_name: str) -> str:
    """A launcher that sets the variables and starts the quoted words with its own arguments. Pure."""
    if os_name == "windows":
        lines = ["@echo off", "setlocal"]
        lines += [
            'set "{}={}"'.format(name, value.replace("%", "%%"))
            for name, value in variables
        ]
        lines.append(" ".join(words) + " %*")
        lines.append("exit /b %ERRORLEVEL%")
        return "\r\n".join(lines) + "\r\n"
    lines = ["#!/bin/sh"]
    for name, value in variables:
        lines += [f"{name}={shlex.quote(value)}", f"export {name}"]
    lines.append("exec " + " ".join(words) + ' "$@"')
    return "\n".join(lines) + "\n"


def windows_script(parts: tuple) -> str:
    """One of the scripts the agent's package carries for a run as a Windows account.

    Args:
        parts: The script's path under the package's own directory.

    Returns:
        Its absolute path.
    """
    package = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    return os.path.join(package, *parts)


class ProgramHooks:
    """What differs per command line program.

    A module subclasses this in its ``hooks.py``.

    Attributes:
        name: The module's name on the wire.
        title: What the module is called in its log lines.
        runner: The name a recipe's ``runner`` chooses the module by.
        program: The name a shell runs the program by.
        launcher_variables: ``(name, value)`` pairs the launcher sets.
        path_variables: ``(name, parts)`` pairs the launcher and the
            ``verify`` both set, each value the path of ``parts`` in the
            module's directory.
        home_variable: The variable naming the folder the program writes its
            own files in, which its ``verify`` points into the module's
            directory; empty for a program that needs none.
        version_argument: What the program prints its version for, read
            once per program file; empty reads ``package.json`` in the
            module's copy.
        config_class: The module's configuration, with ``from_dict``.
        installer_class: The module's per-account npm install, made with
            ``platform`` and ``log`` and bound to the module's machine; None
            for a program whose copy is unpacked under the module's
            directory.
    """

    name = ""
    title = ""
    runner = ""
    program = ""
    launcher_variables: tuple = ()
    path_variables: tuple = ()
    home_variable = ""
    version_argument = ""
    config_class = ProgramConfig
    installer_class = None

    def __init__(self, *, platform):
        """
        Args:
            platform: The machine's platform.
        """
        self._platform = platform

    def parse(self, config: dict):
        """The configuration parsed and checked for this system.

        Args:
            config: The module's desired configuration.

        Returns:
            The parsed configuration, with ``accounts``.

        Raises:
            ModuleApplyError: Naming the first problem found.
        """
        parsed = self.config_class.from_dict(config)
        parsed.validate(os_name=self._platform.os_name)
        return parsed

    def program_parts(self) -> tuple:
        """Where the program sits under the module's copy on this machine.

        Returns:
            The path's parts under ``package``.

        Raises:
            NotImplementedError: For a module that names none.
        """
        raise NotImplementedError(f"{self.name}: program_parts")

    def runtime_parts(self) -> tuple:
        """Where the interpreter that runs the program sits in the module's directory.

        Returns:
            The path's parts under the module's directory; empty for a
            program that runs itself.
        """
        return ()

    def write_account_settings(self, item, home: str) -> list:
        """Write what the program reads from an enabled account's own files, as the account.

        Args:
            item: The enabled account and, on Windows, its login.
            home: The account's home.

        Returns:
            What was written or left, one line each; empty for a module
            that writes nothing.

        Raises:
            OSError: When a file cannot be read or written.
            ModuleApplyError: ``credential_invalid {account}`` when Windows
                refuses the account's login.
        """
        return []


class ProgramWayIn:
    """A program's launcher, and each enabled account's ``PATH`` led by the launcher's folder.

    The launcher is ``bin/<program>`` in the module's directory, the one file
    there. An account's way in is ``env.sh`` and the marked line in its
    startup files on Linux and macOS, and an entry at the front of its user
    ``PATH`` on Windows, put first at the account's first enabling. The
    root-only record keeps each account's way in, and on Windows the login
    its entry is taken away with.
    """

    def __init__(
        self,
        *,
        platform,
        name: str,
        program: str,
        machine: ServiceMachine,
        log=print,
        run=subprocess_run.run,
        record_name: str = AGENT_PROGRAM_RECORD_NAME,
    ):
        """
        Args:
            platform: The machine's platform.
            name: The module's name.
            program: The name a shell runs the program by.
            machine: The machine, with the module's directory and its
                account lookup.
            log: Callable used for progress messages.
            run: Runs one command as :func:`subprocess_run.run` does.
            record_name: The record's file name in the module's directory.
        """
        self._platform = platform
        self._os_name = platform.os_name
        self._join = joiner(self._os_name)
        self.name = name
        self._program = program
        self._machine = machine
        self._log = log
        self._run = run
        self._record_name = record_name
        self._path = ProgramPathApplier(
            platform=platform, lookup_account=machine.lookup_account, log=log
        )
        # One read or write of the record at a time.
        self._lock = threading.Lock()

    @property
    def launcher_dir(self) -> str:
        """The launcher's folder, the one folder a ``PATH`` names."""
        return self._join(self._machine.module_dir, AGENT_PROGRAM_LAUNCHER_DIR_NAME)

    @property
    def launcher_path(self) -> str:
        """The launcher."""
        suffix = ".cmd" if self._os_name == "windows" else ""
        return self._join(self.launcher_dir, self._program + suffix)

    @property
    def record_path(self) -> str:
        """The record of each enabled account."""
        return self._join(self._machine.module_dir, self._record_name)

    def write_launcher(self, text: str, labelled: tuple = ()) -> bool:
        """Write the launcher, label it and the folders named, and open the module's directory to every account.

        Args:
            text: The launcher's text.
            labelled: The folders SELinux labels as programs beside the
                launcher's.

        Returns:
            Whether the launcher changed.

        Raises:
            OSError: When it cannot be written or opened to every account.
            subprocess.SubprocessError: When SELinux's label cannot be set.
        """
        folder = self.launcher_dir
        os.makedirs(folder, exist_ok=True)
        if self._os_name == "windows":
            is_changed = _write_bytes_if_changed(
                self.launcher_path, text.encode("utf-8")
            )
        else:
            os.chmod(folder, 0o755)
            is_changed = write_if_changed(self.launcher_path, text, 0o755)
        for path in labelled:
            self._platform.label_programs(path)
        self._platform.label_programs(folder)
        self._platform.open_to_accounts(self._machine.module_dir)
        return is_changed

    def let_go_of_others(self, enabled: set) -> list:
        """Give back the ``PATH`` of every account the record names that is not enabled, and forget it.

        An account whose ``PATH`` cannot be given back is a log line, and
        the others go on.

        Args:
            enabled: The enabled accounts.

        Returns:
            One note per account let go of.

        Raises:
            OSError: When the record cannot be written.
        """
        with self._lock:
            held = self._read_record()
        notes = []
        for account, record in held.items():
            if account in enabled:
                continue
            if record.get("is_path_set"):
                try:
                    self._let_go(account, record, str(record.get("password", "") or ""))
                except (ModuleApplyError, OSError, subprocess.SubprocessError) as error:
                    self._log(
                        f"{self.name}: the PATH of {account} stays: {_said(error)}"
                    )
            notes.append(f"let go of {account}")
        with self._lock:
            held = self._read_record()
            self._write_record(
                {name: record for name, record in held.items() if name in enabled}
            )
        return notes

    def let_go(self, account: str) -> None:
        """Give back one account's ``PATH`` with the login its record keeps, and forget the account.

        Args:
            account: The account.

        Raises:
            ModuleApplyError: ``credential_missing {account}``,
                ``credential_invalid {account}`` or ``apply_failed
                {detail}`` on Windows; the record then keeps the account.
            OSError: When a file cannot be written or the command cannot run.
            subprocess.SubprocessError: When it does not finish.
        """
        with self._lock:
            record = dict(self._read_record().get(account) or {})
        if record.get("is_path_set"):
            self._let_go(account, record, str(record.get("password", "") or ""))
        with self._lock:
            held = self._read_record()
            held.pop(account, None)
            self._write_record(held)

    def put_first(self, item: ProgramAccount, **fields) -> None:
        """Put the launcher's folder first on an account's ``PATH`` at its first enabling, and keep the record.

        Args:
            item: The account and, on Windows, its login.
            **fields: More of the account's record, kept with it.

        Raises:
            ModuleApplyError: ``account_unknown {account}``,
                ``account_no_profile {account}``, ``credential_missing
                {account}``, ``credential_invalid {account}``, or
                ``apply_failed {detail}`` when the ``PATH`` cannot be set.
        """
        with self._lock:
            held = self._read_record().get(item.account) or {}
        try:
            self._set_way_in(
                item, is_put_first=not held.get("is_path_set"), fields=fields
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ModuleApplyError(
                "apply_failed", {"detail": str(error)[:DETAIL_CHARS]}
            ) from None

    def records(self) -> dict:
        """Each account's record, by account.

        Returns:
            The records; empty when the file is not there or cannot be read.
        """
        with self._lock:
            return self._read_record()

    def remove_ways_in(self, passwords: dict) -> list:
        """Give back the ``PATH`` of every account the record names.

        An account whose ``PATH`` cannot be given back is a line, and the
        others go on.

        Args:
            passwords: Each account's login the latest state names, taken
                before the one the record keeps.

        Returns:
            What was given back or left, one line each.
        """
        with self._lock:
            records = self._read_record()
        lines = []
        for account, record in records.items():
            if not record.get("is_path_set"):
                continue
            password = passwords.get(account) or str(record.get("password", "") or "")
            try:
                self._let_go(account, record, password)
            except (ModuleApplyError, OSError, subprocess.SubprocessError) as error:
                lines.append(
                    f"{self.name}: the PATH of {account} stays: {_said(error)}"
                )
                continue
            lines.append(f"{self.name}: gave back the PATH of {account}")
            with self._lock:
                held = self._read_record()
                if account in held:
                    held[account] = {**held[account], "is_path_set": False}
                    self._write_record(held)
        return lines

    def entry_of(self, account: str) -> AccountEntry:
        """One account as the machine has it.

        Args:
            account: The account.

        Returns:
            The account.

        Raises:
            ModuleApplyError: ``account_unknown {account}`` for one it lacks,
                ``account_no_profile {account}`` for one with no profile yet.
        """
        try:
            return self._machine.lookup_account(account)
        except KeyError:
            code = (
                "account_no_profile"
                if self._os_name == "windows" and self._platform.has_account(account)
                else "account_unknown"
            )
            raise ModuleApplyError(code, {"account": account}) from None

    def _set_way_in(
        self, item: ProgramAccount, *, is_put_first: bool, fields: dict
    ) -> None:
        """Put the launcher's folder first on an account's ``PATH`` where asked, and keep the record.

        Raises:
            ModuleApplyError: ``account_unknown {account}``,
                ``account_no_profile {account}``, ``credential_missing
                {account}`` or ``credential_invalid {account}`` on Windows,
                and ``apply_failed {detail}`` when the entry cannot be made.
            OSError: When a file cannot be written as the account.
            subprocess.SubprocessError: When a command does not finish.
        """
        account = item.account
        entry = self.entry_of(account)
        with self._lock:
            held = dict(self._read_record().get(account) or {})
        record = {"account": account, **fields}
        if self._os_name == "windows":
            if not item.password:
                raise ModuleApplyError("credential_missing", {"account": account})
            is_made = bool(held.get("is_value_made"))
            if is_put_first:
                answer = self._windows_entry(
                    account, item.password, ENTRY_VERB_FIRST, False
                )
                is_made = is_made or bool(answer.get("is_made"))
            record["is_value_made"] = is_made
            record["password"] = item.password
        else:
            for note in self._path.set_module(
                account, entry, self.name, is_put_first=is_put_first
            ):
                self._log(f"{self.name}: {account}: {note}")
        record["is_path_set"] = True
        with self._lock:
            held = self._read_record()
            held[account] = record
            self._write_record(held)

    def _let_go(self, account: str, record: dict, password: str) -> None:
        """Give an account's ``PATH`` back: on Windows its entry taken out, elsewhere the module's folder out of ``env.sh``, and the line with the last program.

        Raises:
            ModuleApplyError: ``credential_missing {account}``,
                ``credential_invalid {account}`` or ``apply_failed
                {detail}`` on Windows.
            OSError: When a file cannot be written or the command cannot run.
            subprocess.SubprocessError: When it does not finish.
        """
        if self._os_name == "windows":
            if not password:
                raise ModuleApplyError("credential_missing", {"account": account})
            self._windows_entry(
                account,
                password,
                ENTRY_VERB_REMOVE,
                bool(record.get("is_value_made")),
            )
            return
        for note in self._path.drop_module(account, self.name):
            self._log(f"{self.name}: {account}: {note}")

    def _windows_entry(
        self, account: str, password: str, verb: str, is_made: bool
    ) -> dict:
        """Change the launcher folder's entry in a Windows account's user ``PATH``.

        Returns:
            The script's answer, ``{result, is_made}``.

        Raises:
            ModuleApplyError: ``credential_invalid {account}``, or
                ``apply_failed {detail}`` when the entry cannot be changed.
            OSError: When the run as the account cannot start.
        """
        answer = self._windows_run(
            account,
            password,
            AGENT_PROGRAM_WINDOWS_PATH_PARTS,
            {"verb": verb, "folder": self.launcher_dir, "is_made": is_made},
        )
        result = str(answer.get("result", "") or "")
        if verb != ENTRY_VERB_REMOVE and result not in (
            ENTRY_ADDED,
            ENTRY_PRESENT,
            ENTRY_MOVED,
        ):
            raise ModuleApplyError(
                "apply_failed", {"detail": f"the user PATH of {account}: {result}"}
            )
        return answer

    def _windows_run(
        self, account: str, password: str, parts: tuple, request: dict
    ) -> dict:
        """Run one of the package's scripts as a Windows account, its request on standard input.

        Returns:
            The last JSON object the script printed.

        Raises:
            ModuleApplyError: ``credential_invalid {account}``, or
                ``apply_failed {detail}`` when the script printed no answer.
            OSError: When the task cannot run.
        """
        result = self._platform.run_as_account(
            account,
            [
                AGENT_PROGRAM_WINDOWS_POWERSHELL,
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                windows_script(parts),
            ],
            stdin=json.dumps(request),
            password=password,
        )
        for line in reversed(result.stdout.splitlines()):
            text = line.strip()
            if not text.startswith("{"):
                continue
            try:
                answer = json.loads(text)
            except ValueError:
                continue
            if isinstance(answer, dict):
                return answer
        said = "\n".join(
            text for text in (result.stdout.strip(), result.stderr.strip()) if text
        )
        raise ModuleApplyError(
            "apply_failed", {"detail": f"{account}: {said[-DETAIL_CHARS:]}"}
        )

    def _read_record(self) -> dict:
        """Each account's record, by account. Call under the lock.

        Returns:
            The records; empty when the file is not there or cannot be read.
        """
        try:
            with open(self.record_path, "r", encoding="utf-8") as stream:
                held = json.load(stream)
        except (OSError, ValueError):
            return {}
        accounts = held.get("accounts") if isinstance(held, dict) else None
        if not isinstance(accounts, dict):
            return {}
        return {
            str(name): dict(record)
            for name, record in accounts.items()
            if isinstance(record, dict)
        }

    def _write_record(self, records: dict) -> None:
        """Keep each account's record, root-only, whole or not at all. Call under the lock.

        Raises:
            OSError: When the file cannot be written.
        """
        directory = self._machine.module_dir
        os.makedirs(directory, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=directory, prefix=".record_")
        try:
            if self._os_name == "windows":
                leave_to_system(self._run, temporary)
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump({"accounts": records}, stream, sort_keys=True)
            os.chmod(temporary, 0o600)
            os.replace(temporary, self.record_path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temporary)
            raise


class ProgramsModuleRunner(ModuleRunner):
    """Makes a command line program the first copy on each enabled account's ``PATH``."""

    is_service = False

    def __init__(
        self,
        *,
        hooks_class,
        platform,
        log=print,
        publish=None,
        run=subprocess_run.run,
        journal=subprocess_run.units_journal,
        machine: "ServiceMachine | None" = None,
    ):
        """
        Args:
            hooks_class: The module's :class:`ProgramHooks` subclass, made
                with ``platform``.
            platform: The machine's platform.
            log: Callable used for progress messages.
            publish: Called with ``(name, status)`` for transient states.
            run: Runs one command as :func:`subprocess_run.run` does.
            journal: Reads the tail of units' journals as
                :func:`subprocess_run.units_journal` does.
            machine: The machine, with its account lookup; None is the
                platform's own.
        """
        super().__init__(platform=platform, log=log, publish=publish)
        self._hooks = hooks_class(platform=platform)
        self.name = self._hooks.name
        self.runner = self._hooks.runner
        self._os_name = platform.os_name
        self._join = joiner(self._os_name)
        self._run = run
        self._journal = journal
        self._machine = (
            machine if machine is not None else machine_for(platform, self.name)
        )
        self._way_in = ProgramWayIn(
            platform=platform,
            name=self.name,
            program=self._hooks.program,
            machine=self._machine,
            log=log,
            run=run,
        )
        self._installer = None
        if self._hooks.installer_class is not None:
            self._installer = self._hooks.installer_class(platform=platform, log=log)
            self._installer.bind(self._machine, None)
        self._recipe: dict = {}
        self._config: dict = {}
        # The module copy's version, by the stamp of the file it was read from.
        self._version_read: tuple = (None, "")

    @property
    def hooks(self) -> ProgramHooks:
        """The module's hooks."""
        return self._hooks

    @property
    def package_dir(self) -> str:
        """The module's own copy, unpacked."""
        return self._join(self.module_dir, AGENT_PROGRAM_PACKAGE_DIR_NAME)

    @property
    def program_path(self) -> str:
        """The program in the module's own copy; the module's Node.js for a program npm installs into each account."""
        if self._installer is not None:
            return self._installer.node
        return self._join(self.package_dir, *self._hooks.program_parts())

    @property
    def runtime_path(self) -> str:
        """The interpreter that runs the program; empty for a program that runs itself."""
        parts = self._hooks.runtime_parts()
        return self._join(self.module_dir, *parts) if parts else ""

    @property
    def launcher_dir(self) -> str:
        """The launcher's folder, the one folder a ``PATH`` names."""
        return self._way_in.launcher_dir

    @property
    def launcher_path(self) -> str:
        """The launcher of the module's copy."""
        return self._way_in.launcher_path

    @property
    def record_path(self) -> str:
        """The record of each enabled account."""
        return self._way_in.record_path

    def take_recipe(self, recipe: dict) -> None:
        """Keep the recipe the state names, and hand it to the per-account install.

        Args:
            recipe: ``{runner, method, params}``.
        """
        self._recipe = dict(recipe)
        if self._installer is not None:
            self._installer.take_recipe(recipe)

    def take_source_sets(self, source_sets: dict) -> None:
        """Hand the state's ``source_sets`` section to the per-account install.

        Args:
            source_sets: ``{name: {probe, sources, variables}}``.
        """
        if self._installer is not None:
            self._installer.take_source_sets(source_sets)

    def take_config(self, config: dict) -> None:
        """Keep the configuration the state names.

        Args:
            config: ``{accounts: [{account, password}]}``.
        """
        self._config = dict(config)

    def verify(self, recipe: dict) -> bool:
        """Whether the module's own copy, or its Node.js, is in the module's directory.

        Args:
            recipe: The module's recipe, empty for a module the state does
                not name.

        Returns:
            True while the program's file is there.
        """
        return self.has_module_copy()

    def verify_environment(self) -> dict:
        """The variables the recipe's ``verify`` runs with: what the launcher sets, and the program's home folder in the module's directory.

        The folder is made root-only while the module's copy is there and
        the folder is missing. A folder that is not there is still named,
        and the program then writes no file of its own.

        Returns:
            What the launcher sets, its path variables among them, and
            ``{<home variable>: <module>/verify_home}``; empty for a program
            that names none of them.
        """
        environment = dict(
            tuple(self._hooks.launcher_variables) + self._path_variables()
        )
        name = self._hooks.home_variable
        if not name:
            return environment
        folder = self._join(self.module_dir, AGENT_PROGRAM_VERIFY_HOME_DIR_NAME)
        if self.has_module_copy():
            with contextlib.suppress(OSError):
                os.makedirs(folder, mode=0o700, exist_ok=True)
        environment[name] = folder
        return environment

    def has_module_copy(self) -> bool:
        """Whether the module's own copy, or its Node.js, is in the module's directory.

        Returns:
            True while the program's file is there, and the interpreter
            that runs it where the module names one.
        """
        path = self.program_path
        runtime = self.runtime_path
        return (
            bool(path)
            and os.path.isfile(path)
            and (not runtime or os.path.isfile(runtime))
        )

    def configure_steps(self, config: dict, want: str, steps: list) -> list:
        """``configure``, then per enabled account its ``npm {account}`` where npm installs the program, and its ``account {account}``.

        Args:
            config: The configuration the task's entry carries.
            want: The module's ``want``; a command line program starts
                nothing.
            steps: The core's ``configure`` and ``start`` or ``stop``.

        Returns:
            The steps, with no ``start`` and no ``stop``.
        """
        try:
            accounts = [held.account for held in self._hooks.parse(config).accounts]
        except ModuleApplyError:
            accounts = []
        planned = [
            ModuleStep(
                name=AGENT_STEP_CONFIGURE,
                run=functools.partial(self._run_configure, dict(config)),
            )
        ]
        for account in accounts:
            if self._installer is not None:
                planned.append(
                    ModuleStep(
                        name=AGENT_STEP_NPM,
                        params={"account": account},
                        run=functools.partial(self._run_npm, dict(config), account),
                    )
                )
            planned.append(
                ModuleStep(
                    name=AGENT_STEP_ACCOUNT,
                    params={"account": account},
                    run=functools.partial(self._run_account, dict(config), account),
                )
            )
        return planned

    def write_account_settings(self, account: str) -> list:
        """Write again what the module keeps in an enabled account's own files, as the account.

        Args:
            account: The account.

        Returns:
            What was written or left, one line each; empty for an
            account the configuration the state names does not enable.

        Raises:
            OSError: When a file cannot be read or written.
            ModuleApplyError: ``account_unknown {account}``,
                ``account_no_profile {account}`` or ``credential_invalid
                {account}``.
        """
        try:
            item = self._account_of(self._config, account)
        except ModuleApplyError:
            return []
        return self._hooks.write_account_settings(
            item, self._way_in.entry_of(account).home
        )

    def validate(self, config: dict) -> None:
        """Parse and check a configuration for this system.

        Args:
            config: The desired configuration.

        Raises:
            ModuleApplyError: Naming the first problem found.
        """
        self._hooks.parse(config)

    def apply(self, config: dict) -> None:
        """Write the launcher and let go of every account no longer enabled.

        Args:
            config: The desired configuration.

        Raises:
            ModuleApplyError: When the configuration is refused or the
                machine will not take it.
        """
        self._run_configure(dict(config), None)

    def is_active(self) -> bool:
        """A command line program reads running once configured.

        Returns:
            True.
        """
        return True

    def is_installing(self) -> bool:
        """Whether an account's npm install runs or is waited on."""
        return self._installer is not None and bool(self._installer.installing)

    def remove_configuration(self) -> None:
        """Take every account the record names off the module: its ``PATH`` given back."""
        for line in self.remove_ways_in():
            self._log(line)

    def uninstall(self, recipe: dict) -> None:
        """Stop every install still running, give every account's ``PATH`` back, then remove the module's directory.

        The module's directory holds its copy or its Node.js, its launcher
        and its record.

        Args:
            recipe: The module's recipe.

        Raises:
            OSError: When the system will not stop an install.
        """
        if self._installer is not None:
            self._installer.stop_installs()
        for line in self.remove_ways_in():
            self._log(line)
        self._remove_module_dir()

    def remove_ways_in(self) -> list:
        """Give back the ``PATH`` of every account the record names.

        An account whose ``PATH`` cannot be given back is a line, and the
        others go on.

        Returns:
            What was given back or left, one line each.
        """
        return self._way_in.remove_ways_in(self._passwords())

    def details(self, recipe: dict) -> dict:
        """Whether the module's copy is there, and its version.

        Args:
            recipe: The module's recipe, empty for a module the state does
                not name.

        Returns:
            ``{has_module_copy, version}``: ``version`` the module copy's,
            or for a program npm installs into each account the oldest
            version an account's npm step installed; empty while there is
            none.
        """
        return {
            "has_module_copy": self.has_module_copy(),
            "version": self._module_version(),
        }

    def journal_text(self, lines: int) -> list:
        """The agent's own lines that name the module, its journal on Linux and its log elsewhere.

        Args:
            lines: How many lines to return at most.

        Returns:
            The lines, oldest first.
        """
        if self._os_name != "linux":
            return self._agent_log_lines(lines)
        pattern = re.compile(AGENT_TASK_LINE_PATTERN)
        named = [
            line
            for line in self._journal(
                [AGENT_SERVICE_NAME], AGENT_PROGRAM_JOURNAL_SCAN_LINES
            )
            if self.name in line and not pattern.search(line)
        ]
        return named[-lines:]

    # --- the steps ---

    def _run_configure(self, config: dict, context) -> None:
        """The ``configure`` step: every account no longer enabled let go, and the launcher written.

        Raises:
            ModuleApplyError: The configuration's refusal, and ``apply_failed
                {detail}`` when the launcher cannot be written.
        """
        parsed = self._hooks.parse(config)
        enabled = {item.account for item in parsed.accounts}
        try:
            notes = self._way_in.let_go_of_others(enabled)
            if self._installer is not None:
                notes += self._installer.prepare_module()
            if self._write_launcher():
                notes.append("wrote the launcher")
        except (OSError, subprocess.SubprocessError) as error:
            raise ModuleApplyError(
                "apply_failed", {"detail": str(error)[:DETAIL_CHARS]}
            ) from None
        self._log(f"{self.name}: " + "; ".join(notes or ["unchanged"]))

    def _run_npm(self, config: dict, account: str, context) -> None:
        """The ``npm {account}`` step: the program installed into the account's own directory unless a whole install is there.

        Raises:
            ModuleApplyError: ``account_unknown {account}``,
                ``account_no_profile {account}``, the install's failure
                under the module's codes, and ``apply_failed {detail}`` for
                a failure of the system.
            ModuleInstallPending: While the account's install still runs.
        """
        item = self._account_of(config, account)
        entry = self._way_in.entry_of(account)
        try:
            notes = self._installer.prepare(None, item, entry)
        except (OSError, subprocess.SubprocessError) as error:
            raise ModuleApplyError(
                "apply_failed", {"detail": str(error)[:DETAIL_CHARS]}
            ) from None
        if account in self._installer.installing:
            raise ModuleInstallPending(account)
        for note in notes:
            self._log(f"{self.name}: {note}")

    def _run_account(self, config: dict, account: str, context) -> None:
        """The ``account {account}`` step: the module's copy put first at the account's first enabling, and the account's settings the module writes.

        Raises:
            ModuleApplyError: ``account_unknown {account}``,
                ``account_no_profile {account}``, ``credential_invalid
                {account}``, or ``apply_failed {detail}`` when the ``PATH``
                cannot be set or the settings cannot be written.
        """
        item = self._account_of(config, account)
        fields = {}
        if self._installer is not None:
            held = self._way_in.records().get(account) or {}
            fields["version"] = self._installer.installed(account) or str(
                held.get("version", "") or ""
            )
        self._way_in.put_first(item, **fields)
        try:
            notes = self._hooks.write_account_settings(
                item, self._way_in.entry_of(account).home
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ModuleApplyError(
                "apply_failed", {"detail": str(error)[:DETAIL_CHARS]}
            ) from None
        for note in notes:
            self._log(f"{self.name}: {note}")
        self._log(f"{self.name}: {account} runs the module's copy first")

    def _account_of(self, config: dict, account: str) -> ProgramAccount:
        """One enabled account the configuration names.

        Raises:
            ModuleApplyError: The configuration's refusal, and
                ``account_unknown {account}`` for an account it does not
                name.
        """
        parsed = self._hooks.parse(config)
        for item in parsed.accounts:
            if item.account == account:
                return item
        raise ModuleApplyError("account_unknown", {"account": account})

    # --- the files ---

    def _write_launcher(self) -> bool:
        """Write the launcher beside the module's copy while the copy is there.

        Returns:
            Whether the launcher changed.

        Raises:
            OSError: When it cannot be written or opened to every account.
            subprocess.SubprocessError: When SELinux's label cannot be set.
        """
        if not self.has_module_copy():
            return False
        variables = self._hooks.launcher_variables
        if self._installer is None:
            labelled = [self.package_dir] + [
                path
                for path in unpacked_paths(
                    self._recipe, module_dir=self.module_dir, join=self._join
                )
                if path != self.package_dir
            ]
            return self._way_in.write_launcher(
                launcher_text(
                    self.program_path,
                    tuple(variables) + self._path_variables(),
                    self._os_name,
                    self.runtime_path,
                ),
                tuple(labelled),
            )
        return self._way_in.write_launcher(
            self._installer.launcher_text(variables),
            tuple(
                unpacked_paths(
                    self._recipe, module_dir=self.module_dir, join=self._join
                )
            ),
        )

    def _remove_module_dir(self) -> None:
        """Delete the module's directory, trying again while a file of it stays."""
        directory = self.module_dir
        for _turn in range(REMOVE_TRIES):
            remove_tree(directory)
            if not os.path.exists(directory):
                return
            time.sleep(REMOVE_RETRY_S)

    # --- what the state names ---

    def _passwords(self) -> dict:
        """Each enabled account's password the latest state names."""
        accounts = self._config.get("accounts")
        return {
            str(entry.get("account", "") or ""): str(entry.get("password", "") or "")
            for entry in (accounts if isinstance(accounts, list) else [])
            if isinstance(entry, dict)
        }

    def _module_version(self) -> str:
        """The module copy's version, or the oldest an account's npm step installed; empty while there is none.

        The copy's version is read once per program file; a read that finds
        none runs again at the next call.
        """
        if self._installer is not None:
            versions = [
                str(record.get("version", "") or "")
                for record in self._way_in.records().values()
                if first_version(str(record.get("version", "") or ""))
            ]
            return min(versions, key=version_numbers) if versions else ""
        argument = self._hooks.version_argument
        path = (
            self.program_path
            if argument
            else self._join(self.package_dir, "package.json")
        )
        stamp = file_stamp(path)
        if stamp is None:
            return ""
        held_stamp, held_version = self._version_read
        if held_stamp == stamp:
            return held_version
        if argument:
            version = self._printed_version(argument)
        else:
            try:
                with open(path, "r", encoding="utf-8") as stream:
                    version = first_version(
                        str(json.load(stream).get("version", "") or "")
                    )
            except (OSError, ValueError, AttributeError):
                version = ""
        if version:
            self._version_read = (stamp, version)
        return version

    def _printed_version(self, argument: str) -> str:
        """The first dotted number the program prints for its version argument."""
        try:
            result = self._run(
                [self.program_path, argument],
                is_checked=False,
                timeout_s=VERSION_TIMEOUT_S,
                environment=self.verify_environment(),
            )
        except (OSError, subprocess.SubprocessError):
            return ""
        return first_version(getattr(result, "stdout", "") or "")

    def _path_variables(self) -> tuple:
        """Each path variable with its path in the module's directory."""
        return tuple(
            (name, self._join(self.module_dir, *parts))
            for name, parts in self._hooks.path_variables
        )


def version_numbers(version: str) -> tuple:
    """The numbers of a version's first dotted number, which orders versions. Pure.

    Args:
        version: Such as ``1.0.106``.

    Returns:
        Its numbers; none for a version with no dotted number.
    """
    found = first_version(version)
    return tuple(int(part) for part in found.split(".")) if found else ()


def _said(error: BaseException) -> str:
    """What a failure says, its code for a refusal. Pure."""
    if isinstance(error, ModuleApplyError):
        return error.code
    return str(error)[:DETAIL_CHARS]


def _write_bytes_if_changed(path: str, data: bytes) -> bool:
    """Write a file whole unless it already holds these bytes.

    Returns:
        Whether it changed.

    Raises:
        OSError: When the file cannot be written.
    """
    try:
        with open(path, "rb") as stream:
            if stream.read() == data:
                return False
    except OSError:
        pass
    temporary = path + ".new"
    with open(temporary, "wb") as stream:
        stream.write(data)
    os.replace(temporary, path)
    return True
