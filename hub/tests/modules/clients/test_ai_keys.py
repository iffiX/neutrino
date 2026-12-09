"""One gateway key per client: minted on demand, revoked, minted again."""

import pytest

from neutrino_hub.modules.clients import ai_keys
from neutrino_hub.modules.clients.ai_keys import (
    client_credential,
    ensure_client_key,
    revoke_client_key,
)
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.cliproxyapi import ops as cliproxyapi_ops
from neutrino_hub.modules.cliproxyapi.ops import CliproxyApiConfigApplier, load_config
from tests.conftest import unlock_vault
from neutrino_hub.modules.devices.constants import DEVICE_AI_TOOL_CONFIG_KEYS


class StubServedModels:
    def __init__(self, model: str = "gpt-x"):
        self.model = model
        self.asked: list = []

    def default_model(self, *, port, client_key):
        self.asked.append((port, client_key))
        return self.model


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(cliproxyapi_ops, "UTILS_GENERATED_DIR", tmp_path / "generated")
    monkeypatch.setattr(
        CliproxyApiConfigApplier, "is_installed", property(lambda self: False)
    )
    return tmp_path


@pytest.fixture
def unlocked(config_dir, monkeypatch):
    unlock_vault(monkeypatch, config_dir)
    return config_dir


def test_the_first_ask_mints_a_labelled_key_and_the_next_returns_it(unlocked):
    registry = ClientRegistry()
    client_id = registry.create("alice")

    material = ensure_client_key(registry, registry.get(client_id))

    assert material
    keys = load_config().client_keys
    assert [key.name for key in keys] == ["client/alice"]
    assert ClientRegistry().get(client_id).ai_key_id == keys[0].id
    assert keys[0].open_key() == material
    assert ensure_client_key(ClientRegistry(), ClientRegistry().get(client_id)) == (
        material
    )
    assert len(load_config().client_keys) == 1


def test_a_locked_vault_mints_nothing(config_dir):
    registry = ClientRegistry()
    client_id = registry.create("alice")

    assert ensure_client_key(registry, registry.get(client_id)) is None
    assert ClientRegistry().get(client_id).ai_key_id is None
    assert load_config().client_keys == []


def test_revoke_removes_the_key_and_a_second_ensure_mints_a_new_one(unlocked):
    registry = ClientRegistry()
    client_id = registry.create("alice")
    first = ensure_client_key(registry, registry.get(client_id))

    revoke_client_key(registry, ClientRegistry().get(client_id))

    assert load_config().client_keys == []
    assert ClientRegistry().get(client_id).ai_key_id is None
    revoke_client_key(registry, ClientRegistry().get(client_id))

    second = ensure_client_key(registry, ClientRegistry().get(client_id))
    assert second and second != first


def test_a_key_removed_behind_the_record_is_minted_again(unlocked):
    registry = ClientRegistry()
    client_id = registry.create("alice")
    ensure_client_key(registry, registry.get(client_id))
    config = load_config()
    config.client_keys = []
    cliproxyapi_ops.save_config(config)

    material = ensure_client_key(registry, ClientRegistry().get(client_id))

    assert material
    assert ClientRegistry().get(client_id).ai_key_id == load_config().client_keys[0].id


def test_the_credential_is_the_clients_key_and_the_default_model(unlocked):
    registry = ClientRegistry()
    client_id = registry.create("alice")
    served = StubServedModels("claude-x")

    credential = client_credential(
        registry,
        registry.get(client_id),
        served_models=served,
    )

    port = load_config().listen_port
    assert credential == {
        "api_key": load_config().client_keys[0].open_key(),
        "model": "claude-x",
    }
    assert served.asked == [(port, credential["api_key"])]


