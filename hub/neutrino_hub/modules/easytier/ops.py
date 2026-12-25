"""Making the stored EasyTier network true on this box, and reading it back.

The engine's ``node info`` prints the running configuration with the network
secret in it. Only the network's name is taken from that text, and nothing
else of it leaves this module: a secret that reaches a log or a panel is a
network anybody can join.

On Linux the start line is a drop-in over the hub's unit. On macOS and
Windows the process controller holds it, and the engine is a child of the
hub's one service.
"""

import ipaddress
import json
import re
import subprocess
import threading
import tomllib
from dataclasses import dataclass, field

from neutrino_hub.modules.easytier.config import EasyTierConfig
from neutrino_hub.modules.easytier.constants import (
    EASYTIER_HUB_HOME_DIR,
    EASYTIER_DROPIN_DIR_NAME,
    EASYTIER_DROPIN_NAME,
    EASYTIER_ENVIRONMENT_NAME,
    EASYTIER_STALE_ARGUMENTS_NAME,
    EASYTIER_CLI_PATH,
    EASYTIER_CORE_PATH,
    EASYTIER_GENERATED_NAME,
    EASYTIER_INSTANCE_FIELDS,
    EASYTIER_ROUTES_PATH,
    EASYTIER_ROUTES_WITHHELD_PATH,
    EASYTIER_RPC_PORTAL,
    EASYTIER_DEVICE_NAME,
    EASYTIER_STATUS_TIMEOUT_S,
    EASYTIER_SUPERVISED_NAME,
    EASYTIER_SYSTEM_NAMED_DEVICE_OS,
    EASYTIER_UNIT,
)
from neutrino_hub.modules.easytier.provisioner import refresh_unit
from neutrino_hub.modules.easytier.renderer import (
    render_arguments,
    render_config,
    render_dropin,
    render_environment,
)
from neutrino_hub.modules.router.link_status import device_addresses
from neutrino_hub.modules.services.constants import SERVICES_HUB_SELF_HOSTS
from neutrino_hub.platforms.detect import (
    hub_os,
    hub_platform,
    is_linux,
    process_controller,
)
from neutrino_hub.system.constants import (
    SYSTEM_SERVICES_STATE_PATH,
    SYSTEM_SYSTEMD_DIR,
)
from neutrino_hub.system.process_control import read_services_state
from neutrino_hub.utils.constants import UTILS_GENERATED_DIR, is_dev_root_set
from neutrino_hub.utils.json_file import read_config, write_generated
from neutrino_hub.utils.subprocess_run import run

# Where the panel stores the network. A box that has never had one has no
# file, which reads as no network rather than as a failure: the file is
# written the first time somebody applies a network on the Overlay page.
EASYTIER_CONFIG_NAME = "easytier/easytier.json"

# One apply at a time, each reading the file as it stands when it runs, so
# the engine ends on the configuration stored last whatever order two
# requests finish in.
EASYTIER_APPLY_LOCK = threading.Lock()


# How the engine words a path to a peer: its own row, a direct tunnel, or
# somebody forwarding for it.
EASYTIER_LINK_LOCAL = "local"
EASYTIER_LINK_DIRECT = "direct"
EASYTIER_LINK_RELAYED = "relayed"
EASYTIER_LINK_UNKNOWN = "unknown"

# The peer table prints sizes the way a person reads them.
SIZE_PATTERN = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*([A-Za-z]*)\s*$")
SIZE_UNITS = {
    "": 1,
    "b": 1,
    "k": 1000,
    "kb": 1000,
    "kib": 1024,
    "m": 1000**2,
    "mb": 1000**2,
    "mib": 1024**2,
    "g": 1000**3,
    "gb": 1000**3,
    "gib": 1024**3,
    "t": 1000**4,
    "tb": 1000**4,
    "tib": 1024**4,
}


def read_stored() -> EasyTierConfig:
    """The network this box is a member of, as stored.

    Returns:
        The configuration, empty on a box that has never had one.

    Raises:
        ValueError: If the file is there and is not JSON.
    """
    try:
        return EasyTierConfig.from_dict(read_config(EASYTIER_CONFIG_NAME))
    except FileNotFoundError:
        return EasyTierConfig()


