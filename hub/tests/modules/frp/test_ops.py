"""Running frpc for a picked tunnel, its states, the tunnel list and the login.

The applier against a fake controller and recorded vendor answers: a
missing file is fetched and written root-only, frpc runs from the unit
template on Linux and from a start line elsewhere, and turning the way in
off or forgetting the account stops it and deletes the file. The monitor
turns frpc's lines and the check from outside into network.md's states.
OpenFrp's login polls every 5 seconds and ends at 5 minutes on a fake
clock, and stores what the person confirmed sealed. ChmlFrp's polls QZhua
Account at the device code's interval, stores the refresh token sealed,
keeps the access token in memory and renews it before its expiry, and a
refused renewal or a 0.7.4 token is signed out.
"""

import base64
import json
import stat
import threading
import urllib.parse

import pytest
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

from neutrino_hub.exceptions import FrpVendorError
from neutrino_hub.modules.frp import ops
from neutrino_hub.modules.frp.config import (
    FrpConfig,
    FrpServerConfig,
    read_frp,
    read_frps,
    write_frp,
    write_frps,
)
from neutrino_hub.modules.frp.constants import (
    FRP_CHMLFRP,
    FRP_CHMLFRP_API,
    FRP_CHMLFRP_DEVICE_URL,
    FRP_CHMLFRP_REVOKE_URL,
    FRP_CHMLFRP_TOKEN_URL,
    FRP_OPENFRP,
    FRP_OPENFRP_LOGIN_POLL_URL,
    FRP_OPENFRP_LOGIN_REQUEST_URL,
    FRP_SAKURAFRP,
    FRP_SAKURAFRP_API,
    FRP_SERVER,
)
from neutrino_hub.modules.frp.nacl_box import box_seal
from neutrino_hub.modules.frp.ops import (
    ChmlFrpLogin,
    FrpApplier,
    FrpMonitor,
    OpenFrpLogin,
    account_tunnels,
    frp_file,
    listed_tunnels,
    tunnel_file_text,
    reseal_authorization,
    stored_refresh_token,
    vendor_api,
)
from neutrino_hub.system.process_control import ServiceStatus
from tests.conftest import FakeClock, unlock_vault
from tests.modules.frp.fake_vendors import (
    CHMLFRP_TOKEN,
    OPENFRP_AUTHORIZATION,
    QZHUA_ACCESS_TOKEN,
    QZHUA_CLIENT_ID,
    QZHUA_DEVICE_CODE,
    QZHUA_REFRESH_TOKEN,
    QZHUA_VERIFICATION_URL,
    SAKURAFRP_KEY,
    FakeVendors,
    answer,
    chmlfrp_answer,
    chmlfrp_sign_in,
    qzhua_error,
    qzhua_tokens,
)

OWN_FINGERPRINT = "a" * 64


class FakeController:
    """The process controller, recording each verb on a frpc."""

    def __init__(self):
        self.calls: list = []
        self.is_running = False
        self.is_on = False
        self.process_ids: list = []
        self.output: list = []

    def status(self, name):
        return ServiceStatus(name, name, True, self.is_running, self.is_on)

    def is_active(self, name):
        return self.is_running

    def is_enabled(self, name):
        return self.is_on

    def set_start_line(self, name, argv, env, cwd):
        self.calls.append(("start_line", name, argv))

    def enable(self, name):
        self.calls.append(("enable", name))
        self.is_on = True

    def disable(self, name):
        self.calls.append(("disable", name))
        self.is_on = False
        self.is_running = False

    def restart(self, name):
        self.calls.append(("restart", name))
        self.is_running = True

    def stop(self, name):
        self.calls.append(("stop", name))
        self.is_running = False

    def reload(self):
        self.calls.append(("reload",))

    def process_id(self, name):
        if self.process_ids:
            return (
                self.process_ids.pop(0)
                if len(self.process_ids) > 1
                else (self.process_ids[0])
            )
        return 0

    def run_output(self, name, *, line_count):
        return list(self.output)


@pytest.fixture
def box(monkeypatch, tmp_path):
    """A Linux hub with an unlocked vault, frpc carried, and both vendors
    signed in with a tunnel picked."""
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    state = tmp_path / "state"
    systemd = tmp_path / "systemd"
    systemd.mkdir()
    frpc = tmp_path / "bin" / "frpc"
    frpc.parent.mkdir()
    frpc.write_text("#!/bin/sh\n")
    monkeypatch.setattr(ops, "UTILS_STATE_ROOT", state)
    monkeypatch.setattr(ops, "SYSTEM_SYSTEMD_DIR", systemd)
    monkeypatch.setattr(ops, "FRP_BINARY_PATH", frpc)
    monkeypatch.setattr(ops, "is_linux", lambda: True)
    monkeypatch.setattr(ops, "is_dev_root_set", lambda: False)
    vendors = FakeVendors()
    monkeypatch.setattr("neutrino_hub.modules.frp.vendor_api.http_call", vendors)
    for vendor, credential, tunnel_id in (
        (FRP_SAKURAFRP, SAKURAFRP_KEY, "114514"),
        (FRP_OPENFRP, OPENFRP_AUTHORIZATION, "120623"),
        (FRP_CHMLFRP, chmlfrp_sign_in(), "73001"),
    ):
        config = FrpConfig(
            vendor=vendor,
            is_enabled=True,
            tunnel_id=tunnel_id,
            node_name="node",
            local_port=8443,
            public_host="frp-a.natfrp.cloud",
            public_port=41234,
        )
        config.set_credential(credential)
        write_frp(config)
    return {"systemd": systemd, "vendors": vendors, "frpc": frpc, "tmp": tmp_path}


