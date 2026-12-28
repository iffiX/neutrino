"""What VSCodium adds to the shared runner: each server, its socket or port, the cookie.

The module has two components. The web server comes from the hub's package
stream as the ``vscodium-reh-web`` archive VSCodium publishes, which
carries its own Node.js, and the shared unpack puts it in the module's
``web`` directory; the desktop program lands in ``desktop`` on Linux and
macOS, and on Windows its msi installs it under Program Files. Each
instance runs the server as its account, on a socket in that account's run
directory on Linux and macOS and on a loopback port on Windows, with a
connection token derived from the instance's secret, which the server
checks itself. The forwarder admits a browser by its own login cookie,
named by the instance's ``cookie_name``, traded once for the token the hub
minted; the trade sets the server's own token cookie beside it. While the
recipe leaves the web server out, no instance runs.

Not pure: opens the socket, and writes the desktop program's sandbox
helper's mode on Linux.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import json
import ntpath
import os
import socket
import time

from neutrino_agent.constants import (
    AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
    AGENT_RECIPE_COMPONENTS_KEY,
)
from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    AccountService,
)
from neutrino_agent.modules.shared.desktop_entry import allow_sandbox_helper
from neutrino_agent.modules.shared.http_forward import (
    RELAY,
    ForwardDecision,
    address_without_token,
    answered,
    is_login_valid,
    mint_login,
    refused,
)
from neutrino_agent.modules.shared.instances import InstanceHooks
from neutrino_agent.modules.vs_codium.config import (
    VsCodiumConfig,
    VsCodiumInstance,
    connection_token,
    cookie_key,
)
from neutrino_agent.modules.vs_codium.constants import (
    VS_CODIUM_BASE_PORT,
    VS_CODIUM_COOKIE_PREFIX,
    VS_CODIUM_DARWIN_PATH,
    VS_CODIUM_MSI_PROGRAM_PARTS,
    VS_CODIUM_DARWIN_SHELL,
    VS_CODIUM_DESKTOP_DIR_NAME,
    VS_CODIUM_DESKTOP_PACKAGE_PARTS,
    VS_CODIUM_LOGIN_LIFETIME_S,
    VS_CODIUM_LOOPBACK_ADDRESS,
    VS_CODIUM_NAME,
    VS_CODIUM_NODE_NAMES,
    VS_CODIUM_PACKAGE_JSON,
    VS_CODIUM_RECORD_FIELDS,
    VS_CODIUM_RUN_DIR_NAME,
    VS_CODIUM_RUNNER,
    VS_CODIUM_SERVER_PARTS,
    VS_CODIUM_SOCKET_NAME,
    VS_CODIUM_SOCKET_PATH_MAX,
    VS_CODIUM_TITLE,
    VS_CODIUM_TOKEN_COOKIE,
    VS_CODIUM_TOKEN_DIR_NAME,
    VS_CODIUM_TOKEN_SUFFIX,
    VS_CODIUM_UPSTREAM_PORT_FIELD,
    VS_CODIUM_WEB_COMPONENT,
    VS_CODIUM_WEB_DIR_NAME,
)


def cookie_name(record: dict) -> str:
    """The cookie one instance's forwarder keeps its login in.

    Args:
        record: The instance's record.

    Returns:
        The record's ``cookie_name``, else the module's prefix and the port.
    """
    named = str(record.get("cookie_name", "") or "")
    return named or f"{VS_CODIUM_COOKIE_PREFIX}{int(record.get('port', 0) or 0)}"


class VsCodiumHooks(InstanceHooks):
    """VSCodium's part of the shared runner."""

    name = VS_CODIUM_NAME
    title = VS_CODIUM_TITLE
    runner = VS_CODIUM_RUNNER
    instance_class = VsCodiumInstance
    record_fields = VS_CODIUM_RECORD_FIELDS
    secret_field = "secret"
    base_port = VS_CODIUM_BASE_PORT
    instance_component = VS_CODIUM_WEB_COMPONENT
    msi_program_parts = VS_CODIUM_MSI_PROGRAM_PARTS

    def __init__(self, *, platform, log=print, clock=time.time):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
            clock: Seconds since the epoch, which the login cookie is judged by.
        """
        super().__init__(platform=platform, log=log)
        self._clock = clock
        self.page_port_field = (
            VS_CODIUM_UPSTREAM_PORT_FIELD if self._os_name == "windows" else ""
        )
        # The components the recipe installs; None names every one.
        self._components: "list | None" = None

    @property
    def web_dir(self) -> str:
        """Where the web server is."""
        return self._join(self.machine.module_dir, VS_CODIUM_WEB_DIR_NAME)

    @property
    def desktop_dir(self) -> str:
        """Where the desktop program is on Linux and macOS."""
        return self._join(self.machine.module_dir, VS_CODIUM_DESKTOP_DIR_NAME)

    @property
    def token_dir(self) -> str:
        """Where each account's token file is, in the module's directory."""
        return self._join(self.machine.module_dir, VS_CODIUM_TOKEN_DIR_NAME)

    def node_path(self) -> str:
        """The Node.js the web server carries."""
        return self._join(self.web_dir, VS_CODIUM_NODE_NAMES[self._os_name])

    def server_path(self) -> str:
        """The script the web server runs."""
        return self._join(self.web_dir, *VS_CODIUM_SERVER_PARTS)

    def run_dir(self, account: str) -> str:
        """One account's run directory, which holds its socket."""
        return self._join(self.machine.module_dir, VS_CODIUM_RUN_DIR_NAME, account)

    def socket_path(self, account: str) -> str:
        """The socket one account's server listens on, Linux and macOS."""
        return self._join(self.run_dir(account), VS_CODIUM_SOCKET_NAME)

    def parse(self, config: dict) -> VsCodiumConfig:
        """The configuration parsed and checked, every socket path bindable.

        Args:
            config: The module's desired configuration.

        Returns:
            The configuration, with no instance while the recipe leaves the
            web server out.

        Raises:
            ModuleApplyError: ``account_invalid``, ``account_duplicate``,
                ``secret_missing`` or ``credential_missing``, naming the
                first problem found; ``account_invalid`` as well for an
                account whose socket path is too long.
        """
        parsed = VsCodiumConfig.from_dict(config)
        parsed.validate(os_name=self._os_name)
        limit = VS_CODIUM_SOCKET_PATH_MAX.get(self._os_name, 0)
        for instance in parsed.instances:
            path = self.socket_path(instance.account)
            if limit and len(os.fsencode(path)) > limit:
                raise ModuleApplyError("account_invalid", {"account": instance.account})
        if not self._is_web_chosen():
            parsed.instances = []
        return parsed

    def take_recipe(self, recipe: dict) -> None:
        """Keep the components the recipe installs.

        Args:
            recipe: ``{runner, method, params, components?}``.
        """
        held = recipe.get(AGENT_RECIPE_COMPONENTS_KEY)
        self._components = list(held) if isinstance(held, list) else None

    def verify(self) -> bool:
        """Whether the web server's script exists."""
        return os.path.isfile(self.server_path())

    def after_install(self) -> None:
        """Make the desktop program's sandbox helper setuid root on Linux.

        Raises:
            OSError: When the helper's mode cannot be changed.
        """
        if self._os_name == "linux":
            allow_sandbox_helper(self.desktop_dir)

    def service(
        self, instance: VsCodiumInstance, entry: AccountEntry, record: dict
    ) -> AccountService:
        """One account's server, on its socket or, on Windows, its loopback port.

        The socket is a stale file, deleted before each start.

        Args:
            instance: The instance.
            entry: Its account, whose home and shell a Mac's job carries.
            record: Its record, whose ``upstream_port`` the Windows server
                listens on.

        Returns:
            The service.
        """
        token_path = self._join(
            self.token_dir, instance.account + VS_CODIUM_TOKEN_SUFFIX
        )
        command = [self.node_path(), self.server_path()]
        directories: tuple = ()
        stale_files: tuple = ()
        listen_port = 0
        if self._os_name == "windows":
            listen_port = int(record.get(VS_CODIUM_UPSTREAM_PORT_FIELD) or 0)
            command += [
                "--host",
                VS_CODIUM_LOOPBACK_ADDRESS,
                "--port",
                str(listen_port),
            ]
        else:
            command += ["--socket-path", self.socket_path(instance.account)]
            directories = (self.run_dir(instance.account),)
            stale_files = (self.socket_path(instance.account),)
        command += ["--connection-token-file", token_path]
        environment = {}
        if self._os_name == "darwin":
            environment = {
                "HOME": entry.home,
                "USER": instance.account,
                "LOGNAME": instance.account,
                "SHELL": entry.shell or VS_CODIUM_DARWIN_SHELL,
                "PATH": VS_CODIUM_DARWIN_PATH,
            }
        return AccountService(
            name=self.name,
            title=self.title,
            account=instance.account,
            command=tuple(command),
            environment=environment,
            working_directory="~",
            password=instance.password,
            listen_port=listen_port,
            files=((token_path, connection_token(instance.secret)),),
            directories=directories,
            stale_files=stale_files,
        )

    def admit(self, request, record: dict) -> ForwardDecision:
        """The forwarder's rule: the cookie passes, else a token trades for the login cookie and the server's token cookie.

        A request with a good cookie passes whole, its ``tkn`` with it:
        the page asks for its own resources with ``?tkn=`` holding the
        server's connection token, which is no forwarder token.

        Args:
            request: The request.
            record: The instance's record.

        Returns:
            The relay for a good cookie, a redirect setting both cookies
            for a token that verifies, 401 otherwise.
        """
        secret = str(record.get("secret", "") or "")
        key = cookie_key(secret)
        name = cookie_name(record)
        now = self._clock()
        if any(
            is_login_valid(value, key, now) for value in request.cookie_values(name)
        ):
            return RELAY
        if request.token:
            if not request.take_token():
                return refused()
            expiry = int(self._clock()) + VS_CODIUM_LOGIN_LIFETIME_S
            cookie = (
                f"{name}={mint_login(key, expiry)}; Path=/; "
                f"HttpOnly; SameSite=Lax; Max-Age={VS_CODIUM_LOGIN_LIFETIME_S}"
            )
            server_cookie = (
                f"{VS_CODIUM_TOKEN_COOKIE}={connection_token(secret)}; Path=/; "
                f"SameSite=Lax; Max-Age={VS_CODIUM_LOGIN_LIFETIME_S}"
            )
            return answered(
                302,
                headers=(
                    ("Location", address_without_token(request.path, request.query)),
                    ("Set-Cookie", cookie),
                    ("Set-Cookie", server_cookie),
                    ("Cache-Control", "no-store"),
                    ("Referrer-Policy", "no-referrer"),
                ),
            )
        return refused()

    def connect(self, record: dict) -> socket.socket:
        """A connection to the instance's server.

        Args:
            record: The instance's record.

        Returns:
            The connected socket.

        Raises:
            OSError: When the server does not answer.
        """
        if self._os_name == "windows":
            return socket.create_connection(
                (
                    VS_CODIUM_LOOPBACK_ADDRESS,
                    int(record.get(VS_CODIUM_UPSTREAM_PORT_FIELD, 0) or 0),
                ),
                timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
            )
        upstream = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        upstream.settimeout(AGENT_FORWARD_UPSTREAM_TIMEOUT_S)
        try:
            upstream.connect(self.socket_path(str(record.get("account", ""))))
        except OSError:
            upstream.close()
            raise
        return upstream

    def module_details(self, records: "list | tuple" = ()) -> dict:
        """The version installed.

        Args:
            records: Every instance's record, unread here.

        Returns:
            ``{"version"}``: the one the web server's ``package.json``
            names, else the desktop program's; empty while neither names
            one.
        """
        found = _package_version(self._join(self.web_dir, VS_CODIUM_PACKAGE_JSON))
        parts = VS_CODIUM_DESKTOP_PACKAGE_PARTS.get(self._os_name)
        if not found and parts:
            found = _package_version(self._join(self.desktop_dir, *parts))
        return {"version": found}

    @property
    def _os_name(self) -> str:
        return self._platform.os_name

    def _join(self, *parts: str) -> str:
        return (ntpath.join if self._os_name == "windows" else os.path.join)(*parts)

    def _is_web_chosen(self) -> bool:
        return self._components is None or VS_CODIUM_WEB_COMPONENT in self._components


def _package_version(path: str) -> str:
    """The version a ``package.json`` names, empty when there is none."""
    try:
        with open(path, encoding="utf-8") as stream:
            return str(json.load(stream).get("version", "") or "")
    except (OSError, ValueError, AttributeError):
        return ""
