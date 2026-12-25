"""One hub's session through the transport, against a scripted transport.

The real local channel runs over a Unix socket to a fake transport the test
scripts: the test reads the commands and frames the client wrote and
emits the events and frames the transport would. What is pinned: the
``dial`` with the binding's keys, the token's digest as the psk and every
candidate with its path; the ``hello`` on every session the transport
opens, a move's included; the welcome written onto the binding and
answered with a report; a state that replaces what is held, reaches the
resident, is answered with a report and, when it names other addresses,
gives the transport its candidates again with a round; the disabled switch
told once; the round trip a ``pong`` sets; each question frame answered by
its ``reply``; every code a round, a session or a refused frame ends in, as
the Hubs table words it, with the transport's next round as the countdown;
the one refusal that unbinds; another client's ``replaced`` and a
Reconnect; a pending join spent through the transport with the pending id
as its label, the binding's id taken from the answer, and each refusal
waited by its code; a 0.5 binding waiting on ``hub_key_missing`` with
nothing dialled; a refresh and a network change as a ``round``; a transport that ends and comes back;
the open records of a shell and an exec naming their account; and a stop
that undials.
"""

import hashlib
import queue
import threading
import time

import pytest

from neutrino_client import CLIENT_VERSION
from neutrino_client.constants import (
    CLIENT_BACKOFF_MAX_S,
    CLIENT_ROLE,
    CLIENT_SOFTWARE_PREFIX,
    CLIENT_USAGE_INTERVAL_S,
    PROTOCOL,
)
from neutrino_client.core import enrollment
from neutrino_client.core import session as session_module
from neutrino_client.core.session import (
    CONNECTION_CONNECTED,
    CONNECTION_CONNECTING,
    CONNECTION_DISABLED,
    CONNECTION_REPLACED,
    CONNECTION_WAITING,
    ClientHubSession,
    clean_terminals,
    is_offline,
    is_on_local_network,
)
from neutrino_client.core.transport import ClientTransportChannel
from neutrino_client.exceptions import GatewayRefusedDetail, GatewayUnreachable
from tests.conftest import BINDING, HUB_KEY, HUB_SERVICES, PRIVATE_KEY, bind
from tests.fake_transport import RECORD_DATA, FakeTransport, unix_connect

WAIT_S = 5
WELCOME = {
    "type": "welcome",
    "protocol": PROTOCOL,
    "role": "hub",
    "id": "h1",
    "name": "home",
    "software": "neutrino_hub/0.6.0",
    "time": 1.0,
    "hub_os": "linux",
}
STATE = {"type": "state", "hash": "s1", "is_disabled": False, "services": HUB_SERVICES}
PLATFORM = {"os": "linux", "family": "debian", "arch": "amd64"}
HUB_URL = "tcp://192.168.1.2:8443"
DIRECT_URL = "tcp://203.0.113.9:8443"
RELAY_URL = "tcp://192.168.1.2:9443"
CLOUDFLARE_URL = "cf://hub.example.com"
EASYTIER_URL = "tcp://10.0.0.1:8443"
EASYTIER = {
    "provider": "easytier",
    "mode": "manual",
    "network_name": "home",
    "network_secret": "s3cret",  # scan: allow
    "peer": "tcp://203.0.113.7:11010",
    "hub_address": "10.0.0.1",
    "hub_network": "",
}
NETBIRD_NAME_URL = "tcp://neon.netbird.selfhosted:8443"
NETBIRD = {
    "provider": "netbird",
    "setup_key": "KEY-1",  # scan: allow
    "management_url": "",
    "fqdn": "neon.netbird.selfhosted.",
    "hub_address": "100.88.92.30",
    "hub_network": "",
}


def wait_for(condition, timeout_s: float = WAIT_S) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False


class Harness:
    """A session on a real local channel to a fake transport, and what it told."""

    def __init__(self, binding: dict, *, answers=None, **kwargs):
        self.transport = FakeTransport()
        # Set before the session starts. Its thread sends a pending join at once.
        self.transport.answers.update(answers or {})
        self.channel = ClientTransportChannel(
            connect=unix_connect,
            listen=self.transport.listen,
            secret=self.transport.secret,
            log=lambda line: None,
            restart_min_s=0.05,
        )
        self.services = queue.Queue()
        self.disabled = []
        self.unbound = []
        self.welcomed = []
        self.lines = []
        kwargs.setdefault("local_networks", lambda: ["192.168.1.0/24"])
        self.session = ClientHubSession(
            binding=binding,
            transport=self.channel,
            hostname="box",
            platform_tuple=PLATFORM,
            os_machine_id="machine-1",
            log=self.lines.append,
            on_services=self.services.put,
            on_disabled=self.disabled.append,
            on_unbound=self.unbound.append,
            on_welcomed=lambda session, hub_id: self.welcomed.append(hub_id),
            **kwargs,
        )
        is_told_ready = threading.Event()

        def ready() -> None:
            self.session.transport_ready()
            is_told_ready.set()

        # The session starts once the channel has told it the transport is ready.
        self.channel.on_ready(ready)
        self.channel.on_lost(self.session.transport_lost)
        self.channel.start()
        assert is_told_ready.wait(WAIT_S)
        self.session.start()

    def connect(self, label: str = "c1", welcome: dict = WELCOME) -> dict:
        """Take the dial, open a session, answer the hello with a welcome."""
        dial = self.transport.next_command("dial")
        self.transport.emit(
            {
                "event": "session_open",
                "binding": label,
                "address": HUB_URL,
                "path": "lan",
                "handshake_ms": 3,
            }
        )
        self.transport.next_frame("hello")
        self.transport.frame(label, welcome)
        assert wait_for(lambda: self.session.connection() == CONNECTION_CONNECTED)
        self.transport.next_frame("report")
        return dial

    def close(self) -> None:
        self.session.stop()
        self.channel.stop()
        self.transport.close()


@pytest.fixture
def harness(config_path):
    bind(config_path, url=HUB_URL)
    made = Harness(dict(BINDING, gateway_url=HUB_URL))
    yield made
    made.close()


def replying(harness, frame_type: str, reply: dict) -> queue.Queue:
    """Answer the next question frame of a type with a reply; the question comes back."""
    asked_frames = queue.Queue()

    def answer():
        asked = harness.transport.next_frame(frame_type)["frame"]
        asked_frames.put(asked)
        harness.transport.frame(
            "c1", dict(reply, type="reply", request=asked["request"])
        )

    threading.Thread(target=answer, daemon=True).start()
    return asked_frames


# --- the pure helpers ---


def test_an_address_inside_this_machines_network_is_local():
    assert is_on_local_network("192.168.1.9", ["192.168.1.0/24"])
    assert not is_on_local_network("10.0.0.1", ["192.168.1.0/24"])
    assert not is_on_local_network("hub.lan", ["192.168.1.0/24"])


