"""Each frp way in's settings, as ``config/overlay/<way>.json`` stores them.

A vendor's credential, SakuraFrp's access key, OpenFrp's ``Authorization``
or ChmlFrp's sign-in, and the own frp server's token are sealed under the
vault's data key and never sit in the file in the clear.

Parsing only. Running frpc is :mod:`neutrino_hub.modules.frp.ops`.
"""

from dataclasses import dataclass, field

from neutrino_hub.modules.credentials.vault import seal_bytes, unseal_bytes
from neutrino_hub.modules.frp.constants import (
    FRP_CONFIG_NAMES,
    FRP_CREDENTIAL_AAD,
    FRP_SERVER,
    FRP_SERVER_DEFAULT_PUBLIC_PORT,
    FRP_SERVER_DEFAULT_SERVER_PORT,
    FRP_VENDORS,
)
from neutrino_hub.utils.json_file import read_config, write_config


@dataclass
class FrpConfig:
    """One vendor's way in.

    Attributes:
        vendor: ``sakurafrp``, ``openfrp`` or ``chmlfrp``; not stored, the
            file names it.
        is_enabled: Whether the way in is on.
        credential_sealed: The access key, the ``Authorization`` or the
            sign-in, sealed; empty for none.
        tunnel_id: The vendor's id of the picked tunnel, empty for none.
        node_name: The picked tunnel's node name, as the apply read it.
        local_port: The picked tunnel's local port at the vendor.
        public_host: The host of the tunnel's public address.
        public_port: The port of the tunnel's public address.
    """

    vendor: str
    is_enabled: bool = False
    credential_sealed: dict = field(default_factory=dict)
    tunnel_id: str = ""
    node_name: str = ""
    local_port: int = 0
    public_host: str = ""
    public_port: int = 0

    @classmethod
    def from_dict(cls, vendor: str, data: dict) -> "FrpConfig":
        """Read the stored file's object.

        Args:
            vendor: The vendor the file is for.
            data: The parsed file; a missing key keeps its default.

        Returns:
            The settings.

        Raises:
            ValueError: If a port is not a number.
        """
        sealed = data.get("credential")
        return cls(
            vendor=vendor,
            is_enabled=bool(data.get("is_enabled", False)),
            credential_sealed=sealed if isinstance(sealed, dict) else {},
            tunnel_id=str(data.get("tunnel_id", "") or ""),
            node_name=str(data.get("node_name", "") or ""),
            local_port=int(data.get("local_port", 0) or 0),
            public_host=str(data.get("public_host", "") or ""),
            public_port=int(data.get("public_port", 0) or 0),
        )

    def to_dict(self) -> dict:
        """The object the file stores.

        Returns:
            Every key network.md names.
        """
        return {
            "is_enabled": self.is_enabled,
            "credential": self.credential_sealed,
            "tunnel_id": self.tunnel_id,
            "node_name": self.node_name,
            "local_port": self.local_port,
            "public_host": self.public_host,
            "public_port": self.public_port,
        }

    @property
    def is_signed_in(self) -> bool:
        """Whether a credential is stored."""
        return bool(self.credential_sealed)

    @property
    def has_tunnel(self) -> bool:
        """Whether a credential is stored and a tunnel is picked."""
        return self.is_signed_in and bool(self.tunnel_id)

    @property
    def is_runnable(self) -> bool:
        """Whether frpc has what it runs with: a tunnel is picked."""
        return self.has_tunnel

    @property
    def url(self) -> str:
        """The picked tunnel's public address; empty while none is picked.

        An IPv6 host is written in brackets.
        """
        if not self.has_tunnel or not self.public_host:
            return ""
        return tcp_url(self.public_host, self.public_port)

    def credential(self) -> str:
        """The credential in the clear.

        Returns:
            The access key, the ``Authorization``, or ChmlFrp's sign-in as
            JSON; empty when none is stored.

        Raises:
            VaultLockedError: If the vault is locked.
            ValueError: If the sealed value does not open.
        """
        if not self.credential_sealed:
            return ""
        return unseal_bytes(
            self.credential_sealed, FRP_CREDENTIAL_AAD[self.vendor]
        ).decode()

    def set_credential(self, credential: str) -> None:
        """Seal a credential in place of the stored one.

        Args:
            credential: The access key, the ``Authorization``, or ChmlFrp's
                sign-in as JSON.

        Raises:
            VaultLockedError: If the vault is locked.
        """
        self.credential_sealed = seal_bytes(
            credential.encode(), FRP_CREDENTIAL_AAD[self.vendor]
        )

    def forget(self) -> None:
        """Clear every key but ``is_enabled``."""
        self.credential_sealed = {}
        self.clear_tunnel()

    def clear_tunnel(self) -> None:
        """Forget the picked tunnel."""
        self.tunnel_id = ""
        self.node_name = ""
        self.local_port = 0
        self.public_host = ""
        self.public_port = 0


