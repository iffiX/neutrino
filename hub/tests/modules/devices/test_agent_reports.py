"""What the hub keeps of a hello, a report, and a socket ending.

A hello and a report land in the runtime's memory, keyed by the device's
id. A report is read by its sections: ``machine`` for the hostname, the
platform, the accounts and the metrics; ``network`` for the link address,
with the socket's peer standing in and being recorded when the report
names none, and the MAC the socket runs on, noted on the device's row;
``modules``, where a module the hub wanted absent and the machine now
reports absent is settled in the device's file, keeping its want and
leaving the state, and the state pushed again, while a module reported
``install_failed`` keeps its want and is neither settled nor taken over,
and a module taken over carries the takeover mark beside its want;
``desktop`` and ``error``. A file share row naming a share left off for a
folder that is gone changes nothing of the hub's file share.
The desktop share is recorded
against the device the token resolved to, at the address the hub holds,
and withdrawn when the machine stops or its socket ends.
"""

import pytest

from neutrino_hub.modules.channel.constants import CHANNEL_ROLE_AGENT
from neutrino_hub.modules.channel.sessions import ChannelSessionRegistry
from neutrino_hub.modules.devices import agent_reports
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.registry import DeviceRegistry, ManagedDevice
from neutrino_hub.modules.services.host_scope import HostScope, link_scope
from neutrino_hub.modules.services.device_shares import DeviceShareRegistry
from tests.conftest import (
    StubDesiredStates,
    StubPublishedServices,
    unlock_vault,
)

DEVICE = "device-one"
LINK_MAC = "aa:bb:cc:dd:ee:ff"
PLATFORM = {"os": "linux", "family": "debian", "arch": "amd64"}


class FakeForwards:
    """The hub's forward table, recording what a report asks of it."""

    def __init__(self):
        self.held = set()
        self.asked: list = []

    def is_held(self, binding_id, port):
        return (binding_id, port) in self.held

    def address(self, binding_id, port):
        if (binding_id, port) not in self.held:
            self.asked.append(("address", binding_id, port))
            self.held.add((binding_id, port))
        return "127.0.0.1:40001"

    def stop(self, binding_id, port):
        self.asked.append(("stop", binding_id, port))
        self.held.discard((binding_id, port))
        return True


class FakeEngineTable:
    """The gateway's engine providers, recording what a report asks of them."""

    def __init__(self):
        self.asked: list = []
        self.ports: dict = {}

    def port(self, module, device_id):
        return self.ports.get((module, device_id), 0)

    def follow(self, module, device_id, engine, address=""):
        self.ports[module, device_id] = engine["port"] if engine else 0
        names = [model["name"] for model in engine["models"]] if engine else None
        self.asked.append(("follow", module, device_id, names, address))

    def forget(self, device_id, module=""):
        self.ports.pop((module, device_id), None)
        self.asked.append(("forget", module, device_id))

    def drop(self, device_id):
        self.asked.append(("drop", device_id))


class FakeKeptModels:
    """The kept models' loads, recording what a report asks of them."""

    def __init__(self):
        self.asked: list = []

    def follow(self, device_id, address):
        self.asked.append(("follow", device_id, address))

    def drop(self, device_id):
        self.asked.append(("drop", device_id))


class FakeRuntime:
    def __init__(self, lans=()):
        self.hub_forwards = FakeForwards()
        self.engine_providers = FakeEngineTable()
        self.ollama_kept = FakeKeptModels()
        self.device_metrics = {}
        self.device_modules = {}
        self.device_platform = {}
        self.device_hostname = {}
        self.device_accounts = {}
        self.device_account_details = {}
        self.device_interfaces = {}
        self.device_address = {}
        self.device_scope = {}
        self.device_last_error = {}
        self.device_shares = DeviceShareRegistry()
        self.published_services = StubPublishedServices()
        self.desired_states = StubDesiredStates()
        self.agent_sessions = ChannelSessionRegistry(CHANNEL_ROLE_AGENT)
        self.pushed: list = []
        self._scopes = [
            HostScope(id=cidr, cidr=cidr, hub_address=address) for address, cidr in lans
        ]

    def host_scopes(self):
        return list(self._scopes)

    def push_desired_state(self, key):
        self.pushed.append(key)


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    """A `config/` of this test's own, so the row a report notes on is here."""
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    return tmp_path


@pytest.fixture
def box(config_dir):
    return (
        FakeRuntime(lans=[("192.168.100.1", "192.168.100.0/24")]),
        ManagedDevice(id=DEVICE, name="testbox"),
    )


