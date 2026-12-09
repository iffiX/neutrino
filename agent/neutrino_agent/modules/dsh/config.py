"""The DeepSeek Harness module's configuration: which accounts run it, and the gateway they call.

Each instance is one account's ``dsh web`` behind the agent's forwarder, on
a port the agent takes and keeps in the instance's record. The hub sends
each instance's token secret, which signs the one-time tokens a client opens
the instance with; its key to the AI gateway, empty while the account's AI
switch is off; the app's local name the forwarder accepts as a ``Host`` and
DSH trusts; and the forwarder's cookie name. Beside the instances it sends
the gateway's address on the machine, the models the gateway serves and each
model's context lengths. On Windows an instance also carries the account's
password, from the login the hub holds for it.

Pure: parsing, validation, the provider the agent writes into DSH's patch
files, and the launcher that runs the module's pnpm.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field

from neutrino_agent.ai_tools.switcher import opencode_limit
from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.dsh.constants import DSH_GATEWAY_PATH, DSH_PROVIDER

# An account name that survives a unit name, a launchd label, a task name
# and a command line.
ACCOUNT_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}\Z")


@dataclass
class DshInstance:
    """One account's DeepSeek Harness.

    Attributes:
        account: The account it runs as.
        secret: The secret a token for this instance is signed with.
        gateway_key: The instance's key to the AI gateway; empty while the
            account's AI switch is off.
        password: The account's password; Windows only.
        local_name: Its app's local name, a ``Host`` the forwarder accepts.
        cookie_name: The name the browser keeps DSH's login under.
        port: The port the forwarder listens on, which the agent took; 0 in
            an instance the state names, which names none.
    """

    account: str
    secret: str = ""
    gateway_key: str = ""
    password: str = ""
    local_name: str = ""
    cookie_name: str = ""
    port: int = 0

    @classmethod
    def from_dict(cls, data: dict) -> "DshInstance":
        try:
            port = int(data.get("port", 0))
        except (TypeError, ValueError):
            port = 0
        return cls(
            account=str(data.get("account", "") or ""),
            secret=str(data.get("secret", "") or ""),
            gateway_key=str(data.get("gateway_key", "") or ""),
            password=str(data.get("password", "") or ""),
            local_name=str(data.get("local_name", "") or ""),
            cookie_name=str(data.get("cookie_name", "") or ""),
            port=port,
        )


@dataclass
class DshConfig:
    """Everything the module's desired configuration holds.

    Attributes:
        instances: One ``dsh web`` per account.
        gateway_url: Where the gateway is reached on this machine.
        models: The names the gateway serves.
        context_lengths: Each name of ``models`` to its ``{context_length,
            input_limit, output_limit}``; empty from a hub that sends none.
    """

    instances: list = field(default_factory=list)
    gateway_url: str = ""
    models: list = field(default_factory=list)
    context_lengths: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> "DshConfig":
        instances = data.get("instances")
        models = data.get("models")
        lengths = data.get("context_lengths")
        return cls(
            instances=[
                DshInstance.from_dict(entry)
                for entry in (instances if isinstance(instances, list) else [])
                if isinstance(entry, dict)
            ],
            gateway_url=str(data.get("gateway_url", "") or ""),
            models=[
                str(name)
                for name in (models if isinstance(models, list) else [])
                if isinstance(name, str) and name
            ],
            context_lengths={
                str(name): dict(length)
                for name, length in (
                    lengths if isinstance(lengths, dict) else {}
                ).items()
                if isinstance(length, dict)
            },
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


def provider(gateway_url: str, models: list, context_lengths: dict) -> dict:
    """The ``neutrino`` provider of DSH's ``llm-pi-ai`` entry.

    Args:
        gateway_url: Where the gateway is reached on this machine.
        models: The names the gateway serves.
        context_lengths: Each name to its ``{context_length, input_limit,
            output_limit}``.

    Returns:
        The provider, ``baseURL`` the gateway's ``/v1`` and one model per
        name with ``contextWindow`` and ``maxTokens`` where the name has a
        length: OpenCode's ``context`` and ``output`` for it.
    """
    entries = []
    for name in models:
        entry = {"id": name}
        limit = opencode_limit({"model": name}, context_lengths)
        if limit:
            entry["contextWindow"] = limit["context"]
            entry["maxTokens"] = limit["output"]
        entries.append(entry)
    return {
        **DSH_PROVIDER,
        "baseURL": gateway_url.rstrip("/") + DSH_GATEWAY_PATH,
        "models": entries,
    }


def pnpm_launcher_text(node: str, script: str, os_name: str) -> str:
    """The launcher that runs the module's pnpm with the module's Node.js.

    Args:
        node: The module's Node.js, by its full path.
        script: pnpm's ``bin/pnpm.mjs``, by its full path.
        os_name: The system.

    Returns:
        A ``sh`` script on Linux and macOS; on Windows a ``.cmd`` script
        with CRLF line ends.
    """
    if os_name == "windows":
        lines = [
            "@echo off",
            '"{}" "{}" %*'.format(node.replace("%", "%%"), script.replace("%", "%%")),
            "exit /b %ERRORLEVEL%",
        ]
        return "\r\n".join(lines) + "\r\n"
    return f'#!/bin/sh\nexec "{node}" "{script}" "$@"\n'


def gateway_digest(
    gateway_key: str, gateway_url: str, models: list, context_lengths: dict
) -> str:
    """What the account's files are to hold, as one SHA-256.

    Args:
        gateway_key: The instance's key; empty while the switch is off.
        gateway_url: Where the gateway is reached.
        models: The names the gateway serves.
        context_lengths: Each name's lengths.

    Returns:
        The hex digest; the same for every state that writes the same files.
    """
    text = json.dumps(
        [gateway_key, gateway_url, list(models), context_lengths], sort_keys=True
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def with_key_line(text: str, variable: str, key: str) -> str:
    """``.env`` with the key's line put in, or taken out for an empty key.

    Args:
        text: The file as it stands; empty for none.
        variable: The key's variable.
        key: The key; empty takes the line out.

    Returns:
        The file's text: the line ``<variable>=<key>`` in place of the line
        of that name, else added at the end, and every other line as it was.
    """
    lines = text.splitlines(keepends=True)
    kept = []
    is_put = False
    for line in lines:
        name = line.split("=", 1)[0].strip()
        if name.startswith("export "):
            name = name[len("export ") :].strip()
        if name != variable:
            kept.append(line)
            continue
        if key and not is_put:
            kept.append(f"{variable}={key}\n")
            is_put = True
    if key and not is_put:
        if kept and not kept[-1].endswith("\n"):
            kept[-1] += "\n"
        kept.append(f"{variable}={key}\n")
    return "".join(kept)
