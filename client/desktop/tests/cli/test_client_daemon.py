"""``nclient client-daemon``: the daemon put together, and its verb.

The platform is a fake over a temporary directory and the core a fake
process, so the whole daemon runs here: its state directory is made for
root alone, what it held is restored and run at start with no client
asking, a join from the holder over the real socket starts the core, a stop
takes the core and the socket down, and a request before a hold is refused.
Each part is there only where the platform has it: the mount where it names
a run directory, the files adapter where it has one, NetBird and EasyTier's
tables where the install carries their programs. The verb is the one the
system runs as root, and the one no person is refused for being root.
"""

import os

import pytest

import neutrino_client.cli.client_daemon as daemon_cli
import neutrino_client.core.easytier_supervisor as supervisor_module
from neutrino_client.cli import entry
from neutrino_client.control.daemon_socket import ask_client_daemon
from neutrino_client.platforms.base import ClientPlatform
from tests.conftest import FakeProcessWatches, discard


class DaemonPlatform(ClientPlatform):
    """Answers where the daemon lives from a temporary directory."""

    def __init__(self, tmp_path):
        self.state = str(tmp_path / "state")
        self.logs = str(tmp_path / "log" / "client")
        self.address = str(tmp_path / "daemon.sock")
        self.bound = []
        self.netbird_switches = []
        self.watches = FakeProcessWatches()

    def easytier_state_dir(self):
        return self.state

    def client_daemon_address(self):
        return self.address

    def easytier_log_dir(self):
        return self.logs

    def bind_child_process(self, process):
        self.bound.append(process)

    def switch_netbird_service(self, is_on):
        self.netbird_switches.append(is_on)

    def daemon_peer(self, connection):
        return {"account": "lab", "pid": os.getpid(), "uid": os.getuid()}

    def watch_process(self, pid):
        return self.watches(pid)


def ask(platform, request):
    """One request over the daemon's real socket."""
    return ask_client_daemon(platform.address, request)


class FakeCore:
    def __init__(self, argv, env):
        self.argv = argv
        self.env = env
        self.status = None
        self.stdout = None
        self.pid = 1

    def poll(self):
        return self.status

    def terminate(self):
        self.status = -15

    def kill(self):
        self.status = -9

    def wait(self, timeout=None):
        return self.status


@pytest.fixture
def cores(monkeypatch):
    started = []

    def start(argv, env):
        core = FakeCore(argv, env)
        started.append(core)
        return core

    monkeypatch.setattr(supervisor_module, "start_core_process", start)
    monkeypatch.setattr(daemon_cli, "bundled_path", lambda binary: "/opt/" + binary)
    return started


def test_the_daemon_makes_its_state_for_root_alone_and_answers(tmp_path, cores):
    platform = DaemonPlatform(tmp_path)

    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    try:
        answer = ask_client_daemon(platform.address, {"verb": "status"})
    finally:
        daemon_cli.stop_daemon(parts, discard)

    assert os.stat(platform.state).st_mode & 0o777 == 0o700
    assert os.path.isfile(os.path.join(platform.logs, "core.log"))
    assert not os.path.exists(os.path.join(platform.state, "core.log"))
    assert answer == {
        "networks": [],
        "console": None,
        "is_running": False,
        "is_netbird_on": False,
    }
    assert platform.netbird_switches == [False]
    assert cores == []
    assert not os.path.exists(platform.address)


def test_a_join_over_the_socket_starts_the_core_and_a_stop_ends_it(tmp_path, cores):
    platform = DaemonPlatform(tmp_path)
    join = {
        "verb": "join",
        "network_name": "home",
        "network_secret": "s3cret",  # scan: allow
        "peer": "tcp://203.0.113.7:11010",
        "hostname": "box",
    }
    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    try:
        before = ask(platform, join)
        held = ask(platform, {"verb": "hold"})
        answer = ask(platform, join)
    finally:
        daemon_cli.stop_daemon(parts, discard)

    assert before == {"code": "client_not_holder", "params": {}}
    assert held == {"holder": "lab", "is_holder": True}
    assert answer["networks"] == ["home"] and answer["is_running"] is True
    (core,) = cores
    assert core.argv[0] == "/opt/easytier-core"
    assert "--config-dir" in core.argv
    assert platform.bound == [core]
    assert core.status == -15


