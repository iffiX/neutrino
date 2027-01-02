"""The applier: resolving every sealed key, provider and client, before it renders."""

import json
from pathlib import Path

import httpx
import pytest
import yaml

import neutrino_hub.utils.json_file
from neutrino_hub.exceptions import AiAccountRefusedError, VaultLockedError
from neutrino_hub.modules.cliproxyapi import ops
from neutrino_hub.modules.cliproxyapi.config import CliproxyApiClientKey
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_GENERATED_NAME
from neutrino_hub.modules.cliproxyapi.ops import CliproxyApiConfigApplier
from neutrino_hub.modules.cliproxyapi.plugins import CLIPROXYAPI_INCREMENTAL
from neutrino_hub.modules.cliproxyapi.tested_source import read_tested_source
from neutrino_hub.modules.ai.registry import AiProviderRegistry
from neutrino_hub.modules.credentials.vault import SecretVault, unseal_bytes
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.engine_providers import ensure_engine_key
from neutrino_hub.modules.devices.module_table import module_row
from tests.conftest import unlock_vault

UNREACHABLE = (False, {"code": "gateway_unreachable", "params": {}}, [])
INCREMENTAL = CLIPROXYAPI_INCREMENTAL.id
NO_MODELS = (True, {"code": "gateway_no_models", "params": {}}, [])


@pytest.fixture()
def box(tmp_path, monkeypatch):
    """A config root and a generated directory of their own, nothing installed.

    The binary is declared absent so the applier renders and stops: a test that
    reached ``systemctl restart`` would bounce the gateway it runs on.
    """
    monkeypatch.setattr(neutrino_hub.utils.json_file, "UTILS_CONFIG_DIR", tmp_path)
    unlock_vault(monkeypatch, tmp_path)
    monkeypatch.setattr(ops, "UTILS_GENERATED_DIR", tmp_path / "generated")
    monkeypatch.setattr(
        CliproxyApiConfigApplier, "is_installed", property(lambda self: False)
    )
    return tmp_path


@pytest.fixture()
def installed_box(box, monkeypatch):
    """The same box with the gateway declared installed and systemctl stubbed.

    Staleness only means anything where there is a gateway to be behind, and a
    real ``systemctl restart`` would bounce the one this test runs on.
    """
    monkeypatch.setattr(
        CliproxyApiConfigApplier, "is_installed", property(lambda self: True)
    )
    monkeypatch.setattr(ops, "run", lambda *args, **kwargs: None)
    return box


def _rendered(box) -> dict:
    path = box / "generated" / CLIPROXYAPI_GENERATED_NAME
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_the_sealed_key_reaches_the_rendered_file(box):
    token_id = (
        SecretVault()
        .add(kind="token", name="relay key", secret={"value": "sealed-key"})
        .id
    )
    AiProviderRegistry().add(
        name="relay",
        kind="custom",
        base_url="https://relay.example/v1",
        secret_id=token_id,
    )
    message = CliproxyApiConfigApplier().apply()
    assert message == "rendered; the service is not installed yet"
    entries = _rendered(box)["openai-compatibility"][0]["api-key-entries"]
    assert entries == [{"api-key": "sealed-key"}]


def test_the_client_key_is_unsealed_into_the_rendered_file(box):
    config = ops.load_config()
    config.client_keys.append(CliproxyApiClientKey.generated("laptop"))
    ops.save_config(config)

    CliproxyApiConfigApplier().apply()

    stored_config = ops.load_config()
    material = stored_config.client_keys[0].open_key()
    assert _rendered(box)["api-keys"] == [material, stored_config.hub_key.open_key()]
    stored = (box / "cliproxyapi" / "cliproxyapi.json").read_text(encoding="utf-8")
    assert material not in stored


