"""The VSCodium module's configuration: which accounts run a server.

Each instance is one account's VSCodium server behind the agent's
forwarder, on a port the agent takes and keeps in the instance's record.
The hub sends each instance's token secret, which signs the one-time tokens
a client opens the instance with, keys the forwarder's login cookie and
gives the server's connection token; the app's local name the forwarder
accepts as a ``Host``; and the cookie's name. On Windows an instance also
carries the account's password, which a task that runs as an account signs
in with.

Pure: parsing, validation and what follows from the values.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass, field

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.vs_codium.constants import (
    VS_CODIUM_COOKIE_LABEL,
    VS_CODIUM_TOKEN_LABEL,
)

# An account name that survives a unit name, a launchd label, a task name, a
# path and a command line.
ACCOUNT_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}\Z")


def cookie_key(secret: str) -> bytes:
    """The key the forwarder's login cookie is signed with, derived from the instance's secret.

    Args:
        secret: The instance's token secret.

    Returns:
        32 bytes.
    """
    return hmac.new(
        secret.encode("utf-8"), VS_CODIUM_COOKIE_LABEL, hashlib.sha256
    ).digest()


def connection_token(secret: str) -> str:
    """The connection token the server checks, derived from the instance's secret.

    Args:
        secret: The instance's token secret.

    Returns:
        64 hexadecimal digits.
    """
    return hmac.new(
        secret.encode("utf-8"), VS_CODIUM_TOKEN_LABEL, hashlib.sha256
    ).hexdigest()


@dataclass
class VsCodiumInstance:
    """One account's VSCodium server.

    Attributes:
        account: The account it runs as.
        secret: The secret a token for this instance is signed with.
        local_name: Its app's local name, a ``Host`` the forwarder accepts.
        cookie_name: The name of the forwarder's login cookie.
        password: The account's password; Windows only.
        port: The port the forwarder listens on, which the agent took; 0
            in an instance the state names, which names none.
    """

    account: str
    secret: str = ""
    local_name: str = ""
    cookie_name: str = ""
    password: str = ""
    port: int = 0

    @classmethod
    def from_dict(cls, data: dict) -> "VsCodiumInstance":
        try:
            port = int(data.get("port", 0))
        except (TypeError, ValueError):
            port = 0
        return cls(
            account=str(data.get("account", "") or ""),
            secret=str(data.get("secret", "") or ""),
            local_name=str(data.get("local_name", "") or ""),
            cookie_name=str(data.get("cookie_name", "") or ""),
            password=str(data.get("password", "") or ""),
            port=port,
        )


@dataclass
class VsCodiumConfig:
    """Everything the module's desired configuration holds.

    Attributes:
        instances: One server per account.
    """

    instances: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "VsCodiumConfig":
        instances = data.get("instances")
        return cls(
            instances=[
                VsCodiumInstance.from_dict(entry)
                for entry in (instances if isinstance(instances, list) else [])
                if isinstance(entry, dict)
            ]
        )

    def validate(self, *, os_name: str = "linux") -> None:
        """Check the configuration holds together.

        Args:
            os_name: The system the servers run on; on ``windows`` every
                instance needs its account's password.

        Raises:
            ModuleApplyError: ``account_invalid``, ``account_duplicate``,
                ``secret_missing`` or ``credential_missing``, naming the
                first problem found.
        """
        accounts: set = set()
        for instance in self.instances:
            if not ACCOUNT_PATTERN.match(instance.account):
                raise ModuleApplyError("account_invalid", {"account": instance.account})
            if instance.account.lower() in accounts:
                raise ModuleApplyError(
                    "account_duplicate", {"account": instance.account}
                )
            accounts.add(instance.account.lower())
            if not instance.secret:
                raise ModuleApplyError("secret_missing", {"account": instance.account})
            if os_name == "windows" and not instance.password:
                raise ModuleApplyError(
                    "credential_missing", {"account": instance.account}
                )
