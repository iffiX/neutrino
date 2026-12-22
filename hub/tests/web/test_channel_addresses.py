"""Every address the hub answers the channel on.

The set is the firewall's: a served network at its configured address, any
other exposed interface at the address its live link holds, an unexposed
interface nowhere, and an exposed NetBird overlay by its address and, when
the daemon reports one, by its name. The port is the agent port from the
settings, and one address appears once.
"""

import pytest

from neutrino_hub.modules.ddns.config import DdnsConfig
from neutrino_hub.modules.overlay.direct_config import OverlayDirectConfig
from neutrino_hub.modules.frp.config import FrpConfig, FrpServerConfig
from neutrino_hub.modules.overlay.relay_config import OverlayRelayConfig
from neutrino_hub.modules.router import interfaces
from neutrino_hub.web import channel_addresses
from fastapi import HTTPException

from neutrino_hub.web.channel_addresses import (
    channel_url,
    channel_urls,
    direct_urls,
    enrollment_link_parts,
    own_agent_urls,
)
from tests.conftest import lan_entry, network_config, wan_entry

LIVE = {
    "enp2s0": "203.0.113.7/24",
    "enp1s0": "192.168.8.1/24",
    "wt0": "100.88.178.129/16",
    "easytier": "10.0.0.1/24",
}


class FakeRuntime:
    def __init__(self, network, *, settings=None):
        self.settings = settings or {}
        self._network = network

    def network(self):
        return self._network


class NamedOverlay:
    """NetBird's part, its daemon reporting this box's overlay name."""

    fqdn = "neutrino.netbird.cloud"

    def name(self):
        return NamedOverlay.fqdn


class NamelessOverlay:
    def name(self):
        return ""


def _parts(part):
    """Stand a part in for NetBird's own."""

    def parts():
        return {"netbird": part}

    return parts


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setattr(channel_addresses, "device_addresses", lambda: dict(LIVE))
    monkeypatch.setattr(channel_addresses, "overlay_parts", _parts(NamedOverlay))
    monkeypatch.setattr(channel_addresses, "read_relay", OverlayRelayConfig)
    monkeypatch.setattr(channel_addresses, "read_way", _stored_nothing)
    monkeypatch.setattr(channel_addresses, "read_direct", OverlayDirectConfig)
    monkeypatch.setattr(channel_addresses, "read_ddns", DdnsConfig)
    monkeypatch.setattr(channel_addresses, "device_ipv6_addresses", dict)


def test_a_served_network_is_named_by_its_configured_address(live):
    runtime = FakeRuntime(
        network_config(
            wan_entry("enp2s0"),
            lan_entry("enp1s0", address="192.168.8.1"),
            overlays=[],
        ),
        settings={"agent_listen_port": 9443},
    )

    assert channel_urls(runtime) == ["tcp://192.168.8.1:9443"]


def test_an_exposed_uplink_is_named_by_its_live_address_and_an_unexposed_lan_not(
    live,
):
    runtime = FakeRuntime(
        network_config(
            wan_entry("enp2s0", is_exposed=True),
            lan_entry("enp1s0", address="192.168.8.1", is_exposed=False),
            overlays=[],
        )
    )

    assert channel_urls(runtime) == ["tcp://203.0.113.7:8443"]


def test_an_exposed_overlay_is_named_by_its_address_and_its_name(live):
    runtime = FakeRuntime(
        network_config(
            lan_entry("enp1s0", address="192.168.8.1"),
            overlays=[{"provider": "netbird", "is_exposed": True}],
        )
    )

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://100.88.178.129:8443",
        "tcp://neutrino.netbird.cloud:8443",
    ]


def test_an_overlay_that_is_not_exposed_is_not_asked_for_its_name(live, monkeypatch):
    runtime = FakeRuntime(
        network_config(
            lan_entry("enp1s0", address="192.168.8.1"),
            overlays=[{"provider": "netbird", "is_exposed": False}],
        )
    )

    def not_asked():
        raise AssertionError("the daemon was asked")

    monkeypatch.setattr(channel_addresses, "overlay_parts", _parts(not_asked))

    assert channel_urls(runtime) == ["tcp://192.168.8.1:8443"]


