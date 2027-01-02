"""`nhub run --only-web`: the servers one process runs, and their ports.

The panel is served over HTTP on ``listen_port`` and over HTTPS on
``https_listen_port`` whatever ``is_https_enabled`` says, on macOS each also
on ``[::1]``, a held ``[::1]`` keeping the panel from starting. The HTTPS
listener's TLS context is the one a renewal loads the new certificate into.
"""

import argparse
import asyncio
import json
import subprocess
import threading
from types import SimpleNamespace

import pytest

from neutrino_hub import edition
from neutrino_hub.cli import run
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_TEMPORARY_DIR
from neutrino_hub.modules.transport import ops as transport_ops
from neutrino_hub.system.constants import SYSTEM_RESTART_EXIT_STATUS
from neutrino_hub.web.constants import WEB_DEFAULT_HTTPS_LISTEN_PORT
from neutrino_hub.web.panel_port import read_panel_port

TLS = {"ssl_certfile": "/state/cert.pem", "ssl_keyfile": "/state/key.pem"}


class FakeConfig:
    """A uvicorn configuration that records what it was given."""

    def __init__(self, application, **keywords):
        self.application = application
        self.keywords = keywords
        self.ssl = None

    def bind_socket(self):
        return f"{self.keywords['host']} at {self.keywords['port']}"

    def load(self):
        if self.keywords.get("ssl_certfile"):
            self.ssl = f"context for port {self.keywords['port']}"


class FakeServer:
    def __init__(self, config):
        self.config = config


@pytest.fixture
def served(monkeypatch):
    """Run ``_serve_panel`` with every effect recorded instead of made."""
    recorded = {"servers": [], "watched": [], "steps": []}

    def serve_together(servers, sockets=None, **_):
        recorded["servers"] = servers
        recorded["sockets"] = sockets
        recorded["steps"].append("served")

    def asyncio_run(awaited):
        return awaited

    monkeypatch.setattr(
        run,
        "uvicorn",
        SimpleNamespace(Config=FakeConfig, Server=FakeServer, run=None),
    )
    monkeypatch.setattr(run, "_serve_together", serve_together)
    monkeypatch.setattr(run.asyncio, "run", asyncio_run)
    monkeypatch.setattr(run, "ensure_hub_identity", lambda: None)
    monkeypatch.setattr(run, "resolve_management_key", lambda: "key")
    monkeypatch.setattr(run, "_configured_port", lambda: 80)
    monkeypatch.setattr(run, "_configured_https_port", lambda: 443)
    monkeypatch.setattr(run, "_prepare_transport", lambda: None)
    monkeypatch.setattr(run, "_follow_local_agent", lambda: None)
    monkeypatch.setattr(run, "watch_served_context", recorded["watched"].append)
    monkeypatch.setattr(
        run, "_stop_samplers", lambda: recorded["steps"].append("samplers stopped")
    )
    return recorded


def arguments(port=None) -> argparse.Namespace:
    return argparse.Namespace(host="0.0.0.0", port=port, reload=False)


@pytest.mark.parametrize("port, expected", [(None, 80), (8090, 8090)])
def test_the_panel_writes_the_port_it_listens_on_to_its_file(served, port, expected):
    run._serve_panel(arguments(port))

    assert read_panel_port() == expected


def test_two_panel_servers_each_on_its_own_port(served, monkeypatch):
    monkeypatch.setattr(run, "_panel_certificate", lambda: dict(TLS))

    assert run._serve_panel(arguments()) == 0

    configs = [server.config for server in served["servers"]]
    assert [config.application for config in configs] == [
        run.APPLICATION_PATH,
        run.APPLICATION_PATH,
    ]
    assert [config.keywords["port"] for config in configs] == [80, 443]


def test_off_macos_each_server_binds_its_own_port(served, monkeypatch):
    monkeypatch.setattr(run, "_panel_certificate", lambda: dict(TLS))
    monkeypatch.setattr(run, "hub_platform", _linux)

    run._serve_panel(arguments())

    assert served["sockets"] == [None, None]


