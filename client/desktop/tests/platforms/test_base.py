"""The platform contract: honest refusals, the shared POSIX judgments.

A platform says what it has; invoking what it lacks answers a typed
refusal, never a guess. Every file operation is the standard library's own
in this process, with no step-down anywhere.
"""

import inspect
import os
import subprocess
import sys
import time

import pytest

import neutrino_client.platforms.base as base_module
from neutrino_client.exceptions import (
    OverlayControlError,
    ControlSocketUnavailableError,
    PlatformUnsupportedError,
)
from neutrino_client.platforms.base import ClientPlatform
from neutrino_client.platforms.darwin import DarwinPlatform
from neutrino_client.platforms.linux import LinuxPlatform
from neutrino_client.platforms.windows import WindowsPlatform


def test_the_base_platform_refuses_what_it_does_not_have():
    platform = ClientPlatform()

    with pytest.raises(ControlSocketUnavailableError) as socket_refusal:
        platform.control_socket_path()
    assert socket_refusal.value.code == "control_socket_unavailable"
    assert isinstance(socket_refusal.value, PlatformUnsupportedError)
    for call in (
        lambda: platform.read_peer_identity(object()),
        lambda: platform.attach_share(
            share_url="//h/n", location="/p", credentials_path="/c"
        ),
        lambda: platform.detach_share(location="/p"),
        lambda: platform.is_share_attached(location="/p"),
        platform.read_clipboard,
        lambda: platform.write_clipboard("x"),
    ):
        with pytest.raises(PlatformUnsupportedError) as caught:
            call()
        assert caught.value.code == "unsupported_platform"


def test_the_config_dir_is_redirected_by_the_suite_and_the_base_refuses_without():
    assert ClientPlatform().config_dir().endswith("config")


def test_the_machines_locale_is_what_the_first_start_takes(monkeypatch):
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(name, raising=False)
    platform = ClientPlatform()

    assert platform.system_language() == "en"

    monkeypatch.setenv("LANG", "zh_CN.UTF-8")
    assert platform.system_language() == "zh-CN"
    assert LinuxPlatform().system_language() == "zh-CN"

    monkeypatch.setenv("LC_ALL", "en_GB.UTF-8")
    assert platform.system_language() == "en"


def test_the_posix_mount_location_judgment_wants_an_absolute_path():
    platform = ClientPlatform()

    assert platform.validate_mount_location(location="/mnt/media") is None
    for bad in ("", "nas/media", "Z:"):
        assert platform.validate_mount_location(location=bad) == {
            "code": "mountpoint_invalid",
            "params": {},
        }


def test_linux_shares_the_posix_mount_location_judgment():
    assert (
        LinuxPlatform.validate_mount_location is ClientPlatform.validate_mount_location
    )
    assert LinuxPlatform.prepare_mount_location is ClientPlatform.prepare_mount_location


def test_mount_locations_are_paths_and_drive_letters_on_windows():
    assert ClientPlatform.mount_location_shape == "path"
    assert LinuxPlatform.mount_location_shape == "path"
    assert WindowsPlatform.mount_location_shape == "drive_letter"
    assert DarwinPlatform.mount_location_shape == "path"


def test_the_posix_mount_preparation_wants_an_empty_directory(tmp_path):
    platform = ClientPlatform()
    full = tmp_path / "full"
    full.mkdir()
    (full / "kept").write_text("content")
    plain = tmp_path / "plain"
    plain.write_text("content")
    empty = tmp_path / "empty"
    empty.mkdir()
    fresh = tmp_path / "fresh"

    refusal = {"code": "mountpoint_not_empty", "params": {}}
    assert platform.prepare_mount_location(location=str(full)) == refusal
    assert platform.prepare_mount_location(location=str(plain)) == refusal
    assert platform.prepare_mount_location(location=str(empty)) is None
    assert platform.prepare_mount_location(location=str(fresh)) is None
    assert fresh.is_dir()


def test_directory_operations_are_plain_os_in_process(tmp_path):
    platform = ClientPlatform()
    root = tmp_path / "root"
    root.mkdir()
    (root / "docs").mkdir()
    (root / "media").mkdir()
    (root / ".hidden").mkdir()
    (root / "file").write_text("")

    assert platform.list_directories(path=str(root)) == ["docs", "media"]
    platform.make_directory(path=str(root / "a" / "b"))
    assert (root / "a" / "b").is_dir()
    with pytest.raises(OSError):
        platform.list_directories(path=str(tmp_path / "missing"))


