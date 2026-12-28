"""Reporting what each module is, and putting software on and off the machine.

The hub's state names, per module, what is wanted and the recipe resolved
for this platform, ``{runner, method, params}``. The recipe's ``runner``
chooses the runner, and an agent with no runner of that name reports the
module unsupported. :class:`ModuleEngine` observes every module it has a
runner for, named by the state or not, and derives one typed state from
three facts: whether the software is there, by the method's one presence
check, whether its unit is active, and whether the hub has configured it,
which is a root-only mark on disk. It also builds the steps a module's task
runs: the install by the recipe's method, the version switch, the
configure path and the uninstall, each step naming the step locks it takes.
A row of a module whose task runs carries the task, and reads ``queued``,
``installing`` or ``uninstalling`` while the task's plan asks for it.
:class:`ReconcileWorker` is the shared pattern: a thread woken by news, a signature that skips unchanged
inputs, an idle re-check so drift is still noticed, and per-name typed
statuses.

The engine keeps **no retry policy**: a step that failed is reported with
its code and never repeated, because deciding to try again is the hub's.
Each module's last failed step is kept on disk, one root-only file per
module beside the configured marks, so an agent that starts again reports
it as it was: ``install_failed`` for an install, ``failed`` for any other
step. The recipes it works from are already resolved for this platform, so
nothing here reads a manifest or searches a platform table either.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import dataclasses
import functools
import json
import os
import tempfile
import threading
import time

from neutrino_agent.constants import (
    AGENT_ARTIFACT_KEPT_SUFFIXES,
    AGENT_ARTIFACT_KIND_INNO,
    AGENT_ARTIFACT_KIND_UV_LOCK,
    AGENT_ARTIFACT_KIND_MSI,
    AGENT_ARTIFACT_KIND_PKG,
    AGENT_ARTIFACT_PROGRAM_KINDS,
    AGENT_CONFIGURED_DIR,
    AGENT_CONTAINER_RUNNER,
    AGENT_CONTAINERS_MODULE,
    AGENT_METHOD_AGENT,
    AGENT_METHOD_BUILTIN,
    AGENT_METHOD_CONTAINER,
    AGENT_METHOD_HUB,
    AGENT_METHOD_SYSTEM,
    AGENT_FAILURES_DIR_NAME,
    AGENT_CONTAINER_RECIPES_DIR_NAME,
    AGENT_INSTALL_MARKS_DIR_NAME,
    AGENT_MODULE_DETAILS_TTL_S,
    AGENT_MODULE_STATE_ABSENT,
    AGENT_MODULE_STATE_FAILED,
    AGENT_MODULE_STATE_INSTALL_FAILED,
    AGENT_MODULE_STATE_INSTALLED,
    AGENT_MODULE_STATE_INSTALLING,
    AGENT_MODULE_STATE_RUNNING,
    AGENT_MODULE_STATE_STOPPED,
    AGENT_MODULE_STATE_UNSUPPORTED,
    AGENT_PRESENT_WANTS,
    AGENT_STARTED_REREAD_S,
    AGENT_STARTED_WATCH_S,
    AGENT_STEP_ARTIFACT,
    AGENT_STEP_CONFIGURE,
    AGENT_STEP_PACKAGES,
    AGENT_STEP_PULL,
    AGENT_STEP_RENDER,
    AGENT_STEP_START,
    AGENT_STEP_STOP,
    AGENT_STEP_SWITCH,
    AGENT_STEP_UNINSTALL,
    AGENT_STEP_VERIFY,
    AGENT_STEP_DESKTOP,
    AGENT_STEP_REMOVE_COMPONENT,
    AGENT_STEP_REMOVE_CONFLICT,
    AGENT_STEP_REMOVE_DATA,
    AGENT_STEP_WAIT_MODULE,
    AGENT_TAKEN_OVER_KEY,
    AGENT_NEWEST_RUN_DIR_NAME,
    AGENT_CONFLICT_MARKS_DIR_NAME,
    AGENT_CONFLICT_MARK_KEY,
    AGENT_DELETE_KEY,
    AGENT_UNINSTALLED_DIR_NAME,
    AGENT_VERSIONS_DIR_NAME,
    AGENT_WANT_RUNNING,
    AGENT_WANT_STOPPED,
)
from neutrino_agent.core.version import parse_version
from neutrino_agent.exceptions import ModuleApplyError, PlatformUnsupportedError
from neutrino_agent.modules.astrbot.constants import ASTRBOT_NAME
from neutrino_agent.modules.astrbot.hooks import AstrbotHooks
from neutrino_agent.modules.ayakaleaf.constants import AYAKALEAF_NAME
from neutrino_agent.modules.ayakaleaf.hooks import AyakaleafHooks
from neutrino_agent.modules.agy.hooks import AgyHooks
from neutrino_agent.modules.claude_code.hooks import ClaudeCodeHooks
from neutrino_agent.modules.cloudcli.hooks import CloudcliHooks
from neutrino_agent.modules.dsh.hooks import DshHooks
from neutrino_agent.modules.code_server.hooks import CodeServerHooks
from neutrino_agent.modules.codebuddy_code.hooks import CodebuddyCodeHooks
from neutrino_agent.modules.openidea.hooks import OpenideaHooks
from neutrino_agent.modules.codeg.hooks import CodegHooks
from neutrino_agent.modules.codex.hooks import CodexHooks
from neutrino_agent.modules.copilot_cli.hooks import CopilotCliHooks
from neutrino_agent.modules.gitea.runner import GiteaModuleRunner
from neutrino_agent.modules.grok_build.hooks import GrokBuildHooks
from neutrino_agent.modules.grok_build_desktop.runner import (
    GrokBuildDesktopModuleRunner,
)
from neutrino_agent.modules.hermes_webui.constants import HERMES_WEBUI_NAME
from neutrino_agent.modules.gemini_cli.hooks import GeminiCliHooks
from neutrino_agent.modules.hermes_webui.hooks import HermesWebuiHooks
from neutrino_agent.modules.comfyui.runner import ComfyuiModuleRunner
from neutrino_agent.modules.minimax_code.hooks import MinimaxCodeHooks
from neutrino_agent.modules.ollama.runner import OllamaModuleRunner
from neutrino_agent.modules.kimi_code.hooks import KimiCodeHooks
from neutrino_agent.modules.opencode.hooks import OpencodeHooks
from neutrino_agent.modules.podman.container_runner import (
    CONTAINER_MODULE_HOOKS,
    ContainerModuleRunner,
)
from neutrino_agent.modules.podman.machine_runner import PodmanMachineModuleRunner
from neutrino_agent.modules.podman.runner import PodmanModuleRunner
from neutrino_agent.modules.qoder_cli.hooks import QoderCliHooks
from neutrino_agent.modules.remote_desktop.runner import RemoteDesktopModuleRunner
from neutrino_agent.modules.samba.runner import (
    SambaModuleRunner,
    SambaNativeServerRunner,
)
from neutrino_agent.modules.shared import installers
from neutrino_agent.modules.shared.base import ModuleStep
from neutrino_agent.modules.shared.instances import InstancesModuleRunner
from neutrino_agent.modules.shared.programs import ProgramsModuleRunner
from neutrino_agent.modules.podman.container_runner import recipe_images
from neutrino_agent.modules.shared import desktop_entry
from neutrino_agent.modules.shared.package import (
    all_artifacts,
    check_received,
    component_verify,
    components_of,
    desktops_of,
    drop_replaced,
    is_archive_kind,
    joiner,
    params_of,
    received_artifacts,
    remove_received,
    remove_staged,
    requires_of,
    stage_artifact,
    swap_back,
    swap_in,
    program_stamp,
    verify_commands,
    verify_detail,
    verify_passes,
    whole_recipe,
)
from neutrino_agent.modules.shared.step_locks import (
    CONTAINERS_ALONE_LOCKS,
    CONTAINERS_SHARED_LOCKS,
    PACKAGE_MANAGER_LOCKS,
    SYSTEM_ACCOUNTS_LOCKS,
    ordered,
)
from neutrino_agent.modules.pi.hooks import PiHooks
from neutrino_agent.modules.siyuan.hooks import SiyuanHooks
from neutrino_agent.modules.ssh_server.hooks import SshServerHooks
from neutrino_agent.modules.terminal.runner import TerminalModuleRunner
from neutrino_agent.modules.vs_codium.hooks import VsCodiumHooks
from neutrino_agent.modules.vscode.hooks import VscodeHooks
from neutrino_agent.modules.zcode.runner import ZcodeModuleRunner
from neutrino_agent.platforms.detect import platform_tuple

# How often to re-check inputs that have not changed. Every heartbeat wakes
# the worker, and running each module's verify command that often would keep
# a Raspberry Pi busy doing nothing.
IDLE_RECHECK_INTERVAL_S = 60

# The states in which a start's watch reads the row again.
STARTED_REREAD_STATES = (AGENT_MODULE_STATE_STOPPED, AGENT_MODULE_STATE_INSTALLED)

# The methods whose presence check is the recipe's ``verify`` command.
VERIFIED_METHODS = (AGENT_METHOD_SYSTEM, AGENT_METHOD_HUB)
# The methods an install runs by; ``agent`` takes no operation.
INSTALLED_METHODS = (
    AGENT_METHOD_BUILTIN,
    AGENT_METHOD_SYSTEM,
    AGENT_METHOD_HUB,
    AGENT_METHOD_CONTAINER,
)

# The programs run as a person's account, each the shared runner with the
# module's own hooks.
VscodeModuleRunner = functools.partial(InstancesModuleRunner, hooks_class=VscodeHooks)
VsCodiumModuleRunner = functools.partial(
    InstancesModuleRunner, hooks_class=VsCodiumHooks
)
CodeServerModuleRunner = functools.partial(
    InstancesModuleRunner, hooks_class=CodeServerHooks
)
CloudcliModuleRunner = functools.partial(
    InstancesModuleRunner, hooks_class=CloudcliHooks
)
CodegModuleRunner = functools.partial(InstancesModuleRunner, hooks_class=CodegHooks)
SiyuanModuleRunner = functools.partial(InstancesModuleRunner, hooks_class=SiyuanHooks)
DshModuleRunner = functools.partial(InstancesModuleRunner, hooks_class=DshHooks)
CodebuddyCodeModuleRunner = functools.partial(
    InstancesModuleRunner, hooks_class=CodebuddyCodeHooks
)
KimiCodeModuleRunner = functools.partial(
    InstancesModuleRunner, hooks_class=KimiCodeHooks
)
OpenideaModuleRunner = functools.partial(
    InstancesModuleRunner, hooks_class=OpenideaHooks
)
SshServerModuleRunner = functools.partial(
    InstancesModuleRunner, hooks_class=SshServerHooks
)
# The command line programs, each the shared runner with the module's own
# hooks.
ClaudeCodeModuleRunner = functools.partial(
    ProgramsModuleRunner, hooks_class=ClaudeCodeHooks
)
CodexModuleRunner = functools.partial(ProgramsModuleRunner, hooks_class=CodexHooks)
OpencodeModuleRunner = functools.partial(
    ProgramsModuleRunner, hooks_class=OpencodeHooks
)
GrokBuildModuleRunner = functools.partial(
    ProgramsModuleRunner, hooks_class=GrokBuildHooks
)
MinimaxCodeModuleRunner = functools.partial(
    ProgramsModuleRunner, hooks_class=MinimaxCodeHooks
)
QoderCliModuleRunner = functools.partial(
    ProgramsModuleRunner, hooks_class=QoderCliHooks
)
CopilotCliModuleRunner = functools.partial(
    ProgramsModuleRunner, hooks_class=CopilotCliHooks
)
GeminiCliModuleRunner = functools.partial(
    ProgramsModuleRunner, hooks_class=GeminiCliHooks
)
PiModuleRunner = functools.partial(ProgramsModuleRunner, hooks_class=PiHooks)
AgyModuleRunner = functools.partial(ProgramsModuleRunner, hooks_class=AgyHooks)
# The container modules with hooks of their own, which the container runner
# reads by module name.
CONTAINER_MODULE_HOOKS[HERMES_WEBUI_NAME] = HermesWebuiHooks
CONTAINER_MODULE_HOOKS[AYAKALEAF_NAME] = AyakaleafHooks
CONTAINER_MODULE_HOOKS[ASTRBOT_NAME] = AstrbotHooks

# The states a kept failure reads as: an install's, and every other step's.
FAILURE_STATES = (AGENT_MODULE_STATE_INSTALL_FAILED, AGENT_MODULE_STATE_FAILED)
# The suffix of the file one module's failure is kept in.
FAILURE_SUFFIX = ".json"
# The artifacts the system's own installer, or the package's own, puts on
# the machine: another version replaces them by an uninstall and an install.
SYSTEM_INSTALLED_KINDS = (
    AGENT_ARTIFACT_KIND_MSI,
    AGENT_ARTIFACT_KIND_PKG,
    AGENT_ARTIFACT_KIND_INNO,
)

# The data kinds that hold what a module made, beside the accounts it made.
DATA_HELD_KINDS = ("data", "account_data")
# The states a row reports its data paths in: those of software on the
# machine, which an uninstall takes off.
DATA_REPORTED_STATES = (
    AGENT_MODULE_STATE_INSTALLED,
    AGENT_MODULE_STATE_STOPPED,
    AGENT_MODULE_STATE_RUNNING,
    AGENT_MODULE_STATE_FAILED,
)


class ReconcileWorker:
    """A background reconcile loop that skips inputs it has already seen."""

    def __init__(self, *, log=print, on_change=None):
        """
        Args:
            log: Callable used for progress messages; defaults to printing,
                which systemd captures into the journal.
            on_change: Called whenever a name's status changes. The agent
                uses it to beat straight away: a step that takes three
                seconds would otherwise begin and end between two
                heartbeats, and nobody watching would ever see it running.
        """
        self._log = log
        self._on_change = on_change
        self._lock = threading.Lock()
        self._statuses: dict = {}
        self._signature = ""
        self._checked_at = 0.0
        self._wakeup = threading.Event()
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def report(self) -> dict:
        """The per-name statuses, each ``{"state", "code", "params", ...}``."""
        with self._lock:
            return {name: dict(value) for name, value in self._statuses.items()}

    def _run(self) -> None:
        while True:
            self._wakeup.wait()
            self._wakeup.clear()
            try:
                self._reconcile()
            except Exception as error:  # noqa: BLE001 - the loop must survive
                self._log(f"reconcile crashed: {error}")

    def _reconcile(self) -> None:
        raise NotImplementedError

    def _is_stale(self, signature: str) -> bool:
        """Whether these inputs need work: changed, or idle long enough.

        Call under the worker's own lock.

        Args:
            signature: A stable serialization of the current inputs.

        Returns:
            True when a pass should run.
        """
        is_stale = (
            signature != self._signature
            or time.monotonic() - self._checked_at > IDLE_RECHECK_INTERVAL_S
        )
        self._signature = signature
        if is_stale:
            self._checked_at = time.monotonic()
        return is_stale

    def _publish(self, name: str, status: dict) -> None:
        """Record one name's status, and say so if it is news."""
        with self._lock:
            is_news = self._statuses.get(name) != status
            self._statuses[name] = status
        if is_news and self._on_change is not None:
            self._on_change()

    def _keep_only(self, names) -> None:
        """Drop statuses for names no longer in play."""
        with self._lock:
            self._statuses = {
                name: value for name, value in self._statuses.items() if name in names
            }


