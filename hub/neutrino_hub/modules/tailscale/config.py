"""The Tailscale OAuth client the hub joins with and makes clients' keys with.

``config/overlay/tailscale.json`` holds the client ID, the tag and the
secret sealed under the vault's data key. Whether Tailscale runs is its row
in ``config/router/network.json``, as for every engine. Parsing and storage
only; the API is :mod:`neutrino_hub.modules.tailscale.api`.
"""

import re
from dataclasses import dataclass, field

from neutrino_hub.modules.credentials.vault import seal_bytes, unseal_bytes
from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE_CLIENT_ID_MAX,
    TAILSCALE_CODE_INVALID,
    TAILSCALE_CONFIG_NAME,
    TAILSCALE_SECRET_AAD,
    TAILSCALE_TAG_MAX,
    TAILSCALE_TAG_PREFIX,
)
from neutrino_hub.utils.json_file import read_config, write_config

# A tag's name as Tailscale's policy file takes it: letters, digits and
# dashes, after ``tag:``.
TAILSCALE_TAG_PATTERN = re.compile(r"^tag:[A-Za-z0-9][A-Za-z0-9-]*$")
# A client ID is printable with no space.
TAILSCALE_CLIENT_ID_PATTERN = re.compile(r"^[!-~]+$")


def read_tailscale() -> "TailscaleConfig":
    """The stored OAuth client.

    Returns:
        The configuration, empty on a hub that has stored none or whose file
        does not read.
    """
    try:
        return TailscaleConfig.from_dict(read_config(TAILSCALE_CONFIG_NAME))
    except (FileNotFoundError, ValueError):
        return TailscaleConfig()


def write_tailscale(config: "TailscaleConfig") -> None:
    """Write the configuration to ``config/``.

    Args:
        config: What to store.
    """
    write_config(TAILSCALE_CONFIG_NAME, config.to_dict())


def checked_tag(tag: str) -> str:
    """A tag as it is stored.

    Args:
        tag: What the person typed; ``neutrino`` reads as ``tag:neutrino``.

    Returns:
        The tag, ``tag:<name>``.

    Raises:
        ValueError: ``tailscale_invalid`` for a tag Tailscale does not take.
    """
    text = tag.strip()
    if text and not text.startswith(TAILSCALE_TAG_PREFIX):
        text = TAILSCALE_TAG_PREFIX + text
    if len(text) > TAILSCALE_TAG_MAX or not TAILSCALE_TAG_PATTERN.match(text):
        raise ValueError(TAILSCALE_CODE_INVALID, "tag")
    return text


def checked_client_id(client_id: str) -> str:
    """A client ID as it is stored.

    Args:
        client_id: What the person pasted.

    Returns:
        The ID, stripped.

    Raises:
        ValueError: ``tailscale_invalid`` for an empty or unprintable ID.
    """
    text = client_id.strip()
    if len(text) > TAILSCALE_CLIENT_ID_MAX or not TAILSCALE_CLIENT_ID_PATTERN.match(
        text
    ):
        raise ValueError(TAILSCALE_CODE_INVALID, "client_id")
    return text


@dataclass
class TailscaleConfig:
    """The OAuth client.

    Attributes:
        client_id: The OAuth client's ID; empty for none.
        client_secret_sealed: Its secret, sealed under the vault's data key;
            empty when none is kept.
        tag: The tag the hub's device and every client's key carry.
    """

    client_id: str = ""
    client_secret_sealed: dict = field(default_factory=dict)
    tag: str = ""

    @property
    def has_client_secret(self) -> bool:
        """Whether a secret is kept."""
        return bool(self.client_secret_sealed)

    @property
    def is_configured(self) -> bool:
        """Whether an ID, a secret and a tag are all stored."""
        return bool(self.client_id and self.client_secret_sealed and self.tag)

    def client_secret(self) -> str:
        """The secret in the clear.

        Returns:
            The secret, empty when none is kept.

        Raises:
            VaultLockedError: If there is no data key on this box.
            ValueError: If what is stored does not decrypt.
        """
        if not self.client_secret_sealed:
            return ""
        return unseal_bytes(self.client_secret_sealed, TAILSCALE_SECRET_AAD).decode()

    def set_client_secret(self, secret: str) -> None:
        """Keep a secret, or forget the kept one.

        Args:
            secret: The secret; empty forgets it.

        Raises:
            VaultLockedError: If there is no data key on this box.
        """
        if not secret:
            self.client_secret_sealed = {}
            return
        self.client_secret_sealed = seal_bytes(secret.encode(), TAILSCALE_SECRET_AAD)

    def forget(self) -> None:
        """Forget the whole OAuth client."""
        self.client_id = ""
        self.client_secret_sealed = {}
        self.tag = ""

    @classmethod
    def from_dict(cls, data: dict) -> "TailscaleConfig":
        """Parse the stored file.

        Args:
            data: The parsed ``config/overlay/tailscale.json``.

        Returns:
            The configuration, with anything unreadable left at its default.
        """
        sealed = data.get("client_secret_sealed")
        return cls(
            client_id=str(data.get("client_id", "") or ""),
            client_secret_sealed=sealed if isinstance(sealed, dict) else {},
            tag=str(data.get("tag", "") or ""),
        )

    def to_dict(self) -> dict:
        """Serialize the whole configuration.

        Returns:
            What belongs in ``config/overlay/tailscale.json``.
        """
        return {
            "client_id": self.client_id,
            "client_secret_sealed": self.client_secret_sealed,
            "tag": self.tag,
        }
