"""``nclient ssh``: the machines' SSH servers, for ssh and every program that speaks it.

The running client writes ``~/.ssh/neutrino_config``: one ``Host
<machine>.nt`` per machine with an ``ssh`` entry, its ``ProxyCommand`` this
command's ``proxy``. ``list`` prints the machines and their accounts, the
default first, each account with its entry's fixed local address
``127.0.0.1:<local port>``, where the running client forwards it for a
program that takes only a host and a port, and the path of its key file;
``open`` runs the system's
``ssh`` against that file; ``config`` shows it and adds or takes out the
``Include`` line in ``~/.ssh/config``, as the SSH page's switch does;
``proxy`` joins its standard input and output to the account's SSH server
through the client; ``jump`` lists, adds, changes and removes the jump
hosts, the hosts outside the hubs reached through a machine, as the SSH
page's Jump hosts card does; ``forward`` lists, adds, changes, starts,
stops and removes the port forwards, as its Port forwards card does.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading

from neutrino_client.cli import names, terminal, wording
from neutrino_client.exceptions import PlatformUnsupportedError
from neutrino_client.platforms.detect import detect_platform
from neutrino_client.services.forward import FORWARD_BIND_HOST
from neutrino_client.services.ssh import SSH_JUMP_PORT_DEFAULT, jump_via, key_path
from neutrino_client.services.ssh_forward import SSH_FORWARD_FIELDS, ssh_forward_target

SSH_PROGRAM = "ssh"
SSH_PROXY_ROUTE = "/api/ssh/proxy"
SSH_JUMP_SET_ROUTE = "/api/ssh/jump/set"
SSH_JUMP_REMOVE_ROUTE = "/api/ssh/jump/remove"
SSH_FORWARD_SET_ROUTE = "/api/ssh/forward/set"
# Each press on a forward: its route and the line it says when kept.
SSH_FORWARD_PRESSES = {
    "start": ("/api/ssh/forward/start", "ssh_forward_started"),
    "stop": ("/api/ssh/forward/stop", "ssh_forward_stopped"),
    "remove": ("/api/ssh/forward/remove", "ssh_forward_removed"),
}
SSH_FORWARD_TARGET_DEFAULT = "127.0.0.1"
# How much one read of stdin, or of the stream, takes.
SSH_PROXY_READ_BYTES = 65536
# The line a change of the Include line reads, by whether it went in.
SSH_INCLUDE_LINES = {True: "ssh_installed", False: "ssh_uninstalled"}
EXIT_CLOSED = 0
EXIT_REFUSED = 1


def main_list(*, hub: str = "") -> int:
    """Print each machine with an ``ssh`` entry and its accounts, the default first.

    Each account is followed by its entry's local address, left out while
    the entry has no number, then the path of its key file.

    Args:
        hub: What ``--hub`` named; empty lists every hub's.

    Returns:
        0, or 1 when the client does not answer or ``--hub`` names nothing.
    """
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    is_known, hub_id = names.scope(state, hub)
    if not is_known:
        return EXIT_REFUSED
    machines = [
        row for row in names.ssh_hosts(state) if not hub_id or row["hub_id"] == hub_id
    ]
    home = str(state.get("home", "") or "")
    width = max((len(row["host"]) for row in machines), default=0)
    for row in machines:
        accounts = "  ".join(
            _account_address(account, entry)
            + " "
            + _quoted(key_path(home, row["host"], account))
            for account, entry in zip(row["accounts"], row["entries"])
        )
        wording.say(f"{row['host']:<{width}}  {accounts}")
    return EXIT_CLOSED


def main_open(target: str, command: list, *, hub: str = "", run=None) -> int:
    """Run the system's ``ssh`` against one machine, through the client's file.

    Args:
        target: ``[<account>@]<machine>``.
        command: The command after ``--``; empty logs in.
        hub: What ``--hub`` named.
        run: ``run(argv) -> int`` runs the program; None runs it here.

    Returns:
        ``ssh``'s own exit status, or 1 for a refusal.
    """
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    found = names.choose_ssh(state, target, hub)
    if found is None:
        return EXIT_REFUSED
    machine, entry = found
    config = _config()
    if config is None:
        return EXIT_REFUSED
    account = str((entry.get("payload") or {}).get("account", "") or "")
    argv = [
        _ssh_program(),
        "-F",
        str(config.get("path", "")),
        f"{account}@{machine['host']}{names.SSH_HOST_SUFFIX}",
    ]
    argv += [str(part) for part in command]
    runner = run if run is not None else subprocess.call
    try:
        return runner(argv)
    except OSError as error:
        wording.refuse("bundle_missing", {"binary": f"{SSH_PROGRAM} ({error})"})
        return EXIT_REFUSED


def main_config_show() -> int:
    """Print the path and the text of ``~/.ssh/neutrino_config``.

    Returns:
        0, or 1 when the client does not answer.
    """
    config = _config()
    if config is None:
        return EXIT_REFUSED
    path = str(config.get("path", ""))
    text = str(config.get("text", "") or "")
    wording.say(path)
    if not text:
        wording.say(wording.line("ssh_config_absent", path=path))
        return EXIT_CLOSED
    sys.stdout.write(text if text.endswith("\n") else text + "\n")
    return EXIT_CLOSED


def main_config_install(*, is_installed: bool) -> int:
    """Add or take out the ``Include`` line, as the Settings switch does.

    Args:
        is_installed: Whether the line goes in.

    Returns:
        0, or 1 for a refusal.
    """
    body = {"is_ssh_include_enabled": is_installed}
    if wording.post("/api/settings/set", body) is None:
        return EXIT_REFUSED
    wording.say(wording.line(SSH_INCLUDE_LINES[is_installed]))
    return EXIT_CLOSED


def main_proxy(target: str, *, hub: str = "", stdin=None, stdout=None) -> int:
    """Join standard input and output to an account's SSH server, for ProxyCommand.

    Nothing but the stream's bytes goes to stdout; a refusal is one line on
    stderr.

    Args:
        target: ``[<account>@]<machine>[.nt]``, as ssh gives ``%r@%h``.
        hub: What ``--hub`` named.
        stdin: The binary stream read up; None is this process's stdin.
        stdout: The binary stream written down; None is this process's
            stdout.

    Returns:
        0 when the stream ends, 1 for a refusal.
    """
    stdin = stdin if stdin is not None else sys.stdin.buffer
    stdout = stdout if stdout is not None else sys.stdout.buffer
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    found = names.choose_ssh(state, target, hub)
    if found is None:
        return EXIT_REFUSED
    machine, entry = found
    try:
        socket_path = detect_platform().control_socket_path()
    except PlatformUnsupportedError as error:
        wording.refuse(error.code)
        return EXIT_REFUSED
    named = {"device_id": machine["device_id"], "name": machine["name"]}
    opened = terminal.open_both(
        socket_path,
        SSH_PROXY_ROUTE,
        {"hub_id": entry.get("hub_id", ""), "entry_id": entry.get("id", "")},
        machine=named,
    )
    if opened is None:
        return EXIT_REFUSED
    terminal_id, up, down = opened
    try:
        _relay(stdin, stdout, up, down)
    finally:
        up.close()
        down.close()
    outcome = terminal.outcome_of(terminal_id, machine=named)
    if outcome is None or outcome.get("code"):
        return EXIT_REFUSED
    return EXIT_CLOSED


def main_jump_list(*, hub: str = "") -> int:
    """Print each jump host: its name, where it reaches, and the machine it goes through.

    Args:
        hub: What ``--hub`` named; empty lists every jump host.

    Returns:
        0, or 1 when the client does not answer or ``--hub`` names nothing.
    """
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    is_known, hub_id = names.scope(state, hub)
    if not is_known:
        return EXIT_REFUSED
    machines = names.ssh_hosts(state)
    rows = []
    for jump in state.get("ssh_jump_hosts") or []:
        if hub_id and jump.get("via_hub_id") != hub_id:
            continue
        via = jump_via(jump, machines)
        rows.append(
            [
                str(jump.get("name", "")),
                _reach(jump),
                (
                    f"{via['host']}{names.SSH_HOST_SUFFIX}"
                    if via
                    else wording.line("ssh_jump_via_gone")
                ),
                str(jump.get("key_file", "") or ""),
            ]
        )
    if rows:
        wording.print_table(rows)
    return EXIT_CLOSED


def main_jump_add(
    name: str,
    host: str,
    *,
    via: str,
    port: int = SSH_JUMP_PORT_DEFAULT,
    account: str = "",
    key: str = "",
    hub: str = "",
) -> int:
    """Add a jump host, as the Jump hosts card's Add does.

    Args:
        name: The name SSH programs reach it by.
        host: Its name or address.
        via: The machine with SSH it goes through, ``<machine>[.nt]``.
        port: Its SSH port.
        account: The account it logs in as; empty writes no ``User``.
        key: Its key file; empty writes no ``IdentityFile``.
        hub: What ``--hub`` named.

    Returns:
        0, or 1 for a refusal.
    """
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    machine = names.choose_ssh_machine(state, via, hub)
    if machine is None:
        return EXIT_REFUSED
    jump = {
        "name": name,
        "host": host,
        "port": port,
        "account": account,
        "key_file": key,
        "via_hub_id": machine["hub_id"],
        "via_device_id": machine["device_id"],
    }
    return _save_jump("", jump)


def main_jump_edit(name: str, changes: dict, *, hub: str = "") -> int:
    """Change a jump host, as its Edit does; what is not named stays.

    Args:
        name: The jump host's name now.
        changes: Each of ``name``, ``host``, ``port``, ``via``, ``account``
            and ``key`` given, None for one not given; an empty account or
            key takes it out.
        hub: What ``--hub`` named, for ``via``.

    Returns:
        0, or 1 for a refusal.
    """
    if all(value is None for value in changes.values()):
        wording.say(wording.line("ssh_jump_unchanged"), is_error=True)
        return EXIT_REFUSED
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    held = next(
        (
            jump
            for jump in state.get("ssh_jump_hosts") or []
            if jump.get("name") == name
        ),
        None,
    )
    if held is None:
        wording.refuse("ssh_jump_unknown", {"name": name})
        return EXIT_REFUSED
    jump = dict(held)
    for field, key in (
        ("name", "name"),
        ("host", "host"),
        ("port", "port"),
        ("account", "account"),
        ("key_file", "key"),
    ):
        if changes.get(key) is not None:
            jump[field] = changes[key]
    if changes.get("via") is not None:
        machine = names.choose_ssh_machine(state, changes["via"], hub)
        if machine is None:
            return EXIT_REFUSED
        jump["via_hub_id"] = machine["hub_id"]
        jump["via_device_id"] = machine["device_id"]
    return _save_jump(name, jump)


def main_jump_remove(name: str) -> int:
    """Remove a jump host and its block, as its Delete does.

    Args:
        name: The jump host's name.

    Returns:
        0, or 1 for a refusal.
    """
    if wording.post(SSH_JUMP_REMOVE_ROUTE, {"name": name}) is None:
        return EXIT_REFUSED
    wording.say(wording.line("ssh_jump_removed", name=name))
    return EXIT_CLOSED


def main_forward_list(*, hub: str = "") -> int:
    """Print each port forward: its name, where it reaches, its way and its state.

    Args:
        hub: What ``--hub`` named; empty lists every forward.

    Returns:
        0, or 1 when the client does not answer or ``--hub`` names nothing.
    """
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    is_known, hub_id = names.scope(state, hub)
    if not is_known:
        return EXIT_REFUSED
    machines = names.ssh_hosts(state)
    jumps = state.get("ssh_jump_hosts") or []
    rows = []
    for forward in state.get("ssh_forwards") or []:
        if hub_id and forward.get("via_hub_id") != hub_id:
            continue
        way, gone = ssh_forward_target(forward, machines, jumps)
        rows.append(
            [
                str(forward.get("name", "")),
                f"{_far(forward, way)} -> {FORWARD_BIND_HOST}:{forward.get('local_port', '')}",
                way or _via_name(forward),
                _forward_state(forward, gone),
            ]
        )
    if rows:
        wording.print_table(rows)
    return EXIT_CLOSED


def main_forward_add(
    name: str,
    local_port: int,
    target_port: int,
    *,
    via: str,
    host: str = SSH_FORWARD_TARGET_DEFAULT,
    account: str = "",
    is_autostart: bool = False,
    hub: str = "",
) -> int:
    """Add a port forward, stopped, as the Port forwards card's Add does.

    Args:
        name: Its name.
        local_port: The port on 127.0.0.1 it listens on.
        target_port: The port it reaches.
        via: The jump host or the machine with SSH it goes through,
            ``<machine>[.nt]``.
        host: The host it reaches, from the machine or the jump host;
            127.0.0.1 is that machine itself.
        account: The machine's account; empty takes its default.
        is_autostart: Whether it starts when the client starts.
        hub: What ``--hub`` named, for ``via``.

    Returns:
        0, or 1 for a refusal.
    """
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    way = _forward_way(state, via, account, hub)
    if way is None:
        return EXIT_REFUSED
    forward = dict(
        way,
        name=name,
        local_port=local_port,
        target_host=host,
        target_port=target_port,
        is_autostart=is_autostart,
    )
    return _save_forward("", forward)


def main_forward_edit(name: str, changes: dict, *, hub: str = "") -> int:
    """Change a port forward, as its Edit does; what is not named stays.

    Args:
        name: The forward's name now.
        changes: Each of ``name``, ``local_port``, ``host``, ``port``,
            ``via``, ``account`` and ``is_autostart`` given, None for one
            not given.
        hub: What ``--hub`` named, for ``via``.

    Returns:
        0, or 1 for a refusal.
    """
    if all(value is None for value in changes.values()):
        wording.say(wording.line("ssh_forward_unchanged"), is_error=True)
        return EXIT_REFUSED
    state = wording.read_state()
    if state is None:
        return EXIT_REFUSED
    held = next(
        (row for row in state.get("ssh_forwards") or [] if row.get("name") == name),
        None,
    )
    if held is None:
        wording.refuse("ssh_forward_unknown", {"name": name})
        return EXIT_REFUSED
    forward = {field: held.get(field) for field in SSH_FORWARD_FIELDS}
    for field, key in (
        ("name", "name"),
        ("local_port", "local_port"),
        ("target_host", "host"),
        ("target_port", "port"),
        ("is_autostart", "is_autostart"),
    ):
        if changes.get(key) is not None:
            forward[field] = changes[key]
    if changes.get("via") is not None or changes.get("account") is not None:
        via = changes.get("via")
        if via is None:
            via = held.get("via_jump") or _held_machine(state, held)
        way = _forward_way(state, str(via), changes.get("account") or "", hub)
        if way is None:
            return EXIT_REFUSED
        forward.update(way)
    return _save_forward(name, forward)


def main_forward_press(verb: str, name: str) -> int:
    """Start, stop or remove a port forward, as its buttons do.

    Args:
        verb: ``start``, ``stop`` or ``remove``.
        name: The forward's name.

    Returns:
        0, or 1 for a refusal.
    """
    route, said = SSH_FORWARD_PRESSES[verb]
    if wording.post(route, {"name": name}) is None:
        return EXIT_REFUSED
    wording.say(wording.line(said, name=name))
    return EXIT_CLOSED


def _forward_way(state: dict, via: str, account: str, hub: str) -> "dict | None":
    """The way ``--via`` and ``--account`` name: a jump host by its name first,
    then a machine with SSH; None after the refusal was printed."""
    blank = {"via_hub_id": "", "via_device_id": "", "via_account": "", "via_jump": ""}
    if any(jump.get("name") == via for jump in state.get("ssh_jump_hosts") or []):
        return dict(blank, via_kind="jump", via_jump=via)
    machine = names.choose_ssh_machine(state, via, hub)
    if machine is None:
        return None
    return dict(
        blank,
        via_kind="machine",
        via_hub_id=machine["hub_id"],
        via_device_id=machine["device_id"],
        via_account=account or (machine["accounts"] or [""])[0],
    )


def _held_machine(state: dict, forward: dict) -> str:
    """The host of the machine a forward goes through now, empty while it is gone."""
    for row in names.ssh_hosts(state):
        if (row["hub_id"], row["device_id"]) == (
            forward.get("via_hub_id"),
            forward.get("via_device_id"),
        ):
            return row["host"]
    return ""


def _save_forward(original: str, forward: dict) -> int:
    """Send one port forward to the running client and say it was kept."""
    if wording.post(SSH_FORWARD_SET_ROUTE, dict(forward, original=original)) is None:
        return EXIT_REFUSED
    wording.say(wording.line("ssh_forward_saved", name=forward["name"]))
    return EXIT_CLOSED


def _far(forward: dict, way: str) -> str:
    """Where a forward reaches, the machine or the jump host by its name for its own loopback."""
    host = str(forward.get("target_host", ""))
    if host == SSH_FORWARD_TARGET_DEFAULT and way:
        host = way.split("@")[-1]
    if ":" in host:
        host = f"[{host}]"
    return f"{host}:{forward.get('target_port', '')}"


def _via_name(forward: dict) -> str:
    """The way a forward goes through as it was kept, for one whose way is gone."""
    return str(forward.get("via_jump") or forward.get("via_account") or "")


def _forward_state(forward: dict, gone: dict) -> str:
    """A forward's state as ``list`` prints it."""
    if gone:
        return wording.word_code(gone["code"], gone.get("params") or {})
    if forward.get("state") == "running":
        return wording.line("ssh_forward_running")
    if forward.get("state") == "failing":
        return wording.word_code(
            str(forward.get("code", "")), forward.get("params") or {}
        )
    return wording.line("ssh_forward_idle")