def test_a_disabled_client_and_a_locked_vault_have_no_credential(
    config_dir, monkeypatch
):
    registry = ClientRegistry()
    client_id = registry.create("alice")
    served = StubServedModels()
    assert (
        client_credential(registry, registry.get(client_id), served_models=served)
        is None
    )

    unlock_vault(monkeypatch, config_dir)
    registry.set_disabled(client_id, True)

    assert (
        client_credential(
            registry,
            ClientRegistry().get(client_id),
            served_models=served,
        )
        is None
    )
    assert load_config().client_keys == []
    assert served.asked == []


def test_an_apply_that_refuses_does_not_undo_the_mint(unlocked, monkeypatch):
    def refuse(self, **kwargs):
        raise ValueError("no")

    monkeypatch.setattr(CliproxyApiConfigApplier, "apply_keys", refuse)
    registry = ClientRegistry()
    client_id = registry.create("alice")

    assert ensure_client_key(registry, registry.get(client_id))
    assert len(load_config().client_keys) == 1
    assert ai_keys.load_config().client_keys[0].name == "client/alice"


def test_a_new_key_is_handed_to_the_gateway_as_one_to_await_and_a_revoke_is_not(
    unlocked, monkeypatch
):
    handed: list = []
    monkeypatch.setattr(
        CliproxyApiConfigApplier,
        "apply_keys",
        lambda self, *, new_key=None: handed.append(new_key) or "reloaded",
    )
    registry = ClientRegistry()
    client_id = registry.create("alice")

    material = ensure_client_key(registry, registry.get(client_id))
    ensure_client_key(registry, ClientRegistry().get(client_id))
    revoke_client_key(registry, ClientRegistry().get(client_id))

    assert handed == [material, None]


# --- a managed device's key ---


def test_a_devices_key_is_minted_once_under_its_id_and_revoked(unlocked):
    material = ai_keys.ensure_device_key("dev-1", "box")

    held = load_config().device_keys["dev-1"]
    assert held.name == "device/box"
    assert held.open_key() == material
    assert ai_keys.ensure_device_key("dev-1", "box") == material
    assert len(load_config().device_keys) == 1
    assert load_config().client_keys == []

    ai_keys.revoke_device_key("dev-1")
    ai_keys.revoke_device_key("dev-1")

    assert load_config().device_keys == {}


def test_a_locked_vault_mints_no_device_key(config_dir):
    assert ai_keys.ensure_device_key("dev-1", "box") is None
    assert load_config().device_keys == {}


def test_a_devices_gateway_is_its_agents_forward_and_its_own_key(unlocked):
    assert ai_keys.device_gateway("dev-1") == {"gateway_url": "", "gateway_key": ""}
    material = ai_keys.ensure_device_key("dev-1", "box")

    assert ai_keys.device_gateway("dev-1") == {
        "gateway_url": "http://127.0.0.1:8317",
        "gateway_key": material,
    }


def test_the_hubs_own_machine_reaches_the_gateway_at_its_own_port(unlocked):
    material = ai_keys.ensure_device_key("dev-1", "box")
    config = load_config()
    config.listen_port = 9417
    cliproxyapi_ops.save_config(config)

    assert ai_keys.device_gateway("dev-1", is_hub_machine=True) == {
        "gateway_url": "http://127.0.0.1:9417",
        "gateway_key": material,
    }
    assert ai_keys.device_gateway("dev-1")["gateway_url"] == "http://127.0.0.1:8317"


def test_a_key_no_setting_holds_on_is_revoked_and_the_others_kept(
    unlocked, monkeypatch
):
    applied: list = []
    monkeypatch.setattr(ai_keys, "_apply", lambda **kwargs: applied.append(kwargs))
    kept = ai_keys.ensure_device_key("dev-on", "on")
    ai_keys.ensure_device_key("dev-cloudcli", "old")
    applied.clear()

    dropped = ai_keys.settle_device_keys(["dev-on"])
    again = ai_keys.settle_device_keys(["dev-on"])

    assert dropped == ["dev-cloudcli"]
    assert again == []
    assert applied == [{}]
    assert ai_keys.ensure_device_key("dev-on", "on") == kept


