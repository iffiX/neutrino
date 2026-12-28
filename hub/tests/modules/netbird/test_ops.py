"""The daemon's status, reshaped, with netbird replaced by canned output."""

import json
import subprocess

import pytest

from neutrino_hub import edition
from neutrino_hub.modules.netbird import ops
from neutrino_hub.modules.netbird.constants import NETBIRD_BINARY_PATH
from neutrino_hub.modules.netbird.ops import NetbirdStatusReader
from neutrino_hub.utils.constants import UTILS_RUNTIME_ROOT

# The client the package carries, which is the only netbird this box drives.
NETBIRD = str(NETBIRD_BINARY_PATH)
# What every command ends with on Linux: the hub's own daemon's socket.
LINUX_TAIL = [
    "--daemon-addr",
    f"unix://{UTILS_RUNTIME_ROOT / 'netbird' / 'netbird.sock'}",
]


class FakeResult:
    def __init__(self, stdout, is_success=True):
        self.stdout = stdout
        self.is_success = is_success


NEEDS_LOGIN = {
    "peers": {"total": 0, "connected": 0, "details": None},
    "daemonVersion": "0.77.1",
    "daemonStatus": "NeedsLogin",
    "management": {"url": "https://api.netbird.io:443", "connected": False},
    "netbirdIp": "",
    "fqdn": "",
}

CONNECTED = {
    "peers": {
        "total": 2,
        "connected": 1,
        "details": [
            {
                "fqdn": "laptop.netbird.cloud",
                "netbirdIp": "100.92.0.2",
                "status": "Connected",
                "connectionType": "P2P",
                "latency": 42_000_000,
            },
            {
                "fqdn": "phone.netbird.cloud",
                "netbirdIp": "100.92.0.3",
                "status": "Disconnected",
                "connectionType": "",
                "latency": 0,
            },
        ],
    },
    "daemonVersion": "0.77.1",
    "daemonStatus": "Connected",
    "management": {"url": "https://api.netbird.io:443", "connected": True},
    "netbirdIp": "100.92.0.1/16",
    "fqdn": "neutrino.netbird.cloud",
}


def survey_with(monkeypatch, payload):
    monkeypatch.setattr(ops, "run", lambda *a, **k: FakeResult(json.dumps(payload)))
    return NetbirdStatusReader().survey()


def test_needs_login_reads_as_not_enrolled(monkeypatch):
    state = survey_with(monkeypatch, NEEDS_LOGIN)

    assert state.is_installed is True
    assert state.is_enrolled is False
    assert state.is_management_connected is False


def test_the_servers_the_daemon_talks_to_are_read(monkeypatch):
    """The TUN device keeps them out, so the overlay never waits on the exit."""
    payload = {
        **CONNECTED,
        "signal": {"url": "https://signal.netbird.io:443", "connected": True},
        "relays": {
            "total": 2,
            "available": 1,
            "details": [
                {"uri": "rels://streamline-de-fra1-0.relay.netbird.io:443"},
                {"uri": "stun:stun.netbird.io:443", "available": False},
            ],
        },
    }

    state = survey_with(monkeypatch, payload)

    assert state.server_urls == [
        "https://api.netbird.io:443",
        "https://signal.netbird.io:443",
        "rels://streamline-de-fra1-0.relay.netbird.io:443",
        "stun:stun.netbird.io:443",
    ]


