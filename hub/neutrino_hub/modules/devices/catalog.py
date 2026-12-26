"""Composing the catalog a device's page reads, behind a cache.

The catalog has two halves under one hash: the modules, and the typed service
list. Both are resolved for the machine that asked: every payload host
becomes the address that device reaches in the scope its socket arrived
from, and each module's manifest becomes the one entry that device's
platform matches, which :func:`resolve_platform_entry` picks.

The composed copy is kept per scope and platform, and dropped whole
whenever the manifests or the list move.

The shipped module catalog the Add module dialog draws names each module's
category.
"""

import hashlib
import json

from neutrino_hub.modules.devices.constants import (
    DEVICE_CAPABILITIES,
    DEVICE_CAPABILITY_CLI,
    DEVICE_CAPABILITY_NETWORK_APP,
    DEVICE_METHOD_AGENT,
    DEVICE_METHOD_BUILTIN,
    DEVICE_METHOD_CONTAINER,
    DEVICE_METHOD_HUB,
    DEVICE_METHOD_SYSTEM,
    DEVICE_MODULE_CATALOG_PATH,
    DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
    DEVICE_SOURCE_AGENT,
    DEVICE_SOURCE_CONTAINER,
    DEVICE_SOURCE_SYSTEM,
    DEVICE_SOURCE_UPSTREAM,
)
from neutrino_hub.modules.devices.module_table import module_row
from neutrino_hub.modules.devices.manifests import (
    component_capabilities,
    entry_method,
    entry_version,
    load_module_manifests,
    manifests_stamp,
    module_components,
    module_recipe,
    resolve_platform_entry,
)
from neutrino_hub.modules.services.collector import catalog_entries
from neutrino_hub.modules.services.constants import (
    SERVICES_TYPE_PORT,
    SERVICES_TYPE_WEB,
)
from neutrino_hub.modules.services.host_scope import HostScope

# The entry types that make a module a network app: an HTTP or HTTPS page,
# and a TCP or UDP port.
NETWORK_APP_ENTRY_TYPES = {SERVICES_TYPE_WEB, SERVICES_TYPE_PORT}


def resolve_module(manifest: dict, platform: dict) -> dict:
    """One manifest, reduced to what one machine needs of it.

    Args:
        manifest: The module's manifest.
        platform: The tuple the agent reported.

    Returns:
        ``{title, description, publisher, runner, method, version,
        platform_key, recipe}`` for the entry the platform resolves to;
        empty runner, method and recipe where the manifest names no entry
        for the platform.
    """
    platform_key, entry = resolve_platform_entry(manifest, platform)
    method = entry_method(entry)
    version = entry_version(manifest, entry)
    return {
        "title": str(manifest.get("title", "") or manifest.get("name", "")),
        "description": str(manifest.get("description", "") or ""),
        "publisher": str(manifest.get("publisher", "") or ""),
        "runner": str((entry or {}).get("runner", "") or ""),
        "method": method,
        "version": version,
        "platform_key": platform_key,
        "recipe": module_recipe(entry),
    }


# The source chip's word each install method reads as.
SOURCE_OF_METHOD = {
    DEVICE_METHOD_AGENT: DEVICE_SOURCE_AGENT,
    DEVICE_METHOD_BUILTIN: DEVICE_SOURCE_SYSTEM,
    DEVICE_METHOD_SYSTEM: DEVICE_SOURCE_SYSTEM,
    DEVICE_METHOD_HUB: DEVICE_SOURCE_UPSTREAM,
    DEVICE_METHOD_CONTAINER: DEVICE_SOURCE_CONTAINER,
}


def module_source(method: str) -> str:
    """The source chip's word of one module on one machine.

    Args:
        method: The install method of its entry for the machine's platform;
            empty where the platform has no entry.

    Returns:
        ``agent``, ``system``, ``upstream`` or ``container`` by the method;
        empty for no entry.
    """
    return SOURCE_OF_METHOD.get(method, "")


