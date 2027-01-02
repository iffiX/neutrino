"""Rendering CLIProxyAPI's YAML from the panel's state.

The providers come from the credentials store and the rest from
``config/cliproxyapi``; CLIProxyAPI never gets configured by hand. A provider's
kind decides which upstream block it lands in: ``anthropic`` speaks the
Messages protocol, ``openai`` the Responses protocol, ``gemini`` Google's,
``vertex``, ``xai`` and ``meta`` those vendors' own, and ``custom`` is an
OpenAI-compatible chat endpoint. Each machine's engine is an
OpenAI-compatible entry of its own among them, with the engine's key.

Each entry written is a tier of its own: ``priority`` -1 for the first of the
serving order, -2 for the second and on down the list, below the accounts at
1 and up (hub_components/ai.md, "How a request routes").

Pure: state in, text out. The client keys arrive already resolved from the
vault; the device keys are opened through the configuration they belong to.
"""

import re

import yaml

from neutrino_hub.modules.cliproxyapi.config import CliproxyApiConfig
from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_AUTH_DIR,
    CLIPROXYAPI_ENGINE_API_PATH,
    CLIPROXYAPI_LISTEN_HOST,
    CLIPROXYAPI_PLUGIN_DIR,
    CLIPROXYAPI_TEST_PREFIX,
)
from neutrino_hub.modules.cliproxyapi.plugins import CliproxyApiPlugin
from neutrino_hub.modules.ai.constants import AI_KIND_VENDORS
from neutrino_hub.modules.ai.registry import AiProviderRecord

KIND_TO_BLOCK = {
    "anthropic": "claude-api-key",
    "openai": "codex-api-key",
    "gemini": "gemini-api-key",
    "vertex": "vertex-api-key",
    "xai": "xai-api-key",
    "meta": "meta-api-key",
}
# The kinds whose entry the gateway drops when it names no base URL.
KINDS_WITH_URL = ("openai", "xai")
# The vendors whose accounts' requests the gateway compresses.
COMPRESSED_VENDORS = ("claude", "codex")
# The answers to a Codex account that refuse its WebSocket and not the account,
# each a status and the texts it counts with: every 426 and 503, and a 403
# that is empty or no JSON. The gateway tries the next account and rests none.
SOCKET_REFUSALS = (
    (426, (r"(?s).*",)),
    (503, (r"(?s).*",)),
    (403, (r"^\s*$", r"^\s*[^{\s]")),
)