# What `netbird status --json` prints for a peer reached directly, one
# reached through a relay, and one not connected.
PEERS_WITH_ENDPOINTS = {
    **CONNECTED,
    "peers": {
        "total": 3,
        "connected": 2,
        "details": [
            {
                "fqdn": "laptop.netbird.cloud",
                "netbirdIp": "100.92.0.2",
                "publicKey": "c2FtcGxlLWtleS1sYXB0b3A=",  # scan: allow
                "status": "Connected",
                "lastStatusUpdate": "2026-10-04T05:00:00Z",
                "connectionType": "P2P",
                "iceCandidateType": {"local": "srflx", "remote": "srflx"},
                "iceCandidateEndpoint": {
                    "local": "198.51.100.20:51820",
                    "remote": "203.0.113.25:51820",
                },
                "relayAddress": "",
                "lastWireguardHandshake": "2026-10-04T05:00:10Z",
                "transferReceived": 1024,
                "transferSent": 2048,
                "latency": 42_000_000,
                "quantumResistance": False,
                "networks": [],
            },
            {
                "fqdn": "phone.netbird.cloud",
                "netbirdIp": "100.92.0.3",
                "status": "Connected",
                "connectionType": "Relayed",
                "iceCandidateType": {"local": "", "remote": ""},
                "iceCandidateEndpoint": {"local": "", "remote": ""},
                "relayAddress": "rels://streamline-de-fra1-0.relay.netbird.io:443",
                "latency": 0,
            },
            {
                "fqdn": "nas.netbird.cloud",
                "netbirdIp": "100.92.0.4",
                "status": "Idle",
                "connectionType": "-",
                "iceCandidateEndpoint": {"local": "-", "remote": "-"},
                "relayAddress": "-",
                "latency": 0,
            },
        ],
    },
}


def test_where_the_daemon_reaches_each_peer_is_read(monkeypatch):
    """The TUN device keeps them out, so a tunnel never leaves by the exit."""
    state = survey_with(monkeypatch, PEERS_WITH_ENDPOINTS)

    assert state.peer_endpoints == [
        "203.0.113.25:51820",
        "rels://streamline-de-fra1-0.relay.netbird.io:443",
    ]


def test_a_flat_remote_endpoint_is_read_too(monkeypatch):
    payload = {
        **CONNECTED,
        "peers": {
            "details": [
                {
                    "status": "Connected",
                    "localIceCandidateEndpoint": "198.51.100.20:51820",
                    "remoteIceCandidateEndpoint": "198.51.100.30:51820",
                }
            ]
        },
    }

    assert survey_with(monkeypatch, payload).peer_endpoints == ["198.51.100.30:51820"]


def test_a_daemon_that_names_no_server_has_none(monkeypatch):
    payload = {**NEEDS_LOGIN, "management": {}}

    assert survey_with(monkeypatch, payload).server_urls == []


def test_a_connected_daemon_reports_identity_and_peers(monkeypatch):
    state = survey_with(monkeypatch, CONNECTED)

    assert state.is_enrolled is True
    assert state.netbird_ip == "100.92.0.1/16"
    assert state.fqdn == "neutrino.netbird.cloud"
    assert [peer.fqdn for peer in state.peers] == [
        "laptop.netbird.cloud",
        "phone.netbird.cloud",
    ]
    laptop = state.peers[0]
    assert laptop.is_connected is True
    assert laptop.connection_type == "P2P"
    # Nanoseconds from the daemon, milliseconds for a person.
    assert laptop.latency_ms == 42


def test_a_missing_daemon_reads_as_not_installed(monkeypatch):
    monkeypatch.setattr(ops, "run", lambda *a, **k: FakeResult("", False))

    assert NetbirdStatusReader().survey().is_installed is False


def enroller_over(monkeypatch, tmp_path, status, refusals=()):
    """The enroller over a daemon, its profile under tmp_path; returns the
    commands run. ``status`` is one payload, or a list answered in order
    with the last repeating. Each entry of ``refusals`` makes one ``up``
    raise, in order."""
    commands = []
    refusing = list(refusals)
    statuses = list(status) if isinstance(status, list) else [status]
    (tmp_path / "active_profile.json").write_text('{"name": "default"}')
    (tmp_path / "default.json").write_text("{}")
    monkeypatch.setattr(
        ops, "NETBIRD_ACTIVE_PROFILE_PATH", tmp_path / "active_profile.json"
    )
    monkeypatch.setattr(ops, "NETBIRD_STATE_DIR", tmp_path)

    def run(cmd, **keywords):
        commands.append(cmd)
        if cmd[1:2] == ["status"]:
            answered = statuses.pop(0) if len(statuses) > 1 else statuses[0]
            return FakeResult(json.dumps(answered))
        if cmd[1:2] == ["up"] and refusing:
            raise refusing.pop(0)
        return FakeResult("")

    monkeypatch.setattr(ops, "run", run)
    return commands