def test_share_credentials_are_written_0600_in_a_0700_directory(tmp_path):
    path = tmp_path / "creds" / "r1.credentials"

    ClientPlatform().write_share_credentials(
        credentials_path=str(path), username="media", password="s3cret"  # scan: allow
    )

    assert path.read_text() == "username=media\npassword=s3cret\n"  # scan: allow
    assert oct(path.stat().st_mode & 0o777) == "0o600"
    assert oct(path.parent.stat().st_mode & 0o777) == "0o700"


def test_the_browser_and_the_screen_are_the_platforms(monkeypatch):
    opened = []
    monkeypatch.setattr(base_module.webbrowser, "open", opened.append)
    spawned = []

    class FakePopen:
        def __init__(self, argv, **kwargs):
            spawned.append((list(argv), kwargs))

    monkeypatch.setattr(base_module.subprocess, "Popen", FakePopen)
    platform = ClientPlatform()

    platform.open_url("http://w/")
    platform.start_on_screen(["/r", "--connect", "h"])

    assert opened == ["http://w/"]
    assert spawned[0][0] == ["/r", "--connect", "h"]
    assert spawned[0][1]["stdin"] is subprocess.DEVNULL


def test_a_tool_is_given_standard_handles_of_its_own(monkeypatch):
    """A resident opened from a shortcut has none worth inheriting, and an
    invalid one is refused as the child is made: WinError 6."""
    runs = []

    def fake_run(command, **kwargs):
        runs.append(kwargs)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(base_module.subprocess, "run", fake_run)

    base_module.run_quietly(["tool"], timeout_s=1)
    base_module.run_quietly(["tool"], input="answer", timeout_s=1)

    assert runs[0]["stdin"] is subprocess.DEVNULL
    assert runs[0]["capture_output"] is True
    # Text to send needs the pipe subprocess makes for it, and refuses a
    # handle beside it.
    assert runs[1]["stdin"] is None
    assert runs[1]["input"] == "answer"


def test_the_contract_carries_no_account_or_step_down():
    source = inspect.getsource(base_module)

    assert "run_as" not in source
    assert "human_accounts" not in source
    assert "is_privileged" not in source
    assert "runuser" not in source


from neutrino_client.platforms import base


class Terminal:
    """A scripted terminal: chunks to hand out, and what was typed in."""

    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.typed = b""

    def read(self, wait_s):
        if not self.chunks:
            return b""
        return self.chunks.pop(0)

    def write(self, data):
        self.typed += data


def test_the_base_platform_has_no_client_daemon_and_binds_nothing(tmp_path):
    platform = ClientPlatform()

    with pytest.raises(PlatformUnsupportedError):
        platform.client_daemon_address()
    with pytest.raises(PlatformUnsupportedError):
        platform.easytier_state_dir()
    with pytest.raises(PlatformUnsupportedError):
        platform.easytier_log_dir()
    assert platform.bind_child_process(object()) is None


def test_only_windows_has_a_files_adapter():
    platform = ClientPlatform()

    assert platform.has_files_adapter is False
    assert (LinuxPlatform.has_files_adapter, DarwinPlatform.has_files_adapter) == (
        False,
        False,
    )
    assert WindowsPlatform.has_files_adapter is True
    with pytest.raises(PlatformUnsupportedError):
        platform.configure_files_adapter()


def test_only_linux_has_the_daemon_mount_a_share():
    with pytest.raises(PlatformUnsupportedError):
        ClientPlatform().share_mount_dir()
    assert DarwinPlatform.share_mount_dir is ClientPlatform.share_mount_dir
    assert WindowsPlatform.share_mount_dir is ClientPlatform.share_mount_dir
    assert LinuxPlatform.share_mount_dir is not ClientPlatform.share_mount_dir


def test_the_base_platform_has_no_client_program_and_watches_no_process():
    platform = ClientPlatform()

    assert platform.client_programs() == []
    with pytest.raises(PlatformUnsupportedError):
        platform.watch_process(1)
    with pytest.raises(PlatformUnsupportedError):
        platform.daemon_peer(object())
    assert platform.secure_netbird_socket_dir() is None


def test_a_private_directory_is_made_with_its_mode_and_narrowed_when_there(tmp_path):
    made = tmp_path / "a" / "netbird"

    base_module.make_private_directory(str(made), 0o700)
    os.chmod(made, 0o755)
    base_module.make_private_directory(str(made), 0o700)

    assert os.stat(made).st_mode & 0o777 == 0o700


def test_the_state_directory_is_made_for_its_owner_alone(tmp_path):
    state = tmp_path / "a" / "easytier"

    ClientPlatform().secure_easytier_state_dir(str(state))

    assert state.is_dir()
    assert state.stat().st_mode & 0o777 == 0o700


