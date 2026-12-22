"""The Linux platform: peercred identity, the pkexec helper, /proc/mounts.

A mount is the one privileged step and rides the root helper under
``pkexec`` with the credentials file on its argument vector and the
password nowhere; a declined authorization is typed; attachment is read
from the kernel's mount table. The clipboard is read with the session's
own tool, else through GTK.
"""

import collections
import json
import os
import pwd
import struct
import subprocess

import pytest

import neutrino_client.platforms.linux as linux_module
from neutrino_client.constants import (
    CLIENT_CLIPBOARD_TIMEOUT_S,
    CLIENT_MOUNT_HELPER_PATH,
)
from neutrino_client.exceptions import (
    ControlSocketUnavailableError,
    ShareAttachError,
)
from neutrino_client.platforms.linux import LinuxPlatform
from neutrino_client.tailscale.constants import CLIENT_TAILSCALE_LOCAL_RULE_PRIORITY
from tests.conftest import completed

PwdEntry = collections.namedtuple("PwdEntry", "pw_name pw_uid pw_shell pw_dir")


class FakePeerConnection:
    def __init__(self, credential: bytes):
        self._credential = credential

    def getsockopt(self, level, option, length):
        return self._credential[:length]


@pytest.fixture(autouse=True)
def _pkexec_on_the_machine(monkeypatch):
    """Every test's machine has pkexec, unless the test says otherwise."""
    real_which = linux_module.shutil.which

    def which(name, *args, **kwargs):
        if name == linux_module.PKEXEC:
            return "/usr/bin/pkexec"
        return real_which(name, *args, **kwargs)

    monkeypatch.setattr(linux_module.shutil, "which", which)


class CommandRecorder:
    """Stands in for ``subprocess.run``, remembering every call."""

    def __init__(self, results=None):
        self.commands = []
        self.results = list(results or [])

    def __call__(self, command, **kwargs):
        self.commands.append(list(command))
        if self.results:
            return self.results.pop(0)
        return completed(command)


def test_the_config_dir_is_under_xdg_config_home(monkeypatch, tmp_path):
    monkeypatch.undo()
    monkeypatch.setenv("HOME", "/home/alice")
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    assert LinuxPlatform().config_dir() == "/home/alice/.config/neutrino/client"
    assert LinuxPlatform().log_dir() == LinuxPlatform().config_dir()

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert LinuxPlatform().config_dir() == str(tmp_path / "neutrino" / "client")


