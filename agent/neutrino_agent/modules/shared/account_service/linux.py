"""A module's instances on Linux: one systemd template unit, one instance per account.

The template ``neutrino_<module>@.service`` runs the program as ``User=%i``,
systemd's name for the instance's account, from a per-account environment
file when the service has one. An instance whose files changed is started
again; an unchanged one is only kept up.

A file the program reads that its account must not change is root's
alone, mode 0600, in a folder of root's alone, mode 0700, each with one
access entry that lets the one account read it, set whole by ``setfacl``.

A module run in the desktop session has a template unit of the user
manager instead, ``/etc/systemd/user/neutrino_<module>@.service``, which
runs for the account it names alone, starts with that account's
``graphical-session.target`` and stops with it. Each account's environment
is such a root's file the account reads, since the user manager reads it as
the account, and the output is appended to a file of the account's under
the agent's log directory. The instance is enabled for every user manager
with ``systemctl --global`` and started and read in the account's own
manager with ``systemctl --user -M <account>@``; the account is signed in
while its ``graphical-session.target`` is active.

Not pure: writes under ``/etc`` and the state root, and drives systemd.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import os
import stat
import subprocess

from neutrino_agent.modules.shared.account_service import (
    ROOT_FILE_READ_FLAGS,
    clear_files,
    remove_account_files,
    remove_read_files,
    unit_name,
    write_account_files,
    write_if_changed,
    write_read_files,
    write_root_file,
)
from neutrino_agent.modules.shared.account_service.constants import (
    ACCOUNT_SERVICE_ENVIRONMENT_SUFFIX,
    ACCOUNT_SERVICE_LOG_SUFFIX,
    ACCOUNT_SERVICE_READ_DIR_ACL,
    ACCOUNT_SERVICE_READ_DIR_MODE,
    ACCOUNT_SERVICE_READ_FILE_ACL,
    ACCOUNT_SERVICE_READ_FILE_MODE,
    ACCOUNT_SERVICE_SESSION_DIR_NAME,
    ACCOUNT_SERVICE_SESSION_ENVIRONMENT_NAME,
    ACCOUNT_SERVICE_SESSION_TARGET,
    ACCOUNT_SERVICE_SIGNED_OUT_CODE,
    ACCOUNT_SERVICE_TEMPLATE_ACCOUNT,
    ACCOUNT_SERVICE_UNIT_PREFIX,
    ACCOUNT_SERVICE_UNIT_SUFFIX,
)
from neutrino_agent.modules.shared.handle_walk import make_dirs, open_dir

# How the layer takes a path's folder here.
dirname = os.path.dirname
# The folder of the units ``multi-user.target`` wants, which an enabled
# instance of a system template is linked in.
SYSTEM_WANTS_DIR_NAME = "multi-user.target.wants"


def render_unit(template, *, environment_dir: str) -> str:
    """The template unit every instance of one module runs from.

    Args:
        template: The service of the instance whose account is ``%i``.
        environment_dir: Where each account's environment file is; read
            only when the template has an environment.

    Returns:
        The unit file's text.
    """
    lines = [
        "[Unit]",
        f"Description={template.title} for {ACCOUNT_SERVICE_TEMPLATE_ACCOUNT}",
        "After=network-online.target",
        "Wants=network-online.target",
        "",
        "[Service]",
        "Type=simple",
        f"User={ACCOUNT_SERVICE_TEMPLATE_ACCOUNT}",
    ]
    if template.environment:
        path = _environment_path(environment_dir, ACCOUNT_SERVICE_TEMPLATE_ACCOUNT)
        lines.append(f"EnvironmentFile={path}")
    if template.working_directory:
        lines.append(f"WorkingDirectory={template.working_directory}")
    if template.umask:
        lines.append(f"UMask={template.umask}")
    if template.is_output_discarded:
        lines += ["StandardOutput=null", "StandardError=null"]
    lines += [
        f"ExecStart={' '.join(template.command)}",
        "Restart=always",
        "RestartSec=10",
        "",
        "[Install]",
        "WantedBy=multi-user.target",
    ]
    return "\n".join(lines) + "\n"


def render_session_unit(template, *, environment_dir: str, log_dir: str) -> str:
    """The user manager's template unit every instance of a module run in the desktop session runs from.

    Args:
        template: The service of the instance whose account is ``%i``.
        environment_dir: The folder of ``%i``'s environment file; read only
            when the template has an environment.
        log_dir: Where each account's log file is.

    Returns:
        The unit file's text: it runs for the account ``%i`` alone, with its
        graphical session, and its output goes to ``<module>_%i.log``.
    """
    lines = [
        "[Unit]",
        f"Description={template.title} for {ACCOUNT_SERVICE_TEMPLATE_ACCOUNT}",
        f"ConditionUser={ACCOUNT_SERVICE_TEMPLATE_ACCOUNT}",
        f"PartOf={ACCOUNT_SERVICE_SESSION_TARGET}",
        f"After={ACCOUNT_SERVICE_SESSION_TARGET}",
        "",
        "[Service]",
        "Type=simple",
    ]
    if template.environment:
        lines.append(
            "EnvironmentFile="
            + os.path.join(environment_dir, ACCOUNT_SERVICE_SESSION_ENVIRONMENT_NAME)
        )
    if template.working_directory:
        lines.append(f"WorkingDirectory={template.working_directory}")
    if template.umask:
        lines.append(f"UMask={template.umask}")
    if template.is_output_discarded:
        lines += ["StandardOutput=null", "StandardError=null"]
    else:
        log = os.path.join(
            log_dir,
            _log_name(
                template.name, ACCOUNT_SERVICE_TEMPLATE_ACCOUNT, template.log_name
            ),
        )
        lines += [f"StandardOutput=append:{log}", f"StandardError=append:{log}"]
    lines += [
        f"ExecStart={' '.join(template.command)}",
        "Restart=always",
        "RestartSec=10",
        "",
        "[Install]",
        f"WantedBy={ACCOUNT_SERVICE_SESSION_TARGET}",
    ]
    return "\n".join(lines) + "\n"


def render_environment(environment: dict, *, is_quoted: bool) -> str:
    """One account's environment file.

    Args:
        environment: Name to value.
        is_quoted: Whether every value is quoted, with its own quotes and
            backslashes escaped.

    Returns:
        The file's text.
    """
    lines = []
    for name, value in environment.items():
        if is_quoted:
            quoted = str(value).replace("\\", "\\\\").replace('"', '\\"')
            lines.append(f'{name}="{quoted}"\n')
        else:
            lines.append(f"{name}={value}\n")
    return "".join(lines)


def template_path(name: str, machine) -> str:
    """Where one module's template unit is written."""
    return os.path.join(
        machine.systemd_dir,
        f"{ACCOUNT_SERVICE_UNIT_PREFIX}{name}@{ACCOUNT_SERVICE_UNIT_SUFFIX}",
    )


