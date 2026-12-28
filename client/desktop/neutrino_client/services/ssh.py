"""SSH for other programs: ``~/.ssh/neutrino_config``, the keys and Neutrino's known_hosts.

Every program that reads an SSH configuration reaches a machine's SSH
server through the client: the client writes one block per machine that
has an ``ssh`` entry this client is allowed, across every hub, whose
``ProxyCommand`` is ``nclient ssh proxy``, ``nclient`` named by the
installed program's absolute path. A machine's host is the machine part
of its apps' local names, followed by ``.nt``; two hubs holding a machine
of one slug give each ``<machine>.<hub>.nt``. ``User`` is the
machine's first ``ssh`` entry's account. Each account's key is read with
the entry's ``service`` frame when the entries change, the entry's
``account_key_fingerprint`` among them, written to
``~/.ssh/neutrino/<host>_<account>`` at 0600, and each account's instance
key to Neutrino's own known_hosts under that account's alias alone, which a
``Match`` block after the machine's block names as its ``HostKeyAlias``.
The client never edits ``~/.ssh/config`` by
itself; installing adds ``Include ~/.ssh/neutrino_config`` as its first
line, once, and uninstalling takes that line out and nothing else. When
the last hub is left, the configuration, the keys and the known_hosts go.

For a program that takes only a host and a port, each ``ssh`` entry is
forwarded at its fixed local port, ``127.0.0.1:<local port>``, for as long
as its hub lists it; the machine's SSH server is no app, and no Apps page
shows it.

A jump host is a host outside the hubs that this person reaches through a
machine with SSH: one ``Host`` block per jump host after the machines'
blocks, its ``ProxyJump`` the machine's ``<machine>.nt``, and no block while
that machine is not listed.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import ntpath
import os
import posixpath
import re
import shlex
import shutil
import threading

from neutrino_client.core import files
from neutrino_client.exceptions import (
    GatewayRefusedDetail,
    GatewayUnreachable,
    PlatformUnsupportedError,
)
from neutrino_client.services.forward import forward_refusal

# The type of the entries this file serves.
SSH_ENTRY_KIND = "ssh"
SSH_DIR_NAME = ".ssh"
SSH_CONFIG_NAME = "neutrino_config"
SSH_USER_CONFIG_NAME = "config"
SSH_KEYS_DIR_NAME = "neutrino"
SSH_KNOWN_HOSTS_NAME = "known_hosts"
SSH_HOST_SUFFIX = ".nt"
# The mark before each capital letter of an account in its host key alias.
SSH_ALIAS_CAPITAL_MARK = "+"
# How a space and the mark itself are written in a host key alias, which a
# known_hosts line ends at its first space.
SSH_ALIAS_SPACE = "+-"
SSH_ALIAS_MARK = "++"
SSH_INCLUDE_LINE = "Include ~/.ssh/neutrino_config"
# The command a block's ProxyCommand runs, by system.
SSH_PROXY_PROGRAM = "nclient"
SSH_PROXY_PROGRAM_WINDOWS = "nclient.exe"
# The mark ssh expands its tokens at, and how a literal one is written.
SSH_TOKEN_MARK = "%"
SSH_TOKEN_MARK_LITERAL = "%%"
SSH_APP_ID_PREFIX = "ssh_server_"
# The local names' suffix, and what the slug rule keeps.
SSH_LOCAL_NAME_SUFFIX = ".localhost"
SSH_SLUG_OUTSIDE = re.compile(r"[^a-z0-9]+")
SSH_SLUG_LENGTH_MAX = 63
# What a jump host's name, host, account and key file may hold: one word of
# an SSH configuration line each, the key file a path that may hold spaces.
SSH_JUMP_NAME_SHAPE = re.compile(r"^[A-Za-z0-9._-]+$")
SSH_JUMP_HOST_SHAPE = re.compile(r'^[^\s@"]+$')
SSH_JUMP_ACCOUNT_SHAPE = re.compile(r'^[^\s"@]*$')
SSH_JUMP_KEY_FILE_SHAPE = re.compile(r'^[^"\r\n]*$')
# What a machine's host may not hold, in a configuration line, in a
# ``ProxyCommand`` or in a key file's name: white space, a control character,
# a comment mark, a quote, a shell expansion, an ssh token, a path separator,
# a character no Windows file name holds, or a last ``.``.
SSH_CONFIG_WORD_REFUSED = re.compile(r"[\s\x00-\x1f\x7f-\x9f#\"'`$\\%/:*?<>|]|\.\Z")
# What an account may not hold: the same, a space inside it apart, which a
# Windows account's name can hold and every line quotes, and ``,`` and ``!``,
# which make ``Match user`` a pattern list.
SSH_ACCOUNT_REFUSED = re.compile(
    r"[^\S ]|[\x00-\x1f\x7f-\x9f#\"'`$\\%/:*?<>|,!]|[. ]\Z|\A "
)
# The account the machine's last ``Match`` block names, which no entry can
# hold, so ``nclient`` refuses it.
SSH_NO_ACCOUNT = "#"
# A machine's host key as Neutrino's known_hosts takes it: one line of its
# type, one space and its base64.
SSH_HOST_KEY_SHAPE = re.compile(
    r"^[A-Za-z0-9@._+-]{1,64} [A-Za-z0-9+/]{1,16384}={0,3}\Z"
)
SSH_JUMP_PORT_FIRST = 1
SSH_JUMP_PORT_LAST = 65535
SSH_JUMP_PORT_DEFAULT = 22
# The fields of a jump host, as the store keeps them and the page reads them.
SSH_JUMP_FIELDS = (
    "name",
    "host",
    "port",
    "account",
    "key_file",
    "via_hub_id",
    "via_device_id",
)


def slug(text: str, fallback: str = "machine") -> str:
    """A name as a local name spells it.

    Args:
        text: The name.
        fallback: What an empty slug reads as.

    Returns:
        The text in lowercase, each run of characters other than a to z and
        0 to 9 one ``-``, ``-`` taken off both ends, at most 63 characters.
    """
    cut = SSH_SLUG_OUTSIDE.sub("-", str(text).lower()).strip("-")[:SSH_SLUG_LENGTH_MAX]
    return cut.strip("-") or fallback


def is_config_word(value: str) -> bool:
    """Whether a machine's host from a hub can be written as one word of a configuration line.

    Args:
        value: A machine's host.

    Returns:
        True when it is not empty and holds nothing
        ``SSH_CONFIG_WORD_REFUSED`` names.
    """
    return bool(value) and SSH_CONFIG_WORD_REFUSED.search(value) is None


def is_config_account(value: str) -> bool:
    """Whether an account from a hub can be written, quoted, into a configuration line and a key file's name.

    Args:
        value: An account.

    Returns:
        True when it is not empty and holds nothing ``SSH_ACCOUNT_REFUSED``
        names.
    """
    return bool(value) and SSH_ACCOUNT_REFUSED.search(value) is None


def app_machine(app: dict) -> str:
    """The machine part of one app's local name.

    Args:
        app: The app.

    Returns:
        The machine's slug, as the local name spells it; the slug of its
        device's name when it has no local name.
    """
    local_name = str(app.get("local_name", "") or "")
    labels = local_name[: -len(SSH_LOCAL_NAME_SUFFIX)].split(".")
    if local_name.endswith(SSH_LOCAL_NAME_SUFFIX) and len(labels) >= 2:
        return labels[1]
    return slug(str(app.get("device_name", "")))


def ssh_machines(entries: list, apps: list, hub_names: dict) -> list:
    """Every machine reached by ssh, as ``~/.ssh/neutrino_config`` names it.

    Args:
        entries: The published entries, each stamped with its ``hub_id``.
        apps: The apps, each stamped with its ``hub_id``.
        hub_names: ``{hub_id: hub name}``.

    Returns:
        ``[{host, hub_id, device_id, name, accounts, entries}]`` in the
        entries' order: ``host`` without ``.nt``, ``accounts`` the enabled
        accounts in the hub's order, the first the default, and
        ``entries`` the ``ssh`` entry of each. An entry whose account
        :func:`is_config_account` refuses, and a machine whose host
        :func:`is_config_word` refuses, are left out.
    """
    by_app = {(app.get("hub_id"), app.get("id")): app for app in apps}
    machines: list = []
    for entry in entries:
        if entry.get("type") != SSH_ENTRY_KIND:
            continue
        account = str((entry.get("payload") or {}).get("account", "") or "")
        if not is_config_account(account):
            continue
        key = (entry.get("hub_id"), entry.get("device_id") or entry.get("app_id"))
        found = next((row for row in machines if row["key"] == key), None)
        if found is None:
            app = by_app.get((entry.get("hub_id"), entry.get("app_id"))) or {}
            name = str(entry.get("device_name", "") or "") or str(
                (entry.get("payload") or {}).get("host", "") or ""
            )
            found = {
                "key": key,
                "machine": app_machine(app) if app else slug(name),
                "hub_id": str(entry.get("hub_id", "")),
                "device_id": str(entry.get("device_id", "")),
                "name": name,
                "accounts": [],
                "entries": [],
            }
            machines.append(found)
        found["accounts"].append(account)
        found["entries"].append(entry)
    hubs_of: dict = {}
    for row in machines:
        hubs_of.setdefault(row["machine"], set()).add(row["hub_id"])
    for row in machines:
        host = row.pop("machine")
        if len(hubs_of[host]) > 1:
            host = f"{host}.{slug(hub_names.get(row['hub_id'], ''), 'hub')}"
        row["host"] = host
        row.pop("key")
    return [row for row in machines if is_config_word(row["host"])]


def keep_forwards(forwards, *, hub_id: str, entries: list) -> dict:
    """Forward every ``ssh`` entry of one hub at its fixed local port.

    An entry forwarded already keeps its forward; an entry the hub gave no
    number gets none.

    Args:
        forwards: The
            :class:`~neutrino_client.services.forward.ForwardListenerRegistry`
            the forwards live in.
        hub_id: The hub whose list arrived.
        entries: That hub's service list as it stands now.

    Returns:
        ``{entry id: refusal}`` for each ``ssh`` entry with a number: empty
        while its forward listens, else the code it failed with,
        ``port_taken {port}`` among them.
    """
    outcomes = {}
    for entry in entries:
        if entry.get("type") != SSH_ENTRY_KIND:
            continue
        port = entry.get("local_port")
        if isinstance(port, bool) or not isinstance(port, int) or port <= 0:
            continue
        entry_id = str(entry.get("id", ""))
        try:
            forwards.ensure(
                hub_id=hub_id, entry_id=entry_id, kind=SSH_ENTRY_KIND, own_port=port
            )
        except OSError as error:
            outcomes[entry_id] = forward_refusal(error)
            continue
        outcomes[entry_id] = {}
    return outcomes


def host_key_alias(host: str, account: str) -> str:
    """The name one account's instance key is kept under in Neutrino's known_hosts.

    ``ssh`` lowercases a ``HostKeyAlias``, so each capital letter of the
    account is written as ``+`` and the letter in lower case; a known_hosts
    line ends its alias at a space, so a space is written ``+-``, and ``+``
    itself ``++``.

    Args:
        host: The machine's host, without ``.nt``.
        account: The account.

    Returns:
        ``<account>@<host>.nt``.
    """
    spelled = "".join(_alias_letter(letter) for letter in account)
    return f"{spelled}@{host}{SSH_HOST_SUFFIX}"


def _alias_letter(letter: str) -> str:
    """One letter of an account as its host key alias writes it. Pure."""
    if letter == " ":
        return SSH_ALIAS_SPACE
    if letter == SSH_ALIAS_CAPITAL_MARK:
        return SSH_ALIAS_MARK
    if letter.isupper():
        return SSH_ALIAS_CAPITAL_MARK + letter.lower()
    return letter


def key_path(home: str, host: str, account: str) -> str:
    """``~/.ssh/neutrino/<host>_<account>``, one account's key file.

    Args:
        home: The person's home directory.
        host: The machine's host, without ``.nt``.
        account: The account.

    Returns:
        The full path of the file.
    """
    return os.path.join(home, SSH_DIR_NAME, SSH_KEYS_DIR_NAME, f"{host}_{account}")


def proxy_command_program(programs: list, *, is_windows: bool) -> str:
    """The program a block's ``ProxyCommand`` runs, as one word of the line.

    Args:
        programs: The installed client's own program files, empty in a
            checkout.
        is_windows: Whether the program is ``nclient.exe`` and the line is
            read by Windows' OpenSSH.

    Returns:
        The absolute path of the installed ``nclient`` quoted for the
        system, each ``%`` doubled; the bare name when none is installed.
    """
    name = SSH_PROXY_PROGRAM_WINDOWS if is_windows else SSH_PROXY_PROGRAM
    base_name = ntpath.basename if is_windows else posixpath.basename
    paths = [program for program in programs if base_name(program) == name]
    if not paths:
        return name
    if is_windows:
        quoted = f'"{paths[0]}"'
    else:
        quoted = shlex.quote(paths[0])
    return quoted.replace(SSH_TOKEN_MARK, SSH_TOKEN_MARK_LITERAL)


def config_block(
    host: str, accounts: list, proxy_program: str, *, is_windows: bool = False
) -> str:
    """One machine's blocks of ``~/.ssh/neutrino_config``.

    The ``Host`` block comes first, so ``ssh`` has taken its ``User`` when
    it reads the ``Match`` blocks after it. Each account's own ``Match``
    block names its ``HostKeyAlias`` and a ``ProxyCommand`` that carries the
    account written out; the last ``Match`` block gives an account the
    machine has no entry for a ``ProxyCommand`` naming ``SSH_NO_ACCOUNT``,
    which ``nclient`` refuses, and no part of the account asked for.

    Args:
        host: The machine's host, without ``.nt``.
        accounts: The machine's accounts, the first the one ``ssh`` logs in
            as when it names none.
        proxy_program: The program as :func:`proxy_command_program` writes it.
        is_windows: Whether Windows' OpenSSH reads the file, which starts
            ``ProxyCommand`` with no shell.

    Returns:
        The ``Host`` block, then one ``Match`` block per account, then the
        machine's last ``Match`` block, each ending with an empty line.
    """
    alias = host + SSH_HOST_SUFFIX
    user = accounts[0] if accounts else ""
    block = (
        f"Host {alias}\n"
        f'    User "{user}"\n'
        f'    IdentityFile "~/.ssh/{SSH_KEYS_DIR_NAME}/{host}_%r"\n'
        "    IdentitiesOnly yes\n"
        f"    UserKnownHostsFile ~/.ssh/{SSH_KEYS_DIR_NAME}/{SSH_KNOWN_HOSTS_NAME}\n"
        "\n"
    )
    for account in accounts:
        target = proxy_argument(f"{account}@{alias}", is_windows=is_windows)
        block += (
            f'Match originalhost {alias} user "{account}"\n'
            f"    HostKeyAlias {host_key_alias(host, account)}\n"
            f"    ProxyCommand {proxy_program} ssh proxy {target}\n"
            "\n"
        )
    refused = proxy_argument(f"{SSH_NO_ACCOUNT}@{alias}", is_windows=is_windows)
    block += (
        f"Match originalhost {alias}\n"
        f"    ProxyCommand {proxy_program} ssh proxy {refused}\n"
        "\n"
    )
    return block


def proxy_argument(value: str, *, is_windows: bool) -> str:
    """One argument of a ``ProxyCommand``, quoted for the system that starts it. Pure.

    Args:
        value: The argument, holding no quote and no ``%``.
        is_windows: Whether Windows' OpenSSH starts it, with no shell.

    Returns:
        The argument in double quotes on Windows, else quoted for ``sh``.
    """
    return f'"{value}"' if is_windows else shlex.quote(value)


def jump_refusal(jump: dict, taken: list) -> dict:
    """Whether a jump host can be kept.

    Args:
        jump: ``{name, host, port, account, key_file, via_hub_id,
            via_device_id}``.
        taken: The names the other jump hosts hold.

    Returns:
        Empty when it can; ``ssh_jump_invalid {field}`` for the first field
        it cannot take, or ``ssh_jump_name_taken {name}``.
    """
    name = str(jump.get("name", ""))
    port = jump.get("port")
    checks = (
        (
            "name",
            bool(SSH_JUMP_NAME_SHAPE.match(name))
            and not name.lower().endswith(SSH_HOST_SUFFIX),
        ),
        ("host", bool(SSH_JUMP_HOST_SHAPE.match(str(jump.get("host", ""))))),
        (
            "port",
            isinstance(port, int)
            and not isinstance(port, bool)
            and SSH_JUMP_PORT_FIRST <= port <= SSH_JUMP_PORT_LAST,
        ),
        ("account", bool(SSH_JUMP_ACCOUNT_SHAPE.match(str(jump.get("account", ""))))),
        (
            "key_file",
            bool(SSH_JUMP_KEY_FILE_SHAPE.match(str(jump.get("key_file", "")))),
        ),
    )
    for field, is_taken in checks:
        if not is_taken:
            return {"code": "ssh_jump_invalid", "params": {"field": field}}
    if name in taken:
        return {"code": "ssh_jump_name_taken", "params": {"name": name}}
    return {}


def jump_via(jump: dict, machines: list) -> "dict | None":
    """The machine a jump host goes through, among the machines listed now.

    Args:
        jump: The jump host.
        machines: The machines as :func:`ssh_machines` gives them.

    Returns:
        The machine, or None while no hub lists it.
    """
    for row in machines:
        if row["hub_id"] == jump.get("via_hub_id") and row["device_id"] == jump.get(
            "via_device_id"
        ):
            return row
    return None


def via_line(via_host: str) -> str:
    """The line of a jump host's block that reaches the machine it goes through.

    Args:
        via_host: The machine's host, without ``.nt``.

    Returns:
        ``ProxyJump <machine>.nt``: the machine's own block names its
        account, its key and its ``ProxyCommand``.
    """
    return f"    ProxyJump {via_host}{SSH_HOST_SUFFIX}\n"


def jump_block(jump: dict, via_host: str) -> str:
    """One jump host's block of ``~/.ssh/neutrino_config``.

    Args:
        jump: The jump host.
        via_host: The host of the machine it goes through, without ``.nt``.

    Returns:
        The ``Host`` block, ``User`` only with an account and
        ``IdentityFile`` only with a key file, ending with an empty line.
    """
    block = (
        f"Host {jump['name']}\n"
        f"    HostName {jump['host']}\n"
        f"    Port {jump['port']}\n"
    )
    if jump.get("account"):
        block += f"    User {jump['account']}\n"
    if jump.get("key_file"):
        block += f'    IdentityFile "{jump["key_file"]}"\n'
    return block + via_line(via_host) + "\n"


def _nobody(*_args) -> None:
    """Nobody listening."""


def _no_material(hub_id: str, entry_id: str) -> dict:
    """No hub to ask a key of.

    Raises:
        GatewayUnreachable: Always.
    """
    raise GatewayUnreachable("no hub to ask the key of")


class SshConfigWriter:
    """Keeps ``~/.ssh/neutrino_config``, the keys and the known_hosts in line with the hubs."""

    def __init__(
        self,
        *,
        home: str,
        open_service=None,
        restrict_file=None,
        proxy_program: str = SSH_PROXY_PROGRAM,
        is_windows: bool = False,
        log=print,
        on_change=None,
        start_thread=None,
    ):
        """
        Args:
            home: This person's home directory.
            open_service: ``open_service(hub_id, entry_id) -> dict`` reads an
                ``ssh`` entry's ``{account, private_key, host_key}``; None
                reads none.
            restrict_file: ``restrict_file(path)`` leaves a key file to this
                person alone where the mode bits do not; None does nothing.
            proxy_program: The program ``ProxyCommand`` runs, as
                :func:`proxy_command_program` writes it.
            is_windows: Whether Windows' OpenSSH reads the configuration.
            log: Callable used for progress messages.
            on_change: Called after the configuration or the Include line
                changed; None for nobody listening.
            start_thread: ``start_thread(target)`` runs a rewrite; None uses a
                daemon thread. Tests pass one that runs inline.
        """
        self._home = home
        self._open_service = open_service if open_service is not None else _no_material
        self._restrict_file = restrict_file if restrict_file is not None else _nobody
        self._proxy_program = proxy_program
        self._is_windows = is_windows
        self._log = log
        self._on_change = on_change if on_change is not None else _nobody
        self._start_thread = start_thread if start_thread is not None else _in_thread
        self._lock = threading.Lock()
        # One rewrite or clear at a time. A rewrite deletes every file under
        # the keys directory it did not write. A rewrite keeps it locked
        # across a hub's replies, so ``refresh`` never takes it.
        self._rewrite_lock = threading.Lock()
        # What the last rewrite was made from; a rewrite runs when it changes.
        self._written: "tuple | None" = None
        # The newest refresh's machines and jump hosts, until a rewrite takes them.
        self._newest: "tuple | None" = None
        self._is_stopped = False

    @property
    def config_path(self) -> str:
        """``~/.ssh/neutrino_config``."""
        return os.path.join(self._home, SSH_DIR_NAME, SSH_CONFIG_NAME)

    @property
    def keys_dir(self) -> str:
        """``~/.ssh/neutrino``."""
        return os.path.join(self._home, SSH_DIR_NAME, SSH_KEYS_DIR_NAME)

    def key_path(self, host: str, account: str) -> str:
        """One account's key file, as :func:`key_path` names it."""
        return key_path(self._home, host, account)

    @property
    def user_config_path(self) -> str:
        """``~/.ssh/config``."""
        return os.path.join(self._home, SSH_DIR_NAME, SSH_USER_CONFIG_NAME)

    def refresh(
        self, *, entries: list, apps: list, hub_names: dict, jumps: tuple = ()
    ) -> None:
        """Rewrite the configuration when the machines reached by ssh changed,
        a host key or an account's key did, or the jump hosts did.

        Args:
            entries: The published entries of every connected hub, stamped
                with their ``hub_id``.
            apps: The apps of every connected hub, stamped likewise.
            hub_names: ``{hub_id: hub name}``.
            jumps: The jump hosts this person keeps.
        """
        machines = ssh_machines(entries, apps, hub_names)
        shape = tuple(
            (
                row["host"],
                tuple(
                    (
                        entry.get("hub_id"),
                        entry.get("id"),
                        str(
                            (entry.get("payload") or {}).get("host_key_fingerprint", "")
                        ),
                        str(
                            (entry.get("payload") or {}).get(
                                "account_key_fingerprint", ""
                            )
                        ),
                    )
                    for entry in row["entries"]
                ),
            )
            for row in machines
        ) + tuple(tuple(sorted(jump.items())) for jump in jumps)
        with self._lock:
            if self._is_stopped or shape == self._written:
                return
            self._written = shape
            self._newest = (machines, list(jumps))
        self._start_thread(self._rewrite_newest)

    def stop(self) -> None:
        """End the rewrites. A rewrite running finishes first. Idempotent."""
        with self._rewrite_lock:
            with self._lock:
                self._is_stopped = True
                self._newest = None

    def clear(self) -> None:
        """Delete the configuration, the keys and the known_hosts: no hub is left."""
        with self._rewrite_lock:
            with self._lock:
                self._written = None
                self._newest = None
            for path in (self.config_path,):
                try:
                    os.unlink(path)
                except OSError:
                    pass
            shutil.rmtree(self.keys_dir, ignore_errors=True)
        self._log("removed the SSH configuration: no hub is joined")
        self._on_change()

    def config_text(self) -> dict:
        """The configuration as it stands on disk.

        Returns:
            ``{"path", "text"}``, the text empty while there is none.
        """
        try:
            with open(self.config_path, "r", encoding="utf-8") as stream:
                text = stream.read()
        except OSError:
            text = ""
        return {"path": self.config_path, "text": text}

    def is_include_installed(self) -> bool:
        """Whether ``~/.ssh/config`` holds the Include line."""
        return any(
            line.strip() == SSH_INCLUDE_LINE for line in self._user_config_lines()
        )

    def set_include(self, is_installed: bool) -> None:
        """Add the Include line as ``~/.ssh/config``'s first line, once, or take it out.

        Args:
            is_installed: Whether the line goes in.

        Raises:
            OSError: When ``~/.ssh/config`` cannot be written.
        """
        lines = self._user_config_lines()
        kept = [line for line in lines if line.strip() != SSH_INCLUDE_LINE]
        if is_installed:
            if lines and lines[0].strip() == SSH_INCLUDE_LINE:
                return
            kept = [SSH_INCLUDE_LINE + "\n"] + kept
        elif kept == lines:
            return
        self._ensure_ssh_dir()
        _write_private(self.user_config_path, "".join(kept))
        self._log(
            "added the Include line to ~/.ssh/config"
            if is_installed
            else "took the Include line out of ~/.ssh/config"
        )
        self._on_change()

    def _rewrite_newest(self) -> None:
        """Rewrite for the newest refresh's machines, unless a rewrite took them."""
        with self._rewrite_lock:
            with self._lock:
                newest, self._newest = self._newest, None
            if newest is not None:
                self._rewrite(*newest)

    def _rewrite(self, machines: list, jumps: list) -> None:
        """Write the keys, the known_hosts and the configuration for these
        machines, then the block of each jump host whose machine is listed."""
        self._ensure_ssh_dir()
        os.makedirs(self.keys_dir, mode=0o700, exist_ok=True)
        blocks = []
        known_hosts = []
        kept_keys = set()
        for row in machines:
            host = row["host"]
            blocks.append(
                config_block(
                    host,
                    row["accounts"],
                    self._proxy_program,
                    is_windows=self._is_windows,
                )
            )
            for entry in row["entries"]:
                account = str((entry.get("payload") or {}).get("account", "") or "")
                key_name = f"{host}_{account}"
                material = self._material(entry)
                if material is None:
                    if os.path.isfile(os.path.join(self.keys_dir, key_name)):
                        kept_keys.add(key_name)
                    continue
                private_key = str(material.get("private_key", "") or "")
                host_key = str(material.get("host_key", "") or "").strip()
                if private_key:
                    self._write_key(key_name, private_key)
                    kept_keys.add(key_name)
                if SSH_HOST_KEY_SHAPE.match(host_key):
                    line = f"{host_key_alias(host, account)} {host_key}\n"
                    if line not in known_hosts:
                        known_hosts.append(line)
                private_key = ""
        for jump in jumps:
            via = jump_via(jump, machines)
            if via is not None:
                blocks.append(jump_block(jump, via["host"]))
        self._drop_keys(kept_keys)
        if known_hosts:
            _write_private(
                os.path.join(self.keys_dir, SSH_KNOWN_HOSTS_NAME), "".join(known_hosts)
            )
        _write_private(self.config_path, "".join(blocks))
        self._log(f"wrote the SSH configuration for {len(machines)} machines")
        self._on_change()

    def _material(self, entry: dict) -> "dict | None":
        """One entry's key and host key from the hub; None when it does not give them."""
        try:
            return self._open_service(
                str(entry.get("hub_id", "")), str(entry.get("id", ""))
            )
        except (GatewayRefusedDetail, GatewayUnreachable) as error:
            self._log(f"no SSH key for {entry.get('id', '')}: {error}")
            return None

    def _write_key(self, name: str, private_key: str) -> None:
        """Write one account's key at 0600, left to this person alone."""
        path = os.path.join(self.keys_dir, name)
        text = private_key if private_key.endswith("\n") else private_key + "\n"
        _write_private(path, text)
        try:
            self._restrict_file(path)
        except (OSError, PlatformUnsupportedError) as error:
            self._log(f"could not restrict {path}: {error}")

    def _drop_keys(self, kept: set) -> None:
        """Delete every key file of an entry that left the list."""
        try:
            names = os.listdir(self.keys_dir)
        except OSError:
            return
        for name in names:
            if name == SSH_KNOWN_HOSTS_NAME or name in kept:
                continue
            try:
                os.unlink(os.path.join(self.keys_dir, name))
            except OSError:
                pass

    def _ensure_ssh_dir(self) -> None:
        """Make ``~/.ssh`` at 0700 when it is missing."""
        directory = os.path.join(self._home, SSH_DIR_NAME)
        if not os.path.isdir(directory):
            os.makedirs(directory, mode=0o700, exist_ok=True)

    def _user_config_lines(self) -> list:
        """``~/.ssh/config``'s lines, each with its ending; empty when absent."""
        try:
            with open(self.user_config_path, "r", encoding="utf-8") as stream:
                return stream.readlines()
        except OSError:
            return []


def _write_private(path: str, text: str) -> None:
    """Write a file whole at 0600, through a temporary file of its own beside it."""
    files.write_text(path, text, mode=0o600)


def _in_thread(target) -> None:
    """Run a rewrite on a daemon thread of its own."""
    threading.Thread(target=target, name="client_ssh_config", daemon=True).start()