def test_the_first_apply_mints_the_hubs_own_key_and_later_ones_keep_it(box):
    """The gateway's key list is never empty once applied: with no key at
    all the gateway asks nobody for one, and the hub has nothing to probe
    with."""
    assert ops.load_config().hub_key is None

    CliproxyApiConfigApplier().apply()
    minted = ops.load_config().hub_key
    CliproxyApiConfigApplier().apply()

    assert minted is not None
    assert minted.name == "hub"
    assert ops.load_config().hub_key.id == minted.id
    assert _rendered(box)["api-keys"] == [minted.open_key()]
    stored = (box / "cliproxyapi" / "cliproxyapi.json").read_text(encoding="utf-8")
    assert minted.open_key() not in stored


def test_the_probe_key_is_the_hubs_own_before_any_clients(box):
    config = ops.load_config()
    assert config.probe_key() is None

    config.client_keys.append(CliproxyApiClientKey.generated("laptop"))
    assert config.probe_key() == config.client_keys[0].open_key()

    CliproxyApiConfigApplier().apply()
    applied = ops.load_config()
    assert applied.probe_key() == applied.hub_key.open_key()


def test_a_provider_with_no_sealed_key_renders_nothing(box):
    AiProviderRegistry().add(
        name="relay", kind="custom", base_url="https://relay.example/v1"
    )
    CliproxyApiConfigApplier().apply()
    assert "openai-compatibility" not in _rendered(box)


def test_the_management_key_is_generated_on_first_apply(box):
    CliproxyApiConfigApplier().apply()
    sealed = box / "cliproxyapi" / "management_key.sealed"
    working = box / "state" / "cliproxyapi" / "management.key"
    assert sealed.is_file()
    key = working.read_text(encoding="utf-8").strip()
    assert len(key) == 64
    document = _rendered(box)
    assert document["usage-statistics-enabled"] is True
    assert document["remote-management"]["secret-key"] == key
    assert document["remote-management"]["allow-remote"] is False
    # A second apply reuses the sealed key rather than rotating it.
    CliproxyApiConfigApplier().apply()
    assert working.read_text(encoding="utf-8").strip() == key


def test_a_dry_run_render_generates_no_key(box):
    rendered = CliproxyApiConfigApplier().render_with_stored_key()
    document = yaml.safe_load(rendered)
    assert "remote-management" not in document
    assert not (box / "cliproxyapi" / "management_key.sealed").exists()
    assert not (box / "state" / "cliproxyapi" / "management.key").exists()


def test_a_box_that_has_never_applied_is_stale(installed_box):
    assert CliproxyApiConfigApplier().is_serving_stale is True


def test_an_apply_leaves_nothing_stale(installed_box):
    applier = CliproxyApiConfigApplier()
    applier.apply()
    fingerprint = installed_box / "state" / "cliproxyapi" / "served_fingerprint.txt"
    assert len(fingerprint.read_text(encoding="utf-8").strip()) == 64
    assert applier.is_serving_stale is False


def test_a_change_after_an_apply_is_stale(installed_box):
    CliproxyApiConfigApplier().apply()
    config = ops.load_config()
    config.listen_port += 1
    ops.save_config(config)
    assert CliproxyApiConfigApplier().is_serving_stale is True


def test_a_provider_added_after_an_apply_is_stale(installed_box):
    CliproxyApiConfigApplier().apply()
    token_id = (
        SecretVault().add(kind="token", name="relay key", secret={"value": "k"}).id
    )
    AiProviderRegistry().add(
        name="relay",
        kind="custom",
        base_url="https://relay.example/v1",
        secret_id=token_id,
    )
    assert CliproxyApiConfigApplier().is_serving_stale is True


def test_the_gateways_own_rewrite_of_the_file_leaves_nothing_stale(installed_box):
    """The fingerprint is of what the applier wrote, not of what is there now.

    The gateway replaces the management key in its copy with a bcrypt hash on
    first read, which is not a change the panel should ask anybody to apply.
    """
    applier = CliproxyApiConfigApplier()
    applier.apply()
    path = installed_box / "generated" / CLIPROXYAPI_GENERATED_NAME
    path.write_text(
        path.read_text(encoding="utf-8").replace("secret-key:", "secret-key: $2a$"),
        encoding="utf-8",
    )
    assert applier.is_serving_stale is False


