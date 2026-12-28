"""The Network tab's API, with the machine underneath it replaced by a stub.

Nothing here reads ``config/`` or touches an interface. The runtime is a fake
holding the configuration in memory, and the link reader answers from a
dictionary, so the whole request path — validation, the plan, the view — is
exercised without the suite being able to reconfigure the box it runs on.

The validations are the point. Each one stands between a saved form and a
gateway that has stopped being reachable.
"""

import socket

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.router.connections import (
    RouterConnection,
    RouterConnectionSet,
)
from neutrino_hub.modules.router.credentials import RouterCredentialReader
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.router import link_status
from neutrino_hub.modules.router.link_status import LINK_KIND_WIFI, RouterLinkStatus
from neutrino_hub.system import windows_net
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import network as network_router

from tests.conftest import (
    FakeIphlpapiTables,
    FakePsutil,
    StubLinkStatus,
    lan_entry,
    unlock_vault,
    link,
    wan_entry,
)

UPSTREAM_GATEWAY = "198.51.100.129"
# What each uplink's DHCP lease names as its resolvers.
LEASE_DNS = {"enp2s0": ["198.51.100.129", "223.5.5.5"]}


class FakeDhcpClient:
    """The lease client, answering from :data:`LEASE_DNS`."""

    def __init__(self, *, interface: str):
        self._interface = interface

    def lease_dns(self) -> list[str]:
        return list(LEASE_DNS.get(self._interface, []))


class FakeRuntime:
    """Just the parts of :class:`PanelRuntime` the Network routes reach for."""

    def __init__(self, config: RouterNetworkConfig, status: StubLinkStatus):
        self._config = config
        self._status = status
        self._connections = RouterConnectionSet()
        self.applied: list[str | None] = []
        self.device_address: dict[str, str] = {}
        self.overlay_devices: dict = {}

    def network(self) -> RouterNetworkConfig:
        return RouterNetworkConfig.from_dict(
            self._config.to_dict()
        ).with_overlay_devices(self.overlay_devices)

    def write_network(self, config: RouterNetworkConfig) -> None:
        self._config = config

    def connections(self) -> RouterConnectionSet:
        return RouterConnectionSet.from_dict(self._connections.to_dict())

    def write_connections(self, connections: RouterConnectionSet) -> None:
        self._connections = connections

    def link_status(self) -> StubLinkStatus:
        return self._status

    async def converge_network(self, *, only: str | None = None) -> str:
        self.applied.append(only)
        return "applied"


@pytest.fixture
def box(monkeypatch, tmp_path):
    """A gateway with a wired uplink, a wired LAN, and an idle radio."""
    unlock_vault(monkeypatch, tmp_path)
    config = RouterNetworkConfig.from_dict(
        {
            "interfaces": [
                wan_entry("enp2s0"),
                lan_entry("enp1s0", address="192.168.100.1"),
                {"name": "wlp3s0", "role": "disabled"},
            ]
        }
    )
    status = StubLinkStatus(
        links=[
            link("enp2s0", address="198.51.100.203/25"),
            link("enp1s0", address="192.168.100.1/24", speed_mbps=2500),
            link("wlp3s0", kind=LINK_KIND_WIFI, is_up=False, speed_mbps=None),
        ],
        gateways={"enp2s0": UPSTREAM_GATEWAY},
    )
    runtime = FakeRuntime(config, status)

    # The routes build a reader of their own in a couple of places rather than
    # taking the runtime's, so the class itself is swapped for the stub.
    monkeypatch.setattr(
        network_router, "RouterLinkStatus", lambda: runtime.link_status()
    )
    # Leaving a mode hands the machine back, which flushes the firewall and
    # stops every unit: the machine here is a dictionary, and a test that
    # wants to see the hand-back swaps this for a recorder of its own.
    monkeypatch.setattr(network_router, "hand_back", lambda network: [])
    monkeypatch.setattr(network_router, "admin_up_interfaces", lambda: {"wt0"})
    monkeypatch.setattr(network_router, "RouterDhcpClient", FakeDhcpClient)
    monkeypatch.setattr(network_router, "device_held_addresses", lambda: dict(HELD))

    app = FastAPI()
    app.include_router(network_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime, status


# What the box's ports hold now, both families.
HELD = {
    "enp2s0": ["198.51.100.203/25", "2001:db8:2::3/64", "fe80::3/64"],
    "enp1s0": ["192.168.100.1/24", "fd00:100::1/64", "fe80::1/64"],
    "wt0": ["100.88.178.129/16"],
}


def settings_of(client, name: str) -> dict:
    payload = client.get("/api/hub/network").json()
    for entry in payload["interfaces"]:
        if entry["settings"]["name"] == name:
            return entry["settings"]
    raise AssertionError(f"no interface {name} in the view")


# --- Reading ----------------------------------------------------------------


def test_the_view_reports_every_interface_with_its_live_state(box):
    client, _, _ = box

    payload = client.get("/api/hub/network").json()

    names = {entry["settings"]["name"] for entry in payload["interfaces"]}
    assert names == {"enp1s0", "enp2s0", "wlp3s0"}
    assert payload["default_gateway"] == UPSTREAM_GATEWAY
    assert payload["uplink_policy"] == "failover"


def test_the_view_carries_the_plan_the_gateway_made(box):
    client, _, _ = box

    payload = client.get("/api/hub/network").json()

    assert len(payload["lines"]) == 1
    member = payload["lines"][0]["members"][0]
    assert member["name"] == "enp2s0"
    assert member["is_active"]
    assert member["reason"]


def test_an_interface_with_no_lan_address_is_offered_a_free_subnet(box):
    """Picking a subnet has a right answer nobody wants to work out by hand."""
    client, _, _ = box

    proposed = settings_of(client, "wlp3s0")["lan"]

    assert proposed["address"] not in ("", "192.168.100.1")
    assert proposed["dhcp_range_start"].startswith(
        proposed["address"].rsplit(".", 1)[0]
    )


# --- Saving -----------------------------------------------------------------


def test_saving_an_interface_applies_only_that_one(box):
    """One interface at a time, so a mistake in the Wi-Fi cannot drop the LAN."""
    client, runtime, _ = box
    draft = settings_of(client, "wlp3s0")
    draft["role"] = "wan"

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 200
    assert runtime.applied == ["wlp3s0"]
    assert runtime.network().interface("wlp3s0").is_wan


def test_changing_the_policy_reapplies_everything(box):
    client, runtime, _ = box

    response = client.post(
        "/api/hub/network/set",
        json={"is_ssh_from_wan_allowed": False, "uplink_policy": "balance"},
    )

    assert response.status_code == 200
    assert runtime.network().uplink_policy == "balance"
    assert runtime.applied == [None]


def test_an_unknown_policy_is_refused(box):
    client, _, _ = box

    response = client.post(
        "/api/hub/network/set",
        json={"is_ssh_from_wan_allowed": True, "uplink_policy": "round_robin"},
    )

    assert response.status_code == 400


# --- Validations that keep the box reachable --------------------------------


def test_a_dhcp_pool_may_not_swallow_the_gateway_address(box):
    """Handing a client the gateway's own address breaks the whole network."""
    client, _, _ = box
    draft = settings_of(client, "enp1s0")
    draft["lan"]["dhcp_range_start"] = "192.168.100.1"

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "dhcp_range_holds_gateway"


def test_a_dhcp_pool_must_lie_inside_its_own_network(box):
    client, _, _ = box
    draft = settings_of(client, "enp1s0")
    draft["lan"]["dhcp_range_start"] = "10.0.0.10"
    draft["lan"]["dhcp_range_end"] = "10.0.0.20"

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400


def test_two_served_networks_may_not_overlap(box):
    """Overlapping LANs leave clients on either with an ambiguous route."""
    client, _, _ = box
    draft = settings_of(client, "wlp3s0")
    draft["role"] = "lan"
    draft["lan"].update(
        {
            "address": "192.168.100.9",
            "dhcp_range_start": "192.168.100.20",
            "dhcp_range_end": "192.168.100.30",
        }
    )
    draft["wifi"]["ap_ssid"] = "neutrino"
    draft["wifi"]["ap_passphrase"] = "hunter2hunter2"

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "lan_subnet_overlaps"


def test_an_access_point_needs_a_usable_passphrase(box):
    """There is no open option: an open access point is an open route in."""
    client, _, _ = box
    draft = settings_of(client, "wlp3s0")
    draft["role"] = "lan"
    draft["wifi"]["ap_ssid"] = "neutrino"
    draft["wifi"]["ap_passphrase"] = "short"

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "access_point_passphrase_length",
        "params": {"minimum": 8, "maximum": 63},
    }