def test_a_daemon_with_no_name_adds_none(live, monkeypatch):
    monkeypatch.setattr(channel_addresses, "overlay_parts", _parts(NamelessOverlay))
    runtime = FakeRuntime(
        network_config(
            lan_entry("enp1s0", address="192.168.8.1"),
            overlays=[{"provider": "netbird", "is_exposed": True}],
        )
    )

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://100.88.178.129:8443",
    ]


def test_an_interface_with_no_address_yet_is_left_out(live, monkeypatch):
    monkeypatch.setattr(channel_addresses, "device_addresses", lambda: {})
    runtime = FakeRuntime(
        network_config(
            wan_entry("enp2s0", is_exposed=True),
            lan_entry("enp1s0", address="192.168.8.1"),
            overlays=[],
        )
    )

    assert channel_urls(runtime) == ["tcp://192.168.8.1:8443"]


def test_two_overlays_name_the_hub_in_each_network(live):
    """A client on either overlay reaches the hub at its address there, and
    one moving from one overlay to the other already holds both."""
    runtime = FakeRuntime(
        network_config(
            lan_entry("enp1s0", address="192.168.8.1"),
            overlays=[
                {"provider": "netbird", "is_enabled": True},
                {"provider": "easytier", "is_enabled": True},
            ],
        )
    )

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://100.88.178.129:8443",
        "tcp://10.0.0.1:8443",
        "tcp://neutrino.netbird.cloud:8443",
    ]


def test_an_overlay_turned_off_is_named_nowhere(live):
    runtime = FakeRuntime(
        network_config(
            lan_entry("enp1s0", address="192.168.8.1"),
            overlays=[
                {"provider": "netbird", "is_enabled": False},
                {"provider": "easytier", "is_enabled": True},
            ],
        )
    )

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://10.0.0.1:8443",
    ]


# --- the relay ---


def relay_box(monkeypatch, relay: OverlayRelayConfig, *, is_key_stored=True):
    monkeypatch.setattr(channel_addresses, "read_relay", lambda: relay)
    monkeypatch.setattr(
        channel_addresses, "is_relay_configured", lambda config: is_key_stored
    )
    return FakeRuntime(
        network_config(
            wan_entry("enp2s0"),
            lan_entry("enp1s0", address="192.168.8.1"),
            overlays=[],
        )
    )


def test_the_relays_address_is_the_last_member_while_it_is_on(live, monkeypatch):
    runtime = relay_box(
        monkeypatch,
        OverlayRelayConfig(
            is_enabled=True, host="vps.example.org", account="r", key_id="k"
        ),
    )

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://vps.example.org:8443",
    ]


def test_the_cloudflare_address_comes_after_the_relays(live, monkeypatch):
    runtime = relay_box(
        monkeypatch,
        OverlayRelayConfig(
            is_enabled=True, host="vps.example.org", account="r", key_id="k"
        ),
    )
    monkeypatch.setattr(
        channel_addresses, "cloudflare_url", lambda: "cf://hub.example.com"
    )

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://vps.example.org:8443",
        "cf://hub.example.com",
    ]


def test_a_cloudflare_address_is_never_the_only_member(live, monkeypatch):
    runtime = FakeRuntime(network_config(wan_entry("enp2s0"), overlays=[]))
    monkeypatch.setattr(
        channel_addresses, "cloudflare_url", lambda: "cf://hub.example.com"
    )

    assert "cf://hub.example.com" not in channel_urls(runtime)


def test_an_ipv6_relay_host_is_written_in_brackets(live, monkeypatch):
    runtime = relay_box(
        monkeypatch,
        OverlayRelayConfig(
            is_enabled=True,
            host="2001:db8::5",
            account="r",
            key_id="k",
            public_port=18443,
        ),
    )

    assert channel_urls(runtime)[-1] == "tcp://[2001:db8::5]:18443"