def test_on_macos_each_panel_port_also_listens_on_the_ipv6_loopback(
    served, monkeypatch
):
    monkeypatch.setattr(run, "_panel_certificate", lambda: dict(TLS))
    monkeypatch.setattr(run, "hub_platform", _mac)
    monkeypatch.setattr(run, "with_ipv6_loopback", _with_ipv6)
    monkeypatch.setattr(run, "bind_ipv6_loopback", "[::1] at {}".format)

    assert run._serve_panel(arguments()) == 0

    assert served["sockets"] == [
        ["0.0.0.0 at 80", "[::1] at 80"],  # scan: allow
        ["0.0.0.0 at 443", "[::1] at 443"],  # scan: allow
    ]


def test_on_macos_a_held_ipv6_loopback_keeps_the_panel_from_starting(
    served, monkeypatch, capsys
):
    monkeypatch.setattr(run, "_panel_certificate", dict)
    monkeypatch.setattr(run, "hub_platform", _mac)
    monkeypatch.setattr(run, "with_ipv6_loopback", _with_ipv6)
    monkeypatch.setattr(run, "bind_ipv6_loopback", _held)

    assert run._serve_panel(arguments()) == 1

    assert served["steps"] == []
    assert "[::1]" in capsys.readouterr().err


def _linux():
    return SimpleNamespace(has_panel_ipv6_loopback=False)


def _mac():
    return SimpleNamespace(has_panel_ipv6_loopback=True)


def _with_ipv6(host: str) -> list:
    return [host, "::1"]


def _held(port: int):
    raise OSError(48, "Address already in use")


def test_the_samplers_stop_once_the_servers_have(served, monkeypatch):
    monkeypatch.setattr(run, "_panel_certificate", dict)

    run._serve_panel(arguments())

    assert served["steps"] == ["served", "samplers stopped"]


def test_only_the_https_port_speaks_tls(served, monkeypatch):
    monkeypatch.setattr(run, "_panel_certificate", lambda: dict(TLS))

    run._serve_panel(arguments())

    http, https = (server.config.keywords for server in served["servers"])
    assert "ssl_certfile" not in http
    assert https["ssl_certfile"] == TLS["ssl_certfile"]
    assert https["ssl_keyfile"] == TLS["ssl_keyfile"]


def test_the_https_context_is_the_one_a_renewal_reloads(served, monkeypatch):
    monkeypatch.setattr(run, "_panel_certificate", lambda: dict(TLS))

    run._serve_panel(arguments())

    assert served["watched"] == ["context for port 443"]


def test_no_certificate_serves_http_alone(served, monkeypatch):
    monkeypatch.setattr(run, "_panel_certificate", dict)

    run._serve_panel(arguments())

    ports = [server.config.keywords["port"] for server in served["servers"]]
    assert ports == [80]
    assert served["watched"] == []


def test_an_https_port_that_is_the_http_port_is_not_served(served, monkeypatch, capsys):
    monkeypatch.setattr(run, "_panel_certificate", lambda: dict(TLS))
    monkeypatch.setattr(run, "_configured_https_port", lambda: 80)

    run._serve_panel(arguments())

    ports = [server.config.keywords["port"] for server in served["servers"]]
    assert ports == [80]
    assert '"code": "port_already_in_use"' in capsys.readouterr().err


def test_the_command_line_port_moves_the_http_port_alone(served, monkeypatch):
    monkeypatch.setattr(run, "_panel_certificate", lambda: dict(TLS))

    run._serve_panel(arguments(port=8080))

    ports = [server.config.keywords["port"] for server in served["servers"]]
    assert ports == [8080, 443]


def settings_file(tmp_path, monkeypatch, content: dict):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    path = tmp_path / "web" / "settings.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(content), encoding="utf-8")


def test_a_written_https_port_is_read_back(tmp_path, monkeypatch):
    settings_file(tmp_path, monkeypatch, {"https_listen_port": 8444})

    assert run._configured_https_port() == 8444


