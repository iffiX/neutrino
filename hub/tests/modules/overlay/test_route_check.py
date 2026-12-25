"""Whether two overlays, or an overlay and the box's own networks, collide.

Two engines at once each bring an address range and the routes their peers
publish, and neither knows about the other or about the LAN. What is pinned
here is which collisions the hub refuses: an overlay's own network landing on
another network before it is turned on, and a default route wherever it
appears; and what the routes switch takes: every offered route, or none while
one overlaps a network of the box or another overlay's range.
"""

import pytest

from neutrino_hub.modules.overlay.route_check import (
    OverlayOverlap,
    OverlayRouteConflict,
    OverlayRoutesChoice,
    OverlaySubnetOverlap,
    choose_routes,
    find_default_routes,
    find_subnet_overlap,
    overlaps_of,
    overlay_address,
    subnet_routes,
)

LAN = "192.168.100.0/24"
NETBIRD = ["100.64.0.0/10"]


def test_networks_apart_are_accepted():
    assert (
        find_subnet_overlap({"netbird": NETBIRD, "easytier": ["10.0.0.0/24"]}, [LAN])
        is None
    )


def test_an_overlay_on_the_lan_is_named_with_the_lan():
    overlap = find_subnet_overlap({"easytier": ["192.168.100.0/25"]}, [LAN])

    assert overlap == OverlaySubnetOverlap(
        provider="easytier", subnet="192.168.100.0/25", conflict=LAN
    )


def test_two_overlays_on_one_network_are_named():
    overlap = find_subnet_overlap(
        {"netbird": NETBIRD, "easytier": ["100.100.0.0/16"]}, [LAN]
    )

    assert overlap == OverlaySubnetOverlap(
        provider="netbird", subnet="100.64.0.0/10", conflict="100.100.0.0/16"
    )


def test_an_overlay_with_no_known_network_overlaps_nothing():
    assert find_subnet_overlap({"easytier": []}, [LAN]) is None


def test_a_default_route_is_found_on_any_overlay():
    assert find_default_routes(
        {"netbird": ["0.0.0.0/0", "10.20.0.0/24"], "easytier": ["default"]}
    ) == [OverlayRouteConflict(provider="netbird", route="0.0.0.0/0")]


# --- the routes switch: all or none -------------------------------------------

HELD = [(LAN, "eth0"), ("100.92.0.0/16", "NetBird")]


def test_routes_apart_from_every_held_network_are_all_taken():
    choice = choose_routes(["10.20.0.0/24", "10.30.0.0/24"], ["10.0.5.0/24"], HELD)

    assert choice == OverlayRoutesChoice(
        state="accepted",
        accepted=["10.20.0.0/24", "10.30.0.0/24"],
        offered=["10.20.0.0/24", "10.30.0.0/24"],
    )


def test_one_route_onto_the_lan_holds_every_route_back():
    choice = choose_routes(["10.20.0.0/24", "192.168.100.0/25"], [], HELD)

    assert choice.state == "held"
    assert choice.accepted == []
    assert choice.offered == ["10.20.0.0/24", "192.168.100.0/25"]
    assert choice.overlaps == [
        OverlayOverlap(subject="192.168.100.0/25", network=LAN, name="eth0")
    ]


def test_a_route_onto_another_virtual_network_names_that_network():
    choice = choose_routes(["100.92.4.0/24"], [], HELD)

    assert choice.overlaps == [
        OverlayOverlap(subject="100.92.4.0/24", network="100.92.0.0/16", name="NetBird")
    ]


def test_the_default_route_is_never_taken_and_holds_nothing_back():
    choice = choose_routes(["0.0.0.0/0", "::/0", "10.20.0.0/24"], [], HELD)

    assert choice.state == "accepted"
    assert choice.accepted == ["10.20.0.0/24"]


def test_a_route_inside_the_networks_own_range_is_not_a_subnet_route():
    assert subnet_routes(["100.92.4.0/24", "10.20.0.1/24"], ["100.92.0.0/16"]) == [
        "10.20.0.0/24"
    ]


def test_a_network_offering_nothing_is_accepted_with_no_route():
    assert choose_routes([], [], HELD) == OverlayRoutesChoice(state="accepted")


def test_a_range_names_each_network_it_overlaps():
    assert overlaps_of(["172.17.0.1/24"], [("172.17.0.0/16", "docker0")]) == [
        OverlayOverlap(subject="172.17.0.0/24", network="172.17.0.0/16", name="docker0")
    ]


# --- Tailscale's one address ---


@pytest.mark.parametrize(
    ("held", "widened"),
    [
        ("100.101.102.103/32", "100.101.102.103/10"),
        ("fd7a:115c:a1e0::1/128", "fd7a:115c:a1e0::1/48"),
        ("100.88.0.1/16", "100.88.0.1/16"),
        ("10.0.0.1/32", "10.0.0.1/32"),
        ("not an address", "not an address"),
    ],
)
def test_only_a_host_address_in_tailscales_range_takes_the_range(held, widened):
    assert overlay_address(held) == widened