def test_a_static_uplink_gateway_must_sit_in_its_own_subnet(box):
    client, _, _ = box
    draft = settings_of(client, "enp2s0")
    draft["wan"].update(
        {
            "method": "static",
            "address": "10.0.0.5",
            "prefix_len": 24,
            "gateway": "10.9.9.1",
        }
    )

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "uplink_gateway_outside"


def link_of(client, name: str) -> dict:
    payload = client.get("/api/hub/network").json()
    for entry in payload["interfaces"]:
        if entry["settings"]["name"] == name:
            return entry["link"]
    raise AssertionError(f"no interface {name} in the view")


def test_a_dhcp_uplink_shows_the_resolvers_its_lease_names(box):
    client, _, _ = box

    assert link_of(client, "enp2s0")["lease_dns"] == LEASE_DNS["enp2s0"]
    assert link_of(client, "enp1s0")["lease_dns"] == []


def test_a_static_uplink_shows_no_lease_and_keeps_its_resolver_rows(box):
    client, runtime, _ = box
    draft = settings_of(client, "enp2s0")
    rows = [
        {"address": "198.51.100.129", "port": 53},
        {"address": "192.0.2.53", "port": 5353},
    ]
    draft["wan"].update(
        {
            "method": "static",
            "address": "198.51.100.203",
            "prefix_len": 25,
            "gateway": UPSTREAM_GATEWAY,
            "dns": rows,
        }
    )

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 200
    assert runtime.network().interface("enp2s0").wan.dns == rows
    assert settings_of(client, "enp2s0")["wan"]["dns"] == rows
    assert link_of(client, "enp2s0")["lease_dns"] == []


@pytest.mark.parametrize(
    ("row", "code"),
    [
        ({"address": "dns.example.net", "port": 53}, "resolver_address_invalid"),
        ({"address": "192.0.2.53", "port": 0}, "port_out_of_range"),
    ],
)
def test_a_static_uplink_resolver_that_cannot_be_asked_is_refused(box, row, code):
    client, _, _ = box
    draft = settings_of(client, "enp2s0")
    draft["wan"].update(
        {
            "method": "static",
            "address": "198.51.100.203",
            "prefix_len": 25,
            "gateway": UPSTREAM_GATEWAY,
            "dns": [row],
        }
    )

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == code


def test_a_static_uplink_without_a_gateway_is_refused(box):
    client, _, _ = box
    draft = settings_of(client, "enp2s0")
    draft["wan"].update(
        {"method": "static", "address": "10.0.0.5", "prefix_len": 24, "gateway": None}
    )

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400


def test_a_radio_without_access_point_mode_cannot_serve_a_network(box):
    """Refused up front rather than at the moment the access point fails to start."""
    client, runtime, status = box
    status._links = [
        (
            entry
            if entry.name != "wlp3s0"
            else link("wlp3s0", kind=LINK_KIND_WIFI, is_up=False, is_ap_capable=False)
        )
        for entry in status._links
    ]
    draft = settings_of(client, "wlp3s0")
    draft["role"] = "lan"
    draft["wifi"]["ap_ssid"] = "neutrino"
    draft["wifi"]["ap_passphrase"] = "hunter2hunter2"

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "interface_not_ap_capable"
    assert runtime.applied == []


def test_a_valid_access_point_is_accepted(box):
    client, runtime, _ = box
    draft = settings_of(client, "wlp3s0")
    draft["role"] = "lan"
    draft["wifi"]["ap_ssid"] = "neutrino"
    draft["wifi"]["ap_passphrase"] = "hunter2hunter2"

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 200
    assert runtime.network().interface("wlp3s0").is_lan


@pytest.mark.parametrize(
    ("band", "country_code"),
    [("a", ""), ("bg", "de"), ("bg", "D1"), ("a", "DEU")],
    ids=["5 GHz with no country", "lower case", "a digit", "three letters"],
)
def test_an_access_point_s_country_is_two_capitals_and_5_ghz_needs_one(
    box, band, country_code
):
    """Which 5 GHz channels a radio may use is set by its country's law."""
    client, _, _ = box
    draft = settings_of(client, "wlp3s0")
    draft["role"] = "lan"
    draft["wifi"].update(
        {
            "ap_ssid": "neutrino",
            "ap_passphrase": "hunter2hunter2",
            "ap_band": band,
            "ap_country_code": country_code,
        }
    )

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "network_invalid",
        "params": {"field": "country_code", "name": "wlp3s0"},
    }


def test_5_ghz_with_a_country_is_stored(box):
    client, runtime, _ = box
    draft = settings_of(client, "wlp3s0")
    draft["role"] = "lan"
    draft["wifi"].update(
        {
            "ap_ssid": "neutrino",
            "ap_passphrase": "hunter2hunter2",
            "ap_band": "a",
            "ap_country_code": "DE",
        }
    )

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 200
    stored = runtime.network().interface("wlp3s0").wifi
    assert (stored.ap_band, stored.ap_country_code) == ("a", "DE")


# --- Warnings ---------------------------------------------------------------


def test_two_uplinks_on_one_segment_produce_no_warning(box):
    """The planner already groups them, so there is nothing left to warn about."""
    client, runtime, status = box
    config = runtime.network()
    config.replace(
        RouterNetworkConfig.from_dict({"interfaces": [wan_entry("wlp3s0")]}).interfaces[
            0
        ]
    )
    runtime.write_network(config)
    status._links = [
        (
            entry
            if entry.name != "wlp3s0"
            else link("wlp3s0", kind=LINK_KIND_WIFI, address="198.51.100.197/25")
        )
        for entry in status._links
    ]
    status._gateways["wlp3s0"] = UPSTREAM_GATEWAY

    payload = client.get("/api/hub/network").json()

    assert payload["warnings"] == []
    assert len(payload["lines"]) == 1
    assert payload["lines"][0]["is_shared"]


