"""NetBird's driver in the client: every step asked of the client daemon.

A scripted client daemon stands in for the socket. Pinned here: a join asks
``netbird_on`` with the management URL as one key and the setup key, and
nothing else; a leave asks ``netbird_off``; the routes switch asks
``netbird_routes`` with the switch and this machine's networks; the
platform the driver is given can run no command; a status reads on only
while the daemon is
connected to the object's management server, with the address, the hub
seen at its address or by its name, and the connected peers; a daemon on
another management server reads as another network, and a join it refuses
names the network; a status not read is None, and so is a client daemon
that answers late, while one that is gone is ``overlay_daemon_down``;
every refusal of the client daemon is raised with its code; two hubs on
one management URL are one network; the hub's host is its own address,
then an address of the binding inside NetBird's network, then its name.
"""

import pytest

from neutrino_client.core.overlay import overlay_hub_host, overlay_key
from neutrino_client.exceptions import OverlayControlError
from neutrino_client.netbird.driver import OverlayNetbirdDriver
from tests.core.test_overlay import NETBIRD

KEY = NETBIRD["setup_key"]
DAEMON_STATUS = {"networks": [], "console": None, "is_running": False}


def read(url="https://nb.example:443", is_connected=True, peers=()):
    """A ``netbird_status`` answer of a daemon that was read."""
    return {
        "netbird": {
            "is_read": True,
            "management_url": url,
            "is_connected": is_connected,
            "address": "100.64.0.7",
            "peers": list(peers),
        }
    }


class FakePlatform:
    os_name = "linux"

    def client_daemon_address(self) -> str:
        return "/run/neutrino/client/daemon.sock"


class FakeDaemon:
    """The client daemon's answer for each verb, and the requests it was sent."""

    def __init__(self, **answers):
        self.answers = answers
        self.requests = []
        self.timeouts = []

    def __call__(self, address, request, **keywords):
        assert address == "/run/neutrino/client/daemon.sock"
        self.requests.append(dict(request))
        self.timeouts.append(keywords.get("timeout_s"))
        found = self.answers.get(request["verb"], DAEMON_STATUS)
        if isinstance(found, Exception):
            raise found
        return found


def driver_over(daemon) -> OverlayNetbirdDriver:
    return OverlayNetbirdDriver(platform=FakePlatform(), ask=daemon)


def refusal_of(call) -> OverlayControlError:
    with pytest.raises(OverlayControlError) as raised:
        call()
    return raised.value


# --- what an object means ---


def test_the_hubs_address_is_its_own_then_a_url_inside_the_network_then_its_name():
    urls = ["https://192.168.10.1:8443", "https://100.88.92.30:8443"]
    netbird = dict(NETBIRD, hub_address="100.88.92.31")

    assert overlay_hub_host(netbird, urls) == "100.88.92.31"
    assert overlay_hub_host(NETBIRD, urls) == "100.88.92.30"
    assert overlay_hub_host(NETBIRD, urls[:1]) == "hub.nb.example"
    assert overlay_hub_host(dict(NETBIRD, fqdn=""), urls[:1]) == ""


def test_two_hubs_on_one_management_url_are_one_network():
    other = dict(NETBIRD, management_url="https://NB.example:443/", fqdn="o")

    assert overlay_key(NETBIRD) == overlay_key(other)


def test_an_object_names_its_management_server_and_the_hub():
    assert OverlayNetbirdDriver.key(NETBIRD) == "netbird:https://nb.example:443"
    assert OverlayNetbirdDriver.network(NETBIRD) == "nb.example"
    assert OverlayNetbirdDriver.hub_network("") == "100.64.0.0/10"
    assert OverlayNetbirdDriver.hub_network("100.88.0.0/16") == "100.88.0.0/16"
    assert OverlayNetbirdDriver.hub_name(NETBIRD) == "hub.nb.example"


# --- joining, leaving and the routes ---


def test_a_join_asks_the_daemon_with_the_url_and_the_key():
    daemon = FakeDaemon()

    driver_over(daemon).join(NETBIRD, "box")

    assert daemon.requests == [
        {
            "verb": "netbird_on",
            "management_url": "https://nb.example:443",
            "setup_key": KEY,
        }
    ]
    assert daemon.timeouts[0] > 60


def test_a_join_with_no_management_url_names_netbirds_own():
    daemon = FakeDaemon()

    driver_over(daemon).join(dict(NETBIRD, management_url=""), "box")

    assert daemon.requests[0]["management_url"] == "https://api.netbird.io:443"


def test_a_daemon_on_another_network_refuses_the_join_by_the_networks_name():
    daemon = FakeDaemon(netbird_on={"code": "overlay_other_network", "params": {}})

    refusal = refusal_of(lambda: driver_over(daemon).join(NETBIRD, "box"))

    assert refusal.code == "overlay_other_network"
    assert refusal.params == {"network": "nb.example"}


def test_a_leave_asks_the_daemon_to_bring_it_down():
    daemon = FakeDaemon()

    driver_over(daemon).leave(NETBIRD)

    assert daemon.requests == [{"verb": "netbird_off"}]


def test_the_routes_switch_and_this_machines_networks_reach_the_daemon():
    daemon = FakeDaemon()

    driver_over(daemon).apply_routes(
        NETBIRD, hostname="box", is_accepted=False, networks=["192.168.1.0/24"]
    )

    assert daemon.requests == [
        {
            "verb": "netbird_routes",
            "is_routes_accepted": False,
            "local_networks": ["192.168.1.0/24"],
        }
    ]