def test_the_socket_lives_in_the_runtime_dir_or_nowhere(monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", "/run/user/1000")
    assert (
        LinuxPlatform().control_socket_path() == "/run/user/1000/neutrino/client.sock"
    )

    monkeypatch.delenv("XDG_RUNTIME_DIR")
    with pytest.raises(ControlSocketUnavailableError) as caught:
        LinuxPlatform().control_socket_path()
    assert caught.value.code == "control_socket_unavailable"


def test_the_same_uid_is_the_same_user(monkeypatch):
    entry = PwdEntry("alice", os.getuid(), "/bin/bash", "/home/alice")
    monkeypatch.setattr(linux_module.pwd, "getpwuid", lambda uid: entry)
    connection = FakePeerConnection(struct.pack("3i", 42, os.getuid(), 1000))

    identity = LinuxPlatform().read_peer_identity(connection)

    assert identity == {
        "account": "alice",
        "uid": os.getuid(),
        "is_same_user": True,
        "is_elevated": False,
    }


def test_another_uid_is_not_the_same_user(monkeypatch):
    entry = PwdEntry("bob", 4242, "/bin/bash", "/home/bob")
    monkeypatch.setattr(linux_module.pwd, "getpwuid", lambda uid: entry)
    connection = FakePeerConnection(struct.pack("3i", 42, 4242, 4242))

    identity = LinuxPlatform().read_peer_identity(connection)

    assert identity["is_same_user"] is False
    assert identity["account"] == "bob"


def test_a_uid_that_names_no_account_still_answers(monkeypatch):
    def unknown(uid):
        raise KeyError(uid)

    monkeypatch.setattr(linux_module.pwd, "getpwuid", unknown)
    connection = FakePeerConnection(struct.pack("3i", 42, 4242, 4242))

    identity = LinuxPlatform().read_peer_identity(connection)

    assert identity == {
        "account": "4242",
        "uid": 4242,
        "is_same_user": False,
        "is_elevated": False,
    }


def test_root_is_an_elevated_caller(monkeypatch):
    entry = PwdEntry("root", 0, "/bin/bash", "/root")
    monkeypatch.setattr(linux_module.pwd, "getpwuid", lambda uid: entry)
    connection = FakePeerConnection(struct.pack("3i", 42, 0, 0))

    identity = LinuxPlatform().read_peer_identity(connection)

    assert identity["is_elevated"] is True
    assert identity["account"] == "root"


def test_attach_rides_pkexec_and_the_helper_with_the_credentials_file(
    monkeypatch, tmp_path
):
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("username=media\npassword=s3cret\n")  # scan: allow
    recorder = CommandRecorder()
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    mounted = LinuxPlatform().attach_share(
        share_url="//hub/media",
        location="/home/alice/nas/media",
        credentials_path=str(credentials),
    )

    assert mounted == "/home/alice/nas/media"
    assert recorder.commands == [
        [
            "pkexec",
            CLIENT_MOUNT_HELPER_PATH,
            "mount",
            "--share",
            "//hub/media",
            "--location",
            "/home/alice/nas/media",
            "--credentials",
            str(credentials),
        ]
    ]
    assert "s3cret" not in " ".join(recorder.commands[0])  # scan: allow


def test_a_forwarded_share_names_its_port_to_the_helper(monkeypatch, tmp_path):
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("username=media\npassword=s3cret\n")  # scan: allow
    recorder = CommandRecorder()
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    LinuxPlatform().attach_share(
        share_url="//127.0.0.1/media",
        port=20445,
        location="/home/alice/nas/media",
        credentials_path=str(credentials),
    )

    assert recorder.commands == [
        [
            "pkexec",
            CLIENT_MOUNT_HELPER_PATH,
            "mount",
            "--share",
            "//127.0.0.1/media",
            "--port",
            "20445",
            "--location",
            "/home/alice/nas/media",
            "--credentials",
            str(credentials),
        ]
    ]


def test_detach_rides_pkexec_and_the_helper(monkeypatch):
    recorder = CommandRecorder()
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    LinuxPlatform().detach_share(location="/home/alice/nas/media")

    assert recorder.commands == [
        [
            "pkexec",
            CLIENT_MOUNT_HELPER_PATH,
            "unmount",
            "--location",
            "/home/alice/nas/media",
        ]
    ]


@pytest.mark.parametrize("exit_code", [126, 127])
def test_a_declined_authorization_is_typed(monkeypatch, tmp_path, exit_code):
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("")
    recorder = CommandRecorder([completed(returncode=exit_code)])
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    with pytest.raises(ShareAttachError) as caught:
        LinuxPlatform().attach_share(
            share_url="//hub/media", location="/mnt", credentials_path=str(credentials)
        )
    assert caught.value.code == "mount_not_authorized"


@pytest.mark.parametrize(
    "exit_code, code",
    [
        (3, "mountpoint_invalid"),
        (4, "mountpoint_not_empty"),
        (5, "credentials_missing"),
        (6, "mount_failed"),
        (8, "share_login_rejected"),
        (9, "share_access_denied"),
        (10, "share_not_found"),
        (11, "share_unreachable"),
        (99, "mount_failed"),
    ],
)
def test_the_helpers_exit_status_is_typed(monkeypatch, tmp_path, exit_code, code):
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("")
    recorder = CommandRecorder(
        [completed(returncode=exit_code, stderr="the tool's words")]
    )
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    with pytest.raises(ShareAttachError) as caught:
        LinuxPlatform().attach_share(
            share_url="//hub/media", location="/mnt", credentials_path=str(credentials)
        )
    assert caught.value.code == code
    assert caught.value.detail == "the tool's words"


def test_a_gone_credentials_file_is_refused_before_pkexec(monkeypatch, tmp_path):
    recorder = CommandRecorder()
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    with pytest.raises(ShareAttachError) as caught:
        LinuxPlatform().attach_share(
            share_url="//hub/media",
            location="/mnt",
            credentials_path=str(tmp_path / "gone"),
        )
    assert caught.value.code == "credentials_missing"
    assert recorder.commands == []


def test_a_failed_unmount_carries_the_tools_words(monkeypatch):
    recorder = CommandRecorder([completed(returncode=7, stderr="target is busy")])
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    with pytest.raises(ShareAttachError) as caught:
        LinuxPlatform().detach_share(location="/mnt")
    assert caught.value.code == "unmount_failed"
    assert caught.value.detail == "target is busy"


def test_the_tooling_is_the_helper_and_mount_cifs(monkeypatch, tmp_path):
    helper = tmp_path / "mount_helper"
    monkeypatch.setattr(linux_module, "CLIENT_MOUNT_HELPER_PATH", str(helper))
    monkeypatch.setattr(
        linux_module.shutil, "which", lambda name, path=None: "/sbin/mount.cifs"
    )
    assert LinuxPlatform().has_mount_tooling() is False

    helper.write_text("")
    assert LinuxPlatform().has_mount_tooling() is True

    monkeypatch.setattr(linux_module.shutil, "which", lambda name, path=None: None)
    assert LinuxPlatform().has_mount_tooling() is False


def test_mount_cifs_is_looked_for_where_debian_puts_it(monkeypatch, tmp_path):
    """/usr/sbin is not on a person's PATH on Debian, and cifs-utils installs
    there; the helper that runs it as root finds it either way."""
    helper = tmp_path / "mount_helper"
    helper.write_text("")
    monkeypatch.setattr(linux_module, "CLIENT_MOUNT_HELPER_PATH", str(helper))
    asked = []

    def which(name, path=None):
        asked.append(path)
        return "/usr/sbin/mount.cifs"

    monkeypatch.setattr(linux_module.shutil, "which", which)

    assert LinuxPlatform().has_mount_tooling() is True
    assert "/usr/sbin" in asked[0].split(":")


def test_attachment_is_read_from_proc_mounts_with_escapes(monkeypatch, tmp_path):
    table = tmp_path / "mounts"
    table.write_text(
        "//hub/media /home/alice/my\\040nas cifs rw 0 0\n" "tmpfs /tmp tmpfs rw 0 0\n"
    )
    monkeypatch.setattr(linux_module, "PROC_MOUNTS_PATH", str(table))
    platform = LinuxPlatform()

    assert platform.is_share_attached(location="/home/alice/my nas")
    assert not platform.is_share_attached(location="/home/alice/other")


def test_easytier_is_asked_of_the_daemons_socket_and_kept_in_root_state():
    platform = LinuxPlatform()

    assert platform.easytier_daemon_address() == "/run/neutrino/client/easytier.sock"
    assert platform.easytier_state_dir() == "/var/lib/neutrino/client/easytier"
    assert platform.easytier_log_dir() == "/var/log/neutrino/client"


def test_the_daemons_state_directory_is_its_owners_alone(tmp_path):
    state = tmp_path / "easytier"
    state.mkdir(mode=0o755)

    LinuxPlatform().secure_easytier_state_dir(str(state))

    assert os.stat(state).st_mode & 0o777 == 0o700


def test_linux_has_no_overlay_helper_left():
    assert not hasattr(LinuxPlatform, "easytier_join")
    assert not hasattr(LinuxPlatform, "easytier_leave")


# --- the clipboard ---


class ClipboardTools:
    """``shutil.which`` and ``subprocess.run`` for the clipboard tools.

    Attributes:
        installed: The tools found on PATH.
        commands: Every command run, in order.
        result: What every run answers.
    """

    def __init__(self, installed, result=None):
        self.installed = set(installed)
        self.commands = []
        self.result = result if result is not None else completed(stdout="ls -la\n")

    def which(self, name):
        return f"/usr/bin/{name}" if name in self.installed else None

    def run(self, command, **kwargs):
        self.commands.append(list(command))
        return self.result


def clipboard_session(monkeypatch, tools, *, wayland="", display=""):
    for name, value in (("WAYLAND_DISPLAY", wayland), ("DISPLAY", display)):
        if value:
            monkeypatch.setenv(name, value)
        else:
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(linux_module.shutil, "which", tools.which)
    monkeypatch.setattr(linux_module.subprocess, "run", tools.run)


def refuse_gtk(timeout_s):
    raise AssertionError("GTK is asked only when no tool serves the session")


def test_a_wayland_session_is_read_with_wl_paste(monkeypatch):
    tools = ClipboardTools({"wl-paste", "xclip"})
    clipboard_session(monkeypatch, tools, wayland="wayland-0", display=":0")
    monkeypatch.setattr(linux_module, "gtk_clipboard_text", refuse_gtk)

    assert LinuxPlatform().read_clipboard() == "ls -la\n"
    assert tools.commands == [["wl-paste", "--no-newline", "--type", "text"]]


def test_an_x_session_is_read_with_xclip(monkeypatch):
    tools = ClipboardTools({"xclip"})
    clipboard_session(monkeypatch, tools, wayland="wayland-0", display=":0")
    monkeypatch.setattr(linux_module, "gtk_clipboard_text", refuse_gtk)

    assert LinuxPlatform().read_clipboard() == "ls -la\n"
    assert tools.commands == [["xclip", "-selection", "clipboard", "-o"]]


def test_a_clipboard_the_tool_finds_no_text_on_reads_empty(monkeypatch):
    tools = ClipboardTools({"xclip"}, completed(returncode=1, stderr="no STRING"))
    clipboard_session(monkeypatch, tools, display=":0")

    assert LinuxPlatform().read_clipboard() == ""


def test_without_a_tool_the_clipboard_is_read_through_gtk(monkeypatch):
    tools = ClipboardTools(set())
    clipboard_session(monkeypatch, tools, display=":0")
    asked = []

    def gtk_text(timeout_s):
        asked.append(timeout_s)
        return "from gtk"

    monkeypatch.setattr(linux_module, "gtk_clipboard_text", gtk_text)

    assert LinuxPlatform().read_clipboard() == "from gtk"
    assert tools.commands == []
    assert asked == [CLIENT_CLIPBOARD_TIMEOUT_S]


def test_a_tool_that_hangs_is_an_os_error(monkeypatch):
    tools = ClipboardTools({"xclip"})

    def hang(command, **kwargs):
        raise subprocess.TimeoutExpired(command, 5)

    tools.run = hang
    clipboard_session(monkeypatch, tools, display=":0")

    with pytest.raises(OSError):
        LinuxPlatform().read_clipboard()


def test_a_wayland_session_is_written_with_wl_copy(monkeypatch):
    tools = ClipboardTools({"wl-copy", "xclip"}, completed())
    inputs = []

    def run(command, **kwargs):
        tools.commands.append(list(command))
        inputs.append(kwargs.get("input"))
        return tools.result

    tools.run = run
    clipboard_session(monkeypatch, tools, wayland="wayland-0", display=":0")

    LinuxPlatform().write_clipboard("git log\n")

    assert tools.commands == [["wl-copy", "--type", "text/plain"]]
    assert inputs == ["git log\n"]


def test_an_x_session_is_written_with_xclip(monkeypatch):
    tools = ClipboardTools({"xclip"}, completed())
    clipboard_session(monkeypatch, tools, display=":0")

    LinuxPlatform().write_clipboard("ls")

    assert tools.commands == [["xclip", "-selection", "clipboard", "-i"]]


def test_a_write_the_tool_refuses_is_an_os_error(monkeypatch):
    tools = ClipboardTools({"xclip"}, completed(returncode=1, stderr="no display"))
    clipboard_session(monkeypatch, tools, display=":0")

    with pytest.raises(OSError):
        LinuxPlatform().write_clipboard("ls")


def test_without_a_tool_the_clipboard_is_written_through_gtk(monkeypatch):
    tools = ClipboardTools(set())
    clipboard_session(monkeypatch, tools, display=":0")
    written = []

    def gtk_set(text, timeout_s):
        written.append((text, timeout_s))

    monkeypatch.setattr(linux_module, "gtk_set_clipboard_text", gtk_set)

    LinuxPlatform().write_clipboard("from the terminal")

    assert tools.commands == []
    assert written == [("from the terminal", CLIENT_CLIPBOARD_TIMEOUT_S)]


def test_a_daemon_sockets_peer_is_its_account_and_process():
    import socket as socket_module

    near, far = socket_module.socketpair(socket_module.AF_UNIX)
    try:
        peer = LinuxPlatform().daemon_peer(near)
    finally:
        near.close()
        far.close()

    assert peer["pid"] == os.getpid()
    assert peer["account"] == pwd.getpwuid(os.getuid()).pw_name


def test_a_watched_process_runs_until_it_ends():
    child = subprocess.Popen(["sleep", "30"])
    watch = LinuxPlatform().watch_process(child.pid)
    try:
        assert watch.is_running() is True
        child.kill()
        child.wait()
        assert watch.is_running() is False
    finally:
        watch.close()
        watch.close()
    assert watch.is_running() is False


def test_a_process_that_is_gone_cannot_be_watched():
    child = subprocess.Popen(["true"])
    child.wait()

    with pytest.raises(OSError):
        LinuxPlatform().watch_process(child.pid)


@pytest.mark.parametrize("act", ["mount", "unmount"])
def test_a_machine_with_no_pkexec_refuses_the_mount_by_name(monkeypatch, tmp_path, act):
    """Debian 12's polkitd carries no pkexec; the refusal says so instead of
    a mount that never starts."""
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("username=media\npassword=s3cret\n")  # scan: allow
    recorder = CommandRecorder()
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)
    monkeypatch.setattr(linux_module.shutil, "which", lambda name, path=None: None)

    with pytest.raises(ShareAttachError) as caught:
        if act == "mount":
            LinuxPlatform().attach_share(
                share_url="//hub/media",
                location="/home/alice/nas/media",
                credentials_path=str(credentials),
            )
        else:
            LinuxPlatform().detach_share(location="/home/alice/nas/media")

    assert caught.value.code == "pkexec_missing"
    assert recorder.commands == []