def session_template_path(name: str, machine) -> str:
    """Where the user manager's template unit of a module run in the desktop session is written."""
    return os.path.join(
        machine.systemd_user_dir,
        f"{ACCOUNT_SERVICE_UNIT_PREFIX}{name}@{ACCOUNT_SERVICE_UNIT_SUFFIX}",
    )


def session_dir(name: str, account: str, machine) -> str:
    """The folder root keeps that holds one account's environment file in the desktop session."""
    return os.path.join(machine.module_dir, ACCOUNT_SERVICE_SESSION_DIR_NAME, account)


def define(template, machine) -> bool:
    """Write the template unit and load it when it changed.

    A module run in the desktop session writes the user manager's template
    instead, and stops, disables and deletes a system template an earlier
    version left with every instance enabled under it.
    """
    if machine.is_in_desktop_session:
        _retire_system_units(template.name, machine)
        return write_if_changed(
            session_template_path(template.name, machine),
            render_session_unit(
                template,
                environment_dir=session_dir(
                    template.name, ACCOUNT_SERVICE_TEMPLATE_ACCOUNT, machine
                ),
                log_dir=machine.linux_log_dir,
            ),
            0o644,
        )
    environment_dir, _mode = _environment_dir(template, machine)
    is_changed = write_if_changed(
        template_path(template.name, machine),
        render_unit(template, environment_dir=environment_dir),
        0o644,
    )
    if is_changed:
        machine.run(["systemctl", "daemon-reload"])
    return is_changed


