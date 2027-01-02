"""One desired state per device under config/, composed under one hash.

What these pin: the directory a device id names, the module files and the
wants and versions beside them, the takeover mark a press ends, a module
the file does not name being mentioned nowhere, a module the machine settled keeping its want and
leaving the state, a hash that moves only with the state, the composed
shape the agent applies, and the account layer: the available accounts,
each module's enabled accounts with secrets generated once and kept across
a disable, the file share's shares, users and passwords, the SSH server's
public keys, the local names and cookie names of the programs behind a
forwarder, SiYuan's access codes, gateway keys, gateway address and models
and the AI forward it opens, DeepSeek Harness's gateway keys and its models'
three numbers, a Windows machine's login passwords, the removal of an account
from every module, and the Containers Run settings naming an account.
"""

import json
import sys
import types

import pytest

from neutrino_hub.modules.devices import desired_state as desired_state_module
from neutrino_hub.modules.devices.accounts import DeviceAccount, DeviceAccountStore
from neutrino_hub.modules.devices.constants import DEVICE_AI_TOOL_CONFIG_KEYS
from neutrino_hub.modules.devices.desired_state import (
    ollama_agent_config,
    DesiredStateStore,
    smb_user,
    state_hash,
)
from neutrino_hub.modules.devices.ssh_account_keys import public_key_of
from neutrino_hub.modules.services.apps import entry_id, local_port
from tests.conftest import unlock_vault

DEVICE = "device-one"
PLATFORM = {"os": "linux", "family": "debian", "arch": "amd64"}
WINDOWS = {"os": "windows", "family": "", "arch": "amd64"}
AGENT_RECIPE = {"method": "agent", "params": {}}
GUEST = {
    "account": "guest-k3f9",
    "email": "guest-k3f9@share.neutrino",
    "password": "p",
    "secret": "s",
}


@pytest.fixture
def config(monkeypatch, tmp_path):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(desired_state_module, "UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(
        desired_state_module,
        "resolved_modules",
        lambda platform: {
            "samba": {"recipe": {"method": "system", "params": {}}},
            "gitea": {"recipe": {}},
            "vscode": {"recipe": {"method": "hub", "params": {"version": "1.0"}}},
            "terminal": {"recipe": {"runner": "terminal", **AGENT_RECIPE}},
            "remote_desktop": {"recipe": {"runner": "remote_desktop", **AGENT_RECIPE}},
            "ssh_server": {"recipe": {"runner": "ssh_server", **AGENT_RECIPE}},
        },
    )
    return tmp_path


@pytest.fixture
def unlocked(config, monkeypatch):
    unlock_vault(monkeypatch, config)
    return config


def rows(*names: str) -> dict:
    """AI tools rows, each named one on."""
    return {name: {"is_enabled": True} for name in names}


EVERY_ROW = rows(*DEVICE_AI_TOOL_CONFIG_KEYS)


def with_accounts(
    store: DesiredStateStore, *names: str, **fields
) -> DeviceAccountStore:
    accounts = DeviceAccountStore(store)
    for name in names:
        accounts.add(DEVICE, DeviceAccount(account=name, **fields))
    return accounts


def test_module_files_land_under_the_devices_directory(config):
    store = DesiredStateStore()

    store.write(DEVICE, "gitea", {"listen_port": 3000})

    path = config / f"devices/{DEVICE}/gitea.json"
    assert json.loads(path.read_text())["listen_port"] == 3000
    assert store.read(DEVICE, "gitea") == {"listen_port": 3000}
    assert store.read(DEVICE, "samba") == {}


def test_a_module_is_named_once_a_want_is_written_and_keeps_its_version(config):
    store = DesiredStateStore()

    assert store.modules(DEVICE) == {}
    store.set_want(DEVICE, "samba", "running")
    store.set_version(DEVICE, "vscode", "1.2.3")
    store.set_want(DEVICE, "vscode", "installed")

    assert store.modules(DEVICE) == {
        "samba": {"want": "running", "is_settled": False, "version": ""},
        "vscode": {"want": "installed", "is_settled": False, "version": "1.2.3"},
    }
    assert store.version_of(DEVICE, "vscode") == "1.2.3"
    assert store.named_versions() == {"vscode": {"1.2.3"}}
    with pytest.raises(ValueError):
        store.set_want(DEVICE, "samba", "installing")


def test_a_takeover_s_mark_reaches_the_state_until_a_press_ends_it(config):
    store = DesiredStateStore()
    store.set_want(DEVICE, "samba", "running", is_taken_over=True)

    taken, taken_hash = store.compose(DEVICE, PLATFORM)
    store.set_want(DEVICE, "samba", "running")
    pressed, pressed_hash = store.compose(DEVICE, PLATFORM)

    assert taken["modules"]["samba"]["is_taken_over"] is True
    assert "is_taken_over" not in pressed["modules"]["samba"]
    assert pressed_hash != taken_hash
    assert store.modules(DEVICE)["samba"] == {
        "want": "running",
        "is_settled": False,
        "version": "",
    }


def test_a_conflict_s_mark_reaches_the_module_s_entry_beside_its_retry_mark(config):
    store = DesiredStateStore()
    store.set_want(DEVICE, "samba", "absent")

    desired, _ = store.compose(
        DEVICE,
        PLATFORM,
        retry_marks={"samba/conflict": "c1", "remote_desktop/conflict": "c2"},
    )

    assert desired["modules"]["samba"]["conflict_mark"] == "c1"
    assert "retry_mark" not in desired["modules"]["samba"]
    assert desired["modules"]["remote_desktop"]["conflict_mark"] == "c2"
    assert "conflict_mark" not in desired["modules"]["terminal"]