def test_only_loopback_and_link_local_networks_are_no_network():
    assert is_offline(["127.0.0.0/8", "fe80::/64"])
    assert not is_offline(["127.0.0.0/8", "192.168.1.0/24"])
    assert not is_offline([])


def test_a_terminals_machine_keeps_its_enabled_accounts_in_order():
    held = clean_terminals(
        [
            {
                "device_id": "d1",
                "name": "lab",
                "is_online": True,
                "accounts": ["iffi", {"account": "lab"}, "iffi", ""],
                "sessions": [{"session_id": "s1", "account": "iffi"}],
            }
        ]
    )
    assert held["machines"] == [
        {
            "device_id": "d1",
            "name": "lab",
            "is_online": True,
            "accounts": ["iffi", "lab"],
        }
    ]
    assert held["sessions"][0]["device_id"] == "d1"


# --- the dial and the hello ---


def test_the_dial_names_the_bindings_keys_the_tokens_digest_and_every_candidate(
    harness,
):
    dial = harness.transport.next_command("dial")
    assert dial["binding"] == "c1"
    assert dial["hub_key"] == HUB_KEY
    assert dial["private_key"] == PRIVATE_KEY
    assert dial["psk"] == hashlib.sha256(b"tok").hexdigest()
    assert dial["role"] == CLIENT_ROLE
    assert dial["protocol"] == PROTOCOL
    assert dial["candidates"] == [
        {"address": "tcp://hub.neutrino.internal:8443", "path": "lan"},
        {"address": HUB_URL, "path": "lan"},
    ]


def test_a_candidate_outside_this_machines_networks_is_direct(config_path):
    bind(config_path, url="tcp://203.0.113.9:8443")
    made = Harness(dict(BINDING, gateway_url="tcp://203.0.113.9:8443"))
    try:
        dial = made.transport.next_command("dial")
        assert {"address": "tcp://203.0.113.9:8443", "path": "direct"} in dial[
            "candidates"
        ]
    finally:
        made.close()


def test_an_address_of_another_scheme_is_not_dialled(config_path):
    binding = dict(
        BINDING,
        gateway_url=HUB_URL,
        gateway_urls=[HUB_URL, "quic://192.168.1.2:8443"],
    )
    bind(config_path, bindings=[binding])
    made = Harness(binding)
    try:
        dial = made.transport.next_command("dial")
        assert all(item["address"].startswith("tcp://") for item in dial["candidates"])
    finally:
        made.close()


def test_every_session_the_transport_opens_is_greeted_with_a_hello(harness):
    harness.transport.next_command("dial")
    harness.transport.emit(
        {"event": "session_open", "binding": "c1", "address": HUB_URL}
    )
    assert harness.transport.next_frame("hello") == {
        "frame": {
            "type": "hello",
            "protocol": PROTOCOL,
            "role": CLIENT_ROLE,
            "id": "c1",
            "name": "box",
            "software": f"{CLIENT_SOFTWARE_PREFIX}{CLIENT_VERSION}",
        },
        "binding": "c1",
    }
    assert harness.session.connection() == CONNECTION_CONNECTING


def test_the_welcome_opens_the_channel_and_is_answered_with_a_report(harness):
    harness.transport.next_command("dial")
    harness.transport.emit(
        {"event": "session_open", "binding": "c1", "address": HUB_URL}
    )
    harness.transport.next_frame("hello")
    harness.transport.frame("c1", WELCOME)
    report = harness.transport.next_frame("report")["frame"]
    assert report == {
        "type": "report",
        "state_hash": "",
        "machine": {
            "hostname": "box",
            "platform": PLATFORM,
            "os_machine_id": "machine-1",
        },
    }
    assert harness.session.connection() == CONNECTION_CONNECTED
    assert harness.session.hub_software() == "neutrino_hub/0.6.0"
    assert harness.welcomed == ["h1"]
    assert harness.session.wait_channel(0)


def test_a_welcome_of_another_role_opens_nothing(harness):
    harness.transport.next_command("dial")
    harness.transport.frame("c1", dict(WELCOME, role="agent"))
    time.sleep(0.2)
    assert harness.session.connection() == CONNECTION_CONNECTING


def test_a_move_is_greeted_again_and_the_channel_stays_connected(harness):
    harness.connect()
    harness.transport.emit(
        {
            "event": "session_open",
            "binding": "c1",
            "address": "tcp://10.0.0.1:8443",
            "path": "netbird",
        }
    )
    assert harness.transport.next_frame("hello")["frame"]["id"] == "c1"
    assert harness.session.connection() == CONNECTION_CONNECTED
    harness.transport.frame("c1", WELCOME)
    harness.transport.next_frame("report")
    assert wait_for(lambda: harness.session.gateway_url() == "tcp://10.0.0.1:8443")


# --- the state ---


def test_a_state_replaces_what_is_held_and_is_answered_with_its_hash(harness):
    harness.connect()
    apps = [{"id": "gitea_d1", "title": "Gitea", "source": "module", "local_name": "g"}]
    terminals = [
        {"device_id": "d1", "name": "lab", "is_online": True, "accounts": ["a"]}
    ]
    harness.transport.frame(
        "c1", dict(STATE, apps=apps, terminals=terminals, reached_through="lan")
    )
    assert harness.services.get(timeout=WAIT_S) is harness.session
    assert harness.transport.next_frame("report")["frame"]["state_hash"] == "s1"
    assert [entry["id"] for entry in harness.session.service_entries()] == [
        entry["id"] for entry in HUB_SERVICES
    ]
    assert harness.session.app_entries()[0]["id"] == "gitea_d1"
    assert harness.session.terminal_entries()[0]["accounts"] == ["a"]
    assert harness.session.reached_through() == "lan"


def test_a_state_naming_other_addresses_dials_again_with_a_round(harness):
    harness.connect()
    harness.transport.frame("c1", dict(STATE, urls=[HUB_URL, "tcp://203.0.113.9:8443"]))
    dial = harness.transport.next_command("dial")
    assert {"address": "tcp://203.0.113.9:8443", "path": "direct"} in dial["candidates"]
    assert harness.transport.next_command("round")["binding"] == "c1"
    kept = enrollment.load_config()["bindings"][0]
    assert kept["gateway_urls"] == [HUB_URL, "tcp://203.0.113.9:8443"]


def test_a_relay_address_is_ranked_as_the_relays_path(harness):
    harness.connect()
    harness.transport.frame(
        "c1",
        dict(
            STATE,
            urls=[HUB_URL, "tcp://relay.example:9443"],
            ssh_relay_url="tcp://relay.example:9443",
        ),
    )
    dial = harness.transport.next_command("dial")
    assert {"address": "tcp://relay.example:9443", "path": "ssh_relay"} in dial[
        "candidates"
    ]
    kept = enrollment.load_config()["bindings"][0]
    assert kept["ssh_relay_url"] == "tcp://relay.example:9443"