def driven(commands):
    """The commands that drive the daemon, the status reads left out."""
    return [cmd for cmd in commands if cmd[1:2] != ["status"]]


RESET = [
    [NETBIRD, "deregister", *LINUX_TAIL],
    ["systemctl", "restart", "neutrino_hub_netbird.service"],
]


def test_a_connected_peer_joins_again_as_itself(monkeypatch, tmp_path):
    """A peer the plane still takes keeps its identity, and with it the
    routes the console holds for it."""
    commands = enroller_over(monkeypatch, tmp_path, CONNECTED)

    ops.NetbirdEnroller().join(setup_key="KEY-1")
    ops.NetbirdEnroller().join(
        setup_key="KEY-2", management_url="https://mgmt.example.com"
    )

    assert driven(commands)[0] == [NETBIRD, "down", *LINUX_TAIL]
    assert driven(commands)[1] == [
        NETBIRD,
        "up",
        "--setup-key",
        "KEY-1",
        *ops.session_flags(),
        *LINUX_TAIL,
    ]
    assert driven(commands)[3][-4:-2] == [
        "--management-url",
        "https://mgmt.example.com",
    ]
    assert [NETBIRD, "deregister", *LINUX_TAIL] not in driven(commands)
    assert (tmp_path / "default.json").exists()


@pytest.mark.parametrize("word", ["NeedsLogin", "LoginFailed", "SessionExpired"])
def test_a_profile_without_a_login_is_reset_before_the_key_is_used(
    monkeypatch, tmp_path, word
):
    """The daemon registers a new peer only from a fresh profile: a login
    the plane refuses, or an SSO session that ran out, would make every
    setup key fail with the old identity's refusal. The plane is asked to
    drop the peer, the profile goes from disk either way, and the restarted
    daemon writes a new one."""
    commands = enroller_over(
        monkeypatch, tmp_path, dict(NEEDS_LOGIN, daemonStatus=word)
    )

    ops.NetbirdEnroller().join(setup_key="KEY-1")

    assert driven(commands) == [
        [NETBIRD, "down", *LINUX_TAIL],
        *RESET,
        [
            NETBIRD,
            "up",
            "--setup-key",
            "KEY-1",
            *ops.session_flags(),
            *LINUX_TAIL,
        ],
    ]
    assert not (tmp_path / "default.json").exists()
    assert not (tmp_path / "active_profile.json").exists()


def test_an_idle_identity_the_plane_refuses_is_reset_and_the_key_used_again(
    monkeypatch, tmp_path
):
    """A survey cannot tell an idle identity's standing; the refusal can."""
    refused = subprocess.CalledProcessError(
        1, [NETBIRD, "up"], stderr="PermissionDenied"
    )
    commands = enroller_over(
        monkeypatch,
        tmp_path,
        [dict(NEEDS_LOGIN, daemonStatus="Idle"), NEEDS_LOGIN],
        refusals=[refused],
    )

    ops.NetbirdEnroller().join(setup_key="KEY-1")

    assert driven(commands) == [
        [NETBIRD, "down", *LINUX_TAIL],
        [
            NETBIRD,
            "up",
            "--setup-key",
            "KEY-1",
            *ops.session_flags(),
            *LINUX_TAIL,
        ],
        *RESET,
        [
            NETBIRD,
            "up",
            "--setup-key",
            "KEY-1",
            *ops.session_flags(),
            *LINUX_TAIL,
        ],
    ]


def test_a_key_the_plane_refuses_twice_is_refused_to_the_caller(monkeypatch, tmp_path):
    refused = subprocess.CalledProcessError(1, [NETBIRD, "up"], stderr="bad key")
    commands = enroller_over(
        monkeypatch, tmp_path, NEEDS_LOGIN, refusals=[refused, refused]
    )

    with pytest.raises(subprocess.CalledProcessError):
        ops.NetbirdEnroller().join(setup_key="KEY-1")

    assert (
        driven(commands).count(
            [
                NETBIRD,
                "up",
                "--setup-key",
                "KEY-1",
                *ops.session_flags(),
                *LINUX_TAIL,
            ]
        )
        == 1
    )