def test_a_box_without_the_gateway_is_never_stale(box):
    assert CliproxyApiConfigApplier().is_serving_stale is False


def test_the_served_models_are_listed_by_name(monkeypatch):
    """The gateway lists them in the order its providers registered; a
    person picking one in the client reads them by name."""

    class _Answer:
        is_success = True
        status_code = 200

        def json(self):
            return {
                "data": [
                    {"id": "gpt-5"},
                    {"id": "claude-opus-5"},
                    {"id": ""},
                    {"id": "gemini-3-pro"},
                ]
            }

    monkeypatch.setattr(ops.httpx, "get", lambda *args, **kwargs: _Answer())

    is_answered, _, served = ops.CliproxyApiConfigApplier().probe(
        port=8317, client_key="k"
    )

    assert is_answered
    assert served == ["claude-opus-5", "gemini-3-pro", "gpt-5"]


def test_a_probe_that_finds_nothing_to_serve_answers_a_code(monkeypatch):
    class _Answer:
        is_success = False
        status_code = 503

    monkeypatch.setattr(ops.httpx, "get", lambda *args, **kwargs: _Answer())
    applier = ops.CliproxyApiConfigApplier()

    assert applier.probe(port=8317, client_key=None) == (
        False,
        {"code": "gateway_no_probe_key", "params": {}},
        [],
    )
    assert applier.probe(port=8317, client_key="k") == (
        False,
        {"code": "gateway_probe_status", "params": {"status": 503}},
        [],
    )
    _Answer.is_success = True
    _Answer.json = lambda self: {"data": []}
    assert applier.probe(port=8317, client_key="k") == (
        True,
        {"code": "gateway_no_models", "params": {}},
        [],
    )


def scripted_probes(monkeypatch, answers: list) -> None:
    """Make every probe stale and each one return the next of ``answers``."""

    def probe(self, *, port, client_key):
        return answers.pop(0)

    monkeypatch.setattr(ops.CliproxyApiConfigApplier, "probe", probe)
    monkeypatch.setattr(ops, "CLIPROXYAPI_SERVED_MODELS_TTL_S", -1.0)


def sign_in(box) -> Path:
    """Write an account's token file into the gateway's auth directory."""
    auth = box / "state" / "cliproxyapi" / "auth"
    auth.mkdir(parents=True, exist_ok=True)
    token = auth / "claude-person.json"
    token.write_text('{"type":"claude"}', encoding="utf-8")
    return token


def keyed_provider(*, is_enabled: bool = True, is_keyed: bool = True) -> None:
    """Store a provider, turned on or off, with or without a key."""
    token_id = None
    if is_keyed:
        token_id = (
            SecretVault()
            .add(kind="token", name="relay key", secret={"value": "sealed-key"})
            .id
        )
    registry = AiProviderRegistry()
    record = registry.add(
        name="relay",
        kind="custom",
        base_url="https://relay.example/v1",
        secret_id=token_id,
    )
    registry.update(record.id, is_enabled=is_enabled)


def test_a_signed_in_account_or_a_keyed_provider_turned_on_is_a_credential(box):
    assert ops.has_credentials() is False

    keyed_provider(is_enabled=False)
    keyed_provider(is_keyed=False)
    (box / "state" / "cliproxyapi" / "auth").mkdir(parents=True)
    (box / "state" / "cliproxyapi" / "auth" / "notes.txt").write_text("x")
    assert ops.has_credentials() is False

    token = sign_in(box)
    assert ops.has_credentials() is True

    token.unlink()
    keyed_provider()
    assert ops.has_credentials() is True


def _engine(device_id, address, *names, module="ollama") -> dict:
    return {
        "module": module,
        "device_id": device_id,
        "address": address,
        "models": [
            {"name": name, "setting_context_length": 0, "trained_context_length": 0}
            for name in names
        ],
    }


