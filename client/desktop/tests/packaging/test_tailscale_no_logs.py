"""The client's tailscaled uploads no log to Tailscale: every system starts it
with ``--no-logs-no-support``. Windows' child command is pinned in
``tests/platforms/test_windows.py``."""

from importlib import resources
from pathlib import Path

import tailscale_payload


def test_the_linux_unit_starts_tailscaled_with_no_log_upload():
    unit = (
        resources.files("neutrino_client")
        .joinpath("data/services/neutrino_client_tailscale.service")
        .read_text()
    )

    (start,) = [line for line in unit.splitlines() if line.startswith("ExecStart=")]
    assert start.split()[-1] == "--no-logs-no-support"


def test_the_macos_daemon_starts_tailscaled_with_no_log_upload():
    (daemon,) = tailscale_payload.darwin_daemons(
        Path("/Applications/Neutrino.app/Contents"), "/Library/Logs/Neutrino/client"
    )

    command = daemon["program_arguments"][-1]
    assert command.split("exec ", 1)[1].split()[-1] == "--no-logs-no-support"