def test_an_uninstall_s_delete_list_is_kept_and_sent_while_it_wants_absent(config):
    store = DesiredStateStore()
    store.set_want(DEVICE, "gitea", "absent")
    store.set_delete(DEVICE, "gitea", ["data", "repositories"])

    desired, _ = store.compose(DEVICE, PLATFORM)
    assert store.modules(DEVICE)["gitea"]["delete"] == ["data", "repositories"]
    assert desired["modules"]["gitea"]["delete"] == ["data", "repositories"]

    store.set_want(DEVICE, "gitea", "installed")
    desired, _ = store.compose(DEVICE, PLATFORM)
    assert "delete" not in store.modules(DEVICE)["gitea"]
    assert "delete" not in desired["modules"]["gitea"]

    store.set_want(DEVICE, "gitea", "absent")
    store.set_delete(DEVICE, "gitea", ["data"])
    store.set_delete(DEVICE, "gitea", [])
    assert "delete" not in store.modules(DEVICE)["gitea"]


def test_a_version_ends_a_takeover_and_keeps_the_want(config):
    store = DesiredStateStore()
    store.set_want(DEVICE, "vscode", "running", is_taken_over=True)

    store.set_version(DEVICE, "vscode", "1.2.3")

    assert store.modules(DEVICE)["vscode"] == {
        "want": "running",
        "is_settled": False,
        "version": "1.2.3",
    }


def test_ending_a_takeover_keeps_the_want_and_ends_it_once(config):
    store = DesiredStateStore()
    store.set_want(DEVICE, "samba", "stopped", is_taken_over=True)
    store.set_want(DEVICE, "gitea", "running")

    assert store.end_takeover(DEVICE, "samba") is True
    assert store.end_takeover(DEVICE, "samba") is False
    assert store.end_takeover(DEVICE, "gitea") is False
    assert store.end_takeover(DEVICE, "vscode") is False
    assert store.modules(DEVICE) == {
        "samba": {"want": "stopped", "is_settled": False, "version": ""},
        "gitea": {"want": "running", "is_settled": False, "version": ""},
    }


def test_settling_a_module_keeps_its_want_and_leaves_it_out_of_the_state(config):
    store = DesiredStateStore()
    store.set_want(DEVICE, "samba", "absent")
    store.set_want(DEVICE, "gitea", "running")

    assert store.settle_want(DEVICE, "samba") is True
    assert store.settle_want(DEVICE, "samba") is False

    desired, _ = store.compose(DEVICE, PLATFORM)
    assert set(desired["modules"]) == {
        "gitea",
        "terminal",
        "remote_desktop",
        "ssh_server",
    }
    assert store.named_modules() == {"gitea"}


def test_the_three_carried_modules_are_always_composed_with_the_agent_recipe(config):
    store = DesiredStateStore()

    desired, _ = store.compose(DEVICE, PLATFORM)

    assert desired["modules"]["terminal"] == {
        "want": "running",
        "config": {"accounts": []},
        "install": {"runner": "terminal", **AGENT_RECIPE},
    }
    assert desired["modules"]["ssh_server"]["want"] == "stopped"
    assert desired["modules"]["ssh_server"]["config"] == {"instances": []}
    assert desired["modules"]["remote_desktop"]["config"] == {"is_enabled": False}
    assert set(desired) == {"modules", "desktop", "urls", "ai_tools", "source_sets"}


def test_a_module_of_several_components_is_composed_with_the_machine_s_choice(
    config, monkeypatch
):
    manifest = {
        "name": "vscode",
        "components": {
            "web": {"title": {"en": "Web"}, "capabilities": ["network_app"]},
            "desktop": {
                "title": {"en": "Desktop"},
                "capabilities": ["desktop"],
                "desktop": {"name": "VS Code", "programs": {"linux": "desktop/code"}},
            },
        },
        "platforms": {
            "linux": {
                "runner": "vscode",
                "install": {
                    "method": "hub",
                    "params": {
                        "version": "1.0",
                        "verify": {"web": "a", "desktop": "b"},
                    },
                },
            }
        },
    }
    monkeypatch.setattr(
        desired_state_module, "load_module_manifests", lambda: {"vscode": manifest}
    )
    store = DesiredStateStore()
    store.set_want(DEVICE, "vscode", "running")

    desired, _ = store.compose(DEVICE, {**PLATFORM, "has_desktop": True})
    headless, _ = store.compose(DEVICE, PLATFORM)
    store.set_components(DEVICE, "vscode", ["desktop"])
    chosen, _ = store.compose(DEVICE, {**PLATFORM, "has_desktop": True})

    recipe = desired["modules"]["vscode"]["install"]
    assert recipe["components"] == ["web", "desktop"]
    assert recipe["desktops"]["desktop"]["program"] == "desktop/code"
    assert headless["modules"]["vscode"]["install"]["components"] == ["web"]
    assert chosen["modules"]["vscode"]["install"]["components"] == ["desktop"]
    assert store.components_of(DEVICE, "vscode") == ["desktop"]
    assert store.modules(DEVICE)["vscode"]["want"] == "running"


def test_the_hash_moves_with_the_state_and_nothing_else(config):
    store = DesiredStateStore()
    first, hash_one = store.compose(DEVICE, PLATFORM)
    _, hash_again = store.compose(DEVICE, PLATFORM)
    store.set_want(DEVICE, "gitea", "running")
    _, hash_two = store.compose(DEVICE, PLATFORM)

    assert hash_one == hash_again == state_hash(first)
    assert hash_two != hash_one


