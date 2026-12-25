"""The two state documents, and the pushes that hand them down.

An agent's state is the composed desired state under its hash; a client's
is the published list resolved for its scope with the switch, hashed over
both, so two clients from two scopes hold two hashes over one fingerprint.
A push from the panel goes to the one binding named; a push after the
list moved goes to every live client whose hash differs, and to none whose
copy already agrees. Two pushes at once reach the binding in the order
they were composed, and an agent is offered its state only when it has
another. A list that moves during a compose stops no push, and the client's
last state holds the newest list. A machine back online lists the sessions
of its last report until it reports again.
"""

import asyncio
import functools
import threading
import time
import types

import pytest

from neutrino_hub.exceptions import AgentOfflineError
from neutrino_hub.modules.channel.constants import (
    CHANNEL_ROLE_AGENT,
    CHANNEL_ROLE_CLIENT,
)
from neutrino_hub.modules.channel.sessions import (
    ChannelSession,
    ChannelSessionRegistry,
)
from neutrino_hub.modules.clients import services as clients_services
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.modules.services.collector import resolve_entries
from neutrino_hub.modules.services.host_scope import HostScope, link_scope
from neutrino_hub.modules.services.published import PublishedServiceCache
from neutrino_hub.web import channel_state, identity
from neutrino_hub.web.panel_runtime import PanelRuntime
from tests.conftest import FakeChannelSessions, StubDesiredStates
from tests.modules.channel.test_sessions import FakeLocalChannel
from tests.web.test_panel_runtime import RecordingEvents

DEVICE = "device-one"
ENTRY = {
    "id": "web_gitea",
    "type": "web",
    "title": "Gitea",
    "payload": {"url": "http://192.168.100.1:3000"},
    "is_healthy": True,
    "source": "module",
    "description": "",
    "description_code": "gitea_module",
    "description_params": {},
    "record_id": None,
    "detail_code": None,
    "device_id": "",
}
LAN = HostScope(
    id="192.168.100.0/24", cidr="192.168.100.0/24", hub_address="192.168.100.1"
)
OVERLAY = HostScope(id="overlay", cidr="100.64.0.0/16", hub_address="100.64.0.1")


class StubPublishedServices:
    """One list, resolved for whatever scope is asked, under one fingerprint."""

    def __init__(self):
        self.entries = [ENTRY]
        self.scopes: list = []

    def hub_addresses(self):
        return {"192.168.100.1"}

    def entries_for(self, scope):
        self.scopes.append(scope)
        return resolve_entries(
            self.entries,
            device_hosts={},
            hub_addresses={"192.168.100.1"},
            hub_host=scope.hub_address,
        )

    def apps(self):
        return []


class FakeRuntime:
    def __init__(self):
        self.agent_sessions = FakeChannelSessions(online=[DEVICE])
        self.client_sessions = ChannelSessionRegistry(CHANNEL_ROLE_CLIENT)
        self.desired_states = StubDesiredStates()
        self.client_scope: dict = {}
        self.published_services = StubPublishedServices()
        self.desired = (
            "h9",
            {"modules": {"samba": {"want": "running"}}, "desktop": {}},
        )
        self.device_hostname: dict = {}
        self.device_address: dict = {}
        self.overlays: list = []

    def host_scopes(self):
        return [LAN, OVERLAY]

    def overlay_networks(self, *, is_ipv6=False):
        return {}

    def interface_networks(self, *, is_ipv6=False):
        return []

    def desired_state_for(self, device):
        return self.desired


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    return tmp_path


@pytest.fixture(autouse=True)
def overlay(monkeypatch):
    """The overlays' join material is whatever the runtime holds."""
    monkeypatch.setattr(
        channel_state.channel_overlay,
        "overlay_materials",
        lambda runtime: list(runtime.overlays),
    )


@pytest.fixture(autouse=True)
def hub_urls(monkeypatch) -> list:
    """The addresses the hub answers the channel on; a test may move them."""
    urls = ["tcp://192.168.100.1:8443"]
    monkeypatch.setattr(channel_state, "channel_urls", lambda runtime: list(urls))
    return urls


@pytest.fixture(autouse=True)
def hub_relay(monkeypatch) -> list:
    """The relay's address, empty while it is off; a test may set it."""
    held = [""]
    monkeypatch.setattr(channel_state, "relay_url", lambda: held[0])
    return held


@pytest.fixture(autouse=True)
def hub_frp(monkeypatch) -> dict:
    """Each frp way in's address, empty while it adds none; a test may set it."""
    held = {"frps": "", "sakurafrp": "", "openfrp": "", "chmlfrp": ""}
    monkeypatch.setattr(channel_state, "frp_url", lambda vendor: held[vendor])
    return held


def test_an_agents_state_is_the_composed_document_under_its_hash():
    runtime = FakeRuntime()

    assert channel_state.agent_state(runtime, DEVICE) == {
        "hash": "h9",
        "modules": {"samba": {"want": "running"}},
        "desktop": {},
    }