def test_an_uplink_sharing_a_segment_with_a_served_lan_is_flagged(box):
    """The gateway cannot both hand out addresses on a network and be a client of it."""
    client, _, status = box
    status._links = [
        entry if entry.name != "enp2s0" else link("enp2s0", address="192.168.100.50/24")
        for entry in status._links
    ]

    payload = client.get("/api/hub/network").json()

    assert len(payload["warnings"]) == 1
    assert "192.168.100.0/24" in payload["warnings"][0]


def test_pinning_an_uplink_primary_unpins_the_previous_one(box):
    """ "Prefer this one" is exclusive: the panel is not the only thing that PUTs."""
    client, runtime, _ = box
    config = runtime.network()
    config.replace(
        RouterNetworkConfig.from_dict(
            {"interfaces": [wan_entry("enp2s0", intent="primary")]}
        ).interfaces[0]
    )
    config.replace(
        RouterNetworkConfig.from_dict({"interfaces": [wan_entry("wlp3s0")]}).interfaces[
            0
        ]
    )
    runtime.write_network(config)

    draft = settings_of(client, "wlp3s0")
    draft["role"] = "wan"
    draft["wan"]["intent"] = "primary"
    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 200
    saved = runtime.network()
    assert saved.interface("wlp3s0").wan.is_pinned_primary
    assert saved.interface("enp2s0").wan.intent == "auto"


# --- A machine the hub is a guest on -----------------------------------------


@pytest.fixture
def guest_box(monkeypatch, tmp_path):
    """A VPS: one port, addressed by whatever built the image, not by us."""
    unlock_vault(monkeypatch, tmp_path)
    config = RouterNetworkConfig.from_dict(
        {
            "mode": "server",
            "interfaces": [{"name": "enp1s0", "role": "disabled", "is_exposed": True}],
        }
    )
    status = StubLinkStatus(
        links=[link("enp1s0", address="198.51.100.7/24")],
        gateways={"enp1s0": UPSTREAM_GATEWAY},
    )
    runtime = FakeRuntime(config, status)
    monkeypatch.setattr(
        network_router, "RouterLinkStatus", lambda: runtime.link_status()
    )
    monkeypatch.setattr(network_router, "hand_back", lambda network: [])
    monkeypatch.setattr(network_router, "admin_up_interfaces", lambda: {"wt0"})
    monkeypatch.setattr(network_router, "RouterDhcpClient", FakeDhcpClient)
    monkeypatch.setattr(
        network_router,
        "device_held_addresses",
        lambda: {"enp1s0": ["198.51.100.7/24", "2001:db8:7::7/64"]},
    )

    app = FastAPI()
    app.include_router(network_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime, status


def test_the_view_says_the_box_does_not_address_its_own_ports(guest_box):
    client, _, _ = guest_box

    assert client.get("/api/hub/network").json()["is_addressing_owned"] is False


def test_the_view_reports_which_mode_the_box_is_in(guest_box):
    client, _, _ = guest_box

    assert client.get("/api/hub/network").json()["mode"] == "server"


@pytest.mark.feature("proxy")
def test_the_view_offers_every_mode(guest_box, monkeypatch):
    """Switching asks for no port, so there is nothing a machine can be too
    small for: a router on one wire is a router whose port is a trunk."""
    client, _, _ = guest_box
    monkeypatch.setattr(network_router, "hub_os", lambda: "linux")

    offered = [mode["key"] for mode in client.get("/api/hub/network").json()["modes"]]

    assert offered == ["server", "side_gateway", "router"]


@pytest.mark.parametrize("system", ["darwin", "windows"])
def test_outside_linux_the_view_offers_server_alone(guest_box, monkeypatch, system):
    client, _, _ = guest_box
    monkeypatch.setattr(network_router, "hub_os", lambda: system)

    view = client.get("/api/hub/network").json()

    assert view["hub_os"] == system
    assert [mode["key"] for mode in view["modes"]] == ["server"]


def test_on_linux_the_view_names_the_system(guest_box, monkeypatch):
    client, _, _ = guest_box
    monkeypatch.setattr(network_router, "hub_os", lambda: "linux")

    assert client.get("/api/hub/network").json()["hub_os"] == "linux"


@pytest.mark.parametrize("system", ["darwin", "windows"])
def test_outside_linux_a_routing_mode_is_refused(guest_box, monkeypatch, system):
    client, _, _ = guest_box
    monkeypatch.setattr(network_router, "hub_os", lambda: system)

    response = client.post("/api/hub/network/mode/set", json={"mode": "router"})

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "network_mode_unknown",
        "params": {"mode": "router"},
    }


def test_a_save_cannot_change_whether_an_interface_answers(guest_box):
    """Exposure is written by the panel that shows every interface at once,
    so a body claiming otherwise is a stale client."""
    client, runtime, _ = guest_box
    draft = settings_of(client, "enp1s0")
    draft["is_ipv4_exposed"] = False
    draft["is_ipv6_exposed"] = False

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 200
    saved = runtime.network().interface("enp1s0")
    assert saved.is_ipv4_exposed and saved.is_ipv6_exposed


def test_closing_every_interface_is_allowed(guest_box):
    """It leaves the box reachable over the overlay and nowhere else, which is
    a posture somebody may want and the firewall is the only thing that has to
    understand it."""
    client, runtime, _ = guest_box

    response = client.post("/api/hub/network/set", json=_options(exposed=[]))

    assert response.status_code == 200
    assert runtime.network().exposed_device_names("ipv4") == []
    assert runtime.network().exposed_device_names("ipv6") == []


def test_an_interface_this_machine_does_not_have_cannot_be_opened(guest_box):
    client, _, _ = guest_box

    response = client.post("/api/hub/network/set", json=_options(exposed=["enp9s0"]))

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "interface_not_on_machine"


def test_the_view_lists_every_overlay_this_box_is_a_member_of(box, monkeypatch):
    client, _, _ = box
    monkeypatch.setattr(
        network_router, "device_addresses", lambda: {"wt0": "100.88.178.129/16"}
    )

    overlays = client.get("/api/hub/network").json()["overlays"]

    assert overlays == [
        {
            "provider": "netbird",
            "title": "NetBird",
            "address": "100.88.178.129",
            "is_exposed": True,
            "device_count": 0,
        }
    ]


def test_an_overlay_that_is_not_up_is_listed_with_no_address(box, monkeypatch):
    """It is still configured, and hiding the row would leave the switch
    nowhere while the daemon is restarting."""
    client, _, _ = box
    monkeypatch.setattr(network_router, "device_addresses", dict)

    (overlay,) = client.get("/api/hub/network").json()["overlays"]

    assert overlay["address"] == ""


