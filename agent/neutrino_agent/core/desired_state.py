"""The hub's state for this machine, kept and made true by one task per module.

The hub sends one state per device: ``{hash, modules, desktop}``, with one
entry per module it has a say about, ``{want, config, install}``, the
recipe ``install`` being ``{runner, method, params}``, and ``is_taken_over``
on a module the hub took over and no press has touched since, whose task
installs and writes nothing: its one step checks the configuration; and
the seat password
this machine's desktop answers with. A copy lands here on every ``state``
frame, root-only on disk, and each mentioned module whose entry is news
gets a task, :class:`ModuleTask`, that makes its actual state equal its
``want``:

| ``want`` | The task ensures |
| --- | --- |
| ``absent`` | the software is uninstalled by its recipe, the configuration the hub wrote and the configured mark are gone; the data the entry's ``delete`` names is deleted, the rest stays |
| ``installed`` | the software is there; nothing is configured, nothing started |
| ``stopped`` | the software is there, the configuration applied, the unit stopped |
| ``running`` | the software is there, the configuration applied, the unit up |

A module the state does not mention is left as it is. The tasks of two
modules run at once, each step under the step locks it names, and a newer
entry for a module whose task runs replaces the plan at the next step
boundary. Each artifact an install receives comes down a ``package
{module, artifact, digest}`` stream, and a task's lines go up one ``log
{module}`` stream.

The applied hash is what the hub compares against: it moves to the state's
hash once every mentioned module's task has ended with no failure, and a
join and a leave empty it, so the first report of the new binding names no
hash and the hub sends the state. Each
module's entry, and the ``ai_tools`` section, is tried once: the hash of the
entry a task last planned from is kept per section beside the state on
disk, under the build of the agent that tried it, so a change to one entry,
or a retry mark on it, runs that module's task alone, an agent that starts
again tries nothing again, and an agent of another build tries every entry
once again. A failure the socket caused keeps no hash, so the next state
with that entry tries it again. Each task's outcome replaces the module's
kept failure. A task that ends once the agent began to stop keeps no tried
hash and no outcome: the stop's signal ends the step's commands too. The
marks hold for one install, one build and one binding: the agent's
removal, a join and a leave delete them, and another build reads none of
them. A task that ran an install step leaves a mark of its own on disk until
a task of the module ends, so a plan toward ``absent`` after a restart
uninstalls what that step left.

Not pure: writes the state file, starts the tasks and opens streams.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import functools
import hashlib
import json
import os
import tempfile
import threading
import time

from neutrino_agent import AGENT_BUILD
from neutrino_agent.constants import (
    AGENT_CONFLICT_MARK_KEY,
    AGENT_CONTAINERS_MODULE,
    AGENT_DESIRED_STATE_PATH,
    AGENT_LEAVING_KEY,
    AGENT_METHOD_CONTAINER,
    AGENT_MODULE_INSTALL_RECHECK_S,
    AGENT_PLANNED_ONCE_STEPS,
    AGENT_PRESENT_WANTS,
    AGENT_TAKEN_OVER_KEY,
    AGENT_WAIT_CHECK,
    AGENT_WANT_ABSENT,
    AGENT_WANT_INSTALLED,
    AGENT_WANT_RUNNING,
    AGENT_WANT_STOPPED,
)
from neutrino_agent.core.tasks import (
    PLAN_COMPONENTS,
    PLAN_CONFIGURE,
    PLAN_INSTALL,
    PLAN_SWITCH,
    PLAN_UNINSTALL,
    ModuleTask,
    module_wait,
    task_line,
)
from neutrino_agent.exceptions import (
    GatewayUnreachable,
    ModuleApplyError,
    StepSuperseded,
)
from neutrino_agent.modules.remote_desktop.constants import REMOTE_DESKTOP_NAME
from neutrino_agent.modules.shared import system_package
from neutrino_agent.modules.shared.package import requires_of
from neutrino_agent.modules.shared.step_locks import StepLocks
from neutrino_agent.streams import STREAM_KIND_LOG, STREAM_KIND_PACKAGE
from neutrino_agent.streams.log import LogStream
from neutrino_agent.streams.package import PackageStream

# The order modules apply in. A container module the list does not name
# applies right after Containers, whose Podman runs it.
APPLY_ORDER = (
    "samba",
    "terminal",
    "ssh_server",
    "gitea",
    "ollama",
    "comfyui",
    "podman",
    "hermes_webui",
    "ayakaleaf",
    "astrbot",
    "vscode",
    "vs_codium",
    "code_server",
    "cloudcli",
    "codeg",
    "dsh",
    "codebuddy_code",
    "kimi_code",
    "claude_code",
    "codex",
    "opencode",
    "grok_build",
    "minimax_code",
    "qoder_cli",
    "copilot_cli",
    "gemini_cli",
    "pi",
    "agy",
    "grok_build_desktop",
    "zcode",
    "openidea",
    "siyuan",
    "remote_desktop",
)

# The wants that apply the hub's configuration.
CONFIGURING_WANTS = (AGENT_WANT_RUNNING, AGENT_WANT_STOPPED)
# The wants Install and Start write, under which an install a runner owes
# is planned. A join adopts a module stopped.
OWED_INSTALL_WANTS = (AGENT_WANT_INSTALLED, AGENT_WANT_RUNNING)

# The one failure the next state frame tries again: the socket went away
# under the operation, and nothing about the machine made it fail.
RETRIED_CODE = "hub_unreachable"
# A module's failure while a module it requires does not run.
CODE_MODULE_NEEDED = "module_needed"
# The file beside the state that keeps the hash last tried, per section.
TRIED_SUFFIX = ".tried"
# The state's section for the machine's AI tools, tried like a module.
AI_TOOLS_SECTION = "ai_tools"
# The state's section of the source sets its recipes name.
SOURCE_SETS_SECTION = "source_sets"
# The module whose Podman runs every container module.
CONTAINERS_MODULE = AGENT_CONTAINERS_MODULE
# How often a step reads a required module again once its task took.
REQUIRED_READ_LOOK_S = 1.0


def apply_order(modules: dict, runners: dict) -> list:
    """The modules of one state that have a runner, in the order they apply.

    Args:
        modules: The state's modules section.
        runners: Module name to its runner.

    Returns:
        The names in ``APPLY_ORDER``; a container module the order does not
        name comes right after Containers, by name.
    """
    named = [name for name in APPLY_ORDER if name in modules and name in runners]
    extra = sorted(
        name
        for name in modules
        if name in runners
        and name not in APPLY_ORDER
        and _method_of(modules[name]) == AGENT_METHOD_CONTAINER
    )
    slot = APPLY_ORDER.index(CONTAINERS_MODULE) + 1
    at = len([name for name in named if APPLY_ORDER.index(name) < slot])
    return named[:at] + extra + named[at:]


def _method_of(entry: dict) -> str:
    """The install method a state entry's recipe names, empty for none."""
    recipe = entry.get("install") if isinstance(entry, dict) else None
    return (
        str((recipe or {}).get("method", "") or "") if isinstance(recipe, dict) else ""
    )


