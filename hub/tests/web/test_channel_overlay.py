"""The overlays' join material, read from what the box stores and runs.

NetBird hands its kept setup key, its management plane and the hub's overlay
name; EasyTier in manual mode its network name, its secret and the uplink
address its engine listens on, and in console mode the console's address and
secure mode; both EasyTier shapes name the hub's own overlay address. No
overlay, no kept key, no network, no address, no console address and a
locked vault each read as none. Two overlays running hand two objects,
NetBird's first.
"""

import json

import pytest

from neutrino_hub.modules.clients.permissions import ClientPermission
from neutrino_hub.modules.easytier.config import EasyTierConfig
from neutrino_hub.modules.easytier.ops import EASYTIER_CONFIG_NAME, EasyTierInstance
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.utils.json_file import write_config
from neutrino_hub.web import channel_overlay
from neutrino_hub.modules.tailscale.ops import parse_status
from tests.conftest import unlock_vault
from tests.modules.tailscale.test_ops import RUNNING_STATUS

SETUP_KEY = "A1B2C3D4-0000-4000-8000-000000000000"  # scan: allow
CONSOLE = "tcp://et-web.console.easytier.net:22020/etk_example"  # scan: allow


class FakeRuntime:
    def __init__(self, *providers: str):
        overlays = [
            {"provider": provider} for provider in providers if provider != "none"
        ]
        self._network = RouterNetworkConfig.from_dict(
            {
                "mode": "router",
                "interfaces": [
                    {
                        "name": "enp1s0",
                        "role": "lan",
                        "lan": {"address": "192.168.100.1", "prefix_len": 24},
                    },
                    {"name": "enp2s0", "role": "wan"},
                ],
                "overlays": overlays,
            }
        )

    def network(self) -> RouterNetworkConfig:
        return self._network


class FakeReader:
    def survey(self):
        from neutrino_hub.modules.netbird.ops import NetbirdState

        return NetbirdState(
            is_installed=True, fqdn="hub.netbird.cloud", netbird_ip="100.88.0.1/16"
        )


@pytest.fixture
def box(monkeypatch, tmp_path):
    """An open vault, config/ under tmp, a fake daemon and two addresses."""
    unlock_vault(monkeypatch, tmp_path)
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", config_dir)
    monkeypatch.setattr(
        "neutrino_hub.modules.netbird.overlay_part.NetbirdStatusReader", FakeReader
    )
    monkeypatch.setattr(channel_overlay, "EasyTierStatusReader", FakeInstances)
    addresses = {"enp1s0": "192.168.100.1/24", "enp2s0": "203.0.113.7/24"}
    monkeypatch.setattr(channel_overlay, "device_addresses", lambda: dict(addresses))
    return addresses


def keep_setup_key(management_url: str = "") -> None:
    from neutrino_hub.modules.netbird.config import NetbirdConfig, write_stored

    config = NetbirdConfig()
    config.set_setup_key(SETUP_KEY, management_url)
    write_stored(config)


def store_network(address: str = "") -> None:
    config = EasyTierConfig(network_name="neutrino-1234", address=address)
    config.set_secret("a-network-secret")
    write_config(EASYTIER_CONFIG_NAME, config.to_dict())


def store_console(address: str = CONSOLE, *, is_secure_mode: bool = True) -> None:
    config = EasyTierConfig(mode="console", is_secure_mode=is_secure_mode)
    if address:
        config.set_config_server(address)
    write_config(EASYTIER_CONFIG_NAME, config.to_dict())


class FakeInstances:
    """An engine running the console's network at one address."""

    addresses: list = []

    def instances(self) -> list:
        return [
            EasyTierInstance(
                instance_name="",
                network_name="home",
                address=address,
                hostname="neutrino",
            )
            for address in FakeInstances.addresses
        ]


def material_of(runtime) -> "dict | None":
    """The one overlay's material, None when it has none."""
    materials = channel_overlay.overlay_materials(runtime)
    assert len(materials) <= 1
    return materials[0] if materials else None


def test_two_overlays_hand_two_objects_netbird_first(box):
    keep_setup_key()
    store_network()

    materials = channel_overlay.overlay_materials(FakeRuntime("easytier", "netbird"))

    assert [material["provider"] for material in materials] == ["netbird", "easytier"]


def test_an_overlay_with_nothing_to_join_is_left_out_of_two(box):
    store_network()

    materials = channel_overlay.overlay_materials(FakeRuntime("netbird", "easytier"))

    assert [material["provider"] for material in materials] == ["easytier"]


