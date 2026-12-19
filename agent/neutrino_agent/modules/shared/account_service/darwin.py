"""A module's instances on macOS: one LaunchDaemon per account.

Each instance is a LaunchDaemon whose plist names the account in
``UserName``, so root's launchd starts the program as that account with no
password, its output appended to the instance's file under the agents' log
directory. The log file belongs to the account, mode 0600. A plist that
changed, or a job launchd does not hold, is loaded again. A file the
program reads that its account must not change is root's, mode 0600, in a
folder of root's, mode 0700, each with an access entry that lets the
account alone read it: every account's group on a Mac is ``staff``.

A module run in the desktop session has a LaunchAgent per instance
instead, under ``/Library/LaunchAgents``, which launchd loads into the GUI
session of every account at its login. Its one argument line runs the
instance's script for its own account and ends at once for any other, so
nothing of the instance reaches another account's session; the script, a
file root keeps that the account alone reads, sets the environment, the
umask and the working folder and appends the output to the account's log
file. The account is signed in while ``loginwindow`` runs as it; the job is
loaded and read in ``gui/<uid>``, and a stop deletes the plist, so the next
login loads nothing.

Not pure: writes under ``/Library`` and drives launchd.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import os
import plistlib
import shlex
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
    ACCOUNT_SERVICE_DARWIN_SESSION_PROCESS,
    ACCOUNT_SERVICE_DARWIN_SESSION_TYPE,
    ACCOUNT_SERVICE_DARWIN_READ_FILE_RIGHTS,
    ACCOUNT_SERVICE_LOG_SUFFIX,
    ACCOUNT_SERVICE_PLIST_SUFFIX,
    ACCOUNT_SERVICE_READ_DIR_MODE,
    ACCOUNT_SERVICE_READ_FILE_MODE,
    ACCOUNT_SERVICE_SESSION_DIR_NAME,
    ACCOUNT_SERVICE_SIGNED_OUT_CODE,
)
from neutrino_agent.modules.shared.handle_walk import make_dirs, open_dir

# How the layer takes a path's folder here.
dirname = os.path.dirname
# The script one instance runs in the desktop session, in its session folder.
SESSION_SCRIPT_NAME = "run.sh"
# What a LaunchAgent runs: the script for its own account, nothing for any
# other; ``$1`` is the account's uid and ``$2`` the script.
SESSION_GATE = '[ "$(/usr/bin/id -u)" = "$1" ] || exit 0; exec /bin/sh "$2"'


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
        "ProgramArguments": list(service.command),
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


def render_session_plist(service, *, uid: int, script: str) -> bytes:
    """One instance's LaunchAgent in the desktop session.

    Args:
        service: The service.
        uid: The account's uid, the one account the job runs the script for.
        script: The instance's script.

    Returns:
        The plist, as XML: loaded in the GUI session alone, started at its
        login, and started again only when the program fails.
    """
    document = {
        "Label": label(service.name, service.account),
        "ProgramArguments": ["/bin/sh", "-c", SESSION_GATE, "sh", str(uid), script],
        "LimitLoadToSessionType": ACCOUNT_SERVICE_DARWIN_SESSION_TYPE,
        "RunAtLoad": True,
        "KeepAlive": {"SuccessfulExit": False},
    }
    if service.is_process_group_abandoned:
        document["AbandonProcessGroup"] = True
    return plistlib.dumps(document)


def render_session_script(service, *, home: str, log_path: str) -> str:
    """The script one instance runs in the desktop session. Pure.

    Args:
        service: The service.
        home: The account's home, where a service that starts in ``~`` runs.
        log_path: The file its output and its errors are appended to; unread
            for a service whose output is discarded.

    Returns:
        The script: the environment exported, the umask set, the working
        folder entered, the program run with its output appended to the log.
    """
    lines = ["#!/bin/sh"]
    lines += [
        f"export {name}={shlex.quote(str(value))}"
        for name, value in service.environment.items()
    ]
    if service.umask:
        lines.append(f"umask {service.umask}")
    if service.working_directory:
        directory = (
            home if service.working_directory == "~" else service.working_directory
        )
        lines.append(f"cd {shlex.quote(directory)} || exit 1")
    command = " ".join(shlex.quote(str(part)) for part in service.command)
    output = (
        "> /dev/null 2>&1"
        if service.is_output_discarded
        else f">> {shlex.quote(log_path)} 2>&1"
    )
    lines.append(f"exec {command} {output}")
    return "\n".join(lines) + "\n"


def plist_path(service, machine) -> str:
    """Where one instance's plist is written: a LaunchAgent in the desktop session, a LaunchDaemon otherwise."""
    folder = (
        machine.launch_agents_dir
        if machine.is_in_desktop_session
        else machine.launchd_dir
    )
    return os.path.join(
        folder, label(service.name, service.account) + ACCOUNT_SERVICE_PLIST_SUFFIX
    )


def daemon_path(service, machine) -> str:
    """Where one instance's LaunchDaemon is, outside the desktop session."""
    return os.path.join(
        machine.launchd_dir,
        label(service.name, service.account) + ACCOUNT_SERVICE_PLIST_SUFFIX,
    )


def session_dir(service, machine) -> str:
    """The folder root keeps that holds one instance's script in the desktop session."""
    return os.path.join(
        machine.module_dir, ACCOUNT_SERVICE_SESSION_DIR_NAME, service.account
    )