def applier(controller, vendor=FRP_SAKURAFRP, **monitor_keywords):
    monitor = FrpMonitor(
        vendor=vendor,
        controller=controller,
        **monitor_keywords,
    )
    return FrpApplier(controller=controller, monitor=monitor), monitor


# --- the apply ----------------------------------------------------------------


def test_a_missing_file_is_fetched_written_root_only_and_frpc_started(box):
    controller = FakeController()
    apply, _ = applier(controller)

    change = apply.apply(read_frp(FRP_SAKURAFRP))

    path = frp_file(FRP_SAKURAFRP)
    assert change == "frp_started"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    text = path.read_text()
    assert "localPort = 18443" in text
    assert 'localIP = "127.0.0.1"' in text
    assert "plugin" not in text and "webServer" not in text
    assert controller.calls[-2:] == [("enable", "sakurafrp"), ("restart", "sakurafrp")]
    unit = (box["systemd"] / "neutrino_hub_sakurafrp.service").read_text()
    assert (
        "ExecStart=/opt/neutrino/hub/bin/frpc -c "
        "/var/lib/neutrino/hub/sakurafrp/frpc.toml"
    ) in unit
    assert "ConditionPathExists=/var/lib/neutrino/hub/sakurafrp/frpc.toml" in unit


def test_the_fetch_finds_the_tunnel_whatever_its_local_port_now(box):
    """A tunnel whose local port is no longer the connection port keeps
    running, so a box restored from config/ fetches it all the same."""
    config = read_frp(FRP_SAKURAFRP)
    config.tunnel_id = "114516"
    write_frp(config)
    box["vendors"].answers[("POST", f"{FRP_SAKURAFRP_API}/tunnel/config")] = answer(
        'serverAddr = "frp-a.natfrp.cloud"\n[[proxies]]\nname = "ssh"\n'
        'type = "tcp"\nremotePort = 41235\n'
    )
    apply, _ = applier(FakeController())

    apply.apply(read_frp(FRP_SAKURAFRP))

    assert "remotePort = 41235" in frp_file(FRP_SAKURAFRP).read_text()


def test_openfrps_file_comes_from_the_tunnels_node(box):
    controller = FakeController()
    apply, _ = applier(controller, FRP_OPENFRP)

    apply.apply(read_frp(FRP_OPENFRP))

    text = frp_file(FRP_OPENFRP).read_text()
    assert 'name = "neutrino"' in text and 'name = "mc"' not in text
    assert "localPort = 18444" in text
    sent = [
        json.loads(body)
        for _, url, _, body in box["vendors"].requests
        if url.endswith("getNodeConf")
    ]
    assert sent == [{"node_id": 41}]


def test_a_running_frpc_with_its_file_is_left_alone_unless_asked(box):
    controller = FakeController()
    apply, _ = applier(controller)
    apply.apply(read_frp(FRP_SAKURAFRP))
    controller.calls.clear()
    asked = len(box["vendors"].requests)

    assert apply.apply(read_frp(FRP_SAKURAFRP)) == ""
    assert apply.apply(read_frp(FRP_SAKURAFRP), is_restarted=True) == "frp_started"
    assert controller.calls == [("restart", "sakurafrp")]
    assert len(box["vendors"].requests) == asked


def test_turning_the_way_in_off_stops_frpc_and_deletes_its_file(box):
    controller = FakeController()
    apply, _ = applier(controller)
    apply.apply(read_frp(FRP_SAKURAFRP))
    config = read_frp(FRP_SAKURAFRP)
    config.is_enabled = False

    change = apply.apply(config)

    assert change == "frp_stopped"
    assert ("stop", "sakurafrp") in controller.calls
    assert ("disable", "sakurafrp") in controller.calls
    assert not frp_file(FRP_SAKURAFRP).exists()


def test_forgetting_the_account_stops_frpc_and_deletes_its_file(box):
    controller = FakeController()
    apply, _ = applier(controller)
    apply.apply(read_frp(FRP_SAKURAFRP))
    config = read_frp(FRP_SAKURAFRP)
    config.forget()

    apply.apply(config)

    assert config.to_dict()["credential"] == {}
    assert (config.tunnel_id, config.public_host, config.is_enabled) == ("", "", True)
    assert not frp_file(FRP_SAKURAFRP).exists()


