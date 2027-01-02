"""Making the AI gateway's configuration true on the box.

Not pure: writes the generated file, restarts the unit, and probes the
running service. On macOS and Windows the gateway is a child of the hub's one
service, restarted through the process controller. A change of the keys or of
the plugins' switches alone is written into the served file in place. The
gateway watches that file and reloads it without a restart.
"""

import contextlib
import hashlib
import json
import logging
import os
import tempfile
import time
from pathlib import Path

import httpx
import yaml

from neutrino_hub.exceptions import AiAccountRefusedError
from neutrino_hub.platforms.detect import is_linux, process_controller
from neutrino_hub.system.constants import SYSTEM_SYSTEMD_DIR
from neutrino_hub.utils import constants, json_file
from neutrino_hub.utils.constants import UTILS_GENERATED_DIR
from neutrino_hub.utils.json_file import (
    read_config,
    rewrite_generated,
    write_config,
    write_generated,
)
from neutrino_hub.utils.subprocess_run import run

from neutrino_hub.modules.cliproxyapi.accounts import CliproxyApiAccountClient
from neutrino_hub.modules.cliproxyapi.config import (
    CliproxyApiClientKey,
    CliproxyApiConfig,
)
from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_AUTH_RELATIVE,
    CLIPROXYAPI_BINARY_PATH,
    CLIPROXYAPI_ENGINES_RELATIVE,
    CLIPROXYAPI_ENGINES_RETIRED_RELATIVES,
    CLIPROXYAPI_GENERATED_NAME,
    CLIPROXYAPI_HUB_KEY_NAME,
    CLIPROXYAPI_KEY_REFUSED_STATUSES,
    CLIPROXYAPI_RELOAD_POLL_S,
    CLIPROXYAPI_RELOAD_WAIT_S,
    CLIPROXYAPI_RESTART_WAIT_S,
    CLIPROXYAPI_SERVED_FINGERPRINT_RELATIVE,
    CLIPROXYAPI_SERVED_MODELS_RELATIVE,
    CLIPROXYAPI_SERVED_MODELS_TTL_S,
    CLIPROXYAPI_SUPERVISED_NAME,
    CLIPROXYAPI_TEST_PREFIX,
    CLIPROXYAPI_UNIT,
)
from neutrino_hub.modules.cliproxyapi.management_key import (
    read_management_key,
    resolve_management_key,
)
from neutrino_hub.modules.cliproxyapi.plugins import (
    CLIPROXYAPI_PLUGINS,
    plugin_library_path,
)
from neutrino_hub.modules.cliproxyapi.renderer import (
    CliproxyApiConfigRenderer,
    engine_provider_id,
)
from neutrino_hub.modules.cliproxyapi.tested_source import (
    is_marked_name,
    read_tested_source,
    write_tested_source,
)
from neutrino_hub.modules.ai.registry import AiProviderRegistry
from neutrino_hub.modules.credentials.vault import unseal_bytes
from neutrino_hub.modules.devices.constants import (
    DEVICE_CONFIG_DIR_NAME,
    DEVICE_ENABLED_ACCOUNTS_KEY,
    DEVICE_ENGINE_KEY_KEY,
    DEVICE_INSTANCE_GATEWAY_KEY,
    DEVICE_MODULE_GATEWAY_KEY,
)
from neutrino_hub.modules.devices.module_table import (
    gateway_module_names,
    module_row,
)

LOGGER = logging.getLogger(__name__)

CLIPROXYAPI_CONFIG_PATH = "cliproxyapi/cliproxyapi.json"
PROBE_TIMEOUT_S = 5


def load_config() -> CliproxyApiConfig:
    """Read the stored settings, empty defaults when the file is missing.

    Returns:
        The parsed configuration.
    """
    try:
        return CliproxyApiConfig.from_dict(read_config(CLIPROXYAPI_CONFIG_PATH))
    except FileNotFoundError:
        return CliproxyApiConfig()