def network(address: str = "192.168.100.12", mac: str = LINK_MAC) -> dict:
    """The ``network`` section a report carries."""
    return {
        "link": {"interface": "enp1s0", "mac": mac, "address": address},
        "interfaces": [
            {"name": "enp1s0", "mac": mac, "addresses": [address]},
            {
                "name": "docker0",
                "mac": "02:42:00:00:00:01",
                "addresses": ["172.17.0.1"],
            },
        ],
    }


def report(**sections) -> dict:
    body = {
        "type": "report",
        "state_hash": "",
        "machine": {
            "hostname": "box",
            "platform": PLATFORM,
            "accounts": ["alice", "bob"],
            "metrics": {"cpu_percent": 4.0},
        },
        "modules": {"rustdesk": {"state": "installed", "is_active": False}},
        "desktop": {"is_shared": False},
        "error": None,
    }
    body.update(sections)
    return body


# --- hello ---


def test_a_hello_records_the_name_and_the_peer_as_the_address(box):
    runtime, device = box

    agent_reports.record_hello(
        runtime,
        device,
        name="box",
        peer_host="192.168.100.7",
        reached_host="192.168.100.1",
    )

    assert runtime.device_hostname[DEVICE] == "box"
    assert runtime.device_address[DEVICE] == "192.168.100.7"
    assert runtime.device_scope[DEVICE] == HostScope(
        id="192.168.100.0/24", cidr="192.168.100.0/24", hub_address="192.168.100.1"
    )


def test_a_device_off_every_served_lan_is_on_the_link_it_reached(box):
    runtime, device = box

    agent_reports.record_hello(
        runtime,
        device,
        name="box",
        peer_host="100.64.0.9",
        reached_host="192.168.122.92",
    )

    assert runtime.device_scope[DEVICE] == link_scope("192.168.122.92")


# --- the address ---


def test_the_address_is_the_one_the_socket_leaves_by():
    assert (
        agent_reports.link_address(network("10.9.0.2"), "192.168.100.7") == "10.9.0.2"
    )


def test_the_peer_stands_in_when_the_report_names_no_address():
    assert agent_reports.link_address({}, "192.168.100.7") == "192.168.100.7"
    assert agent_reports.link_address(network(address=""), "10.9.0.2") == "10.9.0.2"
    assert agent_reports.link_address({"link": "nonsense"}, "10.9.0.2") == "10.9.0.2"


