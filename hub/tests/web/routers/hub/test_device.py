"""The Devices page: the list, the ssh block, wake, the seat password, the
services block, the agent install and the reinstall, forgetting and renaming,
the remote desktop, and the enrolment link.

Every route names its device in the body or the query. What the sections pin
is written above each.
"""

import base64
import json
import time
import zlib
from types import SimpleNamespace

import asyncssh
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from neutrino_hub.modules.channel.tickets import ChannelTicketRegistry
from neutrino_hub.exceptions import AgentOfflineError, TaskExitStatusError
from neutrino_hub.modules.credentials.vault import SecretVault
from neutrino_hub.modules.devices import desired_state as desired_state_module
from neutrino_hub.modules.devices.agent_package import AgentPackageCache
from neutrino_hub.modules.devices.constants import SSH_UNREACHABLE_STATUS
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.host_keys import DeviceHostKeyStore
from neutrino_hub.modules.devices.key_registry import KeyRegistry
from neutrino_hub.modules.devices.registry import (
    DeviceClientInfo,
    DeviceRegistry,
    ManagedDevice,
)
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.router.link_status import device_held_addresses
from neutrino_hub.modules.services.device_shares import DeviceShareRegistry
from neutrino_hub.modules.services.host_scope import link_scope
from neutrino_hub.web import channel_addresses
from neutrino_hub.web.constants import WEB_EVENT_DEVICE_REPORT
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.events import PanelEventBus
from neutrino_hub.web.models import DeviceRequest
from neutrino_hub.web.routers.hub import device as devices_router
from neutrino_hub.web.task_stream import TaskStreamRegistry
from tests.conftest import (
    FakeChannelSessions,
    StubPublishedServices,
    StubDesiredStates,
    lan_entry,
    network_config,
    unlock_vault,
    wan_entry,
)
from tests.web.device_api_box import (
    DEVICE,
    FINGERPRINT,
    BoxClients,
    BoxRegistry,
    device_box,
)

DEVICE_PATH = "/api/hub/device"
SET_PATH = "/api/hub/device/set"
SERVICE_PATH = "/api/hub/device/service"
ENROLLMENT_PATH = "/api/hub/device/enrollment/create"
LINK_MAC = "aa:bb:cc:dd:ee:ff"
LOGIN_PASSWORD = "a-password"  # scan: allow
TYPED_PASSWORD = "typed-now"  # scan: allow
SUDO_PASSWORD = "a-sudo-password"  # scan: allow


def stored_key() -> str:
    key = asyncssh.generate_private_key("ssh-ed25519")
    return (
        KeyRegistry()
        .add(name="a key", private_key=key.export_private_key().decode())
        .id
    )


# --- the list: what one device carries into the panel's two sections ---


class ListRegistry:
    """The one device the list is built from."""

    device: ManagedDevice

    def all_stored(self) -> list:
        return [ListRegistry.device]

    def get(self, device_id: str):
        return ListRegistry.device if device_id == ListRegistry.device.id else None

    def annotate(self, device_id: str, payload: dict) -> ManagedDevice:
        if "name" in payload:
            ListRegistry.device.name = payload["name"]
        return ListRegistry.device


class FakeScanner:
    """A sweep that finds nothing, so the stored device is all there is."""

    built: dict = {}

    def __init__(self, *, network, read_held):
        FakeScanner.built = {"network": network, "read_held": read_held}

    def scan(self, *, is_active: bool) -> list:
        return []


class ListRuntime:
    def __init__(self):
        self.events = PanelEventBus()
        self.device_metrics = {}
        self.device_address = {}
        self.device_platform = {}
        self.device_hostname = {}
        self.device_last_error = {}
        self.device_modules = {}
        self.device_shares = DeviceShareRegistry()
        self.agent_sessions = FakeChannelSessions()
        self.desired_states = StubDesiredStates()
        self.published_services = StubPublishedServices()
        self.network_config = _EmptyNetwork()

    def network(self):
        return self.network_config


class _EmptyNetwork:
    lan_interfaces: list = []


@pytest.fixture
def listed(monkeypatch):
    ListRegistry.device = ManagedDevice(
        id=DEVICE,
        name="xenode",
        machine_id="machine-xenode",
        mac_addresses=[LINK_MAC, "11:22:33:44:55:66"],
        link_mac=LINK_MAC,
        ipv4_address="192.168.100.2",
        client=DeviceClientInfo(token_sha256="t" * 64, public_key="a" * 64),
    )
    monkeypatch.setattr(devices_router, "DeviceRegistry", ListRegistry)
    app = FastAPI()
    app.include_router(devices_router.router)
    app.dependency_overrides[require_session] = lambda: None
    runtime = ListRuntime()
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


def test_a_device_carries_its_id_and_the_facts_its_agent_reported(listed):
    client, _ = listed

    device = client.get(DEVICE_PATH).json()["devices"][0]

    assert device["id"] == DEVICE
    assert device["machine_id"] == "machine-xenode"
    assert device["mac_addresses"] == [LINK_MAC, "11:22:33:44:55:66"]
    assert device["link_mac"] == LINK_MAC
    assert "mac_address" not in device


def test_a_row_carries_its_default_account_and_none_reads_empty(listed):
    client, runtime = listed

    incomplete = client.get(DEVICE_PATH).json()["devices"][0]
    runtime.desired_states.defaults[DEVICE] = "lab"
    complete = client.get(DEVICE_PATH).json()["devices"][0]

    assert incomplete["default_account"] == ""
    assert complete["default_account"] == "lab"


def test_a_managed_device_carries_the_platform_its_agent_reported(listed):
    client, runtime = listed
    runtime.device_platform[DEVICE] = {
        "os": "linux",
        "family": "debian",
        "arch": "amd64",
    }

    device = client.get(DEVICE_PATH).json()["devices"][0]

    assert device["client"]["platform_os"] == "linux"
    assert device["client"]["platform_arch"] == "amd64"


def test_a_platform_nobody_has_reported_reads_as_unknown(listed):
    """The panel holds it in memory only, so it is absent until the agent beats
    again after a restart. Null, never a guess."""
    client, _ = listed

    device = client.get(DEVICE_PATH).json()["devices"][0]

    assert device["client"]["platform_os"] is None
    assert device["client"]["platform_arch"] is None


def test_a_device_with_no_agent_has_no_client_block(listed):
    client, runtime = listed
    ListRegistry.device.client = DeviceClientInfo()
    runtime.device_platform[DEVICE] = {"os": "windows", "arch": "amd64"}

    device = client.get(DEVICE_PATH).json()["devices"][0]

    assert device["client"] is None


def test_an_id_no_device_has_is_refused_typed(listed):
    client, _ = listed

    response = client.post(SET_PATH, json={"device_id": "nonsense", "name": "x"})

    assert response.status_code == 404
    assert response.json()["detail"] == {
        "code": "device_unknown",
        "params": {"device_id": "nonsense"},
    }


def test_renaming_a_device_keeps_its_platform(listed):
    """The page redraws the tile from this answer. Built without the platform,
    a managed tile loses its chip until the next poll."""
    client, runtime = listed
    runtime.device_platform[DEVICE] = {"os": "linux", "arch": "amd64"}

    answer = client.post(SET_PATH, json={"device_id": DEVICE, "name": "renamed"}).json()

    (row,) = answer["devices"]
    assert row["name"] == "renamed"
    assert row["client"]["platform_os"] == "linux"


def test_the_version_and_the_stamp_come_from_the_session_registry(listed):
    client, runtime = listed
    runtime.agent_sessions.versions[DEVICE] = "0.3.0"
    runtime.agent_sessions.ended_at[DEVICE] = "2026-01-01T00:00:00+00:00"

    (device,) = client.get(DEVICE_PATH).json()["devices"]

    assert device["client"]["version"] == "0.3.0"
    assert device["client"]["last_seen"] == "2026-01-01T00:00:00+00:00"
    assert device["client"]["is_online"] is False


def test_a_device_not_seen_since_the_panel_started_has_no_version_or_stamp(listed):
    """Presence lives in memory alone. A managed device the hub has not
    heard from is still managed, with nothing to say about when it was
    last here."""
    client, _ = listed

    (device,) = client.get(DEVICE_PATH).json()["devices"]

    assert device["client"]["is_managed"] is True
    assert device["client"]["version"] is None
    assert device["client"]["last_seen"] is None
    assert device["client"]["is_version_mismatched"] is False


