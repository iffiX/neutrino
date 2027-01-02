"""Rendering CLIProxyAPI's YAML from the panel's state.

The providers come from the credentials store and the rest from
``config/cliproxyapi``; CLIProxyAPI never gets configured by hand. A provider's
kind decides which upstream block it lands in: ``anthropic`` speaks the
Messages protocol, ``openai`` the Responses protocol, ``gemini`` Google's,
``vertex``, ``xai`` and ``meta`` those vendors' own, and ``custom`` is an
OpenAI-compatible chat endpoint. Each machine's engine is an
OpenAI-compatible entry of its own among them, with the engine's key.

The entries of one level have one ``priority``: -1 for the first level written,
-2 for the second and so on, below the accounts at 1 and up
(hub_components/ai.md, "How a request routes").

Pure: state in, text out. The client keys arrive already resolved from the
vault; the device keys are opened through the configuration they belong to.
"""

import re

import yaml

from neutrino_hub.modules.cliproxyapi.config import CliproxyApiConfig
from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_AUTH_DIR,
    CLIPROXYAPI_CONVERSATION_TTL,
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
# The block of every other kind and of the machines' engines.
COMPATIBLE_BLOCK = "openai-compatibility"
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
        levels: list[list[str]],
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
            levels: The ids of the providers and the engines by level, as
                :meth:`AiProviderRegistry.levels` gives them; an id of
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
        self._levels = list(levels)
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
            "routing": {
                "strategy": "round-robin",
                "session-affinity": True,
                "session-affinity-ttl": CLIPROXYAPI_CONVERSATION_TTL,
                "session-affinity-subagents": False,
                "session-affinity-rebind-on": "quota",
            },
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
        entries = self._entries()
        priority = 0
        for level in self._levels:
            written = [entries[id_] for id_ in level if id_ in entries]
            if written:
                priority -= 1
            for block, entry in written:
                document.setdefault(block, []).append({**entry, "priority": priority})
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

    def _entries(self) -> dict:
        """Each engine and each provider turned on with a key, by its id: the block and the entry, with no level, and the test's prefix where a test runs on it."""
        entries = {
            engine_provider_id(engine["module"], engine["device_id"]): (
                COMPATIBLE_BLOCK,
                _engine_entry(engine),
            )
            for engine in self._engines
        }
        for provider in self._providers:
            api_key = self._api_keys.get(provider.id, "")
            if provider.is_enabled and api_key:
                block = KIND_TO_BLOCK.get(provider.kind, COMPATIBLE_BLOCK)
                entries[provider.id] = (block, self._provider_entry(provider, api_key))
        if self._tested_source in entries:
            entries[self._tested_source][1]["prefix"] = CLIPROXYAPI_TEST_PREFIX
        return entries

    def _provider_entry(self, provider: AiProviderRecord, api_key: str) -> dict:
        """The entry of one stored provider."""
        if provider.kind in KIND_TO_BLOCK:
            entry = {"api-key": api_key}
            base_url = provider.base_url
            if not base_url and provider.kind in KINDS_WITH_URL:
                base_url = AI_KIND_VENDORS[provider.kind][0]
            if base_url:
                entry["base-url"] = base_url
        else:
            entry = {
                "name": _slug(provider.name),
                "base-url": provider.base_url,
                "api-key-entries": [{"api-key": api_key}],
            }
        models = self._models(provider)
        if models:
            entry["models"] = models
        return entry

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
    """The id one machine's engine has in the levels and as a usage cell's upstream.

    Args:
        module: The engine.
        device_id: The machine.

    Returns:
        ``<module>:<device id>``.
    """
    return f"{module}:{device_id}"


def _engine_entry(engine: dict) -> dict:
    """The entry of a provider generated from one machine's engine."""
    entry = {
        "name": engine_entry_name(engine["module"], engine["device_id"]),
        "base-url": f"http://{engine['address']}{CLIPROXYAPI_ENGINE_API_PATH}",
        "models": [{"name": name, "alias": name} for name in engine["models"]],
    }
    if engine["key"]:
        entry["api-key-entries"] = [{"api-key": engine["key"]}]
    return entry


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-")
    return slug or "provider"