def test_a_relay_that_is_off_or_not_configured_adds_nothing(live, monkeypatch):
    configured = OverlayRelayConfig(host="vps", account="r", key_id="k")
    off = relay_box(monkeypatch, configured)
    assert channel_urls(off) == ["tcp://192.168.8.1:8443"]

    unstored = relay_box(
        monkeypatch,
        OverlayRelayConfig(is_enabled=True, host="vps", account="r", key_id="k"),
        is_key_stored=False,
    )
    assert channel_urls(unstored) == ["tcp://192.168.8.1:8443"]


# --- the frp ways in ---


def _stored_nothing(way: str):
    """Every frp way in off and unset, as on a new hub."""
    return FrpServerConfig() if way == "frps" else FrpConfig(way)


def _stored(ways: dict):
    """The given ways in, every other one off and unset."""
    return lambda way: ways.get(way) or _stored_nothing(way)


def picked(vendor: str, host: str, port: int, *, is_enabled=True) -> FrpConfig:
    return FrpConfig(
        vendor=vendor,
        is_enabled=is_enabled,
        credential_sealed={"nonce": "n", "data": "d"},
        tunnel_id="1",
        public_host=host,
        public_port=port,
    )


def test_urls_hold_the_frp_ways_in_order_then_the_relays_address(live, monkeypatch):
    runtime = relay_box(
        monkeypatch,
        OverlayRelayConfig(
            is_enabled=True, host="vps.example.org", account="r", key_id="k"
        ),
    )
    direct = OverlayDirectConfig(
        is_enabled=True, public_host="hub.example.org", public_port=443
    )
    vendors = {
        "frps": FrpServerConfig(
            is_enabled=True, host="frp.example.net", public_port=8100
        ),
        "sakurafrp": picked("sakurafrp", "frp-a.natfrp.cloud", 41234),
        "openfrp": picked("openfrp", "cn-cq-plc-1.of-7af93c01.shop", 51607),
        "chmlfrp": picked("chmlfrp", "hk.chmlfrp.example", 45678),
    }
    monkeypatch.setattr(channel_addresses, "read_direct", lambda: direct)
    monkeypatch.setattr(channel_addresses, "read_way", _stored(vendors))

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://203.0.113.7:8443",
        "tcp://hub.example.org:443",
        "tcp://frp.example.net:8100",
        "tcp://frp-a.natfrp.cloud:41234",
        "tcp://cn-cq-plc-1.of-7af93c01.shop:51607",
        "tcp://hk.chmlfrp.example:45678",
        "tcp://vps.example.org:8443",
    ]


@pytest.mark.parametrize("is_enabled", [False, True])
def test_ddns_name_follows_directs_address_and_precedes_the_frp_ones(
    live, monkeypatch, is_enabled
):
    runtime = relay_box(
        monkeypatch,
        OverlayRelayConfig(
            is_enabled=True, host="vps.example.org", account="r", key_id="k"
        ),
    )
    direct = OverlayDirectConfig(
        is_enabled=True, public_host="hub.example.org", public_port=443
    )
    ddns = DdnsConfig(
        is_enabled=is_enabled,
        secret_sealed={"nonce": "n", "data": "d"},
        zone="example.com",
        subdomain="home",
        public_port=8444,
    )
    vendors = {
        "frps": FrpServerConfig(
            is_enabled=True, host="frp.example.net", public_port=8100
        ),
        "sakurafrp": picked("sakurafrp", "frp-a.natfrp.cloud", 41234),
    }
    monkeypatch.setattr(channel_addresses, "read_direct", lambda: direct)
    monkeypatch.setattr(channel_addresses, "read_ddns", lambda: ddns)
    monkeypatch.setattr(channel_addresses, "read_way", _stored(vendors))

    expected = ["tcp://192.168.8.1:8443", "tcp://203.0.113.7:8443"]
    expected.append("tcp://hub.example.org:443")
    if is_enabled:
        expected.append("tcp://home.example.com:8444")
    expected += [
        "tcp://frp.example.net:8100",
        "tcp://frp-a.natfrp.cloud:41234",
        "tcp://vps.example.org:8443",
    ]
    assert channel_urls(runtime) == expected