def test_a_row_that_joined_under_0_5_reads_hub_key_missing(listed):
    """A token and no static key: the agent of 0.5 can no longer connect,
    and the row says to join again."""
    client, _ = listed
    ListRegistry.device.client = DeviceClientInfo(token_sha256="t" * 64)

    (device,) = client.get(DEVICE_PATH).json()["devices"]

    assert device["client"]["is_online"] is False
    assert device["client"]["last_error"] == {"code": "hub_key_missing", "params": {}}


def test_a_row_that_joined_under_0_6_reads_no_error(listed):
    client, _ = listed

    (device,) = client.get(DEVICE_PATH).json()["devices"]

    assert device["client"]["last_error"] is None


def test_a_device_is_at_the_address_its_channel_comes_from(listed):
    """SSH is for installing and power, never for locating: an agent joined
    by a link has no stored host and is no less reachable."""
    client, runtime = listed
    runtime.device_address[DEVICE] = "192.168.100.7"

    (device,) = client.get(DEVICE_PATH).json()["devices"]

    assert device["ipv4_address"] == "192.168.100.7"


def test_the_ssh_block_carries_its_references_and_no_password_field(listed):
    client, _ = listed
    ListRegistry.device.ssh = {
        "host": "192.168.100.2",
        "port": 22,
        "username": "iffi",
        "auth": "password",
        "key_id": None,
        "login_id": "abc123",
    }

    (device,) = client.get(DEVICE_PATH).json()["devices"]

    assert device["has_ssh"] is True
    assert device["ssh"] == {
        "host": "192.168.100.2",
        "port": 22,
        "username": "iffi",
        "auth": "password",
        "key_id": None,
        "key_name": None,
        "login_id": "abc123",
        "sudo_login_id": None,
    }


# --- the desktop the machine says it is sharing ---


class SshRuntime:
    def __init__(self):
        self.events = PanelEventBus()
        self.published_services = StubPublishedServices()
        self.device_metrics = {}
        self.device_address = {}
        self.device_platform = {}
        self.device_hostname = {}
        self.device_last_error = {}
        self.device_modules = {}
        self.agent_sessions = FakeChannelSessions()
        self.desired_states = StubDesiredStates()


@pytest.fixture
def ssh_api(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    device_id = DeviceRegistry().create("xenode").id
    app = FastAPI()
    app.include_router(devices_router.router)
    app.dependency_overrides[require_session] = lambda: None
    app.dependency_overrides[get_runtime] = SshRuntime
    with TestClient(app) as client:
        yield client, tmp_path, device_id


def stored_password(password: str) -> str:
    record = SecretVault().add(
        kind="login", name="a password", secret={"password": password}
    )
    return record.id


def annotate(client, device_id: str, ssh: dict):
    return client.post(
        SET_PATH,
        json={
            "device_id": device_id,
            "name": "xenode",
            "ssh": {"host": "192.168.100.2", "port": 22, "username": "iffi", **ssh},
        },
    )


def test_valid_references_are_stored_and_echoed(ssh_api):
    client, tmp_path, device_id = ssh_api
    login_id = stored_password(LOGIN_PASSWORD)

    saved = annotate(client, device_id, {"auth": "password", "login_id": login_id})

    assert saved.status_code == 200
    view = saved.json()["devices"][0]["ssh"]
    assert view["login_id"] == login_id
    assert "password" not in view
    assert "sudo_password_id" not in view
    assert "sudo_password" not in view

    stored = json.loads((tmp_path / "devices" / "devices.json").read_text())
    block = stored["devices"][device_id]["ssh"]
    assert block == {
        "host": "192.168.100.2",
        "port": 22,
        "username": "iffi",
        "auth": "password",
        "key_id": None,
        "login_id": login_id,
        "sudo_login_id": None,
    }


def test_a_key_reference_is_stored_and_named(ssh_api):
    client, _, device_id = ssh_api
    key_id = stored_key()

    saved = annotate(client, device_id, {"auth": "key", "key_id": key_id})

    assert saved.status_code == 200
    view = saved.json()["devices"][0]["ssh"]
    assert view["key_id"] == key_id
    assert view["key_name"] == "a key"
    assert view["login_id"] is None


def test_a_bogus_login_id_is_refused(ssh_api):
    client, _, device_id = ssh_api

    refused = annotate(client, device_id, {"auth": "password", "login_id": "absent"})

    assert refused.status_code == 400
    assert refused.json()["detail"] == {
        "code": "unknown_credential",
        "params": {"field": "login_id"},
    }
    assert DeviceRegistry().get(device_id).ssh is None


def test_a_login_id_offered_as_a_key_is_refused(ssh_api):
    client, _, device_id = ssh_api
    login_id = stored_password(LOGIN_PASSWORD)

    refused = annotate(client, device_id, {"auth": "key", "key_id": login_id})

    assert refused.status_code == 400
    assert refused.json()["detail"] == {
        "code": "unknown_credential",
        "params": {"field": "key_id"},
    }


# --- wake: where a magic packet goes, whose MAC it carries, one refusal ---


class WakeRuntime:
    def __init__(self, network: RouterNetworkConfig):
        self._network = network

    def network(self) -> RouterNetworkConfig:
        return self._network


class WakeRegistry:
    device: ManagedDevice

    def get(self, device_id: str):
        return WakeRegistry.device if device_id == WakeRegistry.device.id else None


@pytest.fixture
def sleeping(monkeypatch):
    """One stored device whose agent last ran on the LAN MAC."""
    WakeRegistry.device = ManagedDevice(
        id=DEVICE, name="box", mac_addresses=[LINK_MAC], link_mac=LINK_MAC
    )
    monkeypatch.setattr(devices_router, "DeviceRegistry", WakeRegistry)
    monkeypatch.setattr(devices_router, "device_held_addresses", dict)


@pytest.fixture
def gateway(monkeypatch, sleeping):
    """A router with one served network and an exposed overlay on it."""
    network = network_config(
        wan_entry("enp2s0"),
        lan_entry("enp1s0", address="192.168.100.1"),
        overlays=[{"provider": "easytier", "is_exposed": True}],
    )
    del sleeping
    return WakeRuntime(network)


def test_the_packet_goes_to_the_served_network_and_never_the_overlay(
    gateway, monkeypatch
):
    sent = []
    monkeypatch.setattr(
        devices_router,
        "send_magic_packet",
        lambda mac, *, broadcast_address, source_address: sent.append(
            (mac, broadcast_address, source_address)
        ),
    )

    result = devices_router.wake(DeviceRequest(device_id=DEVICE), runtime=gateway)

    assert result.is_sent is True
    assert sent == [(LINK_MAC, "192.168.100.255", "192.168.100.1")]
    assert result.code == "wol_sent"


def test_a_device_that_never_reported_a_mac_is_refused(gateway, monkeypatch):
    WakeRegistry.device.link_mac = ""
    monkeypatch.setattr(devices_router, "send_magic_packet", lambda mac, **kwargs: None)

    with pytest.raises(HTTPException) as refused:
        devices_router.wake(DeviceRequest(device_id=DEVICE), runtime=gateway)

    assert refused.value.status_code == 409
    assert refused.value.detail == {
        "code": "wol_no_mac",
        "params": {"device_id": DEVICE},
    }


def test_an_unknown_device_is_refused_typed(gateway):
    with pytest.raises(HTTPException) as refused:
        devices_router.wake(DeviceRequest(device_id="nonsense"), runtime=gateway)

    assert refused.value.status_code == 404
    assert refused.value.detail["code"] == "device_unknown"


def test_one_domain_refusing_does_not_stop_the_others(monkeypatch, sleeping):
    network = network_config(
        lan_entry("enp1s0", address="192.168.100.1"),
        lan_entry("wlp3s0", address="192.168.101.1"),
    )

    def send(mac, *, broadcast_address, source_address):
        if broadcast_address.startswith("192.168.100."):
            raise OSError(126, "Required key not available")

    monkeypatch.setattr(devices_router, "send_magic_packet", send)

    result = devices_router.wake(
        DeviceRequest(device_id=DEVICE), runtime=WakeRuntime(network)
    )

    assert result.is_sent is True
    assert result.code == "wol_sent"


def test_every_domain_refusing_is_the_failure_it_says(monkeypatch, sleeping):
    network = network_config(lan_entry("enp1s0", address="192.168.100.1"))

    def send(mac, *, broadcast_address, source_address):
        raise OSError(126, "Required key not available")

    monkeypatch.setattr(devices_router, "send_magic_packet", send)

    result = devices_router.wake(
        DeviceRequest(device_id=DEVICE), runtime=WakeRuntime(network)
    )

    assert result.is_sent is False
    assert result.code == "wol_failed"
    assert "192.168.100.255" in result.params["detail"]
    assert "Required key" in result.params["detail"]


def test_a_server_wakes_on_every_network_it_is_exposed_on(monkeypatch, sleeping):
    network = network_config(
        {"name": "enp3s0", "role": "disabled", "is_exposed": True},
        {"name": "wlp4s0", "role": "disabled", "is_exposed": True},
        overlays=[{"provider": "easytier", "is_exposed": True, "is_enabled": True}],
        mode="server",
    )
    monkeypatch.setattr(
        devices_router,
        "device_held_addresses",
        lambda: {
            "enp3s0": ["192.168.1.54/24"],
            "wlp4s0": ["10.20.0.7/16"],
            "easytier": ["10.126.126.1/24"],
        },
    )
    sent = []
    monkeypatch.setattr(
        devices_router,
        "send_magic_packet",
        lambda mac, *, broadcast_address, source_address: sent.append(
            (broadcast_address, source_address)
        ),
    )

    result = devices_router.wake(
        DeviceRequest(device_id=DEVICE), runtime=WakeRuntime(network)
    )

    assert result.code == "wol_sent"
    assert sent == [("192.168.1.255", "192.168.1.54"), ("10.20.255.255", "10.20.0.7")]


def test_a_server_exposed_nowhere_has_no_reachable_address(monkeypatch, sleeping):
    network = network_config(
        {"name": "enp3s0", "role": "disabled", "is_exposed": False},
        overlays=[],
        mode="server",
    )
    monkeypatch.setattr(
        devices_router,
        "device_held_addresses",
        lambda: {"enp3s0": ["192.168.1.54/24"]},
    )
    monkeypatch.setattr(
        devices_router,
        "send_magic_packet",
        lambda mac, **kwargs: pytest.fail("nowhere to send"),
    )

    result = devices_router.wake(
        DeviceRequest(device_id=DEVICE), runtime=WakeRuntime(network)
    )

    assert (result.is_sent, result.code) == (False, "no_reachable_address")


# --- the seat password: reset, sealed, and handed down ---


SEAT_PASSWORD_PATH = "/api/hub/device/desktop/seat_password/reset"


class RdpRegistry:
    device: ManagedDevice

    def get(self, device_id: str):
        return RdpRegistry.device if device_id == RdpRegistry.device.id else None


class RdpRuntime:
    """The runtime as this one route reaches for it."""

    def __init__(self, online=()):
        self.events = PanelEventBus()
        self.agent_sessions = FakeChannelSessions(online)
        self.desired_states = DesiredStateStore()

    def push_desired_state(self, key: str) -> None:
        desired, state_hash = self.desired_states.compose(key, {})
        self.agent_sessions.push_state_from_thread(key, {"hash": state_hash, **desired})


@pytest.fixture
def rdp_api(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "resolved_modules", lambda platform: {})
    unlock_vault(monkeypatch, tmp_path)
    RdpRegistry.device = ManagedDevice(
        id=DEVICE,
        name="xenode",
        client=DeviceClientInfo(token_sha256="t" * 64),
    )
    monkeypatch.setattr(devices_router, "DeviceRegistry", RdpRegistry)
    app = FastAPI()
    app.include_router(devices_router.router)
    app.dependency_overrides[require_session] = lambda: None
    runtime = RdpRuntime(online=[DEVICE])
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


@pytest.mark.parametrize(
    "path, body",
    [
        (SEAT_PASSWORD_PATH, {}),
        (
            "/api/hub/device/remote_desktop/password/set",
            {"product": "rustdesk", "password": "hunter2hunter2"},  # scan: allow
        ),
    ],
)
def test_the_desktop_writes_wait_for_the_default_account(
    rdp_api, monkeypatch, path, body
):
    from neutrino_hub.modules.devices.accounts import DeviceAccount, DeviceAccountStore
    from neutrino_hub.web import dependencies

    client, runtime = rdp_api
    monkeypatch.setattr(dependencies, "DeviceRegistry", RdpRegistry)
    RdpRegistry.device.client.public_key = "k" * 64

    refused = client.post(path, json={"device_id": DEVICE, **body})
    DeviceAccountStore(runtime.desired_states).add(
        DEVICE, DeviceAccount(account="lab"), is_default=True
    )
    taken = client.post(path, json={"device_id": DEVICE, **body})

    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "default_account_missing", "params": {}}
    assert taken.status_code != 409 or (
        taken.json()["detail"]["code"] != "default_account_missing"
    )