def test_the_available_accounts_are_kept_in_the_order_they_were_added(unlocked):
    store = DesiredStateStore()
    accounts = with_accounts(store, "bob", "ann", shell_path="/bin/zsh")

    assert [row.account for row in store.available_accounts(DEVICE)] == ["bob", "ann"]
    assert accounts.get(DEVICE, "ann").shell_path == "/bin/zsh"
    with pytest.raises(ValueError):
        accounts.add(DEVICE, DeviceAccount(account="ann"))
    accounts.replace(DEVICE, DeviceAccount(account="ann", tool_configs=rows("kimi")))
    accounts.replace(DEVICE, DeviceAccount(account="bob", tool_configs=rows("dsh")))
    assert [row.account for row in store.ai_tool_accounts(DEVICE)] == ["ann"]
    assert [row.account for row in store.row_accounts(DEVICE, "dsh")] == ["bob"]
    assert accounts.remove(DEVICE, "bob").account == "bob"
    assert accounts.remove(DEVICE, "bob") is None


def test_enabling_an_account_seals_its_secret_once_and_a_disable_keeps_it(unlocked):
    store = DesiredStateStore()
    with_accounts(store, "ann")

    first = store.set_enabled_accounts(DEVICE, "samba", ["ann"])
    secret = store.account_secret(DEVICE, "samba", "ann", "password_sealed")
    store.set_enabled_accounts(DEVICE, "samba", [])
    disabled = store.read(DEVICE, "samba")
    store.set_enabled_accounts(DEVICE, "samba", ["ann"])

    assert [row["account"] for row in first["accounts"]] == ["ann"]
    assert len(secret) >= 24
    assert disabled["accounts"] == []
    assert [row["account"] for row in disabled["disabled"]] == ["ann"]
    assert store.account_secret(DEVICE, "samba", "ann", "password_sealed") == secret
    assert store.enabled_accounts(DEVICE, "samba") == ["ann"]


def test_an_enabled_account_that_is_no_longer_available_is_composed_nowhere(unlocked):
    store = DesiredStateStore()
    accounts = with_accounts(store, "ann", "bob")
    store.set_enabled_accounts(DEVICE, "terminal", ["ann", "bob"])

    accounts.remove(DEVICE, "bob")

    assert store.enabled_accounts(DEVICE, "terminal") == ["ann"]
    desired, _ = store.compose(DEVICE, PLATFORM)
    assert [
        row["account"] for row in desired["modules"]["terminal"]["config"]["accounts"]
    ] == ["ann"]


def test_the_file_share_is_one_share_one_user_and_one_password_per_account(unlocked):
    store = DesiredStateStore()
    with_accounts(store, "ann", share_path="")
    DeviceAccountStore(store).add(
        DEVICE, DeviceAccount(account="bob", share_path="/srv/b")
    )
    store.set_enabled_accounts(DEVICE, "samba", ["ann", "bob"])
    store.set_want(DEVICE, "samba", "running")

    desired, _ = store.compose(
        DEVICE,
        PLATFORM,
        account_details={"ann": {"home": "/home/ann", "shell": "/bin/bash"}},
    )

    config = desired["modules"]["samba"]["config"]
    assert config["shares"] == [
        {
            "name": "ann",
            "path": "/home/ann",
            "comment": "",
            "is_read_only": False,
            "valid_users": ["neutrino_ann"],
            "force_user": "ann",
        },
        {
            "name": "bob",
            "path": "/srv/b",
            "comment": "",
            "is_read_only": False,
            "valid_users": ["neutrino_bob"],
            "force_user": "bob",
        },
    ]
    assert config["users"] == ["neutrino_ann", "neutrino_bob"]
    assert set(config["passwords"]) == {"neutrino_ann", "neutrino_bob"}
    assert config["passwords"]["neutrino_ann"] == store.account_secret(
        DEVICE, "samba", "ann", "password_sealed"
    )


def test_a_windows_share_user_is_neutrino_and_the_account_cut_to_twenty(unlocked):
    store = DesiredStateStore()
    with_accounts(store, "averyveryverylongaccountname", share_path="C:\\Share")
    store.set_enabled_accounts(DEVICE, "samba", ["averyveryverylongaccountname"])
    store.set_want(DEVICE, "samba", "running")

    desired, _ = store.compose(DEVICE, WINDOWS)

    assert smb_user("averyveryverylongaccountname", WINDOWS) == "neutrino_averyveryve"
    assert desired["modules"]["samba"]["config"]["users"] == ["neutrino_averyveryve"]
    assert smb_user("averyveryverylongaccountname", PLATFORM) == (
        "neutrino_averyveryverylongaccountname"
    )


def test_an_enabled_account_with_no_share_path_and_no_reported_home_is_left_out(
    unlocked,
):
    store = DesiredStateStore()
    with_accounts(store, "ann", share_path="")
    DeviceAccountStore(store).add(DEVICE, DeviceAccount(account="bob", share_path=""))
    store.set_enabled_accounts(DEVICE, "samba", ["ann", "bob"])
    store.set_want(DEVICE, "samba", "running")

    desired, _ = store.compose(
        DEVICE,
        WINDOWS,
        account_details={
            "ann": {"home": "", "shell": ""},
            "bob": {"home": "C:\\Users\\bob", "shell": ""},
        },
    )

    config = desired["modules"]["samba"]["config"]
    assert [share["name"] for share in config["shares"]] == ["bob"]
    assert config["shares"][0]["path"] == "C:\\Users\\bob"
    assert config["users"] == ["neutrino_bob"]
    assert list(config["passwords"]) == ["neutrino_bob"]
    assert smb_user("ann", PLATFORM) == "neutrino_ann"


def test_a_folder_share_admits_its_accounts_users_with_no_forced_account(unlocked):
    """A folder share follows the Home shares, open to the SMB users of its
    accounts in the file share's order, and forces no account of its own."""
    store = DesiredStateStore()
    with_accounts(store, "ann", "bob", share_path="/home/x")
    store.set_enabled_accounts(DEVICE, "samba", ["ann", "bob"])
    stored = store.read(DEVICE, "samba")
    stored["shares"] = [
        {"name": "lab", "path": "/srv/lab", "accounts": ["ann", "bob"]},
        {"name": "empty", "path": "/srv/empty", "accounts": []},
    ]
    store.write(DEVICE, "samba", stored)
    store.set_want(DEVICE, "samba", "running")

    desired, _ = store.compose(DEVICE, PLATFORM)

    shares = desired["modules"]["samba"]["config"]["shares"]
    assert [share["name"] for share in shares] == ["ann", "bob", "lab", "empty"]
    assert shares[2] == {
        "name": "lab",
        "path": "/srv/lab",
        "comment": "",
        "is_read_only": False,
        "valid_users": ["neutrino_ann", "neutrino_bob"],
    }
    assert shares[3]["valid_users"] == []


