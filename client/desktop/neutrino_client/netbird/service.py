"""The client's NetBird daemon, driven as root by the client daemon.

The daemon's service runs only while NetBird is in use: ``netbird_on``
keeps the file ``netbird_in_use``, starts the service and brings the daemon
up on the management server the hub names; ``netbird_off`` brings it down,
stops the service and removes the file. ``netbird_status`` reads where it
stands, and ``netbird_routes`` selects the subnet routes the routes switch
allows, all or none. Every ``netbird`` command runs as root and names the client's own
daemon address, which only root reaches on Linux and macOS.

A setup key reaches ``netbird up`` in a file only root reads, deleted after
the command; it never stands in a command line or in a log.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import json
import os
import re
import subprocess
import time
import urllib.parse

from neutrino_client import bundled
from neutrino_client.constants import (
    CLIENT_OVERLAY_JOIN_TIMEOUT_S,
    CLIENT_OVERLAY_STATUS_TIMEOUT_S,
)
from neutrino_client.core import files
from neutrino_client.core.subnet_routes import choose_routes, route_text
from neutrino_client.netbird.constants import (
    CLIENT_NETBIRD_IN_USE_FILE_NAME,
    CLIENT_NETBIRD_INTERFACE_NAMES,
    CLIENT_NETBIRD_KEY_FILE_NAME,
    CLIENT_NETBIRD_START_POLL_S,
    CLIENT_NETBIRD_START_WAIT_S,
    CLIENT_NETBIRD_WIREGUARD_PORT,
    NETBIRD_DAEMON_DOWN_MARKS,
    NETBIRD_DEFAULT_MANAGEMENT_URL,
    NETBIRD_NETWORK,
)

# The schemes a management server's address may use.
NETBIRD_MANAGEMENT_SCHEMES = ("https", "http")
# What a setup key may be: one word of the characters a key or a token uses.
NETBIRD_SETUP_KEY_PATTERN = re.compile(r"[A-Za-z0-9._~+/=-]{1,512}")
# What stands in for the setup key in any words passed on.
NETBIRD_KEY_MASK = "***"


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


def is_management_url(url) -> bool:
    """Whether a management server's address is one ``netbird up`` may be given.

    Args:
        url: The address, as ``https://api.netbird.io:443``.

    Returns:
        True for ``http`` or ``https``, a host, and a port in 1..65535 when
        one is named, with no path, query, login or whitespace.
    """
    if not isinstance(url, str) or not url:
        return False
    if any(character.isspace() or character in "\"'\\" for character in url):
        return False
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme in NETBIRD_MANAGEMENT_SCHEMES
        and bool(parts.hostname)
        and (port is None or 0 < port < 65536)
        and parts.path in ("", "/")
        and not parts.query
        and not parts.fragment
        and parts.username is None
    )


def parse_networks(text: str) -> list:
    """``netbird networks list`` as the daemon reads it.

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


def parse_status(text: str) -> dict:
    """``netbird status --json`` as the driver reads it.

    Args:
        text: What the command printed.

    Returns:
        ``{"is_read": True, "management_url", "is_connected", "address",
        "peers"}``, each peer ``{"address", "fqdn", "is_connected"}``; text
        that is not the status reads as not connected.
    """
    try:
        status = json.loads(text or "")
    except ValueError:
        status = None
    if not isinstance(status, dict):
        status = {}
    management = status.get("management")
    management = management if isinstance(management, dict) else {}
    is_connected = bool(management.get("connected"))
    daemon_status = status.get("daemonStatus")
    if daemon_status is not None:
        is_connected = is_connected and daemon_status == "Connected"
    peers = status.get("peers")
    details = peers.get("details") if isinstance(peers, dict) else None
    return {
        "is_read": True,
        "management_url": str(management.get("url", "") or ""),
        "is_connected": is_connected,
        "address": _address(status.get("netbirdIp")),
        "peers": [
            {
                "address": _address(peer.get("netbirdIp")),
                "fqdn": str(peer.get("fqdn", "") or ""),
                "is_connected": peer.get("status") == "Connected",
            }
            for peer in details or []
            if isinstance(peer, dict)
        ],
    }


def _address(value) -> str:
    """An address without its prefix length."""
    return str(value or "").split("/", 1)[0]


