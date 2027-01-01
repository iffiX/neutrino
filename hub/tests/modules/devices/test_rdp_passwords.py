"""The seat password a machine's desktop is shared behind.

The hub makes it: nobody types it and nobody is shown it. A machine
reporting the remote desktop host installed is given one, sealed under the
vault's data key in ``config/devices/<dir>/rdp.json``, and the composed
desired state is the only place it opens again. Making one pushes the state
that carries it. A locked vault seals nothing and leaves the machine for
its next report.
"""

import json
import string

import pytest

from neutrino_hub.modules.credentials.vault import seal_bytes
from neutrino_hub.modules.devices import agent_reports
from neutrino_hub.modules.devices import desired_state as desired_state_module
from neutrino_hub.modules.channel.constants import CHANNEL_ROLE_AGENT
from neutrino_hub.modules.channel.sessions import ChannelSessionRegistry
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.registry import ManagedDevice
from neutrino_hub.modules.services.device_shares import DeviceShareRegistry
from tests.conftest import (
    StubHubForwards,
    StubEngineProviders,
    StubOllamaKeptModels,
    StubPublishedServices,
    unlock_vault,
)

DEVICE = "device-one"
RDP_PATH = f"devices/{DEVICE}/rdp.json"
PLATFORM = {"os": "linux", "family": "debian", "arch": "amd64"}


class ReportingRuntime:
    """The report path, with a real store under a temporary config root."""

    def __init__(self):
        self.device_metrics: dict = {}
        self.device_modules: dict = {}
        self.device_platform: dict = {}
        self.device_hostname: dict = {}
        self.device_accounts: dict = {}
        self.device_interfaces: dict = {}
        self.device_address: dict = {}
        self.device_last_error: dict = {}
        self.device_shares = DeviceShareRegistry()
        self.published_services = StubPublishedServices()
        self.hub_forwards = StubHubForwards()
        self.engine_providers = StubEngineProviders()
        self.ollama_kept = StubOllamaKeptModels()
        self.agent_sessions = ChannelSessionRegistry(CHANNEL_ROLE_AGENT)
        self.desired_states = DesiredStateStore()
        self.pushed: list = []

    def push_desired_state(self, key: str) -> None:
        self.pushed.append(key)


@pytest.fixture
def config(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "resolved_modules", lambda platform: {})
    return tmp_path


@pytest.fixture
def locked(monkeypatch, tmp_path):
    """A box with no data key: nothing seals until somebody unlocks it."""
    empty = tmp_path / "no_state"
    empty.mkdir()
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_STATE_ROOT", empty)


def report(**sections) -> dict:
    body = {
        "type": "report",
        "machine": {"metrics": {}, "accounts": []},
        "modules": {"remote_desktop": {"state": "running"}},
        # A share an old command made: the one a hub adopts.
        "desktop": {
            "is_shared": True,
            "origin": "command",
            "share_id": "s1",
            "port": 21118,
        },
        "error": None,
    }
    body.update(sections)
    return body


def beat(runtime, **fields) -> None:
    agent_reports.record_report(
        runtime, ManagedDevice(id=DEVICE, name="testbox"), report(**fields)
    )


def stored(config) -> dict:
    return json.loads((config / RDP_PATH).read_text())


def test_a_machine_whose_switch_is_on_is_given_one(config, monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    runtime = ReportingRuntime()

    beat(runtime)

    password = runtime.desired_states.seat_password(DEVICE)
    assert len(password) == 22
    assert set(password) <= set(string.ascii_letters + string.digits)


def test_the_password_is_pushed_the_moment_it_exists(config, monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    runtime = ReportingRuntime()

    beat(runtime)
    beat(runtime)

    assert runtime.pushed == [DEVICE]


def test_a_machine_that_needs_no_new_password_is_pushed_nothing(
    config, locked, monkeypatch, tmp_path
):
    runtime = ReportingRuntime()

    runtime.desired_states.set_remote_desktop(DEVICE, False)
    beat(runtime)
    beat(runtime)

    assert runtime.pushed == []


def test_a_later_report_keeps_the_password_the_machine_already_has(
    config, monkeypatch, tmp_path
):
    unlock_vault(monkeypatch, tmp_path)
    runtime = ReportingRuntime()
    beat(runtime)
    first = runtime.desired_states.seat_password(DEVICE)

    beat(runtime)
    beat(runtime)

    assert runtime.desired_states.seat_password(DEVICE) == first


def test_a_machine_whose_switch_is_off_is_given_none(config, monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    runtime = ReportingRuntime()

    beat(runtime, desktop={"is_shared": False})

    assert not (config / RDP_PATH).exists()
    assert runtime.desired_states.seat_password(DEVICE) == ""


def test_a_locked_vault_leaves_it_for_the_next_report(
    config, locked, monkeypatch, tmp_path
):
    runtime = ReportingRuntime()

    beat(runtime)

    assert not (config / RDP_PATH).exists()
    assert runtime.desired_states.seat_password(DEVICE) == ""

    unlock_vault(monkeypatch, tmp_path)
    beat(runtime)

    assert runtime.desired_states.seat_password(DEVICE) != ""


def test_what_lands_under_config_is_sealed_and_nowhere_in_plain_text(
    config, monkeypatch, tmp_path
):
    unlock_vault(monkeypatch, tmp_path)
    store = DesiredStateStore()
    store.ensure_seat_password(DEVICE)

    password = store.seat_password(DEVICE)

    assert set(stored(config)) == {"seat_password_sealed"}
    assert set(stored(config)["seat_password_sealed"]) == {"nonce", "data"}
    written = [path for path in config.rglob("*") if path.is_file()]
    assert written
    for path in written:
        assert password not in path.read_text()


def test_compose_hands_the_machine_the_opened_password(config, monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    store = DesiredStateStore()
    store.ensure_seat_password(DEVICE)

    desired, _ = store.compose(DEVICE, PLATFORM)

    assert desired["desktop"] == {"seat_password": store.seat_password(DEVICE)}
    assert desired["desktop"]["seat_password"] != ""


def test_a_seal_this_box_cannot_open_composes_empty(config, monkeypatch, tmp_path):
    """A beat degrades rather than failing: the machine is handed no password
    and the next state it is pushed carries whatever this box can open."""
    unlock_vault(monkeypatch, tmp_path)
    store = DesiredStateStore()
    (config / f"devices/{DEVICE}").mkdir(parents=True)
    (config / RDP_PATH).write_text(
        json.dumps({"seat_password_sealed": seal_bytes(b"other", b"wrong")})
    )

    desired, _ = store.compose(DEVICE, PLATFORM)

    assert desired["desktop"] == {"seat_password": ""}


def test_a_reset_replaces_the_password(config, monkeypatch, tmp_path):
    unlock_vault(monkeypatch, tmp_path)
    store = DesiredStateStore()
    store.ensure_seat_password(DEVICE)
    first = store.seat_password(DEVICE)

    store.reset_seat_password(DEVICE)

    assert store.seat_password(DEVICE) != first
    assert set(stored(config)) == {"seat_password_sealed"}