def load_module_keys() -> list:
    """The gateway key of every module that uses the gateway, on every device.

    Returns:
        ``(device_id, module, key)`` for each module file under
        ``config/devices/`` that holds a sealed key, and for each enabled
        account's key of a program run as an account, by device and in the
        description table's order; none while the directory cannot be read.
    """
    root = json_file.UTILS_CONFIG_DIR / DEVICE_CONFIG_DIR_NAME
    try:
        directories = sorted(root.iterdir())
    except OSError:
        return []
    found = []
    for directory in directories:
        if not directory.is_dir():
            continue
        for module in gateway_module_names():
            path = f"{DEVICE_CONFIG_DIR_NAME}/{directory.name}/{module}.json"
            try:
                held = read_config(path)
            except (FileNotFoundError, ValueError):
                continue
            if not isinstance(held, dict):
                continue
            stored = [held.get(DEVICE_MODULE_GATEWAY_KEY)] + [
                record.get(DEVICE_INSTANCE_GATEWAY_KEY)
                for record in held.get(DEVICE_ENABLED_ACCOUNTS_KEY) or []
                if isinstance(record, dict)
            ]
            for entry in stored:
                key = CliproxyApiClientKey.from_stored(entry)
                if key is not None:
                    found.append((directory.name, module, key))
    return found


def save_config(config: CliproxyApiConfig) -> None:
    """Write the settings back.

    Args:
        config: The configuration to store.
    """
    write_config(CLIPROXYAPI_CONFIG_PATH, config.to_dict())


def carried_plugins() -> list:
    """The gateway's plugins whose library this hub has.

    Returns:
        Rows of the plugin table, in its order; none in a checkout.
    """
    return [
        plugin
        for plugin in CLIPROXYAPI_PLUGINS
        if plugin_library_path(plugin).is_file()
    ]


def read_served_fingerprint() -> str:
    """Read the fingerprint of the YAML the last apply handed the gateway.

    Returns:
        The stored sha256 hex digest, or empty when no apply has recorded one.
    """
    try:
        return _fingerprint_path().read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def write_served_fingerprint(rendered: str) -> None:
    """Record the sha256 of the YAML an apply has just written.

    Args:
        rendered: The text the applier wrote, before the gateway reads it.

    Raises:
        OSError: If the state file cannot be written.
    """
    path = _fingerprint_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, staged = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(fingerprint_of(rendered) + "\n")
        os.chmod(staged, 0o600)
        os.replace(staged, path)
    except BaseException:
        Path(staged).unlink(missing_ok=True)
        raise


def fingerprint_of(rendered: str) -> str:
    """The sha256 hex digest of a rendered configuration.

    Args:
        rendered: The rendered YAML.

    Returns:
        The digest.
    """
    return hashlib.sha256(rendered.encode("utf-8")).hexdigest()


def ensure_auth_dir() -> Path:
    """Make the directory the gateway keeps signed-in accounts in.

    The token files are state, not configuration: they hold live provider
    credentials, they are never rendered from ``config/`` and a backup does
    not carry them.

    Returns:
        The directory, readable by root alone.

    Raises:
        OSError: If it cannot be created.
    """
    path = constants.UTILS_STATE_ROOT / CLIPROXYAPI_AUTH_RELATIVE
    path.mkdir(parents=True, exist_ok=True)
    path.chmod(0o700)
    return path


def _fingerprint_path() -> Path:
    # Resolved per call, against the state root as it is right now.
    return constants.UTILS_STATE_ROOT / CLIPROXYAPI_SERVED_FINGERPRINT_RELATIVE


def _served_models_path() -> Path:
    # Resolved per call, against the state root as it is right now.
    return constants.UTILS_STATE_ROOT / CLIPROXYAPI_SERVED_MODELS_RELATIVE


def _engines_path() -> Path:
    # Resolved per call, against the state root as it is right now.
    return constants.UTILS_STATE_ROOT / CLIPROXYAPI_ENGINES_RELATIVE


