"""DDNS's settings, as ``config/overlay/ddns.json`` stores them.

The provider's secret, Cloudflare's API token, Aliyun's AccessKey Secret,
DNSPod's SecretKey or Hurricane Electric's DDNS key, is sealed under the
vault's data key and never sits in the file in the clear. The key ID beside
it is plain.

Parsing only. Writing the records is :mod:`neutrino_hub.modules.ddns.ops`.
"""

import re
from dataclasses import dataclass, field

from neutrino_hub.modules.credentials.vault import seal_bytes, unseal_bytes
from neutrino_hub.modules.ddns.constants import (
    DDNS_CLOUDFLARE,
    DDNS_CONFIG_NAME,
    DDNS_DEFAULT_PUBLIC_PORT,
    DDNS_HOSTNAME_MAX,
    DDNS_HOSTNAME_PROVIDERS,
    DDNS_KEY_ID_PROVIDERS,
    DDNS_PROVIDERS,
    DDNS_SECRET_AAD,
    DDNS_SUBDOMAIN_APEX,
    DDNS_SUBDOMAIN_MAX,
)
from neutrino_hub.utils.json_file import read_config, write_config

# One label of a host name: letters, digits, hyphens and underscores, no
# hyphen at either end, at most 63 characters.
DDNS_LABEL = re.compile(r"^(?!-)[A-Za-z0-9_-]{1,63}(?<!-)$")


@dataclass
class DdnsConfig:
    """The one name DDNS keeps at the person's DNS host.

    Attributes:
        is_enabled: Whether DDNS is on.
        provider: ``cloudflare``, ``aliyun``, ``dnspod`` or ``he``.
        key_id: Aliyun's AccessKey ID or DNSPod's SecretId; empty for
            Cloudflare, Hurricane Electric and while no credential is stored.
        secret_sealed: The provider's secret, sealed; empty for none.
        zone: The domain the records sit in; empty for none, and for
            Hurricane Electric.
        subdomain: The name under the domain; ``@`` names the domain itself.
        hostname: Hurricane Electric's full name of the record; empty for
            the other providers.
        public_port: The port clients reach at the name.
        is_ipv4_enabled: Whether the A record is written.
        is_ipv6_enabled: Whether the AAAA record is written.
    """

    is_enabled: bool = False
    provider: str = DDNS_CLOUDFLARE
    key_id: str = ""
    secret_sealed: dict = field(default_factory=dict)
    zone: str = ""
    subdomain: str = ""
    hostname: str = ""
    public_port: int = DDNS_DEFAULT_PUBLIC_PORT
    is_ipv4_enabled: bool = True
    is_ipv6_enabled: bool = False

    @classmethod
    def from_dict(cls, data: dict) -> "DdnsConfig":
        """Read the stored file's object.

        Args:
            data: The parsed file; a missing key keeps its default.

        Returns:
            The settings.

        Raises:
            ValueError: If the port is not a number, or the provider is none
                of the four.
        """
        provider = str(data.get("provider", DDNS_CLOUDFLARE) or DDNS_CLOUDFLARE)
        if provider not in DDNS_PROVIDERS:
            raise ValueError(f"no DNS provider {provider!r}")
        sealed = data.get("secret")
        return cls(
            is_enabled=bool(data.get("is_enabled", False)),
            provider=provider,
            key_id=str(data.get("key_id", "") or ""),
            secret_sealed=sealed if isinstance(sealed, dict) else {},
            zone=str(data.get("zone", "") or ""),
            subdomain=str(data.get("subdomain", "") or ""),
            hostname=str(data.get("hostname", "") or ""),
            public_port=int(data.get("public_port", DDNS_DEFAULT_PUBLIC_PORT)),
            is_ipv4_enabled=bool(data.get("is_ipv4_enabled", True)),
            is_ipv6_enabled=bool(data.get("is_ipv6_enabled", False)),
        )

    def to_dict(self) -> dict:
        """The object the file stores.

        Returns:
            Every key network.md names.
        """
        return {
            "is_enabled": self.is_enabled,
            "provider": self.provider,
            "key_id": self.key_id,
            "secret": self.secret_sealed,
            "zone": self.zone,
            "subdomain": self.subdomain,
            "hostname": self.hostname,
            "public_port": self.public_port,
            "is_ipv4_enabled": self.is_ipv4_enabled,
            "is_ipv6_enabled": self.is_ipv6_enabled,
        }

    @property
    def has_secret(self) -> bool:
        """Whether a secret is stored."""
        return bool(self.secret_sealed)

    @property
    def has_credential(self) -> bool:
        """Whether the secret is stored, and the key ID where the provider has one."""
        if not self.has_secret:
            return False
        return bool(self.key_id) or self.provider not in DDNS_KEY_ID_PROVIDERS

    @property
    def full_name(self) -> str:
        """The full name the records sit at; empty while the domain or the
        subdomain is missing, or Hurricane Electric's hostname."""
        if self.provider in DDNS_HOSTNAME_PROVIDERS:
            return self.hostname.lower()
        if not self.zone or not self.subdomain:
            return ""
        if self.subdomain == DDNS_SUBDOMAIN_APEX:
            return self.zone.lower()
        return f"{self.subdomain}.{self.zone}".lower()

    @property
    def is_configured(self) -> bool:
        """Whether the credential, the name and one record to write are set."""
        return (
            self.has_credential
            and bool(self.full_name)
            and (self.is_ipv4_enabled or self.is_ipv6_enabled)
        )

    @property
    def url(self) -> str:
        """The address clients are given; empty while not configured."""
        if not self.is_configured:
            return ""
        return f"tcp://{self.full_name}:{self.public_port}"

    def secret(self) -> str:
        """The secret in the clear.

        Returns:
            The secret; empty when none is stored.

        Raises:
            VaultLockedError: If the vault is locked.
            ValueError: If the sealed value does not open.
        """
        if not self.secret_sealed:
            return ""
        return unseal_bytes(self.secret_sealed, DDNS_SECRET_AAD).decode()

    def set_secret(self, secret: str) -> None:
        """Seal a secret in place of the stored one.

        Args:
            secret: The provider's secret.

        Raises:
            VaultLockedError: If the vault is locked.
        """
        self.secret_sealed = seal_bytes(secret.encode(), DDNS_SECRET_AAD)

    def forget_credential(self) -> None:
        """Clear the secret and the key ID."""
        self.secret_sealed = {}
        self.key_id = ""