def console_easytier(runtime, devices: list) -> None:
    """The box on EasyTier in console mode, its device found as given."""
    runtime._config = RouterNetworkConfig.from_dict(
        {**runtime._config.to_dict(), "overlays": [{"provider": "easytier"}]}
    )
    runtime.overlay_devices = {"easytier": devices}


def test_a_console_overlay_reads_its_state_from_the_device_found(box, monkeypatch):
    """The engine names its own device in console mode; the row follows the
    one the loaded ruleset names, and an entry with no stored value is open."""
    client, runtime, _ = box
    console_easytier(runtime, ["tun0"])
    monkeypatch.setattr(
        network_router, "device_addresses", lambda: {"tun0": "10.144.0.2/16"}
    )
    monkeypatch.setattr(network_router, "admin_up_interfaces", lambda: {"tun0"})

    (overlay,) = client.get("/api/hub/network").json()["overlays"]

    assert overlay["address"] == "10.144.0.2"
    assert overlay["is_exposed"] is True


def test_a_console_overlay_whose_device_is_down_is_not_up(box, monkeypatch):
    client, runtime, _ = box
    console_easytier(runtime, ["tun0"])
    monkeypatch.setattr(
        network_router, "device_addresses", lambda: {"tun0": "10.144.0.2/16"}
    )
    monkeypatch.setattr(network_router, "admin_up_interfaces", set)

    (overlay,) = client.get("/api/hub/network").json()["overlays"]

    assert overlay["address"] == ""


def test_a_console_overlay_with_no_device_found_is_not_up(box, monkeypatch):
    """An interface called easytier is not the console network's."""
    client, runtime, _ = box
    console_easytier(runtime, [])
    monkeypatch.setattr(
        network_router, "device_addresses", lambda: {"easytier": "10.144.0.2/16"}
    )
    monkeypatch.setattr(network_router, "admin_up_interfaces", lambda: {"easytier"})

    (overlay,) = client.get("/api/hub/network").json()["overlays"]

    assert overlay["address"] == ""


def test_a_row_counts_the_devices_reaching_the_hub_across_it(box, monkeypatch):
    """What closing it would end, so the warning can say so before the press
    rather than after it."""
    client, runtime, _ = box
    monkeypatch.setattr(
        network_router, "device_addresses", lambda: {"wt0": "100.88.178.129/16"}
    )
    runtime.device_address = {
        "one": "100.88.4.9",
        "two": "100.88.7.2",
        "three": "192.168.100.40",
        "four": "",
    }

    runtime.device_address["five"] = "fd00:100::42"

    view = client.get("/api/hub/network").json()
    served = next(
        entry for entry in view["interfaces"] if entry["settings"]["name"] == "enp1s0"
    )

    assert view["overlays"][0]["device_count"] == 2
    assert served["ipv4_segment"]["device_count"] == 1
    assert served["ipv6_segment"]["device_count"] == 1


def test_each_interface_shows_its_two_segments_and_their_switches(box):
    """Each segment holds the networks the interface holds now, closed or
    exposed; the switches are the interface's own two."""
    client, _, _ = box

    rows = {
        entry["settings"]["name"]: entry
        for entry in client.get("/api/hub/network").json()["interfaces"]
    }

    assert rows["enp1s0"]["ipv4_segment"]["networks"] == ["192.168.100.0/24"]
    assert rows["enp1s0"]["ipv6_segment"]["networks"] == [
        "fd00:100::/64",
        "fe80::/64",
    ]
    assert rows["enp2s0"]["ipv4_segment"]["networks"] == ["198.51.100.128/25"]
    assert (
        rows["enp1s0"]["settings"]["is_ipv4_exposed"],
        rows["enp1s0"]["settings"]["is_ipv6_exposed"],
        rows["enp2s0"]["settings"]["is_ipv4_exposed"],
        rows["enp2s0"]["settings"]["is_ipv6_exposed"],
    ) == (True, True, False, False)
    assert "is_exposed" not in rows["enp1s0"]["settings"]


def test_each_family_is_written_by_its_own_list(box):
    client, runtime, _ = box

    response = client.post(
        "/api/hub/network/set",
        json=_options(exposed=["enp1s0"], ipv6=["enp2s0"]),
    )

    assert response.status_code == 200
    network = runtime.network()
    assert network.exposed_device_names("ipv4") == ["enp1s0"]
    assert network.exposed_device_names("ipv6") == ["enp2s0"]


def test_a_write_naming_one_family_leaves_the_other_alone(box):
    client, runtime, _ = box

    response = client.post(
        "/api/hub/network/set",
        json={
            "uplink_policy": "failover",
            "is_inter_lan_allowed": True,
            "ipv6_exposed_interfaces": [],
        },
    )

    assert response.status_code == 200
    network = runtime.network()
    assert network.exposed_device_names("ipv4") == ["enp1s0"]
    assert network.exposed_device_names("ipv6") == []


def test_an_overlay_closes_and_reopens_through_the_same_write(box):
    client, runtime, _ = box

    closed = client.post(
        "/api/hub/network/set", json=_options(exposed=["enp1s0"], overlays=[])
    )
    assert closed.status_code == 200
    assert runtime.network().exposed_overlay_device_names == []

    reopened = client.post(
        "/api/hub/network/set", json=_options(exposed=["enp1s0"], overlays=["netbird"])
    )
    assert reopened.status_code == 200
    assert runtime.network().exposed_overlay_device_names == ["wt0"]


def test_a_write_that_says_nothing_about_overlays_leaves_them_alone(box):
    """A caller that has never heard of overlays must not be able to cut the
    way back into this box by not mentioning them."""
    client, runtime, _ = box

    response = client.post(
        "/api/hub/network/set",
        json={
            "uplink_policy": "failover",
            "is_inter_lan_allowed": True,
            "ipv4_exposed_interfaces": ["enp1s0"],
            "ipv6_exposed_interfaces": ["enp1s0"],
        },
    )

    assert response.status_code == 200
    assert runtime.network().exposed_overlay_device_names == ["wt0"]


def test_a_mode_that_is_not_one_of_them_is_refused(box):
    client, _, _ = box

    response = client.post("/api/hub/network/mode/set", json={"mode": "one_arm_router"})

    assert response.status_code == 400


def test_becoming_a_router_takes_the_machine_over(guest_box):
    """And leaves the roles to the interface panel: the mode says the hub
    addresses this machine, not what each port is for."""
    client, runtime, _ = guest_box

    response = client.post("/api/hub/network/mode/set", json={"mode": "router"})

    assert response.status_code == 200
    saved = runtime.network()
    assert saved.mode == "router"
    assert saved.is_addressing_owned
    assert saved.interface("enp1s0").is_disabled


def test_becoming_a_router_keeps_the_roles_a_router_had(box):
    """Nothing about the wiring changes when the mode is re-read; only the
    modes that cannot hold a role take one away."""
    client, runtime, _ = box
    client.post("/api/hub/network/mode/set", json={"mode": "server"})

    client.post("/api/hub/network/mode/set", json={"mode": "router"})

    assert {entry.role for entry in runtime.network().interfaces} == {"disabled"}