@pytest.mark.parametrize("word", ["LoginFailed", "SessionExpired"])
def test_a_refused_or_expired_login_reads_as_not_enrolled(monkeypatch, word):
    state = survey_with(monkeypatch, dict(NEEDS_LOGIN, daemonStatus=word))

    assert state.is_enrolled is False


# --- The session's stored settings -------------------------------------------
#
# Measured on a running 0.77.1 client, because none of it is guessable:
# `netbird up` does nothing while the client is connected, and a flag left
# off keeps what the profile stored.

UP = [NETBIRD, "up", *ops.session_flags(), *LINUX_TAIL]


def session_over(monkeypatch, tmp_path, *, stored, status=None):
    """A session applier reading a state directory of this test's own making."""
    (tmp_path / "active_profile.json").write_text(json.dumps({"name": "default"}))
    if stored is not None:
        (tmp_path / "default.json").write_text(json.dumps(stored))
    monkeypatch.setattr(ops, "NETBIRD_STATE_DIR", tmp_path)
    monkeypatch.setattr(
        ops, "NETBIRD_ACTIVE_PROFILE_PATH", tmp_path / "active_profile.json"
    )
    monkeypatch.setattr(ops, "NETBIRD_LEGACY_CONFIG_PATH", tmp_path / "nothing.json")
    ran = []
    monkeypatch.setattr(
        ops, "run", lambda command, **kwargs: ran.append(command) or FakeResult("")
    )
    monkeypatch.setattr(
        NetbirdStatusReader,
        "survey",
        lambda self: status or ops.NetbirdState(is_installed=True, is_enrolled=True),
    )
    return ops.NetbirdSessionApplier(), ran


SETTLED = {
    "DisableDNS": True,
    "IFaceBlackList": ["wt0", "lo", *ops.own_device_prefixes()],
}


def test_settings_that_already_agree_cost_no_reconnection(monkeypatch, tmp_path):
    """A network apply runs on every interface save. Setting them each time
    would drop the overlay every time."""
    session, ran = session_over(monkeypatch, tmp_path, stored=SETTLED)

    assert session.converge() == ""
    assert ran == []


def test_every_up_states_the_daemons_own_inbound_block_off():
    """The hub's port chain closes a NetBird chip; the daemon's own block
    stays off, so a flag a profile kept is cleared by the next up."""
    assert ops.session_flags() == [
        "--disable-dns",
        "--block-inbound=false",
        ops.iface_blacklist_flag(),
    ]


def test_a_profile_with_the_inbound_block_on_is_brought_up_with_it_off(
    monkeypatch, tmp_path
):
    """A profile a hub of 0.5 left blocked for a closed chip refuses every
    NetBird peer, whatever the chip says now."""
    session, ran = session_over(
        monkeypatch, tmp_path, stored={**SETTLED, "BlockInbound": True}
    )

    note = session.converge()

    assert ran == [[NETBIRD, "down", *LINUX_TAIL], UP]
    assert note == "overlay's own inbound block turned off"


def test_a_profile_with_the_inbound_block_off_is_left_alone(monkeypatch, tmp_path):
    session, ran = session_over(
        monkeypatch, tmp_path, stored={**SETTLED, "BlockInbound": False}
    )

    assert session.converge() == ""
    assert ran == []


def test_a_daemon_still_managing_dns_is_told_to_stop(monkeypatch, tmp_path):
    """The box resolves at its own dnsmasq, whatever the served network's
    address becomes; a daemon holding the resolver reads its upstream once."""
    session, ran = session_over(monkeypatch, tmp_path, stored={"DisableDNS": False})

    note = session.converge()

    assert ran == [[NETBIRD, "down", *LINUX_TAIL], UP]
    assert note == "overlay DNS management turned off"