def make_read_dir(directory: str, account: str, machine) -> None:
    """Make root's folder, mode 0700, root's alone, by open descriptor, with an access entry that lets the account read it.

    Raises:
        KeyError: When the machine does not have the account.
        OSError: When a level is a link, the folder cannot be made or
            given, or ``setfacl`` cannot run.
        subprocess.CalledProcessError: When ``setfacl`` refuses the entry.
    """
    entry = machine.lookup_account(account)
    make_dirs(directory, ACCOUNT_SERVICE_READ_DIR_MODE["linux"])
    descriptor = open_dir(directory)
    try:
        held = os.fstat(descriptor)
        if (held.st_uid, held.st_gid) != (0, 0):
            machine.chown(descriptor, 0, 0)
        if held.st_uid != 0:
            clear_files(descriptor)
    finally:
        os.close(descriptor)
    _settle_entry(directory, entry.uid, ACCOUNT_SERVICE_READ_DIR_ACL, machine)
    for name in os.listdir(directory):
        _settle_file(os.path.join(directory, name), entry.uid, machine)


def write_read_file(path: str, text: str, account: str, machine) -> bool:
    """Write one file root's alone, mode 0600, that the account reads by an access entry, unless it holds this text.

    Raises:
        KeyError: When the machine does not have the account.
        OSError: When the file cannot be written, or ``setfacl`` cannot
            run.
        subprocess.CalledProcessError: When ``setfacl`` refuses the entry.
    """
    entry = machine.lookup_account(account)
    return write_root_file(
        path,
        text.encode("utf-8"),
        ACCOUNT_SERVICE_READ_FILE_MODE["linux"],
        owner=(0, 0),
        chown=machine.chown,
        staged=lambda new: _settle_entry(
            new, entry.uid, ACCOUNT_SERVICE_READ_FILE_ACL, machine
        ),
    )


def access_list(uid: int, template: str) -> str:
    """The whole access list ``setfacl --set`` writes for one account. Pure.

    Args:
        uid: The account's uid.
        template: :data:`ACCOUNT_SERVICE_READ_DIR_ACL` or
            :data:`ACCOUNT_SERVICE_READ_FILE_ACL`.

    Returns:
        The entries, comma separated, the account named by its uid.
    """
    return template.format(uid=uid)


def _settle_entry(path: str, uid: int, template: str, machine) -> None:
    """Set a root's file's or folder's access list whole, unless ``getfacl`` reads it as it is.

    Raises:
        OSError: When ``getfacl`` or ``setfacl`` cannot run.
        subprocess.CalledProcessError: When ``setfacl`` refuses the list.
    """
    wanted = access_list(uid, template)
    read = machine.run(
        ["getfacl", "--omit-header", "--numeric", "--absolute-names", path],
        is_checked=False,
    )
    held = ",".join(
        line.strip()
        for line in (getattr(read, "stdout", "") or "").splitlines()
        if line.strip() and not line.startswith("#")
    )
    if sorted(held.split(",")) == sorted(wanted.split(",")):
        return
    machine.run(["setfacl", "--set", wanted, path])


def _settle_file(path: str, uid: int, machine) -> None:
    """Give one regular file in root's folder to root alone with the account's read entry, an earlier version's among them.

    Raises:
        OSError: When the file cannot be given, or ``setfacl`` cannot run.
        subprocess.CalledProcessError: When ``setfacl`` refuses the entry.
    """
    try:
        descriptor = os.open(path, ROOT_FILE_READ_FLAGS)
    except OSError:
        return
    try:
        held = os.fstat(descriptor)
        if not stat.S_ISREG(held.st_mode):
            return
        if (held.st_uid, held.st_gid) != (0, 0):
            machine.chown(descriptor, 0, 0)
    finally:
        os.close(descriptor)
    _settle_entry(path, uid, ACCOUNT_SERVICE_READ_FILE_ACL, machine)


