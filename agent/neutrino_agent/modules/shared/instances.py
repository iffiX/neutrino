"""The runner every program run as a person's account shares.

One instance runs per account the configuration names, as one account
service through :mod:`account_service`, with the agent's forwarder in
front of it where the module names an admission rule. The runner takes each
instance's port itself, the first free port on loopback from the module's
``base_port`` up, at the instance's first start, and keeps it in the
instance's root-only record, a retired one while the account is not
enabled; a kept port another program holds at a start is replaced by the
next free one. The port of the page behind a forwarder is picked from
``AGENT_PAGE_PORT_BASE`` up and kept in the record, and picked again at a start
while the system refuses it. The record lets a forwarder start again after the
agent restarts, unless it keeps the mark of the module's stop. A task applies
the module in steps: ``configure`` for what every
instance shares, then one ``account {account}`` per enabled account, after
its ``npm {account}`` where the module installs per account. A record the
hooks change is applied by a configure task the runner asks for. The runner
answers ``details`` and ``journal`` in the one shape, and asks the module's
:class:`InstanceHooks` for what differs: how the software is installed and
found, what each instance's service runs, what its first start needs, and
what its forwarder admits. On Windows a copy of the program a module's
``msi`` installs with no package mark is the person's, a conflict: the row
names it, no msi runs over it, and the person's press removes it by its own
uninstaller with no window.

Not pure: drives the account service layer and the forwarders, and writes
the package mark.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import dataclasses
import functools
import ntpath
import os
import subprocess
import threading
import time

from neutrino_agent import AGENT_BUILD
from neutrino_agent.constants import (
    AGENT_ARTIFACT_KIND_MSI,
    AGENT_PAGE_SILENT_S,
    AGENT_STARTED_WATCH_S,
    AGENT_STEP_ACCOUNT,
    AGENT_STEP_CONFIGURE,
    AGENT_WANT_RUNNING,
    AGENT_WINDOWS_PROGRAM_FILES_DEFAULT,
)
from neutrino_agent.exceptions import ModuleApplyError, ModuleInstallPending
from neutrino_agent.modules.shared import account_service, installers
from neutrino_agent.modules.shared.account_service import (
    AccountEntry,
    ServiceMachine,
)
from neutrino_agent.modules.shared.account_service.constants import (
    ACCOUNT_SERVICE_SIGNED_OUT_CODE,
    ACCOUNT_SERVICE_TEMPLATE_ACCOUNT,
)
from neutrino_agent.modules.shared.base import ModuleRunner, ModuleStep
from neutrino_agent.modules.shared.conflict import (
    CONFLICT_SOURCE_APP,
    conflict,
    file_version,
    is_plain_path,
    run_uninstall,
    uninstall_entry,
)
from neutrino_agent.modules.shared.http_forward import InstanceForwarder
from neutrino_agent.modules.shared.log_tail import file_tail
from neutrino_agent.modules.shared.loopback_port import (
    is_port_free,
    is_port_refused,
    pick_page_port,
    pick_port,
)
from neutrino_agent.modules.shared.package import (
    all_artifacts,
    joiner,
    kept_artifact_path,
    unpacked_paths,
)
from neutrino_agent.modules.shared.package_mark import ModulePackageMark
from neutrino_agent.modules.shared.record_store import (
    RECORD_BUILD_FIELD,
    InstanceRecordStore,
)
from neutrino_agent.modules.shared.subprocess_run import (
    bounded_detail,
    command_detail,
)
from neutrino_agent.modules.shared.unpacked_tree import remove_tree
from neutrino_agent.modules.shared.windows_acl import leave_to_system

try:
    import pwd
except ImportError:  # Windows has no account database module.
    pwd = None

# How long one reading of the instances is believed.
STATUS_TTL_S = 30.0
# How long a reading that finds an instance not running is believed within
# AGENT_STARTED_WATCH_S of an apply or a stop. A service just started can
# read stopped for a while, and a start's watch reads it every 2 seconds.
STATUS_SETTLING_TTL_S = 1.0
# The account the template unit is rendered for, systemd's own name for it.
TEMPLATE_ACCOUNT = ACCOUNT_SERVICE_TEMPLATE_ACCOUNT
# What an account the machine does not have reads as, where a service is
# retired without one.
NOBODY = AccountEntry(0, 0, "", "")
# How much of a failed command's words an ``apply_failed`` keeps.
DETAIL_CHARS = 500
# How many times, and how often, an uninstall deletes the module's directory.
# Windows refuses to delete a program file for a moment after its process ended.
REMOVE_TRIES = 30
REMOVE_RETRY_S = 1.0
# How long a failed reading of the system keeps the last one.
STATUS_KEPT_S = 120.0


def machine_for(
    platform, name: str, *, is_in_desktop_session: bool = False
) -> ServiceMachine:
    """This machine as the account service layer reaches it, for one module.

    Args:
        platform: The machine's platform.
        name: The module's name, its directory under the state root, which
            holds its software and its instances' records.
        is_in_desktop_session: Whether the module's instances run in their
            accounts' desktop sessions on Windows.

    Returns:
        The machine, with the account lookup the platform answers, and on
        Windows its PowerShell host, its process table and its batch logon
        right.
    """
    join = ntpath.join if platform.os_name == "windows" else os.path.join
    module_dir = join(platform.agent_var_dir(), name)
    return ServiceMachine(
        os_name=platform.os_name,
        module_dir=module_dir,
        record_dir=module_dir,
        lookup_account=functools.partial(_lookup_account, platform),
        powershell=platform.powershell_host,
        processes=platform.process_table,
        batch_logon=platform.batch_logon,
        is_in_desktop_session=is_in_desktop_session,
    )


def _lookup_account(platform, account: str) -> AccountEntry:
    """One account as the platform knows it.

    Raises:
        KeyError: When the machine does not have the account.
    """
    if platform.os_name == "windows" or pwd is None:
        return AccountEntry(0, 0, platform.account_home(account), "")
    entry = pwd.getpwnam(account)
    return AccountEntry(entry.pw_uid, entry.pw_gid, entry.pw_dir, entry.pw_shell)


class InstanceHooks:
    """What differs per module among the programs run as an account.

    A module subclasses this in its ``hooks.py`` and fills in what the
    shared runner cannot know; every method not overridden keeps the
    answer that fits a module with nothing of the kind.

    Attributes:
        name: The module's name on the wire and in every service's name.
        title: What the unit's description calls the program.
        runner: The name a recipe's ``runner`` chooses the module by.
        instance_class: The module's instance dataclass, with ``from_dict``.
        record_fields: The fields one instance's record holds.
        forwarder_fields: The record fields a forwarder serves; a change
            in one replaces the forwarder. None is every record field.
        secret_field: The record field holding the token secret.
        is_forwarded: Whether the agent's forwarder stands in front of
            each instance; False for a page that admits the browser itself.
        base_port: The port the runner takes each instance's port from,
            the first free one from it up on loopback.
        page_port_field: The record field keeping the loopback port the page
            behind the forwarder listens on, which the runner picks and
            hands :meth:`record`; empty for a module with no such port.
        page_cookie: The fixed name of the page's own login cookie, which
            the forwarder renames to the record's ``cookie_name`` toward the
            browser and back toward the page; empty for a page with none.
        page_cookie_prefix: What every name of the page's own login cookie
            starts with, for a page that names it after the request's
            ``Host``; the hooks' ``page_cookie_for(host)`` gives the name.
        prepare_step: The step each account's :meth:`prepare` runs as, ahead
            of its ``account`` step; empty runs it inside ``account``.
        is_in_desktop_session: Whether each instance runs in its account's
            desktop session on Windows, and only while the account is
            signed in there.
        is_agent_program: Whether the program each instance runs is the
            agent's package's own; its record then keeps the build that
            started it, and an apply by another build starts it again.
        installing: The accounts whose install the module runs or waits on.
        msi_program_parts: The program the module's ``msi`` installs on
            Windows, under ``%ProgramFiles%``; a copy of it with no package
            mark is the person's. Empty for a module with no ``msi``.
        instance_component: The component whose files the instances run;
            removing another leaves them running. Empty for a module whose
            instances may run any component's files.
    """

    name = ""
    title = ""
    runner = ""
    instance_class = None
    record_fields = ("account", "port")
    forwarder_fields = None
    secret_field = "secret"
    is_forwarded = True
    base_port = 0
    page_port_field = ""
    page_cookie = ""
    page_cookie_prefix = ""
    prepare_step = ""
    is_in_desktop_session = False
    is_agent_program = False
    msi_program_parts: tuple = ()
    instance_component = ""

    def __init__(self, *, platform, log=print):
        """
        Args:
            platform: The machine's platform.
            log: Callable used for progress messages.
        """
        self._platform = platform
        self._log = log
        self._machine: "ServiceMachine | None" = None
        self._reapply = None
        self.installing: frozenset = frozenset()
        if self.forwarder_fields is None:
            self.forwarder_fields = tuple(self.record_fields)

    @property
    def machine(self) -> ServiceMachine:
        """The machine the runner bound these hooks to.

        Raises:
            RuntimeError: Before the runner bound them.
        """
        if self._machine is None:
            raise RuntimeError(f"{self.name}: hooks not bound to a machine")
        return self._machine

    def bind(self, machine: ServiceMachine, reapply) -> None:
        """Take the machine and the way back to the runner.

        Args:
            machine: The machine, with the module's directories.
            reapply: Called with ``(account, **record_changes)`` to change
                one instance's record and ask for a configure task that runs
                the instance on it.
        """
        self._machine = machine
        self._reapply = reapply

    def parse(self, config: dict):
        """The configuration parsed and checked.

        Args:
            config: The module's desired configuration.

        Returns:
            The parsed configuration, with ``instances``.

        Raises:
            ModuleApplyError: Naming the first problem found.
            NotImplementedError: For a module that defines no configuration.
        """
        raise NotImplementedError(f"{self.name}: parse")

    def verify(self) -> bool:
        """Whether the software is on the machine.

        Returns:
            True when the module's own check finds it.

        Raises:
            NotImplementedError: For a module that defines no check.
        """
        raise NotImplementedError(f"{self.name}: verify")

    def verify_environment(self) -> dict:
        """The variables the recipe's ``verify`` runs with beside the agent's own.

        Returns:
            Empty by default.
        """
        return {}

    def take_recipe(self, recipe: dict) -> None:
        """Take the recipe the state names for the module.

        Args:
            recipe: ``{runner, method, params}``.
        """

    def take_source_sets(self, source_sets: dict) -> None:
        """Take the state's ``source_sets`` section.

        Args:
            source_sets: ``{name: {probe, sources, variables}}``.
        """

    def after_install(self) -> None:
        """Tidy the module's directory once an archive landed.

        Raises:
            OSError: When a file cannot be removed.
        """

    def binary_path(self, artifact: dict) -> str:
        """Where a ``binary`` or an ``appimage`` artifact is kept.

        Args:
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

    def is_install_owed(self, recipe: dict) -> bool:
        """Whether the install's steps are to run although the module's check finds it.

        Args:
            recipe: The module's recipe.

        Returns:
            False by default: the check alone decides.
        """
        return False

    def install_steps(self, recipe: dict, steps: list) -> list:
        """The steps of the module's install.

        Args:
            recipe: The module's recipe.
            steps: The steps the install method plans.

        Returns:
            The steps; the method's own by default.
        """
        return steps

    def prepare_module(self) -> list:
        """What the machine needs before any instance runs, once per apply.

        Returns:
            What changed, one note each.

        Raises:
            ModuleApplyError: When the machine refuses.
            OSError: When a file cannot be written.
        """
        return []

    def prepare(self, parsed, instance, entry: AccountEntry) -> list:
        """What one account needs before its service starts.

        Args:
            parsed: The parsed configuration.
            instance: The instance.
            entry: Its account.

        Returns:
            What changed, one note each.

        Raises:
            ModuleApplyError: When a step fails, under its own code.
            OSError: When a file cannot be written.

        Note:
            An install the module leaves running puts its account into
            ``installing``; the step then runs again every recheck interval
            until the account leaves the set.
        """
        return []

    def configure_account(self, parsed, instance, entry: AccountEntry) -> list:
        """What one account's files take from the configuration at the module's ``configure``, whether or not its instance runs.

        Args:
            parsed: The parsed configuration.
            instance: The instance.
            entry: Its account.

        Returns:
            What changed, one note each.

        Raises:
            ModuleApplyError: When a step fails, under its own code.
            OSError: When a file cannot be written.
        """
        return []

    def record(self, parsed, instance, held: dict) -> dict:
        """One instance's record, from the configuration and the record before.

        Args:
            parsed: The parsed configuration.
            instance: The instance.
            held: The record held before this apply, with the ``port`` the
                runner took for the instance and its ``page_port_field``.

        Returns:
            The record, every field in ``record_fields``: the port the
            runner took, and every other field the instance's or, where it
            has none, the record's before.
        """
        return {
            field: (
                held.get(field)
                if field == "port"
                else getattr(instance, field, held.get(field))
            )
            for field in self.record_fields
        }

    def service(self, instance, entry: AccountEntry, record: dict):
        """The service one instance runs as.

        Args:
            instance: The instance; its account is ``%i`` for the template
                the Linux unit is rendered from.
            entry: Its account; empty for the template, or for an account
                the machine no longer has.
            record: Its record; empty for the template.

        Returns:
            The :class:`AccountService`.

        Raises:
            NotImplementedError: For a module that runs no service.
        """
        raise NotImplementedError(f"{self.name}: service")

    def on_first_start(self, record: dict) -> str:
        """What the page needs before its forwarder listens.

        Called at every start of the forwarder, so a registration or a
        first-run file is made once and found afterwards.

        Args:
            record: The instance's record.

        Returns:
            The code why the page is not ready, empty when it is.

        Raises:
            OSError: While the page does not answer yet.
        """
        return ""

    def admit(self, request, record: dict):
        """What the forwarder does with one request.

        Args:
            request: The :class:`ForwardRequest`.
            record: The instance's record.

        Returns:
            The :class:`ForwardDecision`.

        Raises:
            NotImplementedError: For a module with no forwarder.
        """
        raise NotImplementedError(f"{self.name}: admit")

    def connect(self, record: dict):
        """A connection to the page behind the forwarder.

        Args:
            record: The instance's record.

        Returns:
            A connected socket.

        Raises:
            OSError: When the page does not answer.
            NotImplementedError: For a module with no forwarder.
        """
        raise NotImplementedError(f"{self.name}: connect")

    def details_extra(self, record: dict) -> dict:
        """What one instance's row in ``details`` carries beside the shared fields.

        Args:
            record: The instance's record.

        Returns:
            More fields, empty by default.
        """
        return {}

    def module_details(self, records: "list | tuple" = ()) -> dict:
        """What ``details`` carries beside the instances.

        Args:
            records: Every instance's record, as held.

        Returns:
            More fields, empty by default.
        """
        return {}

    def journal_log(self, record: dict) -> str:
        """The module's own log of one instance, read in place of the service's output.

        Args:
            record: The instance's record.

        Returns:
            The file's path; empty for a module whose output the service
            keeps, or while the module has written none.
        """
        return ""

    def read_journal(self, account: str, path: str, lines: int) -> list:
        """The last lines of one log file of an instance, oldest first.

        Args:
            account: The instance's account.
            path: The file, as :meth:`journal_log` or the service names it.
            lines: How many lines to return at most.

        Returns:
            The lines; none while the file does not exist.

        Raises:
            OSError: When the file exists and cannot be read.
            ModuleApplyError: When it cannot be read as the account.
        """
        return file_tail(path, lines)

    def install_log(self, account: str) -> str:
        """The log of an install that runs for one account.

        Args:
            account: The account.

        Returns:
            The file's path, empty when no install runs or none is kept.
        """
        return ""

    def forget_module(self) -> None:
        """Delete what ``prepare_module`` wrote, once no instance is left."""

    def retire(self, record: dict) -> None:
        """Undo what the hooks wrote for one account whose instance goes, before its service is removed.

        Args:
            record: The instance's record.

        Raises:
            ModuleApplyError: When what was written cannot be undone; the
                instance then stays.
        """

    def stop_installs(self) -> None:
        """Stop every install still running, before the module's files go.

        Raises:
            OSError: When the system will not stop one.
        """