class ModuleEngine(ReconcileWorker):
    """Observes every module this machine has a runner for, and moves software."""

    def __init__(
        self,
        *,
        platform,
        log=print,
        on_change=None,
        configured_dir="",
        failures_dir="",
        versions_dir="",
    ):
        """
        Args:
            platform: The machine's platform, behind the contract.
            log: Callable used for progress messages.
            on_change: Called whenever a module's state changes.
            configured_dir: Where the configured marks live; empty is the
                machine's own directory.
            failures_dir: Where each module's last failed step is kept;
                empty is beside the configured marks.
            versions_dir: Where each ``hub`` module's installed version is
                kept; empty is beside the configured marks.
        """
        # The state's modules section as the hub last sent it, by name:
        # ``{"want", "config", "install"}`` each.
        self._wanted: dict = {}
        self._configured_dir = configured_dir or AGENT_CONFIGURED_DIR
        self._failures_dir = failures_dir or os.path.join(
            os.path.dirname(self._configured_dir), AGENT_FAILURES_DIR_NAME
        )
        self._versions_dir = versions_dir or os.path.join(
            os.path.dirname(self._configured_dir), AGENT_VERSIONS_DIR_NAME
        )
        self._install_marks_dir = os.path.join(
            os.path.dirname(self._configured_dir), AGENT_INSTALL_MARKS_DIR_NAME
        )
        self._uninstalled_dir = os.path.join(
            os.path.dirname(self._configured_dir), AGENT_UNINSTALLED_DIR_NAME
        )
        self._container_recipes_dir = os.path.join(
            os.path.dirname(self._configured_dir), AGENT_CONTAINER_RECIPES_DIR_NAME
        )
        # Module name to the recipe kept for it, for each container module a
        # state named present, until its uninstall took.
        self._kept_recipes: dict = {}
        self._newest_run_dir = os.path.join(
            os.path.dirname(self._configured_dir), AGENT_NEWEST_RUN_DIR_NAME
        )
        self._conflict_marks_dir = os.path.join(
            os.path.dirname(self._configured_dir), AGENT_CONFLICT_MARKS_DIR_NAME
        )
        self._platform_tuple = platform_tuple()
        # The line sink of the task running on each thread.
        self._lines = threading.local()
        # A runner logs while it is made (the file share's fence that did not
        # load), so the log is set before the runners are.
        self._log = log
        # Module name to its task's overlay on the row, ``{"task", "state",
        # "wait"}``; ``state`` empty while the row reads what the machine shows.
        self._task_rows: dict = {}
        # Module name to its last failed step, ``{"state", "code",
        # "params"}``, as kept on disk.
        self._failures: dict = {}
        # Module name to the detail of the read that last failed, logged once.
        self._verify_failures: dict = {}
        # Each verify command that passed, by command, with the program file
        # it runs as it stood then. A command whose program is unchanged
        # passes again without running.
        self._verified: dict = {}
        self._verified_lock = threading.Lock()
        self._details_at = 0.0
        self._read_serial = 0
        self._landed_reads: dict = {}
        # The modules this agent applies the hub's configuration to, by
        # name; each also answers its own verbs. A platform that installs no
        # package has a runner only for what the system itself carries and
        # what the hub's cache sends: every other module the state names
        # reads as unsupported there.
        kinds = []
        if "packages" in platform.capabilities:
            kinds = [
                SambaModuleRunner,
                GiteaModuleRunner,
                OllamaModuleRunner,
                ComfyuiModuleRunner,
                PodmanModuleRunner,
                VscodeModuleRunner,
                VsCodiumModuleRunner,
                CodeServerModuleRunner,
                CloudcliModuleRunner,
                CodegModuleRunner,
                DshModuleRunner,
                CodebuddyCodeModuleRunner,
                KimiCodeModuleRunner,
                ClaudeCodeModuleRunner,
                CodexModuleRunner,
                OpencodeModuleRunner,
                GrokBuildModuleRunner,
                MinimaxCodeModuleRunner,
                QoderCliModuleRunner,
                CopilotCliModuleRunner,
                GeminiCliModuleRunner,
                PiModuleRunner,
                AgyModuleRunner,
                GrokBuildDesktopModuleRunner,
                ZcodeModuleRunner,
                OpenideaModuleRunner,
                SiyuanModuleRunner,
            ]
        else:
            if "smb_server" in platform.capabilities:
                kinds.append(SambaNativeServerRunner)
            if "hub_packages" in platform.capabilities:
                kinds.append(GiteaModuleRunner)
                kinds.append(OllamaModuleRunner)
                kinds.append(ComfyuiModuleRunner)
                kinds.append(VscodeModuleRunner)
                kinds.append(VsCodiumModuleRunner)
                if platform.os_name == "darwin":
                    kinds.append(CodeServerModuleRunner)
                kinds.append(CloudcliModuleRunner)
                kinds.append(CodegModuleRunner)
                kinds.append(DshModuleRunner)
                kinds.append(CodebuddyCodeModuleRunner)
                kinds.append(KimiCodeModuleRunner)
                kinds.append(ClaudeCodeModuleRunner)
                kinds.append(CodexModuleRunner)
                kinds.append(OpencodeModuleRunner)
                kinds.append(GrokBuildModuleRunner)
                kinds.append(MinimaxCodeModuleRunner)
                kinds.append(QoderCliModuleRunner)
                kinds.append(CopilotCliModuleRunner)
                kinds.append(GeminiCliModuleRunner)
                kinds.append(PiModuleRunner)
                kinds.append(AgyModuleRunner)
                kinds.append(GrokBuildDesktopModuleRunner)
                kinds.append(ZcodeModuleRunner)
                kinds.append(OpenideaModuleRunner)
                kinds.append(SiyuanModuleRunner)
                if platform.os_name in ("windows", "darwin"):
                    kinds.append(PodmanMachineModuleRunner)
        kinds.append(TerminalModuleRunner)
        kinds.append(RemoteDesktopModuleRunner)
        kinds.append(SshServerModuleRunner)
        self._module_runners = {}
        self._runners_by_name = {}
        for kind in kinds:
            runner = kind(platform=platform, log=self._collect, publish=self._publish)
            self._module_runners[runner.name] = runner
            self._runners_by_name[runner.runner] = runner
        self._platform = platform
        # One runner per container module the state has named, by module
        # name, each reaching Podman through the Containers runner.
        self._container_runners: dict = {}
        # The watch of each container module read again after its start task,
        # by module name.
        self._start_watches: dict = {}
        # Asks for a configure task of a module, by name; None asks nobody.
        self._configure_asker = None
        self._failures = self._read_failures()
        super().__init__(log=log, on_change=on_change)
        self._take_kept_recipes()

    @property
    def module_runners(self) -> dict:
        """The runners that apply configuration, by module name, container modules' among them."""
        with self._lock:
            return {**self._module_runners, **self._container_runners}

    def runner_of(self, name: str):
        """The runner of one module as the engine holds it now.

        A container module's runner is made when a state first names the
        module, so a caller looks it up each time it needs it.

        Args:
            name: The module name.

        Returns:
            The runner, or None for a module this agent runs none of.
        """
        return self.module_runners.get(name)

    def container_runners(self) -> dict:
        """The runners of the container modules the state has named, by module name.

        Returns:
            A copy of the map.
        """
        with self._lock:
            return dict(self._container_runners)

    @property
    def platform_tuple(self) -> dict:
        """This machine's platform tuple, for the report."""
        return self._platform_tuple

    def report(self) -> dict:
        """The per-module statuses, read again when stale.

        Returns:
            ``{name: {"state", "is_active", "code", "params", "details"}}``.
        """
        if time.monotonic() - self._details_at > AGENT_MODULE_DETAILS_TTL_S:
            self._wakeup.set()
        return super().report()

    def take_state(self, modules: dict, source_sets: "dict | None" = None) -> None:
        """Take the modules section of the hub's state, and observe against it.

        Each module's runner is handed its recipe and its configuration, a
        container module getting its runner the first time the state names
        it, and every runner the state's source sets. A container module
        named with a present want has its recipe kept. The failure and the
        install mark kept for a module the state no longer names are deleted,
        and an empty state deletes every uninstalled mark.

        Args:
            modules: ``{name: {"want", "config", "install"}}``; empty when
                the machine belongs to no hub.
            source_sets: The state's ``source_sets`` section; None is none.
        """
        with self._lock:
            self._wanted = {
                name: dict(entry)
                for name, entry in modules.items()
                if isinstance(entry, dict)
            }
            wanted = dict(self._wanted)
            dropped = [name for name in self._failures if name not in self._wanted]
            for name, entry in wanted.items():
                self._add_container_runner(name, _recipe_of(entry))
            runners = {**self._module_runners, **self._container_runners}
        sets = dict(source_sets) if isinstance(source_sets, dict) else {}
        for runner in runners.values():
            runner.take_source_sets(sets)
        for name, entry in wanted.items():
            recipe = _recipe_of(entry)
            runner = self._runner_for(name, recipe)
            if runner is not None:
                runner.take_recipe(recipe)
                config = entry.get("config")
                runner.take_config(dict(config) if isinstance(config, dict) else {})
            if (
                recipe.get("runner") == AGENT_CONTAINER_RUNNER
                and _want_of(entry) in AGENT_PRESENT_WANTS
            ):
                self._keep_recipe(name, recipe)
        for name in dropped:
            self.record_failure(name, None)
        self._clear_install_marks_except(wanted)
        if not wanted:
            self._clear_uninstalled_marks()
        self._wakeup.set()

    def is_installed(
        self, name: str, entry: "dict | None" = None, *, is_any: bool = False
    ) -> bool:
        """Whether one module's software is on this machine, checked now.

        Args:
            name: The module name.
            entry: The state's entry whose recipe is checked; None takes the
                latest state's.
            is_any: Whether one component of a module of several components
                is enough, of every component its recipe names.

        Returns:
            True when the method's presence check passes; False for a module
            this agent has no runner for or cannot read.
        """
        recipe = _recipe_of(entry if entry is not None else self._wanted_of(name))
        if is_any:
            recipe = whole_recipe(recipe)
        runner = self._runner_for(name, recipe)
        if runner is None:
            return False
        try:
            return self._is_present(runner, recipe, is_any=is_any)
        except Exception:  # noqa: BLE001 - an unreadable module is not installed
            return False

    def is_install_owed(self, name: str, entry: dict) -> bool:
        """Whether one module's runner lacks a part its install adds, checked now.

        Args:
            name: The module name.
            entry: The state's entry the task plans from.

        Returns:
            True when the runner says its install is owed although the
            presence check passes, as Containers' does with no machine image
            kept on Windows and macOS and no ``runc`` on Linux; False for a
            module this agent has no runner for or cannot read.
        """
        recipe = _recipe_of(entry)
        runner = self._runner_for(name, recipe)
        if runner is None:
            return False
        try:
            return bool(runner.is_install_owed(recipe))
        except Exception:  # noqa: BLE001 - an unreadable module owes nothing
            return False

    def is_configured(self, name: str) -> bool:
        """Whether the hub's configuration was ever applied to one module.

        Args:
            name: The module name.

        Returns:
            True while the module's mark stands.
        """
        return os.path.isfile(os.path.join(self._configured_dir, name))

    def mark_configured(self, name: str) -> None:
        """Record that the hub's configuration applied to one module.

        Args:
            name: The module name.

        Raises:
            OSError: When the mark cannot be written.
        """
        os.makedirs(self._configured_dir, mode=0o700, exist_ok=True)
        path = os.path.join(self._configured_dir, name)
        with open(path, "a", encoding="utf-8"):
            pass
        os.chmod(path, 0o600)

    def clear_configured(self, name: str) -> None:
        """Forget that the hub ever configured one module.

        Args:
            name: The module name.
        """
        with contextlib.suppress(OSError):
            os.unlink(os.path.join(self._configured_dir, name))

    def keep_install_mark(self, name: str) -> None:
        """Record that one module's task ran an install step.

        A name that is not one plain file name keeps nothing.

        Args:
            name: The module name.

        Raises:
            OSError: When the mark cannot be written.
        """
        if not _is_plain(name):
            return
        os.makedirs(self._install_marks_dir, mode=0o700, exist_ok=True)
        path = os.path.join(self._install_marks_dir, name)
        with open(path, "a", encoding="utf-8"):
            pass
        os.chmod(path, 0o600)

    def has_install_mark(self, name: str) -> bool:
        """Whether a task of one module ran an install step and no task of it ended since.

        Args:
            name: The module name.

        Returns:
            True while the module's mark stands, across a restart.
        """
        return os.path.isfile(os.path.join(self._install_marks_dir, name))

    def clear_install_mark(self, name: str) -> None:
        """Forget that a task of one module ran an install step.

        Args:
            name: The module name.
        """
        with contextlib.suppress(OSError):
            os.unlink(os.path.join(self._install_marks_dir, name))

    def record_failure(self, name: str, failure: "dict | None") -> None:
        """Keep how one module's last step failed, on disk, or delete it.

        A name that is not one plain file name keeps nothing.

        Args:
            name: The module name.
            failure: ``{"state", "code", "params"}``, ``state`` being
                ``install_failed`` or ``failed``; None when the step took.
        """
        if not _is_plain(name):
            return
        kept = _failure(failure) if failure else None
        with self._lock:
            if self._failures.get(name) == kept:
                return
            if kept is None:
                self._failures.pop(name, None)
            else:
                self._failures[name] = kept
        self._write_failure(name, kept)

    def is_install_failed(self, name: str) -> bool:
        """Whether one module's last install failed and nothing replaced it.

        Args:
            name: The module name.

        Returns:
            True while its kept failure reads ``install_failed``.
        """
        with self._lock:
            failure = self._failures.get(name) or {}
        return failure.get("state") == AGENT_MODULE_STATE_INSTALL_FAILED

    def is_data_remove_failed(self, name: str) -> bool:
        """Whether one module's last ``remove_data`` step failed and nothing replaced it.

        Args:
            name: The module name.

        Returns:
            True while its kept failure names that step.
        """
        with self._lock:
            failure = self._failures.get(name) or {}
        return _is_data_failure(failure)

    def publish_task(self, name: str, task: dict, state: str, wait: dict) -> None:
        """Put one module's task on its row.

        A kept failure stays off the row while the task runs, so a module
        with one is read again when its task starts.

        Args:
            name: The module name.
            task: The task's row, ``{steps, index, wait, is_running}``.
            state: ``queued``, ``installing`` or ``uninstalling`` while the
                task's plan has the row read it; empty keeps the state the
                machine shows.
            wait: The wait a ``queued`` or ``installing`` row carries as its
                code, ``{code, params}``; empty for none.
        """
        with self._lock:
            previous = (self._task_rows.get(name) or {}).get("task") or {}
            was_transient = bool((self._task_rows.get(name) or {}).get("state"))
            was_running = self._is_task_running(name)
            self._task_rows[name] = {
                "task": dict(task),
                "state": state,
                "wait": dict(wait),
            }
            status = self._statuses.get(name)
            is_failure_hidden = (
                self._is_task_running(name)
                and not was_running
                and name in self._failures
            )
            is_start_ended = (
                was_running
                and not self._is_task_running(name)
                and _has_step(task, AGENT_STEP_START)
            )
            is_start_passed = (
                _running_step(previous) == AGENT_STEP_START
                and bool(task.get("is_running"))
                and _running_step(task) != AGENT_STEP_START
            )
        if state:
            self._publish_observed(name, _typed(state))
        elif was_transient or is_failure_hidden:
            self.refresh_one(name)
        elif status is not None:
            self._publish_observed(name, dict(status))
        if is_start_passed:
            threading.Thread(target=self.refresh_one, args=(name,), daemon=True).start()
        if is_start_ended:
            self._watch_start(name)

    def set_configure_asker(self, asker) -> None:
        """Let every runner ask for a configure task of its own module.

        Args:
            asker: Called with a module's name; asks for a configure task
                of it. A container module's runner made later takes it too.
        """
        with self._lock:
            self._configure_asker = asker
            runners = {**self._module_runners, **self._container_runners}
        for name, runner in runners.items():
            runner.bind_configure_asker(functools.partial(asker, name))

    def set_line_sink(self, on_line) -> None:
        """Hand the lines the runners log on this thread to a task's stream.

        Args:
            on_line: Called with each line; None hands them to nobody.
        """
        self._lines.on_line = on_line

    def refresh_now(self) -> None:
        """Report every module again from what is true right now."""
        self._refresh(is_forced=True)

    def refresh_one(self, name: str) -> None:
        """Report one module again from what is true right now.

        Args:
            name: The module name.
        """
        with self._lock:
            observed = self._observed()
        if name in observed:
            self._read_and_publish(name, observed[name])

    def _watch_start(self, name: str) -> None:
        """Read one module again while it reads stopped or installed after its start task.

        The row is read every :data:`AGENT_STARTED_REREAD_S` for
        :data:`AGENT_STARTED_WATCH_S`, on a thread of its own, until it reads
        another state, a task of the module runs or a later start's watch
        replaces this one.

        Args:
            name: The module name.
        """
        watch = object()
        with self._lock:
            self._start_watches[name] = watch
        threading.Thread(
            target=self._run_start_watch, args=(name, watch), daemon=True
        ).start()

    def _run_start_watch(self, name: str, watch: object) -> None:
        """The thread of one start's watch."""
        deadline = time.monotonic() + AGENT_STARTED_WATCH_S
        while time.monotonic() < deadline:
            time.sleep(AGENT_STARTED_REREAD_S)
            with self._lock:
                is_replaced = self._start_watches.get(name) is not watch
                is_tasked = self._is_task_running(name)
                state = (self._statuses.get(name) or {}).get("state")
            if is_replaced or is_tasked or state not in STARTED_REREAD_STATES:
                break
            self.refresh_one(name)
        with self._lock:
            if self._start_watches.get(name) is watch:
                del self._start_watches[name]

    def install_steps(self, name: str, entry: dict) -> list:
        """The steps that put one module's software on the machine, by its recipe's method.

        Args:
            name: The module name.
            entry: The state's entry the task plans from.

        Returns:
            :class:`ModuleStep` each, with the runner's own changes:
            ``wait_module {module}`` per module the recipe requires, then
            ``packages`` for a ``system`` recipe and a ``hub`` recipe that
            names system packages, ``artifact {name}`` per artifact a
            ``hub`` recipe receives, then ``verify``, then ``desktop
            {component}`` per chosen component with a shortcut; a
            ``container`` recipe's ``pull {image}`` per image, ``verify``
            and ``render``. A recipe of several components receives no
            artifact already in place: one whose kept digest is the
            recipe's and whose component's ``verify`` passes.
        """
        recipe = _recipe_of(entry)
        runner = self._runner_for(name, recipe)
        method = str(recipe.get("method", "") or "")
        if runner is None or method not in INSTALLED_METHODS:
            return [self._refused_step(name, recipe, runner)]
        if method == AGENT_METHOD_CONTAINER:
            steps = [
                ModuleStep(
                    name=AGENT_STEP_PULL,
                    params={"image": image["name"]},
                    run=functools.partial(self._run_pull, runner, image),
                    locks=CONTAINERS_SHARED_LOCKS,
                    failed_state=AGENT_MODULE_STATE_INSTALL_FAILED,
                    error_code="install_failed",
                )
                for image in recipe_images(recipe)
            ]
            steps.append(
                self._verify_step(name, runner, recipe, CONTAINERS_SHARED_LOCKS)
            )
            steps.append(
                ModuleStep(
                    name=AGENT_STEP_RENDER,
                    run=_render_containers,
                    failed_state=AGENT_MODULE_STATE_INSTALL_FAILED,
                    error_code="install_failed",
                )
            )
        else:
            params = params_of(recipe)
            steps = []
            if (
                method == AGENT_METHOD_SYSTEM
                or params.get("packages")
                or params.get("pre_install")
            ):
                steps.append(
                    ModuleStep(
                        name=AGENT_STEP_PACKAGES,
                        run=functools.partial(self._run_packages, runner, recipe),
                        locks=PACKAGE_MANAGER_LOCKS,
                        failed_state=AGENT_MODULE_STATE_INSTALL_FAILED,
                        error_code="install_failed",
                    )
                )
            if method == AGENT_METHOD_HUB:
                steps += [
                    ModuleStep(
                        name=AGENT_STEP_ARTIFACT,
                        params={"name": str(artifact.get("name", "") or "")},
                        run=functools.partial(
                            self._run_artifact, runner, recipe, dict(artifact)
                        ),
                        locks=_installer_locks([artifact]),
                        failed_state=AGENT_MODULE_STATE_INSTALL_FAILED,
                        error_code="install_failed",
                    )
                    for artifact in self._owed_artifacts(name, runner, recipe)
                ]
            steps.append(self._verify_step(name, runner, recipe, ()))
            steps += self._desktop_steps(name, runner, recipe)
        waits = self._wait_module_steps(recipe, AGENT_MODULE_STATE_INSTALL_FAILED)
        return waits + self._with_runner_locks(
            runner, runner.install_steps(recipe, steps)
        )

    def switch_steps(self, name: str, entry: dict) -> list:
        """The one ``switch {version}`` step that puts the recipe's version in place of the one installed.

        Args:
            name: The module name.
            entry: The state's entry the task plans from.

        Returns:
            The step, under ``package_manager`` when an artifact is an msi
            or a pkg.
        """
        recipe = _recipe_of(entry)
        runner = self._runner_for(name, recipe)
        step = ModuleStep(
            name=AGENT_STEP_SWITCH,
            params={"version": str(params_of(recipe).get("version", "") or "")},
            run=functools.partial(self._run_switch, name, dict(entry)),
            locks=_installer_locks(received_artifacts(recipe)),
            error_code="version_switch_failed",
        )
        return self._with_runner_locks(runner, [step])

    def component_removal_steps(self, name: str, entry: dict) -> list:
        """The ``remove_component {component}`` steps of each component installed and no longer chosen.

        Args:
            name: The module name.
            entry: The state's entry the task plans from.

        Returns:
            One step per component an artifact of which the kept version
            names and the recipe's ``components`` does not, in the
            recipe's order, under ``package_manager`` where one of its
            artifacts is an msi or a pkg; empty for a module of one
            component or a module this agent has no runner for.
        """
        recipe = _recipe_of(entry)
        runner = self._runner_for(name, recipe)
        chosen = components_of(recipe)
        if runner is None or chosen is None:
            return []
        steps = []
        for component in self._kept_components(name, recipe):
            if component in chosen:
                continue
            artifacts = [
                artifact
                for artifact in all_artifacts(recipe)
                if artifact.get("component") == component
            ]
            steps.append(
                ModuleStep(
                    name=AGENT_STEP_REMOVE_COMPONENT,
                    params={"component": component},
                    run=functools.partial(
                        self._run_remove_component, name, runner, recipe, component
                    ),
                    locks=_installer_locks(artifacts),
                    error_code="uninstall_failed",
                )
            )
        return self._with_runner_locks(runner, steps)

    def configure_steps(self, name: str, entry: dict, want: str) -> list:
        """The steps that apply one module's configuration and settle its unit.

        Args:
            name: The module name.
            entry: The state's entry the task plans from.
            want: ``running`` or ``stopped``.

        Returns:
            Under ``running``, ``wait_module {module}`` per module the recipe
            requires. Then ``configure``, then ``start`` under ``running`` and
            ``stop`` under ``stopped``, with the runner's own changes; a
            container module's ``start`` and ``stop`` take ``containers``
            shared.
        """
        recipe = _recipe_of(entry)
        runner = self._runner_for(name, recipe)
        config = entry.get("config")
        config = dict(config) if isinstance(config, dict) else {}
        is_container = str(recipe.get("method", "") or "") == AGENT_METHOD_CONTAINER
        unit_locks = CONTAINERS_SHARED_LOCKS if is_container else ()
        steps = [
            ModuleStep(
                name=AGENT_STEP_CONFIGURE,
                run=functools.partial(_run_apply, runner, config),
            )
        ]
        if want == AGENT_WANT_RUNNING:
            steps.append(
                ModuleStep(
                    name=AGENT_STEP_START,
                    run=functools.partial(_run_start, runner),
                    locks=unit_locks,
                )
            )
        elif want == AGENT_WANT_STOPPED:
            steps.append(
                ModuleStep(
                    name=AGENT_STEP_STOP,
                    run=functools.partial(_run_stop, runner),
                    locks=unit_locks,
                )
            )
        planned = self._with_runner_locks(
            runner, runner.configure_steps(config, want, steps)
        )
        if want != AGENT_WANT_RUNNING:
            return planned
        version = str(params_of(recipe).get("version", "") or "")
        planned = [
            (
                dataclasses.replace(
                    step,
                    run=functools.partial(self._run_noted, name, version, step.run),
                )
                if step.name == AGENT_STEP_CONFIGURE
                else step
            )
            for step in planned
        ]
        return self._wait_module_steps(recipe, AGENT_MODULE_STATE_FAILED) + planned

    def check_steps(self, name: str, entry: dict) -> list:
        """The one step of a module taken over: ``configure``, which checks the configuration and writes nothing.

        Args:
            name: The module name.
            entry: The state's entry the task plans from, which carries
                ``is_taken_over``.

        Returns:
            The ``configure`` step, which runs the runner's ``validate``,
            with the locks the runner adds to its ``configure``.
        """
        recipe = _recipe_of(entry)
        runner = self._runner_for(name, recipe)
        config = entry.get("config")
        config = dict(config) if isinstance(config, dict) else {}
        step = ModuleStep(
            name=AGENT_STEP_CONFIGURE,
            run=functools.partial(self._run_check, name, runner, config),
        )
        return self._with_runner_locks(runner, [step])

    def uninstall_steps(self, name: str, entry: dict) -> list:
        """The ``uninstall`` step that takes one module's software off the machine, then ``remove_data``.

        The configuration the hub wrote and the configured mark go with it;
        the module's data goes in a ``remove_data`` step only where the
        entry's ``delete`` names it. On software the
        recipe's check does not find, what an earlier install left, a part
        that fails is logged and the check afterwards is the outcome.

        Args:
            name: The module name.
            entry: The state's entry the task plans from.

        Returns:
            The steps: ``uninstall`` under ``package_manager`` for a recipe
            that removes system packages, an msi or a pkg, and
            ``containers`` alone for a container module, with the runner's
            own changes; then ``remove_data`` while the entry names
            ``delete``.
        """
        recipe = _recipe_of(entry)
        runner = self._runner_for(name, recipe)
        method = str(recipe.get("method", "") or "")
        if method == AGENT_METHOD_CONTAINER:
            locks = CONTAINERS_ALONE_LOCKS
        elif method == AGENT_METHOD_SYSTEM:
            locks = PACKAGE_MANAGER_LOCKS
        else:
            locks = _installer_locks(received_artifacts(recipe))
        step = ModuleStep(
            name=AGENT_STEP_UNINSTALL,
            run=functools.partial(self._run_uninstall, name, dict(entry)),
            locks=locks,
            error_code="uninstall_failed",
        )
        if runner is None:
            return [step]
        steps = runner.uninstall_steps(recipe, [step])
        delete = entry.get(AGENT_DELETE_KEY)
        if isinstance(delete, list) and delete:
            steps.append(
                ModuleStep(
                    name=AGENT_STEP_REMOVE_DATA,
                    run=functools.partial(
                        self._run_remove_data, name, runner, [str(i) for i in delete]
                    ),
                    locks=(
                        SYSTEM_ACCOUNTS_LOCKS
                        if method != AGENT_METHOD_CONTAINER
                        else CONTAINERS_SHARED_LOCKS
                    ),
                    error_code="data_remove_failed",
                )
            )
        return self._with_runner_locks(runner, steps)

    def data_paths_of(self, name: str, entry: "dict | None") -> list:
        """The data one module holds, as its runner reads it.

        Args:
            name: The module name.
            entry: The state's entry, None when the state names it not.

        Returns:
            ``{id, kind, path, account}`` each; empty when the read fails.
        """
        recipe = _recipe_of(entry) if entry is not None else self._kept_recipe(name)
        runner = self._runner_for(name, recipe)
        if runner is None:
            return []
        try:
            held = runner.data_paths()
        except Exception as error:  # noqa: BLE001 - a read that fails reads as none
            self._log(f"{name}: the data read failed: {error}"[:500])
            return []
        return [dict(path) for path in held if isinstance(path, dict)]

    def _run_remove_data(self, name: str, runner, ids: list, context) -> None:
        """Delete the data paths an uninstall named, after the software went.

        An id the module does not report now is gone already, and nothing
        but a path the module reports is ever deleted.

        Raises:
            OSError: Naming what could not be deleted.
        """
        held = {str(path.get("id", "")): path for path in runner.data_paths()}
        chosen = []
        for path_id in ids:
            if path_id not in held:
                self._log(f"{name}: nothing named {path_id[:100]} to delete")
                continue
            chosen.append(held[path_id])
        runner.remove_data(chosen)
        if not _holds_data(runner):
            self._forget_newest_run(name)

    def conflict_of(self, name: str, entry: "dict | None") -> dict:
        """A person's copy one module cannot run beside, as its runner reads it.

        Args:
            name: The module name.
            entry: The state's entry, None when the state names it not.

        Returns:
            ``{name, version, source}``; empty for none, or when the read
            fails.
        """
        recipe = _recipe_of(entry) if entry is not None else self._kept_recipe(name)
        runner = self._runner_for(name, recipe)
        if runner is None:
            return {}
        try:
            held = runner.conflict()
        except Exception as error:  # noqa: BLE001 - a read that fails reads as none
            self._log(f"{name}: the conflict read failed: {error}"[:500])
            return {}
        return dict(held) if isinstance(held, dict) else {}

    def is_conflict_mark_new(self, name: str, mark: str) -> bool:
        """Whether a conflict mark is one the module has not acted on.

        Args:
            name: The module name.
            mark: The mark the state's entry carries.

        Returns:
            True for a mark other than the one kept.
        """
        if not mark or not _is_plain(name):
            return False
        try:
            with open(
                os.path.join(self._conflict_marks_dir, name), encoding="utf-8"
            ) as stream:
                return stream.read().strip() != mark
        except OSError:
            return True

    def conflict_steps(self, name: str, entry: dict) -> list:
        """The one ``remove_conflict`` step that removes a person's copy, the press's mark kept once it ran.

        Args:
            name: The module name.
            entry: The state's entry the task plans from.

        Returns:
            The step, under ``package_manager`` and ``system_accounts``
            alone, with the runner's own changes; empty for a module with
            no runner.
        """
        runner = self._runner_for(name, _recipe_of(entry))
        if runner is None:
            return []
        step = ModuleStep(
            name=AGENT_STEP_REMOVE_CONFLICT,
            run=functools.partial(
                self._run_remove_conflict,
                name,
                runner,
                str(entry.get(AGENT_CONFLICT_MARK_KEY, "") or ""),
            ),
            locks=PACKAGE_MANAGER_LOCKS + SYSTEM_ACCOUNTS_LOCKS,
            error_code="conflict_remove_failed",
        )
        return self._with_runner_locks(runner, [step])

    def _run_remove_conflict(self, name: str, runner, mark: str, context) -> None:
        """Remove the person's copy and keep the mark the press left."""
        self._collect(f"{name}: removing the copy installed outside Neutrino")
        runner.remove_conflict()
        if _is_plain(name):
            os.makedirs(self._conflict_marks_dir, mode=0o700, exist_ok=True)
            path = os.path.join(self._conflict_marks_dir, name)
            with open(path, "w", encoding="utf-8") as stream:
                stream.write(mark)
            os.chmod(path, 0o600)

    def installed_version(self, name: str) -> dict:
        """The version of one ``hub`` module the agent installed, as it keeps it.

        Args:
            name: The module name.

        Returns:
            ``{"version", "digests"}``, ``digests`` each installed
            artifact's digest by name; empty when none is kept.
        """
        try:
            with open(self._version_path(name), "r", encoding="utf-8") as stream:
                held = json.load(stream)
        except (OSError, ValueError):
            return {}
        if not isinstance(held, dict) or not isinstance(held.get("version"), str):
            return {}
        digests = held.get("digests")
        return {
            "version": held["version"],
            "digests": dict(digests) if isinstance(digests, dict) else {},
        }

    def newest_run(self, name: str) -> str:
        """The newest version one module ran at on this machine, as the agent noted it.

        Args:
            name: The module name.

        Returns:
            The version; empty before a note.
        """
        if not _is_plain(name):
            return ""
        try:
            with open(
                os.path.join(self._newest_run_dir, name), "r", encoding="utf-8"
            ) as stream:
                held = stream.read(64).strip()
        except OSError:
            return ""
        return held if parse_version(held) is not None else ""

    def take_version_switch(self, name: str, entry: dict) -> bool:
        """Whether an installed ``hub`` module is to be switched to the version its recipe names.

        A module installed before the agent kept its version takes the
        recipe's as its own here, and is not switched.

        Args:
            name: The module name.
            entry: The state's entry the task plans from.

        Returns:
            True when the kept version differs from the recipe's; False for
            a recipe that names a ``uv_lock``, whose one version is locked.
        """
        recipe = _recipe_of(entry)
        if str(recipe.get("method", "") or "") != AGENT_METHOD_HUB:
            return False
        if self._runner_for(name, recipe) is None:
            return False
        if any(
            artifact.get("kind") == AGENT_ARTIFACT_KIND_UV_LOCK
            for artifact in received_artifacts(recipe)
        ):
            return False
        wanted = str(params_of(recipe).get("version", "") or "")
        held = self.installed_version(name)
        if not held:
            self._keep_version(name, recipe)
            return False
        return bool(wanted) and held["version"] != wanted

    def _owed_artifacts(self, name: str, runner, recipe: dict) -> list:
        """The artifacts an install receives: every one, less those of several components already in place."""
        received = received_artifacts(recipe)
        if components_of(recipe) is None:
            return received
        digests = self.installed_version(name).get("digests") or {}
        environment = runner.verify_environment()
        owed = []
        for artifact in received:
            command = component_verify(recipe, str(artifact.get("component", "")))
            is_in_place = digests.get(
                str(artifact.get("name", "") or "")
            ) == artifact.get("digest") and self._verify_passes(command, environment)
            if not is_in_place:
                owed.append(artifact)
        return owed

    def _kept_components(self, name: str, recipe: dict) -> list:
        """The components an artifact of which the kept version names, in the recipe's order."""
        digests = self.installed_version(name).get("digests") or {}
        kept = []
        for artifact in all_artifacts(recipe):
            component = str(artifact.get("component", "") or "")
            if component and component not in kept and artifact.get("name") in digests:
                kept.append(component)
        return kept

    def _desktop_steps(self, name: str, runner, recipe: dict) -> list:
        """A ``desktop {component}`` step per chosen component the recipe names a shortcut of."""
        chosen = components_of(recipe) or []
        return [
            ModuleStep(
                name=AGENT_STEP_DESKTOP,
                params={"component": component},
                run=functools.partial(self._run_desktop, name, runner, dict(desktop)),
                failed_state=AGENT_MODULE_STATE_INSTALL_FAILED,
                error_code="install_failed",
            )
            for component, desktop in desktops_of(recipe).items()
            if component in chosen
        ]

    def _run_desktop(self, name: str, runner, desktop: dict, context) -> None:
        """Make one component's shortcut, where the machine has a desktop.

        Raises:
            ModuleApplyError: ``install_failed {detail}`` when the shortcut
                cannot be written.
        """
        if not desktop_entry.has_desktop(self._platform.os_name):
            self._collect(f"{name}: no desktop on this machine, no shortcut")
            return
        try:
            made = desktop_entry.make_shortcut(
                self._platform, name, runner.module_dir, desktop
            )
        except (OSError, ValueError) as error:
            raise ModuleApplyError(
                "install_failed", {"detail": f"shortcut: {error}"[:200]}
            ) from error
        if made:
            self._collect(f"{name}: shortcut {made}")
        else:
            self._collect(f"{name}: a shortcut named {desktop.get('name')} stays")

    def _run_remove_component(
        self, name: str, runner, recipe: dict, component: str, context
    ) -> None:
        """Remove one component's shortcut and files, and drop its artifacts from the kept version.

        Raises:
            ModuleApplyError: ``uninstall_failed {detail}`` when a part
                cannot be removed.
        """
        desktop = desktops_of(recipe).get(component)
        try:
            if desktop is not None:
                desktop_entry.remove_shortcut(
                    self._platform, name, runner.module_dir, desktop
                )
            runner.remove_component(whole_recipe(recipe), component)
        except (OSError, ValueError) as error:
            raise ModuleApplyError(
                "uninstall_failed", {"detail": str(error)[:200]}
            ) from error
        removed = {
            str(artifact.get("name", "") or "")
            for artifact in all_artifacts(recipe)
            if artifact.get("component") == component
        }
        self._drop_kept_artifacts(name, removed)
        self._collect(f"{name}: removed {component}")

    def _drop_kept_artifacts(self, name: str, names: set) -> None:
        """Take some artifacts out of one module's kept version, its version as it was."""
        held = self.installed_version(name)
        if not held:
            return
        digests = {
            artifact: digest
            for artifact, digest in held["digests"].items()
            if artifact not in names
        }
        self._write_version(name, {"version": held["version"], "digests": digests})

    def _verify_step(self, name: str, runner, recipe: dict, locks: tuple) -> ModuleStep:
        """The ``verify`` step: the method's presence check, a ``hub`` module's version kept."""
        return ModuleStep(
            name=AGENT_STEP_VERIFY,
            run=functools.partial(self._run_verify, name, runner, dict(recipe)),
            locks=locks,
            failed_state=AGENT_MODULE_STATE_INSTALL_FAILED,
            error_code="install_failed",
        )

    def _wait_module_steps(self, recipe: dict, failed_state: str) -> list:
        """A ``wait_module {module}`` step per module the recipe requires, each holding no lock."""
        return [
            ModuleStep(
                name=AGENT_STEP_WAIT_MODULE,
                params={"module": module},
                run=functools.partial(_wait_for_module, module),
                failed_state=failed_state,
                error_code="install_failed",
            )
            for module in requires_of(recipe)
        ]

    def _refused_step(self, name: str, recipe: dict, runner) -> ModuleStep:
        """A ``verify`` step that fails at once: no runner, a module the agent carries, or a method this agent does not install by."""
        if recipe.get("method") == AGENT_METHOD_AGENT:
            refusal = ModuleApplyError("module_not_orderable", {"module": name})
        elif runner is None:
            refusal = ModuleApplyError(
                "runner_unknown", {"runner": str(recipe.get("runner", "") or "")}
            )
        else:
            refusal = ModuleApplyError(
                "method_unknown", {"method": str(recipe.get("method", "") or "")}
            )
        return ModuleStep(
            name=AGENT_STEP_VERIFY,
            run=functools.partial(_raise, refusal),
            failed_state=AGENT_MODULE_STATE_INSTALL_FAILED,
        )

    def _with_runner_locks(self, runner, steps: list) -> list:
        """Each step with the locks its runner adds, in the order they are taken."""
        return [
            dataclasses.replace(
                step, locks=ordered((*step.locks, *runner.step_locks(step.name)))
            )
            for step in steps
        ]

    def _run_packages(self, runner, recipe: dict, context) -> None:
        """Install the recipe's system packages by name, its ``pre_install`` first."""
        runner.install(recipe)

    def _run_artifact(self, runner, recipe: dict, artifact: dict, context) -> None:
        """Receive one artifact, check its digest against the recipe, install it.

        Raises:
            ModuleApplyError: The stream's own ``{code, params}`` when the
                hub could not hand it down; ``package_digest_mismatch`` when
                its bytes are not the recipe's.
        """
        received = context.receive(artifact)
        if "path" not in received:
            raise ModuleApplyError(
                str(received.get("code", "") or "hub_unreachable"),
                dict(received.get("params") or {}),
            )
        try:
            refusal = check_received(artifact, received)
            if refusal:
                raise ModuleApplyError(refusal["code"], dict(refusal["params"]))
            runner.install_artifact(recipe, dict(artifact), received["path"])
        finally:
            remove_received(received["path"])

    def _run_verify(self, name: str, runner, recipe: dict, context) -> None:
        """Check the software is there by the method's check, and keep a ``hub`` module's version.

        Raises:
            ModuleApplyError: ``install_unconfirmed`` when the check fails;
                a package manager that exits zero and installs nothing is a
                thing that happens.
        """
        method = str(recipe.get("method", "") or "")
        self._clear_uninstalled_mark(name)
        if not self._is_present(runner, recipe, is_after_install=True):
            raise ModuleApplyError("install_unconfirmed", {})
        if method == AGENT_METHOD_HUB:
            self._keep_version(name, recipe)

    def _run_pull(self, runner, image: dict, context) -> None:
        """Have Containers' Podman pull one image of a container module."""
        runner.pull_image(image)

    def _run_check(self, name: str, runner, config: dict, context) -> None:
        """The ``configure`` step of a module taken over: the runner's ``validate``, which writes nothing.

        Raises:
            ModuleApplyError: Naming the first problem the check finds.
        """
        runner.validate(dict(config))
        self._collect(
            f"{name}: taken over, checked the configuration and wrote nothing"
        )

    def _run_switch(self, name: str, entry: dict, context) -> None:
        """Run the version switch.

        Raises:
            ModuleApplyError: The switch's own ``{code, params}``.
        """
        refusal = self._switch(name, entry, context.receive)
        if refusal:
            raise ModuleApplyError(refusal["code"], dict(refusal["params"]))

    def _run_uninstall(self, name: str, entry: dict, context) -> None:
        """Run the uninstall.

        Raises:
            ModuleApplyError: ``module_not_orderable`` for a module the
                agent carries; the uninstall's own ``{code, params}``.
        """
        if _recipe_of(entry).get("method") == AGENT_METHOD_AGENT:
            raise ModuleApplyError("module_not_orderable", {"module": name})
        refusal = self._uninstall(name, entry)
        if refusal:
            raise ModuleApplyError(refusal["code"], dict(refusal["params"]))

    def _switch(self, name: str, wanted: dict, receive) -> dict:
        """Stage, swap in and verify another version, or put the old one back."""
        recipe = _recipe_of(wanted)
        runner = self._runner_for(name, recipe)
        if runner is None:
            return {
                "code": "runner_unknown",
                "params": {"runner": str(recipe.get("runner", "") or "")},
            }
        version = str(params_of(recipe).get("version", "") or "")
        digests = self.installed_version(name).get("digests") or {}
        changed = [
            artifact
            for artifact in received_artifacts(recipe)
            if digests.get(str(artifact.get("name", "") or ""))
            != artifact.get("digest")
        ]
        self._collect(f"{name}: switching to {version}")
        staged: list = []
        installed_by_kind: list = []
        try:
            for artifact in changed:
                received = receive(artifact)
                if "path" not in received:
                    remove_staged(staged)
                    for _artifact, path in installed_by_kind:
                        remove_received(path)
                    return dict(received)
                refusal = check_received(artifact, received)
                if refusal:
                    remove_received(received["path"])
                    remove_staged(staged)
                    return refusal
                kind = str(artifact.get("kind", "") or "")
                if kind in AGENT_ARTIFACT_KEPT_SUFFIXES:
                    installed_by_kind.append((artifact, received["path"]))
                    continue
                try:
                    staged += stage_artifact(
                        artifact,
                        received["path"],
                        module_dir=runner.module_dir,
                        join=joiner(self._platform.os_name),
                        binary_target=(
                            runner.binary_path(recipe, artifact)
                            if kind in AGENT_ARTIFACT_PROGRAM_KINDS
                            else ""
                        ),
                    )
                finally:
                    remove_received(received["path"])
        except (ModuleApplyError, OSError) as error:
            remove_staged(staged)
            for _artifact, path in installed_by_kind:
                remove_received(path)
            if isinstance(error, ModuleApplyError):
                return {"code": error.code, "params": dict(error.params)}
            return _switch_failed(version, str(error))
        with contextlib.suppress(Exception):
            runner.stop()
        swapped: list = []
        try:
            swapped = swap_in(staged)
            for artifact, path in installed_by_kind:
                try:
                    if artifact.get("kind") in SYSTEM_INSTALLED_KINDS:
                        runner.uninstall_package(recipe, dict(artifact))
                    runner.install_artifact(recipe, dict(artifact), path)
                finally:
                    remove_received(path)
            if swapped:
                runner.after_install()
            detail = "; ".join(
                said
                for said in (
                    verify_detail(command, runner.verify_environment())
                    for command in verify_commands(recipe)
                )
                if said
            )
        except Exception as error:  # noqa: BLE001 - every failure puts the old back
            swapped = getattr(error, "swapped", swapped)
            detail = str(error) or type(error).__name__
            if isinstance(error, ModuleApplyError):
                detail = " ".join(
                    [error.code]
                    + [f"{key}={value}" for key, value in error.params.items()]
                )
        if detail:
            swap_back(swapped)
            remove_staged(staged)
            self._collect(f"{name}: {version} did not take; the old version runs")
            self._start_again(name, runner, wanted)
            return _switch_failed(version, detail)
        drop_replaced(staged)
        if any(is_archive_kind(str(a.get("kind", "") or "")) for a in changed):
            for target, _staged in swapped:
                if os.path.isdir(target):
                    self._platform.label_programs(target)
            self._platform.open_to_accounts(runner.module_dir)
        self._keep_version(name, recipe)
        self._collect(f"{name}: {version} is in place")
        return {}

    def _start_again(self, name: str, runner, wanted: dict) -> None:
        """Run the old version again after a switch that did not take, as its ``want`` says."""
        if str(wanted.get("want", "") or "") != AGENT_WANT_RUNNING:
            return
        config = wanted.get("config")
        try:
            runner.apply(dict(config) if isinstance(config, dict) else {})
            runner.start()
        except Exception as error:  # noqa: BLE001 - logged; the failure is reported
            self._collect(f"{name}: the old version did not start: {error}")

    def _keep_version(self, name: str, recipe: dict) -> None:
        """Keep the version a recipe names as one module's installed one, with its digests."""
        held = {
            "version": str(params_of(recipe).get("version", "") or ""),
            "digests": {
                str(artifact.get("name", "") or ""): str(
                    artifact.get("digest", "") or ""
                )
                for artifact in received_artifacts(recipe)
            },
        }
        self._write_version(name, held)

    def _write_version(self, name: str, held: dict) -> None:
        """Write one module's kept version, ``{version, digests}``, root-only and whole."""
        if not _is_plain(name):
            return
        try:
            os.makedirs(self._versions_dir, mode=0o700, exist_ok=True)
            handle, temporary = tempfile.mkstemp(
                dir=self._versions_dir, prefix=".version_"
            )
            try:
                with os.fdopen(handle, "w", encoding="utf-8") as stream:
                    json.dump(held, stream)
                os.chmod(temporary, 0o600)
                os.replace(temporary, self._version_path(name))
            except BaseException:
                with contextlib.suppress(OSError):
                    os.unlink(temporary)
                raise
        except OSError as error:
            self._log(f"{name}: could not keep its version: {error}")

    def _take_kept_recipes(self) -> None:
        """Make the runner of each container module whose recipe is kept, and hand it that recipe."""
        try:
            files = sorted(os.listdir(self._container_recipes_dir))
        except OSError:
            return
        for file_name in files:
            name = file_name[: -len(FAILURE_SUFFIX)]
            if not file_name.endswith(FAILURE_SUFFIX) or not _is_plain(name):
                continue
            try:
                with open(self._recipe_path(name), "r", encoding="utf-8") as stream:
                    recipe = json.load(stream)
            except (OSError, ValueError):
                continue
            if not isinstance(recipe, dict):
                continue
            with self._lock:
                self._kept_recipes[name] = recipe
                self._add_container_runner(name, recipe)
                runner = self._container_runners.get(name)
            if runner is not None:
                runner.take_recipe(recipe)

    def _kept_recipe(self, name: str) -> dict:
        """The recipe kept for one container module; empty for any other module."""
        with self._lock:
            return dict(self._kept_recipes.get(name) or {})

    def _keep_recipe(self, name: str, recipe: dict) -> None:
        """Keep one container module's recipe root-only, whole or not at all, when it changed."""
        if not _is_plain(name):
            return
        with self._lock:
            if self._kept_recipes.get(name) == recipe:
                return
            self._kept_recipes[name] = dict(recipe)
        try:
            os.makedirs(self._container_recipes_dir, mode=0o700, exist_ok=True)
            handle, temporary = tempfile.mkstemp(
                dir=self._container_recipes_dir, prefix=".recipe_"
            )
            try:
                with os.fdopen(handle, "w", encoding="utf-8") as stream:
                    json.dump(recipe, stream, sort_keys=True)
                os.chmod(temporary, 0o600)
                os.replace(temporary, self._recipe_path(name))
            except BaseException:
                with contextlib.suppress(OSError):
                    os.unlink(temporary)
                raise
        except OSError as error:
            self._log(f"{name}: could not keep its recipe: {error}")

    def _forget_recipe(self, name: str) -> None:
        """Delete one container module's kept recipe."""
        with self._lock:
            self._kept_recipes.pop(name, None)
        if _is_plain(name):
            with contextlib.suppress(OSError):
                os.unlink(self._recipe_path(name))

    def _recipe_path(self, name: str) -> str:
        return os.path.join(self._container_recipes_dir, name + FAILURE_SUFFIX)

    def _run_noted(self, name: str, version: str, run, context) -> None:
        """Note the version as run, then run the ``configure`` step."""
        self._note_run(name, version)
        run(context)

    def _note_run(self, name: str, version: str) -> None:
        """Keep a version as one module's newest run, unless a newer one is kept."""
        parsed = parse_version(version)
        if not _is_plain(name) or parsed is None:
            return
        held = parse_version(self.newest_run(name))
        if held is not None and held >= parsed:
            return
        try:
            os.makedirs(self._newest_run_dir, mode=0o700, exist_ok=True)
            handle, temporary = tempfile.mkstemp(
                dir=self._newest_run_dir, prefix=".run_"
            )
            try:
                with os.fdopen(handle, "w", encoding="utf-8") as stream:
                    stream.write(version)
                os.chmod(temporary, 0o600)
                os.replace(temporary, os.path.join(self._newest_run_dir, name))
            except BaseException:
                with contextlib.suppress(OSError):
                    os.unlink(temporary)
                raise
        except OSError as error:
            self._log(f"{name}: could not note its newest run: {error}")

    def _forget_newest_run(self, name: str) -> None:
        """Delete one module's newest run."""
        if _is_plain(name):
            with contextlib.suppress(OSError):
                os.unlink(os.path.join(self._newest_run_dir, name))

    def _forget_version(self, name: str) -> None:
        """Delete one module's kept version."""
        if _is_plain(name):
            with contextlib.suppress(OSError):
                os.unlink(self._version_path(name))

    def _version_path(self, name: str) -> str:
        return os.path.join(self._versions_dir, name + FAILURE_SUFFIX)

    def _uninstall(self, name: str, wanted: dict) -> dict:
        """Uninstall by the recipe, drop the hub's configuration and the mark.

        A ``builtin`` module's software stays with the system, and a person's
        Samba with the person, so the uninstalled mark stands from here until
        the module's next install's ``verify``.
        """
        recipe = whole_recipe(_recipe_of(wanted))
        removal = params_of(recipe).get("uninstall")
        removal = dict(removal) if isinstance(removal, dict) else {}
        runner = self._runner_for(name, recipe)
        if runner is None:
            return {
                "code": "runner_unknown",
                "params": {"runner": str(recipe.get("runner", "") or "")},
            }
        try:
            is_leftover = not self._is_present(runner, recipe, is_any=True)
        except Exception:  # noqa: BLE001 - an unreadable module is not installed
            is_leftover = True
        is_software_kept = (
            str(recipe.get("method", "") or "") == AGENT_METHOD_BUILTIN
            or runner.is_software_kept()
        )
        try:
            self._remove(name, runner, recipe, removal)
        except Exception as error:  # noqa: BLE001 - logged; the check is the outcome
            if not is_leftover:
                raise
            said = str(error)
            if isinstance(error, ModuleApplyError):
                said = " ".join(
                    [error.code]
                    + [f"{key}={value}" for key, value in error.params.items()]
                )
            self._collect(f"{name}: {said}"[:500])
        self.clear_configured(name)
        if is_software_kept:
            self._keep_uninstalled_mark(name)
        if self._is_present(runner, recipe, is_any=True):
            return {"code": "uninstall_unconfirmed", "params": {}}
        self._forget_version(name)
        self._forget_recipe(name)
        if not _holds_data(runner):
            self._forget_newest_run(name)
        return {}

    def _keep_uninstalled_mark(self, name: str) -> None:
        """Record that one module was uninstalled and its software stays.

        Raises:
            OSError: When the mark cannot be written.
        """
        if not _is_plain(name):
            return
        os.makedirs(self._uninstalled_dir, mode=0o700, exist_ok=True)
        path = os.path.join(self._uninstalled_dir, name)
        with open(path, "a", encoding="utf-8"):
            pass
        os.chmod(path, 0o600)

    def _has_uninstalled_mark(self, name: str) -> bool:
        """Whether one module was uninstalled and no install of it ran since."""
        return os.path.isfile(os.path.join(self._uninstalled_dir, name))

    def _clear_uninstalled_mark(self, name: str) -> None:
        """Forget that one module was uninstalled."""
        with contextlib.suppress(OSError):
            os.unlink(os.path.join(self._uninstalled_dir, name))

    def _clear_uninstalled_marks(self) -> None:
        """Forget that any module was uninstalled."""
        try:
            held = os.listdir(self._uninstalled_dir)
        except OSError:
            return
        for name in held:
            self._clear_uninstalled_mark(name)

    def _remove(self, name: str, runner, recipe: dict, removal: dict) -> None:
        """The uninstall's steps: the hub's configuration, the software and the
        recipe's own steps after it; the data stays for its own step."""
        if self.is_configured(name):
            with contextlib.suppress(Exception):
                runner.stop()
            runner.remove_configuration()
        for desktop in desktops_of(recipe).values():
            desktop_entry.remove_shortcut(
                self._platform, name, runner.module_dir, desktop
            )
        runner.uninstall(recipe)
        for step in removal.get("post_uninstall") or []:
            self._collect(str(step))
            output = installers.run_shell(str(step))
            if output.strip():
                self._collect(output.strip())

    def _collect(self, message: str) -> None:
        """Log a line, handing it to the stream of the task this thread runs as well."""
        on_line = getattr(self._lines, "on_line", None)
        if on_line is not None:
            on_line(str(message))
        self._log(message)

    def _reconcile(self) -> None:
        self._refresh(is_forced=False)

    def _wanted_of(self, name: str) -> "dict | None":
        with self._lock:
            wanted = self._wanted.get(name)
        return dict(wanted) if wanted is not None else None

    def _observed(self) -> dict:
        """Every module observed, to what the state says of it. Call under the lock.

        Returns:
            The state's modules in the hub's order, then the runners the
            state does not name; an unnamed module maps to None.
        """
        observed = {name: dict(entry) for name, entry in self._wanted.items()}
        for name in [*self._module_runners, *self._container_runners]:
            observed.setdefault(name, None)
        return observed

    def _refresh(self, *, is_forced: bool) -> None:
        """Report what every observed module actually is.

        A pass runs when the state changed, when it is forced, or when the
        last read is older than the details' lifetime. A module mid-operation
        keeps its transient row.
        """
        with self._lock:
            observed = self._observed()
            signature = json.dumps(
                {
                    name: (entry or {}).get("want", "")
                    for name, entry in observed.items()
                },
                sort_keys=True,
                default=str,
            )
            is_stale = self._is_stale(signature)
        is_due = time.monotonic() - self._details_at > AGENT_MODULE_DETAILS_TTL_S
        if not (is_stale or is_forced or is_due):
            return
        self._details_at = time.monotonic()
        for name, wanted in observed.items():
            with self._lock:
                overlay = self._task_rows.get(name) or {}
                # Containers keeps its row while a container module pulls on
                # its Podman, which a read then finds busy.
                is_pulled_on = name == AGENT_CONTAINERS_MODULE and self._is_pulling()
            if is_pulled_on:
                continue
            if overlay.get("state"):
                self._publish_observed(name, _typed(overlay["state"]))
                continue
            self._read_and_publish(name, wanted)
        # A module no runner and no state names stops being reported.
        self._keep_only(observed)

    def _read_and_publish(self, name: str, wanted: "dict | None") -> None:
        """Read one module and record it, unless a read begun later landed first.

        A read takes seconds, and a background pass and a task's end can read
        the same module at once.

        Args:
            name: The module name.
            wanted: The module's entry in the state.
        """
        with self._lock:
            self._read_serial += 1
            serial = self._read_serial
        status = self._read_one(name, wanted)
        found = self.conflict_of(name, wanted)
        if found:
            status["conflict"] = found
        paths = (
            self.data_paths_of(name, wanted)
            if status.get("state") in DATA_REPORTED_STATES
            else []
        )
        if paths:
            status["data_paths"] = paths
        self._publish_observed(name, status, serial=serial)

    def _publish_observed(
        self, name: str, status: dict, *, serial: "int | None" = None
    ) -> None:
        """Record one module's status as read, with its task on the row.

        A module whose task's plan has the row read ``queued``,
        ``installing`` or ``uninstalling`` keeps that row, with the step's
        wait as its code, as it stands when the row is written: a read of
        every module takes seconds, and a task can begin meanwhile. A read's
        order is checked in the same hold of the lock that writes its row,
        so a read begun earlier never writes over a later one.

        Args:
            name: The module name.
            status: What a read found.
            serial: The read's place in the order reads began; None for a
                row no read found.
        """
        newest_run = self.newest_run(name)
        with self._lock:
            if serial is not None:
                if serial < self._landed_reads.get(name, 0):
                    return
                self._landed_reads[name] = serial
            status = _with_task(status, self._task_rows.get(name))
            status["newest_run"] = newest_run
            is_news = self._statuses.get(name) != status
            self._statuses[name] = status
        if is_news and self._on_change is not None:
            self._on_change()

    def _is_task_running(self, name: str) -> bool:
        """Whether one module's task runs. Call under the lock."""
        task = (self._task_rows.get(name) or {}).get("task") or {}
        return bool(task.get("is_running"))

    def _kept_failure(self, name: str) -> "dict | None":
        """One module's kept failure as its row reads it: none while its task runs. Call under the lock."""
        if self._is_task_running(name):
            return None
        return self._failures.get(name)

    def _is_pulling(self) -> bool:
        """Whether a container module's task runs a ``pull``. Call under the lock."""
        for name in self._container_runners:
            task = (self._task_rows.get(name) or {}).get("task") or {}
            steps = task.get("steps") or []
            index = int(task.get("index", 0) or 0)
            if (
                task.get("is_running")
                and 0 < index <= len(steps)
                and steps[index - 1].get("name") == AGENT_STEP_PULL
            ):
                return True
        return False

    def _read_one(self, name: str, wanted: "dict | None") -> dict:
        """What one module actually is on this machine, acting on nothing.

        Args:
            name: The module name.
            wanted: The state's entry for it, None when the state names
                it not.

        Returns:
            ``{"state", "is_active", "code", "params", "details"}``; an
            ``installing`` row carries the runner's install wait as its
            code and params, and a module whose last install failed reads
            ``install_failed`` with that install's code and params,
            whatever is on the machine, except while its task runs. A module
            whose entry carries ``is_taken_over`` reads ``running`` or
            ``stopped`` by its unit, as a configured one does. A row
            with a kept failure adds its ``step``. A module the check does
            not find reads ``installing`` while its install mark stands. A
            container module the state does not name is read against its
            kept recipe.
        """
        recipe = _recipe_of(wanted) if wanted is not None else self._kept_recipe(name)
        runner = self._runner_for(name, recipe)
        if runner is None:
            return _typed(AGENT_MODULE_STATE_UNSUPPORTED)
        with self._lock:
            failure = self._kept_failure(name)
        if (
            failure is not None
            and failure["state"] == AGENT_MODULE_STATE_INSTALL_FAILED
        ):
            status = _typed(AGENT_MODULE_STATE_INSTALL_FAILED, failure["code"])
            status["params"] = dict(failure["params"])
            return _with_failed_step(status, failure)
        try:
            if not self._is_present(runner, recipe):
                with self._lock:
                    self._verify_failures.pop(name, None)
                # The hub settles an absent row, and its state then names no
                # recipe for the uninstall this mark owes.
                if self.has_install_mark(name):
                    return _typed(AGENT_MODULE_STATE_INSTALLING)
                return self._with_failure(
                    name, _typed(AGENT_MODULE_STATE_ABSENT), is_present=False
                )
            # A module with no instance runs while a person's Start stands.
            is_active = bool(runner.is_active()) or (
                _want_of(wanted) == AGENT_WANT_RUNNING and runner.is_without_instances()
            )
            is_configured = self.is_configured(name) or _is_taken_over(wanted)
            status = _typed(
                _steady_state(is_active=is_active, is_configured=is_configured),
                is_active=is_active,
            )
            if runner.is_installing():
                status["state"] = AGENT_MODULE_STATE_INSTALLING
                wait = runner.install_wait()
                status["code"] = str(wait.get("code", "") or "")
                status["params"] = dict(wait.get("params") or {})
            else:
                status = _with_notice(runner, status)
            details = runner.details(recipe)
            status["details"] = dict(details) if isinstance(details, dict) else {}
        except PlatformUnsupportedError:
            return _typed(AGENT_MODULE_STATE_FAILED, "unsupported_platform")
        except Exception as error:  # noqa: BLE001 - reported, never raised
            detail = str(error)[:200]
            with self._lock:
                is_new = self._verify_failures.get(name) != detail
                self._verify_failures[name] = detail
            if is_new:
                self._log(f"{name}: verify_failed: {detail}")
            return _typed(AGENT_MODULE_STATE_FAILED, "verify_failed", detail=detail)
        with self._lock:
            self._verify_failures.pop(name, None)
        return self._with_failure(name, status)

    def _with_failure(
        self, name: str, status: dict, *, is_present: bool = True
    ) -> dict:
        """One row with the last failed step's code and step, failed when the
        software is there or the data it was asked to delete stays."""
        with self._lock:
            failure = self._kept_failure(name)
        if failure is not None:
            if is_present or _is_data_failure(failure):
                status["state"] = AGENT_MODULE_STATE_FAILED
            status["code"] = failure["code"]
            status["params"] = dict(failure["params"])
            status = _with_failed_step(status, failure)
        return status

    def _clear_install_marks_except(self, names) -> None:
        """Forget the install mark of every module but these."""
        try:
            held = os.listdir(self._install_marks_dir)
        except OSError:
            return
        for name in held:
            if name not in names:
                self.clear_install_mark(name)

    def _failure_path(self, name: str) -> str:
        return os.path.join(self._failures_dir, name + FAILURE_SUFFIX)

    def _read_failures(self) -> dict:
        """The failures kept on disk.

        Returns:
            Module name to ``{"state", "code", "params"}``; a file that
            cannot be read or holds another shape is left out.
        """
        try:
            names = os.listdir(self._failures_dir)
        except OSError:
            return {}
        kept = {}
        for file_name in sorted(names):
            name = file_name[: -len(FAILURE_SUFFIX)]
            if not file_name.endswith(FAILURE_SUFFIX) or not _is_plain(name):
                continue
            try:
                with open(self._failure_path(name), "r", encoding="utf-8") as stream:
                    failure = _failure(json.load(stream))
            except (OSError, ValueError):
                continue
            if failure is not None:
                kept[name] = failure
        return kept

    def _write_failure(self, name: str, failure: "dict | None") -> None:
        """Keep one module's failure root-only, whole or not at all, or delete it.

        A file that cannot be written is a line in the log, and the row
        reads the failure all the same until the agent starts again.
        """
        path = self._failure_path(name)
        try:
            if failure is None:
                with contextlib.suppress(FileNotFoundError):
                    os.unlink(path)
                return
            os.makedirs(self._failures_dir, mode=0o700, exist_ok=True)
            handle, temporary = tempfile.mkstemp(
                dir=self._failures_dir, prefix=".failure_"
            )
            try:
                with os.fdopen(handle, "w", encoding="utf-8") as stream:
                    json.dump(failure, stream, sort_keys=True)
                os.chmod(temporary, 0o600)
                os.replace(temporary, path)
            except BaseException:
                with contextlib.suppress(OSError):
                    os.unlink(temporary)
                raise
        except OSError as error:
            self._log(f"{name}: could not keep its failure: {error}")

    def _is_present(
        self,
        runner,
        recipe: dict,
        *,
        is_after_install: bool = False,
        is_any: bool = False,
    ) -> bool:
        """Whether the software is there, by the method's one presence check.

        A module the agent carries is always there; a module whose
        uninstalled mark stands is not; a ``system`` or a ``hub`` recipe is
        there while its ``verify`` exits 0, run once per program file it
        names; a ``container`` recipe while every image it pins is in
        Containers' Podman, as its runner reads it. A ``builtin`` recipe, and
        a module the state does not name, which comes with no recipe, are
        judged by the runner's own check. Right after an install the
        ``verify`` has the install's time, and a failure is logged. A recipe
        of several components is there while the ``verify`` of every
        component it installs passes, and with ``is_any`` while one does.
        """
        method = str(recipe.get("method", "") or "")
        if method == AGENT_METHOD_AGENT:
            return True
        if self._has_uninstalled_mark(runner.name):
            return False
        if method in VERIFIED_METHODS:
            environment = runner.verify_environment()
            if is_after_install:
                passes = [
                    self._verify_installed(runner.name, command, environment)
                    for command in verify_commands(recipe)
                ]
            else:
                passes = (
                    self._verify_passes(command, environment)
                    for command in verify_commands(recipe)
                )
            return any(passes) if is_any else all(passes)
        return bool(runner.verify(recipe))

    def _verify_passes(self, command: str, environment: "dict | None" = None) -> bool:
        """Whether a verify command passes, run again only once the program file it names changed.

        A command whose program is found on ``PATH`` runs every time. The
        command runs with the variables its runner gives beside the agent's
        own.
        """
        stamp = program_stamp(command)
        with self._verified_lock:
            if stamp is not None and self._verified.get(command) == stamp:
                return True
        is_passed = verify_passes(command, environment)
        with self._verified_lock:
            if is_passed and stamp is not None:
                self._verified[command] = stamp
            else:
                self._verified.pop(command, None)
        return is_passed

    def _verify_installed(
        self, name: str, command: str, environment: "dict | None"
    ) -> bool:
        """Whether a verify command passes right after an install, given the install's time.

        A pass stands for its program file as a report's does; a failure
        leaves its exit code and its last output in the log.
        """
        stamp = program_stamp(command)
        detail = verify_detail(command, environment)
        with self._verified_lock:
            if not detail and stamp is not None:
                self._verified[command] = stamp
            else:
                self._verified.pop(command, None)
        if detail:
            self._collect(f"{name}: verify failed: {detail}")
        return not detail

    def _runner_for(self, name: str, recipe: dict):
        """The runner for one module: the one its recipe names, else its own by name.

        Args:
            name: The module name.
            recipe: The module's recipe; empty for a module the state does
                not name.

        Returns:
            The runner, or None for a module whose recipe names a runner
            this agent does not have.
        """
        runner_name = str(recipe.get("runner", "") or "")
        if not runner_name:
            return self._module_runners.get(name) or self._container_runners.get(name)
        if runner_name == AGENT_CONTAINER_RUNNER:
            return self._container_runners.get(name)
        return self._runners_by_name.get(runner_name)

    def _add_container_runner(self, name: str, recipe: dict) -> None:
        """Make the runner of a container module the state names, once. Call under the lock.

        A machine with no Containers runner gets none, and the module reads
        unsupported there.
        """
        if str(recipe.get("runner", "") or "") != AGENT_CONTAINER_RUNNER:
            return
        containers = self._module_runners.get(AGENT_CONTAINERS_MODULE)
        if name in self._container_runners or containers is None:
            return
        if name in self._module_runners or not _is_plain(name):
            return
        runner = ContainerModuleRunner(
            platform=self._platform,
            name=name,
            containers=containers,
            log=self._collect,
            publish=self._publish,
        )
        if self._configure_asker is not None:
            runner.bind_configure_asker(functools.partial(self._configure_asker, name))
        self._container_runners[name] = runner


