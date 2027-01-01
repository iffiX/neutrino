"""What the runtime does when an agent's channel opens or ends, and when an
overlay's device moves.

The devices page is told, the published list is recomposed, and every
client is handed its state, whose terminals list each machine's presence,
so a client's dots follow the machines at once rather than at its next
report. A published list that moves has every client pushed on a thread of
its own. An overlay device found at run time that the loaded ruleset does not
name yet runs one converge step, and nothing else does; so do network
resolvers the last render did not use. A machine's state keeps its hash
while the gateway is down or serves nothing and an account is signed in, and
moves once when the last account goes.
"""

import json
import threading
import time

import pytest

from neutrino_hub.modules.channel.constants import CHANNEL_ROLE_CLIENT
from neutrino_hub.modules.channel.sessions import (
    ChannelSession,
    ChannelSessionRegistry,
)
from neutrino_hub.modules.clients import ai_keys
from neutrino_hub.modules.cliproxyapi import ops as cliproxyapi_ops
from neutrino_hub.modules.cliproxyapi.config import CliproxyApiClientKey
from neutrino_hub.modules.devices.constants import DEVICE_AI_CLAUDE_SLOTS
from neutrino_hub.modules.devices import desired_state as desired_state_module
from neutrino_hub.modules.devices.accounts import DeviceAccount, DeviceAccountStore
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.retry_marks import DeviceRetryMarks
from neutrino_hub.modules.overlay.constants import OVERLAY_ENGINES
from neutrino_hub.modules.router import controller, routes
from neutrino_hub.web import channel_state
from neutrino_hub.web import panel_runtime as runtime_module
from neutrino_hub.web.constants import WEB_EVENT_DEVICES, WEB_EVENT_SERVICES
from neutrino_hub.utils.json_file import CONFIG_WRITE_LOCK
from neutrino_hub.web.module_making import ModuleMaking
from neutrino_hub.web.panel_runtime import PanelRuntime
from tests.conftest import unlock_vault

LINUX = {"os": "linux", "family": "debian", "arch": "amd64"}
UNREACHABLE = (False, {"code": "gateway_unreachable", "params": {}}, [])
NO_MODELS = (True, {"code": "gateway_no_models", "params": {}}, [])


class RecordingEvents:
    def __init__(self):
        self.published = []

    def publish(self, event_type, key="", data=None):
        self.published.append(event_type)


class CountingServices:
    def __init__(self):
        self.refreshes = 0

    def schedule_refresh(self) -> None:
        self.refreshes += 1


def test_an_agent_coming_or_going_pushes_every_client_its_state(monkeypatch):
    pushed = []
    done = threading.Event()

    def push_states(runtime, role):
        pushed.append((runtime, role, threading.current_thread().name))
        done.set()

    monkeypatch.setattr(runtime_module.channel_state, "push_states", push_states)
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.events = RecordingEvents()
    panel.published_services = CountingServices()

    panel._publish_devices()

    assert done.wait(timeout=5)
    assert pushed == [(panel, CHANNEL_ROLE_CLIENT, "client_state_push")]
    assert panel.events.published == [WEB_EVENT_DEVICES]
    assert panel.published_services.refreshes == 1


def test_a_moved_list_pushes_every_client_on_a_thread_of_its_own(monkeypatch):
    pushed = []
    done = threading.Event()

    def push_states(runtime, role):
        pushed.append((runtime, role, threading.current_thread().name))
        done.set()

    monkeypatch.setattr(runtime_module.channel_state, "push_states", push_states)
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.events = RecordingEvents()

    panel._services_changed()

    assert done.wait(timeout=5)
    assert pushed == [(panel, CHANNEL_ROLE_CLIENT, "client_state_push")]
    assert panel.events.published == [WEB_EVENT_SERVICES]


class CountingConverge:
    def __init__(self):
        self.passes = 0

    def __call__(self, only=None) -> str:
        self.passes += 1
        return "applied"


