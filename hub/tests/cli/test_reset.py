"""What `nhub reset` returns to a fresh state, and what it leaves alone.

`reset all` is the one command in the hub that destroys something no backup
inside the box holds — the node credentials, the device tokens and the SSH
keys. What is tested here is that it destroys exactly those and nothing near
them, and that `reset password` touches only the password.
"""

import io
import json
import subprocess

import pytest

from neutrino_hub.cli import password, reset
from neutrino_hub.exceptions import CloudflareApiError
from neutrino_hub.modules.cloudflare.config import CloudflareConfig
from neutrino_hub.cli import stop as stop_module
from neutrino_hub.platforms.linux import LinuxHubPlatform
from neutrino_hub.platforms.windows import WindowsHubPlatform


@pytest.fixture
def box(tmp_path, monkeypatch):
    """A configured box: real files, collected keys, and the examples beside."""
    examples = tmp_path / "examples"
    config = tmp_path / "config"
    for name, body in (
        (
            "web/settings.example.json",
            {"admin_password_hash": "PLACEHOLDER_ARGON2ID_HASH"},
        ),
        ("xray/nodes.example.json", {"nodes": []}),
        (
            "credentials/vault.example.json",
            {"version": 2, "secrets": {}},
        ),
        ("web/identity.example.json", {"id": "PLACEHOLDER", "name": "PLACEHOLDER"}),
    ):
        path = examples / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body))

    (config / "web").mkdir(parents=True)
    (config / "web/settings.json").write_text(
        json.dumps({"admin_password_hash": "real-hash"})
    )
    (config / "xray").mkdir()
    (config / "xray/nodes.json").write_text(json.dumps({"nodes": [{"id": "hk"}]}))
    (config / "devices/aa-bb-cc-dd-ee-ff").mkdir(parents=True)
    (config / "devices/aa-bb-cc-dd-ee-ff/modules.json").write_text("{}")
    (config / "devices/devices.json").write_text("{}")
    (config / "credentials").mkdir(parents=True)
    (config / "credentials/vault.json").write_text(
        json.dumps(
            {
                "version": 2,
                "wrapped_key": {"kdf": "scrypt"},
                "secrets": {"048044bd": {"name": "a key", "kind": "ssh_key"}},
            }
        )
    )
    (config / "web/panel_tls").mkdir()
    (config / "web/panel_tls/authority.pem").write_text("authority")
    (config / "web/identity.json").write_text(
        json.dumps({"id": "a" * 32, "name": "gateway"})
    )
    (config / "cliproxyapi").mkdir(exist_ok=True)
    (config / "cliproxyapi/management_key.sealed").write_text("{}")

    state = config.parent / "state"
    state.mkdir()
    (state / "session.secret").write_text("aa" * 32)
    (state / "vault.key").write_text("bb" * 32)
    (state / "panel_tls_certificate.pem").write_text("leaf")
    (state / "panel_tls_key.pem").write_text("key")
    (state / "xray_node_health.json").write_text("{}")
    (state / "enrollment_tickets.json").write_text("[]")
    (state / "hub_update").mkdir()
    (state / "hub_update/neutrino-hub_0.3.0_amd64.deb").write_bytes(b"deb")
    (state / "hub_update/state.json").write_text("{}")
    (state / "cliproxyapi/auth").mkdir(parents=True)
    (state / "cliproxyapi/auth/claude-somebody.json").write_text("{}")

    logs = config.parent / "log"
    logs.mkdir()
    (logs / "setup.log").write_text("step 1")
    (logs / "panel.log").write_text("started")

    monkeypatch.setattr(reset, "UTILS_CONFIG_DIR", config)
    monkeypatch.setattr(reset, "UTILS_EXAMPLES_DIR", examples)
    monkeypatch.setattr(reset, "UTILS_STATE_ROOT", state)
    monkeypatch.setattr(reset, "UTILS_LOG_ROOT", logs)
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", config)
    monkeypatch.setattr(reset, "stop_everything", lambda: 0)
    monkeypatch.setattr(reset, "stop", lambda names: 0)
    return config


