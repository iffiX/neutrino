"""The agent's copy of RustDesk on Linux, registered as ``rustdesk.service``.

With the switch on the agent writes ``/etc/systemd/system/rustdesk.service``
running its copy, which overrides a packaged unit of that name, and enables
and starts it, and links ``/usr/lib/rustdesk/libdrmtap.so.0``, where
RustDesk's service loads its display library from, to its copy's when nothing
is there. A RustDesk the person installed from a package is a conflict,
which the module reports and the person's press removes through the
package manager; nothing of it is kept aside or given back. The host is
stopped with
``systemctl kill``, never ``systemctl stop`` of upstream's own unit, whose
``ExecStop`` is ``pkill -f "rustdesk --"`` and would end a person's viewers
too. With the switch off the agent's unit is disabled, stopped and deleted,
and its link removed.

Not pure: drives systemd and ends processes.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import os
import posixpath
import re
import signal
import time

from neutrino_agent.modules.remote_desktop.constants import (
    REMOTE_DESKTOP_LINUX_DRM_LIBRARY,
    REMOTE_DESKTOP_LINUX_DRM_LINK,
    REMOTE_DESKTOP_LINUX_PERSON_PROGRAMS,
    REMOTE_DESKTOP_LINUX_PROGRAM,
    REMOTE_DESKTOP_LINUX_ROOT_SETTINGS,
    REMOTE_DESKTOP_LINUX_SEAT_SETTINGS,
    REMOTE_DESKTOP_LINUX_UNIT,
    REMOTE_DESKTOP_LINUX_UNIT_PATH,
    REMOTE_DESKTOP_LINUX_UNIT_TEXT,
    REMOTE_DESKTOP_POLL_S,
    REMOTE_DESKTOP_STOP_TIMEOUT_S,
    REMOTE_DESKTOP_VIEWER_FLAGS,
)
from neutrino_agent.modules.shared.conflict import CONFLICT_SOURCE_PACKAGE, package_of
from neutrino_agent.modules.shared.subprocess_run import run as run_command

# The line that marks the unit file as the agent's own.
UNIT_MARK = "Written by the Neutrino agent"
PROC_DIR = "/proc"
LISTENER_PID = re.compile(r"pid=(\d+)")


def is_viewer(arguments: list) -> bool:
    """Whether a RustDesk process is a viewer a person may be using.

    Args:
        arguments: Its argument vector.

    Returns:
        True when it names one of the viewer flags.
    """
    return any(flag in arguments for flag in REMOTE_DESKTOP_VIEWER_FLAGS)


class RemoteDesktopLinuxApplier:
    """Registers the agent's RustDesk on Linux, and finds a person's packaged copy."""

    def __init__(
        self,
        *,
        kept_dir: str,
        run=None,
        program: str = REMOTE_DESKTOP_LINUX_PROGRAM,
        unit_path: str = REMOTE_DESKTOP_LINUX_UNIT_PATH,
        drm_library: str = REMOTE_DESKTOP_LINUX_DRM_LIBRARY,
        drm_link: str = REMOTE_DESKTOP_LINUX_DRM_LINK,
        proc_dir: str = PROC_DIR,
        kill=os.kill,
        sleep=time.sleep,
        person_programs: tuple = REMOTE_DESKTOP_LINUX_PERSON_PROGRAMS,
        package_reader=package_of,
    ):
        """
        Args:
            kept_dir: Where what is kept aside goes.
            run: Runs one command as :func:`subprocess_run.run` does; None
                runs it.
            program: The agent's copy.
            unit_path: Where the agent's unit is written.
            drm_library: The copy's display library.
            drm_link: Where RustDesk's service loads that library from.
            proc_dir: The process table.
            kill: Sends a signal to a pid.
            sleep: Waits a number of seconds.
            person_programs: Where a person's packaged copy's program is
                looked for.
            package_reader: Called with ``(path, run)``; the package that
                owns the file and its version, as :func:`conflict.package_of`.
        """
        self.program = program
        self._kept_dir = kept_dir
        self._run = run if run is not None else run_command
        self._unit_path = unit_path
        self._drm_library = drm_library
        self._drm_link = drm_link
        self._proc_dir = proc_dir
        self._kill = kill
        self._sleep = sleep
        self._person_programs = tuple(person_programs)
        self._package_of = package_reader
        # Per program, the stamp its owning package was read at and what it read.
        self._owner_read = {}

    def person_copy(self) -> dict:
        """A RustDesk a system package installed, never the agent's copy.

        Returns:
            ``{package, version, source}``; empty when no package's program
            stands.
        """
        for path in self._person_programs:
            try:
                held = os.stat(path)
            except OSError:
                continue
            if os.path.realpath(path) == os.path.realpath(self.program):
                continue
            stamp = (held.st_ino, held.st_mtime_ns, held.st_size)
            kept = self._owner_read.get(path)
            if kept is None or kept[0] != stamp:
                kept = (stamp, self._package_of(path, self._run))
                self._owner_read[path] = kept
            package, version = kept[1]
            if package:
                return {
                    "package": package,
                    "version": version,
                    "source": CONFLICT_SOURCE_PACKAGE,
                }
        return {}

    def is_copy_present(self) -> bool:
        """Whether the agent's copy is on the machine."""
        return os.path.isfile(self.program)

    def settings_dirs(self, seat_home: str) -> list:
        """Where root's and the seated account's settings are.

        Args:
            seat_home: The home of the account at the screen, empty for
                nobody.

        Returns:
            The folders, root's first.
        """
        dirs = [REMOTE_DESKTOP_LINUX_ROOT_SETTINGS]
        if seat_home:
            dirs.append(posixpath.join(seat_home, REMOTE_DESKTOP_LINUX_SEAT_SETTINGS))
        return dirs

    def is_registered(self) -> bool:
        """Whether the agent's unit file is in place."""
        return self._is_own_unit(self._unit_path)

    def is_service_running(self) -> bool:
        """Whether the agent's unit is in place and active."""
        return self.is_registered() and self._is_active()

    def stop_hosts(self) -> None:
        """End the unit's processes and every RustDesk host left, viewers
        aside."""
        self._run(
            ["systemctl", "kill", "--signal=SIGTERM", REMOTE_DESKTOP_LINUX_UNIT],
            is_checked=False,
        )
        self._wait_for(lambda: not self._is_active())
        self._end(self.host_pids())

    def register(self) -> None:
        """Write, enable and load the agent's unit, and link the display
        library where RustDesk's service loads it.

        A packaged unit of the same name is disabled first, so its links do
        not stand in the way of the agent's. A file already at the library's
        path stays.

        Raises:
            OSError: When the file or the link cannot be written.
            subprocess.CalledProcessError: When systemd refuses.
        """
        self._run(["systemctl", "disable", REMOTE_DESKTOP_LINUX_UNIT], is_checked=False)
        os.makedirs(os.path.dirname(self._unit_path), exist_ok=True)
        with open(self._unit_path, "w", encoding="utf-8") as stream:
            stream.write(REMOTE_DESKTOP_LINUX_UNIT_TEXT.format(program=self.program))
        self._run(["systemctl", "daemon-reload"])
        self._run(["systemctl", "enable", REMOTE_DESKTOP_LINUX_UNIT])
        if os.path.isfile(self._drm_library) and not os.path.lexists(self._drm_link):
            os.makedirs(os.path.dirname(self._drm_link), exist_ok=True)
            os.symlink(self._drm_library, self._drm_link)

    def start(self, seat_uid: "int | None") -> None:
        """Start the agent's unit.

        Args:
            seat_uid: Unused on Linux: the service starts the session's host.

        Raises:
            subprocess.CalledProcessError: When systemd refuses.
        """
        self._run(["systemctl", "restart", REMOTE_DESKTOP_LINUX_UNIT])

    def unregister(self) -> None:
        """Disable, stop and delete the agent's unit; end its copy's hosts;
        remove the agent's link to the display library, and its folder when
        that is left empty.

        Raises:
            OSError: When the link cannot be removed.
            subprocess.CalledProcessError: When systemd refuses.
        """
        if self._is_own_unit(self._unit_path):
            self._run(
                ["systemctl", "disable", REMOTE_DESKTOP_LINUX_UNIT], is_checked=False
            )
            self._run(
                ["systemctl", "stop", REMOTE_DESKTOP_LINUX_UNIT], is_checked=False
            )
            with contextlib.suppress(FileNotFoundError):
                os.unlink(self._unit_path)
            self._run(["systemctl", "daemon-reload"])
        self._end(self.copy_pids())
        try:
            is_own_link = os.readlink(self._drm_link) == self._drm_library
        except OSError:
            is_own_link = False
        if is_own_link:
            os.unlink(self._drm_link)
            with contextlib.suppress(OSError):
                os.rmdir(os.path.dirname(self._drm_link))

    def copy_pids(self) -> list:
        """The processes of the agent's copy that are hosts."""
        return [pid for pid, program, _ in self._rustdesk() if program == self.program]

    def stale_pids(self) -> list:
        """The copy's processes that run a program the package has since
        replaced: a deleted file, or another file than the one on disk.

        Returns:
            Their pids; empty when the copy is not on disk.
        """
        try:
            current = os.stat(self.program)
        except OSError:
            return []
        stale = []
        for pid in self.copy_pids():
            try:
                running = os.stat(posixpath.join(self._proc_dir, str(pid), "exe"))
            except OSError:
                continue
            if (running.st_dev, running.st_ino) != (current.st_dev, current.st_ino):
                stale.append(pid)
        return stale

    def host_pids(self) -> list:
        """Every RustDesk process that is not a viewer."""
        return [
            pid for pid, _, arguments in self._rustdesk() if not is_viewer(arguments)
        ]

    def listening_programs(self, port: int) -> list:
        """The programs listening on one TCP port, from the socket table.

        Args:
            port: The port.

        Returns:
            Each listener's program; an empty string where it cannot be read.
        """
        result = self._run(
            ["ss", "-ltnpH", f"sport = :{port}"], is_checked=False, timeout_s=10
        )
        programs = []
        for pid in LISTENER_PID.findall(result.stdout):
            programs.append(self._program_of(int(pid)))
        if not programs and result.stdout.strip():
            programs.append("")
        return programs

    def _rustdesk(self) -> list:
        """Every RustDesk process: ``(pid, program, arguments)``."""
        found = []
        try:
            names = os.listdir(self._proc_dir)
        except OSError:
            return found
        for name in names:
            if not name.isdigit():
                continue
            try:
                with open(
                    posixpath.join(self._proc_dir, name, "cmdline"), "rb"
                ) as stream:
                    arguments = [
                        part.decode("utf-8", "replace")
                        for part in stream.read().split(b"\0")
                        if part
                    ]
            except OSError:
                continue
            program = self._program_of(int(name))
            base = posixpath.basename(program or (arguments[0] if arguments else ""))
            if base.lower().startswith("rustdesk"):
                found.append((int(name), program, arguments))
        return found

    def _program_of(self, pid: int) -> str:
        try:
            program = os.readlink(posixpath.join(self._proc_dir, str(pid), "exe"))
        except OSError:
            return ""
        return program.replace(" (deleted)", "")

    def _end(self, pids: list) -> None:
        """End processes: SIGTERM, then SIGKILL for those still there."""
        for pid in pids:
            try:
                self._kill(pid, signal.SIGTERM)
            except OSError:
                continue
        if not pids:
            return
        self._wait_for(lambda: not any(self._is_alive(pid) for pid in pids))
        for pid in pids:
            if self._is_alive(pid):
                try:
                    self._kill(pid, signal.SIGKILL)
                except OSError:
                    continue

    def _is_alive(self, pid: int) -> bool:
        return os.path.exists(posixpath.join(self._proc_dir, str(pid)))

    def _is_active(self) -> bool:
        return self._run(
            ["systemctl", "is-active", REMOTE_DESKTOP_LINUX_UNIT], is_checked=False
        ).stdout.strip() in ("active", "activating", "deactivating")

    def _show(self) -> dict:
        """What systemd says of ``rustdesk.service``: ``{key: value}``."""
        result = self._run(
            [
                "systemctl",
                "show",
                REMOTE_DESKTOP_LINUX_UNIT,
                "-p",
                "FragmentPath",
                "-p",
                "UnitFileState",
                "-p",
                "ActiveState",
                "-p",
                "ExecStart",
            ],
            is_checked=False,
        )
        shown = {}
        for line in result.stdout.splitlines():
            key, _, value = line.partition("=")
            shown[key.strip()] = value.strip()
        return shown

    def _is_own_unit(self, path: str) -> bool:
        try:
            with open(path, "r", encoding="utf-8") as stream:
                return UNIT_MARK in stream.read()
        except OSError:
            return False

    def _wait_for(self, is_done) -> None:
        waited = 0.0
        while not is_done() and waited < REMOTE_DESKTOP_STOP_TIMEOUT_S:
            self._sleep(REMOTE_DESKTOP_POLL_S)
            waited += REMOTE_DESKTOP_POLL_S