def test_an_engine_that_serves_a_model_is_a_credential(box):
    ops.write_engines([_engine("d1", "", "a:1"), _engine("d2", "127.0.0.1:1")])
    assert ops.has_credentials() is False

    ops.write_engines([_engine("d1", "127.0.0.1:1", "a:1")])
    assert ops.has_credentials() is True


def test_every_render_carries_the_serving_engines_each_with_its_key(box):
    store = DesiredStateStore()
    assert ensure_engine_key(store, "d1", "ollama") is True
    sealed = module_row("ollama").sealed_fields[0]
    key = unseal_bytes(store.read("d1", "ollama")[sealed.key], sealed.aad).decode()
    ops.write_engines(
        [
            _engine("d1", "127.0.0.1:40001", "a:1"),
            _engine("d2", "", "b:1"),
            _engine("d3", "127.0.0.1:40003"),
            _engine("d4", "127.0.0.1:40004", "a:1"),
        ]
    )

    CliproxyApiConfigApplier().apply()

    entries = _rendered(box)["openai-compatibility"]
    assert entries == [
        {
            "name": "ollama-d1",
            "base-url": "http://127.0.0.1:40001/v1",
            "models": [{"name": "a:1", "alias": "a:1"}],
            "priority": -1,
            "api-key-entries": [{"api-key": key}],
        },
        {
            "name": "ollama-d4",
            "base-url": "http://127.0.0.1:40004/v1",
            "models": [{"name": "a:1", "alias": "a:1"}],
            "priority": -2,
        },
    ]
    assert "ollama-d1" in CliproxyApiConfigApplier().render_with_stored_key()


def test_the_stored_engines_read_back_without_an_entry_of_another_shape(box):
    engines = [_engine("d1", "127.0.0.1:40001", "a:1"), _engine("d2", "", "b:1")]
    path = box / "state" / "cliproxyapi" / "engine_providers.json"
    ops.write_engines(engines)
    assert path.stat().st_mode & 0o777 == 0o600
    assert ops.read_engines() == engines

    broken = [
        _engine("", "127.0.0.1:40002", "b:1"),
        _engine("d3", "nowhere", "c:1"),
        {**_engine("d4", ""), "models": [3]},
        {**_engine("d5", ""), "module": 1},
        "d6",
    ]
    ops.write_engines([*broken, *engines])
    assert ops.read_engines() == engines
    path.write_text("[]", encoding="utf-8")
    assert ops.read_engines() == []


def test_the_two_files_of_an_earlier_version_are_deleted(box):
    state = box / "state" / "cliproxyapi"
    state.mkdir(parents=True, exist_ok=True)
    for name in ("ollama_providers.json", "ollama_lengths.json"):
        (state / name).write_text("{}", encoding="utf-8")

    ops.remove_retired_engine_files()
    ops.remove_retired_engine_files()

    assert not list(state.glob("ollama_*"))


def test_a_failed_or_empty_probe_leaves_the_last_list_that_held_a_name(
    box, monkeypatch
):
    sign_in(box)
    scripted_probes(
        monkeypatch,
        [(True, None, ["a", "b"]), UNREACHABLE, NO_MODELS, (True, None, ["a", "c"])],
    )
    cache = ops.CliproxyApiServedModelCache()

    answers = [cache.served(port=8317, client_key="k") for _ in range(4)]

    assert answers == [
        (True, ["a", "b"]),
        (False, ["a", "b"]),
        (True, ["a", "b"]),
        (True, ["a", "c"]),
    ]


def test_the_last_list_that_held_a_name_outlives_a_restart(box, monkeypatch):
    keyed_provider()
    stored = box / "state" / "cliproxyapi" / "served_models.json"
    scripted_probes(monkeypatch, [UNREACHABLE, (True, None, ["a"]), UNREACHABLE])

    assert ops.CliproxyApiServedModelCache().served(port=8317, client_key="k") == (
        False,
        [],
    )
    assert not stored.exists()
    assert (
        ops.CliproxyApiServedModelCache().default_model(port=8317, client_key="k")
        == "a"
    )
    assert ops.CliproxyApiServedModelCache().served(port=8317, client_key="k") == (
        False,
        ["a"],
    )
    assert json.loads(stored.read_text(encoding="utf-8")) == {"models": ["a"]}