def define(template, machine) -> bool:
    """Nothing is shared: each instance has its own plist."""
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
    if machine.is_in_desktop_session:
        return _write_session(service, entry, log, machine) or is_changed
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
    """Enable the job, then load it, booting it out first when it changed or is not held.

    In the desktop session the job is loaded into the account's GUI session
    while the account is signed in; otherwise its next login loads it.
    """
    name = label(service.name, service.account)
    if machine.is_in_desktop_session:
        uid = machine.lookup_account(service.account).uid
        if not _is_signed_in(uid, machine):
            return
        domain = f"gui/{uid}"
        machine.run(["launchctl", "enable", f"{domain}/{name}"], is_checked=False)
        if is_restart or not _is_loaded(name, machine, domain):
            machine.run(["launchctl", "bootout", f"{domain}/{name}"], is_checked=False)
            machine.run(
                ["launchctl", "bootstrap", domain, plist_path(service, machine)]
            )
        return
    machine.run(["launchctl", "enable", f"system/{name}"], is_checked=False)
    if is_restart or not _is_loaded(name, machine):
        machine.run(["launchctl", "bootout", f"system/{name}"], is_checked=False)
        machine.run(["launchctl", "bootstrap", "system", plist_path(service, machine)])


def stop(service, machine) -> None:
    """Disable the job and boot it out, so it stays stopped across a reboot.

    In the desktop session the job is booted out of the account's GUI
    session and its plist deleted, so no login loads it.
    """
    name = label(service.name, service.account)
    if machine.is_in_desktop_session:
        with contextlib.suppress(KeyError):
            uid = machine.lookup_account(service.account).uid
            machine.run(["launchctl", "bootout", f"gui/{uid}/{name}"], is_checked=False)
        with contextlib.suppress(OSError):
            os.unlink(plist_path(service, machine))
        return
    machine.run(["launchctl", "disable", f"system/{name}"], is_checked=False)
    machine.run(["launchctl", "bootout", f"system/{name}"], is_checked=False)


def remove(service, machine) -> None:
    """Boot the job out and delete its plist, its log and the account's files."""
    stop(service, machine)
    paths = [plist_path(service, machine)]
    if not service.is_output_discarded:
        paths.append(log_path(service.name, service.account, machine, service.log_name))
    if machine.is_in_desktop_session:
        paths.append(os.path.join(session_dir(service, machine), SESSION_SCRIPT_NAME))
    for path in paths:
        with contextlib.suppress(OSError):
            os.unlink(path)
    if machine.is_in_desktop_session:
        with contextlib.suppress(OSError):
            os.rmdir(session_dir(service, machine))
    remove_account_files(service, machine.chown)
    remove_read_files(service)


def states(services: list, machine) -> dict:
    """Whether launchd runs each instance's job, and in the desktop session whether its account is signed in."""
    if machine.is_in_desktop_session:
        held = {}
        for service in services:
            try:
                uid = machine.lookup_account(service.account).uid
            except KeyError:
                held[service.account] = {"is_running": False, "code": ""}
                continue
            is_signed_in = _is_signed_in(uid, machine)
            held[service.account] = {
                "is_running": is_signed_in
                and _is_running(
                    label(service.name, service.account), machine, f"gui/{uid}"
                ),
                "code": "" if is_signed_in else ACCOUNT_SERVICE_SIGNED_OUT_CODE,
            }
        return held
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


def _is_loaded(name: str, machine, domain: str = "system") -> bool:
    result = machine.run(["launchctl", "print", f"{domain}/{name}"], is_checked=False)
    return result.is_success


def _is_running(name: str, machine, domain: str = "system") -> bool:
    try:
        result = machine.run(
            ["launchctl", "print", f"{domain}/{name}"], is_checked=False
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.is_success and "state = running" in result.stdout


def _is_signed_in(uid: int, machine) -> bool:
    """Whether the account is signed in at the desktop: ``loginwindow`` runs as it."""
    try:
        result = machine.run(
            [
                "/usr/bin/pgrep",
                "-u",
                str(uid),
                "-x",
                ACCOUNT_SERVICE_DARWIN_SESSION_PROCESS,
            ],
            is_checked=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.is_success


def _write_session(service, entry, log: str, machine) -> bool:
    """Write one instance's script root keeps and its LaunchAgent, and take an earlier version's LaunchDaemon away; whether one changed."""
    daemon = daemon_path(service, machine)
    if os.path.lexists(daemon):
        name = label(service.name, service.account)
        machine.run(["launchctl", "bootout", f"system/{name}"], is_checked=False)
        with contextlib.suppress(OSError):
            os.unlink(daemon)
    directory = session_dir(service, machine)
    parent = os.path.dirname(directory)
    os.makedirs(parent, mode=0o755, exist_ok=True)
    os.chmod(parent, 0o755)
    make_read_dir(directory, service.account, machine)
    script = os.path.join(directory, SESSION_SCRIPT_NAME)
    is_changed = write_read_file(
        script,
        render_session_script(service, home=entry.home, log_path=log),
        service.account,
        machine,
    )
    os.makedirs(machine.launch_agents_dir, mode=0o755, exist_ok=True)
    plist = render_session_plist(service, uid=entry.uid, script=script)
    return (
        write_if_changed(plist_path(service, machine), plist.decode("utf-8"), 0o644)
        or is_changed
    )