def test_disabling_an_account_takes_it_out_of_every_folder_share(unlocked):
    """The share stays, with no account left, and enabling the account again
    puts it back in no share."""
    store = DesiredStateStore()
    with_accounts(store, "ann", "bob", share_path="/home/x")
    store.set_enabled_accounts(DEVICE, "samba", ["ann", "bob"])
    stored = store.read(DEVICE, "samba")
    stored["shares"] = [
        {"name": "lab", "path": "/srv/lab", "accounts": ["ann", "bob"]},
        {"name": "bobs", "path": "/srv/b", "accounts": ["bob"]},
    ]
    store.write(DEVICE, "samba", stored)

    store.set_enabled_accounts(DEVICE, "samba", ["ann"])
    store.set_enabled_accounts(DEVICE, "samba", ["ann", "bob"])

    assert store.read(DEVICE, "samba")["shares"] == [
        {"name": "lab", "path": "/srv/lab", "accounts": ["ann"]},
        {"name": "bobs", "path": "/srv/b", "accounts": []},
    ]


def test_removing_an_available_account_takes_it_out_of_every_folder_share(unlocked):
    store = DesiredStateStore()
    with_accounts(store, "ann", "bob", share_path="/home/x")
    store.set_enabled_accounts(DEVICE, "samba", ["ann", "bob"])
    stored = store.read(DEVICE, "samba")
    stored["shares"] = [{"name": "lab", "path": "/srv/lab", "accounts": ["ann", "bob"]}]
    store.write(DEVICE, "samba", stored)

    assert store.forget_account(DEVICE, "bob") == ["samba"]

    assert store.read(DEVICE, "samba")["shares"] == [
        {"name": "lab", "path": "/srv/lab", "accounts": ["ann"]}
    ]


def test_the_ssh_server_sends_each_accounts_public_key_and_shell(unlocked):
    store = DesiredStateStore()
    with_accounts(store, "ann", shell_path="/bin/fish")
    store.set_enabled_accounts(DEVICE, "ssh_server", ["ann"])

    desired, _ = store.compose(DEVICE, PLATFORM)
    private = store.account_secret(DEVICE, "ssh_server", "ann", "private_key_sealed")

    assert desired["modules"]["ssh_server"]["want"] == "running"
    assert desired["modules"]["ssh_server"]["config"] == {
        "instances": [
            {
                "account": "ann",
                "authorized_key": public_key_of(private, comment="neutrino"),
                "shell_path": "/bin/fish",
                "programs": [],
            }
        ]
    }
    assert private.startswith("-----BEGIN OPENSSH PRIVATE KEY-----")


def test_openidea_runs_instances_with_the_account_s_programs_while_web_is_chosen(
    unlocked,
):
    store = DesiredStateStore()
    with_accounts(store, "ann")
    store.set_enabled_accounts(DEVICE, "openidea", ["ann"])
    store.set_enabled_accounts(DEVICE, "codex", ["ann"])
    store.set_want(DEVICE, "codex", "installed")
    store.set_want(DEVICE, "openidea", "running")
    desktop = {**PLATFORM, "has_desktop": True}

    both, _ = store.compose(DEVICE, desktop)
    store.set_components(DEVICE, "openidea", ["desktop"])
    alone, _ = store.compose(DEVICE, desktop)

    (instance,) = both["modules"]["openidea"]["config"]["instances"]
    assert instance["programs"] == ["codex"]
    assert instance["secret"]
    assert alone["modules"]["openidea"]["config"]["instances"] == []


def test_a_program_behind_a_forwarder_carries_its_local_name_and_cookie(unlocked):
    store = DesiredStateStore()
    with_accounts(store, "ann")
    store.set_enabled_accounts(DEVICE, "codeg", ["ann"])
    store.set_want(DEVICE, "codeg", "running")

    desired, _ = store.compose(DEVICE, PLATFORM, machine_slug="argon")

    (instance,) = desired["modules"]["codeg"]["config"]["instances"]
    assert instance["local_name"] == "codeg-ann.argon.localhost"
    assert instance["cookie_name"].startswith("neutrino_")
    assert len(instance["cookie_name"]) == len("neutrino_") + 12
    assert instance["secret"] == store.account_secret(
        DEVICE, "codeg", "ann", "secret_sealed"
    )
    assert "port" not in instance


