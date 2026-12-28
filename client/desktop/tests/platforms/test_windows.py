"""The Windows platform: pipe identity as the same account, net use here.

The pipe is the person's own, its peer must be the same account, and a
share is mapped in this very session with the login on standard input and
never on an argument vector. Every Win32 call rides the seam.
"""

import ctypes
import os

import pytest

import neutrino_client.platforms.windows as windows_module
from neutrino_client.exceptions import (
    PlatformUnsupportedError,
    ShareAttachError,
)
from neutrino_client.platforms import win32
from neutrino_client.platforms.windows import (
    WindowsPlatform,
)
from tests.conftest import completed


class FakeWin32:
    """The identity seam, scripted."""

    def __init__(self, *, account="Alice", language_id=0x0409, is_elevated=False):
        self.account = account
        self.is_elevated = is_elevated
        self.is_impersonating = False
        self.language_id = language_id
        self.calls = []
        self.impersonate_error = None
        self.token_error = None
        self.connection_code = 0
        self.cancel_code = 0
        self.language_error = None

    def user_ui_language_id(self):
        self.calls.append(("user_ui_language_id",))
        if self.language_error is not None:
            raise self.language_error
        return self.language_id

    def notify_drive(self, path, event):
        self.calls.append(("notify_drive", path, event))

    def add_connection(self, *, local, remote, username, password):
        self.calls.append(("add_connection", local, remote, username, password))
        return self.connection_code

    def cancel_connection(self, local):
        self.calls.append(("cancel_connection", local))
        return self.cancel_code

    def impersonate_named_pipe_client(self, handle):
        self.calls.append(("impersonate", handle))
        if self.impersonate_error is not None:
            raise self.impersonate_error
        self.is_impersonating = True

    def revert_to_self(self):
        self.calls.append(("revert",))
        self.is_impersonating = False

    def open_thread_token(self):
        self.calls.append(("open_token",))
        if self.token_error is not None:
            raise self.token_error
        return 42

    def token_account(self, token):
        """An elevated peer is impersonated at identification level, under
        which no name can be looked up."""
        if self.is_impersonating and self.is_elevated:
            raise OSError("bad impersonation level")
        return self.account

    def token_is_elevated(self, token):
        return self.is_elevated

    def close_handle(self, handle):
        self.calls.append(("close", handle))


class FakePipeConnection:
    pipe_handle = 7


class CommandRecorder:
    def __init__(self, results=None):
        self.commands = []
        self.inputs = []
        self.results = list(results or [])

    def __call__(self, command, **kwargs):
        self.commands.append(list(command))
        self.inputs.append(kwargs.get("input"))
        if self.results:
            return self.results.pop(0)
        return completed(command)


@pytest.fixture
def platform(monkeypatch):
    monkeypatch.setattr(WindowsPlatform, "current_account", lambda self: "alice")
    return WindowsPlatform(win32=FakeWin32())


def test_the_pipe_is_named_per_person(platform):
    assert platform.control_socket_path() == "\\\\.\\pipe\\neutrino_client_alice"


def test_a_pipe_name_carries_no_character_a_pipe_refuses(monkeypatch):
    monkeypatch.setattr(WindowsPlatform, "current_account", lambda self: "a b\\c")

    assert (
        WindowsPlatform().control_socket_path() == "\\\\.\\pipe\\neutrino_client_a_b_c"
    )


def test_the_windows_ui_language_is_what_the_first_start_takes():
    """0x0804 is Chinese (Simplified); 0x0409 is English (United States)."""
    chinese = WindowsPlatform(win32=FakeWin32(language_id=0x0804))
    english = WindowsPlatform(win32=FakeWin32(language_id=0x0409))

    assert chinese.system_language() == "zh-CN"
    assert english.system_language() == "en"


@pytest.mark.parametrize(
    "language_id, language",
    [
        (0x0804, "zh-CN"),
        (0x1004, "zh-CN"),
        (0x0404, "zh-TW"),
        (0x0C04, "zh-TW"),
        (0x1404, "zh-TW"),
        (0x7C04, "zh-TW"),
        (0x0411, "ja"),
        (0x0412, "ko"),
        (0x041F, "tr"),
        (0x0419, "ru"),
        (0x0407, "de"),
        (0x0C07, "de"),
        (0x040C, "en"),
    ],
)
def test_each_windows_ui_language_reads_as_the_client_s_language(language_id, language):
    """0x0404 is Taiwan, 0x0C04 Hong Kong, 0x1404 Macau, 0x7C04 zh-Hant; a
    language the client does not offer reads as English."""
    assert (
        WindowsPlatform(win32=FakeWin32(language_id=language_id)).system_language()
        == language
    )


def test_a_windows_that_cannot_be_asked_leaves_the_language_english():
    win32 = FakeWin32()
    win32.language_error = OSError("no kernel32 here")

    assert WindowsPlatform(win32=win32).system_language() == "en"


