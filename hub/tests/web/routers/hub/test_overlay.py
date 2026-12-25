"""The Overlay switches' API, with the machine underneath it replaced.

Nothing here installs anything: the converge step is a fake, and what is
asserted is what the route writes, in which order, and what it refuses. The
refusals matter most: an overlay is how somebody reaches this box from
outside, so a switch that half-applies is a switch that can strand a person.
"""

from dataclasses import replace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.cloudflare.config import read_cloudflare
from neutrino_hub.modules.cloudflare.constants import CLOUDFLARE
from neutrino_hub.modules.ddns.config import DdnsConfig, read_ddns, write_ddns
from neutrino_hub.modules.ddns.constants import DDNS
from neutrino_hub.modules.easytier.config import EasyTierConfig
from neutrino_hub.modules.frp.config import FrpConfig, read_frp, read_way, write_frp
from neutrino_hub.modules.frp.constants import (
    FRP_CHMLFRP,
    FRP_OPENFRP,
    FRP_SAKURAFRP,
    FRP_SERVER,
    FRP_WAYS,
)
from neutrino_hub.modules.overlay import ops
from neutrino_hub.modules.overlay.access_config import (
    OverlayAccessConfig,
    read_access,
    write_access,
)
from neutrino_hub.modules.overlay.constants import (
    OVERLAY_DIRECT,
    OVERLAY_EASYTIER,
    OVERLAY_NETBIRD,
    OVERLAY_RELAY,
    OVERLAY_TAILSCALE,
)
from neutrino_hub.modules.overlay.direct_config import (
    OverlayDirectConfig,
    read_direct,
    write_direct,
)
from neutrino_hub.modules.overlay.relay_config import (
    OverlayRelayConfig,
    read_relay,
    write_relay,
)
from neutrino_hub.modules.overlay.ops import OverlayCheck, OverlayRangeRow
from neutrino_hub.modules.overlay.route_check import (
    OverlayOverlap,
    OverlayRouteConflict,
)
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.system.systemd_ctl import ServiceStatus
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import overlay as overlay_router


class FakeServices:
    """Systemd, as far as the switches read it."""

    def __init__(self, running: set):
        self.running = running

    def status(self, name: str) -> ServiceStatus:
        if name not in ("netbird", "easytier"):
            raise KeyError(name)
        return ServiceStatus(
            name=name,
            unit=f"{name}.service",
            is_installed=name in self.running,
            is_active=name in self.running,
            is_enabled=name in self.running,
        )


class FakeRelayMonitor:
    """Where the relay stands, as the monitor would say."""

    def __init__(self):
        self.state = "disabled"

    def view(self) -> dict:
        return {
            "state": self.state,
            "last_error": "",
            "host_key_fingerprint": "",
            "checked_at": "",
        }


class FakeFrpMonitor:
    """Where a frp vendor stands, as its monitor would say."""

    def __init__(self):
        self.state = "disabled"

    def view(self) -> dict:
        return {"state": self.state, "last_error": "", "checked_at": ""}


class FakeDdnsUpdater:
    """Where DDNS's records stand, as the updater would say, and its wakes."""

    def __init__(self):
        self.state = "disabled"
        self.wakes = 0

    def view(self) -> dict:
        return {"state": self.state}

    def wake(self) -> None:
        self.wakes += 1


class FakeCloudflareStatus:
    """Where Cloudflare Tunnel stands, as its status would say."""

    def __init__(self):
        self.state = "disabled"

    def view(self, config) -> dict:
        return {"state": self.state, "last_error": "", "connections": []}


class FakeSession:
    def __init__(self, address: str):
        self.address = address


class FakeSessions:
    def __init__(self, addresses: list):
        self._sessions = [FakeSession(address) for address in addresses]

    def sessions(self) -> list:
        return list(self._sessions)

    def keys(self) -> list:
        return [f"client-{index}" for index in range(len(self._sessions))]


