"""The Access page's list as config/overlay/access.json stores it.

A hub with no file derives the list from what is on or has settings stored,
in the order of the ways in; a stored list keeps its own order, and a way in
that is on joins the end of it.
"""

import json

import pytest

from neutrino_hub.modules.easytier.config import EasyTierConfig
from neutrino_hub.modules.easytier.ops import EASYTIER_CONFIG_NAME
from neutrino_hub.modules.frp.config import (
    FrpConfig,
    FrpServerConfig,
    write_frp,
    write_frps,
)
from neutrino_hub.modules.frp.constants import (
    FRP_CHMLFRP,
    FRP_OPENFRP,
    FRP_SAKURAFRP,
    FRP_SERVER,
)
from neutrino_hub.modules.overlay.access_config import (
    OverlayAccessConfig,
    added_access,
    derived_access,
    read_access,
    write_access,
)
from neutrino_hub.modules.overlay.constants import (
    OVERLAY_DIRECT,
    OVERLAY_EASYTIER,
    OVERLAY_NETBIRD,
    OVERLAY_RELAY,
)
from neutrino_hub.modules.overlay.direct_config import (
    OverlayDirectConfig,
    write_direct,
)
from neutrino_hub.modules.overlay.relay_config import (
    OverlayRelayConfig,
    write_relay,
)
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.utils.json_file import write_config


@pytest.fixture
def config_dir(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    return tmp_path


def network(*rows: dict) -> RouterNetworkConfig:
    return RouterNetworkConfig.from_dict({"mode": "router", "overlays": list(rows)})


def test_a_new_hub_has_an_empty_list(config_dir):
    assert read_access() is None
    assert derived_access(network()).added == []


def test_an_upgraded_hub_lists_what_is_on_or_stored_in_the_ways_order(config_dir):
    write_frp(FrpConfig(vendor=FRP_OPENFRP, credential_sealed={"box": "x"}))
    write_direct(OverlayDirectConfig(public_host="hub.example.org"))
    write_relay(OverlayRelayConfig(is_enabled=True))

    derived = derived_access(
        network({"provider": OVERLAY_NETBIRD, "is_enabled": True})
    ).added

    assert derived == [OVERLAY_NETBIRD, OVERLAY_RELAY, OVERLAY_DIRECT, FRP_OPENFRP]


def test_an_own_frp_server_or_a_chmlfrp_tunnel_stored_lists_them(config_dir):
    write_frps(FrpServerConfig(host="frp.example.net"))
    write_frp(FrpConfig(vendor=FRP_CHMLFRP, tunnel_id="73001"))

    assert derived_access(network()).added == [FRP_SERVER, FRP_CHMLFRP]


def test_an_engine_turned_off_with_nothing_stored_is_not_listed(config_dir):
    derived = derived_access(
        network({"provider": OVERLAY_NETBIRD, "is_enabled": False})
    ).added

    assert derived == []


def test_a_stored_easytier_network_lists_easytier(config_dir):
    write_config(EASYTIER_CONFIG_NAME, EasyTierConfig(network_name="home").to_dict())

    assert derived_access(network()).added == [OVERLAY_EASYTIER]


def test_a_stored_list_keeps_its_order(config_dir):
    write_access(OverlayAccessConfig(added=[FRP_SAKURAFRP, OVERLAY_NETBIRD]))

    assert added_access(network(), set()).added == [FRP_SAKURAFRP, OVERLAY_NETBIRD]


def test_a_way_in_that_is_on_joins_the_end_of_the_list(config_dir):
    write_access(OverlayAccessConfig(added=[FRP_SAKURAFRP]))

    added = added_access(network(), {OVERLAY_DIRECT}).added

    assert added == [FRP_SAKURAFRP, OVERLAY_DIRECT]


def test_a_stored_empty_list_is_not_derived_again(config_dir):
    write_direct(OverlayDirectConfig(public_host="hub.example.org"))
    write_access(OverlayAccessConfig(added=[]))

    assert added_access(network(), set()).added == []


def test_an_unknown_or_repeated_key_is_dropped(config_dir):
    (config_dir / "overlay").mkdir(exist_ok=True)
    (config_dir / "overlay" / "access.json").write_text(
        json.dumps({"added": ["direct", "tailscale", "direct", "relay"]})
    )

    assert read_access().added == [OVERLAY_DIRECT, OVERLAY_RELAY]


def test_a_file_that_does_not_read_is_derived(config_dir):
    (config_dir / "overlay").mkdir(exist_ok=True)
    (config_dir / "overlay" / "access.json").write_text('{"added": "direct"}')

    assert read_access() is None