def test_a_reset_generates_a_password_and_pushes_the_state_carrying_it(rdp_api):
    client, runtime = rdp_api
    runtime.desired_states.ensure_seat_password(DEVICE)
    before = runtime.desired_states.seat_password(DEVICE)

    answer = client.post(SEAT_PASSWORD_PATH, json={"device_id": DEVICE})

    assert answer.status_code == 200
    assert answer.json() == {}
    after = runtime.desired_states.seat_password(DEVICE)
    assert after != before
    key, _, desired = runtime.agent_sessions.pushes[-1]
    assert key == DEVICE
    assert desired["desktop"] == {"seat_password": after}


def test_a_reset_tells_the_panel_the_device_moved(rdp_api):
    client, runtime = rdp_api
    events = []
    runtime.events.publish = lambda event_type, key="", data=None: events.append(
        (event_type, key)
    )

    client.post(SEAT_PASSWORD_PATH, json={"device_id": DEVICE})

    assert (WEB_EVENT_DEVICE_REPORT, DEVICE) in events


def test_a_machine_with_no_channel_is_refused_and_keeps_its_password(rdp_api):
    client, runtime = rdp_api
    runtime.desired_states.ensure_seat_password(DEVICE)
    before = runtime.desired_states.seat_password(DEVICE)
    runtime.agent_sessions.online.clear()

    answer = client.post(SEAT_PASSWORD_PATH, json={"device_id": DEVICE})

    assert answer.status_code == 409
    assert answer.json()["detail"] == {"code": "agent_offline", "params": {}}
    assert runtime.desired_states.seat_password(DEVICE) == before
    assert runtime.agent_sessions.pushes == []


# --- the services block: what it reads ---


class ServiceRegistry:
    device: ManagedDevice

    def get(self, device_id: str):
        return (
            ServiceRegistry.device if device_id == ServiceRegistry.device.id else None
        )


class StubCatalog:
    """Answers the same composed catalog the agent would be served."""

    def __init__(self):
        self.asked = []

    def catalog(self, *, scope, platform: dict):
        self.asked.append((scope, dict(platform)))
        entries = [
            {"id": "hub_share_media", "type": "file", "title": "Media"},
            {"id": "web_gitea", "type": "web", "title": "Gitea"},
        ]
        return {"modules": {}, "services": entries}, "hash"


class ServiceRuntime:
    def __init__(self):
        self.device_accounts = {}
        self.device_address = {}
        self.device_scope = {}
        self.device_platform = {}
        self.device_catalog = StubCatalog()
        self.agent_sessions = FakeChannelSessions(online=[DEVICE])


@pytest.fixture
def service_api(monkeypatch):
    ServiceRegistry.device = ManagedDevice(
        id=DEVICE,
        name="testbox",
        client=DeviceClientInfo(token_sha256="t" * 64),
    )
    monkeypatch.setattr(devices_router, "DeviceRegistry", ServiceRegistry)
    app = FastAPI()
    app.include_router(devices_router.router)
    app.dependency_overrides[require_session] = lambda: None
    runtime = ServiceRuntime()
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, runtime


def test_a_device_that_never_beat_reads_empty_rather_than_erroring(service_api):
    client, _runtime = service_api

    answer = client.get(SERVICE_PATH, params={"device_id": DEVICE}).json()

    assert answer == {
        "accounts": [],
        "entries": [],
        "ai_targets": {},
        "ai_states": {},
        "mounts": [],
        "rdp": {},
        "mount_location_shape": "path",
        "mount_location_suggestion": "",
    }