def test_reset_all_returns_every_config_to_its_example(box):
    reset._reset_all()

    assert json.loads((box / "xray/nodes.json").read_text()) == {"nodes": []}


def _stored_tunnel(monkeypatch, *, refusal=None):
    """A stored Cloudflare tunnel; the deletes it receives, in order."""
    deleted: list = []
    config = CloudflareConfig(
        token_sealed={"sealed": 1},
        account_id="acc",
        zone="example.com",
        zone_id="zone",
        subdomain="hub",
        tunnel_id="tun",
        record_id="rec",
    )
    monkeypatch.setattr(reset, "read_cloudflare", lambda: config)
    monkeypatch.setattr(CloudflareConfig, "token", lambda self: "t")

    def tear_down(api, stored):
        if refusal is not None:
            raise refusal
        deleted.append((stored.record_id, stored.tunnel_id))

    monkeypatch.setattr(reset, "tear_down", tear_down)
    return deleted


def test_reset_all_deletes_the_cloudflare_tunnel_before_it_forgets_the_token(
    monkeypatch, box, capsys
):
    deleted = _stored_tunnel(monkeypatch)

    assert reset._reset_all() == 0

    assert deleted == [("rec", "tun")]
    assert "deleted the cloudflare tunnel" in capsys.readouterr().out


def test_a_cloudflare_refusal_is_printed_and_the_reset_goes_on(
    monkeypatch, box, capsys
):
    _stored_tunnel(monkeypatch, refusal=CloudflareApiError("cloudflare_unreachable"))

    assert reset._reset_all() == 0

    assert "cloudflare tunnel not deleted" in capsys.readouterr().out
    assert not (box.parent / "state" / "vault.key").exists()


def test_reset_all_forgets_the_keys_the_box_was_holding(box):
    """A key left behind after a reset is a key the next owner inherits."""
    reset._reset_all()

    vault = json.loads((box / "credentials/vault.json").read_text())
    assert vault["secrets"] == {}
    assert "wrapped_key" not in vault
    assert not (box / "devices/aa-bb-cc-dd-ee-ff").exists()
    assert (box / "devices/devices.json").exists()
    assert not (box / "web/panel_tls").exists()
    assert not (box.parent / "state" / "panel_tls_certificate.pem").exists()
    assert not (box.parent / "state" / "panel_tls_key.pem").exists()
    assert not (box.parent / "state" / "session.secret").exists()
    assert not (box.parent / "state" / "vault.key").exists()


@pytest.mark.feature("proxy")
def test_reset_all_forgets_what_this_box_read_about_its_nodes(box):
    """The readings describe nodes the next owner does not have."""
    reset._reset_all()

    assert not (box.parent / "state" / "xray_node_health.json").exists()


def test_reset_all_closes_every_open_enrolment_ticket(box):
    """A link the last owner made joins nothing on the next owner's hub."""
    reset._reset_all()

    assert not (box.parent / "state" / "enrollment_tickets.json").exists()


def test_reset_all_forgets_the_packages_the_hub_downloaded_for_itself(box):
    """The packages and the record of the last update are this box's own;
    the next owner's hub fetches what it needs."""
    reset._reset_all()

    assert not (box.parent / "state" / "hub_update").exists()


def test_reset_all_takes_each_frp_vendors_file_with_the_state_root(box):
    """frpc.toml holds the account's token."""
    for vendor in ("sakurafrp", "openfrp"):
        directory = box.parent / "state" / vendor
        directory.mkdir()
        (directory / "frpc.toml").write_text('user = "token"\n')

    reset._reset_all()

    assert not (box.parent / "state" / "sakurafrp").exists()
    assert not (box.parent / "state" / "openfrp").exists()


def test_reset_all_clears_what_the_hub_wrote_to_var_log(box):
    """design/general/files.md says a reset clears /var/log of everything the hub
    wrote. The directory stays: the accounts that write into it do."""
    reset._reset_all()

    logs = box.parent / "log"
    assert logs.is_dir()
    assert list(logs.iterdir()) == []