class FakeRuntime:
    """Just the parts of :class:`PanelRuntime` the Overlay routes reach for."""

    def __init__(self, config: RouterNetworkConfig, running: set):
        self._config = config
        self.services = FakeServices(running)
        self.client_sessions = FakeSessions(["100.64.3.9", "192.168.100.20"])
        self.converged: list = []
        self.refusal: Exception | None = None
        self.overlay_check = OverlayCheck()
        self.routes_checked = 0
        self.relay_monitor = FakeRelayMonitor()
        self.frp_monitors = {way: FakeFrpMonitor() for way in FRP_WAYS}
        self.cloudflare_status = FakeCloudflareStatus()
        self.client_reached: dict = {}
        self.ddns_updater = FakeDdnsUpdater()

    def network(self) -> RouterNetworkConfig:
        return RouterNetworkConfig.from_dict(self._config.to_dict())

    def write_network(self, config: RouterNetworkConfig) -> None:
        self._config = config

    async def converge_network(self, *, only=None) -> str:
        self.converged.append(
            [overlay.provider for overlay in self._config.enabled_overlays]
        )
        if self.refusal is not None:
            raise self.refusal
        return "applied"


@pytest.fixture
def box(monkeypatch, tmp_path):
    """A gateway on NetBird, with the converge step replaced."""
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(overlay_router, "ssh_path", lambda: "/usr/bin/ssh")
    monkeypatch.setattr(overlay_router, "is_frpc_present", lambda: True)
    runtime = FakeRuntime(
        RouterNetworkConfig.from_dict(
            {"mode": "router", "overlays": [{"provider": OVERLAY_NETBIRD}]}
        ),
        running={"netbird"},
    )
    monkeypatch.setattr(overlay_router, "_is_supported", lambda name: True)
    monkeypatch.setattr(
        overlay_router, "device_addresses", lambda: {"wt0": "100.64.0.1/16"}
    )
    monkeypatch.setattr(
        overlay_router,
        "overlay_subnets",
        lambda providers: {
            key: {OVERLAY_NETBIRD: ["100.64.0.0/10"], OVERLAY_EASYTIER: []}[key]
            for key in providers
        },
    )
    monkeypatch.setattr(
        overlay_router,
        "engine_devices",
        lambda provider: ["wt0"] if provider == OVERLAY_NETBIRD else ["easytier"],
    )

    app = FastAPI()
    app.include_router(overlay_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


def kinds_of(payload: dict) -> dict:
    return {entry["key"]: entry for entry in payload["kinds"]}


# --- Reading ----------------------------------------------------------------


def test_the_view_is_the_engines_the_relay_direct_then_the_frp_vendors(box):
    """The order of the catalog's rows: NetBird, EasyTier, Tailscale, SSH
    relay, Direct, DDNS, the own frp server, SakuraFrp, OpenFrp, ChmlFrp,
    Cloudflare Tunnel."""
    client, _ = box

    payload = client.get("/api/hub/overlay").json()

    assert [entry["key"] for entry in payload["kinds"]] == [
        OVERLAY_NETBIRD,
        OVERLAY_EASYTIER,
        OVERLAY_TAILSCALE,
        OVERLAY_RELAY,
        OVERLAY_DIRECT,
        DDNS,
        FRP_SERVER,
        FRP_SAKURAFRP,
        FRP_OPENFRP,
        FRP_CHMLFRP,
        CLOUDFLARE,
    ]
    kinds = kinds_of(payload)
    assert kinds[OVERLAY_NETBIRD]["is_enabled"] is True
    assert kinds[OVERLAY_EASYTIER]["is_enabled"] is False


def test_a_running_engine_reads_as_running(box):
    client, _ = box

    kinds = kinds_of(client.get("/api/hub/overlay").json())

    assert kinds[OVERLAY_NETBIRD]["is_active"]
    assert kinds[OVERLAY_NETBIRD]["title"] == "NetBird"
    assert kinds[OVERLAY_EASYTIER]["title"] == "EasyTier"


def test_the_clients_reaching_the_hub_through_an_engine_are_counted(box):
    """The apply bar's warning names how many people turning it off
    disconnects: a client counts when its socket comes from the engine's
    network."""
    client, _ = box

    kinds = kinds_of(client.get("/api/hub/overlay").json())

    assert kinds[OVERLAY_NETBIRD]["client_count"] == 1
    assert kinds[OVERLAY_EASYTIER]["client_count"] == 0


def test_the_relay_row_is_off_and_installed_where_ssh_is(box):
    client, _ = box

    relay = kinds_of(client.get("/api/hub/overlay").json())[OVERLAY_RELAY]

    assert relay["title"] == "SSH relay"
    assert relay["is_enabled"] is False
    assert relay["is_installed"] is True
    assert relay["is_active"] is False
    assert relay["client_count"] == 0


def test_a_connected_relay_is_active_and_counts_the_clients_through_it(box):
    """A client through a frp node arrives from loopback too; the relay
    counts by ``reached_through`` alone."""
    client, runtime = box
    write_relay(OverlayRelayConfig(is_enabled=True, host="vps", account="r"))
    runtime.relay_monitor.state = "connected"
    runtime.client_sessions = FakeSessions(
        ["127.0.0.1", "127.0.0.1", "192.168.100.20", "::1", "127.0.0.1"]
    )
    runtime.client_reached = {
        "client-0": "ssh_relay",
        "client-1": "ssh_relay",
        "client-2": "lan",
        "client-3": "ssh_relay",
        "client-4": "sakurafrp",
        "client-gone": "ssh_relay",
    }

    relay = kinds_of(client.get("/api/hub/overlay").json())[OVERLAY_RELAY]

    assert relay["is_enabled"] is True
    assert relay["is_active"] is True
    assert relay["client_count"] == 3


def test_the_frp_rows_are_off_and_installed_where_frpc_is(box, monkeypatch):
    client, _ = box

    kinds = kinds_of(client.get("/api/hub/overlay").json())
    monkeypatch.setattr(overlay_router, "is_frpc_present", lambda: False)
    missing = kinds_of(client.get("/api/hub/overlay").json())

    assert (kinds[FRP_SAKURAFRP]["title"], kinds[FRP_OPENFRP]["title"]) == (
        "SakuraFrp",
        "OpenFrp",
    )
    assert kinds[FRP_SAKURAFRP]["is_enabled"] is False
    assert kinds[FRP_SAKURAFRP]["is_installed"] is True
    assert missing[FRP_OPENFRP]["is_installed"] is False


def test_a_connected_frp_vendor_is_active_and_counts_its_own_clients(box):
    client, runtime = box
    write_frp(FrpConfig(vendor=FRP_OPENFRP, is_enabled=True))
    runtime.frp_monitors[FRP_OPENFRP].state = "connected"
    runtime.client_sessions = FakeSessions(["127.0.0.1", "127.0.0.1", "127.0.0.1"])
    runtime.client_reached = {
        "client-0": "openfrp",
        "client-1": "sakurafrp",
        "client-2": "openfrp",
    }

    kinds = kinds_of(client.get("/api/hub/overlay").json())

    assert kinds[FRP_OPENFRP]["is_active"] is True
    assert kinds[FRP_OPENFRP]["client_count"] == 2
    assert kinds[FRP_SAKURAFRP]["client_count"] == 0


def test_turning_a_frp_vendor_on_writes_its_file_and_converges(box):
    client, runtime = box

    payload = client.post(
        "/api/hub/overlay/set", json={"sakurafrp": {"is_enabled": True}}
    ).json()

    assert kinds_of(payload)[FRP_SAKURAFRP]["is_enabled"] is True
    assert read_frp(FRP_SAKURAFRP).is_enabled is True
    assert read_frp(FRP_OPENFRP).is_enabled is False
    assert runtime.converged == [[OVERLAY_NETBIRD]]


@pytest.mark.parametrize("way", [FRP_CHMLFRP, FRP_SERVER])
def test_turning_chmlfrp_or_the_own_server_on_writes_its_file(box, way):
    client, runtime = box

    payload = client.post("/api/hub/overlay/set", json={way: {"is_enabled": True}})

    assert kinds_of(payload.json())[way]["is_enabled"] is True
    assert read_way(way).is_enabled is True
    assert way in payload.json()["added"]
    assert runtime.converged == [[OVERLAY_NETBIRD]]


def test_turning_a_frp_vendor_on_without_frpc_is_refused(box, monkeypatch):
    client, runtime = box
    monkeypatch.setattr(overlay_router, "is_frpc_present", lambda: False)

    response = client.post(
        "/api/hub/overlay/set", json={"openfrp": {"is_enabled": True}}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "frpc_missing",
        "params": {"title": "OpenFrp"},
    }
    assert read_frp(FRP_OPENFRP).is_enabled is False
    assert runtime.converged == []


def test_turning_cloudflare_on_without_cloudflared_is_refused(box, monkeypatch):
    client, runtime = box
    monkeypatch.setattr(overlay_router, "is_cloudflared_present", lambda: False)

    response = client.post(
        "/api/hub/overlay/set", json={"cloudflare": {"is_enabled": True}}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "cloudflared_missing", "params": {}}
    assert read_cloudflare().is_enabled is False
    assert runtime.converged == []


def test_turning_cloudflare_on_writes_its_file_and_counts_its_clients(box, monkeypatch):
    client, runtime = box
    monkeypatch.setattr(overlay_router, "is_cloudflared_present", lambda: True)
    runtime.client_reached = {"client-0": "cloudflare", "client-1": "lan"}
    runtime.cloudflare_status.state = "connected"

    payload = client.post(
        "/api/hub/overlay/set", json={"cloudflare": {"is_enabled": True}}
    ).json()

    row = kinds_of(payload)[CLOUDFLARE]
    assert row["is_enabled"] and row["is_installed"] and row["is_active"]
    assert row["title"] == "Cloudflare Tunnel"
    assert row["client_count"] == 1
    assert read_cloudflare().is_enabled is True
    assert payload["added"][-1] == CLOUDFLARE


def test_the_relay_row_says_when_the_machine_has_no_ssh(box, monkeypatch):
    client, _ = box
    monkeypatch.setattr(overlay_router, "ssh_path", lambda: "")

    relay = kinds_of(client.get("/api/hub/overlay").json())[OVERLAY_RELAY]

    assert relay["is_installed"] is False


# --- Switching --------------------------------------------------------------


def test_turning_the_relay_on_writes_its_file_and_converges(box):
    client, runtime = box
    write_relay(OverlayRelayConfig(host="vps", account="relay", key_id="k1"))

    payload = client.post(
        "/api/hub/overlay/set", json={"relay": {"is_enabled": True}}
    ).json()

    assert kinds_of(payload)[OVERLAY_RELAY]["is_enabled"] is True
    assert read_relay().is_enabled is True
    assert read_relay().host == "vps"
    assert runtime.converged == [[OVERLAY_NETBIRD]]


def test_turning_the_relay_on_without_ssh_is_refused(box, monkeypatch):
    client, runtime = box
    monkeypatch.setattr(overlay_router, "ssh_path", lambda: "")

    response = client.post("/api/hub/overlay/set", json={"relay": {"is_enabled": True}})

    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "relay_ssh_missing", "params": {}}
    assert read_relay().is_enabled is False
    assert runtime.converged == []