def following(monkeypatch, found: dict, recorded: "dict | None") -> tuple:
    """A runtime on EasyTier whose devices are found as given."""
    if recorded is not None:
        controller.ROUTER_OVERLAY_DEVICES_PATH.write_text(json.dumps(recorded))
    monkeypatch.setattr(
        runtime_module,
        "read_config",
        lambda name: {"overlays": [{"provider": "easytier"}]},
    )
    monkeypatch.setattr(runtime_module, "overlay_devices", lambda network: found)
    monkeypatch.setattr(runtime_module, "read_proxy_routing", lambda: {})
    passes = CountingConverge()
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.converge_network_blocking = passes
    return panel, passes


def test_a_new_overlay_device_runs_one_converge(monkeypatch):
    panel, passes = following(monkeypatch, {"easytier": ["tun0"]}, {"easytier": []})

    assert panel.follow_overlay_devices() is True
    assert passes.passes == 1


def test_the_device_the_ruleset_already_names_runs_nothing(monkeypatch):
    panel, passes = following(
        monkeypatch, {"easytier": ["tun0"]}, {"easytier": ["tun0"]}
    )

    assert panel.follow_overlay_devices() is False
    assert passes.passes == 0


def test_an_engine_unit_started_again_runs_one_converge(monkeypatch):
    """A unit that starts again has a cgroup of a new id, which the loaded
    ruleset does not match."""
    panel, passes = following(
        monkeypatch, {"easytier": ["tun0"]}, {"easytier": ["tun0"]}
    )
    path = "system.slice/neutrino_hub_easytier.service"
    controller.ROUTER_ENGINE_CGROUPS_PATH.write_text(json.dumps({path: 11}))
    monkeypatch.setattr(runtime_module, "engine_cgroups", lambda routing: {path: 12})

    assert panel.follow_overlay_devices() is True
    assert passes.passes == 1


def test_the_engine_cgroups_the_ruleset_already_names_run_nothing(monkeypatch):
    panel, passes = following(
        monkeypatch, {"easytier": ["tun0"]}, {"easytier": ["tun0"]}
    )
    path = "system.slice/neutrino_hub_easytier.service"
    controller.ROUTER_ENGINE_CGROUPS_PATH.write_text(json.dumps({path: 11}))
    monkeypatch.setattr(runtime_module, "engine_cgroups", lambda routing: {path: 11})

    assert panel.follow_overlay_devices() is False
    assert passes.passes == 0


def test_outside_linux_a_moved_network_set_runs_one_converge(on_windows, monkeypatch):
    """The firewall rules are written again when an adapter comes back under
    a new name or an exposed segment's network moves, from the same pass
    that follows the overlay devices."""
    panel, passes = following(
        monkeypatch, {"easytier": ["tun0"]}, {"easytier": ["tun0"]}
    )
    monkeypatch.setattr(runtime_module, "is_network_set_moved", lambda: True)

    assert panel.follow_overlay_devices() is True
    assert passes.passes == 1


def test_outside_linux_the_network_set_the_rules_name_runs_nothing(
    on_windows, monkeypatch
):
    panel, passes = following(
        monkeypatch, {"easytier": ["tun0"]}, {"easytier": ["tun0"]}
    )
    monkeypatch.setattr(runtime_module, "is_network_set_moved", lambda: False)

    assert panel.follow_overlay_devices() is False
    assert passes.passes == 0


def test_on_linux_firewalld_holding_other_rules_runs_one_converge(monkeypatch):
    """firewalld started at a later boot, or reloaded, holds none of the
    hub's runtime rules."""
    panel, passes = following(monkeypatch, {}, {})
    monkeypatch.setattr(runtime_module, "is_firewalld_moved", lambda: True)

    assert panel.follow_overlay_devices() is True
    assert passes.passes == 1


