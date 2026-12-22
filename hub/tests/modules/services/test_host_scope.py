"""The scope a caller arrived from, and where a device is on it.

A served LAN is a scope named by its network CIDR, the overlay is one from
the address the hub's own overlay interface holds, and everything else is
``link`` with the address the caller reached. A device's address in a
scope is its link address when that is inside, else the first reported
IPv4 address inside, else the link address; IPv6 is never considered. A
socket from loopback came through the relay, one inside an overlay
engine's network through that engine, and any other through the LAN.
"""

import pytest
from neutrino_hub.modules.services.host_scope import (
    HostScope,
    device_host_for,
    lan_in_place_of_overlay,
    link_scope,
    reached_through,
    scope_of,
    served_scopes,
)
from tests.conftest import lan_entry, network_config

LAN = HostScope(
    id="192.168.100.0/24", cidr="192.168.100.0/24", hub_address="192.168.100.1"
)
OVERLAY = HostScope(id="overlay", cidr="100.64.0.0/16", hub_address="100.64.0.1")
SERVED = [LAN, OVERLAY]

# The proxy's TUN device address on macOS and Windows.
TUN_ADDRESS = "198.18.0.1"  # scan: allow


def interfaces(*addresses: str) -> list:
    return [{"name": "eth0", "mac": "aa:bb:cc:dd:ee:ff", "addresses": list(addresses)}]


# --- the served scopes ---


def test_each_served_lan_is_a_scope_named_by_its_network():
    network = network_config(
        lan_entry("enp1s0", address="192.168.100.1"),
        lan_entry("wlp3s0", address="192.168.101.1", prefix_len=25),
    )

    assert served_scopes(network, {}) == [
        LAN,
        HostScope(
            id="192.168.101.0/25", cidr="192.168.101.0/25", hub_address="192.168.101.1"
        ),
    ]


def test_the_overlay_scope_comes_from_the_hubs_own_overlay_address():
    network = network_config(
        lan_entry("enp1s0", address="192.168.100.1"),
        overlays=[{"provider": "netbird"}],
    )

    scopes = served_scopes(
        network, {"wt0": "100.64.0.1/16", "enp1s0": "192.168.100.1/24"}
    )

    assert scopes == [LAN, OVERLAY]


def test_an_overlay_holding_no_address_is_no_scope():
    network = network_config(
        lan_entry("enp1s0", address="192.168.100.1"),
        overlays=[{"provider": "netbird"}],
    )

    assert served_scopes(network, {}) == [LAN]
    assert served_scopes(network, {"wt0": "fd00::1/64"}) == [LAN]


# --- the caller's scope ---


def test_a_peer_inside_a_served_lan_is_in_that_lan():
    assert scope_of("192.168.100.9", "192.168.100.1", SERVED) == LAN


def test_a_peer_inside_the_overlay_is_in_the_overlay():
    assert scope_of("100.64.3.7", "100.64.0.1", SERVED) == OVERLAY


def test_a_peer_anywhere_else_is_on_the_link_it_reached():
    scope = scope_of("203.0.113.5", "198.51.100.2", SERVED)

    assert scope == link_scope("198.51.100.2")
    assert (scope.id, scope.cidr, scope.hub_address) == (
        "link",
        "",
        "198.51.100.2",
    )


def test_a_peer_that_is_no_ipv4_address_is_on_the_link():
    assert scope_of("fe80::1", "192.168.100.1", SERVED).id == "link"
    assert scope_of("testclient", "testserver", SERVED) == link_scope("testserver")
    assert scope_of("", "192.168.100.1", []) == link_scope("192.168.100.1")


# --- the device's address in a scope ---


def test_the_link_address_wins_when_it_is_inside_the_scope():
    reported = interfaces("192.168.100.40", "192.168.100.7")

    assert device_host_for(LAN, reported, "192.168.100.7") == "192.168.100.7"


def test_the_first_reported_address_inside_the_scope_stands_in():
    reported = interfaces("172.17.0.1", "100.64.9.2", "100.64.9.3")

    assert device_host_for(OVERLAY, reported, "192.168.100.7") == "100.64.9.2"


def test_a_prefixed_address_is_read_bare():
    assert device_host_for(OVERLAY, interfaces("100.64.9.2/16"), "10.0.0.2") == (
        "100.64.9.2"
    )


def test_with_nothing_inside_the_scope_the_link_address_stands():
    reported = interfaces("172.17.0.1", "10.0.0.2")

    assert device_host_for(OVERLAY, reported, "192.168.100.7") == "192.168.100.7"
    assert device_host_for(OVERLAY, [], "192.168.100.7") == "192.168.100.7"
    assert device_host_for(OVERLAY, ["nonsense"], "192.168.100.7") == "192.168.100.7"


def test_ipv6_is_never_considered():
    reported = interfaces("fd00:64::2", "2001:db8::7")

    assert device_host_for(OVERLAY, reported, "192.168.100.7") == "192.168.100.7"
    assert device_host_for(LAN, reported, "fd00:100::7") == "fd00:100::7"


def test_the_link_scope_is_the_link_address_whatever_was_reported():
    reported = interfaces("192.168.100.7", "100.64.9.2")

    assert device_host_for(link_scope("198.51.100.2"), reported, "203.0.113.9") == (
        "203.0.113.9"
    )


# --- the address a device is recorded at ---