def test_a_failed_or_empty_probe_with_no_credential_empties_the_list(box, monkeypatch):
    token = sign_in(box)
    stored = box / "state" / "cliproxyapi" / "served_models.json"
    scripted_probes(
        monkeypatch,
        [
            (True, None, ["a", "b"]),
            NO_MODELS,
            UNREACHABLE,
            UNREACHABLE,
            (True, None, ["c"]),
        ],
    )
    cache = ops.CliproxyApiServedModelCache()
    assert cache.served(port=8317, client_key="k") == (True, ["a", "b"])

    token.unlink()

    assert cache.served(port=8317, client_key="k") == (True, [])
    assert cache.served(port=8317, client_key="k") == (False, [])
    assert json.loads(stored.read_text(encoding="utf-8")) == {"models": []}
    restarted = ops.CliproxyApiServedModelCache()
    assert restarted.default_model(port=8317, client_key="k") == ""
    assert restarted.served(port=8317, client_key="k") == (True, ["c"])


def test_elsewhere_an_apply_restarts_the_child(
    elsewhere, installed_box, fake_controller
):
    assert CliproxyApiConfigApplier().apply().endswith("restarted")
    assert fake_controller.verbs() == [("restart", "cliproxyapi")]


# --- a change of keys is reloaded in place ---


class Gateway:
    """The running gateway as the probe sees it: each answer from a script."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.asked: list = []

    def probe(self, *, port, client_key):
        self.asked.append((port, client_key))
        status = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if status is None:
            return False, {"code": "gateway_unreachable", "params": {}}, []
        if status == 200:
            return True, None, ["m"]
        return False, {"code": "gateway_probe_status", "params": {"status": status}}, []

    def install(self, monkeypatch) -> "Gateway":
        """Answer every applier's probe from this script."""
        monkeypatch.setattr(
            CliproxyApiConfigApplier,
            "probe",
            lambda applier, **kwargs: self.probe(**kwargs),
        )
        return self


@pytest.fixture()
def served_box(installed_box, monkeypatch):
    """An installed box that has applied once, with every restart recorded and
    no real waiting."""
    restarts: list = []
    monkeypatch.setattr(ops, "run", lambda command, **kwargs: restarts.append(command))
    monkeypatch.setattr(ops.time, "sleep", lambda seconds: None)
    CliproxyApiConfigApplier().apply()
    restarts.clear()
    return installed_box, restarts


def _add_client_key(name: str) -> str:
    config = ops.load_config()
    key = CliproxyApiClientKey.generated(name)
    config.client_keys.append(key)
    ops.save_config(config)
    return key.open_key()


def test_a_new_key_is_written_in_place_and_awaited_with_no_restart(
    served_box, monkeypatch
):
    box, restarts = served_box
    served = box / "generated" / CLIPROXYAPI_GENERATED_NAME
    inode = served.stat().st_ino
    gateway = Gateway([401, 401, 200])
    gateway.install(monkeypatch)
    material = _add_client_key("client/alice")

    assert CliproxyApiConfigApplier().apply_keys(new_key=material) == "reloaded"

    assert served.stat().st_ino == inode
    assert served.stat().st_mode & 0o777 == 0o600
    assert material in _rendered(box)["api-keys"]
    assert [key for _, key in gateway.asked] == [material] * 3
    assert restarts == []
    assert not CliproxyApiConfigApplier().is_serving_stale


def test_a_render_equal_to_the_served_one_writes_nothing_and_restarts_nothing(
    served_box, monkeypatch
):
    box, restarts = served_box
    served = box / "generated" / CLIPROXYAPI_GENERATED_NAME
    before = served.stat().st_mtime_ns
    gateway = Gateway([200])
    gateway.install(monkeypatch)

    assert CliproxyApiConfigApplier().apply_keys(new_key="k") == "unchanged"

    assert served.stat().st_mtime_ns == before
    assert gateway.asked == []
    assert restarts == []