def test_on_linux_firewalld_holding_the_rules_runs_nothing(monkeypatch):
    panel, passes = following(monkeypatch, {}, {})
    monkeypatch.setattr(runtime_module, "is_firewalld_moved", lambda: False)

    assert panel.follow_overlay_devices() is False
    assert passes.passes == 0


def test_the_network_carries_the_devices_the_ruleset_names(monkeypatch):
    panel, _ = following(monkeypatch, {}, {"easytier": ["tun0"]})

    assert panel.network().exposed_overlay_device_names == ["tun0"]


# --- the network's resolvers --------------------------------------------------

LEASED = [{"address": "192.168.1.1", "port": 53}]


def following_resolvers(monkeypatch, routing: dict, found: list) -> tuple:
    """A runtime whose network's resolvers are read as given."""
    files = {"router/network.json": {"mode": "router"}, "xray/routing.json": routing}
    monkeypatch.setattr(runtime_module, "read_config", lambda name: dict(files[name]))
    monkeypatch.setattr(runtime_module, "read_network_resolvers", lambda network: found)
    passes = CountingConverge()
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.converge_network_blocking = passes
    panel.proxy = FakeProxy(routing)
    return panel, passes


class FakeProxy:
    """The proxy's part, holding the routing options the test gave."""

    def __init__(self, routing: dict):
        self._routing = routing

    def routing(self) -> dict:
        return dict(self._routing)

    def has_direct_resolvers(self, routing: dict) -> bool:
        return bool(routing.get("direct_dns"))


def test_a_lease_naming_new_resolvers_runs_one_converge(monkeypatch):
    routes.record_network_resolvers([{"address": "223.5.5.5", "port": 53}])
    panel, passes = following_resolvers(monkeypatch, {"direct_dns": []}, LEASED)

    assert panel.follow_network_resolvers() is True
    assert passes.passes == 1


def test_the_resolvers_the_last_render_used_run_nothing(monkeypatch):
    routes.record_network_resolvers(LEASED)
    panel, passes = following_resolvers(monkeypatch, {"direct_dns": []}, LEASED)

    assert panel.follow_network_resolvers() is False
    assert passes.passes == 0


@pytest.mark.feature("proxy")
def test_outside_linux_a_direct_list_of_its_own_reads_nothing(on_windows, monkeypatch):
    """No dnsmasq runs there, so the network's resolvers matter only while
    the direct list follows them."""
    panel, passes = following_resolvers(
        monkeypatch, {"direct_dns": [{"address": "119.29.29.29", "port": 53}]}, LEASED
    )
    monkeypatch.setattr(
        runtime_module,
        "read_network_resolvers",
        lambda network: pytest.fail("read with a direct list of its own"),
    )

    assert panel.follow_network_resolvers() is False
    assert passes.passes == 0


class OwnMachineDevices:
    """The device rows: one on the hub's own machine, one elsewhere."""

    def __init__(self):
        self.rows = {
            "own": type(
                "Row",
                (),
                {
                    "machine_id": "hub-machine",
                    "id": "own",
                    "name": "own",
                    "ipv4_address": "",
                },
            )(),
            "other": type(
                "Row",
                (),
                {
                    "machine_id": "laptop",
                    "id": "other",
                    "name": "other",
                    "ipv4_address": "",
                },
            )(),
        }

    def get(self, key):
        return self.rows.get(key)

    def all_stored(self):
        return list(self.rows.values())


def test_the_hubs_own_device_is_handed_loopback_first(monkeypatch):
    """A state whose addresses lack loopback would take it from the hub's own
    agent; its state names loopback first, every other device's does not."""
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    devices = OwnMachineDevices()
    monkeypatch.setattr(runtime_module, "DeviceRegistry", lambda: devices)
    monkeypatch.setattr(runtime_module, "machine_id", lambda: "hub-machine")
    monkeypatch.setattr(runtime_module, "channel_urls", lambda runtime: [])
    monkeypatch.setattr(
        runtime_module, "own_agent_urls", lambda runtime: ["tcp://127.0.0.1:8443"]
    )

    assert panel._device_urls("own") == ["tcp://127.0.0.1:8443"]
    assert panel._device_urls("other") == []
    assert panel._device_urls("gone") == []