def test_turning_the_relay_off_needs_no_ssh(box, monkeypatch):
    client, _ = box
    write_relay(OverlayRelayConfig(is_enabled=True, host="vps"))
    monkeypatch.setattr(overlay_router, "ssh_path", lambda: "")

    response = client.post(
        "/api/hub/overlay/set", json={"relay": {"is_enabled": False}}
    )

    assert response.status_code == 200
    assert read_relay().is_enabled is False


def test_turning_a_second_engine_on_keeps_the_first(box):
    client, runtime = box

    payload = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    ).json()

    assert kinds_of(payload)[OVERLAY_EASYTIER]["is_enabled"] is True
    assert runtime.converged == [[OVERLAY_NETBIRD, OVERLAY_EASYTIER]]


def test_turning_every_engine_off_keeps_the_rows(box):
    client, runtime = box

    client.post(
        "/api/hub/overlay/set",
        json={"netbird": {"is_enabled": False}, "easytier": {"is_enabled": False}},
    )

    assert runtime.converged == [[]]
    assert [overlay.provider for overlay in runtime.network().overlays] == [
        OVERLAY_NETBIRD
    ]
    assert runtime.network().overlays[0].is_enabled is False


def test_setting_what_is_stored_still_makes_the_machine_agree(box):
    client, runtime = box

    client.post("/api/hub/overlay/set", json={"netbird": {"is_enabled": True}})

    assert runtime.converged == [[OVERLAY_NETBIRD]]


