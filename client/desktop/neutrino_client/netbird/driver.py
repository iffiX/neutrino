"""NetBird's driver: its CLI, run as this person against the packaged daemon.

Besides joining, leaving and asking where this machine stands, the driver
says what a NetBird overlay object means for the virtual network line: the
membership it belongs to, the network it names, and where the hub is on it.

Every call names the client's own daemon with ``--daemon-addr``, and a join
takes the client's own WireGuard interface and port, so the hub's NetBird or
a person's own on the same machine is never touched. The daemon's service
runs only while NetBird is in use: a join asks the client's EasyTier daemon
to start it first, and a leave to stop it after.

The subnet routes the network offers are NetBird's networks: the driver
selects the ones the routes switch allows and deselects the rest.
"""

import json
import subprocess
import time
import urllib.parse

from neutrino_client.constants import (
    CLIENT_OVERLAY_JOIN_TIMEOUT_S,
    CLIENT_OVERLAY_STATUS_TIMEOUT_S,
)
from neutrino_client.control.easytier_socket import ask_easytier_daemon
from neutrino_client.core.subnet_routes import is_route_taken
from neutrino_client.exceptions import OverlayControlError
from neutrino_client.netbird.constants import (
    CLIENT_NETBIRD_INTERFACE_NAMES,
    CLIENT_NETBIRD_START_POLL_S,
    CLIENT_NETBIRD_START_WAIT_S,
    CLIENT_NETBIRD_WIREGUARD_PORT,
    NETBIRD_DAEMON_DOWN_MARKS,
    NETBIRD_DEFAULT_MANAGEMENT_URL,
    NETBIRD_NETWORK,
    NETBIRD_PROVIDER,
)


def netbird_management_key(url: str) -> str:
    """A NetBird management URL as one membership key.

    Args:
        url: The URL the hub named, empty for NetBird's own.

    Returns:
        ``<scheme>://<host>:<port>``, lower-cased, the default port filled.
    """
    parts = urllib.parse.urlsplit((url or NETBIRD_DEFAULT_MANAGEMENT_URL).strip())
    scheme = parts.scheme or "https"
    try:
        port = parts.port
    except ValueError:
        port = None
    if port is None:
        port = 443 if scheme == "https" else 80
    return f"{scheme}://{(parts.hostname or '').lower()}:{port}"


def _detail(result) -> str:
    """A finished CLI's last words."""
    return (result.stderr or result.stdout or "").strip()[-200:]


def _is_daemon_down(result) -> bool:
    """Whether a finished CLI found no daemon answering."""
    words = (result.stdout or "") + (result.stderr or "")
    return any(mark in words.lower() for mark in NETBIRD_DAEMON_DOWN_MARKS)


def _address(value) -> str:
    """An address without its prefix length."""
    return str(value or "").split("/", 1)[0]


def _peer_details(status: dict) -> list:
    """The peers ``netbird status --json`` lists, each an object."""
    peers = status.get("peers")
    details = peers.get("details") if isinstance(peers, dict) else None
    return [peer for peer in details or [] if isinstance(peer, dict)]


def _connected_peers(status: dict) -> list:
    """The connected peers, by address or else by name, sorted."""
    return sorted(
        {
            _address(peer.get("netbirdIp")) or str(peer.get("fqdn", "") or "")
            for peer in _peer_details(status)
            if peer.get("status") == "Connected"
        }
    )


def parse_networks(text: str) -> list:
    """``netbird networks list`` as the driver reads it.

    Args:
        text: What the command printed.

    Returns:
        ``[{"id", "network", "is_selected"}]`` in the listed order;
        ``network`` is empty for a route named by domains.
    """
    routes = []
    for line in (text or "").splitlines():
        key, _, value = line.strip().partition(": ")
        if key == "- ID":
            routes.append({"id": value.strip(), "network": "", "is_selected": False})
        elif routes and key == "Network":
            routes[-1]["network"] = value.strip()
        elif routes and key == "Status":
            routes[-1]["is_selected"] = value.strip() == "Selected"
    return routes