class ComposingStates:
    """The desired-state store: what each compose was asked."""

    def __init__(self):
        self.composed: dict = {}

    def is_ai_tools_enabled(self, key):
        return False

    def uses_gateway_models(self, key, wanted=None):
        return False

    def modules(self, key):
        return {}

    def compose(self, key, platform, **kwargs):
        self.composed[key] = kwargs
        return {}, "h"


class NoRetryMarks:
    def marks(self, key):
        return {}


def test_the_hubs_own_device_is_composed_as_the_hub_machine(monkeypatch):
    """Its AI tools reach the gateway itself, every other device's its agent's forward."""
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.desired_states = ComposingStates()
    panel.device_platform = {}
    panel.device_modules = {}
    panel.device_address = {}
    panel.device_account_details = {}
    panel.device_hostname = {}
    panel.module_releases = None
    devices = OwnMachineDevices()
    monkeypatch.setattr(runtime_module, "DeviceRegistry", lambda: devices)
    monkeypatch.setattr(runtime_module, "DeviceRetryMarks", NoRetryMarks)
    monkeypatch.setattr(runtime_module, "machine_id", lambda: "hub-machine")
    monkeypatch.setattr(runtime_module, "channel_urls", lambda runtime: [])
    monkeypatch.setattr(runtime_module, "own_agent_urls", lambda runtime: [])

    for key in ("own", "other", "gone"):
        panel.desired_state_for(key)

    composed = panel.desired_states.composed
    assert composed["own"]["is_hub_machine"] is True
    assert composed["other"]["is_hub_machine"] is False
    assert composed["gone"]["is_hub_machine"] is False


def test_each_device_s_state_is_composed_with_its_reported_newest_runs(monkeypatch):
    """A failed upgrade's note counts, and a running row's version counts."""
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.desired_states = ComposingStates()
    panel.device_platform = {}
    panel.device_modules = {}
    panel.device_address = {}
    panel.device_account_details = {}
    panel.device_hostname = {}
    panel.module_releases = None
    panel.device_modules = {
        "other": {
            "gitea": {"state": "failed", "newest_run": "28.0.0"},
            "ayakaleaf": {"state": "running", "details": {"version": "6.3.2"}},
            "siyuan": {"state": "stopped", "details": {"version": "3.6.0"}},
        }
    }
    devices = OwnMachineDevices()
    monkeypatch.setattr(runtime_module, "DeviceRegistry", lambda: devices)
    monkeypatch.setattr(runtime_module, "DeviceRetryMarks", NoRetryMarks)
    monkeypatch.setattr(runtime_module, "machine_id", lambda: "hub-machine")
    monkeypatch.setattr(runtime_module, "channel_urls", lambda runtime: [])
    monkeypatch.setattr(runtime_module, "own_agent_urls", lambda runtime: [])

    panel.desired_state_for("other")

    assert panel.desired_states.composed["other"]["newest_runs"] == {
        "gitea": "28.0.0",
        "ayakaleaf": "6.3.2",
    }