def test_a_cloudflare_address_is_its_own_path_ranked_before_the_relay(config_path):
    binding = dict(
        BINDING,
        gateway_url=CLOUDFLARE_URL,
        gateway_urls=[CLOUDFLARE_URL, HUB_URL, RELAY_URL],
        ssh_relay_url=RELAY_URL,
    )
    bind(config_path, bindings=[binding])
    made = Harness(binding)
    try:
        dial = made.transport.next_command("dial")
        assert dial["candidates"] == [
            {"address": "tcp://hub.neutrino.internal:8443", "path": "lan"},
            {"address": CLOUDFLARE_URL, "path": "cloudflare"},
            {"address": HUB_URL, "path": "lan"},
            {"address": RELAY_URL, "path": "ssh_relay"},
        ]
        rows = [row["path"] for row in made.session.path_rows()]
        assert rows == ["lan", "cloudflare", "ssh_relay"]
    finally:
        made.close()


def test_a_session_through_cloudflare_keeps_the_tcp_address_as_the_hubs(harness):
    harness.connect()
    harness.transport.frame("c1", dict(STATE, urls=[HUB_URL, CLOUDFLARE_URL]))
    harness.transport.next_command("dial")
    harness.transport.emit(
        {
            "event": "session_open",
            "binding": "c1",
            "address": CLOUDFLARE_URL,
            "path": "cloudflare",
        }
    )
    harness.transport.next_frame("hello")
    harness.transport.frame("c1", WELCOME)
    harness.transport.next_frame("report")
    time.sleep(0.1)
    assert harness.session.gateway_url() == HUB_URL
    assert enrollment.load_config()["bindings"][0]["gateway_url"] == HUB_URL


def test_an_own_frp_server_and_a_chmlfrp_address_are_ranked_as_their_paths(harness):
    harness.connect()
    harness.transport.frame(
        "c1",
        dict(
            STATE,
            urls=[HUB_URL, "tcp://frps.example:7443", "tcp://chml.example:40443"],
            frps_url="tcp://frps.example:7443",
            chmlfrp_url="tcp://chml.example:40443",
        ),
    )
    dial = harness.transport.next_command("dial")
    assert {"address": "tcp://frps.example:7443", "path": "frps"} in dial["candidates"]
    assert {"address": "tcp://chml.example:40443", "path": "chmlfrp"} in dial[
        "candidates"
    ]
    kept = enrollment.load_config()["bindings"][0]
    assert (kept["frps_url"], kept["chmlfrp_url"]) == (
        "tcp://frps.example:7443",
        "tcp://chml.example:40443",
    )


def test_a_relay_address_the_binding_keeps_is_ranked_before_any_state(config_path):
    binding = dict(
        BINDING,
        gateway_url=HUB_URL,
        gateway_urls=[HUB_URL, RELAY_URL],
        ssh_relay_url=RELAY_URL,
    )
    bind(config_path, bindings=[binding])
    made = Harness(enrollment.bindings()[0])
    try:
        dial = made.transport.next_command("dial")
        assert {"address": RELAY_URL, "path": "ssh_relay"} in dial["candidates"]
    finally:
        made.close()


def test_the_hubs_address_on_a_network_that_is_off_is_its_engines_and_dialled(
    config_path,
):
    binding = dict(
        BINDING,
        gateway_url=HUB_URL,
        gateway_urls=[HUB_URL, EASYTIER_URL],
        overlays=[EASYTIER],
    )
    bind(config_path, bindings=[binding])
    made = Harness(enrollment.bindings()[0])
    try:
        dial = made.connect()
        assert {"address": EASYTIER_URL, "path": "easytier"} in dial["candidates"]
        rows = {row["path"]: row for row in made.session.path_rows()}
        assert "direct" not in rows
        assert (rows["easytier"]["address"], rows["easytier"]["result"]) == (
            "10.0.0.1:8443",
            "",
        )

        made.session.set_overlay_route("10.0.0.1", "easytier")

        dial = made.transport.next_command("dial")
        assert {"address": EASYTIER_URL, "path": "easytier"} in dial["candidates"]
    finally:
        made.close()


def test_the_links_tailscale_key_outlives_the_hubs_state(config_path):
    """The state names the tailnet with no key; the link's key stays for a
    join away from the hub's LAN."""
    tailscale = {
        "provider": "tailscale",
        "tailnet": "example.ts.net",
        "fqdn": "hub.example.ts.net",
        "hub_address": "100.64.0.1",
        "hub_network": "",
    }
    linked = dict(tailscale, auth_key="tskey-auth-link")  # scan: allow
    bind(config_path, bindings=[dict(BINDING, overlays=[linked])])
    made = Harness(enrollment.bindings()[0])
    try:
        made.connect()
        made.transport.frame("c1", dict(STATE, overlays=[dict(tailscale, fqdn="x")]))

        assert wait_for(lambda: made.session.overlays()[0]["fqdn"] == "x")
        assert made.session.overlays()[0]["auth_key"] == "tskey-auth-link"
        stored = enrollment.bindings()[0]["overlays"][0]
        assert stored["auth_key"] == "tskey-auth-link"
    finally:
        made.close()


def test_the_hub_switching_the_client_off_is_told_once(harness):
    harness.connect()
    harness.transport.frame("c1", dict(STATE, is_disabled=True))
    harness.transport.frame("c1", dict(STATE, is_disabled=True, hash="s2"))
    assert wait_for(lambda: harness.session.connection() == CONNECTION_DISABLED)
    time.sleep(0.1)
    assert harness.disabled == [harness.session]


def refuse_disabled(harness) -> None:
    """End the live session the way the hub ends a client it switched off."""
    params = {"retry_after_s": 1}
    harness.transport.frame(
        "c1", {"type": "refused", "code": "client_disabled", "params": params}
    )
    harness.transport.emit(
        {
            "event": "session_end",
            "binding": "c1",
            "code": "client_disabled",
            "params": params,
        }
    )


def open_next_session(harness) -> None:
    """Open the session the transport dials after a refusal, up to its welcome."""
    harness.transport.emit(
        {
            "event": "session_open",
            "binding": "c1",
            "address": HUB_URL,
            "path": "lan",
            "handshake_ms": 3,
        }
    )
    harness.transport.next_frame("hello")
    harness.transport.frame("c1", WELCOME)


def test_a_session_refused_client_disabled_reads_disabled_with_no_countdown(harness):
    harness.connect()
    refuse_disabled(harness)
    assert wait_for(lambda: harness.session.connection() == CONNECTION_DISABLED)
    time.sleep(0.1)
    assert harness.session.connection() == CONNECTION_DISABLED
    assert harness.session.waiting() is None
    assert harness.disabled == [harness.session]


def test_a_client_refused_disabled_stays_disabled_until_the_frame_says_enabled(harness):
    harness.connect()
    refuse_disabled(harness)
    assert wait_for(lambda: harness.session.connection() == CONNECTION_DISABLED)
    open_next_session(harness)
    harness.transport.next_frame("report")
    assert harness.session.connection() == CONNECTION_DISABLED
    harness.transport.frame("c1", dict(STATE, is_disabled=True))
    time.sleep(0.1)
    assert harness.session.connection() == CONNECTION_DISABLED
    assert harness.disabled == [harness.session]
    harness.transport.frame("c1", STATE)
    assert wait_for(lambda: harness.session.connection() == CONNECTION_CONNECTED)