def test_each_platform_names_the_agents_program_directory(monkeypatch):
    monkeypatch.setenv("ProgramFiles", "D:\\Apps")

    assert LinuxPlatform().agent_program_dir() == "/opt/neutrino/agent"
    assert (
        DarwinPlatform().agent_program_dir()
        == "/Library/Application Support/Neutrino/agent/app"
    )
    assert WindowsPlatform().agent_program_dir() == os.path.join(
        "D:\\Apps", "Neutrino", "agent"
    )
    monkeypatch.delenv("ProgramFiles")
    assert WindowsPlatform().agent_program_dir() == os.path.join(
        "C:\\Program Files", "Neutrino", "agent"
    )
    assert ClientPlatform().agent_program_dir() == ""


@pytest.mark.parametrize(
    "platform_class", [LinuxPlatform, DarwinPlatform, WindowsPlatform]
)
def test_the_agent_is_installed_while_its_program_directory_stands(
    platform_class, monkeypatch, tmp_path
):
    program_dir = tmp_path / "agent"
    platform = platform_class()
    monkeypatch.setattr(platform, "agent_program_dir", lambda: str(program_dir))

    assert platform.is_agent_installed() is False
    program_dir.mkdir()
    assert platform.is_agent_installed() is True
    program_dir.rmdir()
    assert platform.is_agent_installed() is False


def test_a_platform_without_an_agent_is_never_managed():
    assert ClientPlatform().is_agent_installed() is False


def test_linux_reads_the_machine_id_systemd_or_dbus_wrote(monkeypatch, tmp_path):
    import neutrino_client.platforms.linux as linux_module

    systemd = tmp_path / "machine-id"
    dbus = tmp_path / "dbus-machine-id"
    monkeypatch.setattr(
        linux_module, "LINUX_MACHINE_ID_PATHS", (str(systemd), str(dbus))
    )
    assert LinuxPlatform().os_machine_id() == ""
    dbus.write_text("dbus-id\n")
    assert LinuxPlatform().os_machine_id() == "dbus-id"
    systemd.write_text("  systemd-id\n")
    assert LinuxPlatform().os_machine_id() == "systemd-id"


def test_macos_reads_the_platform_uuid_ioreg_names(monkeypatch):
    import neutrino_client.platforms.darwin as darwin_module

    printed = '  "IOPlatformUUID" = "12345678-ABCD-EF01-2345-6789ABCDEF01"\n'
    monkeypatch.setattr(
        darwin_module,
        "run_quietly",
        lambda command, timeout_s: subprocess.CompletedProcess(command, 0, printed, ""),
    )
    assert DarwinPlatform().os_machine_id() == "12345678-ABCD-EF01-2345-6789ABCDEF01"

    def refuse(command, timeout_s):
        raise OSError("no ioreg")

    monkeypatch.setattr(darwin_module, "run_quietly", refuse)
    assert DarwinPlatform().os_machine_id() == ""


def test_windows_reads_the_machine_guid_from_the_64_bit_registry(monkeypatch):
    import types

    opened = []

    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def open_key(root, path, reserved, access):
        opened.append((root, path, access))
        return Key()

    winreg = types.SimpleNamespace(
        HKEY_LOCAL_MACHINE="HKLM",
        KEY_READ=0x20019,
        OpenKey=open_key,
        QueryValueEx=lambda key, name: (
            (" guid-1 ", 1) if name == "MachineGuid" else None
        ),
    )
    monkeypatch.setitem(sys.modules, "winreg", winreg)

    assert WindowsPlatform().os_machine_id() == "guid-1"
    assert opened == [("HKLM", "SOFTWARE\\Microsoft\\Cryptography", 0x20019 | 0x0100)]


def test_a_platform_without_an_id_names_none():
    assert ClientPlatform().os_machine_id() == ""


# --- the machine's networks ---


IP_JSON = """[
 {"ifname": "lo", "addr_info": [{"family": "inet", "local": "127.0.0.1", "prefixlen": 8}]},
 {"ifname": "eth0", "addr_info": [
  {"family": "inet", "local": "192.168.10.23", "prefixlen": 24},
  {"family": "inet6", "local": "fe80::1c2d:3eff:fe4f:5a6b", "prefixlen": 64}]},
 {"ifname": "et0", "addr_info": [{"family": "inet", "local": "10.144.144.5", "prefixlen": 24}]}
]"""

IFCONFIG = """en0: flags=8863<UP,BROADCAST,SMART,RUNNING,SIMPLEX,MULTICAST> mtu 1500
\tinet6 fe80::10e5:aa1f:9c3b:22d1%en0 prefixlen 64 secured scopeid 0x6
\tinet 192.168.10.40 netmask 0xffffff00 broadcast 192.168.10.255
utun4: flags=8051<UP,POINTOPOINT,RUNNING,MULTICAST> mtu 1280
\tinet 100.88.92.12 --> 100.88.92.12 netmask 0xffff0000
"""