def test_a_settings_file_without_the_https_port_gets_the_default(tmp_path, monkeypatch):
    settings_file(tmp_path, monkeypatch, {"listen_port": 80})

    assert run._configured_https_port() == WEB_DEFAULT_HTTPS_LISTEN_PORT


class _Controller:
    """The supervised controller, recording what the service asked of it."""

    def __init__(self):
        self.asked: list = []
        self.watcher = None
        self.on_secret = None

    def supervise(self, start_lines, *, watcher=None, on_secret=None):
        self.asked.append(("supervise", sorted(start_lines)))
        self.watcher = watcher
        self.on_secret = on_secret

    def is_active(self, name):
        return name == "tun2socks"

    def shutdown(self):
        self.asked.append(("shutdown",))


@pytest.fixture
def service_roots(monkeypatch, tmp_path):
    for name in ("UTILS_LOG_ROOT", "UTILS_RUNTIME_ROOT", "NETBIRD_HUB_STATE_DIR"):
        monkeypatch.setattr(run, name, tmp_path / name.lower())
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_RUNTIME_ROOT",
        tmp_path / "utils_runtime_root",
    )
    monkeypatch.setattr(run, "CLIPROXYAPI_DIR", tmp_path / "state" / "cliproxyapi")
    monkeypatch.setattr(
        run,
        "CLIPROXYAPI_TEMPORARY_DIR",
        tmp_path / "state" / "cliproxyapi" / "tmp",
    )
    monkeypatch.setattr(run, "reload_firewall", lambda: None)
    _start_hooks(monkeypatch, lambda: None)
    return tmp_path


def _start_hooks(monkeypatch, on_start):
    """Stand one function in for what the edition table runs as the service starts."""
    hooks = edition.hooks

    def replaced(point):
        return (on_start,) if point == "service_start" else hooks(point)

    monkeypatch.setattr(edition, "hooks", replaced)


def test_the_gateway_has_a_temporary_folder_root_alone_writes(
    monkeypatch, service_roots
):
    """A plugin is loaded from a copy there, so nobody else may write in it."""
    ran = []
    monkeypatch.setattr(
        run.os, "execve", lambda program, line, env: ran.append((program, line, env))
    )
    monkeypatch.setattr(run.os, "chdir", lambda folder: None)

    run._exec_cliproxyapi()

    environment = ran[0][2]
    folder = str(CLIPROXYAPI_TEMPORARY_DIR)
    assert [environment[name] for name in ("TMPDIR", "TMP", "TEMP")] == [folder] * 3
    assert environment["PATH"] == run.os.environ["PATH"]
    assert run.CLIPROXYAPI_TEMPORARY_DIR.is_dir()
    child = run.child_start_lines()["cliproxyapi"]
    assert child.env["TMPDIR"] == folder


@pytest.mark.parametrize("system", ["darwin", "win32"])
def test_the_service_serves_the_panel_and_supervises_the_children(
    monkeypatch, service_roots, system
):
    controller = _Controller()
    monkeypatch.setattr(run.sys, "platform", system)
    monkeypatch.setattr(run, "process_controller", lambda: controller)
    monkeypatch.setattr(
        run, "_serve_panel", lambda arguments: controller.asked.append(("panel",)) or 0
    )
    monkeypatch.setattr(
        run, "reload_firewall", lambda: controller.asked.append(("firewall",))
    )
    _start_hooks(monkeypatch, lambda: controller.asked.append(("started",)))

    assert run._supervise(argparse.Namespace()) == 0
    assert controller.asked == [
        ("firewall",),
        ("started",),
        ("supervise", sorted(run.child_start_lines())),
        ("panel",),
        ("shutdown",),
    ]
    assert (service_roots / "utils_runtime_root").is_dir()
    assert (service_roots / "netbird_hub_state_dir").is_dir()