def test_an_enable_before_the_next_session_reads_connected_at_its_state(harness):
    harness.connect()
    harness.transport.frame("c1", STATE)
    assert harness.transport.next_frame("report")["frame"]["state_hash"] == "s1"
    refuse_disabled(harness)
    assert wait_for(lambda: harness.session.connection() == CONNECTION_DISABLED)
    open_next_session(harness)
    report = harness.transport.next_frame("report")["frame"]
    # The hub sends the state only to a report whose hash differs.
    if report["state_hash"] != STATE["hash"]:
        harness.transport.frame("c1", STATE)
    assert wait_for(lambda: harness.session.connection() == CONNECTION_CONNECTED)
    assert harness.session.waiting() is None


def test_a_round_that_fails_after_the_refusal_reads_the_silent_hub(harness):
    harness.connect()
    refuse_disabled(harness)
    assert wait_for(lambda: harness.session.connection() == CONNECTION_DISABLED)
    harness.transport.emit(
        {
            "event": "round_end",
            "binding": "c1",
            "code": "hub_unreachable",
            "next_round_s": 5,
        }
    )
    assert wait_for(lambda: harness.session.connection() == CONNECTION_WAITING)
    assert harness.session.waiting()["reason"] == "hub_silent"


def test_a_disabled_client_the_hub_forgets_reads_the_unknown_device(harness):
    harness.connect()
    refuse_disabled(harness)
    assert wait_for(lambda: harness.session.connection() == CONNECTION_DISABLED)
    open_next_session(harness)
    harness.transport.frame("c1", {"type": "refused", "code": "binding_unknown"})
    assert wait_for(lambda: harness.unbound == [harness.session])
    assert harness.session.connection() == CONNECTION_WAITING
    assert harness.session.waiting()["reason"] == "unknown_device"


# --- the round trip and the questions ---


def test_a_pong_with_the_last_pings_nonce_sets_the_round_trip(harness):
    harness.connect()
    ping = harness.transport.next_frame("ping")["frame"]
    harness.transport.frame("c1", {"type": "pong", "nonce": "other"})
    time.sleep(0.1)
    assert harness.session.rtt_ms() is None
    harness.transport.frame("c1", {"type": "pong", "nonce": ping["nonce"]})
    assert wait_for(lambda: harness.session.rtt_ms() is not None)


def test_a_service_frame_is_answered_by_its_reply(harness):
    harness.connect()
    asked = replying(harness, "service", {"params": {"password": "p"}})  # scan: allow
    assert harness.session.ask_service("rdp_s9") == {"password": "p"}  # scan: allow
    assert asked.get(timeout=WAIT_S)["id"] == "rdp_s9"


def test_a_reply_with_a_code_is_the_hubs_refusal(harness):
    harness.connect()
    asked = replying(
        harness, "service", {"code": "permission_denied", "params": {"kind": "panel"}}
    )
    with pytest.raises(GatewayRefusedDetail) as refused:
        harness.session.ask_panel_service()
    assert refused.value.code == "permission_denied"
    assert asked.get(timeout=WAIT_S)["is_panel"] is True


def test_persist_and_stop_session_are_frames_answered_by_replies(harness):
    harness.connect()
    asked = replying(harness, "persist", {"params": {}})
    harness.session.persist_shell("s1", is_shared=True)
    persist = asked.get(timeout=WAIT_S)
    assert persist["session_id"] == "s1" and persist["is_shared"] is True
    assert "is_persistent" not in persist
    asked = replying(harness, "stop_session", {"params": {}})
    harness.session.stop_shell_session("s1")
    assert asked.get(timeout=WAIT_S)["session_id"] == "s1"


def test_a_question_while_the_hub_is_not_connected_is_unreachable(harness):
    with pytest.raises(GatewayUnreachable):
        harness.session.ask_service("x", timeout_s=0.1)


def test_a_question_whose_session_ends_is_unreachable(harness):
    harness.connect()
    failures = queue.Queue()

    def ask():
        try:
            harness.session.ask_service("x", timeout_s=WAIT_S)
        except GatewayUnreachable as error:
            failures.put(error)

    threading.Thread(target=ask, daemon=True).start()
    harness.transport.next_frame("service")
    harness.transport.emit({"event": "session_end", "binding": "c1"})
    assert isinstance(failures.get(timeout=WAIT_S), GatewayUnreachable)


# --- the waits ---


def test_a_round_that_reached_no_address_waits_for_the_transports_next_round(
    harness,
):
    harness.transport.next_command("dial")
    harness.transport.emit(
        {
            "event": "round_end",
            "binding": "c1",
            "code": "hub_unreachable",
            "params": {"detail": "refused"},
            "next_round_s": 20,
        }
    )
    assert wait_for(lambda: harness.session.connection() == CONNECTION_WAITING)
    waiting = harness.session.waiting()
    assert waiting["reason"] == "hub_silent"
    assert waiting["code"] == {
        "code": "hub_unreachable",
        "params": {"detail": "refused"},
    }
    assert 15 < waiting["next_round_at"] - time.time() <= 20


def test_a_waiting_hub_stays_waiting_while_its_next_round_runs(harness):
    harness.transport.next_command("dial")
    harness.transport.emit(
        {"event": "round_end", "binding": "c1", "code": "hub_unreachable"}
    )
    assert wait_for(lambda: harness.session.connection() == CONNECTION_WAITING)

    harness.session.change_network()

    assert harness.session.connection() == CONNECTION_WAITING


def test_a_round_with_the_hubs_network_on_waits_off_the_overlay(harness):
    harness.session.set_overlay_route("100.64.0.1", "netbird")
    harness.transport.next_command("dial")
    harness.transport.emit(
        {"event": "round_end", "binding": "c1", "code": "hub_unreachable"}
    )
    assert wait_for(lambda: harness.session.waiting() is not None)
    assert harness.session.waiting()["reason"] == "hub_off_overlay"


def test_a_round_on_a_machine_with_no_network_waits_for_one(config_path):
    bind(config_path, url=HUB_URL)
    made = Harness(
        dict(BINDING, gateway_url=HUB_URL), local_networks=lambda: ["127.0.0.0/8"]
    )
    try:
        made.transport.next_command("dial")
        made.transport.emit(
            {"event": "round_end", "binding": "c1", "code": "hub_unreachable"}
        )
        assert wait_for(lambda: made.session.waiting() is not None)
        assert made.session.waiting()["reason"] == "no_network"
        assert made.session.waiting()["next_round_at"] is None
    finally:
        made.close()


