"""How the hub's one service runs its own tailscaled outside Linux."""

from pathlib import Path

import pytest

from neutrino_hub.modules.tailscale import ops, run_part


@pytest.mark.parametrize(
    ("system", "socket", "device"),
    [
        ("darwin", "/var/run/neutrino/hub/tailscaled.sock", "utun"),
        ("win32", r"\\.\pipe\neutrino_hub_tailscaled", "tailscale0"),
    ],
)
def test_tailscaled_runs_on_the_hubs_own_state_socket_and_device(
    monkeypatch, system, socket, device
):
    monkeypatch.setattr("sys.platform", system)
    monkeypatch.setattr(
        ops, "TAILSCALE_SOCKET_PATH", Path("/var/run/neutrino/hub/tailscaled.sock")
    )
    monkeypatch.setattr(run_part, "TAILSCALE_STATE_DIR", Path("/state/tailscale"))

    line = run_part.child_start_lines()["tailscale"]

    assert line.argv[1:] == [
        f"--state={Path('/state/tailscale/tailscaled.state')}",
        f"--statedir={Path('/state/tailscale')}",
        f"--socket={socket}",
        f"--tun={device}",
        "--port=41641",
    ]
    assert line.env == {"TS_LOGS_DIR": str(Path("/state/tailscale"))}
    assert line.log_name == "tailscaled"