@pytest.mark.feature("proxy")
def test_the_service_hands_every_ended_child_to_the_tun_keeper(
    monkeypatch, service_roots
):
    """The keeper asks the controller whether tun2socks runs, and is told of
    every child that ends."""
    controller = _Controller()
    monkeypatch.setattr(run.sys, "platform", "darwin")
    monkeypatch.setattr(run, "process_controller", lambda: controller)
    monkeypatch.setattr(run, "_serve_panel", lambda arguments: 0)

    run._supervise(argparse.Namespace())

    assert type(controller.watcher).__name__ == "TunRouteKeeper"


@pytest.mark.parametrize("system", ["darwin", "win32"])
def test_the_service_hands_the_transports_secret_to_the_local_channel(
    monkeypatch, service_roots, system
):
    controller = _Controller()
    monkeypatch.setattr(run.sys, "platform", system)
    monkeypatch.setattr(run, "process_controller", lambda: controller)
    monkeypatch.setattr(run, "_serve_panel", lambda arguments: 0)
    monkeypatch.setattr(
        transport_ops, "SECRET_HOLDER", transport_ops.TransportSecretHolder()
    )
    run._supervise(argparse.Namespace())

    controller.on_secret("transport", "ab" * 32, 4242)

    assert transport_ops.transport_secret() == "ab" * 32
    assert transport_ops.transport_process_id() == 4242


def test_a_firewall_anchor_that_does_not_load_leaves_the_service_running(
    monkeypatch, service_roots, capsys
):
    controller = _Controller()
    monkeypatch.setattr(run.sys, "platform", "darwin")
    monkeypatch.setattr(run, "process_controller", lambda: controller)
    monkeypatch.setattr(run, "_serve_panel", lambda arguments: 0)

    def refuse():
        raise subprocess.CalledProcessError(1, ["pfctl"], "", "syntax error")

    monkeypatch.setattr(run, "reload_firewall", refuse)

    assert run._supervise(argparse.Namespace()) == 0
    assert "firewall anchor not loaded" in capsys.readouterr().err
    assert controller.asked[0][0] == "supervise"


def test_the_children_stop_when_the_panel_fails(monkeypatch, service_roots):
    controller = _Controller()
    monkeypatch.setattr(run.sys, "platform", "darwin")
    monkeypatch.setattr(run, "process_controller", lambda: controller)

    def failing(arguments):
        raise OSError("port taken")

    monkeypatch.setattr(run, "_serve_panel", failing)

    with pytest.raises(OSError):
        run._supervise(argparse.Namespace())
    assert controller.asked[-1] == ("shutdown",)


def test_the_ai_gateway_starts_in_its_own_directory():
    line = run.child_start_lines()["cliproxyapi"]

    assert line.argv[1:] == [
        "--config",
        str(run.UTILS_GENERATED_DIR / run.CLIPROXYAPI_GENERATED_NAME),
    ]
    assert line.cwd == str(run.CLIPROXYAPI_DIR)


def test_the_service_runs_the_overlays_and_the_proxy_core_where_the_tree_carries_it():
    assert sorted(run.child_start_lines()) == [
        "cliproxyapi",
        "netbird",
        "tailscale",
        "transport",
        *(["xray"] if edition.has_feature("proxy") else []),
    ]


@pytest.mark.feature("proxy")
def test_a_plain_run_on_linux_starts_the_proxy_core_first():
    assert list(run._run_children()) == ["xray", "cliproxyapi", "transport"]


def test_the_only_forms_are_refused_outside_linux(monkeypatch, capsys):
    monkeypatch.setattr(run.sys, "platform", "darwin")
    monkeypatch.setattr(run.sys, "argv", ["nhub run", "--only-dnsmasq"])

    assert run.main() == 2
    assert "systemd unit" in capsys.readouterr().err