def test_the_view_is_the_devices_own_catalog(service_api):
    client, runtime = service_api
    runtime.device_scope[DEVICE] = link_scope("192.168.100.1")
    runtime.device_platform[DEVICE] = {"os": "linux"}
    runtime.device_accounts[DEVICE] = ["pat", "sam"]

    answer = client.get(SERVICE_PATH, params={"device_id": DEVICE}).json()

    assert [entry["id"] for entry in answer["entries"]] == [
        "hub_share_media",
        "web_gitea",
    ]
    assert answer["accounts"] == ["pat", "sam"]
    # The catalog is composed for the scope the device's own socket arrived
    # from, so every host is one that machine reaches.
    assert runtime.device_catalog.asked == [
        (link_scope("192.168.100.1"), {"os": "linux"})
    ]


# --- the agent install: its credentials, its pre-flight, and the reinstall ---


class InstallRuntime:
    instance = None

    def __init__(self, packages_dir):
        self.events = PanelEventBus()
        self.settings = {}
        self.tasks = TaskStreamRegistry()
        self.device_metrics = {}
        self.device_address = {}
        self.device_platform = {}
        self.device_hostname = {}
        self.device_last_error = {}
        self.device_modules = {}
        self.enrollments = ChannelTicketRegistry()
        self.agent_sessions = FakeChannelSessions()
        self.agent_packages = AgentPackageCache(
            root=packages_dir / "agent_cache",
            manifest_path=packages_dir / "agent_packages.json",
            pinned_dir=packages_dir / "devices" / "packages",
        )

    def network(self):
        return SimpleNamespace(lan_interfaces=[], primary_lan_address="192.168.100.1")


@pytest.fixture
def install_api(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(
        "neutrino_hub.modules.devices.registry.DeviceHostKeyStore",
        lambda: DeviceHostKeyStore(path=tmp_path / "devices" / "known_hosts"),
    )
    unlock_vault(monkeypatch, tmp_path)
    device_id = DeviceRegistry().create("xenode").id
    app = FastAPI()
    app.include_router(devices_router.router)
    app.dependency_overrides[require_session] = lambda: None
    runtime = InstallRuntime(tmp_path)
    InstallRuntime.instance = runtime
    app.dependency_overrides[get_runtime] = lambda: runtime
    with TestClient(app) as client:
        yield client, tmp_path, device_id


def stored_login() -> str:
    return (
        SecretVault()
        .add(kind="login", name="a password", secret={"password": LOGIN_PASSWORD})
        .id
    )


def probe_answers(monkeypatch, code: int, output: str):
    async def run_once(self, command, *, timeout_s=20, input_text=None):
        return code, output

    monkeypatch.setattr(devices_router.DeviceSshOperator, "run_once", run_once)


def capture_install(monkeypatch) -> dict:
    """Record what the install is started with, running nothing."""
    captured: dict = {}

    def install_client(self, *, packages, enrollment_link, sudo_password=None):
        captured["credentials"] = self._credentials
        captured["sudo_password"] = sudo_password

        async def lines():
            yield "[installed]\n"

        return lines()

    monkeypatch.setattr(
        devices_router.DeviceSshOperator, "install_client", install_client
    )
    return captured


def hub_carries_a_package(tmp_path, monkeypatch):
    packages = tmp_path / "devices" / "packages"
    packages.mkdir(parents=True, exist_ok=True)
    (packages / "neutrino-agent_0.1.0_amd64.deb").write_bytes(b"deb")
    monkeypatch.setattr(
        channel_addresses,
        "channel_urls",
        lambda runtime: ["tcp://192.168.100.1:8443"],
    )
    monkeypatch.setattr(channel_addresses, "read_public_key", lambda: "ab" * 32)


def install(client, device_id: str, **fields):
    body = {
        "device_id": device_id,
        "host": "192.168.100.2",
        "port": 22,
        "username": "iffi",
        **fields,
    }
    return client.post(f"{DEVICE_PATH}/agent/install", json=body)


def stored_ssh(tmp_path, device_id: str) -> dict:
    stored = json.loads((tmp_path / "devices" / "devices.json").read_text())
    return stored["devices"][device_id]["ssh"]


def ready(monkeypatch, tmp_path):
    hub_carries_a_package(tmp_path, monkeypatch)
    probe_answers(monkeypatch, 0, "Linux")
    return capture_install(monkeypatch)


# --- the credential sources ---


def test_a_stored_key_is_the_credential_and_the_block_records_it(
    install_api, monkeypatch
):
    client, tmp_path, device_id = install_api
    captured = ready(monkeypatch, tmp_path)
    key_id = stored_key()

    started = install(client, device_id, key_id=key_id, sudo_password=SUDO_PASSWORD)

    assert started.status_code == 200
    assert started.json()["task_id"]
    assert stored_ssh(tmp_path, device_id) == {
        "host": "192.168.100.2",
        "port": 22,
        "username": "iffi",
        "auth": "key",
        "key_id": key_id,
        "login_id": None,
        "sudo_login_id": None,
    }
    assert captured["credentials"].private_key
    assert captured["credentials"].password is None
    assert captured["sudo_password"] == SUDO_PASSWORD


def test_the_sudo_login_is_opened_from_the_vault_and_referenced(
    install_api, monkeypatch
):
    client, tmp_path, device_id = install_api
    captured = ready(monkeypatch, tmp_path)
    key_id = stored_key()
    sudo_id = stored_login()

    started = install(client, device_id, key_id=key_id, sudo_login_id=sudo_id)

    assert started.status_code == 200
    assert captured["sudo_password"] == LOGIN_PASSWORD
    assert stored_ssh(tmp_path, device_id)["sudo_login_id"] == sudo_id
    for path in tmp_path.rglob("*"):
        if path.is_file() and path.name != "vault.json":
            assert LOGIN_PASSWORD.encode() not in path.read_bytes()


def test_a_stale_sudo_login_is_refused(install_api, monkeypatch):
    client, tmp_path, device_id = install_api
    ready(monkeypatch, tmp_path)

    refused = install(client, device_id, key_id=stored_key(), sudo_login_id="deadbeef")

    assert refused.status_code == 400
    assert refused.json()["detail"] == {
        "code": "unknown_credential",
        "params": {"field": "sudo_login_id"},
    }


def test_a_stored_login_is_opened_from_the_vault(install_api, monkeypatch):
    client, tmp_path, device_id = install_api
    captured = ready(monkeypatch, tmp_path)
    login_id = stored_login()

    started = install(client, device_id, login_id=login_id)

    assert started.status_code == 200
    assert stored_ssh(tmp_path, device_id)["auth"] == "password"
    assert stored_ssh(tmp_path, device_id)["login_id"] == login_id
    assert captured["credentials"].password == LOGIN_PASSWORD
    assert captured["sudo_password"] is None


def test_a_typed_password_is_used_and_stored_nowhere_unless_asked(
    install_api, monkeypatch
):
    client, tmp_path, device_id = install_api
    captured = ready(monkeypatch, tmp_path)

    started = install(
        client, device_id, password=TYPED_PASSWORD, sudo_password=SUDO_PASSWORD
    )

    assert started.status_code == 200
    assert captured["credentials"].password == TYPED_PASSWORD
    block = stored_ssh(tmp_path, device_id)
    assert block["login_id"] is None and block["auth"] == "password"
    assert SecretVault().list_records(kind="login") == []
    for path in tmp_path.rglob("*"):
        if path.is_file():
            text = path.read_bytes()
            assert TYPED_PASSWORD.encode() not in text
            assert SUDO_PASSWORD.encode() not in text


def test_a_typed_password_saved_becomes_a_login_the_block_names(
    install_api, monkeypatch
):
    client, tmp_path, device_id = install_api
    captured = ready(monkeypatch, tmp_path)

    started = install(
        client,
        device_id,
        password=TYPED_PASSWORD,
        is_password_saved=True,
        sudo_password=SUDO_PASSWORD,
    )

    assert started.status_code == 200
    (record,) = SecretVault().list_records(kind="login")
    assert record.name == "iffi@192.168.100.2"
    assert SecretVault().open(record.id) == {
        "username": "iffi",
        "password": TYPED_PASSWORD,
    }
    assert stored_ssh(tmp_path, device_id)["login_id"] == record.id
    assert captured["credentials"].password == TYPED_PASSWORD
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert SUDO_PASSWORD.encode() not in path.read_bytes()


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"key_id": "k", "login_id": "l"},
        {"key_id": "k", "password": "p"},
        {"password": "p", "host": ""},
        {"password": "p", "username": ""},
    ],
)
def test_anything_but_one_credential_source_is_refused(
    install_api, monkeypatch, fields
):
    client, tmp_path, device_id = install_api
    ready(monkeypatch, tmp_path)

    refused = install(client, device_id, **fields)

    assert refused.status_code == 400
    assert refused.json()["detail"]["code"] == "install_credentials_invalid"
    assert DeviceRegistry().get(device_id).ssh is None