def test_a_ddns_not_configured_adds_nothing(live, monkeypatch):
    runtime = relay_box(monkeypatch, OverlayRelayConfig())
    monkeypatch.setattr(
        channel_addresses,
        "read_ddns",
        lambda: DdnsConfig(is_enabled=True, zone="example.com"),
    )

    assert channel_urls(runtime) == ["tcp://192.168.8.1:8443"]


def test_a_frp_vendor_off_or_without_a_tunnel_adds_nothing(live, monkeypatch):
    runtime = relay_box(monkeypatch, OverlayRelayConfig())
    unpicked = picked("openfrp", "x.example", 1)
    unpicked.clear_tunnel()
    vendors = {
        "frps": FrpServerConfig(is_enabled=True, host=""),
        "sakurafrp": picked("sakurafrp", "frp-a.natfrp.cloud", 1, is_enabled=False),
        "openfrp": unpicked,
        "chmlfrp": picked("chmlfrp", "hk.chmlfrp.example", 1, is_enabled=False),
    }
    monkeypatch.setattr(channel_addresses, "read_way", _stored(vendors))

    assert channel_urls(runtime) == ["tcp://192.168.8.1:8443"]


def test_an_ipv6_frp_host_is_written_in_brackets(live, monkeypatch):
    runtime = relay_box(monkeypatch, OverlayRelayConfig())
    vendors = {"sakurafrp": picked("sakurafrp", "2001:db8::7", 41234)}
    monkeypatch.setattr(channel_addresses, "read_way", _stored(vendors))

    assert channel_urls(runtime)[-1] == "tcp://[2001:db8::7]:41234"


def test_an_ipv6_frp_server_is_written_in_brackets(live, monkeypatch):
    runtime = relay_box(monkeypatch, OverlayRelayConfig())
    server = FrpServerConfig(is_enabled=True, host="2001:db8::9", public_port=8200)
    monkeypatch.setattr(channel_addresses, "read_way", _stored({"frps": server}))

    assert channel_urls(runtime)[-1] == "tcp://[2001:db8::9]:8200"


# --- Direct ---


@pytest.mark.parametrize("is_direct", [False, True])
@pytest.mark.parametrize("has_public", [False, True])
@pytest.mark.parametrize("is_relay", [False, True])
def test_urls_list_the_exposed_set_then_direct_then_its_public_address_then_the_relay(
    live, monkeypatch, is_direct, has_public, is_relay
):
    runtime = relay_box(
        monkeypatch,
        OverlayRelayConfig(
            is_enabled=is_relay, host="vps.example.org", account="r", key_id="k"
        ),
    )
    direct = OverlayDirectConfig(
        is_enabled=is_direct,
        public_host="hub.example.org" if has_public else "",
        public_port=443,
    )
    monkeypatch.setattr(channel_addresses, "read_direct", lambda: direct)

    expected = ["tcp://192.168.8.1:8443"]
    if is_direct:
        expected.append("tcp://203.0.113.7:8443")
        if has_public:
            expected.append("tcp://hub.example.org:443")
    if is_relay:
        expected.append("tcp://vps.example.org:8443")
    assert channel_urls(runtime) == expected


def test_direct_adds_no_interface_whose_role_is_disabled(live, monkeypatch):
    monkeypatch.setattr(
        channel_addresses, "read_direct", lambda: OverlayDirectConfig(is_enabled=True)
    )
    runtime = FakeRuntime(
        network_config(
            lan_entry("enp1s0", address="192.168.8.1"),
            {"name": "enp2s0", "role": "disabled", "is_exposed": False},
            overlays=[],
        )
    )

    assert channel_urls(runtime) == ["tcp://192.168.8.1:8443"]


