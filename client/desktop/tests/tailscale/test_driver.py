"""Tailscale's driver: what an object means for the line, the status read
from the EasyTier daemon, and a join that asks the hub for a key."""

import pytest

from neutrino_client.core import enrollment
from neutrino_client.exceptions import OverlayControlError
from neutrino_client.tailscale.driver import OverlayTailscaleDriver

MATERIAL = {
    "provider": "tailscale",
    "tailnet": "tail1234.ts.net",
    "fqdn": "hub.tail1234.ts.net",
    "hub_address": "100.101.102.103",
}
RUNNING = {
    "backend_state": "Running",
    "tailnet": "tail1234.ts.net",
    "address": "100.88.21.7",
    "peers": [
        {
            "address": "100.101.102.103",
            "fqdn": "hub.tail1234.ts.net",
            "is_online": True,
        },
        {"address": "100.88.21.9", "fqdn": "old.tail1234.ts.net", "is_online": False},
    ],
}


class FakePlatform:
    os_name = "linux"

    def easytier_daemon_address(self) -> str:
        return "/run/neutrino/client/easytier.sock"


class FakeDaemon:
    """The EasyTier daemon's answers, one list per verb, and the requests."""

    def __init__(self, **answers):
        self.answers = {verb: list(found) for verb, found in answers.items()}
        self.requests = []

    def __call__(self, address, request, **keywords):
        self.requests.append(dict(request))
        found = self.answers.get(request["verb"]) or [{}]
        return found.pop(0) if len(found) > 1 else found[0]


def driver_over(daemon, os_name="linux") -> OverlayTailscaleDriver:
    platform = FakePlatform()
    platform.os_name = os_name
    return OverlayTailscaleDriver(platform=platform, ask=daemon)


def test_an_object_names_its_tailnet_and_the_hub():
    assert OverlayTailscaleDriver.key(MATERIAL) == "tailscale:tail1234.ts.net"
    assert OverlayTailscaleDriver.network(MATERIAL) == "tail1234.ts.net"
    assert OverlayTailscaleDriver.hub_network("") == "100.64.0.0/10"
    assert OverlayTailscaleDriver.hub_name(MATERIAL) == "hub.tail1234.ts.net"


def test_a_binding_keeps_a_tailscale_object_with_or_without_a_key():
    assert enrollment.clean_overlay(MATERIAL) == {**MATERIAL, "auth_key": ""}
    linked = enrollment.clean_overlay({**MATERIAL, "auth_key": "tskey-auth-x"})
    assert linked["auth_key"] == "tskey-auth-x"
    assert enrollment.clean_overlay({**MATERIAL, "tailnet": ""}) is None


def test_on_the_hubs_tailnet_the_line_is_on_and_sees_the_hub():
    status = driver_over(FakeDaemon(tailscale_status=[{"tailscale": RUNNING}])).status(
        MATERIAL
    )

    assert status == {
        "is_on": True,
        "is_other_network": False,
        "address": "100.88.21.7",
        "network": "100.64.0.0/10",
        "is_hub_seen": True,
        "peers": ["100.101.102.103"],
    }


def test_on_another_tailnet_the_line_is_not_on():
    other = {**RUNNING, "tailnet": "tail9999.ts.net"}

    status = driver_over(FakeDaemon(tailscale_status=[{"tailscale": other}])).status(
        MATERIAL
    )

    assert (status["is_on"], status["is_other_network"]) == (False, True)


def test_a_daemon_that_does_not_answer_is_down():
    with pytest.raises(OverlayControlError) as raised:
        driver_over(FakeDaemon(tailscale_status=[{"tailscale": None}])).status(MATERIAL)

    assert raised.value.code == "overlay_daemon_down"


class LateDaemon:
    """An EasyTier daemon that raises one error for every request."""

    def __init__(self, error):
        self.error = error

    def __call__(self, address, request, **keywords):
        raise self.error


def test_a_daemon_that_answers_late_is_not_read_and_one_that_is_gone_is_down():
    """A status request past its time says nothing of the tailnet; a socket
    or pipe that is not there is a daemon that is down."""
    busy = OSError(22, "All pipe instances are busy")
    busy.winerror = 231

    assert driver_over(LateDaemon(TimeoutError("timed out"))).status(MATERIAL) is None
    assert driver_over(LateDaemon(busy)).status(MATERIAL) is None
    for gone in (
        ConnectionRefusedError(111, "Connection refused"),
        FileNotFoundError(2, "No such file or directory"),
    ):
        with pytest.raises(OverlayControlError) as raised:
            driver_over(LateDaemon(gone)).status(MATERIAL)
        assert raised.value.code == "overlay_daemon_down"


