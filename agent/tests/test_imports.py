"""Every module in the tree imports, and the tree is the one that survived.

A move that broke a path fails here, and so does a module the prune was
meant to take out coming back by accident.
"""

import importlib
import pkgutil
import subprocess
import sys
from pathlib import Path

import neutrino_agent

AGENT_ROOT = Path(__file__).resolve().parent.parent

# The standard library modules only POSIX has, which Windows lacks.
POSIX_ONLY_MODULES = ("pwd", "grp", "fcntl", "termios", "pty")

# The functions of ``os`` only POSIX has. A module that names one where it is
# imported, a default argument among those places, cannot be imported on
# Windows.
POSIX_ONLY_OS_NAMES = (
    "chown",
    "fchown",
    "lchown",
    "geteuid",
    "getuid",
    "getgid",
    "getegid",
    "setuid",
    "setgid",
    "setsid",
    "getpgid",
    "killpg",
    "initgroups",
    "setgroups",
    "getgroups",
    "mkfifo",
    "fork",
)

# Every module imported in a fresh interpreter that has none of them and no
# Unix sockets, the way Windows is.
WINDOWS_IMPORT_PROBE = """
import importlib, os, pkgutil, socket, sys
for name in {names!r}:
    sys.modules[name] = None
for name in {os_names!r}:
    if hasattr(os, name):
        delattr(os, name)
del socket.AF_UNIX
import neutrino_agent
for found in pkgutil.walk_packages(neutrino_agent.__path__, "neutrino_agent."):
    importlib.import_module(found.name)
"""

