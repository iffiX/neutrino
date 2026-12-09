"""What Gemini CLI adds to the shared runner of the command line programs.

The module's copy is Google's npm package, one bundle for every platform,
unpacked into ``package`` in the module's directory, and the module's own
Node.js in ``node`` beside it runs ``bundle/gemini.js``. The verify runs
with the home folder in the module's directory. Each ``account {account}``
step writes ``general.enableAutoUpdate: false`` and
``general.enableAutoUpdateNotification: false`` into the account's
``~/.gemini/settings.json`` as the account, every other key as it was.

Not pure: writes the account's settings as the account.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import json

from neutrino_agent.modules.gemini_cli.config import GeminiCliConfig
from neutrino_agent.modules.gemini_cli.constants import (
    GEMINI_CLI_BUNDLE_PARTS,
    GEMINI_CLI_HOME_VARIABLE,
    GEMINI_CLI_HOME_VARIABLES,
    GEMINI_CLI_NAME,
    GEMINI_CLI_NODE_DIR_NAME,
    GEMINI_CLI_NODE_PARTS,
    GEMINI_CLI_PROGRAM,
    GEMINI_CLI_RUNNER,
    GEMINI_CLI_SETTINGS_PARTS,
    GEMINI_CLI_SETTINGS_SECTION,
    GEMINI_CLI_SETTINGS_UPDATER_KEYS,
    GEMINI_CLI_TITLE,
)
from neutrino_agent.modules.shared.account_files import AccountFiles
from neutrino_agent.modules.shared.package import joiner
from neutrino_agent.modules.shared.programs import ProgramHooks

# The mode of a settings file the module writes, on Linux and macOS.
SETTINGS_MODE = 0o600


def with_updater_off(held: "bytes | None") -> "bytes | None":
    """Gemini CLI's settings with its update check and automatic update off, every other key as it was.

    Args:
        held: The settings file's bytes; None for a file that is not there.

    Returns:
        The file's new bytes; None when both are off already.

    Raises:
        ValueError: When the file is no JSON object, or its ``general`` is
            no object.
    """
    settings = {} if held is None else json.loads(held.decode("utf-8-sig"))
    if not isinstance(settings, dict):
        raise ValueError("it is no JSON object")
    section = settings.setdefault(GEMINI_CLI_SETTINGS_SECTION, {})
    if not isinstance(section, dict):
        raise ValueError(f"its {GEMINI_CLI_SETTINGS_SECTION} is no object")
    if all(section.get(key) is False for key in GEMINI_CLI_SETTINGS_UPDATER_KEYS):
        return None
    for key in GEMINI_CLI_SETTINGS_UPDATER_KEYS:
        section[key] = False
    return (json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


class GeminiCliHooks(ProgramHooks):
    """Gemini CLI's part of the shared runner."""

    name = GEMINI_CLI_NAME
    title = GEMINI_CLI_TITLE
    runner = GEMINI_CLI_RUNNER
    program = GEMINI_CLI_PROGRAM
    config_class = GeminiCliConfig
    files_class = AccountFiles

    @property
    def home_variable(self) -> str:
        """The variable naming the home folder on this machine's system.

        Returns:
            ``USERPROFILE`` on Windows, ``HOME`` elsewhere.
        """
        return GEMINI_CLI_HOME_VARIABLES.get(
            self._platform.os_name, GEMINI_CLI_HOME_VARIABLE
        )

    def program_parts(self) -> tuple:
        """The bundle in the module's copy.

        Returns:
            ``bundle/gemini.js`` on every system.
        """
        return GEMINI_CLI_BUNDLE_PARTS

    def runtime_parts(self) -> tuple:
        """The module's Node.js.

        Returns:
            ``node/bin/node``, ``node/node.exe`` on Windows.
        """
        return (
            GEMINI_CLI_NODE_DIR_NAME,
            *GEMINI_CLI_NODE_PARTS[self._platform.os_name],
        )

    def write_account_settings(self, item, home: str) -> list:
        """Write Gemini CLI's update check and automatic update off into the account's settings, as the account.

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
        path = joiner(self._platform.os_name)(home, *GEMINI_CLI_SETTINGS_PARTS)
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
        return [f"turned Gemini CLI's updater off in {path}"]