def test_a_box_without_netbird_is_left_alone(monkeypatch, tmp_path):
    session, ran = session_over(
        monkeypatch,
        tmp_path,
        stored={},
        status=ops.NetbirdState(is_installed=False),
    )

    assert session.converge() == ""
    assert ran == []


def test_a_box_that_has_not_joined_a_network_is_left_alone(monkeypatch, tmp_path):
    """`netbird up` on an unenrolled machine is a login it cannot finish."""
    session, ran = session_over(
        monkeypatch,
        tmp_path,
        stored=None,
        status=ops.NetbirdState(is_installed=True, is_enrolled=False),
    )

    assert session.converge() == ""
    assert ran == []


# --- the routes the plane hands this box ------------------------------------

ROUTES_LISTING = """Available Networks:

  - ID: office
    Network: 192.168.100.0/24
    Status: Selected

  - ID: exit
    Range: 0.0.0.0/0
    Status: Selected

  - ID: office-backup
    Range: 192.168.100.0/24
    Status: Selected
"""


def test_every_route_is_read_under_either_word_with_its_selection():
    assert ops.parse_routes(ROUTES_LISTING) == [
        ops.NetbirdRoute("office", "192.168.100.0/24", True),
        ops.NetbirdRoute("exit", "0.0.0.0/0", True),
        ops.NetbirdRoute("office-backup", "192.168.100.0/24", True),
    ]


def test_a_route_named_by_domains_has_no_network():
    listing = "  - ID: docs\n    Domains: docs.example.com\n    Status: Not Selected\n"

    assert ops.parse_routes(listing) == [ops.NetbirdRoute("docs", "", False)]


def test_selecting_names_exactly_the_wanted_routes(monkeypatch):
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        return FakeResult(ROUTES_LISTING)

    monkeypatch.setattr(ops, "run", run)
    selector = ops.NetbirdRouteSelector()

    assert selector.select(selector.routes(), ["office"])
    assert commands[-1] == [NETBIRD, "networks", "select", "office", *LINUX_TAIL]


def test_taking_none_deselects_all(monkeypatch):
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        return FakeResult(ROUTES_LISTING)

    monkeypatch.setattr(ops, "run", run)
    selector = ops.NetbirdRouteSelector()

    assert selector.select(selector.routes(), [])
    assert commands[-1] == [NETBIRD, "networks", "deselect", "all", *LINUX_TAIL]


def test_a_selection_that_already_matches_runs_nothing(monkeypatch):
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        return FakeResult(ROUTES_LISTING)

    monkeypatch.setattr(ops, "run", run)
    selector = ops.NetbirdRouteSelector()

    assert selector.select(selector.routes(), ["office", "exit", "office-backup"])
    assert commands == [[NETBIRD, "networks", "list", *LINUX_TAIL]]


# --- the devices NetBird does not listen on -----------------------------------


def test_every_up_names_the_devices_the_box_makes_itself():
    """A candidate on a container bridge sends replies from an address the
    upstream NAT drops, so the peer hears the box and never its answers."""
    assert ops.iface_blacklist_flag() == (
        "--extra-iface-blacklist=podman,veth,docker,br-,virbr,cni,lxc,easytier"
    )


def test_a_profile_missing_one_of_them_is_told_again(monkeypatch, tmp_path):
    """The daemon adds to its list and gathers candidates on the next up, so
    a profile from before the list grew costs one reconnection."""
    session, ran = session_over(
        monkeypatch,
        tmp_path,
        stored={
            "DisableDNS": True,
            "IFaceBlackList": ["wt0", "docker", "veth", "br-", "lo"],
        },
    )

    assert session.converge() == "overlay listens on no device the box made"
    assert ran == [[NETBIRD, "down", *LINUX_TAIL], UP]


# --- the hub's own daemon outside Linux -------------------------------------


def daemon_tail(system: str) -> list:
    """What every command ends with on this system: the hub's own daemon."""

    if system == "darwin":
        return [
            "--daemon-addr",
            f"unix://{UTILS_RUNTIME_ROOT / 'netbird' / 'netbird.sock'}",
        ]
    return ["--daemon-addr", "tcp://127.0.0.1:41732"]


