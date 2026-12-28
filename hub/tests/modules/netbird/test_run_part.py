"""How the hub's one service runs its own NetBird daemon outside Linux."""

import stat
from pathlib import Path

import pytest

from neutrino_hub.modules.netbird import run_part


@pytest.mark.parametrize(
    ("system", "address"),
    [
        ("darwin", "unix:///var/run/neutrino/hub/netbird/netbird.sock"),
        ("win32", "tcp://127.0.0.1:41732"),
    ],
)
def test_netbird_runs_on_the_hubs_own_address_and_log(monkeypatch, system, address):
    monkeypatch.setattr("sys.platform", system)
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_RUNTIME_ROOT", Path("/var/run/neutrino/hub")
    )
    monkeypatch.setattr(run_part, "NETBIRD_HUB_STATE_DIR", Path("/state/netbird"))
    monkeypatch.setattr(run_part, "UTILS_LOG_ROOT", Path("/log"))

    line = run_part.child_start_lines()["netbird"]

    assert line.argv[1:] == [
        "service",
        "run",
        "--config",
        str(Path("/state/netbird/config.json")),
        "--log-file",
        str(Path("/log/netbird.log")),
        "--daemon-addr",
        address,
    ]
    assert line.log_name == "netbird_console"


def test_the_socket_folder_is_roots_alone(monkeypatch, tmp_path):
    """NetBird opens its socket to every account."""
    monkeypatch.setattr("sys.platform", "darwin")
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_RUNTIME_ROOT", tmp_path)
    (tmp_path / "netbird").mkdir(mode=0o755)

    run_part.ensure_socket_folder()

    assert stat.S_IMODE((tmp_path / "netbird").stat().st_mode) == 0o700


def test_a_windows_address_needs_no_folder(monkeypatch, tmp_path):
    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setattr("neutrino_hub.utils.constants.UTILS_RUNTIME_ROOT", tmp_path)

    run_part.ensure_socket_folder()

    assert list(tmp_path.iterdir()) == []


def test_the_linux_unit_puts_the_socket_in_the_folder_it_makes():
    from neutrino_hub.utils.constants import UTILS_DATA_DIR

    text = (UTILS_DATA_DIR / "services" / "neutrino_hub_netbird.service").read_text()

    assert (
        "ExecStartPre=/usr/bin/install -d -m 0700 /run/neutrino/hub/netbird\n" in text
    )
    assert " --daemon-addr unix:///run/neutrino/hub/netbird/netbird.sock " in text


def test_every_netbird_command_names_the_hubs_socket_on_linux(monkeypatch):
    from neutrino_hub.modules.netbird import ops

    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_RUNTIME_ROOT", Path("/run/neutrino/hub")
    )

    assert ops.netbird_command("status")[-2:] == [
        "--daemon-addr",
        "unix:///run/neutrino/hub/netbird/netbird.sock",
    ]
