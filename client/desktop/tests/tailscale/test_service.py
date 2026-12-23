"""The client's tailscaled as root: the service, the node and the prefs."""

import os
import subprocess
import time

import neutrino_client.tailscale.service as service_module
from neutrino_client.tailscale.service import ClientTailscaleRoot, parse_status

STATUS_RUNNING = (
    '{"BackendState": "Running", "TailscaleIPs": ["100.88.21.7"],'
    ' "CurrentTailnet": {"MagicDNSSuffix": "tail1234.ts.net"},'
    ' "Peer": {"k": {"TailscaleIPs": ["100.101.102.103"],'
    ' "DNSName": "hub.tail1234.ts.net.", "Online": true,'
    ' "PrimaryRoutes": ["192.168.10.0/24"]}}}'
)
STATUS_LOGGED_OUT = '{"BackendState": "NeedsLogin", "TailscaleIPs": []}'
KEY = "tskey-auth-kFake11CNTRL-fakefake"  # scan: allow


class FakePlatform:
    def __init__(self, os_name="linux"):
        self.os_name = os_name
        self.switches = []

    def switch_tailscale_service(self, is_on: bool) -> None:
        self.switches.append(is_on)

    def keep_tailscale_networks_local(self, networks: list) -> None:
        self.__dict__.setdefault("kept", []).append(list(networks))

    def tailscale_child_command(self):
        return (["tailscaled", "--socket=pipe"], {"TS_LOGS_DIR": "state"})


class FakeChild:
    """The supervisor of tailscaled as the daemon's child: what it ran."""

    def __init__(self, root_of):
        self.root_of = root_of
        self.is_running = False
        self.applied = []

    def apply(self):
        command = self.root_of().child_command()
        self.applied.append(command)
        self.is_running = command is not None


class FakeCli:
    """``tailscale``'s answers by its first word, and what it was given."""

    def __init__(self, status: str, up_code: int = 0, up_words: str = ""):
        self.status = status
        self.up_code = up_code
        self.up_words = up_words
        self.set_code = 0
        self.ran = []

    def __call__(self, words, timeout_s):
        key_file = next(
            (word.split("file:", 1)[1] for word in words if "auth-key=file:" in word),
            "",
        )
        key = open(key_file).read() if key_file else ""
        self.ran.append((list(words), key))
        if words[0] == "status":
            return subprocess.CompletedProcess(words, 0, self.status, "")
        if words[0] == "up":
            return subprocess.CompletedProcess(words, self.up_code, "", self.up_words)
        if words[0] == "set":
            return subprocess.CompletedProcess(words, self.set_code, "", "no prefs")
        return subprocess.CompletedProcess(words, 0, "", "")


def root_over(tmp_path, cli, os_name="linux"):
    platform = FakePlatform(os_name)
    root = ClientTailscaleRoot(
        platform=platform,
        state_dir=str(tmp_path),
        log=lambda line: None,
        run=cli,
        sleep=lambda seconds: None,
    )
    return root, platform


def request(**changes) -> dict:
    return {
        "tailnet": "tail1234.ts.net",
        "hostname": "laptop",
        "auth_key": "",
        **changes,
    }


def test_a_logged_out_daemon_without_a_key_asks_for_one(tmp_path):
    cli = FakeCli(STATUS_LOGGED_OUT)
    root, platform = root_over(tmp_path, cli)

    assert root.on(request()) == {"code": "overlay_key_needed", "params": {}}
    assert platform.switches == [True]
    assert root.is_in_use


def test_a_key_reaches_up_in_a_file_deleted_after_it(tmp_path):
    cli = FakeCli(STATUS_LOGGED_OUT)
    root, _ = root_over(tmp_path, cli)

    assert root.on(request(auth_key=KEY)) is None

    words, key = cli.ran[-1]
    assert words[0] == "up"
    assert key == KEY
    assert not any(KEY in word for word in words)
    assert not os.path.exists(tmp_path / "tailscale_join_key")
    assert "--netfilter-mode=off" in words
    assert "--accept-dns=false" in words
    assert "--accept-routes=true" in words
    assert "--hostname=laptop" in words


def test_a_node_of_the_same_tailnet_comes_up_without_a_key(tmp_path):
    cli = FakeCli(STATUS_RUNNING)
    root, _ = root_over(tmp_path, cli)

    assert root.on(request(auth_key=KEY)) is None

    words, key = cli.ran[-1]
    assert key == ""
    assert not any("auth-key" in word for word in words)


def test_a_node_of_another_tailnet_is_logged_out_first(tmp_path):
    cli = FakeCli(STATUS_RUNNING)
    root, _ = root_over(tmp_path, cli)

    assert root.on(request(tailnet="tail9999.ts.net")) == {
        "code": "overlay_key_needed",
        "params": {},
    }
    assert [words[0] for words, _ in cli.ran] == ["status", "logout"]


def test_a_spent_key_is_key_refused_without_the_key_in_its_words(tmp_path):
    cli = FakeCli(
        STATUS_LOGGED_OUT, up_code=1, up_words=f"backend error: invalid key {KEY}"
    )
    root, _ = root_over(tmp_path, cli)

    refusal = root.on(request(auth_key=KEY))

    assert refusal["code"] == "overlay_key_refused"
    assert KEY not in refusal["params"]["detail"]


def test_off_brings_it_down_and_stops_the_service(tmp_path):
    cli = FakeCli(STATUS_RUNNING)
    root, platform = root_over(tmp_path, cli)
    root.on(request())

    root.off({})

    assert cli.ran[-1][0] == ["down"]
    assert platform.switches == [True, False]
    assert platform.kept == [[]]
    assert not root.is_in_use