def test_the_served_models_are_probed_with_the_hubs_own_key(unlocked, monkeypatch):
    from neutrino_hub.modules.cliproxyapi.config import CliproxyApiClientKey
    from neutrino_hub.modules.cliproxyapi.ops import load_config, save_config

    class Served:
        def __init__(self):
            self.asked: list = []

        def served(self, *, port, client_key):
            self.asked.append((port, client_key))
            return True, ["m1", "m2"]

    served = Served()
    assert ai_keys.gateway_models(served) == []
    config = load_config()
    config.hub_key = CliproxyApiClientKey.generated("hub")
    save_config(config)

    assert ai_keys.gateway_models(served) == ["m1", "m2"]
    assert served.asked == [(config.listen_port, config.hub_key.open_key())]


@pytest.fixture
def module_store(unlocked, monkeypatch):
    """A desired state store under the same config directory, for a container module's file."""
    from neutrino_hub.modules.devices.desired_state import DesiredStateStore

    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", unlocked
    )
    return DesiredStateStore()


def test_a_container_module_s_key_is_minted_once_into_its_file_and_served(
    module_store, unlocked
):
    import yaml

    from neutrino_hub.modules.cliproxyapi.ops import load_module_keys

    material = ai_keys.ensure_module_key(module_store, "dev-1", "hermes_webui", "argon")

    assert material
    assert (
        ai_keys.ensure_module_key(module_store, "dev-1", "hermes_webui", "argon")
        == material
    )
    assert ai_keys.module_key(module_store, "dev-1", "hermes_webui") == material
    [(device_id, module, key)] = load_module_keys()
    assert (device_id, module, key.name) == (
        "dev-1",
        "hermes_webui",
        "device/argon/hermes_webui",
    )
    rendered = yaml.safe_load((unlocked / "generated" / "cliproxyapi.yaml").read_text())
    assert material in rendered["api-keys"]
    assert load_config().device_keys == {}


def test_a_container_module_s_key_is_voided_and_the_render_drops_it(
    module_store, unlocked
):
    import yaml

    from neutrino_hub.modules.cliproxyapi.ops import load_module_keys

    module_store.write("dev-1", "hermes_webui", {"port": 8787})
    material = ai_keys.ensure_module_key(module_store, "dev-1", "hermes_webui", "argon")

    ai_keys.revoke_module_key(module_store, "dev-1", "hermes_webui")

    assert module_store.read("dev-1", "hermes_webui") == {"port": 8787}
    assert ai_keys.module_key(module_store, "dev-1", "hermes_webui") == ""
    assert load_module_keys() == []
    rendered = yaml.safe_load((unlocked / "generated" / "cliproxyapi.yaml").read_text())
    assert material not in rendered["api-keys"]


def test_a_locked_vault_mints_no_container_module_key(config_dir, monkeypatch):
    from neutrino_hub.modules.devices.desired_state import DesiredStateStore

    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", config_dir
    )
    store = DesiredStateStore()

    assert ai_keys.ensure_module_key(store, "dev-1", "hermes_webui", "argon") is None
    assert store.read("dev-1", "hermes_webui") == {}


