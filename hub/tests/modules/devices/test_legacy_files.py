"""The 0.5 device files move into the account layer once.

What these pin: a program's ``instances`` become the module's ``accounts``
with their sealed fields and without ``port`` and ``login_id``; every account
they named is an available account, a Windows login going with it; the
Terminal module's one account becomes its enabled list and its shell the
account's; the file share drops ``users`` and its 0.5 shares, which stay the
person's own on the machine; the Podman
machine drops ``login_id``; Hermes WebUI drops ``port``; the machine's AI
tools setting turns into each account's rows and the file is gone; a
directory already of the new shape is left alone, a file share's file with
``users`` beside its accounts or its folder shares among them; and the move
names the machines it touched. The 0.6.4 switch of each account becomes its
rows once: on, its six rows and on the default account the three container
apps' too, off, none; the old choices stay, Ayakaleaf's model moves onto the
default account's row and leaves ``ayakaleaf.json``, and a file of the new
shape is left alone.
"""

import json

import pytest

from neutrino_hub.modules.devices.accounts import DeviceAccountStore
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.ai_tools import rows_on
from neutrino_hub.modules.devices.legacy_files import (
    move_legacy_ai_switches,
    move_legacy_device_files,
)
from neutrino_hub.modules.devices.module_import import import_module_config

DEVICE = "device-one"
OTHER = "device-two"
SEALED = {"nonce": "n", "ciphertext": "c"}


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", tmp_path
    )
    return tmp_path


def legacy_box(store: DesiredStateStore) -> None:
    store.write(DEVICE, "terminal", {"account": "ann", "shell_path": "/bin/zsh"})
    store.write(
        DEVICE,
        "codeg",
        {
            "instances": [
                {"account": "ann", "port": 3101, "secret_sealed": SEALED},
                {
                    "account": "bob",
                    "port": 3102,
                    "login_id": "l-bob",
                    "secret_sealed": SEALED,
                },
            ]
        },
    )
    store.write(
        DEVICE,
        "vscode",
        {
            "terms_accepted_at": "2026-01-01T00:00:00+00:00",
            "instances": [{"account": "ann", "port": 8001, "token_sealed": SEALED}],
        },
    )
    store.write(
        DEVICE,
        "samba",
        {"shares": [{"name": "media", "path": "/tank/media"}], "users": ["ann"]},
    )
    store.write(
        DEVICE,
        "podman",
        {
            "containers": [],
            "mirrors": [],
            "machine": {"account": "lab", "login_id": "l-lab", "cpus": 2},
        },
    )
    store.write(DEVICE, "hermes_webui", {"port": 8787, "secret_sealed": SEALED})
    store.write(
        DEVICE,
        "ai_tools",
        {"is_enabled": True, "tool_configs": {"claude": {"opus": "claude-opus-4"}}},
    )


def test_the_instances_become_the_modules_accounts_and_the_available_accounts(config):
    store = DesiredStateStore()
    legacy_box(store)

    moved = move_legacy_device_files(store, [DEVICE, OTHER])

    assert moved == [DEVICE]
    assert store.read(DEVICE, "codeg") == {
        "accounts": [
            {"account": "ann", "secret_sealed": SEALED},
            {"account": "bob", "secret_sealed": SEALED},
        ]
    }
    assert store.read(DEVICE, "vscode") == {
        "terms_accepted_at": "2026-01-01T00:00:00+00:00",
        "accounts": [{"account": "ann", "token_sealed": SEALED}],
    }
    assert store.enabled_accounts(DEVICE, "codeg") == ["ann", "bob"]
    rows = {row.account: row for row in DeviceAccountStore(store).accounts(DEVICE)}
    assert set(rows) == {"ann", "bob", "lab"}
    assert rows["ann"].shell_path == "/bin/zsh"
    assert rows["bob"].login_id == "l-bob"
    assert rows["lab"].login_id == "l-lab"


def test_the_terminal_the_share_the_machine_and_hermes_take_the_new_shape(config):
    store = DesiredStateStore()
    legacy_box(store)

    move_legacy_device_files(store, [DEVICE])

    assert store.read(DEVICE, "terminal") == {"accounts": [{"account": "ann"}]}
    assert store.read(DEVICE, "samba") == {"shares": []}
    assert store.read(DEVICE, "podman")["machine"] == {"account": "lab", "cpus": 2}
    assert store.read(DEVICE, "hermes_webui") == {"secret_sealed": SEALED}


def test_the_machines_ai_tools_setting_becomes_each_accounts_rows(config):
    store = DesiredStateStore()
    legacy_box(store)

    move_legacy_device_files(store, [DEVICE])

    assert not (config / "devices" / DEVICE / "ai_tools.json").exists()
    rows = {row.account: row for row in DeviceAccountStore(store).accounts(DEVICE)}
    assert all(row.is_row_on("claude") for row in rows.values())
    assert rows["ann"].tool_configs["claude"]["opus"] == "claude-opus-4"
    assert store.is_ai_tools_enabled(DEVICE) is True


def test_a_directory_of_the_new_shape_is_left_alone(config):
    store = DesiredStateStore()
    store.write(DEVICE, "terminal", {"accounts": [{"account": "ann"}]})
    store.write(
        DEVICE, "codeg", {"accounts": [{"account": "ann", "secret_sealed": SEALED}]}
    )
    store.write(DEVICE, "samba", {"accounts": [], "shares": []})
    before = {
        name: json.loads((config / "devices" / DEVICE / f"{name}.json").read_text())
        for name in ("terminal", "codeg", "samba")
    }

    assert move_legacy_device_files(store, [DEVICE]) == []
    assert move_legacy_device_files(store, [DEVICE]) == []
    assert {
        name: json.loads((config / "devices" / DEVICE / f"{name}.json").read_text())
        for name in ("terminal", "codeg", "samba")
    } == before
    assert DeviceAccountStore(store).accounts(DEVICE) == []