def is_subdomain_refused(subdomain: str) -> bool:
    """Whether a subdomain is neither ``@`` nor dot-separated host name labels.

    Args:
        subdomain: The value given; empty is not refused.

    Returns:
        True for a value that cannot name a record under a domain.
    """
    if not subdomain or subdomain == DDNS_SUBDOMAIN_APEX:
        return False
    if len(subdomain) > DDNS_SUBDOMAIN_MAX:
        return True
    return not all(DDNS_LABEL.match(label) for label in subdomain.split("."))


def is_hostname_refused(hostname: str) -> bool:
    """Whether a hostname is not a full name of two labels or more.

    Args:
        hostname: The value given; empty is not refused.

    Returns:
        True for a value that cannot name one record.
    """
    if not hostname:
        return False
    if len(hostname) > DDNS_HOSTNAME_MAX:
        return True
    labels = hostname.split(".")
    return len(labels) < 2 or not all(DDNS_LABEL.match(label) for label in labels)


def read_ddns() -> DdnsConfig:
    """The stored DDNS settings.

    Returns:
        The settings; a box with no file, or a file that does not read, has
        DDNS off and not configured.
    """
    try:
        return DdnsConfig.from_dict(read_config(DDNS_CONFIG_NAME))
    except (FileNotFoundError, ValueError):
        return DdnsConfig()


def write_ddns(config: DdnsConfig) -> None:
    """Store the DDNS settings.

    Args:
        config: The settings to keep.

    Raises:
        OSError: If the file cannot be written.
    """
    write_config(DDNS_CONFIG_NAME, config.to_dict())