def test_the_rows_are_written_before_the_converge(box):
    client, runtime = box
    runtime.refusal = OSError("the daemon refused")

    response = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    )

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "overlay_switch_failed"
    # The membership is stored, so the page and the next apply agree with what
    # was asked for rather than with what failed.
    assert [overlay.provider for overlay in runtime.network().enabled_overlays] == [
        OVERLAY_NETBIRD,
        OVERLAY_EASYTIER,
    ]


def test_the_old_single_provider_shape_turns_nothing_on(box):
    client, runtime = box

    client.post("/api/hub/overlay/set", json={"provider": "easytier"})

    assert runtime.network().overlay(OVERLAY_EASYTIER) is None


def test_an_engine_this_hub_does_not_run_yet_is_refused(box, monkeypatch):
    """An engine the table names but nothing provisions is offered and
    refused, rather than half started."""
    client, runtime = box
    engine = overlay_router.OVERLAY_ENGINES[OVERLAY_EASYTIER]
    monkeypatch.setitem(
        overlay_router.OVERLAY_ENGINES,
        OVERLAY_EASYTIER,
        replace(engine, is_integrated=False),
    )

    response = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    )

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert detail["code"] == "overlay_not_integrated"
    assert detail["params"] == {"title": "EasyTier"}
    assert runtime.converged == []


