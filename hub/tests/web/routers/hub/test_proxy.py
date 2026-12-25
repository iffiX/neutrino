"""The Proxy page's own routes, and the databases the split runs on.

A scan asks the two repositories what they publish and answers with that
beside what the box holds; an update is a job, because fetching two files and
restarting xray is longer than a request. Neither reaches the network here:
the fetcher is fed from a table and the databases land in a temporary
directory.
"""

import asyncio
import json
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.exceptions import NetworkApplyError
from neutrino_hub.modules.xray import geodata
from neutrino_hub.modules.xray.constants import (
    XRAY_GEODATA_SOURCE_PACKAGE,
    XRAY_GEODATA_SOURCE_RELEASE,
)
from neutrino_hub.modules.xray.node_config import XrayNodeList
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import proxy as proxy_router
from tests.conftest import unlock_vault
from tests.conftest import FakeSourceFetcher
from tests.modules.xray.test_geodata import NEW, fake_release_fetcher

ROUTING = {
    "is_proxy_enabled": True,
    "is_direct_fallback_enabled": False,
    "is_geoip_split_enabled": True,
    "direct_domains": [],
    "direct_ips": [],
    "is_local_proxy_enabled": False,
    "remote_dns": [{"address": "1.1.1.1", "port": 53}],
    "direct_dns": [{"address": "223.5.5.5", "port": 53}],
}
NODES = {
    "nodes": [
        {
            "id": "hk1",
            "name": "Tokyo",
            "address": "203.0.113.10",
            "is_enabled": True,
            "protocol": "shadowsocks",
            "secret_id": "0" * 32,
            "shadowsocks": {"port": 5800, "method": "aes-256-gcm"},
        }
    ],
    "balancer": {
        "probe_url": "https://www.gstatic.com/generate_204",
        "probe_interval_s": 60,
    },
}


class FakeStream:
    def __init__(self, label: str):
        self.id = "task0001"
        self.label = label


class FakeTasks:
    """The registry, without an event loop under it."""

    def __init__(self):
        self.started = []
        self.running_stream = None

    def start(self, *, label, source):
        self.started.append((label, source))
        return FakeStream(label)

    def running(self, label: str):
        return self.running_stream


class FakeRuntime:
    """What these routes reach for, held in memory."""

    def __init__(self):
        self.files = {
            "xray/nodes.json": dict(NODES),
            "xray/routing.json": dict(ROUTING),
        }
        self.is_config_dirty = False
        self.tasks = FakeTasks()
        self.exit_controller = _ExitController()
        # What the next Apply raises, for the paths that have to survive one.
        self.apply_failure: "Exception | None" = None

    def node_list(self) -> XrayNodeList:
        return XrayNodeList.from_dict(self.files["xray/nodes.json"])

    def routing(self) -> dict:
        return dict(self.files["xray/routing.json"])

    async def converge_network(self, *, only=None) -> list[dict]:
        if self.apply_failure is not None:
            raise self.apply_failure
        return [{"code": "xray_restarted", "params": {}}]


class _ExitController:
    """The exit rounds as the Apply route reaches them."""

    def __init__(self):
        self.reassert_count = 0
        self.wake_count = 0

    def reassert(self) -> bool:
        self.reassert_count += 1
        return True

    def wake(self) -> None:
        self.wake_count += 1


class FakeApplier:
    """An xray that restarts without a machine under it."""

    calls = []

    def restart(self) -> None:
        FakeApplier.calls.append("restart")

    def confirm_running(self) -> None:
        FakeApplier.calls.append("confirm_running")


@pytest.fixture
def geodata_paths(monkeypatch, tmp_path):
    """The databases and the version file, in a temporary directory."""
    directory = tmp_path / "geodata"
    directory.mkdir()
    for name in ("geoip.dat", "geosite.dat"):
        (directory / name).write_bytes(b"carried by the package")
    version_path = directory / "version.json"
    bodies = {
        source.asset: f"{source.file_name} payload".encode("utf-8")
        for source in geodata.sources()
    }
    installed, fetch = geodata.installed, geodata.fetch
    fetcher = fake_release_fetcher(bodies)
    monkeypatch.setattr(geodata, "SourceFetcher", lambda: fetcher)
    monkeypatch.setattr(
        geodata, "installed", lambda: installed(version_path=version_path)
    )
    monkeypatch.setattr(
        geodata,
        "fetch",
        lambda releases: fetch(
            releases, directory=directory, version_path=version_path
        ),
    )
    return directory, version_path


