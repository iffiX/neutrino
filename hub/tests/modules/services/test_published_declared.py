"""A declared app as the published list reads it: one at an address of the
hub box is on the hub's own machine, one elsewhere on no machine."""

from types import SimpleNamespace

import pytest

from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.modules.services import published
from neutrino_hub.modules.services.config import DeclaredAppRegistry
from neutrino_hub.modules.services.published import PublishedServiceCache


class Probe:
    def results(self, declared):
        return {}


class Units:
    def status(self, name):
        return SimpleNamespace(is_active=False)


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(
        published.link_status,
        "device_addresses",
        lambda: {"enp1s0": "192.168.122.197/24", "et0": "10.126.0.1/24"},
    )
    return tmp_path


@pytest.mark.parametrize(
    ("host", "is_on_hub"),
    [("192.168.122.197", True), ("10.126.0.1", True), ("192.168.122.50", False)],
)
def test_a_declared_app_at_an_address_of_the_hub_box_is_on_the_hubs_machine(
    config, host, is_on_hub
):
    hub = DeviceRegistry().create("hub-box", machine_id="hub-m")
    DeclaredAppRegistry().add(
        name="Notes", host=host, entries=[{"type": "web", "port": 8080}]
    )
    cache = PublishedServiceCache(
        declared_probe=Probe(),
        served_models=None,
        units=Units(),
        desired_states=object(),
        device_addresses={hub.id: "127.0.0.1"},
        device_names=lambda: {hub.id: "hub-box"},
    )

    (app,) = [app for app in cache.apps() if app["title"] == "Notes"]

    assert app["device_id"] == (hub.id if is_on_hub else "")
    assert app["device_name"] == ("hub-box" if is_on_hub else "")
