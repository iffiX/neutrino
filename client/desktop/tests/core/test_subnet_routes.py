"""Which subnet routes of a virtual network this machine takes.

Pinned here: a route broader than a /8 is never taken, a default route
among them, and a /8 is; a route overlapping one of this
machine's networks of its own family is not taken, whichever holds the
other; text that is not a network is not a route.
"""

import pytest

from neutrino_client.core.subnet_routes import (
    is_broad_route,
    is_default_route,
    is_route,
    is_route_taken,
    overlapped_networks,
)

NETWORKS = ["192.168.1.0/24", "100.71.3.0/16", "fd00:1::/64", "127.0.0.0/8"]


@pytest.mark.parametrize(
    "route, is_taken",
    [
        ("10.8.0.0/16", True),
        ("192.168.2.0/24", True),
        ("0.0.0.0/0", False),
        ("::/0", False),
        ("0.0.0.0/1", False),
        ("128.0.0.0/1", False),  # scan: allow
        ("10.0.0.0/7", False),
        ("8000::/1", False),
        ("2000::/7", False),
        ("10.0.0.0/8", True),
        ("172.16.0.0/12", True),
        ("2400::/8", True),
        ("192.168.1.0/24", False),
        ("192.168.0.0/16", False),
        ("192.168.1.128/25", False),
        ("fd00:1::/48", False),
        ("fd00:2::/64", True),
        ("not a route", False),
    ],
)
def test_a_route_is_taken_unless_default_or_overlapping(route, is_taken):
    assert is_route_taken(route, NETWORKS) is is_taken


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
