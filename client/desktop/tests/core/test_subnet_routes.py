"""Which subnet routes of a virtual network this machine takes.

Pinned here: the routes are taken all or none, none while one overlaps one
of this machine's networks of its own family, whichever holds the other; a
default route is never taken and is no overlap; a route broader than a /8
is taken only where the engine takes every route as one, and there it
overlaps as any route does;
a route inside the network's own range is no subnet route; text that is not
a network is not a route.
"""

import pytest

from neutrino_client.core.subnet_routes import (
    is_broad_route,
    is_default_route,
    choose_routes,
    is_network_list,
    is_route,
    overlapped_networks,
    route_text,
)

NETWORKS = ["192.168.1.0/24", "100.71.3.0/16", "fd00:1::/64", "127.0.0.0/8"]


@pytest.mark.parametrize(
    "route",
    [
        "10.8.0.0/16",
        "192.168.2.0/24",
        "10.0.0.0/8",
        "172.16.0.0/12",
        "2400::/8",
        "fd00:2::/64",
    ],
)
def test_a_route_overlapping_nothing_is_taken_with_the_rest(route):
    choice = choose_routes([route, "10.90.0.0/24"], NETWORKS, [])

    assert choice["state"] == "accepted"
    assert route_text(route) in choice["accepted"]
    assert "10.90.0.0/24" in choice["accepted"]


@pytest.mark.parametrize(
    "route", ["192.168.1.0/24", "192.168.0.0/16", "192.168.1.128/25", "fd00:1::/48"]
)
def test_one_overlapping_route_holds_every_route_back(route):
    choice = choose_routes([route, "10.90.0.0/24"], NETWORKS, [])

    assert choice["state"] == "held"
    assert choice["accepted"] == []
    assert [item["route"] for item in choice["overlaps"]] == [route_text(route)]


@pytest.mark.parametrize(
    "route",
    [
        "0.0.0.0/0",
        "::/0",
        "0.0.0.0/1",
        "128.0.0.0/1",  # scan: allow
        "10.0.0.0/7",
        "8000::/1",
        "2000::/7",
        "not a route",
    ],
)
def test_a_default_or_broad_route_is_never_taken_and_no_overlap(route):
    choice = choose_routes([route, "10.90.0.0/24"], NETWORKS, [])

    assert choice == {"state": "accepted", "accepted": ["10.90.0.0/24"], "overlaps": []}


def test_a_broad_route_is_taken_where_every_route_is_taken_as_one():
    choice = choose_routes(
        ["0.0.0.0/0", "10.0.0.0/7", "10.90.0.0/24"],
        ["192.168.1.0/24"],
        [],
        is_broad_taken=True,
    )

    assert choice["accepted"] == ["10.0.0.0/7", "10.90.0.0/24"]


def test_a_taken_broad_route_overlapping_a_network_holds_every_route_back():
    choice = choose_routes(
        ["0.0.0.0/1", "10.90.0.0/24"],
        ["10.1.0.0/24"],
        [],
        is_broad_taken=True,
    )

    assert choice == {
        "state": "held",
        "accepted": [],
        "overlaps": [{"route": "0.0.0.0/1", "network": "10.1.0.0/24"}],
    }


def test_a_route_inside_the_networks_own_range_is_no_subnet_route():
    choice = choose_routes(
        ["10.144.144.0/24", "10.144.144.9/32", "10.80.0.0/24"],
        ["10.144.144.0/24"],
        ["10.144.144.0/24"],
    )

    assert choice == {"state": "accepted", "accepted": ["10.80.0.0/24"], "overlaps": []}


def test_each_overlap_names_the_route_and_the_network_it_overlaps():
    choice = choose_routes(
        ["192.168.0.0/16", "fd00::/16", "10.90.0.0/24"],
        ["192.168.1.0/24", "192.168.2.0/24", "fd00:1::/64"],
        [],
    )

    assert choice["overlaps"] == [
        {"route": "192.168.0.0/16", "network": "192.168.1.0/24"},
        {"route": "192.168.0.0/16", "network": "192.168.2.0/24"},
        {"route": "fd00::/16", "network": "fd00:1::/64"},
    ]


def test_the_routes_taken_are_sorted_once_each():
    choice = choose_routes(
        ["fd00:2::/64", "10.90.0.0/24", "10.8.0.0/16", "10.90.0.1/24"], [], []
    )

    assert choice["accepted"] == ["10.8.0.0/16", "10.90.0.0/24", "fd00:2::/64"]


def test_a_request_may_name_any_number_of_networks_but_no_default_route():
    many = [f"10.{index // 256}.{index % 256}.0/24" for index in range(1000)]

    assert is_network_list(many)
    assert not is_network_list(["0.0.0.0/0"])
    assert not is_network_list("10.0.0.0/8")


def test_the_overlapped_networks_are_those_of_the_routes_family():
    assert overlapped_networks("192.168.0.0/16", NETWORKS) == ["192.168.1.0/24"]
    assert overlapped_networks("fd00::/16", NETWORKS) == ["fd00:1::/64"]
    assert overlapped_networks("10.0.0.0/8", NETWORKS) == []


@pytest.mark.parametrize(
    "route, is_broad",
    [
        ("0.0.0.0/0", True),
        ("0.0.0.0/1", True),
        ("10.0.0.0/7", True),
        ("::/0", True),
        ("2000::/3", True),
        ("10.0.0.0/8", False),
        ("172.16.0.0/12", False),
        ("192.168.2.0/24", False),
        ("2400::/8", False),
        ("garbage", False),
    ],
)
def test_a_route_is_broad_below_the_shortest_prefix(route, is_broad):
    assert is_broad_route(route) is is_broad


def test_only_a_zero_length_prefix_is_a_default_route():
    assert is_default_route("0.0.0.0/0") and is_default_route("::/0")
    assert not is_default_route("0.0.0.0/1")
    assert not is_default_route("garbage")


def test_only_text_naming_a_network_is_a_route():
    assert is_route("10.0.0.0/8") and is_route("fd00::/8")
    assert not is_route("10.0.0.0/33")
    assert not is_route(7)