def test_macos_and_windows_hand_the_start_line_to_the_service(box, monkeypatch):
    monkeypatch.setattr(ops, "is_linux", lambda: False)
    controller = FakeController()
    apply, _ = applier(controller)

    apply.apply(read_frp(FRP_SAKURAFRP))

    assert controller.calls[0] == (
        "start_line",
        "sakurafrp",
        [str(box["frpc"]), "-c", str(frp_file(FRP_SAKURAFRP))],
    )
    assert not (box["systemd"] / "neutrino_hub_sakurafrp.service").exists()


def test_a_config_the_vendor_does_not_return_is_config_failed(box):
    box["vendors"].answers[("POST", f"{FRP_SAKURAFRP_API}/tunnel/config")] = answer(
        {"code": 404, "msg": "隧道不存在"}, status=500
    )
    controller = FakeController()
    apply, monitor = applier(controller)

    assert apply.apply(read_frp(FRP_SAKURAFRP)) == ""

    assert not frp_file(FRP_SAKURAFRP).exists()
    assert monitor.view()["state"] == "config_failed"
    assert monitor.view()["last_error"] == (
        "frp_vendor_unreachable: HTTP 500: 隧道不存在"
    )


def test_a_tunnel_gone_from_the_account_is_config_failed(box):
    config = read_frp(FRP_SAKURAFRP)
    config.tunnel_id = "999"
    write_frp(config)
    apply, monitor = applier(FakeController())

    apply.apply(read_frp(FRP_SAKURAFRP))

    assert monitor.view()["state"] == "config_failed"
    assert monitor.view()["last_error"] == "frp_tunnel_unknown"


# --- the states ---------------------------------------------------------------


def started(box, controller, **monitor_keywords):
    """Apply, then hand the monitor a running frpc."""
    apply, monitor = applier(controller, **monitor_keywords)
    apply.apply(read_frp(FRP_SAKURAFRP))
    return monitor


@pytest.mark.parametrize(
    ("change", "state"),
    [
        (lambda config: setattr(config, "is_enabled", False), "disabled"),
        (lambda config: config.forget(), "not_signed_in"),
        (lambda config: config.clear_tunnel(), "no_tunnel"),
    ],
)
def test_the_states_read_from_the_file_alone(box, change, state):
    config = read_frp(FRP_SAKURAFRP)
    change(config)
    write_frp(config)
    _, monitor = applier(FakeController())

    assert monitor.view()["state"] == state


def test_a_vault_that_cannot_open_the_credential_is_vault_locked(box):
    (box["tmp"] / "state" / "vault.key").unlink()
    _, monitor = applier(FakeController())

    assert monitor.view()["state"] == "vault_locked"


def test_a_way_in_off_reads_no_process(box):
    config = read_frp(FRP_SAKURAFRP)
    config.is_enabled = False
    write_frp(config)
    controller = FakeController()
    asked = []
    controller.process_id = lambda name: asked.append(name) or 0
    _, monitor = applier(controller)

    monitor.tick()

    assert asked == []


def test_a_listener_another_program_holds_is_loopback_port_taken(box):
    _, monitor = applier(FakeController(), is_listener_taken=lambda vendor: True)

    assert monitor.view()["state"] == "loopback_port_taken"


def test_frpc_running_before_its_first_check_is_connecting(box):
    controller = FakeController()
    monitor = started(box, controller)
    controller.process_ids = [41]

    assert monitor.view()["state"] == "connecting"


def test_the_probe_reaching_the_hub_is_connected(box):
    controller = FakeController()
    clock = FakeClock()
    checked = []

    def check(host, port, *, timeout_s):
        checked.append((host, port, timeout_s))
        return True

    monitor = started(box, controller, check=check, clock=clock)
    controller.process_ids = [41]
    monitor.tick()
    clock.now += 4
    monitor.tick()
    clock.now += 1
    monitor.tick()

    assert checked == [("frp-a.natfrp.cloud", 41234, 10.0)]
    assert monitor.view()["state"] == "connected"
    assert monitor.view()["checked_at"]
    clock.now += 59
    monitor.tick()
    clock.now += 1
    monitor.tick()
    assert len(checked) == 2


@pytest.mark.parametrize(
    ("met", "error"),
    [(False, "no answer at frp-a.natfrp.cloud:41234")],
)
def test_a_probe_reaching_nothing_is_port_closed(box, met, error):
    controller = FakeController()
    clock = FakeClock()
    monitor = started(
        box, controller, check=lambda host, port, *, timeout_s: met, clock=clock
    )
    controller.process_ids = [41]
    monitor.tick()
    clock.now += 5
    monitor.tick()

    assert monitor.view() == {
        "state": "port_closed",
        "last_error": error,
        "checked_at": monitor.view()["checked_at"],
    }