class OverlayNetbirdDriver:
    """NetBird's CLI, run as this person against the packaged daemon."""

    provider = NETBIRD_PROVIDER

    def __init__(self, *, platform, ask=None, sleep=None):
        """
        Args:
            platform: The machine's platform, which runs the carried CLI
                and names the daemons' addresses.
            ask: ``ask(address, request)`` returns the EasyTier daemon's
                answer; None asks over the real socket.
            sleep: Waits a number of seconds; None uses ``time.sleep``.
        """
        self._platform = platform
        self._ask = ask if ask is not None else ask_easytier_daemon
        self._sleep = sleep if sleep is not None else time.sleep

    @staticmethod
    def key(material: dict) -> str:
        """The membership a NetBird object belongs to.

        Args:
            material: The hub's overlay object.

        Returns:
            ``netbird:<management>``.
        """
        return "netbird:" + netbird_management_key(material.get("management_url", ""))

    @staticmethod
    def network(material: dict) -> str:
        """The network a NetBird object names, in the words a row shows.

        Args:
            material: The hub's overlay object.

        Returns:
            The management server's host.
        """
        key = netbird_management_key(material.get("management_url", ""))
        return urllib.parse.urlsplit(key).hostname or ""

    @staticmethod
    def hub_network(network: str) -> str:
        """The network the hub's address is looked for in.

        Args:
            network: The prefix of the network this machine is on, empty
                when not known.

        Returns:
            ``network``, else NetBird's own prefix.
        """
        return network or NETBIRD_NETWORK

    @staticmethod
    def hub_name(material: dict) -> str:
        """The hub's name on the network, for a hub no address names there.

        Args:
            material: The hub's overlay object.

        Returns:
            NetBird's name for the hub, empty for none.
        """
        return str(material.get("fqdn", "") or "")

    def status(self, material: dict) -> dict:
        """Where this machine stands on the network the object names.

        Args:
            material: The hub's overlay object.

        Returns:
            ``{"is_on", "is_other_network", "address", "network",
            "is_hub_seen", "peers"}``; the hub is seen when its peer is
            ``Connected``, and ``peers`` are the connected peers by
            address, sorted. None when the CLI times out or fails while a
            daemon answers.

        Raises:
            OverlayControlError: ``bundle_missing``, or
                ``overlay_daemon_down`` when no daemon answers.
        """
        try:
            result = self._run_netbird(
                ["status", "--json"], CLIENT_OVERLAY_STATUS_TIMEOUT_S
            )
        except subprocess.TimeoutExpired:
            return None
        except (OSError, subprocess.SubprocessError) as error:
            if isinstance(error, OverlayControlError):
                raise
            raise OverlayControlError(
                "overlay_daemon_down", {"detail": str(error)[:200]}
            )
        if _is_daemon_down(result):
            raise OverlayControlError("overlay_daemon_down")
        if result.returncode != 0:
            return None
        try:
            status = json.loads(result.stdout or "")
        except ValueError:
            status = None
        if not isinstance(status, dict):
            return {
                "is_on": False,
                "is_other_network": False,
                "address": "",
                "network": "",
                "is_hub_seen": False,
                "peers": [],
            }
        management = status.get("management")
        management = management if isinstance(management, dict) else {}
        is_connected = bool(management.get("connected"))
        daemon_status = status.get("daemonStatus")
        if daemon_status is not None:
            is_connected = is_connected and daemon_status == "Connected"
        is_same = netbird_management_key(
            str(management.get("url", "") or "")
        ) == netbird_management_key(material.get("management_url", ""))
        is_on = is_connected and is_same
        return {
            "is_on": is_on,
            "is_other_network": is_connected and not is_same,
            "address": _address(status.get("netbirdIp")) if is_on else "",
            "network": NETBIRD_NETWORK if is_on else "",
            "is_hub_seen": is_on and self._sees(status, material),
            "peers": _connected_peers(status) if is_on else [],
        }

    def join(
        self, material: dict, hostname: str, *, is_routes_accepted: bool = True
    ) -> None:
        """Bring the daemon up on the network the setup key names.

        Args:
            material: The hub's overlay object.
            hostname: Unused; NetBird names the peer itself.
            is_routes_accepted: Unused; the routes follow at
                :meth:`apply_routes`.

        Raises:
            OverlayControlError: ``overlay_other_network`` while the daemon
                is connected to another management server, which is left
                alone; ``overlay_join_failed`` with NetBird's words;
                ``overlay_daemon_down`` when its service does not start.
        """
        self._service("netbird_on")
        if self._started_status(material)["is_other_network"]:
            raise OverlayControlError(
                "overlay_other_network", {"network": self.network(material)}
            )
        result = self._netbird(
            [
                "up",
                "--setup-key",
                material["setup_key"],
                "--management-url",
                netbird_management_key(material.get("management_url", "")),
                "--disable-dns",
                "--interface-name",
                CLIENT_NETBIRD_INTERFACE_NAMES.get(self._platform.os_name, "wt0"),
                "--wireguard-port",
                str(CLIENT_NETBIRD_WIREGUARD_PORT),
            ],
            CLIENT_OVERLAY_JOIN_TIMEOUT_S,
        )
        if result.returncode != 0:
            raise OverlayControlError(
                "overlay_join_failed", {"detail": _detail(result)}
            )

    def apply_routes(
        self, material: dict, *, hostname: str, is_accepted: bool, networks: list
    ) -> None:
        """Select the routes the switch allows, and deselect the rest.

        While the switch is off no route is selected. While it is on every
        route is selected but a default route and a route overlapping one of
        this machine's networks; a route named by domains is selected.

        Args:
            material: The hub's overlay object.
            hostname: Unused.
            is_accepted: The routes switch.
            networks: This machine's networks.

        Raises:
            OverlayControlError: ``overlay_routes_failed`` with NetBird's
                words, ``bundle_missing`` or ``overlay_daemon_down``.
        """
        result = self._netbird(["networks", "list"], CLIENT_OVERLAY_STATUS_TIMEOUT_S)
        if result.returncode != 0:
            raise OverlayControlError(
                "overlay_routes_failed", {"detail": _detail(result)}
            )
        routes = parse_networks(result.stdout)
        if is_accepted:
            wanted = [
                route["id"]
                for route in routes
                if not route["network"] or is_route_taken(route["network"], networks)
            ]
        else:
            wanted = []
        if all((route["id"] in wanted) == route["is_selected"] for route in routes):
            return
        words = ["select", *wanted] if wanted else ["deselect", "all"]
        result = self._netbird(["networks", *words], CLIENT_OVERLAY_STATUS_TIMEOUT_S)
        if result.returncode != 0:
            raise OverlayControlError(
                "overlay_routes_failed", {"detail": _detail(result)}
            )

    def leave(self, material: dict) -> None:
        """Bring the daemon down, then have its service stopped.

        A daemon that does not answer is already down.

        Args:
            material: The hub's overlay object.

        Raises:
            OverlayControlError: ``overlay_leave_failed`` with NetBird's
                words; the EasyTier daemon's refusal of the stop.
        """
        try:
            result = self._netbird(["down"], CLIENT_OVERLAY_JOIN_TIMEOUT_S)
        except OverlayControlError as error:
            if error.code != "overlay_daemon_down":
                raise
        else:
            if result.returncode != 0 and not _is_daemon_down(result):
                raise OverlayControlError(
                    "overlay_leave_failed", {"detail": _detail(result)}
                )
        self._service("netbird_off")

    def _started_status(self, material: dict) -> dict:
        """The status once the daemon just started answers.

        Raises:
            OverlayControlError: ``overlay_daemon_down`` when it does not
                answer within its wait.
        """
        waited = 0.0
        while True:
            try:
                status = self.status(material)
            except OverlayControlError as error:
                if (
                    error.code != "overlay_daemon_down"
                    or waited >= CLIENT_NETBIRD_START_WAIT_S
                ):
                    raise
            else:
                if status is not None:
                    return status
                if waited >= CLIENT_NETBIRD_START_WAIT_S:
                    raise OverlayControlError("overlay_daemon_down")
            self._sleep(CLIENT_NETBIRD_START_POLL_S)
            waited += CLIENT_NETBIRD_START_POLL_S

    def _service(self, verb: str) -> None:
        """Ask the EasyTier daemon to start or stop the NetBird service.

        Raises:
            OverlayControlError: Its refusal, or ``overlay_daemon_down``
                when it does not answer.
        """
        try:
            answer = self._ask(self._platform.easytier_daemon_address(), {"verb": verb})
        except (OSError, ValueError) as error:
            raise OverlayControlError(
                "overlay_daemon_down", {"detail": str(error)[:200]}
            )
        code = answer.get("code")
        if isinstance(code, str) and code:
            params = answer.get("params")
            raise OverlayControlError(code, params if isinstance(params, dict) else {})

    def _netbird(self, args: list, timeout_s: float):
        """Run the carried ``netbird`` as this person, against the client's daemon.

        Raises:
            OverlayControlError: ``bundle_missing``, or
                ``overlay_daemon_down`` when it cannot run or times out.
        """
        try:
            return self._run_netbird(args, timeout_s)
        except (OSError, subprocess.SubprocessError) as error:
            if isinstance(error, OverlayControlError):
                raise
            raise OverlayControlError(
                "overlay_daemon_down", {"detail": str(error)[:200]}
            )

    def _run_netbird(self, args: list, timeout_s: float):
        """Run the carried ``netbird`` as this person, against the client's daemon.

        Raises:
            OverlayControlError: ``bundle_missing``.
            OSError: When it cannot start.
            subprocess.SubprocessError: When it times out.
        """
        address = ["--daemon-addr", self._platform.netbird_daemon_address()]
        return self._platform.run_overlay("netbird", list(args) + address, timeout_s)

    def _sees(self, status: dict, material: dict) -> bool:
        """Whether the hub is among the connected peers, by its address or name."""
        fqdn = str(material.get("fqdn", "") or "").rstrip(".")
        address = _address(material.get("hub_address", ""))
        for peer in _peer_details(status):
            if peer.get("status") != "Connected":
                continue
            if address and _address(peer.get("netbirdIp")) == address:
                return True
            if fqdn and str(peer.get("fqdn", "")).rstrip(".") == fqdn:
                return True
        return False
