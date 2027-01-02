"""The AI gateway's own settings: its port and the keys devices use.

Deliberately thin, like the git server's. The upstream providers live in the
credentials store — this holds only what CLIProxyAPI needs beyond them: where
to listen, the client keys handed to devices, the key of each managed device
whose CloudCLI module is enabled, and the plugins' switches.

Parsing and validation, plus the seal a client key is stored under: the
material never sits in the file, so a backup of ``config/`` carries none.
Rendering is :mod:`neutrino_hub.modules.cliproxyapi.renderer`; making it true
on the box is :mod:`neutrino_hub.modules.cliproxyapi.ops`.
"""

import secrets
from dataclasses import dataclass, field
from datetime import datetime, timezone

from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_CLIENT_KEY_AAD,
    CLIPROXYAPI_CLIENT_KEY_BYTES,
    CLIPROXYAPI_DEFAULT_PORT,
    CLIPROXYAPI_ID_BYTES,
)
from neutrino_hub.modules.cliproxyapi.plugins import (
    CLIPROXYAPI_PLUGINS,
    CliproxyApiPlugin,
)
from neutrino_hub.modules.credentials.vault import seal_bytes, unseal_bytes


def _has_seal(entry) -> bool:
    """Whether a stored client key record carries key material to open.

    Args:
        entry: One entry of the stored ``client_keys`` list.

    Returns:
        True when the record holds a sealed object.
    """
    if not isinstance(entry, dict):
        return False
    sealed = entry.get("key_sealed")
    return isinstance(sealed, dict) and bool(sealed.get("nonce") and sealed.get("data"))


def _stored_switches(held) -> dict[str, bool]:
    """The plugins' stored switches, without a key the plugin table does not have."""
    held = held if isinstance(held, dict) else {}
    return {
        plugin.key: held[plugin.key]["is_enabled"]
        for plugin in CLIPROXYAPI_PLUGINS
        if isinstance(held.get(plugin.key), dict)
        and isinstance(held[plugin.key].get("is_enabled"), bool)
    }


@dataclass
class CliproxyApiClientKey:
    """One key a device presents to the AI gateway.

    Attributes:
        id: Stable identifier the panel manages it by.
        name: What the key is for — usually a device or a person.
        key_sealed: The secret, sealed under the vault's data key.
        created_at: ISO timestamp of when it was generated.
    """

    id: str
    name: str
    key_sealed: dict
    created_at: str = ""

    @classmethod
    def generated(cls, name: str) -> "CliproxyApiClientKey":
        """Generate a fresh key under a name, sealed and ready to store.

        Args:
            name: What the key is for.

        Returns:
            The new key.

        Raises:
            VaultLockedError: If there is no data key to seal it under.
        """
        key = secrets.token_urlsafe(CLIPROXYAPI_CLIENT_KEY_BYTES)
        return cls(
            id=secrets.token_hex(CLIPROXYAPI_ID_BYTES),
            name=name.strip() or "unnamed",
            key_sealed=seal_bytes(key.encode(), CLIPROXYAPI_CLIENT_KEY_AAD),
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    @classmethod
    def from_stored(cls, entry) -> "CliproxyApiClientKey | None":
        """A stored key record, when it carries a seal.

        Args:
            entry: What a file holds for the key; anything else is none.

        Returns:
            The key, or None for a record without key material.
        """
        return cls.from_dict(entry) if _has_seal(entry) else None

    @classmethod
    def from_dict(cls, data: dict) -> "CliproxyApiClientKey":
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            key_sealed=data.get("key_sealed", {}),
            created_at=data.get("created_at", ""),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "key_sealed": self.key_sealed,
            "created_at": self.created_at,
        }

    def open_key(self) -> str:
        """Unseal the key material.

        Returns:
            The secret the gateway authenticates callers by.

        Raises:
            VaultLockedError: If there is no data key on this box.
            ValueError: If the seal is malformed or does not decrypt.
        """
        return unseal_bytes(self.key_sealed, CLIPROXYAPI_CLIENT_KEY_AAD).decode()


