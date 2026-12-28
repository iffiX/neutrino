"""The git server as a module: binary, configuration, verbs, details.

The binary is a hub-cached release that comes down a package stream. On
Linux git comes from the distribution; on Windows it is the module's own
MinGit, an archive beside the binary; on macOS it is the machine's, and an
install with none first installs Apple's Command Line Tools in a step of
its own, ``command_line_tools``. A Gitea on macOS or Windows with no git
owes its install, and an install or an apply with none refuses
``gitea_git_missing``. What makes the binary this hub's git server, the
rendered ``app.ini`` and the first administrator, is applied here through
the system's applier: a systemd unit on Linux, a LaunchDaemon of a hidden
account on macOS, a LocalSystem service on Windows. Gitea's own SSH server
listens on loopback at a port the agent takes from 2222 up at the first
apply and keeps in the module's root-only record. Only the hub's own
instance is served: one somebody installed by hand reports as running on
its port and nothing more.

Not pure: drives Gitea through its applier.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import dataclasses
import functools
import os
import subprocess
import time

from neutrino_agent.constants import (
    AGENT_ARTIFACT_KIND_BINARY,
    AGENT_MODULE_STATE_INSTALL_FAILED,
    AGENT_STEP_ACCOUNT,
    AGENT_STEP_ARTIFACT,
    AGENT_STEP_CONFIGURE,
    AGENT_STEP_UNINSTALL,
    AGENT_WANT_STOPPED,
)
from neutrino_agent.exceptions import ModuleApplyError, PlatformUnsupportedError
from neutrino_agent.modules.shared.base import (
    ModuleRunner,
    ModuleStep,
    command_outcome,
)
from neutrino_agent.modules.gitea.applier import (
    GiteaAdminManager,
    GiteaConfigApplier,
    GiteaInstaller,
    git_files,
    read_listen_port,
    read_root_url,
    read_secrets,
)
from neutrino_agent.modules.gitea.config import ADMIN_NAME_PATTERN, GiteaConfig
from neutrino_agent.modules.gitea.constants import (
    GITEA_BINARY_PATH,
    GITEA_CODE_GIT_MISSING,
    GITEA_COMMAND_ADMIN,
    GITEA_COMMAND_PASSWORD,
    GITEA_DIR,
    GITEA_FAILURE_LEVELS,
    GITEA_FAILURE_LINES,
    GITEA_LOG_PARTS,
    GITEA_RECORD_FIELDS,
    GITEA_RECORD_NAME,
    GITEA_SSH_BASE_PORT,
    GITEA_START_POLL_S,
    GITEA_START_WAIT_S,
    GITEA_STEP_COMMAND_LINE_TOOLS,
    GITEA_SURVEY_TTL_S,
    GITEA_UNIT,
    GITEA_USER,
)
from neutrino_agent.modules.gitea.darwin_applier import GiteaDarwinApplier
from neutrino_agent.modules.gitea.renderer import GiteaConfigRenderer, GiteaLayout
from neutrino_agent.modules.gitea.windows_applier import GiteaWindowsApplier
from neutrino_agent.modules.shared.log_tail import account_file_tail, file_tail
from neutrino_agent.modules.shared.loopback_port import (
    is_listening as loopback_is_listening,
)
from neutrino_agent.modules.shared.loopback_port import is_port_free, pick_port
from neutrino_agent.modules.shared.package import program_stamp
from neutrino_agent.modules.shared.record_store import InstanceRecordStore
from neutrino_agent.modules.shared.step_locks import (
    PACKAGE_MANAGER_LOCKS,
    SYSTEM_ACCOUNTS_LOCKS,
)
from neutrino_agent.modules.shared.subprocess_run import (
    command_detail,
    unit_state,
    units_journal,
)


class GiteaLinuxApplier:
    """The Linux server: the ``git`` account, the systemd unit, ``runuser``.

    Attributes:
        account: The system account the server runs as.
    """

    is_git_required = False
    has_git_step = False
    account = GITEA_USER

    def __init__(self, *, platform=None):
        """
        Args:
            platform: The machine's platform, which steps down to the git
                account.
        """
        self._platform = platform

    @property
    def binary_path(self) -> str:
        """Where the binary is installed."""
        return GITEA_BINARY_PATH

    def find_git(self) -> str:
        """Empty: the distribution's git is on ``PATH``."""
        return ""

    def layout(self, git_path: str) -> GiteaLayout:
        """The Linux layout, whatever git was found."""
        return GiteaLayout()

    def install(self, binary_path: str) -> None:
        """Install the binary and its unit."""
        GiteaInstaller(platform=self._platform).install(binary_path)

    def ensure_account(self, *, log=None) -> bool:
        """Make the ``git`` account when it is missing, and its directories.

        Args:
            log: Called with a line for each entry the handover leaves
                outside the work root; None for nobody listening.

        Returns:
            Whether the work root changed hands.
        """
        return GiteaInstaller(platform=self._platform).ensure_account(log=log)

    def uninstall(self) -> None:
        """Take the unit, the binary and ``app.ini`` off; keep the data."""
        GiteaInstaller(platform=self._platform).uninstall()

    def apply(self, rendered: str, *, git_path: str, is_started: bool = True) -> str:
        """Install ``app.ini`` and run the unit on it; with ``is_started`` false, write it alone."""
        return GiteaConfigApplier(platform=self._platform).apply(
            rendered, is_started=is_started
        )

    def stop(self) -> None:
        """Stop the unit and disable it."""
        GiteaConfigApplier(platform=self._platform).stop()

    def is_active(self) -> bool:
        """Whether the unit is active."""
        return unit_state(GITEA_UNIT) == "active"

    def survey(self, *, version: str = ""):
        """The binary, its version and the administrators.

        Args:
            version: The version the program file reads as; empty runs
                ``gitea --version``.

        Returns:
            What the machine has.
        """
        return GiteaAdminManager().survey(version=version)

    def create_admin(self, **fields) -> None:
        """Create an administrator through the CLI."""
        GiteaAdminManager().create_admin(**fields)

    def change_password(self, **fields) -> None:
        """Reset an administrator's password through the CLI."""
        GiteaAdminManager().change_password(**fields)

    def read_listen_port(self) -> int:
        """The port ``/etc/gitea/app.ini`` names."""
        return read_listen_port()

    def read_root_url(self) -> str:
        """The root URL ``/etc/gitea/app.ini`` names."""
        return read_root_url()

    def read_secrets(self) -> dict:
        """The machine secrets ``/etc/gitea/app.ini`` holds, by name."""
        return read_secrets()

    def journal_units(self) -> list:
        """The unit, whose journal is the server's log."""
        return [GITEA_UNIT]

    def log_path(self) -> str:
        """Empty: the journal holds the log."""
        return ""

    def output_path(self) -> str:
        """Empty: the journal holds the server's output."""
        return ""

    def server_log_path(self) -> str:
        """The log file the server writes itself."""
        return os.path.join(GITEA_DIR, *GITEA_LOG_PARTS)

    def server_log_tail(self, lines: int) -> list:
        """The last lines of the server's own log, read as the ``git`` account.

        Raises:
            OSError: When the log exists and cannot be read.
            ModuleApplyError: When it cannot be read as the account.
        """
        return account_file_tail(
            git_files(self._platform), self.server_log_path(), lines
        )