def _requires_of(entry: dict) -> list:
    """The modules a state entry's recipe requires, empty for none."""
    recipe = entry.get("install") if isinstance(entry, dict) else None
    return requires_of(recipe)


def _section_hash(section) -> str:
    """The SHA-256 of one section's canonical JSON form."""
    serialized = json.dumps(section, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


class DesiredStateStore:
    """The last state taken from the hub, on disk."""

    def __init__(
        self, *, path: str = AGENT_DESIRED_STATE_PATH, build: str = AGENT_BUILD
    ):
        """
        Args:
            path: Where the file lives.
            build: The agent's build the hashes last tried are kept under.
        """
        self._path = path
        self._build = build
        # One open of the files at a time.
        self._lock = threading.Lock()

    def read(self) -> dict:
        """The stored state.

        Returns:
            The document, ``{hash, modules, desktop}``; empty when nothing
            was ever taken or the file cannot be read.
        """
        with self._lock:
            try:
                with open(self._path, "r", encoding="utf-8") as stream:
                    held = json.load(stream)
            except (OSError, ValueError):
                return {}
        return dict(held) if isinstance(held, dict) else {}

    def write(self, document: dict) -> None:
        """Keep one state, root-only, whole or not at all.

        Args:
            document: The state as the hub sent it.

        Raises:
            OSError: When the file cannot be written; the partial file is
                removed first.
        """
        directory = os.path.dirname(self._path)
        os.makedirs(directory, mode=0o700, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=directory, prefix=".desired_")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(document, stream)
            os.chmod(temporary, 0o600)
            with self._lock:
                os.replace(temporary, self._path)
        except BaseException:
            if os.path.exists(temporary):
                os.unlink(temporary)
            raise

    def read_tried(self) -> dict:
        """The hash of the entry last tried, per section, by this build.

        Returns:
            Module name, or ``ai_tools``, to the hash; empty when none is
            kept, the file cannot be read, it holds another shape, or
            another build of the agent kept it.
        """
        with self._lock:
            try:
                with open(self._path + TRIED_SUFFIX, "r", encoding="utf-8") as stream:
                    held = json.load(stream)
            except (OSError, ValueError):
                return {}
        if not isinstance(held, dict) or held.get("build") != self._build:
            return {}
        hashes = held.get("hashes")
        if not isinstance(hashes, dict):
            return {}
        return {
            str(name): value
            for name, value in hashes.items()
            if isinstance(value, str) and value
        }

    def clear_tried(self) -> None:
        """Delete every hash last tried, so the next state is applied whatever
        its hashes.

        Raises:
            OSError: When the file is there and cannot be deleted.
        """
        with self._lock:
            try:
                os.unlink(self._path + TRIED_SUFFIX)
            except FileNotFoundError:
                pass

    def write_tried(self, tried: dict) -> None:
        """Keep the hash of the entry last tried, per section, root-only,
        under this build.

        Args:
            tried: Module name, or ``ai_tools``, to the hash.

        Raises:
            OSError: When the file cannot be written.
        """
        directory = os.path.dirname(self._path)
        os.makedirs(directory, mode=0o700, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=directory, prefix=".tried_")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(
                    {"build": self._build, "hashes": dict(tried)},
                    stream,
                    sort_keys=True,
                )
            os.chmod(temporary, 0o600)
            with self._lock:
                os.replace(temporary, self._path + TRIED_SUFFIX)
        except BaseException:
            if os.path.exists(temporary):
                os.unlink(temporary)
            raise


class DesiredStateApplier:
    """Takes states from the hub and makes the latest one true, one task per module."""

    def __init__(
        self,
        *,
        engine,
        runners: dict,
        store: DesiredStateStore,
        rdp=None,
        log=print,
        open_stream=None,
        package_dir: str = "",
        ai_tools=None,
        locks=None,
        recheck_s: float = AGENT_MODULE_INSTALL_RECHECK_S,
    ):
        """
        Args:
            engine: The :class:`ModuleEngine`, which observes each module
                against the state, reports it, and builds its steps.
            runners: Module name to its runner, for the modules this agent
                applies.
            store: Where the last taken state is kept.
            rdp: The :class:`RdpShareHost` the desktop section is handed
                to; None applies nothing of it.
            log: Callable used for progress messages.
            open_stream: Called with ``(kind, **args)`` to open a stream
                to the hub; returns its channel and raises
                :class:`GatewayUnreachable` with no socket. None opens
                nothing: an install that needs bytes then fails
                ``hub_unreachable``.
            package_dir: Where a package's bytes land until their digest
                is checked.
            ai_tools: The :class:`AiToolsApplier` whose steps make the
                state's ``ai_tools`` section true; None applies nothing of
                it.
            locks: The agent's :class:`StepLocks`; None makes a set of its
                own.
            recheck_s: How often a step that waits for something outside
                the agent runs again.
        """
        self._engine = engine
        self._runners = dict(runners)
        self._store = store
        self._rdp = rdp
        self._log = log
        self._open_stream = open_stream
        self._package_dir = package_dir
        self._ai_tools = ai_tools
        self._locks = locks if locks is not None else StepLocks()
        self._recheck_s = recheck_s
        self._lock = threading.Lock()
        self._tried_write_lock = threading.Lock()
        self._idle = threading.Condition(self._lock)
        self._pending: "dict | None" = None
        self._is_dispatching = False
        # The latest state dispatched, its modules by name, and the names
        # with a runner in the order they apply.
        self._document: dict = {}
        self._modules: dict = {}
        self._hashes: dict = {}
        self._order: list = []
        # The running task of each module, and of ``ai_tools``, by name.
        self._tasks: dict = {}
        # The modules a configure task was asked for before a state named them.
        self._asked: set = set()
        self._applied_hash = ""
        self._tried = store.read_tried()
        # Module name to its last task's failure in this process, ``{"state",
        # "code", "params", "step"}``; None when it took.
        self._outcomes: dict = {}
        self._state_error: "dict | None" = None
        # Set once the agent began to stop: a task that ends after it keeps
        # nothing.
        self._stopping = threading.Event()
        self._wakeup = threading.Event()
        self._worker = threading.Thread(
            target=self._run, name="desired_state", daemon=True
        )
        self._worker.start()

    @property
    def applied_hash(self) -> str:
        """The hash of the last state every mentioned module's task applied."""
        with self._lock:
            return self._applied_hash

    @property
    def state_error(self) -> "dict | None":
        """Why the last state did not fully apply, as ``{"code", "params"}``."""
        with self._lock:
            return dict(self._state_error) if self._state_error else None

    @property
    def locks(self):
        """The agent's step locks. The self-update and a verb take them too."""
        return self._locks

    def stop(self) -> None:
        """Count every step's result from now on as the agent's stop.

        Each running task ends at its next step boundary, and a task that
        ends from now on keeps no tried hash and leaves the module's kept
        failure as it was, so the next start plans each module again from
        what the machine shows. Safe to call from a signal handler: it takes
        no lock the caller can hold.
        """
        self._stopping.set()

    def settle(self, module: str, timeout_s: float) -> bool:
        """Wait until no state is pending and one module's task has ended.

        A verb that acts on a module runs after that module's task, not
        beside it.

        Args:
            module: The module; empty waits for every task.
            timeout_s: How long to wait.

        Returns:
            True when nothing is pending and the task has ended; False when
            the wait ran out.
        """
        with self._idle:
            return self._idle.wait_for(
                functools.partial(self._is_settled, module), timeout_s
            )

    def forget_tried(self) -> None:
        """Forget the hashes last tried, here and on disk, and the applied hash.

        A join and a leave end what each was tried against, and the first
        report of the new binding names no hash.
        """
        with self._lock:
            self._tried = {}
            self._forget_applied()
        try:
            self._store.clear_tried()
        except OSError as error:
            self._log(f"could not forget the tried state: {error}")

    def reload_tried(self) -> None:
        """Read the hashes last tried from disk again and forget the applied
        hash, after another process changed the binding and with it the
        marks."""
        tried = self._store.read_tried()
        with self._lock:
            self._tried = tried
            self._forget_applied()

    def stop_modules(self) -> None:
        """Stop each module the kept state wants ``running``, once the machine left its hub.

        Each such entry goes to the worker under ``stopped`` with the
        leave's mark, its recipe and its configuration as the hub sent
        them. A module whose runner runs no service and one the hub took
        over are left out. The kept state stays as the hub sent it.
        """
        held = self._store.read()
        modules = held.get("modules")
        stopping = {}
        for name, entry in (modules if isinstance(modules, dict) else {}).items():
            if not isinstance(entry, dict):
                continue
            if str(entry.get("want", "") or "") != AGENT_WANT_RUNNING:
                continue
            if entry.get(AGENT_TAKEN_OVER_KEY) is True:
                continue
            runner = self._runners.get(name)
            if runner is not None and not runner.is_service:
                continue
            stopping[name] = {
                **entry,
                "want": AGENT_WANT_STOPPED,
                AGENT_LEAVING_KEY: True,
            }
        if not stopping:
            return
        document = {"modules": stopping}
        source_sets = held.get(SOURCE_SETS_SECTION)
        if isinstance(source_sets, dict):
            document[SOURCE_SETS_SECTION] = source_sets
        with self._lock:
            self._pending = document
        self._wakeup.set()

    def latest(self) -> dict:
        """The last state taken from the hub, as it was kept.

        Returns:
            The document, ``{hash, modules, desktop}``; empty when none was
            ever taken.
        """
        return self._store.read()

    def take(self, document: dict) -> None:
        """Keep one state from the hub and apply it when it is news.

        Args:
            document: The state, ``{hash, modules, desktop}``.
        """
        kept = dict(document)
        try:
            self._store.write(kept)
        except OSError as error:
            self._log(f"could not keep the desired state: {error}")
        with self._lock:
            self._pending = kept
        self._wakeup.set()

    def apply(self, document: dict) -> None:
        """Make one state's tasks in the caller's thread. Each task runs on a thread of its own.

        A module with a runner whose entry's hash is neither the one last
        tried nor the one its running task works from gets a task, or hands
        its running task the newer entry, in ``APPLY_ORDER``, a container
        module the order does not name right after Containers. The
        ``ai_tools`` section gets a task of its own the same way.

        Args:
            document: The state, ``{hash, modules, desktop, source_sets}``.
        """
        modules = document.get("modules")
        modules = {
            name: entry
            for name, entry in (modules if isinstance(modules, dict) else {}).items()
            if isinstance(entry, dict)
        }
        source_sets = document.get(SOURCE_SETS_SECTION)
        self._engine.take_state(
            modules, source_sets if isinstance(source_sets, dict) else {}
        )
        self._apply_desktop(document.get("desktop"))
        hashes = {
            name: _section_hash(
                [entry, document.get("desktop")]
                if name == REMOTE_DESKTOP_NAME
                else entry
            )
            for name, entry in modules.items()
        }
        runners = {**self._runners, **self._engine.container_runners()}
        order = apply_order(modules, runners)
        made = []
        with self._lock:
            self._document = dict(document)
            self._modules = modules
            self._hashes = hashes
            self._order = order
            asked, self._asked = self._asked, set()
            for name in order:
                made.append(
                    self._offer(
                        name, modules[name], hashes[name], is_asked=name in asked
                    )
                )
            if self._ai_tools is not None:
                section = document.get(AI_TOOLS_SECTION)
                made.append(
                    self._offer(
                        AI_TOOLS_SECTION, {"section": section}, _section_hash(section)
                    )
                )
            self._settle_hash()
        for task in made:
            if task is not None:
                task.start()
        self._engine.refresh_now()

    # --- what a task asks of its owner ---

    def task_started(self, task) -> None:
        """Hand the lines the runners log on the task's thread to its log stream,
        and the waits of its package runs to its row.

        Args:
            task: The task, on its own thread.
        """
        self._engine.set_line_sink(task.log)
        system_package.set_wait_sink(task.set_wait)

    def plan_task(self, task, entry: dict, *, has_installed: bool) -> tuple:
        """Plan a task's steps from its entry and what the machine shows.

        ``absent`` plans the uninstall when the software is there, one
        component of it for a module of several, the last install failed, or
        this task or one the agent's stop cut already ran an install step; a
        present ``want`` plans the removal of each component installed and
        no longer chosen, then the install when the software is missing, the last
        install failed, or, under ``installed`` or ``running``, the runner
        lacks a part its install adds, as Containers' machine image on
        Windows and macOS and its ``runc`` on Linux, the version switch
        when a ``hub`` module's kept
        version differs from its recipe's, then the configure steps under
        ``stopped`` and ``running``, less a second ``wait_module`` or
        ``settings``. An entry
        that carries ``is_taken_over`` plans no install and no version
        switch, whatever the machine shows, and under ``stopped`` and
        ``running`` one ``configure`` step that checks the configuration
        and writes nothing. An entry of the stop that follows a leave plans
        no install and no version switch either, and the configure steps
        only for a module the presence check finds. While the runner reports
        a person's copy it cannot run beside, the entry plans nothing,
        unless it carries a ``conflict_mark`` the module has not acted on:
        then the ``remove_conflict`` step comes first and the rest is
        planned as above.

        Args:
            task: The task.
            entry: The state's entry it plans from.
            has_installed: Whether this task already ran an install step.

        Returns:
            ``(kind, steps)``: ``install``, ``switch``, ``uninstall``,
            ``components`` or ``configure``, and the :class:`ModuleStep`
            list.
        """
        name = task.name
        if name == AI_TOOLS_SECTION:
            return PLAN_CONFIGURE, self._ai_tools.steps(
                entry.get("section"), receive=self.receive
            )
        if self._engine.conflict_of(name, entry):
            if not self._engine.is_conflict_mark_new(
                name, str(entry.get(AGENT_CONFLICT_MARK_KEY, "") or "")
            ):
                self._log(task_line(name, "a copy installed outside Neutrino stands"))
                return PLAN_CONFIGURE, []
            removal = self._engine.conflict_steps(name, entry)
            kind, steps = self._plan_module(task, entry, has_installed=has_installed)
            return kind, removal + steps
        return self._plan_module(task, entry, has_installed=has_installed)

    def _plan_module(self, task, entry: dict, *, has_installed: bool) -> tuple:
        """Plan a module's steps from its entry, as :meth:`plan_task` says, its conflict aside."""
        name = task.name
        want = str(entry.get("want", "") or "")
        if want == AGENT_WANT_ABSENT:
            if (
                has_installed
                or self._engine.has_install_mark(name)
                or self._engine.is_install_failed(name)
                or self._engine.is_data_remove_failed(name)
                or self._engine.is_installed(name, entry, is_any=True)
            ):
                return PLAN_UNINSTALL, self._engine.uninstall_steps(name, entry)
            self._engine.clear_configured(name)
            return PLAN_CONFIGURE, []
        if want not in AGENT_PRESENT_WANTS:
            self._log(task_line(name, f"want {want!r} is not one this agent knows"))
            return PLAN_CONFIGURE, []
        if entry.get(AGENT_TAKEN_OVER_KEY) is True:
            if want not in CONFIGURING_WANTS:
                return PLAN_CONFIGURE, []
            return PLAN_CONFIGURE, self._engine.check_steps(name, entry)
        if entry.get(AGENT_LEAVING_KEY) is True:
            if want not in CONFIGURING_WANTS or not self._engine.is_installed(
                name, entry
            ):
                return PLAN_CONFIGURE, []
            return PLAN_CONFIGURE, self._engine.configure_steps(name, entry, want)
        kind = PLAN_CONFIGURE
        steps = self._engine.component_removal_steps(name, entry)
        if steps:
            kind = PLAN_COMPONENTS
        if (
            self._engine.is_install_failed(name)
            or not self._engine.is_installed(name, entry)
            or (
                want in OWED_INSTALL_WANTS and self._engine.is_install_owed(name, entry)
            )
        ):
            kind = PLAN_INSTALL
            steps += self._engine.install_steps(name, entry)
        elif self._engine.take_version_switch(name, entry):
            kind = PLAN_SWITCH
            steps += self._engine.switch_steps(name, entry)
        if want in CONFIGURING_WANTS:
            configuring = self._engine.configure_steps(name, entry, want)
            planned = {step.name for step in steps}
            configuring = [
                step
                for step in configuring
                if step.name not in AGENT_PLANNED_ONCE_STEPS or step.name not in planned
            ]
            steps += configuring
        return kind, steps

    def install_step_ran(self, task) -> None:
        """Keep the mark that a task ran an install step, until a task of the module ends.

        Args:
            task: The task, about to run its first install step.
        """
        try:
            self._engine.keep_install_mark(task.name)
        except OSError as error:
            self._log(task_line(task.name, f"could not keep the install mark: {error}"))

    def is_stopping(self) -> bool:
        """Whether the agent began to stop.

        Returns:
            True once :meth:`stop` was called.
        """
        return self._stopping.is_set()

    def is_task_cut(self, task) -> bool:
        """Whether a task ends at the next step boundary with no failure.

        Every task ends there once the agent began to stop, and an
        installed module's configure task while the ``want`` of a module it
        requires is not ``running``.

        Args:
            task: The task.

        Returns:
            True when its next step is not to run.
        """
        if self._stopping.is_set():
            return True
        if task.kind != PLAN_CONFIGURE:
            return False
        return any(
            self._want_of(module) != AGENT_WANT_RUNNING
            for module in _requires_of(task.entry)
        )

    def end_task(self, task, outcome, *, is_cut: bool, is_forced: bool = False) -> bool:
        """End a task, unless a newer entry came: keep its outcome and its tried hash.

        A task that ends once the agent began to stop keeps neither: its
        tried hash goes, and the module's kept failure and its install mark
        stay as they were. Any other end deletes the install mark.

        Args:
            task: The task.
            outcome: Its failure, ``{"state", "code", "params", "step"}``;
                None when every step took.
            is_cut: Whether it ended at a step boundary with no failure,
                which keeps no tried hash.
            is_forced: Whether it ends whatever newer entry it holds.

        Returns:
            True when the task ended; False when it holds a newer entry and
            plans again.
        """
        name = task.name
        entry = task.entry
        with self._lock:
            is_stopped = self._stopping.is_set()
            if task.has_newer() and not is_forced and not is_stopped:
                return False
            task.end()
            is_kept = (
                not is_cut
                and not is_stopped
                and (outcome is None or outcome.get("code") != RETRIED_CODE)
            )
            if is_kept:
                self._tried[name] = task.planned_hash
            else:
                self._tried.pop(name, None)
            if name != AI_TOOLS_SECTION and not is_stopped:
                self._outcomes[name] = dict(outcome) if outcome else None
        try:
            self._write_tried()
            if is_stopped:
                self._log(task_line(name, "ended by the agent's stop; nothing kept"))
            elif name != AI_TOOLS_SECTION:
                self._engine.clear_install_mark(name)
                self._keep_outcome(task, entry, outcome, is_cut=is_cut)
        finally:
            with self._idle:
                if self._tasks.get(name) is task:
                    del self._tasks[name]
                self._settle_hash()
                self._idle.notify_all()
        return True

    def task_changed(self, task) -> None:
        """Put a module task's row on the module's report row.

        Args:
            task: The task.
        """
        if task.name != AI_TOOLS_SECTION:
            self._engine.publish_task(task.name, task.row(), task.state(), task.wait())

    def pending_wait(self, task) -> dict:
        """What a step waiting for something outside the agent names.

        Args:
            task: The task.

        Returns:
            The runner's own wait where it names one, ``reboot_required``
            among them; else ``waiting_for_check {seconds}``.
        """
        runner = self._runner_of(task.name)
        wait = {}
        if runner is not None:
            try:
                wait = dict(runner.install_wait() or {})
            except Exception:  # noqa: BLE001 - a wait that cannot be read names none
                wait = {}
        if str(wait.get("code", "") or ""):
            return {"code": wait["code"], "params": dict(wait.get("params") or {})}
        return {
            "code": AGENT_WAIT_CHECK,
            "params": {"seconds": int(self._recheck_s)},
        }

    def closing_state(self, task) -> tuple:
        """The state and the failure a task's log stream closes with.

        Args:
            task: The task, ended.

        Returns:
            ``(state, failure)``: the module's state as the report now
            reads it, and its last task's failure, None when it took.
        """
        state = str((self._engine.report().get(task.name) or {}).get("state", ""))
        with self._lock:
            return state, self._outcomes.get(task.name)

    def open_log(self, name: str) -> "LogStream | None":
        """A ``log {module}`` stream to the hub, or None with no socket.

        Args:
            name: The module name; ``ai_tools`` opens none.

        Returns:
            The stream.
        """
        if self._open_stream is None or name == AI_TOOLS_SECTION:
            return None
        try:
            return LogStream(self._open_stream(STREAM_KIND_LOG, module=name))
        except GatewayUnreachable:
            return None

    def receive(self, name: str, artifact: dict) -> dict:
        """One artifact's bytes, down a ``package {module, artifact, digest}`` stream.

        Args:
            name: The module the artifact belongs to, or ``cc_switch``.
            artifact: The recipe's artifact, ``{name, digest, ...}``.

        Returns:
            ``{"path", "sha256"}`` naming the file the close's digest
            checked and that digest, or ``{"code", "params"}``.
        """
        if self._open_stream is None:
            return {"code": RETRIED_CODE, "params": {}}
        try:
            channel = self._open_stream(
                STREAM_KIND_PACKAGE,
                module=name,
                artifact=str(artifact.get("name", "") or ""),
                digest=str(artifact.get("digest", "") or ""),
            )
        except GatewayUnreachable:
            return {"code": RETRIED_CODE, "params": {}}
        return PackageStream(channel, directory=self._package_dir).receive()

    def wait_for_module(self, task, module: str) -> None:
        """Wait until a module the task's module requires reads ``running`` and has no task.

        A configure task of an installed module plans again once the
        required module's ``want`` is not ``running``, and so ends with no
        failure, as :meth:`is_task_cut` has it. A read begun during the
        required module's task can land after the task ends, and a failed
        read of a Podman machine is kept a few seconds, so a required module
        whose task took is read again for one recheck interval.

        Args:
            task: The requiring module's task.
            module: The required module.

        Raises:
            ModuleApplyError: ``module_needed {module, state}`` when the
                required module's ``want`` is not ``running`` in an install,
                when it has no task and its last task failed or it had none,
                or when it does not read ``running`` by the interval's end.
            StepSuperseded: When the task holds a newer entry meanwhile, or
                is a configure task that ends at the step's boundary.
        """
        read_until = None
        while True:
            with self._lock:
                want = self._want_of(module)
                required = self._tasks.get(module)
                has_taken = module in self._outcomes and not self._outcomes[module]
            if want != AGENT_WANT_RUNNING:
                if self.is_task_cut(task):
                    raise StepSuperseded(task.name)
                raise self._module_needed(module)
            if required is not None:
                task.set_wait(module_wait(module))
                task.wait_for_task(required)
                continue
            if self._state_of(module) == AGENT_WANT_RUNNING:
                task.set_wait({})
                return
            now = time.monotonic()
            read_until = now + self._recheck_s if read_until is None else read_until
            if not has_taken or now >= read_until:
                raise self._module_needed(module)
            task.set_wait(module_wait(module))
            task.wait_for_newer(REQUIRED_READ_LOOK_S)
            self._engine.refresh_one(module)

    def ask_configure(self, name: str, *, is_answered_by_task: bool = False):
        """Ask for a configure task of one module, from its entry in the latest state.

        A running task of the module takes the ask as a newer entry and
        plans again once its running step ends; two asks while it runs make
        one more plan. An ask that any ``configure`` answers changes nothing
        while a task runs. With no task running, a task is made whatever
        hash was last tried. An ask before the latest state names the module
        is kept for the next state, which makes the task.

        Args:
            name: The module.
            is_answered_by_task: Whether the running task's own
                ``configure`` reads what the ask is for.

        Returns:
            The task that answers the ask; None when the latest state names
            no such module.
        """
        made = None
        with self._lock:
            entry = self._modules.get(name)
            if entry is None:
                self._asked.add(name)
                return None
            entry_hash = self._hashes.get(name, "")
            task = self._tasks.get(name)
            if task is not None and task.is_running:
                if not is_answered_by_task:
                    task.offer(entry, entry_hash)
            else:
                task = made = self._new_task(name, entry, entry_hash)
        if made is not None:
            made.start()
        return task

    def render_containers(self, task) -> None:
        """Ask Containers for a configure task, and wait for it to end.

        Containers' running task takes the ask as a newer entry and
        configures once more after its plan; two asks while it runs make
        one more configure.

        Args:
            task: The container module's task.

        Raises:
            ModuleApplyError: ``module_needed {module, state}`` when
                Containers is not to run, or does not read ``running``
                afterwards.
            StepSuperseded: When the task holds a newer entry meanwhile.
        """
        with self._lock:
            is_wanted = self._want_of(CONTAINERS_MODULE) == AGENT_WANT_RUNNING
        containers = self.ask_configure(CONTAINERS_MODULE) if is_wanted else None
        if containers is None:
            raise self._module_needed(CONTAINERS_MODULE)
        task.set_wait(module_wait(CONTAINERS_MODULE))
        task.wait_for_task(containers)
        self.wait_for_module(task, CONTAINERS_MODULE)

    def stop_requiring_modules(self, task) -> None:
        """Take down what each module requiring a stopping module serves.

        Each one whose ``want`` is ``running`` loses its tried hash, and its
        running task plans again, so the state that starts the required
        module again plans its start. A latest state with the stopping
        module's ``want`` at ``running`` changes nothing, since no start
        follows it.

        Args:
            task: The stopping module's task.
        """
        with self._lock:
            if self._want_of(task.name) == AGENT_WANT_RUNNING:
                return
            requiring = [
                name
                for name, entry in self._modules.items()
                if task.name in _requires_of(entry)
            ]
            for name in requiring:
                if self._want_of(name) == AGENT_WANT_RUNNING:
                    self._tried.pop(name, None)
                    running = self._tasks.get(name)
                    if running is not None and running.is_running:
                        running.offer(self._modules[name], self._hashes.get(name, ""))
        self._write_tried()
        for name in requiring:
            runner = self._runner_of(name)
            if runner is None:
                continue
            try:
                runner.required_module_stopped()
            except OSError as error:
                self._log(task_line(name, f"not taken down: {error}"))

    def _keep_outcome(self, task, entry: dict, outcome, *, is_cut: bool) -> None:
        """Mark a module configured once its task took, keep its failure, and read its row again.

        A task of a module taken over checked the configuration alone and
        marks nothing.
        """
        name = task.name
        want = str(entry.get("want", "") or "")
        if (
            outcome is None
            and not is_cut
            and want in CONFIGURING_WANTS
            and entry.get(AGENT_TAKEN_OVER_KEY) is not True
        ):
            try:
                self._engine.mark_configured(name)
            except OSError as error:
                self._log(task_line(name, f"could not mark it configured: {error}"))
        if outcome is not None:
            said = " ".join(
                f"{key}={value}" for key, value in outcome["params"].items()
            )
            self._log(task_line(name, f"{outcome['code']} {said}".rstrip()[:500]))
        self._engine.record_failure(name, outcome)
        self._engine.publish_task(name, task.row(), "", {})
        if task.kind == PLAN_CONFIGURE:
            self._engine.refresh_one(name)

    def _is_settled(self, module: str) -> bool:
        """Whether no state is pending and the module's task has ended. Call under the lock."""
        if self._pending is not None or self._is_dispatching:
            return False
        if module:
            return module not in self._tasks
        return not self._tasks

    def _offer(self, name: str, entry: dict, entry_hash: str, *, is_asked=False):
        """Hand one entry to the module's running task, or make a task for it. Call under the lock.

        Args:
            name: The module.
            entry: The state's entry.
            entry_hash: Its hash.
            is_asked: Whether the module asked for a configure task before
                a state named it, which plans it whatever hash was tried.

        Returns:
            The task made, for the caller to start; None when none was.
        """
        task = self._tasks.get(name)
        if task is not None and task.is_running:
            if task.entry_hash != entry_hash or is_asked:
                task.offer(entry, entry_hash)
            return None
        if (
            entry_hash == self._tried.get(name)
            and not is_asked
            and not self._engine.has_install_mark(name)
        ):
            return None
        return self._new_task(name, entry, entry_hash)

    def _new_task(self, name: str, entry: dict, entry_hash: str):
        """A task for one module, kept as its running one. Call under the lock."""
        task = ModuleTask(
            name=name,
            entry=entry,
            entry_hash=entry_hash,
            owner=self,
            locks=self._locks,
            log=self._log,
            recheck_s=self._recheck_s,
        )
        self._tasks[name] = task
        return task

    def _runner_of(self, name: str):
        """The runner of one module, a container module's made since the start among them."""
        return self._runners.get(name) or self._engine.runner_of(name)

    def _want_of(self, module: str) -> str:
        """A module's ``want`` in the latest state. Call under the lock."""
        entry = self._modules.get(module) or {}
        return str(entry.get("want", "") or "")

    def _state_of(self, module: str) -> str:
        """A module's state as its row reads it now, read first when nothing read it yet."""
        row = self._engine.report().get(module) or {}
        if not str(row.get("state", "") or ""):
            self._engine.refresh_one(module)
            row = self._engine.report().get(module) or {}
        return str(row.get("state", "") or "")

    def _module_needed(self, module: str) -> ModuleApplyError:
        """``module_needed {module, state}`` naming a required module and the state it reads."""
        return ModuleApplyError(
            CODE_MODULE_NEEDED, {"module": module, "state": self._state_of(module)}
        )

    def _apply_desktop(self, wanted) -> None:
        """Give the desktop host the seat password the hub holds.

        The Remote desktop module writes it into RustDesk's settings when it
        applies, and only when it is not the one written there.

        Args:
            wanted: The state's ``desktop`` section, or anything else when
                it carries none.
        """
        if self._rdp is None or not isinstance(wanted, dict):
            return
        self._rdp.take_seat_password(str(wanted.get("seat_password", "")))

    def _forget_applied(self) -> None:
        """Empty the applied hash, and the hash a task of the old binding
        would move it to when it ends. Call under the lock."""
        self._applied_hash = ""
        self._document = {}

    def _write_tried(self) -> None:
        """Keep the hashes last tried on disk. A failure is a line in the log.

        Tasks end together, so each write reads the hashes after the one before
        it has landed, and none puts an older set back.
        """
        with self._tried_write_lock:
            with self._lock:
                tried = dict(self._tried)
            try:
                self._store.write_tried(tried)
            except OSError as error:
                self._log(f"could not keep the tried state: {error}")

    def _settle_hash(self) -> None:
        """Move the applied hash and the state error by every mentioned module's task. Call under the lock."""
        if self._stopping.is_set():
            return
        first_failure = None
        for name in self._order:
            outcome = self._outcomes.get(name)
            if outcome is not None and first_failure is None:
                first_failure = {"module": name, **outcome}
        if first_failure is not None:
            self._state_error = {
                "code": first_failure["code"],
                "params": {
                    "module": first_failure["module"],
                    **first_failure["params"],
                },
            }
            return
        self._state_error = None
        is_busy = any(name in self._tasks for name in self._order) or (
            AI_TOOLS_SECTION in self._tasks
        )
        if not is_busy:
            self._applied_hash = str(self._document.get("hash", "") or "")

    def _run(self) -> None:
        while True:
            self._wakeup.wait()
            self._wakeup.clear()
            while True:
                with self._lock:
                    pending = self._pending
                    self._pending = None
                    self._is_dispatching = pending is not None
                if pending is None:
                    with self._idle:
                        self._idle.notify_all()
                    break
                try:
                    self.apply(pending)
                except Exception as error:  # noqa: BLE001 - the loop must survive
                    self._log(f"applying the desired state crashed: {error}")
                finally:
                    with self._idle:
                        self._is_dispatching = False
                        self._idle.notify_all()