def test_a_link_key_joins_without_asking_the_hub():
    daemon = FakeDaemon(tailscale_on=[{"networks": []}])
    asked = []

    driver_over(daemon).join(
        {**MATERIAL, "auth_key": "tskey-auth-link"}, "laptop", ask_key=asked.append
    )

    (request,) = daemon.requests
    assert request == {
        "verb": "tailscale_on",
        "tailnet": "tail1234.ts.net",
        "hostname": "laptop",
        "auth_key": "tskey-auth-link",
        "is_routes_accepted": True,
    }
    assert asked == []


@pytest.mark.parametrize("code", ["overlay_key_needed", "overlay_key_refused"])
def test_with_no_key_or_a_spent_one_the_hub_is_asked_once(code):
    daemon = FakeDaemon(tailscale_on=[{"code": code, "params": {}}, {"networks": []}])

    driver_over(daemon).join(MATERIAL, "laptop", ask_key=lambda: "tskey-auth-fresh")

    assert [request["auth_key"] for request in daemon.requests] == [
        "",
        "tskey-auth-fresh",
    ]


def test_a_key_tailscale_refuses_twice_is_the_refusal():
    refused = {"code": "overlay_key_refused", "params": {"detail": "invalid key"}}
    daemon = FakeDaemon(tailscale_on=[refused, refused])

    with pytest.raises(OverlayControlError) as raised:
        driver_over(daemon).join(MATERIAL, "laptop", ask_key=lambda: "tskey-auth-x")

    assert raised.value.code == "overlay_key_refused"


def test_with_no_way_to_ask_a_missing_key_is_key_failed():
    daemon = FakeDaemon(tailscale_on=[{"code": "overlay_key_needed", "params": {}}])

    with pytest.raises(OverlayControlError) as raised:
        driver_over(daemon).join(MATERIAL, "laptop")

    assert raised.value.code == "overlay_key_failed"


def test_leaving_asks_the_daemon_to_bring_it_down():
    daemon = FakeDaemon(tailscale_off=[{"networks": []}])

    driver_over(daemon).leave(MATERIAL)

    assert daemon.requests == [{"verb": "tailscale_off"}]


@pytest.mark.parametrize(
    ("networks", "is_held"),
    [
        (["192.168.1.0/24", "100.77.1.2/32"], True),
        (["fd7a:115c:a1e0::5/128"], True),
        (["100.64.0.0/10"], True),
        (["100.88.0.0/16"], False),
        (["192.168.1.0/24", "10.0.0.1/32"], False),
    ],
)
def test_a_tailnet_address_here_is_a_tailscale_the_client_did_not_start(
    networks, is_held
):
    assert OverlayTailscaleDriver.is_held_here(MATERIAL, networks) is is_held


def offering(*routes) -> dict:
    return {**RUNNING, "routes": list(routes)}


def test_the_switch_on_keeps_the_networks_a_route_overlaps_local():
    daemon = FakeDaemon(
        tailscale_status=[
            {"tailscale": offering("0.0.0.0/0", "192.168.1.0/24", "10.8.0.0/16")}
        ]
    )

    driver_over(daemon).apply_routes(
        MATERIAL,
        hostname="laptop",
        is_accepted=True,
        networks=["192.168.1.0/24", "172.20.0.0/16", "fe80::/64"],
    )

    assert daemon.requests[-1] == {
        "verb": "tailscale_routes",
        "is_routes_accepted": True,
        "local_networks": ["192.168.1.0/24"],
    }


def test_the_switch_off_keeps_nothing_local_and_reads_no_status():
    daemon = FakeDaemon()

    driver_over(daemon).apply_routes(
        MATERIAL, hostname="laptop", is_accepted=False, networks=["192.168.1.0/24"]
    )

    assert daemon.requests == [
        {"verb": "tailscale_routes", "is_routes_accepted": False, "local_networks": []}
    ]


