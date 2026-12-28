"""How the hub's one service runs its own tailscaled outside Linux."""

from pathlib import Path

import pytest

from neutrino_hub.modules.tailscale import ops, run_part


@pytest.mark.parametrize(
    ("system", "socket", "device", "mode"),
    [
        ("darwin", "/var/run/neutrino/hub/tailscaled.sock", "utun", []),
        (
            "win32",
            r"\\.\pipe\ProtectedPrefix\Administrators\Neutrino\tailscaled_hub",
            "tailscale0",
            ["--windows-mode=dev"],
        ),
    ],
)
def test_tailscaled_runs_on_the_hubs_own_state_socket_and_device(
    monkeypatch, system, socket, device, mode
):
    """tailscaled refuses a Windows pipe outside the administrators' prefix,
    and its dev mode opens the pipe to SYSTEM alone."""
    monkeypatch.setattr("sys.platform", system)
    monkeypatch.setattr(
        ops, "TAILSCALE_SOCKET_PATH", Path("/var/run/neutrino/hub/tailscaled.sock")
    )
    monkeypatch.setattr(run_part, "TAILSCALE_STATE_DIR", Path("/state/tailscale"))

    line = run_part.child_start_lines()["tailscale"]

    assert line.argv[1:] == [
        "--no-logs-no-support",
        f"--state={Path('/state/tailscale/tailscaled.state')}",
        f"--statedir={Path('/state/tailscale')}",
        f"--socket={socket}",
        f"--tun={device}",
        "--port=41641",
        *mode,
    ]
    assert line.env == {"TS_LOGS_DIR": str(Path("/state/tailscale"))}
    assert line.log_name == "tailscaled"


def test_the_linux_unit_runs_tailscaled_without_log_uploads():
    from neutrino_hub.utils.constants import UTILS_DATA_DIR

    text = (UTILS_DATA_DIR / "services" / "neutrino_hub_tailscale.service").read_text()
    start = next(line for line in text.splitlines() if line.startswith("ExecStart="))

    assert " --no-logs-no-support " in start