def test_netbird_hands_its_key_its_plane_and_the_hubs_name(box):
    keep_setup_key("https://nb.example.org")

    material = material_of(FakeRuntime("netbird"))

    assert material == {
        "provider": "netbird",
        "setup_key": SETUP_KEY,
        "management_url": "https://nb.example.org",
        "fqdn": "hub.netbird.cloud",
        "hub_address": "100.88.0.1",
        "hub_network": "100.88.0.0/16",
    }


def test_netbird_without_a_kept_key_is_none(box):
    assert material_of(FakeRuntime("netbird")) is None


def test_easytier_hands_its_name_its_secret_and_the_uplinks_address(box):
    store_network("10.0.0.1/24")

    material = material_of(FakeRuntime("easytier"))

    assert material == {
        "provider": "easytier",
        "mode": "manual",
        "network_name": "neutrino-1234",
        "network_secret": "a-network-secret",
        "peer": "tcp://203.0.113.7:11010",
        "hub_address": "10.0.0.1",
        "hub_network": "10.0.0.0/24",
    }


class ServerRuntime(FakeRuntime):
    """A box in server mode: no port holds the WAN role."""

    def __init__(self):
        self._network = RouterNetworkConfig.from_dict(
            {"mode": "server", "overlays": [{"provider": "easytier"}]}
        )


def test_with_no_uplink_the_peer_is_the_default_routes_address(box, monkeypatch):
    store_network("10.0.0.1/24")
    box.clear()
    box.update({"cni-podman0": "10.88.0.1/16", "enp1s0": "192.168.1.5/24"})
    monkeypatch.setattr(channel_overlay, "default_route_interface", lambda: "enp1s0")

    material = material_of(ServerRuntime())

    assert material["peer"] == "tcp://192.168.1.5:11010"


def test_a_manual_network_with_no_address_names_no_hub_address(box):
    store_network()

    material = material_of(FakeRuntime("easytier"))

    assert material["hub_address"] == ""


def test_the_console_hands_its_address_secure_mode_and_the_hubs_address(box):
    store_console()
    FakeInstances.addresses = ["10.126.126.1/24"]

    material = material_of(FakeRuntime("easytier"))

    assert material == {
        "provider": "easytier",
        "mode": "console",
        "config_server": CONSOLE,
        "is_secure_mode": True,
        "hub_address": "10.126.126.1",
        "hub_network": "10.126.126.0/24",
    }


def test_the_console_before_the_engine_reports_names_no_hub_address(box):
    store_console(is_secure_mode=False)
    FakeInstances.addresses = []

    material = material_of(FakeRuntime("easytier"))

    assert material["hub_address"] == ""
    assert material["is_secure_mode"] is False


def test_the_console_with_no_address_is_none(box):
    store_console("")

    assert material_of(FakeRuntime("easytier")) is None


def test_easytier_without_a_network_is_none(box):
    assert material_of(FakeRuntime("easytier")) is None


def test_easytier_with_no_address_to_dial_is_none(box):
    store_network()
    box.clear()

    assert material_of(FakeRuntime("easytier")) is None


def test_no_overlay_is_none_whatever_is_stored(box):
    keep_setup_key()
    store_network()

    assert material_of(FakeRuntime("none")) is None


def test_a_locked_vault_is_none(box, monkeypatch, tmp_path):
    keep_setup_key()
    store_network()
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path / "nowhere"
    )

    assert material_of(FakeRuntime("netbird")) is None
    assert material_of(FakeRuntime("easytier")) is None


def test_a_locked_vault_hides_the_console_address(box, monkeypatch, tmp_path):
    store_console()
    monkeypatch.setattr(
        "neutrino_hub.utils.constants.UTILS_STATE_ROOT", tmp_path / "nowhere"
    )

    assert material_of(FakeRuntime("easytier")) is None


# --- Tailscale ---


class FakeTailscaleReader:
    def survey(self):
        return parse_status(json.dumps(RUNNING_STATUS))


def store_oauth() -> None:
    from neutrino_hub.modules.tailscale.config import TailscaleConfig, write_tailscale
    from tests.modules.tailscale.fake_tailscale import (
        FAKE_CLIENT_ID,
        FAKE_CLIENT_SECRET,
    )

    config = TailscaleConfig(client_id=FAKE_CLIENT_ID, tag="tag:neutrino")
    config.set_client_secret(FAKE_CLIENT_SECRET)
    write_tailscale(config)