def test_the_routes_are_asked_again_only_when_they_change():
    daemon = FakeDaemon(tailscale_status=[{"tailscale": offering("10.8.0.0/16")}])
    driver = driver_over(daemon)

    for networks in (["192.168.1.0/24"], ["192.168.1.0/24"], ["10.8.4.0/24"]):
        driver.apply_routes(
            MATERIAL, hostname="laptop", is_accepted=True, networks=networks
        )

    sent = [r for r in daemon.requests if r["verb"] == "tailscale_routes"]
    assert [r["local_networks"] for r in sent] == [[], ["10.8.4.0/24"]]


def test_a_join_asks_the_routes_again():
    daemon = FakeDaemon(tailscale_status=[{"tailscale": offering()}])
    driver = driver_over(daemon)
    driver.apply_routes(MATERIAL, hostname="laptop", is_accepted=True, networks=[])

    driver.join(MATERIAL, "laptop", is_routes_accepted=False)
    driver.apply_routes(MATERIAL, hostname="laptop", is_accepted=True, networks=[])

    assert [r["verb"] for r in daemon.requests].count("tailscale_routes") == 2
    (joined,) = [r for r in daemon.requests if r["verb"] == "tailscale_on"]
    assert joined["is_routes_accepted"] is False


def test_a_refused_routes_request_is_the_refusal():
    daemon = FakeDaemon(
        tailscale_routes=[{"code": "overlay_routes_failed", "params": {"detail": "x"}}]
    )

    with pytest.raises(OverlayControlError) as raised:
        driver_over(daemon).apply_routes(
            MATERIAL, hostname="laptop", is_accepted=False, networks=[]
        )

    assert raised.value.code == "overlay_routes_failed"


@pytest.mark.parametrize("os_name", ["windows", "darwin"])
def test_off_linux_an_overlap_takes_no_route_until_it_ends(os_name):
    daemon = FakeDaemon(
        tailscale_status=[{"tailscale": offering("0.0.0.0/0", "192.168.1.0/24")}]
    )
    driver = driver_over(daemon, os_name)

    driver.apply_routes(
        MATERIAL, hostname="laptop", is_accepted=True, networks=["192.168.1.0/24"]
    )
    driver.apply_routes(
        MATERIAL, hostname="laptop", is_accepted=True, networks=["10.4.0.0/24"]
    )

    sent = [r for r in daemon.requests if r["verb"] == "tailscale_routes"]
    assert sent == [
        {"verb": "tailscale_routes", "is_routes_accepted": False, "local_networks": []},
        {"verb": "tailscale_routes", "is_routes_accepted": True, "local_networks": []},
    ]


@pytest.mark.parametrize("os_name", ["windows", "darwin"])
def test_off_linux_no_overlap_takes_the_routes(os_name):
    daemon = FakeDaemon(tailscale_status=[{"tailscale": offering("10.8.0.0/16")}])

    driver_over(daemon, os_name).apply_routes(
        MATERIAL, hostname="laptop", is_accepted=True, networks=["192.168.1.0/24"]
    )

    assert daemon.requests[-1]["is_routes_accepted"] is True


@pytest.mark.parametrize("os_name", ["windows", "darwin"])
def test_off_linux_a_join_takes_no_route_whatever_the_switch(os_name):
    """The routes come once the overlap check has read the networks."""
    daemon = FakeDaemon(tailscale_on=[{}])

    driver_over(daemon, os_name).join(MATERIAL, "laptop", is_routes_accepted=True)

    (joined,) = [r for r in daemon.requests if r["verb"] == "tailscale_on"]
    assert joined["is_routes_accepted"] is False


@pytest.mark.parametrize("os_name", ["windows", "darwin"])
def test_off_linux_networks_not_yet_read_take_no_route(os_name):
    daemon = FakeDaemon(tailscale_status=[{"tailscale": offering("192.168.1.0/24")}])

    driver_over(daemon, os_name).apply_routes(
        MATERIAL, hostname="laptop", is_accepted=True, networks=[]
    )

    assert daemon.requests[-1] == {
        "verb": "tailscale_routes",
        "is_routes_accepted": False,
        "local_networks": [],
    }


@pytest.mark.parametrize("os_name", ["windows", "darwin"])
def test_off_linux_a_status_with_no_peers_yet_takes_no_route(os_name):
    """Just after a join the daemon names no peer, and so no route either."""
    daemon = FakeDaemon(tailscale_status=[{"tailscale": {**RUNNING, "peers": []}}])

    driver_over(daemon, os_name).apply_routes(
        MATERIAL, hostname="laptop", is_accepted=True, networks=["192.168.1.0/24"]
    )

    assert daemon.requests[-1]["is_routes_accepted"] is False