def test_becoming_a_router_drops_the_upstream_router_a_side_gateway_left(
    guest_box,
):
    """A router's way out is an uplink, and the panel has no field for a
    served network's own router outside the side-gateway mode."""
    client, runtime, _ = guest_box
    client.post("/api/hub/network/mode/set", json={"mode": "side_gateway"})

    client.post("/api/hub/network/mode/set", json={"mode": "router"})

    saved = runtime.network().interface("enp1s0")
    assert saved.lan.upstream_gateway is None


def test_becoming_a_server_hands_the_machine_back(box, monkeypatch):
    """Leaving the router mode has to give the interfaces back to whatever ran
    the machine before. Without it the box keeps the addresses it was given,
    frozen, with nothing renewing the lease."""
    handed: list = []
    monkeypatch.setattr(
        network_router, "hand_back", lambda network: handed.append(network.mode) or []
    )
    client, runtime, _ = box

    response = client.post("/api/hub/network/mode/set", json={"mode": "server"})

    assert response.status_code == 200
    assert handed == ["server"]
    saved = runtime.network()
    assert saved.mode == "server"
    assert not saved.is_addressing_owned
    assert {entry.role for entry in saved.interfaces} == {"disabled"}


def test_a_machine_already_a_guest_is_not_handed_back_again(guest_box, monkeypatch):
    handed: list = []
    monkeypatch.setattr(
        network_router, "hand_back", lambda network: handed.append(network) or []
    )
    client, _, _ = guest_box

    client.post("/api/hub/network/mode/set", json={"mode": "side_gateway"})

    assert handed == []


def test_a_side_gateway_answers_on_the_network_it_joined(guest_box):
    """It is where the panel and DNS are reached. A served network the input
    chain drops on is one the devices told to use it cannot resolve through."""
    client, runtime, _ = guest_box

    client.post("/api/hub/network/mode/set", json={"mode": "side_gateway"})

    joined = runtime.network().interface("enp1s0")
    assert joined.is_ipv4_exposed and joined.is_ipv6_exposed


def test_leaving_a_mode_with_trunks_takes_the_VLANs_with_it(box, monkeypatch):
    """Neither server nor side_gateway has trunks. A VLAN left behind as an entry claiming
    to be a physical port can never be deleted and its tag can never be made
    again."""
    removed: list = []
    monkeypatch.setattr(
        network_router, "remove_vlan_device", lambda name: removed.append(name) or []
    )
    client, runtime, _ = box
    client.post(
        "/api/hub/network/interface/set",
        json=dict(settings_of(client, "enp1s0"), role="split"),
    )
    assert any(entry.is_vlan for entry in runtime.network().interfaces)

    client.post("/api/hub/network/mode/set", json={"mode": "server"})

    saved = runtime.network()
    assert [entry.name for entry in saved.interfaces if entry.is_vlan] == []
    assert removed == ["enp1s0.main"]


@pytest.mark.feature("proxy")
def test_becoming_a_side_gateway_joins_the_network_it_is_already_on(guest_box):
    """The port carrying the way out is the network it forwards for, and the
    address it holds there is the one to keep: nobody types an address for a
    network somebody else runs."""
    client, runtime, _ = guest_box

    response = client.post("/api/hub/network/mode/set", json={"mode": "side_gateway"})

    assert response.status_code == 200
    joined = runtime.network().interface("enp1s0")
    assert joined.is_lan
    assert joined.lan.address == "198.51.100.7"
    assert joined.lan.upstream_gateway == UPSTREAM_GATEWAY
    assert not joined.lan.is_dhcp_enabled


def _options(
    *, exposed: list, ipv6: list | None = None, overlays: list | None = None
) -> dict:
    return {
        "uplink_policy": "failover",
        "is_inter_lan_allowed": True,
        "ipv4_exposed_interfaces": exposed,
        "ipv6_exposed_interfaces": exposed if ipv6 is None else ipv6,
        "exposed_overlays": ["netbird"] if overlays is None else overlays,
    }


def _read_only_from(monkeypatch, store, tmp_path) -> None:
    """Point the reader at one directory of this test's own making."""
    monkeypatch.setattr(
        network_router,
        "RouterCredentialReader",
        lambda: RouterCredentialReader(
            nm_dirs=(store,),
            iwd_dir=tmp_path / "none",
            wpa_dir=tmp_path / "none",
            netplan_dir=tmp_path / "none",
        ),
    )


def test_taking_the_machine_over_reads_the_wifi_it_already_knew(
    guest_box, tmp_path, monkeypatch
):
    """A box that has been somebody's laptop already has the passphrase on
    disk. Reading it is the difference between one that keeps working and one
    that asks for every network again."""
    client, runtime, _ = guest_box
    store = tmp_path / "system-connections"
    store.mkdir()
    (store / "home.nmconnection").write_text(
        "[connection]\ntype=wifi\n\n[wifi]\nssid=home-5g\n\n"
        "[wifi-security]\nkey-mgmt=wpa-psk\npsk=from-the-laptop\npsk-flags=0\n"
    )
    _read_only_from(monkeypatch, store, tmp_path)

    client.post("/api/hub/network/mode/set", json=_becoming_an_owner())

    known = runtime.connections().find("home-5g")
    assert known is not None
    assert known.psk == "from-the-laptop"
    assert known.source == "inherited:networkmanager"


def test_a_network_somebody_typed_is_not_replaced_by_one_that_was_found(
    guest_box, tmp_path, monkeypatch
):
    """Somebody typed that one. A decision is not overwritten by what was
    found lying about on the disk."""
    client, runtime, _ = guest_box
    typed = RouterConnectionSet(
        connections=[RouterConnection(ssid="home-5g", psk="what-i-typed")]
    )
    runtime.write_connections(typed)
    store = tmp_path / "system-connections"
    store.mkdir()
    (store / "home.nmconnection").write_text(
        "[connection]\ntype=wifi\n\n[wifi]\nssid=home-5g\n\n"
        "[wifi-security]\nkey-mgmt=wpa-psk\npsk=stale-one\npsk-flags=0\n"
    )
    _read_only_from(monkeypatch, store, tmp_path)

    client.post("/api/hub/network/mode/set", json=_becoming_an_owner())

    assert runtime.connections().find("home-5g").psk == "what-i-typed"


def _becoming_an_owner() -> dict:
    """The guest box being taken over."""
    return {"mode": "router"}


# --- the networks the box knows ---


def test_a_stored_passphrase_never_comes_back_out(box):
    """A listing says a network is known, never what its key is."""
    client, runtime, _ = box
    runtime.write_connections(
        RouterConnectionSet(
            connections=[RouterConnection(ssid="home", psk="hunter2hunter2")]
        )
    )

    payload = client.get("/api/hub/network/wifi_network").json()

    assert payload["networks"][0]["ssid"] == "home"
    assert payload["networks"][0]["has_secret"] is True
    assert "hunter2hunter2" not in response_text(payload)


def test_a_network_whose_key_is_elsewhere_says_so(box):
    """False is what makes the page ask for it once, rather than the radio
    failing to associate every time the network comes into range."""
    client, runtime, _ = box
    runtime.write_connections(
        RouterConnectionSet(
            connections=[
                RouterConnection(ssid="office", psk="", source="inherited:iwd")
            ]
        )
    )

    network = client.get("/api/hub/network/wifi_network").json()["networks"][0]

    assert network["has_secret"] is False
    assert network["source"] == "inherited:iwd"