# --- a folder in the desktop's file manager ---


class FakeOpener:
    """Stands in for ``subprocess.Popen``, remembering each program started."""

    started = []

    def __init__(self, argv, **kwargs):
        FakeOpener.started.append(list(argv))


def test_a_folder_opens_in_the_desktops_file_manager_through_xdg_open(monkeypatch):
    FakeOpener.started = []
    monkeypatch.setattr(linux_module.subprocess, "Popen", FakeOpener)

    LinuxPlatform().open_folder(location="/home/lab/remote/lab-media")

    assert FakeOpener.started == [["xdg-open", "/home/lab/remote/lab-media"]]


def test_a_folder_with_no_xdg_open_is_an_os_error(monkeypatch):
    def missing(argv, **kwargs):
        raise FileNotFoundError(argv[0])

    monkeypatch.setattr(linux_module.subprocess, "Popen", missing)

    with pytest.raises(OSError):
        LinuxPlatform().open_folder(location="/home/lab/remote/lab-media")


# --- the update ---


@pytest.mark.parametrize(
    ("kind", "tool"),
    [
        (
            "deb",
            [
                "env",
                "LC_ALL=C",
                "apt-get",
                "install",
                "-y",
                "-o",
                "DPkg::Lock::Timeout=300",
            ],
        ),
        ("rpm", ["dnf", "install", "-y"]),
        ("arch", ["env", "LC_ALL=C", "pacman", "-U", "--noconfirm"]),
    ],
)
def test_the_package_tool_runs_under_pkexec_as_install_sh_runs_it(kind, tool):
    assert linux_module.update_command(kind, "/tmp/u/client.pkg") == (
        ["pkexec"] + tool + ["/tmp/u/client.pkg"]
    )