@pytest.mark.parametrize(
    "code, reason, has_countdown",
    [
        ("hub_untrusted", "untrusted", True),
        ("protocol_too_old", "too_old", False),
        ("protocol_too_new", "too_old", False),
        ("channel_full", "hub_silent", True),
        ("control_unavailable", "hub_silent", True),
    ],
)
def test_each_code_waits_as_the_hubs_table_words_it(
    harness, code, reason, has_countdown
):
    harness.transport.next_command("dial")
    harness.transport.emit({"event": "round_end", "binding": "c1", "code": code})
    assert wait_for(lambda: harness.session.waiting() is not None)
    waiting = harness.session.waiting()
    assert waiting["reason"] == reason
    assert (waiting["next_round_at"] is not None) is has_countdown


def test_thirty_control_unavailable_refusals_in_150_s_write_four_lines(config_path):
    bind(config_path, url=HUB_URL)
    now = [1000.0]
    made = Harness(dict(BINDING, gateway_url=HUB_URL), clock=lambda: now[0])
    try:
        made.transport.next_command("dial")
        for turn in range(30):
            now[0] = 1000.0 + 5 * turn
            made.session._take_round_end(
                {
                    "binding": "c1",
                    "code": "control_unavailable",
                    "params": {"retry_after_s": 5},
                    "next_round_s": 5,
                }
            )
        made.transport.emit(
            {
                "event": "session_open",
                "binding": "c1",
                "address": HUB_URL,
                "path": "lan",
                "handshake_ms": 3,
            }
        )
        made.transport.next_frame("hello")
        made.transport.frame("c1", WELCOME)
        assert wait_for(lambda: made.session.connection() == CONNECTION_CONNECTED)

        assert [line for line in made.lines if "control_unavailable" in line] == [
            "the hub refused the session: control_unavailable",
            "the hub refused the session: control_unavailable,"
            " 12 times since the last line",
            "the hub refused the session: control_unavailable,"
            " 12 times since the last line",
            "the hub welcomed this client;"
            " refused control_unavailable 5 times since the last line",
        ]
    finally:
        made.close()


def test_binding_unknown_unbinds_once(harness):
    harness.connect()
    harness.transport.frame("c1", {"type": "refused", "code": "binding_unknown"})
    harness.transport.emit(
        {"event": "session_end", "binding": "c1", "code": "binding_unknown"}
    )
    assert wait_for(lambda: harness.unbound == [harness.session])
    time.sleep(0.1)
    assert harness.unbound == [harness.session]
    assert harness.session.waiting()["reason"] == "unknown_device"


def test_another_clients_replaced_stands_aside_until_reconnect(harness):
    harness.connect()
    harness.transport.frame("c1", {"type": "refused", "code": "replaced"})
    harness.transport.emit(
        {"event": "session_end", "binding": "c1", "code": "replaced"}
    )
    assert wait_for(lambda: harness.session.connection() == CONNECTION_REPLACED)
    harness.session.reconnect()
    harness.transport.next_command("dial")
    assert harness.session.connection() == CONNECTION_CONNECTING


def test_a_session_that_ends_with_no_code_is_connecting_at_once(harness):
    harness.connect()
    harness.transport.emit({"event": "session_end", "binding": "c1"})
    assert wait_for(lambda: harness.session.connection() == CONNECTION_CONNECTING)
    assert harness.session.service_entries() == []


@pytest.mark.parametrize("is_frame_first", [True, False])
@pytest.mark.parametrize(
    "params, wait_s",
    [({"retry_after_s": 5}, 5), ({}, CLIENT_BACKOFF_MAX_S)],
)
def test_a_session_refused_mid_session_counts_down_the_transports_wait(
    harness, is_frame_first, params, wait_s
):
    harness.connect()
    if is_frame_first:
        harness.transport.frame(
            "c1", {"type": "refused", "code": "control_unavailable", "params": params}
        )
    harness.transport.emit(
        {
            "event": "session_end",
            "binding": "c1",
            "code": "control_unavailable",
            "params": params,
        }
    )
    assert wait_for(lambda: harness.session.waiting() is not None)
    waiting = harness.session.waiting()
    assert waiting["reason"] == "hub_silent"
    assert wait_s - 2 < waiting["next_round_at"] - time.time() <= wait_s


def test_a_round_end_while_connected_changes_nothing(harness):
    harness.connect()
    harness.transport.emit(
        {"event": "round_end", "binding": "c1", "code": "hub_unreachable"}
    )
    time.sleep(0.1)
    assert harness.session.connection() == CONNECTION_CONNECTED


# --- the person's presses ---


def test_a_refresh_on_a_connected_hub_asks_for_the_whole_state(harness):
    harness.connect()
    assert harness.session.refresh()
    assert harness.transport.next_frame("report")["frame"]["is_refresh"] is True
    assert harness.session.is_refreshing()
    harness.transport.frame("c1", STATE)
    assert wait_for(lambda: not harness.session.is_refreshing())


def test_a_refresh_on_a_waiting_hub_starts_a_round(harness):
    harness.transport.next_command("dial")
    # The session takes the dial's answer first. A refresh before it starts no round.
    assert wait_for(
        lambda: any(line.startswith("dialling the hub at") for line in harness.lines)
    )
    harness.transport.emit(
        {"event": "round_end", "binding": "c1", "code": "hub_unreachable"}
    )
    assert wait_for(lambda: harness.session.waiting() is not None)
    assert harness.session.refresh()
    assert harness.transport.next_command("round")["binding"] == "c1"
    assert harness.session.connection() == CONNECTION_CONNECTING


def test_a_network_change_is_a_round(harness):
    harness.connect()
    harness.session.change_network()
    assert harness.transport.next_command("round")["binding"] == "c1"


def test_a_network_turning_on_gives_its_address_and_a_round(harness):
    harness.connect()
    harness.session.set_overlay_route("100.64.0.1", "netbird")
    overlay = {"address": "tcp://100.64.0.1:8443", "path": "netbird"}
    deadline = time.monotonic() + WAIT_S
    dial = harness.transport.next_command("dial")
    while dial["candidates"][0] != overlay and time.monotonic() < deadline:
        dial = harness.transport.next_command("dial")
    assert dial["candidates"][0] == overlay
    harness.transport.next_command("round")


# --- the transport ending, and the stop ---


def test_a_transport_that_ends_drops_the_session_and_dials_again_once_back(harness):
    harness.connect()
    harness.transport.drop_control()
    assert wait_for(lambda: harness.session.connection() == CONNECTION_CONNECTING)
    assert harness.transport.next_command("dial")["binding"] == "c1"


def test_a_stop_undials(harness):
    harness.connect()
    harness.session.stop()
    assert harness.transport.next_command("undial")["binding"] == "c1"


def test_a_leave_is_told_through_the_transport(harness):
    harness.connect()
    harness.transport.answers["leave"] = lambda line: {}
    assert harness.session.tell_left() == {}
    leave = harness.transport.next_command("leave")
    assert leave["binding"] == "c1"
    assert leave["psk"] == hashlib.sha256(b"tok").hexdigest()
    assert HUB_URL in leave["addresses"]


# --- the streams ---