def test_the_preferred_network_is_listed_first(box):
    client, runtime, _ = box
    runtime.write_connections(
        RouterConnectionSet(
            connections=[
                RouterConnection(ssid="guest", psk="x" * 12, priority=1),
                RouterConnection(ssid="home", psk="x" * 12, priority=10),
            ]
        )
    )

    names = [
        entry["ssid"]
        for entry in client.get("/api/hub/network/wifi_network").json()["networks"]
    ]

    assert names == ["home", "guest"]


def test_forgetting_a_network_removes_it(box, monkeypatch):
    client, runtime, _ = box
    monkeypatch.setattr(network_router, "_rerender_radios", lambda runtime, known: None)
    runtime.write_connections(
        RouterConnectionSet(connections=[RouterConnection(ssid="home", psk="x" * 12)])
    )

    response = client.post("/api/hub/network/wifi_network/leave", json={"ssid": "home"})

    assert response.status_code == 200
    assert response.json()["networks"] == []
    assert runtime.connections().find("home") is None


def test_forgetting_one_the_box_does_not_know_is_a_404(box):
    client, _, _ = box

    assert (
        client.post(
            "/api/hub/network/wifi_network/leave", json={"ssid": "never-seen"}
        ).status_code
        == 404
    )


class FakeSupplicant:
    """A radio's supplicant, started or not, answering a fixed scan."""

    is_running = False
    calls: list = []

    def __init__(self, *, interface):
        self.interface = interface

    def start(self):
        FakeSupplicant.calls.append("start")
        FakeSupplicant.is_running = True

    def wait_until_reachable(self):
        FakeSupplicant.calls.append("wait")

    def scan(self):
        FakeSupplicant.calls.append("scan")
        return [
            {
                "ssid": "home",
                "signal_percent": 80,
                "security": "WPA-PSK",
                "is_enterprise": False,
            }
        ]

    def joined_ssid(self):
        return None


@pytest.fixture
def idle_radio(box, monkeypatch):
    """The box's radio with no supplicant on it yet, and the scan recorded."""
    FakeSupplicant.is_running = False
    FakeSupplicant.calls = []
    written: list = []
    monkeypatch.setattr(network_router, "RouterWifiClient", FakeSupplicant)
    monkeypatch.setattr(
        network_router, "write_config", lambda name, known: written.append(name)
    )
    monkeypatch.setattr(
        network_router,
        "RouterWifiAccessPoint",
        lambda *, interface: type("Idle", (), {"is_running": False})(),
    )
    return box, written


def test_a_scan_on_a_radio_nobody_applied_starts_its_supplicant(idle_radio):
    """The scan is offered while the uplink role is still a draft, and a
    radio that has not been applied has no supplicant to run it."""
    (client, _, _), written = idle_radio

    payload = client.get("/api/hub/network/interface/wifi/scan?name=wlp3s0").json()

    assert FakeSupplicant.calls == ["start", "wait", "scan"]
    assert written == ["wlp3s0"]
    assert [entry["ssid"] for entry in payload["networks"]] == ["home"]


def test_a_scan_on_a_running_supplicant_only_waits_for_its_answer(idle_radio):
    (client, _, _), written = idle_radio
    FakeSupplicant.is_running = True

    client.get("/api/hub/network/interface/wifi/scan?name=wlp3s0")

    assert FakeSupplicant.calls == ["wait", "scan"]
    assert written == []


def test_a_radio_publishing_a_network_is_not_scanned(idle_radio, monkeypatch):
    """Starting a supplicant there would take the radio off everyone on it."""
    (client, _, _), written = idle_radio
    monkeypatch.setattr(
        network_router,
        "RouterWifiAccessPoint",
        lambda *, interface: type("Publishing", (), {"is_running": True})(),
    )

    response = client.get("/api/hub/network/interface/wifi/scan?name=wlp3s0")

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "interface_publishing"
    assert FakeSupplicant.calls == []


def test_a_supplicant_that_does_not_come_up_is_a_502(idle_radio, monkeypatch):
    (client, _, _), _ = idle_radio

    def never(self):
        raise TimeoutError("the supplicant on wlp3s0 did not start")

    monkeypatch.setattr(FakeSupplicant, "wait_until_reachable", never)

    response = client.get("/api/hub/network/interface/wifi/scan?name=wlp3s0")

    assert response.status_code == 502
    assert "did not start" in response.json()["detail"]["params"]["detail"]


def response_text(payload) -> str:
    import json

    return json.dumps(payload)


# --- values that are valid JSON and not valid settings ---


@pytest.mark.parametrize("prefix_len", [0, -1, 33, 128])
def test_a_mask_that_is_not_one_is_refused(box, prefix_len):
    """A /0 is not a network: `ip_network` takes it, and every containment
    check after it — the lease range, the upstream router — then passes on a
    subnet that is the whole internet."""
    client, _, _ = box
    draft = settings_of(client, "enp1s0")
    draft["lan"]["prefix_len"] = prefix_len

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400


@pytest.mark.parametrize("lease", ["", "forever", "12", "x", "12h\nlog-queries=1"])
def test_a_lease_time_dnsmasq_cannot_read_is_refused(box, lease):
    """It is written verbatim into `dhcp-range=`. A bad one is a generated
    file dnsmasq refuses to load, found at the restart after the ruleset has
    already been swapped; a newline in it is a directive somebody else chose."""
    client, _, _ = box
    draft = settings_of(client, "enp1s0")
    draft["lan"]["dhcp_lease_time"] = lease

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400


@pytest.mark.parametrize("mac", ["hello", "aa:bb:cc:dd:ee", "aa-bb-cc-dd-ee-ff-00"])
@pytest.mark.parametrize("role", ["wan", "lan", "disabled"])
def test_a_cloned_mac_that_is_not_one_is_refused(box, mac, role):
    """Checked whatever role is live. Every interface keeps all three settings
    blocks, and splitting a port copies them onto the untagged main, so a bad
    value parked under a role nobody is using is the value that gets applied
    the moment somebody selects it."""
    client, _, _ = box
    draft = dict(settings_of(client, "enp2s0"), role=role)
    draft["wan"]["cloned_mac"] = mac

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400


def test_an_interface_this_machine_does_not_have_is_refused(box):
    """The link reader answers for an unknown name with a blank entry, so
    validation used to pass for anything: what was written drew as a tab, had
    no VLAN block so it could never be deleted, and failed every apply."""
    client, _, _ = box
    draft = dict(settings_of(client, "enp1s0"), name="enp9s9")

    response = client.post("/api/hub/network/interface/set", json=draft)

    assert response.status_code == 400