def test_siyuan_carries_its_code_its_key_the_gateways_address_and_its_models(
    unlocked, monkeypatch
):
    from neutrino_hub.modules.clients import ai_keys

    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    monkeypatch.setattr(desired_state_module, "gateway_port", lambda: 18317)
    store = DesiredStateStore()
    with_accounts(store, "ann", tool_configs=rows("siyuan"))
    store.set_enabled_accounts(DEVICE, "siyuan", ["ann"])
    ai_keys.settle_instance_keys(store, DEVICE, "siyuan", "argon")
    store.set_want(DEVICE, "siyuan", "running")

    managed, _ = store.compose(
        DEVICE,
        PLATFORM,
        machine_slug="argon",
        ai_models=["m1", "m2"],
        ai_lengths={
            "m1": {"context_length": 1050000, "input_limit": 922000},
            "m2": {"context_length": 16384},
            "m3": {"context_length": 8192},
        },
    )
    own, _ = store.compose(DEVICE, PLATFORM, is_hub_machine=True, ai_models=["m1"])

    config = managed["modules"]["siyuan"]["config"]
    (instance,) = config["instances"]
    record = store.read(DEVICE, "siyuan")["accounts"][0]
    assert instance["access_code"] == store.account_secret(
        DEVICE, "siyuan", "ann", "access_code_sealed"
    )
    assert instance["access_code"] != instance["secret"]
    assert instance["gateway_key"] == ai_keys.instance_key(record)
    assert instance["local_name"] == "siyuan-ann.argon.localhost"
    assert config["gateway_url"] == "http://127.0.0.1:8317"
    assert config["models"] == ["m1", "m2"]
    assert config["context_lengths"] == {"m1": 922000, "m2": 16384}
    assert own["modules"]["siyuan"]["config"]["context_lengths"] == {}
    assert own["modules"]["siyuan"]["config"]["gateway_url"] == (
        "http://127.0.0.1:18317"
    )
    assert instance["gateway_key"]
    assert managed["ai_tools"]["is_enabled"] is False
    assert managed["ai_tools"]["is_forwarded"] is True
    assert managed["ai_tools"]["gateway_port"] == 0
    assert own["ai_tools"]["is_forwarded"] is False
    assert own["ai_tools"]["gateway_port"] == 0
    assert store.has_gateway_instances(DEVICE)
    assert store.uses_gateway_models(DEVICE)
    store.set_enabled_accounts(DEVICE, "siyuan", [])
    DeviceAccountStore(store).replace(DEVICE, DeviceAccount(account="ann"))
    assert not store.uses_gateway_models(DEVICE)
    assert "gateway_url" not in store.agent_config(DEVICE, "codeg", {}, PLATFORM)


def test_dsh_carries_its_key_the_gateways_address_and_each_models_three_numbers(
    unlocked, monkeypatch
):
    from neutrino_hub.modules.clients import ai_keys

    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    store = DesiredStateStore()
    with_accounts(store, "ann", tool_configs=rows("dsh"))
    store.set_enabled_accounts(DEVICE, "dsh", ["ann"])
    ai_keys.settle_instance_keys(store, DEVICE, "dsh", "argon")
    store.set_want(DEVICE, "dsh", "running")
    m1 = {"context_length": 1050000, "input_limit": 922000, "output_limit": 128000}
    m2 = {"context_length": 16384, "input_limit": 0, "output_limit": 0}

    desired, _ = store.compose(
        DEVICE,
        PLATFORM,
        machine_slug="argon",
        ai_models=["m1", "m2"],
        ai_lengths={"m1": m1, "m2": m2, "m3": {"context_length": 8192}},
    )

    config = desired["modules"]["dsh"]["config"]
    (instance,) = config["instances"]
    record = store.read(DEVICE, "dsh")["accounts"][0]
    assert set(config) == {"instances", "gateway_url", "models", "context_lengths"}
    assert set(instance) == {
        "account",
        "secret",
        "gateway_key",
        "local_name",
        "cookie_name",
    }
    assert instance["secret"] == store.account_secret(
        DEVICE, "dsh", "ann", "secret_sealed"
    )
    assert instance["gateway_key"] == ai_keys.instance_key(record)
    assert instance["gateway_key"]
    assert instance["local_name"] == "deepseek-harness-ann.argon.localhost"
    assert instance["cookie_name"].startswith("neutrino_")
    assert len(instance["cookie_name"]) == len("neutrino_") + 12
    assert config["gateway_url"] == "http://127.0.0.1:8317"
    assert config["models"] == ["m1", "m2"]
    assert config["context_lengths"] == {"m1": m1, "m2": m2}
    assert store.has_gateway_instances(DEVICE)
    assert store.uses_gateway_models(DEVICE)


def test_dsh_holds_no_key_for_an_account_whose_switch_is_off(unlocked, monkeypatch):
    from neutrino_hub.modules.clients import ai_keys

    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    store = DesiredStateStore()
    with_default(store, "lab", "ann", switched=("ann",))
    store.set_enabled_accounts(DEVICE, "dsh", ["lab", "ann"])
    ai_keys.settle_instance_keys(store, DEVICE, "dsh", "argon")
    store.set_want(DEVICE, "dsh", "running")

    desired, _ = store.compose(DEVICE, PLATFORM, ai_models=["m1"])

    lab, ann = desired["modules"]["dsh"]["config"]["instances"]
    assert (lab["account"], lab["gateway_key"]) == ("lab", "")
    assert ann["account"] == "ann" and ann["gateway_key"]
    assert "gateway_key_sealed" not in store.read(DEVICE, "dsh")["accounts"][0]


def test_a_machine_with_ayakaleaf_reads_the_gateway_s_models_until_it_goes(unlocked):
    store = DesiredStateStore()

    assert not store.uses_gateway_models(DEVICE)
    store.set_want(DEVICE, "ayakaleaf", "installed")
    assert store.uses_gateway_models(DEVICE)
    store.set_want(DEVICE, "ayakaleaf", "absent")
    assert not store.uses_gateway_models(DEVICE)


def test_the_ai_tools_section_reads_the_gateway_modules_from_the_one_read(unlocked):
    """A press written after the state's one read of the wants reaches no
    part of the state composed from that read."""
    store = DesiredStateStore()
    store.set_want(DEVICE, "hermes_webui", "absent")
    wanted = store.modules(DEVICE)
    store.set_want(DEVICE, "hermes_webui", "running")
    store.set_want(DEVICE, "ayakaleaf", "running")

    desired, _ = store.compose(DEVICE, PLATFORM, wanted=wanted)

    assert desired["ai_tools"]["is_forwarded"] is False
    assert not store.uses_gateway_models(DEVICE, wanted=wanted)
    assert store.uses_gateway_models(DEVICE)


