"""What VS Code adds to the shared runner: each server's service, the desktop program's files.

The module has two components. The web service's CLI comes from the hub's
package stream as the archive Microsoft publishes, with the one executable
inside, and the shared unpack puts it in the module's ``cli`` directory;
the desktop program's archive lands in ``desktop``. Each instance is one
account's ``code serve-web`` on its port, reached with the connection token
the hub generated, which the CLI checks itself, so the module names no
forwarder rule; while the recipe leaves the web service out, no instance
runs. On Linux the server reads its address, port and token file from an
environment file beside the token; on macOS and Windows the command line
carries them.

Not pure: writes, on Linux, the inotify limits and the desktop program's
sandbox helper's mode.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import glob
import json
import ntpath
import os
import subprocess

from neutrino_agent.constants import AGENT_RECIPE_COMPONENTS_KEY

from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    AccountService,
    write_if_changed,
)
from neutrino_agent.modules.shared.desktop_entry import allow_sandbox_helper
from neutrino_agent.modules.shared.instances import InstanceHooks
from neutrino_agent.modules.vscode.config import VscodeConfig, VscodeInstance
from neutrino_agent.modules.vscode.constants import (
    VSCODE_BASE_PORT,
    VSCODE_CLI_DIR_NAME,
    VSCODE_CLI_NAMES,
    VSCODE_DESKTOP_DIR_NAME,
    VSCODE_DESKTOP_PACKAGE_PARTS,
    VSCODE_RUNNER,
    VSCODE_LINUX_SYSCTL_FLOORS,
    VSCODE_LINUX_SYSCTL_PATH,
    VSCODE_LINUX_SYSCTL_PROC_DIR,
    VSCODE_LOOPBACK_ADDRESS,
    VSCODE_NAME,
    VSCODE_SERVE_ARGUMENTS,
    VSCODE_TITLE,
    VSCODE_TOKEN_DIR_NAME,
    VSCODE_VERSION_ARGUMENT,
    VSCODE_VERSION_PREFIX,
    VSCODE_VERSION_TIMEOUT_S,
    VSCODE_WEB_COMPONENT,
)

TOKEN_SUFFIX = ".token"
# The variables the Linux unit reads its address, port and token file from.
HOST_VARIABLE = "VSCODE_HOST"
PORT_VARIABLE = "VSCODE_PORT"
TOKEN_FILE_VARIABLE = "VSCODE_TOKEN_FILE"


class VscodeHooks(InstanceHooks):
    """VS Code's part of the shared runner."""

    name = VSCODE_NAME
    title = VSCODE_TITLE
    runner = VSCODE_RUNNER
    instance_class = VscodeInstance
    record_fields = ("account", "port", "host")
    is_forwarded = False
    base_port = VSCODE_BASE_PORT
    instance_component = VSCODE_WEB_COMPONENT

    def __init__(
        self,
        *,
        platform,
        log=print,
        sysctl_path: str = VSCODE_LINUX_SYSCTL_PATH,
        proc_dir: str = VSCODE_LINUX_SYSCTL_PROC_DIR,
    ):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
            sysctl_path: The drop-in that raises the inotify limits on Linux.
            proc_dir: Where the kernel shows the limits in force.
        """
        super().__init__(platform=platform, log=log)
        self._sysctl_path = sysctl_path
        self._proc_dir = proc_dir
        # The CLI's size and time, and the version it printed.
        self._version: tuple = ((), "")
        # The components the recipe installs; None names every one.
        self._components: "list | None" = None

    @property
    def cli_path(self) -> str:
        """Where the CLI is."""
        return self._join(
            self.machine.module_dir,
            VSCODE_CLI_DIR_NAME,
            VSCODE_CLI_NAMES[self._os_name],
        )

    @property
    def desktop_dir(self) -> str:
        """Where the desktop program is."""
        return self._join(self.machine.module_dir, VSCODE_DESKTOP_DIR_NAME)

    @property
    def token_dir(self) -> str:
        """Where each account's token file is, in the module's directory."""
        return self._join(self.machine.module_dir, VSCODE_TOKEN_DIR_NAME)

    def parse(self, config: dict) -> VscodeConfig:
        """The configuration parsed and checked for this system.

        Args:
            config: The module's desired configuration.

        Returns:
            The configuration.

        Raises:
            ModuleApplyError: Naming the first problem found.
        """
        parsed = VscodeConfig.from_dict(config)
        parsed.validate(os_name=self._os_name)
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

    def after_install(self) -> None:
        """Make the desktop program's sandbox helper setuid root on Linux.

        Raises:
            OSError: When the helper's mode cannot be changed.
        """
        if self._os_name == "linux":
            allow_sandbox_helper(self.desktop_dir)

    def verify(self) -> bool:
        """Whether the CLI's file exists."""
        return os.path.isfile(self.cli_path)

    def prepare_module(self) -> list:
        """Delete a CLI an earlier layout left in the module's directory, and raise a Linux machine's inotify limits to the module's floors.

        Returns:
            One note per change made, and one for an earlier CLI that stays.

        Raises:
            OSError: When the drop-in cannot be written.
        """
        notes = self._remove_earlier_cli()
        if self._os_name != "linux":
            return notes
        if self._raise_watch_limits():
            notes.append("raised the inotify limits")
        return notes

    def _remove_earlier_cli(self) -> list:
        """Delete the CLI an earlier layout left in the module's directory.

        On Windows an instance started before the upgrade holds the file
        until its account's step starts it from ``cli``; the file then stays
        for the next apply.

        Returns:
            One note, or none with no such file.
        """
        earlier = self._join(self.machine.module_dir, VSCODE_CLI_NAMES[self._os_name])
        if not os.path.isfile(earlier):
            return []
        try:
            os.chmod(earlier, 0o700)
            os.unlink(earlier)
        except PermissionError:
            return ["kept the earlier CLI while it runs"]
        return ["removed the earlier CLI"]

    def record(
        self, parsed: VscodeConfig, instance: VscodeInstance, held: dict
    ) -> dict:
        """One instance's record: its account, its port and the address it listens on.

        Args:
            parsed: The configuration.
            instance: The instance.
            held: The record held before, with the port the runner took.

        Returns:
            ``{account, port, host}``.
        """
        return {
            "account": instance.account,
            "port": int(held.get("port") or 0),
            "host": parsed.host,
        }

    def service(
        self, instance: VscodeInstance, entry: AccountEntry, record: dict
    ) -> AccountService:
        """One account's ``code serve-web`` on its port with its token file.

        Args:
            instance: The instance.
            entry: Its account.
            record: Its record, whose ``host`` and ``port`` are where it
                listens.

        Returns:
            The service.
        """
        token_path = self._join(self.token_dir, instance.account + TOKEN_SUFFIX)
        host = str(record.get("host") or VSCODE_LOOPBACK_ADDRESS)
        port = int(record.get("port") or 0)
        if self._os_name == "linux":
            command = (
                self.cli_path,
                *VSCODE_SERVE_ARGUMENTS,
                "--host",
                f"${{{HOST_VARIABLE}}}",
                "--port",
                f"${{{PORT_VARIABLE}}}",
                "--connection-token-file",
                f"${{{TOKEN_FILE_VARIABLE}}}",
            )
            environment = {
                HOST_VARIABLE: host,
                PORT_VARIABLE: str(port),
                TOKEN_FILE_VARIABLE: token_path,
            }
        else:
            command = (
                self.cli_path,
                *VSCODE_SERVE_ARGUMENTS,
                "--host",
                host,
                "--port",
                str(port),
                "--connection-token-file",
                token_path,
            )
            environment = {}
        return AccountService(
            name=self.name,
            title=self.title,
            account=instance.account,
            command=command,
            environment=environment,
            password=instance.password,
            listen_port=port,
            environment_dir=self.token_dir,
            files=((token_path, instance.token),),
        )

    def details_extra(self, record: dict) -> dict:
        """Where the instance answers, without its token.

        Args:
            record: The instance's record.

        Returns:
            ``{"url": "http://<host>:<port>/"}``.
        """
        host = record.get("host") or VSCODE_LOOPBACK_ADDRESS
        return {"url": f"http://{host}:{record.get('port')}/"}

    def module_details(self, records: "list | tuple" = ()) -> dict:
        """The version installed.

        Args:
            records: Every instance's record, unread here.

        Returns:
            ``{"version"}``, the version ``code --version`` prints, else the
            one the desktop program's ``package.json`` names, empty while
            neither names one.
        """
        return {"version": self._installed_version() or self._desktop_version()}

    def forget_module(self) -> None:
        """Delete the inotify drop-in."""
        with contextlib.suppress(OSError):
            os.unlink(self._sysctl_path)

    @property
    def _os_name(self) -> str:
        return self._platform.os_name

    def _join(self, *parts: str) -> str:
        return (ntpath.join if self._os_name == "windows" else os.path.join)(*parts)

    def _is_web_chosen(self) -> bool:
        return self._components is None or VSCODE_WEB_COMPONENT in self._components

    def _desktop_version(self) -> str:
        pattern = self._join(
            self.desktop_dir, *VSCODE_DESKTOP_PACKAGE_PARTS[self._os_name]
        )
        for path in sorted(glob.glob(pattern)):
            try:
                with open(path, encoding="utf-8") as handle:
                    return str(json.load(handle).get("version", "") or "")
            except (OSError, ValueError, AttributeError):
                continue
        return ""

    def _installed_version(self) -> str:
        """The version the CLI prints, read once per CLI file.

        A read that fails or names no version is not kept, and runs again at
        the next call.
        """
        cli = self.cli_path
        try:
            found = os.stat(cli)
        except OSError:
            return ""
        stamp = (found.st_mtime_ns, found.st_size)
        if self._version[0] == stamp:
            return self._version[1]
        try:
            result = self.machine.run(
                [cli, VSCODE_VERSION_ARGUMENT],
                is_checked=False,
                timeout_s=VSCODE_VERSION_TIMEOUT_S,
            )
            words = result.stdout.split() if result.is_success else []
        except (OSError, subprocess.SubprocessError):
            words = []
        is_named = len(words) > 1 and words[0] == VSCODE_VERSION_PREFIX
        if not is_named:
            return ""
        self._version = (stamp, words[1])
        return words[1]

    def _raise_watch_limits(self) -> bool:
        """Lift the inotify limits to the module's floors, never lower them.

        A limit the kernel does not report is left alone.

        Returns:
            Whether a drop-in was written and loaded.
        """
        wanted = {}
        for key, floor in VSCODE_LINUX_SYSCTL_FLOORS.items():
            current = self._read_limit(key)
            if current is not None and current < floor:
                wanted[key] = floor
        if not wanted:
            return False
        text = "".join(f"{key} = {value}\n" for key, value in wanted.items())
        os.makedirs(os.path.dirname(self._sysctl_path), exist_ok=True)
        if not write_if_changed(self._sysctl_path, text, 0o644):
            return False
        self.machine.run(["sysctl", "-p", self._sysctl_path], is_checked=False)
        return True

    def _read_limit(self, key: str) -> "int | None":
        path = os.path.join(self._proc_dir, *key.split("."))
        try:
            with open(path, encoding="utf-8") as handle:
                return int(handle.read().strip())
        except (OSError, ValueError):
            return None
