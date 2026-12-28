"""The agent's copy of RustDesk on Windows, as the ``RustDesk`` service.

With the switch on the service ``RustDesk`` runs the agent's copy,
``AUTO_START`` as LocalSystem, and is created when none exists. With the
switch off the agent's service is stopped and deleted. A RustDesk the
person installed under ``Program Files\\RustDesk`` is a conflict, which the
module reports and the person's press removes by its own uninstaller with
no window, then its folder, its uninstall entry and its shortcuts. The
service's configuration is read from the service control manager, and
RustDesk's processes from the process table.

Not pure: drives the service manager, runs the person's uninstaller and
ends processes.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import ctypes
import ntpath
import os
import re
import time

from neutrino_agent.modules.remote_desktop.constants import (
    REMOTE_DESKTOP_POLL_S,
    REMOTE_DESKTOP_STOP_TIMEOUT_S,
    REMOTE_DESKTOP_VIEWER_FLAGS,
    REMOTE_DESKTOP_WINDOWS_DISPLAY_NAME,
    REMOTE_DESKTOP_WINDOWS_PERSON_DIR_NAME,
    REMOTE_DESKTOP_WINDOWS_PERSON_SHORTCUTS,
    REMOTE_DESKTOP_WINDOWS_PROCESS_PREFIX,
    REMOTE_DESKTOP_WINDOWS_PROGRAM_FILES_DEFAULT,
    REMOTE_DESKTOP_WINDOWS_PROGRAM_NAME,
    REMOTE_DESKTOP_WINDOWS_PROGRAM_PARTS,
    REMOTE_DESKTOP_WINDOWS_SERVICE,
    REMOTE_DESKTOP_WINDOWS_SERVICE_STATES,
    REMOTE_DESKTOP_WINDOWS_SETTINGS_PARTS,
    REMOTE_DESKTOP_WINDOWS_START_MODES,
    REMOTE_DESKTOP_WINDOWS_SYSTEM_ROOT_DEFAULT,
    REMOTE_DESKTOP_WINDOWS_UNINSTALL_ARGUMENTS,
    REMOTE_DESKTOP_WINDOWS_UNINSTALL_WAIT_S,
)
from neutrino_agent.modules.shared.conflict import (
    CONFLICT_SOURCE_APP,
    file_version,
    is_plain_path,
    run_uninstall,
    uninstall_entry,
)
from neutrino_agent.modules.shared.subprocess_run import run as run_command
from neutrino_agent.modules.shared.unpacked_tree import remove_tree
from neutrino_agent.platforms import win32
from neutrino_agent.platforms.windows_processes import WindowsProcessTable

SC = "sc.exe"
TASKKILL = "taskkill.exe"
NETSTAT_COMMAND = ("netstat", "-ano", "-p", "TCP")
NETSTAT_V6_COMMAND = ("netstat", "-ano", "-p", "TCPv6")
STOPPED_PATTERN = re.compile(r"STATE\s*:\s*1\b")
RUNNING_PATTERN = re.compile(r"STATE\s*:\s*4\b")
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
# The machine's uninstall list, as reg.exe names it.
UNINSTALL_LIST_KEY_PATH = (
    "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\"
)
# Where Windows Installer parks an executable it replaced while it ran.
INSTALLER_PARKING_FOLDER = "config.msi"


def program_path() -> str:
    """Where the agent's copy is."""
    root = (
        os.environ.get("ProgramFiles") or REMOTE_DESKTOP_WINDOWS_PROGRAM_FILES_DEFAULT
    )
    return ntpath.join(root, *REMOTE_DESKTOP_WINDOWS_PROGRAM_PARTS)


def image_path(program: str) -> str:
    """The service's command line for one program."""
    return f'"{program}" --service'


def is_viewer_command(command: str) -> bool:
    """Whether a RustDesk command line is a viewer a person may be using.

    Args:
        command: The process's command line.

    Returns:
        True when it names one of the viewer flags.
    """
    words = command.split()
    return any(flag in words for flag in REMOTE_DESKTOP_VIEWER_FLAGS)