class ChildTailscalePlatform(DaemonPlatform):
    """A platform whose tailscaled runs as the daemon's child."""

    def tailscale_child_command(self):
        return (["/opt/tailscaled", "--socket=pipe"], {"TS_LOGS_DIR": "state"})


def test_tailscale_in_use_runs_tailscaled_as_the_daemons_child(tmp_path, cores):
    platform = ChildTailscalePlatform(tmp_path)
    os.makedirs(platform.state)
    open(os.path.join(platform.state, "tailscale_in_use"), "w").close()

    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    daemon_cli.stop_daemon(parts, discard)

    (child,) = cores
    assert child.argv == ["/opt/tailscaled", "--socket=pipe"]
    assert child.env == {"TS_LOGS_DIR": "state"}
    assert platform.bound == [child]
    assert child.status == -15
    assert os.path.isfile(os.path.join(platform.logs, "tailscaled.log"))


def test_tailscale_not_in_use_starts_no_child(tmp_path, cores):
    platform = ChildTailscalePlatform(tmp_path)

    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    daemon_cli.stop_daemon(parts, discard)

    assert cores == []


def test_what_was_joined_comes_back_at_start_with_no_client(tmp_path, cores):
    platform = DaemonPlatform(tmp_path)
    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    ask(platform, {"verb": "hold"})
    ask(
        platform,
        {
            "verb": "join_console",
            "config_server": "tcp://et-web.console.easytier.net:22020/etk_a",
            "is_secure_mode": True,
        },
    )
    daemon_cli.stop_daemon(parts, discard)

    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    daemon_cli.stop_daemon(parts, discard)

    assert len(cores) == 2
    assert cores[1].argv[-1] == "--secure-mode=true"
    assert cores[1].env["ET_CONFIG_SERVER"] == (
        "tcp://et-web.console.easytier.net:22020/etk_a"
    )


def test_a_client_whose_program_is_not_the_installed_one_is_answered_nothing(
    tmp_path, cores
):
    platform = DaemonPlatform(tmp_path)
    platform.watches.foreign.add(os.getpid())
    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    try:
        held = ask(platform, {"verb": "hold"})
        answer = ask(platform, {"verb": "leave_console"})
        status = ask(platform, {"verb": "status"})
    finally:
        daemon_cli.stop_daemon(parts, discard)

    assert held == {"code": "client_binary_invalid", "params": {}}
    assert answer == {"code": "client_not_holder", "params": {}}
    assert status["networks"] == []


def test_a_platform_that_reads_no_peer_answers_only_the_open_verbs(tmp_path, cores):
    class Unread(DaemonPlatform):
        def daemon_peer(self, connection):
            raise OSError("no credentials on this socket")

    platform = Unread(tmp_path)
    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    try:
        held = ask(platform, {"verb": "hold"})
        answer = ask(platform, {"verb": "netbird_status"})
    finally:
        daemon_cli.stop_daemon(parts, discard)

    assert held == {"holder": "", "is_holder": False}
    assert answer == {"code": "client_not_holder", "params": {}}


def test_the_mount_is_there_only_where_the_platform_names_its_run_directory(
    tmp_path, cores
):
    class Mounting(DaemonPlatform):
        def share_mount_dir(self):
            return str(tmp_path)

    answers = []
    for platform in (DaemonPlatform(tmp_path), Mounting(tmp_path)):
        parts = daemon_cli.start_daemon(platform, platform.state, discard)
        try:
            ask(platform, {"verb": "hold"})
            answers.append(ask(platform, {"verb": "mount", "share": ""}))
        finally:
            daemon_cli.stop_daemon(parts, discard)

    assert answers == [
        {"code": "unsupported_platform", "params": {}},
        {"code": "mount_request_invalid", "params": {"field": "share"}},
    ]


