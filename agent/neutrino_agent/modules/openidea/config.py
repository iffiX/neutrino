"""The OpenIDEA module's configuration: which accounts run its web service.

Each instance is one account's ``openidea-server --web`` behind the agent's
forwarder, on a port the agent takes and keeps in the instance's record. The
hub sends each instance's token secret, which signs the one-time tokens a
client opens the instance with and derives the page's own token, with the
app's local name the forwarder accepts as a ``Host``, the cookie's name and
the command line programs the account is enabled in. On Windows an instance
also carries the account's password, from the login the hub holds for it.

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
from neutrino_agent.modules.openidea.constants import OPENIDEA_TOKEN_LABEL

# An account name that survives a unit name, a launchd label, a task name
# and a command line.
ACCOUNT_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}\Z")


def page_token(secret: str) -> str:
    """The page's own token, derived from the instance's secret.

    Args:
        secret: The instance's token secret.

    Returns:
        ``base64url(HMAC-SHA256(secret, label))`` without padding, 43
        characters, handed to the page as ``OPENIDEA_WEB_TOKEN``.
    """
    digest = hmac.new(secret.encode("utf-8"), OPENIDEA_TOKEN_LABEL, hashlib.sha256)
    return base64.urlsafe_b64encode(digest.digest()).rstrip(b"=").decode("ascii")


@dataclass
class OpenideaInstance:
    """One account's OpenIDEA web service.

    Attributes:
        account: The account it runs as.
        secret: The secret a token for this instance is signed with.
        password: The account's password; Windows only.
        local_name: Its app's local name, a ``Host`` the forwarder accepts.
        cookie_name: The name the browser keeps the page's login under.
        programs: The command line programs the account is enabled in, by
            module name, whose launcher folders lead the service's ``PATH``.
        port: The port the forwarder listens on, which the agent took; 0 in
            an instance the state names, which names none.
    """

    account: str
    secret: str = ""
    password: str = ""
    local_name: str = ""
    cookie_name: str = ""
    programs: tuple = ()
    port: int = 0

    @classmethod
    def from_dict(cls, data: dict) -> "OpenideaInstance":
        try:
            port = int(data.get("port", 0))
        except (TypeError, ValueError):
            port = 0
        programs = data.get("programs")
        return cls(
            account=str(data.get("account", "") or ""),
            secret=str(data.get("secret", "") or ""),
            password=str(data.get("password", "") or ""),
            local_name=str(data.get("local_name", "") or ""),
            cookie_name=str(data.get("cookie_name", "") or ""),
            programs=tuple(
                str(name) for name in (programs if isinstance(programs, list) else [])
            ),
            port=port,
        )


@dataclass
class OpenideaConfig:
    """Everything the module's desired configuration holds.

    Attributes:
        instances: One ``openidea-server --web`` per account.
    """

    instances: list = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "OpenideaConfig":
        instances = data.get("instances")
        return cls(
            instances=[
                OpenideaInstance.from_dict(entry)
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
