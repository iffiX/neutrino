"""A module's instances on macOS: one LaunchDaemon per account.

Each instance is a LaunchDaemon whose plist names the account in
``UserName``, so root's launchd starts the program as that account with no
password, its output appended to the instance's file under the agents' log
directory. The log file belongs to the account, mode 0600. A plist that
changed, or a job launchd does not hold, is loaded again. A file the
program reads that its account must not change is root's, mode 0600, in a
folder of root's, mode 0700, each with an access entry that lets the
account alone read it: every account's group on a Mac is ``staff``.

What a build that ran the instances in their accounts' desktop sessions
left, the LaunchAgents and their scripts, goes at the next define.

Not pure: writes under ``/Library`` and drives launchd.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import os
import plistlib
import shlex
import shutil
import stat
import subprocess

from neutrino_agent.modules.shared.account_service import (
    clear_files,
    label,
    remove_account_files,
    remove_read_files,
    write_account_files,
    write_if_changed,
    write_read_files,
    write_root_file,
)
from neutrino_agent.modules.shared.account_service.constants import (
    ACCOUNT_SERVICE_DARWIN_READ_DIR_RIGHTS,
    ACCOUNT_SERVICE_DARWIN_READ_FILE_RIGHTS,
    ACCOUNT_SERVICE_DARWIN_SHELL,
    ACCOUNT_SERVICE_LOG_SUFFIX,
    ACCOUNT_SERVICE_PLIST_SUFFIX,
    ACCOUNT_SERVICE_READ_DIR_MODE,
    ACCOUNT_SERVICE_READ_FILE_MODE,
    ACCOUNT_SERVICE_REMOVE_PROGRAM,
    ACCOUNT_SERVICE_SESSION_DIR_NAME,
)
from neutrino_agent.modules.shared.handle_walk import make_dirs, open_dir

# How the layer takes a path's folder here.
dirname = os.path.dirname


def render_plist(service, *, home: str, log_path: str) -> bytes:
    """One instance's LaunchDaemon.

    Args:
        service: The service.
        home: The account's home, where a service that starts in ``~`` runs.
        log_path: The file its output and its errors are appended to; unread
            for a service whose output is discarded.

    Returns:
        The plist, as XML.
    """
    document = {
        "Label": label(service.name, service.account),
        "UserName": service.account,
        "ProgramArguments": program_arguments(service),
        "RunAtLoad": True,
        "KeepAlive": True,
    }
    if not service.is_output_discarded:
        document["StandardOutPath"] = log_path
        document["StandardErrorPath"] = log_path
    if service.environment:
        document["EnvironmentVariables"] = dict(service.environment)
    if service.working_directory:
        document["WorkingDirectory"] = (
            home if service.working_directory == "~" else service.working_directory
        )
    if service.umask:
        document["Umask"] = int(service.umask, 8)
    if service.is_process_group_abandoned:
        document["AbandonProcessGroup"] = True
    return plistlib.dumps(document)


def program_arguments(service) -> list:
    """The job's argument vector: the command, behind a shell that deletes the stale files first when the service names some.

    Args:
        service: The service.

    Returns:
        The command; with stale files, ``/bin/sh -c '/bin/rm -f -- <files>;
        exec "$@"' sh <command>``.
    """
    if not service.stale_files:
        return list(service.command)
    files = " ".join(shlex.quote(path) for path in service.stale_files)
    script = f'{ACCOUNT_SERVICE_REMOVE_PROGRAM} -f -- {files}; exec "$@"'
    return [
        ACCOUNT_SERVICE_DARWIN_SHELL,
        "-c",
        script,
        os.path.basename(ACCOUNT_SERVICE_DARWIN_SHELL),
        *service.command,
    ]


def plist_path(service, machine) -> str:
    """Where one instance's plist is written."""
    return os.path.join(
        machine.launchd_dir,
        label(service.name, service.account) + ACCOUNT_SERVICE_PLIST_SUFFIX,
    )


def define(template, machine) -> bool:
    """Nothing is shared: each instance has its own plist.

    What a build that ran the module's instances in the desktop session
    left is taken away.
    """
    _retire_session_agents(template.name, machine)
    return False


def make_read_dir(directory: str, account: str, machine) -> None:
    """Make root's folder, mode 0700, with an access entry that lets the account read it.

    Raises:
        KeyError: When the machine does not have the account.
        OSError: When a level is a link, or the folder cannot be made or
            given.
        subprocess.CalledProcessError: When ``chmod`` refuses the entry.
    """
    machine.lookup_account(account)
    mode = ACCOUNT_SERVICE_READ_DIR_MODE["darwin"]
    make_dirs(directory, mode)
    descriptor = open_dir(directory)
    try:
        held = os.fstat(descriptor)
        if (held.st_uid, held.st_gid) != (0, 0):
            machine.chown(descriptor, 0, 0)
        if stat.S_IMODE(held.st_mode) != mode:
            os.fchmod(descriptor, mode)
        if held.st_uid != 0:
            clear_files(descriptor)
    finally:
        os.close(descriptor)
    entry = _read_entry(account, ACCOUNT_SERVICE_DARWIN_READ_DIR_RIGHTS)
    listed = machine.run(["/bin/ls", "-led", directory], is_checked=False)
    held = [
        line.split(":", 1)[1].strip()
        for line in (listed.stdout or "").splitlines()[1:]
        if ":" in line
    ]
    if held == [entry]:
        return
    machine.run(["/bin/chmod", "-N", directory], is_checked=False)
    machine.run(["/bin/chmod", "+a", entry, directory])