def gateway_reader(monkeypatch, tmp_path, answers: list) -> PanelRuntime:
    """A panel whose machine `other` has SiYuan, DeepSeek Harness and the AI
    tools on for ann.

    Each gateway probe returns the next of ``answers``.
    """
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    gateway = cliproxyapi_ops.load_config()
    gateway.hub_key = CliproxyApiClientKey.generated("hub")
    cliproxyapi_ops.save_config(gateway)
    store = DesiredStateStore()
    DeviceAccountStore(store).add(
        "other",
        DeviceAccount(
            account="ann",
            tool_configs={
                row: {"is_enabled": True}
                for row in ("claude", "codex", "gemini", "opencode", "siyuan", "dsh")
            },
        ),
    )
    for module in ("siyuan", "dsh"):
        store.set_enabled_accounts("other", module, ["ann"])
        ai_keys.settle_instance_keys(store, "other", module, "other")
        store.set_want("other", module, "running")
    ai_keys.ensure_device_key("other", "other")

    def probe(self, *, port, client_key):
        return answers.pop(0)

    monkeypatch.setattr(cliproxyapi_ops.CliproxyApiConfigApplier, "probe", probe)
    monkeypatch.setattr(cliproxyapi_ops, "CLIPROXYAPI_SERVED_MODELS_TTL_S", -1.0)
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.desired_states = store
    panel.served_models = cliproxyapi_ops.CliproxyApiServedModelCache()
    panel.device_platform = {"other": LINUX}
    panel.device_modules = {}
    panel.device_address = {}
    panel.device_account_details = {}
    panel.device_hostname = {}
    panel.module_releases = None
    devices = OwnMachineDevices()
    monkeypatch.setattr(runtime_module, "DeviceRegistry", lambda: devices)
    monkeypatch.setattr(runtime_module, "DeviceRetryMarks", NoRetryMarks)
    monkeypatch.setattr(runtime_module, "machine_id", lambda: "hub-machine")
    monkeypatch.setattr(runtime_module, "channel_urls", lambda runtime: [])
    monkeypatch.setattr(runtime_module, "own_agent_urls", lambda runtime: [])
    return panel


def test_a_state_composed_during_a_press_carries_the_want_with_its_mark(
    monkeypatch, tmp_path
):
    """A press writes the want, then the retry mark. A state composed between
    the two waits for the mark."""
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    marks = DeviceRetryMarks(path=tmp_path / "marks.json")
    store = DesiredStateStore()
    store.set_want("other", "fakedesk", "running")
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.desired_states = store
    panel.device_platform = {"other": LINUX}
    panel.device_modules = {}
    panel.device_address = {}
    panel.device_account_details = {}
    panel.device_hostname = {}
    panel.module_releases = None
    devices = OwnMachineDevices()
    monkeypatch.setattr(runtime_module, "DeviceRegistry", lambda: devices)
    monkeypatch.setattr(runtime_module, "DeviceRetryMarks", lambda: marks)
    monkeypatch.setattr(runtime_module, "machine_id", lambda: "hub-machine")
    monkeypatch.setattr(runtime_module, "channel_urls", lambda runtime: [])
    monkeypatch.setattr(runtime_module, "own_agent_urls", lambda runtime: [])
    monkeypatch.setattr(
        panel, "_gateway_models_for", lambda key, **kwargs: [], raising=False
    )
    composed: list = []
    reader = threading.Thread(
        target=lambda: composed.append(panel.desired_state_for("other"))
    )

    with CONFIG_WRITE_LOCK:
        store.set_want("other", "fakedesk", "stopped")
        reader.start()
        reader.join(0.3)
        mark = marks.mark("other", "fakedesk")
    reader.join(5)

    ((_, state),) = composed
    entry = state["modules"]["fakedesk"]
    assert (entry["want"], entry["retry_mark"]) == ("stopped", mark)


def sign_in(tmp_path):
    """Write an account's token file into the gateway's auth directory."""
    auth = tmp_path / "state" / "cliproxyapi" / "auth"
    auth.mkdir(parents=True, exist_ok=True)
    token = auth / "claude-ann.json"
    token.write_text('{"type":"claude"}', encoding="utf-8")
    return token