LAB_ACCOUNT = {"account": "lab", "password_sealed": SEALED}
FOLDER_SHARE = {"name": "probe", "path": "/srv/probe", "accounts": ["lab"]}
SHARE_OF_0_5 = {
    "name": "media",
    "path": "/tank/media",
    "comment": "",
    "is_read_only": False,
    "valid_users": ["ann"],
}


@pytest.mark.parametrize(
    "held",
    [
        {"shares": [], "users": []},
        {"shares": [], "users": [], "accounts": [LAB_ACCOUNT]},
        {"shares": [FOLDER_SHARE], "users": [], "accounts": [LAB_ACCOUNT]},
        {"shares": [FOLDER_SHARE], "users": [], "accounts": []},
        {"shares": [dict(FOLDER_SHARE, accounts=[])], "users": []},
        {"shares": [FOLDER_SHARE], "accounts": [LAB_ACCOUNT]},
    ],
)
def test_a_file_share_file_of_0_6_is_never_moved(config, held):
    store = DesiredStateStore()
    store.write(DEVICE, "samba", held)

    assert move_legacy_device_files(store, [DEVICE]) == []
    assert store.read(DEVICE, "samba") == held


@pytest.mark.parametrize(
    "held",
    [
        {"shares": [SHARE_OF_0_5], "users": ["ann"]},
        {"shares": [], "users": ["ann"]},
        {"shares": [SHARE_OF_0_5], "users": []},
        {"shares": [SHARE_OF_0_5]},
    ],
)
def test_a_file_share_file_of_0_5_moves_once(config, held):
    store = DesiredStateStore()
    store.write(DEVICE, "samba", held)

    assert move_legacy_device_files(store, [DEVICE]) == [DEVICE]
    assert store.read(DEVICE, "samba") == {"shares": []}
    assert move_legacy_device_files(store, [DEVICE]) == []


def test_an_imported_machine_is_never_moved(config):
    store = DesiredStateStore()
    imported = import_module_config(
        "podman", {"machine": {"account": "lab", "disk_gib": 100}}
    )
    store.write(DEVICE, "podman", imported)

    assert move_legacy_device_files(store, [DEVICE]) == []
    assert store.read(DEVICE, "podman") == imported
    assert DeviceAccountStore(store).accounts(DEVICE) == []


def test_an_account_the_machine_already_lists_keeps_its_row(config):
    store = DesiredStateStore()
    legacy_box(store)
    from neutrino_hub.modules.devices.accounts import DeviceAccount

    DeviceAccountStore(store).add(
        DEVICE, DeviceAccount(account="ann", share_path="/srv/ann", login_id="kept")
    )

    move_legacy_device_files(store, [DEVICE])

    row = DeviceAccountStore(store).get(DEVICE, "ann")
    assert (row.share_path, row.login_id, row.shell_path) == ("/srv/ann", "kept", "")


SIX = ["claude", "codex", "gemini", "opencode", "dsh", "siyuan"]


def a_0_6_4_machine(store: DesiredStateStore) -> None:
    """lab the default with its switch on, ann on, bob off, and Ayakaleaf's model in its file."""
    store.write(
        DEVICE,
        "accounts",
        {
            "default_account": "lab",
            "accounts": [
                {
                    "account": "lab",
                    "login_id": "l-lab",
                    "is_ai_tools_enabled": True,
                    "tool_configs": {"codex": {"model": "m2"}},
                },
                {"account": "ann", "is_ai_tools_enabled": True},
                {"account": "bob", "is_ai_tools_enabled": False},
            ],
        },
    )
    store.write(DEVICE, "ayakaleaf", {"secret_sealed": SEALED, "model": "m3"})


def test_a_0_6_4_switch_becomes_its_rows_and_ayakaleaf_s_model_its_row_s(config):
    store = DesiredStateStore()
    a_0_6_4_machine(store)

    assert move_legacy_ai_switches(store, [DEVICE, OTHER]) == [DEVICE]

    rows = {row.account: row for row in DeviceAccountStore(store).accounts(DEVICE)}
    assert rows_on(rows["lab"].tool_configs) == SIX + [
        "hermes_webui",
        "ayakaleaf",
        "astrbot",
    ]
    assert rows_on(rows["ann"].tool_configs) == SIX
    assert rows_on(rows["bob"].tool_configs) == []
    assert rows["lab"].tool_configs["codex"]["model"] == "m2"
    assert rows["lab"].tool_configs["ayakaleaf"]["model"] == "m3"
    assert rows["lab"].login_id == "l-lab"
    assert store.read(DEVICE, "ayakaleaf") == {"secret_sealed": SEALED}
    held = json.loads((config / "devices" / DEVICE / "accounts.json").read_text())
    assert held["default_account"] == "lab"
    assert not any("is_ai_tools_enabled" in row for row in held["accounts"])
    assert move_legacy_ai_switches(store, [DEVICE]) == []


def test_a_0_6_4_file_naming_no_default_takes_its_first_account_as_one(config):
    store = DesiredStateStore()
    a_0_6_4_machine(store)
    held = store.read(DEVICE, "accounts")
    store.write(DEVICE, "accounts", {"accounts": held["accounts"]})

    move_legacy_ai_switches(store, [DEVICE])

    lab = DeviceAccountStore(store).get(DEVICE, "lab")
    assert lab.is_row_on("astrbot")
    assert "default_account" not in store.read(DEVICE, "accounts")