def test_a_direct_file_that_does_not_read_is_direct_off(live, monkeypatch):
    def unreadable():
        raise ValueError("not JSON")

    monkeypatch.setattr(channel_addresses, "read_direct", unreadable)
    runtime = relay_box(monkeypatch, OverlayRelayConfig())

    assert channel_urls(runtime) == ["tcp://192.168.8.1:8443"]


def test_the_hubs_own_agent_is_given_loopback_before_direct(live, monkeypatch):
    monkeypatch.setattr(
        channel_addresses,
        "read_direct",
        lambda: OverlayDirectConfig(is_enabled=True, public_host="hub.example.org"),
    )
    runtime = relay_box(monkeypatch, OverlayRelayConfig())

    assert own_agent_urls(runtime) == [
        "tcp://127.0.0.1:8443",
        "tcp://192.168.8.1:8443",
        "tcp://203.0.113.7:8443",
        "tcp://hub.example.org:8443",
    ]


# --- the hub's own agent ---


def test_the_hubs_own_agent_is_given_loopback_alone_when_nothing_is_exposed(live):
    runtime = FakeRuntime(
        network_config(overlays=[]), settings={"agent_listen_port": 9443}
    )

    assert channel_urls(runtime) == []
    assert own_agent_urls(runtime) == ["tcp://127.0.0.1:9443"]


def test_the_hubs_own_agent_is_given_loopback_before_the_exposed_set(live):
    runtime = FakeRuntime(
        network_config(lan_entry("enp1s0", address="192.168.8.1"), overlays=[])
    )

    assert own_agent_urls(runtime) == [
        "tcp://127.0.0.1:8443",
        "tcp://192.168.8.1:8443",
    ]


def test_only_a_link_for_another_machine_is_refused_with_nothing_exposed(
    live, monkeypatch
):
    monkeypatch.setattr(channel_addresses, "read_public_key", lambda: "f" * 64)
    runtime = FakeRuntime(network_config(overlays=[]))

    urls, fingerprint = enrollment_link_parts(runtime, is_hub=True)
    with pytest.raises(HTTPException) as refused:
        enrollment_link_parts(runtime)

    assert urls == ["tcp://127.0.0.1:8443"]
    assert fingerprint == "f" * 64
    assert refused.value.detail["code"] == "no_reachable_address"


@pytest.mark.parametrize(
    "is_linux, urls",
    [
        (True, ["tcp://203.0.113.7:8443"]),
        (False, ["tcp://203.0.113.7:8443", "tcp://192.168.8.1:8443"]),
    ],
)
def test_a_server_names_an_interface_the_config_does_not_as_the_firewall_opens_it(
    live, monkeypatch, is_linux, urls
):
    monkeypatch.setattr(interfaces, "is_linux", lambda: is_linux)
    monkeypatch.setattr(
        channel_addresses,
        "device_addresses",
        lambda: {"enp2s0": "203.0.113.7/24", "enp1s0": "192.168.8.1/24"},
    )
    runtime = FakeRuntime(
        network_config(
            {"name": "enp2s0", "role": "disabled", "is_exposed": True},
            overlays=[],
            mode="server",
        )
    )

    assert channel_urls(runtime) == urls


# --- Direct over IPv6 ---

LIVE_IPV6 = {
    "enp1s0": ["fd00:8::1/64"],
    "enp2s0": ["2001:db8::7/64", "2001:db8::8/64"],
    "wt0": ["fd7a:115c::5/48"],
}


def ipv6_box(monkeypatch, *, is_direct: bool, is_relay: bool = True):
    runtime = relay_box(
        monkeypatch,
        OverlayRelayConfig(
            is_enabled=is_relay, host="vps.example.org", account="r", key_id="k"
        ),
    )
    direct = OverlayDirectConfig(
        is_enabled=is_direct, public_host="2001:db8::99", public_port=443
    )
    monkeypatch.setattr(channel_addresses, "read_direct", lambda: direct)
    asked = []

    def held():
        asked.append(True)
        return {name: list(addresses) for name, addresses in LIVE_IPV6.items()}

    monkeypatch.setattr(channel_addresses, "device_ipv6_addresses", held)
    return runtime, asked