def test_the_runner_s_result_is_read_back_beside_the_package(tmp_path):
    package = str(tmp_path / "client.deb")

    assert linux_module.read_update_result(package) is None
    linux_module.write_update_result(package, 100)

    assert linux_module.read_update_result(package) == 100


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (0, None),
        (126, "update_declined"),
        (127, "update_declined"),
        (100, "update_install_failed"),
        (None, "update_install_failed"),
    ],
)
def test_the_tool_s_status_is_the_update_s_outcome(status, code):
    failure = linux_module.update_failure(status)

    assert (failure.code if failure is not None else None) == code


class RunnerRecorder:
    """Stands in for ``subprocess.Popen`` of the update runner."""

    def __init__(self, status: int, written=None):
        self.status = status
        self.written = written
        self.calls = []

    def __call__(self, argv, **kwargs):
        self.calls.append((argv, kwargs))
        recorder = self

        class Runner:
            def wait(self):
                if recorder.written is not None:
                    linux_module.write_update_result(argv[-1], recorder.written)
                return recorder.status

        return Runner()


def test_an_update_starts_the_runner_apart_and_reads_its_result(monkeypatch, tmp_path):
    package = str(tmp_path / "client.deb")
    recorder = RunnerRecorder(0, written=0)
    monkeypatch.setattr(linux_module.subprocess, "Popen", recorder)

    LinuxPlatform().install_update(package, kind="deb")

    ((argv, kwargs),) = recorder.calls
    assert argv == [
        "/opt/neutrino/client/nclient",
        "update-runner",
        "--kind",
        "deb",
        "--file",
        package,
    ]
    assert kwargs["start_new_session"] is True