def module_kind(module: str) -> str:
    """The kind chip's word of one module.

    Args:
        module: The module.

    Returns:
        ``system_service``, ``account_service`` or ``program``, as the
        module's row in the description table names it; empty for a module
        the table does not hold.
    """
    try:
        return module_row(module).kind_chip
    except KeyError:
        return ""


def module_capabilities(
    module: str, manifest: "dict | None", entry: "dict | None"
) -> list:
    """The capabilities one module gives a machine, the words of its capability chip.

    A module of several components gives what its components name. Every
    other module is a command line where a launcher puts its command on
    ``PATH``, and a network app where it publishes a ``web`` or a ``port``
    entry.

    Args:
        module: The module.
        manifest: Its manifest.
        entry: Its entry for the machine's platform; None reads every
            component.

    Returns:
        ``cli``, ``network_app`` and ``desktop``, each the module gives, in
        that order; empty for a module the table does not hold.
    """
    if module_components(manifest):
        return component_capabilities(manifest, entry)
    try:
        row = module_row(module)
    except KeyError:
        return []
    given = set()
    if row.kind == DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM or row.has_launcher:
        given.add(DEVICE_CAPABILITY_CLI)
    if set(row.entry_types) & NETWORK_APP_ENTRY_TYPES:
        given.add(DEVICE_CAPABILITY_NETWORK_APP)
    return [capability for capability in DEVICE_CAPABILITIES if capability in given]


def read_module_catalog() -> dict:
    """The shipped module catalog the Add module dialog draws, ``{categories, modules}``."""
    try:
        catalog = json.loads(DEVICE_MODULE_CATALOG_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"categories": [], "modules": []}
    return catalog if isinstance(catalog, dict) else {"categories": [], "modules": []}


def module_category(module: str) -> str:
    """One module's category in the shipped module catalog.

    Args:
        module: The module.

    Returns:
        The category the catalog names it under; empty for a module the
        catalog does not hold.
    """
    for item in read_module_catalog().get("modules") or []:
        if isinstance(item, dict) and item.get("name") == module:
            return str(item.get("category", "") or "")
    return ""


def resolved_modules(platform: dict) -> dict:
    """Every module, each resolved for one machine's platform.

    Args:
        platform: The tuple the agent reported.

    Returns:
        Module name to its resolved form, in the loader's order.
    """
    return {
        name: resolve_module(manifest, platform)
        for name, manifest in load_module_manifests().items()
    }


class DeviceCatalogCache:
    """Composes and hashes the catalog, per scope and platform."""

    def __init__(self, *, services):
        """
        Args:
            services: The shared
                :class:`neutrino_hub.modules.services.published.PublishedServiceCache`.
        """
        self._services = services
        self._stamp: tuple | None = None
        self._by_key: dict[tuple, tuple[dict, str]] = {}

    def catalog(self, *, scope: HostScope, platform: dict | None = None) -> tuple:
        """The catalog and its hash for one device, recomposed when stale.

        Args:
            scope: The scope the device's socket arrived from.
            platform: The tuple the device reported, which decides which
                entry each module resolves to.

        Returns:
            ``({"modules", "services"}, hash)``.
        """
        _, fingerprint = self._services.entries()
        stamp = (manifests_stamp(), fingerprint)
        if stamp != self._stamp:
            self._by_key = {}
            self._stamp = stamp
        platform = platform or {}
        key = (
            scope,
            str(platform.get("os", "")),
            str(platform.get("family", "")),
            str(platform.get("arch", "")),
            str(platform.get("version", "")),
        )
        held = self._by_key.get(key)
        if held is None:
            composed = {
                "modules": resolved_modules(platform),
                "services": catalog_entries(self._services.entries_for(scope)),
            }
            serialized = json.dumps(composed, sort_keys=True).encode("utf-8")
            held = (composed, hashlib.sha256(serialized).hexdigest()[:16])
            self._by_key[key] = held
        return held
