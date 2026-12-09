"""The Kimi Code module's configuration: which accounts run ``kimi web``.

Each instance is one account's Kimi Code web server behind the agent's
forwarder, on a port the agent takes and keeps in the instance's record.
The hub sends each instance's token secret, which signs the one-time tokens
a client opens the instance with, derives the token Kimi Code's server
checks every call against and keys the forwarder's login cookie, with the
app's local name the forwarder accepts as a ``Host`` and the cookie's name.
On Windows an instance also carries the account's password, from the login
the hub holds for it, because a task that runs as an account needs its
password to sign in.

Pure: parsing, validation and what follows from the values.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import base64
import hashlib
import hmac
import re
from dataclasses import dataclass, field

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.kimi_code.constants import (
    KIMI_CODE_COOKIE_LABEL,
    KIMI_CODE_SUBPROTOCOL_PREFIX,
    KIMI_CODE_TOKEN_LABEL,
)

# An account name that survives a unit name, a launchd label, a task name
# and a command line.
ACCOUNT_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}\Z")


def instance_token(secret: str) -> str:
    """The token Kimi Code's server checks every call against, derived from the instance's secret.

    Args:
        secret: The instance's token secret.

    Returns:
        ``base64url(HMAC-SHA256(secret, label))`` without padding, written
        into the account's ``server.token`` and kept by Kimi Code's page.
    """
    digest = hmac.new(secret.encode("utf-8"), KIMI_CODE_TOKEN_LABEL, hashlib.sha256)
    return base64.urlsafe_b64encode(digest.digest()).rstrip(b"=").decode("ascii")


def subprotocol_of(token: str) -> str:
    """The WebSocket subprotocol Kimi Code's page carries the token in.

    Args:
        token: The instance token.

    Returns:
        ``kimi-code.bearer.`` and the token.
    """
    return KIMI_CODE_SUBPROTOCOL_PREFIX + token


def cookie_key(secret: str) -> bytes:
    """The key the forwarder's login cookie is signed with, derived from the instance's secret.

    Args:
        secret: The instance's token secret.

    Returns:
        32 bytes.
    """
    return hmac.new(
        secret.encode("utf-8"), KIMI_CODE_COOKIE_LABEL, hashlib.sha256
    ).digest()


@dataclass
class KimiCodeInstance:
    """One account's Kimi Code web server.

    Attributes:
        account: The account it runs as.
        secret: The secret a token for this instance is signed with.
        password: The account's password; Windows only.
        local_name: Its app's local name, a ``Host`` the forwarder accepts.
        cookie_name: The name of the forwarder's login cookie.
        port: The port the forwarder listens on, which the agent took; 0
            in an instance the state names, which names none.
    """

    account: str
    secret: str = ""
    password: str = ""
    local_name: str = ""
    cookie_name: str = ""
    port: int = 0

    @classmethod
    def from_dict(cls, data: dict) -> "KimiCodeInstance":
        try:
            port = int(data.get("port", 0))
        except (TypeError, ValueError):
            port = 0
        return cls(
            account=str(data.get("account", "") or ""),
            secret=str(data.get("secret", "") or ""),
            password=str(data.get("password", "") or ""),
            local_name=str(data.get("local_name", "") or ""),
            cookie_name=str(data.get("cookie_name", "") or ""),
            port=port,
        )


@dataclass
class KimiCodeConfig:
    """Everything the module's desired configuration holds.

    Attributes:
        instances: One Kimi Code web server per account.
    """

    instances: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "KimiCodeConfig":
        instances = data.get("instances")
        return cls(
            instances=[
                KimiCodeInstance.from_dict(entry)
                for entry in (instances if isinstance(instances, list) else [])
                if isinstance(entry, dict)
            ]
        )

    def validate(self, *, os_name: str = "linux") -> None:
        """Check the configuration holds together.

        Args:
            os_name: The system the instances run on; on ``windows`` every
                instance needs its account's password.

        Raises:
            ModuleApplyError: ``account_invalid``, ``account_duplicate`` or
                ``secret_missing``, naming the first problem found, and on
                Windows ``credential_missing`` for an instance with no
                password.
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
