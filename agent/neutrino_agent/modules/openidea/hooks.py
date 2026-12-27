"""What OpenIDEA adds to the shared runner: ``openidea-server --web``, its login and the Linux desktop program's place.

The web server and its front end come from the hub's package stream as two
files the hub makes, unpacked under the module's directory. Each instance
runs ``openidea-server --web`` as its account from an environment written
from scratch, on a loopback port the agent picks, with the front end's
folder and a token derived from the instance's secret, and its output
discarded since the server prints that token at its start. The forwarder
trades a verified token for the page's cookie, ``openidea_token``, which it
asks the page for with the token, and keeps that cookie under the entry's
name on the browser. The service's ``PATH`` names the launcher folders of
the command line programs the account is enabled in first, so the coding
agents OpenIDEA starts are the modules' copies. The Linux desktop program,
an AppImage, is kept in the module's directory.

Not pure: talks to the page.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import http.client
import json
import ntpath
import os
import socket
import subprocess

from neutrino_agent.constants import AGENT_FORWARD_UPSTREAM_TIMEOUT_S
from neutrino_agent.modules.openidea.config import (
    OpenideaConfig,
    OpenideaInstance,
    page_token,
)
from neutrino_agent.modules.openidea.constants import (
    OPENIDEA_ACCOUNT_PATH_PARTS,
    OPENIDEA_APPIMAGE_NAME,
    OPENIDEA_AUTH_PATH,
    OPENIDEA_BASE_PORT,
    OPENIDEA_COOKIE,
    OPENIDEA_DARWIN_BUNDLE_PARTS,
    OPENIDEA_ENV_HOST,
    OPENIDEA_ENV_PORT,
    OPENIDEA_ENV_TOKEN,
    OPENIDEA_ENV_WEB_DIR,
    OPENIDEA_FLAG_WEB,
    OPENIDEA_MSI_PROGRAM_PARTS,
    OPENIDEA_NAME,
    OPENIDEA_RECORD_FIELDS,
    OPENIDEA_RUNNER,
    OPENIDEA_SERVER_PARTS,
    OPENIDEA_SYSTEM_PATH,
    OPENIDEA_TITLE,
    OPENIDEA_UMASK,
    OPENIDEA_UPSTREAM_HOST,
    OPENIDEA_VERSION_ARGUMENT,
    OPENIDEA_VERSION_PREFIX,
    OPENIDEA_VERSION_TIMEOUT_S,
    OPENIDEA_WEB_COMPONENT,
    OPENIDEA_WEB_DIR_NAME,
    OPENIDEA_WINDOWS_SERVICE_PATH,
)
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    AccountService,
)
from neutrino_agent.modules.shared.desktop_program import (
    BUNDLE_INFO_PARTS,
    bundle_version,
)
from neutrino_agent.modules.shared.http_forward import (
    RELAY,
    ForwardDecision,
    answered,
    refused,
)
from neutrino_agent.modules.shared.instances import InstanceHooks
from neutrino_agent.platforms.base import launcher_folders


def page_login(port: int, token: str) -> tuple:
    """The page's answer to a login with its token.

    Args:
        port: The loopback port the page listens on.
        token: The page's own token.

    Returns:
        ``(status, headers)``, the headers as ``(name, value)`` pairs.

    Raises:
        OSError: When the page does not answer.
    """
    connection = http.client.HTTPConnection(
        OPENIDEA_UPSTREAM_HOST,
        int(port),
        timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
    )
    try:
        connection.request(
            "POST",
            OPENIDEA_AUTH_PATH,
            body=json.dumps({"token": token}).encode("utf-8"),
            headers={
                "Host": f"{OPENIDEA_UPSTREAM_HOST}:{int(port)}",
                "Content-Type": "application/json",
            },
        )
        response = connection.getresponse()
        response.read()
        return response.status, response.getheaders()
    except http.client.HTTPException as error:
        raise ConnectionError(str(error)) from error
    finally:
        connection.close()


def page_cookie(headers: list) -> str:
    """The value of the page's cookie among an answer's ``Set-Cookie``.

    Args:
        headers: ``(name, value)`` of the page's answer.

    Returns:
        The rest of the header after the cookie's name and ``=``, its
        attributes included; empty when the page set no cookie of its name.
    """
    for name, value in headers:
        if name.lower() != "set-cookie":
            continue
        cookie, equals, rest = value.strip().partition("=")
        if equals and cookie.strip() == OPENIDEA_COOKIE:
            return rest
    return ""


class OpenideaHooks(InstanceHooks):
    """OpenIDEA's part of the shared runner."""

    name = OPENIDEA_NAME
    title = OPENIDEA_TITLE
    runner = OPENIDEA_RUNNER
    instance_class = OpenideaInstance
    record_fields = OPENIDEA_RECORD_FIELDS
    secret_field = "secret"
    base_port = OPENIDEA_BASE_PORT
    page_port_field = "upstream_port"
    page_cookie = OPENIDEA_COOKIE
    msi_program_parts = OPENIDEA_MSI_PROGRAM_PARTS
    instance_component = OPENIDEA_WEB_COMPONENT

    def __init__(self, *, platform, log=print, login=None):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
            login: Called as :func:`page_login`; None asks the page.
        """
        super().__init__(platform=platform, log=log)
        self._login = login if login is not None else page_login
        self._version: tuple = (None, "")

    @property
    def server_path(self) -> str:
        """Where the web server is."""
        return self._join(
            self.machine.module_dir, *OPENIDEA_SERVER_PARTS[self._os_name]
        )

    @property
    def web_dir(self) -> str:
        """Where the front end the web server serves is."""
        return self._join(self.machine.module_dir, OPENIDEA_WEB_DIR_NAME)

    def parse(self, config: dict) -> OpenideaConfig:
        """The configuration parsed and checked for this system.

        Args:
            config: The module's desired configuration.

        Returns:
            The configuration.

        Raises:
            ModuleApplyError: ``account_invalid``, ``account_duplicate`` or
                ``secret_missing``, naming the first problem found, and on
                Windows ``credential_missing``.
        """
        parsed = OpenideaConfig.from_dict(config)
        parsed.validate(os_name=self._os_name)
        return parsed

    def verify(self) -> bool:
        """Whether the web server's file exists."""
        return os.path.isfile(self.server_path)

    def module_details(self, records: "list | tuple" = ()) -> dict:
        """The version installed.

        Args:
            records: Every instance's record, unread here.

        Returns:
            ``{"version"}``, the one ``openidea-server --version`` prints,
            else on macOS the desktop bundle's; empty while neither names
            one.
        """
        found = self._server_version()
        if not found and self._os_name == "darwin":
            found = bundle_version(
                os.path.join(
                    self.machine.module_dir,
                    *OPENIDEA_DARWIN_BUNDLE_PARTS,
                    *BUNDLE_INFO_PARTS,
                )
            )
        return {"version": found}

    def binary_path(self, artifact: dict) -> str:
        """Where the Linux desktop program, an AppImage, is kept.

        Args:
            artifact: The artifact.

        Returns:
            ``OpenIDEA.AppImage`` in the module's directory.
        """
        return self._join(self.machine.module_dir, OPENIDEA_APPIMAGE_NAME)

    def record(
        self, parsed: OpenideaConfig, instance: OpenideaInstance, held: dict
    ) -> dict:
        """One instance's record: its ports and its secret.

        Args:
            parsed: The configuration.
            instance: The instance.
            held: The record held before, with the ports the runner took.

        Returns:
            The record.
        """
        return {
            "account": instance.account,
            "port": int(held.get("port") or 0),
            "upstream_port": int(held.get("upstream_port") or 0),
            "secret": instance.secret,
            "local_name": instance.local_name,
            "cookie_name": instance.cookie_name,
        }

    def service(
        self, instance: OpenideaInstance, entry: AccountEntry, record: dict
    ) -> AccountService:
        """``openidea-server --web`` as the account, from an environment written from scratch.

        Args:
            instance: The instance.
            entry: Its account.
            record: Its record, whose loopback port the environment names.

        Returns:
            The service: its environment root-only with the page's token in
            it, its umask 077, its output discarded.
        """
        os_name = self._os_name
        port = int(record.get("upstream_port") or 0)
        folders = launcher_folders(
            self._platform.agent_var_dir(), os_name, instance.programs
        )
        environment = {
            OPENIDEA_ENV_HOST: OPENIDEA_UPSTREAM_HOST,
            OPENIDEA_ENV_PORT: str(port),
            OPENIDEA_ENV_WEB_DIR: self.web_dir,
            OPENIDEA_ENV_TOKEN: page_token(instance.secret) if instance.secret else "",
        }
        if os_name == "windows":
            environment["PATH"] = ";".join(
                folders + list(OPENIDEA_WINDOWS_SERVICE_PATH)
            )
        else:
            environment["HOME"] = entry.home
            environment["PATH"] = ":".join(
                folders
                + [
                    os.path.join(entry.home, *parts)
                    for parts in OPENIDEA_ACCOUNT_PATH_PARTS
                ]
                + list(OPENIDEA_SYSTEM_PATH.get(os_name, ()))
            )
        return AccountService(
            name=self.name,
            title=self.title,
            account=instance.account,
            command=(self.server_path, OPENIDEA_FLAG_WEB),
            environment=environment,
            working_directory="~",
            umask=OPENIDEA_UMASK,
            password=instance.password,
            listen_port=port,
            is_environment_secret=True,
            is_output_discarded=True,
        )

    def on_first_start(self, record: dict) -> str:
        """Nothing to set up: the page is ready once it answers.

        Args:
            record: The instance's record.

        Returns:
            Empty once the page answers on its port.

        Raises:
            OSError: While the page does not answer.
        """
        with socket.create_connection(
            (OPENIDEA_UPSTREAM_HOST, int(record.get("upstream_port", 0) or 0)),
            timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
        ):
            pass
        return ""

    def admit(self, request, record: dict) -> ForwardDecision:
        """The forwarder's rule: a token trades for the page's cookie, the cookie passes.

        Args:
            request: The request.
            record: The instance's record.

        Returns:
            401 for a token that does not verify and for a request with
            neither a token nor the cookie the browser keeps the login
            under; a redirect to the same path setting the page's cookie
            under that name for a token that verifies, 502 when the page
            sets no cookie or does not answer; the relay for a request with
            the cookie.
        """
        name = str(record.get("cookie_name", "") or "")
        if request.token:
            if not record.get("secret") or not request.take_token():
                return refused()
            cookie = self._signed_in(record)
            if not cookie or not name:
                return answered(502)
            return answered(
                302,
                headers=(
                    ("Location", request.path or "/"),
                    ("Set-Cookie", f"{name}={cookie}"),
                    ("Cache-Control", "no-store"),
                    ("Referrer-Policy", "no-referrer"),
                ),
            )
        if name and request.cookie_values(name):
            return RELAY
        return refused()

    def connect(self, record: dict) -> socket.socket:
        """A connection to the page on loopback.

        Args:
            record: The instance's record.

        Returns:
            The connected socket.

        Raises:
            OSError: When the page does not answer.
        """
        return socket.create_connection(
            (OPENIDEA_UPSTREAM_HOST, int(record.get("upstream_port", 0) or 0)),
            timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
        )

    @property
    def _os_name(self) -> str:
        return self._platform.os_name

    def _server_version(self) -> str:
        """The version the web server prints, read once per server file.

        A read that fails or names no version is not kept, and runs again at
        the next call.
        """
        server = self.server_path
        try:
            found = os.stat(server)
        except OSError:
            return ""
        stamp = (found.st_mtime_ns, found.st_size)
        if self._version[0] == stamp:
            return self._version[1]
        try:
            result = self.machine.run(
                [server, OPENIDEA_VERSION_ARGUMENT],
                is_checked=False,
                timeout_s=OPENIDEA_VERSION_TIMEOUT_S,
            )
            words = result.stdout.split() if result.is_success else []
        except (OSError, subprocess.SubprocessError):
            words = []
        if len(words) < 2 or words[0] != OPENIDEA_VERSION_PREFIX:
            return ""
        self._version = (stamp, words[1])
        return words[1]

    def _join(self, *parts: str) -> str:
        return (ntpath.join if self._os_name == "windows" else os.path.join)(*parts)

    def _signed_in(self, record: dict) -> str:
        """The page's cookie after a login with the instance's token; empty when the page sets none or does not answer."""
        account = str(record.get("account", "") or "")
        try:
            status, headers = self._login(
                int(record.get("upstream_port", 0) or 0),
                page_token(str(record.get("secret", "") or "")),
            )
        except OSError as error:
            self._log(f"{self.name}: {account}'s page did not answer: {error}")
            return ""
        cookie = page_cookie(headers) if 200 <= status < 300 else ""
        if not cookie:
            self._log(f"{self.name}: {account}'s page answered {status} with no login")
        return cookie
