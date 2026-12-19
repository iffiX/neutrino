"""An instance of a program run as an account is listed while it runs, and
while it waits for its account's sign-in at the desktop it stays listed,
unhealthy; one that is down for any other reason is not listed."""

import pytest

from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.services.published import PublishedServiceCache
from tests.conftest import unlock_vault


@pytest.fixture
def states(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    held = DesiredStateStore()
    held.write(
        "d1",
        "accounts",
        {"accounts": [{"account": "lab"}, {"account": "lab2"}, {"account": "lab3"}]},
    )
    held.set_enabled_accounts("d1", "dsh", ["lab", "lab2", "lab3"])
    return held


def test_a_signed_out_instance_stays_listed_unhealthy(states):
    cache = PublishedServiceCache(
        declared_probe=None, served_models=None, units=None, desired_states=states
    )
    details = {
        "instances": [
            {"account": "lab", "port": 3080, "is_running": True, "code": ""},
            {
                "account": "lab2",
                "port": 3081,
                "is_running": False,
                "code": "account_not_signed_in",
            },
            {"account": "lab3", "port": 3082, "is_running": False, "code": ""},
        ]
    }

    assert cache._running_instances("d1", "dsh", details) == [
        {"account": "lab", "port": 3080, "is_healthy": True},
        {"account": "lab2", "port": 3081, "is_healthy": False},
    ]
