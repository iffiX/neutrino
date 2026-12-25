"""The Tailscale section's API, with the daemon, Tailscale's API and the
converge step replaced.

What is pinned is the state the badge shows, what the OAuth client stores,
when the hub joins and when it does not, and that leaving forgets the
client.
"""

import json
import subprocess

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from neutrino_hub.modules.overlay.peer_latency import OverlayPeerLatencies
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.tailscale import ops as tailscale_ops
from neutrino_hub.modules.tailscale.config import read_tailscale
from neutrino_hub.modules.tailscale.ops import TailscaleStatus, parse_status
from neutrino_hub.utils.json_file import read_config
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.routers.hub import overlay_tailscale as tailscale_router
from neutrino_hub.modules.overlay.ops import OverlayCheck
from neutrino_hub.modules.overlay.routes_config import read_routes
from tests.conftest import unlock_vault
from tests.modules.tailscale.fake_tailscale import (
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FakeTailscale,
    json_answer,
)
from tests.modules.tailscale.test_ops import RUNNING_STATUS


class FakeRuntime:
    """Just the parts of :class:`PanelRuntime` these routes reach for."""

    def __init__(self):
        self.is_enabled = True
        self.converged = 0
        self.peer_latencies = OverlayPeerLatencies(echo=lambda address: 41.6)
        self.peer_latencies.refresh(["100.88.21.8"])
        self.overlay_check = OverlayCheck()
        self.routes_checked = 0

    def network(self) -> RouterNetworkConfig:
        overlays = [{"provider": "tailscale", "is_enabled": self.is_enabled}]
        return RouterNetworkConfig.from_dict(
            {"mode": "server", "interfaces": [], "overlays": overlays}
        )

    def check_overlay_routes(self) -> OverlayCheck:
        self.routes_checked += 1
        return self.overlay_check

    async def converge_network(self, *, only=None) -> str:
        self.converged += 1
        return "applied"


class FakeDaemon:
    """The hub's tailscaled: its status, and the commands it was given."""

    def __init__(self):
        self.status = TailscaleStatus(is_installed=True, backend_state="NeedsLogin")
        self.commands = []

    def survey(self):
        return self.status

    def prefs(self):
        return {}

    def run(self, command, **keywords):
        self.commands.append(command[2])
        if command[2] == "up":
            self.status = parse_status(json.dumps(RUNNING_STATUS))
        if command[2] == "logout":
            self.status = TailscaleStatus(is_installed=True, backend_state="NeedsLogin")
        return subprocess.CompletedProcess(command, 0, "", "")


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    monkeypatch.setattr(tailscale_ops, "TAILSCALE_STATE_DIR", tmp_path / "tailscale")
    daemon = FakeDaemon()
    fake = FakeTailscale()
    monkeypatch.setattr(tailscale_ops, "run", daemon.run)
    monkeypatch.setattr(tailscale_router, "TailscaleStatusReader", lambda: daemon)
    monkeypatch.setattr(
        tailscale_router,
        "TailscaleSession",
        lambda: tailscale_ops.TailscaleSession(reader=daemon, transport=fake),
    )
    monkeypatch.setattr(tailscale_router, "offered_routes", lambda: ["192.168.10.0/24"])
    tailscale_ops.JOIN_RECORD.set()
    runtime = FakeRuntime()
    app = FastAPI()
    app.include_router(tailscale_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime, daemon, fake


def oauth(**changes) -> dict:
    return {
        "client_id": FAKE_CLIENT_ID,
        "client_secret": FAKE_CLIENT_SECRET,
        "tag": "tag:neutrino",
        **changes,
    }


def test_off_reads_as_disabled_and_asks_no_daemon(api):
    client, runtime, daemon, _ = api
    runtime.is_enabled = False

    view = client.get("/api/hub/overlay/tailscale").json()

    assert view["state"] == "disabled"
    assert view["is_installed"] is False
    assert view["lan_subnets"] == ["192.168.10.0/24"]


def test_on_with_no_client_reads_as_not_configured(api):
    client, *_ = api

    view = client.get("/api/hub/overlay/tailscale").json()

    assert view["state"] == "not_configured"
    assert view["client_id"] == ""
    assert view["has_client_secret"] is False


def test_saving_a_client_joins_and_reads_as_connected(api):
    client, runtime, daemon, fake = api

    view = client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth()).json()

    assert view["state"] == "connected"
    assert view["address"] == "100.101.102.103"
    assert view["fqdn"] == "hub.tail1234.ts.net"
    assert view["has_client_secret"] is True
    assert daemon.commands == ["up"]
    assert fake.minted == 1
    assert runtime.converged == 1
    assert FAKE_CLIENT_SECRET not in json.dumps(read_config("overlay/tailscale.json"))
    relayed = [peer for peer in view["peers"] if peer["is_relayed"]]
    assert relayed[0]["latency_ms"] == 42


