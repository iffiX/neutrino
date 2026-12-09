"""What Kimi Code adds to the shared runner: ``kimi web`` per account, its token, and ``kimi`` on each account's PATH.

The module's copy is Moonshot AI's release archive for the machine's
platform, the one program ``kimi`` unpacked into ``package`` in the
module's directory. The launcher ``bin/kimi`` sets
``KIMI_CODE_NO_AUTO_UPDATE=1``, and each enabled account's ``PATH`` names
its folder first, as a command line program's does. Each instance runs
``kimi web`` as its account, from an environment written from scratch, on a
loopback port the agent picks, with its output discarded. Before each start
the agent writes the instance token, derived from the instance's secret,
into the account's ``~/.kimi-code/server.token`` as the account, the token
Kimi Code's server checks every call against. The forwarder trades the
hub's token for its own login cookie and a redirect whose fragment hands
Kimi Code's page the instance token, and passes on a request carrying that
token as its Bearer header or as the subprotocol of Kimi Code's WebSocket,
or carrying a good cookie.

Not pure: writes the token file as the account, reads Kimi Code's log as
the account and talks to Kimi Code.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import hmac
import ntpath
import os
import socket
import subprocess
import time
import urllib.parse

from neutrino_agent.constants import (
    AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
    AGENT_PROGRAM_PACKAGE_DIR_NAME,
    AGENT_PROGRAM_VERIFY_HOME_DIR_NAME,
)
from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.kimi_code.config import (
    KimiCodeConfig,
    KimiCodeInstance,
    cookie_key,
    instance_token,
    subprotocol_of,
)
from neutrino_agent.modules.kimi_code.constants import (
    KIMI_CODE_ACCOUNT_PATH_PARTS,
    KIMI_CODE_BASE_PORT,
    KIMI_CODE_COOKIE_PREFIX,
    KIMI_CODE_ENV_ALLOWED,
    KIMI_CODE_ENV_PORT,
    KIMI_CODE_FLAG_ALLOWED_HOST,
    KIMI_CODE_FLAG_NO_OPEN,
    KIMI_CODE_FLAG_PORT,
    KIMI_CODE_HOME_DIR_NAME,
    KIMI_CODE_HOME_VARIABLE,
    KIMI_CODE_HOME_VARIABLES,
    KIMI_CODE_LAUNCHER_VARIABLES,
    KIMI_CODE_LOG_PARTS,
    KIMI_CODE_LOGIN_LIFETIME_S,
    KIMI_CODE_DETAIL_CHARS,
    KIMI_CODE_NAME,
    KIMI_CODE_PATH_RECORD_NAME,
    KIMI_CODE_PROGRAM,
    KIMI_CODE_RECORD_FIELDS,
    KIMI_CODE_RUNNER,
    KIMI_CODE_SYSTEM_PATH,
    KIMI_CODE_TITLE,
    KIMI_CODE_TOKEN_FILE_NAME,
    KIMI_CODE_TOKEN_FRAGMENT,
    KIMI_CODE_UMASK,
    KIMI_CODE_UPDATE_VARIABLE,
    KIMI_CODE_UPSTREAM_HOST,
    KIMI_CODE_VERSION_ARGUMENT,
    KIMI_CODE_VERSION_TIMEOUT_S,
    KIMI_CODE_WEB_COMMAND,
    KIMI_CODE_WINDOWS_SERVICE_PATH,
)
from neutrino_agent.modules.shared.account_files import AccountFiles
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    AccountService,
)
from neutrino_agent.modules.shared.http_forward import (
    RELAY,
    ForwardDecision,
    answered,
    is_login_valid,
    mint_login,
    refused,
)
from neutrino_agent.modules.shared.instances import InstanceHooks
from neutrino_agent.modules.shared.log_tail import account_file_tail, file_tail
from neutrino_agent.modules.shared.programs import (
    ProgramAccount,
    ProgramWayIn,
    first_version,
    launcher_text,
)

# The header a request carries the instance token in, and its scheme.
AUTHORIZATION_HEADER = "authorization"
BEARER_SCHEME = "bearer"
# The headers a WebSocket upgrade carries its subprotocols in.
UPGRADE_HEADER = "upgrade"
WEBSOCKET_UPGRADE = "websocket"
SUBPROTOCOL_HEADER = "sec-websocket-protocol"


def token_path(home: str, join=os.path.join) -> str:
    """The file Kimi Code's web server reads its token from, in one account's home.

    Args:
        home: The account's home.
        join: How the system joins a path.

    Returns:
        ``<home>/.kimi-code/server.token``.
    """
    return join(home, KIMI_CODE_HOME_DIR_NAME, KIMI_CODE_TOKEN_FILE_NAME)


def has_bearer(request, token: str) -> bool:
    """Whether a request's ``Authorization`` header carries the token as Bearer.

    Args:
        request: The :class:`ForwardRequest`.
        token: The instance token.

    Returns:
        True when one such header equals the token, compared in constant
        time.
    """
    expected = token.encode("utf-8")
    for name, value in request.headers:
        if name.lower() != AUTHORIZATION_HEADER:
            continue
        scheme, _, credential = value.strip().partition(" ")
        if scheme.lower() == BEARER_SCHEME and hmac.compare_digest(
            credential.strip().encode("utf-8"), expected
        ):
            return True
    return False


def has_subprotocol(request, token: str) -> bool:
    """Whether a WebSocket upgrade carries the token's subprotocol.

    Args:
        request: The :class:`ForwardRequest`.
        token: The instance token.

    Returns:
        True for an upgrade to a WebSocket whose ``Sec-WebSocket-Protocol``
        headers name ``kimi-code.bearer.<token>``, compared in constant time.
    """
    if request.header(UPGRADE_HEADER).strip().lower() != WEBSOCKET_UPGRADE:
        return False
    expected = subprotocol_of(token).encode("utf-8")
    for name, value in request.headers:
        if name.lower() != SUBPROTOCOL_HEADER:
            continue
        for protocol in value.split(","):
            if hmac.compare_digest(protocol.strip().encode("utf-8"), expected):
                return True
    return False


def cookie_name(record: dict) -> str:
    """The cookie one instance's forwarder keeps its login in.

    Args:
        record: The instance's record.

    Returns:
        The record's ``cookie_name``, else the module's prefix and the port.
    """
    named = str(record.get("cookie_name", "") or "")
    return named or f"{KIMI_CODE_COOKIE_PREFIX}{int(record.get('port', 0) or 0)}"


def page_address(request, token: str) -> str:
    """Where a browser whose token was traded goes: the same path and query without the token, the instance token in the fragment. Pure.

    Args:
        request: The :class:`ForwardRequest`.
        token: The instance token.

    Returns:
        The path, the query without ``tkn``, and ``#token=<token>``, which
        Kimi Code's page keeps and takes off the address.
    """
    query = [
        (name, value)
        for name, values in request.query.items()
        if name != "tkn"
        for value in values
    ]
    address = request.path or "/"
    if query:
        address += "?" + urllib.parse.urlencode(query)
    return address + "#" + urllib.parse.urlencode({KIMI_CODE_TOKEN_FRAGMENT: token})


class KimiCodeHooks(InstanceHooks):
    """Kimi Code's part of the shared runner."""

    name = KIMI_CODE_NAME
    title = KIMI_CODE_TITLE
    runner = KIMI_CODE_RUNNER
    instance_class = KimiCodeInstance
    record_fields = KIMI_CODE_RECORD_FIELDS
    secret_field = "secret"
    base_port = KIMI_CODE_BASE_PORT
    page_port_field = "upstream_port"

    def __init__(self, *, platform, log=print, clock=time.time):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
            clock: Seconds since the epoch, which the login cookie is judged by.
        """
        super().__init__(platform=platform, log=log)
        self._clock = clock
        self._way_in: "ProgramWayIn | None" = None
        # Each account's login the last apply named, which Windows reads
        # and writes its files under.
        self._passwords: dict = {}
        # The program's version, by the stamp of the file it was read from.
        self._version: tuple = (None, "")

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
            program=KIMI_CODE_PROGRAM,
            machine=machine,
            log=self._log,
            run=machine.run,
            record_name=KIMI_CODE_PATH_RECORD_NAME,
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

    @property
    def package_dir(self) -> str:
        """The module's copy, unpacked."""
        return self._join(self.machine.module_dir, AGENT_PROGRAM_PACKAGE_DIR_NAME)

    @property
    def program_path(self) -> str:
        """``kimi`` in the module's copy, ``kimi.exe`` on Windows."""
        suffix = ".exe" if self._os_name == "windows" else ""
        return self._join(self.package_dir, KIMI_CODE_PROGRAM + suffix)

    def parse(self, config: dict) -> KimiCodeConfig:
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
        parsed = KimiCodeConfig.from_dict(config)
        parsed.validate(os_name=self._os_name)
        return parsed

    def verify(self) -> bool:
        """Whether the module's copy of ``kimi`` is there."""
        return os.path.isfile(self.program_path)

    def verify_environment(self) -> dict:
        """The launcher's variables and the home folder in the module's directory.

        The folder is made root-only while the module's copy is there and
        the folder is missing.

        Returns:
            ``KIMI_CODE_NO_AUTO_UPDATE`` and the home folder's variable.
        """
        folder = self._join(self.machine.module_dir, AGENT_PROGRAM_VERIFY_HOME_DIR_NAME)
        if self.verify():
            with contextlib.suppress(OSError):
                os.makedirs(folder, mode=0o700, exist_ok=True)
        name = KIMI_CODE_HOME_VARIABLES.get(self._os_name, KIMI_CODE_HOME_VARIABLE)
        return {**dict(KIMI_CODE_LAUNCHER_VARIABLES), name: folder}

    def prepare_module(self) -> list:
        """Write the launcher beside the module's copy while the copy is there.

        Returns:
            One note when it changed.

        Raises:
            OSError: When the launcher cannot be written.
            subprocess.SubprocessError: When SELinux's label cannot be set.
        """
        if not self.verify():
            return []
        is_changed = self.way_in.write_launcher(
            launcher_text(
                self.program_path, KIMI_CODE_LAUNCHER_VARIABLES, self._os_name
            ),
            (self.package_dir,),
        )
        return ["wrote the launcher"] if is_changed else []

    def prepare(
        self, parsed: KimiCodeConfig, instance: KimiCodeInstance, entry: AccountEntry
    ) -> list:
        """Put ``kimi`` first on the account's ``PATH``, and write its server token as the account.

        Args:
            parsed: The configuration.
            instance: The instance.
            entry: Its account.

        Returns:
            One note when the token was written.

        Raises:
            ModuleApplyError: The ``PATH``'s ``account_unknown {account}``,
                ``account_no_profile {account}``, ``credential_invalid
                {account}`` or ``apply_failed {detail}``, and
                ``credential_invalid`` when Windows refuses the account's
                login to the token.
            OSError: When the token cannot be written as the account.
        """
        self._passwords[instance.account] = instance.password
        self.way_in.put_first(
            ProgramAccount(account=instance.account, password=instance.password)
        )
        path = token_path(entry.home, self._join)
        token = instance_token(instance.secret).encode("ascii")
        files = self._files(instance.account)
        if files.read(path) == token:
            return []
        files.make_dir(self._dirname(path))
        files.write(path, token, 0o600)
        return [f"wrote the server token of {instance.account}"]

    def record(
        self, parsed: KimiCodeConfig, instance: KimiCodeInstance, held: dict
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
        self, instance: KimiCodeInstance, entry: AccountEntry, record: dict
    ) -> AccountService:
        """``kimi web`` as the account, from an environment written from scratch.

        Args:
            instance: The instance.
            entry: Its account; empty for the template.
            record: Its record, whose loopback port the command names.

        Returns:
            The service: its umask 077, its output discarded, since Kimi
            Code prints its token at each start.
        """
        os_name = self._os_name
        port = int(record.get("upstream_port") or 0)
        program = self.program_path
        allowed = (
            [KIMI_CODE_FLAG_ALLOWED_HOST, instance.local_name]
            if instance.local_name
            else []
        )
        environment = {KIMI_CODE_UPDATE_VARIABLE: "1"}
        if os_name == "windows":
            environment["PATH"] = ";".join(KIMI_CODE_WINDOWS_SERVICE_PATH)
            command = (
                program,
                KIMI_CODE_WEB_COMMAND,
                *self._flags(str(port)),
                *allowed,
            )
        else:
            environment["HOME"] = entry.home
            environment["PATH"] = ":".join(
                [
                    os.path.join(entry.home, *parts)
                    for parts in KIMI_CODE_ACCOUNT_PATH_PARTS
                ]
                + list(KIMI_CODE_SYSTEM_PATH.get(os_name, ()))
            )
            if os_name == "linux":
                environment[KIMI_CODE_ENV_PORT] = str(port)
                environment[KIMI_CODE_ENV_ALLOWED] = " ".join(allowed)
                command = (
                    program,
                    KIMI_CODE_WEB_COMMAND,
                    *self._flags(f"${{{KIMI_CODE_ENV_PORT}}}"),
                    f"${KIMI_CODE_ENV_ALLOWED}",
                )
            else:
                command = (
                    program,
                    KIMI_CODE_WEB_COMMAND,
                    *self._flags(str(port)),
                    *allowed,
                )
        return AccountService(
            name=self.name,
            title=self.title,
            account=instance.account,
            command=command,
            environment=environment,
            working_directory="~",
            umask=KIMI_CODE_UMASK,
            password=instance.password,
            listen_port=port,
            is_output_discarded=True,
        )

    def admit(self, request, record: dict) -> ForwardDecision:
        """The forwarder's rule: a token trades for the login cookie and a redirect that hands the page the instance token; the instance token or the cookie passes.

        Args:
            request: The request.
            record: The instance's record.

        Returns:
            A redirect to the same path for a token that verifies, setting
            the cookie, the instance token in its fragment; the relay for a
            request whose Bearer header is the instance token, whose
            WebSocket upgrade carries its subprotocol, or whose cookie
            verifies; 401 otherwise.
        """
        secret = str(record.get("secret", "") or "")
        token = instance_token(secret)
        key = cookie_key(secret)
        name = cookie_name(record)
        if request.token:
            if not request.take_token():
                return refused()
            expiry = int(self._clock()) + KIMI_CODE_LOGIN_LIFETIME_S
            cookie = (
                f"{name}={mint_login(key, expiry)}; Path=/; "
                f"HttpOnly; SameSite=Lax; Max-Age={KIMI_CODE_LOGIN_LIFETIME_S}"
            )
            return answered(
                302,
                headers=(
                    ("Location", page_address(request, token)),
                    ("Set-Cookie", cookie),
                    ("Cache-Control", "no-store"),
                    ("Referrer-Policy", "no-referrer"),
                ),
            )
        if has_bearer(request, token) or has_subprotocol(request, token):
            return RELAY
        now = self._clock()
        if any(
            is_login_valid(value, key, now) for value in request.cookie_values(name)
        ):
            return RELAY
        return refused()

    def connect(self, record: dict) -> socket.socket:
        """A connection to Kimi Code on loopback.

        Args:
            record: The instance's record.

        Returns:
            The connected socket.

        Raises:
            OSError: When Kimi Code does not answer.
        """
        return socket.create_connection(
            (KIMI_CODE_UPSTREAM_HOST, int(record.get("upstream_port", 0) or 0)),
            timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
        )

    def module_details(self, records: "list | tuple" = ()) -> dict:
        """The version of the module's copy.

        Args:
            records: Every instance's record, unread here.

        Returns:
            ``{"version"}``, the first dotted number ``kimi --version``
            prints, empty while the module has no copy.
        """
        return {"version": self._installed_version()}

    def journal_log(self, record: dict) -> str:
        """Kimi Code's log under the account's ``~/.kimi-code``.

        Args:
            record: The instance's record.

        Returns:
            The file's path, empty when the machine no longer has the
            account.
        """
        account = str(record.get("account", "") or "")
        try:
            entry = self.machine.lookup_account(account)
        except KeyError:
            return ""
        return self._join(entry.home, KIMI_CODE_HOME_DIR_NAME, *KIMI_CODE_LOG_PARTS)

    def read_journal(self, account: str, path: str, lines: int) -> list:
        """The last lines of one log file: Kimi Code's own log read as the account, any other as root.

        Raises:
            OSError: When the file exists and cannot be read.
            ModuleApplyError: When it cannot be read as the account.
        """
        try:
            entry = self.machine.lookup_account(account)
        except KeyError:
            return file_tail(path, lines)
        own = self._join(entry.home, KIMI_CODE_HOME_DIR_NAME, *KIMI_CODE_LOG_PARTS)
        if path != own:
            return file_tail(path, lines)
        return account_file_tail(self._files(account), path, lines)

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
                "apply_failed", {"detail": str(error)[:KIMI_CODE_DETAIL_CHARS]}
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

    def _installed_version(self) -> str:
        """The first dotted number ``kimi --version`` prints, read once per program file.

        A read that fails or prints no version is not kept, and runs again
        at the next call.
        """
        try:
            found = os.stat(self.program_path)
        except OSError:
            return ""
        stamp = (found.st_mtime_ns, found.st_size)
        if self._version[0] == stamp:
            return self._version[1]
        try:
            result = self.machine.run(
                [self.program_path, KIMI_CODE_VERSION_ARGUMENT],
                is_checked=False,
                timeout_s=KIMI_CODE_VERSION_TIMEOUT_S,
                environment=self.verify_environment(),
            )
            printed = first_version(result.stdout if result.is_success else "")
        except (OSError, subprocess.SubprocessError):
            printed = ""
        if printed:
            self._version = (stamp, printed)
        return printed

    def _flags(self, port: str) -> tuple:
        """The flags of ``kimi web`` before the allowed host."""
        return (KIMI_CODE_FLAG_PORT, port, KIMI_CODE_FLAG_NO_OPEN)

    def _files(self, account: str) -> AccountFiles:
        """The account's places, reached as the account."""
        return AccountFiles(
            platform=self._platform,
            account=account,
            password=self._passwords.get(account, ""),
        )

    @property
    def _os_name(self) -> str:
        return self._platform.os_name

    def _join(self, *parts: str) -> str:
        return (ntpath.join if self._os_name == "windows" else os.path.join)(*parts)

    def _dirname(self, path: str) -> str:
        return (ntpath.dirname if self._os_name == "windows" else os.path.dirname)(path)
