"""Ollama as a module: the program, its service, a person's conflicting copy, details.

The program is the publisher's release archive, which comes down a package
stream: on Linux a ``tar_zst`` unpacked through the system's ``zstd``, on
Windows a zip and on macOS a tarball, each unpacked under ``ollama/`` in the
module's directory. The system's applier runs it as a service of its own on
loopback, at the first free port from 11434 up, which the module keeps: a
systemd unit of the account ``neutrino_ollama`` on Linux, a LaunchDaemon of
the hidden account of that name on macOS, a scheduled task of SYSTEM's on Windows, each with the variables of the
hub's settings. A person's own Ollama, the publisher's install script or a
package on Linux and the publisher's app on Windows and macOS, is a
conflict: the row names it, and the person's press removes it the way it
came, its models moved into the module's models folder first. While the
module's own server answers, the report carries its port and its chat models
as the module's ``engine`` (agent/module_template.md, "An engine of the AI
gateway"). A person's copy has none.

Not pure: drives Ollama through its applier.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import dataclasses
import functools
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

from neutrino_agent.constants import (
    AGENT_ARTIFACT_KIND_TAR_ZST,
    AGENT_STEP_ACCOUNT,
    AGENT_STEP_CONFIGURE,
    AGENT_STEP_UNINSTALL,
    AGENT_WANT_STOPPED,
)
from neutrino_agent.exceptions import ModuleApplyError, PlatformUnsupportedError
from neutrino_agent.modules.ollama.config import OllamaConfig
from neutrino_agent.modules.ollama.constants import (
    OLLAMA_BASE_PORT,
    OLLAMA_HOST,
    OLLAMA_MANIFESTS_DIR_NAME,
    OLLAMA_MODELS_DIR_NAME,
    OLLAMA_NAME,
    OLLAMA_PROBE_TIMEOUT_S,
    OLLAMA_RECORD_FIELDS,
    OLLAMA_RECORD_NAME,
    OLLAMA_START_POLL_S,
    OLLAMA_START_WAIT_S,
    OLLAMA_TITLE,
    OLLAMA_VERSION_MARKERS,
    OLLAMA_VERSION_PATH,
    OLLAMA_VERSION_TIMEOUT_S,
    OLLAMA_VERSION_TTL_S,
)
from neutrino_agent.modules.ollama.darwin_applier import OllamaDarwinApplier
from neutrino_agent.modules.ollama.linux_applier import OllamaLinuxApplier
from neutrino_agent.modules.ollama.model_list import OllamaModelList
from neutrino_agent.modules.ollama.windows_applier import OllamaWindowsApplier
from neutrino_agent.modules.shared.base import ModuleRunner, ModuleStep
from neutrino_agent.modules.shared.conflict import conflict
from neutrino_agent.modules.shared.data_paths import ServiceAccountData
from neutrino_agent.modules.shared.log_tail import file_tail
from neutrino_agent.modules.shared.loopback_port import (
    is_listening as loopback_is_listening,
)
from neutrino_agent.modules.shared.loopback_port import is_port_free, pick_port
from neutrino_agent.modules.shared.package import (
    joiner,
    program_stamp,
    unpack_artifact,
)
from neutrino_agent.modules.shared.record_store import InstanceRecordStore
from neutrino_agent.modules.shared.step_locks import SYSTEM_ACCOUNTS_LOCKS
from neutrino_agent.modules.shared.subprocess_run import (
    command_detail,
    units_journal,
)
from neutrino_agent.modules.shared.subprocess_run import run as run_command
from neutrino_agent.modules.shared.windows_acl import leave_to_system

# Runs the program's ``--version``; tests stand a fake in its place.
run_program = subprocess.run


def server_version(port: int, timeout_s: float = OLLAMA_PROBE_TIMEOUT_S):
    """The version the server on loopback answers, None when nothing answers.

    Args:
        port: The port on ``127.0.0.1``.
        timeout_s: How long the read waits.

    Returns:
        The version ``/api/version`` names, empty when it names none; None
        when nothing answers as Ollama does.
    """
    url = f"http://{OLLAMA_HOST}:{port}{OLLAMA_VERSION_PATH}"
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as answer:
            document = json.loads(answer.read(4096).decode("utf-8"))
    except (OSError, ValueError, urllib.error.URLError):
        return None
    if not isinstance(document, dict):
        return None
    return str(document.get("version", "") or "")


def version_in(output: str) -> str:
    """The version ``ollama --version`` prints. Pure.

    Args:
        output: What it printed.

    Returns:
        The version after ``ollama version is`` or ``client version is``;
        empty when it names none.
    """
    for line in output.splitlines():
        for marker in OLLAMA_VERSION_MARKERS:
            at = line.lower().find(marker)
            if at >= 0:
                return line[at + len(marker) :].strip()
    return ""


def ollama_applier_for(platform, log=print):
    """The applier that runs Ollama on this system.

    Args:
        platform: The machine's platform.
        log: Callable used for progress messages, where the applier logs.

    Returns:
        The Linux, macOS or Windows applier.

    Raises:
        PlatformUnsupportedError: On a system with none.
    """
    state_dir = platform.agent_var_dir()
    if platform.os_name == "linux":
        return OllamaLinuxApplier(state_dir=state_dir, platform=platform)
    if platform.os_name == "darwin":
        return OllamaDarwinApplier(state_dir=state_dir, platform=platform, log=log)
    if platform.os_name == "windows":
        return OllamaWindowsApplier(state_dir=state_dir, platform=platform)
    raise PlatformUnsupportedError("no Ollama here")


class OllamaModuleRunner(ServiceAccountData, ModuleRunner):
    """Installs Ollama from the hub's bytes and runs it, and finds and removes a person's copy."""

    runner = OLLAMA_NAME
    name = OLLAMA_NAME
    data_parts = (("models", (OLLAMA_MODELS_DIR_NAME,)),)

    def __init__(
        self,
        *,
        platform,
        log=print,
        publish=None,
        applier=None,
        read_version=server_version,
        is_listening=loopback_is_listening,
        is_free=is_port_free,
        models=None,
        clock=time.monotonic,
        sleep=time.sleep,
    ):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
            publish: Called with ``(name, status)`` for transient states.
            applier: The system's applier; None picks the platform's own.
            read_version: Called with a port; the version the server on it
                answers, None when nothing answers.
            is_listening: Called with a port; whether something accepts a
                connection on it now.
            is_free: Answers whether a loopback port can be bound now.
            models: The server's model list, as :class:`OllamaModelList`;
                None makes it.
            clock: The monotonic clock the wait for the server and the
                version's age are read on.
            sleep: Waits between two looks at the server.

        Raises:
            PlatformUnsupportedError: On a system with no applier.
        """
        super().__init__(platform=platform, log=log, publish=publish)
        self._applier = (
            applier if applier is not None else ollama_applier_for(platform, log)
        )
        self._read_version = read_version
        self._is_listening = is_listening
        self._is_free = is_free
        self._records = InstanceRecordStore(
            directory=self.module_dir,
            fields=OLLAMA_RECORD_FIELDS,
            seal=(
                functools.partial(leave_to_system, run_command)
                if platform.os_name == "windows"
                else None
            ),
        )
        self._models = (
            models
            if models is not None
            else OllamaModelList(
                manifests_dir=joiner(platform.os_name)(
                    self._applier.data_dir,
                    OLLAMA_MODELS_DIR_NAME,
                    OLLAMA_MANIFESTS_DIR_NAME,
                ),
                log=log,
            )
        )
        # The settings the state named last, None before a state.
        self._config = None
        # Whether the module's service ran at the last look, which a report
        # takes right before the details.
        self._is_service_active = False
        self._clock = clock
        self._sleep = sleep
        # The program file the version was read from, and that version.
        self._program = None
        self._version = ""
        # The version the server last answered, None for no answer, and
        # when it was asked; asked again once it is old or the port was
        # silent since.
        self._answered = None
        self._answered_at = None

    def take_config(self, config: dict) -> None:
        """Take the settings the state names, whose context length the model list carries.

        Args:
            config: ``{keep_alive, context_length, gpus}``.
        """
        self._config = OllamaConfig.from_dict(config)

    def verify(self, recipe: dict) -> bool:
        """Whether the module's own Ollama is on the machine.

        Only a module the state does not name is judged by it.

        Args:
            recipe: The module's recipe, empty here.

        Returns:
            True when the module's program is there.
        """
        return os.path.isfile(self._applier.program_path)

    def verify_environment(self) -> dict:
        """``OLLAMA_MODELS``, the module's models folder, beside the agent's own variables.

        Returns:
            The variable by name. Ollama's ``--version`` stops at a missing
            ``HOME`` unless it names the folder, and a LaunchDaemon has no
            ``HOME``.
        """
        join = joiner(self._platform.os_name)
        return {"OLLAMA_MODELS": join(self._applier.data_dir, OLLAMA_MODELS_DIR_NAME)}

    def install_artifact(self, recipe: dict, artifact: dict, path: str) -> None:
        """Put the release archive in place under ``ollama/``.

        The Linux ``tar_zst`` is read through the system's ``zstd``; a zip
        and a tarball unpack as every archive does.

        Args:
            recipe: The module's recipe.
            artifact: The archive artifact.
            path: The file on local disk.

        Raises:
            ModuleApplyError: ``install_failed {detail}`` for an archive that
                cannot be unpacked.
            OSError: When the module's directory cannot be written.
            subprocess.CalledProcessError: When SELinux's label cannot be
                set on the unpack.
        """
        if str(artifact.get("kind", "") or "") != AGENT_ARTIFACT_KIND_TAR_ZST:
            super().install_artifact(recipe, artifact, path)
            return
        placed = unpack_artifact(
            artifact,
            path,
            module_dir=self.module_dir,
            join=joiner(self._platform.os_name),
        )
        self._platform.label_programs(placed)
        self._platform.open_to_accounts(self.module_dir)

    def uninstall(self, recipe: dict) -> None:
        """Take the service and the program off.

        Args:
            recipe: The module's recipe.
        """
        note = self._applier.uninstall()
        if note:
            self._log(f"ollama: {note}")

    def conflict(self) -> dict:
        """A person's own Ollama on this machine.

        Returns:
            ``{name, version, source}``: ``package`` or ``script`` on Linux,
            ``app`` on Windows and macOS, the version the package database,
            the app's files or the person's server on the port names; empty
            when the machine has none.
        """
        copy = self._applier.person_copy()
        if not copy:
            return {}
        version = str(copy.get("version", "") or "")
        if (
            not version
            and not os.path.isfile(self._applier.program_path)
            and self._is_listening(self._port())
        ):
            version = self._server_version(self._port()) or ""
        return conflict(OLLAMA_TITLE, version, self._applier.copy_source(copy))

    def remove_conflict(self) -> None:
        """Remove a person's own Ollama the way it came, its models moved into the module's first.

        Raises:
            ModuleApplyError: ``conflict_remove_failed {detail}`` when the
                copy cannot be removed, or stands afterwards.
        """
        copy = self._applier.person_copy()
        if not copy:
            return
        try:
            self._applier.remove_person_copy(copy, log=self._log)
        except Exception as error:  # noqa: BLE001 - reported as the step's code
            raise ModuleApplyError(
                "conflict_remove_failed", {"detail": command_detail(error)[:500]}
            )
        if self._applier.person_copy():
            raise ModuleApplyError(
                "conflict_remove_failed", {"detail": "the copy is still there"}
            )
        self._answered_at = None

    def validate(self, config: dict) -> None:
        """Check the settings against their choices.

        Args:
            config: The desired configuration, ``{keep_alive, context_length, gpus}``.

        Raises:
            ModuleApplyError: ``config_invalid {field}``.
        """
        OllamaConfig.from_dict(config).validate()

    def apply(self, config: dict) -> None:
        """Write the service with the settings and run the server, at most 60 seconds until it answers.

        Args:
            config: The desired configuration, ``{keep_alive, context_length, gpus}``.

        Raises:
            ModuleApplyError: ``apply_failed {detail}`` when the service
                cannot be written or the server does not answer in time.
        """
        self._apply(config, is_started=True)

    def apply_stopped(self, config: dict) -> None:
        """Write the service under ``stopped``, neither enabled nor started.

        Args:
            config: The desired configuration, ``{keep_alive, context_length, gpus}``.

        Raises:
            ModuleApplyError: As :meth:`apply` does.
        """
        self._apply(config, is_started=False)

    def stop(self) -> None:
        """Take the server down and keep it from starting at boot, the models in place."""
        self._applier.stop()

    def step_locks(self, step: str) -> tuple:
        """``system_accounts`` for ``account`` and ``uninstall``.

        Args:
            step: The step's name.

        Returns:
            The step locks the module adds to the step.
        """
        if step in (AGENT_STEP_ACCOUNT, AGENT_STEP_UNINSTALL):
            return SYSTEM_ACCOUNTS_LOCKS
        return ()

    def configure_steps(self, config: dict, want: str, steps: list) -> list:
        """The server's ``account {account}`` before the core's steps, where it runs as an account of its own.

        Under ``stopped`` the ``configure`` writes the service and starts
        nothing.

        Args:
            config: The configuration the task's entry carries.
            want: ``running`` or ``stopped``.
            steps: ``configure``, then ``start`` or ``stop``, as the core
                plans them.

        Returns:
            The steps.
        """
        if want == AGENT_WANT_STOPPED:
            steps = [
                (
                    dataclasses.replace(
                        step,
                        run=functools.partial(self._run_apply_stopped, dict(config)),
                    )
                    if step.name == AGENT_STEP_CONFIGURE
                    else step
                )
                for step in steps
            ]
        account = self._applier.account
        if not account:
            return steps
        return [
            ModuleStep(
                name=AGENT_STEP_ACCOUNT,
                params={"account": account},
                run=self._run_account,
            ),
            *steps,
        ]

    def is_active(self) -> bool:
        """Whether the module's service runs."""
        self._is_service_active = bool(self._applier.is_active())
        return self._is_service_active

    def journal_units(self) -> list:
        """The module's unit on Linux; none elsewhere."""
        return self._applier.journal_units()

    def journal_text(self, lines: int) -> list:
        """The unit's journal on Linux; elsewhere the end of the server's output, then the agent's lines that name the module.

        Args:
            lines: How many lines to return at most.

        Returns:
            The lines, oldest first.
        """
        path = self._applier.output_path()
        if not path:
            return super().journal_text(lines)
        own = self._read_source(path, functools.partial(file_tail, path, lines))
        return self._with_agent_lines(own, lines)

    def details(self, recipe: dict) -> dict:
        """The version, and the engine the module is to the AI gateway while its server answers.

        Args:
            recipe: The module's recipe.

        Returns:
            ``{"version", "engine"}``, ``engine`` ``{port, models}`` while
            the module's own service runs, its port answers and its models
            were read, and left out otherwise.
        """
        port = self._port()
        is_serving = self._is_service_active and bool(self._is_listening(port))
        version = (self._server_version(port) or "") if is_serving else ""
        found = {"version": version or self._program_version()}
        models = None
        if is_serving and self._config is not None:
            models = self._models.models(port, self._config.context_length)
        if models is not None:
            found["engine"] = {"port": port, "models": models}
        return found

    def _port(self) -> int:
        """The port the module keeps; the base one before its first pick."""
        kept = self._records.kept_ports().get(OLLAMA_RECORD_NAME, 0)
        return kept or OLLAMA_BASE_PORT

    def _take_port(self) -> int:
        """The port the server runs on, kept in the record: the kept one while it is the server's or free, else the first free one from the base up.

        Raises:
            OSError: When no port is free, or the record cannot be written.
        """
        port = self._port()
        if not self._applier.is_active() and not self._is_free(port):
            port = pick_port(OLLAMA_BASE_PORT, is_free=self._is_free)
            self._log(f"ollama: takes port {port}")
        self._records.write({"account": OLLAMA_RECORD_NAME, "port": port})
        return port

    def _server_version(self, port: int):
        """The version the server answers, asked at most every 10 minutes while the port stays open.

        Args:
            port: The server's port.

        Returns:
            The version, empty when it names none; None when nothing
            answers as Ollama does.
        """
        now = self._clock()
        if (
            self._answered_at is None
            or self._answered is None
            or now - self._answered_at >= OLLAMA_VERSION_TTL_S
        ):
            self._answered = self._read_version(port)
            self._answered_at = now
        return self._answered

    def _apply(self, config: dict, *, is_started: bool) -> None:
        """Write the service with the settings; with ``is_started`` run it and wait until it answers."""
        environment = OllamaConfig.from_dict(config).environment(self._platform.os_name)
        try:
            port = self._take_port()
            note = self._applier.apply(
                port=port, environment=environment, is_started=is_started
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ModuleApplyError(
                "apply_failed", {"detail": command_detail(error)[:500]}
            )
        if is_started:
            self._wait_for_server(port)
        self._log(f"ollama: {note}")

    def _run_apply_stopped(self, config: dict, context) -> None:
        """The ``configure`` step under ``stopped``."""
        self.apply_stopped(config)

    def _run_account(self, context) -> None:
        """The ``account`` step: the server's account made when it is missing, and its data directory."""
        if self._applier.ensure_account(log=self._log):
            self._log(f"ollama: gave its data to {self._applier.account}")

    def _wait_for_server(self, port: int) -> None:
        """Wait until the server answers on its port.

        Raises:
            ModuleApplyError: ``apply_failed {detail}`` naming the port and
                the server's last line when the wait runs out.
        """
        deadline = self._clock() + OLLAMA_START_WAIT_S
        self._answered_at = None
        while self._read_version(port) is None:
            if self._clock() >= deadline:
                detail = f"ollama did not answer on {OLLAMA_HOST}:{port}"
                said = self._last_words()
                if said:
                    detail += f": {said}"
                raise ModuleApplyError("apply_failed", {"detail": detail[:500]})
            self._sleep(OLLAMA_START_POLL_S)

    def _last_words(self) -> str:
        """The last line of the server's output: the unit's journal on Linux, the output file elsewhere."""
        path = self._applier.output_path()
        try:
            lines = (
                file_tail(path, 1) if path else units_journal(self.journal_units(), 1)
            )
        except OSError:
            return ""
        return lines[-1].strip() if lines else ""

    def _program_version(self) -> str:
        """The module's program's version, read once per program file."""
        program = program_stamp(f'"{self._applier.program_path}"')
        if program is None:
            return ""
        if program == self._program:
            return self._version
        try:
            result = run_program(
                [self._applier.program_path, "--version"],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=OLLAMA_VERSION_TIMEOUT_S,
                env={**os.environ, **self.verify_environment()},
            )
        except (OSError, subprocess.SubprocessError):
            return ""
        version = version_in(f"{result.stdout}\n{result.stderr}")
        if version:
            self._program = program
            self._version = version
        return version