def test_a_stale_credential_id_is_refused_by_field(install_api, monkeypatch):
    client, tmp_path, device_id = install_api
    ready(monkeypatch, tmp_path)

    refused = install(client, device_id, login_id="absent")

    assert refused.status_code == 400
    assert refused.json()["detail"] == {
        "code": "unknown_credential",
        "params": {"field": "login_id"},
    }


# --- the pre-flight ---


def test_a_non_linux_device_is_refused_before_any_task(install_api, monkeypatch):
    client, tmp_path, device_id = install_api
    hub_carries_a_package(tmp_path, monkeypatch)
    probe_answers(monkeypatch, 0, "Darwin")

    refused = install(client, device_id, login_id=stored_login())

    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "code": "unsupported_remote_install",
        "params": {"os": "Darwin"},
    }


def test_an_unanswered_probe_starts_the_task(install_api, monkeypatch):
    client, tmp_path, device_id = install_api
    hub_carries_a_package(tmp_path, monkeypatch)
    probe_answers(monkeypatch, SSH_UNREACHABLE_STATUS, "Connection refused")
    capture_install(monkeypatch)

    started = install(client, device_id, login_id=stored_login())

    assert started.status_code == 200
    assert started.json()["task_id"]


def test_a_hub_with_no_agent_package_refuses_with_a_code(install_api, monkeypatch):
    client, _, device_id = install_api
    probe_answers(monkeypatch, 0, "Linux")

    refused = install(client, device_id, login_id=stored_login())

    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "agent_package_missing", "params": {}}


def test_a_key_with_a_passphrase_and_none_stored_is_refused_with_a_code(
    install_api, monkeypatch
):
    """The probe's key import raised ValueError and the request ended with 500.
    Then the refusal asked for a passphrase the install dialog has no field for."""
    client, tmp_path, device_id = install_api
    hub_carries_a_package(tmp_path, monkeypatch)
    capture_install(monkeypatch)
    key = asyncssh.generate_private_key("ssh-ed25519")
    key_id = (
        SecretVault()
        .add(
            kind="ssh_key",
            name="a key",
            secret={"private_key": key.export_private_key(passphrase="pw").decode()},
        )
        .id
    )

    refused = install(client, device_id, key_id=key_id)

    assert refused.status_code == 400
    assert refused.json()["detail"] == {
        "code": "key_passphrase_not_stored",
        "params": {},
    }


def test_the_install_ticket_binds_to_the_device(install_api, monkeypatch):
    """The SSH install walks the same enrollment path a pasted link does."""
    client, tmp_path, device_id = install_api
    ready(monkeypatch, tmp_path)

    started = install(client, device_id, login_id=stored_login())

    assert started.status_code == 200
    tickets = list(InstallRuntime.instance.enrollments.entries())
    assert tickets and tickets[-1]["device_id"] == device_id


def test_installing_on_a_scan_row_stores_it_under_an_id_of_its_own(
    install_api, monkeypatch
):
    client, tmp_path, _ = install_api
    ready(monkeypatch, tmp_path)

    started = install(client, "scan:aa:bb:cc:dd:ee:09", login_id=stored_login())

    assert started.status_code == 200
    (adopted,) = [d for d in DeviceRegistry().all_stored() if d.name != "xenode"]
    assert adopted.mac_addresses == ["aa:bb:cc:dd:ee:09"]
    assert adopted.ssh["host"] == "192.168.100.2"
    tickets = list(InstallRuntime.instance.enrollments.entries())
    assert tickets[-1]["device_id"] == adopted.id


# --- add by address: one request stores the row and starts the install ---

ADDED_HOST = "192.168.100.40"


def add(client, **fields):
    body = {"host": ADDED_HOST, "port": 22, "username": "iffi", **fields}
    return client.post(f"{DEVICE_PATH}/add", json=body)


def added_rows() -> list:
    return [d for d in DeviceRegistry().all_stored() if d.name != "xenode"]


def test_adding_by_address_stores_a_row_by_its_host_and_starts_the_install(
    install_api, monkeypatch
):
    client, tmp_path, _ = install_api
    hub_carries_a_package(tmp_path, monkeypatch)
    probe_answers(monkeypatch, 0, "Linux")
    captured = install_ending(monkeypatch, status=0, is_joined=True)
    login_id = stored_login()

    started = add(client, login_id=login_id)

    assert started.status_code == 200
    finished(started.json()["task_id"])
    (row,) = added_rows()
    assert row.name is None
    assert row.mac_addresses == []
    assert row.ssh["host"] == ADDED_HOST
    assert row.ssh["login_id"] == login_id
    assert captured["credentials"].host == ADDED_HOST
    (ticket,) = InstallRuntime.instance.enrollments.entries()
    assert (ticket["device_id"], ticket["name"]) == (row.id, "")


@pytest.mark.parametrize(
    ("kernel", "has_package", "fields", "code"),
    [
        ("Linux", True, {}, "install_credentials_invalid"),
        ("Linux", True, {"login_id": "absent"}, "unknown_credential"),
        ("Darwin", True, None, "unsupported_remote_install"),
        ("Linux", False, None, "agent_package_missing"),
    ],
)
def test_a_refused_add_leaves_no_row(
    install_api, monkeypatch, kernel, has_package, fields, code
):
    client, tmp_path, _ = install_api
    if has_package:
        hub_carries_a_package(tmp_path, monkeypatch)
    probe_answers(monkeypatch, 0, kernel)
    capture_install(monkeypatch)

    refused = add(
        client, **({"login_id": stored_login()} if fields is None else fields)
    )

    assert refused.status_code in (400, 409)
    assert refused.json()["detail"]["code"] == code
    assert added_rows() == []
    assert InstallRuntime.instance.tasks.streams() == []


def install_ending(monkeypatch, *, status: int, is_joined: bool) -> dict:
    """The install prints a line, joins the row when told to, and ends with a status.

    Returns:
        What the install was started with, filled in when it starts.
    """
    captured: dict = {}

    def install_client(self, *, packages, enrollment_link, sudo_password=None):
        captured["credentials"] = self._credentials

        async def lines():
            yield "[install]\n"
            if is_joined:
                (row,) = added_rows()
                DeviceRegistry().issue_token(row.id)
            if status:
                raise TaskExitStatusError(status)

        return lines()

    monkeypatch.setattr(
        devices_router.DeviceSshOperator, "install_client", install_client
    )
    return captured


def finished(task_id: str):
    stream = InstallRuntime.instance.tasks.get(task_id)
    deadline = time.monotonic() + 5
    while not stream.is_finished and time.monotonic() < deadline:
        time.sleep(0.01)
    return stream


@pytest.mark.parametrize("status", [255, 95, 1, 0])
def test_an_add_whose_install_ends_without_a_join_leaves_no_row(
    install_api, monkeypatch, status
):
    """R166 block 2a: four failed adds left four offline rows named by the host."""
    client, tmp_path, _ = install_api
    hub_carries_a_package(tmp_path, monkeypatch)
    probe_answers(monkeypatch, 0, "Linux")
    install_ending(monkeypatch, status=status, is_joined=False)

    started = add(client, login_id=stored_login())

    assert started.status_code == 200
    assert finished(started.json()["task_id"]).exit_code == status
    assert added_rows() == []


def test_an_add_whose_machine_joined_keeps_its_row(install_api, monkeypatch):
    client, tmp_path, _ = install_api
    hub_carries_a_package(tmp_path, monkeypatch)
    probe_answers(monkeypatch, 0, "Linux")
    install_ending(monkeypatch, status=0, is_joined=True)

    started = add(client, login_id=stored_login())

    assert finished(started.json()["task_id"]).exit_code == 0
    (row,) = added_rows()
    assert row.ssh["host"] == ADDED_HOST