def is_replaced_image(image: str) -> bool:
    """Whether a process's image is a program an install moved away.

    Args:
        image: The image's full path, as ``QueryFullProcessImageName`` reads
            it.

    Returns:
        True when it lies in a ``Config.Msi`` folder or is no file on disk.
    """
    parts = [part.lower() for part in ntpath.normpath(image).split("\\")]
    return INSTALLER_PARKING_FOLDER in parts or not os.path.isfile(image)


def listening_pids(printed: str, port: int) -> list:
    """The pids netstat ``-ano`` shows listening on one TCP port.

    Args:
        printed: What netstat printed.
        port: The port.

    Returns:
        The pids, in the order shown.
    """
    pids = []
    for row in printed.splitlines():
        fields = row.split()
        if len(fields) != 5 or fields[0].upper() != "TCP":
            continue
        if fields[3] != "LISTENING" or not fields[4].isdigit():
            continue
        if fields[1].rpartition(":")[2] == str(port):
            pids.append(int(fields[4]))
    return pids


def process_program(pid: int) -> str:
    """One process's program, by ``QueryFullProcessImageNameW``.

    Args:
        pid: The process.

    Returns:
        Its full path; empty when it cannot be read.
    """
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return ""
    kernel32 = windll.kernel32
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = ctypes.c_ulong(1024)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(
            handle, 0, buffer, ctypes.byref(size)
        ):
            return ""
        return buffer.value
    finally:
        kernel32.CloseHandle(handle)


def service_detail(data: bytes, base: int, state: int) -> dict:
    """One service as a ``QueryServiceConfigW`` buffer and its state describe it.

    Args:
        data: The buffer's bytes.
        base: The address the buffer sat at, which its pointers count from.
        state: The service's current state, as the manager numbers it.

    Returns:
        ``{"is_present", "image_path", "start_mode", "state",
        "display_name"}``, the start mode and the state in the words
        Win32_Service gives them.

    Raises:
        ValueError: When the buffer is shorter than the configuration or a
            pointer leads outside it.
    """
    if len(data) < ctypes.sizeof(win32.QueryServiceConfig):
        raise ValueError("a service configuration shorter than its structure")
    config = win32.QueryServiceConfig.from_buffer_copy(data)
    return {
        "is_present": True,
        "image_path": win32.utf16_at(data, base, config.lpBinaryPathName),
        "start_mode": REMOTE_DESKTOP_WINDOWS_START_MODES.get(config.dwStartType, ""),
        "state": REMOTE_DESKTOP_WINDOWS_SERVICE_STATES.get(state, "Unknown"),
        "display_name": win32.utf16_at(data, base, config.lpDisplayName),
    }


def read_service(name: str, *, advapi32=None) -> dict:
    """What the service control manager holds of one service.

    Args:
        name: The service's name.
        advapi32: The bound advapi32; None binds the real one.

    Returns:
        ``{"is_present": False}`` when there is no such service, else what
        :func:`service_detail` reads.

    Raises:
        OSError: When the manager or the service cannot be asked.
        ValueError: When the manager's answer cannot be read.
    """
    if advapi32 is None:
        advapi32 = win32.libraries().advapi32
    manager = advapi32.OpenSCManagerW(None, None, win32.SC_MANAGER_CONNECT)
    if not manager:
        raise win32.last_error()
    try:
        service = advapi32.OpenServiceW(
            manager, name, win32.SERVICE_QUERY_CONFIG | win32.SERVICE_QUERY_STATUS
        )
        if not service:
            error = win32.last_error()
            if getattr(error, "winerror", None) == win32.ERROR_SERVICE_DOES_NOT_EXIST:
                return {"is_present": False}
            raise error
        try:
            needed = win32.DWORD(0)
            advapi32.QueryServiceConfigW(service, None, 0, ctypes.byref(needed))
            buffer = ctypes.create_string_buffer(max(needed.value, 1))
            if not advapi32.QueryServiceConfigW(
                service, buffer, len(buffer), ctypes.byref(needed)
            ):
                raise win32.last_error()
            status = win32.ServiceStatus()
            if not advapi32.QueryServiceStatus(service, ctypes.byref(status)):
                raise win32.last_error()
            return service_detail(
                buffer.raw, ctypes.addressof(buffer), status.dwCurrentState
            )
        finally:
            advapi32.CloseServiceHandle(service)
    finally:
        advapi32.CloseServiceHandle(manager)