def test_the_config_dir_is_under_appdata(monkeypatch):
    monkeypatch.undo()
    monkeypatch.setenv("APPDATA", "C:\\Users\\alice\\AppData\\Roaming")

    assert WindowsPlatform().config_dir() == os.path.join(
        "C:\\Users\\alice\\AppData\\Roaming", "Neutrino", "client"
    )


def test_the_log_is_under_local_appdata(monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", "C:\\Users\\alice\\AppData\\Local")

    assert WindowsPlatform().log_dir() == os.path.join(
        "C:\\Users\\alice\\AppData\\Local", "Neutrino", "client"
    )


@pytest.mark.parametrize(
    ("account", "is_same_user"), [("alice", True), ("ALICE", True), ("Bob", False)]
)
def test_the_peer_must_be_the_same_account(monkeypatch, account, is_same_user):
    monkeypatch.setattr(WindowsPlatform, "current_account", lambda self: "alice")
    platform = WindowsPlatform(win32=FakeWin32(account=account))

    identity = platform.read_peer_identity(FakePipeConnection())

    assert identity == {
        "account": account,
        "uid": -1,
        "is_same_user": is_same_user,
        "is_elevated": False,
    }


def test_an_elevated_peer_of_the_same_account_is_read_and_told_apart(monkeypatch):
    """The installer runs elevated; its name is looked up after reverting."""
    monkeypatch.setattr(WindowsPlatform, "current_account", lambda self: "alice")
    platform = WindowsPlatform(win32=FakeWin32(account="alice", is_elevated=True))

    identity = platform.read_peer_identity(FakePipeConnection())

    assert identity == {
        "account": "alice",
        "uid": -1,
        "is_same_user": True,
        "is_elevated": True,
    }


def test_identity_reverts_and_closes_after_reading(platform):
    win32 = platform._win32()

    platform.read_peer_identity(FakePipeConnection())

    assert win32.calls == [
        ("impersonate", 7),
        ("open_token",),
        ("revert",),
        ("close", 42),
    ]


def test_identity_needs_a_pipe_peer(platform):
    with pytest.raises(PlatformUnsupportedError):
        platform.read_peer_identity(object())


def test_a_failed_token_read_still_reverts(platform):
    win32 = platform._win32()
    win32.token_error = OSError("no token")

    with pytest.raises(PlatformUnsupportedError):
        platform.read_peer_identity(FakePipeConnection())

    assert ("revert",) in win32.calls


def test_attach_maps_in_this_process_with_the_login_off_every_argv(
    platform, monkeypatch, tmp_path
):
    """A mapping made anywhere else is drawn as disconnected here."""
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("username=media\npassword=s3cret\n")  # scan: allow
    recorder = CommandRecorder()
    monkeypatch.setattr(windows_module.subprocess, "run", recorder)

    mounted = platform.attach_share(
        share_url="//hub/media", location="Z:", credentials_path=str(credentials)
    )

    assert mounted == "Z:"
    win32 = platform._win32()
    assert (
        "add_connection",
        "Z:",
        "\\\\hub\\media",
        "media",
        "s3cret",  # scan: allow
    ) in win32.calls
    assert recorder.commands == []
    assert ("notify_drive", "Z:\\", windows_module.SHCNE_DRIVEADD) in win32.calls


@pytest.mark.parametrize(
    ("win32_code", "code"),
    [
        (1326, "share_login_rejected"),
        (86, "share_login_rejected"),
        (5, "share_access_denied"),
        (67, "share_not_found"),
        (53, "share_unreachable"),
        (1203, "share_unreachable"),
        (1222, "share_unreachable"),
        (1219, "share_session_conflict"),
        (1200, "mount_failed"),
    ],
)
def test_a_refused_connection_is_the_share_refusal_its_code_names(
    platform, tmp_path, win32_code, code
):
    """Every platform words a wrong password, a share this account may not
    use, a share the host lacks and a host out of reach alike; Windows tells
    them by the Win32 code, and anything else keeps the Win32 message."""
    credentials = tmp_path / "r1.credentials"
    credentials.write_text("username=u\npassword=p\n")
    platform._win32().connection_code = win32_code

    with pytest.raises(ShareAttachError) as caught:
        platform.attach_share(
            share_url="//hub/media", location="Z:", credentials_path=str(credentials)
        )
    assert caught.value.code == code
    assert caught.value.detail


def test_attach_refusals_are_typed(platform, monkeypatch, tmp_path):
    recorder = CommandRecorder()
    monkeypatch.setattr(windows_module.subprocess, "run", recorder)

    with pytest.raises(ShareAttachError) as caught:
        platform.attach_share(
            share_url="//hub/media",
            location="Z:",
            credentials_path=str(tmp_path / "gone"),
        )
    assert caught.value.code == "credentials_missing"

    with pytest.raises(ShareAttachError) as caught:
        platform.attach_share(
            share_url="nonsense", location="Z:", credentials_path=str(tmp_path / "gone")
        )
    assert caught.value.code == "mount_failed"
    assert recorder.commands == []


def test_detach_takes_the_mapping_down_in_this_session(platform):
    win32 = platform._win32()

    platform.detach_share(location="Z:")

    assert ("cancel_connection", "Z:") in win32.calls


def test_detaching_a_letter_that_is_only_remembered_counts_as_done(platform):
    platform._win32().cancel_code = 2250

    platform.detach_share(location="W:")

    assert ("cancel_connection", "W:") in platform._win32().calls


def test_a_failed_cancel_carries_the_win32_error(platform):
    platform._win32().cancel_code = 85

    with pytest.raises(ShareAttachError) as caught:
        platform.detach_share(location="Z:")
    assert caught.value.code == "unmount_failed"


def test_the_mapping_is_not_persisted_to_the_profile():
    """A persisted mapping is what Explorer keeps drawing after it is gone."""
    import inspect

    from neutrino_client.platforms.windows import _WindowsApi

    source = inspect.getsource(_WindowsApi.add_connection)
    # The last argument of WNetAddConnection2W is the flags; zero, not
    # CONNECT_UPDATE_PROFILE.
    assert "username, 0" in source
    assert "CONNECT_UPDATE_PROFILE" not in source


def test_detaching_forgets_a_mapping_the_profile_remembered():
    """A letter an earlier build persisted must not stay as a red cross."""
    import inspect

    from neutrino_client.platforms.windows import _WindowsApi

    source = inspect.getsource(_WindowsApi.cancel_connection)
    assert "win32.CONNECT_UPDATE_PROFILE" in source


def test_attachment_is_read_from_net_use(platform, monkeypatch):
    recorder = CommandRecorder([completed(stdout="Remote name \\\\hub\\media")])
    monkeypatch.setattr(windows_module, "run_quietly", recorder)
    assert platform.is_share_attached(location="Z:") is True
    assert recorder.commands == [["net", "use", "Z:"]]

    recorder = CommandRecorder([completed(returncode=2)])
    monkeypatch.setattr(windows_module, "run_quietly", recorder)
    assert platform.is_share_attached(location="Z:") is False


def test_mount_locations_are_unused_drive_letters(platform, monkeypatch):
    monkeypatch.setattr(windows_module.os.path, "exists", lambda path: path == "C:\\")

    assert platform.validate_mount_location(location="Z:") is None
    assert platform.validate_mount_location(location="C:") == {
        "code": "mountpoint_not_empty",
        "params": {},
    }
    for bad in ("", "Z", "Z:\\", "/mnt/media"):
        assert platform.validate_mount_location(location=bad) == {
            "code": "mountpoint_not_drive_letter",
            "params": {},
        }
    assert platform.suggest_mount_location() == "Z:"
    assert platform.prepare_mount_location(location="Z:") is None


def test_a_mapped_drive_is_announced_to_the_shell(platform, monkeypatch):
    """Explorer draws a mapping it was never told about as disconnected."""
    win32 = platform._win32()
    monkeypatch.setattr(windows_module.os.path, "isfile", lambda path: True)
    monkeypatch.setattr(
        windows_module, "read_share_credentials", lambda path: ("bob", "pw")
    )

    platform.attach_share(
        share_url="//hub/media", location="Z:", credentials_path="/tmp/creds"
    )

    assert ("notify_drive", "Z:\\", windows_module.SHCNE_DRIVEADD) in win32.calls


def test_an_unmapped_drive_is_announced_to_the_shell(platform):
    win32 = platform._win32()

    platform.detach_share(location="Z:")

    assert ("notify_drive", "Z:\\", windows_module.SHCNE_DRIVEREMOVED) in win32.calls


def test_a_shell_that_refuses_the_notice_leaves_the_mapping_alone(
    platform, monkeypatch
):
    """Only the icon is at stake, never the mount."""

    def refuse(path, event):
        raise OSError("no shell here")

    monkeypatch.setattr(platform._win32(), "notify_drive", refuse)

    platform.detach_share(location="Z:")


def test_the_letters_offered_are_the_free_ones_top_down(platform, monkeypatch):
    """The window picks from these, so a taken letter is never on the list."""
    taken = {"C:\\", "D:\\", "Z:\\", "Y:\\"}
    monkeypatch.setattr(windows_module.os.path, "exists", lambda path: path in taken)

    choices = platform.mount_location_choices()

    assert choices[:3] == ["X:", "W:", "V:"]
    assert "Z:" not in choices and "C:" not in choices
    assert platform.suggest_mount_location() == "X:"


def test_every_letter_taken_offers_nothing(platform, monkeypatch):
    monkeypatch.setattr(windows_module.os.path, "exists", lambda path: True)

    assert platform.mount_location_choices() == []
    assert platform.suggest_mount_location() == ""


class FakeDaemonWin32(FakeWin32):
    """The Win32 the client daemon reaches: access lists and a job."""

    def protect_directory(self, path, sddl):
        self.calls.append(("protect_directory", path, sddl))

    def create_kill_on_close_job(self):
        self.calls.append(("create_job",))
        return 900

    def assign_to_job(self, job, process_handle):
        self.calls.append(("assign", job, process_handle))


class FakeProcess:
    def __init__(self, handle):
        self._handle = handle


def test_easytier_is_asked_of_the_daemons_pipe(monkeypatch, tmp_path):
    monkeypatch.setenv("PROGRAMDATA", str(tmp_path / "ProgramData"))
    subject = WindowsPlatform(win32=FakeDaemonWin32())

    assert subject.client_daemon_address() == "\\\\.\\pipe\\neutrino_client_daemon"
    assert subject.easytier_state_dir() == os.path.join(
        str(tmp_path / "ProgramData"), "Neutrino", "client", "state", "easytier"
    )
    assert subject.easytier_log_dir() == os.path.join(
        str(tmp_path / "ProgramData"), "Neutrino", "client", "log"
    )


def test_tailscaled_runs_as_the_daemons_child_on_a_protected_pipe(
    monkeypatch, tmp_path
):
    """tailscaled refuses a pipe outside the administrators' prefix, and its
    dev mode opens the pipe to SYSTEM alone."""
    monkeypatch.setenv("PROGRAMDATA", str(tmp_path / "ProgramData"))
    monkeypatch.setattr(
        windows_module.bundled, "bundled_path", lambda name: f"C:\\bin\\{name}.exe"
    )
    subject = WindowsPlatform(win32=FakeDaemonWin32())
    state = os.path.join(
        str(tmp_path / "ProgramData"), "Neutrino", "client", "state", "tailscale"
    )

    argv, env = subject.tailscale_child_command()

    pipe = "\\\\.\\pipe\\ProtectedPrefix\\Administrators\\Neutrino\\tailscaled_client"
    assert subject.tailscale_socket_address() == pipe
    assert argv == [
        "C:\\bin\\tailscaled.exe",
        f"--statedir={state}",
        f"--socket={pipe}",
        "--tun=NeutrinoTailscale",
        "--port=41642",
        "--windows-mode=dev",
        "--no-logs-no-support",
    ]
    assert env["TS_LOGS_DIR"] == state


def test_the_state_directory_is_system_and_the_administrators_alone(
    monkeypatch, tmp_path
):
    monkeypatch.setenv("PROGRAMDATA", str(tmp_path / "ProgramData"))
    subject = WindowsPlatform(win32=FakeDaemonWin32())
    state = str(tmp_path / "ProgramData" / "Neutrino" / "client" / "easytier")

    subject.secure_easytier_state_dir(state)

    assert os.path.isdir(state)
    (call,) = [c for c in subject._win32().calls if c[0] == "protect_directory"]
    assert call[1] == state
    assert call[2].startswith("D:P")
    assert "(A;OICI;FA;;;SY)" in call[2] and "(A;OICI;FA;;;BA)" in call[2]
    assert ";BU)" not in call[2] and ";IU)" not in call[2] and ";WD)" not in call[2]


def test_every_core_joins_one_job_that_ends_with_the_daemon():
    subject = WindowsPlatform(win32=FakeDaemonWin32())

    subject.bind_child_process(FakeProcess(11))
    subject.bind_child_process(FakeProcess(12))

    assert subject._win32().calls == [
        ("create_job",),
        ("assign", 900, 11),
        ("assign", 900, 12),
    ]


# --- a program on the screen, followed through its job ---


class FakeJobWin32(FakeDaemonWin32):
    """A job that counts its live processes as the test sets them."""

    def __init__(self):
        super().__init__()
        self.active = 2
        self.job_error = None

    def create_kill_on_close_job(self):
        self.calls.append(("create_job",))
        if self.job_error is not None:
            raise self.job_error
        return 900

    def job_active_processes(self, job):
        self.calls.append(("active", job))
        return self.active

    def terminate_job(self, job):
        self.calls.append(("terminate_job", job))
        self.active = 0


class FakeStartedProcess:
    """The bundled viewer: it started its copy and has already exited."""

    def __init__(self, argv, **kwargs):
        self.args = list(argv)
        self.pid = 7
        self._handle = 31

    def poll(self):
        return 0


def started_on_screen(monkeypatch, fake):
    monkeypatch.setattr(windows_module.subprocess, "Popen", FakeStartedProcess)
    return WindowsPlatform(win32=fake).start_on_screen(["rustdesk.exe", "--connect"])


def test_a_viewer_runs_while_the_copy_it_started_runs(monkeypatch):
    fake = FakeJobWin32()
    viewer = started_on_screen(monkeypatch, fake)

    assert isinstance(viewer, windows_module.WindowsJobProcess)
    assert fake.calls[:2] == [("create_job",), ("assign", 900, 31)]
    assert viewer.poll() is None

    fake.active = 0
    assert viewer.poll() == 0
    assert ("close", 900) in fake.calls
    assert viewer.poll() == 0
    assert fake.calls.count(("active", 900)) == 2


def test_closing_a_viewer_ends_every_process_in_its_job(monkeypatch):
    fake = FakeJobWin32()
    viewer = started_on_screen(monkeypatch, fake)

    viewer.terminate()

    assert ("terminate_job", 900) in fake.calls
    assert viewer.wait(timeout=1) == 0


def test_a_viewer_that_outlives_the_wait_times_out(monkeypatch):
    fake = FakeJobWin32()
    viewer = started_on_screen(monkeypatch, fake)

    with pytest.raises(windows_module.subprocess.TimeoutExpired):
        viewer.wait(timeout=0)


def test_a_refused_job_leaves_the_bare_process(monkeypatch):
    fake = FakeJobWin32()
    fake.job_error = OSError("no job")

    viewer = started_on_screen(monkeypatch, fake)

    assert isinstance(viewer, FakeStartedProcess)


def test_windows_has_no_service_control_left_for_easytier():
    assert not hasattr(WindowsPlatform, "easytier_join")
    assert not hasattr(windows_module, "SERVICE_REFUSALS")


# --- the clipboard ---


class FakeClipboardLibraries:
    """user32 and kernel32 as far as a clipboard read reaches them.

    Attributes:
        calls: Every call, in order.
    """

    def __init__(self, text, *, is_open=True):
        self.calls = []
        self._buffer = None if text is None else ctypes.create_unicode_buffer(text)
        self._is_open = is_open
        self.user32 = self
        self.kernel32 = self

    def OpenClipboard(self, owner):
        self.calls.append(("OpenClipboard", owner))
        return 1 if self._is_open else 0

    def GetClipboardData(self, kind):
        self.calls.append(("GetClipboardData", kind))
        return 77 if self._buffer is not None else None

    def GlobalLock(self, handle):
        self.calls.append(("GlobalLock", handle))
        return ctypes.addressof(self._buffer)

    def GlobalUnlock(self, handle):
        self.calls.append(("GlobalUnlock", handle))
        return 1

    def CloseClipboard(self):
        self.calls.append(("CloseClipboard",))
        return 1

    def EmptyClipboard(self):
        self.calls.append(("EmptyClipboard",))
        return 1

    def GlobalAlloc(self, flags, size):
        self.calls.append(("GlobalAlloc", flags, size))
        self._buffer = ctypes.create_string_buffer(size)
        return 88

    def GlobalFree(self, handle):
        self.calls.append(("GlobalFree", handle))
        return None

    def SetClipboardData(self, kind, handle):
        self.calls.append(("SetClipboardData", kind, handle))
        self.written = ctypes.wstring_at(ctypes.addressof(self._buffer))
        return handle


def clipboard_api(monkeypatch, libraries):
    from neutrino_client.platforms.windows import _WindowsApi

    def loaded():
        return libraries

    monkeypatch.setattr(windows_module.win32, "libraries", loaded)
    return _WindowsApi.__new__(_WindowsApi)


def test_the_clipboard_is_read_through_the_win32_seam():
    class ClipboardWin32(FakeWin32):
        def clipboard_text(self):
            return "echo hi"

    fake = ClipboardWin32()

    assert WindowsPlatform(win32=fake).read_clipboard() == "echo hi"


def test_the_clipboards_unicode_text_is_read_and_the_clipboard_closed(monkeypatch):
    libraries = FakeClipboardLibraries("ls -la ~/文档")
    api = clipboard_api(monkeypatch, libraries)

    assert api.clipboard_text() == "ls -la ~/文档"
    assert libraries.calls == [
        ("OpenClipboard", None),
        ("GetClipboardData", 13),
        ("GlobalLock", 77),
        ("GlobalUnlock", 77),
        ("CloseClipboard",),
    ]


def test_a_clipboard_without_text_reads_empty(monkeypatch):
    libraries = FakeClipboardLibraries(None)
    api = clipboard_api(monkeypatch, libraries)

    assert api.clipboard_text() == ""
    assert libraries.calls[-1] == ("CloseClipboard",)


def test_a_clipboard_another_program_holds_is_an_os_error(monkeypatch):
    libraries = FakeClipboardLibraries("x", is_open=False)
    api = clipboard_api(monkeypatch, libraries)

    with pytest.raises(OSError):
        api.clipboard_text()
    assert libraries.calls == [("OpenClipboard", None)]


def test_the_clipboard_is_written_through_the_win32_seam():
    class ClipboardWin32(FakeWin32):
        def set_clipboard_text(self, text):
            self.written = text

    fake = ClipboardWin32()

    WindowsPlatform(win32=fake).write_clipboard("dir")

    assert fake.written == "dir"


def test_the_clipboards_unicode_text_is_written_and_the_clipboard_closed(monkeypatch):
    libraries = FakeClipboardLibraries(None)
    api = clipboard_api(monkeypatch, libraries)

    api.set_clipboard_text("cd ~/文档")

    assert libraries.written == "cd ~/文档"
    names = [call[0] for call in libraries.calls]
    assert names == [
        "OpenClipboard",
        "EmptyClipboard",
        "GlobalAlloc",
        "GlobalLock",
        "GlobalUnlock",
        "SetClipboardData",
        "CloseClipboard",
    ]
    assert libraries.calls[2][1] == 0x0002


def test_a_clipboard_another_program_holds_refuses_the_write(monkeypatch):
    libraries = FakeClipboardLibraries(None, is_open=False)
    api = clipboard_api(monkeypatch, libraries)

    with pytest.raises(OSError):
        api.set_clipboard_text("x")
    assert libraries.calls == [("OpenClipboard", None)]


def script_of(command):
    """The PowerShell script an encoded command carries."""
    import base64

    assert command[-2] == "-EncodedCommand"
    return base64.b64decode(command[-1]).decode("utf-16-le")


def test_the_adapter_gets_its_address_with_no_gateway_and_no_dns(monkeypatch):
    monkeypatch.setenv("SystemRoot", "C:\\Windows")
    command = windows_module.files_adapter_command()
    script = script_of(command)

    assert command[0] == os.path.join(
        "C:\\Windows", "System32", "WindowsPowerShell", "v1.0", "powershell.exe"
    )
    assert command[1:6] == [
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy",
        "Bypass",
        "-EncodedCommand",
    ]
    assert "$alias = 'neutrino_files'" in script
    assert "AddSeconds(15)" in script
    assert "$adapter.Status -eq 'Up'" in script
    assert "-InterfaceMetric 9999" in script
    assert "-IPAddress '198.19.255.1'" in script  # scan: allow
    assert "-PrefixLength 24 -PolicyStore ActiveStore" in script
    assert "-RegisterThisConnectionsAddress $false" in script
    assert "-ResetServerAddresses" in script
    assert "DefaultGateway" not in script and "NextHop" not in script
    assert "@" not in script.replace("@{", "")


def test_giving_the_adapter_its_address_runs_the_script(platform, monkeypatch):
    recorder = CommandRecorder([completed()])
    monkeypatch.setattr(windows_module, "run_quietly", recorder)

    platform.configure_files_adapter()

    assert recorder.commands == [windows_module.files_adapter_command()]


def test_an_adapter_that_refuses_says_what_failed(platform, monkeypatch):
    recorder = CommandRecorder(
        [completed(returncode=1, stdout="the adapter neutrino_files is not up\r\n")]
    )
    monkeypatch.setattr(windows_module, "run_quietly", recorder)

    with pytest.raises(OSError) as raised:
        platform.configure_files_adapter()

    assert str(raised.value) == "the adapter neutrino_files is not up"


def test_a_script_that_runs_out_its_time_is_an_os_error(platform, monkeypatch):
    def hang(command, **kwargs):
        raise windows_module.subprocess.TimeoutExpired(command, 60)

    monkeypatch.setattr(windows_module, "run_quietly", hang)

    with pytest.raises(OSError) as raised:
        platform.configure_files_adapter()

    assert "PowerShell did not finish" in str(raised.value)


class FilesPeerWin32(FakeWin32):
    """The identity seam plus the pipe's client process and process waits."""

    def __init__(self):
        super().__init__(account="Bob")
        self.ended = set()
        self.closed = []
        self.images = {}
        self.unreadable = set()

    def pipe_client_process_id(self, handle):
        self.calls.append(("pipe_client_process_id", handle))
        return 5100

    def open_process_to_wait(self, pid):
        if pid == 0:
            raise OSError("no such process")
        return 900 + pid

    def is_waitable_running(self, handle):
        return handle not in self.ended

    def process_image_path(self, handle):
        if handle in self.unreadable:
            raise OSError(5, "Access is denied")
        return self.images.get(handle, "C:\\Windows\\System32\\notepad.exe")

    def close_handle(self, handle):
        self.closed.append(handle)


class PipePeer:
    pipe_handle = 77


def test_a_daemon_pipes_peer_is_its_account_and_process():
    platform = WindowsPlatform(win32=FilesPeerWin32())

    assert platform.daemon_peer(PipePeer()) == {
        "account": "Bob",
        "pid": 5100,
        "uid": -1,
    }


def test_another_accounts_client_is_its_own_pipe():
    platform = WindowsPlatform(win32=FilesPeerWin32())

    assert (
        platform.control_socket_path_of("lab user")
        == "\\\\.\\pipe\\neutrino_client_lab_user"
    )


def test_a_watched_process_runs_until_it_ends_and_its_handle_closes_once():
    api = FilesPeerWin32()
    watch = WindowsPlatform(win32=api).watch_process(5100)

    assert watch.is_running() is True
    api.ended.add(6000)
    assert watch.is_running() is False
    watch.close()
    watch.close()

    assert api.closed == [6000]
    assert watch.is_running() is False


def test_a_process_that_cannot_be_opened_is_an_os_error():
    with pytest.raises(OSError):
        WindowsPlatform(win32=FilesPeerWin32()).watch_process(0)


@pytest.fixture
def installed(monkeypatch, tmp_path):
    """The folder of the installed client's programs, both of them there."""
    folder = tmp_path / "Neutrino" / "client"
    folder.mkdir(parents=True)
    for name in ("nclient.exe", "nclientw.exe"):
        (folder / name).write_bytes(b"MZ")
    monkeypatch.setattr(
        windows_module.bundled, "package_parent_dir", lambda: str(folder)
    )
    return folder


def test_the_clients_programs_are_both_exes_beside_the_package(installed):
    platform = WindowsPlatform(win32=FilesPeerWin32())

    assert platform.client_programs() == [
        str(installed / "nclient.exe"),
        str(installed / "nclientw.exe"),
    ]
    os.unlink(installed / "nclient.exe")
    assert platform.client_programs() == [str(installed / "nclientw.exe")]


def test_a_process_is_the_client_only_when_its_image_is_an_installed_program(
    installed, tmp_path
):
    api = FilesPeerWin32()
    copy = tmp_path / "nclient.exe"
    copy.write_bytes(b"MZ")
    api.images = {
        6000: str(installed / "nclientw.exe"),
        6001: str(installed / "nclient.exe"),
        6002: str(copy),
        6003: str(installed / "python.exe"),
    }
    platform = WindowsPlatform(win32=api)

    found = [
        platform.watch_process(pid).is_client_program()
        for pid in (5100, 5101, 5102, 5103, 5104)
    ]

    assert found == [True, True, False, False, False]


def test_an_image_path_is_compared_as_windows_compares_paths(installed, monkeypatch):
    api = FilesPeerWin32()
    api.images = {6000: str(installed / "NCLIENTW.EXE")}
    monkeypatch.setattr(windows_module.os.path, "normcase", lambda path: path.lower())

    assert WindowsPlatform(win32=api).watch_process(5100).is_client_program() is True


def test_an_image_windows_refuses_to_name_is_an_os_error(installed):
    api = FilesPeerWin32()
    api.unreadable.add(6000)
    watch = WindowsPlatform(win32=api).watch_process(5100)

    with pytest.raises(OSError):
        watch.is_client_program()
    watch.close()
    assert watch.is_client_program() is False


def test_a_machine_without_the_installed_client_has_no_client_program(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        windows_module.bundled, "package_parent_dir", lambda: str(tmp_path)
    )
    api = FilesPeerWin32()
    api.images = {6000: str(tmp_path / "nclient.exe")}
    platform = WindowsPlatform(win32=api)

    assert platform.client_programs() == []
    assert platform.watch_process(5100).is_client_program() is False


def test_the_relaunch_task_runs_the_windowed_program_limited_and_signed_in_only():
    command = windows_module.relaunch_task_command(
        "NeutrinoClientRelaunch_alice",
        "C:\\Program Files\\Neutrino\\client\\nclientw.exe",
    )

    assert command == [
        "schtasks",
        "/create",
        "/tn",
        "NeutrinoClientRelaunch_alice",
        "/tr",
        '"C:\\Program Files\\Neutrino\\client\\nclientw.exe" gui --hidden',
        "/sc",
        "once",
        "/st",
        "00:00",
        "/rl",
        "limited",
        "/it",
        "/f",
    ]
    assert "/ru" not in command and "highest" not in command


def test_an_upgrade_quit_registers_this_accounts_task(platform, monkeypatch, tmp_path):
    (tmp_path / "nclientw.exe").write_text("")
    monkeypatch.setattr(windows_module.sys, "executable", str(tmp_path / "nclient.exe"))
    recorder = CommandRecorder([completed()])
    monkeypatch.setattr(windows_module, "run_quietly", recorder)

    assert platform.register_relaunch() is True

    (command,) = recorder.commands
    assert command[:4] == ["schtasks", "/create", "/tn", "NeutrinoClientRelaunch_alice"]
    assert str(tmp_path / "nclientw.exe") in command[5]


def test_a_checkout_with_no_windowed_program_registers_nothing(
    platform, monkeypatch, tmp_path
):
    monkeypatch.setattr(windows_module.sys, "executable", str(tmp_path / "python.exe"))
    recorder = CommandRecorder()
    monkeypatch.setattr(windows_module, "run_quietly", recorder)

    assert platform.register_relaunch() is False
    assert recorder.commands == []


def test_a_task_schtasks_refuses_is_an_os_error(platform, monkeypatch, tmp_path):
    (tmp_path / "nclientw.exe").write_text("")
    monkeypatch.setattr(windows_module.sys, "executable", str(tmp_path / "nclient.exe"))
    recorder = CommandRecorder(
        [completed(returncode=1, stderr="ERROR: Access is denied.")]
    )
    monkeypatch.setattr(windows_module, "run_quietly", recorder)

    with pytest.raises(OSError, match="Access is denied"):
        platform.register_relaunch()


def test_a_starting_client_deletes_its_task(platform, monkeypatch):
    recorder = CommandRecorder([completed(returncode=1)])
    monkeypatch.setattr(windows_module, "run_quietly", recorder)

    platform.forget_relaunch()

    assert recorder.commands == [
        ["schtasks", "/delete", "/tn", "NeutrinoClientRelaunch_alice", "/f"]
    ]


# --- a drive in File Explorer ---


def test_a_drive_letter_opens_at_its_root_in_file_explorer(monkeypatch):
    opened = []
    monkeypatch.setattr(windows_module.os, "startfile", opened.append, raising=False)

    WindowsPlatform(win32=FakeWin32()).open_folder(location="Z:")

    assert opened == ["Z:\\"]


def test_a_drive_the_shell_cannot_open_is_an_os_error(monkeypatch):
    def refuse(path):
        raise OSError(2, "The system cannot find the path specified", path)

    monkeypatch.setattr(windows_module.os, "startfile", refuse, raising=False)

    with pytest.raises(OSError):
        WindowsPlatform(win32=FakeWin32()).open_folder(location="Z:")


# --- the update ---


class ElevatedWin32(FakeWin32):
    """The seam's elevated start, scripted: an exit code or a refusal."""

    def __init__(self, *, exit_code=0, error=None):
        super().__init__()
        self.exit_code = exit_code
        self.error = error
        self.started = []

    def run_elevated(self, program, parameters):
        self.started.append((program, parameters))
        if self.error is not None:
            raise self.error
        return self.exit_code


@pytest.mark.parametrize("exit_code", [0, 3010])
def test_an_update_runs_msiexec_elevated_as_install_ps1_runs_it(exit_code):
    api = ElevatedWin32(exit_code=exit_code)

    WindowsPlatform(win32=api).install_update("C:\\Temp\\u\\client.msi", kind="msi")

    assert api.started == [
        ("msiexec.exe", '/i "C:\\Temp\\u\\client.msi" /qn /norestart')
    ]


def test_a_consent_refused_is_declined():
    refused = OSError(13, "The operation was canceled by the user")
    refused.winerror = 1223
    api = ElevatedWin32(error=refused)

    with pytest.raises(windows_module.ClientUpdateError) as caught:
        WindowsPlatform(win32=api).install_update("C:\\u.msi", kind="msi")

    assert caught.value.code == "update_declined"


def test_msiexec_ending_in_an_error_names_its_code():
    api = ElevatedWin32(exit_code=1603)

    with pytest.raises(windows_module.ClientUpdateError) as caught:
        WindowsPlatform(win32=api).install_update("C:\\u.msi", kind="msi")

    assert caught.value.code == "update_install_failed"
    assert caught.value.params == {"exit_code": 1603}


def test_msiexec_that_cannot_start_is_an_install_failure():
    api = ElevatedWin32(error=OSError(2, "not found"))

    with pytest.raises(windows_module.ClientUpdateError) as caught:
        WindowsPlatform(win32=api).install_update("C:\\u.msi", kind="msi")

    assert caught.value.params == {"exit_code": -1}


def test_netbird_answers_on_a_pipe_of_its_own_and_starts_on_demand():
    subject = WindowsPlatform(win32=FakeDaemonWin32())

    assert subject.netbird_daemon_address() == "npipe://neutrino_client_netbird"
    assert subject.secure_netbird_socket_dir() is None
    (start,) = subject.netbird_service_commands(True)
    (stop,) = subject.netbird_service_commands(False)
    assert start[-1] == "Start-Service -Name NeutrinoClientNetbird"
    assert stop[-1] == "Stop-Service -Name NeutrinoClientNetbird"