def test_a_declined_consent_reads_as_declined(monkeypatch, tmp_path):
    monkeypatch.setattr(
        linux_module.subprocess, "Popen", RunnerRecorder(1, written=126)
    )

    with pytest.raises(linux_module.ClientUpdateError) as caught:
        LinuxPlatform().install_update(str(tmp_path / "client.deb"), kind="deb")

    assert caught.value.code == "update_declined"


def test_a_runner_that_wrote_nothing_failed_with_its_own_status(monkeypatch, tmp_path):
    monkeypatch.setattr(linux_module.subprocess, "Popen", RunnerRecorder(3))

    with pytest.raises(linux_module.ClientUpdateError) as caught:
        LinuxPlatform().install_update(str(tmp_path / "client.deb"), kind="rpm")

    assert caught.value.code == "update_install_failed"
    assert caught.value.params == {"exit_code": 3}


def test_an_update_with_no_pkexec_is_refused_before_anything(monkeypatch, tmp_path):
    monkeypatch.setattr(linux_module.shutil, "which", lambda name, *a, **k: None)
    recorder = RunnerRecorder(0)
    monkeypatch.setattr(linux_module.subprocess, "Popen", recorder)

    with pytest.raises(linux_module.ClientUpdateError) as caught:
        LinuxPlatform().install_update(str(tmp_path / "client.deb"), kind="deb")

    assert caught.value.code == "update_pkexec_missing"
    assert recorder.calls == []