def test_a_removed_key_is_reloaded_without_a_wait(served_box, monkeypatch):
    box, restarts = served_box
    _add_client_key("client/bob")
    CliproxyApiConfigApplier().apply_keys(new_key=None)
    config = ops.load_config()
    config.client_keys = []
    ops.save_config(config)
    gateway = Gateway([200])
    gateway.install(monkeypatch)

    assert CliproxyApiConfigApplier().apply_keys() == "reloaded"

    assert gateway.asked == []
    assert restarts == []


def test_a_gateway_that_never_takes_the_key_is_restarted_and_awaited(
    served_box, monkeypatch
):
    _box, restarts = served_box
    monkeypatch.setattr(ops, "CLIPROXYAPI_RELOAD_WAIT_S", 0)
    gateway = Gateway([401, None, None, 200])
    gateway.install(monkeypatch)
    material = _add_client_key("client/carol")

    assert CliproxyApiConfigApplier().apply_keys(new_key=material) == "restarted"

    assert restarts == [["systemctl", "restart", "neutrino_hub_cliproxyapi.service"]]
    assert len(gateway.asked) == 4


def test_a_restart_that_never_listens_still_answers_after_its_bound(
    served_box, monkeypatch
):
    _box, restarts = served_box
    monkeypatch.setattr(ops, "CLIPROXYAPI_RELOAD_WAIT_S", 0)
    monkeypatch.setattr(ops, "CLIPROXYAPI_RESTART_WAIT_S", 0)
    Gateway([None]).install(monkeypatch)
    material = _add_client_key("client/dan")

    assert CliproxyApiConfigApplier().apply_keys(new_key=material) == "restarted"
    assert len(restarts) == 1


def test_elsewhere_a_gateway_that_never_takes_the_key_restarts_the_child(
    elsewhere, fake_controller, served_box, monkeypatch
):
    monkeypatch.setattr(ops, "CLIPROXYAPI_RELOAD_WAIT_S", 0)
    Gateway([401, 200]).install(monkeypatch)
    material = _add_client_key("client/erin")
    fake_controller.calls.clear()

    assert CliproxyApiConfigApplier().apply_keys(new_key=material) == "restarted"
    assert fake_controller.verbs() == [("restart", "cliproxyapi")]


def test_elsewhere_a_new_key_is_reloaded_with_no_restart(
    elsewhere, fake_controller, served_box, monkeypatch
):
    Gateway([200]).install(monkeypatch)
    before = list(fake_controller.verbs())
    material = _add_client_key("client/fay")

    assert CliproxyApiConfigApplier().apply_keys(new_key=material) == "reloaded"
    assert fake_controller.verbs() == before


# --- the plugins' switches are reloaded in place ---


class LoadedPlugins:
    """The gateway's list of its plugins, each answer from a script."""

    def __init__(self, monkeypatch, *answers):
        self.answers = list(answers)
        self.count = 0
        monkeypatch.setattr(
            ops.CliproxyApiAccountClient, "loaded_plugins", lambda client: self.next()
        )

    def next(self):
        self.count += 1
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


@pytest.fixture()
def plugin_box(served_box, monkeypatch, tmp_path):
    """A served box whose package has every plugin of the table."""
    monkeypatch.setattr(ops, "plugin_library_path", lambda plugin: Path(__file__))
    Gateway([200]).install(monkeypatch)
    LoadedPlugins(monkeypatch, {INCREMENTAL: True})
    CliproxyApiConfigApplier().apply()
    served_box[1].clear()
    return served_box


def _switch(**switches) -> None:
    config = ops.load_config()
    config.switch_plugins(switches)
    ops.save_config(config)


def test_a_library_this_hub_does_not_have_is_left_out(box, monkeypatch, tmp_path):
    monkeypatch.setattr(ops, "plugin_library_path", lambda plugin: tmp_path / "absent")
    CliproxyApiConfigApplier().apply()

    assert ops.carried_plugins() == []
    assert "plugins" not in _rendered(box)