def test_a_shell_opens_naming_its_machine_its_size_and_its_account(harness):
    harness.connect()
    harness.session.open_shell("d1", 80, 24, "s1", is_shared=True, account="lab")
    peer = harness.transport.next_open()
    assert peer.binding == "c1"
    assert peer.open == {
        "kind": "shell",
        "device_id": "d1",
        "cols": 80,
        "rows": 24,
        "account": "lab",
        "session_id": "s1",
        "is_shared": True,
    }


def test_an_exec_opens_with_its_argv_and_tags_its_outputs_without_a_terminal(
    harness,
):
    harness.connect()
    stream = harness.session.open_exec("d1", ["uptime"], False, 80, 24)
    peer = harness.transport.next_open()
    assert peer.open == {
        "kind": "exec",
        "device_id": "d1",
        "argv": ["uptime"],
        "is_tty": False,
        "cols": 80,
        "rows": 24,
        "account": "",
    }
    peer.accept()
    peer.send_record(RECORD_DATA, b"up")
    assert stream.read(WAIT_S) == b"\x01up"


def test_a_connect_opens_raw_after_its_accept(harness):
    harness.connect()
    stream = harness.session.open_connect({"id": "ssh_server_d1_lab"})
    peer = harness.transport.next_open()
    assert peer.open == {"kind": "connect", "id": "ssh_server_d1_lab"}
    peer.accept()
    peer.send_raw(b"SSH-2.0-x\r\n")
    assert stream.read(WAIT_S) == b"SSH-2.0-x\r\n"


def test_no_stream_opens_while_the_hub_is_not_connected(harness):
    with pytest.raises(GatewayUnreachable):
        harness.session.open_connect({"id": "x"})


# --- the join ---


def pending(config_path) -> dict:
    binding = enrollment._binding(
        {
            "id": "pending_1",
            "name": "box",
            "gateway_url": HUB_URL,
            "gateway_urls": [HUB_URL],
            "hub_key": HUB_KEY,
            "private_key": PRIVATE_KEY,
            "ticket": "tkt",
            "is_pending": True,
        }
    )
    bind(config_path, bindings=[binding])
    return binding


def test_a_pending_join_is_spent_through_the_transport_and_then_dialled(config_path):
    made = Harness(
        pending(config_path),
        answers={"join": lambda line: {"binding_id": "c9", "token": "t9"}},
    )
    try:
        join = made.transport.next_command("join")
        assert join["binding"] == "pending_1"
        assert join["ticket"] == "tkt"
        assert join["hub_key"] == HUB_KEY
        assert join["private_key"] == PRIVATE_KEY
        assert join["role"] == "client" and join["protocol"] == PROTOCOL
        assert join["addresses"] == ["tcp://hub.neutrino.internal:8443", HUB_URL]
        assert join["platform"]["os"]
        dial = made.transport.next_command("dial")
        assert dial["binding"] == "c9"
        assert dial["psk"] == hashlib.sha256(b"t9").hexdigest()
        kept = enrollment.load_config()["bindings"]
        assert [(item["id"], item["token"]) for item in kept] == [("c9", "t9")]
        assert "ticket" not in kept[0]
        assert made.session.local_key == "pending_1"
        assert made.session.label == "c9"
    finally:
        made.close()


def test_a_refused_ticket_waits_for_good(config_path):
    made = Harness(
        pending(config_path), answers={"join": lambda line: {"code": "ticket_spent"}}
    )
    try:
        made.transport.next_command("join")
        assert wait_for(lambda: made.session.waiting() is not None)
        assert made.session.waiting()["reason"] == "join_refused"
        with pytest.raises(queue.Empty):
            made.transport.next_command("join", timeout_s=1.5)
    finally:
        made.close()


def test_a_paused_join_counts_down_and_joins_again(config_path):
    made = Harness(
        pending(config_path),
        answers={
            "join": lambda line: {
                "code": "admission_paused",
                "params": {"retry_after_s": 1},
            }
        },
    )
    try:
        made.transport.next_command("join")
        assert wait_for(lambda: made.session.waiting() is not None)
        assert made.session.waiting()["reason"] == "admission_paused"
        made.transport.next_command("join", timeout_s=4)
    finally:
        made.close()


@pytest.mark.parametrize(
    "params, wait_s", [({"retry_after_s": 5}, 5), ({}, CLIENT_BACKOFF_MAX_S)]
)
def test_a_join_refused_control_unavailable_joins_again_after_its_retry_after_s(
    config_path, params, wait_s
):
    now = [1000.0]
    made = Harness(
        pending(config_path),
        clock=lambda: now[0],
        answers={
            "join": lambda line: {
                "code": "control_unavailable",
                "params": params,
            }
        },
    )
    try:
        made.transport.next_command("join")
        assert wait_for(lambda: made.session.waiting() is not None)
        waiting = made.session.waiting()
        assert waiting["reason"] == "hub_silent"
        assert wait_s - 2 < waiting["next_round_at"] - time.time() <= wait_s
        now[0] += wait_s - 1
        with pytest.raises(queue.Empty):
            made.transport.next_command("join", timeout_s=1.5)
        now[0] += 1
        made.transport.next_command("join", timeout_s=4)
    finally:
        made.close()


def test_a_join_that_reached_no_address_waits_and_tries_again(config_path):
    made = Harness(
        pending(config_path),
        answers={
            "join": lambda line: {
                "code": "hub_unreachable",
                "params": {"detail": "timeout"},
            }
        },
    )
    try:
        made.transport.next_command("join")
        assert wait_for(lambda: made.session.waiting() is not None)
        assert made.session.waiting()["reason"] == "hub_silent"
        made.session.change_network()
        made.transport.next_command("join")
    finally:
        made.close()


def test_a_join_on_another_key_waits_untrusted_a_minute(config_path):
    made = Harness(
        pending(config_path), answers={"join": lambda line: {"code": "hub_untrusted"}}
    )
    try:
        made.transport.next_command("join")
        assert wait_for(lambda: made.session.waiting() is not None)
        waiting = made.session.waiting()
        assert waiting["reason"] == "untrusted"
        assert waiting["next_round_at"] - time.time() > CLIENT_BACKOFF_MAX_S - 5
    finally:
        made.close()


# --- a binding of 0.5 ---


def legacy(config_path) -> dict:
    binding = dict(
        BINDING,
        gateway_url="https://192.168.1.2:8443",
        gateway_urls=["https://192.168.1.2:8443"],
        hub_key="",
        private_key="",
        fingerprint="ff" * 32,
    )
    bind(config_path, bindings=[binding])
    return enrollment._binding(binding)


def test_a_binding_of_05_waits_on_hub_key_missing_and_dials_nothing(config_path):
    made = Harness(legacy(config_path))
    try:
        assert made.session.waiting() == {
            "reason": "join_refused",
            "code": {"code": "hub_key_missing", "params": {}},
            "next_round_at": None,
        }
        assert not made.session.refresh()
        made.session.change_network()
        with pytest.raises(queue.Empty):
            made.transport.next_command(timeout_s=1.5)
        assert made.session.tell_left() == {}
    finally:
        made.close()