def test_a_gateway_outage_leaves_the_state_and_a_new_list_moves_it_once(
    monkeypatch, tmp_path
):
    """A machine with SiYuan and the AI tools on for an account, and an
    account signed in on the AI page. A stopped gateway and one that serves
    nothing give the same state, and a model added gives a new state once."""
    answers = [(True, None, ["m1"]), UNREACHABLE, NO_MODELS, (True, None, ["m1", "m2"])]
    panel = gateway_reader(monkeypatch, tmp_path, answers)
    sign_in(tmp_path)

    states = [panel.desired_state_for("other") for _ in range(4)]

    hashes = [state_hash for state_hash, _ in states]
    assert hashes[0] == hashes[1] == hashes[2] != hashes[3]
    models = [state["modules"]["siyuan"]["config"]["models"] for _, state in states]
    assert models == [["m1"], ["m1"], ["m1"], ["m1", "m2"]]
    dsh = [state["modules"]["dsh"]["config"]["models"] for _, state in states]
    assert dsh == models
    assert all(state["ai_tools"]["is_enabled"] for _, state in states)


def test_the_last_account_signed_out_empties_the_state_once(monkeypatch, tmp_path):
    """The same machine. With no account and no provider left, a gateway
    that serves nothing gives a new state once, with SiYuan's models empty
    and the AI tools off, and a stopped gateway leaves it."""
    answers = [(True, None, ["m1"]), NO_MODELS, UNREACHABLE, NO_MODELS]
    panel = gateway_reader(monkeypatch, tmp_path, answers)
    token = sign_in(tmp_path)

    states = [panel.desired_state_for("other")]
    token.unlink()
    states += [panel.desired_state_for("other") for _ in range(3)]

    hashes = [state_hash for state_hash, _ in states]
    assert hashes[0] != hashes[1] == hashes[2] == hashes[3]
    models = [state["modules"]["siyuan"]["config"]["models"] for _, state in states]
    assert models == [["m1"], [], [], []]
    dsh = [state["modules"]["dsh"]["config"]["models"] for _, state in states]
    assert dsh == models
    assert [state["ai_tools"]["is_enabled"] for _, state in states] == [
        True,
        False,
        False,
        False,
    ]


def test_the_default_model_fills_the_ai_tools_and_siyuan_and_a_new_pick_moves_the_state(
    monkeypatch, tmp_path
):
    """The same machine, the gateway serving m1 and m2. Unset, the AI tools'
    unchosen models and SiYuan's model are m1; picking m2 moves the state
    once to m2; a pick the gateway no longer serves falls back to m1."""
    answers = [(True, None, ["m1", "m2"])] * 3 + [(True, None, ["m1"])]
    panel = gateway_reader(monkeypatch, tmp_path, list(answers))
    sign_in(tmp_path)

    def pick(model: str) -> None:
        config = cliproxyapi_ops.load_config()
        config.default_model = model
        cliproxyapi_ops.save_config(config)

    unset = panel.desired_state_for("other")
    pick("m2")
    picked = panel.desired_state_for("other")
    again = panel.desired_state_for("other")
    gone = panel.desired_state_for("other")

    def filled(state) -> list:
        (account,) = state["ai_tools"]["accounts"]
        configs = account["tool_configs"]
        return [
            *(configs["claude"][slot] for slot in DEVICE_AI_CLAUDE_SLOTS),
            configs["codex"]["model"],
            configs["gemini"]["model"],
            configs["opencode"]["model"],
            state["modules"]["siyuan"]["config"]["model"],
        ]

    assert set(filled(unset[1])) == {"m1"}
    assert set(filled(picked[1])) == {"m2"}
    assert set(filled(gone[1])) == {"m1"}
    assert unset[0] != picked[0] == again[0] != gone[0]
    assert cliproxyapi_ops.load_config().default_model == "m2"


class SlowEnginePart:
    """NetBird's part on a hub whose own daemon is not running: its status
    command takes ten seconds before it gives up."""

    asked = 0

    def address(self):
        SlowEnginePart.asked += 1
        time.sleep(10)
        return ""