def test_a_link_a_service_account_planted_in_its_folder_leaves_its_target(
    box, tmp_path
):
    """design/security/review.md, "The checklist": a link at a name a
    privileged step removes in an account's folder leaves its target."""
    target = tmp_path / "elsewhere"
    target.mkdir()
    (target / "kept").write_text("kept")
    (target / "kept").chmod(0o640)
    planted = (
        box.parent / "state" / "cliproxyapi" / "auth" / "link",
        box / "transport" / "link",
        box.parent / "log" / "xray" / "link",
    )
    for link in planted:
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target)

    reset._reset_all()

    assert (target / "kept").read_text() == "kept"
    assert (target / "kept").stat().st_mode & 0o777 == 0o640
    assert not any(link.is_symlink() for link in planted)


def test_reset_all_forgets_the_hubs_own_identity(box):
    """The next setup mints a new id; the example is not copied over it."""
    reset._reset_all()

    assert not (box / "web/identity.json").exists()


def test_reset_all_forgets_the_accounts_somebody_signed_the_gateway_in_with(box):
    """A refresh token left behind is the next owner signed in as the last."""
    reset._reset_all()

    assert not (box.parent / "state" / "cliproxyapi").exists()


def test_reset_all_clears_the_password_so_setup_runs_again(box):
    reset._reset_all()

    assert not password.is_password_set()


def test_reset_all_names_setup_as_linux_runs_it(monkeypatch, box, capsys):
    monkeypatch.setattr(reset, "hub_platform", LinuxHubPlatform)

    reset._reset_all()

    assert capsys.readouterr().out.splitlines()[-1] == (
        "the panel password is cleared; run sudo nhub setup"
    )


def test_reset_all_names_setup_as_windows_runs_it(monkeypatch, box, capsys):
    monkeypatch.setattr(reset, "hub_platform", WindowsHubPlatform)

    reset._reset_all()

    last = capsys.readouterr().out.splitlines()[-1]
    assert "sudo" not in last
    assert last == (
        "the panel password is cleared; "
        "run nhub setup   (in an administrator PowerShell)"
    )


def test_reset_password_leaves_every_other_setting_alone(box):
    (box / "web/settings.json").write_text(
        json.dumps(
            {
                "admin_password_hash": "real-hash",
                "listen_port": 9999,
            }
        )
    )

    password.store_password("a-long-enough-password")

    settings = json.loads((box / "web/settings.json").read_text())
    assert settings["listen_port"] == 9999
    assert settings["admin_password_hash"] != "real-hash"
    assert password.is_password_set()


def test_a_box_carrying_only_the_example_has_no_password_yet(box):
    """What makes `nhub setup` a thing that runs once."""
    password.clear_password()

    assert not password.is_password_set()


# --- what is left running afterwards ---


def _controller(monkeypatch, *, is_active=True, refusing=()):
    """A systemd that records what it was asked to stop."""
    asked: list = []

    class Controller:
        def status(self, name):
            return type("Status", (), {"is_installed": True, "is_active": is_active})()

        def control(self, name, action):
            asked.append((name, action))
            if name in refusing:
                raise subprocess.TimeoutExpired(["systemctl", "stop", name], 60)

    monkeypatch.setattr(stop_module, "SystemdServiceController", Controller)
    return asked


def test_a_reset_leaves_nothing_of_the_hub_running(monkeypatch, box):
    """A reset is the box before anybody set it up, and on that box none of
    this is running. The panel used to be restarted instead — left answering
    with no password to let anyone in, on a configuration nobody chose."""
    asked = _controller(monkeypatch)
    monkeypatch.setattr(
        reset, "stop_everything", lambda: stop_module.stop(list(stop_module.STOP_ORDER))
    )

    reset._reset_all()

    assert [name for name, _ in asked] == list(stop_module.STOP_ORDER)
    assert {action for _, action in asked} == {"stop"}


def test_the_panel_goes_first(monkeypatch, box):
    """It is what somebody is holding: stopping it while the proxy under it
    is already gone means a page that hangs rather than one that closes."""
    asked = _controller(monkeypatch)
    monkeypatch.setattr(
        reset, "stop_everything", lambda: stop_module.stop(list(stop_module.STOP_ORDER))
    )

    reset._reset_all()

    assert asked[0][0] == "web"