@pytest.mark.parametrize(
    "verb, code, call",
    [
        ("netbird_on", "overlay_join_failed", lambda d: d.join(NETBIRD, "box")),
        ("netbird_on", "client_not_holder", lambda d: d.join(NETBIRD, "box")),
        ("netbird_off", "overlay_leave_failed", lambda d: d.leave(NETBIRD)),
        (
            "netbird_routes",
            "overlay_routes_failed",
            lambda d: d.apply_routes(
                NETBIRD, hostname="box", is_accepted=True, networks=[]
            ),
        ),
        ("netbird_status", "bundle_missing", lambda d: d.status(NETBIRD)),
    ],
)
def test_a_refusal_of_the_daemon_is_raised_with_its_code(verb, code, call):
    answer = {"code": code, "params": {"detail": "its words"}}
    daemon = FakeDaemon(**{verb: answer})

    refusal = refusal_of(lambda: call(driver_over(daemon)))

    assert (refusal.code, refusal.params) == (code, {"detail": "its words"})


@pytest.mark.parametrize(
    "call",
    [
        lambda d: d.join(NETBIRD, "box"),
        lambda d: d.leave(NETBIRD),
        lambda d: d.apply_routes(NETBIRD, hostname="b", is_accepted=True, networks=[]),
    ],
)
def test_a_daemon_that_does_not_answer_a_step_is_daemon_down(call):
    gone = FileNotFoundError(2, "No such file or directory")
    daemon = FakeDaemon(netbird_on=gone, netbird_off=gone, netbird_routes=gone)

    assert refusal_of(lambda: call(driver_over(daemon))).code == "overlay_daemon_down"


# --- status ---


def test_a_connected_daemon_reads_on_with_its_address_and_the_hub_seen():
    peers = [{"address": "", "fqdn": "hub.nb.example", "is_connected": True}]
    daemon = FakeDaemon(netbird_status=read(peers=peers))

    status = driver_over(daemon).status(NETBIRD)

    assert status == {
        "is_on": True,
        "is_other_network": False,
        "address": "100.64.0.7",
        "network": "100.64.0.0/10",
        "is_hub_seen": True,
        "peers": ["hub.nb.example"],
    }
    assert daemon.requests == [{"verb": "netbird_status"}]


def test_a_daemon_on_another_management_server_reads_as_another_network():
    daemon = FakeDaemon(netbird_status=read(url="https://api.netbird.io:443"))

    status = driver_over(daemon).status(NETBIRD)

    assert (status["is_on"], status["is_other_network"]) == (False, True)
    assert (status["address"], status["network"], status["peers"]) == ("", "", [])


def test_a_daemon_that_is_not_connected_reads_off_and_names_no_peers():
    peers = [{"address": "100.88.92.30", "fqdn": "x", "is_connected": True}]
    daemon = FakeDaemon(netbird_status=read(is_connected=False, peers=peers))

    status = driver_over(daemon).status(NETBIRD)

    assert (status["is_on"], status["is_other_network"]) == (False, False)
    assert status["peers"] == []


def test_the_hub_is_seen_by_netbird_at_its_address_or_by_its_name():
    peers = [
        {"address": "100.88.92.30", "fqdn": "x.nb.example", "is_connected": True},
        {"address": "", "fqdn": "hub.nb.example", "is_connected": False},
    ]
    driver = driver_over(FakeDaemon(netbird_status=read(peers=peers)))

    assert driver.status(dict(NETBIRD, hub_address="100.88.92.30"))["is_hub_seen"]
    assert not driver.status(NETBIRD)["is_hub_seen"]


def test_the_peers_are_the_connected_ones_by_address_or_name():
    peers = [
        {"address": "100.88.92.30", "fqdn": "x.nb.example", "is_connected": True},
        {"address": "", "fqdn": "hub.nb.example", "is_connected": True},
        {"address": "100.88.1.1", "fqdn": "idle.nb.example", "is_connected": False},
        "not a peer",
    ]
    driver = driver_over(FakeDaemon(netbird_status=read(peers=peers)))

    assert driver.status(NETBIRD)["peers"] == ["100.88.92.30", "hub.nb.example"]


def test_a_status_that_was_not_read_is_none():
    daemon = FakeDaemon(netbird_status={"netbird": {"is_read": False}})

    assert driver_over(daemon).status(NETBIRD) is None


def test_a_netbird_daemon_that_does_not_answer_is_daemon_down():
    daemon = FakeDaemon(netbird_status={"netbird": None})

    assert refusal_of(lambda: driver_over(daemon).status(NETBIRD)).code == (
        "overlay_daemon_down"
    )


def test_a_client_daemon_that_answers_late_is_not_read_and_one_gone_is_down():
    busy = OSError(22, "All pipe instances are busy")
    busy.winerror = 231

    for late in (TimeoutError("timed out"), busy):
        assert driver_over(FakeDaemon(netbird_status=late)).status(NETBIRD) is None
    for gone in (
        ConnectionRefusedError(111, "Connection refused"),
        FileNotFoundError(2, "No such file or directory"),
    ):
        driver = driver_over(FakeDaemon(netbird_status=gone))
        assert refusal_of(lambda: driver.status(NETBIRD)).code == "overlay_daemon_down"