def test_the_files_adapter_is_there_only_where_the_platform_has_one(tmp_path, cores):
    class WithAdapter(DaemonPlatform):
        has_files_adapter = True

        def configure_files_adapter(self):
            pass

    answers = []
    for platform in (DaemonPlatform(tmp_path), WithAdapter(tmp_path)):
        parts = daemon_cli.start_daemon(platform, platform.state, discard)
        try:
            ask(platform, {"verb": "hold"})
            answers.append(ask(platform, {"verb": "files_up", "port": 0}))
            assert (parts["files_adapter"] is not None) is platform.has_files_adapter
        finally:
            daemon_cli.stop_daemon(parts, discard)

    assert answers == [
        {
            "code": "files_adapter_unavailable",
            "params": {"detail": "unsupported_platform"},
        },
        {"code": "files_adapter_unavailable", "params": {"detail": "request_invalid"}},
    ]
    assert os.path.isfile(os.path.join(platform.logs, "tun2socks.log"))
    assert cores == []


def test_netbird_and_easytiers_tables_are_there_only_when_carried(
    tmp_path, cores, monkeypatch
):
    answers = []
    for carried in (True, False):
        monkeypatch.setattr(
            daemon_cli,
            "bundled_path",
            lambda binary: "/opt/" + binary if carried else "",
        )
        platform = DaemonPlatform(tmp_path)
        parts = daemon_cli.start_daemon(platform, platform.state, discard)
        try:
            ask(platform, {"verb": "hold"})
            answers.append(
                (
                    ask(platform, {"verb": "netbird_on", "management_url": ""}),
                    ask(platform, {"verb": "easytier_status", "table": "config"}),
                )
            )
        finally:
            daemon_cli.stop_daemon(parts, discard)

    invalid = {"code": "overlay_request_invalid", "params": {}}
    assert answers == [
        (invalid, invalid),
        (
            {"code": "bundle_missing", "params": {"binary": "netbird"}},
            {"code": "bundle_missing", "params": {"binary": "easytier-cli"}},
        ),
    ]


def test_a_second_daemon_on_a_live_socket_is_refused(tmp_path, cores):
    platform = DaemonPlatform(tmp_path)
    parts = daemon_cli.start_daemon(platform, platform.state, discard)
    try:
        with pytest.raises(OSError):
            daemon_cli.start_daemon(platform, platform.state, discard)
        assert ask_client_daemon(platform.address, {"verb": "status"})
    finally:
        daemon_cli.stop_daemon(parts, discard)


def test_a_platform_with_no_easytier_is_refused(monkeypatch, capsys):
    monkeypatch.setattr(daemon_cli, "detect_platform", lambda: ClientPlatform())

    assert daemon_cli.main() == 1
    assert "no client daemon" in capsys.readouterr().err


def test_the_verb_runs_the_daemon_as_root(monkeypatch):
    seen = []
    monkeypatch.setattr(entry.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(entry.sys, "argv", ["nclient", "client-daemon"])
    monkeypatch.setattr(
        entry.client_daemon,
        "main",
        lambda *, is_service: seen.append(is_service) or 0,
    )

    assert entry.main() == 0
    assert seen == [False]


def test_the_windows_service_passes_its_flag(monkeypatch):
    seen = []
    monkeypatch.setattr(entry.sys, "argv", ["nclient", "client-daemon", "--service"])
    monkeypatch.setattr(
        entry.client_daemon,
        "main",
        lambda *, is_service: seen.append(is_service) or 0,
    )

    assert entry.main() == 0
    assert seen == [True]


def test_the_verb_is_not_in_a_persons_help(monkeypatch, capsys):
    monkeypatch.setattr(entry.sys, "argv", ["nclient", "--help"])

    with pytest.raises(SystemExit):
        entry.main()

    assert "client-daemon" not in capsys.readouterr().out