def test_a_clients_state_is_the_list_for_its_scope_and_the_switch(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN

    state = channel_state.client_state(runtime, client_id)

    assert state["is_disabled"] is False
    assert [entry["id"] for entry in state["services"]] == ["web_gitea"]
    assert "record_id" not in state["services"][0]
    assert len(state["hash"]) == 16
    assert runtime.published_services.scopes == [LAN]


def test_two_clients_from_two_scopes_get_two_hosts_and_two_hashes(config_dir):
    """The fingerprint is one; the hash is over the list each client sees."""
    runtime = FakeRuntime()
    registry = ClientRegistry()
    on_lan = registry.create("lan")
    on_overlay = registry.create("overlay")
    runtime.client_scope[on_lan] = LAN
    runtime.client_scope[on_overlay] = OVERLAY

    lan_state = channel_state.client_state(runtime, on_lan)
    overlay_state = channel_state.client_state(runtime, on_overlay)

    assert lan_state["services"][0]["payload"] == {"url": "http://192.168.100.1:3000"}
    assert overlay_state["services"][0]["payload"] == {"url": "http://100.64.0.1:3000"}
    assert lan_state["hash"] != overlay_state["hash"]
    assert channel_state.client_state(runtime, on_lan)["hash"] == lan_state["hash"]


def test_a_client_whose_scope_was_never_settled_is_handed_the_composed_list(
    config_dir,
):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    state = channel_state.client_state(runtime, client_id)

    assert state["services"][0]["payload"] == {"url": "http://192.168.100.1:3000"}
    assert runtime.published_services.scopes == [link_scope("")]


def attached(runtime, client_id, session_id, peer_host, reached_host):
    """A client's session admitted at one peer and hub address."""
    session = ChannelSession(
        key=client_id,
        role=CHANNEL_ROLE_CLIENT,
        session_id=session_id,
        channel=None,
        loop=None,
        address=peer_host,
    )
    session.local_address = reached_host
    runtime.client_sessions.attach(session)
    return session


def note_scope(runtime, client_id, *, peer_host, reached_host, listener_port=0):
    """Admit a client's session at one peer and hub address, and note it."""
    session = attached(runtime, client_id, f"s-{peer_host}", peer_host, reached_host)
    return channel_state.note_client_scope(
        runtime, session, listener_port=listener_port
    )


def test_a_clients_scope_is_settled_from_its_peer_and_kept(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    on_lan = channel_state.note_client_scope(
        runtime, attached(runtime, client_id, "s1", "192.168.100.9", "192.168.100.1")
    )
    assert on_lan == LAN and runtime.client_scope[client_id] == LAN

    elsewhere = channel_state.note_client_scope(
        runtime, attached(runtime, client_id, "s2", "203.0.113.5", "198.51.100.2")
    )
    assert elsewhere == link_scope("198.51.100.2")
    assert runtime.client_scope[client_id] == elsewhere


def test_a_replaced_session_keeps_neither_its_scope_nor_its_way_in(config_dir):
    runtime = FakeRuntime()
    runtime.interface_networks = lambda *, is_ipv6=False: ["192.168.100.1/24"]
    client_id = ClientRegistry().create("alice")
    first = attached(runtime, client_id, "s1", "203.0.113.5", "198.51.100.2")
    second = attached(runtime, client_id, "s2", "192.168.100.9", "192.168.100.1")

    channel_state.note_client_scope(runtime, second)
    channel_state.note_client_scope(runtime, first)

    assert runtime.client_scope[client_id] == LAN
    assert (first.reached_through, second.reached_through) == ("", "lan")
    assert channel_state.client_state(runtime, client_id)["reached_through"] == "lan"


def test_a_disabled_or_missing_client_is_handed_an_empty_list(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    enabled = channel_state.client_state(runtime, client_id)
    ClientRegistry().set_disabled(client_id, True)

    disabled = channel_state.client_state(runtime, client_id)
    missing = channel_state.client_state(runtime, "nobody")

    assert (disabled["is_disabled"], disabled["services"]) == (True, [])
    assert missing["is_disabled"] is True
    assert disabled["hash"] != enabled["hash"]


def test_the_hash_moves_with_the_list_and_with_the_switch(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN
    first = channel_state.client_state(runtime, client_id)["hash"]
    again = channel_state.client_state(runtime, client_id)["hash"]
    runtime.published_services.entries = []

    moved = channel_state.client_state(runtime, client_id)["hash"]

    assert first == again
    assert moved != first


def test_a_clients_state_names_every_address_the_hub_answers_on(config_dir, hub_urls):
    """The set rides inside the hashed body, so a client whose copy is
    stale reports a hash the hub answers with the state."""
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN
    first = channel_state.client_state(runtime, client_id)

    hub_urls.append("tcp://100.64.0.1:8443")
    moved = channel_state.client_state(runtime, client_id)

    assert first["urls"] == ["tcp://192.168.100.1:8443"]
    assert moved["urls"] == ["tcp://192.168.100.1:8443", "tcp://100.64.0.1:8443"]
    assert moved["hash"] != first["hash"]


def test_a_clients_state_names_the_relays_address_while_it_is_on(
    config_dir, hub_urls, hub_relay
):
    """A client ranks a candidate's path by it before its hello."""
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN
    relay = "tcp://vps.example.net:18443"
    off = channel_state.client_state(runtime, client_id)

    hub_urls.append(relay)
    hub_relay[0] = relay
    on = channel_state.client_state(runtime, client_id)

    assert off["ssh_relay_url"] == ""
    assert off["urls"] == ["tcp://192.168.100.1:8443"]
    assert on["ssh_relay_url"] == relay
    assert on["urls"] == ["tcp://192.168.100.1:8443", relay]
    assert on["hash"] != off["hash"]


def test_a_clients_state_names_each_frp_vendors_address(config_dir, hub_urls, hub_frp):
    """A client ranks the frp nodes' paths with the relay's, by these."""
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN
    server = "tcp://frp.example.net:8100"
    sakura = "tcp://frp-a.natfrp.cloud:41234"
    openfrp = "tcp://cn-hk.of-7af93c01.shop:51607"
    chmlfrp = "tcp://hk.chmlfrp.example:45678"
    hub_urls += [server, sakura, openfrp, chmlfrp]
    hub_frp.update(frps=server, sakurafrp=sakura, openfrp=openfrp, chmlfrp=chmlfrp)

    state = channel_state.client_state(runtime, client_id)

    assert state["frps_url"] == server
    assert state["sakurafrp_url"] == sakura
    assert state["openfrp_url"] == openfrp
    assert state["chmlfrp_url"] == chmlfrp
    assert state["ssh_relay_url"] == ""
    assert "relay_url" not in state


def test_a_relay_address_the_urls_do_not_hold_is_not_named(config_dir, hub_relay):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN
    hub_relay[0] = "tcp://vps.example.net:18443"

    state = channel_state.client_state(runtime, client_id)

    assert state["ssh_relay_url"] == ""


def test_a_clients_list_holds_only_the_kinds_it_is_allowed(config_dir):
    runtime = FakeRuntime()
    ai_entry = {**ENTRY, "id": "ai", "type": "ai", "payload": {}}
    runtime.published_services.entries = [ENTRY, ai_entry]
    registry = ClientRegistry()
    client_id = registry.create("alice")
    everything = channel_state.client_state(runtime, client_id)

    registry.set_permission(client_id, ["ai"])
    only_ai = channel_state.client_state(runtime, client_id)
    registry.set_permission(client_id, None)
    registry.set_default_permission(["web"])
    only_web = channel_state.client_state(runtime, client_id)

    assert [entry["id"] for entry in everything["services"]] == ["web_gitea", "ai"]
    assert [entry["id"] for entry in only_ai["services"]] == ["ai"]
    assert [entry["id"] for entry in only_web["services"]] == ["web_gitea"]
    assert len({everything["hash"], only_ai["hash"], only_web["hash"]}) == 3


NETBIRD_OVERLAY = {
    "provider": "netbird",
    "setup_key": "A1B2C3D4-0000-4000-8000-000000000000",  # scan: allow
    "management_url": "",
    "fqdn": "hub.netbird.cloud",
}


def test_a_clients_state_carries_the_overlays_and_a_key_moves_the_hash(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.overlays = [NETBIRD_OVERLAY]

    first = channel_state.client_state(runtime, client_id)
    runtime.overlays = [dict(NETBIRD_OVERLAY, setup_key="E5F6A7B8")]  # scan: allow
    second = channel_state.client_state(runtime, client_id)

    assert first["overlays"] == [NETBIRD_OVERLAY]
    assert second["overlays"][0]["setup_key"] == "E5F6A7B8"  # scan: allow
    assert first["hash"] != second["hash"]
    assert "overlay" not in first


def test_two_overlays_reach_the_client_in_their_order(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    easytier = {"provider": "easytier", "mode": "console", "hub_address": ""}
    runtime.overlays = [NETBIRD_OVERLAY, easytier]

    state = channel_state.client_state(runtime, client_id)

    assert [entry["provider"] for entry in state["overlays"]] == [
        "netbird",
        "easytier",
    ]


def test_a_client_without_overlay_permission_gets_none_and_keeps_its_list(
    config_dir,
):
    runtime = FakeRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")
    runtime.overlays = [NETBIRD_OVERLAY]
    registry.set_permission(client_id, ["web"])

    state = channel_state.client_state(runtime, client_id)

    assert state["overlays"] == []
    assert [entry["id"] for entry in state["services"]] == ["web_gitea"]


def test_no_overlay_to_join_is_an_empty_list_with_the_list_still_there(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    state = channel_state.client_state(runtime, client_id)

    assert state["overlays"] == []
    assert [entry["id"] for entry in state["services"]] == ["web_gitea"]


def test_the_terminals_list_every_managed_machine_while_terminal_is_allowed(
    config_dir,
):
    runtime = FakeRuntime()
    devices = DeviceRegistry()
    online = devices.create("lepton")
    devices.issue_token(online.id)
    offline = devices.create(None)
    devices.issue_token(offline.id)
    runtime.device_hostname[offline.id] = "muon"
    devices.create("unmanaged")
    runtime.agent_sessions.online.add(online.id.lower())
    registry = ClientRegistry()
    client_id = registry.create("alice")

    allowed = channel_state.client_state(runtime, client_id)
    registry.set_permission(client_id, ["web"])
    refused = channel_state.client_state(runtime, client_id)

    assert sorted(allowed["terminals"], key=lambda entry: entry["name"]) == [
        {
            "device_id": online.id,
            "name": "lepton",
            "is_online": True,
            "accounts": [],
            "sessions": [],
        },
        {
            "device_id": offline.id,
            "name": "muon",
            "is_online": False,
            "accounts": [],
            "sessions": [],
        },
    ]
    assert refused["terminals"] == []


def test_the_terminals_hold_the_machines_the_terminal_list_names(config_dir):
    runtime = FakeRuntime()
    devices = DeviceRegistry()
    lepton = devices.create("lepton")
    devices.issue_token(lepton.id)
    muon = devices.create("muon")
    devices.issue_token(muon.id)
    tau = devices.create("tau")
    devices.issue_token(tau.id)
    registry = ClientRegistry()
    client_id = registry.create("alice")

    registry.set_permission(client_id, ["terminal"], {"terminal": [lepton.id, muon.id]})
    listed = channel_state.client_state(runtime, client_id)
    registry.set_permission(client_id, ["terminal"])
    every = channel_state.client_state(runtime, client_id)

    assert sorted(entry["name"] for entry in listed["terminals"]) == ["lepton", "muon"]
    assert sorted(entry["name"] for entry in every["terminals"]) == [
        "lepton",
        "muon",
        "tau",
    ]


def test_each_terminal_carries_the_sessions_the_client_sees_oldest_first(
    config_dir, monkeypatch
):
    runtime = FakeRuntime()
    devices = DeviceRegistry()
    machine = devices.create("lepton")
    devices.issue_token(machine.id)
    runtime.agent_sessions.online.add(machine.id.lower())
    client_id = ClientRegistry().create("alice")
    held = [
        {"session_id": "late", "started_at": 1790762400, "is_shared": True},
        {"session_id": "panel", "started_at": 1790760000, "owner": "hub"},
        {
            "session_id": "early",
            "started_at": 1790758800,
            "account": "root",
            "owner": f"client:{client_id}",
            "is_persistent": True,
            "is_attached": True,
            "attached_count": 2,
        },
    ]
    monkeypatch.setattr(
        runtime.agent_sessions,
        "reports",
        lambda: {machine.id: {"machine": {"sessions": held}}},
    )

    before = channel_state.client_state(runtime, client_id)
    (terminal,) = before["terminals"]
    held.pop()
    after = channel_state.client_state(runtime, client_id)

    assert [entry["session_id"] for entry in terminal["sessions"]] == [
        "early",
        "late",
    ]
    assert terminal["sessions"][0] == {
        "session_id": "early",
        "device_id": machine.id,
        "device_name": "lepton",
        "account": "root",
        "started_at": 1790758800,
        "title": "",
        "owner": f"client:{client_id}",
        "owner_name": "alice",
        "is_owned": True,
        "is_attached": True,
        "is_persistent": True,
        "is_shared": False,
        "attached_count": 2,
    }
    assert terminal["sessions"][1]["is_owned"] is False
    assert after["hash"] != before["hash"]


def test_a_machine_back_online_lists_its_last_reported_sessions_until_it_reports(
    config_dir,
):
    """The machine's channel drops and comes back. Before its first report the
    terminal lists the sessions of its report before the drop, and from that
    report on what the report lists."""
    runtime = FakeRuntime()
    runtime.agent_sessions = ChannelSessionRegistry(CHANNEL_ROLE_AGENT)
    devices = DeviceRegistry()
    machine = devices.create("lepton")
    devices.issue_token(machine.id)
    client_id = ClientRegistry().create("alice")
    kept = {
        "session_id": "kept",
        "started_at": 1790758800,
        "owner": f"client:{client_id}",
        "is_persistent": True,
    }

    def listed() -> tuple:
        (terminal,) = channel_state.client_state(runtime, client_id)["terminals"]
        return terminal["is_online"], [
            row["session_id"] for row in terminal["sessions"]
        ]

    def agent(session_id: str) -> ChannelSession:
        return ChannelSession(
            key=machine.id,
            role=CHANNEL_ROLE_AGENT,
            session_id=session_id,
            channel=FakeLocalChannel(),
            loop=asyncio.get_running_loop(),
        )

    async def scenario():
        first = agent("s1")
        runtime.agent_sessions.attach(first)
        first.record_report({"machine": {"sessions": [kept]}})
        runtime.agent_sessions.detach(first)
        offline = listed()
        second = agent("s2")
        runtime.agent_sessions.attach(second)
        back = listed()
        second.record_report({"machine": {"sessions": []}})
        return offline, back, listed()

    offline, back, reported = asyncio.run(scenario())

    assert offline == (False, [])
    assert back == (True, ["kept"])
    assert reported == (True, [])


def test_every_entry_names_the_machine_that_provides_it_by_name_and_id(
    config_dir, monkeypatch
):
    monkeypatch.setattr(channel_state.socket, "gethostname", lambda: "neutrino")
    runtime = FakeRuntime()
    devices = DeviceRegistry()
    argon = devices.create("argon")
    muon = devices.create(None)
    runtime.device_hostname[muon.id] = "muon"
    runtime.device_address[argon.id] = "192.168.100.7"
    runtime.published_services.entries = [
        dict(ENTRY, id="web_gitea_argon", device_id=argon.id),
        dict(ENTRY, id="web_gitea_muon", device_id=muon.id),
        dict(ENTRY, id="ai_gateway", type="ai", payload={"endpoint": "http://x/v1"}),
        dict(
            ENTRY,
            id="declared_on_argon",
            source="declared",
            payload={"url": "http://192.168.100.7:8080/"},
        ),
        dict(
            ENTRY,
            id="declared_elsewhere",
            type="port",
            source="declared",
            payload={"host": "203.0.113.9", "port": 22},
        ),
    ]
    client_id = ClientRegistry().create("alice")

    state = channel_state.client_state(runtime, client_id)

    assert {entry["id"]: entry["device_name"] for entry in state["services"]} == {
        "web_gitea_argon": "argon",
        "web_gitea_muon": "muon",
        "ai_gateway": "neutrino",
        "declared_on_argon": "argon",
        "declared_elsewhere": "",
    }
    assert {entry["id"]: entry["device_id"] for entry in state["services"]} == {
        "web_gitea_argon": argon.id,
        "web_gitea_muon": muon.id,
        "ai_gateway": "",
        "declared_on_argon": "",
        "declared_elsewhere": "",
    }


def test_a_device_filter_keeps_only_that_devices_entries_and_terminals(
    config_dir, monkeypatch
):
    monkeypatch.setattr(clients_services, "machine_id", lambda: "hub-machine")
    runtime = FakeRuntime()
    devices = DeviceRegistry()
    hub = devices.create("neutrino", machine_id="hub-machine")
    devices.issue_token(hub.id)
    argon = devices.create("argon")
    devices.issue_token(argon.id)
    runtime.device_address[argon.id] = "192.168.100.7"
    runtime.published_services.entries = [
        dict(ENTRY, id="web_on_argon", device_id=argon.id),
        dict(ENTRY, id="web_on_hub"),
        dict(
            ENTRY,
            id="declared_on_argon",
            source="declared",
            payload={"url": "http://192.168.100.7:8080/"},
        ),
        dict(
            ENTRY,
            id="declared_elsewhere",
            source="declared",
            payload={"url": "http://203.0.113.9/"},
        ),
        dict(ENTRY, id="port_on_hub", type="port", payload={"host": "h"}),
    ]
    registry = ClientRegistry()
    client_id = registry.create("alice")

    registry.set_default_permission(
        ["web", "port", "terminal"], {"web": [argon.id], "terminal": [hub.id]}
    )
    state = channel_state.client_state(runtime, client_id)

    assert [entry["id"] for entry in state["services"]] == [
        "web_on_argon",
        "declared_on_argon",
        "port_on_hub",
    ]
    assert [entry["device_id"] for entry in state["terminals"]] == [hub.id]

    registry.set_default_permission(["web"], {"web": [hub.id]})

    assert [
        entry["id"]
        for entry in channel_state.client_state(runtime, client_id)["services"]
    ] == ["web_on_hub"]


def test_a_push_from_the_panel_hands_one_agent_its_state():
    runtime = FakeRuntime()

    channel_state.push_state(runtime, CHANNEL_ROLE_AGENT, DEVICE)

    assert runtime.agent_sessions.pushes == [
        (
            DEVICE,
            "h9",
            {"hash": "h9", "modules": {"samba": {"want": "running"}}, "desktop": {}},
        )
    ]


def test_two_pushes_at_once_send_the_state_composed_last_last(monkeypatch):
    """The first push composes, then stalls before its send. The second
    push's state, composed later, still reaches the agent after it."""
    runtime = FakeRuntime()
    composed: list = []
    second_composed = threading.Event()

    def compose(runtime, role, key):
        composed.append(len(composed) + 1)
        number = composed[-1]
        if number == 1:
            second_composed.wait(0.5)
        else:
            second_composed.set()
        return {"hash": f"h{number}", "modules": {}}

    monkeypatch.setattr(channel_state, "_compose", compose)
    first = threading.Thread(
        target=channel_state.push_state, args=(runtime, CHANNEL_ROLE_AGENT, DEVICE)
    )
    first.start()
    while not composed:
        time.sleep(0.01)
    channel_state.push_state(runtime, CHANNEL_ROLE_AGENT, DEVICE)
    first.join(5)

    assert [state_hash for _, state_hash, _ in runtime.agent_sessions.pushes] == [
        "h1",
        "h2",
    ]


def test_an_agent_is_offered_its_state_only_when_it_has_another():
    runtime = FakeRuntime()
    session = types.SimpleNamespace(key=DEVICE, offered_hash=None)

    channel_state.offer_agent_state(runtime, session, "h9")
    channel_state.offer_agent_state(runtime, session, "h1")

    assert [state_hash for _, state_hash, _ in runtime.agent_sessions.pushes] == ["h9"]
    assert session.offered_hash == "h9"


def _published_list(title: str) -> tuple:
    """A composed list of one app and its entry, both named by the title."""
    return (
        [{**ENTRY, "title": title, "app_id": "app-one"}],
        [
            {
                "id": "app-one",
                "title": title,
                "source": "module",
                "device_id": "",
                "device_name": "",
                "local_name": "",
                "description": "",
            }
        ],
    )


def _push_every_client(runtime, client_id: str) -> None:
    channel_state.push_states(runtime, CHANNEL_ROLE_CLIENT)


def _push_the_client(runtime, client_id: str) -> None:
    channel_state.push_state(runtime, CHANNEL_ROLE_CLIENT, client_id)


class MovingListBox:
    """A runtime with a real list cache whose change runs the real handler."""

    def __init__(self, monkeypatch):
        # A push stopped on its lock stays stopped, and these locks go with
        # the test.
        monkeypatch.setattr(channel_state, "_PUSH_LOCKS", {})
        self.lists = [_published_list("before")]
        self.runtime = FakeRuntime()
        self.runtime.events = RecordingEvents()
        self.cache = PublishedServiceCache(
            declared_probe=None,
            served_models=None,
            units=None,
            desired_states=object(),
            on_fingerprint_change=functools.partial(
                PanelRuntime._services_changed, self.runtime
            ),
        )
        self.cache._compose = self.compose
        self.runtime.published_services = self.cache
        self.cache.refresh()
        self.client_id = ClientRegistry().create("laptop")
        self.channel = FakeLocalChannel()

    def compose(self) -> tuple:
        return self.lists[-1]

    def attach_client(self) -> None:
        self.runtime.client_sessions.attach(
            ChannelSession(
                key=self.client_id,
                role=CHANNEL_ROLE_CLIENT,
                session_id="s-laptop",
                channel=self.channel,
                loop=asyncio.get_running_loop(),
                address="192.168.100.9",
            )
        )

    async def run_push(self, push) -> None:
        """Run a push on its own thread and fail when it does not end in time."""
        pusher = threading.Thread(
            target=push, args=(self.runtime, self.client_id), daemon=True
        )
        pusher.start()
        await asyncio.to_thread(pusher.join, 5)
        assert not pusher.is_alive(), "the push stopped on its own lock"

    async def last_state(self) -> dict:
        """The client's last state frame, once every owed push ended."""
        for _ in range(500):
            if not any(
                thread.name == "client_state_push" for thread in threading.enumerate()
            ):
                break
            await asyncio.sleep(0.01)
        for _ in range(10):
            await asyncio.sleep(0)
        return [
            frame for _, frame, _ in self.channel.frames if frame["type"] == "state"
        ][-1]


@pytest.mark.parametrize("push", [_push_every_client, _push_the_client])
def test_a_compose_that_finds_the_list_stale_stops_no_push(
    config_dir, monkeypatch, push
):
    """The compose under the push lock refreshes the list, which moved, and the
    move asks for a push of every client. The client ends on the newest list."""
    box = MovingListBox(monkeypatch)

    async def scenario():
        box.attach_client()
        box.lists.append(_published_list("after"))
        box.cache.expire()

        await box.run_push(push)

        state = await box.last_state()
        assert [entry["title"] for entry in state["services"]] == ["after"]
        assert [app["title"] for app in state["apps"]] == ["after"]
        session = box.runtime.client_sessions.get(box.client_id)
        assert session.offered_hash == state["hash"]

    asyncio.run(scenario())


@pytest.mark.parametrize("push", [_push_every_client, _push_the_client])
def test_a_list_that_moves_during_a_compose_reaches_the_client_last(
    config_dir, monkeypatch, push
):
    """The compose reads the entries, the list moves, and its read of the apps
    refreshes. The state it sends mixes both lists. The newest list's state still
    reaches the client after it, however the two pushes interleave."""
    box = MovingListBox(monkeypatch)
    read_entries = box.cache.entries_for

    def entries_for(scope):
        entries = read_entries(scope)
        if len(box.lists) == 1:
            box.lists.append(_published_list("after"))
            box.cache.expire()
        return entries

    box.cache.entries_for = entries_for

    async def scenario():
        box.attach_client()

        await box.run_push(push)

        state = await box.last_state()
        assert [entry["title"] for entry in state["services"]] == ["after"]
        assert [app["title"] for app in state["apps"]] == ["after"]
        session = box.runtime.client_sessions.get(box.client_id)
        assert session.offered_hash == state["hash"]

    asyncio.run(scenario())


def test_push_states_hands_every_client_whose_hash_differs_the_list(config_dir):
    runtime = FakeRuntime()
    registry = ClientRegistry()
    stale_id = registry.create("stale")
    current_id = registry.create("current")

    async def scenario():
        stale_channel, current_channel = FakeLocalChannel(), FakeLocalChannel()
        for client_id, channel in (
            (stale_id, stale_channel),
            (current_id, current_channel),
        ):
            runtime.client_sessions.attach(
                ChannelSession(
                    key=client_id,
                    role=CHANNEL_ROLE_CLIENT,
                    session_id=f"s-{client_id[:4]}",
                    channel=channel,
                    loop=asyncio.get_running_loop(),
                    address="192.168.100.9",
                )
            )
        current = runtime.client_sessions.get(current_id)
        current.offered_hash = channel_state.client_state(runtime, current_id)["hash"]

        await asyncio.to_thread(channel_state.push_states, runtime, CHANNEL_ROLE_CLIENT)
        for _ in range(10):
            await asyncio.sleep(0)

        (pushed,) = [
            frame for _, frame, _ in stale_channel.frames if frame["type"] == "state"
        ]
        assert pushed["is_disabled"] is False
        assert [entry["id"] for entry in pushed["services"]] == ["web_gitea"]
        assert current_channel.frames == []
        assert runtime.client_sessions.get(stale_id).offered_hash == pushed["hash"]
        # The scope is settled afresh from the socket's peer: on the served
        # network, so the list is resolved for the network's own address.
        assert runtime.client_scope[stale_id] == LAN
        assert pushed["services"][0]["payload"] == {"url": "http://192.168.100.1:3000"}

    asyncio.run(scenario())


def test_every_live_agent_and_client_is_pushed_its_state_agents_first(
    config_dir, hub_urls
):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_sessions = FakeChannelSessions(online=[client_id])
    hub_urls[:] = ["tcp://192.168.100.1:9443"]

    unpushed = channel_state.push_every_state(runtime)

    assert unpushed == []
    assert [key for key, _, _ in runtime.agent_sessions.pushes] == [DEVICE]
    ((key, _, document),) = runtime.client_sessions.pushes
    assert key == client_id
    assert document["urls"] == ["tcp://192.168.100.1:9443"]


def test_a_binding_whose_socket_ended_is_named_and_the_others_are_pushed(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_sessions = FakeChannelSessions(online=[client_id])

    def ended(key, document, timeout=5.0):
        raise AgentOfflineError(key)

    runtime.agent_sessions.push_state_from_thread = ended

    assert channel_state.push_every_state(runtime) == [DEVICE]
    assert [key for key, _, _ in runtime.client_sessions.pushes] == [client_id]


def test_the_panel_is_allowed_while_the_client_is_on_and_holds_panel(config_dir):
    runtime = FakeRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")
    by_default = channel_state.client_state(runtime, client_id)
    registry.set_permission(client_id, ["web", "panel"])
    allowed = channel_state.client_state(runtime, client_id)

    registry.set_permission(client_id, ["web"])
    without = channel_state.client_state(runtime, client_id)
    registry.set_permission(client_id, ["panel"])
    registry.set_disabled(client_id, True)
    disabled = channel_state.client_state(runtime, client_id)

    assert by_default["is_panel_allowed"] is False
    assert allowed["is_panel_allowed"] is True
    assert without["is_panel_allowed"] is False
    assert disabled["is_panel_allowed"] is False
    assert allowed["hash"] != without["hash"]


def test_the_way_a_socket_reached_the_hub_is_settled_at_hello_and_hashed(
    config_dir,
):
    runtime = FakeRuntime()
    runtime.overlay_networks = lambda *, is_ipv6=False: (
        {"netbird": ["fd7a:115c::1/48"]} if is_ipv6 else {"netbird": ["100.64.0.1/16"]}
    )
    runtime.interface_networks = lambda *, is_ipv6=False: (
        ["fd00:8::1/64"] if is_ipv6 else ["192.168.100.1/24"]
    )
    client_id = ClientRegistry().create("alice")

    ways = []
    hashes = []
    for peer in ("192.168.100.9", "100.64.3.3", "127.0.0.1", "203.0.113.9"):
        note_scope(runtime, client_id, peer_host=peer, reached_host="192.168.100.1")
        state = channel_state.client_state(runtime, client_id)
        ways.append(state["reached_through"])
        hashes.append(state["hash"])

    assert ways == ["lan", "netbird", "ssh_relay", "direct"]
    assert len(set(hashes)) == 4


@pytest.mark.parametrize(
    ("port", "way"), [(18443, "sakurafrp"), (18444, "openfrp"), (8443, "ssh_relay")]
)
def test_a_loopback_socket_is_settled_by_the_listener_it_arrived_on(
    config_dir, port, way
):
    runtime = FakeRuntime()
    runtime.overlay_networks = lambda *, is_ipv6=False: {}
    runtime.interface_networks = lambda *, is_ipv6=False: ["192.168.100.1/24"]
    client_id = ClientRegistry().create("alice")

    note_scope(
        runtime,
        client_id,
        peer_host="127.0.0.1",
        reached_host="frp-a.natfrp.cloud",
        listener_port=port,
    )

    assert channel_state.client_state(runtime, client_id)["reached_through"] == way


@pytest.mark.parametrize(
    ("peer", "way"),
    [
        ("fd00:8::20", "lan"),
        ("fe80::20", "lan"),
        ("fd7a:115c::9", "netbird"),
        ("::1", "ssh_relay"),
        ("2001:db8::20", "direct"),
        ("::ffff:192.168.100.9", "lan"),
        ("::ffff:127.0.0.1", "ssh_relay"),
        ("::ffff:203.0.113.9", "direct"),
    ],
)
def test_an_ipv6_peer_is_judged_by_the_box_s_ipv6_networks(config_dir, peer, way):
    runtime = FakeRuntime()
    asked = []

    def overlay_networks(*, is_ipv6=False):
        asked.append(is_ipv6)
        return {"netbird": ["fd7a:115c::1/48"]} if is_ipv6 else {}

    runtime.overlay_networks = overlay_networks
    runtime.interface_networks = lambda *, is_ipv6=False: (
        ["fd00:8::1/64"] if is_ipv6 else ["192.168.100.1/24"]
    )
    client_id = ClientRegistry().create("alice")

    note_scope(runtime, client_id, peer_host=peer, reached_host="192.168.100.1")

    assert channel_state.client_state(runtime, client_id)["reached_through"] == way
    assert asked == [not peer.startswith("::ffff:")]


def own_machine_runtime(config_dir, monkeypatch) -> tuple:
    """A hub on machine ``hub-machine`` with two devices and four entries."""
    monkeypatch.setattr(channel_state, "machine_id", lambda: "hub-machine")
    monkeypatch.setattr(clients_services, "machine_id", lambda: "hub-machine")
    runtime = FakeRuntime()
    devices = DeviceRegistry()
    argon = devices.create("argon", machine_id="argon-machine")
    muon = devices.create("muon")
    runtime.device_address[argon.id] = "192.168.100.7"
    runtime.published_services.entries = [
        dict(ENTRY, id="share_on_argon", type="file", device_id=argon.id),
        dict(ENTRY, id="share_on_muon", type="file", device_id=muon.id),
        dict(ENTRY, id="ai_gateway", type="ai", payload={"endpoint": "http://x/v1"}),
        dict(
            ENTRY,
            id="declared_on_argon",
            source="declared",
            payload={"url": "http://192.168.100.7:8080/"},
        ),
        dict(
            ENTRY,
            id="declared_elsewhere",
            type="port",
            source="declared",
            payload={"host": "203.0.113.9", "port": 22},
        ),
    ]
    return runtime, ClientRegistry().create("alice")


def own_flags(state: dict) -> dict:
    return {entry["id"]: entry["is_own_machine"] for entry in state["services"]}


def test_the_entries_a_clients_own_machine_provides_say_so(config_dir, monkeypatch):
    runtime, client_id = own_machine_runtime(config_dir, monkeypatch)
    ClientRegistry().record_seen(
        client_id, hostname="", platform={}, version="", os_machine_id="argon-machine"
    )

    state = channel_state.client_state(runtime, client_id)

    assert own_flags(state) == {
        "share_on_argon": True,
        "share_on_muon": False,
        "ai_gateway": False,
        "declared_on_argon": True,
        "declared_elsewhere": False,
    }


def test_a_client_on_the_hubs_machine_owns_the_hubs_entries(config_dir, monkeypatch):
    runtime, client_id = own_machine_runtime(config_dir, monkeypatch)
    ClientRegistry().record_seen(
        client_id, hostname="", platform={}, version="", os_machine_id="hub-machine"
    )

    state = channel_state.client_state(runtime, client_id)

    assert own_flags(state) == {
        "share_on_argon": False,
        "share_on_muon": False,
        "ai_gateway": True,
        "declared_on_argon": False,
        "declared_elsewhere": False,
    }


def test_a_client_that_names_no_machine_owns_nothing(config_dir, monkeypatch):
    runtime, client_id = own_machine_runtime(config_dir, monkeypatch)
    before = channel_state.client_state(runtime, client_id)

    assert not any(entry.get("is_own_machine") for entry in before["services"])

    ClientRegistry().record_seen(
        client_id, hostname="", platform={}, version="", os_machine_id="argon-machine"
    )
    after = channel_state.client_state(runtime, client_id)

    assert after["hash"] != before["hash"]


# --- the hub's own entries through the relay ---


@pytest.mark.parametrize("peer", ["127.0.0.1", "::1", "::ffff:127.0.0.1"])
def test_through_the_relay_the_hubs_own_entries_name_the_hub(config_dir, peer):
    """The relay's address is no address of this hub, and two hubs behind
    one server would show the same one: the hub's own name stands in."""
    identity.ensure_hub_identity()
    identity.set_hub_name("hub-one")
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    scope = note_scope(
        runtime, client_id, peer_host=peer, reached_host="192.168.10.164"
    )
    state = channel_state.client_state(runtime, client_id)

    assert scope == link_scope("hub-one")
    assert state["services"][0]["payload"] == {"url": "http://hub-one:3000"}


def test_a_state_pushed_again_keeps_naming_the_hub_through_the_relay(config_dir):
    identity.ensure_hub_identity()
    identity.set_hub_name("hub-one")
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    note_scope(runtime, client_id, peer_host="127.0.0.1", reached_host="192.168.10.164")
    identity.set_hub_name("hub-two")

    held = runtime.client_scope[client_id]
    rescoped = channel_state._client_scope(
        runtime, "127.0.0.1", held.hub_address, [LAN]
    )

    assert rescoped == link_scope("hub-two")


def test_a_client_from_outside_through_direct_is_given_the_address_it_dialled(
    config_dir,
):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    note_scope(runtime, client_id, peer_host="203.0.113.5", reached_host="198.51.100.2")
    state = channel_state.client_state(runtime, client_id)

    assert state["services"][0]["payload"] == {"url": "http://198.51.100.2:3000"}


# --- the rows of the fine mode ---


def test_a_row_set_on_is_listed_while_its_kind_is_off_and_one_set_off_is_not(
    config_dir,
):
    runtime = FakeRuntime()
    runtime.published_services.entries = [
        ENTRY,
        {**ENTRY, "id": "vscode_d_lab_web", "app_id": "vscode_d_lab"},
        {**ENTRY, "id": "rdp_d", "type": "rdp", "payload": {"host": "x", "port": 1}},
    ]
    registry = ClientRegistry()
    client_id = registry.create("alice")

    registry.set_permission(client_id, ["rdp"], entries={"vscode_d_lab": True})
    one_app = channel_state.client_state(runtime, client_id)
    registry.set_permission(client_id, ["web", "rdp"], entries={"rdp_d": False})
    no_desktop = channel_state.client_state(runtime, client_id)

    assert [entry["id"] for entry in one_app["services"]] == [
        "vscode_d_lab_web",
        "rdp_d",
    ]
    assert [entry["id"] for entry in no_desktop["services"]] == [
        "web_gitea",
        "vscode_d_lab_web",
    ]


def test_a_machine_set_on_is_a_terminal_while_the_kind_is_off(config_dir):
    runtime = FakeRuntime()
    devices = DeviceRegistry()
    lepton = devices.create("lepton")
    devices.issue_token(lepton.id)
    muon = devices.create("muon")
    devices.issue_token(muon.id)
    registry = ClientRegistry()
    client_id = registry.create("alice")

    registry.set_permission(client_id, [], entries={f"terminal_{muon.id}": True})

    state = channel_state.client_state(runtime, client_id)
    assert [entry["name"] for entry in state["terminals"]] == ["muon"]