def test_a_tag_typed_without_its_prefix_is_stored_with_it(api):
    client, *_ = api

    client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth(tag="neutrino"))

    assert read_tailscale().tag == "tag:neutrino"


def test_a_refused_client_is_stored_and_its_refusal_is_the_state(api):
    client, _, daemon, fake = api
    fake.key_answer = json_answer(
        400, {"message": "requested tags [tag:neutrino] are invalid or not permitted"}
    )

    view = client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth()).json()

    assert view["state"] == "tag_refused"
    assert "requested tags" in view["last_error"]
    assert view["client_id"] == FAKE_CLIENT_ID
    assert daemon.commands == []


def test_a_wrong_secret_reads_as_oauth_refused(api):
    client, *_ = api

    view = client.post(
        "/api/hub/overlay/tailscale/oauth/set", json=oauth(client_secret="wrong")
    ).json()

    assert view["state"] == "oauth_refused"


def test_forgetting_a_refused_secret_clears_the_refusal(api):
    client, *_ = api
    client.post(
        "/api/hub/overlay/tailscale/oauth/set", json=oauth(client_secret="wrong")
    )

    view = client.post(
        "/api/hub/overlay/tailscale/client_secret/set", json={"client_secret": ""}
    ).json()

    assert view["state"] == "not_configured"
    assert view["last_error"] == ""


def test_a_new_secret_alone_keeps_the_hubs_device(api):
    client, _, daemon, fake = api
    client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth())

    client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth(client_secret=""))

    assert daemon.commands == ["up"]
    assert fake.minted == 1


def test_a_new_tag_logs_the_old_device_out_and_joins_again(api):
    client, _, daemon, fake = api
    client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth())

    client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth(tag="tag:other"))

    assert daemon.commands == ["up", "logout", "up"]
    assert fake.minted == 2


@pytest.mark.parametrize(
    ("body", "field"),
    [
        (oauth(tag="tag:a b"), "tag"),
        (oauth(client_id="a b"), "client_id"),
        (oauth(client_secret=""), "client_secret"),
    ],
)
def test_what_tailscale_does_not_take_is_refused(api, body, field):
    client, *_ = api

    response = client.post("/api/hub/overlay/tailscale/oauth/set", json=body)

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "tailscale_invalid",
        "params": {"field": field},
    }


def test_forgetting_the_secret_keeps_the_hub_on_the_tailnet(api):
    client, _, daemon, _ = api
    client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth())

    view = client.post(
        "/api/hub/overlay/tailscale/client_secret/set", json={"client_secret": ""}
    ).json()

    assert view["state"] == "connected"
    assert view["has_client_secret"] is False
    assert daemon.commands == ["up"]


def test_leaving_logs_out_and_forgets_the_client(api):
    client, runtime, daemon, _ = api
    client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth())

    view = client.post("/api/hub/overlay/tailscale/leave").json()

    assert daemon.commands == ["up", "logout"]
    assert view["state"] == "not_configured"
    assert (view["client_id"], view["tag"], view["has_client_secret"]) == (
        "",
        "",
        False,
    )
    assert view["address"] == ""


def test_a_daemon_that_refuses_the_join_is_a_502_without_the_key(api, monkeypatch):
    client, _, daemon, _ = api

    def refuse(command, **keywords):
        raise subprocess.CalledProcessError(1, command, stderr="backend error")

    monkeypatch.setattr(tailscale_ops, "run", refuse)

    response = client.post("/api/hub/overlay/tailscale/oauth/set", json=oauth())

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail["code"] == "tailscale_join_failed"
    assert "tskey-auth" not in detail["params"]["detail"]


# --- the routes switch ------------------------------------------------------


def test_the_routes_switch_is_stored_and_acted_on_at_once(api):
    client, runtime, _, _ = api

    view = client.post(
        "/api/hub/overlay/tailscale/route/set", json={"is_routes_accepted": True}
    ).json()

    assert read_routes().is_accepted("tailscale")
    assert runtime.routes_checked == 1
    assert view["routes"]["is_routes_accepted"] is True