def test_a_machine_with_no_build_of_the_engine_is_refused(box, monkeypatch):
    client, runtime = box
    monkeypatch.setattr(overlay_router, "_is_supported", lambda name: False)

    response = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    )

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "overlay_not_supported"
    assert runtime.converged == []


def test_turning_an_engine_off_needs_no_build_of_it(box, monkeypatch):
    client, runtime = box
    monkeypatch.setattr(overlay_router, "_is_supported", lambda name: False)

    response = client.post(
        "/api/hub/overlay/set", json={"netbird": {"is_enabled": False}}
    )

    assert response.status_code == 200
    assert runtime.converged == [[]]


# --- Networks that must not overlap -----------------------------------------


def test_an_engine_whose_network_overlaps_one_this_box_is_on_is_refused(
    box, monkeypatch
):
    client, runtime = box
    monkeypatch.setattr(
        overlay_router,
        "overlay_subnets",
        lambda providers: {
            key: {
                OVERLAY_NETBIRD: ["100.64.0.0/10"],
                OVERLAY_EASYTIER: ["10.0.0.0/24"],
            }[key]
            for key in providers
        },
    )
    monkeypatch.setattr(
        overlay_router,
        "device_addresses",
        lambda: {"wt0": "100.64.0.1/16", "enp1s0": "10.0.0.1/24"},
    )

    response = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "overlay_subnet_overlap",
        "params": {
            "title": "EasyTier",
            "subnet": "10.0.0.0/24",
            "conflict": "10.0.0.0/24",
        },
    }
    assert runtime.converged == []
    assert runtime.network().overlay(OVERLAY_EASYTIER) is None