@dataclass
class CliproxyApiConfig:
    """Everything ``config/cliproxyapi/cliproxyapi.json`` holds.

    Attributes:
        listen_port: Port the AI gateway listens on, on the hub's loopback.
        client_keys: The keys devices authenticate with. A stored record
            without a seal is dropped on load, and whatever held it is issued
            a fresh key.
        device_keys: Device id to the key its CloudCLI module authenticates
            with, sealed the same way.
        hub_key: The hub's own key, which it probes the gateway with. Minted
            on the first apply and never handed out; it is what keeps the
            gateway's key list from being empty, since an empty list is a
            gateway that asks nobody for a key.
        default_model: The default model the AI page's Access panel saved;
            empty while none is saved.
        plugin_switches: Plugin key to the switch a person moved. A plugin
            with no entry takes its default.
    """

    listen_port: int = CLIPROXYAPI_DEFAULT_PORT
    client_keys: list[CliproxyApiClientKey] = field(default_factory=list)
    hub_key: "CliproxyApiClientKey | None" = None
    device_keys: dict[str, CliproxyApiClientKey] = field(default_factory=dict)
    default_model: str = ""
    plugin_switches: dict[str, bool] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> "CliproxyApiConfig":
        return cls(
            listen_port=int(data.get("listen_port", CLIPROXYAPI_DEFAULT_PORT)),
            client_keys=[
                CliproxyApiClientKey.from_dict(entry)
                for entry in data.get("client_keys", [])
                if _has_seal(entry)
            ],
            hub_key=(
                CliproxyApiClientKey.from_dict(data["hub_key"])
                if _has_seal(data.get("hub_key"))
                else None
            ),
            device_keys={
                str(device_id): CliproxyApiClientKey.from_dict(entry)
                for device_id, entry in (data.get("device_keys") or {}).items()
                if _has_seal(entry)
            },
            default_model=str(data.get("default_model", "") or ""),
            plugin_switches=_stored_switches(data.get("plugins")),
        )

    def to_dict(self) -> dict:
        return {
            "listen_port": self.listen_port,
            "client_keys": [key.to_dict() for key in self.client_keys],
            "hub_key": self.hub_key.to_dict() if self.hub_key is not None else None,
            "device_keys": {
                device_id: key.to_dict() for device_id, key in self.device_keys.items()
            },
            "default_model": self.default_model,
            "plugins": {
                key: {"is_enabled": is_enabled}
                for key, is_enabled in self.plugin_switches.items()
            },
        }

    def is_plugin_enabled(self, plugin: CliproxyApiPlugin) -> bool:
        """Whether a plugin's switch is on.

        Args:
            plugin: A row of the plugin table.

        Returns:
            The switch a person moved, else the plugin's default.
        """
        return self.plugin_switches.get(plugin.key, plugin.is_enabled_by_default)

    def switch_plugins(self, switches: dict[str, bool]) -> bool:
        """Move the plugins' switches. One left where it is stores nothing.

        Args:
            switches: Plugin key to the switch.

        Returns:
            Whether a switch moved.

        Raises:
            KeyError: For a key the plugin table does not have.
        """
        rows = {plugin.key: plugin for plugin in CLIPROXYAPI_PLUGINS}
        moved = {
            key: is_enabled
            for key, is_enabled in switches.items()
            if self.is_plugin_enabled(rows[key]) != is_enabled
        }
        self.plugin_switches.update(moved)
        return bool(moved)

    def resolved_default_model(self, models) -> str:
        """The default model the hub sends its readers.

        Args:
            models: The names the gateway serves now, sorted by name.

        Returns:
            The saved ``default_model`` while ``models`` holds it, else the
            first name of ``models``; empty while ``models`` is empty.
        """
        served = [str(name) for name in models or () if name]
        if not served:
            return ""
        return self.default_model if self.default_model in served else served[0]

    def gateway_keys(self) -> list[CliproxyApiClientKey]:
        """Every key a caller of the gateway is counted under.

        Returns:
            The client keys, then the device keys, then the hub's own, which
            the AI page's tests are counted under.
        """
        keys = [*self.client_keys, *self.device_keys.values(), self.hub_key]
        return [key for key in keys if key is not None]

    def device_key_material(self) -> list[str]:
        """The device keys opened, for the gateway's key list.

        Returns:
            Each device key that opens under this box's data key; one that
            does not is left out.
        """
        opened = []
        for key in self.device_keys.values():
            try:
                opened.append(key.open_key())
            except ValueError:
                continue
        return opened

    def probe_key(self) -> "str | None":
        """The key material the hub probes the gateway with.

        Returns:
            The hub's own key once one is minted, else the first client key
            that opens, else None.
        """
        for stored in [self.hub_key, *self.client_keys]:
            if stored is None:
                continue
            try:
                return stored.open_key()
            except ValueError:
                continue
        return None

    def validate(self) -> None:
        """Check the configuration holds together.

        Raises:
            ValueError: Naming the first problem found.
        """
        if not 1 <= self.listen_port <= 65535:
            raise ValueError(f"listen_port {self.listen_port} is not a port")
        if self.listen_port in (53, 80, 3000):
            raise ValueError(f"port {self.listen_port} already belongs to the gateway")