def gitea_applier_for(platform):
    """The applier that runs the git server on this system.

    Args:
        platform: The machine's platform.

    Returns:
        The Linux, macOS or Windows applier.

    Raises:
        PlatformUnsupportedError: On a system with none.
    """
    if platform.os_name == "linux":
        return GiteaLinuxApplier(platform=platform)
    if platform.os_name == "darwin":
        return GiteaDarwinApplier(state_dir=platform.agent_var_dir(), platform=platform)
    if platform.os_name == "windows":
        return GiteaWindowsApplier(state_dir=platform.agent_var_dir())
    raise PlatformUnsupportedError("no git server here")


class GiteaModuleRunner(ModuleRunner):
    """Installs Gitea from the hub's bytes and keeps it serving what the hub says."""

    runner = "gitea"
    name = "gitea"
    data_parts = (("repositories", ("data", "gitea_repositories")),)

    def __init__(
        self,
        *,
        platform,
        log=print,
        publish=None,
        applier=None,
        record_dir: str = "",
        is_port_free=is_port_free,
        is_listening=None,
        clock=time.monotonic,
        sleep=time.sleep,
    ):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
            publish: Called with ``(name, status)`` for transient states.
            applier: The system's applier; None picks the platform's own.
            record_dir: Where the module's record lives; empty is
                ``gitea`` under ``platform.agent_var_dir()``.
            is_port_free: Answers whether a loopback port can be bound now.
            is_listening: Answers whether a loopback port accepts a
                connection now; None connects to it.
            clock: The monotonic clock the wait for the server ages on.
            sleep: Waits between two looks at the server's port.

        Raises:
            PlatformUnsupportedError: On a system with no applier.
        """
        super().__init__(platform=platform, log=log, publish=publish)
        self._applier = applier if applier is not None else gitea_applier_for(platform)
        self._records = InstanceRecordStore(
            directory=record_dir
            or os.path.join(platform.agent_var_dir(), GITEA_RECORD_NAME),
            fields=GITEA_RECORD_FIELDS,
        )
        self._is_port_free = is_port_free
        self._is_listening = (
            is_listening if is_listening is not None else loopback_is_listening
        )
        self._clock = clock
        self._sleep = sleep
        self._config: "GiteaConfig | None" = None
        self._survey = None
        self._surveyed_at = 0.0
        # The program file the version was read from, and that version.
        self._program = None
        self._version = ""

    def verify(self, recipe: dict) -> bool:
        """Whether the binary is on the machine.

        Args:
            recipe: The module's recipe.

        Returns:
            True when the binary exists.
        """
        return os.path.isfile(self._applier.binary_path)

    def install_artifact(self, recipe: dict, artifact: dict, path: str) -> None:
        """Put one artifact the hub handed down in place: the release binary with its unit, MinGit as an archive.

        Args:
            recipe: The module's recipe.
            artifact: The ``binary`` artifact, or Windows' MinGit ``zip``.
            path: The file on local disk.

        Raises:
            ModuleApplyError: ``gitea_git_missing`` on macOS or Windows with
                no git; ``user_create_failed`` when macOS will not make the
                server's account; ``install_failed`` for an archive that
                cannot be unpacked.
            subprocess.CalledProcessError: If a setup step refuses.
            OSError: If a file cannot be written.
        """
        if str(artifact.get("kind", "") or "") != AGENT_ARTIFACT_KIND_BINARY:
            super().install_artifact(recipe, artifact, path)
            return
        self._git_path()
        self._applier.install(path)
        self._survey = None

    def is_install_owed(self, recipe: dict) -> bool:
        """Whether a Gitea on macOS or Windows has no git, which its install brings.

        Args:
            recipe: The module's recipe.

        Returns:
            True where the system needs a git of the module's and none is
            found.
        """
        return self._applier.is_git_required and not self._applier.find_git()

    def install_steps(self, recipe: dict, steps: list) -> list:
        """The install's steps, with ``command_line_tools`` before the first artifact on a Mac with no git.

        Args:
            recipe: The module's recipe.
            steps: The steps the method plans.

        Returns:
            The steps; on macOS with no git found the Command Line Tools
            step first, under ``package_manager``.
        """
        if not self._applier.has_git_step or self._applier.find_git():
            return steps
        step = ModuleStep(
            name=GITEA_STEP_COMMAND_LINE_TOOLS,
            run=self._run_git_step,
            locks=PACKAGE_MANAGER_LOCKS,
            failed_state=AGENT_MODULE_STATE_INSTALL_FAILED,
            error_code=GITEA_CODE_GIT_MISSING,
        )
        at = next(
            (
                index
                for index, held in enumerate(steps)
                if held.name == AGENT_STEP_ARTIFACT
            ),
            0,
        )
        return [*steps[:at], step, *steps[at:]]

    def binary_path(self, recipe: dict, artifact: dict) -> str:
        """Where the release binary is kept, which a version switch replaces.

        Args:
            recipe: The module's recipe.
            artifact: The ``binary`` artifact.

        Returns:
            The program's path on this system.
        """
        return self._applier.binary_path

    def uninstall(self, recipe: dict) -> None:
        """Take the service, the binary and the configuration off, and the
        account on macOS; keep the data. An account macOS will not delete
        stays, with a line in the log.

        Args:
            recipe: The module's recipe.
        """
        note = self._applier.uninstall()
        if note:
            self._log(f"gitea: {note}")

    def validate(self, config: dict) -> None:
        """Parse, check and render a configuration.

        Args:
            config: The desired configuration.

        Raises:
            ModuleApplyError: Naming the first problem found.
        """
        parsed = GiteaConfig.from_dict(config)
        parsed.validate()
        GiteaConfigRenderer(
            config=parsed,
            layout=self._applier.layout(""),
            ssh_listen_port=self._kept_ssh_port() or GITEA_SSH_BASE_PORT,
        ).render()

    def apply(self, config: dict) -> None:
        """Render ``app.ini`` and run the server on it.

        Args:
            config: The desired configuration.

        The server is waited for until it listens on its port, at most
        60 seconds.

        Args:
            config: The desired configuration.

        Raises:
            ModuleApplyError: When the configuration is refused, the
                machine has no git (``gitea_git_missing``), no port from
                2222 up is free for its SSH server, or the server will not
                come up; ``apply_failed {detail}`` with the server's last
                output line when it does not listen in time.
        """
        self._apply(config, is_started=True)

    def apply_stopped(self, config: dict) -> None:
        """Render ``app.ini`` under ``stopped``, the server neither enabled nor started.

        Args:
            config: The desired configuration.

        Raises:
            ModuleApplyError: As :meth:`apply` does.
        """
        self._apply(config, is_started=False)

    def _apply(self, config: dict, *, is_started: bool) -> None:
        """Render and write ``app.ini``. With ``is_started`` false the server is left as it is.

        Each machine secret the installed ``app.ini`` holds stays; the
        state's value goes where it holds none.
        """
        parsed = GiteaConfig.from_dict(config)
        parsed.validate()
        parsed = dataclasses.replace(
            parsed, secrets={**parsed.secrets, **self._applier.read_secrets()}
        )
        git_path = self._git_path()
        rendered = GiteaConfigRenderer(
            config=parsed,
            layout=self._applier.layout(git_path),
            ssh_listen_port=self._take_ssh_port(),
        ).render()
        try:
            note = self._applier.apply(
                rendered, git_path=git_path, is_started=is_started
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ModuleApplyError(
                "apply_failed", {"detail": command_detail(error)[:500]}
            )
        self._config = parsed
        if is_started:
            self._wait_for_server(parsed.listen_port)
        self._survey = None
        self._log(f"gitea: {note}")

    def stop(self) -> None:
        """Take the server down and keep it from starting at boot, leaving the repositories in place."""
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

        Under ``stopped`` the ``configure`` writes ``app.ini`` and starts nothing.

        Args:
            config: The configuration the task's entry carries.
            want: ``running`` or ``stopped``.
            steps: ``configure``, then ``start`` or ``stop``, as the core
                plans them.

        Returns:
            The steps; no ``account`` step on Windows, where the server runs
            as LocalSystem.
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
        """Whether the git server's unit, job or service runs."""
        return self._applier.is_active()

    def journal_units(self) -> list:
        """The git server's unit on Linux; none elsewhere."""
        return self._applier.journal_units()

    def journal_text(self, lines: int) -> list:
        """The unit's journal on Linux; elsewhere the end of the server's
        own log, then the agent's lines that name the module.

        Args:
            lines: How many lines to return at most.

        Returns:
            The lines, oldest first.
        """
        path = self._applier.log_path()
        if not path:
            return super().journal_text(lines)
        own = self._read_source(path, lambda: self._applier.server_log_tail(lines))
        return self._with_agent_lines(own, lines)

    def details(self, recipe: dict) -> dict:
        """Whether it runs, where it answers, and who administers it.

        Args:
            recipe: The module's recipe.

        Returns:
            ``{"is_running", "port", "ssh_listen_port", "url", "version",
            "admins"}``; the port is the held configuration's, else the
            installed ``app.ini``'s, the url likewise, and
            ``ssh_listen_port`` the one the agent took for Gitea's own SSH
            server, 0 before the first apply.
        """
        state = self._surveyed()
        config = self._config
        return {
            "is_running": self._applier.is_active(),
            "port": (
                config.listen_port
                if config is not None
                else self._applier.read_listen_port()
            ),
            "ssh_listen_port": self._kept_ssh_port(),
            "url": (
                config.derived_root_url
                if config is not None
                else self._applier.read_root_url()
            ),
            "version": state.version if state is not None else "",
            "admins": list(state.admin_usernames) if state is not None else [],
        }

    def command(self, verb: str, args: dict, on_line=None) -> dict:
        """Run one of the git server's verbs.

        Args:
            verb: ``admin``, ``password``, or ``validate``.
            args: ``{"username", "password", "email"}``.
            on_line: Called with each output line.

        Returns:
            ``{"exit_code", "code", "params", "output"}``.
        """
        username = str(args.get("username", ""))
        password = str(args.get("password", ""))
        if verb == GITEA_COMMAND_ADMIN:
            if not ADMIN_NAME_PATTERN.match(username):
                return command_outcome(1, "username_invalid", {"username": username})
            if self._applier.survey().has_admin:
                return command_outcome(1, "admin_exists")
            return self._run_admin(
                username,
                self._applier.create_admin,
                username=username,
                password=password,
                email=str(args.get("email", "")),
            )
        if verb == GITEA_COMMAND_PASSWORD:
            if username not in self._applier.survey().admin_usernames:
                return command_outcome(1, "admin_unknown", {"username": username})
            return self._run_admin(
                username,
                self._applier.change_password,
                username=username,
                password=password,
            )
        return super().command(verb, args, on_line)

    def _run_admin(self, subject: str, step, **fields) -> dict:
        try:
            step(**fields)
        except (OSError, subprocess.SubprocessError, KeyError) as error:
            return command_outcome(
                1, "command_failed", {"detail": command_detail(error)[:500]}
            )
        self._survey = None
        return command_outcome(0, output=f"{subject}\n")

    def _run_apply_stopped(self, config: dict, context) -> None:
        """The ``configure`` step under ``stopped``."""
        self.apply_stopped(config)

    def _run_git_step(self, context) -> None:
        """The ``command_line_tools`` step: the system's git installed, then looked for.

        Raises:
            ModuleApplyError: ``gitea_git_missing`` when no git is found
                after it.
        """
        self._applier.install_git(log=self._log)
        if not self._applier.find_git():
            raise ModuleApplyError(GITEA_CODE_GIT_MISSING)

    def _run_account(self, context) -> None:
        """The ``account`` step: the server's account made when it is missing, and its directories."""
        if self._applier.ensure_account(log=self._log):
            self._log(f"gitea: gave its data to {self._applier.account}")

    def _wait_for_server(self, port: int) -> None:
        """Wait until the server listens on its port on loopback.

        Raises:
            ModuleApplyError: ``apply_failed {detail}`` naming the port and
                the server's last words when the wait runs out.
        """
        deadline = self._clock() + GITEA_START_WAIT_S
        while not self._is_listening(port):
            if self._clock() >= deadline:
                detail = f"gitea did not listen on 127.0.0.1:{port}"
                said = self._last_words()
                if said:
                    detail += f": {said}"
                raise ModuleApplyError("apply_failed", {"detail": detail[:500]})
            self._sleep(GITEA_START_POLL_S)

    def _last_words(self) -> str:
        """The last error the server logged, else the last line of its output.

        The output is the unit's journal on Linux and the output file
        elsewhere.
        """
        try:
            logged = self._applier.server_log_tail(GITEA_FAILURE_LINES)
        except (OSError, ModuleApplyError):
            logged = []
        errors = [
            line
            for line in logged
            if any(level in line for level in GITEA_FAILURE_LEVELS)
        ]
        if errors:
            return errors[-1].strip()
        path = self._applier.output_path()
        try:
            lines = (
                file_tail(path, 1)
                if path
                else units_journal(self._applier.journal_units(), 1)
            )
        except OSError:
            return ""
        return lines[-1].strip() if lines else ""

    def _kept_ssh_port(self) -> int:
        """The port the record keeps for Gitea's own SSH server, 0 when none."""
        record = self._records.read(GITEA_RECORD_NAME)
        try:
            return int(record.get("ssh_listen_port") or 0)
        except (TypeError, ValueError):
            return 0

    def _take_ssh_port(self) -> int:
        """The port Gitea's own SSH server listens on: the kept one, else the first free from 2222.

        Raises:
            ModuleApplyError: ``apply_failed {detail}`` when no port is free
                or the record cannot be written.
        """
        kept = self._kept_ssh_port()
        if kept:
            return kept
        try:
            port = pick_port(GITEA_SSH_BASE_PORT, is_free=self._is_port_free)
            self._records.write({"account": GITEA_RECORD_NAME, "ssh_listen_port": port})
        except OSError as error:
            raise ModuleApplyError("apply_failed", {"detail": str(error)[:500]})
        self._log(f"gitea: its SSH server takes port {port}")
        return port

    def _git_path(self) -> str:
        """The git the server runs, where the module needs to find one.

        Returns:
            The git found; empty on Linux, whose git is on ``PATH``.

        Raises:
            ModuleApplyError: ``gitea_git_missing`` when the system needs
                one and has none.
        """
        if not self._applier.is_git_required:
            return ""
        git_path = self._applier.find_git()
        if not git_path:
            raise ModuleApplyError(GITEA_CODE_GIT_MISSING)
        return git_path

    def _surveyed(self):
        """The version, read once per program file, and the administrators.

        The administrators are read with the version, after an apply and a
        verb of the module's own, and at most every 10 minutes otherwise.

        Returns:
            The last survey while it stands, a fresh one past that, None
            when the read fails.
        """
        program = program_stamp(f'"{self._applier.binary_path}"')
        is_same_program = program == self._program
        now = time.monotonic()
        if (
            is_same_program
            and self._survey is not None
            and now - self._surveyed_at < GITEA_SURVEY_TTL_S
        ):
            return self._survey
        try:
            self._survey = self._applier.survey(
                version=self._version if is_same_program else ""
            )
        except (OSError, subprocess.SubprocessError):
            self._survey = None
            return None
        self._program = program
        self._version = self._survey.version
        self._surveyed_at = now
        return self._survey