def test_a_failed_install_on_a_stored_row_keeps_the_row(install_api, monkeypatch):
    client, tmp_path, device_id = install_api
    hub_carries_a_package(tmp_path, monkeypatch)
    probe_answers(monkeypatch, 0, "Linux")
    install_ending(monkeypatch, status=255, is_joined=False)

    started = install(client, device_id, login_id=stored_login())

    assert finished(started.json()["task_id"]).exit_code == 255
    assert DeviceRegistry().get(device_id) is not None


# --- the reinstall ---


def test_a_reinstall_with_no_channel_is_409(install_api):
    client, _, device_id = install_api

    refused = client.post(
        f"{DEVICE_PATH}/agent/reinstall", json={"device_id": device_id}
    )

    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "agent_offline", "params": {}}


def test_a_reinstall_on_a_live_agent_runs_the_command_as_a_task(install_api):
    client, _, device_id = install_api
    sessions = InstallRuntime.instance.agent_sessions
    sessions.online.add(device_id)
    sessions.scripts["command"] = lambda args: (
        [("data", b"reinstall launched\n")],
        {"code": "", "params": {"exit_code": 0}},
    )

    started = client.post(
        f"{DEVICE_PATH}/agent/reinstall", json={"device_id": device_id}
    )

    assert started.status_code == 200
    # The command runs as a task on its own thread; the stream opens after
    # the answer.
    deadline = time.monotonic() + 5
    while not sessions.streams and time.monotonic() < deadline:
        time.sleep(0.02)
    (stream,) = sessions.streams
    assert stream.kind == "command"
    assert stream.args == {"module": "agent", "verb": "reinstall"}


# --- reinstall follows the machine's reports ---


class Session:
    def __init__(self, reported_at: str = "now"):
        self.report = {}
        self.reported_at = reported_at


class Presence:
    """A sessions stand-in: each look hands out a scripted (session, failure)."""

    def __init__(self, looks):
        self.looks = list(looks)
        self.outcome = {
            "exit_code": 0,
            "code": "",
            "params": {},
            "output": "reinstall launched\n",
        }

    def get(self, key):
        session, failure = self.looks.pop(0) if len(self.looks) > 1 else self.looks[0]
        if session is not None:
            session.report = (
                {"error": {"code": "reinstall_failed", "params": failure}}
                if failure
                else {}
            )
        return session

    def version_of(self, key):
        return "9.9.9"

    async def open_stream(self, key, kind, args):
        return _ClosedStream(self.outcome)


class _ClosedStream:
    """A command stream that sends its outcome's output line by line, then closes."""

    def __init__(self, outcome):
        params = {name: value for name, value in outcome.items() if name != "output"}
        self.close_info = {"code": outcome["code"], "params": params}
        output = str(outcome.get("output", "") or "")
        self._items = [
            ("data", line.encode("utf-8")) for line in output.splitlines(keepends=True)
        ]

    async def recv(self):
        return self._items.pop(0) if self._items else None


FAILURE = {"exit_code": 1, "finished_at": "2026-09-10T00:00:04Z"}
# The status of a reinstall whose result never came, the status `timeout` gives.
NOT_REPORTED = 124


def drain_reinstall(monkeypatch, presence, **overrides):
    """The reinstall run as the panel starts it, a task: its lines, then the
    task's status when that is not 0."""
    import asyncio

    monkeypatch.setattr(devices_router, "WEB_REINSTALL_POLL_S", 0.0)
    monkeypatch.setattr(devices_router, "WEB_REINSTALL_RETURN_TIMEOUT_S", 2.0)
    for name, value in overrides.items():
        monkeypatch.setattr(devices_router, name, value)
    runtime = SimpleNamespace(agent_sessions=presence)

    async def run():
        stream = TaskStreamRegistry().start(
            label="reinstall dev",
            source=devices_router._reinstall_stream(runtime, "dev"),
        )
        while not stream.is_finished:
            await asyncio.sleep(0)
        return stream

    stream = asyncio.run(run())
    lines: list = list(stream.buffer)
    if stream.exit_code:
        lines.append(stream.exit_code)
    return lines


def test_a_returning_agent_reporting_no_failure_was_reinstalled(monkeypatch):
    old, new = Session(), Session()
    lines = drain_reinstall(
        monkeypatch, Presence([(old, None), (old, None), (old, None), (new, None)])
    )

    assert lines[0] == "reinstall launched\n"
    assert "agent 9.9.9 reconnected\n" in lines
    assert lines[-1] == "[exit 0]\n"


def test_a_failed_install_is_reported_on_the_socket_that_stayed(monkeypatch):
    old = Session()
    lines = drain_reinstall(
        monkeypatch, Presence([(old, None), (old, None), (old, FAILURE)])
    )

    assert "agent 9.9.9 reconnected\n" not in lines
    assert lines[-3:] == [
        "reinstall_failed: exit_code=1, finished_at=2026-09-10T00:00:04Z\n",
        "[exit 1]\n",
        1,
    ]


def test_a_failure_from_before_the_launch_is_not_the_answer(monkeypatch):
    old, new = Session(), Session()
    lines = drain_reinstall(
        monkeypatch, Presence([(old, FAILURE), (old, FAILURE), (new, None)])
    )

    assert lines[-1] == "[exit 0]\n"


def test_an_agent_that_returns_and_never_reports_is_named(monkeypatch):
    """The task ended "reinstalled, no report" with no exit line and status 0."""
    old, new = Session(), Session(reported_at="")
    lines = drain_reinstall(
        monkeypatch,
        Presence([(old, None), (old, None), (new, None)]),
        WEB_REINSTALL_REPORT_TIMEOUT_S=0.0,
    )

    assert "agent 9.9.9 reconnected\n" in lines
    assert lines[-3:] == [
        "reinstalled, no report from this agent\n",
        f"[exit {NOT_REPORTED}]\n",
        NOT_REPORTED,
    ]


def dropped(presence):
    presence.outcome = {"code": "agent_offline", "device": "dev"}
    return presence


def test_a_socket_dropped_by_the_install_is_not_the_answer(monkeypatch):
    """A reinstall that went through ended "exit 1" on ``agent_offline``."""
    old, new = Session(), Session()
    lines = drain_reinstall(
        monkeypatch, dropped(Presence([(old, None), (None, None), (new, None)]))
    )

    assert not any(str(line).startswith("agent_offline") for line in lines)
    assert "agent 9.9.9 reconnected\n" in lines
    assert lines[-1] == "[exit 0]\n"


def test_a_failure_the_returned_agent_reports_ends_the_task(monkeypatch):
    old, new = Session(), Session()
    failure = dict(FAILURE, exit_code=3, output="dpkg: error\n")
    lines = drain_reinstall(
        monkeypatch, dropped(Presence([(old, None), (None, None), (new, failure)]))
    )

    assert lines[-4:] == [
        "dpkg: error\n",
        "reinstall_failed: exit_code=3, finished_at=2026-09-10T00:00:04Z\n",
        "[exit 3]\n",
        3,
    ]


def test_a_dropped_agent_that_never_returns_is_typed(monkeypatch):
    old = Session()
    lines = drain_reinstall(
        monkeypatch,
        dropped(Presence([(old, None), (None, None)])),
        WEB_REINSTALL_RETURN_TIMEOUT_S=0.05,
    )

    assert lines[-3:] == [
        "reinstall_not_reported\n",
        f"[exit {NOT_REPORTED}]\n",
        NOT_REPORTED,
    ]


def test_nothing_reported_in_time_is_typed(monkeypatch):
    old = Session()
    lines = drain_reinstall(
        monkeypatch, Presence([(old, None)]), WEB_REINSTALL_RETURN_TIMEOUT_S=0.0
    )

    assert lines[-3:] == [
        "reinstall_not_reported\n",
        f"[exit {NOT_REPORTED}]\n",
        NOT_REPORTED,
    ]


def test_a_device_that_drops_before_the_command_ends_with_its_exit_line(
    monkeypatch,
):
    presence = Presence([(Session(), None)])

    async def open_stream(key, kind, args):
        raise AgentOfflineError(key)

    presence.open_stream = open_stream

    lines = drain_reinstall(monkeypatch, presence)

    assert lines == ["agent_offline: device=dev\n", "[exit 1]\n", 1]