def test_two_overlays_on_one_network_are_refused(box, monkeypatch):
    client, _ = box
    monkeypatch.setattr(
        overlay_router,
        "overlay_subnets",
        lambda providers: {
            key: {
                OVERLAY_NETBIRD: ["100.64.0.0/10"],
                OVERLAY_EASYTIER: ["100.100.0.0/16"],
            }[key]
            for key in providers
        },
    )

    response = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    )

    assert response.status_code == 400
    assert response.json()["detail"]["params"]["conflict"] == "100.100.0.0/16"


@pytest.fixture
def networks_found(box, monkeypatch):
    """NetBird's and EasyTier's networks read as the hub reads them: NetBird
    holding ``100.88.12.3/16`` while it runs, EasyTier on ``10.0.0.1/24``."""
    held = {"netbird": "100.88.12.3/16", "easytier": "10.0.0.1/24"}

    class Netbird:
        def address(self):
            return held["netbird"]

    monkeypatch.setattr(overlay_router, "overlay_subnets", ops.overlay_subnets)
    monkeypatch.setattr(ops, "overlay_parts", lambda: {OVERLAY_NETBIRD: Netbird})
    monkeypatch.setattr(
        ops,
        "is_engine_active",
        lambda provider: provider in box[1].services.running,
    )
    monkeypatch.setattr(
        ops,
        "read_easytier",
        lambda: EasyTierConfig(mode="manual", address=held["easytier"]),
    )
    return held


def test_a_carrier_address_outside_netbirds_network_is_not_refused(
    box, networks_found, monkeypatch
):
    client, _ = box
    monkeypatch.setattr(
        overlay_router,
        "device_addresses",
        lambda: {"wt0": "100.88.12.3/16", "enp1s0": "100.100.3.4/24"},
    )

    response = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    )

    assert response.status_code == 200


def test_a_carrier_address_inside_netbirds_network_is_refused(
    box, networks_found, monkeypatch
):
    client, _ = box
    monkeypatch.setattr(
        overlay_router,
        "device_addresses",
        lambda: {"wt0": "100.88.12.3/16", "enp1s0": "100.88.3.4/24"},
    )

    response = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "overlay_subnet_overlap",
        "params": {
            "title": "NetBird",
            "subnet": "100.88.0.0/16",
            "conflict": "100.88.3.0/24",
        },
    }


def test_easytier_inside_netbirds_network_is_refused(box, networks_found):
    client, _ = box
    networks_found["easytier"] = "100.88.5.1/24"

    response = client.post(
        "/api/hub/overlay/set", json={"easytier": {"is_enabled": True}}
    )

    assert response.status_code == 400
    assert response.json()["detail"]["params"] == {
        "title": "NetBird",
        "subnet": "100.88.0.0/16",
        "conflict": "100.88.5.0/24",
    }


def test_netbird_holding_no_address_yet_is_turned_on_beside_a_carrier_address(
    box, networks_found, monkeypatch
):
    client, runtime = box
    runtime.write_network(RouterNetworkConfig.from_dict({"mode": "router"}))
    runtime.services.running.discard("netbird")
    monkeypatch.setattr(
        overlay_router, "device_addresses", lambda: {"enp1s0": "100.88.3.4/24"}
    )

    response = client.post(
        "/api/hub/overlay/set", json={"netbird": {"is_enabled": True}}
    )

    assert response.status_code == 200
    assert runtime.converged == [[OVERLAY_NETBIRD]]


def test_turning_an_engine_off_is_never_refused_for_an_overlap(box, monkeypatch):
    client, runtime = box
    monkeypatch.setattr(
        overlay_router,
        "device_addresses",
        lambda: {"enp1s0": "100.64.0.1/24"},
    )

    response = client.post(
        "/api/hub/overlay/set", json={"netbird": {"is_enabled": False}}
    )

    assert response.status_code == 200


# --- Default routes, ranges and the routes switch ---------------------------