def write(service, machine) -> bool:
    """Write the account's files, its read files and the environment file; whether one changed.

    In the desktop session the environment file is root's, read by the
    account alone, and the account's log file is made, mode 0600.
    """
    entry = machine.lookup_account(service.account)
    is_changed = write_account_files(service, entry, machine)
    is_changed = write_read_files(service, machine) or is_changed
    if machine.is_in_desktop_session:
        return _write_session(service, entry, machine) or is_changed
    if not service.environment:
        return is_changed
    directory, mode = _environment_dir(service, machine)
    os.makedirs(directory, mode=mode, exist_ok=True)
    text = render_environment(
        service.environment, is_quoted=service.is_environment_secret
    )
    return (
        write_if_changed(
            _environment_path(directory, service.account),
            text,
            0o600 if service.is_environment_secret else 0o644,
        )
        or is_changed
    )


def start(service, machine, *, is_restart: bool) -> None:
    """Enable the unit and start it again, or keep it up as it is.

    In the desktop session the unit is enabled for every user manager, and
    started in the account's own while the account is signed in; otherwise
    its graphical session starts it.
    """
    unit = unit_name(service.name, service.account)
    if machine.is_in_desktop_session:
        machine.run(["systemctl", "--global", "enable", unit])
        if not _session_states(service, machine)[0]:
            return
        user = _user_manager(service.account)
        machine.run(["systemctl", "--user", "-M", user, "daemon-reload"])
        machine.run(
            [
                "systemctl",
                "--user",
                "-M",
                user,
                "restart" if is_restart else "start",
                unit,
            ]
        )
        return
    if is_restart:
        machine.run(["systemctl", "enable", unit])
        machine.run(["systemctl", "restart", unit])
    else:
        machine.run(["systemctl", "enable", "--now", unit])


def stop(service, machine) -> None:
    """Stop and disable the unit, so it stays stopped across a reboot and a sign-in."""
    unit = unit_name(service.name, service.account)
    if machine.is_in_desktop_session:
        machine.run(["systemctl", "--global", "disable", unit], is_checked=False)
        machine.run(
            ["systemctl", "--user", "-M", _user_manager(service.account), "stop", unit],
            is_checked=False,
        )
        return
    machine.run(["systemctl", "disable", "--now", unit], is_checked=False)


def remove(service, machine) -> None:
    """Disable the unit and delete the environment file and the account's files."""
    stop(service, machine)
    if machine.is_in_desktop_session:
        directory = session_dir(service.name, service.account, machine)
        for path in (
            os.path.join(directory, ACCOUNT_SERVICE_SESSION_ENVIRONMENT_NAME),
            log_path(service.name, service.account, machine, service.log_name),
        ):
            with contextlib.suppress(OSError):
                os.unlink(path)
        with contextlib.suppress(OSError):
            os.rmdir(directory)
    else:
        directory, _mode = _environment_dir(service, machine)
        with contextlib.suppress(OSError):
            os.unlink(_environment_path(directory, service.account))
    remove_account_files(service, machine.chown)
    remove_read_files(service)


def states(services: list, machine) -> dict:
    """Whether each instance's unit is active, and in the desktop session whether its account is signed in."""
    if machine.is_in_desktop_session:
        held = {}
        for service in services:
            is_signed_in, is_running = _session_states(service, machine)
            held[service.account] = {
                "is_running": is_running,
                "code": "" if is_signed_in else ACCOUNT_SERVICE_SIGNED_OUT_CODE,
            }
        return held
    return {
        service.account: {
            "is_running": _is_active(unit_name(service.name, service.account), machine),
            "code": "",
        }
        for service in services
    }


def forget(name: str, machine) -> None:
    """Delete the template unit and tell systemd."""
    path = (
        session_template_path(name, machine)
        if machine.is_in_desktop_session
        else template_path(name, machine)
    )
    with contextlib.suppress(OSError):
        os.unlink(path)
    machine.run(["systemctl", "daemon-reload"], is_checked=False)


def units(services: list, machine) -> list:
    """Every instance's unit, for the journal; none in the desktop session, whose output is a file."""
    if machine.is_in_desktop_session:
        return []
    return [unit_name(service.name, service.account) for service in services]