@pytest.fixture
def tailnet(box, monkeypatch, tmp_path):
    monkeypatch.setattr(
        "neutrino_hub.modules.tailscale.overlay_part.TailscaleStatusReader",
        FakeTailscaleReader,
    )
    monkeypatch.setattr(
        "neutrino_hub.modules.tailscale.overlay_part.TAILSCALE_STATE_DIR",
        tmp_path / "tailscale_state",
    )


def test_tailscale_names_the_tailnet_and_the_hub_and_carries_no_key(tailnet):
    store_oauth()

    material = material_of(FakeRuntime("tailscale"))

    assert material == {
        "provider": "tailscale",
        "tailnet": "tail1234.ts.net",
        "fqdn": "hub.tail1234.ts.net",
        "hub_address": "100.101.102.103",
        "hub_network": "100.101.102.103/32",
    }


def test_tailscale_without_an_oauth_client_is_none(tailnet):
    assert material_of(FakeRuntime("tailscale")) is None


def test_a_link_carries_a_key_made_for_it(tailnet):
    from tests.modules.tailscale.fake_tailscale import FAKE_KEY, FakeTailscale

    store_oauth()
    fake = FakeTailscale()
    materials = channel_overlay.overlay_materials(FakeRuntime("tailscale"))

    linked = channel_overlay.with_link_keys(materials, name="phone", transport=fake)

    assert linked[0]["auth_key"] == FAKE_KEY
    assert fake.sent_key_bodies()[0]["description"] == "neutrino-phone"
    assert "auth_key" not in materials[0]


def test_a_link_whose_key_tailscale_refused_carries_the_object_alone(tailnet):
    from tests.modules.tailscale.fake_tailscale import FakeTailscale

    store_oauth()
    fake = FakeTailscale()
    fake.is_down = True
    materials = channel_overlay.overlay_materials(FakeRuntime("tailscale"))

    linked = channel_overlay.with_link_keys(materials, name="phone", transport=fake)

    assert linked == materials


class FakeClient:
    def __init__(self, *, is_disabled=False, kinds=("overlay",)):
        self.name = "phone"
        self.is_disabled = is_disabled
        self.permission = list(kinds)


@pytest.mark.parametrize(
    ("client", "provider", "code"),
    [
        (None, "tailscale", "permission_denied"),
        (FakeClient(is_disabled=True), "tailscale", "permission_denied"),
        (FakeClient(kinds=("web",)), "tailscale", "permission_denied"),
        (FakeClient(), "netbird", "overlay_unknown"),
    ],
)
def test_a_key_is_refused_to_whom_it_is_not_for(
    tailnet, monkeypatch, client, provider, code
):
    monkeypatch.setattr(
        channel_overlay.ClientRegistry, "get", lambda self, client_id: client
    )
    monkeypatch.setattr(
        channel_overlay,
        "client_permission",
        lambda registry, found: ClientPermission(kinds=frozenset(found.permission)),
    )

    answer = channel_overlay._overlay_key(FakeRuntime("tailscale"), "c1", provider)

    assert answer[0] == code


def test_a_client_allowed_the_overlay_gets_a_key(tailnet, monkeypatch):
    from tests.modules.tailscale.fake_tailscale import FAKE_KEY, FakeTailscale

    store_oauth()
    fake = FakeTailscale()
    monkeypatch.setattr(
        "neutrino_hub.modules.tailscale.api.http_call",
        fake,
    )
    monkeypatch.setattr(
        channel_overlay.ClientRegistry, "get", lambda self, client_id: FakeClient()
    )
    monkeypatch.setattr(
        channel_overlay,
        "client_permission",
        lambda registry, found: ClientPermission(kinds=frozenset(found.permission)),
    )

    answer = channel_overlay._overlay_key(FakeRuntime("tailscale"), "c1", "tailscale")

    assert answer == ("", {"auth_key": FAKE_KEY})


def test_a_hub_with_no_oauth_client_says_so(tailnet, monkeypatch):
    monkeypatch.setattr(
        channel_overlay.ClientRegistry, "get", lambda self, client_id: FakeClient()
    )
    monkeypatch.setattr(
        channel_overlay,
        "client_permission",
        lambda registry, found: ClientPermission(kinds=frozenset(found.permission)),
    )

    answer = channel_overlay._overlay_key(FakeRuntime("tailscale"), "c1", "tailscale")

    assert answer == ("tailscale_not_configured", {})