def test_a_switch_is_written_in_place_and_awaited_with_no_restart(
    plugin_box, monkeypatch
):
    box, restarts = plugin_box
    served = box / "generated" / CLIPROXYAPI_GENERATED_NAME
    inode = served.stat().st_ino
    _switch(incremental=False)
    loaded = LoadedPlugins(monkeypatch, None, {INCREMENTAL: True}, {})

    assert CliproxyApiConfigApplier().apply_plugins() == "reloaded"

    assert served.stat().st_ino == inode
    assert "plugins" not in _rendered(box)
    assert loaded.count == 3
    assert restarts == []
    assert not CliproxyApiConfigApplier().is_serving_stale


def test_a_library_that_does_not_load_restarts_nothing(plugin_box, monkeypatch):
    _box, restarts = plugin_box
    _switch(incremental=False)
    LoadedPlugins(monkeypatch, {})
    CliproxyApiConfigApplier().apply_plugins()
    monkeypatch.setattr(ops, "CLIPROXYAPI_RELOAD_WAIT_S", 0)
    _switch(incremental=True)
    LoadedPlugins(monkeypatch, {INCREMENTAL: False})

    assert CliproxyApiConfigApplier().apply_plugins() == "reloaded"
    assert restarts == []


def test_a_gateway_that_does_not_read_the_switch_is_restarted(plugin_box, monkeypatch):
    _box, restarts = plugin_box
    monkeypatch.setattr(ops, "CLIPROXYAPI_RELOAD_WAIT_S", 0)
    _switch(incremental=False)
    LoadedPlugins(monkeypatch, {INCREMENTAL: True})

    assert CliproxyApiConfigApplier().apply_plugins() == "restarted"
    assert restarts == [["systemctl", "restart", "neutrino_hub_cliproxyapi.service"]]


def test_a_package_with_another_plugin_is_applied_once_at_the_start(
    served_box, monkeypatch
):
    """The file an earlier version left holds no plugin."""
    box, restarts = served_box
    assert CliproxyApiConfigApplier().settle_plugins() == ""
    monkeypatch.setattr(ops, "plugin_library_path", lambda plugin: Path(__file__))
    LoadedPlugins(monkeypatch, {INCREMENTAL: True})

    assert CliproxyApiConfigApplier().settle_plugins() == "reloaded"
    assert list(_rendered(box)["plugins"]["configs"]) == [INCREMENTAL]
    before = (box / "generated" / CLIPROXYAPI_GENERATED_NAME).stat().st_mtime_ns
    assert CliproxyApiConfigApplier().settle_plugins() == ""
    after = (box / "generated" / CLIPROXYAPI_GENERATED_NAME).stat().st_mtime_ns
    assert after == before
    assert restarts == []


def test_the_start_serves_nothing_where_nothing_was_served(installed_box, monkeypatch):
    monkeypatch.setattr(ops, "plugin_library_path", lambda plugin: Path(__file__))

    assert CliproxyApiConfigApplier().settle_plugins() == ""
    assert not (installed_box / "generated" / CLIPROXYAPI_GENERATED_NAME).exists()


def test_a_box_that_never_applied_is_applied_whole(installed_box, monkeypatch):
    restarts: list = []
    monkeypatch.setattr(ops, "run", lambda command, **kwargs: restarts.append(command))

    assert CliproxyApiConfigApplier().apply_keys(new_key="k").endswith("restarted")
    assert restarts == [["systemctl", "restart", "neutrino_hub_cliproxyapi.service"]]


def test_the_default_model_is_the_saved_pick_while_the_gateway_serves_it(
    box, monkeypatch
):
    keyed_provider()
    config = ops.load_config()
    config.default_model = "c"
    ops.save_config(config)
    scripted_probes(
        monkeypatch, [(True, None, ["a", "b", "c"]), (True, None, ["a", "b"])]
    )
    cache = ops.CliproxyApiServedModelCache()

    assert cache.default_model(port=8317, client_key="k") == "c"
    assert cache.default_model(port=8317, client_key="k") == "a"