def log_path(name: str, account: str, machine, log_name: str) -> str:
    """The account's log file under the agent's log directory in the desktop session; otherwise none, the journal keeping each unit's output."""
    if not machine.is_in_desktop_session:
        return ""
    return os.path.join(machine.linux_log_dir, _log_name(name, account, log_name))


def _environment_dir(service, machine) -> tuple:
    """Where a service's environment file goes, and the directory's mode."""
    if service.environment_dir:
        return service.environment_dir, 0o755
    return machine.record_dir, 0o700


def _environment_path(directory: str, account: str) -> str:
    return os.path.join(directory, account + ACCOUNT_SERVICE_ENVIRONMENT_SUFFIX)


def _is_active(unit: str, machine) -> bool:
    try:
        result = machine.run(["systemctl", "is-active", unit], is_checked=False)
    except (OSError, subprocess.SubprocessError):
        return False
    return result.stdout.strip() == "active"


def _user_manager(account: str) -> str:
    """The account's user manager as ``systemctl -M`` names it. Pure."""
    return f"{account}@"


def _session_states(service, machine) -> tuple:
    """Whether the account's graphical session runs, and whether its instance does.

    Returns:
        ``(is_signed_in, is_running)``; both False when the account has no
        user manager or it cannot be asked.
    """
    unit = unit_name(service.name, service.account)
    try:
        result = machine.run(
            [
                "systemctl",
                "--user",
                "-M",
                _user_manager(service.account),
                "is-active",
                ACCOUNT_SERVICE_SESSION_TARGET,
                unit,
            ],
            is_checked=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False, False
    words = (result.stdout or "").split()
    is_signed_in = bool(words) and words[0] == "active"
    return is_signed_in, is_signed_in and len(words) > 1 and words[1] == "active"


def _write_session(service, entry, machine) -> bool:
    """Write one account's environment file root keeps, and make its log file; whether the environment changed.

    The environment file an earlier version wrote for the system unit goes.
    """
    held, _mode = _environment_dir(service, machine)
    with contextlib.suppress(OSError):
        os.unlink(_environment_path(held, service.account))
    is_changed = False
    if service.environment:
        directory = session_dir(service.name, service.account, machine)
        parent = os.path.dirname(directory)
        os.makedirs(parent, mode=0o755, exist_ok=True)
        os.chmod(parent, 0o755)
        make_read_dir(directory, service.account, machine)
        is_changed = write_read_file(
            os.path.join(directory, ACCOUNT_SERVICE_SESSION_ENVIRONMENT_NAME),
            render_environment(
                service.environment, is_quoted=service.is_environment_secret
            ),
            service.account,
            machine,
        )
    if not service.is_output_discarded:
        os.makedirs(machine.linux_log_dir, mode=0o755, exist_ok=True)
        log = log_path(service.name, service.account, machine, service.log_name)
        descriptor = os.open(
            log,
            os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        try:
            os.fchmod(descriptor, 0o600)
            machine.chown(descriptor, entry.uid, entry.gid)
        finally:
            os.close(descriptor)
    return is_changed


def _retire_system_units(name: str, machine) -> None:
    """Stop, disable and delete the system template of a module now run in the desktop session, with every instance an earlier version enabled."""
    path = template_path(name, machine)
    if not os.path.lexists(path):
        return
    prefix = f"{ACCOUNT_SERVICE_UNIT_PREFIX}{name}@"
    folder = os.path.join(machine.systemd_dir, SYSTEM_WANTS_DIR_NAME)
    try:
        held = os.listdir(folder)
    except OSError:
        held = []
    enabled = [
        unit
        for unit in held
        if unit.startswith(prefix) and unit != prefix + ACCOUNT_SERVICE_UNIT_SUFFIX
    ]
    for unit in sorted(enabled):
        machine.run(["systemctl", "disable", "--now", unit], is_checked=False)
    with contextlib.suppress(OSError):
        os.unlink(path)
    machine.run(["systemctl", "daemon-reload"], is_checked=False)


def _log_name(name: str, account: str, log_name: str) -> str:
    """The file name of one instance's log in the desktop session. Pure."""
    return log_name or f"{name}_{account}{ACCOUNT_SERVICE_LOG_SUFFIX}"