def _holds_data(runner) -> bool:
    """Whether a module still holds data of its own; True where the read fails."""
    try:
        return any(path.get("kind") in DATA_HELD_KINDS for path in runner.data_paths())
    except Exception:  # noqa: BLE001 - an unread module keeps its newest run
        return True


def _switch_failed(version: str, detail: str) -> dict:
    """The refusal of a version switch that did not take.

    Args:
        version: The version it switched to.
        detail: The failed step's output.

    Returns:
        ``version_switch_failed {version, detail}``.
    """
    return {
        "code": "version_switch_failed",
        "params": {"version": version, "detail": detail[-500:]},
    }


def _installer_locks(artifacts) -> tuple:
    """``package_manager`` when an artifact is an msi, a pkg or an Inno Setup installer, else no lock."""
    kinds = {str(artifact.get("kind", "") or "") for artifact in artifacts}
    return PACKAGE_MANAGER_LOCKS if kinds & set(SYSTEM_INSTALLED_KINDS) else ()


def _run_apply(runner, config: dict, context) -> None:
    """The ``configure`` step: the runner's apply of the configuration."""
    runner.apply(dict(config))


def _run_start(runner, context) -> None:
    """The ``start`` step: the runner's start."""
    runner.start()


def _run_stop(runner, context) -> None:
    """The ``stop`` step: what each module requiring this one serves taken down, then the runner's stop."""
    context.stop_requiring_modules()
    runner.stop()