def _save_jump(original: str, jump: dict) -> int:
    """Send one jump host to the running client and say it was kept."""
    if wording.post(SSH_JUMP_SET_ROUTE, dict(jump, original=original)) is None:
        return EXIT_REFUSED
    wording.say(wording.line("ssh_jump_saved", name=jump["name"]))
    return EXIT_CLOSED


def _reach(jump: dict) -> str:
    """Where a jump host reaches: ``[<account>@]<host>:<port>``."""
    account = str(jump.get("account", "") or "")
    return f"{account + '@' if account else ''}{jump.get('host', '')}:{jump.get('port', '')}"


def _account_address(account: str, entry: dict) -> str:
    """One account and its entry's local address, as ``list`` prints them."""
    port = entry.get("local_port")
    if isinstance(port, bool) or not isinstance(port, int) or port <= 0:
        return account
    return f"{account} {FORWARD_BIND_HOST}:{port}"


def _quoted(path: str) -> str:
    """A path as ``list`` prints it: in double quotes when it holds a space."""
    return f'"{path}"' if " " in path else path


def _relay(stdin, stdout, up, down) -> None:
    """Stdin up on a thread, the stream's bytes down here until it ends."""

    def send_up() -> None:
        while True:
            try:
                data = _read_some(stdin)
            except (OSError, ValueError):
                data = b""
            if not data:
                break
            try:
                up.send(data)
            except OSError:
                return
        try:
            up.close()
        except OSError:
            pass

    threading.Thread(target=send_up, name="ssh_proxy_up", daemon=True).start()
    while True:
        data = down.read(SSH_PROXY_READ_BYTES)
        if not data:
            return
        try:
            stdout.write(data)
            stdout.flush()
        except OSError:
            return


def _read_some(stream) -> bytes:
    """What a binary stream holds now, empty at its end."""
    try:
        descriptor = stream.fileno()
    except (OSError, ValueError, AttributeError):
        descriptor = None
    if descriptor is not None:
        return os.read(descriptor, SSH_PROXY_READ_BYTES)
    if hasattr(stream, "read1"):
        return stream.read1(SSH_PROXY_READ_BYTES)
    return stream.read(SSH_PROXY_READ_BYTES)


def _config() -> "dict | None":
    """``{path, text}`` of the client's SSH configuration, or None after a refusal."""
    answer = wording.request("GET", "/api/ssh/config")
    if answer is None:
        return None
    _status, reply = answer
    refusal = wording.refusal_of(reply)
    if refusal is not None:
        wording.refuse(refusal["code"], refusal["params"])
        return None
    return reply


def _ssh_program() -> str:
    """The system's ``ssh``, by its full path where the search path finds it."""
    return shutil.which(SSH_PROGRAM) or SSH_PROGRAM