SURVIVING_MODULES = {
    "neutrino_agent.ai_tools",
    "neutrino_agent.ai_tools.account_lock",
    "neutrino_agent.ai_tools.account_session",
    "neutrino_agent.ai_tools.applier",
    "neutrino_agent.ai_tools.constants",
    "neutrino_agent.ai_tools.switcher",
    "neutrino_agent.ai_tools.switcher_copy",
    "neutrino_agent.cli",
    "neutrino_agent.cli.answer",
    "neutrino_agent.cli.entry",
    "neutrino_agent.cli.join",
    "neutrino_agent.cli.leave",
    "neutrino_agent.cli.run",
    "neutrino_agent.cli.service",
    "neutrino_agent.cli.start",
    "neutrino_agent.cli.status",
    "neutrino_agent.cli.step_down",
    "neutrino_agent.cli.stop",
    "neutrino_agent.cli.sync",
    "neutrino_agent.cli.wording",
    "neutrino_agent.constants",
    "neutrino_agent.control",
    "neutrino_agent.control.client",
    "neutrino_agent.control.server",
    "neutrino_agent.control.windows_pipe",
    "neutrino_agent.core",
    "neutrino_agent.core.commands",
    "neutrino_agent.core.container_relay",
    "neutrino_agent.core.desired_state",
    "neutrino_agent.core.engine",
    "neutrino_agent.core.enrollment",
    "neutrino_agent.core.loop",
    "neutrino_agent.core.metrics",
    "neutrino_agent.core.network",
    "neutrino_agent.core.self_update",
    "neutrino_agent.core.session",
    "neutrino_agent.core.tasks",
    "neutrino_agent.core.static_key",
    "neutrino_agent.core.store",
    "neutrino_agent.core.version",
    "neutrino_agent.exceptions",
    "neutrino_agent.modules",
    "neutrino_agent.modules.astrbot",
    "neutrino_agent.modules.astrbot.config",
    "neutrino_agent.modules.astrbot.constants",
    "neutrino_agent.modules.astrbot.hooks",
    "neutrino_agent.modules.gitea",
    "neutrino_agent.modules.gitea.applier",
    "neutrino_agent.modules.gitea.config",
    "neutrino_agent.modules.gitea.constants",
    "neutrino_agent.modules.gitea.darwin_applier",
    "neutrino_agent.modules.gitea.renderer",
    "neutrino_agent.modules.gitea.runner",
    "neutrino_agent.modules.gitea.windows_applier",
    "neutrino_agent.modules.podman",
    "neutrino_agent.modules.podman.applier",
    "neutrino_agent.modules.podman.config",
    "neutrino_agent.modules.podman.constants",
    "neutrino_agent.modules.podman.container_runner",
    "neutrino_agent.modules.podman.darwin_applier",
    "neutrino_agent.modules.podman.found_units",
    "neutrino_agent.modules.podman.machine",
    "neutrino_agent.modules.podman.machine_keeper",
    "neutrino_agent.modules.podman.machine_paths",
    "neutrino_agent.modules.podman.machine_runner",
    "neutrino_agent.modules.podman.package_mark",
    "neutrino_agent.modules.podman.page_ports",
    "neutrino_agent.modules.podman.renderer",
    "neutrino_agent.modules.podman.runner",
    "neutrino_agent.modules.podman.service_probe",
    "neutrino_agent.modules.podman.windows_applier",
    "neutrino_agent.modules.remote_desktop",
    "neutrino_agent.modules.remote_desktop.config",
    "neutrino_agent.modules.remote_desktop.constants",
    "neutrino_agent.modules.remote_desktop.darwin_applier",
    "neutrino_agent.modules.remote_desktop.linux_applier",
    "neutrino_agent.modules.remote_desktop.rdp",
    "neutrino_agent.modules.remote_desktop.rdp.constants",
    "neutrino_agent.modules.remote_desktop.rdp.darwin_seat",
    "neutrino_agent.modules.remote_desktop.rdp.ed25519",
    "neutrino_agent.modules.remote_desktop.rdp.host",
    "neutrino_agent.modules.remote_desktop.rdp.linux_seat",
    "neutrino_agent.modules.remote_desktop.rdp.netstat",
    "neutrino_agent.modules.remote_desktop.rdp.rustdesk",
    "neutrino_agent.modules.remote_desktop.rdp.seat",
    "neutrino_agent.modules.remote_desktop.rdp.secretbox",
    "neutrino_agent.modules.remote_desktop.rdp.windows_seat",
    "neutrino_agent.modules.remote_desktop.records",
    "neutrino_agent.modules.remote_desktop.runner",
    "neutrino_agent.modules.remote_desktop.user_tier",
    "neutrino_agent.modules.remote_desktop.windows_applier",
    "neutrino_agent.modules.samba",
    "neutrino_agent.modules.samba.applier",
    "neutrino_agent.modules.samba.config",
    "neutrino_agent.modules.samba.darwin_applier",
    "neutrino_agent.modules.samba.folder_reader",
    "neutrino_agent.modules.samba.constants",
    "neutrino_agent.modules.samba.renderer",
    "neutrino_agent.modules.samba.runner",
    "neutrino_agent.modules.samba.windows_applier",
    "neutrino_agent.modules.shared",
    "neutrino_agent.modules.shared.account_files",
    "neutrino_agent.modules.shared.account_service",
    "neutrino_agent.modules.shared.account_service.constants",
    "neutrino_agent.modules.shared.account_service.darwin",
    "neutrino_agent.modules.shared.account_service.linux",
    "neutrino_agent.modules.shared.account_service.windows",
    "neutrino_agent.modules.shared.base",
    "neutrino_agent.modules.shared.guest_accounts",
    "neutrino_agent.modules.shared.git_tree",
    "neutrino_agent.modules.shared.handle_walk",
    "neutrino_agent.modules.shared.http_forward",
    "neutrino_agent.modules.shared.hub_clock",
    "neutrino_agent.modules.shared.installers",
    "neutrino_agent.modules.shared.instances",
    "neutrino_agent.modules.shared.program_path",
    "neutrino_agent.modules.shared.programs",
    "neutrino_agent.modules.shared.log_tail",
    "neutrino_agent.modules.shared.loopback_port",
    "neutrino_agent.modules.shared.package",
    "neutrino_agent.modules.shared.source_fetch",
    "neutrino_agent.modules.shared.step_locks",
    "neutrino_agent.modules.shared.python_env",
    "neutrino_agent.modules.shared.record_store",
    "neutrino_agent.modules.shared.seven_zip",
    "neutrino_agent.modules.shared.subprocess_run",
    "neutrino_agent.modules.shared.system_package",
    "neutrino_agent.modules.shared.unpacked_tree",
    "neutrino_agent.modules.shared.windows_acl",
    "neutrino_agent.modules.ssh_server",
    "neutrino_agent.modules.ssh_server.config",
    "neutrino_agent.modules.ssh_server.constants",
    "neutrino_agent.modules.ssh_server.hooks",
    "neutrino_agent.modules.ssh_server.openssh_key",
    "neutrino_agent.modules.terminal",
    "neutrino_agent.modules.terminal.config",
    "neutrino_agent.modules.terminal.constants",
    "neutrino_agent.modules.terminal.runner",
    "neutrino_agent.modules.cloudcli",
    "neutrino_agent.modules.cloudcli.config",
    "neutrino_agent.modules.cloudcli.constants",
    "neutrino_agent.modules.cloudcli.hooks",
    "neutrino_agent.modules.cloudcli.npm_package",
    "neutrino_agent.modules.code_server",
    "neutrino_agent.modules.code_server.config",
    "neutrino_agent.modules.code_server.constants",
    "neutrino_agent.modules.code_server.hooks",
    "neutrino_agent.modules.codeg",
    "neutrino_agent.modules.codeg.config",
    "neutrino_agent.modules.codeg.constants",
    "neutrino_agent.modules.codeg.hooks",
    "neutrino_agent.modules.codex",
    "neutrino_agent.modules.codex.config",
    "neutrino_agent.modules.codex.constants",
    "neutrino_agent.modules.codex.hooks",
    "neutrino_agent.modules.comfyui",
    "neutrino_agent.modules.comfyui.config",
    "neutrino_agent.modules.comfyui.constants",
    "neutrino_agent.modules.comfyui.darwin_access",
    "neutrino_agent.modules.comfyui.darwin_applier",
    "neutrino_agent.modules.comfyui.forwarder",
    "neutrino_agent.modules.comfyui.idle_unload",
    "neutrino_agent.modules.comfyui.linux_access",
    "neutrino_agent.modules.comfyui.linux_applier",
    "neutrino_agent.modules.comfyui.mcp_entries",
    "neutrino_agent.modules.comfyui.mcp_wiring",
    "neutrino_agent.modules.comfyui.runner",
    "neutrino_agent.modules.comfyui.server",
    "neutrino_agent.modules.comfyui.windows_applier",
    "neutrino_agent.modules.ollama",
    "neutrino_agent.modules.ollama.config",
    "neutrino_agent.modules.ollama.constants",
    "neutrino_agent.modules.ollama.darwin_applier",
    "neutrino_agent.modules.ollama.kept_apps",
    "neutrino_agent.modules.ollama.linux_applier",
    "neutrino_agent.modules.ollama.runner",
    "neutrino_agent.modules.ollama.windows_applier",
    "neutrino_agent.modules.opencode",
    "neutrino_agent.modules.opencode.config",
    "neutrino_agent.modules.opencode.constants",
    "neutrino_agent.modules.opencode.hooks",
    "neutrino_agent.modules.claude_code",
    "neutrino_agent.modules.claude_code.config",
    "neutrino_agent.modules.claude_code.constants",
    "neutrino_agent.modules.claude_code.hooks",
    "neutrino_agent.modules.dsh",
    "neutrino_agent.modules.dsh.config",
    "neutrino_agent.modules.dsh.constants",
    "neutrino_agent.modules.dsh.hooks",
    "neutrino_agent.modules.codebuddy_code",
    "neutrino_agent.modules.codebuddy_code.config",
    "neutrino_agent.modules.codebuddy_code.constants",
    "neutrino_agent.modules.codebuddy_code.hooks",
    "neutrino_agent.modules.grok_build",
    "neutrino_agent.modules.grok_build.config",
    "neutrino_agent.modules.grok_build.constants",
    "neutrino_agent.modules.grok_build.hooks",
    "neutrino_agent.modules.minimax_code",
    "neutrino_agent.modules.minimax_code.config",
    "neutrino_agent.modules.minimax_code.constants",
    "neutrino_agent.modules.minimax_code.hooks",
    "neutrino_agent.modules.qoder_cli",
    "neutrino_agent.modules.qoder_cli.config",
    "neutrino_agent.modules.qoder_cli.constants",
    "neutrino_agent.modules.qoder_cli.hooks",
    "neutrino_agent.modules.siyuan",
    "neutrino_agent.modules.siyuan.config",
    "neutrino_agent.modules.siyuan.constants",
    "neutrino_agent.modules.siyuan.hooks",
    "neutrino_agent.modules.ayakaleaf",
    "neutrino_agent.modules.ayakaleaf.config",
    "neutrino_agent.modules.ayakaleaf.constants",
    "neutrino_agent.modules.ayakaleaf.hooks",
    "neutrino_agent.modules.hermes_webui",
    "neutrino_agent.modules.hermes_webui.config",
    "neutrino_agent.modules.hermes_webui.constants",
    "neutrino_agent.modules.hermes_webui.hooks",
    "neutrino_agent.modules.vscode",
    "neutrino_agent.modules.vscode.config",
    "neutrino_agent.modules.vscode.constants",
    "neutrino_agent.modules.vscode.hooks",
    "neutrino_agent.platforms",
    "neutrino_agent.platforms.answered_run",
    "neutrino_agent.platforms.base",
    "neutrino_agent.platforms.darwin",
    "neutrino_agent.platforms.detect",
    "neutrino_agent.platforms.linux",
    "neutrino_agent.platforms.linux_relay",
    "neutrino_agent.platforms.powershell_host",
    "neutrino_agent.platforms.win32",
    "neutrino_agent.platforms.windows",
    "neutrino_agent.platforms.windows_accounts",
    "neutrino_agent.platforms.windows_batch_logon",
    "neutrino_agent.platforms.windows_folder",
    "neutrino_agent.platforms.windows_logon",
    "neutrino_agent.platforms.windows_net",
    "neutrino_agent.platforms.windows_processes",
    "neutrino_agent.platforms.windows_relay",
    "neutrino_agent.platforms.windows_service",
    "neutrino_agent.streams",
    "neutrino_agent.streams.ai_forward",
    "neutrino_agent.streams.channel",
    "neutrino_agent.streams.connect",
    "neutrino_agent.streams.exec",
    "neutrino_agent.streams.files",
    "neutrino_agent.streams.log",
    "neutrino_agent.streams.module_command",
    "neutrino_agent.streams.package",
    "neutrino_agent.streams.shell",
    "neutrino_agent.streams.shell_session",
    "neutrino_agent.streams.windows_shell",
    "neutrino_agent.transport",
    "neutrino_agent.transport.connection",
    "neutrino_agent.transport.constants",
    "neutrino_agent.transport.control",
    "neutrino_agent.transport.process",
    "neutrino_agent.transport.records",
}


def found_modules() -> set:
    return {
        found.name
        for found in pkgutil.walk_packages(neutrino_agent.__path__, "neutrino_agent.")
    }


def test_every_module_imports():
    for name in sorted(found_modules()):
        importlib.import_module(name)


def test_the_tree_is_the_one_that_survived_the_prune():
    assert found_modules() == SURVIVING_MODULES


def test_every_module_imports_without_the_posix_only_modules():
    probe = WINDOWS_IMPORT_PROBE.format(
        names=POSIX_ONLY_MODULES, os_names=POSIX_ONLY_OS_NAMES
    )

    result = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=AGENT_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
