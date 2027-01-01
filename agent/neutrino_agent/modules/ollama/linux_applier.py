"""Ollama on Linux: the account ``neutrino_ollama``, a systemd unit, a person's copy.

The program is unpacked under ``ollama/`` in the module's directory, and the
models live in ``ollama_data`` under the state root, the account's own,
mode 0700: root makes the folder in its own place and gives it on its open
descriptor, a tree another uid owns is handed over by open descriptor
following no link, and ``models`` inside it is made as the account. The unit
``neutrino_ollama.service`` runs ``ollama serve`` as the account with the
module's environment and the settings' variables. A person's own Ollama,
the publisher's ``install.sh`` with its unit ``ollama.service`` or a system
package, is a conflict: the module reports it and removes it on the
person's press, its models moved into the module's first.

Not pure: writes under ``/etc/systemd/system`` and the state root, drives
``useradd``, ``usermod``, ``userdel`` and ``systemctl``.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import os
import shlex
import shutil

from neutrino_agent.modules.gitea.applier import own_dir
from neutrino_agent.modules.ollama.constants import (
    OLLAMA_DATA_DIR_NAME,
    OLLAMA_ENVIRONMENT,
    OLLAMA_HOST,
    OLLAMA_LINUX_ACCOUNT,
    OLLAMA_LINUX_ACCOUNT_COMMENT,
    OLLAMA_LINUX_GPU_GROUPS,
    OLLAMA_LINUX_PERSON_ACCOUNT,
    OLLAMA_LINUX_PERSON_LIBRARIES,
    OLLAMA_LINUX_PERSON_PROGRAMS,
    OLLAMA_LINUX_PROGRAM_PARTS,
    OLLAMA_LINUX_SHELLS,
    OLLAMA_LINUX_SYSTEMD_DIR,
    OLLAMA_LINUX_UNIT,
    OLLAMA_MODELS_DIR_NAME,
    OLLAMA_NAME,
    OLLAMA_OWN_DIR_NAME,
    OLLAMA_PERSON_DROP_IN_PARTS,
    OLLAMA_PERSON_UNIT,
    OLLAMA_PERSON_UNIT_PATHS,
    OLLAMA_PROGRAM_DIR_NAME,
    OLLAMA_SERVE_ARGUMENTS,
)
from neutrino_agent.modules.ollama.models_move import merge_models
from neutrino_agent.modules.shared.account_files import AccountFiles
from neutrino_agent.modules.shared.account_service import write_if_changed
from neutrino_agent.modules.shared.conflict import (
    CONFLICT_SOURCE_PACKAGE,
    CONFLICT_SOURCE_SCRIPT,
    package_of,
)
from neutrino_agent.modules.shared.handle_walk import give_tree
from neutrino_agent.modules.shared.subprocess_run import run, unit_state
from neutrino_agent.modules.shared.unpacked_tree import remove_tree

try:
    import pwd
except ImportError:  # Windows has no account database module.
    pwd = None


def service_environment(data_dir: str, port: int) -> dict:
    """The variables the server starts with, by name. Pure.

    Args:
        data_dir: The data directory, the server's home.
        port: The port the server listens on.

    Returns:
        ``HOME``, ``OLLAMA_HOST``, ``OLLAMA_MODELS`` and ``OLLAMA_NO_CLOUD``.
    """
    return {
        "HOME": data_dir,
        "OLLAMA_HOST": f"{OLLAMA_HOST}:{port}",
        "OLLAMA_MODELS": os.path.join(data_dir, OLLAMA_MODELS_DIR_NAME),
        **OLLAMA_ENVIRONMENT,
    }


def environment_lines(environment: dict) -> str:
    """One ``Environment=`` line per variable, by name. Pure.

    Args:
        environment: The variables by name.

    Returns:
        The lines, each ending in a newline.
    """
    return "".join(
        f"Environment={shlex.quote(f'{name}={value}')}\n"
        for name, value in sorted(environment.items())
    )


def render_unit(
    program: str, data_dir: str, port: int, environment: "dict | None" = None
) -> str:
    """The server's systemd unit. Pure.

    Args:
        program: The ``ollama`` program.
        data_dir: The data directory.
        port: The port the server listens on.
        environment: The settings' variables, beside the module's own.

    Returns:
        The unit's text.
    """
    environment = environment_lines(
        {**(environment or {}), **service_environment(data_dir, port)}
    )
    command = " ".join(shlex.quote(part) for part in (program, *OLLAMA_SERVE_ARGUMENTS))
    return (
        "[Unit]\n"
        "Description=Ollama\n"
        "Documentation=https://github.com/ollama/ollama\n"
        "After=network-online.target\n"
        "\n"
        "[Service]\n"
        "Type=simple\n"
        f"User={OLLAMA_LINUX_ACCOUNT}\n"
        f"WorkingDirectory={data_dir}\n"
        f"ExecStart={command}\n"
        f"{environment}"
        "Restart=always\n"
        "RestartSec=3\n"
        # A runner the kernel ends for memory ends alone; the server keeps
        # its other models.
        "OOMPolicy=continue\n"
        "\n"
        "[Install]\n"
        "WantedBy=multi-user.target\n"
    )


class OllamaLinuxApplier:
    """Runs Ollama as a unit of its own system account, and finds and removes a person's copy.

    Attributes:
        account: The system account the server runs as.
    """

    account = OLLAMA_LINUX_ACCOUNT

    def __init__(
        self,
        *,
        state_dir: str,
        platform=None,
        run_command=run,
        systemd_dir: str = OLLAMA_LINUX_SYSTEMD_DIR,
        person_unit_paths: tuple = OLLAMA_PERSON_UNIT_PATHS,
        person_programs: tuple = OLLAMA_LINUX_PERSON_PROGRAMS,
        person_libraries: str = OLLAMA_LINUX_PERSON_LIBRARIES,
        package_reader=package_of,
    ):
        """
        Args:
            state_dir: The agent's state root.
            platform: The machine's platform, which steps down to the
                account and labels the unpack.
            run_command: Runs one command as :func:`subprocess_run.run` does.
            systemd_dir: Where the unit is written.
            person_unit_paths: Where a person's unit file is looked for,
                the install script's first.
            person_programs: Where a person's program is looked for, the
                install script's first.
            person_libraries: Where the install script puts its libraries.
            package_reader: Called with ``(path, run)``; the package that
                owns the file and its version, as :func:`conflict.package_of`.
        """
        self.module_dir = os.path.join(state_dir, OLLAMA_NAME)
        self.data_dir = os.path.join(state_dir, OLLAMA_DATA_DIR_NAME)
        self.program_path = os.path.join(
            self.module_dir, OLLAMA_PROGRAM_DIR_NAME, *OLLAMA_LINUX_PROGRAM_PARTS
        )
        self._platform = platform
        self._run = run_command
        self._unit_path = os.path.join(systemd_dir, OLLAMA_LINUX_UNIT)
        self._drop_in_path = os.path.join(systemd_dir, *OLLAMA_PERSON_DROP_IN_PARTS)
        self._person_unit_paths = tuple(person_unit_paths)
        self._person_programs = tuple(person_programs)
        self._person_libraries = person_libraries
        self._package_of = package_reader
        # Per file, the stamp the owning package was read at, and what it read.
        self._owner_read = {}

    def person_copy(self) -> dict:
        """A person's Ollama: the publisher's ``install.sh`` or a system package.

        Returns:
            ``{program, unit, package, version}`` of the copy found, the
            unit file and the program empty where it has none, ``package``
            empty for the script's; empty when the machine has none.
        """
        unit = next(
            (path for path in self._person_unit_paths if os.path.isfile(path)), ""
        )
        program = next(
            (path for path in self._person_programs if os.path.isfile(path)), ""
        )
        if not unit and not program:
            return {}
        package, version = "", ""
        for path in (program, unit):
            if path and not package:
                package, version = self._owner(path)
        return {
            "program": program,
            "unit": unit,
            "package": package,
            "version": version,
        }

    def copy_source(self, copy: dict) -> str:
        """Where a person's copy came from. Pure.

        Args:
            copy: The copy, as :meth:`person_copy` gives it.

        Returns:
            ``package`` for a system package's, ``script`` for the install
            script's.
        """
        return (
            CONFLICT_SOURCE_PACKAGE if copy.get("package") else CONFLICT_SOURCE_SCRIPT
        )

    def remove_person_copy(self, copy: dict, *, log=print) -> None:
        """Stop a person's Ollama, move its models into the module's, and remove it the way it came.

        A package goes through the system's package manager; the script's
        install loses its unit, its program, its libraries, the ``ollama``
        account and that account's home. The module's own drop-in of an
        earlier version goes too.

        Args:
            copy: The copy, as :meth:`person_copy` gives it.
            log: Called with a line for each thing done.

        Raises:
            OSError: When a file cannot be moved or deleted.
            InstallError: When the package manager refuses.
        """
        models = self._person_models()
        self._run(
            ["systemctl", "disable", "--now", OLLAMA_PERSON_UNIT], is_checked=False
        )
        if models:
            moved = merge_models(
                models,
                os.path.join(self.data_dir, OLLAMA_MODELS_DIR_NAME),
                owner=self._data_owner(),
            )
            log(f"ollama: moved {moved} model files from {models}")
        drop_in = os.path.dirname(self._drop_in_path)
        if os.path.isdir(drop_in) and not os.path.islink(drop_in):
            shutil.rmtree(drop_in, ignore_errors=True)
        if copy.get("package"):
            output = self._platform.remove_system_packages([copy["package"]])
            log(f"ollama: removed the package {copy['package']}")
            if output.strip():
                log(output.strip()[-2000:])
        else:
            for path in (*self._person_unit_paths[:1], *self._person_programs[:1]):
                with contextlib.suppress(FileNotFoundError):
                    os.unlink(path)
            if os.path.isdir(self._person_libraries) and not os.path.islink(
                self._person_libraries
            ):
                shutil.rmtree(self._person_libraries, ignore_errors=True)
            home = self._person_home()
            if self._run(
                ["id", OLLAMA_LINUX_PERSON_ACCOUNT], is_checked=False
            ).is_success:
                self._run(["userdel", OLLAMA_LINUX_PERSON_ACCOUNT], is_checked=False)
                self._run(["groupdel", OLLAMA_LINUX_PERSON_ACCOUNT], is_checked=False)
            if home and os.path.isdir(home) and not os.path.islink(home):
                shutil.rmtree(home, ignore_errors=True)
            log("ollama: removed the install script's Ollama")
        self._run(["systemctl", "daemon-reload"], is_checked=False)
        self._run(["systemctl", "reset-failed", OLLAMA_PERSON_UNIT], is_checked=False)

    def _owner(self, path: str) -> tuple:
        """The package that owns a file and its version, read again only once the file changes."""
        try:
            held = os.stat(path)
        except OSError:
            return "", ""
        stamp = (held.st_ino, held.st_mtime_ns, held.st_size)
        kept = self._owner_read.get(path)
        if kept is None or kept[0] != stamp:
            kept = (stamp, self._package_of(path, self._run))
            self._owner_read[path] = kept
        return kept[1]

    def _person_models(self) -> str:
        """Where a person's Ollama keeps its models: its unit's ``OLLAMA_MODELS``, else its account's home."""
        shown = self._run(
            ["systemctl", "show", OLLAMA_PERSON_UNIT, "-p", "Environment"],
            is_checked=False,
        )
        for part in shlex.split(shown.stdout.partition("=")[2] or ""):
            name, _, value = part.partition("=")
            if name == "OLLAMA_MODELS" and value:
                return value
        home = self._person_home()
        return (
            os.path.join(home, OLLAMA_OWN_DIR_NAME, OLLAMA_MODELS_DIR_NAME)
            if home
            else ""
        )

    def _person_home(self) -> str:
        """The home of the script's ``ollama`` account; empty when there is none."""
        if pwd is None:
            return ""
        try:
            return pwd.getpwnam(OLLAMA_LINUX_PERSON_ACCOUNT).pw_dir
        except KeyError:
            return ""

    def _data_owner(self):
        """The module's account's uid and gid while it exists; None otherwise."""
        if pwd is None:
            return None
        try:
            account = pwd.getpwnam(OLLAMA_LINUX_ACCOUNT)
        except KeyError:
            return None
        return account.pw_uid, account.pw_gid

    def ensure_account(self, *, log=None) -> bool:
        """Make the account when it is missing, and the data directory its own.

        The account joins the groups that reach a GPU where the machine has
        them. A data directory another uid owns, as after the account was
        removed by hand and made again, is given to the account with
        everything under it.

        Args:
            log: Called with a line for each entry the handover leaves
                outside the data directory; None for nobody listening.

        Returns:
            Whether the data directory changed hands.

        Raises:
            subprocess.CalledProcessError: If ``useradd`` refuses.
            OSError: If a directory cannot be made or given.
        """
        self._create_account()
        account = pwd.getpwnam(OLLAMA_LINUX_ACCOUNT)
        is_given = False
        try:
            is_given = os.lstat(self.data_dir).st_uid != account.pw_uid
        except FileNotFoundError:
            is_given = False
        if is_given:
            for path in give_tree(self.data_dir, account.pw_uid, account.pw_gid):
                if log is not None:
                    log(f"ollama: left {path}, which is outside {self.data_dir}")
        self._prepare_data(account)
        return is_given

    def apply(
        self,
        *,
        port: int,
        environment: "dict | None" = None,
        is_started: bool = True,
    ) -> str:
        """Write the unit and run the server on it; with ``is_started`` false, write it alone.

        Args:
            port: The port the server listens on.
            environment: The settings' variables.
            is_started: Whether the unit is enabled and started.

        Returns:
            ``unchanged``, ``written``, ``restarted`` or ``started``.

        Raises:
            subprocess.CalledProcessError: When systemd refuses.
            OSError: When the unit cannot be written.
        """
        if self._platform is not None:
            self._platform.label_programs(
                os.path.dirname(os.path.dirname(self.program_path))
            )
        try:
            self._prepare_data(pwd.getpwnam(OLLAMA_LINUX_ACCOUNT))
        except KeyError:
            pass
        is_changed = write_if_changed(
            self._unit_path,
            render_unit(self.program_path, self.data_dir, port, environment),
            0o644,
        )
        if is_changed:
            self._run(["systemctl", "daemon-reload"])
        if not is_started:
            return "written" if is_changed else "unchanged"
        if unit_state(OLLAMA_LINUX_UNIT) == "active":
            if not is_changed:
                return "unchanged"
            self._run(["systemctl", "restart", OLLAMA_LINUX_UNIT])
            return "restarted"
        self._run(["systemctl", "enable", "--now", OLLAMA_LINUX_UNIT])
        return "started"

    def stop(self) -> None:
        """Stop the unit and disable it until the next start."""
        self._run(
            ["systemctl", "disable", "--now", OLLAMA_LINUX_UNIT], is_checked=False
        )

    def is_active(self) -> bool:
        """Whether the module's unit is active."""
        return unit_state(OLLAMA_LINUX_UNIT) == "active"

    def uninstall(self) -> str:
        """Remove the unit and the program; the data directory and the account stay.

        Returns:
            Empty.
        """
        self._run(
            ["systemctl", "disable", "--now", OLLAMA_LINUX_UNIT], is_checked=False
        )
        try:
            os.unlink(self._unit_path)
        except FileNotFoundError:
            pass
        self._run(["systemctl", "daemon-reload"], is_checked=False)
        remove_tree(self.module_dir)
        return ""

    def journal_units(self) -> list:
        """The module's unit, whose journal is the server's output."""
        return [OLLAMA_LINUX_UNIT]

    def output_path(self) -> str:
        """Empty: the journal holds the server's output."""
        return ""

    def _create_account(self) -> None:
        """Make the account when it is missing, in the groups that reach a GPU.

        Raises:
            subprocess.CalledProcessError: If ``useradd`` refuses.
        """
        if not self._run(["id", OLLAMA_LINUX_ACCOUNT], is_checked=False).is_success:
            shell = next(
                (path for path in OLLAMA_LINUX_SHELLS if os.path.exists(path)),
                OLLAMA_LINUX_SHELLS[-1],
            )
            self._run(
                [
                    "useradd",
                    "--system",
                    "--no-create-home",
                    "--home-dir",
                    self.data_dir,
                    "--shell",
                    shell,
                    "--comment",
                    OLLAMA_LINUX_ACCOUNT_COMMENT,
                    OLLAMA_LINUX_ACCOUNT,
                ]
            )
        groups = [
            group
            for group in OLLAMA_LINUX_GPU_GROUPS
            if self._run(["getent", "group", group], is_checked=False).is_success
        ]
        if groups:
            self._run(
                ["usermod", "-a", "-G", ",".join(groups), OLLAMA_LINUX_ACCOUNT],
                is_checked=False,
            )

    def _prepare_data(self, account) -> None:
        """Make the data directory the account's by open descriptor, and ``models`` as the account.

        Raises:
            OSError: When a folder cannot be made or given.
        """
        own_dir(self.data_dir, account.pw_uid, account.pw_gid, 0o700)
        AccountFiles(platform=self._platform, account=OLLAMA_LINUX_ACCOUNT).make_dir(
            os.path.join(self.data_dir, OLLAMA_MODELS_DIR_NAME), umask=0o077
        )
