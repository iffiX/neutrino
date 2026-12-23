"""Tailscale's driver: the client's tailscaled, reached through the EasyTier
daemon.

Besides joining, leaving and asking where this machine stands, the driver
says what a Tailscale overlay object means for the virtual network line: the
membership it belongs to, the tailnet it names, and where the hub is on it.

tailscaled takes its prefs from root alone, so every step is a request to
the client's EasyTier daemon, which runs as root. A join hands it the key
the hub's link carried; when the daemon holds no node of the tailnet and
there is no key, or Tailscale refuses a link's key, the hub is asked for a
new one with ``overlay_key``.

The routes switch reaches tailscaled as ``--accept-routes``; while it is on,
this machine's networks that a peer's route overlaps stay on this machine's
own routes. On Windows and macOS a join takes no route, and the routes come
once no peer's route overlaps a network this machine is known to hold.
"""

import ipaddress
import socket

from neutrino_client.control.easytier_socket import ask_easytier_daemon
from neutrino_client.core.subnet_routes import is_default_route, overlapped_networks
from neutrino_client.exceptions import OverlayControlError
from neutrino_client.platforms import win32
from neutrino_client.tailscale.constants import (
    CLIENT_TAILSCALE_UP_TIMEOUT_S,
    TAILSCALE_BACKEND_RUNNING,
    TAILSCALE_IPV6_NETWORK,
    TAILSCALE_NETWORK,
    TAILSCALE_PROVIDER,
)

# How long the daemon may take over a join: starting the service, waiting
# for it, and ``tailscale up``.
TAILSCALE_JOIN_REQUEST_S = CLIENT_TAILSCALE_UP_TIMEOUT_S + 45.0


def _is_late(error) -> bool:
    """Whether a request to the EasyTier daemon found it there but got no answer in time."""
    return isinstance(error, (TimeoutError, socket.timeout)) or (
        getattr(error, "winerror", None) == win32.ERROR_PIPE_BUSY
    )


def _address(value) -> str:
    """An address without its prefix length."""
    return str(value or "").split("/", 1)[0]