@pytest.mark.feature("proxy")
def test_a_side_gateway_joins_a_network_even_with_no_route_out(box, monkeypatch):
    """With nothing carrying a default route — an uplink that is down, or a
    machine the panel has just taken every role from — picking no network at
    all leaves the mode with no panel to fix it from: the one control it
    offers is drawn from the network it joined."""
    client, runtime, status = box
    status.gateways = {}

    response = client.post("/api/hub/network/mode/set", json={"mode": "side_gateway"})

    assert response.status_code == 200
    joined = [entry for entry in runtime.network().interfaces if entry.is_lan]
    assert len(joined) == 1


# --- fixed addresses ---


def _lease(
    mac: str = "aa:bb:cc:dd:ee:ff", address: str = "192.168.100.50", name: str = ""
) -> dict:
    return {"mac_address": mac, "address": address, "name": name}


def _lease_options(*leases: dict) -> dict:
    return {
        "uplink_policy": "failover",
        "is_inter_lan_allowed": True,
        "static_leases": list(leases),
    }


@pytest.mark.parametrize(
    "leases, code",
    [
        ([_lease(mac="hello")], "static_lease_mac_invalid"),
        ([_lease(address="192.168.100")], "static_lease_address_invalid"),
        ([_lease(address="192.168.100.255")], "static_lease_address_invalid"),
        ([_lease(address="192.168.100.0")], "static_lease_address_invalid"),
        ([_lease(address="10.0.0.5")], "static_lease_outside"),
        ([_lease(address="192.168.100.1")], "static_lease_holds_gateway"),
        (
            [_lease(), _lease(mac="AA-BB-CC-DD-EE-FF", address="192.168.100.51")],
            "static_lease_duplicate",
        ),
        ([_lease(), _lease(mac="aa:bb:cc:dd:ee:fe")], "static_lease_duplicate"),
        ([_lease(name="bad name")], "static_lease_name_invalid"),
        ([_lease(name="a,dhcp-range=1")], "static_lease_name_invalid"),
    ],
)
def test_a_fixed_address_dnsmasq_could_not_give_is_refused(box, leases, code):
    """Each is a `dhcp-host` line dnsmasq would load and never honour, or
    one that hands a device the gateway's own address. The MAC is compared
    in the kernel's spelling, so a dashed uppercase one is the same MAC."""
    client, runtime, _ = box

    response = client.post("/api/hub/network/set", json=_lease_options(*leases))

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == code
    assert runtime.applied == []


def test_a_network_that_hands_out_no_leases_takes_no_fixed_address(box):
    """DNS-only on a network is no lease to give a MAC, whatever its subnet."""
    client, runtime, _ = box
    config = runtime.network()
    config.interface("enp1s0").lan.is_dhcp_enabled = False
    runtime.write_network(config)

    response = client.post("/api/hub/network/set", json=_lease_options(_lease()))

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "static_lease_outside"


def test_fixed_addresses_are_stored_whole_and_reapply_everything(box):
    """The MAC lands as the kernel spells it, an address inside the dynamic
    range is kept for that MAC, and the write re-renders dnsmasq through
    the same whole-box apply the routing switches take."""
    client, runtime, _ = box

    response = client.post(
        "/api/hub/network/set",
        json=_lease_options(
            _lease(mac="AA-BB-CC-DD-EE-FF", address="192.168.100.150", name="argon")
        ),
    )

    assert response.status_code == 200
    assert response.json()["static_leases"] == [
        {
            "mac_address": "aa:bb:cc:dd:ee:ff",
            "address": "192.168.100.150",
            "name": "argon",
        }
    ]
    stored = runtime.network().static_leases
    assert [(lease.mac_address, lease.address, lease.name) for lease in stored] == [
        ("aa:bb:cc:dd:ee:ff", "192.168.100.150", "argon")
    ]
    assert runtime.applied == [None]


def test_a_write_that_says_nothing_about_fixed_addresses_leaves_them_alone(box):
    client, runtime, _ = box
    assert (
        client.post("/api/hub/network/set", json=_lease_options(_lease())).status_code
        == 200
    )

    response = client.post(
        "/api/hub/network/set",
        json={"uplink_policy": "balance", "is_inter_lan_allowed": True},
    )

    assert response.status_code == 200
    assert [lease.address for lease in runtime.network().static_leases] == [
        "192.168.100.50"
    ]


def test_a_write_that_says_nothing_about_interfaces_leaves_the_exposure_alone(box):
    """A panel writing the list it owns must not close every interface by
    leaving the other list out."""
    client, runtime, _ = box
    assert runtime.network().exposed_device_names("ipv4") == ["enp1s0"]

    response = client.post(
        "/api/hub/network/set",
        json={"uplink_policy": "failover", "is_inter_lan_allowed": True},
    )

    assert response.status_code == 200
    assert runtime.network().exposed_device_names("ipv4") == ["enp1s0"]
    assert runtime.network().exposed_device_names("ipv6") == ["enp1s0"]


# --- A server on Windows, its interfaces read through psutil ---------------