@pytest.mark.feature("proxy")
def test_a_link_address_on_the_overlay_gives_way_to_the_lan_address():
    """A Windows hub's own agent came back over EasyTier after a restart and
    the device table showed the overlay address."""
    reported = [
        {"name": "neutrino_tun", "mac": "", "addresses": [TUN_ADDRESS]},
        {"name": "et", "mac": "02:00:00:00:00:01", "addresses": ["100.64.0.9"]},
        {"name": "lo", "mac": "", "addresses": ["127.0.0.1", "169.254.3.3"]},
        {
            "name": "Ethernet",
            "mac": "aa:bb:cc:dd:ee:01",
            "addresses": ["192.168.10.105"],
        },
    ]

    assert lan_in_place_of_overlay("100.64.0.9", reported, SERVED) == (
        "192.168.10.105",
        "aa:bb:cc:dd:ee:01",
    )


def test_a_link_address_off_the_overlay_stands():
    assert lan_in_place_of_overlay(
        "192.168.100.7", interfaces("192.168.100.7", "10.0.0.2"), SERVED
    ) == ("", "")


def test_an_overlay_only_device_keeps_its_overlay_address():
    assert lan_in_place_of_overlay("100.64.9.2", interfaces("100.64.9.2"), SERVED) == (
        "",
        "",
    )


# --- the way a socket reached the hub ---

ENGINE_NETWORKS = {"netbird": ["100.88.0.1/16"], "easytier": ["10.126.126.1/24"]}


def test_a_peer_on_loopback_came_through_the_relay():
    assert reached_through("127.0.0.1", ENGINE_NETWORKS) == "ssh_relay"
    assert reached_through("::1", ENGINE_NETWORKS) == "ssh_relay"


@pytest.mark.parametrize(
    ("port", "way"),
    [
        (18443, "sakurafrp"),
        (18444, "openfrp"),
        (18447, "cloudflare"),
        (8443, "ssh_relay"),
        (0, "ssh_relay"),
    ],
)
def test_a_loopback_peer_is_judged_by_the_listener_it_arrived_on(port, way):
    """Through the relay, a frp node and Cloudflare's edge every peer
    arrives from loopback; the listener tells them apart."""
    assert reached_through("127.0.0.1", ENGINE_NETWORKS, [], listener_port=port) == way


def test_a_peer_inside_an_engines_network_came_through_that_engine():
    assert reached_through("100.88.4.2", ENGINE_NETWORKS) == "netbird"
    assert reached_through("10.126.126.9", ENGINE_NETWORKS) == "easytier"


def test_any_other_peer_came_through_the_lan():
    assert reached_through("192.168.100.20", ENGINE_NETWORKS) == "lan"
    assert reached_through("203.0.113.9", {}) == "lan"
    assert reached_through("", ENGINE_NETWORKS) == "lan"
    assert reached_through("100.88.4.2", {"netbird": ["not an address"]}) == "lan"


INTERFACE_NETWORKS = ["192.168.100.1/24", "not an address"]


def test_a_peer_inside_an_interfaces_network_came_through_the_lan():
    assert (
        reached_through("192.168.100.20", ENGINE_NETWORKS, INTERFACE_NETWORKS) == "lan"
    )


def test_a_peer_from_outside_every_network_of_the_box_came_direct():
    assert (
        reached_through("203.0.113.9", ENGINE_NETWORKS, INTERFACE_NETWORKS) == "direct"
    )
    assert reached_through("203.0.113.9", ENGINE_NETWORKS, []) == "direct"


def test_loopback_and_the_engines_come_before_direct():
    assert reached_through("127.0.0.1", ENGINE_NETWORKS, []) == "ssh_relay"
    assert reached_through("100.88.4.2", ENGINE_NETWORKS, []) == "netbird"


# --- IPv6 and IPv4-mapped peers ---

IPV6_ENGINES = {"netbird": ["fd7a:115c::1/48"]}
IPV6_INTERFACES = ["fd00:8::1/64"]


@pytest.mark.parametrize(
    ("peer", "way"),
    [
        ("fd00:8::20", "lan"),
        ("fe80::20", "lan"),
        ("fe80::20%eth0", "lan"),
        ("fd7a:115c::9", "netbird"),
        ("::1", "ssh_relay"),
        ("2001:db8::20", "direct"),
    ],
)
def test_an_ipv6_peer_is_judged_like_an_ipv4_one(peer, way):
    assert reached_through(peer, IPV6_ENGINES, IPV6_INTERFACES) == way


@pytest.mark.parametrize(
    ("peer", "way"),
    [
        ("::ffff:127.0.0.1", "ssh_relay"),
        ("::ffff:100.88.4.2", "netbird"),
        ("::ffff:192.168.100.20", "lan"),
        ("::ffff:203.0.113.9", "direct"),
    ],
)
def test_a_mapped_peer_is_judged_by_its_ipv4_address(peer, way):
    assert reached_through(peer, ENGINE_NETWORKS, INTERFACE_NETWORKS) == way


def test_only_a_mapped_loopback_is_loopback():
    assert reached_through("::127.0.0.1", ENGINE_NETWORKS, []) == "direct"
    assert reached_through("::ffff:127.0.0.1", ENGINE_NETWORKS, []) == "ssh_relay"


def test_a_mapped_peer_lands_in_its_served_scope():
    scopes = [
        HostScope(
            id="192.168.100.0/24", cidr="192.168.100.0/24", hub_address="192.168.100.1"
        )
    ]

    assert scope_of("::ffff:192.168.100.20", "192.168.100.1", scopes) == scopes[0]