def test_a_refused_reinstall_is_worded_and_ends_with_the_agents_status(monkeypatch):
    """The output box printed the close as JSON under an exit 0 title."""
    presence = Presence([(Session(), None)])
    closed = _ClosedStream(
        {"code": "reinstall_failed", "output": "reinstall_failed: exit status 3\n"}
    )
    closed.close_info = {"code": "reinstall_failed", "params": {"exit_code": 3}}

    async def open_stream(key, kind, args):
        return closed

    presence.open_stream = open_stream

    lines = drain_reinstall(monkeypatch, presence)

    assert lines == [
        "reinstall_failed: exit status 3\n",
        "reinstall_failed: exit_code=3\n",
        "[exit 3]\n",
        3,
    ]


# --- the box: forgetting, renaming, the remote desktop, the enrolment link ---


@pytest.fixture
def box_api(monkeypatch, tmp_path):
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    client, runtime = device_box(monkeypatch, devices_router)
    monkeypatch.setattr(channel_addresses, "read_public_key", lambda: FINGERPRINT)
    with client:
        yield client, runtime


def test_forgetting_a_device_drops_what_was_queued_for_it(box_api, monkeypatch):
    """What is held for a forgotten device goes with its row."""
    client, runtime = box_api
    monkeypatch.setattr(BoxRegistry, "forget", lambda self, mac: None, raising=False)
    runtime.pending[DEVICE] = ["shutdown"]
    runtime.device_modules[DEVICE] = {"fakedesk": {"state": "installed"}}

    removed = client.post(f"{DEVICE_PATH}/remove", json={"device_id": DEVICE})

    assert removed.status_code == 200

    assert runtime.pending == {}
    assert runtime.device_modules == {}


def test_forgetting_a_device_takes_it_out_of_every_client_filter(box_api, monkeypatch):
    client, runtime = box_api
    monkeypatch.setattr(BoxRegistry, "forget", lambda self, mac: None, raising=False)

    client.post(f"{DEVICE_PATH}/remove", json={"device_id": DEVICE})

    assert BoxClients.forgotten == [DEVICE]
    assert runtime.state_pushes == ["client"]


def test_forgetting_a_device_deletes_its_module_configuration(
    box_api, monkeypatch, tmp_path
):
    """A leave keeps ``config/devices/<id>/``; this is the one press that
    deletes it."""
    client, runtime = box_api
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(BoxRegistry, "forget", lambda self, mac: None, raising=False)
    runtime.desired_states.set_want(DEVICE, "samba", "running")
    assert (tmp_path / "devices" / DEVICE / "modules.json").is_file()

    removed = client.post(f"{DEVICE_PATH}/remove", json={"device_id": DEVICE})

    assert removed.status_code == 200
    assert not (tmp_path / "devices" / DEVICE).exists()


def test_forgetting_a_device_voids_its_modules_gateway_keys(
    box_api, monkeypatch, tmp_path
):
    client, runtime = box_api
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(BoxRegistry, "forget", lambda self, mac: None, raising=False)
    voided = []
    monkeypatch.setattr(
        devices_router,
        "revoke_module_key",
        lambda store, device_id, module: voided.append(("module", device_id, module)),
    )
    monkeypatch.setattr(
        devices_router,
        "revoke_instance_keys",
        lambda store, device_id, module: voided.append(
            ("instances", device_id, module)
        ),
    )

    client.post(f"{DEVICE_PATH}/remove", json={"device_id": DEVICE})

    assert ("module", DEVICE, "hermes_webui") in voided
    assert ("instances", DEVICE, "siyuan") in voided
    assert ("instances", DEVICE, "dsh") in voided


@pytest.mark.parametrize("device_id", ["hello", "scan:nonsense", "", "12345"])
def test_an_id_no_device_has_is_refused(box_api, device_id):
    client, _ = box_api

    response = client.post(SET_PATH, json={"device_id": device_id, "name": "nonsense"})

    assert response.status_code == 404


def test_an_unknown_remote_desktop_product_is_refused_at_once(box_api):
    """`set_password_stream` is an async generator, so calling it runs none of
    its body: the refusal it documents used to surface minutes later as a
    failed task rather than as this answer."""
    client, _ = box_api
    BoxRegistry.device.ssh = {"host": "10.0.0.5", "username": "me"}

    response = client.post(
        f"{DEVICE_PATH}/remote_desktop/password/set",
        json={
            "device_id": DEVICE,
            "product": "anydsk",
            "password": "hunter2hunter2",  # scan: allow
        },
    )

    assert response.status_code == 400


def test_picking_module_tabs_stores_them_on_the_row_and_echoes_them(box_api):
    client, _ = box_api

    answer = client.post(
        SET_PATH, json={"device_id": DEVICE, "shown_module": ["samba", "podman"]}
    )

    assert answer.status_code == 200
    (row,) = answer.json()["devices"]
    assert row["shown_module"] == ["samba", "podman"]
    assert BoxRegistry.device.shown_modules == ["samba", "podman"]
    assert BoxRegistry.device.name == "testbox"


def test_a_set_that_names_no_tabs_leaves_them_as_they_are(box_api):
    client, _ = box_api
    BoxRegistry.device.shown_modules = ["gitea"]

    answer = client.post(SET_PATH, json={"device_id": DEVICE, "name": "renamed"})

    assert answer.json()["devices"][0]["shown_module"] == ["gitea"]


def test_renaming_a_device_keeps_its_monitor_alive(box_api):
    """The page redraws the tile from this answer. Built with no metrics, it
    reads as a machine that went offline the moment somebody renamed it."""
    client, runtime = box_api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.device_metrics[DEVICE] = {"cpu_percent": 12.5, "memory_percent": 40.0}

    (row,) = client.post(
        SET_PATH, json={"device_id": DEVICE, "name": "renamed"}
    ).json()["devices"]

    assert row["name"] == "renamed"
    assert row["client"]["metrics"]["cpu_percent"] == 12.5


def test_a_link_that_cannot_be_built_generates_no_ticket(box_api, monkeypatch):
    """The ticket is a join secret. One nobody was ever shown is one lying
    around until it expires."""
    client, runtime = box_api
    monkeypatch.setattr(channel_addresses, "channel_urls", lambda runtime: [])

    response = client.post(ENROLLMENT_PATH, json={"name": "laptop"})

    assert response.status_code == 400
    assert runtime.enrollments.entries() == []


def test_a_link_generated_for_a_device_binds_to_that_device(box_api, monkeypatch):
    """The per-device link on an unmanaged card: the machine that pastes it
    joins as the device already on the page."""
    client, runtime = box_api
    monkeypatch.setattr(
        channel_addresses, "channel_urls", lambda runtime: ["http://192.168.8.1:8080"]
    )

    response = client.post(
        ENROLLMENT_PATH,
        json={"name": "xenode", "device_id": DEVICE},
    )

    assert response.status_code == 200
    ticket = runtime.enrollments.get(response.json()["token"])
    assert ticket["device_id"] == DEVICE
    assert ticket["name"] == "xenode"


def test_a_link_generated_for_a_scan_row_stores_it_and_binds_to_the_new_row(
    box_api, monkeypatch
):
    client, runtime = box_api
    monkeypatch.setattr(
        channel_addresses, "channel_urls", lambda runtime: ["http://192.168.8.1:8080"]
    )

    response = client.post(
        ENROLLMENT_PATH,
        json={"name": "", "device_id": "scan:aa:bb:cc:dd:ee:09"},
    )

    assert response.status_code == 200
    ticket = runtime.enrollments.get(response.json()["token"])
    assert ticket["device_id"] == "adopted-id"


def test_a_link_for_an_unknown_device_is_refused_typed(box_api, monkeypatch):
    client, runtime = box_api
    monkeypatch.setattr(
        channel_addresses, "channel_urls", lambda runtime: ["http://192.168.8.1:8080"]
    )

    response = client.post(ENROLLMENT_PATH, json={"name": "", "device_id": "nonsense"})

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "device_unknown"
    assert runtime.enrollments.entries() == []


