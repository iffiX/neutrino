"""The Linux platform: peercred identity, the mount asked of the client daemon, /proc/mounts.

A mount and an unmount are one request each to the client daemon, the
login read from the credentials file into the request's body and the
location named by its folder's real path; a share of another server is
refused before any request; the daemon's refusal is raised with its code;
nothing here runs ``pkexec`` for a mount. A daemon socket's peer is its
account, process and uid, and a watched process is the installed client
only when the kernel started it from the installed program file.
Attachment is read from the kernel's mount table. The clipboard is read
with the session's own tool, else through GTK.
"""

import collections
import errno
import json
import os
import pwd
import struct
import subprocess

import pytest

import neutrino_client.platforms.linux as linux_module
from neutrino_client.constants import CLIENT_CLIPBOARD_TIMEOUT_S
from neutrino_client.core.client_hold import ClientHold
from neutrino_client.exceptions import (
    ControlSocketUnavailableError,
    ShareAttachError,
)
from neutrino_client.platforms.linux import LinuxPlatform
from neutrino_client.tailscale.constants import CLIENT_TAILSCALE_LOCAL_RULE_PRIORITY
from tests.conftest import completed, discard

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


class DaemonAsks:
    """Stands in for the client daemon's socket: each request, one answer for all."""

    def __init__(self, answer=None, error=None):
        self.requests = []
        self.answer = answer if answer is not None else {"is_mounted": True}
        self.error = error

    def __call__(self, address, request, *, timeout_s):
        self.requests.append((address, dict(request), timeout_s))
        if self.error is not None:
            raise self.error
        return self.answer


@pytest.fixture
def daemon(monkeypatch):
    asks = DaemonAsks()
    monkeypatch.setattr(linux_module, "ask_as_holder", asks)
    return asks


@pytest.fixture
def no_commands(monkeypatch):
    """Fails the test when the platform runs any command."""
    recorder = CommandRecorder()
    monkeypatch.setattr(linux_module.subprocess, "run", recorder)
    yield recorder
    assert recorder.commands == []


def test_a_mount_is_one_request_to_the_daemon_with_the_login_in_its_body(
    daemon, no_commands, tmp_path
):
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("username=media\npassword=s3cret, =x\n")  # scan: allow
    location = str(tmp_path / "nas" / "media")

    mounted = LinuxPlatform().attach_share(
        share_url="//127.0.0.1/media",
        port=20445,
        location=location,
        credentials_path=str(credentials),
    )

    assert mounted == location
    assert daemon.requests == [
        (
            "/run/neutrino/client/daemon.sock",
            {
                "verb": "mount",
                "share": "media",
                "port": 20445,
                "location": os.path.realpath(location),
                "user": "media",
                "password": "s3cret, =x",  # scan: allow
            },
            120,
        )
    ]


def test_a_share_of_another_server_is_refused_before_any_request(
    daemon, no_commands, tmp_path
):
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("username=media\npassword=x\n")

    with pytest.raises(ShareAttachError) as caught:
        LinuxPlatform().attach_share(
            share_url="//hub/media",
            port=445,
            location=str(tmp_path / "media"),
            credentials_path=str(credentials),
        )

    assert caught.value.code == "mount_failed"
    assert caught.value.detail == "hub is not this machine"
    assert daemon.requests == []


def test_an_unmount_is_one_request_to_the_daemon(daemon, no_commands, tmp_path):
    location = str(tmp_path / "nas" / "media")

    LinuxPlatform().detach_share(location=location)

    assert daemon.requests == [
        (
            "/run/neutrino/client/daemon.sock",
            {"verb": "unmount", "location": os.path.realpath(location)},
            120,
        )
    ]


def test_the_location_names_its_folders_real_path_and_never_reads_itself(
    daemon, tmp_path, monkeypatch
):
    real = tmp_path / "real"
    real.mkdir()
    os.symlink(real, tmp_path / "link")
    os.symlink("/etc", real / "media")
    read = []
    real_lstat = os.lstat
    monkeypatch.setattr(
        linux_module.os,
        "lstat",
        lambda path, **kw: read.append(str(path)) or real_lstat(path, **kw),
    )

    LinuxPlatform().detach_share(location=str(tmp_path / "link" / "media"))

    assert daemon.requests[0][1]["location"] == str(real / "media")
    assert str(real / "media") not in read


