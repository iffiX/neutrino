"""What DeepSeek Harness adds to the shared runner: CloudCLI's npm install, ``dsh web``, the launch token and the gateway.

DSH is installed for each account exactly as CloudCLI is, by CloudCLI's own
hooks with DSH's directory, names and codes, and with no native module to
check. Each instance runs ``dsh web`` with the module's Node.js from an
environment written from scratch, on a loopback port the agent picks; on
Windows it runs in its account's desktop session, so its computer use
reaches the account's screen, while the account is signed in there. DSH
makes a launch token at each start and prints it once; the forwarder reads
it from the unit's journal on Linux and from the instance's log file on
macOS and Windows, trades a verified token for DSH's own cookie under the
browser's ``Host``, and keeps that cookie under the entry's name on the
browser. While the account's AI switch is on, the agent writes the
gateway's key into ``~/.dsh/.env`` and the ``neutrino`` provider into each
profile's patch, as the account, the patches with DSH's own YAML library,
each model keeping the keys the person gave it; it takes both out again when
the switch turns off, the account is disabled and at the uninstall, and
keeps what it made and the person's model keys in a root-only record. The
service's ``PATH`` names the module's pnpm launcher, and on Windows the
Visual C++ runtime's DLLs.

Not pure: writes files as the account, runs npm and Node.js as the account,
reads the journal and talks to DSH.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import base64
import functools
import hashlib
import http.client
import json
import os
import re
import socket
import subprocess
import time
import urllib.parse

from neutrino_agent.constants import (
    AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
    AGENT_STEP_ARTIFACT,
    AGENT_STEP_NPM,
)
from neutrino_agent.exceptions import ModuleApplyError, PlatformUnsupportedError
from neutrino_agent.modules.cloudcli.constants import CLOUDCLI_NPM_LOCK_NAME
from neutrino_agent.modules.cloudcli.hooks import CloudcliHooks, npm_dir
from neutrino_agent.modules.dsh.config import (
    DshConfig,
    DshInstance,
    gateway_digest,
    pnpm_launcher_text,
    provider,
    with_key_line,
)
from neutrino_agent.modules.dsh.constants import (
    DSH_ACCOUNT_PARTS,
    DSH_BASE_PORT,
    DSH_BIN_PARTS,
    DSH_CONNECT_PATH,
    DSH_COOKIE_PREFIX,
    DSH_COOKIE_SAME_SITE,
    DSH_SIGN_IN_PAGE,
    DSH_DOCUMENTS_DIR_NAME,
    DSH_DOCUMENTS_VARIABLE,
    DSH_ENV_BIN,
    DSH_ENV_FILE_NAME,
    DSH_ENV_PORT,
    DSH_ENV_TRUSTED,
    DSH_EXCHANGE_TIMEOUT_S,
    DSH_FAILURE_DETAIL_CHARS,
    DSH_FLAG_HOST,
    DSH_FLAG_NO_OPEN,
    DSH_FLAG_PORT,
    DSH_FLAG_TRUSTED_HOST,
    DSH_FORWARDER_FIELDS,
    DSH_GATEWAY_FAILED,
    DSH_HOME_DIR_NAME,
    DSH_INSTALL_TASK_PREFIX,
    DSH_INSTALL_UNIT_PREFIX,
    DSH_JOURNAL_TIMEOUT_S,
    DSH_KEY_VARIABLE,
    DSH_LAUNCH_LINE_PREFIX,
    DSH_LAUNCH_LOG_TAIL_BYTES,
    DSH_LAUNCH_TOKEN_PARAMETER,
    DSH_LAUNCHER_DIR_NAME,
    DSH_MODEL_KEYS,
    DSH_NAME,
    DSH_PACKAGE_PARTS,
    DSH_PATCH_FILE_NAME,
    DSH_PATCH_SCRIPT,
    DSH_PATCH_SCRIPT_NAME,
    DSH_PATCH_TIMEOUT_S,
    DSH_PNPM_DIR_NAME,
    DSH_PNPM_LAUNCHER_NAME,
    DSH_PNPM_LAUNCHER_NAME_WINDOWS,
    DSH_PNPM_SCRIPT_PARTS,
    DSH_PROFILE_WEB,
    DSH_PROFILES,
    DSH_PROFILES_DIR_NAME,
    DSH_RECORD_FIELDS,
    DSH_RECORDS_DIR_NAME,
    DSH_RUNNER,
    DSH_TITLE,
    DSH_UMASK,
    DSH_UPSTREAM_HOST,
    DSH_VC_RUNTIME_DIR_NAME,
)
from neutrino_agent.modules.shared import account_service
from neutrino_agent.modules.shared.account_files import AccountFiles
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    AccountService,
    write_if_changed,
)
from neutrino_agent.modules.shared.http_forward import (
    RELAY,
    ForwardDecision,
    answered,
    refused,
)
from neutrino_agent.modules.shared.package import is_archive_kind, received_artifacts
from neutrino_agent.modules.shared.record_store import InstanceRecordStore
from neutrino_agent.modules.shared.subprocess_run import bounded_detail
from neutrino_agent.modules.shared.windows_acl import leave_to_system

# The fields one account's gateway record holds: what was last written, the
# files, entries and folders the agent made, on Windows the login the
# take-out runs with, and the person's model keys a take-out took out of each
# file, which the next write puts back.
GATEWAY_RECORD_FIELDS = (
    "account",
    "password",
    "written",
    "is_env_made",
    "made_files",
    "entries_made",
    "made_dirs",
    "model_fields",
)
# What a service's PATH holds after Node's directory.
ACCOUNT_PATH_PARTS = (".local/bin", "bin")
SYSTEM_PATH = {
    "linux": ("/usr/local/bin", "/usr/bin", "/bin"),
    "darwin": ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"),
}
WINDOWS_SERVICE_PATH = ("%PATH%",)
# The statuses DSH answers a token it takes with.
EXCHANGE_STATUSES = (302, 303)


def page_cookie_name(host: str) -> str:
    """DSH's own name for its login cookie under one ``Host``.

    Args:
        host: The request's ``Host``, its port included.

    Returns:
        ``dsh-auth-`` and the unpadded base64url of the SHA-256 of the host
        in lower case.
    """
    digest = hashlib.sha256(host.strip().lower().encode("utf-8")).digest()
    return DSH_COOKIE_PREFIX + base64.urlsafe_b64encode(digest).decode().rstrip("=")


def launch_token(text: str) -> str:
    """The launch token of the last line DSH printed its address on.

    Args:
        text: DSH's output, oldest line first.

    Returns:
        The ``token`` of the last line holding ``dsh web:`` and one; empty
        when no line does.
    """
    for line in reversed(text.splitlines()):
        index = line.find(DSH_LAUNCH_LINE_PREFIX)
        if index < 0:
            continue
        words = line[index + len(DSH_LAUNCH_LINE_PREFIX) :].split()
        if not words:
            continue
        query = urllib.parse.urlsplit(words[0]).query
        tokens = urllib.parse.parse_qs(query).get(DSH_LAUNCH_TOKEN_PARAMETER)
        if tokens and tokens[0]:
            return tokens[0]
    return ""


def launch_exchange(port: int, host: str, token: str) -> tuple:
    """DSH's answer to its launch token, asked under the browser's ``Host`` with no cookie or ``Origin``.

    Args:
        port: The loopback port DSH listens on.
        host: The browser's ``Host``.
        token: The launch token.

    Returns:
        ``(status, headers)``, the headers as ``(name, value)`` pairs.

    Raises:
        OSError: When DSH does not answer.
    """
    connection = http.client.HTTPConnection(
        DSH_UPSTREAM_HOST, int(port), timeout=DSH_EXCHANGE_TIMEOUT_S
    )
    try:
        connection.request(
            "GET",
            "/?" + urllib.parse.urlencode({DSH_LAUNCH_TOKEN_PARAMETER: token}),
            headers={"Host": host},
        )
        response = connection.getresponse()
        response.read()
        return response.status, response.getheaders()
    except http.client.HTTPException as error:
        raise ConnectionError(str(error)) from error
    finally:
        connection.close()


def exchanged_cookie(headers: list, host: str) -> str:
    """The value of DSH's cookie for this ``Host`` among an answer's ``Set-Cookie``.

    Args:
        headers: ``(name, value)`` of DSH's answer.
        host: The browser's ``Host``.

    Returns:
        The rest of the header after the cookie's name and ``=``, its
        attributes included; empty when DSH set no cookie under its name for
        the host.
    """
    wanted = page_cookie_name(host)
    for name, value in headers:
        if name.lower() != "set-cookie":
            continue
        cookie, equals, rest = value.strip().partition("=")
        if equals and cookie.strip() == wanted:
            return rest
    return ""


def lax_cookie(cookie: str) -> str:
    """A cookie's value and attributes with its ``SameSite`` attribute ``Lax``.

    Args:
        cookie: The value and the attributes, as :func:`exchanged_cookie`
            gives them.

    Returns:
        The same text with every ``SameSite`` attribute taken out and
        ``SameSite=Lax`` after the others.
    """
    parts = [part.strip() for part in cookie.split(";")]
    kept = [parts[0]] + [
        part
        for part in parts[1:]
        if part and part.split("=", 1)[0].strip().lower() != "samesite"
    ]
    return "; ".join(kept + [DSH_COOKIE_SAME_SITE])


def sign_in_page(path: str) -> bytes:
    """The page that goes on to a path from the page itself.

    Args:
        path: The path the browser asked for, without the token.

    Returns:
        The page's bytes, the path a JSON string in which ``<`` is escaped.
    """
    target = json.dumps(path).replace("<", "\\u003c")
    return (DSH_SIGN_IN_PAGE % target).encode("utf-8")


def installed_version(prefix: str, read) -> str:
    """The DSH version an npm prefix holds.

    Args:
        prefix: The npm prefix.
        read: Reads a file's bytes as the account whose home holds the
            prefix, None when it is not there.

    Returns:
        The version its ``package.json`` names, empty when there is none.
    """
    path = os.path.join(prefix, *DSH_PACKAGE_PARTS, "package.json")
    try:
        held = read(path)
    except (OSError, ModuleApplyError):
        return ""
    if held is None:
        return ""
    try:
        return str(json.loads(held.decode("utf-8")).get("version", "") or "")
    except (ValueError, AttributeError):
        return ""


def version_key(version: str) -> tuple:
    """A version's place in semantic versioning's order: a release candidate below the release it leads to.

    Args:
        version: Such as ``0.2.2`` or ``0.2.2-rc.5``.

    Returns:
        The dotted numbers, then 1 for a release and 0 for a pre-release,
        then the pre-release's numbers.
    """
    base, _, pre = version.strip().partition("-")
    numbers = tuple(int(part) for part in re.findall(r"\d+", base))
    if not pre:
        return numbers, 1, ()
    return numbers, 0, tuple(int(part) for part in re.findall(r"\d+", pre))


def _with_model_fields(held, found: dict) -> dict:
    """The person's model keys a record keeps, with what a take-out reported over them.

    Args:
        held: The record's ``model_fields``, by file and model.
        found: What the patch script reported per file.

    Returns:
        By file, each model's keys; a file the script reported keys of takes
        them in place of the held ones.
    """
    fields = dict(held) if isinstance(held, dict) else {}
    for path, result in found.items():
        reported = result.get("model_fields") if isinstance(result, dict) else None
        if isinstance(reported, dict) and reported:
            fields[path] = reported
    return fields


def _normal_path(path: str) -> str:
    """A path decoded, lower case, slashes collapsed, none at its end."""
    decoded = urllib.parse.unquote(path).lower()
    while "//" in decoded:
        decoded = decoded.replace("//", "/")
    return decoded.rstrip("/") or "/"


class DshHooks(CloudcliHooks):
    """DeepSeek Harness's part of the shared runner, its install CloudCLI's."""

    name = DSH_NAME
    title = DSH_TITLE
    runner = DSH_RUNNER
    instance_class = DshInstance
    record_fields = DSH_RECORD_FIELDS
    forwarder_fields = DSH_FORWARDER_FIELDS
    secret_field = "secret"
    base_port = DSH_BASE_PORT
    page_port_field = "upstream_port"
    page_cookie = ""
    page_cookie_prefix = DSH_COOKIE_PREFIX
    prepare_step = AGENT_STEP_NPM
    is_in_desktop_session = True
    account_parts = DSH_ACCOUNT_PARTS
    install_unit_prefix = DSH_INSTALL_UNIT_PREFIX
    install_task_prefix = DSH_INSTALL_TASK_PREFIX
    native_modules = ()
    native_check = ""

    def __init__(
        self,
        *,
        platform,
        log=print,
        run_as=None,
        clock=time.time,
        probe=None,
        sleep=time.sleep,
        exchange=None,
        read_launch=None,
        files_for=None,
    ):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
            run_as: As CloudCLI's hooks take it, for npm on a Mac.
            clock: Seconds since the epoch.
            probe: Probes one source, as CloudCLI's hooks take it.
            sleep: Waits between two asks about an install left running.
            exchange: Called as :func:`launch_exchange`; None asks DSH.
            read_launch: Called with the account; returns DSH's output of the
                current start. None reads the unit's journal or the log file.
            files_for: Called with ``(account, password)``; returns the
                account's :class:`AccountFiles`. None makes them.
        """
        super().__init__(
            platform=platform,
            log=log,
            run_as=run_as,
            clock=clock,
            probe=probe,
            sleep=sleep,
        )
        self._exchange = exchange if exchange is not None else launch_exchange
        self._read_launch = read_launch
        self._files_for = files_for
        self._gateway_records = None

    def parse(self, config: dict) -> DshConfig:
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
        parsed = DshConfig.from_dict(config)
        parsed.validate(os_name=self._os_name)
        return parsed

    def prepare_module(self) -> list:
        """CloudCLI's preparation, then the patch script written beside Node.js and pnpm's launcher in ``bin``.

        Returns:
            Nothing changed.

        Raises:
            OSError: When the script or the launcher cannot be written.
        """
        notes = super().prepare_module()
        module_dir = self.machine.module_dir
        if os.path.isdir(module_dir):
            write_if_changed(self._script_path(), DSH_PATCH_SCRIPT, 0o644)
        if os.path.isdir(module_dir) and self.node:
            os.makedirs(self._launcher_dir(), mode=0o755, exist_ok=True)
            script = self._join(module_dir, DSH_PNPM_DIR_NAME, *DSH_PNPM_SCRIPT_PARTS)
            write_if_changed(
                self._pnpm_launcher_path(),
                pnpm_launcher_text(self.node, script, self._os_name),
                0o755,
            )
        return notes

    def is_install_owed(self, recipe: dict) -> bool:
        """Whether the module is installed and an archive its recipe names is not in its directory.

        Args:
            recipe: The module's recipe.

        Returns:
            True while Node.js is there and an archive's directory is not.
        """
        return self.verify() and bool(self._archives_away(recipe))

    def install_steps(self, recipe: dict, steps: list) -> list:
        """The install's steps; on a module already installed, the ``artifact`` steps of the archives not in its directory alone.

        Args:
            recipe: The module's recipe.
            steps: The steps the install method plans.

        Returns:
            The steps.
        """
        if not self.verify():
            return steps
        away = self._archives_away(recipe)
        return [
            step
            for step in steps
            if step.name != AGENT_STEP_ARTIFACT or step.params.get("name") in away
        ]

    def prepare(
        self, parsed: DshConfig, instance: DshInstance, entry: AccountEntry
    ) -> list:
        """Install DSH as CloudCLI's install does, then write or take out the gateway in the account's files.

        Args:
            parsed: The configuration.
            instance: The instance.
            entry: Its account.

        Returns:
            The notes of what changed.

        Raises:
            ModuleApplyError: CloudCLI's install failures under DSH's codes,
                and ``dsh_gateway_failed {account, detail}``.
            ModuleInstallPending: While the account's install still runs.
            OSError: As CloudCLI's install raises it.
            subprocess.SubprocessError: When a command does not finish.
        """
        notes = super().prepare(parsed, instance, entry)
        if instance.account in self.installing:
            return notes
        return notes + self._settle_gateway(parsed, instance, entry)

    def configure_account(
        self, parsed: DshConfig, instance: DshInstance, entry: AccountEntry
    ) -> list:
        """Write or take out the gateway in the account's files while DSH is installed for it, whether or not its instance runs.

        Args:
            parsed: The configuration.
            instance: The instance.
            entry: Its account.

        Returns:
            The notes of what changed; none while the account's install
            runs or its prefix holds no whole install of the recipe's
            version.

        Raises:
            ModuleApplyError: ``dsh_gateway_failed {account, detail}``.
        """
        if instance.account in self.installing:
            return []
        prefix = npm_dir(
            entry.home, self._os_name, self._join, parts=self.account_parts
        )
        if not self._is_whole(prefix, instance):
            return []
        return self._settle_gateway(parsed, instance, entry)

    def record(self, parsed: DshConfig, instance: DshInstance, held: dict) -> dict:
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
            "version": self._installed.get(instance.account)
            or str(held.get("version") or ""),
        }

    def module_details(self, records: "list | tuple" = ()) -> dict:
        """The version npm installed, the oldest among the instances' records.

        Args:
            records: Every instance's record, as held.

        Returns:
            ``{"version"}``, a release candidate among them; empty while no
            record names one.
        """
        versions = [
            str(record.get("version") or "")
            for record in records
            if str(record.get("version") or "")
        ]
        return {"version": min(versions, key=version_key) if versions else ""}

    def service(
        self, instance: DshInstance, entry: AccountEntry, record: dict
    ) -> AccountService:
        """``dsh web`` with the module's Node.js, from an environment written from scratch.

        Args:
            instance: The instance.
            entry: Its account; empty for the template.
            record: Its record, whose loopback port the command names.

        Returns:
            The service: its environment root-only, the gateway's key in it
            while the account's switch is on, its umask 077.
        """
        os_name = self._os_name
        join = self._join
        node = self.node
        node_dir = self._dirname(node)
        port = int(record.get("upstream_port") or 0)
        launcher = (
            join(
                npm_dir(entry.home, os_name, join, parts=self.account_parts),
                *DSH_PACKAGE_PARTS,
                *DSH_BIN_PARTS,
            )
            if entry.home
            else ""
        )
        trusted = (
            [DSH_FLAG_TRUSTED_HOST, instance.local_name] if instance.local_name else []
        )
        environment = {}
        if instance.gateway_key:
            environment[DSH_KEY_VARIABLE] = instance.gateway_key
        launchers = self._launcher_dir()
        if os_name == "windows":
            environment["PATH"] = ";".join(
                ([node_dir] if node_dir else [])
                + [launchers, join(self.machine.module_dir, DSH_VC_RUNTIME_DIR_NAME)]
                + list(WINDOWS_SERVICE_PATH)
            )
            command = (
                node,
                launcher,
                DSH_PROFILE_WEB,
                *self._flags(str(port)),
                *trusted,
            )
        else:
            environment["HOME"] = entry.home
            environment["PATH"] = ":".join(
                ([node_dir] if node_dir else [])
                + [launchers]
                + [os.path.join(entry.home, part) for part in ACCOUNT_PATH_PARTS]
                + list(SYSTEM_PATH.get(os_name, ()))
            )
            if os_name == "linux":
                environment[DSH_DOCUMENTS_VARIABLE] = os.path.join(
                    entry.home, DSH_DOCUMENTS_DIR_NAME
                )
                environment[DSH_ENV_BIN] = launcher
                environment[DSH_ENV_PORT] = str(port)
                environment[DSH_ENV_TRUSTED] = " ".join(trusted)
                command = (
                    node,
                    f"${{{DSH_ENV_BIN}}}",
                    DSH_PROFILE_WEB,
                    *self._flags(f"${{{DSH_ENV_PORT}}}"),
                    f"${DSH_ENV_TRUSTED}",
                )
            else:
                command = (
                    node,
                    launcher,
                    DSH_PROFILE_WEB,
                    *self._flags(str(port)),
                    *trusted,
                )
        return AccountService(
            name=self.name,
            title=self.title,
            account=instance.account,
            command=command,
            environment=environment,
            working_directory="~",
            umask=DSH_UMASK,
            password=instance.password,
            listen_port=port,
            is_environment_secret=True,
        )

    def on_first_start(self, record: dict) -> str:
        """Nothing to set up: DSH is ready once it answers.

        Args:
            record: The instance's record.

        Returns:
            Empty once DSH answers on its port.

        Raises:
            OSError: While DSH does not answer.
        """
        with socket.create_connection(
            (DSH_UPSTREAM_HOST, int(record.get("upstream_port", 0) or 0)),
            timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
        ):
            pass
        return ""

    def admit(self, request, record: dict) -> ForwardDecision:
        """The forwarder's rule: DSH's own token routes are blocked, a token trades for DSH's cookie, the cookie passes.

        Args:
            request: The request.
            record: The instance's record.

        Returns:
            401 for a ``token`` query on any path and for ``/connect``, for
            a token that does not verify and for a request with neither a
            token nor the cookie the browser keeps the login under; a
            page that goes to the same path setting DSH's cookie under that
            name, ``SameSite=Lax``, for a token that verifies, 502 when DSH sets no
            cookie of its name for the browser's ``Host``; the relay for a
            request with the cookie.
        """
        if (
            DSH_LAUNCH_TOKEN_PARAMETER in request.query
            or _normal_path(request.path) == DSH_CONNECT_PATH
        ):
            return refused()
        name = str(record.get("cookie_name", "") or "")
        if request.token:
            if not record.get("secret") or not request.take_token():
                return refused()
            cookie = self._signed_in(record, request.header("host"))
            if not cookie or not name:
                return answered(502)
            return answered(
                200,
                sign_in_page(request.path or "/"),
                content_type="text/html; charset=utf-8",
                headers=(
                    ("Set-Cookie", f"{name}={lax_cookie(cookie)}"),
                    ("Cache-Control", "no-store"),
                    ("Referrer-Policy", "no-referrer"),
                ),
            )
        if name and request.cookie_values(name):
            return RELAY
        return refused()

    def connect(self, record: dict) -> socket.socket:
        """A connection to DSH on loopback.

        Args:
            record: The instance's record.

        Returns:
            The connected socket.

        Raises:
            OSError: When DSH does not answer.
        """
        return socket.create_connection(
            (DSH_UPSTREAM_HOST, int(record.get("upstream_port", 0) or 0)),
            timeout=AGENT_FORWARD_UPSTREAM_TIMEOUT_S,
        )

    def page_cookie_for(self, host: str) -> str:
        """DSH's name for its login cookie under a request's ``Host``.

        Args:
            host: The request's ``Host``.

        Returns:
            The name, as :func:`page_cookie_name` gives it.
        """
        return page_cookie_name(host)

    def retire(self, record: dict) -> None:
        """Take the gateway out of the account's files before its instance goes.

        Args:
            record: The instance's record.

        Raises:
            ModuleApplyError: ``dsh_gateway_failed {account, detail}`` when
                the take-out cannot run; the record of what was written stays.
        """
        account = str(record.get("account", "") or "")
        held = self._records_store().read(account)
        if not held.get("written"):
            return
        try:
            entry = self.machine.lookup_account(account)
        except KeyError:
            self._records_store().remove(account)
            return
        self._take_out(account, entry, str(held.get("password", "") or ""), held)

    def _flags(self, port: str) -> tuple:
        """``--host 127.0.0.1 --port <port> --no-open``."""
        return (DSH_FLAG_HOST, DSH_UPSTREAM_HOST, DSH_FLAG_PORT, port, DSH_FLAG_NO_OPEN)

    def _signed_in(self, record: dict, host: str) -> str:
        """DSH's cookie for the browser's ``Host``, after its launch token; empty when DSH sets none or does not answer."""
        account = str(record.get("account", "") or "")
        try:
            token = launch_token(self._launch_output(account))
            if not token:
                self._log(f"{self.name}: no launch token of {account}'s DSH is read")
                return ""
            status, headers = self._exchange(
                int(record.get("upstream_port", 0) or 0), host, token
            )
        except (OSError, subprocess.SubprocessError) as error:
            self._log(f"{self.name}: {account}'s DSH did not take its token: {error}")
            return ""
        if status not in EXCHANGE_STATUSES:
            self._log(f"{self.name}: {account}'s DSH answered {status} to its token")
            return ""
        return exchanged_cookie(headers, host)

    def _launch_output(self, account: str) -> str:
        """DSH's output of the current start: the unit's journal on Linux, the end of the log file elsewhere."""
        if self._read_launch is not None:
            return str(self._read_launch(account) or "")
        if self._os_name == "linux":
            unit = account_service.unit_name(self.name, account)
            run = self.machine.run
            shown = run(
                ["systemctl", "show", "-p", "InvocationID", "--value", unit],
                is_checked=False,
            )
            invocation = shown.stdout.strip()
            if not invocation:
                return ""
            read = run(
                [
                    "journalctl",
                    f"_SYSTEMD_INVOCATION_ID={invocation}",
                    "-o",
                    "cat",
                    "--no-pager",
                ],
                is_checked=False,
                timeout_s=DSH_JOURNAL_TIMEOUT_S,
            )
            return read.stdout
        path = account_service.log_path(self.name, account, self.machine, "")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        try:
            descriptor = os.open(path, flags)
        except OSError:
            return ""
        with os.fdopen(descriptor, "rb") as stream:
            stream.seek(0, os.SEEK_END)
            size = stream.tell()
            stream.seek(max(0, size - DSH_LAUNCH_LOG_TAIL_BYTES))
            return stream.read().decode("utf-8", "replace")

    def _settle_gateway(
        self, parsed: DshConfig, instance: DshInstance, entry: AccountEntry
    ) -> list:
        """Write the gateway into the account's files while its switch is on, else take it out.

        Raises:
            ModuleApplyError: ``dsh_gateway_failed {account, detail}``.
        """
        account = instance.account
        store = self._records_store()
        held = store.read(account)
        if not instance.gateway_key:
            if not held.get("written"):
                return []
            self._take_out(account, entry, instance.password, held)
            return [f"took the gateway out of {account}'s DSH settings"]
        wanted = gateway_digest(
            instance.gateway_key,
            parsed.gateway_url,
            parsed.models,
            parsed.context_lengths,
        )
        if held.get("written") == wanted:
            if self._os_name == "windows" and held.get("password") != instance.password:
                store.write({**held, "password": instance.password})
            return []
        files = self._files(account, instance.password)
        home = self._home_paths(entry.home)
        if not held.get("written"):
            kept = dict(held.get("model_fields") or {})
            present = set(
                files.existing(
                    [home["dsh"], home["profiles"], home["env"]]
                    + home["dirs"]
                    + home["patches"]
                )
            )
            held = {
                "account": account,
                "is_env_made": home["env"] not in present,
                "made_files": [path for path in home["patches"] if path not in present],
                "entries_made": {},
                "made_dirs": [
                    path
                    for path in [home["dsh"], home["profiles"]] + home["dirs"]
                    if path not in present
                ],
                "model_fields": kept,
            }
        self._make_dir(files, home["dsh"], account)
        text = self._read_text(files, home["env"], account)
        written = with_key_line(text, DSH_KEY_VARIABLE, instance.gateway_key)
        if written != text:
            self._write_text(files, home["env"], written, account)
        wanted_provider = (
            provider(parsed.gateway_url, parsed.models, parsed.context_lengths)
            if parsed.models
            else None
        )
        found = self._patch(
            account, entry, instance.password, home["patches"], wanted_provider, held
        )
        entries_made = dict(held.get("entries_made") or {})
        for path, result in found.items():
            if wanted_provider is not None and path not in entries_made:
                entries_made[path] = not bool(result.get("has_entry"))
        store.write(
            {
                **held,
                "password": instance.password if self._os_name == "windows" else "",
                "written": wanted,
                "entries_made": entries_made,
                "model_fields": (
                    {}
                    if wanted_provider is not None
                    else _with_model_fields(held.get("model_fields"), found)
                ),
            }
        )
        return [f"wrote the gateway into {account}'s DSH settings"]

    def _take_out(
        self, account: str, entry: AccountEntry, password: str, held: dict
    ) -> None:
        """Take the key's line and the provider out of the account's files, the files and folders the agent made with them once empty, then forget the record but the person's model keys.

        Raises:
            ModuleApplyError: ``dsh_gateway_failed {account, detail}``.
        """
        files = self._files(account, password)
        home = self._home_paths(entry.home)
        text = self._read_text(files, home["env"], account)
        if text:
            kept = with_key_line(text, DSH_KEY_VARIABLE, "")
            if not kept.strip() and held.get("is_env_made"):
                self._remove(files, home["env"], account)
            elif kept != text:
                self._write_text(files, home["env"], kept, account)
        found = self._patch(account, entry, password, home["patches"], None, held)
        fields = _with_model_fields(held.get("model_fields"), found)
        made = [str(path) for path in held.get("made_dirs") or []]
        try:
            for path in sorted(made, key=len, reverse=True):
                files.remove_empty_dirs([path])
        except (OSError, ModuleApplyError, PlatformUnsupportedError) as error:
            self._log(f"{self.name}: {account}'s empty DSH folders stay: {error}")
        if fields:
            self._records_store().write({"account": account, "model_fields": fields})
        else:
            self._records_store().remove(account)
        self._log(f"{self.name}: took the gateway out of {account}'s DSH settings")

    def _patch(
        self,
        account: str,
        entry: AccountEntry,
        password: str,
        paths: list,
        wanted_provider,
        held: dict,
    ) -> dict:
        """Run the patch script as the account over the profiles' patches.

        Returns:
            Each file to what the script found and did.

        Raises:
            ModuleApplyError: ``dsh_gateway_failed {account, detail}``.
        """
        prefix = npm_dir(
            entry.home, self._os_name, self._join, parts=self.account_parts
        )
        order = {
            "require_from": self._join(prefix, *DSH_PACKAGE_PARTS, "package.json"),
            "files": list(paths),
            "provider": wanted_provider,
            "model_keys": list(DSH_MODEL_KEYS),
            "kept": dict(held.get("model_fields") or {}),
            "entries_made": dict(held.get("entries_made") or {}),
            "made_files": list(held.get("made_files") or []),
        }
        try:
            result = self._platform.run_as_account(
                account,
                [self.node, self._script_path()],
                stdin=json.dumps(order),
                timeout_s=DSH_PATCH_TIMEOUT_S,
                password=password,
            )
        except (
            PlatformUnsupportedError,
            OSError,
            subprocess.SubprocessError,
            KeyError,
        ) as error:
            raise self._gateway_failed(account, f"could not run as {account}: {error}")
        if result.returncode != 0:
            said = (result.stderr or result.stdout or "").strip()
            raise self._gateway_failed(
                account, said[-DSH_FAILURE_DETAIL_CHARS:] or f"exit {result.returncode}"
            )
        try:
            found = json.loads(result.stdout or "{}")
        except ValueError:
            raise self._gateway_failed(account, "the patch script printed no result")
        return found if isinstance(found, dict) else {}

    def _home_paths(self, home: str) -> dict:
        """The account's DSH folder, its ``.env``, its profiles' folders and their patches."""
        join = self._join
        dsh = join(home, DSH_HOME_DIR_NAME)
        profiles = join(dsh, DSH_PROFILES_DIR_NAME)
        dirs = [join(profiles, name) for name in DSH_PROFILES]
        return {
            "dsh": dsh,
            "env": join(dsh, DSH_ENV_FILE_NAME),
            "profiles": profiles,
            "dirs": dirs,
            "patches": [join(directory, DSH_PATCH_FILE_NAME) for directory in dirs],
        }

    def _files(self, account: str, password: str) -> AccountFiles:
        if self._files_for is not None:
            return self._files_for(account, password)
        return AccountFiles(platform=self._platform, account=account, password=password)

    def _make_dir(self, files: AccountFiles, path: str, account: str) -> None:
        try:
            files.make_dir(path)
        except (OSError, PlatformUnsupportedError) as error:
            raise self._gateway_failed(account, f"could not make {path}: {error}")

    def _read_text(self, files: AccountFiles, path: str, account: str) -> str:
        try:
            held = files.read(path)
        except (OSError, PlatformUnsupportedError) as error:
            raise self._gateway_failed(account, f"could not read {path}: {error}")
        return held.decode("utf-8", "replace") if held else ""

    def _write_text(
        self, files: AccountFiles, path: str, text: str, account: str
    ) -> None:
        try:
            files.write(path, text.encode("utf-8"), 0o600)
        except (OSError, PlatformUnsupportedError) as error:
            raise self._gateway_failed(account, f"could not write {path}: {error}")

    def _remove(self, files: AccountFiles, path: str, account: str) -> None:
        try:
            files.remove(path)
        except (OSError, PlatformUnsupportedError) as error:
            raise self._gateway_failed(account, f"could not remove {path}: {error}")

    def _gateway_failed(self, account: str, detail: str) -> ModuleApplyError:
        self._log(f"{self.name}: the gateway in {account}'s DSH settings: {detail}")
        return ModuleApplyError(
            DSH_GATEWAY_FAILED,
            {
                "account": account,
                "detail": bounded_detail(detail, DSH_FAILURE_DETAIL_CHARS),
            },
        )

    def _records_store(self) -> InstanceRecordStore:
        """The gateway records under ``records`` in the module's directory, root's alone."""
        if self._gateway_records is None:
            machine = self.machine
            self._gateway_records = InstanceRecordStore(
                directory=self._join(machine.module_dir, DSH_RECORDS_DIR_NAME),
                fields=GATEWAY_RECORD_FIELDS,
                seal=(
                    functools.partial(leave_to_system, machine.run)
                    if machine.os_name == "windows"
                    else None
                ),
            )
        return self._gateway_records

    def _script_path(self) -> str:
        return self._join(self.machine.module_dir, DSH_PATCH_SCRIPT_NAME)

    def _launcher_dir(self) -> str:
        """The module's ``bin``, the folder of pnpm's launcher."""
        return self._join(self.machine.module_dir, DSH_LAUNCHER_DIR_NAME)

    def _pnpm_launcher_path(self) -> str:
        """pnpm's launcher, ``pnpm.cmd`` on Windows."""
        name = (
            DSH_PNPM_LAUNCHER_NAME_WINDOWS
            if self._os_name == "windows"
            else DSH_PNPM_LAUNCHER_NAME
        )
        return self._join(self._launcher_dir(), name)

    def _archives_away(self, recipe: dict) -> set:
        """The names of the recipe's archives whose directory is not in the module's."""
        away = set()
        for artifact in received_artifacts(recipe):
            directory = str(artifact.get("directory", "") or "")
            if not directory or not is_archive_kind(
                str(artifact.get("kind", "") or "")
            ):
                continue
            if not os.path.isdir(os.path.join(self.machine.module_dir, directory)):
                away.add(str(artifact.get("name", "") or ""))
        return away

    def _is_whole(self, prefix: str, instance: DshInstance) -> bool:
        """Whether an account's prefix holds npm's lockfile and DSH at the recipe's version, read as the account."""
        if not self._version:
            return False
        if not os.path.isfile(os.path.join(prefix, CLOUDCLI_NPM_LOCK_NAME)):
            return False
        files = AccountFiles(
            platform=self._platform,
            account=instance.account,
            password=instance.password,
        )
        return installed_version(prefix, files.read) == self._version

    def _remove_old_app(self, instance: DshInstance, entry: AccountEntry) -> None:
        """No earlier layout of DSH's is left to remove."""