class OverlayTailscaleDriver:
    """The client's tailscaled, through the EasyTier daemon."""

    provider = TAILSCALE_PROVIDER
    # The memberships hand a join a way to ask the hub for a key.
    is_key_asked = True

    def __init__(self, *, platform, ask=None):
        """
        Args:
            platform: The machine's platform, which names the EasyTier
                daemon's address.
            ask: ``ask(address, request, timeout_s=)`` returns the EasyTier
                daemon's answer; None asks over the real socket.
        """
        self._platform = platform
        self._ask = ask if ask is not None else ask_easytier_daemon
        # The routes switch and the networks kept local, as last applied.
        self._applied_routes = None

    @staticmethod
    def key(material: dict) -> str:
        """The membership a Tailscale object belongs to.

        Args:
            material: The hub's overlay object.

        Returns:
            ``tailscale:<tailnet>``.
        """
        return "tailscale:" + str(material.get("tailnet", "") or "")

    @staticmethod
    def network(material: dict) -> str:
        """The tailnet a Tailscale object names, in the words a row shows.

        Args:
            material: The hub's overlay object.

        Returns:
            Its MagicDNS suffix.
        """
        return str(material.get("tailnet", "") or "")

    @staticmethod
    def hub_network(network: str) -> str:
        """The network the hub's address is looked for in.

        Args:
            network: Unused; a tailnet's addresses are all in one range.

        Returns:
            Tailscale's range.
        """
        return TAILSCALE_NETWORK

    @staticmethod
    def hub_name(material: dict) -> str:
        """The hub's MagicDNS name, for a hub no address names there.

        Args:
            material: The hub's overlay object.

        Returns:
            The name, empty for none.
        """
        return str(material.get("fqdn", "") or "")

    @staticmethod
    def is_held_here(material: dict, networks: list) -> bool:
        """Whether this machine is on a tailnet already.

        Tailscale gives each machine one address with a full-length prefix,
        so no network of this machine holds the hub's address; any such
        address in Tailscale's range is a tailscaled the client did not
        start, and one tailscaled per machine takes the device and the
        firewall rules a second one would need.

        Args:
            material: The hub's overlay object.
            networks: This machine's networks, as its own addresses and
                their prefixes give them.

        Returns:
            True when one of them is a /32 or a /128 in Tailscale's range,
            or holds the hub's address.
        """
        ranges = [
            ipaddress.ip_network(TAILSCALE_NETWORK),
            ipaddress.ip_network(TAILSCALE_IPV6_NETWORK),
        ]
        hub = _address(material.get("hub_address", ""))
        for text in networks:
            try:
                network = ipaddress.ip_network(str(text), strict=False)
            except ValueError:
                continue
            if network.prefixlen == network.max_prefixlen and any(
                network.version == tailnet.version and network.subnet_of(tailnet)
                for tailnet in ranges
            ):
                return True
            try:
                if hub and ipaddress.ip_address(hub) in network:
                    return True
            except ValueError:
                continue
        return False

    def status(self, material: dict) -> dict:
        """Where this machine stands on the tailnet the object names.

        Args:
            material: The hub's overlay object.

        Returns:
            ``{"is_on", "is_other_network", "address", "network",
            "is_hub_seen", "peers"}``; the hub is seen when its peer is
            online, and ``peers`` are the online peers by address, sorted.
            None when the EasyTier daemon gives no answer in time.

        Raises:
            OverlayControlError: ``overlay_daemon_down`` when the daemon
                does not answer.
        """
        try:
            answer = self._ask(
                self._platform.easytier_daemon_address(), {"verb": "tailscale_status"}
            )
        except (OSError, ValueError) as error:
            if _is_late(error):
                return None
            raise OverlayControlError(
                "overlay_daemon_down", {"detail": str(error)[:200]}
            )
        found = answer.get("tailscale") if isinstance(answer, dict) else None
        if not isinstance(found, dict):
            raise OverlayControlError("overlay_daemon_down")
        is_running = found.get("backend_state") == TAILSCALE_BACKEND_RUNNING
        is_same = found.get("tailnet") == self.network(material)
        is_on = is_running and is_same and bool(found.get("address"))
        peers = [
            peer
            for peer in found.get("peers") or []
            if isinstance(peer, dict) and peer.get("is_online")
        ]
        hub = _address(material.get("hub_address", ""))
        fqdn = self.hub_name(material)
        return {
            "is_on": is_on,
            "is_other_network": is_running and not is_same,
            "address": str(found.get("address", "")) if is_on else "",
            "network": TAILSCALE_NETWORK if is_on else "",
            "is_hub_seen": is_on
            and any(
                (hub and peer.get("address") == hub)
                or (fqdn and peer.get("fqdn") == fqdn)
                for peer in peers
            ),
            "peers": (
                sorted(str(peer.get("address") or peer.get("fqdn")) for peer in peers)
                if is_on
                else []
            ),
        }

    def join(
        self,
        material: dict,
        hostname: str,
        *,
        is_routes_accepted: bool = True,
        ask_key=None,
    ) -> None:
        """Bring the client's tailscaled up on the hub's tailnet.

        Args:
            material: The hub's overlay object.
            hostname: What this machine is called on the tailnet.
            is_routes_accepted: Whether the tailnet's subnet routes are
                accepted, at the join on Linux alone.
            ask_key: ``ask_key()`` returns a key the hub made for this
                client; None asks nobody.

        Raises:
            OverlayControlError: ``overlay_join_failed`` with Tailscale's
                words, the hub's refusal of a key, or ``overlay_daemon_down``.
        """
        key = str(material.get("auth_key", "") or "")
        is_asked = False
        self._applied_routes = None
        while True:
            answer = self._request(
                {
                    "verb": "tailscale_on",
                    "tailnet": self.network(material),
                    "hostname": hostname,
                    "auth_key": key,
                    "is_routes_accepted": is_routes_accepted
                    and self._platform.os_name == "linux",
                },
                timeout_s=TAILSCALE_JOIN_REQUEST_S,
            )
            code = answer.get("code")
            if not code:
                return
            if code in ("overlay_key_needed", "overlay_key_refused") and (
                not is_asked and ask_key is not None
            ):
                key = ask_key()
                is_asked = True
                continue
            params = answer.get("params")
            if code == "overlay_key_needed":
                raise OverlayControlError(
                    "overlay_key_failed", {"provider": "tailscale"}
                )
            raise OverlayControlError(code, params if isinstance(params, dict) else {})

    def apply_routes(
        self, material: dict, *, hostname: str, is_accepted: bool, networks: list
    ) -> None:
        """Have tailscaled take the tailnet's routes as the switch says.

        While the switch is on, each of this machine's networks a peer's
        route overlaps stays on this machine's own routes on Linux; on
        Windows and macOS any such overlap takes no route at all until it
        ends, and so do networks or peers not read yet. Nothing is asked while the switch and those networks are as
        last applied.

        Args:
            material: The hub's overlay object.
            hostname: Unused.
            is_accepted: The routes switch.
            networks: This machine's networks.

        Raises:
            OverlayControlError: The EasyTier daemon's refusal, or
                ``overlay_daemon_down``.
        """
        kept = []
        is_known = bool(networks)
        if is_accepted:
            found = self._request({"verb": "tailscale_status"}).get("tailscale")
            routes = found.get("routes") if isinstance(found, dict) else None
            is_known = is_known and isinstance(found, dict) and bool(found.get("peers"))
            for route in routes or []:
                if is_default_route(route):
                    continue
                for network in overlapped_networks(route, networks):
                    if network not in kept:
                        kept.append(network)
        if (kept or not is_known) and self._platform.os_name != "linux":
            is_accepted, kept = False, []
        wanted = (self.network(material), is_accepted, sorted(kept))
        if wanted == self._applied_routes:
            return
        answer = self._request(
            {
                "verb": "tailscale_routes",
                "is_routes_accepted": is_accepted,
                "local_networks": sorted(kept),
            }
        )
        code = answer.get("code")
        if code:
            params = answer.get("params")
            raise OverlayControlError(code, params if isinstance(params, dict) else {})
        self._applied_routes = wanted

    def leave(self, material: dict) -> None:
        """Bring the daemon down, keeping its node, and stop its service.

        Args:
            material: The hub's overlay object.

        Raises:
            OverlayControlError: The EasyTier daemon's refusal.
        """
        self._applied_routes = None
        answer = self._request({"verb": "tailscale_off"})
        code = answer.get("code")
        if code:
            params = answer.get("params")
            raise OverlayControlError(code, params if isinstance(params, dict) else {})

    def _request(self, request: dict, timeout_s: float = 0) -> dict:
        """One request to the EasyTier daemon.

        Raises:
            OverlayControlError: ``overlay_daemon_down`` when it does not
                answer.
        """
        keywords = {"timeout_s": timeout_s} if timeout_s else {}
        try:
            answer = self._ask(
                self._platform.easytier_daemon_address(), request, **keywords
            )
        except (OSError, ValueError) as error:
            raise OverlayControlError(
                "overlay_daemon_down", {"detail": str(error)[:200]}
            )
        return answer if isinstance(answer, dict) else {}