def test_a_tunnel_the_node_refused_is_proxy_refused(box):
    controller = FakeController()
    monitor = started(box, controller)
    controller.process_ids = [41]
    line = "[W] [control.go:2] [neutrino] start error: port already used"
    controller.output = ["[I] login to server success", line]

    assert monitor.view() == {
        "state": "proxy_refused",
        "last_error": line,
        "checked_at": "",
    }


@pytest.mark.parametrize(
    ("line", "state"),
    [
        ("[E] login to the server failed: authorization failed", "login_failed"),
        (
            "[E] login to the server failed: dial tcp 1.2.3.4:7001: i/o timeout",
            "unreachable",
        ),
    ],
)
def test_an_ended_frpc_is_judged_by_what_it_wrote(box, line, state):
    controller = FakeController()
    monitor = started(box, controller)
    controller.output = ["[I] start frpc service", line]

    assert monitor.view()["state"] == state
    assert monitor.view()["last_error"] == line


# --- the tunnel list ----------------------------------------------------------


def test_sakurafrps_rows_are_timed_at_the_port_each_config_names(box):
    dialled = []

    def dial(host, port):
        dialled.append((host, port))
        return 23

    api = vendor_api(read_frp(FRP_SAKURAFRP))
    rows = listed_tunnels(api, FRP_SAKURAFRP, agent_port=8443, dial=dial)

    assert [(row.name, latency) for row, latency in rows] == [
        ("neutrino", 23),
        ("hk", 23),
    ]
    assert sorted(dialled) == [
        ("frp-a.natfrp.cloud", 7001),
        ("frp-c.natfrp.cloud", 7001),
    ]


def test_a_node_with_no_address_or_no_connect_in_time_has_no_latency(box):
    api = vendor_api(read_frp(FRP_OPENFRP))

    rows = listed_tunnels(
        api,
        FRP_OPENFRP,
        agent_port=8443,
        dial=lambda host, port: None if host.startswith("jp") else 31,
    )

    assert [(row.name, latency) for row, latency in rows] == [
        ("neutrino", 31),
        ("tokyo", None),
    ]


def test_a_real_connect_is_timed_and_a_closed_port_is_none():
    import socket

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    port = listener.getsockname()[1]
    try:
        assert ops.connect_ms("127.0.0.1", port) >= 1
    finally:
        listener.close()
    assert ops.connect_ms("127.0.0.1", port) is None


def test_chmlfrps_rows_read_each_nodes_config_once_and_are_timed_there(box):
    dialled = []

    def dial(host, port):
        dialled.append((host, port))
        return 17

    api = vendor_api(read_frp(FRP_CHMLFRP))
    rows = listed_tunnels(api, FRP_CHMLFRP, agent_port=8443, dial=dial)

    assert [(row.name, row.region, latency) for row, latency in rows] == [
        ("neutrino", "mainland", 17),
        ("hk", "hk_mo_tw", 17),
        ("london", "abroad", 17),
    ]
    configs = [url for url in box["vendors"].urls() if url.endswith("/tunnel_config")]
    assert len(configs) == 3
    assert sorted(set(dialled)) == [("cq.chmlfrp.example", 7000)]


def test_a_chmlfrp_node_whose_config_does_not_read_has_no_address(box):
    box["vendors"].answers[("GET", f"{FRP_CHMLFRP_API}/tunnel_config")] = (
        chmlfrp_answer(None, code=404, msg="节点不存在")
    )
    api = vendor_api(read_frp(FRP_CHMLFRP))

    rows = account_tunnels(api, FRP_CHMLFRP, agent_port=8443)

    assert {(row.public_host, row.dial_port) for row in rows} == {("", 0)}


def test_a_chmlfrp_tunnels_file_comes_from_its_nodes_ini(box):
    api = vendor_api(read_frp(FRP_CHMLFRP))
    row = account_tunnels(api, FRP_CHMLFRP, agent_port=8443)[0]

    text = tunnel_file_text(api, FRP_CHMLFRP, row)

    assert 'name = "neutrino"' in text and "localPort = 18445" in text
    assert "remotePort = 45678" in text and "45679" not in text
    assert "plugin" not in text


def test_the_chmlfrp_apply_writes_the_file_and_starts_its_unit(box):
    controller = FakeController()
    apply, _ = applier(controller, FRP_CHMLFRP)

    assert apply.apply(read_frp(FRP_CHMLFRP)) == "frp_started"

    assert "localPort = 18445" in frp_file(FRP_CHMLFRP).read_text()
    assert controller.calls[-2:] == [("enable", "chmlfrp"), ("restart", "chmlfrp")]
    unit = (box["systemd"] / "neutrino_hub_chmlfrp.service").read_text()
    assert "/var/lib/neutrino/hub/chmlfrp/frpc.toml" in unit