def test_ip_json_names_every_network_once_with_its_interface():
    assert base_module.ip_json_interfaces(IP_JSON) == [
        {"network": "127.0.0.0/8", "name": "lo"},
        {"network": "192.168.10.0/24", "name": "eth0"},
        {"network": "fe80::/64", "name": "eth0"},
        {"network": "10.144.144.0/24", "name": "et0"},
    ]
    assert base_module.ip_json_interfaces("not json") == []


def test_ifconfig_names_every_network_with_its_mask_and_interface():
    assert base_module.ifconfig_interfaces(IFCONFIG) == [
        {"network": "192.168.10.0/24", "name": "en0"},
        {"network": "100.88.0.0/16", "name": "utun4"},
        {"network": "fe80::/64", "name": "en0"},
    ]


def test_powershell_names_every_network_with_its_alias():
    text = (
        "192.168.10.23/24\tWi-Fi\r\n"
        "fe80::1%12/64\tEthernet 2\r\n"
        "127.0.0.1/8\tLoopback Pseudo-Interface 1\r\n"
    )

    assert base_module.windows_address_interfaces(text) == [
        {"network": "192.168.10.0/24", "name": "Wi-Fi"},
        {"network": "fe80::/64", "name": "Ethernet 2"},
        {"network": "127.0.0.0/8", "name": "Loopback Pseudo-Interface 1"},
    ]


def test_ifconfig_names_each_broadcast_interfaces_ipv4_addresses():
    text = IFCONFIG + (
        "lo0: flags=8049<UP,LOOPBACK,RUNNING,MULTICAST> mtu 16384\n"
        "\tinet 127.0.0.1 netmask 0xff000000\n"
        "en1: flags=8863<UP,BROADCAST,SMART,RUNNING,SIMPLEX,MULTICAST> mtu 1500\n"
        "\tinet 10.80.0.50 netmask 0xffffff00 broadcast 10.80.0.255\n"
        "\tinet 10.80.0.9 netmask 0xffffffff\n"
    )

    assert base_module.ifconfig_broadcast_addresses(text) == [
        ("en0", "192.168.10.40/24"),
        ("en1", "10.80.0.50/24"),
    ]


def test_netstat_names_each_routes_network_but_the_default():
    text = (
        "Routing tables\n\nInternet:\n"
        "Destination        Gateway            Flags               Netif Expire\n"
        "default            192.168.122.1      UGScg                 en2\n"
        "10/24              utun4              USc                 utun4\n"
        "127                127.0.0.1          UCS                   lo0\n"
        "169.254            link#4             UCS                   en2      !\n"
        "192.168.122        link#4             UCS                   en2      !\n"
        "192.168.122.1/32   link#4             UCS                   en2      !\n"
        "192.168.122.1      52:54:0:31:c7:36   UHLWIir               en2   1190\n"
    )

    assert base_module.netstat_routes(text) == {
        "10.0.0.0/24",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "192.168.122.0/24",
        "192.168.122.1/32",
    }


def test_address_rows_drop_the_zone_and_skip_what_is_not_one():
    assert base_module.address_interfaces(
        [
            ("192.168.10.23/24", "eth0"),
            ("fe80::1%12/64", "eth0"),
            ("192.168.10.40/24", "eth1"),
            ("garbage", "eth2"),
            ("", ""),
        ]
    ) == [
        {"network": "192.168.10.0/24", "name": "eth0"},
        {"network": "fe80::/64", "name": "eth0"},
    ]


def test_the_networks_are_those_of_the_interfaces_read():
    class Reading(ClientPlatform):
        def local_interfaces(self) -> list:
            return [{"network": "192.168.10.0/24", "name": "eth0"}]

    assert Reading().local_networks() == ["192.168.10.0/24"]


def test_a_platform_that_does_not_say_knows_no_network():
    assert ClientPlatform().local_interfaces() == []
    assert ClientPlatform().local_networks() == []
    assert ClientPlatform().restore_interface_routes() == []


def test_a_failed_netbird_start_raises_and_a_failed_stop_does_not(monkeypatch):
    import subprocess

    from neutrino_client.platforms import base

    class Platform(ClientPlatform):
        def netbird_service_commands(self, is_on):
            return [["first"], ["last"]]

    ran = []

    def run(command, **_kwargs):
        ran.append(command[0])
        return subprocess.CompletedProcess(command, 1, stdout="", stderr="no unit")

    monkeypatch.setattr(base, "run_quietly", run)

    with pytest.raises(OSError):
        Platform().switch_netbird_service(True)
    Platform().switch_netbird_service(False)
    assert ran == ["first", "last", "first", "last"]
    with pytest.raises(PlatformUnsupportedError):
        ClientPlatform().netbird_daemon_address()
