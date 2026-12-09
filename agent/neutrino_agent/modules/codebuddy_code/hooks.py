"""What CodeBuddy Code adds to the shared runner: CloudCLI's npm install, ``codebuddy --serve``, its login and the account's ``PATH``.

CodeBuddy Code is installed for each account by CloudCLI's install with the
module's directory, names and codes. Each instance runs ``codebuddy
--serve`` with the module's Node.js from an environment written from
scratch, on a loopback port the agent picks, its own login on with a
password derived from the instance's secret, and its output discarded
since the page prints that password at its start. The forwarder trades a
verified token for the page's cookie, ``gateway_session``, which it asks
the page for with the password, and keeps that cookie under the entry's name
on the browser. The launcher in the module's directory starts each
account's own copy, and each enabled account's ``PATH`` names its folder
first, as a command line program's does.

Not pure: runs npm as the account, writes the account's ``PATH`` and talks
to the page.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import http.client
import os
import socket
import subprocess
import time

from neutrino_agent.constants import AGENT_FORWARD_UPSTREAM_TIMEOUT_S
from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.cloudcli.npm_package import NpmPackageInstall
from neutrino_agent.modules.codebuddy_code.config import (
    CodebuddyCodeConfig,
    CodebuddyCodeInstance,
    page_password,
)
from neutrino_agent.modules.codebuddy_code.constants import (
    CODEBUDDY_CODE_ACCOUNT_PARTS,
    CODEBUDDY_CODE_ALL_ORIGINS,
    CODEBUDDY_CODE_AUTH_PASSWORD,
    CODEBUDDY_CODE_BASE_PORT,
    CODEBUDDY_CODE_DETAIL_CHARS,
    CODEBUDDY_CODE_COOKIE,
    CODEBUDDY_CODE_ENTRY_PARTS,
    CODEBUDDY_CODE_ENV_AUTH,
    CODEBUDDY_CODE_ENV_BIN,
    CODEBUDDY_CODE_ENV_HOST_CHECK,
    CODEBUDDY_CODE_ENV_ORIGINS,
    CODEBUDDY_CODE_ENV_PASSWORD,
    CODEBUDDY_CODE_ENV_PORT,
    CODEBUDDY_CODE_FLAG_HOST,
    CODEBUDDY_CODE_FLAG_PORT,
    CODEBUDDY_CODE_FLAG_SERVE,
    CODEBUDDY_CODE_FORWARDER_FIELDS,
    CODEBUDDY_CODE_INSTALL_TASK_PREFIX,
    CODEBUDDY_CODE_INSTALL_UNIT_PREFIX,
    CODEBUDDY_CODE_LAUNCHER_VARIABLES,
    CODEBUDDY_CODE_STATUS_PATH,
    CODEBUDDY_CODE_NAME,
    CODEBUDDY_CODE_PACKAGE_PARTS,
    CODEBUDDY_CODE_PATH_RECORD_NAME,
    CODEBUDDY_CODE_PROGRAM,
    CODEBUDDY_CODE_RECORD_FIELDS,
    CODEBUDDY_CODE_RUNNER,
    CODEBUDDY_CODE_TITLE,
    CODEBUDDY_CODE_UMASK,
    CODEBUDDY_CODE_UPSTREAM_HOST,
)
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    AccountService,
)
from neutrino_agent.modules.shared.http_forward import (
    RELAY,
    ForwardDecision,
    answered,
    refused,
)
from neutrino_agent.modules.shared.package import unpacked_paths
from neutrino_agent.modules.shared.programs import ProgramAccount, ProgramWayIn

# What a service's PATH holds after Node's directory.
ACCOUNT_PATH_PARTS = (".local/bin", "bin")
SYSTEM_PATH = {
    "linux": ("/usr/local/bin", "/usr/bin", "/bin"),
    "darwin": ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"),
}
WINDOWS_SERVICE_PATH = ("%PATH%",)


def page_login(port: int, password: str) -> tuple:
    """The page's answer to its login status asked with the password.

    Args:
        port: The loopback port the page listens on.
        password: The password of the page's own login.

    Returns:
        ``(status, headers)``, the headers as ``(name, value)`` pairs.

    Raises:
        OSError: When the page does not answer.
    """
    connection = http.client.HTTPConnection(
        CODEBUDDY_CODE_UPSTREAM_HOST,
        int(port),
        timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
    )
    try:
        connection.request(
            "GET",
            CODEBUDDY_CODE_STATUS_PATH,
            headers={
                "Host": f"{CODEBUDDY_CODE_UPSTREAM_HOST}:{int(port)}",
                "Authorization": f"Bearer {password}",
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
        if equals and cookie.strip() == CODEBUDDY_CODE_COOKIE:
            return rest
    return ""


class CodebuddyCodeHooks(NpmPackageInstall):
    """CodeBuddy Code's part of the shared runner, its install CloudCLI's."""

    name = CODEBUDDY_CODE_NAME
    title = CODEBUDDY_CODE_TITLE
    runner = CODEBUDDY_CODE_RUNNER
    instance_class = CodebuddyCodeInstance
    record_fields = CODEBUDDY_CODE_RECORD_FIELDS
    forwarder_fields = CODEBUDDY_CODE_FORWARDER_FIELDS
    secret_field = "secret"
    base_port = CODEBUDDY_CODE_BASE_PORT
    page_port_field = "upstream_port"
    page_cookie = CODEBUDDY_CODE_COOKIE
    account_parts = CODEBUDDY_CODE_ACCOUNT_PARTS
    install_unit_prefix = CODEBUDDY_CODE_INSTALL_UNIT_PREFIX
    install_task_prefix = CODEBUDDY_CODE_INSTALL_TASK_PREFIX
    package_parts = CODEBUDDY_CODE_PACKAGE_PARTS
    entry_parts = CODEBUDDY_CODE_ENTRY_PARTS

    def __init__(
        self,
        *,
        platform,
        log=print,
        run_as=None,
        clock=time.time,
        probe=None,
        sleep=time.sleep,
        login=None,
    ):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
            run_as: As CloudCLI's hooks take it, for npm on a Mac.
            clock: Seconds since the epoch.
            probe: Probes one source, as CloudCLI's hooks take it.
            sleep: Waits between two asks about an install left running.
            login: Called as :func:`page_login`; None asks the page.
        """
        super().__init__(
            platform=platform,
            log=log,
            run_as=run_as,
            clock=clock,
            probe=probe,
            sleep=sleep,
        )
        self._login = login if login is not None else page_login
        self._way_in: "ProgramWayIn | None" = None
        self._recipe: dict = {}

    def bind(self, machine, reapply) -> None:
        """Take the machine and the way back to the runner, and the account's way to the launcher.

        Args:
            machine: The machine, with the module's directories.
            reapply: As :meth:`InstanceHooks.bind` takes it.
        """
        super().bind(machine, reapply)
        self._way_in = ProgramWayIn(
            platform=self._platform,
            name=self.name,
            program=CODEBUDDY_CODE_PROGRAM,
            machine=machine,
            log=self._log,
            run=machine.run,
            record_name=CODEBUDDY_CODE_PATH_RECORD_NAME,
        )

    @property
    def way_in(self) -> ProgramWayIn:
        """The launcher and each enabled account's ``PATH`` to it.

        Raises:
            RuntimeError: Before the runner bound the hooks.
        """
        if self._way_in is None:
            raise RuntimeError(f"{self.name}: hooks not bound to a machine")
        return self._way_in

    def parse(self, config: dict) -> CodebuddyCodeConfig:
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
        parsed = CodebuddyCodeConfig.from_dict(config)
        parsed.validate(os_name=self._os_name)
        return parsed

    def take_recipe(self, recipe: dict) -> None:
        """Take the version and the npm artifact the recipe names, and the recipe for the launcher's labels.

        Args:
            recipe: ``{runner, method, params}``.
        """
        super().take_recipe(recipe)
        self._recipe = dict(recipe)

    def prepare_module(self) -> list:
        """CloudCLI's preparation, then the launcher written while Node.js is there.

        Returns:
            One note when the launcher changed.

        Raises:
            OSError: When the launcher cannot be written.
            subprocess.SubprocessError: When SELinux's label cannot be set.
        """
        notes = super().prepare_module()
        if not self.verify():
            return notes
        is_changed = self.way_in.write_launcher(
            self.launcher_text(CODEBUDDY_CODE_LAUNCHER_VARIABLES),
            tuple(
                unpacked_paths(
                    self._recipe,
                    module_dir=self.machine.module_dir,
                    join=self._join,
                )
            ),
        )
        return notes + (["wrote the launcher"] if is_changed else [])

    def prepare(
        self,
        parsed: CodebuddyCodeConfig,
        instance: CodebuddyCodeInstance,
        entry: AccountEntry,
    ) -> list:
        """Install CodeBuddy Code as CloudCLI's install does, then put the launcher's folder first on the account's ``PATH``.

        Args:
            parsed: The configuration.
            instance: The instance.
            entry: Its account.

        Returns:
            The notes of what changed.

        Raises:
            ModuleApplyError: CloudCLI's install failures under this
                module's codes, and the ``PATH``'s ``credential_invalid
                {account}`` or ``apply_failed {detail}``.
            ModuleInstallPending: While the account's install still runs.
            OSError: As CloudCLI's install raises it.
            subprocess.SubprocessError: When a command does not finish.
        """
        notes = super().prepare(parsed, instance, entry)
        if instance.account in self.installing:
            return notes
        self.way_in.put_first(
            ProgramAccount(account=instance.account, password=instance.password)
        )
        return notes

    def record(
        self,
        parsed: CodebuddyCodeConfig,
        instance: CodebuddyCodeInstance,
        held: dict,
    ) -> dict:
        """One instance's record: its ports, its secret and the version npm installed.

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
            "version": self.installed(instance.account)
            or str(held.get("version") or ""),
        }

    def service(
        self,
        instance: CodebuddyCodeInstance,
        entry: AccountEntry,
        record: dict,
    ) -> AccountService:
        """``codebuddy --serve`` with the module's Node.js, from an environment written from scratch.

        Args:
            instance: The instance.
            entry: Its account; empty for the template.
            record: Its record, whose loopback port the command names.

        Returns:
            The service: its environment root-only with the page's password
            in it, its umask 077, its output discarded.
        """
        os_name = self._os_name
        node = self.node
        node_dir = self._dirname(node)
        port = int(record.get("upstream_port") or 0)
        script = self.entry_of(entry.home) if entry.home else ""
        environment = {
            CODEBUDDY_CODE_ENV_AUTH: CODEBUDDY_CODE_AUTH_PASSWORD,
            CODEBUDDY_CODE_ENV_PASSWORD: (
                page_password(instance.secret) if instance.secret else ""
            ),
            CODEBUDDY_CODE_ENV_HOST_CHECK: "1",
            CODEBUDDY_CODE_ENV_ORIGINS: CODEBUDDY_CODE_ALL_ORIGINS,
            **dict(CODEBUDDY_CODE_LAUNCHER_VARIABLES),
        }
        flags = (
            CODEBUDDY_CODE_FLAG_SERVE,
            CODEBUDDY_CODE_FLAG_HOST,
            CODEBUDDY_CODE_UPSTREAM_HOST,
            CODEBUDDY_CODE_FLAG_PORT,
        )
        if os_name == "windows":
            environment["PATH"] = ";".join(
                ([node_dir] if node_dir else []) + list(WINDOWS_SERVICE_PATH)
            )
            command = (node, script, *flags, str(port))
        else:
            environment["HOME"] = entry.home
            environment["PATH"] = ":".join(
                ([node_dir] if node_dir else [])
                + [os.path.join(entry.home, part) for part in ACCOUNT_PATH_PARTS]
                + list(SYSTEM_PATH.get(os_name, ()))
            )
            command = (node, script, *flags, str(port))
            if os_name == "linux":
                environment[CODEBUDDY_CODE_ENV_BIN] = script
                environment[CODEBUDDY_CODE_ENV_PORT] = str(port)
                command = (
                    node,
                    f"${{{CODEBUDDY_CODE_ENV_BIN}}}",
                    *flags,
                    f"${{{CODEBUDDY_CODE_ENV_PORT}}}",
                )
        return AccountService(
            name=self.name,
            title=self.title,
            account=instance.account,
            command=command,
            environment=environment,
            working_directory="~",
            umask=CODEBUDDY_CODE_UMASK,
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
            (CODEBUDDY_CODE_UPSTREAM_HOST, int(record.get("upstream_port", 0) or 0)),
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
            (CODEBUDDY_CODE_UPSTREAM_HOST, int(record.get("upstream_port", 0) or 0)),
            timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
        )

    def retire(self, record: dict) -> None:
        """Give the account's ``PATH`` back before its instance goes.

        Args:
            record: The instance's record.

        Raises:
            ModuleApplyError: ``credential_missing {account}``,
                ``credential_invalid {account}`` or ``apply_failed
                {detail}`` on Windows; the instance then stays.
        """
        account = str(record.get("account", "") or "")
        try:
            self.way_in.let_go(account)
        except (OSError, subprocess.SubprocessError) as error:
            raise ModuleApplyError(
                "apply_failed", {"detail": str(error)[:CODEBUDDY_CODE_DETAIL_CHARS]}
            ) from None

    def forget_module(self) -> None:
        """Give back the ``PATH`` of every account the record still names, once no instance is left."""
        for line in self.remove_ways_in():
            self._log(line)

    def remove_ways_in(self, passwords: "dict | None" = None) -> list:
        """Give back the ``PATH`` of every account the record names.

        Args:
            passwords: Each account's login the latest state names.

        Returns:
            What was given back or left, one line each.
        """
        return self.way_in.remove_ways_in(passwords or {})

    def _signed_in(self, record: dict) -> str:
        """The page's cookie after a login with the instance's password; empty when the page sets none or does not answer."""
        account = str(record.get("account", "") or "")
        try:
            status, headers = self._login(
                int(record.get("upstream_port", 0) or 0),
                page_password(str(record.get("secret", "") or "")),
            )
        except OSError as error:
            self._log(f"{self.name}: {account}'s page did not answer: {error}")
            return ""
        cookie = page_cookie(headers) if status == 200 else ""
        if not cookie:
            self._log(f"{self.name}: {account}'s page answered {status} with no login")
        return cookie