# --- the Details page, Configure and the test ---


def two_paths(config_path, **kwargs) -> Harness:
    """A session whose binding holds an address on this network and one past it."""
    binding = dict(BINDING, gateway_url=HUB_URL, gateway_urls=[HUB_URL, DIRECT_URL])
    bind(config_path, bindings=[binding])
    return Harness(binding, **kwargs)


def test_a_session_the_transport_opened_at_4_is_greeted_at_4(harness):
    harness.transport.next_command("dial")
    harness.transport.emit(
        {"event": "session_open", "binding": "c1", "address": HUB_URL, "protocol": 4}
    )

    assert harness.transport.next_frame("hello")["frame"]["protocol"] == 4


def test_the_welcome_names_the_hubs_system_and_starts_the_session(harness):
    harness.connect()

    row = harness.session.details_row()
    assert row["hub_os"] == "linux"
    assert row["connected_at"] is not None
    assert row["last_connected_at"] is None


def test_a_round_gives_each_path_its_best_result(harness):
    harness.connect()
    harness.transport.emit(
        {
            "event": "round_paths",
            "binding": "c1",
            "candidates": [
                {
                    "address": "tcp://hub.neutrino.internal:8443",
                    "path": "lan",
                    "result": "no_answer",
                    "handshake_ms": None,
                },
                {"address": HUB_URL, "path": "lan", "result": "won", "handshake_ms": 3},
            ],
        }
    )

    assert wait_for(lambda: harness.session.path_rows()[0]["result"] == "won")
    assert harness.session.path_rows() == [
        {
            "path": "lan",
            "address": "hub.neutrino.internal:8443",
            "node": "",
            "link": "",
            "ip_version": 4,
            "is_enabled": True,
            "result": "won",
            "handshake_ms": 3,
        }
    ]
    assert harness.session.details_row()["last_round_at"] is not None


def test_the_hubs_name_on_its_netbird_network_is_netbird_and_never_direct(
    config_path,
):
    binding = dict(
        BINDING,
        gateway_url=HUB_URL,
        gateway_urls=[HUB_URL, NETBIRD_NAME_URL],
        overlays=[NETBIRD],
    )
    bind(config_path, bindings=[binding])
    made = Harness(enrollment.bindings()[0])
    try:
        dial = made.connect()
        assert {"address": NETBIRD_NAME_URL, "path": "netbird"} in dial["candidates"]
        assert "direct" not in {row["path"] for row in made.session.path_rows()}

        made.session.set_overlay_route("100.88.92.30", "netbird")

        dial = made.transport.next_command("dial")
        assert {"address": NETBIRD_NAME_URL, "path": "netbird"} in dial["candidates"]
        assert "direct" not in {item["path"] for item in dial["candidates"]}
    finally:
        made.close()


def test_switching_off_netbird_under_a_session_on_the_hubs_name_starts_a_round(
    config_path,
):
    binding = dict(
        BINDING,
        gateway_url=HUB_URL,
        gateway_urls=[HUB_URL, NETBIRD_NAME_URL],
        overlays=[NETBIRD],
    )
    bind(config_path, bindings=[binding])
    made = Harness(enrollment.bindings()[0])
    try:
        made.connect()
        made.session.set_overlay_route("100.88.92.30", "netbird")
        made.transport.next_command("dial")
        made.transport.emit(
            {
                "event": "session_open",
                "binding": "c1",
                "address": NETBIRD_NAME_URL,
                "path": "netbird",
                "handshake_ms": 2,
            }
        )
        made.transport.next_frame("hello")

        assert made.session.configure({"lan": True, "netbird": False}, True) == {}

        dial = made.transport.next_command("dial")
        assert [item["address"] for item in dial["candidates"]] == [
            "tcp://hub.neutrino.internal:8443",
            HUB_URL,
        ]
        assert made.transport.next_command("round")["binding"] == "c1"
    finally:
        made.close()


def test_the_live_sessions_path_switched_off_is_dialled_no_more_and_a_round_starts(
    config_path,
):
    made = two_paths(config_path)
    try:
        made.connect()

        assert made.session.configure({"lan": False, "direct": True}, True) == {}

        dial = made.transport.next_command("dial")
        assert {item["path"] for item in dial["candidates"]} == {"direct"}
        assert made.transport.next_command("round")["binding"] == "c1"
        kept = enrollment.load_config()["bindings"][0]
        assert (kept["paths_off"], kept["is_auto_connect"]) == (["lan"], True)
        rows = {row["path"]: row for row in made.session.path_rows()}
        assert (rows["lan"]["result"], rows["lan"]["is_enabled"]) == (
            "switched_off",
            False,
        )
        assert made.session.is_auto_connect() is True
    finally:
        made.close()


def test_the_details_of_a_connected_hub_ask_the_system_for_no_networks(config_path):
    asked = []

    def networks() -> list:
        asked.append(1)
        return ["192.168.1.0/24"]

    made = two_paths(config_path, local_networks=networks)
    try:
        made.connect()
        asked.clear()

        for _ in range(5):
            rows = {row["path"]: row for row in made.session.details_row()["paths"]}

        assert asked == []
        assert set(rows) == {"lan", "direct"}
        assert rows["direct"]["address"] == "203.0.113.9:8443"
    finally:
        made.close()


def test_a_change_of_this_machines_networks_relabels_its_paths_and_starts_a_round(
    config_path, monkeypatch
):
    monkeypatch.setattr(session_module, "CLIENT_LOCAL_NETWORKS_REFRESH_S", 0)
    networks: list = []
    made = two_paths(config_path, local_networks=lambda: list(networks))
    try:
        dial = made.connect()
        assert {"address": HUB_URL, "path": "direct"} in dial["candidates"]

        networks.append("192.168.1.0/24")

        dial = made.transport.next_command("dial")
        assert {"address": HUB_URL, "path": "lan"} in dial["candidates"]
        assert made.transport.next_command("round")["binding"] == "c1"
        assert "lan" in {row["path"] for row in made.session.path_rows()}
    finally:
        made.close()


def test_an_empty_read_of_the_networks_keeps_the_last_and_a_lost_network_relabels(
    config_path, monkeypatch
):
    monkeypatch.setattr(session_module, "CLIENT_LOCAL_NETWORKS_REFRESH_S", 0)
    reads: list = []
    networks = ["192.168.1.0/24", "127.0.0.0/8"]

    def read() -> list:
        reads.append(1)
        return list(networks)

    made = two_paths(config_path, local_networks=read)
    try:
        dial = made.connect()
        assert {"address": HUB_URL, "path": "lan"} in dial["candidates"]

        networks.clear()
        count = len(reads)
        assert wait_for(lambda: len(reads) > count + 1)
        assert "lan" in {row["path"] for row in made.session.path_rows()}
        with pytest.raises(queue.Empty):
            made.transport.next_command("dial", timeout_s=0.5)

        networks.append("127.0.0.0/8")
        dial = made.transport.next_command("dial")
        assert {"address": HUB_URL, "path": "direct"} in dial["candidates"]

        networks.insert(0, "192.168.1.0/24")
        dial = made.transport.next_command("dial")
        assert {"address": HUB_URL, "path": "lan"} in dial["candidates"]
    finally:
        made.close()