class InstancesModuleRunner(ModuleRunner):
    """Installs a module's software from the hub's bytes and runs it per account."""

    def __init__(
        self,
        *,
        hooks_class,
        platform,
        log=print,
        publish=None,
        machine: "ServiceMachine | None" = None,
        forwarder_factory=None,
        clock=time.monotonic,
        is_port_free=is_port_free,
        is_port_refused=is_port_refused,
        build: str = AGENT_BUILD,
    ):
        """
        Args:
            hooks_class: The module's :class:`InstanceHooks` subclass,
                made with ``platform`` and ``log``.
            platform: The machine's platform.
            log: Callable used for progress messages.
            publish: Called with ``(name, status)`` for transient states.
            machine: The machine the account service layer reaches; None
                is the platform's own.
            forwarder_factory: Called with ``name``, ``record``, ``hooks``
                and ``log``; returns a started-on-demand forwarder. None
                makes an :class:`InstanceForwarder`.
            clock: The monotonic clock the instances' reading ages on.
            is_port_free: Answers whether a loopback port can be bound now.
            is_port_refused: Answers whether the system refuses a loopback
                port now.
            build: The agent's build, kept in the record of each instance
                of a program the agent's package carries.
        """
        super().__init__(platform=platform, log=log, publish=publish)
        self._hooks = hooks_class(platform=platform, log=log)
        self._is_port_free = is_port_free
        self._is_port_refused = is_port_refused
        self._build = build
        self.runner = self._hooks.runner
        self.name = self._hooks.name
        self._machine = (
            machine
            if machine is not None
            else machine_for(
                platform,
                self.name,
                is_in_desktop_session=self._hooks.is_in_desktop_session,
            )
        )
        self._hooks.bind(self._machine, self._reapply)
        # The program's stamp a person's copy's version was read at, and it.
        self._conflict_read = ((), "")
        self._records = InstanceRecordStore(
            directory=self._machine.record_dir,
            fields=tuple(self._hooks.record_fields)
            + ((RECORD_BUILD_FIELD,) if self._hooks.is_agent_program else ()),
            seal=(
                functools.partial(leave_to_system, self._machine.run)
                if self._machine.os_name == "windows"
                else None
            ),
        )
        self._forwarder_factory = (
            forwarder_factory if forwarder_factory is not None else InstanceForwarder
        )
        self._clock = clock
        self._lock = threading.Lock()
        self._forwarders: dict = {}
        self._is_resumed = False
        # Whether a reading since the agent started looked for an instance
        # owed a start.
        self._is_start_checked = False
        self._is_stopped = False
        self._applied: "dict | None" = None
        self._applied_at = 0.0
        # When an apply or a stop last forgot the reading.
        self._changed_at = float("-inf")
        self._refusal: "tuple | None" = None
        # One change of the records at a time: a step's, or the hooks'.
        self._apply_lock = threading.Lock()
        # The accounts whose running instance a changed template restarts.
        self._owed_restarts: set = set()
        self._recipe: dict = {}
        # The refused page ports a configure task was asked for.
        self._asked_ports: set = set()
        # Each instance with a page port and no stopped mark that reads down,
        # by account: ``(when it first read down, its page port)``.
        self._down_since: dict = {}

    @property
    def hooks(self) -> InstanceHooks:
        """The module's hooks."""
        return self._hooks

    @property
    def machine(self) -> ServiceMachine:
        """The machine the account service layer reaches."""
        return self._machine

    def verify(self, recipe: dict) -> bool:
        """Whether the software is on the machine, by the module's own check.

        Args:
            recipe: The module's recipe.

        Returns:
            True when the hooks find it.
        """
        return bool(self._hooks.verify())

    def verify_environment(self) -> dict:
        """The variables the recipe's ``verify`` runs with, as the hooks name them.

        Returns:
            The hooks' variables.
        """
        return dict(self._hooks.verify_environment())

    @property
    def module_dir(self) -> str:
        """The module's directory under the state root, the machine's own."""
        return self._machine.module_dir

    def take_recipe(self, recipe: dict) -> None:
        """Keep the recipe the state names, and hand it to the module's hooks.

        Args:
            recipe: ``{runner, method, params}``.
        """
        self._recipe = dict(recipe)
        self._hooks.take_recipe(recipe)

    def take_source_sets(self, source_sets: dict) -> None:
        """Hand the state's ``source_sets`` section to the module's hooks.

        Args:
            source_sets: ``{name: {probe, sources, variables}}``.
        """
        self._hooks.take_source_sets(source_sets)

    def is_install_owed(self, recipe: dict) -> bool:
        """Whether the install's steps are to run although the presence check passes, as the module's hooks say.

        Args:
            recipe: The module's recipe.

        Returns:
            The hooks' answer.
        """
        return bool(self._hooks.is_install_owed(recipe))

    def install_steps(self, recipe: dict, steps: list) -> list:
        """The steps of this module's install, as the module's hooks plan them.

        Args:
            recipe: The module's recipe.
            steps: The steps the install method plans.

        Returns:
            The hooks' steps.
        """
        return self._hooks.install_steps(recipe, steps)

    def binary_path(self, recipe: dict, artifact: dict) -> str:
        """Where a ``binary`` or an ``appimage`` artifact is kept, as the module's hooks say.

        Args:
            recipe: The module's recipe.
            artifact: The artifact.

        Returns:
            The program's path.

        Raises:
            ModuleApplyError: ``install_failed`` for a module that keeps no
                program of its own.
        """
        return self._hooks.binary_path(artifact)

    def install_artifact(self, recipe: dict, artifact: dict, path: str) -> None:
        """Put one artifact on the machine as its kind says, then tidy the module's directory.

        Args:
            recipe: The module's recipe.
            artifact: ``{name, kind, digest, directory}``.
            path: The received file.

        Raises:
            ModuleApplyError: ``install_failed {detail}`` for an artifact
                that cannot be put in place.
            OSError: When the module's directory cannot be written or
                opened to every account.
        """
        if artifact.get("kind") == AGENT_ARTIFACT_KIND_MSI and self._msi_program():
            if not self._is_msi_marked() and self._has_msi_program():
                self._log(
                    f"{self.name}: found the computer's own {self._hooks.title},"
                    " installed nothing"
                )
                return
            self._package_mark().keep()
            try:
                super().install_artifact(recipe, artifact, path)
            finally:
                if not self._has_msi_program():
                    self._package_mark().forget()
        else:
            super().install_artifact(recipe, artifact, path)
        self.after_install()
        self._forget_states()

    def after_install(self) -> None:
        """Have the hooks tidy the module's directory, as after each artifact an install puts down.

        Raises:
            OSError: When a file cannot be changed or removed.
        """
        self._hooks.after_install()

    def uninstall(self, recipe: dict) -> None:
        """Stop every install still running, delete what the applies wrote, uninstall each ``msi`` the recipe names and delete the module's directory; each account's own data stays.

        A first start cut short has written the template and no configured
        mark, so the engine does not remove the configuration first.

        Args:
            recipe: The module's recipe.

        Raises:
            OSError: When the system will not stop an install or let an
                instance go.
            InstallError: When msiexec refuses to uninstall a package.
        """
        self._close_forwarders()
        self._hooks.stop_installs()
        self.remove_configuration()
        for artifact in all_artifacts(recipe):
            self.uninstall_package(recipe, dict(artifact))
        self._remove_module_dir()

    def remove_component(self, recipe: dict, component: str) -> None:
        """Take one component's software off, first stopping every instance when they run its files; the task's ``start`` brings them back.

        A component other than the hooks' ``instance_component``, such as a
        desktop program, is removed with the instances left running.

        Args:
            recipe: The module's recipe, every component's artifacts in it.
            component: The component's id.

        Raises:
            OSError: When an instance cannot be stopped or a file cannot be
                removed.
            InstallError: When msiexec refuses to remove a package.
        """
        served = self._hooks.instance_component
        if not served or served == component:
            self.stop()
        super().remove_component(recipe, component)

    def uninstall_package(self, recipe: dict, artifact: dict) -> None:
        """Uninstall the product an ``msi`` artifact installed, by its kept file.

        A copy of the hooks' ``msi_program_parts`` with no package mark is
        the person's and stays.

        Args:
            recipe: The module's recipe.
            artifact: The artifact; any kind but ``msi`` is left alone, as
                is one whose file is not kept.

        Raises:
            InstallError: When msiexec refuses to uninstall it.
        """
        kind = str(artifact.get("kind", "") or "")
        if kind != AGENT_ARTIFACT_KIND_MSI:
            return
        if self._msi_program() and not self._is_msi_marked():
            self._log(f"{self.name}: the computer's own {self._hooks.title} stays")
            return
        name = str(artifact.get("name", "") or "")
        kept = kept_artifact_path(
            self.module_dir,
            name,
            kind,
            joiner(self._platform.os_name),
            directory=str(artifact.get("directory", "") or ""),
        )
        if not os.path.isfile(kept):
            return
        log_path = os.path.splitext(kept)[0] + "_uninstall.log"
        installers.uninstall_msi_file(kept, log_path=log_path)
        self._package_mark().forget()

    def is_software_kept(self) -> bool:
        """Whether an uninstall leaves the program of the module's ``msi`` on the computer: a person's, with no package mark.

        Returns:
            True on Windows while such a copy stands.
        """
        return not self._is_msi_marked() and self._has_msi_program()

    def validate(self, config: dict) -> None:
        """Parse and check a configuration for this system.

        Args:
            config: The desired configuration.

        Raises:
            ModuleApplyError: Naming the first problem found.
        """
        self._hooks.parse(config)

    def apply(self, config: dict) -> None:
        """Run one instance and its forwarder per account named, and none for an account no longer named.

        Args:
            config: The desired configuration.

        Raises:
            ModuleApplyError: When the configuration is refused, an
                account's step fails, or the system will not run it.
            ModuleInstallPending: While an account's install still runs.
        """
        with self._apply_lock:
            self._refusing(self._apply, config)
        with self._lock:
            self._refusal = None

    def configure_steps(self, config: dict, want: str, steps: list) -> list:
        """The module's ``configure``, and under ``running`` the steps of each enabled account.

        Args:
            config: The configuration the task's entry carries.
            want: ``running`` or ``stopped``.
            steps: ``configure``, then ``start`` or ``stop``, as the core
                plans them.

        Returns:
            ``configure`` for what every instance shares, then under
            ``running`` per enabled account its ``npm {account}`` where the
            hooks name that step and its ``account {account}``, then the
            core's ``start`` or ``stop``.
        """
        try:
            accounts = [
                instance.account for instance in self._hooks.parse(config).instances
            ]
        except ModuleApplyError:
            accounts = []
        planned = []
        for step in steps:
            if step.name != AGENT_STEP_CONFIGURE:
                planned.append(step)
                continue
            planned.append(
                dataclasses.replace(
                    step, run=functools.partial(self._run_configure, dict(config))
                )
            )
            if want != AGENT_WANT_RUNNING:
                continue
            for account in accounts:
                if self._hooks.prepare_step:
                    planned.append(
                        ModuleStep(
                            name=self._hooks.prepare_step,
                            params={"account": account},
                            run=functools.partial(
                                self._run_prepare, dict(config), account
                            ),
                        )
                    )
                planned.append(
                    ModuleStep(
                        name=AGENT_STEP_ACCOUNT,
                        params={"account": account},
                        run=functools.partial(self._run_account, dict(config), account),
                    )
                )
        return planned

    def stop(self) -> None:
        """Stop every instance and its forwarder; the software and the records stay, each with the stopped mark.

        Raises:
            OSError: When the system will not stop one.
        """
        with self._lock:
            self._is_resumed = True
            self._is_stopped = True
        self._mark_stopped()
        self._close_forwarders()
        try:
            for record in self._records.read_all():
                account_service.stop(self._service_of(record), self._machine)
        finally:
            self._forget_states()

    def remove_configuration(self) -> None:
        """Stop every instance and delete what the applies wrote.

        Raises:
            OSError: When the system will not let one go.
        """
        with self._lock:
            self._is_resumed = True
            self._is_stopped = True
            self._refusal = None
        self._close_forwarders()
        try:
            for record in self._records.read_all():
                self._retire(record)
            for account in self._records.accounts():
                self._records.remove(account)
            account_service.forget(self.name, self._machine)
            self._hooks.forget_module()
        finally:
            self._forget_states()

    def is_active(self) -> bool:
        """Whether there is an instance and every one of them runs, or on Windows waits for its account's sign-in at the desktop.

        A module that does not run asks for one configure task while the
        system refuses a page port a record with no stopped mark keeps.
        """
        states = self._read_states()
        self._note_down_instances(states)
        if states and all(
            state["is_running"] or state["code"] == ACCOUNT_SERVICE_SIGNED_OUT_CODE
            for state in states
        ):
            return True
        self._note_refused_page_ports()
        return False

    def restart_account(self, account: str) -> list:
        """Owe one account's running instance a restart, and ask for the configure task that gives it.

        Args:
            account: The instance's account.

        Returns:
            One line when a restart is owed; empty while the account has no
            instance or its instance does not run.

        Raises:
            OSError: When the system's reading fails.
        """
        record = self._records.read(account)
        if not record:
            return []
        read = account_service.states([self._service_of(record)], self._machine)
        if not (read.get(account) or {}).get("is_running"):
            return []
        self._owed_restarts.add(account)
        self.ask_configure()
        return [f"the instance of {account} restarts"]

    def is_without_instances(self) -> bool:
        """Whether no account has an instance.

        Returns:
            True while the records name no account.
        """
        return not self._read_states()

    def notice(self) -> dict:
        """``page_silent {port}`` once an instance with no stopped mark stays down for 5 minutes."""
        with self._lock:
            down = list(self._down_since.values())
        for since, port in down:
            if self._clock() - since >= AGENT_PAGE_SILENT_S:
                return {"code": "page_silent", "params": {"port": port}}
        return {}

    def is_installing(self) -> bool:
        """Whether an account's install runs or is waited on."""
        return bool(self._hooks.installing)

    def forwarder_ports(self) -> tuple:
        """The ports the instances' forwarders listen on now, in order.

        Returns:
            Each listening forwarder's port; none while no forwarder
            listens.
        """
        with self._lock:
            forwarders = list(self._forwarders.values())
        return tuple(
            sorted(
                forwarder.listen_address[1]
                for forwarder in forwarders
                if forwarder.is_listening and forwarder.listen_address[1]
            )
        )

    def journal_units(self) -> list:
        """Every instance's unit, on Linux."""
        services = [self._service_of(record) for record in self._records.read_all()]
        return account_service.units(services, self._machine)

    def journal_text(self, lines: int) -> list:
        """Every instance's output: the units' journal, or each log file's tail.

        Where no unit keeps the output, the agent's own lines that name the
        module follow the log files' lines; an account whose install runs
        is there by the install's log where the module keeps one. The code
        the last apply was refused with is the last line, on every system.

        Args:
            lines: How many lines to return at most.

        Returns:
            The lines, oldest first within each instance; a log file's lines
            start with its account's name.
        """
        with self._lock:
            refusal = self._refusal
        tail = [self._refusal_line(*refusal)] if refusal is not None else []
        logs = self._log_paths()
        if not logs and self.journal_units():
            return (super().journal_text(lines) + tail)[-lines:]
        share = max(1, lines // len(logs)) if logs else 0
        own = []
        for account, path in logs:
            read = self._read_source(
                path, functools.partial(self._hooks.read_journal, account, path, share)
            )
            own += [f"{account}: {line}" for line in read]
        held = self._with_agent_lines(own, lines)
        return (held + tail)[-lines:]

    def details(self, recipe: dict) -> dict:
        """What the module adds, and each instance, its port and whether it runs.

        Args:
            recipe: The module's recipe.

        Returns:
            ``{"instances": [{"account", "port", "is_running", "code",
            ...}]}`` and what the hooks add: ``is_running`` while the
            instance runs and its forwarder listens, ``code`` the reason it
            does not.
        """
        details = dict(self._hooks.module_details(self._records.read_all()))
        details["instances"] = [dict(state) for state in self._read_states()]
        return details

    def conflict(self) -> dict:
        """The person's own copy of the program the module's ``msi`` installs.

        Returns:
            ``{name, version, source}`` on Windows while the program stands
            with no package mark, the version the uninstall list names, else
            the program's version resource; empty otherwise.
        """
        program = self._msi_program()
        if not program or self._is_msi_marked():
            return {}
        try:
            held = os.stat(program)
        except OSError:
            return {}
        stamp = (held.st_mtime_ns, held.st_size)
        if self._conflict_read[0] != stamp:
            entry = uninstall_entry(ntpath.dirname(program))
            version = str(entry.get("DisplayVersion", "") or "")
            if not version:
                try:
                    version = file_version(program)
                except OSError:
                    version = ""
            self._conflict_read = (stamp, version)
        return conflict(self._hooks.title, self._conflict_read[1], CONFLICT_SOURCE_APP)

    def remove_conflict(self) -> None:
        """Uninstall the person's own copy by its own uninstaller with no window, then delete its folder.

        Raises:
            ModuleApplyError: ``conflict_remove_failed {detail}``.
        """
        if not self.conflict():
            return
        folder = ntpath.dirname(self._msi_program())
        try:
            entry = uninstall_entry(folder)
            if entry:
                os.makedirs(self.module_dir, exist_ok=True)
                run_uninstall(
                    entry,
                    log_path=ntpath.join(self.module_dir, "conflict_uninstall.log"),
                )
            if is_plain_path(folder):
                remove_tree(folder)
        except Exception as error:  # noqa: BLE001 - reported as the step's code
            raise ModuleApplyError(
                "conflict_remove_failed", {"detail": bounded_detail(str(error), 500)}
            )
        if self._has_msi_program():
            raise ModuleApplyError(
                "conflict_remove_failed", {"detail": "the copy is still there"}
            )
        self._log(f"{self.name}: removed the {self._hooks.title} in {folder}")

    def _msi_program(self) -> str:
        """The program the module's ``msi`` installs; empty off Windows or for a module with none."""
        parts = self._hooks.msi_program_parts
        if self._platform.os_name != "windows" or not parts:
            return ""
        root = os.environ.get("ProgramFiles") or AGENT_WINDOWS_PROGRAM_FILES_DEFAULT
        return ntpath.join(root, *parts)

    def _has_msi_program(self) -> bool:
        """Whether the program the module's ``msi`` installs is on the computer."""
        program = self._msi_program()
        return bool(program) and os.path.isfile(program)

    def _is_msi_marked(self) -> bool:
        """Whether the module ran the ``msi`` of the program installed now."""
        return self._package_mark().is_kept()

    def _package_mark(self) -> ModulePackageMark:
        """The mark that the module ran the installer of the program installed now."""
        return ModulePackageMark(
            module_dir=self.module_dir, join=joiner(self._platform.os_name)
        )

    def _remove_module_dir(self) -> None:
        """Delete the module's directory, trying again while a file of it stays."""
        directory = self._machine.module_dir
        for _turn in range(REMOVE_TRIES):
            remove_tree(directory)
            if not os.path.exists(directory):
                return
            time.sleep(REMOVE_RETRY_S)

    def _run_configure(self, config: dict, context) -> None:
        """The ``configure`` step: what every instance shares, and no instance for an account no longer named."""
        with self._apply_lock:
            self._refusing(self._configure, config)
        with self._lock:
            self._refusal = None

    def _run_prepare(self, config: dict, account: str, context) -> None:
        """The step the hooks name for one account's :meth:`InstanceHooks.prepare`, such as ``npm {account}``."""
        parsed, instance, entry = self._instance(config, account)
        self._refusing(self._prepare_one, parsed, instance, entry)

    def _run_account(self, config: dict, account: str, context) -> None:
        """The ``account {account}`` step: one instance prepared, written, started and recorded."""
        with self._apply_lock:
            self._refusing(self._account, config, account)

    def _refusing(self, run, *args):
        """Run one part of an apply, keeping its refusal for the journal.

        Returns:
            What the part returns.

        Raises:
            ModuleApplyError: The part's own refusal, and ``apply_failed
                {detail}`` for a failure of the system.
            ModuleInstallPending: While an account's install still runs.
        """
        try:
            try:
                return run(*args)
            except (OSError, subprocess.SubprocessError) as error:
                raise ModuleApplyError(
                    "apply_failed",
                    {"detail": bounded_detail(command_detail(error), DETAIL_CHARS)},
                ) from None
        except ModuleApplyError as error:
            with self._lock:
                self._refusal = (error.code, dict(error.params))
            raise

    def _apply(self, config: dict) -> None:
        """Make the whole configuration true: every account prepared first, then every instance run."""
        parsed, entries = self._parsed(config)
        held = self._held()
        try:
            notes = self._prepare_module()
            for instance in parsed.instances:
                notes += self._hooks.prepare(
                    parsed, instance, entries[instance.account]
                )
            pending = sorted(self._hooks.installing)
            if pending:
                raise ModuleInstallPending(", ".join(pending))
            notes += self._define_and_retire(parsed, held)
            for instance in parsed.instances:
                notes += self._run_instance(parsed, instance, entries[instance.account])
        finally:
            self._forget_states()
        self._resume_instances()
        self._log(f"{self.name}: " + "; ".join(notes or ["unchanged"]))

    def _configure(self, config: dict) -> None:
        """Label the unpacks, prepare the module, write the template, retire every account no longer named, then each named account's files."""
        parsed, entries = self._parsed(config)
        held = self._held()
        try:
            notes = self._prepare_module()
            notes += self._define_and_retire(parsed, held)
            for instance in parsed.instances:
                notes += self._hooks.configure_account(
                    parsed, instance, entries[instance.account]
                )
        finally:
            self._forget_states()
        self._sync_forwarders()
        self._log(f"{self.name}: " + "; ".join(notes or ["unchanged"]))

    def _account(self, config: dict, account: str) -> None:
        """Prepare one account unless its own step did, then run its instance and its forwarder."""
        parsed, instance, entry = self._instance(config, account)
        try:
            notes = []
            if not self._hooks.prepare_step:
                notes += self._prepare_one(parsed, instance, entry)
            notes += self._run_instance(parsed, instance, entry)
        finally:
            self._forget_states()
        self._resume_instances()
        self._log(f"{self.name}: " + "; ".join(notes or [f"{account} unchanged"]))

    def _parsed(self, config: dict) -> tuple:
        """The configuration parsed, and each account it names as the machine has it.

        Raises:
            ModuleApplyError: The hooks' refusal, ``account_unknown
                {account}`` for an account the machine lacks, and
                ``account_no_profile {account}`` for one with no profile yet.
        """
        parsed = self._hooks.parse(config)
        entries = {
            instance.account: self._entry_of(instance.account)
            for instance in parsed.instances
        }
        return parsed, entries

    def _instance(self, config: dict, account: str) -> tuple:
        """The configuration parsed, one account's instance in it, and the account.

        Raises:
            ModuleApplyError: The hooks' refusal, ``account_unknown
                {account}`` for an account the machine lacks or the
                configuration does not name, and ``account_no_profile
                {account}`` for one with no profile yet.
        """
        parsed = self._hooks.parse(config)
        for instance in parsed.instances:
            if instance.account == account:
                return parsed, instance, self._entry_of(account)
        raise ModuleApplyError("account_unknown", {"account": account})

    def _entry_of(self, account: str) -> AccountEntry:
        """One account as the machine has it.

        Raises:
            ModuleApplyError: ``account_unknown {account}`` for one it lacks,
                ``account_no_profile {account}`` for one with no profile yet.
        """
        try:
            return self._machine.lookup_account(account)
        except KeyError:
            code = (
                "account_no_profile"
                if self._platform.has_account(account)
                else "account_unknown"
            )
            raise ModuleApplyError(code, {"account": account}) from None

    def _held(self) -> dict:
        """Every live record, by account."""
        return {str(record["account"]): record for record in self._records.read_all()}

    def _prepare_module(self) -> list:
        """Label each unpack, then what the hooks need before any instance runs."""
        for path in unpacked_paths(
            self._recipe,
            module_dir=self.module_dir,
            join=joiner(self._platform.os_name),
        ):
            self._platform.label_programs(path)
        return list(self._hooks.prepare_module())

    def _prepare_one(self, parsed, instance, entry: AccountEntry) -> list:
        """One account's preparation by the hooks.

        Raises:
            ModuleInstallPending: While the account's install still runs.
        """
        notes = list(self._hooks.prepare(parsed, instance, entry))
        if instance.account in self._hooks.installing:
            raise ModuleInstallPending(instance.account)
        return notes

    def _define_and_retire(self, parsed, held: dict) -> list:
        """Write the template, and retire the instance of every account no longer named.

        A changed template owes every named account a restart at its own
        ``account`` step.
        """
        template = self._hooks.service(
            self._hooks.instance_class.from_dict({"account": TEMPLATE_ACCOUNT}),
            NOBODY,
            {},
        )
        wanted = {instance.account for instance in parsed.instances}
        if account_service.define(template, self._machine):
            self._owed_restarts |= wanted
        notes = []
        for account, record in held.items():
            if account not in wanted:
                self._retire(record)
                self._owed_restarts.discard(account)
                notes.append(f"stopped the instance of {account}")
        return notes

    def _run_instance(self, parsed, instance, entry: AccountEntry) -> list:
        """Write and start one instance on its port, then keep its record.

        A new instance, a changed one, one a changed template owes a
        restart and one of a program the agent's package carries that
        another build started are started again; an unchanged one is kept
        up.
        """
        account = instance.account
        held = self._records.read(account)
        port = self._take_port(account, self._records.kept_ports(), is_held=bool(held))
        page_port = self._take_page_port(account, held)
        record = self._hooks.record(
            parsed, instance, {**held, "port": port, **page_port}
        )
        record["port"] = port
        is_rebuilt = self._hooks.is_agent_program and (
            held.get(RECORD_BUILD_FIELD) != self._build
        )
        if self._hooks.is_agent_program:
            record[RECORD_BUILD_FIELD] = self._build
        service = self._hooks.service(instance, entry, record)
        is_changed = account_service.write(service, self._machine)
        is_restart = (
            is_changed or account in self._owed_restarts or not held or is_rebuilt
        )
        account_service.start(service, self._machine, is_restart=is_restart)
        self._owed_restarts.discard(account)
        self._records.write(record)
        return [f"started the instance of {account}"] if is_restart else []

    def _resume_instances(self) -> None:
        """Mark the module running, and run one forwarder per record."""
        with self._lock:
            self._is_resumed = True
            self._is_stopped = False
        self._sync_forwarders()

    def _retire(self, record: dict) -> None:
        """Undo the hooks' writes for the account, then remove one instance's service and keep its port alone in its record."""
        self._hooks.retire(record)
        account_service.remove(self._service_of(record), self._machine)
        self._records.retire(str(record["account"]))

    def _take_port(self, account: str, ports: dict, *, is_held: bool) -> int:
        """The port one instance runs on: the one kept for it, else the next free.

        A port kept for an instance whose record is live is its own, whoever
        listens there. A port kept for an account enabled again, or for a
        new one, is taken only while nothing else holds it.

        Args:
            account: The instance's account.
            ports: Account to the port every record keeps.
            is_held: Whether the instance's record is live.

        Returns:
            The port.

        Raises:
            ModuleApplyError: ``apply_failed {detail}`` when no port from
                the module's base up is free.
        """
        kept = int(ports.get(account, 0) or 0)
        if kept and (is_held or self._is_port_free(kept)):
            return kept
        others = [port for name, port in ports.items() if name != account]
        try:
            port = pick_port(
                self._base_port(), taken=others, is_free=self._is_port_free
            )
        except OSError as error:
            raise ModuleApplyError("apply_failed", {"detail": str(error)})
        if kept:
            self._log(f"{self.name}: {account} moved from port {kept} to {port}")
        return port

    def _take_page_port(self, account: str, held: dict) -> dict:
        """The page port field one instance runs with: the kept port while the system accepts it, else a new pick.

        Args:
            account: The instance's account.
            held: The instance's record.

        Returns:
            ``{field: port}``; empty for a module with no page port.

        Raises:
            OSError: When no port is free.
        """
        field = self._hooks.page_port_field
        if not field:
            return {}
        kept = int(held.get(field) or 0)
        if kept and not self._is_port_refused(kept):
            return {field: kept}
        port = pick_page_port(
            self._platform.agent_var_dir(), is_free=self._is_port_free
        )
        if kept:
            self._log(
                f"{self.name}: the system refuses port {kept} of {account}, {port} now"
            )
        return {field: port}

    def _note_down_instances(self, states: list) -> None:
        """Keep when each instance with a page port and no stopped mark first read down.

        An instance of a stopped module, one that runs and one no longer
        named are forgotten.

        Args:
            states: The instances as :meth:`_read_states` read them.
        """
        field = self._hooks.page_port_field
        if not field:
            return
        running = {
            state["account"]
            for state in states
            if state["is_running"] or state["code"] == ACCOUNT_SERVICE_SIGNED_OUT_CODE
        }
        ports = {
            str(record["account"]): int(record.get(field) or 0)
            for record in self._records.read_running()
        }
        now = self._clock()
        with self._lock:
            held = self._down_since
            self._down_since = {
                account: (held.get(account, (now, port))[0], port)
                for account, port in ports.items()
                if port and account not in running and not self._is_stopped
            }

    def _note_refused_page_ports(self) -> None:
        """Ask once for a configure task of a page port the system refuses."""
        field = self._hooks.page_port_field
        if not field:
            return
        kept = {int(record.get(field) or 0) for record in self._records.read_running()}
        kept.discard(0)
        refused = {port for port in kept if self._is_port_refused(port)}
        if not refused or refused <= self._asked_ports:
            return
        self._asked_ports |= refused
        ports = ", ".join(str(port) for port in sorted(refused))
        self._log(f"{self.name}: the system refuses port {ports}, a start follows")
        self.ask_configure()

    def _base_port(self) -> int:
        """The module's base port.

        Raises:
            RuntimeError: For a module whose hooks name none.
        """
        if not self._hooks.base_port:
            raise RuntimeError(f"{self.name}: no base port")
        return int(self._hooks.base_port)

    def _service_of(self, record: dict):
        """The service one record's instance runs as, from the record alone."""
        account = str(record.get("account", "") or "")
        try:
            entry = self._machine.lookup_account(account)
        except KeyError:
            entry = NOBODY
        instance = self._hooks.instance_class.from_dict(record)
        return self._hooks.service(instance, entry, record)

    def _reapply(self, account: str, **changes) -> None:
        """Change one instance's record and ask for a configure task, which runs the instance on it.

        Args:
            account: The instance's account.
            **changes: The record fields that change.
        """
        with self._apply_lock:
            record = self._records.read(account)
            if not record:
                return
            record.update(changes)
            try:
                self._records.write(record)
            except OSError as error:
                self._log(
                    f"{self.name}: could not change the record of {account}: {error}"
                )
                return
        self.ask_configure()
        self._log(f"{self.name}: the record of {account} changed")

    def _refusal_line(self, code: str, params: dict) -> str:
        """One refused apply as a journal line: ``<module>: <code> <name>=<value>``."""
        named = "".join(
            f" {name}={' '.join(str(value).split())}"
            for name, value in sorted(params.items())
        )
        return f"{self.name}: {code}{named}"

    def _log_paths(self) -> list:
        """Each account's log file, the install's while one runs; on Linux the module's own alone."""
        records = {
            str(record["account"]): record for record in self._records.read_all()
        }
        logs = []
        for account in sorted(set(records) | set(self._hooks.installing)):
            path = self._hooks.install_log(account) or self._instance_log(
                account, records.get(account)
            )
            if path:
                logs.append((account, path))
        return logs

    def _instance_log(self, account: str, record) -> str:
        """Where one instance's output is read: the module's own log, else the service's file."""
        if record is None:
            return account_service.log_path(self.name, account, self._machine, "")
        service = self._service_of(record)
        own = self._hooks.journal_log(record)
        if own or service.is_output_discarded:
            return own
        return account_service.log_path(
            self.name, account, self._machine, service.log_name
        )

    def _read_states(self) -> list:
        """Every instance as it stands; the system's reading is kept a while, and longer when a reading fails."""
        self._resume()
        records = self._records.read_all()
        with self._lock:
            applied = self._applied
            now = self._clock()
            ttl = STATUS_TTL_S
            if (
                applied is not None
                and now - self._changed_at < AGENT_STARTED_WATCH_S
                and not all(seen.get("is_running") for seen in applied.values())
            ):
                ttl = STATUS_SETTLING_TTL_S
            age = now - self._applied_at
            is_fresh = applied is not None and age < ttl
        if not is_fresh:
            services = [self._service_of(record) for record in records]
            try:
                read = account_service.states(services, self._machine)
            except OSError as error:
                if applied is None or age >= STATUS_KEPT_S:
                    raise
                self._log(f"{self.name}: the instances were not read: {error}")
            else:
                applied = read
                with self._lock:
                    self._applied, self._applied_at = applied, self._clock()
                self._ask_owed_start(read)
        with self._lock:
            forwarders = dict(self._forwarders)
            is_stopped = self._is_stopped
        started = {str(record["account"]) for record in self._records.read_running()}
        states = []
        for record in records:
            account = str(record["account"])
            seen = applied.get(account) or {}
            forwarder = forwarders.get(account)
            code = str(seen.get("code", "") or "")
            if code == ACCOUNT_SERVICE_SIGNED_OUT_CODE and (
                is_stopped or account not in started
            ):
                code = ""
            if not code and forwarder is not None:
                code = forwarder.failure[0]
            is_running = bool(seen.get("is_running"))
            if self._hooks.is_forwarded:
                is_running = (
                    is_running and forwarder is not None and forwarder.is_listening
                )
            state = {
                "account": account,
                "port": int(record.get("port", 0) or 0),
                "is_running": is_running,
                "code": code,
            }
            state.update(self._hooks.details_extra(record))
            states.append(state)
        return states

    def _ask_owed_start(self, read: dict) -> None:
        """Ask for one configure task when the first reading since the agent started finds an instance owed a start.

        Args:
            read: The account service layer's reading, by account.
        """
        with self._lock:
            if self._is_start_checked:
                return
            self._is_start_checked = True
        owed = sorted(
            account for account, seen in read.items() if seen.get("is_start_owed")
        )
        if not owed:
            return
        self._log(f"{self.name}: {', '.join(owed)} did not start; a start follows")
        self.ask_configure()

    def _resume(self) -> None:
        """Start the forwarders the records name, once, after the agent starts."""
        with self._lock:
            if self._is_resumed:
                return
            self._is_resumed = True
        self._sync_forwarders()

    def _mark_stopped(self) -> None:
        """Keep the stopped mark in every record with a forwarder; a failed write is a line in the log."""
        if not self._hooks.is_forwarded:
            return
        with self._apply_lock:
            for record in self._records.read_all():
                account = str(record["account"])
                try:
                    self._records.mark_stopped(account)
                except OSError as error:
                    self._log(f"{self.name}: {account} not marked stopped: {error}")

    def _sync_forwarders(self) -> None:
        """Make one running forwarder per record with no stopped mark, as the record stands."""
        if not self._hooks.is_forwarded:
            return
        records = {
            str(record["account"]): record for record in self._records.read_running()
        }
        with self._lock:
            if self._is_stopped:
                records = {}
            stale = [
                account
                for account, forwarder in self._forwarders.items()
                if account not in records or not forwarder.matches(records[account])
            ]
            closing = [self._forwarders.pop(account) for account in stale]
            missing = [
                account for account in records if account not in self._forwarders
            ]
        for forwarder in closing:
            forwarder.close()
        for account in missing:
            record = self._free_forwarder_port(records[account])
            forwarder = self._forwarder_factory(
                name=self.name,
                record=record,
                hooks=self._hooks,
                log=self._log,
            )
            with self._lock:
                self._forwarders[account] = forwarder
            forwarder.start()

    def _free_forwarder_port(self, record: dict) -> dict:
        """One record whose port another program holds, moved to the next free port.

        A forwarder that starts for a record finds its kept port taken only
        when something else took it while no forwarder held it; the record
        then keeps the next free one, which the report names.

        Args:
            record: The instance's record.

        Returns:
            The record as the forwarder serves it.
        """
        port = int(record.get("port", 0) or 0)
        if not port or self._is_port_free(port):
            return record
        account = str(record.get("account", "") or "")
        ports = self._records.kept_ports()
        try:
            moved = self._take_port(account, ports, is_held=False)
        except ModuleApplyError:
            return record
        changed = {**record, "port": moved}
        try:
            self._records.write(changed)
        except OSError as error:
            self._log(f"{self.name}: could not keep the port of {account}: {error}")
            return record
        return changed

    def _close_forwarders(self) -> None:
        with self._lock:
            forwarders, self._forwarders = self._forwarders, {}
        for forwarder in forwarders.values():
            forwarder.close()

    def _forget_states(self) -> None:
        with self._lock:
            self._applied = None
            self._changed_at = self._clock()
            self._down_since = {}