class RemoteDesktopWindowsApplier:
    """Registers the agent's RustDesk on Windows, and finds and removes a person's copy."""

    def __init__(
        self,
        *,
        kept_dir: str,
        run=None,
        read_service_detail=None,
        processes=None,
        program: str = "",
        program_of=process_program,
        sleep=time.sleep,
        read_entry=uninstall_entry,
        read_file_version=file_version,
        person_folder: str = "",
        join=ntpath.join,
    ):
        """
        Args:
            kept_dir: The module's folder of kept files; the person's
                uninstaller logs beside it.
            run: Runs one command as :func:`subprocess_run.run` does; None
                runs it.
            read_service_detail: Reads one service by its name as
                :func:`read_service` does; None asks the service control
                manager.
            processes: The machine's processes, as
                :class:`WindowsProcessTable` reads them; None reads the
                process table.
            program: The agent's copy; empty is the one under Program Files.
            program_of: Reads one pid's program.
            sleep: Waits a number of seconds.
            read_entry: Called with a folder; the uninstall list's entry of
                the program installed in it, as :func:`conflict.uninstall_entry`.
            read_file_version: Called with a program; its version resource's
                version.
            person_folder: Where a person's RustDesk is looked for; empty is
                ``RustDesk`` under Program Files.
            join: Joins path parts, Windows' way unless told otherwise.
        """
        self.program = program or program_path()
        self._kept_dir = kept_dir
        self._run = run if run is not None else run_command
        self._read_service = (
            read_service_detail if read_service_detail is not None else read_service
        )
        self._processes = processes if processes is not None else WindowsProcessTable()
        self._program_of = program_of
        self._sleep = sleep
        self._read_entry = read_entry
        self._file_version = read_file_version
        self._person_folder_path = person_folder
        self._join = join

    def person_copy(self) -> dict:
        """A RustDesk the person installed under ``Program Files\\RustDesk``.

        Returns:
            ``{folder, version, source}``, the version the uninstall list
            names, else the program's version resource; empty when it is
            not there.
        """
        folder = self._person_folder()
        program = self._join(folder, REMOTE_DESKTOP_WINDOWS_PROGRAM_NAME)
        if not os.path.isfile(program):
            return {}
        version = str(self._read_entry(folder).get("DisplayVersion", "") or "")
        if not version:
            try:
                version = self._file_version(program)
            except OSError:
                version = ""
        return {"folder": folder, "version": version, "source": CONFLICT_SOURCE_APP}

    def remove_person_copy(self, copy: dict, *, log=print) -> None:
        """Run the person's RustDesk's own uninstaller with no window, then delete what it leaves.

        Its uninstaller deletes the service of RustDesk's name, the agent's
        too; the switch's next apply registers the agent's again.

        Args:
            copy: The copy, as :meth:`person_copy` gives it.
            log: Called with a line for each thing done.

        Raises:
            InstallError: When the uninstaller fails.
            OSError: When a leftover cannot be deleted.
        """
        folder = str(copy.get("folder", "") or "")
        if not folder or not is_plain_path(folder):
            return
        program = self._join(folder, REMOTE_DESKTOP_WINDOWS_PROGRAM_NAME)
        entry = self._read_entry(folder)
        if entry:
            run_uninstall(
                entry,
                log_path=self._join(ntpath.dirname(self._kept_dir), "uninstall.log"),
                arguments=REMOTE_DESKTOP_WINDOWS_UNINSTALL_ARGUMENTS,
            )
        elif os.path.isfile(program):
            self._run(
                [program, *REMOTE_DESKTOP_WINDOWS_UNINSTALL_ARGUMENTS],
                is_checked=False,
                timeout_s=REMOTE_DESKTOP_WINDOWS_UNINSTALL_WAIT_S,
            )
        waited = 0.0
        while (
            os.path.isfile(program) and waited < REMOTE_DESKTOP_WINDOWS_UNINSTALL_WAIT_S
        ):
            self._sleep(REMOTE_DESKTOP_POLL_S)
            waited += REMOTE_DESKTOP_POLL_S
        prefix = folder.lower() + "\\"
        self._end(
            [
                pid
                for pid, image, _ in self._rustdesk()
                if image.lower().startswith(prefix)
            ]
        )
        remove_tree(folder)
        for parts in REMOTE_DESKTOP_WINDOWS_PERSON_SHORTCUTS:
            root = os.environ.get(parts[0], "")
            path = self._join(root, *parts[1:]) if root else ""
            if not path or not is_plain_path(path):
                continue
            if os.path.isdir(path):
                remove_tree(path)
            else:
                os.unlink(path)
        key = str(entry.get("key", "") or "")
        if key and not key.startswith("{"):
            self._run(
                ["reg", "delete", UNINSTALL_LIST_KEY_PATH + key, "/f"],
                is_checked=False,
            )
        log(f"remote_desktop: removed the RustDesk in {folder}")

    def _person_folder(self) -> str:
        """Where the publisher's installer puts RustDesk for the whole machine."""
        if self._person_folder_path:
            return self._person_folder_path
        root = (
            os.environ.get("ProgramFiles")
            or REMOTE_DESKTOP_WINDOWS_PROGRAM_FILES_DEFAULT
        )
        return ntpath.join(root, REMOTE_DESKTOP_WINDOWS_PERSON_DIR_NAME)

    def is_copy_present(self) -> bool:
        """Whether the agent's copy is on the machine."""
        return os.path.isfile(self.program)

    def settings_dirs(self, seat_home: str) -> list:
        """Where the service's settings are: LocalService's, whoever is seated.

        Args:
            seat_home: Unused: the service and its session host share one
                folder.

        Returns:
            The one folder.
        """
        root = (
            os.environ.get("SystemRoot") or REMOTE_DESKTOP_WINDOWS_SYSTEM_ROOT_DEFAULT
        )
        return [ntpath.join(root, *REMOTE_DESKTOP_WINDOWS_SETTINGS_PARTS)]

    def is_registered(self) -> bool:
        """Whether the service of RustDesk's name runs the agent's copy."""
        return self._is_own(self._service())

    def is_service_running(self) -> bool:
        """Whether the service of RustDesk's name runs the agent's copy, read
        through sc.exe."""
        config = self._run(
            [SC, "qc", REMOTE_DESKTOP_WINDOWS_SERVICE], is_checked=False
        ).stdout
        if self.program.lower() not in config.lower():
            return False
        state = self._run(
            [SC, "query", REMOTE_DESKTOP_WINDOWS_SERVICE], is_checked=False
        ).stdout
        return bool(RUNNING_PATTERN.search(state))

    def stop_hosts(self) -> None:
        """Stop the service and end every RustDesk host left, viewers aside."""
        self._stop_service()
        self._end(self.host_pids())

    def register(self) -> None:
        """Point the service of RustDesk's name at the agent's copy, creating
        it when there is none.

        Raises:
            subprocess.CalledProcessError: When sc.exe refuses.
        """
        verb = "config" if self._service().get("is_present") else "create"
        self._run(
            [
                SC,
                verb,
                REMOTE_DESKTOP_WINDOWS_SERVICE,
                "binPath=",
                image_path(self.program),
                "start=",
                "auto",
                "obj=",
                "LocalSystem",
                "DisplayName=",
                REMOTE_DESKTOP_WINDOWS_DISPLAY_NAME,
            ]
        )

    def start(self, seat_uid: "int | None") -> None:
        """Start the service.

        Args:
            seat_uid: Unused on Windows: the service starts the session's
                host.

        Raises:
            subprocess.CalledProcessError: When sc.exe refuses.
        """
        self._run([SC, "start", REMOTE_DESKTOP_WINDOWS_SERVICE])

    def unregister(self) -> None:
        """Stop and delete the agent's service, and end its copy.

        Raises:
            subprocess.CalledProcessError: When sc.exe refuses the delete.
        """
        if self._is_own(self._service()):
            self._stop_service()
            self._run([SC, "delete", REMOTE_DESKTOP_WINDOWS_SERVICE])
        self._end(self.copy_pids())

    def copy_pids(self) -> list:
        """The processes of the agent's copy."""
        own = self.program.lower()
        return [pid for pid, program, _ in self._rustdesk() if program.lower() == own]

    def stale_pids(self) -> list:
        """The hosts an upgrade replaced the executable under.

        Windows Installer moves an executable in use into ``Config.Msi``
        until the next restart and gives the new one the build's own time,
        while the image path a process started with still names the old
        path. So the image each
        host really runs is read with ``QueryFullProcessImageName``: a host
        whose image is no longer a file on disk, or lies in ``Config.Msi``,
        runs a replaced program. A person's own RustDesk, installed
        elsewhere, is a file on disk and is left alone.

        Returns:
            Their pids; empty when the copy is not on disk.
        """
        if not os.path.isfile(self.program):
            return []
        stale = []
        for pid, program, command in self._rustdesk():
            if is_viewer_command(command):
                continue
            image = self._program_of(pid) or program
            if image and is_replaced_image(image):
                stale.append(pid)
        return stale

    def host_pids(self) -> list:
        """Every RustDesk process that is not a viewer."""
        return [
            pid
            for pid, _, command in self._rustdesk()
            if not is_viewer_command(command)
        ]

    def listening_programs(self, port: int) -> list:
        """The programs listening on one TCP port, from the socket table.

        Args:
            port: The port.

        Returns:
            Each listener's program; an empty string where it cannot be read.
        """
        pids = []
        for command in (NETSTAT_COMMAND, NETSTAT_V6_COMMAND):
            result = self._run(list(command), is_checked=False, timeout_s=10)
            pids.extend(listening_pids(result.stdout, port))
        return [self._program_of(pid) for pid in dict.fromkeys(pids)]

    def _service(self) -> dict:
        try:
            return self._read_service(REMOTE_DESKTOP_WINDOWS_SERVICE)
        except (OSError, ValueError):
            return {}

    def _is_own(self, service: dict) -> bool:
        return self.program.lower() in str(service.get("image_path", "")).lower()

    def _stop_service(self) -> None:
        self._run([SC, "stop", REMOTE_DESKTOP_WINDOWS_SERVICE], is_checked=False)
        waited = 0.0
        while waited < REMOTE_DESKTOP_STOP_TIMEOUT_S:
            result = self._run(
                [SC, "query", REMOTE_DESKTOP_WINDOWS_SERVICE], is_checked=False
            )
            if not result.is_success or STOPPED_PATTERN.search(result.stdout):
                return
            self._sleep(REMOTE_DESKTOP_POLL_S)
            waited += REMOTE_DESKTOP_POLL_S

    def _rustdesk(self) -> list:
        """Every RustDesk process: ``(pid, program, command line)``, the
        program and the command line the ones it started with."""
        try:
            entries = self._processes.entries()
        except OSError:
            return []
        return [
            (
                entry.pid,
                self._processes.image_path(entry.pid),
                self._processes.command_line(entry.pid),
            )
            for entry in entries
            if entry.pid
            and entry.name.lower().startswith(REMOTE_DESKTOP_WINDOWS_PROCESS_PREFIX)
        ]

    def _end(self, pids: list) -> None:
        if not pids:
            return
        command = [TASKKILL, "/F"]
        for pid in pids:
            command += ["/PID", str(pid)]
        self._run(command, is_checked=False)