class ListedNames:
    """The gateway's own list of names, each answer from a script."""

    def __init__(self, monkeypatch, *answers):
        self.answers = list(answers)
        monkeypatch.setattr(ops.httpx, "get", self.get)

    def get(self, *args, **kwargs):
        del args, kwargs
        names = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        return httpx.Response(200, json={"data": [{"id": name} for name in names]})


def test_a_tested_provider_has_the_prefix_until_it_is_taken_away(
    served_box, monkeypatch
):
    """In place and with no restart, and the page's apply bar stays dark."""
    box, restarts = served_box
    keyed_provider()
    provider_id = AiProviderRegistry().list_records()[0].id
    CliproxyApiConfigApplier().apply()
    restarts.clear()
    ListedNames(monkeypatch, ["m"], ["m"], ["m", "neutrino_test/m"])

    CliproxyApiConfigApplier().mark_tested_source(provider_id, is_account=False)

    assert _rendered(box)["openai-compatibility"][0]["prefix"] == "neutrino_test"
    assert not CliproxyApiConfigApplier().is_serving_stale
    assert read_tested_source() == {"id": provider_id, "is_account": False}

    gone = ListedNames(monkeypatch, ["neutrino_test/m"], ["neutrino_test/m"], ["m"])
    CliproxyApiConfigApplier().unmark_tested_source()

    assert gone.answers == [["m"]]
    assert "prefix" not in _rendered(box)["openai-compatibility"][0]
    assert not CliproxyApiConfigApplier().is_serving_stale
    assert read_tested_source() is None
    assert restarts == []


def test_a_prefix_that_cannot_be_rendered_away_is_kept_for_a_later_try(
    served_box, monkeypatch
):
    ListedNames(monkeypatch, ["neutrino_test/m"])
    applier = CliproxyApiConfigApplier()
    applier.mark_tested_source("p1", is_account=False)

    def refuse(applier):
        raise VaultLockedError()

    with monkeypatch.context() as locked:
        locked.setattr(CliproxyApiConfigApplier, "_rewrite_served", refuse)
        with pytest.raises(VaultLockedError):
            applier.unmark_tested_source()
    assert read_tested_source() == {"id": "p1", "is_account": False}
    ListedNames(monkeypatch, ["m"])
    applier.unmark_tested_source()
    assert read_tested_source() is None


def test_a_tested_account_gets_its_prefix_from_the_gateway(served_box, monkeypatch):
    """An account removed meanwhile has no prefix to take away, and a gateway
    that is away keeps the record."""
    written = []
    refusal = []

    def set_prefix(client, name, prefix):
        del client
        written.append((name, prefix))
        if refusal:
            raise AiAccountRefusedError(refusal[0])

    monkeypatch.setattr(ops.CliproxyApiAccountClient, "set_prefix", set_prefix)
    ListedNames(monkeypatch, ["neutrino_test/m"])
    applier = CliproxyApiConfigApplier()

    applier.mark_tested_source("claude-a.json", is_account=True)
    assert written == [("claude-a.json", "neutrino_test")]

    refusal.append("gateway_unreachable")
    with pytest.raises(AiAccountRefusedError):
        applier.unmark_tested_source()
    assert read_tested_source() == {"id": "claude-a.json", "is_account": True}

    refusal[0] = "unknown_account"
    ListedNames(monkeypatch, ["m"])
    applier.unmark_tested_source()
    assert written[-1] == ("claude-a.json", "")
    assert read_tested_source() is None
    applier.unmark_tested_source()
    assert len(written) == 3


def test_the_names_a_test_adds_reach_no_reader_of_the_served_list(monkeypatch):
    ListedNames(monkeypatch, ["neutrino_test/m", "m"], ["neutrino_test/m"])
    applier = CliproxyApiConfigApplier()
    assert applier.probe(port=8317, client_key="k") == (True, None, ["m"])
    assert applier.probe(port=8317, client_key="k") == NO_MODELS