@pytest.fixture
def client(monkeypatch, tmp_path, geodata_paths):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    runtime = FakeRuntime()
    monkeypatch.setattr(
        proxy_router,
        "write_config",
        lambda name, data: runtime.files.__setitem__(name, data),
    )
    FakeApplier.calls = []
    monkeypatch.setattr(proxy_router, "XrayConfigApplier", FakeApplier)
    app = FastAPI()
    app.include_router(proxy_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as opened:
        yield opened, runtime


def test_the_page_names_the_release_each_database_is(client):
    opened, _ = client

    view = opened.get("/api/hub/proxy").json()

    assert view["geodata"]["source"] == XRAY_GEODATA_SOURCE_PACKAGE
    assert view["geodata"]["geoip_version"] == geodata.baseline().releases["geoip.dat"]
    assert view["geodata"]["latest"] is None
    assert view["is_geoip_split_enabled"]


def test_saving_the_settings_answers_with_the_same_view(client):
    """The page replaces its state with what a write returns, so a write that
    left the databases out would blank the panel that names them."""
    opened, _ = client

    saved = opened.post("/api/hub/proxy/set", json=ROUTING).json()

    assert saved["geodata"] == opened.get("/api/hub/proxy").json()["geodata"]


@pytest.mark.parametrize("system", ["linux", "darwin", "win32"])
@pytest.mark.parametrize(
    "switch",
    ["is_proxy_enabled", "is_local_proxy_enabled"],
)
def test_every_scope_may_be_switched_on_on_every_system(
    client, monkeypatch, system, switch
):
    """macOS and Windows divert the hub's own traffic through the TUN
    device; no scope is refused for the system it runs on."""
    opened, runtime = client
    monkeypatch.setattr(sys, "platform", system)
    routing = {**ROUTING, "is_proxy_enabled": False, switch: True}

    response = opened.post("/api/hub/proxy/set", json=routing)

    assert response.status_code == 200
    assert runtime.files["xray/routing.json"][switch] is True


def test_an_apply_pins_the_stored_exit_again(client):
    """A restart drops the override, and the unit reports the restart before
    xray's API inbound is listening. Waiting for the next round would leave
    the box on the balancer's own choice for up to an interval."""
    opened, runtime = client

    response = opened.post("/api/hub/proxy/apply")

    assert response.json()["is_applied"]
    assert response.json()["changes"] == [{"code": "xray_restarted", "params": {}}]
    assert runtime.exit_controller.reassert_count == 1
    assert runtime.exit_controller.wake_count == 1


def test_an_apply_that_was_refused_leaves_the_exit_alone(client):
    """xray is running what it was running before, its override included."""
    opened, runtime = client
    runtime.apply_failure = NetworkApplyError(
        "xray: rejected",
        [{"code": "xray_refused", "params": {"detail": "rejected"}}],
    )

    response = opened.post("/api/hub/proxy/apply")

    assert not response.json()["is_applied"]
    assert response.json()["failures"] == [
        {"code": "xray_refused", "params": {"detail": "rejected"}}
    ]
    assert runtime.exit_controller.reassert_count == 0
    assert runtime.exit_controller.wake_count == 0


def test_an_apply_that_failed_otherwise_answers_apply_failed(client):
    opened, runtime = client
    runtime.apply_failure = TimeoutError("router lock held")

    response = opened.post("/api/hub/proxy/apply")

    assert not response.json()["is_applied"]
    assert response.json()["failures"] == [
        {"code": "apply_failed", "params": {"detail": "router lock held"}}
    ]


def test_a_scan_answers_with_what_is_held_and_what_is_published(client):
    opened, _ = client

    scanned = opened.post("/api/hub/proxy/geodata/scan").json()

    assert scanned["geoip_version"] == geodata.baseline().releases["geoip.dat"]
    assert scanned["latest"] == {
        "geoip_version": NEW["geoip.dat"],
        "geosite_version": NEW["geosite.dat"],
    }


def test_a_scan_that_cannot_reach_the_repositories_is_refused(client, monkeypatch):
    opened, _ = client

    monkeypatch.setattr(geodata, "SourceFetcher", FakeSourceFetcher)

    response = opened.post("/api/hub/proxy/geodata/scan")

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail["code"] == "download_failed"
    assert [item["reason"] for item in detail["params"]["sources"]] == ["http_404"]


def test_an_update_answers_with_the_job_that_does_it(client):
    opened, runtime = client

    started = opened.post("/api/hub/proxy/geodata/update").json()

    assert started == {"task_id": "task0001"}
    assert [label for label, _ in runtime.tasks.started] == [
        proxy_router.GEODATA_TASK_LABEL
    ]


def test_an_update_already_running_is_the_one_handed_back(client):
    """Both jobs write the same two files, so there is only ever one."""
    opened, runtime = client
    runtime.tasks.running_stream = FakeStream(proxy_router.GEODATA_TASK_LABEL)

    started = opened.post("/api/hub/proxy/geodata/update").json()

    assert started == {"task_id": "task0001"}
    assert runtime.tasks.started == []


def test_the_update_takes_both_files_and_restarts_xray_onto_them(client, geodata_paths):
    """xray reads its databases at start, so the files on the disk are not what
    the box splits on until the service has been restarted."""
    directory, version_path = geodata_paths

    lines = asyncio.run(_drained(proxy_router._geodata_update_source()))

    assert json.loads(version_path.read_text(encoding="utf-8"))["releases"] == NEW
    assert (directory / "geoip.dat").read_bytes() == b"geoip.dat payload"
    assert FakeApplier.calls == ["restart", "confirm_running"]
    assert geodata.installed().source == XRAY_GEODATA_SOURCE_RELEASE
    assert any(NEW["geoip.dat"] in line for line in lines)


async def _drained(source) -> list:
    """Every line a task source produces.

    Args:
        source: The async generator the task registry would drain.

    Returns:
        The lines, in order.
    """
    return [line async for line in source]


def test_the_proxys_own_lookups_ask_the_first_direct_resolver(monkeypatch):
    """A direct field in the one-row shape at the former default reads as no
    list, so the proxy asks the first of the resolvers the last render used."""
    from neutrino_hub.modules.router import routes

    routes.record_network_resolvers([{"address": "192.168.1.1", "port": 53}])
    monkeypatch.setattr(
        proxy_router,
        "read_config",
        lambda name: {"direct_dns": {"address": "223.5.5.5", "port": 53}},
    )
    part = object.__new__(proxy_router.ProxyPanelPart)

    assert part.routing()["direct_dns"] == []
    assert part.direct_resolver() == ("192.168.1.1", 53)


@pytest.mark.parametrize("is_on_linux", [True, False], ids=["linux", "elsewhere"])
def test_the_part_follows_xray_s_log_for_failed_dials_of_the_exit(
    monkeypatch, is_on_linux
):
    """The unit's journal on Linux, the child's log file under the hub's one
    service elsewhere; each failed dial goes to the exit controller."""
    monkeypatch.setattr(proxy_router, "is_linux", lambda: is_on_linux)

    part = proxy_router.ProxyPanelPart(on_change=None, on_out_of_sync=None)

    watcher = part.dial_watcher
    assert watcher.on_failed_dial == part.exit_controller.failed_dial
    assert watcher.log_path == (
        None if is_on_linux else proxy_router.SYSTEM_CHILD_LOG_DIR / "xray.log"
    )


@pytest.mark.parametrize(("interface", "index"), [("Ethernet", 12), ("", 0)])
def test_the_probe_binds_to_the_uplink_xray_s_outbounds_are_bound_to(
    monkeypatch, interface, index
):
    """The same uplink the renderer names in xray's sockopt.interface, by its
    index; none while no TUN scope is on."""
    monkeypatch.setattr(proxy_router, "read_config", lambda name: {})
    monkeypatch.setattr(proxy_router, "egress_interface", lambda routing: interface)
    monkeypatch.setattr(
        proxy_router, "interface_index", lambda name: 12 if name == "Ethernet" else 0
    )

    part = proxy_router.ProxyPanelPart(on_change=None, on_out_of_sync=None)

    assert part.egress_index() == index
    assert part.node_probe.egress_index_of == part.egress_index


# --- A routing.json from an earlier build ---


EARLIER_ROUTING = {
    "is_proxy_enabled": False,
    "is_local_proxy_enabled": False,
    "is_geoip_split_enabled": True,
    "direct_domains": [],
    "direct_ips": [],
    "remote_dns": [{"address": "1.1.1.1", "port": 53}],
    "direct_dns": [],
    "socks_ports": [{"port": 1080, "is_proxied": False}],
}


def test_the_page_shows_and_stores_no_listener(client):
    opened, runtime = client
    runtime.files["xray/routing.json"] = dict(EARLIER_ROUTING)

    shown = opened.get("/api/hub/proxy").json()
    saved = opened.post("/api/hub/proxy/set", json=dict(EARLIER_ROUTING))

    assert "socks_ports" not in shown
    assert saved.status_code == 200
    assert "socks_ports" not in saved.json()
    assert "socks_ports" not in runtime.files["xray/routing.json"]


def test_a_0_7_6_overlay_scope_is_dropped_from_the_file(client):
    opened, runtime = client
    runtime.files["xray/routing.json"] = {**ROUTING, "is_overlay_proxy_enabled": True}

    view = opened.get("/api/hub/proxy").json()
    opened.post(
        "/api/hub/proxy/set", json={**ROUTING, "is_overlay_proxy_enabled": True}
    )

    assert "is_overlay_proxy_enabled" not in view
    assert "is_overlay_proxy_enabled" not in runtime.files["xray/routing.json"]