def _wait_for_module(module: str, context) -> None:
    """The ``wait_module`` step: the task waits until a module it requires runs and has no task."""
    context.wait_for_module(module)


def _render_containers(context) -> None:
    """The ``render`` step: a configure task of Containers, asked for and waited for."""
    context.render_containers()


def _raise(error: Exception, context) -> None:
    """A step that fails at once with the error it was made with."""
    raise error


def _with_task(status: dict, overlay: "dict | None") -> dict:
    """One row with its module's task, transient while the task's plan reads so.

    Args:
        status: The row as read.
        overlay: The module's ``{task, state, wait}``; None for a module
            that has had no task.

    Returns:
        The row with ``task``; a ``queued``, ``installing`` or
        ``uninstalling`` row carries the wait's code and params.
    """
    if not overlay:
        return {**status, "task": None}
    if not overlay.get("state"):
        return {**status, "task": dict(overlay["task"])}
    wait = overlay.get("wait") or {}
    return {
        "state": overlay["state"],
        "is_active": False,
        "code": str(wait.get("code", "") or ""),
        "params": dict(wait.get("params") or {}),
        "details": {},
        "task": dict(overlay["task"]),
    }


def _is_plain(name: str) -> bool:
    """Whether a module name is one plain file name, safe to keep a file under."""
    return (
        bool(name)
        and not name.startswith(".")
        and not any(separator in name for separator in ("/", "\\"))
    )