@pytest.fixture
def windows_server(on_windows, monkeypatch):
    """A Windows hub: two configured adapters, one nobody named, and NetBird."""
    machine = FakePsutil()
    machine.addresses = {
        "Loopback Pseudo-Interface 1": [(socket.AF_INET, "127.0.0.1", "255.0.0.0")],
        "Ethernet Instance 0 2": [
            (FakePsutil.AF_LINK, "02-00-5E-10-00-02", None),
            (socket.AF_INET, "10.0.0.7", "255.255.255.0"),
        ],
        "Wi-Fi": [
            (FakePsutil.AF_LINK, "02-00-5E-10-00-03", None),
            (socket.AF_INET, "192.168.1.20", "255.255.255.0"),
        ],
        "Ethernet 3": [(socket.AF_INET, "172.16.0.2", "255.255.255.0")],
        "wt0": [(socket.AF_INET, "100.88.38.71", "255.255.0.0")],
    }
    machine.stats = {name: (True, 1000) for name in machine.addresses}
    monkeypatch.setattr(link_status, "psutil", machine)
    monkeypatch.setattr(windows_net, "_READER", FakeIphlpapiTables())
    config = RouterNetworkConfig.from_dict(
        {
            "mode": "server",
            "interfaces": [
                {"name": "Ethernet Instance 0 2", "is_exposed": True},
                {"name": "Wi-Fi", "is_exposed": False},
            ],
            "overlays": [{"provider": "netbird", "is_enabled": True}],
        }
    )
    runtime = FakeRuntime(config, RouterLinkStatus())
    runtime.overlay_devices = {"netbird": ["wt0"]}
    monkeypatch.setattr(network_router, "admin_up_interfaces", lambda: {"wt0"})
    monkeypatch.setattr(network_router, "RouterDhcpClient", FakeDhcpClient)

    app = FastAPI()
    app.include_router(network_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


def test_a_windows_server_lists_its_interfaces_and_whether_each_answers(
    windows_server,
):
    client, _ = windows_server

    view = client.get("/api/hub/network").json()

    assert view["hub_os"] == "windows"
    assert {
        entry["settings"]["name"]: (
            entry["settings"]["role"],
            entry["settings"]["is_ipv4_exposed"],
            entry["link"]["ipv4_address"],
        )
        for entry in view["interfaces"]
    } == {
        "Ethernet 3": ("disabled", True, "172.16.0.2/24"),
        "Ethernet Instance 0 2": ("disabled", True, "10.0.0.7/24"),
        "Wi-Fi": ("disabled", False, "192.168.1.20/24"),
    }
    assert [(row["provider"], row["address"]) for row in view["overlays"]] == [
        ("netbird", "100.88.38.71")
    ]


def test_closing_an_interface_nobody_named_stores_it_closed(windows_server):
    client, runtime = windows_server

    response = client.post(
        "/api/hub/network/set", json=_options(exposed=["Ethernet Instance 0 2"])
    )

    assert response.status_code == 200
    network = runtime.network()
    assert network.interface("Ethernet 3").has_exposed_segment is False
    assert network.interface("wt0") is None
    assert network.exposed_device_names("ipv4") == ["Ethernet Instance 0 2"]
    assert runtime.applied == [None]


def _rows(client) -> dict:
    view = client.get("/api/hub/network").json()
    return {row["settings"]["name"]: row for row in view["interfaces"]}


def test_on_linux_a_card_plugged_in_after_setup_is_shown_off_and_unsaved(guest_box):
    client, _, status = guest_box
    status._links = [*status._links, link("enp9s0", address="10.9.0.2/24")]

    rows = _rows(client)

    assert rows["enp9s0"]["is_unsaved"] is True
    assert rows["enp9s0"]["settings"]["is_ipv4_exposed"] is False
    assert rows["enp9s0"]["settings"]["is_ipv6_exposed"] is False
    assert rows["enp1s0"]["is_unsaved"] is False


def test_turning_the_new_card_on_saves_it_and_it_is_no_longer_unsaved(guest_box):
    client, runtime, status = guest_box
    status._links = [*status._links, link("enp9s0", address="10.9.0.2/24")]

    answer = client.post(
        "/api/hub/network/set",
        json={
            "uplink_policy": "failover",
            "is_inter_lan_allowed": False,
            "ipv4_exposed_interfaces": ["enp1s0", "enp9s0"],
            "exposed_overlays": [],
        },
    )

    assert answer.status_code == 200, answer.json()
    rows = _rows(client)
    assert rows["enp9s0"]["is_unsaved"] is False
    assert rows["enp9s0"]["settings"]["is_ipv4_exposed"] is True
    assert rows["enp9s0"]["settings"]["is_ipv6_exposed"] is False


@pytest.mark.parametrize("system", ["darwin", "win32"])
def test_outside_linux_a_new_adapter_is_in_use_at_once(guest_box, monkeypatch, system):
    from neutrino_hub.platforms import detect

    client, _, status = guest_box
    monkeypatch.setattr(detect.sys, "platform", system)
    status._links = [*status._links, link("Ethernet 3", address="10.9.0.2/24")]

    rows = _rows(client)

    assert rows["Ethernet 3"]["is_unsaved"] is False
    assert rows["Ethernet 3"]["settings"]["is_ipv4_exposed"] is True
    assert rows["Ethernet 3"]["settings"]["is_ipv6_exposed"] is True


# --- a router exposes no port with the role disabled ---


def _turned_on(roles: dict | None = None) -> dict:
    body = _options(exposed=["enp1s0", "enp10s0"], overlays=[])
    if roles is not None:
        body["interface_roles"] = roles
    return body


def _plug_in(status) -> None:
    status._links = [*status._links, link("enp10s0", address="10.9.0.2/24")]


@pytest.mark.parametrize("family", ["ipv4", "ipv6"])
def test_a_router_refuses_a_card_turned_on_with_no_role(box, family):
    """Either segment turned on asks for the role."""
    client, runtime, status = box
    _plug_in(status)
    body = _turned_on()
    other = "ipv6" if family == "ipv4" else "ipv4"
    body[f"{other}_exposed_interfaces"] = ["enp1s0"]

    response = client.post("/api/hub/network/set", json=body)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "network_invalid",
        "params": {"field": "role", "name": "enp10s0"},
    }
    assert runtime.network().interface("enp10s0") is None
    assert runtime.applied == []


def test_a_card_turned_on_as_an_uplink_is_written_with_its_role_and_applied(box):
    client, runtime, status = box
    _plug_in(status)

    response = client.post("/api/hub/network/set", json=_turned_on({"enp10s0": "wan"}))

    assert response.status_code == 200, response.json()
    stored = runtime.network().interface("enp10s0")
    assert (stored.role, stored.is_ipv4_exposed, stored.is_ipv6_exposed) == (
        "wan",
        True,
        True,
    )
    assert runtime.applied == [None]


def test_a_wired_card_turned_on_as_a_lan_takes_the_proposed_network(box):
    client, runtime, status = box
    _plug_in(status)

    response = client.post("/api/hub/network/set", json=_turned_on({"enp10s0": "lan"}))

    assert response.status_code == 200, response.json()
    stored = runtime.network().interface("enp10s0")
    assert stored.role == "lan"
    assert stored.lan.address.startswith("192.168.") and stored.lan.prefix_len == 24
    assert stored.lan.address != "192.168.100.1"


@pytest.mark.parametrize("role", ["disabled", "split", "lan"])
def test_a_role_a_port_cannot_take_in_one_step_is_refused(box, role):
    """The radio takes no served network from the row, and the row gives no
    trunk and no stopped port."""
    client, runtime, _ = box

    response = client.post(
        "/api/hub/network/set",
        json={
            **_options(exposed=["enp1s0", "wlp3s0"], overlays=[]),
            "interface_roles": {"wlp3s0": role},
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "network_invalid"
    assert runtime.network().interface("wlp3s0").role == "disabled"


def test_a_write_closing_both_segments_of_a_stopped_port_is_accepted(box):
    """The refusal judges the exposure after both families are written."""
    client, runtime, _ = box
    stored = runtime.network()
    radio = stored.interface("wlp3s0")
    radio.set_exposed_in("ipv4", True)
    radio.set_exposed_in("ipv6", True)
    stored.replace(radio)
    runtime.write_network(stored)

    response = client.post(
        "/api/hub/network/set", json=_options(exposed=["enp1s0"], overlays=[])
    )

    assert response.status_code == 200, response.json()
    saved = runtime.network().interface("wlp3s0")
    assert (saved.role, saved.is_ipv4_exposed, saved.is_ipv6_exposed) == (
        "disabled",
        False,
        False,
    )


def test_a_router_refuses_the_role_disabled_on_an_exposed_port(box):
    client, runtime, _ = box
    settings = settings_of(client, "enp1s0")
    settings["role"] = "disabled"

    response = client.post("/api/hub/network/interface/set", json=settings)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "network_invalid",
        "params": {"field": "role", "name": "enp1s0"},
    }
    assert runtime.network().interface("enp1s0").role == "lan"


def test_a_server_still_exposes_a_card_with_no_role(guest_box):
    client, runtime, status = guest_box
    status._links = [*status._links, link("enp9s0", address="10.9.0.2/24")]

    response = client.post(
        "/api/hub/network/set", json=_options(exposed=["enp1s0", "enp9s0"])
    )

    assert response.status_code == 200, response.json()
    assert runtime.network().interface("enp9s0").has_exposed_segment