@pytest.mark.parametrize(
    "code",
    [
        "client_not_holder",
        "mount_request_invalid",
        "mountpoint_invalid",
        "mountpoint_not_empty",
        "mount_tooling_missing",
        "share_login_rejected",
        "share_access_denied",
        "share_not_found",
        "share_unreachable",
        "mount_failed",
    ],
)
def test_the_daemons_refusal_of_a_mount_is_raised_with_its_code(daemon, tmp_path, code):
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("")
    daemon.answer = {"code": code, "params": {"detail": "the tool's words"}}

    with pytest.raises(ShareAttachError) as caught:
        LinuxPlatform().attach_share(
            share_url="//127.0.0.1/media",
            location=str(tmp_path / "m"),
            credentials_path=str(credentials),
        )

    assert caught.value.code == code
    assert caught.value.detail == "the tool's words"


def test_a_gone_credentials_file_is_refused_before_any_request(daemon, tmp_path):
    with pytest.raises(ShareAttachError) as caught:
        LinuxPlatform().attach_share(
            share_url="//127.0.0.1/media",
            location="/mnt",
            credentials_path=str(tmp_path / "gone"),
        )
    assert caught.value.code == "credentials_missing"
    assert daemon.requests == []


def test_a_failed_unmount_carries_the_daemons_words(daemon):
    daemon.answer = {"code": "unmount_failed", "params": {"detail": "target is busy"}}

    with pytest.raises(ShareAttachError) as caught:
        LinuxPlatform().detach_share(location="/mnt")
    assert caught.value.code == "unmount_failed"
    assert caught.value.detail == "target is busy"


@pytest.mark.parametrize(
    "act, code", [("mount", "mount_failed"), ("unmount", "unmount_failed")]
)
def test_a_daemon_that_does_not_answer_fails_the_step_by_its_name(
    daemon, tmp_path, act, code
):
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("")
    daemon.error = FileNotFoundError(2, "No such file or directory")

    with pytest.raises(ShareAttachError) as caught:
        if act == "mount":
            LinuxPlatform().attach_share(
                share_url="//127.0.0.1/media",
                location=str(tmp_path / "m"),
                credentials_path=str(credentials),
            )
        else:
            LinuxPlatform().detach_share(location=str(tmp_path / "m"))

    assert caught.value.code == code
    assert caught.value.detail.startswith("the client daemon: ")


def test_the_tooling_is_mount_cifs(monkeypatch):
    monkeypatch.setattr(
        linux_module.shutil, "which", lambda name, path=None: "/sbin/mount.cifs"
    )
    assert LinuxPlatform().has_mount_tooling() is True

    monkeypatch.setattr(linux_module.shutil, "which", lambda name, path=None: None)
    assert LinuxPlatform().has_mount_tooling() is False


def test_mount_cifs_is_looked_for_where_debian_puts_it(monkeypatch):
    """/usr/sbin is not on a person's PATH on Debian, and cifs-utils installs
    there; the daemon that runs it as root finds it either way."""
    asked = []

    def which(name, path=None):
        asked.append(path)
        return "/usr/sbin/mount.cifs"

    monkeypatch.setattr(linux_module.shutil, "which", which)

    assert LinuxPlatform().has_mount_tooling() is True
    assert "/usr/sbin" in asked[0].split(":")


def test_the_daemon_keeps_a_mounts_credentials_beside_its_socket():
    assert LinuxPlatform().share_mount_dir() == "/run/neutrino/client"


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

    assert platform.client_daemon_address() == "/run/neutrino/client/daemon.sock"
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

    assert peer == {
        "account": pwd.getpwuid(os.getuid()).pw_name,
        "pid": os.getpid(),
        "uid": os.getuid(),
    }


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


def test_a_kernel_that_opens_no_process_descriptor_gives_no_watch_and_no_hold(
    monkeypatch,
):
    def refuse(pid):
        raise OSError(errno.ENOSYS, "Function not implemented")

    monkeypatch.setattr(linux_module.os, "pidfd_open", refuse, raising=False)
    lines = []
    hold = ClientHold(watch_process=LinuxPlatform().watch_process, log=lines.append)
    peer = {"account": "lab", "pid": os.getpid()}

    with pytest.raises(OSError):
        LinuxPlatform().watch_process(os.getpid())
    assert hold.handle("hold", peer) == {"code": "client_binary_invalid", "params": {}}
    assert hold.is_held() is False