def apply_stored(*, hostname: str) -> str:
    """Make the engine run on what is stored now.

    Args:
        hostname: What this box is called when the configuration names none.

    Returns:
        A one-line summary of what happened.

    Raises:
        VaultLockedError: If there is no data key to open what is stored.
        ValueError: If the file is not JSON, or the stored secret or console
            address does not open.
        subprocess.CalledProcessError: If the engine refuses to restart.
    """
    with EASYTIER_APPLY_LOCK:
        return EasyTierConfigApplier().apply(read_stored(), hostname=hostname)


def apply_stored_if_changed(*, hostname: str) -> str:
    """Make the engine run on what is stored, when it does not already.

    Args:
        hostname: What this box is called when the configuration names none.

    Returns:
        A one-line summary, empty when the files on disk are what the
        stored configuration renders and the engine is running on them.

    Raises:
        VaultLockedError: If there is no data key to open what is stored.
        ValueError: If the file is not JSON, or the stored secret or console
            address does not open.
        subprocess.CalledProcessError: If the engine refuses to restart.
    """
    with EASYTIER_APPLY_LOCK:
        applier = EasyTierConfigApplier()
        config = read_stored()
        if applier.is_current(config, hostname=hostname):
            return ""
        return applier.apply(config, hostname=hostname)


