"""NetBird's driver: the client's NetBird daemon, reached through the client
daemon.

Besides joining, leaving and asking where this machine stands, the driver
names what a NetBird overlay object means for the virtual network line: the
membership it belongs to, the network it names, and where the hub is on it.

Every ``netbird`` command runs as root in the client daemon, against the
client's own NetBird daemon, so the hub's NetBird or a person's own on the
same machine is never touched. The setup key reaches the client daemon in
the request's body. The service runs only while NetBird is in use: a join
starts it and a leave stops it.

The subnet routes the network offers are NetBird's networks: the client
daemon selects every one the routes switch allows or none.
"""

import urllib.parse

from neutrino_client.constants import (
    CLIENT_OVERLAY_JOIN_TIMEOUT_S,
    CLIENT_OVERLAY_STATUS_TIMEOUT_S,
)
from neutrino_client.control.daemon_socket import ask_as_holder, is_answer_late
from neutrino_client.exceptions import OverlayControlError
from neutrino_client.netbird.constants import (
    CLIENT_NETBIRD_START_WAIT_S,
    NETBIRD_NETWORK,
    NETBIRD_PROVIDER,
)
from neutrino_client.netbird.service import netbird_management_key

# How long the client daemon may take over a join or a leave: starting the
# service, waiting for it, and ``netbird up``.
NETBIRD_JOIN_REQUEST_S = (
    CLIENT_OVERLAY_JOIN_TIMEOUT_S + CLIENT_NETBIRD_START_WAIT_S + 25
)
# How long it may take over the routes: listing them and selecting them.
NETBIRD_ROUTES_REQUEST_S = 2 * CLIENT_OVERLAY_STATUS_TIMEOUT_S + 5


def _address(value) -> str:
    """An address without its prefix length."""
    return str(value or "").split("/", 1)[0]


def _raise_refusal(answer: dict) -> None:
    """Raise the client daemon's refusal, when its answer is one.

    Raises:
        OverlayControlError: The refusal's code and params.
    """
    code = answer.get("code")
    if isinstance(code, str) and code:
        params = answer.get("params")
        raise OverlayControlError(code, params if isinstance(params, dict) else {})