class CliproxyApiConfigRenderer:
    """Builds ``cliproxyapi.yaml`` from the parsed configuration."""

    def __init__(
        self,
        *,
        config: CliproxyApiConfig,
        providers: list[AiProviderRecord],
        api_keys: dict[str, str],
        client_keys: list[str],
        management_key: str,
        order: list[str],
        module_keys: "list[str] | tuple" = (),
        engines: "list[dict] | tuple" = (),
        plugins: "list[CliproxyApiPlugin] | tuple" = (),
        tested_source: str = "",
    ):
        """
        Args:
            config: The gateway's own settings.
            providers: Every stored provider; disabled ones are left out.
            api_keys: The resolved key per provider id; a provider with no
                entry here, or an empty one, is left out too.
            client_keys: The resolved client keys devices authenticate with.
            management_key: The resolved management API key; empty renders
                with the management API and usage metering off.
            order: Every provider's id in serving order, as
                :meth:`AiProviderRegistry.serving_order` gives it; an id of
                neither list is passed over.
            module_keys: The resolved keys of the container modules that use
                the gateway, read from each device's module file.
            engines: The machines' engines that serve now, ``{module,
                device_id, address, models, key}`` each, ``models`` the
                names; ``key`` empty writes the entry with none.
            plugins: The rows of the plugin table whose library this hub has.
            tested_source: The id of the provider a test runs on, whose
                entry gets the test's prefix; empty for none.
        """
        self._config = config
        self._providers = providers
        self._api_keys = api_keys
        self._client_keys = client_keys
        self._management_key = management_key
        self._order = list(order)
        self._module_keys = list(module_keys)
        self._engines = list(engines)
        self._plugins = list(plugins)
        self._tested_source = tested_source

    def render(self) -> str:
        """Render the configuration file.

        Returns:
            Text ready to write as ``cliproxyapi.yaml``.
        """
        document = {
            "host": CLIPROXYAPI_LISTEN_HOST,
            "port": self._config.listen_port,
            "auth-dir": str(CLIPROXYAPI_AUTH_DIR),
            "api-keys": [
                *self._client_keys,
                *self._config.device_key_material(),
                *self._module_keys,
            ],
            "logging-to-file": False,
            "upstream": {
                vendor: {"upstream-request-compression": True}
                for vendor in COMPRESSED_VENDORS
            },
            "oauth": {
                "request-scoped-errors": {
                    "codex": [
                        {
                            "status": status,
                            "match-regexr": list(patterns),
                            "action": "continue",
                        }
                        for status, patterns in SOCKET_REFUSALS
                    ]
                }
            },
        }
        if self._management_key:
            document["usage-statistics-enabled"] = True
            # The gateway replaces the plaintext with a bcrypt hash of it the
            # first time it reads the file; callers keep authenticating with
            # the plaintext. allow-remote off keeps the management routes for
            # loopback callers, and the control panel assets are not fetched.
            document["remote-management"] = {
                "allow-remote": False,
                "disable-control-panel": True,
                "secret-key": self._management_key,
            }
        compatibility = []
        priority = 0
        stored = {provider.id: provider for provider in self._providers}
        generated = {
            engine_provider_id(engine["module"], engine["device_id"]): engine
            for engine in self._engines
        }
        for provider_id in self._order:
            if provider_id in generated:
                priority -= 1
                entry = _engine_entry(generated[provider_id], priority=priority)
                compatibility.append(self._marked(entry, provider_id))
                continue
            provider = stored.get(provider_id)
            api_key = self._api_keys.get(provider_id, "")
            if provider is None or not provider.is_enabled or not api_key:
                continue
            priority -= 1
            if provider.kind in KIND_TO_BLOCK:
                entry = {"api-key": api_key, "priority": priority}
                base_url = provider.base_url
                if not base_url and provider.kind in KINDS_WITH_URL:
                    base_url = AI_KIND_VENDORS[provider.kind][0]
                if base_url:
                    entry["base-url"] = base_url
                models = self._models(provider)
                if models:
                    entry["models"] = models
                document.setdefault(KIND_TO_BLOCK[provider.kind], []).append(
                    self._marked(entry, provider_id)
                )
            else:
                entry = {
                    "name": _slug(provider.name),
                    "base-url": provider.base_url,
                    "api-key-entries": [{"api-key": api_key}],
                    "priority": priority,
                }
                models = self._models(provider)
                if models:
                    entry["models"] = models
                compatibility.append(self._marked(entry, provider_id))
        if compatibility:
            document["openai-compatibility"] = compatibility
        plugins = self._plugin_entries()
        if plugins:
            document["plugins"] = {
                "enabled": True,
                "dir": str(CLIPROXYAPI_PLUGIN_DIR),
                "configs": plugins,
            }
        rendered = yaml.safe_dump(document, sort_keys=False, allow_unicode=True)
        return (
            "# Generated by neutrino. Do not edit; "
            "change the panel instead.\n" + rendered
        )

    @property
    def state(self) -> dict:
        """What a plugin's ``configure`` is given: ``config``, ``providers``
        and ``engines``, as the constructor took them, and no key."""
        return {
            "config": self._config,
            "providers": list(self._providers),
            "engines": [
                {name: value for name, value in engine.items() if name != "key"}
                for engine in self._engines
            ],
        }

    def _plugin_entries(self) -> dict:
        """The entry of each plugin whose switch is on, by its id."""
        return {
            plugin.id: {
                "enabled": True,
                "priority": plugin.priority,
                **plugin.configure(self.state),
            }
            for plugin in self._plugins
            if self._config.is_plugin_enabled(plugin)
        }

    def _marked(self, entry: dict, provider_id: str) -> dict:
        """An entry, with the test's prefix where a test runs on it."""
        if provider_id != self._tested_source:
            return entry
        return {**entry, "prefix": CLIPROXYAPI_TEST_PREFIX}

    def _models(self, provider: AiProviderRecord) -> list[dict]:
        models = []
        for entry in provider.models:
            name = str(entry.get("name", "")).strip()
            if not name:
                continue
            alias = str(entry.get("alias", "")).strip() or name
            models.append({"name": name, "alias": alias})
        return models


def engine_entry_name(module: str, device_id: str) -> str:
    """The name of the entry generated from one machine's engine.

    Args:
        module: The engine.
        device_id: The machine.

    Returns:
        ``<module>-<device id>``, as an entry's name is written.
    """
    return _slug(f"{module}-{device_id}")


def engine_provider_id(module: str, device_id: str) -> str:
    """The id one machine's engine has in the serving order and as a usage cell's upstream.

    Args:
        module: The engine.
        device_id: The machine.

    Returns:
        ``<module>:<device id>``.
    """
    return f"{module}:{device_id}"


def _engine_entry(engine: dict, *, priority: int) -> dict:
    """The entry of a provider generated from one machine's engine."""
    entry = {
        "name": engine_entry_name(engine["module"], engine["device_id"]),
        "base-url": f"http://{engine['address']}{CLIPROXYAPI_ENGINE_API_PATH}",
        "models": [{"name": name, "alias": name} for name in engine["models"]],
        "priority": priority,
    }
    if engine["key"]:
        entry["api-key-entries"] = [{"api-key": engine["key"]}]
    return entry


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-")
    return slug or "provider"
