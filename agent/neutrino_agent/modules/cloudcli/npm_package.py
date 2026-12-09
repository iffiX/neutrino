"""CloudCLI's per-account npm install, for another module's npm package.

A module whose npm package npm installs into each enabled account's own
prefix, by CloudCLI's install with the module's own directory, names and
codes, subclasses :class:`NpmPackageInstall`. It names the package's folder
under the prefix and the file the account's command starts, and runs no
native check and no check of CloudCLI's Agent SDK. A prefix holds a whole
install once it holds npm's lockfile, the package at the recipe's version
and that file.

Not pure: CloudCLI's install runs npm as the account.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import json
import os

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.cloudcli.constants import CLOUDCLI_NPM_LOCK_NAME
from neutrino_agent.modules.cloudcli.hooks import CloudcliHooks, account_dir
from neutrino_agent.modules.shared.account_files import AccountFiles
from neutrino_agent.modules.shared.account_service import AccountEntry
from neutrino_agent.modules.shared.programs import account_launcher_text


def package_version(prefix: str, parts: tuple, read) -> str:
    """The version of the package an npm prefix holds.

    Args:
        prefix: The npm prefix.
        parts: The package's folder under the prefix.
        read: Reads a file's bytes as the account whose home holds the
            prefix, None when it is not there.

    Returns:
        The version its ``package.json`` names, empty when there is none.
    """
    path = os.path.join(prefix, *parts, "package.json")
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


class NpmPackageInstall(CloudcliHooks):
    """CloudCLI's install of one npm package into each account's own prefix.

    Attributes:
        package_parts: The package's folder under the prefix.
        entry_parts: The file the account's command starts, under the
            account's directory of the module, by system.
        is_entry_run_by_node: Whether the module's Node.js runs that file;
            False for a program of the platform's own.
    """

    package_parts: tuple = ()
    entry_parts: dict = {}
    is_entry_run_by_node = True
    native_modules = ()
    native_check = ""

    def installed(self, account: str) -> str:
        """The version the account's npm step found or installed.

        Args:
            account: The account.

        Returns:
            The recipe's version once the account's prefix holds it whole;
            empty before its npm step ran.
        """
        return str(self._installed.get(account, "") or "")

    def entry_of(self, home: str) -> str:
        """The file one account's command starts.

        Args:
            home: The account's home.

        Returns:
            Its path under the account's directory of the module.
        """
        directory = account_dir(
            home, self._os_name, join=self._join, parts=self.account_parts
        )
        return self._join(directory, *self.entry_parts[self._os_name])

    def launcher_text(self, variables) -> str:
        """The launcher that starts each account's own copy.

        Args:
            variables: ``(name, value)`` pairs the launcher sets.

        Returns:
            The text :func:`account_launcher_text` gives for the file under
            the account's directory of the module, run by the module's
            Node.js where the file is a script.
        """
        os_name = self._os_name
        return account_launcher_text(
            self.node if self.is_entry_run_by_node else "",
            (*self.account_parts[os_name], *self.entry_parts[os_name]),
            variables,
            os_name,
        )

    def _is_whole(self, prefix: str, instance) -> bool:
        """Whether an account's prefix holds npm's lockfile, the package at the recipe's version and the file its command starts, read as the account."""
        if not self._version:
            return False
        if not os.path.isfile(os.path.join(prefix, CLOUDCLI_NPM_LOCK_NAME)):
            return False
        files = AccountFiles(
            platform=self._platform,
            account=instance.account,
            password=instance.password,
        )
        if package_version(prefix, self.package_parts, files.read) != self._version:
            return False
        directory = os.path.dirname(prefix)
        return os.path.isfile(os.path.join(directory, *self.entry_parts[self._os_name]))

    def _remove_old_app(self, instance, entry: AccountEntry) -> None:
        """No earlier layout of the package is left to remove."""