@pytest.mark.parametrize("module", ["siyuan", "dsh"])
def test_each_enabled_account_of_a_keyed_program_gets_its_own_key_and_a_disabled_one_loses_it(
    module_store, unlocked, module
):
    import yaml

    from neutrino_hub.modules.cliproxyapi.ops import load_module_keys

    switched_on(module_store, "ann", "bob", "cy")
    module_store.write(
        "dev-1",
        module,
        {
            "accounts": [{"account": "ann"}, {"account": "bob"}],
            "disabled": [{"account": "cy", "gateway_key_sealed": {"id": "x"}}],
        },
    )

    ai_keys.settle_instance_keys(module_store, "dev-1", module, "argon")

    held = module_store.read("dev-1", module)
    ann, bob = held["accounts"]
    assert held["disabled"] == [{"account": "cy"}]
    assert ai_keys.instance_key(ann) and ai_keys.instance_key(bob)
    assert ai_keys.instance_key(ann) != ai_keys.instance_key(bob)
    keys = {key.name for _, name, key in load_module_keys() if name == module}
    assert keys == {f"device/argon/{module}/ann", f"device/argon/{module}/bob"}
    rendered = yaml.safe_load((unlocked / "generated" / "cliproxyapi.yaml").read_text())
    assert ai_keys.instance_key(ann) in rendered["api-keys"]

    first = ai_keys.instance_key(ann)
    module_store.write(
        "dev-1", module, {"accounts": [held["accounts"][1]], "disabled": [ann]}
    )
    ai_keys.settle_instance_keys(module_store, "dev-1", module, "argon")

    held = module_store.read("dev-1", module)
    assert held["disabled"] == [{"account": "ann"}]
    rendered = yaml.safe_load((unlocked / "generated" / "cliproxyapi.yaml").read_text())
    assert first not in rendered["api-keys"]
    assert ai_keys.instance_key(held["accounts"][0]) in rendered["api-keys"]


def switched_on(store, *names: str, default: str = "", rows=None) -> None:
    """Write ``accounts.json`` of dev-1: each account with the rows named on, every row by default."""
    on = DEVICE_AI_TOOL_CONFIG_KEYS if rows is None else rows
    held = {
        "accounts": [
            {
                "account": name,
                "tool_configs": {row: {"is_enabled": True} for row in on},
            }
            for name in names
        ]
    }
    if default:
        held["default_account"] = default
    store.write("dev-1", "accounts", held)


def test_a_keyed_programs_key_follows_its_own_row_alone(module_store, unlocked):
    """accounts.md: SiYuan's key follows the ``siyuan`` row, DeepSeek
    Harness's the ``dsh`` row."""
    switched_on(module_store, "ann", rows=("siyuan", "claude"))
    for module in ("siyuan", "dsh"):
        module_store.write("dev-1", module, {"accounts": [{"account": "ann"}]})
        ai_keys.settle_instance_keys(module_store, "dev-1", module, "argon")

    assert ai_keys.instance_key(module_store.read("dev-1", "siyuan")["accounts"][0])
    assert not ai_keys.instance_key(module_store.read("dev-1", "dsh")["accounts"][0])


def test_each_container_modules_key_follows_its_own_row_on_the_default(
    module_store, unlocked
):
    """accounts.md: a container module's row on the default account decides
    its key alone."""
    module_store.set_want("dev-1", "hermes_webui", "running")
    module_store.set_want("dev-1", "astrbot", "running")
    switched_on(module_store, "ann", default="ann", rows=("astrbot",))

    ai_keys.settle_module_keys(module_store, "dev-1", "argon")

    assert ai_keys.module_key(module_store, "dev-1", "astrbot")
    assert ai_keys.module_key(module_store, "dev-1", "hermes_webui") == ""


@pytest.mark.parametrize("module", ["siyuan", "dsh"])
def test_an_enabled_account_of_a_keyed_program_whose_switch_is_off_holds_no_key(
    module_store, unlocked, module
):
    from neutrino_hub.modules.cliproxyapi.ops import load_module_keys

    switched_on(module_store, "ann")
    module_store.write(
        "dev-1", module, {"accounts": [{"account": "ann"}, {"account": "bob"}]}
    )

    ai_keys.settle_instance_keys(module_store, "dev-1", module, "argon")

    ann, bob = module_store.read("dev-1", module)["accounts"]
    assert ai_keys.instance_key(ann) and not ai_keys.instance_key(bob)

    module_store.write("dev-1", "accounts", {"accounts": [{"account": "ann"}]})
    ai_keys.settle_instance_keys(module_store, "dev-1", module, "argon")

    ann, _ = module_store.read("dev-1", module)["accounts"]
    assert "gateway_key_sealed" not in ann
    assert load_module_keys() == []