def test_a_python_without_pidfd_open_watches_through_the_kernels_call(monkeypatch):
    monkeypatch.delattr(linux_module.os, "pidfd_open", raising=False)
    child = subprocess.Popen(["sleep", "30"])
    watch = LinuxPlatform().watch_process(child.pid)
    try:
        assert watch.is_running() is True
        child.kill()
        child.wait()
        assert watch.is_running() is False
    finally:
        watch.close()
    gone = subprocess.Popen(["true"])
    gone.wait()
    with pytest.raises(ProcessLookupError):
        LinuxPlatform().watch_process(gone.pid)


def test_a_process_is_the_client_only_when_started_from_the_installed_program(
    monkeypatch, tmp_path
):
    """The kernel's own record of the program decides, not the name the
    process gives: a copy of the program file, and a link's name, are told
    apart from the file itself."""
    import shutil
    import sys

    installed = tmp_path / "opt" / "nclient"
    installed.parent.mkdir()
    shutil.copy2(os.path.realpath(sys.executable), installed)
    copy = tmp_path / "nclient"
    shutil.copy2(installed, copy)
    monkeypatch.setattr(linux_module, "CLIENT_PROGRAM_LINUX", str(installed))
    wait = ["-I", "-c", "import time; time.sleep(30)"]
    children = [
        subprocess.Popen([str(installed), *wait]),
        subprocess.Popen([str(copy), *wait]),
        subprocess.Popen(["sleep", "30"], executable="/usr/bin/sleep"),
        subprocess.Popen(
            [str(installed), *wait], executable=os.path.realpath(sys.executable)
        ),
    ]
    try:
        watches = [LinuxPlatform().watch_process(child.pid) for child in children]
        found = [watch.is_client_program() for watch in watches]
        for watch in watches:
            watch.close()
        closed = watches[0].is_client_program()
    finally:
        for child in children:
            child.kill()
            child.wait()

    assert found == [True, False, False, False]
    assert closed is False


def test_a_machine_without_the_installed_client_has_no_client_program(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(linux_module, "CLIENT_PROGRAM_LINUX", str(tmp_path / "nclient"))
    child = subprocess.Popen(["sleep", "30"])
    try:
        watch = LinuxPlatform().watch_process(child.pid)
        assert LinuxPlatform().client_programs() == []
        assert watch.is_client_program() is False
        watch.close()
    finally:
        child.kill()
        child.wait()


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
        platform.netbird_daemon_address()
        == "unix:///run/neutrino/client/netbird/netbird.sock"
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


def test_the_netbird_sockets_directory_is_roots_alone(monkeypatch, tmp_path):
    """NetBird's daemon opens its socket to every account by itself, so the
    directory is what keeps other accounts out."""
    socket_path = tmp_path / "client" / "netbird" / "netbird.sock"
    monkeypatch.setattr(
        linux_module, "CLIENT_NETBIRD_SOCKET_PATH_LINUX", str(socket_path)
    )
    platform = LinuxPlatform()

    platform.secure_netbird_socket_dir()
    os.chmod(socket_path.parent, 0o755)
    platform.secure_netbird_socket_dir()

    assert os.stat(socket_path.parent).st_mode & 0o777 == 0o700


def test_a_start_of_netbird_makes_its_sockets_directory_first(monkeypatch, tmp_path):
    socket_path = tmp_path / "netbird" / "netbird.sock"
    monkeypatch.setattr(
        linux_module, "CLIENT_NETBIRD_SOCKET_PATH_LINUX", str(socket_path)
    )
    seen = []

    def run(command, **keywords):
        seen.append((command[1], os.path.isdir(socket_path.parent)))
        return completed(command)

    monkeypatch.setattr("neutrino_client.platforms.base.subprocess.run", run)

    LinuxPlatform().switch_netbird_service(True)

    assert seen == [("start", True)]


def test_a_netbird_sockets_directory_that_is_a_link_is_refused(monkeypatch, tmp_path):
    target = tmp_path / "elsewhere"
    target.mkdir()
    os.symlink(target, tmp_path / "netbird")
    monkeypatch.setattr(
        linux_module,
        "CLIENT_NETBIRD_SOCKET_PATH_LINUX",
        str(tmp_path / "netbird" / "netbird.sock"),
    )

    with pytest.raises(OSError):
        LinuxPlatform().secure_netbird_socket_dir()