def test_linux_without_only_supervises_as_it_always_did(monkeypatch):
    started = []
    monkeypatch.setattr(run, "_start_child", lambda name: started.append(name))
    monkeypatch.setattr(run, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(run, "_serve_panel", lambda arguments: 0)
    monkeypatch.setattr(
        run, "process_controller", lambda: pytest.fail("no controller on Linux")
    )

    assert run._supervise(argparse.Namespace()) == 0
    assert started == list(run._run_children())
    assert started[-1] == "transport"


@pytest.fixture
def outside_linux(monkeypatch):
    monkeypatch.setattr(run, "is_linux", lambda: False)
    monkeypatch.setattr(run, "_stop_on_terminate", lambda: None)
    monkeypatch.setattr(run.sys, "argv", ["nhub-run"])


@pytest.mark.parametrize("is_linux", [True, False])
def test_a_service_not_set_up_serves_the_wizard_and_exits_with_its_status(
    monkeypatch, is_linux
):
    from neutrino_hub.cli import setup

    stop = threading.Event()
    asked = []
    monkeypatch.setattr(run, "is_linux", lambda: is_linux)
    monkeypatch.setattr(run, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(run, "_stop_on_terminate", lambda: None)
    monkeypatch.setattr(run, "_STOP_ASKED", stop)
    monkeypatch.setattr(run, "_is_set_up", lambda: False)
    monkeypatch.setattr(
        run.sys, "argv", ["nhub-run", "--only-web"] if is_linux else ["nhub-run"]
    )
    monkeypatch.setattr(
        setup, "serve_until_set_up", lambda event: asked.append(event) or 75
    )
    monkeypatch.setattr(
        run, "_serve_panel", lambda arguments: pytest.fail("the panel waits")
    )
    monkeypatch.setattr(
        run, "_supervise", lambda arguments: pytest.fail("the panel waits")
    )

    assert run.main() == SYSTEM_RESTART_EXIT_STATUS
    assert asked == [stop]


def test_a_development_root_outside_linux_waits_for_setup(monkeypatch, outside_linux):
    answers = iter([False, False, False, True])
    stop = threading.Event()
    naps = []
    monkeypatch.setattr(run, "is_dev_root_set", lambda: True)
    monkeypatch.setattr(run, "_STOP_ASKED", stop)
    monkeypatch.setattr(stop, "wait", lambda timeout_s: naps.append(timeout_s))
    monkeypatch.setattr(run, "_is_set_up", lambda: next(answers))
    monkeypatch.setattr(run, "_supervise", lambda arguments: 0)
    assert run.main() == 0
    assert naps == [run.PLATFORM_SETUP_POLL_S, run.PLATFORM_SETUP_POLL_S]


def test_a_stop_while_waiting_for_setup_ends_the_service(monkeypatch, outside_linux):
    stop = threading.Event()
    stop.set()
    monkeypatch.setattr(run, "is_dev_root_set", lambda: True)
    monkeypatch.setattr(run, "_STOP_ASKED", stop)
    monkeypatch.setattr(run, "_is_set_up", lambda: False)
    monkeypatch.setattr(
        run, "_supervise", lambda arguments: pytest.fail("nothing is served")
    )
    assert run.main() == 0


def test_outside_linux_sigterm_is_a_stop(monkeypatch):
    installed = {}
    stop = threading.Event()
    monkeypatch.setattr(run, "_STOP_ASKED", stop)
    monkeypatch.setattr(
        run.signal,
        "signal",
        lambda number, handler: installed.update({number: handler}),
    )

    run._stop_on_terminate()
    installed[run.signal.SIGTERM](run.signal.SIGTERM, None)

    assert stop.is_set()


def test_a_stop_asked_before_the_servers_start_still_stops_them(monkeypatch):
    class Server:
        def __init__(self):
            self.should_exit = False

        async def serve(self, sockets=None):
            while not self.should_exit:
                await asyncio.sleep(0.01)

    class Channel:
        def __init__(self):
            self.stops = 0

        async def run(self):
            while True:
                await asyncio.sleep(0.01)

        def stop(self):
            self.stops += 1

    channel = Channel()
    monkeypatch.setattr(
        "neutrino_hub.web.app.shared_runtime", lambda: SimpleNamespace(channel=channel)
    )
    stop = threading.Event()
    monkeypatch.setattr(run, "_STOP_ASKED", stop)
    run.stop_serving()
    servers = [Server(), Server()]

    asyncio.run(asyncio.wait_for(run._serve_together(servers), timeout=5))

    assert all(server.should_exit for server in servers)
    assert channel.stops == 1


def test_a_development_root_on_linux_not_set_up_exits_and_says_so(monkeypatch, capsys):
    monkeypatch.setattr(run, "is_linux", lambda: True)
    monkeypatch.setattr(run, "is_dev_root_set", lambda: True)
    monkeypatch.setattr(run, "_is_set_up", lambda: False)
    monkeypatch.setattr(run.sys, "argv", ["nhub-run"])
    assert run.main() == 1
    assert "nhub --dev setup" in capsys.readouterr().err


@pytest.fixture
def config_tree(monkeypatch, tmp_path):
    """A config tree with the panel's settings, as setup leaves it mid-way."""
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(run, "UTILS_CONFIG_DIR", tmp_path)
    (tmp_path / "web").mkdir()
    settings = tmp_path / "web" / "settings.json"
    settings.write_text(json.dumps({"admin_password_hash": "PLACEHOLDER"}))
    return settings


def _store_password(settings) -> None:
    settings.write_text(json.dumps({"admin_password_hash": "stored-hash"}))


@pytest.mark.parametrize("system", ["linux", "darwin", "win32"])
def test_settings_without_a_password_are_not_set_up(monkeypatch, config_tree, system):
    monkeypatch.setattr(run.sys, "platform", system)

    assert not run._is_set_up()

    _store_password(config_tree)

    assert run._is_set_up()


def test_the_service_keeps_waiting_until_the_password_is_stored(
    monkeypatch, config_tree, outside_linux
):
    monkeypatch.setattr(run.sys, "platform", "win32")
    monkeypatch.setattr(run, "is_dev_root_set", lambda: True)
    stop = threading.Event()
    waits = []

    def wait(timeout_s):
        waits.append(timeout_s)
        if len(waits) == 3:
            _store_password(config_tree)
        return False

    monkeypatch.setattr(run, "_STOP_ASKED", stop)
    monkeypatch.setattr(stop, "wait", wait)
    monkeypatch.setattr(run, "_supervise", lambda arguments: 0)

    assert run.main() == 0
    assert len(waits) == 3


def test_the_panel_installs_the_local_agent_the_first_run_left_to_it(
    monkeypatch, tmp_path
):
    from neutrino_hub.cli import setup

    mark = tmp_path / "setup_local_agent"
    monkeypatch.setattr("neutrino_hub.web.constants.WEB_SETUP_LOCAL_AGENT_PATH", mark)
    finished = threading.Event()
    monkeypatch.setattr(setup, "finish_local_agent", finished.set)
    monkeypatch.setattr(run, "_follow_local_agent", lambda: None)

    run._finish_first_run()
    assert not finished.wait(0.2)

    mark.touch()
    run._finish_first_run()
    assert finished.wait(5)


def test_the_panel_joins_the_local_agent_again_after_a_restore(monkeypatch, tmp_path):
    from neutrino_hub.cli import setup

    mark = tmp_path / "restore_local_agent"
    monkeypatch.setattr(
        "neutrino_hub.web.constants.WEB_SETUP_LOCAL_AGENT_PATH",
        tmp_path / "setup_local_agent",
    )
    monkeypatch.setattr("neutrino_hub.web.constants.WEB_RESTORE_LOCAL_AGENT_PATH", mark)
    joined = threading.Event()
    monkeypatch.setattr(setup, "rejoin_local_agent", joined.set)
    monkeypatch.setattr(run, "_follow_local_agent", lambda: None)

    run._finish_first_run()
    assert not joined.wait(0.2)

    mark.touch()
    run._finish_first_run()
    assert joined.wait(5)


def no_marks(monkeypatch, tmp_path) -> None:
    """Neither the first run nor a restore left a mark."""
    monkeypatch.setattr(
        "neutrino_hub.web.constants.WEB_SETUP_LOCAL_AGENT_PATH",
        tmp_path / "setup_local_agent",
    )
    monkeypatch.setattr(
        "neutrino_hub.web.constants.WEB_RESTORE_LOCAL_AGENT_PATH",
        tmp_path / "restore_local_agent",
    )


def test_each_start_of_the_panel_brings_the_local_agent_to_its_version(
    monkeypatch, tmp_path
):
    no_marks(monkeypatch, tmp_path)
    monkeypatch.setattr(run, "is_dev_root_set", lambda: False)
    followed = threading.Event()
    monkeypatch.setattr(run, "_follow_local_agent", followed.set)

    run._finish_first_run()

    assert followed.wait(5)


def test_a_mark_or_a_development_root_leaves_the_local_agent_alone(
    monkeypatch, tmp_path
):
    from neutrino_hub.cli import setup

    no_marks(monkeypatch, tmp_path)
    followed = threading.Event()
    monkeypatch.setattr(run, "_follow_local_agent", followed.set)
    monkeypatch.setattr(run, "is_dev_root_set", lambda: True)

    run._finish_first_run()

    mark = tmp_path / "setup_local_agent"
    mark.touch()
    monkeypatch.setattr("neutrino_hub.web.constants.WEB_SETUP_LOCAL_AGENT_PATH", mark)
    monkeypatch.setattr(run, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(setup, "finish_local_agent", lambda: None)
    run._finish_first_run()

    assert not followed.wait(0.2)


class FakeLocalAgent:
    """Answers ``follow`` with what the test gives it."""

    answer: object = ""

    def follow(self):
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


@pytest.fixture
def joined_again(monkeypatch):
    """Every follow the panel's start hands to the join, in order."""
    from neutrino_hub.cli import setup

    handed: list = []
    monkeypatch.setattr(setup, "join_local_agent_again", handed.append)
    return handed


def test_the_follow_hands_the_agent_to_the_join_again(monkeypatch, joined_again):
    from neutrino_hub.modules.hub_update import local_agent

    monkeypatch.setattr(local_agent, "HubLocalAgentInstaller", FakeLocalAgent)
    FakeLocalAgent.answer = ""

    run._follow_local_agent()

    assert len(joined_again) == 1
    assert isinstance(joined_again[0], FakeLocalAgent)


def test_a_follow_that_cannot_start_joins_nothing(monkeypatch, joined_again):
    from neutrino_hub.modules.hub_update import local_agent

    monkeypatch.setattr(local_agent, "HubLocalAgentInstaller", FakeLocalAgent)
    FakeLocalAgent.answer = OSError("systemd-run: not found")

    run._follow_local_agent()

    assert joined_again == []


def test_the_local_agents_install_is_a_line_of_the_panels_log(
    monkeypatch, capsys, joined_again
):
    from neutrino_hub.modules.hub_update import local_agent

    monkeypatch.setattr(local_agent, "HubLocalAgentInstaller", FakeLocalAgent)
    FakeLocalAgent.answer = (
        "agent 0.5.2 goes to 0.6.0: neutrino_hub_local_agent started"
    )

    run._follow_local_agent()

    assert capsys.readouterr().out == (
        "  local agent: agent 0.5.2 goes to 0.6.0: neutrino_hub_local_agent started\n"
    )


def test_a_local_agent_install_that_cannot_start_is_said_and_the_panel_serves(
    monkeypatch, capsys, joined_again
):
    from neutrino_hub.modules.hub_update import local_agent

    monkeypatch.setattr(local_agent, "HubLocalAgentInstaller", FakeLocalAgent)
    FakeLocalAgent.answer = OSError("systemd-run: not found")

    run._follow_local_agent()

    err = capsys.readouterr().err
    assert "error: the local agent stays at its version" in err
    assert "systemd-run: not found" in err