def _refusal(code: str, params: "dict | None" = None) -> dict:
    return {"code": code, "params": dict(params or {})}


def _words(result) -> str:
    """A finished CLI's last words."""
    return (result.stderr or result.stdout or "").strip()[-200:]


def _is_daemon_down(result) -> bool:
    """Whether a finished CLI found no daemon answering."""
    words = (result.stdout or "") + (result.stderr or "")
    return any(mark in words.lower() for mark in NETBIRD_DAEMON_DOWN_MARKS)


class ClientNetbirdRoot:
    """The client's NetBird daemon, as root: its service, its login and its routes."""

    def __init__(self, *, platform, state_dir: str, log=print, run=None, sleep=None):
        """
        Args:
            platform: The machine's platform: it starts and stops the
                service and names the daemon's address and the interface.
            state_dir: The client daemon's root-owned directory, where the
                in-use file and the key file live.
            log: Callable used for progress messages; it never sees a key.
            run: ``run(words, timeout_s)`` returns a completed process, and
                raises ``subprocess.TimeoutExpired`` for a command that ran
                out its time; None runs the carried ``netbird``.
            sleep: Waits a number of seconds; None uses ``time.sleep``.
        """
        self._platform = platform
        self._in_use_path = os.path.join(state_dir, CLIENT_NETBIRD_IN_USE_FILE_NAME)
        self._key_path = os.path.join(state_dir, CLIENT_NETBIRD_KEY_FILE_NAME)
        self._log = log
        self._run = run if run is not None else self._run_cli
        self._sleep = sleep if sleep is not None else time.sleep

    @property
    def is_in_use(self) -> bool:
        """Whether NetBird is in use, as the in-use file says."""
        return os.path.exists(self._in_use_path)

    def restore(self) -> None:
        """At the daemon's start: the service running exactly while in use.

        Raises:
            OSError: When a start fails.
        """
        self._platform.switch_netbird_service(self.is_in_use)

    def on(self, request: dict) -> "dict | None":
        """Bring the client's NetBird daemon up on a management server.

        Args:
            request: ``{management_url, setup_key}``.

        Returns:
            None once ``netbird up`` returned; else a refusal:
            ``overlay_request_invalid``, ``overlay_other_network`` while the
            daemon is connected to another management server, which is left
            alone, ``overlay_join_failed {detail}``, and
            ``overlay_daemon_down`` when the daemon does not answer.

        Raises:
            OSError: When the service cannot be started or a file written.
        """
        url = request.get("management_url")
        key = request.get("setup_key")
        if not is_management_url(url):
            return _refusal("overlay_request_invalid")
        if not isinstance(key, str) or not NETBIRD_SETUP_KEY_PATTERN.fullmatch(key):
            return _refusal("overlay_request_invalid")
        url = netbird_management_key(url)
        files.write_text(self._in_use_path, "", mode=0o600)
        self._log("NetBird in use")
        self._platform.switch_netbird_service(True)
        status = self._started_status()
        if status is None:
            return _refusal("overlay_daemon_down")
        if status["is_connected"] and (
            netbird_management_key(status["management_url"]) != url
        ):
            return _refusal("overlay_other_network")
        files.write_text(self._key_path, key, mode=0o600)
        words = [
            "up",
            f"--setup-key-file={self._key_path}",
            f"--management-url={url}",
            "--disable-dns",
            "--interface-name",
            CLIENT_NETBIRD_INTERFACE_NAMES.get(self._platform.os_name, "wt0"),
            "--wireguard-port",
            str(CLIENT_NETBIRD_WIREGUARD_PORT),
        ]
        try:
            result = self._run(words, CLIENT_OVERLAY_JOIN_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return _refusal("overlay_join_failed", {"detail": "netbird up timed out"})
        finally:
            files.remove_file(self._key_path)
        if result.returncode != 0:
            detail = _words(result).replace(key, NETBIRD_KEY_MASK)
            return _refusal("overlay_join_failed", {"detail": detail})
        self._log("NetBird up")
        return None

    def off(self, _request: dict) -> "dict | None":
        """Bring the daemon down, stop its service and remove the in-use file.

        A daemon that does not answer is already down.

        Returns:
            None once stopped; ``overlay_leave_failed {detail}`` when
            ``netbird down`` fails, the service left running.

        Raises:
            OSError: When the in-use file cannot be removed.
        """
        if self.is_in_use:
            try:
                result = self._run(["down"], CLIENT_OVERLAY_JOIN_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                return _refusal(
                    "overlay_leave_failed", {"detail": "netbird down timed out"}
                )
            if result.returncode != 0 and not _is_daemon_down(result):
                return _refusal("overlay_leave_failed", {"detail": _words(result)})
            os.unlink(self._in_use_path)
            self._log("NetBird not in use")
        self._platform.switch_netbird_service(False)
        return None

    def routes(self, request: dict) -> dict:
        """Select the subnet routes the switch allows, all or none.

        While the switch is off no route is selected. While it is on every
        route is selected, a route named by domains among them, unless one
        overlaps one of this machine's networks; then none is. An exit
        route, one broader than a /8 and one inside NetBird's own range are
        never selected. Nothing runs while the selection already matches.

        Args:
            request: ``{is_routes_accepted, local_networks}``: the switch,
                and this machine's networks.

        Returns:
            ``{"routes": {"state", "accepted", "overlaps"}}`` once selected,
            as :func:`neutrino_client.core.subnet_routes.choose_routes`
            gives them, ``{"routes": None}`` while the switch is off;
            ``overlay_routes_failed {detail}`` when a command fails, and
            ``overlay_daemon_down`` when the daemon does not answer.
        """
        is_accepted = request.get("is_routes_accepted") is not False
        networks = request.get("local_networks") or []
        try:
            listed = self._run(["networks", "list"], CLIENT_OVERLAY_STATUS_TIMEOUT_S)
            if _is_daemon_down(listed):
                return _refusal("overlay_daemon_down")
            if listed.returncode != 0:
                return _refusal("overlay_routes_failed", {"detail": _words(listed)})
            routes = parse_networks(listed.stdout)
            choice = choose_routes(
                [route["network"] for route in routes if route["network"]],
                networks,
                [NETBIRD_NETWORK],
            )
            is_taken = is_accepted and not choice["overlaps"]
            taken = set(choice["accepted"])
            wanted = [
                route["id"]
                for route in routes
                if is_taken
                and (not route["network"] or route_text(route["network"]) in taken)
            ]
            answer = {"routes": choice if is_accepted else None}
            if all((route["id"] in wanted) == route["is_selected"] for route in routes):
                return answer
            words = ["select", *wanted] if wanted else ["deselect", "all"]
            result = self._run(["networks", *words], CLIENT_OVERLAY_STATUS_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return _refusal("overlay_routes_failed", {"detail": "netbird timed out"})
        if result.returncode != 0:
            return _refusal("overlay_routes_failed", {"detail": _words(result)})
        self._log(f"NetBird routes selected: {len(wanted)} of {len(routes)}")
        return answer

    def status(self) -> dict:
        """Where the daemon stands.

        Returns:
            ``{"netbird": None}`` while no daemon answers, ``{"netbird":
            {"is_read": False}}`` when the command timed out or failed, else
            ``{"netbird": {is_read, management_url, is_connected, address,
            peers}}``.
        """
        return {"netbird": self._status()}

    def _status(self) -> "dict | None":
        try:
            result = self._run(["status", "--json"], CLIENT_OVERLAY_STATUS_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return {"is_read": False}
        if _is_daemon_down(result):
            return None
        if result.returncode != 0:
            return {"is_read": False}
        return parse_status(result.stdout or "")

    def _started_status(self) -> "dict | None":
        """The status once the daemon just started answers; None when it does not within its wait."""
        waited = 0.0
        while True:
            status = self._status()
            if status is not None and status["is_read"]:
                return status
            if waited >= CLIENT_NETBIRD_START_WAIT_S:
                return None
            self._sleep(CLIENT_NETBIRD_START_POLL_S)
            waited += CLIENT_NETBIRD_START_POLL_S

    def _run_cli(self, words: list, timeout_s: float):
        """Run the carried ``netbird`` as root against the client's daemon.

        Raises:
            subprocess.TimeoutExpired: When it ran out its time.
        """
        path = bundled.bundled_path("netbird")
        command = [
            path,
            *words,
            "--daemon-addr",
            self._platform.netbird_daemon_address(),
        ]
        try:
            return subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise
        except (OSError, subprocess.SubprocessError) as error:
            return subprocess.CompletedProcess(command, 1, "", str(error))
