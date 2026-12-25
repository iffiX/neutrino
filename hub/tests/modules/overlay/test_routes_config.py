"""Each virtual network's routes switch as config/overlay/routes.json keeps it:
off until turned on, and a key the engine table does not name dropped."""

from neutrino_hub.modules.overlay.routes_config import (
    OverlayRoutesConfig,
    read_routes,
    write_routes,
)


def test_every_switch_is_off_with_no_file(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)

    assert read_routes().accepted == []


def test_a_switch_turned_on_is_stored_and_read_back(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    config = OverlayRoutesConfig()
    config.set_accepted("tailscale", True)
    config.set_accepted("netbird", True)
    config.set_accepted("netbird", False)

    write_routes(config)

    assert read_routes().accepted == ["tailscale"]
    assert read_routes().to_dict()["easytier"] == {"is_routes_accepted": False}


def test_a_key_no_engine_has_is_dropped():
    config = OverlayRoutesConfig.from_dict(
        {
            "wireguard": {"is_routes_accepted": True},
            "easytier": {"is_routes_accepted": "yes"},
        }
    )

    assert config.accepted == []