# --- the own frp server -------------------------------------------------------


def own_server(**fields) -> FrpServerConfig:
    """The own frp server, on and named, its token stored."""
    config = FrpServerConfig(
        is_enabled=True, host="192.168.122.1", server_port=7000, public_port=8100
    )
    for key, value in fields.items():
        setattr(config, key, value)
    config.set_token(fields.pop("token", "lab-token"))
    write_frps(config)
    return read_frps()


def test_the_own_servers_file_is_rendered_root_only_and_frpc_started(box):
    own_server()
    controller = FakeController()
    apply, _ = applier(controller, FRP_SERVER)
    asked = len(box["vendors"].requests)

    assert apply.apply(read_frps()) == "frp_started"

    path = frp_file(FRP_SERVER)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    text = path.read_text()
    assert 'serverAddr = "192.168.122.1"' in text
    assert 'auth.token = "lab-token"' in text
    assert 'name = "neutrino_hub_8100"' in text and "localPort = 18446" in text
    assert controller.calls[-2:] == [("enable", "frps"), ("restart", "frps")]
    assert (
        "/var/lib/neutrino/hub/frps/frpc.toml"
        in (box["systemd"] / "neutrino_hub_frps.service").read_text()
    )
    assert len(box["vendors"].requests) == asked


def test_the_own_server_restarts_only_when_its_file_changes(box):
    own_server()
    controller = FakeController()
    apply, _ = applier(controller, FRP_SERVER)
    apply.apply(read_frps())
    controller.calls.clear()

    assert apply.apply(read_frps()) == ""
    config = read_frps()
    config.set_token("")
    write_frps(config)
    assert apply.apply(read_frps()) == "frp_started"
    assert "auth.token" not in frp_file(FRP_SERVER).read_text()
    assert controller.calls == [("restart", "frps")]


def test_the_own_server_off_or_unnamed_stops_frpc_and_deletes_its_file(box):
    own_server()
    controller = FakeController()
    apply, _ = applier(controller, FRP_SERVER)
    apply.apply(read_frps())

    assert apply.apply(own_server(host="")) == "frp_stopped"
    assert not frp_file(FRP_SERVER).exists()


@pytest.mark.parametrize(
    ("fields", "state"),
    [
        ({"is_enabled": False}, "disabled"),
        ({"host": ""}, "not_configured"),
    ],
)
def test_the_own_servers_states_read_from_its_file(box, fields, state):
    own_server(**fields)
    _, monitor = applier(FakeController(), FRP_SERVER)

    assert monitor.view()["state"] == state


def test_the_own_servers_token_the_vault_cannot_open_is_vault_locked(box):
    own_server()
    (box["tmp"] / "state" / "vault.key").unlink()
    controller = FakeController()
    apply, monitor = applier(controller, FRP_SERVER)

    assert apply.apply(read_frps()) == ""
    assert monitor.view()["state"] == "vault_locked"
    assert not frp_file(FRP_SERVER).exists()


def test_the_own_server_refusing_the_token_is_login_failed(box):
    own_server()
    controller = FakeController()
    apply, monitor = applier(controller, FRP_SERVER)
    apply.apply(read_frps())
    line = (
        "[E] login to the server failed: token in login doesn't match token "
        "from configuration. With loginFailExit enabled, no additional retries "
        "will be attempted"
    )
    controller.output = ["[I] try to connect to server...", line]

    assert monitor.view() == {
        "state": "login_failed",
        "last_error": line,
        "checked_at": "",
    }


def test_the_own_server_refusing_the_port_is_proxy_refused(box):
    own_server()
    controller = FakeController()
    apply, monitor = applier(controller, FRP_SERVER)
    apply.apply(read_frps())
    controller.process_ids = [77]
    line = "[W] [neutrino_hub_9100] start error: port not allowed"
    controller.output = ["[I] login to server success", line]

    assert monitor.view()["state"] == "proxy_refused"
    assert monitor.view()["last_error"] == line


def test_the_own_server_is_checked_at_its_host_and_public_port(box):
    own_server()
    controller = FakeController()
    clock = FakeClock()
    checked = []

    def check(host, port, *, timeout_s):
        checked.append((host, port))
        return True

    apply, monitor = applier(controller, FRP_SERVER, check=check, clock=clock)
    apply.apply(read_frps())
    controller.process_ids = [77]
    monitor.tick()
    clock.now += 5
    monitor.tick()

    assert checked == [("192.168.122.1", 8100)]
    assert monitor.view()["state"] == "connected"


# --- OpenFrp's Authorization and its login ------------------------------------