def test_a_save_that_switches_off_a_path_not_in_use_starts_no_round(config_path):
    made = two_paths(config_path)
    try:
        made.connect()

        assert made.session.configure({"lan": True, "direct": False}, True) == {}

        dial = made.transport.next_command("dial")
        assert {item["path"] for item in dial["candidates"]} == {"lan"}
        with pytest.raises(queue.Empty):
            made.transport.next_command("round", timeout_s=1.0)
    finally:
        made.close()


def test_a_save_that_switches_a_path_on_starts_a_round(config_path):
    made = two_paths(config_path)
    try:
        made.connect()
        made.session.configure({"lan": True, "direct": False}, True)
        made.transport.next_command("dial")

        assert made.session.configure({"lan": True, "direct": True}, True) == {}

        dial = made.transport.next_command("dial")
        assert {item["path"] for item in dial["candidates"]} == {"lan", "direct"}
        assert made.transport.next_command("round")["binding"] == "c1"
    finally:
        made.close()


def held_dial(held_index: int) -> tuple:
    """A dial answer that waits for a gate at the dial of one index."""
    gate = threading.Event()
    dials = []

    def answer(line):
        dials.append(line)
        if len(dials) == held_index:
            gate.wait(WAIT_S)
        return {}

    return gate, answer


def test_a_save_before_the_first_dial_is_answered_dials_again(config_path):
    gate, answer = held_dial(1)
    made = two_paths(config_path, answers={"dial": answer})
    try:
        made.transport.next_command("dial")

        made.session.configure({"lan": True, "direct": False}, True)
        gate.set()

        dial = made.transport.next_command("dial")
        assert {item["path"] for item in dial["candidates"]} == {"lan"}
    finally:
        gate.set()
        made.close()


def test_a_save_while_a_dial_waits_for_its_answer_starts_its_round_after_the_dial(
    config_path,
):
    gate, answer = held_dial(2)
    made = two_paths(config_path, answers={"dial": answer})
    try:
        made.connect()
        made.session.configure({"lan": True, "direct": False}, True)
        made.transport.next_command("dial")

        made.session.configure({"lan": True, "direct": True}, True)
        gate.set()

        dial = made.transport.next_command("dial")
        assert {item["path"] for item in dial["candidates"]} == {"lan", "direct"}
        assert made.transport.next_command()["command"] == "round"
    finally:
        gate.set()
        made.close()


def test_a_save_that_leaves_no_path_on_is_path_last(harness):
    assert harness.session.configure({"lan": False}, False) == {
        "code": "path_last",
        "params": {},
    }


def test_a_test_of_a_connected_hub_sends_the_probes_hello_and_keeps_its_result(
    config_path,
):
    made = two_paths(
        config_path,
        answers={"path_test": lambda line: {"result": "closed", "handshake_ms": 4}},
    )
    try:
        made.connect()
        assert made.session.configure({"direct": False}, False) == {}

        assert made.session.start_test(10) is True

        sent = made.transport.next_command("path_test")
        assert sent["hello"] == {
            "type": "hello",
            "protocol": PROTOCOL,
            "role": CLIENT_ROLE,
            "id": "c1",
            "name": "box",
            "software": f"{CLIENT_SOFTWARE_PREFIX}{CLIENT_VERSION}",
            "is_probe": True,
        }
        assert {item["path"] for item in sent["candidates"]} == {"lan"}
        assert (sent["down_bytes"], sent["up_bytes"]) == (5_000_000, 5_000_000)
        assert wait_for(lambda: made.session.details_row()["test"] is not None)
        test = made.session.details_row()["test"]
        assert test["paths"] == [{"path": "lan", "result": "closed", "handshake_ms": 4}]
        assert enrollment.load_config()["bindings"][0]["test"] == test
    finally:
        made.close()


def test_a_test_of_a_hub_of_4_measures_the_live_session(config_path):
    bind(config_path, url=HUB_URL)
    made = Harness(
        dict(BINDING, gateway_url=HUB_URL),
        answers={"path_test": lambda line: {"result": "closed"}},
    )
    try:
        made.connect(welcome=dict(WELCOME, protocol=4))

        made.session.start_test(1)

        sent = made.transport.next_command("path_test")
        assert sent["is_live"] is True
        assert "hello" not in sent
    finally:
        made.close()


def test_a_test_of_a_hub_not_connected_is_reach_only(harness):
    harness.transport.next_command("dial")

    harness.session.start_test(1)

    sent = harness.transport.next_command("path_test")
    assert "hello" not in sent and "is_live" not in sent
    assert wait_for(lambda: harness.session.details_row()["test"] is not None)
    assert harness.session.details_row()["test"]["is_reach_only"] is True


def test_the_transports_byte_counts_are_counted_and_kept(config_path):
    bind(config_path, url=HUB_URL)
    usage = {
        "session_up_bytes": 10,
        "session_down_bytes": 20,
        "streams": [
            {"kind": "shell", "id": "", "path": "lan", "is_panel": False, "up": 5}
        ],
    }
    answers = [usage]
    made = Harness(
        dict(BINDING, gateway_url=HUB_URL),
        answers={
            "usage": lambda line: (
                answers.pop() if answers else dict(usage, streams=[])
            )
        },
    )
    try:
        made.connect()

        assert wait_for(
            lambda: made.session.details_row()["usage_today"]["features"]
            == {"terminals": 5}
        )
        assert wait_for(
            lambda: made.session.details_row()["session_up_bytes"] == 10,
            CLIENT_USAGE_INTERVAL_S + WAIT_S,
        )
        assert wait_for(
            lambda: (enrollment.load_config()["bindings"][0].get("usage") or {}).get(
                "features"
            )
            == {"terminals": 5}
        )
    finally:
        made.close()


def test_the_first_usage_read_is_kept_on_a_machine_just_started(config_path):
    bind(config_path, url=HUB_URL)
    usage = {
        "session_up_bytes": 10,
        "session_down_bytes": 20,
        "streams": [
            {"kind": "shell", "id": "", "path": "lan", "is_panel": False, "up": 5}
        ],
    }
    answers = [usage]
    made = Harness(
        dict(BINDING, gateway_url=HUB_URL),
        answers={
            "usage": lambda line: (
                answers.pop() if answers else dict(usage, streams=[])
            )
        },
        clock=lambda: 5.0,
    )
    try:
        made.connect()

        assert wait_for(
            lambda: (enrollment.load_config()["bindings"][0].get("usage") or {}).get(
                "features"
            )
            == {"terminals": 5}
        )
    finally:
        made.close()