def test_a_deleted_default_route_is_named_on_the_page(box):
    client, runtime = box
    runtime.overlay_check = OverlayCheck(
        default_routes=[
            OverlayRouteConflict(
                provider=OVERLAY_NETBIRD, route="0.0.0.0/0", is_withdrawn=True
            )
        ]
    )

    conflicts = client.get("/api/hub/overlay").json()["route_conflicts"]

    assert conflicts == [
        {
            "code": "overlay_default_route_refused",
            "params": {"title": "NetBird", "route": "0.0.0.0/0"},
            "is_withdrawn": True,
        }
    ]


def test_each_running_networks_range_is_a_row_with_what_it_overlaps(box):
    client, runtime = box
    runtime.overlay_check = OverlayCheck(
        ranges=[
            OverlayRangeRow(
                provider=OVERLAY_NETBIRD,
                ranges=["100.92.0.0/16"],
                is_blocked=False,
                overlaps=[
                    OverlayOverlap(
                        subject="100.92.0.0/16",
                        network="100.92.14.7/32",
                        name="Tailscale",
                    )
                ],
            ),
            OverlayRangeRow(
                provider=OVERLAY_EASYTIER,
                ranges=["192.168.100.0/24"],
                is_blocked=True,
                overlaps=[],
            ),
        ]
    )

    ranges = client.get("/api/hub/overlay").json()["ranges"]

    assert ranges == [
        {
            "key": "netbird",
            "title": "NetBird",
            "mode": "",
            "ranges": ["100.92.0.0/16"],
            "state": "running",
            "overlaps": [
                {
                    "range": "100.92.0.0/16",
                    "network": "100.92.14.7/32",
                    "name": "Tailscale",
                }
            ],
        }
    ]


# --- Direct -----------------------------------------------------------------


def test_direct_is_off_until_turned_on_and_counts_no_client(box):
    client, runtime = box
    runtime.client_reached = {"client-0": "direct"}

    direct = kinds_of(client.get("/api/hub/overlay").json())[OVERLAY_DIRECT]

    assert direct["title"] == "Direct"
    assert direct["is_enabled"] is False
    assert direct["is_installed"] is True
    assert direct["client_count"] == 0


def test_turning_direct_on_writes_its_file_and_converges(box):
    client, runtime = box
    write_direct(OverlayDirectConfig(public_host="hub.example.org", public_port=443))

    payload = client.post(
        "/api/hub/overlay/set", json={"direct": {"is_enabled": True}}
    ).json()

    direct = kinds_of(payload)[OVERLAY_DIRECT]
    assert direct["is_enabled"] is True
    assert direct["is_active"] is True
    assert read_direct() == OverlayDirectConfig(
        is_enabled=True, public_host="hub.example.org", public_port=443
    )
    assert len(runtime.converged) == 1


def test_turning_ddns_on_writes_its_file_converges_and_wakes_the_updater(box):
    client, runtime = box
    write_ddns(DdnsConfig(zone="example.com", subdomain="home"))

    payload = client.post(
        "/api/hub/overlay/set", json={"ddns": {"is_enabled": True}}
    ).json()

    assert kinds_of(payload)[DDNS]["is_enabled"] is True
    assert kinds_of(payload)[DDNS]["is_active"] is False
    assert read_ddns() == DdnsConfig(
        is_enabled=True, zone="example.com", subdomain="home"
    )
    assert len(runtime.converged) == 1
    assert runtime.ddns_updater.wakes == 1
    assert DDNS in payload["added"]


def test_an_updated_ddns_is_active_and_counts_the_clients_from_outside(box):
    client, runtime = box
    write_ddns(DdnsConfig(is_enabled=True))
    runtime.ddns_updater.state = "updated"
    runtime.client_reached = {"client-0": "direct", "client-1": "lan"}

    kinds = kinds_of(client.get("/api/hub/overlay").json())

    assert kinds[DDNS]["is_active"] is True
    assert kinds[DDNS]["is_installed"] is True
    assert kinds[DDNS]["client_count"] == 1