@pytest.fixture
def shares(monkeypatch):
    """An App share module holding the guests the test sets, by machine and app id."""
    held: dict = {}
    module = types.ModuleType("neutrino_hub.modules.clients.web_shares")
    module.guest_accounts = lambda device_id, app_id: list(
        held.get((device_id, app_id), [])
    )
    monkeypatch.setitem(sys.modules, "neutrino_hub.modules.clients.web_shares", module)
    import neutrino_hub.modules.clients as clients_package

    monkeypatch.setattr(clients_package, "web_shares", module, raising=False)
    return held


def test_a_guest_account_module_carries_the_guests_of_its_page_s_shares(
    unlocked, shares
):
    store = DesiredStateStore()
    manifests = {
        "penpot": {"web_share": {"guest_login": "guest_account"}},
        "gitea": {"web_share": {"guest_login": "app"}},
    }
    shares[(DEVICE, f"penpot_{DEVICE}")] = [{**GUEST, "user_id": "u1"}]
    shares[(DEVICE, f"gitea_{DEVICE}")] = [GUEST]
    shares[("device-two", "penpot_device-two")] = [{**GUEST, "account": "guest-zz"}]

    penpot = store.agent_config(DEVICE, "penpot", {}, PLATFORM, manifests=manifests)
    gitea = store.agent_config(DEVICE, "gitea", {}, PLATFORM, manifests=manifests)

    assert penpot == {"guests": [GUEST]}
    assert "guests" not in gitea


def test_a_hub_with_no_web_share_module_sends_no_guest(unlocked, monkeypatch):
    monkeypatch.setitem(sys.modules, "neutrino_hub.modules.clients.web_shares", None)
    manifests = {"penpot": {"web_share": {"guest_login": "guest_account"}}}

    config = DesiredStateStore().agent_config(
        DEVICE, "penpot", {}, PLATFORM, manifests=manifests
    )

    assert config == {"guests": []}


def test_the_state_sends_ayakaleaf_its_secrets_names_and_container_digests(
    unlocked, monkeypatch
):
    from neutrino_hub.modules.devices import ayakaleaf, catalog

    monkeypatch.setattr(
        desired_state_module, "resolved_modules", catalog.resolved_modules
    )
    store = DesiredStateStore()
    ayakaleaf.ensure_config(store, DEVICE)
    store.set_want(DEVICE, "podman", "running")
    store.set_want(DEVICE, "ayakaleaf", "running")

    desired, _ = store.compose(DEVICE, PLATFORM, machine_slug="argon")

    config = desired["modules"]["ayakaleaf"]["config"]
    assert set(config) == {
        "secret",
        "password",
        "cookie_name",
        "local_name",
        "guests",
        "is_gateway_used",
    }
    assert config["local_name"] == "ayakaleaf.argon.localhost"
    assert desired["source_sets"]["ctan"]["variables"] == []
    names = [
        item["name"]
        for item in desired["modules"]["podman"]["config"]["hub_containers"]
    ]
    assert names == [
        "neutrino_ayakaleaf_mongo",
        "neutrino_ayakaleaf_redis",
        "neutrino_ayakaleaf",
    ]


def test_gitea_is_handed_the_local_port_of_its_ssh_entry(unlocked):
    store = DesiredStateStore()
    store.set_want(DEVICE, "gitea", "running")

    desired, _ = store.compose(DEVICE, PLATFORM, address="192.168.100.7")

    assert desired["modules"]["gitea"]["config"]["ssh_port"] == local_port(
        entry_id(f"gitea_{DEVICE}", "ssh")
    )
    assert 24000 <= desired["modules"]["gitea"]["config"]["ssh_port"] < 32000


def test_a_windows_machine_is_sent_each_accounts_login_password(unlocked):
    store = DesiredStateStore()
    from neutrino_hub.modules.credentials.vault import SecretVault

    login = SecretVault().add(
        kind="login", name="ann", secret={"username": "ann", "password": "pw-ann"}
    )
    DeviceAccountStore(store).add(
        DEVICE, DeviceAccount(account="ann", login_id=login.id)
    )
    store.set_enabled_accounts(DEVICE, "terminal", ["ann"])
    store.set_enabled_accounts(DEVICE, "ssh_server", ["ann"])

    windows, _ = store.compose(DEVICE, WINDOWS)
    linux, _ = store.compose(DEVICE, PLATFORM)

    assert (
        windows["modules"]["terminal"]["config"]["accounts"][0]["password"] == "pw-ann"
    )
    assert windows["modules"]["ssh_server"]["config"]["instances"][0]["password"] == (
        "pw-ann"
    )
    assert "password" not in linux["modules"]["terminal"]["config"]["accounts"][0]
    assert "pw-ann" not in json.dumps(store.read(DEVICE, "accounts"))


@pytest.mark.parametrize(
    "module",
    ["claude_code", "codex", "opencode", "copilot_cli", "gemini_cli", "pi", "agy"],
)
def test_a_command_line_program_is_sent_its_enabled_accounts_and_their_logins(
    unlocked, module
):
    """protocol.md, "The account layer in the state": ``{accounts: [{account,
    password}]}``, the login's password on Windows alone, and no secret."""
    store = DesiredStateStore()
    from neutrino_hub.modules.credentials.vault import SecretVault

    login = SecretVault().add(
        kind="login", name="ann", secret={"username": "ann", "password": "pw-ann"}
    )
    accounts = DeviceAccountStore(store)
    accounts.add(DEVICE, DeviceAccount(account="ann", login_id=login.id))
    accounts.add(DEVICE, DeviceAccount(account="bob"))
    store.set_enabled_accounts(DEVICE, module, ["bob", "ann"])
    store.set_want(DEVICE, module, "running")

    windows, _ = store.compose(DEVICE, WINDOWS)
    linux, _ = store.compose(DEVICE, PLATFORM)

    assert windows["modules"][module]["config"] == {
        "accounts": [
            {"account": "bob"},
            {"account": "ann", "password": "pw-ann"},
        ]
    }
    assert linux["modules"][module]["config"] == {
        "accounts": [{"account": "bob"}, {"account": "ann"}]
    }
    assert store.read(DEVICE, module) == {
        "accounts": [{"account": "bob"}, {"account": "ann"}]
    }


