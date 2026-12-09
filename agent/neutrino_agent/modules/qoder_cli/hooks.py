"""What Qoder CLI, Qoder's international edition, adds to the shared runner of the command line programs.

The module's copy of each account is the npm package ``@qoder-ai/qodercli``,
installed by CloudCLI's install into the account's own prefix with the
module's Node.js. The launcher runs the package's ``bundle/qodercli.js``
with the module's Node.js and sets nothing. Each ``account {account}`` step
writes ``general.enableAutoUpdate: false`` into the account's
``~/.qoder/settings.json`` as the account, every other key as it was.

Not pure: its install runs npm as each account, and it writes the account's
settings as the account.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import json

from neutrino_agent.modules.cloudcli.npm_package import NpmPackageInstall
from neutrino_agent.modules.qoder_cli.config import QoderCliConfig
from neutrino_agent.modules.qoder_cli.constants import (
    QODER_CLI_ACCOUNT_PARTS,
    QODER_CLI_ENTRY_PARTS,
    QODER_CLI_INSTALL_TASK_PREFIX,
    QODER_CLI_INSTALL_UNIT_PREFIX,
    QODER_CLI_NAME,
    QODER_CLI_PACKAGE_PARTS,
    QODER_CLI_PROGRAM,
    QODER_CLI_RUNNER,
    QODER_CLI_SETTINGS_PARTS,
    QODER_CLI_SETTINGS_SECTION,
    QODER_CLI_SETTINGS_UPDATER_KEY,
    QODER_CLI_TITLE,
)
from neutrino_agent.modules.shared.account_files import AccountFiles
from neutrino_agent.modules.shared.package import joiner
from neutrino_agent.modules.shared.programs import ProgramHooks

# The mode of a settings file the module writes, on Linux and macOS.
SETTINGS_MODE = 0o600


def with_updater_off(held: "bytes | None") -> "bytes | None":
    """Qoder CLI's settings with its own updater off, every other key as it was.

    Args:
        held: The settings file's bytes; None for a file that is not there.

    Returns:
        The file's new bytes; None when the updater is off already.

    Raises:
        ValueError: When the file is no JSON object, or its ``general`` is
            no object.
    """
    settings = {} if held is None else json.loads(held.decode("utf-8-sig"))
    if not isinstance(settings, dict):
        raise ValueError("it is no JSON object")
    section = settings.setdefault(QODER_CLI_SETTINGS_SECTION, {})
    if not isinstance(section, dict):
        raise ValueError(f"its {QODER_CLI_SETTINGS_SECTION} is no object")
    if section.get(QODER_CLI_SETTINGS_UPDATER_KEY) is False:
        return None
    section[QODER_CLI_SETTINGS_UPDATER_KEY] = False
    return (json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


class QoderCliInstall(NpmPackageInstall):
    """Qoder CLI's npm install into each account's own prefix."""

    name = QODER_CLI_NAME
    title = QODER_CLI_TITLE
    runner = QODER_CLI_RUNNER
    account_parts = QODER_CLI_ACCOUNT_PARTS
    install_unit_prefix = QODER_CLI_INSTALL_UNIT_PREFIX
    install_task_prefix = QODER_CLI_INSTALL_TASK_PREFIX
    package_parts = QODER_CLI_PACKAGE_PARTS
    entry_parts = QODER_CLI_ENTRY_PARTS


class QoderCliHooks(ProgramHooks):
    """Qoder CLI's part of the shared runner."""

    name = QODER_CLI_NAME
    title = QODER_CLI_TITLE
    runner = QODER_CLI_RUNNER
    program = QODER_CLI_PROGRAM
    config_class = QoderCliConfig
    installer_class = QoderCliInstall
    files_class = AccountFiles

    def write_account_settings(self, item, home: str) -> list:
        """Write Qoder CLI's own updater off into the account's settings, as the account.

        Args:
            item: The enabled account and, on Windows, its login.
            home: The account's home.

        Returns:
            What was written or left, one line each.

        Raises:
            OSError: When the file cannot be read or written.
            ModuleApplyError: ``credential_invalid {account}`` when Windows
                refuses the account's login.
        """
        path = joiner(self._platform.os_name)(home, *QODER_CLI_SETTINGS_PARTS)
        files = self.files_class(
            platform=self._platform, account=item.account, password=item.password
        )
        try:
            changed = with_updater_off(files.read(path))
        except ValueError as error:
            return [f"left {path} as it is: {error}"]
        if changed is None:
            return []
        files.write(path, changed, SETTINGS_MODE)
        return [f"turned Qoder CLI's updater off in {path}"]