def test_on_linux_a_command_names_the_hubs_own_daemon():
    """NetBird's default socket is open to every account."""
    assert ops.netbird_command("status", "--json") == [
        NETBIRD,
        "status",
        "--json",
        *LINUX_TAIL,
    ]


def test_elsewhere_every_command_names_the_hubs_own_daemon(elsewhere, monkeypatch):
    commands = []

    def run(cmd, **keywords):
        commands.append(cmd)
        return FakeResult(json.dumps(NEEDS_LOGIN))

    monkeypatch.setattr(ops, "run", run)
    tail = daemon_tail(elsewhere)

    NetbirdStatusReader().survey()
    ops.NetbirdRouteSelector().routes()

    assert commands == [
        [NETBIRD, "status", "--json", *tail],
        [NETBIRD, "networks", "list", *tail],
    ]


def test_elsewhere_the_session_applier_names_the_daemon_and_reads_beside_the_hub(
    elsewhere, tmp_path, monkeypatch
):
    monkeypatch.setattr(ops, "NETBIRD_HUB_STATE_DIR", tmp_path)
    (tmp_path / "active_profile.json").write_text('{"name": "default"}')
    (tmp_path / "default.json").write_text('{"DisableDNS": false}')
    ran = []
    monkeypatch.setattr(
        ops, "run", lambda command, **kwargs: ran.append(command) or FakeResult("")
    )
    monkeypatch.setattr(
        NetbirdStatusReader,
        "survey",
        lambda self: ops.NetbirdState(is_installed=True, is_enrolled=True),
    )
    tail = daemon_tail(elsewhere)

    assert not ops.NetbirdSessionApplier().is_dns_off()
    assert ops.NetbirdSessionApplier().converge() == (
        "overlay DNS management turned off"
    )
    assert ran == [
        [NETBIRD, "down", *tail],
        [NETBIRD, "up", *ops.session_flags(), *tail],
    ]


@pytest.mark.feature("proxy")
def test_elsewhere_the_proxy_s_tun_is_named_too(elsewhere):
    tun = {"darwin": "utun225", "win32": "neutrino_tun"}[elsewhere]

    assert ops.iface_blacklist_flag() == (
        "--extra-iface-blacklist=podman,veth,docker,br-,virbr,cni,lxc,easytier," + tun
    )


def test_a_tree_without_the_proxy_names_no_tun(elsewhere, monkeypatch):
    monkeypatch.setattr(edition, "has_feature", lambda name: False)

    assert ops.iface_blacklist_flag() == (
        "--extra-iface-blacklist=podman,veth,docker,br-,virbr,cni,lxc,easytier"
    )


def test_elsewhere_the_single_file_profile_is_the_one_the_daemon_started_with(
    elsewhere, tmp_path, monkeypatch
):
    monkeypatch.setattr(ops, "NETBIRD_HUB_STATE_DIR", tmp_path)
    (tmp_path / "config.json").write_text('{"DisableDNS": true}')

    assert ops.NetbirdSessionApplier().is_dns_off() is True


def test_elsewhere_a_reset_restarts_the_child(
    elsewhere, tmp_path, monkeypatch, fake_controller
):
    monkeypatch.setattr(ops, "NETBIRD_HUB_STATE_DIR", tmp_path)
    (tmp_path / "active_profile.json").write_text('{"name": "default"}')
    (tmp_path / "default.json").write_text("{}")
    (tmp_path / "state.json").write_text("{}")

    def run(cmd, **keywords):
        if cmd[0] == "systemctl":
            raise AssertionError(f"ran {cmd}")
        return FakeResult(json.dumps(NEEDS_LOGIN))

    monkeypatch.setattr(ops, "run", run)

    ops.NetbirdEnroller().leave()

    assert fake_controller.verbs() == [("restart", "netbird")]
    assert sorted(path.name for path in tmp_path.iterdir()) == []