def slow_engines(monkeypatch):
    from neutrino_hub.modules.easytier import ops as easytier_ops
    from neutrino_hub.modules.overlay import ops as overlay_ops

    SlowEnginePart.asked = 0
    monkeypatch.setattr(
        overlay_ops, "overlay_parts", lambda: {"netbird": SlowEnginePart}
    )

    def slow_easytier():
        SlowEnginePart.asked += 1
        time.sleep(2)
        return []

    monkeypatch.setattr(easytier_ops, "console_device_names", slow_easytier)
    monkeypatch.setattr(overlay_ops, "console_device_names", slow_easytier)


@pytest.mark.skipif("netbird" not in OVERLAY_ENGINES, reason="this tree has no NetBird")
def test_a_clients_hello_asks_no_engine_and_is_settled_within_a_second(
    on_windows, monkeypatch
):
    """The reported bug: on Windows the welcome waited 24 s on NetBird's and
    EasyTier's status commands, and the app gave up after ten."""
    slow_engines(monkeypatch)
    monkeypatch.setattr(
        runtime_module,
        "_held_addresses",
        lambda is_ipv6: {
            "NetBird": ["100.64.0.5/16"],
            "Ethernet": ["192.168.10.105/24"],
        },
    )
    monkeypatch.setattr(
        runtime_module, "rendered_overlay_devices", lambda: {"netbird": ["NetBird"]}
    )
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.client_scope = {}
    panel.client_sessions = ChannelSessionRegistry(CHANNEL_ROLE_CLIENT)
    session = ChannelSession(
        key="client-one",
        role=CHANNEL_ROLE_CLIENT,
        session_id="s1",
        channel=None,
        loop=None,
        address="100.64.0.9",
    )
    session.local_address = "100.64.0.5"
    panel.client_sessions.attach(session)
    monkeypatch.setattr(panel, "host_scopes", lambda: [], raising=False)

    started = time.monotonic()
    channel_state.note_client_scope(panel, session)
    took = time.monotonic() - started

    assert took < 1.0
    assert SlowEnginePart.asked == 0
    assert panel.overlay_networks() == {
        "netbird": ["100.64.0.5/16"],
        "easytier": [],
        "tailscale": [],
    }
    assert panel.interface_networks() == ["192.168.10.105/24"]
    assert session.reached_through == "netbird"


@pytest.mark.skipif("netbird" not in OVERLAY_ENGINES, reason="this tree has no NetBird")
def test_on_linux_an_engine_the_converge_did_not_record_rides_its_own_device(
    monkeypatch,
):
    from neutrino_hub.modules.overlay import ops as overlay_ops

    slow_engines(monkeypatch)
    monkeypatch.setattr(overlay_ops, "_is_easytier_console_mode", lambda: False)
    monkeypatch.setattr(
        runtime_module,
        "_held_addresses",
        lambda is_ipv6: {"wt0": ["100.64.0.5/16"], "enp1s0": ["192.168.1.5/24"]},
    )
    monkeypatch.setattr(runtime_module, "rendered_overlay_devices", lambda: {})
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)

    assert panel.overlay_networks()["netbird"] == ["100.64.0.5/16"]
    assert panel.interface_networks() == ["192.168.1.5/24"]
    assert SlowEnginePart.asked == 0


# --- the context lengths: computed again, handed on where one changed ---


class CountedCalls:
    """A callable that counts its calls."""

    def __init__(self):
        self.count = 0

    def __call__(self, *args, **kwargs):
        self.count += 1