def test_a_report_records_the_link_address_and_the_interfaces(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"

    agent_reports.record_report(
        runtime, device, report(network=network("10.9.0.2")), peer_host="192.168.9.9"
    )

    assert runtime.device_address[DEVICE] == "10.9.0.2"
    assert [entry["name"] for entry in runtime.device_interfaces[DEVICE]] == [
        "enp1s0",
        "docker0",
    ]


def test_a_lan_address_wins_over_the_overlay_the_socket_came_by(config_dir):
    runtime = FakeRuntime(lans=[("192.168.100.1", "192.168.100.0/24")])
    runtime._scopes.append(
        HostScope(id="overlay", cidr="10.200.0.0/24", hub_address="10.200.0.2")
    )
    stored = DeviceRegistry().create("nmxwin")
    section = {
        "link": {
            "interface": "et",
            "mac": "02:00:00:00:00:09",
            "address": "10.200.0.1",
        },
        "interfaces": [
            {"name": "et", "mac": "02:00:00:00:00:09", "addresses": ["10.200.0.1"]},
            {"name": "Ethernet", "mac": LINK_MAC, "addresses": ["192.168.10.105"]},
        ],
    }

    agent_reports.record_report(
        runtime, stored, report(network=section), peer_host="10.200.0.1"
    )

    assert runtime.device_address[stored.id] == "192.168.10.105"
    assert DeviceRegistry().get(stored.id).link_mac == LINK_MAC


@pytest.fixture
def hub_box(config_dir, monkeypatch):
    """The hub's own machine, its agent's session on the WSL adapter."""
    monkeypatch.setattr(agent_reports, "machine_id", lambda: "hub-machine")
    return (
        FakeRuntime(lans=[("172.20.208.1", "172.20.208.0/20")]),
        ManagedDevice(id=DEVICE, name="hub", machine_id="hub-machine"),
    )


def test_the_hub_s_own_machine_records_loopback_whatever_its_session_came_by(
    hub_box,
):
    runtime, device = hub_box

    agent_reports.record_hello(
        runtime,
        device,
        name="hub",
        peer_host="172.20.208.1",
        reached_host="172.20.208.1",
    )
    at_hello = runtime.device_address[DEVICE]
    agent_reports.record_report(
        runtime,
        device,
        report(network=network("172.20.208.1")),
        peer_host="172.20.208.1",
    )

    assert at_hello == "127.0.0.1"
    assert runtime.device_address[DEVICE] == "127.0.0.1"
    assert runtime.device_scope[DEVICE] == HostScope(
        id="172.20.208.0/20", cidr="172.20.208.0/20", hub_address="172.20.208.1"
    )


def test_another_machine_keeps_its_link_address(hub_box):
    runtime, _ = hub_box
    device = ManagedDevice(id=DEVICE, name="box", machine_id="box-machine")

    agent_reports.record_report(
        runtime,
        device,
        report(network=network("172.20.208.9")),
        peer_host="172.20.208.9",
    )

    assert runtime.device_address[DEVICE] == "172.20.208.9"


def test_a_report_naming_no_address_records_the_peer(box):
    runtime, device = box

    agent_reports.record_report(runtime, device, report(), peer_host="192.168.100.7")

    assert runtime.device_address[DEVICE] == "192.168.100.7"
    assert DEVICE not in runtime.device_interfaces


def test_a_report_without_a_network_keeps_the_recorded_address(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"

    agent_reports.record_report(runtime, device, report())

    assert runtime.device_address[DEVICE] == "192.168.100.7"


# --- the row ---


def test_a_report_notes_the_link_mac_on_the_stored_row(box):
    runtime, device = box
    stored = DeviceRegistry().create("testbox")

    agent_reports.record_report(runtime, stored, report(network=network()))

    row = DeviceRegistry().get(stored.id)
    assert row.mac_addresses == [LINK_MAC]
    assert row.link_mac == LINK_MAC


def test_a_report_notes_the_platform_on_the_stored_row(box):
    runtime, device = box
    stored = DeviceRegistry().create("testbox")

    agent_reports.record_report(runtime, stored, report())

    assert DeviceRegistry().get(stored.id).platform == PLATFORM


def test_a_report_naming_no_link_mac_writes_nothing_after_the_platform(box, config_dir):
    runtime, device = box
    stored = DeviceRegistry().create("testbox")
    path = config_dir / "devices" / "devices.json"
    agent_reports.record_report(runtime, stored, report(network=network(mac="")))
    before = path.read_text()

    agent_reports.record_report(runtime, stored, report(network=network(mac="")))
    agent_reports.record_report(runtime, stored, report())

    assert path.read_text() == before


# --- the sections ---


def test_a_report_lands_in_memory_by_section(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"

    agent_reports.record_report(
        runtime,
        device,
        report(error={"code": "hub_unreachable", "params": {"detail": "x"}}),
    )

    assert runtime.device_hostname[DEVICE] == "box"
    assert runtime.device_platform[DEVICE] == PLATFORM
    assert runtime.device_metrics[DEVICE] == {"cpu_percent": 4.0}
    assert runtime.device_modules[DEVICE] == {
        "rustdesk": {"state": "installed", "is_active": False}
    }
    assert runtime.device_accounts[DEVICE] == ["alice", "bob"]
    assert runtime.device_last_error[DEVICE] == {
        "code": "hub_unreachable",
        "params": {"detail": "x"},
    }


HOSTILE_ACCOUNT = 'x #"\n    proxycommand touch /tmp/neutrino_test\n#'


@pytest.mark.parametrize(
    "platform, kept",
    [
        (
            PLATFORM,
            ["alice", "Bob.Smith-2", "lab user", "张三", "anna@corp.example", "x"],
        ),
        (
            {"os": "darwin"},
            ["alice", "Bob.Smith-2", "lab user", "张三", "anna@corp.example", "x"],
        ),
        (
            {"os": "windows"},
            ["alice", "Bob.Smith-2", "lab user", "张三", "anna@corp.example", "x"],
        ),
    ],
)
def test_a_report_keeps_only_the_accounts_its_system_can_name(box, platform, kept):
    """A managed machine under another's control reports what it likes."""
    runtime, device = box
    body = report()
    body["machine"]["platform"] = platform
    body["machine"]["accounts"] = [
        "alice",
        "Bob.Smith-2",
        "lab user",
        "张三",
        "anna@corp.example",
        "x",
        HOSTILE_ACCOUNT,
        "x\ry",
        "lab\tuser",
        "-oProxyCommand=x",
        'x"y',
        "a/b",
        "",
    ]
    body["machine"]["account_details"] = [
        {"account": "alice", "home": "/home/alice"},
        {"account": HOSTILE_ACCOUNT, "home": "/tmp"},
    ]

    agent_reports.record_report(runtime, device, body)

    assert runtime.device_accounts[DEVICE] == kept
    assert list(runtime.device_account_details[DEVICE]) == ["alice"]


def test_an_sssd_account_of_name_at_domain_stays_served(box):
    """Every account the hub served before the shape check still is."""
    runtime, device = box
    body = report()
    body["machine"]["accounts"] = ["anna@corp.example", "bob.smith@corp.example"]

    agent_reports.record_report(runtime, device, body)

    assert runtime.device_accounts[DEVICE] == [
        "anna@corp.example",
        "bob.smith@corp.example",
    ]


def test_a_report_without_an_error_clears_the_stored_one(box):
    runtime, device = box
    runtime.device_last_error[DEVICE] = {"code": "mount_failed", "params": {}}

    agent_reports.record_report(runtime, device, report())

    assert DEVICE not in runtime.device_last_error


def test_a_module_wanted_absent_and_reported_absent_is_settled_and_the_state_pushed(
    box,
):
    runtime, device = box
    runtime.desired_states.wants[(DEVICE, "samba")] = "absent"
    runtime.desired_states.wants[(DEVICE, "gitea")] = "absent"
    runtime.desired_states.wants[(DEVICE, "podman")] = "running"

    agent_reports.record_report(
        runtime,
        device,
        report(
            modules={
                "samba": {"state": "absent"},
                "gitea": {"state": "uninstalling"},
                "podman": {"state": "absent"},
            }
        ),
    )

    assert runtime.desired_states.settled == [(DEVICE, "samba")]
    assert runtime.desired_states.want_of(DEVICE, "samba") == "absent"
    assert runtime.desired_states.want_of(DEVICE, "gitea") == "absent"
    assert runtime.desired_states.want_of(DEVICE, "podman") == "running"
    assert runtime.pushed == [DEVICE]


@pytest.mark.parametrize("want", ["installed", "running", "stopped"])
def test_a_failed_install_keeps_its_want_and_the_report_as_it_came(box, want):
    """The machine reports ``install_failed`` with the install's code: the
    hub keeps the want, writes nothing and pushes nothing, and the row reads
    the report."""
    runtime, device = box
    runtime.desired_states.wants[(DEVICE, "code_server")] = want
    reported = {
        "state": "install_failed",
        "code": "download_failed",
        "params": {"file": "code-server.tar.gz", "sources": []},
    }

    agent_reports.record_report(
        runtime, device, report(modules={"code_server": dict(reported)})
    )

    assert runtime.desired_states.want_of(DEVICE, "code_server") == want
    assert runtime.desired_states.settled == []
    assert runtime.device_modules[DEVICE]["code_server"] == reported
    assert runtime.pushed == []


def test_a_failed_install_is_not_taken_over_at_the_first_report(box):
    runtime, device = box

    agent_reports.record_report(
        runtime,
        device,
        report(modules={"samba": {"state": "install_failed", "code": "x"}}),
        new_rows={"samba"},
    )

    assert runtime.desired_states.want_of(DEVICE, "samba") == ""
    assert runtime.pushed == []


def test_an_absent_module_with_no_code_or_no_want_is_left_as_it_is(box):
    runtime, device = box
    runtime.desired_states.wants[(DEVICE, "podman")] = "running"

    agent_reports.record_report(
        runtime,
        device,
        report(
            modules={
                "podman": {"state": "absent"},
                "gitea": {"state": "absent", "code": "download_failed"},
            }
        ),
    )

    assert runtime.desired_states.want_of(DEVICE, "podman") == "running"
    assert runtime.pushed == []


def test_a_module_already_settled_absent_is_settled_once_and_pushed_once(box):
    """The machine goes on reporting a module the hub took off, and the row
    goes on reading ``absent``: the second report has nothing to settle, so
    no state goes down for it."""
    runtime, device = box
    runtime.desired_states.wants[(DEVICE, "samba")] = "absent"

    agent_reports.record_report(
        runtime, device, report(modules={"samba": {"state": "absent"}})
    )
    agent_reports.record_report(
        runtime, device, report(modules={"samba": {"state": "absent"}})
    )

    assert runtime.desired_states.settled == [(DEVICE, "samba")]
    assert runtime.device_modules[DEVICE]["samba"]["state"] == "absent"
    assert runtime.pushed == [DEVICE]


@pytest.mark.parametrize("want", ["absent", ""])
def test_a_person_s_samba_reported_absent_after_its_uninstall_is_not_adopted_again(
    box, want
):
    """The machine still holds Samba, and its row reads ``absent``: no first
    report of any session writes a want or a configuration for it."""
    runtime, device = box
    if want:
        runtime.desired_states.wants[(DEVICE, "samba")] = want

    for _ in range(2):
        agent_reports.record_report(
            runtime,
            device,
            report(modules={"samba": {"state": "absent", "is_active": True}}),
            new_rows={"samba"},
        )

    assert runtime.desired_states.want_of(DEVICE, "samba") == want
    assert runtime.desired_states.read(DEVICE, "samba") == {}


def test_a_report_naming_nothing_absent_that_the_hub_wants_absent_pushes_nothing(
    box,
):
    runtime, device = box
    runtime.desired_states.wants[(DEVICE, "samba")] = "running"

    agent_reports.record_report(
        runtime, device, report(modules={"samba": {"state": "absent"}})
    )

    assert runtime.desired_states.settled == []
    assert runtime.pushed == []


def test_a_report_declaring_a_share_records_it_at_the_held_address(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"
    runtime.device_hostname[DEVICE] = "box"

    agent_reports.record_report(
        runtime,
        device,
        report(
            desktop={
                "is_shared": True,
                "share_id": "s1",
                "port": 21118,
                "account": "pat",
                "connected_count": 2,
            }
        ),
    )

    (share,) = runtime.device_shares.live()
    assert (share.device_id, share.share_id, share.host, share.port) == (
        DEVICE,
        "s1",
        "192.168.100.7",
        21118,
    )
    assert share.hostname == "box"
    assert (share.account, share.connected_count) == ("pat", 2)
    assert runtime.published_services.refreshes == 1


def test_a_share_carries_the_system_the_machine_reported(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"
    mac = report(desktop={"is_shared": True, "share_id": "s1"})
    mac["machine"]["platform"] = {"os": "darwin", "family": "", "arch": "arm64"}

    agent_reports.record_report(runtime, device, mac)

    (share,) = runtime.device_shares.live()
    assert share.platform_os == "darwin"


def test_a_share_from_a_machine_with_no_reported_system_carries_none(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"
    bare = report(desktop={"is_shared": True, "share_id": "s1"})
    bare["machine"].pop("platform")

    agent_reports.record_report(runtime, device, bare)

    (share,) = runtime.device_shares.live()
    assert share.platform_os == ""


def test_a_share_that_names_no_account_or_viewers_carries_neither(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"

    agent_reports.record_report(
        runtime, device, report(desktop={"is_shared": True, "share_id": "s1"})
    )

    (share,) = runtime.device_shares.live()
    assert (share.account, share.connected_count) == ("", 0)


# --- the seat password ---


def test_a_machine_whose_switch_is_on_is_given_a_seat_password(box):
    runtime, device = box
    runtime.desired_states.set_remote_desktop(DEVICE, True)

    agent_reports.record_report(runtime, device, report())

    assert runtime.desired_states.ensured == [DEVICE]


def test_a_machine_whose_switch_is_off_is_given_none(box):
    runtime, device = box
    runtime.desired_states.set_remote_desktop(DEVICE, False)

    agent_reports.record_report(
        runtime, device, report(modules={"remote_desktop": {"state": "stopped"}})
    )
    agent_reports.record_report(runtime, device, report(modules={}))

    assert runtime.desired_states.ensured == []


def test_a_share_the_old_command_made_turns_the_switch_on_once(box):
    """A machine that shares through ``nagent rdp start`` and has no switch
    on the hub keeps sharing: the switch is written on and the state goes
    down with it and the seat password."""
    runtime, device = box
    shared = {"is_shared": True, "origin": "command", "share_id": "s1", "port": 21118}

    agent_reports.record_report(runtime, device, report(desktop=shared))
    agent_reports.record_report(runtime, device, report(desktop=shared))

    assert runtime.desired_states.remote_desktop(DEVICE) == {"is_enabled": True}
    assert runtime.desired_states.ensured == [DEVICE]


@pytest.mark.parametrize("origin", ["switch", "", None])
def test_a_share_the_switch_made_is_never_adopted(box, origin):
    """A machine joined again after it left, or as a new device, reports the
    share its earlier switch made; only an old command's record is adopted."""
    runtime, device = box
    shared = {"is_shared": True, "share_id": "s1", "port": 21118}
    if origin is not None:
        shared["origin"] = origin

    agent_reports.record_report(runtime, device, report(desktop=shared))

    assert not runtime.desired_states.has_remote_desktop(DEVICE)


def test_a_share_on_a_machine_switched_off_is_not_turned_on(box):
    runtime, device = box
    runtime.desired_states.set_remote_desktop(DEVICE, False)

    agent_reports.record_report(
        runtime,
        device,
        report(desktop={"is_shared": True, "origin": "command", "share_id": "s1"}),
    )

    assert runtime.desired_states.remote_desktop(DEVICE) == {"is_enabled": False}


def test_a_report_that_stops_sharing_withdraws_the_share(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"
    agent_reports.record_report(
        runtime, device, report(desktop={"is_shared": True, "share_id": "s1"})
    )

    agent_reports.record_report(runtime, device, report(desktop={"is_shared": False}))

    assert runtime.device_shares.live() == []
    assert runtime.published_services.refreshes == 2


def test_a_share_with_no_address_to_pair_it_with_is_not_declared(box):
    runtime, device = box

    agent_reports.record_report(
        runtime, device, report(desktop={"is_shared": True, "share_id": "s1"})
    )

    assert runtime.device_shares.live() == []


# --- the socket ending ---


def test_a_socket_ending_withdraws_the_share(box):
    runtime, device = box
    runtime.device_address[DEVICE] = "192.168.100.7"
    agent_reports.record_report(
        runtime, device, report(desktop={"is_shared": True, "share_id": "s1"})
    )

    agent_reports.record_offline(runtime, device)

    assert runtime.device_shares.live() == []


# --- a hub container whose module the hub does not name ---


def podman_report(*containers) -> dict:
    return report(
        modules={
            "podman": {
                "state": "running",
                "is_active": True,
                "details": {"containers": list(containers), "mirrors": []},
            }
        }
    )


LABELLED = {
    "name": "neutrino_demo",
    "image": "ghcr.io/acme/demo@sha256:" + "d" * 64,
    "ports": ["127.0.0.1:41000:8080"],
    "volumes": ["neutrino_demo_data:/srv"],
    "environment": [],
    "has_unit": True,
    "source": "hub",
    "module": "demo",
}
HAND_STARTED = {
    "name": "web",
    "image": "docker.io/library/nginx:1.27",
    "ports": ["8080:80"],
    "volumes": ["webdata:/data"],
    "environment": ["TZ=UTC"],
    "has_unit": False,
    "source": "manual",
    "module": "",
}


def test_a_hub_container_of_a_module_not_named_never_joins_the_declared_ones(box):
    runtime, device = box
    runtime.desired_states.wants[(DEVICE, "podman")] = "running"
    runtime.desired_states.files[(DEVICE, "podman")] = {
        "containers": [{"name": "web", "image": "nginx"}],
        "mirrors": [],
    }

    agent_reports.record_report(runtime, device, podman_report(LABELLED))

    assert runtime.desired_states.files[(DEVICE, "podman")]["containers"] == [
        {"name": "web", "image": "nginx"}
    ]
    assert runtime.pushed == []


def installed_podman_report(*containers, is_active: bool = False) -> dict:
    return report(
        modules={
            "podman": {
                "state": "installed",
                "is_active": is_active,
                "details": {"containers": list(containers), "mirrors": []},
            }
        }
    )


@pytest.mark.parametrize("is_active, want", [(False, "stopped"), (True, "running")])
def test_a_takeover_of_a_person_s_containers_wants_what_the_machine_shows(
    box, is_active, want
):
    """A module not running is wanted ``stopped``, so a takeover starts nothing."""
    runtime, device = box

    agent_reports.record_report(
        runtime,
        device,
        installed_podman_report(HAND_STARTED, is_active=is_active),
        new_rows={"podman"},
    )

    assert runtime.desired_states.want_of(DEVICE, "podman") == want


def test_a_takeover_keeps_the_settings_a_person_applied_before_any_start(box):
    runtime, device = box
    applied = {"containers": [{"name": "mine", "image": "nginx"}], "mirrors": []}
    runtime.desired_states.files[(DEVICE, "podman")] = dict(applied)

    agent_reports.record_report(
        runtime, device, installed_podman_report(HAND_STARTED), new_rows={"podman"}
    )

    assert runtime.desired_states.files[(DEVICE, "podman")] == applied
    assert runtime.desired_states.want_of(DEVICE, "podman") == "stopped"


@pytest.mark.parametrize(
    "module, row",
    [
        ("podman", installed_podman_report(is_active=True)["modules"]["podman"]),
        ("samba", {"state": "running", "is_active": True}),
    ],
)
def test_a_takeover_marks_the_module_so_its_installs_wait_for_a_press(box, module, row):
    """A person's running Podman is wanted ``running`` and marked, so the
    machine installs no ``runc`` for it before a press; the file share alike."""
    runtime, device = box

    agent_reports.record_report(
        runtime, device, report(modules={module: row}), new_rows={module}
    )

    assert runtime.desired_states.want_of(DEVICE, module) == "running"
    assert runtime.desired_states.taken_over == {(DEVICE, module)}
    assert runtime.pushed == [DEVICE]


def test_a_machine_that_joins_brings_its_own_containers_and_no_module_s(box):
    """The first report of a machine that ran a module under another hub
    takes Containers over with the containers a person started, and leaves
    the module's own to the module."""
    runtime, device = box

    agent_reports.record_report(
        runtime, device, podman_report(LABELLED, HAND_STARTED), new_rows={"podman"}
    )

    assert runtime.desired_states.want_of(DEVICE, "podman") == "running"
    assert runtime.desired_states.files[(DEVICE, "podman")]["containers"] == [
        {
            "name": "web",
            "image": "docker.io/library/nginx:1.27",
            "ports": ["8080:80"],
            "volumes": ["webdata:/data"],
            "environment": ["TZ=UTC"],
            "command": "",
            "is_autostart": False,
        }
    ]


# --- a share whose folder is gone ---


@pytest.fixture
def shares(config_dir, monkeypatch):
    """Alice enabled at her own share path and the folder share ``lab``
    open to her, its permission row granted, in the hub's real stores."""
    from neutrino_hub.modules.clients.registry import ClientRegistry
    from neutrino_hub.modules.devices.accounts import DeviceAccount, DeviceAccountStore
    from neutrino_hub.modules.devices.desired_state import DesiredStateStore
    from neutrino_hub.modules.services.file_ids import folder_share_id

    from tests.conftest import unlock_vault

    unlock_vault(monkeypatch, config_dir)
    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", config_dir
    )
    runtime = FakeRuntime()
    runtime.desired_states = store = DesiredStateStore()
    DeviceAccountStore(store).add(
        DEVICE, DeviceAccount(account="alice", share_path="/srv/alice")
    )
    store.set_enabled_accounts(DEVICE, "samba", ["alice"])
    held = store.read(DEVICE, "samba")
    held["shares"] = [{"name": "lab", "path": "/srv/lab", "accounts": ["alice"]}]
    store.write(DEVICE, "samba", held)
    ClientRegistry().set_default_permission(
        ["file"], entries={folder_share_id(DEVICE, "lab"): True}
    )
    return runtime, ManagedDevice(id=DEVICE, name="testbox")


def test_a_share_left_off_for_a_folder_that_is_gone_stays_in_the_hubs_file_share(
    shares, config_dir
):
    from neutrino_hub.modules.clients.registry import ClientRegistry

    runtime, device = shares
    files = sorted(config_dir.rglob("*.json"))
    before = {path: path.read_bytes() for path in files}
    gone = [
        {"name": "lab", "path": "/srv/lab"},
        {"name": "alice", "path": "/srv/alice"},
    ]
    row = {
        "state": "running",
        "is_active": True,
        "code": "share_path_missing",
        "params": dict(gone[0]),
        "details": {"shares": [], "missing_shares": gone},
    }

    agent_reports.record_report(runtime, device, report(modules={"samba": row}))

    assert sorted(config_dir.rglob("*.json")) == files
    assert {path: path.read_bytes() for path in files} == before
    assert runtime.desired_states.enabled_accounts(DEVICE, "samba") == ["alice"]
    assert list(ClientRegistry().default_permission_entries().values()) == [True]
    assert runtime.pushed == []


def serving(port: int, *names: str) -> dict:
    """One engine's row of a report while it serves."""
    return {
        "state": "running",
        "details": {
            "engine": {
                "port": port,
                "models": [
                    {
                        "name": name,
                        "setting_context_length": 65536,
                        "trained_context_length": 32768,
                    }
                    for name in names
                ],
            }
        },
    }


@pytest.fixture
def two_engines(monkeypatch):
    """A second engine of a made-up name beside Ollama."""
    monkeypatch.setattr(
        agent_reports, "engine_module_names", lambda: ("ollama", "lab_engine")
    )


def test_a_report_keeps_one_forward_to_each_engines_port_and_hands_its_models_on(
    box, two_engines
):
    runtime, device = box
    modules = {"ollama": serving(11435, "a:1"), "lab_engine": serving(18080, "b")}

    agent_reports.record_report(runtime, device, {"modules": modules})

    assert runtime.hub_forwards.asked == [
        ("address", DEVICE, 11435),
        ("address", DEVICE, 18080),
    ]
    assert runtime.engine_providers.asked == [
        ("follow", "ollama", DEVICE, ["a:1"], "127.0.0.1:40001"),
        ("follow", "lab_engine", DEVICE, ["b"], "127.0.0.1:40001"),
    ]
    assert runtime.ollama_kept.asked == [("follow", DEVICE, "127.0.0.1:40001")]


def test_a_port_that_moved_or_ended_takes_its_forward_down(box, two_engines):
    runtime, device = box

    for status in (serving(11434, "a:1"), serving(11436, "a:1"), {"state": "stopped"}):
        agent_reports.record_report(runtime, device, {"modules": {"ollama": status}})

    assert runtime.hub_forwards.asked == [
        ("address", DEVICE, 11434),
        ("stop", DEVICE, 11434),
        ("address", DEVICE, 11436),
        ("stop", DEVICE, 11436),
    ]
    assert runtime.engine_providers.asked[-2] == ("follow", "ollama", DEVICE, None, "")
    assert runtime.ollama_kept.asked[-1] == ("follow", DEVICE, "")


def test_a_module_reported_absent_is_forgotten_with_its_models(box):
    runtime, device = box
    modules = {"ollama": {"state": "absent", "details": {}}}

    agent_reports.record_report(runtime, device, {"modules": modules})

    assert runtime.engine_providers.asked == [("forget", "ollama", DEVICE)]


def test_a_report_makes_the_key_of_an_engine_the_machine_keeps_once(
    box, tmp_path, monkeypatch
):
    runtime, device = box
    unlock_vault(monkeypatch, tmp_path)
    runtime.desired_states = DesiredStateStore()

    agent_reports.record_report(runtime, device, {"modules": {}})
    assert runtime.desired_states.read(DEVICE, "ollama") == {}

    runtime.desired_states.set_want(DEVICE, "ollama", "running")
    for _ in range(2):
        agent_reports.record_report(runtime, device, {"modules": {}})

    assert list(runtime.desired_states.read(DEVICE, "ollama")) == ["engine_key_sealed"]
    assert runtime.pushed == [DEVICE]


def test_a_socket_ending_takes_the_machines_engines_out_of_the_gateway(box):
    runtime, device = box
    agent_reports.record_offline(runtime, device)
    assert runtime.engine_providers.asked == [("drop", DEVICE)]
    assert runtime.ollama_kept.asked == [("drop", DEVICE)]


def test_a_lost_control_connection_keeps_the_machines_engines_in_the_gateway(box):
    runtime, device = box
    agent_reports.record_offline(runtime, device, is_control_lost=True)
    assert runtime.engine_providers.asked == []
    assert runtime.ollama_kept.asked == [("drop", DEVICE)]


# --- the default account setup asked for the hub's own machine ---


@pytest.fixture
def setup_default(hub_box, config_dir, monkeypatch):
    """The hub's own machine with a real store, and setup's file of ``alice``."""
    from neutrino_hub.modules.devices import setup_default as setup_default_module
    from neutrino_hub.modules.devices.desired_state import DesiredStateStore
    from tests.conftest import unlock_vault

    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", config_dir
    )
    unlock_vault(monkeypatch, config_dir)
    path = config_dir / "state" / "setup_default_account.json"
    monkeypatch.setattr(setup_default_module, "DEVICE_SETUP_DEFAULT_ACCOUNT_PATH", path)
    setup_default_module.write_setup_default("alice", "login-1")
    runtime, device = hub_box
    runtime.desired_states = DesiredStateStore()
    return runtime, device, path


def test_the_setups_file_mode_is_root_alone(setup_default):
    _runtime, _device, path = setup_default

    assert path.stat().st_mode & 0o777 == 0o600


def test_the_first_report_naming_the_account_makes_it_the_default(setup_default):
    runtime, device, path = setup_default
    store = runtime.desired_states

    agent_reports.record_report(runtime, device, report(), peer_host="127.0.0.1")

    assert store.default_account(DEVICE) == "alice"
    (row,) = store.available_accounts(DEVICE)
    assert (row.account, row.login_id) == ("alice", "login-1")
    assert store.enabled_accounts(DEVICE, "terminal") == ["alice"]
    assert store.enabled_accounts(DEVICE, "ssh_server") == ["alice"]
    assert DEVICE in runtime.pushed
    assert not path.exists()


def test_a_report_that_does_not_name_the_account_keeps_the_file(setup_default):
    runtime, device, path = setup_default
    body = report()
    body["machine"]["accounts"] = ["bob"]

    agent_reports.record_report(runtime, device, body, peer_host="127.0.0.1")

    assert runtime.desired_states.default_account(DEVICE) == ""
    assert path.exists()


def test_no_other_machine_takes_the_setups_account(setup_default):
    runtime, _device, path = setup_default
    other = ManagedDevice(id="device-two", name="box", machine_id="box-machine")

    agent_reports.record_report(runtime, other, report(), peer_host="192.168.1.9")

    assert runtime.desired_states.default_account("device-two") == ""
    assert path.exists()