def test_direct_puts_each_groups_ipv6_addresses_after_its_ipv4_ones(live, monkeypatch):
    runtime, _ = ipv6_box(monkeypatch, is_direct=True)

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://[fd00:8::1]:8443",
        "tcp://203.0.113.7:8443",
        "tcp://[2001:db8::7]:8443",
        "tcp://[2001:db8::8]:8443",
        "tcp://[2001:db8::99]:443",
        "tcp://vps.example.org:8443",
    ]


def test_without_direct_urls_hold_ipv4_alone_and_ipv6_is_not_read(live, monkeypatch):
    runtime, asked = ipv6_box(monkeypatch, is_direct=False)

    assert channel_urls(runtime) == [
        "tcp://192.168.8.1:8443",
        "tcp://vps.example.org:8443",
    ]
    assert asked == []


def test_an_exposed_overlays_ipv6_address_is_not_direct_s(live, monkeypatch):
    runtime, _ = ipv6_box(monkeypatch, is_direct=True, is_relay=False)
    runtime._network = network_config(
        lan_entry("enp1s0", address="192.168.8.1"),
        overlays=[{"provider": "netbird", "is_enabled": True, "is_exposed": True}],
    ).with_overlay_devices({"netbird": ["wt0"]})

    urls = channel_urls(runtime)

    assert "tcp://[fd7a:115c::5]:8443" not in urls
    assert urls[:3] == [
        "tcp://192.168.8.1:8443",
        "tcp://100.88.178.129:8443",
        "tcp://[fd00:8::1]:8443",
    ]


def test_an_interface_with_ipv6_alone_is_named_by_it(live, monkeypatch):
    runtime, _ = ipv6_box(monkeypatch, is_direct=True, is_relay=False)
    monkeypatch.setattr(
        channel_addresses, "device_addresses", lambda: {"enp1s0": "192.168.8.1/24"}
    )

    assert channel_urls(runtime)[:4] == [
        "tcp://192.168.8.1:8443",
        "tcp://[fd00:8::1]:8443",
        "tcp://[2001:db8::7]:8443",
        "tcp://[2001:db8::8]:8443",
    ]


# --- each address once, however it is spelled ---


@pytest.mark.parametrize(
    ("host", "url"),
    [
        ("hub.example.org", "tcp://hub.example.org:443"),
        ("Hub.Example.ORG", "tcp://hub.example.org:443"),
        ("203.0.113.7", "tcp://203.0.113.7:443"),
        ("2001:db8::7", "tcp://[2001:db8::7]:443"),
        ("2001:DB8:0:0::7", "tcp://[2001:db8::7]:443"),
    ],
)
def test_a_url_spells_each_address_one_way(host, url):
    assert channel_url(host, 443) == url


@pytest.mark.parametrize(
    "public_host", ["203.0.113.7", "2001:DB8:0:0::7", "2001:db8::7"]
)
def test_a_public_address_that_is_an_interface_s_is_listed_once(
    live, monkeypatch, public_host
):
    runtime, _ = ipv6_box(monkeypatch, is_direct=True, is_relay=False)
    direct = OverlayDirectConfig(
        is_enabled=True, public_host=public_host, public_port=8443
    )
    monkeypatch.setattr(channel_addresses, "read_direct", lambda: direct)

    urls = channel_urls(runtime)
    added = direct_urls(runtime, direct)

    assert urls == [
        "tcp://192.168.8.1:8443",
        "tcp://[fd00:8::1]:8443",
        "tcp://203.0.113.7:8443",
        "tcp://[2001:db8::7]:8443",
        "tcp://[2001:db8::8]:8443",
    ]
    assert added == urls[1:]