def _is_engine(entry) -> bool:
    """Whether one stored entry has an engine's shape."""
    if not isinstance(entry, dict):
        return False
    address, models = entry.get("address"), entry.get("models")
    return (
        all(
            isinstance(entry.get(key), str) and entry[key]
            for key in ("module", "device_id")
        )
        and isinstance(address, str)
        and (not address or _is_address(address))
        and isinstance(models, list)
        and all(
            isinstance(model, dict)
            and isinstance(model.get("name"), str)
            and isinstance(model.get("setting_context_length"), int)
            and isinstance(model.get("trained_context_length"), int)
            for model in models
        )
    )


def _is_address(address: str) -> bool:
    """Whether an address is ``host:port``."""
    host, _, port = address.rpartition(":")
    return bool(host) and port.isdigit()


def _read_served_models() -> list:
    """The stored served list; empty when none is stored or it does not read."""
    try:
        held = json.loads(_served_models_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    models = held.get("models") if isinstance(held, dict) else None
    if not isinstance(models, list):
        return []
    return [name for name in models if isinstance(name, str) and name]


def read_engines() -> list:
    """The machines' engines with their models, as last stored.

    Returns:
        ``{module, device_id, address, models}`` each: ``address`` the hub's
        forward to the engine as ``host:port``, empty while it does not
        serve, and ``models`` ``{name, setting_context_length,
        trained_context_length}`` each. An entry of another shape is left
        out; empty when none is stored or the file does not read.
    """
    try:
        held = json.loads(_engines_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    entries = held.get("engines") if isinstance(held, dict) else None
    return [
        entry
        for entry in (entries if isinstance(entries, list) else [])
        if _is_engine(entry)
    ]


def serving_engines() -> list:
    """The machines' engines that are providers of the gateway now.

    Returns:
        ``{module, device_id, address, models}`` each, ``models`` the names;
        an engine that does not serve or holds no model is left out.
    """
    return [
        {**engine, "models": [model["name"] for model in engine["models"]]}
        for engine in read_engines()
        if engine["address"] and engine["models"]
    ]


def write_engines(engines: list) -> None:
    """Store the machines' engines with their models.

    Args:
        engines: As :func:`read_engines` gives them.

    Raises:
        OSError: If the state file cannot be written.
    """
    write_generated(
        _engines_path(), json.dumps({"engines": engines}) + "\n", mode=0o600
    )


def remove_retired_engine_files() -> None:
    """Delete the two files an earlier version kept the engines in."""
    for relative in CLIPROXYAPI_ENGINES_RETIRED_RELATIVES:
        with contextlib.suppress(OSError):
            (constants.UTILS_STATE_ROOT / relative).unlink()


def has_credentials() -> bool:
    """Whether an account is signed in or a provider is turned on with a key.

    Returns:
        True when a token file is in the auth directory under the state root,
        an enabled provider with a key is in ``config/ai/providers.json``, or
        a machine's engine serves. A providers
        file that does not parse counts as no provider.
    """
    try:
        providers = AiProviderRegistry().list_records()
    except ValueError:
        providers = []
    if any(provider.is_enabled and provider.secret_id for provider in providers):
        return True
    if serving_engines():
        return True
    try:
        paths = list((constants.UTILS_STATE_ROOT / CLIPROXYAPI_AUTH_RELATIVE).iterdir())
    except OSError:
        return False
    return any(path.suffix == ".json" for path in paths)


def _write_served_models(models: list) -> None:
    """Store a served list, logging a failed write."""
    try:
        write_generated(
            _served_models_path(), json.dumps({"models": models}) + "\n", mode=0o600
        )
    except OSError as error:
        LOGGER.warning("the served model list was not stored: %s", error)


class CliproxyApiConfigApplier:
    """Renders the YAML and hands it to the gateway: a restart for a whole
    apply, a reload in place for a change of keys or of plugins."""

    def apply(self) -> str:
        """Render from the stored state and restart the gateway.

        Returns:
            A one-line summary of what happened.

        Raises:
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        self._ensure_hub_key()
        rendered, enabled = self._render()
        ensure_auth_dir()
        write_generated(
            UTILS_GENERATED_DIR / CLIPROXYAPI_GENERATED_NAME, rendered, mode=0o600
        )
        write_served_fingerprint(rendered)
        if not self.is_installed:
            return "rendered; the service is not installed yet"
        self._restart()
        return f"applied with {enabled} provider(s) and restarted"

    def apply_keys(self, *, new_key: "str | None" = None) -> str:
        """Hand the running gateway a changed set of keys without a restart.

        The render is written into the served file in place, which the
        gateway reloads by itself. A render equal to the one served writes
        nothing. With ``new_key``, the call returns once the gateway accepts
        that key; when it does not within ``CLIPROXYAPI_RELOAD_WAIT_S``, the
        gateway is restarted and the call returns once it listens again, or
        after ``CLIPROXYAPI_RESTART_WAIT_S``.

        Args:
            new_key: A key the change adds, which the gateway must accept
                before the call returns; None for a change that adds none.

        Returns:
            A one-line summary of what happened.

        Raises:
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        summary = self._rewrite_served()
        if summary != "reloaded" or new_key is None:
            return summary
        port = load_config().listen_port
        if self._wait(port, new_key, CLIPROXYAPI_RELOAD_WAIT_S, is_key_awaited=True):
            return "reloaded"
        self._restart()
        self._wait(port, new_key, CLIPROXYAPI_RESTART_WAIT_S, is_key_awaited=False)
        return "restarted"

    def apply_plugins(self) -> str:
        """Hand the running gateway the plugins' switches without a restart.

        A plugin that turns on is loaded while every answer goes on. One that
        turns off ends the answers it is sending at that moment and no other.
        The call returns once the gateway has read the switches and loaded
        every library, or after ``CLIPROXYAPI_RELOAD_WAIT_S``. A gateway that
        has not read them by then is restarted.

        Returns:
            A one-line summary of what happened.

        Raises:
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        summary = self._rewrite_served()
        config = load_config()
        management_key = read_management_key()
        if summary != "reloaded" or not management_key:
            return summary
        client = CliproxyApiAccountClient(
            port=config.listen_port, management_key=management_key
        )
        wanted = {
            plugin.id
            for plugin in carried_plugins()
            if config.is_plugin_enabled(plugin)
        }
        deadline = time.monotonic() + CLIPROXYAPI_RELOAD_WAIT_S
        while True:
            loaded = client.loaded_plugins()
            is_read = loaded is not None and set(loaded) == wanted
            if is_read and all(loaded.values()):
                return summary
            if time.monotonic() >= deadline:
                break
            time.sleep(CLIPROXYAPI_RELOAD_POLL_S)
        if is_read:
            return summary
        self._restart()
        self._wait(
            config.listen_port,
            config.probe_key() or "",
            CLIPROXYAPI_RESTART_WAIT_S,
            is_key_awaited=False,
        )
        return "restarted"

    def settle_plugins(self) -> str:
        """Apply the plugins when the served file holds other ones than it should.

        A package with another plugin, or the first one with any, changes what
        the file should hold. On macOS and Windows no installer applies it.

        Returns:
            A one-line summary of what happened; empty when nothing differed
            or nothing was served yet.

        Raises:
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        served_path = UTILS_GENERATED_DIR / CLIPROXYAPI_GENERATED_NAME
        if not self.is_installed or not served_path.is_file():
            return ""
        try:
            served = yaml.safe_load(served_path.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            served = None
        wanted = yaml.safe_load(self._render()[0])
        if isinstance(served, dict) and served.get("plugins") == wanted.get("plugins"):
            return ""
        return self.apply_plugins()

    def mark_tested_source(self, source_id: str, *, is_account: bool) -> None:
        """Give one source the test's prefix, with no restart.

        The call returns once the gateway lists a name behind the prefix, or
        after ``CLIPROXYAPI_RELOAD_WAIT_S``.

        Args:
            source_id: An account's token file, a provider's id or an
                engine's ``<module>:<device id>``.
            is_account: Whether the source is an account.

        Raises:
            AiAccountRefusedError: For an account, as
                :meth:`CliproxyApiAccountClient.set_prefix` raises it.
            OSError: If the record or the served file cannot be written.
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        write_tested_source({"id": source_id, "is_account": is_account})
        if is_account:
            _account_client().set_prefix(source_id, CLIPROXYAPI_TEST_PREFIX)
        else:
            self._rewrite_served()
        self._await_marked_names(is_listed=True)

    def unmark_tested_source(self) -> None:
        """Take the test's prefix off the source that has it; nothing while none has.

        The call returns once the gateway lists no name behind the prefix, as
        :meth:`mark_tested_source` waits for one. A failure keeps the record,
        so a later call tries again.

        Raises:
            AiAccountRefusedError: ``gateway_unreachable`` when the source is
                an account and the gateway does not answer.
            OSError: If the record or the served file cannot be written.
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        source = read_tested_source()
        if source is None:
            return
        if source["is_account"]:
            try:
                _account_client().set_prefix(source["id"], "")
            except AiAccountRefusedError as error:
                if error.code != "unknown_account":
                    raise
            write_tested_source(None)
            self._await_marked_names(is_listed=False)
            return
        write_tested_source(None)
        try:
            self._rewrite_served()
        except (OSError, ValueError):
            write_tested_source(source)
            raise
        self._await_marked_names(is_listed=False)

    def _await_marked_names(self, *, is_listed: bool) -> None:
        """Wait until the gateway lists a name behind the test's prefix, or none.

        A gateway that does not answer lists none.

        Args:
            is_listed: Which of the two ends the wait, else
                ``CLIPROXYAPI_RELOAD_WAIT_S`` does.

        Raises:
            ValueError: If the stored settings do not validate.
        """
        config = load_config()
        deadline = time.monotonic() + CLIPROXYAPI_RELOAD_WAIT_S
        while time.monotonic() < deadline:
            _, _, names = self._listed(
                port=config.listen_port, client_key=config.probe_key()
            )
            if any(map(is_marked_name, names)) == is_listed:
                return
            time.sleep(CLIPROXYAPI_RELOAD_POLL_S)

    def _rewrite_served(self) -> str:
        """Write a new render into the served file in place, which the gateway reloads.

        Returns:
            ``reloaded``, ``unchanged`` for a render equal to the one served,
            or what :meth:`apply` says where nothing was served yet.

        Raises:
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        self._ensure_hub_key()
        rendered, _ = self._render()
        served_path = UTILS_GENERATED_DIR / CLIPROXYAPI_GENERATED_NAME
        if not self.is_installed or not served_path.is_file():
            return self.apply()
        if fingerprint_of(rendered) == read_served_fingerprint():
            return "unchanged"
        rewrite_generated(served_path, rendered, mode=0o600)
        write_served_fingerprint(rendered)
        return "reloaded"

    def _wait(
        self, port: int, key: str, timeout_s: float, *, is_key_awaited: bool
    ) -> bool:
        """Ask the gateway until it answers, or accepts the key, or time runs out.

        Args:
            port: Where it listens.
            key: The key the probe carries.
            timeout_s: How long to keep asking.
            is_key_awaited: Whether only an answer that accepts the key ends
                the wait; otherwise any answer does.

        Returns:
            Whether the wait ended on such an answer.
        """
        deadline = time.monotonic() + timeout_s
        while True:
            is_answered, failure, _ = self.probe(port=port, client_key=key)
            code = (failure or {}).get("code", "")
            status = (failure or {}).get("params", {}).get("status")
            if is_answered or (
                code == "gateway_probe_status"
                and (
                    not is_key_awaited or status not in CLIPROXYAPI_KEY_REFUSED_STATUSES
                )
            ):
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(CLIPROXYAPI_RELOAD_POLL_S)

    @staticmethod
    def _restart() -> None:
        """Restart the gateway: its unit on Linux, its supervised child elsewhere."""
        if is_linux():
            run(["systemctl", "restart", CLIPROXYAPI_UNIT])
        else:
            process_controller().restart(CLIPROXYAPI_SUPERVISED_NAME)

    @staticmethod
    def _ensure_hub_key() -> None:
        """Mint the hub's own gateway key when the stored state holds none.

        Raises:
            VaultLockedError: If there is no data key to seal it under.
        """
        config = load_config()
        if config.hub_key is not None:
            return
        config.hub_key = CliproxyApiClientKey.generated(CLIPROXYAPI_HUB_KEY_NAME)
        save_config(config)

    def refresh_unit(self, unit_text: str) -> bool:
        """Install or update the systemd unit, telling whether it changed.

        Args:
            unit_text: The packaged unit's content.

        Returns:
            Whether anything was written.
        """
        unit_path = SYSTEM_SYSTEMD_DIR / CLIPROXYAPI_UNIT
        if unit_path.is_file() and unit_path.read_text(encoding="utf-8") == unit_text:
            return False
        unit_path.write_text(unit_text, encoding="utf-8")
        run(["systemctl", "daemon-reload"])
        return True

    @property
    def is_installed(self) -> bool:
        """Whether the binary is on the box."""
        return CLIPROXYAPI_BINARY_PATH.is_file()

    @property
    def is_serving_stale(self) -> bool:
        """Whether the gateway is running on something the stored state left behind.

        The fingerprint is taken of the text the applier wrote, not of the file
        as it is later found: the gateway rewrites its own copy to replace the
        management key with a bcrypt hash of it and to add its server id, and
        that rewrite is not a change anybody made. A box that has never applied, one whose render no
        longer matches, and one whose render fails all count as stale; a box
        with no gateway installed never does.
        """
        if not self.is_installed:
            return False
        try:
            rendered, _ = self._render()
        except ValueError:
            return True
        return fingerprint_of(rendered) != read_served_fingerprint()

    def probe(
        self, *, port: int, client_key: str | None
    ) -> tuple[bool, dict | None, list[str]]:
        """Ask the running gateway for its model list.

        Args:
            port: Where it listens.
            client_key: A key to authenticate with, when one exists.

        Returns:
            Whether it answered; the failure or the empty list as
            ``{code, params}``, None when models are served; and the served
            model names, without the ones a running test adds.
        """
        is_answered, failure, names = self._listed(port=port, client_key=client_key)
        served = [name for name in names if not is_marked_name(name)]
        if is_answered and not served:
            return True, {"code": "gateway_no_models", "params": {}}, served
        return is_answered, failure, served

    def _listed(
        self, *, port: int, client_key: "str | None"
    ) -> tuple[bool, dict | None, list[str]]:
        """Every name the running gateway lists, as :meth:`probe` answers."""
        if client_key is None:
            return False, {"code": "gateway_no_probe_key", "params": {}}, []
        try:
            response = httpx.get(
                f"http://127.0.0.1:{port}/v1/models",
                headers={"x-api-key": client_key},
                timeout=PROBE_TIMEOUT_S,
            )
        except httpx.HTTPError:
            return False, {"code": "gateway_unreachable", "params": {}}, []
        if not response.is_success:
            return (
                False,
                {
                    "code": "gateway_probe_status",
                    "params": {"status": response.status_code},
                },
                [],
            )
        try:
            names = [entry.get("id", "") for entry in response.json().get("data", [])]
        except ValueError:
            return False, {"code": "gateway_probe_unreadable", "params": {}}, []
        # Sorted, since the gateway lists them in the order its providers
        # registered, and a person picking one reads them by name.
        return True, None, sorted(name for name in names if name)

    def render_with_stored_key(self) -> str:
        """Render with the key already on the box, for a dry run.

        Returns:
            The text an apply would write, given the working key as it is —
            a dry run must not generate one.

        Raises:
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        rendered, _ = self._render(management_key=read_management_key())
        return rendered

    def _render(self, *, management_key: str | None = None) -> tuple[str, int]:
        """Render the YAML from the stored state.

        Args:
            management_key: The key to render with; None resolves it, which
                generates one on first need.

        Returns:
            The text an apply writes right now, and how many providers it
            carries a key for.

        Raises:
            ValueError: If the stored settings do not validate, or a provider's
                or a client's sealed key does not open.
        """
        config = load_config()
        config.validate()
        registry = AiProviderRegistry()
        providers = registry.list_records()
        api_keys = {
            provider.id: registry.open_api_key(provider)
            for provider in providers
            if provider.is_enabled
        }
        if management_key is None:
            management_key = resolve_management_key()
        engines = serving_engines()
        rendered = CliproxyApiConfigRenderer(
            config=config,
            providers=providers,
            api_keys=api_keys,
            client_keys=[
                key.open_key()
                for key in [*config.client_keys, config.hub_key]
                if key is not None
            ],
            module_keys=_opened_module_keys(),
            management_key=management_key,
            levels=registry.levels(
                [engine_provider_id(e["module"], e["device_id"]) for e in engines]
            ),
            engines=[
                {**engine, "key": _opened_engine_key(engine)} for engine in engines
            ],
            plugins=carried_plugins(),
            tested_source=(read_tested_source() or {}).get("id", ""),
        ).render()
        return rendered, sum(1 for key in api_keys.values() if key)


def _account_client() -> CliproxyApiAccountClient:
    """The running gateway's management API, with the key on the box."""
    return CliproxyApiAccountClient(
        port=load_config().listen_port, management_key=read_management_key()
    )


def _opened_module_keys() -> list:
    """The container modules' keys opened; one that does not open is left out."""
    opened = []
    for _, _, key in load_module_keys():
        try:
            opened.append(key.open_key())
        except ValueError:
            continue
    return opened


def _opened_engine_key(engine: dict) -> str:
    """One engine's key opened from its module's file; empty when there is none or it does not open."""
    try:
        sealed = module_row(engine["module"]).sealed_field(DEVICE_ENGINE_KEY_KEY)
        held = read_config(
            f"{DEVICE_CONFIG_DIR_NAME}/{engine['device_id']}/{engine['module']}.json"
        )
        return unseal_bytes(held[sealed.key], sealed.aad).decode()
    except (KeyError, FileNotFoundError, TypeError, ValueError):
        return ""


class CliproxyApiServedModelCache:
    """The gateway's served model names, probed and kept for a short while.

    Heartbeats answer with the default model, and a fleet beats every few
    seconds; the cache keeps that from asking the gateway on every beat. A
    probe that fails or finds no name leaves the last list that held a name
    while :func:`has_credentials` is true, and empties it otherwise. The state
    root stores that list across a restart.
    """

    def __init__(self):
        # The served list. None until the stored list is read.
        self._models: "list[str] | None" = None
        self._is_answered = False
        # None, not zero: `time.monotonic()` counts from boot on Linux, and a
        # panel started early in one would read the cache as fresh.
        self._probed_at: float | None = None

    def served(self, *, port: int, client_key: str) -> tuple[bool, list[str]]:
        """Whether the gateway answered and what it serves, re-probed when stale.

        Args:
            port: Where the gateway listens.
            client_key: A key to authenticate the probe with.

        Returns:
            ``(is_answered, models)``; while the probe fails or finds no
            name, the list is the last one that held a name, empty before
            any did and while :func:`has_credentials` is false.
        """
        if self._models is None:
            self._models = _read_served_models()
        if (
            self._probed_at is None
            or time.monotonic() - self._probed_at > CLIPROXYAPI_SERVED_MODELS_TTL_S
        ):
            self._is_answered, _, models = CliproxyApiConfigApplier().probe(
                port=port, client_key=client_key
            )
            self._probed_at = time.monotonic()
            if models and models != self._models:
                self._models = models
                _write_served_models(models)
            elif not models and self._models and not has_credentials():
                self._models = []
                _write_served_models([])
        return self._is_answered, list(self._models)

    def default_model(self, *, port: int, client_key: str) -> str:
        """The default model among the names the gateway serves, re-probed only when stale.

        Args:
            port: Where the gateway listens.
            client_key: A key to authenticate the probe with.

        Returns:
            :meth:`CliproxyApiConfig.resolved_default_model` of
            :meth:`served`'s list, empty while it is empty.
        """
        _, models = self.served(port=port, client_key=client_key)
        return load_config().resolved_default_model(models)