def test_an_upgraded_hub_lists_ddns_with_a_domain_stored(box):
    client, _ = box
    write_ddns(DdnsConfig(zone="example.com"))

    assert client.get("/api/hub/overlay").json()["added"] == [OVERLAY_NETBIRD, DDNS]


def test_direct_counts_the_online_clients_that_came_from_outside(box):
    client, runtime = box
    write_direct(OverlayDirectConfig(is_enabled=True))
    runtime.client_reached = {
        "client-0": "direct",
        "client-1": "lan",
        "gone": "direct",
    }

    direct = kinds_of(client.get("/api/hub/overlay").json())[OVERLAY_DIRECT]

    assert direct["client_count"] == 1


# --- The Access page's list -------------------------------------------------


def test_an_upgraded_hub_lists_the_ways_in_that_are_on(box):
    """With no list stored, NetBird, which runs, is the one way in added."""
    client, _ = box

    payload = client.get("/api/hub/overlay").json()

    assert payload["added"] == [OVERLAY_NETBIRD]
    assert read_access() is None


def test_adding_a_way_in_puts_it_at_the_end_switched_off(box):
    client, runtime = box

    client.post("/api/hub/overlay/kind/add", json={"key": FRP_SAKURAFRP})
    payload = client.post("/api/hub/overlay/kind/add", json={"key": OVERLAY_DIRECT})

    assert payload.json()["added"] == [OVERLAY_NETBIRD, FRP_SAKURAFRP, OVERLAY_DIRECT]
    assert kinds_of(payload.json())[OVERLAY_DIRECT]["is_enabled"] is False
    assert read_access().added == [OVERLAY_NETBIRD, FRP_SAKURAFRP, OVERLAY_DIRECT]
    assert runtime.converged == []


def test_adding_a_way_in_twice_keeps_its_place(box):
    client, _ = box
    client.post("/api/hub/overlay/kind/add", json={"key": OVERLAY_DIRECT})

    payload = client.post("/api/hub/overlay/kind/add", json={"key": OVERLAY_NETBIRD})

    assert payload.json()["added"] == [OVERLAY_NETBIRD, OVERLAY_DIRECT]


def test_a_way_in_this_hub_does_not_run_is_unknown(box):
    client, _ = box

    for verb in ("add", "remove"):
        response = client.post(
            f"/api/hub/overlay/kind/{verb}", json={"key": "zerotier"}
        )

        assert response.status_code == 404
        assert response.json()["detail"] == {
            "code": "overlay_kind_unknown",
            "params": {"key": "zerotier"},
        }
    assert read_access() is None


def test_removing_a_way_in_that_is_on_is_refused(box):
    client, _ = box

    response = client.post("/api/hub/overlay/kind/remove", json={"key": "netbird"})

    assert response.status_code == 409
    assert response.json()["detail"] == {
        "code": "overlay_kind_enabled",
        "params": {"title": "NetBird"},
    }
    assert read_access() is None


def test_removing_a_way_in_keeps_its_settings(box):
    client, _ = box
    write_direct(OverlayDirectConfig(public_host="hub.example.org"))
    client.post("/api/hub/overlay/kind/add", json={"key": OVERLAY_DIRECT})

    payload = client.post("/api/hub/overlay/kind/remove", json={"key": "direct"})

    assert payload.json()["added"] == [OVERLAY_NETBIRD]
    assert read_direct().public_host == "hub.example.org"


def test_a_way_in_turned_on_joins_the_list(box):
    client, _ = box
    write_access(OverlayAccessConfig(added=[OVERLAY_NETBIRD]))

    payload = client.post(
        "/api/hub/overlay/set", json={"direct": {"is_enabled": True}}
    ).json()

    assert payload["added"] == [OVERLAY_NETBIRD, OVERLAY_DIRECT]
    assert read_access().added == [OVERLAY_NETBIRD, OVERLAY_DIRECT]
