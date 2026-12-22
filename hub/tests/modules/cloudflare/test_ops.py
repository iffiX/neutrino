"""Setting the tunnel up and down, running cloudflared, and its states.

The set-up and the tear-down against an account in memory; the applier
against a fake controller, writing the token file root-only and running
cloudflared from the unit template on Linux and from a start line
elsewhere; the status from the settings, the process and the metrics.
"""

import stat

import pytest

from neutrino_hub.exceptions import CloudflareApiError
from neutrino_hub.modules.cloudflare import ops
from neutrino_hub.modules.cloudflare.api import CloudflareApi
from neutrino_hub.modules.cloudflare.config import CloudflareConfig
from neutrino_hub.modules.cloudflare.ops import (
    CloudflareApplier,
    CloudflareStatus,
    checked_subdomain,
    parse_metrics,
    set_up,
    tear_down,
    token_file,
    tunnel_name,
)
from neutrino_hub.system.process_control import ServiceStatus
from tests.conftest import unlock_vault
from tests.modules.cloudflare.fake_cloudflare import CLOUDFLARE_TOKEN, FakeCloudflare

METRICS = """# HELP cloudflared_tunnel_ha_connections Number of active ha connections
cloudflared_tunnel_ha_connections 2
cloudflared_tunnel_server_locations{connection_id="1",edge_location="sjc05"} 1
cloudflared_tunnel_server_locations{connection_id="0",edge_location="lax01"} 0
cloudflared_tunnel_server_locations{connection_id="0",edge_location="ord08"} 1
"""


class FakeController:
    """The process controller, recording each verb on cloudflared."""

    def __init__(self):
        self.calls: list = []
        self.is_running = False
        self.is_on = False
        self.pid = 0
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

    def restart(self, name):
        self.calls.append(("restart", name))
        self.is_running = True

    def stop(self, name):
        self.calls.append(("stop", name))
        self.is_running = False

    def reload(self):
        self.calls.append(("reload",))

    def process_id(self, name):
        return self.pid

    def run_output(self, name, *, line_count):
        return list(self.output)


@pytest.fixture
def box(monkeypatch, tmp_path):
    """A Linux hub with an unlocked vault and cloudflared carried."""
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    systemd = tmp_path / "systemd"
    systemd.mkdir()
    program = tmp_path / "bin" / "cloudflared"
    program.parent.mkdir()
    program.write_text("#!/bin/sh\n")
    monkeypatch.setattr(ops, "UTILS_STATE_ROOT", tmp_path / "state")
    monkeypatch.setattr(ops, "SYSTEM_SYSTEMD_DIR", systemd)
    monkeypatch.setattr(ops, "CLOUDFLARED_BINARY_PATH", program)
    monkeypatch.setattr(ops, "is_linux", lambda: True)
    monkeypatch.setattr(ops, "is_dev_root_set", lambda: False)
    return {"systemd": systemd}


@pytest.fixture
def account():
    return FakeCloudflare()


def _set_up(account, config, subdomain="hub", zone="example.com"):
    api = CloudflareApi(CLOUDFLARE_TOKEN, transport=account)
    stored = []
    set_up(
        api,
        config,
        zones=api.zones(),
        zone=zone,
        subdomain=subdomain,
        hub_name="Home Hub",
        store=lambda each: stored.append(each.to_dict()),
    )
    return stored


def _configured() -> CloudflareConfig:
    config = CloudflareConfig(
        is_enabled=True,
        zone="example.com",
        zone_id="z1",
        subdomain="hub",
        tunnel_id="t1",
        record_id="r1",
    )
    config.set_token(CLOUDFLARE_TOKEN)
    config.set_tunnel_token("tunnel-token-t1")
    return config


# --- the set-up ----------------------------------------------------------------


def test_a_new_hostname_gets_a_tunnel_its_ingress_and_its_record(box, account):
    config = CloudflareConfig()

    stored = _set_up(account, config)

    assert config.is_configured
    assert config.hostname == "hub.example.com"
    assert config.tunnel_name.startswith("neutrino-home-hub-")
    assert config.tunnel_token() == f"tunnel-token-{config.tunnel_id}"
    record = account.records[config.record_id]
    assert record["name"] == "hub.example.com"
    assert account.tunnels[config.tunnel_id]["config"]["ingress"][0] == {
        "hostname": "hub.example.com",
        "service": "tcp://127.0.0.1:18447",
    }
    assert stored[0]["tunnel_id"] and stored[-1]["record_id"]


def test_a_name_the_person_holds_is_never_replaced(box, account):
    account.add_record("hub.example.com", "A", "203.0.113.9")
    config = CloudflareConfig()

    with pytest.raises(CloudflareApiError) as refused:
        _set_up(account, config)

    assert refused.value.code == "cloudflare_hostname_taken"
    assert refused.value.params == {
        "hostname": "hub.example.com",
        "detail": "A 203.0.113.9",
    }
    assert account.tunnels == {}


def test_moving_the_hostname_keeps_the_tunnel_and_deletes_the_old_record(box, account):
    config = CloudflareConfig()
    _set_up(account, config)
    tunnel_id, old_record = config.tunnel_id, config.record_id

    _set_up(account, config, subdomain="home")

    assert config.tunnel_id == tunnel_id
    assert old_record not in account.records
    assert [row["name"] for row in account.records.values()] == ["home.example.com"]