def test_the_link_is_one_shell_safe_token(box_api, monkeypatch):
    """base64url end to end: no character a shell splits or a URL escapes,
    and the payload decodes to every address plus the ticket."""
    client, runtime = box_api
    monkeypatch.setattr(
        channel_addresses,
        "channel_urls",
        lambda runtime: ["http://192.168.8.1:8080", "http://10.0.0.1:8080"],
    )

    answer = client.post(ENROLLMENT_PATH, json={"name": "laptop"}).json()

    link = answer["link"]
    assert link.startswith("neutrino://enroll/")
    payload_text = link.removeprefix("neutrino://enroll/")
    assert not any(character in payload_text for character in "?&%#;|<> '\"=")
    padded = payload_text + "=" * (-len(payload_text) % 4)
    payload = json.loads(zlib.decompress(base64.urlsafe_b64decode(padded)))
    assert payload["urls"] == ["http://192.168.8.1:8080", "http://10.0.0.1:8080"]
    assert payload["token"] == answer["token"]
    assert payload["key"] == FINGERPRINT
    assert payload["role"] == "agent"
    assert "qr_link" not in answer


def test_a_lapsed_ticket_is_swept_when_the_next_one_is_generated(box_api, monkeypatch):
    client, runtime = box_api
    monkeypatch.setattr(
        channel_addresses, "channel_urls", lambda runtime: ["http://192.168.8.1:8080"]
    )
    runtime.enrollments.put("stale", kind="client", expires_at=0.0)

    response = client.post(ENROLLMENT_PATH, json={"name": "laptop"})

    assert response.status_code == 200
    assert runtime.enrollments.spend("stale") is None
    assert len(runtime.enrollments.entries()) == 1


# --- the agent's verbs: each press is one command {module: agent, verb} ---


def wait_for_streams(sessions, count: int) -> list:
    deadline = time.monotonic() + 5
    while len(sessions.streams) < count and time.monotonic() < deadline:
        time.sleep(0.02)
    return sessions.streams


def test_killing_a_process_is_the_kill_verb(box_api):
    client, runtime = box_api
    runtime.agent_sessions.online.add(DEVICE)

    answer = client.post(
        f"{DEVICE_PATH}/process/kill", json={"device_id": DEVICE, "pid": 42}
    )

    assert answer.status_code == 200
    assert runtime.agent_sessions.commands == [(DEVICE, "agent", "kill", {"pid": 42})]


def test_a_process_the_machine_no_longer_has_is_404(box_api):
    client, runtime = box_api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.agent_sessions.outcomes["kill"] = {
        "exit_code": 1,
        "code": "process_missing",
        "params": {"pid": 42},
    }

    answer = client.post(
        f"{DEVICE_PATH}/process/kill", json={"device_id": DEVICE, "pid": 42}
    )

    assert answer.status_code == 404
    assert answer.json()["detail"]["code"] == "process_missing"


def test_the_remote_desktop_read_is_one_verb_per_product_answered_from_its_result(
    box_api,
):
    client, runtime = box_api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.agent_sessions.outcomes["remote_desktop_read"] = {
        "exit_code": 0,
        "result": {"is_installed": True, "is_running": False, "session_id": "1 2 3"},
    }

    answer = client.get(f"{DEVICE_PATH}/remote_desktop", params={"device_id": DEVICE})

    assert answer.status_code == 200
    anydesk = answer.json()["anydesk"]
    assert (anydesk["is_installed"], anydesk["is_running"]) == (True, False)
    assert anydesk["session_id"] == "1 2 3"
    assert runtime.agent_sessions.commands == [
        (DEVICE, "agent", "remote_desktop_read", {"product": "anydesk"}),
        (DEVICE, "agent", "remote_desktop_read", {"product": "teamviewer"}),
    ]


def test_a_reboot_opens_the_reboot_verb_as_a_task(box_api):
    client, runtime = box_api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.agent_sessions.scripts["command"] = lambda args: (
        [],
        {"code": "", "params": {"exit_code": 0}},
    )

    started = client.post(f"{DEVICE_PATH}/reboot", json={"device_id": DEVICE})

    assert started.status_code == 200
    (stream,) = wait_for_streams(runtime.agent_sessions, 1)
    assert stream.kind == "command"
    assert stream.args == {"module": "agent", "verb": "reboot"}


def test_setting_a_remote_desktop_password_opens_its_verb_as_a_task(box_api):
    client, runtime = box_api
    runtime.agent_sessions.online.add(DEVICE)
    runtime.agent_sessions.scripts["command"] = lambda args: (
        [],
        {"code": "", "params": {"exit_code": 0}},
    )

    started = client.post(
        f"{DEVICE_PATH}/remote_desktop/password/set",
        json={
            "device_id": DEVICE,
            "product": "anydesk",
            "password": "hunter2hunter2",  # scan: allow
        },
    )

    assert started.status_code == 200
    (stream,) = wait_for_streams(runtime.agent_sessions, 1)
    assert stream.args == {
        "module": "agent",
        "verb": "remote_desktop_password_set",
        "product": "anydesk",
        "password": "hunter2hunter2",  # scan: allow
    }


# --- the install pane: every install task on the device, newest first ---


def test_the_install_output_is_the_devices_install_tasks_newest_first(box_api):
    import asyncio

    from neutrino_hub.web.channel_serve import module_task_label

    client, runtime = box_api

    async def tasks():
        async def lines(text: str):
            yield text

        runtime.tasks.start(
            label=f"install_client {DEVICE}", source=lines("[installed]\n")
        )
        runtime.tasks.start(
            label=module_task_label(DEVICE, "fakedesk"), source=lines("[failed]\n")
        )
        runtime.tasks.start(label="install_client other", source=lines("x"))
        runtime.tasks.start(label=f"reboot {DEVICE}", source=lines("x"))
        runtime.tasks.start(label="reinstall other", source=lines("x"))
        for _ in range(3):
            await asyncio.sleep(0)

    asyncio.run(tasks())

    answer = client.get(f"{DEVICE_PATH}/install_output", params={"device_id": DEVICE})

    assert answer.status_code == 200
    tasks = answer.json()["tasks"]
    assert [(task["module"], task["title"]) for task in tasks] == [
        ("fakedesk", "FakeDesk"),
        ("", ""),
    ]
    assert tasks[0]["output"] == "[failed]\n"
    assert tasks[0]["is_finished"] is True
    assert tasks[0]["exit_code"] == 0
    assert tasks[1]["output"] == "[installed]\n"


def test_the_install_output_holds_the_agents_install_of_itself(box_api, monkeypatch):
    """Update agent on the machine page runs the agent's reinstall."""
    import asyncio

    client, runtime = box_api

    async def reinstalled(runtime, key):
        yield "reinstall launched\n"

    monkeypatch.setattr(devices_router, "_require_online", lambda runtime, key: key)
    monkeypatch.setattr(devices_router, "_reinstall_stream", reinstalled)

    started = client.post(f"{DEVICE_PATH}/agent/reinstall", json={"device_id": DEVICE})

    async def settle():
        for _ in range(3):
            await asyncio.sleep(0)

    asyncio.run(settle())
    answer = client.get(f"{DEVICE_PATH}/install_output", params={"device_id": DEVICE})

    assert started.status_code == 200
    tasks = answer.json()["tasks"]
    assert [(task["task_id"], task["module"]) for task in tasks] == [
        (started.json()["task_id"], "")
    ]
    assert tasks[0]["output"] == "reinstall launched\n"


def link_urls(link: str) -> list:
    """The ``urls`` a link carries."""
    import base64
    import zlib

    text = link.removeprefix("neutrino://enroll/")
    payload = zlib.decompress(base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)))
    return json.loads(payload)["urls"]


def test_the_hubs_own_link_names_loopback_alone_when_nothing_is_exposed(
    box_api, monkeypatch
):
    client, runtime = box_api
    runtime.settings = {}
    monkeypatch.setattr(channel_addresses, "channel_urls", lambda runtime: [])

    response = client.post(ENROLLMENT_PATH, json={"name": "", "is_hub": True})

    assert response.status_code == 200
    assert link_urls(response.json()["link"]) == ["tcp://127.0.0.1:8443"]


def test_the_hubs_own_link_names_loopback_before_the_exposed_addresses(
    box_api, monkeypatch
):
    client, runtime = box_api
    runtime.settings = {}
    monkeypatch.setattr(
        channel_addresses, "channel_urls", lambda runtime: ["tcp://192.168.8.1:8443"]
    )

    hub_link = client.post(ENROLLMENT_PATH, json={"name": "", "is_hub": True})
    other_link = client.post(ENROLLMENT_PATH, json={"name": ""})

    assert link_urls(hub_link.json()["link"]) == [
        "tcp://127.0.0.1:8443",
        "tcp://192.168.8.1:8443",
    ]
    assert link_urls(other_link.json()["link"]) == ["tcp://192.168.8.1:8443"]