def write_read_file(path: str, text: str, account: str, machine) -> bool:
    """Write one file root's, mode 0600, that the account reads by an access entry, unless it holds this text.

    Raises:
        KeyError: When the machine does not have the account.
        OSError: When the file cannot be written.
        subprocess.CalledProcessError: When ``chmod`` refuses the entry.
    """
    machine.lookup_account(account)
    entry = _read_entry(account, ACCOUNT_SERVICE_DARWIN_READ_FILE_RIGHTS)
    return write_root_file(
        path,
        text.encode("utf-8"),
        ACCOUNT_SERVICE_READ_FILE_MODE["darwin"],
        owner=(0, 0),
        chown=machine.chown,
        staged=lambda new: machine.run(["/bin/chmod", "+a", entry, new]),
    )


def _read_entry(account: str, rights: str) -> str:
    """The access entry that lets one account read a file or a folder. Pure."""
    return f"user:{account} allow {rights}"


def write(service, machine) -> bool:
    """Write the account's files, its read files, its log and its plist; whether one changed."""
    entry = machine.lookup_account(service.account)
    is_changed = write_account_files(service, entry, machine)
    is_changed = write_read_files(service, machine) or is_changed
    log = log_path(service.name, service.account, machine, service.log_name)
    if not service.is_output_discarded:
        os.makedirs(machine.log_dir, mode=0o755, exist_ok=True)
        with open(log, "a", encoding="utf-8"):
            pass
        os.chmod(log, 0o600)
        machine.chown(log, entry.uid, entry.gid)
    plist = render_plist(service, home=entry.home, log_path=log)
    return (
        write_if_changed(
            plist_path(service, machine),
            plist.decode("utf-8"),
            0o600 if service.is_environment_secret else 0o644,
        )
        or is_changed
    )


def start(service, machine, *, is_restart: bool) -> None:
    """Enable the job, then load it, booting it out first when it changed or is not held."""
    name = label(service.name, service.account)
    machine.run(["launchctl", "enable", f"system/{name}"], is_checked=False)
    if is_restart or not _is_loaded(name, machine):
        machine.run(["launchctl", "bootout", f"system/{name}"], is_checked=False)
        machine.run(["launchctl", "bootstrap", "system", plist_path(service, machine)])


def stop(service, machine) -> None:
    """Disable the job and boot it out, so it stays stopped across a reboot."""
    name = label(service.name, service.account)
    machine.run(["launchctl", "disable", f"system/{name}"], is_checked=False)
    machine.run(["launchctl", "bootout", f"system/{name}"], is_checked=False)


def remove(service, machine) -> None:
    """Boot the job out and delete its plist, its log and the account's files."""
    stop(service, machine)
    paths = [plist_path(service, machine)]
    if not service.is_output_discarded:
        paths.append(log_path(service.name, service.account, machine, service.log_name))
    for path in paths:
        with contextlib.suppress(OSError):
            os.unlink(path)
    remove_account_files(service, machine.chown)
    remove_read_files(service)


def states(services: list, machine) -> dict:
    """Whether launchd runs each instance's job."""
    return {
        service.account: {
            "is_running": _is_running(label(service.name, service.account), machine),
            "code": "",
        }
        for service in services
    }


def forget(name: str, machine) -> None:
    """Nothing is shared: each instance's plist went with it."""


def units(services: list, machine) -> list:
    """No journal: launchd keeps none."""
    return []


def log_path(name: str, account: str, machine, log_name: str) -> str:
    """The file one instance's output goes to under the agents' log directory."""
    return os.path.join(
        machine.log_dir, log_name or f"{name}_{account}{ACCOUNT_SERVICE_LOG_SUFFIX}"
    )


def _is_loaded(name: str, machine) -> bool:
    result = machine.run(["launchctl", "print", f"system/{name}"], is_checked=False)
    return result.is_success


def _is_running(name: str, machine) -> bool:
    try:
        result = machine.run(["launchctl", "print", f"system/{name}"], is_checked=False)
    except (OSError, subprocess.SubprocessError):
        return False
    return result.is_success and "state = running" in result.stdout


def _retire_session_agents(name: str, machine) -> None:
    """Take away what a build that ran a module's instances in the desktop session left.

    Each instance's LaunchAgent is booted out of its account's GUI session
    and deleted, and the module's ``session/`` folder, which held the
    scripts, goes.
    """
    prefix = label(name, "")
    try:
        held = os.listdir(machine.launch_agents_dir)
    except OSError:
        held = []
    for plist in sorted(held):
        if not plist.startswith(prefix) or not plist.endswith(
            ACCOUNT_SERVICE_PLIST_SUFFIX
        ):
            continue
        job = plist[: -len(ACCOUNT_SERVICE_PLIST_SUFFIX)]
        account = job[len(prefix) :]
        with contextlib.suppress(KeyError):
            uid = machine.lookup_account(account).uid
            machine.run(["launchctl", "bootout", f"gui/{uid}/{job}"], is_checked=False)
        with contextlib.suppress(OSError):
            os.unlink(os.path.join(machine.launch_agents_dir, plist))
    shutil.rmtree(
        os.path.join(machine.module_dir, ACCOUNT_SERVICE_SESSION_DIR_NAME),
        ignore_errors=True,
    )