def test_the_hubs_own_record_is_kept_and_a_lost_one_made_again(box, account):
    config = CloudflareConfig()
    _set_up(account, config)
    record_id = config.record_id

    _set_up(account, config)
    assert config.record_id == record_id

    del account.records[record_id]
    _set_up(account, config)
    assert config.record_id in account.records


def test_an_unknown_zone_is_refused(box, account):
    with pytest.raises(CloudflareApiError) as refused:
        _set_up(account, CloudflareConfig(), zone="example.org")

    assert refused.value.code == "cloudflare_zone_unknown"


def test_the_tear_down_deletes_the_record_and_the_tunnel(box, account):
    config = CloudflareConfig()
    _set_up(account, config)

    tear_down(CloudflareApi(CLOUDFLARE_TOKEN, transport=account), config)

    assert account.records == {} and account.tunnels == {}


@pytest.mark.parametrize("typed", ["Hub", "home.lab", "a-1"])
def test_a_subdomain_is_one_or_more_labels(typed):
    assert checked_subdomain(typed) == typed.lower()


@pytest.mark.parametrize("typed", ["", "@", "-a", "a_b", "a..b", "x" * 64])
def test_anything_else_is_refused(typed):
    with pytest.raises(CloudflareApiError) as refused:
        checked_subdomain(typed)

    assert refused.value.code == "cloudflare_subdomain_invalid"


def test_the_tunnel_is_named_after_the_hub():
    assert tunnel_name("Home Hub!").startswith("neutrino-home-hub-")
    assert len(tunnel_name("")) == len("neutrino-hub-0000")


# --- the apply -----------------------------------------------------------------


def test_cloudflared_runs_from_the_unit_with_the_token_written_root_only(box):
    controller = FakeController()

    change = CloudflareApplier(controller=controller).apply(_configured())

    path = token_file()
    assert change == "cloudflared_started"
    assert path.read_text() == "tunnel-token-t1"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert controller.calls[-2:] == [
        ("enable", "cloudflared"),
        ("restart", "cloudflared"),
    ]
    unit = (box["systemd"] / "neutrino_hub_cloudflared.service").read_text()
    assert (
        "ExecStart=/opt/neutrino/hub/bin/cloudflared tunnel --no-autoupdate "
        "--metrics 127.0.0.1:18448 run --token-file "
        "/var/lib/neutrino/hub/cloudflare/tunnel_token"
    ) in unit


def test_a_running_cloudflared_with_the_same_token_is_left_alone(box):
    controller = FakeController()
    applier = CloudflareApplier(controller=controller)
    applier.apply(_configured())

    assert applier.apply(_configured()) == ""
    assert applier.apply(_configured(), is_restarted=True) == "cloudflared_started"


def test_turning_it_off_stops_cloudflared_and_deletes_the_token(box):
    controller = FakeController()
    applier = CloudflareApplier(controller=controller)
    applier.apply(_configured())
    config = _configured()
    config.is_enabled = False

    assert applier.apply(config) == "cloudflared_stopped"
    assert not token_file().exists()
    assert ("disable", "cloudflared") in controller.calls


def test_macos_and_windows_hand_the_start_line_over(box, monkeypatch):
    monkeypatch.setattr(ops, "is_linux", lambda: False)
    controller = FakeController()

    CloudflareApplier(controller=controller).apply(_configured())

    _verb, name, argv = controller.calls[0]
    assert name == "cloudflared"
    assert argv[1:] == [
        "tunnel",
        "--no-autoupdate",
        "--metrics",
        "127.0.0.1:18448",
        "run",
        "--token-file",
        str(token_file()),
    ]


# --- the states ----------------------------------------------------------------


def test_the_metrics_name_each_connections_current_location():
    assert parse_metrics(METRICS) == (2, ["ord08", "sjc05"])
    assert parse_metrics("") == (0, [])


def test_the_states_follow_the_settings_the_process_and_the_metrics(box):
    controller = FakeController()
    metrics = {"text": ""}
    status = CloudflareStatus(controller=controller, metrics=lambda: metrics["text"])
    config = _configured()

    assert status.view(CloudflareConfig())["state"] == "disabled"
    assert status.view(CloudflareConfig(is_enabled=True))["state"] == "not_configured"
    assert status.view(config)["state"] == "connecting"
    controller.output = ["2026-12-22T10:00:00Z ERR Couldn't start tunnel"]
    assert status.view(config) == {
        "state": "failed",
        "last_error": "2026-12-22T10:00:00Z ERR Couldn't start tunnel",
        "connections": [],
    }
    controller.pid = 42
    assert status.view(config)["state"] == "connecting"
    metrics["text"] = METRICS
    assert status.view(config) == {
        "state": "connected",
        "last_error": "",
        "connections": ["ord08", "sjc05"],
    }
    status.note_refusal("token_refused", "Cloudflare API 401: Invalid API Token (1000)")
    assert status.view(config)["state"] == "token_refused"
    status.note_refusal("", "")
    assert status.view(config)["state"] == "connected"
