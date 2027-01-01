"""Rendering CLIProxyAPI's YAML from the panel's state.

The providers come from the credentials store and the rest from
``config/cliproxyapi``; CLIProxyAPI never gets configured by hand. A provider's
kind decides which upstream block it lands in: ``anthropic`` speaks the
Messages protocol, ``openai`` the Responses protocol, ``gemini`` Google's,
``vertex``, ``xai`` and ``meta`` those vendors' own, and ``custom`` is an
OpenAI-compatible chat endpoint. Each machine's Ollama is an
OpenAI-compatible entry of its own among them, with no key.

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
    CLIPROXYAPI_LISTEN_HOST,
    CLIPROXYAPI_OLLAMA_API_PATH,
    CLIPROXYAPI_OLLAMA_PROVIDER_PREFIX,
    CLIPROXYAPI_OLLAMA_UPSTREAM_PREFIX,
)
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
        ollama_providers: "list[dict] | tuple" = (),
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
            ollama_providers: The providers generated from each machine's
                Ollama, ``{device_id, address, models}`` each.
        """
        self._config = config
        self._providers = providers
        self._api_keys = api_keys
        self._client_keys = client_keys
        self._management_key = management_key
        self._order = list(order)
        self._module_keys = list(module_keys)
        self._ollama_providers = list(ollama_providers)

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
            ollama_provider_id(provider["device_id"]): provider
            for provider in self._ollama_providers
        }
        for provider_id in self._order:
            if provider_id in generated:
                priority -= 1
                compatibility.append(
                    _ollama_entry(generated[provider_id], priority=priority)
                )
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
                document.setdefault(KIND_TO_BLOCK[provider.kind], []).append(entry)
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
                compatibility.append(entry)
        if compatibility:
            document["openai-compatibility"] = compatibility
        rendered = yaml.safe_dump(document, sort_keys=False, allow_unicode=True)
        return (
            "# Generated by neutrino. Do not edit; "
            "change the panel instead.\n" + rendered
        )

    def _models(self, provider: AiProviderRecord) -> list[dict]:
        models = []
        for entry in provider.models:
            name = str(entry.get("name", "")).strip()
            if not name:
                continue
            alias = str(entry.get("alias", "")).strip() or name
            models.append({"name": name, "alias": alias})
        return models


def ollama_entry_name(device_id: str) -> str:
    """The name of the entry generated from one machine's Ollama.

    Args:
        device_id: The machine.

    Returns:
        ``ollama-<device id>``, as an entry's name is written.
    """
    return _slug(CLIPROXYAPI_OLLAMA_PROVIDER_PREFIX + device_id)


def ollama_provider_id(device_id: str) -> str:
    """The id one machine's Ollama has in the serving order.

    Args:
        device_id: The machine.

    Returns:
        ``ollama:<device id>``.
    """
    return CLIPROXYAPI_OLLAMA_UPSTREAM_PREFIX + device_id


def _ollama_entry(provider: dict, *, priority: int) -> dict:
    """The entry of a provider generated from one machine's Ollama."""
    return {
        "name": ollama_entry_name(provider["device_id"]),
        "base-url": f"http://{provider['address']}{CLIPROXYAPI_OLLAMA_API_PATH}",
        "models": [{"name": name, "alias": name} for name in provider["models"]],
        "priority": priority,
    }


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-")
    return slug or "provider"
