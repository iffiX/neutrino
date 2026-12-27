"""What a module runner is.

A module is machine software the hub administers: a file share, a git
server, a container engine. One runner owns one module: it puts the
software on the machine and takes it off, makes the hub's desired
configuration true, answers the verbs a ``command`` stream names, and
observes what is true afterwards. It decides nothing about when, because
the hub is the only thing that holds policy.

Every status a runner's caller returns is typed:
``{"state", "is_active", "code", "params", "details"}``, never an English
sentence, so every surface does its own wording.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import functools
import os
import subprocess
from dataclasses import dataclass, field

from neutrino_agent.constants import (
    AGENT_ARTIFACT_KEPT_SUFFIXES,
    AGENT_ARTIFACT_KIND_INNO,
    AGENT_ARTIFACT_KIND_MSI,
    AGENT_ARTIFACT_KIND_PKG,
    AGENT_ARTIFACT_PROGRAM_KINDS,
    AGENT_LOG_ROTATED_SUFFIX,
    AGENT_MODULE_JOURNAL_LINES,
    AGENT_MODULE_STATE_FAILED,
    AGENT_MODULE_VERB_JOURNAL,
    AGENT_MODULE_VERB_VALIDATE,
    AGENT_TASK_LINE_PATTERN,
)
from neutrino_agent.exceptions import ModuleApplyError, PlatformUnsupportedError
from neutrino_agent.modules.shared import installers
from neutrino_agent.modules.shared.log_tail import file_tail, mask_secrets
from neutrino_agent.modules.shared.package import (
    all_artifacts,
    is_archive_kind,
    is_plain_name,
    joiner,
    keep_artifact,
    params_of,
    place_binary,
    remove_path,
    unpack_artifact,
)
from neutrino_agent.modules.shared.subprocess_run import units_journal


def _ignore_status(name: str, status: dict) -> None:
    """Swallow a transient status when nobody is watching."""


def command_outcome(
    exit_code: int, code: str = "", params: "dict | None" = None, output: str = ""
) -> dict:
    """One command's result, the shape every command stream closes with.

    Args:
        exit_code: The command's exit status; 0 means success.
        code: Why it failed, typed; empty on success.
        params: What the wording names.
        output: What the command printed.

    Returns:
        ``{"exit_code", "code", "params", "output"}``.
    """
    return {
        "exit_code": int(exit_code),
        "code": code,
        "params": dict(params or {}),
        "output": output,
    }


@dataclass(frozen=True)
class ModuleStep:
    """One step of a module's task: a named part with one start and one end.

    Attributes:
        name: The step's name, from the closed list every surface words.
        run: Called with the task's context, which logs a line, receives an
            artifact and waits for another module; raises
            :class:`ModuleApplyError` when the step fails and
            :class:`ModuleInstallPending` while what it waits for outside
            the agent has not happened, after which it runs again.
        params: What the step is about, such as ``{"account": "anna"}``.
        locks: The step locks it takes, ``(lock, mode)`` pairs.
        failed_state: The state a failure of the step reads,
            ``install_failed`` or ``failed``.
        error_code: The code an unexpected exception of the step reads.
    """

    name: str
    run: object
    params: dict = field(default_factory=dict)
    locks: tuple = ()
    failed_state: str = AGENT_MODULE_STATE_FAILED
    error_code: str = "apply_failed"


class ModuleRunner:
    """Installs, configures, observes and answers for one kind of module.

    Attributes:
        runner: The name a recipe's ``runner`` chooses this runner by.
        name: The module's name on the wire.
        is_service: Whether the module runs a service a **Stop** takes down.
    """

    runner = ""
    name = ""
    is_service = True

    def __init__(self, *, platform, log=print, publish=None):
        """
        Args:
            platform: The machine's platform, behind the contract.
            log: Callable used for progress messages.
            publish: Called with ``(name, status)`` for transient states,
                installing and uninstalling, so a watcher sees a step start
                rather than only its result. None publishes nothing.
        """
        self._platform = platform
        self._log = log
        self._publish = publish if publish is not None else _ignore_status
        # The log sources a journal could not read, each warned of once.
        self._unread_sources: set = set()
        # Asks the agent for a configure task of this module; None asks nobody.
        self._configure_asker = None

    @property
    def module_dir(self) -> str:
        """The module's directory under the state root, where its software lands."""
        join = joiner(self._platform.os_name)
        return join(self._platform.agent_var_dir(), self.name)

    def verify(self, recipe: dict) -> bool:
        """Whether the software is on this machine, by the runner's own check.

        Only a ``builtin`` recipe and a module the state does not name are
        judged by it; every other method's check is its recipe's.

        Args:
            recipe: The module's recipe, empty for a module the state does
                not name.

        Returns:
            False for a runner with no check of its own.
        """
        return False

    def verify_environment(self) -> dict:
        """The variables a recipe's ``verify`` runs with, beside the agent's own.

        Returns:
            Empty for a module whose ``verify`` needs none.
        """
        return {}

    def details(self, recipe: dict) -> dict:
        """What the surfaces show beside this module's row.

        Bounded live reads a person looks at, never anything a wording
        table words. Empty for a module with nothing to add.

        Args:
            recipe: The module's recipe, empty for a module the state does
                not name.

        Returns:
            The details, empty by default.
        """
        return {}

    def take_recipe(self, recipe: dict) -> None:
        """Take the recipe the state names for this module.

        Args:
            recipe: ``{runner, method, params}``.
        """

    def take_config(self, config: dict) -> None:
        """Take the configuration the state names for this module, before any apply of it.

        Args:
            config: The module's configuration in the state.
        """

    def take_source_sets(self, source_sets: dict) -> None:
        """Take the state's ``source_sets`` section.

        Args:
            source_sets: ``{name: {probe, sources, variables}}``, each set a
                recipe of the state names.
        """

    def bind_configure_asker(self, asker) -> None:
        """Take what asks the agent for a configure task of this module.

        Args:
            asker: Called with no argument, or with ``is_answered_by_task``
                true; asks for a configure task from the module's entry in
                the latest state.
        """
        self._configure_asker = asker

    def ask_configure(self, *, is_answered_by_task: bool = False) -> bool:
        """Ask the agent for a configure task of this module, outside the state's own tasks.

        Args:
            is_answered_by_task: Whether a running task's own ``configure``
                reads what the ask is for, so the ask changes nothing while
                one runs.

        Returns:
            Whether something took the ask.
        """
        asker = self._configure_asker
        if asker is None:
            return False
        if is_answered_by_task:
            asker(is_answered_by_task=True)
        else:
            asker()
        return True

    def step_locks(self, step: str) -> tuple:
        """The step locks this module adds to one of its steps.

        Args:
            step: The step's name.

        Returns:
            ``(lock, mode)`` pairs; none by default.
        """
        return ()

    def install_steps(self, recipe: dict, steps: list) -> list:
        """The steps of this module's install.

        Args:
            recipe: The module's recipe.
            steps: The :class:`ModuleStep` list the install method plans.

        Returns:
            The steps; the method's own by default.
        """
        return steps

    def configure_steps(self, config: dict, want: str, steps: list) -> list:
        """The steps that apply this module's configuration and settle its unit.

        Args:
            config: The configuration the task's entry carries.
            want: ``running`` or ``stopped``.
            steps: ``configure``, then ``start`` or ``stop``, as the core
                plans them.

        Returns:
            The steps; the core's own by default.
        """
        return steps

    def uninstall_steps(self, recipe: dict, steps: list) -> list:
        """The steps of this module's uninstall.

        Args:
            recipe: The module's recipe.
            steps: The one ``uninstall`` step the core plans.

        Returns:
            The steps; the core's own by default.
        """
        return steps

    def install(self, recipe: dict) -> None:
        """Install what the recipe names by name: a ``hub`` entry's system packages.

        Args:
            recipe: The module's recipe.

        Raises:
            InstallError: If the package manager refuses.
            PlatformUnsupportedError: If this platform installs nothing.
        """
        packages = [str(name) for name in params_of(recipe).get("packages") or []]
        if not packages:
            return
        output = self._platform.install_system_packages(packages)
        if output.strip():
            self._log(output.strip())

    def install_artifact(self, recipe: dict, artifact: dict, path: str) -> None:
        """Put one artifact the hub handed down on the machine, as its kind says.

        An archive is unpacked under its directory in the module's own,
        sealed, and labelled so the system's service manager runs it, an
        msi, a pkg or an Inno Setup installer is kept there and installed, a
        zstd file is kept there, and a program or an AppImage is kept at
        :meth:`binary_path`; the module's directory is then opened to every
        account.

        Args:
            recipe: The module's recipe.
            artifact: ``{name, kind, digest, directory}`` as the recipe
                names it.
            path: The received file, whose digest was checked.

        Raises:
            ModuleApplyError: ``install_failed {detail}`` for an artifact
                this module cannot put anywhere or an archive that cannot be
                unpacked.
            InstallError: When the system's installer refuses a package.
            OSError: When the module's directory cannot be written.
            subprocess.CalledProcessError: When SELinux's label cannot be
                set on the unpack.
        """
        kind = str(artifact.get("kind", "") or "")
        join = joiner(self._platform.os_name)
        module_dir = self.module_dir
        if is_archive_kind(kind):
            placed = unpack_artifact(artifact, path, module_dir=module_dir, join=join)
            self._platform.label_programs(placed)
        elif kind in AGENT_ARTIFACT_KEPT_SUFFIXES:
            kept = keep_artifact(artifact, path, module_dir=module_dir, join=join)
            if kind == AGENT_ARTIFACT_KIND_MSI:
                log_path = os.path.splitext(kept)[0] + ".log"
                installers.install_msi(kept, log_path=log_path)
            elif kind == AGENT_ARTIFACT_KIND_PKG:
                installers.install_pkg(kept)
            elif kind == AGENT_ARTIFACT_KIND_INNO:
                installers.install_inno(
                    kept,
                    log_path=os.path.splitext(kept)[0] + ".log",
                    arguments=self.installer_arguments(recipe, artifact),
                )
        elif kind in AGENT_ARTIFACT_PROGRAM_KINDS:
            place_binary(path, self.binary_path(recipe, artifact))
            return
        else:
            name = str(artifact.get("name", "") or "")
            raise ModuleApplyError(
                "install_failed", {"detail": f"artifact {name!r} of kind {kind!r}"}
            )
        self._platform.open_to_accounts(module_dir)

    def after_install(self) -> None:
        """Finish the module's files once another version's are in place, as the install does after each artifact.

        Nothing by default.

        Raises:
            OSError: When a file cannot be changed.
        """

    def installer_arguments(self, recipe: dict, artifact: dict) -> tuple:
        """The module's own arguments to an ``inno`` artifact's installer.

        Args:
            recipe: The module's recipe.
            artifact: The artifact.

        Returns:
            The arguments after the common ones; none by default.
        """
        return ()

    def binary_path(self, recipe: dict, artifact: dict) -> str:
        """Where a ``binary`` or an ``appimage`` artifact is kept, as the module's page says.

        Args:
            recipe: The module's recipe.
            artifact: The artifact.

        Returns:
            The program's path.

        Raises:
            ModuleApplyError: ``install_failed`` for a module that keeps no
                program of its own.
        """
        raise ModuleApplyError(
            "install_failed", {"detail": f"{self.name} keeps no program"}
        )

    def uninstall(self, recipe: dict) -> None:
        """Take the module's software off this machine; its data stays.

        Args:
            recipe: The module's recipe.
        """

    def remove_component(self, recipe: dict, component: str) -> None:
        """Take one component's software off this machine; the module's other components and its data stay.

        Each artifact of the component goes as its kind says: an msi or a
        pkg or an Inno Setup installer is uninstalled through
        :meth:`uninstall_package`, and its directory under the module's own
        is removed; a program or an AppImage is removed from
        :meth:`binary_path`.

        Args:
            recipe: The module's recipe, every component's artifacts in it.
            component: The component's id.

        Raises:
            OSError: When a file cannot be removed.
            InstallError: When the system's installer refuses to remove a
                package.
        """
        join = joiner(self._platform.os_name)
        for artifact in all_artifacts(recipe):
            if artifact.get("component") != component:
                continue
            kind = str(artifact.get("kind", "") or "")
            if kind in (
                AGENT_ARTIFACT_KIND_MSI,
                AGENT_ARTIFACT_KIND_PKG,
                AGENT_ARTIFACT_KIND_INNO,
            ):
                self.uninstall_package(recipe, dict(artifact))
            if kind in AGENT_ARTIFACT_PROGRAM_KINDS:
                remove_path(self.binary_path(recipe, dict(artifact)))
                continue
            directory = str(artifact.get("directory", "") or "")
            if is_plain_name(directory):
                remove_path(join(self.module_dir, directory))

    def uninstall_package(self, recipe: dict, artifact: dict) -> None:
        """Take off the package an ``msi``, a ``pkg`` or an ``inno`` artifact
        installed, before another version's is installed; its data stays.

        Args:
            recipe: The module's recipe.
            artifact: The artifact of the version being replaced.
        """

    def validate(self, config: dict) -> None:
        """Check a configuration before the hub stores it.

        Args:
            config: The module's desired configuration.

        Raises:
            ModuleApplyError: Naming the first problem found.
        """

    def apply(self, config: dict) -> None:
        """Make a configuration true on this machine.

        Args:
            config: The module's desired configuration.

        Raises:
            ModuleApplyError: When the configuration is refused or the
                machine will not take it.
        """

    def start(self) -> None:
        """Bring the module's service up once its configuration applied, under ``running``.

        A module whose apply already starts what it runs leaves this as it is.
        """

    def stop(self) -> None:
        """Take the module's service down, leaving its data in place."""

    def required_module_stopped(self) -> None:
        """Take down what this module serves beside a module it requires, at that module's stop."""

    def remove_configuration(self) -> None:
        """Delete what the hub's applies wrote, leaving the module's data.

        Run on uninstall, only for a module the hub configured.
        """

    def is_install_owed(self, recipe: dict) -> bool:
        """Whether the install's steps are to run although the presence check passes.

        Args:
            recipe: The module's recipe.

        Returns:
            False by default: the presence check alone decides.
        """
        return False

    def is_software_kept(self) -> bool:
        """Whether an uninstall leaves the software on the machine on purpose.

        Read before the uninstall runs. Such a module keeps the uninstalled
        mark, and reads absent while it stands.

        Returns:
            False by default.
        """
        return False

    def remove_data(self) -> None:
        """Delete the module's own data: what an uninstall otherwise leaves.

        Run on uninstall only when the recipe's ``is_data_kept`` is false.
        A runner with nothing to delete, or whose data is never the hub's to
        delete, leaves this as it is.
        """

    def is_installing(self) -> bool:
        """Whether an install the module's apply started still runs.

        Returns:
            False for a module whose apply installs nothing of its own.
        """
        return False

    def notice(self) -> dict:
        """What a present module wants its row to say beside its state.

        Returns:
            ``{"code", "params"}`` while the last apply left something out
            that the person should know of; empty otherwise. A failure's
            code takes its place.
        """
        return {}

    def install_wait(self) -> dict:
        """What holds up the install :meth:`is_installing` reports.

        Returns:
            ``{"code", "params"}`` naming it, the code ``reboot_required``
            while a restart is owed; empty for a module whose install
            waits on nothing it names.
        """
        return {}

    def is_active(self) -> bool:
        """Whether the unit this module runs as is active.

        Returns:
            False for a module that runs as no unit.
        """
        return False

    def is_without_instances(self) -> bool:
        """Whether the module runs one instance per account and has none.

        Returns:
            False for a module that runs no instances.
        """
        return False

    def forwarder_ports(self) -> tuple:
        """The ports the agent's forwarders of this module listen on, on ``127.0.0.1``.

        Returns:
            An empty tuple for a module with no forwarder.
        """
        return ()

    def journal_units(self) -> list:
        """The units whose journal is this module's output.

        Returns:
            The unit names; empty for a module that runs as no unit.
        """
        return []

    def journal_text(self, lines: int) -> list:
        """The module's log, oldest line first.

        Args:
            lines: How many lines to return at most.

        Returns:
            The lines; by default the tail of the units' journal.
        """
        return units_journal(self.journal_units(), lines)

    def command(self, verb: str, args: dict, on_line=None) -> dict:
        """Run one of this module's verbs.

        Every module answers ``validate`` and ``journal``; the rest are the
        module's own.

        Args:
            verb: The verb on the wire, without the module's name.
            args: What the verb takes; ``{"lines"}`` for the journal.
            on_line: Called with each output line as it is produced; the
                journal's lines, each masked, go to it alone.

        Returns:
            ``{"exit_code", "code", "params", "output"}``; ``verb_unknown``
            for a verb this module does not have.
        """
        if verb == AGENT_MODULE_VERB_VALIDATE:
            return self._validate_command(args)
        if verb == AGENT_MODULE_VERB_JOURNAL:
            return self._journal_command(args, on_line)
        return command_outcome(1, "verb_unknown", {"module": self.name, "verb": verb})

    def _journal_command(self, args: dict, on_line) -> dict:
        """The tail of the module's log, each line masked and handed to ``on_line``."""
        try:
            lines = int(args.get("lines", AGENT_MODULE_JOURNAL_LINES))
        except (TypeError, ValueError):
            lines = AGENT_MODULE_JOURNAL_LINES
        lines = max(1, min(lines, AGENT_MODULE_JOURNAL_LINES))
        if on_line is not None:
            for line in self.journal_text(lines)[-lines:]:
                on_line(mask_secrets(line))
        return command_outcome(0)

    def _agent_log_lines(self, lines: int) -> list:
        """The agent's own log lines that name this module, empty in a journal.

        The file the last rotation left is read before the current one, so
        a rotation does not empty the box. The lines every module's task
        writes about itself are left out.
        """
        path = self._platform.agent_log_path()
        if not path:
            return []
        rotated = path + AGENT_LOG_ROTATED_SUFFIX
        tail = functools.partial(
            file_tail,
            lines=lines,
            needle=self.name,
            skipped=AGENT_TASK_LINE_PATTERN,
        )
        held = []
        if os.path.isfile(rotated):
            held = self._read_source(rotated, functools.partial(tail, rotated))
        held += self._read_source(path, functools.partial(tail, path))
        return held[-lines:]

    def _with_agent_lines(self, own: list, lines: int) -> list:
        """The module's own lines, then the agent's lines that name it.

        Args:
            own: The module's own sources' lines, oldest first.
            lines: How many lines to return at most.

        Returns:
            At most ``lines``: the agent's lines take at most half when the
            module has lines of its own, and the module's newest fill the rest.
        """
        agent = self._agent_log_lines(max(1, lines // 2) if own else lines)
        kept = max(0, lines - len(agent))
        return (own[-kept:] if kept else []) + agent

    def _read_source(self, source: str, read) -> list:
        """One source of the module's log, read; a failure is warned of once.

        Args:
            source: What the source is, as the warning names it.
            read: Returns the source's lines; raises when it cannot.

        Returns:
            The lines; empty when the source could not be read, after one
            line in the agent's own log naming the module and the source.
        """
        try:
            held = list(read())
        except (OSError, subprocess.SubprocessError, ModuleApplyError) as error:
            if source not in self._unread_sources:
                self._unread_sources.add(source)
                self._log(f"{self.name}: cannot read the log source {source}: {error}")
            return []
        self._unread_sources.discard(source)
        return held

    def _validate_command(self, args: dict) -> dict:
        """Check the configuration the verb carries, typed either way."""
        config = args.get("config")
        try:
            self.validate(dict(config) if isinstance(config, dict) else {})
        except ModuleApplyError as error:
            return self._validate_refused(error.code, error.params)
        except PlatformUnsupportedError:
            return self._validate_refused("unsupported_platform", {})
        except Exception as error:  # noqa: BLE001 - reported, never raised
            return self._validate_refused(
                "validate_failed", {"detail": str(error)[:200]}
            )
        return command_outcome(0)

    def _validate_refused(self, code: str, params: "dict | None") -> dict:
        """Log one refused configuration and answer with its code."""
        named = " ".join(f"{key}={value}" for key, value in (params or {}).items())
        self._log(f"{self.name} validate refused: {code} {named}".rstrip())
        return command_outcome(1, code, params)