class OverlayNetbirdDriver:
    """The client's NetBird daemon, through the client daemon."""

    provider = NETBIRD_PROVIDER

    def __init__(self, *, platform, ask=None):
        """
        Args:
            platform: The machine's platform, which names the client
                daemon's address.
            ask: ``ask(address, request, timeout_s=)`` returns the client
                daemon's answer; None asks over the real socket.
        """
        self._platform = platform
        self._ask = ask if ask is not None else ask_as_holder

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
            connected, and ``peers`` are the connected peers by address,
            sorted. None when the client daemon or NetBird's CLI gives no
            answer in time.

        Raises:
            OverlayControlError: ``bundle_missing``, or
                ``overlay_daemon_down`` when no daemon answers.
        """
        try:
            answer = self._ask(
                self._platform.client_daemon_address(), {"verb": "netbird_status"}
            )
        except (OSError, ValueError) as error:
            if is_answer_late(error):
                return None
            raise OverlayControlError(
                "overlay_daemon_down", {"detail": str(error)[:200]}
            )
        _raise_refusal(answer)
        found = answer.get("netbird")
        if not isinstance(found, dict):
            raise OverlayControlError("overlay_daemon_down")
        if not found.get("is_read"):
            return None
        is_connected = bool(found.get("is_connected"))
        is_same = netbird_management_key(
            str(found.get("management_url", "") or "")
        ) == netbird_management_key(material.get("management_url", ""))
        is_on = is_connected and is_same
        peers = [
            peer
            for peer in found.get("peers") or []
            if isinstance(peer, dict) and peer.get("is_connected")
        ]
        return {
            "is_on": is_on,
            "is_other_network": is_connected and not is_same,
            "address": str(found.get("address", "") or "") if is_on else "",
            "network": NETBIRD_NETWORK if is_on else "",
            "is_hub_seen": is_on and self._sees(peers, material),
            "peers": (
                sorted(
                    {
                        str(peer.get("address") or peer.get("fqdn") or "")
                        for peer in peers
                    }
                )
                if is_on
                else []
            ),
        }

    def join(
        self, material: dict, hostname: str, *, is_routes_accepted: bool = True
    ) -> None:
        """Have the client daemon bring NetBird up on the network the setup key names.

        Args:
            material: The hub's overlay object.
            hostname: Unused; NetBird names the peer itself.
            is_routes_accepted: Unused; the routes follow at
                :meth:`apply_routes`.

        Raises:
            OverlayControlError: ``overlay_other_network`` while the daemon
                is connected to another management server, which is left
                alone; ``overlay_join_failed`` with NetBird's words;
                ``overlay_daemon_down`` when its service does not start or
                the client daemon does not answer.
        """
        answer = self._request(
            {
                "verb": "netbird_on",
                "management_url": netbird_management_key(
                    material.get("management_url", "")
                ),
                "setup_key": material["setup_key"],
            },
            timeout_s=NETBIRD_JOIN_REQUEST_S,
        )
        if answer.get("code") == "overlay_other_network":
            raise OverlayControlError(
                "overlay_other_network", {"network": self.network(material)}
            )
        _raise_refusal(answer)

    def apply_routes(
        self, material: dict, *, hostname: str, is_accepted: bool, networks: list
    ) -> "dict | None":
        """Have the client daemon select the routes the switch allows, all or none.

        While the switch is off no route is selected. While it is on every
        route is selected unless one overlaps one of this machine's
        networks; then none is.

        Args:
            material: The hub's overlay object.
            hostname: Unused.
            is_accepted: The routes switch.
            networks: This machine's networks.

        Returns:
            ``{"state", "accepted", "overlaps"}`` while the switch is on,
            each overlap ``{"route", "network"}``; None while it is off.

        Raises:
            OverlayControlError: ``overlay_routes_failed`` with NetBird's
                words, ``bundle_missing`` or ``overlay_daemon_down``.
        """
        answer = self._request(
            {
                "verb": "netbird_routes",
                "is_routes_accepted": bool(is_accepted),
                "local_networks": list(networks),
            },
            timeout_s=NETBIRD_ROUTES_REQUEST_S,
        )
        _raise_refusal(answer)
        choice = answer.get("routes")
        return choice if isinstance(choice, dict) else None

    def leave(self, material: dict) -> None:
        """Have the client daemon bring NetBird down and stop its service.

        Args:
            material: The hub's overlay object.

        Raises:
            OverlayControlError: ``overlay_leave_failed`` with NetBird's
                words, or ``overlay_daemon_down``.
        """
        _raise_refusal(
            self._request({"verb": "netbird_off"}, timeout_s=NETBIRD_JOIN_REQUEST_S)
        )

    def _request(self, request: dict, timeout_s: float = 0) -> dict:
        """One request to the client daemon.

        Raises:
            OverlayControlError: ``overlay_daemon_down`` when it does not
                answer.
        """
        keywords = {"timeout_s": timeout_s} if timeout_s else {}
        try:
            answer = self._ask(
                self._platform.client_daemon_address(), request, **keywords
            )
        except (OSError, ValueError) as error:
            raise OverlayControlError(
                "overlay_daemon_down", {"detail": str(error)[:200]}
            )
        return answer if isinstance(answer, dict) else {}

    def _sees(self, peers: list, material: dict) -> bool:
        """Whether the hub is among the connected peers, by its address or name."""
        fqdn = str(material.get("fqdn", "") or "").rstrip(".")
        address = _address(material.get("hub_address", ""))
        for peer in peers:
            if address and _address(peer.get("address")) == address:
                return True
            if fqdn and str(peer.get("fqdn", "")).rstrip(".") == fqdn:
                return True
        return False