def test_windows_keeps_the_daemon_running_with_nobody_signed_in(tmp_path):
    root, _ = root_over(tmp_path, FakeCli(STATUS_RUNNING), os_name="windows")

    flags = root.up_flags("laptop")

    assert "--unattended" in flags
    assert "--netfilter-mode=off" not in flags


def test_the_status_carries_no_more_than_the_driver_reads():
    assert parse_status(STATUS_RUNNING) == {
        "backend_state": "Running",
        "tailnet": "tail1234.ts.net",
        "address": "100.88.21.7",
        "peers": [
            {
                "address": "100.101.102.103",
                "fqdn": "hub.tail1234.ts.net",
                "is_online": True,
            }
        ],
        "routes": ["192.168.10.0/24"],
    }
    assert parse_status("failed to connect") is None


def test_a_daemon_that_does_not_answer_reads_as_none(tmp_path):
    def down(words, timeout_s):
        return subprocess.CompletedProcess(
            words,
            1,
            "",
            "failed to connect to local tailscaled; it doesn't appear to be running",
        )

    root, _ = root_over(tmp_path, down)

    assert root.status() == {"tailscale": None}


def test_a_node_read_after_no_state_comes_up_without_a_key(tmp_path):
    """A daemon just started answers NoState until it has read its node."""
    cli = FakeCli(STATUS_RUNNING)
    answers = ['{"BackendState": "NoState", "TailscaleIPs": []}', STATUS_RUNNING]

    def starting(words, timeout_s):
        if words[0] == "status" and answers:
            cli.status = answers.pop(0)
        return cli(words, timeout_s)

    root, _ = root_over(tmp_path, starting)

    assert root.on(request()) is None
    assert [words[0] for words, _ in cli.ran] == ["status", "status", "up"]


def test_the_start_wait_counts_the_time_each_status_takes(tmp_path, monkeypatch):
    """A missing Windows pipe holds each status until its timeout."""
    monkeypatch.setattr(service_module, "CLIENT_TAILSCALE_START_WAIT_S", 0.5)
    monkeypatch.setattr(service_module, "CLIENT_TAILSCALE_START_POLL_S", 0.01)
    asked = []

    def slow_down(words, timeout_s):
        asked.append(words)
        time.sleep(0.2)
        return subprocess.CompletedProcess(words, 1, "", "connection refused")

    root, _ = root_over(tmp_path, slow_down)

    assert root.on(request(auth_key=KEY)) == {
        "code": "overlay_daemon_down",
        "params": {},
    }
    assert len(asked) <= 4


def test_up_refuses_the_routes_while_the_switch_is_off(tmp_path):
    cli = FakeCli(STATUS_RUNNING)
    root, _ = root_over(tmp_path, cli)

    assert root.on(request(is_routes_accepted=False)) is None

    words, _key = cli.ran[-1]
    assert "--accept-routes=false" in words


def test_accepting_keeps_the_networks_local_before_the_routes_come(tmp_path):
    cli = FakeCli(STATUS_RUNNING)
    root, platform = root_over(tmp_path, cli)

    assert (
        root.routes(
            {
                "is_routes_accepted": True,
                "local_networks": ["192.168.1.0/24", "not a network"],
            }
        )
        is None
    )

    assert platform.kept == [["192.168.1.0/24"]]
    assert cli.ran[-1][0] == ["set", "--accept-routes=true"]


def test_refusing_lets_every_network_go_after_the_routes_went(tmp_path):
    cli = FakeCli(STATUS_RUNNING)
    root, platform = root_over(tmp_path, cli)

    assert (
        root.routes({"is_routes_accepted": False, "local_networks": ["10.0.0.0/8"]})
        is None
    )

    assert cli.ran[-1][0] == ["set", "--accept-routes=false"]
    assert platform.kept == [[]]


def test_a_set_tailscale_refuses_is_routes_failed(tmp_path):
    cli = FakeCli(STATUS_RUNNING)
    cli.set_code = 1
    root, _ = root_over(tmp_path, cli)

    refusal = root.routes({"is_routes_accepted": False, "local_networks": []})

    assert refusal == {
        "code": "overlay_routes_failed",
        "params": {"detail": "no prefs"},
    }


def root_with_child(tmp_path, cli):
    holder = {}
    child = FakeChild(lambda: holder["root"])
    platform = FakePlatform("windows")
    root = ClientTailscaleRoot(
        platform=platform,
        state_dir=str(tmp_path),
        log=lambda line: None,
        run=cli,
        sleep=lambda seconds: None,
        child=child,
    )
    holder["root"] = root
    return root, platform, child


def test_on_starts_the_child_once_and_no_service(tmp_path):
    root, platform, child = root_with_child(tmp_path, FakeCli(STATUS_RUNNING))

    assert root.on(request()) is None
    assert root.on(request()) is None

    assert child.applied == [
        (["tailscaled", "--socket=pipe"], {"TS_LOGS_DIR": "state"})
    ]
    assert platform.switches == []


def test_off_ends_the_child_and_its_command_is_none(tmp_path):
    root, platform, child = root_with_child(tmp_path, FakeCli(STATUS_RUNNING))
    root.on(request())

    assert root.off({}) is None

    assert child.applied[-1] is None
    assert child.is_running is False
    assert root.child_command() is None
    assert platform.switches == []


def test_restore_runs_the_child_while_in_use(tmp_path):
    root, _, child = root_with_child(tmp_path, FakeCli(STATUS_RUNNING))
    root.restore()
    (tmp_path / "tailscale_in_use").write_text("")
    root.restore()

    assert child.applied == [
        None,
        (["tailscaled", "--socket=pipe"], {"TS_LOGS_DIR": "state"}),
    ]