def test_a_rotated_authorization_is_resealed_in_place_of_the_stored_one(box):
    api = vendor_api(read_frp(FRP_OPENFRP))
    box["vendors"].answers[("POST", "https://api.openfrp.net/frp/api/getNodeList")] = (
        answer(
            {"data": {"list": []}, "flag": True, "msg": "OK"},
            headers={"authorization": "OPENFRPsecond"},
        )
    )

    api.node_list()

    stored = read_frp(FRP_OPENFRP)
    assert stored.credential() == "OPENFRPsecond"
    assert "OPENFRPsecond" not in json.dumps(stored.to_dict())


def test_a_rotation_after_a_logout_stores_nothing(box):
    config = read_frp(FRP_OPENFRP)
    config.forget()
    write_frp(config)

    reseal_authorization("OPENFRPsecond")

    assert read_frp(FRP_OPENFRP).is_signed_in is False


class LoginClock:
    """A fake clock the login's wait moves, five seconds at a time."""

    def __init__(self):
        self.now = 0.0
        self.waits: list = []

    def __call__(self) -> float:
        return self.now

    def wait(self, seconds: float) -> bool:
        self.waits.append(seconds)
        self.now += seconds
        return False


def login_with(box, clock, **keywords):
    signed_in = []
    keywords.setdefault("spawn", lambda target, args: target(*args))
    login = OpenFrpLogin(
        on_signed_in=lambda: signed_in.append(True),
        clock=clock,
        wait=clock.wait,
        **keywords,
    )
    return login, signed_in


def test_the_login_is_polled_every_5_s_and_ends_at_5_minutes(box):
    clock = LoginClock()
    login, signed_in = login_with(box, clock)

    login.start()

    polls = [url for url in box["vendors"].urls() if url == FRP_OPENFRP_LOGIN_POLL_URL]
    assert set(clock.waits) == {5.0}
    assert len(polls) == 60
    assert clock.now == 300.0
    assert login.view() == {"state": "timed_out", "authorization_url": ""}
    assert signed_in == []


def test_a_confirmed_login_is_opened_and_stored_sealed(box):
    clock = LoginClock()
    server = X25519PrivateKey.generate()
    asked = {}

    def request_login(method, url, headers, body):
        asked["public_key"] = json.loads(body)["public_key"]
        return answer(
            {
                "code": 200,
                "data": {
                    "authorization_url": "https://x/confirm",
                    "request_uuid": "u1",
                },
            }
        )

    def poll(method, url, headers, body):
        if clock.now < 15:
            return answer(b"", status=204)
        hub_key = base64.urlsafe_b64decode(asked["public_key"])
        sealed = box_seal(
            b"OPENFRPconfirmed",
            bytes(24),
            peer_public=hub_key,
            own_private=server.private_bytes_raw(),
        )
        return answer(
            {
                "code": 200,
                "data": {"authorization_data": base64.b64encode(sealed).decode()},
            },
            headers={
                "x-request-public-key": base64.urlsafe_b64encode(
                    server.public_key().public_bytes_raw()
                ).decode()
            },
        )

    vendors = box["vendors"]
    vendors.answers[("POST", FRP_OPENFRP_LOGIN_REQUEST_URL)] = request_login
    vendors.answers[("GET", FRP_OPENFRP_LOGIN_POLL_URL)] = poll
    config = read_frp(FRP_OPENFRP)
    config.forget()
    write_frp(config)
    seen = []

    def spawn(target, args):
        seen.append(login.view())
        target(*args)

    login, signed_in = login_with(box, clock, spawn=spawn)
    login.is_expired = True

    login.start()

    assert seen == [{"state": "waiting", "authorization_url": "https://x/confirm"}]
    assert read_frp(FRP_OPENFRP).credential() == "OPENFRPconfirmed"
    assert login.view() == {"state": "idle", "authorization_url": ""}
    assert login.is_expired is False
    assert signed_in == [True]
    assert clock.now == 15.0


def test_an_answer_that_does_not_open_fails_the_login(box):
    clock = LoginClock()
    box["vendors"].answers[("GET", FRP_OPENFRP_LOGIN_POLL_URL)] = answer(
        {
            "code": 200,
            "data": {"authorization_data": base64.b64encode(bytes(60)).decode()},
        },
        headers={"x-request-public-key": base64.b64encode(bytes(32)).decode()},
    )
    login, signed_in = login_with(box, clock)

    login.start()

    assert login.view()["state"] == "failed"
    assert read_frp(FRP_OPENFRP).credential() == OPENFRP_AUTHORIZATION
    assert signed_in == []


def test_a_login_ended_while_waiting_stores_nothing(box):
    clock = LoginClock()
    login, _ = login_with(box, clock)
    login.end()

    assert login.view() == {"state": "idle", "authorization_url": ""}


# --- ChmlFrp's sign-in ---------------------------------------------------------


def chmlfrp_login_with(clock, **keywords):
    signed_in = []
    keywords.setdefault("spawn", lambda target, args: target(*args))
    login = ChmlFrpLogin(
        on_signed_in=lambda: signed_in.append(True),
        clock=clock,
        wait=clock.wait,
        **keywords,
    )
    return login, signed_in