def read_taken_routes() -> list:
    """The routes the manual network's file names.

    Returns:
        The routes as the routes switch last chose them; empty when none
        were chosen or the record does not read.
    """
    try:
        routes = json.loads(EASYTIER_ROUTES_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(routes, list):
        return []
    return [str(route) for route in routes if isinstance(route, str)]


def write_taken_routes(routes: list) -> bool:
    """Record the routes the manual network's file is to name.

    Args:
        routes: The routes, in CIDR form.

    Returns:
        True when the record changed.
    """
    if read_taken_routes() == list(routes):
        return False
    EASYTIER_ROUTES_PATH.parent.mkdir(parents=True, exist_ok=True)
    EASYTIER_ROUTES_PATH.write_text(json.dumps(list(routes)), encoding="utf-8")
    return True


def is_routes_withheld() -> bool:
    """Whether the hub has deleted the console network's routes from the
    kernel since the engine last started."""
    return EASYTIER_ROUTES_WITHHELD_PATH.exists()


def set_routes_withheld(is_withheld: bool) -> None:
    """Record whether the console network's routes are deleted.

    Args:
        is_withheld: True once they are deleted, False once a restart brought
            them back.
    """
    if not is_withheld:
        EASYTIER_ROUTES_WITHHELD_PATH.unlink(missing_ok=True)
        return
    EASYTIER_ROUTES_WITHHELD_PATH.parent.mkdir(parents=True, exist_ok=True)
    EASYTIER_ROUTES_WITHHELD_PATH.touch()


def console_device_names() -> list:
    """The interfaces the engine's console networks ride on right now.

    In console mode the engine names its own interface, so it is found by the
    address the engine reports for each network.

    Returns:
        Every interface holding one of those addresses, empty when the engine
        is not running or runs no network yet.
    """
    wanted = EasyTierStatusReader().addresses()
    if not wanted:
        return []
    return devices_holding(device_addresses(), wanted)


def devices_holding(held: dict, wanted: list) -> list:
    """The devices holding any of the wanted addresses.

    Args:
        held: Device name to address with its prefix, as
            :func:`neutrino_hub.modules.router.link_status.device_addresses`
            reads them.
        wanted: Addresses, with or without a prefix.

    Returns:
        The device names, sorted; the prefixes are not compared.
    """
    hosts = {str(address).split("/")[0] for address in wanted if address}
    return sorted(
        name for name, address in held.items() if str(address).split("/")[0] in hosts
    )


@dataclass
class EasyTierPeer:
    """One node on the network, as this box sees it.

    Attributes:
        hostname: What the node calls itself.
        address: Its overlay address, empty for a node that only forwards.
        link: ``local``, ``direct``, ``relayed`` or ``unknown``.
        protocol: The tunnel it is reached over, the engine's own word.
        latency_ms: Round trip, when known.
        loss_ratio: Share of packets lost, 0 to 1, when known.
        rx_bytes: Received from this peer, when known.
        tx_bytes: Sent to it, when known.
        nat_type: What kind of NAT it is behind, the engine's own word.
        version: The engine it runs.
        is_connected: Whether there is a path to it right now.
    """

    hostname: str
    address: str
    link: str
    protocol: str
    latency_ms: "float | None"
    loss_ratio: "float | None"
    rx_bytes: "int | None"
    tx_bytes: "int | None"
    nat_type: str
    version: str
    is_connected: bool


@dataclass
class EasyTierInstance:
    """One network the running engine is on, as it reports it.

    Attributes:
        instance_name: What the engine calls the instance.
        network_name: The network's name, empty when withheld.
        address: This box's address on it in CIDR form, empty when withheld
            or not yet assigned.
        hostname: What this box is called on it, empty when withheld.
        subnet_routes: The networks this box makes reachable on it.
        peers: The nodes this box sees on it, its own row first.
        withheld: Which of network name, address and hostname came back
            empty.
    """

    instance_name: str
    network_name: str
    address: str
    hostname: str
    subnet_routes: list = field(default_factory=list)
    peers: list = field(default_factory=list)
    withheld: list = field(default_factory=list)


class EasyTierStatusReader:
    """Reads what the running engine reports through its management portal."""

    def peers(self) -> list:
        """Every node this box can see on every network, its own rows first.

        Returns:
            The peers, empty when the engine is not running or answers with
            something that is not a table.
        """
        peers = []
        for _, rows in _by_instance(self._read("peer")):
            peers.extend(_peers(rows))
        peers.sort(key=lambda peer: (peer.link != EASYTIER_LINK_LOCAL, peer.hostname))
        return peers

    def instances(self) -> list:
        """Every network the engine runs, with its peers.

        Returns:
            One :class:`EasyTierInstance` per network, empty when the engine
            is not running or runs none.
        """
        peers_by_instance = dict(_by_instance(self._read("peer")))
        instances = []
        for name, info in _by_instance(self._read("node", "info")):
            if not isinstance(info, dict):
                continue
            instance = EasyTierInstance(
                instance_name=name,
                network_name=_network_name(info.get("config")),
                address=str(info.get("ipv4_addr", "") or ""),
                hostname=str(info.get("hostname", "") or ""),
                subnet_routes=[
                    str(cidr) for cidr in info.get("proxy_cidrs") or [] if cidr
                ],
                peers=_peers(peers_by_instance.get(name)),
            )
            instance.withheld = [
                key for key in EASYTIER_INSTANCE_FIELDS if not getattr(instance, key)
            ]
            instances.append(instance)
        return instances

    def addresses(self) -> list:
        """This box's address on every network the engine runs.

        Returns:
            Each address in CIDR form, empty when the engine is not running,
            runs none, or has not been given one yet.
        """
        found = []
        for _, info in _by_instance(self._read("node", "info")):
            if not isinstance(info, dict):
                continue
            address = str(info.get("ipv4_addr", "") or "")
            if address:
                found.append(address)
        return found

    def offered_routes(self) -> "list | None":
        """The routes the other peers offer, on every network the engine runs.

        Returns:
            The IPv4 networks in CIDR form, sorted, each once; None when the
            engine answers with no other peer on any network, or not at all.
        """
        rows = [
            row
            for _, table in _by_instance(self._read("route"))
            for row in (table if isinstance(table, list) else [])
            if isinstance(row, dict) and row.get("path_len", 0) != 0
        ]
        if not rows:
            return None
        found = set()
        for row in rows:
            cidrs = row.get("proxy_cidrs") or []
            if isinstance(cidrs, str):
                cidrs = cidrs.split(",")
            for cidr in cidrs if isinstance(cidrs, list) else []:
                try:
                    found.add(
                        str(ipaddress.ip_network(str(cidr).strip(), strict=False))
                    )
                except ValueError:
                    continue
        return sorted(found)

    def endpoints(self) -> list:
        """Where the engine reaches its peers now, and every peer it dials.

        Returns:
            URLs such as ``tcp://203.0.113.5:11010``: each open connection's
            remote address and the one its name resolved to, from the
            verbose peer list, and each connector's address, which in
            console mode is what the console handed down; empty when the
            engine is not running.
        """
        found = []
        for _, rows in _by_instance(self._read("-v", "peer")):
            for row in rows if isinstance(rows, list) else []:
                peer = row.get("peer") if isinstance(row, dict) else None
                for conn in (peer or {}).get("conns") or []:
                    tunnel = conn.get("tunnel") if isinstance(conn, dict) else None
                    for key in ("remote_addr", "resolved_remote_addr"):
                        found.append(_url((tunnel or {}).get(key)))
        for _, rows in _by_instance(self._read("connector")):
            for row in rows if isinstance(rows, list) else []:
                found.append(_url(row.get("url") if isinstance(row, dict) else None))
        return [url for url in dict.fromkeys(found) if url]

    def _read(self, *command: str):
        """One JSON answer of the engine's command line tool.

        Args:
            command: The tool's command words.

        Returns:
            The parsed answer, None when the engine is absent or silent.
        """
        if not EASYTIER_CLI_PATH.is_file():
            return None
        result = run(
            [
                str(EASYTIER_CLI_PATH),
                "-p",
                EASYTIER_RPC_PORTAL,
                "-o",
                "json",
                *command,
            ],
            is_checked=False,
            timeout_s=EASYTIER_STATUS_TIMEOUT_S,
        )
        if not result.is_success:
            return None
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError:
            return None


class EasyTierConfigApplier:
    """Renders the start line's drop-in and the network file, and restarts
    the engine on them."""

    def apply(self, config: EasyTierConfig, *, hostname: str) -> str:
        """Write what the panel stored and make the engine run on it.

        A mode with nothing to run removes the drop-in and the network file
        and stops the engine.

        Args:
            config: What the panel stored.
            hostname: What this box is called when the configuration names
                none.

        Returns:
            A one-line summary of what happened.

        Raises:
            VaultLockedError: If there is no data key to open what is stored.
            ValueError: If the stored secret or console address does not open.
            subprocess.CalledProcessError: If the engine refuses to restart.
        """
        network_path = UTILS_GENERATED_DIR / EASYTIER_GENERATED_NAME
        environment_path = UTILS_GENERATED_DIR / EASYTIER_ENVIRONMENT_NAME
        dropin_path = _dropin_path()
        (UTILS_GENERATED_DIR / EASYTIER_STALE_ARGUMENTS_NAME).unlink(missing_ok=True)
        is_unit_owned = not is_dev_root_set()
        if not config.is_configured:
            network_path.unlink(missing_ok=True)
            environment_path.unlink(missing_ok=True)
            if not is_linux():
                return self._stop_supervised()
            if is_unit_owned and dropin_path.is_file():
                dropin_path.unlink()
                run(["systemctl", "daemon-reload"])
            if not self.is_installed:
                return "nothing to run"
            run(["systemctl", "stop", EASYTIER_UNIT], is_checked=False)
            return "stopped; there is no network to run"
        if config.is_console_mode:
            # The console address carries its token: root-only, never on the
            # command line.
            write_generated(
                environment_path,
                render_environment(config_server=config.config_server()),
                mode=0o600,
            )
            hub_platform().make_root_only(environment_path)
            arguments = render_arguments(config, config_path=str(network_path))
            network_path.unlink(missing_ok=True)
            environment_file = str(environment_path)
        else:
            environment_path.unlink(missing_ok=True)
            environment_file = ""
            rendered = render_config(
                config,
                secret=config.secret(),
                hostname=hostname,
                device_name=_device_name(),
                routes=read_taken_routes(),
                own_hosts=_own_hosts(),
            )
            # The network file carries the secret, so it is root-only like
            # every other rendered file that does.
            write_generated(network_path, rendered, mode=0o600)
            arguments = render_arguments(config, config_path=str(network_path))
        if not self.is_installed:
            return "rendered; the engine is not installed yet"
        if not is_linux():
            self._start_supervised(arguments, environment_file)
            return f"applied the {config.mode} network and restarted"
        if is_unit_owned:
            refresh_unit()
            write_generated(
                dropin_path,
                render_dropin(
                    arguments,
                    core_path=str(EASYTIER_CORE_PATH),
                    environment_path=environment_file,
                ),
                mode=0o644,
            )
            run(["systemctl", "daemon-reload"])
        run(["systemctl", "restart", EASYTIER_UNIT])
        return f"applied the {config.mode} network and restarted"

    def is_current(self, config: EasyTierConfig, *, hostname: str) -> bool:
        """Whether the engine already runs what this configuration renders.

        Args:
            config: What the panel stored.
            hostname: What this box is called when the configuration names
                none.

        Returns:
            True when the network file and the drop-in on disk are the
            rendered text, and the unit is active exactly when there is a
            network to run. An engine that is not installed is current.

        Raises:
            VaultLockedError: If there is no data key to open what is stored.
            ValueError: If the stored secret or console address does not open.
        """
        if not self.is_installed:
            return True
        network_path = UTILS_GENERATED_DIR / EASYTIER_GENERATED_NAME
        if is_linux():
            is_active = run(
                ["systemctl", "is-active", "--quiet", EASYTIER_UNIT], is_checked=False
            ).is_success
        else:
            is_active = process_controller().is_active(EASYTIER_SUPERVISED_NAME)
        environment_path = UTILS_GENERATED_DIR / EASYTIER_ENVIRONMENT_NAME
        if not config.is_configured:
            return (
                not network_path.exists()
                and not environment_path.exists()
                and not is_active
            )
        if config.is_console_mode:
            network_text = None
            environment_text = render_environment(config_server=config.config_server())
            environment_file = str(environment_path)
            arguments = render_arguments(config, config_path=str(network_path))
        else:
            environment_text = None
            environment_file = ""
            network_text = render_config(
                config,
                secret=config.secret(),
                hostname=hostname,
                device_name=_device_name(),
                routes=read_taken_routes(),
                own_hosts=_own_hosts(),
            )
            arguments = render_arguments(config, config_path=str(network_path))
        if _text_of(network_path) != network_text:
            return False
        if _text_of(environment_path) != environment_text:
            return False
        if not is_linux():
            held = read_services_state(SYSTEM_SERVICES_STATE_PATH)["start_lines"]
            line = held.get(EASYTIER_SUPERVISED_NAME) or {}
            if line.get("argv") != _start_line(arguments):
                return False
            if str(line.get("env_file") or "") != environment_file:
                return False
        elif not is_dev_root_set():
            dropin = render_dropin(
                arguments,
                core_path=str(EASYTIER_CORE_PATH),
                environment_path=environment_file,
            )
            if _text_of(_dropin_path()) != dropin:
                return False
        return is_active

    @property
    def is_installed(self) -> bool:
        """Whether the engine is on the box."""
        return EASYTIER_CORE_PATH.is_file()

    def _start_supervised(self, arguments: list, environment_file: str) -> None:
        """Hand the start line to the process controller and run the engine on it."""
        controller = process_controller()
        EASYTIER_HUB_HOME_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
        controller.set_start_line(
            EASYTIER_SUPERVISED_NAME,
            _start_line(arguments),
            {"HOME": str(EASYTIER_HUB_HOME_DIR)},
            None,
            env_file=environment_file,
        )
        if controller.is_enabled(EASYTIER_SUPERVISED_NAME):
            controller.restart(EASYTIER_SUPERVISED_NAME)
        else:
            controller.enable(EASYTIER_SUPERVISED_NAME)

    def _stop_supervised(self) -> str:
        """Stop the engine and forget its start line."""
        if not self.is_installed:
            return "nothing to run"
        controller = process_controller()
        try:
            controller.stop(EASYTIER_SUPERVISED_NAME)
        except (RuntimeError, subprocess.SubprocessError):
            pass
        controller.set_start_line(EASYTIER_SUPERVISED_NAME, None, {}, None)
        return "stopped; there is no network to run"


def _start_line(arguments: list) -> list:
    """The engine's whole argument vector, its own path first."""
    return [str(EASYTIER_CORE_PATH), *arguments]


def _device_name() -> str:
    """The tunnel device the engine is told to make; empty where it names its own."""
    if hub_os() in EASYTIER_SYSTEM_NAMED_DEVICE_OS:
        return ""
    return EASYTIER_DEVICE_NAME


def _own_hosts() -> frozenset:
    """Every address of this box a peer may name: its interfaces' and loopback."""
    held = {address.split("/")[0] for address in device_addresses().values()}
    return frozenset(held) | frozenset(SERVICES_HUB_SELF_HOSTS)


def _dropin_path():
    """Where the unit drop-in carrying the start line is written."""
    return SYSTEM_SYSTEMD_DIR / EASYTIER_DROPIN_DIR_NAME / EASYTIER_DROPIN_NAME


def _text_of(path) -> "str | None":
    """A file's text, None when it is not there or cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def _by_instance(payload) -> list:
    """An answer split by the instance it is about.

    Args:
        payload: The tool's answer: the answer itself for one instance, a
            list of ``{instance_id, instance_name, result}`` for several.

    Returns:
        ``(instance_name, result)`` pairs; one with an empty name for a
        single instance, none for no answer.
    """
    if payload is None:
        return []
    if (
        isinstance(payload, list)
        and payload
        and all(isinstance(item, dict) and "result" in item for item in payload)
    ):
        return [
            (str(item.get("instance_name", "") or ""), item["result"])
            for item in payload
        ]
    return [("", payload)]


def _peers(rows) -> list:
    """One instance's peer table, reshaped, its own row first.

    Args:
        rows: The engine's rows, anything else reading as none.

    Returns:
        The peers.
    """
    if not isinstance(rows, list):
        return []
    peers = [_peer(row) for row in rows if isinstance(row, dict)]
    peers.sort(key=lambda peer: (peer.link != EASYTIER_LINK_LOCAL, peer.hostname))
    return peers


def _url(value) -> str:
    """One address the engine printed, as ``{"url": ...}`` or as the text.

    Args:
        value: What the answer carried.

    Returns:
        The URL, empty when there is none.
    """
    if isinstance(value, dict):
        value = value.get("url")
    return str(value) if isinstance(value, str) else ""


def _network_name(config_text) -> str:
    """The network's name in the running configuration the engine printed.

    Args:
        config_text: The printed TOML, which also carries the secret.

    Returns:
        The name, empty when there is none to read.
    """
    try:
        data = tomllib.loads(str(config_text or ""))
    except tomllib.TOMLDecodeError:
        return ""
    identity = data.get("network_identity")
    if not isinstance(identity, dict):
        return ""
    return str(identity.get("network_name", "") or "")


def _peer(row: dict) -> EasyTierPeer:
    """One peer table row, reshaped for the page.

    Args:
        row: The engine's own object.

    Returns:
        The peer.
    """
    cost = str(row.get("cost", "")).strip().lower()
    link = EASYTIER_LINK_UNKNOWN
    if cost == "local":
        link = EASYTIER_LINK_LOCAL
    elif cost == "p2p":
        link = EASYTIER_LINK_DIRECT
    elif cost:
        link = EASYTIER_LINK_RELAYED
    return EasyTierPeer(
        hostname=str(row.get("hostname", "")),
        address=str(row.get("ipv4", "")),
        link=link,
        protocol=str(row.get("tunnel_proto", "")),
        latency_ms=_number(row.get("lat_ms")),
        loss_ratio=_ratio(row.get("loss_rate")),
        rx_bytes=_bytes(row.get("rx_bytes")),
        tx_bytes=_bytes(row.get("tx_bytes")),
        nat_type=str(row.get("nat_type", "")),
        version=str(row.get("version", "")),
        is_connected=link != EASYTIER_LINK_UNKNOWN,
    )


def _number(value) -> "float | None":
    """A float the engine printed as a string.

    Args:
        value: What the row carried.

    Returns:
        The number, None when there is none to read.
    """
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _ratio(value) -> "float | None":
    """A percentage the engine printed as a string.

    Args:
        value: What the row carried, for example ``0.0%``.

    Returns:
        The share as 0 to 1, None when there is none to read.
    """
    number = _number(str(value).replace("%", "")) if value is not None else None
    return None if number is None else number / 100


def _bytes(value) -> "int | None":
    """A size the engine printed for a person to read.

    Args:
        value: What the row carried, for example ``917 B`` or ``1.2 MiB``.

    Returns:
        The size in bytes, None when there is none to read.
    """
    match = SIZE_PATTERN.match(str(value or ""))
    if match is None:
        return None
    unit = SIZE_UNITS.get(match.group(2).lower())
    if unit is None:
        return None
    return int(float(match.group(1)) * unit)