def test_a_changed_length_hands_the_states_on_once_and_tells_the_ai_page(
    monkeypatch,
):
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel._context_lengths = None
    panel._context_lock = threading.Lock()
    computed = [{"m": {"context_length": 16384}}] * 2 + [
        {"m": {"context_length": 8192}}
    ]
    monkeypatch.setattr(
        panel, "context_lengths", lambda models=None: computed.pop(0), raising=False
    )
    hours = [[], [], [], ["m"]]
    monkeypatch.setattr(
        panel, "hour_cache_models", lambda models=None: hours.pop(0), raising=False
    )
    handed = CountedCalls()
    published = CountedCalls()
    monkeypatch.setattr(panel, "hand_on_gateway_change", handed, raising=False)
    monkeypatch.setattr(panel, "publish_ai_usage", published, raising=False)

    panel.note_context_lengths()
    panel.note_context_lengths()
    assert (handed.count, published.count) == (0, 0)

    panel.note_context_lengths()
    assert (handed.count, published.count) == (1, 1)

    computed.append({"m": {"context_length": 8192}})
    panel.note_context_lengths()
    assert (handed.count, published.count) == (2, 2)


def test_a_gateway_change_offers_each_machine_its_state_and_composes_the_list_again(
    monkeypatch,
):
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    sessions = [
        type("Session", (), {"offered_hash": "h0"})(),
        type("Session", (), {"offered_hash": "h1"})(),
    ]
    panel.agent_sessions = type(
        "Sessions", (), {"sessions": lambda self: list(sessions)}
    )()
    refreshes = CountedCalls()
    panel.published_services = type(
        "Published", (), {"schedule_refresh": lambda self: refreshes()}
    )()
    offered: list = []
    monkeypatch.setattr(
        runtime_module.channel_state,
        "offer_agent_state",
        lambda runtime, session, held: offered.append(held),
    )

    panel.hand_on_gateway_change()

    assert offered == ["h0", "h1"]
    assert refreshes.count == 1


def test_a_write_of_a_file_the_lengths_come_from_computes_them_again(monkeypatch):
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.events = type("Events", (), {"publish": lambda self, *args: None})()
    noted = threading.Event()
    monkeypatch.setattr(panel, "note_context_lengths", noted.set, raising=False)

    panel._publish_config_write("devices/dev-1/siyuan.json")
    assert not noted.wait(0.2)

    panel._publish_config_write("devices/dev-1/modules.json")
    assert noted.wait(5)


def test_the_lengths_come_from_the_stored_files_an_offline_machine_among_them(
    monkeypatch, tmp_path
):
    """Two machines hold qwen, the second offline with a smaller setting, and
    a stored provider aliases a table name; the second machine's
    uninstall takes it out of the pool."""
    from neutrino_hub.modules.ai.registry import AiProviderRegistry

    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    store = DesiredStateStore()
    for key in ("one", "two"):
        store.set_want(key, "ollama", "running")
    cliproxyapi_ops.write_engines(
        [
            {
                "module": "ollama",
                "device_id": key,
                "address": address,
                "models": [
                    {
                        "name": "qwen",
                        "setting_context_length": setting,
                        "trained_context_length": 32768,
                    }
                ],
            }
            for key, address, setting in (
                ("one", "127.0.0.1:1", 65536),
                ("two", "", 16384),
            )
        ]
    )
    AiProviderRegistry().add(
        name="lab",
        kind="custom",
        base_url="http://127.0.0.1:11434/v1",
        secret_id="token-1",
        models=[{"name": "gpt-5.4-mini", "alias": "lab-mini"}],
    )
    catalog = tmp_path / "state" / "cliproxyapi" / "model_catalog.json"
    catalog.write_text(json.dumps({"channels": {}, "accounts": []}))
    panel = object.__new__(PanelRuntime)
    panel.module_making = ModuleMaking(runtime=panel)
    panel.desired_states = store
    monkeypatch.setattr(
        panel, "device_names", lambda: {"one": "One", "two": "Two"}, raising=False
    )

    assert panel.context_lengths(["lab-mini", "qwen"]) == {
        "lab-mini": {
            "context_length": 400000,
            "input_limit": 272000,
            "output_limit": 128000,
        },
        "qwen": {"context_length": 16384, "input_limit": 0, "output_limit": 0},
    }

    store.set_want("two", "ollama", "absent")

    assert panel.context_lengths(["qwen"])["qwen"]["context_length"] == 32768