@dataclass
class FrpServerConfig:
    """The person's own frp server as a way in.

    Attributes:
        is_enabled: Whether the way in is on.
        host: The server's host name or address; empty for none.
        server_port: The port frps listens on for frpc.
        token_sealed: The server's ``auth.token``, sealed; empty for none,
            and frpc then logs in without one.
        public_port: The port frpc asks the server to open for the hub.
        is_tls_enabled: Whether frpc reaches the server over TLS.
    """

    is_enabled: bool = False
    host: str = ""
    server_port: int = FRP_SERVER_DEFAULT_SERVER_PORT
    token_sealed: dict = field(default_factory=dict)
    public_port: int = FRP_SERVER_DEFAULT_PUBLIC_PORT
    is_tls_enabled: bool = False

    vendor = FRP_SERVER

    @classmethod
    def from_dict(cls, data: dict) -> "FrpServerConfig":
        """Read the stored file's object.

        Args:
            data: The parsed file; a missing key keeps its default.

        Returns:
            The settings.

        Raises:
            ValueError: If a port is not a number.
        """
        sealed = data.get("token")
        return cls(
            is_enabled=bool(data.get("is_enabled", False)),
            host=str(data.get("host", "") or ""),
            server_port=int(
                data.get("server_port", FRP_SERVER_DEFAULT_SERVER_PORT)
                or FRP_SERVER_DEFAULT_SERVER_PORT
            ),
            token_sealed=sealed if isinstance(sealed, dict) else {},
            public_port=int(
                data.get("public_port", FRP_SERVER_DEFAULT_PUBLIC_PORT)
                or FRP_SERVER_DEFAULT_PUBLIC_PORT
            ),
            is_tls_enabled=bool(data.get("is_tls_enabled", False)),
        )

    def to_dict(self) -> dict:
        """The object the file stores.

        Returns:
            Every key network.md names.
        """
        return {
            "is_enabled": self.is_enabled,
            "host": self.host,
            "server_port": self.server_port,
            "token": self.token_sealed,
            "public_port": self.public_port,
            "is_tls_enabled": self.is_tls_enabled,
        }

    @property
    def has_token(self) -> bool:
        """Whether a token is stored."""
        return bool(self.token_sealed)

    @property
    def is_runnable(self) -> bool:
        """Whether frpc has what it runs with: a server is named."""
        return bool(self.host)

    @property
    def public_host(self) -> str:
        """The host clients reach the public port at: the server's."""
        return self.host

    @property
    def url(self) -> str:
        """The server's public address; empty while no server is named.

        An IPv6 host is written in brackets.
        """
        if not self.is_runnable:
            return ""
        return tcp_url(self.host, self.public_port)

    def token(self) -> str:
        """The token in the clear.

        Returns:
            The token; empty when none is stored.

        Raises:
            VaultLockedError: If the vault is locked.
            ValueError: If the sealed value does not open.
        """
        if not self.token_sealed:
            return ""
        return unseal_bytes(self.token_sealed, FRP_CREDENTIAL_AAD[FRP_SERVER]).decode()

    def set_token(self, token: str) -> None:
        """Seal a token in place of the stored one, or forget it.

        Args:
            token: The server's token; empty forgets the stored one.

        Raises:
            VaultLockedError: If the vault is locked.
        """
        if not token:
            self.token_sealed = {}
            return
        self.token_sealed = seal_bytes(token.encode(), FRP_CREDENTIAL_AAD[FRP_SERVER])


def tcp_url(host: str, port: int) -> str:
    """A way in's address for ``urls``.

    Args:
        host: A host name or an address.
        port: The port.

    Returns:
        ``tcp://<host>:<port>``, an IPv6 host in brackets.
    """
    shown = f"[{host}]" if ":" in host else host
    return f"tcp://{shown}:{port}"


def read_frp(vendor: str) -> FrpConfig:
    """One vendor's stored settings.

    Args:
        vendor: ``sakurafrp``, ``openfrp`` or ``chmlfrp``.

    Returns:
        The settings; a box with no file, or a file that does not read, has
        the way in off and signed out.
    """
    try:
        return FrpConfig.from_dict(vendor, read_config(FRP_CONFIG_NAMES[vendor]))
    except (FileNotFoundError, ValueError):
        return FrpConfig(vendor=vendor)


def write_frp(config: FrpConfig) -> None:
    """Store one vendor's settings.

    Args:
        config: The settings to keep.

    Raises:
        OSError: If the file cannot be written.
    """
    write_config(FRP_CONFIG_NAMES[config.vendor], config.to_dict())


def read_frps() -> FrpServerConfig:
    """The own frp server's stored settings.

    Returns:
        The settings; a box with no file, or a file that does not read, has
        the way in off and no server named.
    """
    try:
        return FrpServerConfig.from_dict(read_config(FRP_CONFIG_NAMES[FRP_SERVER]))
    except (FileNotFoundError, ValueError):
        return FrpServerConfig()


def write_frps(config: FrpServerConfig) -> None:
    """Store the own frp server's settings.

    Args:
        config: The settings to keep.

    Raises:
        OSError: If the file cannot be written.
    """
    write_config(FRP_CONFIG_NAMES[FRP_SERVER], config.to_dict())


def read_way(way: str) -> "FrpConfig | FrpServerConfig":
    """One frp way in's stored settings.

    Args:
        way: A key of ``FRP_WAYS``.

    Returns:
        The own frp server's :class:`FrpServerConfig` for ``frps``, a
        vendor's :class:`FrpConfig` otherwise.
    """
    return read_frps() if way == FRP_SERVER else read_frp(way)


def write_way(config: "FrpConfig | FrpServerConfig") -> None:
    """Store one frp way in's settings.

    Args:
        config: The settings to keep.

    Raises:
        OSError: If the file cannot be written.
    """
    if isinstance(config, FrpServerConfig):
        write_frps(config)
    else:
        write_frp(config)


def frp_switches() -> dict:
    """Whether each vendor's way in is on.

    Returns:
        Vendor to its stored ``is_enabled``.
    """
    return {vendor: read_frp(vendor).is_enabled for vendor in FRP_VENDORS}