def test_forgetting_an_account_takes_it_out_of_every_module_and_names_them(unlocked):
    store = DesiredStateStore()
    with_accounts(store, "ann", "bob")
    store.set_enabled_accounts(DEVICE, "samba", ["ann", "bob"])
    store.set_enabled_accounts(DEVICE, "vscode", ["ann"])
    store.set_enabled_accounts(DEVICE, "codeg", ["bob"])

    modules = store.forget_account(DEVICE, "ann")

    assert sorted(modules) == ["samba", "vscode"]
    assert store.enabled_accounts(DEVICE, "samba") == ["bob"]
    assert store.enabled_accounts(DEVICE, "vscode") == []
    assert store.account_secret(DEVICE, "vscode", "ann", "token_sealed") == ""
    assert "ann" not in json.dumps(store.read(DEVICE, "vscode"))


def test_the_containers_machine_is_the_default_accounts_with_its_login_on_windows(
    unlocked,
):
    store = DesiredStateStore()
    from neutrino_hub.modules.credentials.vault import SecretVault

    login = SecretVault().add(
        kind="login", name="lab", secret={"username": "lab", "password": "pw-lab"}
    )
    DeviceAccountStore(store).add(
        DEVICE, DeviceAccount(account="lab", login_id=login.id), is_default=True
    )
    DeviceAccountStore(store).add(DEVICE, DeviceAccount(account="old"))
    stored = {
        "containers": [],
        "machine": {"account": "old", "cpus": 4, "memory_gib": 8, "disk_gib": 120},
    }
    available = store.available_accounts(DEVICE)
    default = store.default_account(DEVICE)

    windows = desired_state_module.podman_agent_config(
        stored, WINDOWS, available, default
    )
    darwin = desired_state_module.podman_agent_config(
        stored, {"os": "darwin", "arch": "arm64"}, available, default
    )
    linux = desired_state_module.podman_agent_config(
        stored, PLATFORM, available, default
    )
    store.write(DEVICE, "podman", stored)
    store.set_want(DEVICE, "podman", "running")
    composed, _ = store.compose(DEVICE, {"os": "darwin", "arch": "arm64"})

    assert windows["machine"] == {
        "account": "lab",
        "cpus": 4,
        "memory_gib": 8,
        "disk_gib": 120,
        "password": "pw-lab",
    }
    assert darwin["machine"] == {
        "account": "lab",
        "cpus": 4,
        "memory_gib": 8,
        "disk_gib": 120,
    }
    assert "machine" not in linux
    assert composed["modules"]["podman"]["config"]["machine"]["account"] == "lab"


def test_the_seat_password_is_generated_once_and_reset_on_demand(unlocked):
    store = DesiredStateStore()

    assert store.ensure_seat_password(DEVICE) is True
    first = store.seat_password(DEVICE)
    assert store.ensure_seat_password(DEVICE) is False
    store.reset_seat_password(DEVICE)

    assert first and store.seat_password(DEVICE) != first
    sealed = store.read(DEVICE, "rdp")
    assert "seat_password" not in json.dumps(sealed) or first not in json.dumps(sealed)


def test_forgetting_a_device_and_the_orphans_removes_their_directories(config):
    store = DesiredStateStore()
    store.set_want(DEVICE, "gitea", "running")
    store.set_want("device-two", "gitea", "running")

    store.forget(DEVICE)
    orphans = store.forget_orphans({"device-two"})

    assert not (config / "devices" / DEVICE).exists()
    assert orphans == []
    assert (config / "devices" / "device-two").is_dir()
    assert store.forget_orphans(set()) == ["device-two"]
    assert not (config / "devices" / "device-two").exists()


def test_ollama_s_settings_are_sent_and_never_its_kept_models():
    gpus = [{"vendor": "nvidia", "is_used": False}]
    assert ollama_agent_config({}) == {
        "keep_alive": "30m",
        "context_length": 65536,
        "answers": 1,
    }
    assert ollama_agent_config(
        {
            "keep_alive": "4h",
            "context_length": 16384,
            "answers": 4,
            "gpus": gpus,
            "kept_models": ["a:1"],
        }
    ) == {"keep_alive": "4h", "context_length": 16384, "answers": 4, "gpus": gpus}
    assert ollama_agent_config({"keep_alive": "2h", "gpus": [{"vendor": 1}]}) == {
        "keep_alive": "30m",
        "context_length": 65536,
        "answers": 1,
    }


@pytest.mark.parametrize("stored", [1024, 300000, "65536", True, 8192.0, None])
def test_a_stored_context_length_outside_its_bounds_is_sent_as_65536(stored):
    assert ollama_agent_config({"context_length": stored})["context_length"] == 65536


@pytest.mark.parametrize("stored", [0, 3, 8, "2", True, 2.0, None])
def test_stored_answers_at_once_outside_the_choices_are_sent_as_1(stored):
    sent = ollama_agent_config({"answers": stored})["answers"]
    assert (type(sent), sent) == (int, 1)


# --- the machine's default account ---


def with_default(
    store: DesiredStateStore, *names: str, switched=(), on=EVERY_ROW
) -> None:
    """The first name the device's default account, each in ``switched`` with
    the rows ``on`` on."""
    store.write(
        DEVICE,
        "accounts",
        {
            "default_account": names[0],
            "accounts": [
                {"account": name, "tool_configs": on if name in switched else {}}
                for name in names
            ],
        },
    )