def token_forms(vendors) -> list:
    """The form of every request to QZhua Account's token endpoint."""
    return [
        dict(urllib.parse.parse_qsl(body.decode()))
        for _, url, _, body in vendors.requests
        if url == FRP_CHMLFRP_TOKEN_URL
    ]


def test_a_confirmed_device_login_stores_the_refresh_token_sealed(box):
    clock = LoginClock()
    vendors = box["vendors"]
    vendors.answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = [
        qzhua_error("authorization_pending"),
        qzhua_error("authorization_pending"),
        qzhua_tokens(),
    ]
    config = read_frp(FRP_CHMLFRP)
    config.forget()
    write_frp(config)
    seen = []

    def spawn(target, args):
        seen.append(login.view())
        target(*args)

    login, signed_in = chmlfrp_login_with(clock, spawn=spawn)
    login.is_expired = True

    login.start()

    assert seen == [{"state": "waiting", "authorization_url": QZHUA_VERIFICATION_URL}]
    stored = read_frp(FRP_CHMLFRP)
    assert stored_refresh_token(stored) == QZHUA_REFRESH_TOKEN
    assert QZHUA_REFRESH_TOKEN not in json.dumps(stored.to_dict())
    assert login.view() == {"state": "idle", "authorization_url": ""}
    assert login.is_expired is False
    assert signed_in == [True]
    assert clock.waits == [5.0, 5.0, 5.0]
    assert [form["device_code"] for form in token_forms(vendors)] == [
        QZHUA_DEVICE_CODE
    ] * 3
    assert login.access_token() == QZHUA_ACCESS_TOKEN
    assert len(token_forms(vendors)) == 3


def test_a_slow_down_adds_5_s_and_the_wait_ends_past_5_minutes(box):
    clock = LoginClock()
    box["vendors"].answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = [
        qzhua_error("slow_down"),
        qzhua_error("authorization_pending"),
    ]
    login, signed_in = chmlfrp_login_with(clock)

    login.start()

    assert clock.waits[:3] == [5.0, 10.0, 10.0]
    assert clock.now == 305.0
    assert login.view() == {"state": "timed_out", "authorization_url": ""}
    assert signed_in == []


def test_the_wait_ends_at_the_device_codes_lifetime_when_shorter(box):
    clock = LoginClock()
    box["vendors"].answers[("POST", FRP_CHMLFRP_DEVICE_URL)] = answer(
        {
            "device_code": QZHUA_DEVICE_CODE,
            "verification_uri_complete": QZHUA_VERIFICATION_URL,
            "expires_in": 60,
            "interval": 10,
        }
    )
    box["vendors"].answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = qzhua_error(
        "authorization_pending"
    )
    login, _ = chmlfrp_login_with(clock)

    login.start()

    assert (clock.now, set(clock.waits)) == (60.0, {10.0})
    assert login.view()["state"] == "timed_out"


@pytest.mark.parametrize(
    ("error", "state"),
    [("access_denied", "failed"), ("expired_token", "timed_out")],
)
def test_a_denied_or_expired_device_code_ends_the_login(box, error, state):
    clock = LoginClock()
    box["vendors"].answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = qzhua_error(error)
    login, signed_in = chmlfrp_login_with(clock)

    login.start()

    assert login.view()["state"] == state
    assert stored_refresh_token(read_frp(FRP_CHMLFRP)) == QZHUA_REFRESH_TOKEN
    assert signed_in == []
    assert clock.now == 5.0


def test_a_device_code_refused_fails_the_login(box):
    box["vendors"].answers[("POST", FRP_CHMLFRP_DEVICE_URL)] = qzhua_error(
        "invalid_scope"
    )
    login, _ = chmlfrp_login_with(LoginClock())

    with pytest.raises(FrpVendorError) as raised:
        login.start()

    assert raised.value.params["detail"] == "HTTP 400: invalid_scope"
    assert login.view()["state"] == "failed"


def test_the_access_token_is_renewed_before_it_expires(box):
    clock = LoginClock()
    vendors = box["vendors"]
    vendors.answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = [
        qzhua_tokens("QzhuaAccessToken.one", "", expires_in=300),
        qzhua_tokens("QzhuaAccessToken.two", "", expires_in=300),
    ]
    login, _ = chmlfrp_login_with(clock)

    first = login.access_token()
    clock.now = 239.0
    kept = login.access_token()
    clock.now = 240.0
    renewed = login.access_token()

    assert (first, kept, renewed) == (
        "QzhuaAccessToken.one",
        "QzhuaAccessToken.one",
        "QzhuaAccessToken.two",
    )
    assert [form["grant_type"] for form in token_forms(vendors)] == [
        "refresh_token",
        "refresh_token",
    ]
    assert token_forms(vendors)[0]["refresh_token"] == QZHUA_REFRESH_TOKEN
    assert stored_refresh_token(read_frp(FRP_CHMLFRP)) == QZHUA_REFRESH_TOKEN