def _failure(held) -> "dict | None":
    """One kept failure in its one shape, or None for anything else.

    Args:
        held: ``{"state", "code", "params", "step"}`` as recorded or read
            back.

    Returns:
        The failure, ``state`` one of the two failure states and a code
        beside it, with the failed step ``{name, params, index, count}``
        where it names one; None when it is not one.
    """
    if not isinstance(held, dict):
        return None
    state = str(held.get("state", "") or "")
    code = str(held.get("code", "") or "")
    params = held.get("params")
    if state not in FAILURE_STATES or not code:
        return None
    kept = {
        "state": state,
        "code": code,
        "params": dict(params) if isinstance(params, dict) else {},
    }
    step = held.get("step")
    if isinstance(step, dict) and step.get("name"):
        kept["step"] = dict(step)
    return kept


def _is_data_failure(failure: dict) -> bool:
    """Whether a kept failure is a ``remove_data`` step's."""
    step = failure.get("step")
    return isinstance(step, dict) and step.get("name") == AGENT_STEP_REMOVE_DATA


def _with_failed_step(status: dict, failure: dict) -> dict:
    """One row with the step its kept failure names, ``{name, params, index, count}``; the row as it is for a failure that names none."""
    step = failure.get("step")
    if not isinstance(step, dict):
        return status
    return {**status, "step": dict(step)}


