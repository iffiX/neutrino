"""What the hub's Tailscale tells a client to join with."""

import json

import pytest

from neutrino_hub.modules.tailscale import overlay_part
from neutrino_hub.modules.tailscale.ops import TailscaleStatus, parse_status
from tests.modules.tailscale.test_ops import RUNNING_STATUS

MATERIAL = {
    "provider": "tailscale",
    "tailnet": "tail1234.ts.net",
    "fqdn": "hub.tail1234.ts.net",
    "hub_address": "100.101.102.103",
    "hub_network": "100.101.102.103/32",
}


class _Configured:
    is_configured = True


class _Reader:
    status = None

    def survey(self):
        return _Reader.status


@pytest.fixture
def part(monkeypatch, tmp_path):
    monkeypatch.setattr(overlay_part, "read_tailscale", lambda: _Configured())
    monkeypatch.setattr(overlay_part, "TailscaleStatusReader", _Reader)
    monkeypatch.setattr(overlay_part, "TAILSCALE_STATE_DIR", tmp_path)
    return overlay_part.TailscaleOverlayPart()


def test_a_running_daemon_names_its_tailnet_and_address(part):
    _Reader.status = parse_status(json.dumps(RUNNING_STATUS))

    assert part.material() == MATERIAL


@pytest.mark.parametrize(
    "status",
    [
        TailscaleStatus(is_installed=False),
        TailscaleStatus(is_installed=True, backend_state="NoState"),
        TailscaleStatus(is_installed=True, backend_state="Starting"),
    ],
)
def test_a_restarting_daemon_keeps_what_it_last_ran_with(part, status):
    """A state without the tailnet withdraws it from every client using it."""
    _Reader.status = parse_status(json.dumps(RUNNING_STATUS))
    part.material()

    _Reader.status = status

    assert part.material() == MATERIAL


@pytest.mark.parametrize("state", ["NeedsLogin", "NeedsMachineAuth"])
def test_a_daemon_without_a_node_names_no_tailnet(part, state):
    _Reader.status = parse_status(json.dumps(RUNNING_STATUS))
    part.material()

    _Reader.status = TailscaleStatus(is_installed=True, backend_state=state)

    assert part.material() is None


def test_a_daemon_that_never_ran_names_no_tailnet(part):
    _Reader.status = TailscaleStatus(is_installed=False)

    assert part.material() is None
