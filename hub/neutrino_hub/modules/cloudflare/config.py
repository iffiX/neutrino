"""Cloudflare Tunnel's settings, as ``config/overlay/cloudflare.json`` stores them.

The person's API token and the tunnel's token are sealed under the vault's
data key and never sit in the file in the clear.

Parsing only. Calling Cloudflare is :mod:`neutrino_hub.modules.cloudflare.api`,
running cloudflared :mod:`neutrino_hub.modules.cloudflare.ops`.
"""

from dataclasses import dataclass, field

from neutrino_hub.modules.cloudflare.constants import (
    CLOUDFLARE_CONFIG_NAME,
    CLOUDFLARE_TOKEN_AAD,
    CLOUDFLARE_TUNNEL_TOKEN_AAD,
    CLOUDFLARE_URL_SCHEME,
)
from neutrino_hub.modules.credentials.vault import seal_bytes, unseal_bytes
from neutrino_hub.utils.json_file import read_config, write_config


@dataclass
class CloudflareConfig:
    """The way in through a Cloudflare tunnel.

    Attributes:
        is_enabled: Whether the way in is on.
        token_sealed: The person's API token, sealed; empty for none.
        account_id: The account the zone and the tunnel belong to.
        zone: The domain the hostname sits in; empty for none.
        zone_id: Cloudflare's id of the zone.
        subdomain: The name before the zone.
        tunnel_id: The tunnel the hub created; empty before it exists.
        tunnel_name: Its name.
        tunnel_token_sealed: The token cloudflared runs the tunnel with,
            sealed; empty before the tunnel exists.
        record_id: The id of the hostname's CNAME record the hub created;
            empty for none.
    """

    is_enabled: bool = False
    token_sealed: dict = field(default_factory=dict)
    account_id: str = ""
    zone: str = ""
    zone_id: str = ""
    subdomain: str = ""
    tunnel_id: str = ""
    tunnel_name: str = ""
    tunnel_token_sealed: dict = field(default_factory=dict)
    record_id: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "CloudflareConfig":
        """Read the stored file's object.

        Args:
            data: The parsed file; a missing key keeps its default.

        Returns:
            The settings.
        """
        token = data.get("token")
        tunnel_token = data.get("tunnel_token")
        return cls(
            is_enabled=bool(data.get("is_enabled", False)),
            token_sealed=token if isinstance(token, dict) else {},
            account_id=str(data.get("account_id", "") or ""),
            zone=str(data.get("zone", "") or ""),
            zone_id=str(data.get("zone_id", "") or ""),
            subdomain=str(data.get("subdomain", "") or ""),
            tunnel_id=str(data.get("tunnel_id", "") or ""),
            tunnel_name=str(data.get("tunnel_name", "") or ""),
            tunnel_token_sealed=tunnel_token if isinstance(tunnel_token, dict) else {},
            record_id=str(data.get("record_id", "") or ""),
        )

    def to_dict(self) -> dict:
        """The object the file stores.

        Returns:
            Every key network.md names.
        """
        return {
            "is_enabled": self.is_enabled,
            "token": self.token_sealed,
            "account_id": self.account_id,
            "zone": self.zone,
            "zone_id": self.zone_id,
            "subdomain": self.subdomain,
            "tunnel_id": self.tunnel_id,
            "tunnel_name": self.tunnel_name,
            "tunnel_token": self.tunnel_token_sealed,
            "record_id": self.record_id,
        }

    @property
    def has_token(self) -> bool:
        """Whether an API token is stored."""
        return bool(self.token_sealed)

    @property
    def hostname(self) -> str:
        """The hostname the tunnel answers at; empty while none is set."""
        if not self.zone or not self.subdomain:
            return ""
        return f"{self.subdomain}.{self.zone}"

    @property
    def is_configured(self) -> bool:
        """Whether the tunnel, its token and its hostname's record exist."""
        return bool(
            self.tunnel_id
            and self.tunnel_token_sealed
            and self.record_id
            and self.hostname
        )

    @property
    def url(self) -> str:
        """``cf://<hostname>`` while configured; empty otherwise."""
        return f"{CLOUDFLARE_URL_SCHEME}{self.hostname}" if self.is_configured else ""

    def token(self) -> str:
        """The API token in the clear.

        Returns:
            The token; empty when none is stored.

        Raises:
            VaultLockedError: If the vault is locked.
            ValueError: If the sealed value does not open.
        """
        if not self.token_sealed:
            return ""
        return unseal_bytes(self.token_sealed, CLOUDFLARE_TOKEN_AAD).decode()

    def set_token(self, token: str) -> None:
        """Seal an API token in place of the stored one.

        Args:
            token: The token.

        Raises:
            VaultLockedError: If the vault is locked.
        """
        self.token_sealed = seal_bytes(token.encode(), CLOUDFLARE_TOKEN_AAD)

    def tunnel_token(self) -> str:
        """The tunnel's token in the clear.

        Returns:
            The token; empty when none is stored.

        Raises:
            VaultLockedError: If the vault is locked.
            ValueError: If the sealed value does not open.
        """
        if not self.tunnel_token_sealed:
            return ""
        return unseal_bytes(
            self.tunnel_token_sealed, CLOUDFLARE_TUNNEL_TOKEN_AAD
        ).decode()

    def set_tunnel_token(self, token: str) -> None:
        """Seal the tunnel's token in place of the stored one.

        Args:
            token: The token Cloudflare handed back.

        Raises:
            VaultLockedError: If the vault is locked.
        """
        self.tunnel_token_sealed = seal_bytes(
            token.encode(), CLOUDFLARE_TUNNEL_TOKEN_AAD
        )

    def forget(self) -> None:
        """Clear every key but ``is_enabled``."""
        enabled = self.is_enabled
        self.__dict__.update(CloudflareConfig().__dict__)
        self.is_enabled = enabled


def read_cloudflare() -> CloudflareConfig:
    """The stored settings.

    Returns:
        The settings; a box with no file, or a file that does not read, has
        the way in off and no token.
    """
    try:
        return CloudflareConfig.from_dict(read_config(CLOUDFLARE_CONFIG_NAME))
    except (FileNotFoundError, ValueError):
        return CloudflareConfig()


def write_cloudflare(config: CloudflareConfig) -> None:
    """Store the settings.

    Args:
        config: The settings to keep.

    Raises:
        OSError: If the file cannot be written.
    """
    write_config(CLOUDFLARE_CONFIG_NAME, config.to_dict())