def test_a_service_that_will_not_stop_is_reported_rather_than_raised(
    monkeypatch, box, capsys
):
    """One unit refusing must not hide what happened to the others, and a
    traceback would say the reset failed when what failed was one stop."""
    asked = _controller(monkeypatch, refusing=("dnsmasq",))
    monkeypatch.setattr(
        reset, "stop_everything", lambda: stop_module.stop(list(stop_module.STOP_ORDER))
    )

    assert reset._reset_all() == 0
    assert [name for name, _ in asked] == list(stop_module.STOP_ORDER)
    assert "did not stop" in capsys.readouterr().err


def test_what_is_already_stopped_is_not_stopped_again(monkeypatch, box):
    asked = _controller(monkeypatch, is_active=False)
    monkeypatch.setattr(
        reset, "stop_everything", lambda: stop_module.stop(list(stop_module.STOP_ORDER))
    )

    reset._reset_all()

    assert asked == []


def test_the_router_unit_stops_before_the_network_is_handed_back(monkeypatch, box):
    """A running router unit applies the old configuration on the next link
    event, taking back what the reset hands back; the panel's dnsmasq restart
    starts it again, so the panel goes with it, and both frpc stop before
    their files go with the state root."""
    order: list = []
    monkeypatch.setattr(
        reset, "stop", lambda names: order.append(("stop", tuple(names))) or 0
    )
    monkeypatch.setattr(
        reset, "_hand_back_network", lambda: order.append(("hand_back",)) or []
    )

    reset._reset_all()

    assert order == [
        (
            "stop",
            ("web", "frps", "sakurafrp", "openfrp", "chmlfrp", "cloudflared", "router"),
        ),
        ("hand_back",),
    ]


def test_reset_all_forgets_the_key_sealed_under_the_data_key_it_clears(box):
    """Left behind, it is a file the next owner's vault cannot open, and the
    AI gateway's management API stays unreachable until somebody finds it."""
    reset._reset_all()

    assert not (box / "cliproxyapi/management_key.sealed").exists()


def test_macos_and_windows_stop_the_service_and_hand_back_nothing(
    monkeypatch, box, hub_service
):
    hub_service.is_running = True
    monkeypatch.setattr(reset, "stop_everything", stop_module.stop_everything)
    monkeypatch.setattr(
        reset, "hand_back", lambda network: pytest.fail("no network to hand back")
    )

    assert reset._reset_all() == 0
    assert not hub_service.is_running


def test_reset_all_forgets_the_services_children(box):
    state = box.parent / "state"
    (state / "services.json").write_text('{"enabled": ["xray"]}')
    (state / "netbird").mkdir()
    (state / "netbird/config.json").write_text("{}")

    reset._reset_all()

    assert not (state / "services.json").exists()
    assert not (state / "netbird").exists()


def test_macos_and_windows_hand_the_firewall_back(monkeypatch, elsewhere):
    monkeypatch.setattr(
        reset, "hand_back_firewall", lambda: ["firewall closed neutrino_hub_agent"]
    )

    assert reset._hand_back_network() == ["firewall closed neutrino_hub_agent"]


def test_linux_takes_firewalld_s_rules_out_before_the_network_is_handed_back(
    monkeypatch,
):
    """Even with no configuration left to read: firewalld's rules are found
    by their marker, not by what the configuration names."""
    order = []
    monkeypatch.setattr(
        reset,
        "hand_back_firewall",
        lambda: order.append("firewalld") or ["firewalld zone public: 0 added"],
    )
    monkeypatch.setattr(
        reset, "hand_back", lambda network: order.append("network") or ["handed"]
    )

    def missing(name):
        raise FileNotFoundError(name)

    monkeypatch.setattr(reset, "read_config", missing)
    assert reset._hand_back_network() == ["firewalld zone public: 0 added"]

    monkeypatch.setattr(reset, "read_config", lambda name: {"mode": "server"})
    order.clear()
    assert reset._hand_back_network() == ["handed", "firewalld zone public: 0 added"]
    assert order == ["firewalld", "network"]