def _recipe_of(wanted: "dict | None") -> dict:
    """The install recipe one state entry carries, empty when it carries none."""
    recipe = (wanted or {}).get("install")
    return dict(recipe) if isinstance(recipe, dict) else {}


def _running_step(task: dict) -> str:
    """The name of the step a task's row runs now, empty while none runs."""
    steps = task.get("steps") or []
    index = int(task.get("index", 0) or 0)
    if not task.get("is_running") or not 0 < index <= len(steps):
        return ""
    step = steps[index - 1]
    return str(step.get("name", "") or "") if isinstance(step, dict) else ""


def _has_step(task: dict, step: str) -> bool:
    """Whether a task's row plans a step of this name."""
    return any(
        isinstance(planned, dict) and planned.get("name") == step
        for planned in task.get("steps") or []
    )


def _want_of(wanted: "dict | None") -> str:
    """The ``want`` a state's entry names, empty for none."""
    return str((wanted or {}).get("want", "") or "")


def _is_taken_over(wanted: "dict | None") -> bool:
    """Whether a state's entry carries the hub's takeover mark."""
    return (wanted or {}).get(AGENT_TAKEN_OVER_KEY) is True


def _steady_state(*, is_active: bool, is_configured: bool) -> str:
    """The state of software that is there, from the unit and the mark."""
    if not is_configured:
        return AGENT_MODULE_STATE_INSTALLED
    return AGENT_MODULE_STATE_RUNNING if is_active else AGENT_MODULE_STATE_STOPPED


def _with_notice(runner, status: dict) -> dict:
    """A steady row with the runner's notice as its code, where it has one.

    Args:
        runner: The module's runner.
        status: The row, with no code of its own.

    Returns:
        The row, carrying the notice's ``code`` and ``params`` when the
        runner names one; a failure recorded for the module is put on
        afterwards and wins.
    """
    notice = runner.notice()
    code = str((notice or {}).get("code", "") or "")
    if not code:
        return status
    status["code"] = code
    status["params"] = dict(notice.get("params") or {})
    return status


def _typed(state: str, code: str = "", *, is_active: bool = False, **params) -> dict:
    """One typed status, the shape every surface words for itself.

    ``details`` carries facts a surface prints as they are, beside the code
    every surface words for itself.
    """
    return {
        "state": state,
        "is_active": is_active,
        "code": code,
        "params": params,
        "details": {},
    }