def test_a_rotated_refresh_token_is_sealed_in_place_of_the_stored_one(box):
    box["vendors"].answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = qzhua_tokens(
        QZHUA_ACCESS_TOKEN, "QzhuaRefreshToken.second"
    )
    login, _ = chmlfrp_login_with(LoginClock())

    login.access_token()

    stored = read_frp(FRP_CHMLFRP)
    assert stored_refresh_token(stored) == "QzhuaRefreshToken.second"
    assert stored.tunnel_id == "73001"
    assert "QzhuaRefreshToken.second" not in json.dumps(stored.to_dict())


def test_a_refused_renewal_is_signed_out_and_frpc_keeps_its_file(box):
    controller = FakeController()
    apply, _ = applier(controller, FRP_CHMLFRP)
    login, _ = chmlfrp_login_with(LoginClock())
    apply.apply(read_frp(FRP_CHMLFRP))
    box["vendors"].answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = qzhua_error(
        "invalid_grant"
    )

    with pytest.raises(FrpVendorError) as raised:
        login.access_token(True)

    assert raised.value.code == "frp_not_signed_in"
    assert login.is_expired is True
    assert login.is_login_expired() is True
    assert frp_file(FRP_CHMLFRP).is_file()
    assert read_frp(FRP_CHMLFRP).tunnel_id == "73001"


def test_a_0_7_4_token_is_signed_out_and_never_sent(box):
    """A 0.7.4 hub sealed ChmlFrp's account token as the credential."""
    config = read_frp(FRP_CHMLFRP)
    config.set_credential(CHMLFRP_TOKEN)
    write_frp(config)
    login, _ = chmlfrp_login_with(LoginClock())

    assert login.is_login_expired() is True
    with pytest.raises(FrpVendorError) as raised:
        login.access_token()

    assert raised.value.code == "frp_not_signed_in"
    assert box["vendors"].requests == []
    stored = read_frp(FRP_CHMLFRP)
    assert (stored.is_enabled, stored.tunnel_id) == (True, "73001")


def test_the_view_of_a_sign_in_or_of_none_is_not_expired(box):
    login, _ = chmlfrp_login_with(LoginClock())

    assert login.is_login_expired() is False
    config = read_frp(FRP_CHMLFRP)
    config.forget()
    write_frp(config)
    assert login.is_login_expired() is False


def test_the_logout_revokes_the_refresh_token_and_forgets_the_access_token(box):
    vendors = box["vendors"]
    login, _ = chmlfrp_login_with(LoginClock())
    login.access_token()
    login.is_expired = True

    login.log_out()

    revoked = [
        dict(urllib.parse.parse_qsl(body.decode()))
        for _, url, _, body in vendors.requests
        if url == FRP_CHMLFRP_REVOKE_URL
    ]
    assert revoked == [
        {
            "token": QZHUA_REFRESH_TOKEN,
            "token_type_hint": "refresh_token",
            "client_id": QZHUA_CLIENT_ID,
        }
    ]
    assert login.is_expired is False
    asked = len(vendors.requests)
    login.access_token()
    assert len(vendors.requests) == asked + 1


def test_a_revocation_that_fails_does_not_stop_the_logout(box):
    box["vendors"].answers.pop(("POST", FRP_CHMLFRP_REVOKE_URL))
    login, _ = chmlfrp_login_with(LoginClock())

    login.log_out()

    assert login.view()["state"] == "idle"


def test_the_chmlfrp_apply_without_a_login_signs_in_from_the_file(box):
    """nhub apply builds no panel runtime, and a fetch makes its own login."""
    apply = FrpApplier(
        controller=FakeController(),
        monitor=FrpMonitor(vendor=FRP_CHMLFRP, controller=FakeController()),
    )

    assert apply.apply(read_frp(FRP_CHMLFRP)) == "frp_started"

    bearers = {
        headers["Authorization"]
        for _, url, headers, _ in box["vendors"].requests
        if url.startswith(FRP_CHMLFRP_API)
    }
    assert bearers == {f"Bearer {QZHUA_ACCESS_TOKEN}"}
    assert len(token_forms(box["vendors"])) == 1


def test_a_second_start_runs_no_second_monitor():
    """The panel builds its application once for each port it serves, and
    each build started the monitor again: every check went out twice."""
    name = f"{FRP_OPENFRP}_monitor"
    before = [thread.name for thread in threading.enumerate()].count(name)
    monitor = FrpMonitor(vendor=FRP_OPENFRP, controller=object())
    monitor.start()
    monitor.start()
    try:
        after = [thread.name for thread in threading.enumerate()].count(name)
        assert after - before == 1
    finally:
        monitor.stop()