def test_a_firewall_that_will_not_hand_back_is_reported(monkeypatch, elsewhere):
    def refuse():
        raise OSError("powershell exited 1")

    monkeypatch.setattr(reset, "hand_back_firewall", refuse)

    assert reset._hand_back_network() == [
        "firewall not handed back: powershell exited 1"
    ]


def test_reset_network_hands_back_and_keeps_every_config(monkeypatch, box, capsys):
    """Removing the package runs it while the hub's code is still there, so a
    removed hub leaves the machine resolving names."""
    order: list = []
    monkeypatch.setattr(reset, "is_linux", lambda: True)
    monkeypatch.setattr(
        reset, "stop", lambda names: order.append(("stop", tuple(names))) or 0
    )
    monkeypatch.setattr(
        reset,
        "_hand_back_network",
        lambda: order.append(("hand_back",)) or ["name resolution is back"],
    )

    assert reset._reset_network() == 0

    assert order == [("stop", ("web", "router")), ("hand_back",)]
    assert "name resolution is back" in capsys.readouterr().out
    assert json.loads((box / "xray/nodes.json").read_text()) == {
        "nodes": [{"id": "hk"}]
    }
    assert json.loads((box / "web/settings.json").read_text()) == {
        "admin_password_hash": "real-hash"
    }


# --- the question every target asks ---


class Elevated:
    elevation_word = "root"

    def is_elevated(self) -> bool:
        return True

    def elevation_hint(self, command: str) -> str:
        return f"sudo nhub {command}"


def refuse_to_ask(prompt):
    raise AssertionError("asked with no terminal")


@pytest.fixture
def targets(monkeypatch) -> list:
    """Each target's work recorded instead of done, as root."""
    done: list = []
    monkeypatch.setattr(reset, "hub_platform", Elevated)
    monkeypatch.setattr(reset, "_reset_all", lambda: done.append("all") or 0)
    monkeypatch.setattr(reset, "_reset_network", lambda: done.append("network") or 0)
    monkeypatch.setattr(
        reset,
        "_reset_password",
        lambda *, is_stdin: done.append(("password", is_stdin)) or 0,
    )
    return done


@pytest.mark.parametrize("target", ["all", "network", "password"])
def test_every_target_asks_first_and_a_no_resets_nothing(
    target, targets, terminal, monkeypatch
):
    questions: list = []
    monkeypatch.setattr(
        "builtins.input", lambda prompt: questions.append(prompt) or "n"
    )
    monkeypatch.setattr("sys.argv", ["nhub-reset", target])

    assert reset.main() == 1
    assert questions == [f"{reset.RESET_QUESTIONS[target]} [y/N] "]
    assert targets == []


def test_a_yes_at_the_prompt_resets(targets, terminal, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: "yes")
    monkeypatch.setattr("sys.argv", ["nhub-reset", "network"])

    assert reset.main() == 0
    assert targets == ["network"]


def test_yes_on_the_command_line_resets_without_asking(targets, monkeypatch):
    monkeypatch.setattr("builtins.input", refuse_to_ask)
    monkeypatch.setattr("sys.argv", ["nhub-reset", "password", "--stdin", "--yes"])

    assert reset.main() == 0
    assert targets == [("password", True)]


def test_with_no_terminal_it_names_yes_and_resets_nothing(targets, monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("y\n"))
    monkeypatch.setattr("builtins.input", refuse_to_ask)
    monkeypatch.setattr("sys.argv", ["nhub-reset", "all"])

    assert reset.main() == 1
    assert targets == []
    error = capsys.readouterr().err
    assert error.strip().count("\n") == 0
    assert "--yes" in error


def test_the_bare_command_lists_the_targets_and_asks_nothing(targets, monkeypatch):
    monkeypatch.setattr("builtins.input", refuse_to_ask)
    monkeypatch.setattr("sys.argv", ["nhub-reset"])

    assert reset.main() == 2
    assert targets == []