def test_the_default_goes_first_in_every_list_a_set_writes(unlocked):
    store = DesiredStateStore()
    with_default(store, "lab", "ann")

    store.set_enabled_accounts(DEVICE, "terminal", ["ann", "lab"])
    store.set_enabled_accounts(DEVICE, "ssh_server", ["ann", "lab"])
    desired, _ = store.compose(DEVICE, PLATFORM)

    assert store.enabled_accounts(DEVICE, "terminal") == ["lab", "ann"]
    terminal = desired["modules"]["terminal"]["config"]["accounts"]
    instances = desired["modules"]["ssh_server"]["config"]["instances"]
    assert [entry["account"] for entry in terminal] == ["lab", "ann"]
    assert [entry["account"] for entry in instances] == ["lab", "ann"]


def test_terminal_and_the_ssh_server_hold_the_default_once_it_is_enabled(unlocked):
    store = DesiredStateStore()
    with_default(store, "lab")

    for module in store.default_modules(DEVICE):
        store.enable_default(DEVICE, module)
    desired, _ = store.compose(DEVICE, PLATFORM)

    assert store.default_modules(DEVICE) == ["terminal", "ssh_server"]
    assert desired["modules"]["terminal"]["config"]["accounts"][0]["account"] == "lab"
    assert desired["modules"]["ssh_server"]["want"] == "running"


@pytest.mark.parametrize(
    "default, switched, used",
    [("", (), True), ("lab", ("lab",), True), ("lab", ("ann",), False)],
    ids=["no_default", "switch_on", "switch_off"],
)
def test_the_container_modules_use_the_gateway_by_the_defaults_switch(
    unlocked, monkeypatch, default, switched, used
):
    from neutrino_hub.modules.devices import ayakaleaf, catalog, hermes_webui

    monkeypatch.setattr(
        desired_state_module, "resolved_modules", catalog.resolved_modules
    )
    store = DesiredStateStore()
    if default:
        with_default(store, "lab", "ann", switched=switched)
    else:
        store.write(DEVICE, "accounts", {"accounts": [{"account": "lab"}]})
    hermes_webui.ensure_config(store, DEVICE)
    ayakaleaf.ensure_config(store, DEVICE)
    for module in ("podman", "hermes_webui", "ayakaleaf"):
        store.set_want(DEVICE, module, "running")

    desired, _ = store.compose(DEVICE, PLATFORM, ai_models=["m1"])
    own, _ = store.compose(DEVICE, PLATFORM, ai_models=["m1"], is_hub_machine=True)

    for module in ("hermes_webui", "ayakaleaf"):
        assert store.is_gateway_used(DEVICE, module) is used
        assert desired["modules"][module]["config"]["is_gateway_used"] is used
    environment = [
        line
        for container in desired["modules"]["podman"]["config"]["hub_containers"]
        for line in container["environment"]
    ]
    gateway = [
        line for line in environment if line.startswith(("NEUTRINO_GATEWAY_", "AI_"))
    ]
    assert bool(gateway) is used
    assert desired["ai_tools"]["is_forwarded"] is used
    assert own["ai_tools"]["is_forwarded"] is False
    assert (own["ai_tools"]["gateway_port"] != 0) is used


def test_each_container_module_uses_the_gateway_by_its_own_row(unlocked, monkeypatch):
    """accounts.md: a system service follows its own row on the default
    account."""
    from neutrino_hub.modules.devices import ayakaleaf, catalog, hermes_webui

    monkeypatch.setattr(
        desired_state_module, "resolved_modules", catalog.resolved_modules
    )
    store = DesiredStateStore()
    with_default(store, "lab", switched=("lab",), on=rows("hermes_webui"))
    hermes_webui.ensure_config(store, DEVICE)
    ayakaleaf.ensure_config(store, DEVICE)
    for module in ("podman", "hermes_webui", "ayakaleaf"):
        store.set_want(DEVICE, module, "running")

    desired, _ = store.compose(DEVICE, PLATFORM, ai_models=["m1"])

    modules = desired["modules"]
    assert modules["hermes_webui"]["config"]["is_gateway_used"] is True
    assert modules["ayakaleaf"]["config"]["is_gateway_used"] is False
    environment = {
        container["name"]: container["environment"]
        for container in modules["podman"]["config"]["hub_containers"]
    }
    assert not [
        line
        for line in environment["neutrino_ayakaleaf"]
        if line.startswith(("NEUTRINO_GATEWAY_", "AI_"))
    ]
    assert desired["ai_tools"]["is_forwarded"] is True


def test_a_machine_with_no_default_is_composed_as_stored(unlocked):
    store = DesiredStateStore()
    with_accounts(store, "lab", "ann")
    store.set_enabled_accounts(DEVICE, "terminal", ["ann", "lab"])

    desired, _ = store.compose(DEVICE, PLATFORM)

    assert store.default_account(DEVICE) == ""
    terminal = desired["modules"]["terminal"]["config"]["accounts"]
    assert [entry["account"] for entry in terminal] == ["ann", "lab"]
    assert desired["modules"]["ssh_server"]["want"] == "stopped"


def test_siyuan_holds_no_key_for_an_account_whose_switch_is_off(unlocked, monkeypatch):
    from neutrino_hub.modules.clients import ai_keys

    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: None)
    store = DesiredStateStore()
    with_default(store, "lab", "ann", switched=("ann",))
    store.set_enabled_accounts(DEVICE, "siyuan", ["lab", "ann"])
    ai_keys.settle_instance_keys(store, DEVICE, "siyuan", "argon")
    store.set_want(DEVICE, "siyuan", "running")

    desired, _ = store.compose(DEVICE, PLATFORM, ai_models=["m1"])

    lab, ann = desired["modules"]["siyuan"]["config"]["instances"]
    assert (lab["account"], lab["gateway_key"]) == ("lab", "")
    assert ann["account"] == "ann" and ann["gateway_key"]