def test_the_container_modules_keys_follow_the_default_accounts_switch(
    module_store, unlocked
):
    from neutrino_hub.modules.cliproxyapi.ops import load_module_keys

    module_store.set_want("dev-1", "hermes_webui", "running")
    module_store.set_want("dev-1", "astrbot", "absent")
    switched_on(module_store, "ann", default="ann")

    ai_keys.settle_module_keys(module_store, "dev-1", "argon")

    first = ai_keys.module_key(module_store, "dev-1", "hermes_webui")
    assert first
    assert ai_keys.module_key(module_store, "dev-1", "astrbot") == ""

    module_store.write(
        "dev-1",
        "accounts",
        {"default_account": "ann", "accounts": [{"account": "ann"}]},
    )
    ai_keys.settle_module_keys(module_store, "dev-1", "argon")

    assert "gateway_key" not in module_store.read("dev-1", "hermes_webui")
    assert load_module_keys() == []

    switched_on(module_store, "ann", default="ann")
    ai_keys.settle_module_keys(module_store, "dev-1", "argon")

    again = ai_keys.module_key(module_store, "dev-1", "hermes_webui")
    assert again and again != first


def test_a_machine_with_no_default_keeps_its_container_modules_keys(
    module_store, unlocked
):
    module_store.set_want("dev-1", "ayakaleaf", "installed")
    module_store.write("dev-1", "accounts", {"accounts": [{"account": "ann"}]})

    ai_keys.settle_module_keys(module_store, "dev-1", "argon")

    assert ai_keys.module_key(module_store, "dev-1", "ayakaleaf")


@pytest.mark.parametrize("module", ["siyuan", "dsh"])
def test_a_key_already_held_stays_and_an_uninstall_voids_every_one(
    module_store, unlocked, module
):
    from neutrino_hub.modules.cliproxyapi.ops import load_module_keys

    switched_on(module_store, "ann")
    module_store.write("dev-1", module, {"accounts": [{"account": "ann"}]})
    ai_keys.settle_instance_keys(module_store, "dev-1", module, "argon")
    kept = ai_keys.instance_key(module_store.read("dev-1", module)["accounts"][0])

    ai_keys.settle_instance_keys(module_store, "dev-1", module, "argon")
    assert ai_keys.instance_key(module_store.read("dev-1", module)["accounts"][0]) == (
        kept
    )

    ai_keys.revoke_instance_keys(module_store, "dev-1", module)

    assert module_store.read("dev-1", module) == {"accounts": [{"account": "ann"}]}
    assert load_module_keys() == []


@pytest.mark.parametrize("module", ["siyuan", "dsh"])
def test_a_locked_vault_mints_no_key_for_a_keyed_program(
    config_dir, monkeypatch, module
):
    from neutrino_hub.modules.devices.desired_state import DesiredStateStore

    monkeypatch.setattr(
        "neutrino_hub.modules.devices.desired_state.UTILS_CONFIG_DIR", config_dir
    )
    store = DesiredStateStore()
    store.write(
        "dev-1",
        "accounts",
        {
            "accounts": [
                {"account": "ann", "tool_configs": {module: {"is_enabled": True}}}
            ]
        },
    )
    store.write("dev-1", module, {"accounts": [{"account": "ann"}]})

    ai_keys.settle_instance_keys(store, "dev-1", module, "argon")

    assert store.read("dev-1", module) == {"accounts": [{"account": "ann"}]}
    assert ai_keys.instance_key({"account": "ann"}) == ""


def test_the_gateway_default_model_is_the_saved_pick_while_it_is_served(config_dir):
    assert ai_keys.gateway_default_model(["m1", "m2"]) == "m1"
    config = load_config()
    config.default_model = "m2"
    cliproxyapi_ops.save_config(config)

    assert ai_keys.gateway_default_model(["m1", "m2"]) == "m2"
    assert ai_keys.gateway_default_model(["m1", "m3"]) == "m1"
    assert ai_keys.gateway_default_model([]) == ""
