"""CloudCLI's per-account npm install for another module's package.

What these pin: a prefix's package version is read from its
``package.json`` and empty when there is none or it does not parse; a
prefix holds a whole install once it holds npm's lockfile, the package at
the recipe's version and the file the account's command starts; the
launcher names that file under the running account's home, run by the
module's Node.js where the file is a script; CloudCLI's own install adds no
names to npm's environment, and the Windows install script sets the names a
module adds.
"""

import json
import os

from neutrino_agent.modules.cloudcli.hooks import CloudcliHooks, render_install_script
from neutrino_agent.modules.cloudcli.npm_package import (
    NpmPackageInstall,
    package_version,
)
from neutrino_agent.modules.shared.account_service import AccountEntry, ServiceMachine
from neutrino_agent.platforms.base import AgentPlatform

ACCOUNT_PARTS = {
    "linux": (".local", "share", "neutrino", "agent", "tool"),
    "darwin": ("Library", "Application Support", "Neutrino", "agent", "tool"),
    "windows": ("AppData", "Local", "Neutrino", "agent", "tool"),
}
SCRIPT = ("npm", "node_modules", "tool", "cli.js")


class Platform(AgentPlatform):
    def __init__(self, os_name="linux"):
        self.os_name = os_name


class Files:
    def read(self, path):
        try:
            with open(path, "rb") as stream:
                return stream.read()
        except FileNotFoundError:
            return None


class ToolInstall(NpmPackageInstall):
    name = "tool"
    title = "Tool"
    runner = "tool"
    account_parts = ACCOUNT_PARTS
    package_parts = ("node_modules", "tool")
    entry_parts = {"linux": SCRIPT, "darwin": SCRIPT, "windows": SCRIPT}


def install_for(tmp_path, os_name="linux"):
    module_dir = str(tmp_path / "state" / "tool")
    os.makedirs(os.path.join(module_dir, "node", "bin"))
    install = ToolInstall(platform=Platform(os_name), log=lambda line: None)
    install.bind(
        ServiceMachine(
            os_name=os_name,
            module_dir=module_dir,
            record_dir=module_dir,
            lookup_account=lambda account: AccountEntry(
                1000, 1000, str(tmp_path / "home" / account), "/bin/sh"
            ),
        ),
        None,
    )
    install.take_recipe(
        {
            "runner": "tool",
            "method": "hub",
            "params": {
                "version": "1.2.3",
                "artifacts": [
                    {"name": "node", "kind": "tar_gz", "directory": "node"},
                    {"name": "tool", "kind": "npm", "package": "tool"},
                ],
            },
        }
    )
    return install


def test_the_version_is_the_package_json_s_and_empty_without_one(tmp_path):
    prefix = str(tmp_path / "npm")
    files = Files()

    assert package_version(prefix, ("node_modules", "tool"), files.read) == ""
    os.makedirs(os.path.join(prefix, "node_modules", "tool"))
    path = os.path.join(prefix, "node_modules", "tool", "package.json")
    with open(path, "w") as stream:
        stream.write("{not json")
    assert package_version(prefix, ("node_modules", "tool"), files.read) == ""
    with open(path, "w") as stream:
        json.dump({"version": "1.2.3"}, stream)
    assert package_version(prefix, ("node_modules", "tool"), files.read) == "1.2.3"


def test_a_whole_install_holds_the_lockfile_the_version_and_the_entry(
    tmp_path, monkeypatch
):
    install = install_for(tmp_path)
    monkeypatch.setattr(
        "neutrino_agent.modules.cloudcli.npm_package.AccountFiles",
        lambda **kwargs: Files(),
    )
    directory = tmp_path / "home" / "ann" / ".local/share/neutrino/agent/tool"
    prefix = str(directory / "npm")
    package = os.path.join(prefix, "node_modules", "tool")
    os.makedirs(package)
    with open(os.path.join(package, "package.json"), "w") as stream:
        json.dump({"version": "1.2.3"}, stream)
    open(os.path.join(prefix, "package-lock.json"), "w").close()

    class Instance:
        account = "ann"
        password = ""

    assert not install._is_whole(prefix, Instance())
    open(os.path.join(package, "cli.js"), "w").close()
    assert install._is_whole(prefix, Instance())


def test_the_launcher_runs_the_account_s_own_script_with_the_module_s_node(
    tmp_path,
):
    install = install_for(tmp_path)

    text = install.launcher_text((("NO_UPDATE", "1"),))

    assert install.node.endswith(os.path.join("tool", "node", "bin", "node"))
    assert text.splitlines() == [
        "#!/bin/sh",
        "NO_UPDATE=1",
        "export NO_UPDATE",
        f'exec "{install.node}" "$HOME/.local/share/neutrino/agent/tool/npm/node_modules/tool/cli.js" "$@"',
    ]
    assert install.entry_of("/home/ann") == (
        "/home/ann/.local/share/neutrino/agent/tool/npm/node_modules/tool/cli.js"
    )


def test_the_windows_launcher_names_the_script_under_the_profile(tmp_path):
    install = install_for(tmp_path, os_name="windows")

    text = install.launcher_text(())

    assert text.endswith(
        '"%USERPROFILE%\\AppData\\Local\\Neutrino\\agent\\tool\\npm\\node_modules\\tool\\cli.js" %*\r\n'
        "exit /b %ERRORLEVEL%\r\n"
    )


def test_cloudcli_adds_no_names_and_the_windows_script_sets_a_module_s():
    hooks = CloudcliHooks(platform=Platform(), log=lambda line: None)

    assert hooks.install_variables("/home/ann/x") == {}
    script = render_install_script(
        directory="C:\\Users\\ann\\AppData\\Local\\Neutrino\\agent\\tool",
        node="C:\\node\\node.exe",
        npm="C:\\node\\npm-cli.js",
        package="tool",
        version="1.2.3",
        attempts=[("https://registry.npmjs.org", {})],
        native_check="",
        variables={"TOOL_HOME": "C:\\Users\\ann\\tool_home"},
    )

    assert 'set "TOOL_HOME=C:\\Users\\ann\\tool_home"' in script