def test_netbird_answers_on_the_clients_own_socket_and_starts_on_demand():
    platform = LinuxPlatform()

    assert (
        platform.netbird_daemon_address() == "unix:///run/neutrino/client/netbird.sock"
    )
    assert platform.netbird_service_commands(True) == [
        ["systemctl", "start", "--no-block", "neutrino_client_netbird.service"]
    ]
    assert platform.netbird_service_commands(False) == [
        [
            "systemctl",
            "disable",
            "--now",
            "--no-block",
            "neutrino_client_netbird.service",
        ]
    ]


def test_the_networks_kept_local_are_rules_to_main_ahead_of_tailscale(monkeypatch):
    held = json.dumps(
        [
            {"priority": 0, "src": "all", "table": "local"},
            {
                "priority": CLIENT_TAILSCALE_LOCAL_RULE_PRIORITY,
                "src": "all",
                "dst": "10.0.0.0",
                "dstlen": 8,
                "table": "main",
            },
            {
                "priority": CLIENT_TAILSCALE_LOCAL_RULE_PRIORITY,
                "src": "all",
                "dst": "192.168.1.0",
                "dstlen": 24,
                "table": "main",
            },
        ]
    )
    recorder = CommandRecorder([completed(stdout=held), completed(stdout="[]")])
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    LinuxPlatform().keep_tailscale_networks_local(["192.168.1.0/24", "fd00:1::/64"])

    priority = str(CLIENT_TAILSCALE_LOCAL_RULE_PRIORITY)
    assert recorder.commands == [
        ["ip", "-4", "-j", "rule", "show"],
        ["ip", "-6", "-j", "rule", "show"],
        ["ip", "rule", "del", "pref", priority, "to", "10.0.0.0/8", "table", "main"],
        ["ip", "rule", "add", "pref", priority, "to", "fd00:1::/64", "table", "main"],
    ]


def test_a_rule_ip_refuses_to_add_is_an_os_error(monkeypatch):
    recorder = CommandRecorder(
        [
            completed(stdout="[]"),
            completed(stdout="[]"),
            completed(
                returncode=2, stderr="RTNETLINK answers: Operation not permitted"
            ),
        ]
    )
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)

    with pytest.raises(OSError):
        LinuxPlatform().keep_tailscale_networks_local(["192.168.1.0/24"])
