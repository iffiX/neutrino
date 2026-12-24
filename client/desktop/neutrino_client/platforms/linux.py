"""The Linux platform, complete.

The client runs as the person. A CIFS mount and every virtual network are
asked of the client daemon over its socket, the client's one root part,
which mounts under the person's home with their uid and gid. An update
hands its package to the system's package tool under ``pkexec``. Nothing
else here needs root.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import ctypes
import ipaddress
import json
import os
import select
import shutil
import socket
import struct
import subprocess
import threading

try:
    import pwd
except ImportError:  # Windows has no account database module.
    pwd = None

from neutrino_client.constants import (
    CLIENT_AGENT_PROGRAM_DIR_LINUX,
    CLIENT_CLIPBOARD_TIMEOUT_S,
    CLIENT_CONTROL_SOCKET_NAME,
    CLIENT_TRANSPORT_SOCKET_NAME,
    CLIENT_DAEMON_SOCKET_PATH_LINUX,
    CLIENT_EASYTIER_STATE_DIR_LINUX,
    CLIENT_LOCAL_NETWORKS_TIMEOUT_S,
    CLIENT_LOG_DIR_LINUX,
    CLIENT_MOUNT_REQUEST_TIMEOUT_S,
    CLIENT_MOUNT_SHARE_HOST,
    CLIENT_PKEXEC_REFUSAL_EXIT_CODES,
    CLIENT_PROGRAM_LINUX,
    CLIENT_UPDATE_LINUX_COMMANDS,
    CLIENT_UPDATE_RESULT_NAME,
    CLIENT_UPDATE_RUNNER_VERB,
)
from neutrino_client.control.daemon_socket import ask_as_holder
from neutrino_client.core.share_mount import CIFS_HELPER, CIFS_HELPER_PATH
from neutrino_client.exceptions import (
    ClientUpdateError,
    ControlSocketUnavailableError,
    ShareAttachError,
)
from neutrino_client.platforms.base import (
    ClientPlatform,
    ip_json_networks,
    make_private_directory,
    read_share_credentials,
    run_quietly,
    share_parts,
)
from neutrino_client.tailscale.constants import (
    CLIENT_TAILSCALE_LOCAL_RULE_PRIORITY,
    CLIENT_TAILSCALE_SERVICE_LINUX,
    CLIENT_TAILSCALE_SOCKET_PATH_LINUX,
)
from neutrino_client.netbird.constants import (
    CLIENT_NETBIRD_SERVICE_LINUX,
    CLIENT_NETBIRD_SOCKET_DIR_MODE,
    CLIENT_NETBIRD_SOCKET_PATH_LINUX,
)
from neutrino_client.platforms.posix_terminal import PosixRawTerminal

# The program file a process runs, as the kernel names it.
PROC_PROGRAM_PATH = "/proc/{pid}/exe"
# The number of the kernel's ``pidfd_open`` call on amd64, arm64 and armhf.
PIDFD_OPEN_SYSCALL = 434
PROC_MOUNTS_PATH = "/proc/mounts"
# How /proc/mounts spells the characters a mount point may not carry plainly.
PROC_MOUNTS_ESCAPES = (
    ("\\", "\\134"),
    (" ", "\\040"),
    ("\t", "\\011"),
    ("\n", "\\012"),
)
# This person's client directory under the configuration root, and the
# directory its socket sits in under the runtime root.
CONFIG_DIR_NAME = os.path.join("neutrino", "client")
# Where systemd, else dbus, keeps the machine's id; the agent reads the same.
LINUX_MACHINE_ID_PATHS = ("/etc/machine-id", "/var/lib/dbus/machine-id")
SOCKET_DIR_NAME = "neutrino"
# The clipboard tools, each with the variable naming the session it serves.
CLIPBOARD_TOOLS = (
    ("WAYLAND_DISPLAY", ("wl-paste", "--no-newline", "--type", "text")),
    ("DISPLAY", ("xclip", "-selection", "clipboard", "-o")),
)
# The tools that write it, the same way round, each taking the text on its
# standard input.
CLIPBOARD_WRITE_TOOLS = (
    ("WAYLAND_DISPLAY", ("wl-copy", "--type", "text/plain")),
    ("DISPLAY", ("xclip", "-selection", "clipboard", "-i")),
)
# What hands a folder to the desktop's file manager.
XDG_OPEN = "xdg-open"


# What runs the update's package tool as root, on the person's own approval.
PKEXEC = "pkexec"
# The field of the runner's result file that holds the package tool's exit
# status.
RESULT_EXIT_CODE = "exit_code"


def update_command(kind: str, path: str) -> list:
    """What the update runner runs: the family's package tool under pkexec.

    Args:
        kind: ``deb``, ``rpm`` or ``arch``.
        path: The checked package.

    Returns:
        The argument vector, ``pkexec`` first.

    Raises:
        KeyError: For a kind no Linux family installs.
    """
    words = CLIENT_UPDATE_LINUX_COMMANDS[kind]
    return [PKEXEC] + [word.replace("{file}", path) for word in words]


def update_result_path(path: str) -> str:
    """The file beside the package the runner writes its outcome into."""
    return os.path.join(os.path.dirname(path), CLIENT_UPDATE_RESULT_NAME)


def write_update_result(path: str, exit_code: int) -> None:
    """Write the package tool's exit status beside the package.

    Args:
        path: The package.
        exit_code: The tool's exit status, pkexec's own among them.

    Raises:
        OSError: When the file cannot be written.
    """
    with open(update_result_path(path), "w", encoding="utf-8") as stream:
        json.dump({RESULT_EXIT_CODE: int(exit_code)}, stream)


def read_update_result(path: str) -> "int | None":
    """The exit status the runner wrote beside the package.

    Args:
        path: The package.

    Returns:
        The status; None when the runner wrote none.
    """
    try:
        with open(update_result_path(path), "r", encoding="utf-8") as stream:
            value = json.load(stream).get(RESULT_EXIT_CODE)
    except (OSError, ValueError, AttributeError):
        return None
    return value if isinstance(value, int) else None


def update_failure(exit_code: "int | None") -> "ClientUpdateError | None":
    """What an update whose package tool ended so failed with.

    Args:
        exit_code: The status the runner wrote, None for none.

    Returns:
        None for 0; ``update_declined`` for pkexec's own 126 and 127, the
        person declining or not being allowed; ``update_install_failed``
        otherwise.
    """
    if exit_code == 0:
        return None
    if exit_code in CLIENT_PKEXEC_REFUSAL_EXIT_CODES:
        return ClientUpdateError("update_declined")
    return ClientUpdateError(
        "update_install_failed", {"exit_code": -1 if exit_code is None else exit_code}
    )


def _run_ip(words: list):
    """Run ``ip`` with the words given.

    Raises:
        OSError: When ``ip`` cannot run or times out.
    """
    try:
        return run_quietly(
            ["ip", *words], timeout_s=CLIENT_LOCAL_NETWORKS_TIMEOUT_S, encoding="utf-8"
        )
    except subprocess.SubprocessError as error:
        raise OSError(f"ip: {error}") from error


def _rule_network(rule: dict) -> str:
    """The network a rule of ``ip -j rule show`` sends, as ``a.b.c.d/n``."""
    address = ipaddress.ip_address(str(rule["dst"]))
    length = rule.get("dstlen", address.max_prefixlen)
    return str(ipaddress.ip_network(f"{address}/{length}", strict=False))


class LinuxPlatform(ClientPlatform):
    """Linux behind the platform contract."""

    os_name = "linux"

    def config_dir(self) -> str:
        """``~/.config/neutrino/client``, honoring ``XDG_CONFIG_HOME``."""
        root = os.environ.get("XDG_CONFIG_HOME", "") or os.path.join(
            self.home(), ".config"
        )
        return os.path.join(root, CONFIG_DIR_NAME)

    def os_machine_id(self) -> str:
        """The machine id systemd or dbus wrote."""
        for path in LINUX_MACHINE_ID_PATHS:
            try:
                with open(path, "r", encoding="utf-8") as stream:
                    value = stream.read().strip()
            except OSError:
                continue
            if value:
                return value
        return ""

    def agent_program_dir(self) -> str:
        """``/opt/neutrino/agent``."""
        return CLIENT_AGENT_PROGRAM_DIR_LINUX

    def control_socket_path(self) -> str:
        """``$XDG_RUNTIME_DIR/neutrino/client.sock``.

        Raises:
            ControlSocketUnavailableError: When the runtime directory is
                not set.
        """
        runtime_dir = os.environ.get("XDG_RUNTIME_DIR", "")
        if not runtime_dir:
            raise ControlSocketUnavailableError("XDG_RUNTIME_DIR is not set")
        return os.path.join(runtime_dir, SOCKET_DIR_NAME, CLIENT_CONTROL_SOCKET_NAME)

    def transport_listen_path(self) -> str:
        """``$XDG_RUNTIME_DIR/neutrino/transport.sock``.

        Raises:
            ControlSocketUnavailableError: When the runtime directory is
                not set.
        """
        runtime_dir = os.environ.get("XDG_RUNTIME_DIR", "")
        if not runtime_dir:
            raise ControlSocketUnavailableError("XDG_RUNTIME_DIR is not set")
        return os.path.join(runtime_dir, SOCKET_DIR_NAME, CLIENT_TRANSPORT_SOCKET_NAME)

    def read_peer_identity(self, connection) -> dict:
        """The peer's identity, from the kernel's ``SO_PEERCRED``.

        Args:
            connection: The accepted socket.

        Returns:
            ``{"account", "uid", "is_same_user", "is_elevated"}``, root being
            the elevated caller.
        """
        data = connection.getsockopt(
            socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")
        )
        _pid, uid, _gid = struct.unpack("3i", data)
        try:
            account = pwd.getpwuid(uid).pw_name if pwd is not None else str(uid)
        except KeyError:
            account = str(uid)
        return {
            "account": account,
            "uid": uid,
            "is_same_user": uid == os.getuid(),
            "is_elevated": uid == 0,
        }

    def daemon_peer(self, connection) -> dict:
        """A daemon socket's peer, from the kernel's ``SO_PEERCRED``.

        Args:
            connection: The accepted socket.

        Returns:
            ``{"account", "pid", "uid"}``.

        Raises:
            OSError: When the socket carries no credentials.
        """
        data = connection.getsockopt(
            socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")
        )
        pid, uid, _gid = struct.unpack("3i", data)
        try:
            account = pwd.getpwuid(uid).pw_name if pwd is not None else str(uid)
        except KeyError:
            account = str(uid)
        return {"account": account, "pid": pid, "uid": uid}

    def watch_process(self, pid: int) -> "LinuxProcessWatch":
        """A process file descriptor on one running process.

        Args:
            pid: The process id.

        Returns:
            The watch.

        Raises:
            OSError: When the process cannot be opened.
        """
        return LinuxProcessWatch(pid, programs=self.client_programs())

    def client_programs(self) -> list:
        """``/opt/neutrino/client/nclient``, when the package installed it."""
        if os.path.isfile(CLIENT_PROGRAM_LINUX):
            return [CLIENT_PROGRAM_LINUX]
        return []

    def has_mount_tooling(self) -> bool:
        """Whether ``mount.cifs`` is on this machine."""
        return shutil.which(CIFS_HELPER, path=CIFS_HELPER_PATH) is not None

    def attach_share(
        self, *, share_url: str, location: str, credentials_path: str, port: int = 0
    ) -> str:
        """Have the client daemon mount a share of a forward on this machine.

        Args:
            share_url: The share, as ``//127.0.0.1/name``.
            port: The forward's port.
            location: The mount point, a directory under the home.
            credentials_path: The credentials file, read here and sent in
                the request.

        Returns:
            The mount point given.

        Raises:
            ShareAttachError: ``credentials_missing`` with no file; the
                client daemon's own code, ``client_not_holder`` among them;
                ``mount_failed`` when the share names another server or the
                daemon does not answer.
        """
        if not os.path.isfile(credentials_path):
            raise ShareAttachError("credentials_missing")
        host, share = share_parts(share_url)
        if host != CLIENT_MOUNT_SHARE_HOST:
            raise ShareAttachError("mount_failed", detail=f"{host} is not this machine")
        username, password = read_share_credentials(credentials_path)
        self._ask_mount(
            {
                "verb": "mount",
                "share": share,
                "port": int(port),
                "location": _real_location(location),
                "user": username,
                "password": password,
            },
            failure_code="mount_failed",
        )
        return location

    def detach_share(self, *, location: str) -> None:
        """Have the client daemon unmount the share at a location.

        Args:
            location: The mount point.

        Raises:
            ShareAttachError: The client daemon's own code, or
                ``unmount_failed`` when it does not answer.
        """
        self._ask_mount(
            {"verb": "unmount", "location": _real_location(location)},
            failure_code="unmount_failed",
        )

    def is_share_attached(self, *, location: str) -> bool:
        """Whether anything is mounted at a location, read from the kernel.

        Args:
            location: The mount point.

        Returns:
            True when ``/proc/mounts`` names it.
        """
        encoded = location
        for character, escape in PROC_MOUNTS_ESCAPES:
            encoded = encoded.replace(character, escape)
        try:
            with open(PROC_MOUNTS_PATH, "r", encoding="utf-8") as stream:
                lines = stream.readlines()
        except OSError:
            return False
        for line in lines:
            fields = line.split()
            if len(fields) >= 2 and fields[1] == encoded:
                return True
        return False

    def open_folder(self, *, location: str) -> None:
        """Show a folder in the desktop's file manager, through ``xdg-open``.

        Args:
            location: The folder.

        Raises:
            OSError: When ``xdg-open`` cannot be started.
        """
        self.start_on_screen([XDG_OPEN, location])

    def raw_terminal(self) -> PosixRawTerminal:
        """Standard input in raw mode."""
        return PosixRawTerminal()

    def read_clipboard(self) -> str:
        """The text on the clipboard of this person's session.

        ``wl-paste`` on a Wayland session and ``xclip`` on an X one, when
        the tool is installed, else GTK's own clipboard.

        Returns:
            The text; empty when the clipboard holds none.

        Raises:
            OSError: When the tool cannot run or takes too long, or GTK is
                missing or does not answer in time.
        """
        for variable, tool in CLIPBOARD_TOOLS:
            if os.environ.get(variable) and shutil.which(tool[0]):
                try:
                    result = run_quietly(
                        list(tool),
                        timeout_s=CLIENT_CLIPBOARD_TIMEOUT_S,
                        encoding="utf-8",
                    )
                except subprocess.SubprocessError as error:
                    raise OSError(f"{tool[0]}: {error}") from error
                # Both tools end non-zero on a clipboard that holds no text.
                if result.returncode != 0:
                    return ""
                return result.stdout or ""
        return gtk_clipboard_text(CLIENT_CLIPBOARD_TIMEOUT_S)

    def write_clipboard(self, text: str) -> None:
        """Put text on the clipboard of this person's session.

        ``wl-copy`` on a Wayland session and ``xclip`` on an X one, when the
        tool is installed, else GTK's own clipboard.

        Args:
            text: The text.

        Raises:
            OSError: When the tool cannot run, fails or takes too long, or
                GTK is missing or does not answer in time.
        """
        for variable, tool in CLIPBOARD_WRITE_TOOLS:
            if os.environ.get(variable) and shutil.which(tool[0]):
                try:
                    result = run_quietly(
                        list(tool),
                        input=text,
                        timeout_s=CLIENT_CLIPBOARD_TIMEOUT_S,
                        encoding="utf-8",
                    )
                except subprocess.SubprocessError as error:
                    raise OSError(f"{tool[0]}: {error}") from error
                if result.returncode != 0:
                    detail = (result.stderr or "").strip()[:200]
                    raise OSError(f"{tool[0]}: {detail}")
                return
        gtk_set_clipboard_text(text, CLIENT_CLIPBOARD_TIMEOUT_S)

    def local_networks(self) -> list:
        """The networks this machine holds an address in, as ``ip`` names them.

        Returns:
            Each network as ``a.b.c.d/n`` or an IPv6 prefix; empty when
            ``ip`` does not answer.
        """
        try:
            result = run_quietly(
                ["ip", "-j", "address", "show", "up"],
                timeout_s=CLIENT_LOCAL_NETWORKS_TIMEOUT_S,
                encoding="utf-8",
            )
        except (OSError, subprocess.SubprocessError):
            return []
        return ip_json_networks(result.stdout)

    def client_daemon_address(self) -> str:
        """``/run/neutrino/client/daemon.sock``."""
        return CLIENT_DAEMON_SOCKET_PATH_LINUX

    def netbird_daemon_address(self) -> str:
        """``unix:///run/neutrino/client/netbird/netbird.sock``."""
        return "unix://" + CLIENT_NETBIRD_SOCKET_PATH_LINUX

    def secure_netbird_socket_dir(self) -> None:
        """Make ``/run/neutrino/client/netbird``, mode 0700."""
        make_private_directory(
            os.path.dirname(CLIENT_NETBIRD_SOCKET_PATH_LINUX),
            CLIENT_NETBIRD_SOCKET_DIR_MODE,
        )

    def netbird_service_commands(self, is_on: bool) -> list:
        """``systemctl start``, or ``systemctl disable --now``, without waiting."""
        if is_on:
            return [["systemctl", "start", "--no-block", CLIENT_NETBIRD_SERVICE_LINUX]]
        return [
            [
                "systemctl",
                "disable",
                "--now",
                "--no-block",
                CLIENT_NETBIRD_SERVICE_LINUX,
            ]
        ]

    def tailscale_socket_address(self) -> str:
        """``/run/neutrino/client/tailscaled.sock``."""
        return CLIENT_TAILSCALE_SOCKET_PATH_LINUX

    def tailscale_service_commands(self, is_on: bool) -> list:
        """``systemctl start``, or ``systemctl disable --now``, without waiting."""
        if is_on:
            return [
                ["systemctl", "start", "--no-block", CLIENT_TAILSCALE_SERVICE_LINUX]
            ]
        return [
            [
                "systemctl",
                "disable",
                "--now",
                "--no-block",
                CLIENT_TAILSCALE_SERVICE_LINUX,
            ]
        ]

    def keep_tailscale_networks_local(self, networks: list) -> None:
        """One rule per network to the main table, ahead of tailscaled's table 52.

        Args:
            networks: The networks, as ``a.b.c.d/n`` or IPv6 prefixes; the
                rules of the networks kept before and not named are deleted.

        Raises:
            OSError: When ``ip`` cannot run or a rule cannot be added.
        """
        wanted = {str(ipaddress.ip_network(text, strict=False)) for text in networks}
        held = set()
        for family in ("-4", "-6"):
            listed = _run_ip([family, "-j", "rule", "show"])
            try:
                rules = json.loads(listed.stdout or "[]")
            except ValueError:
                rules = []
            for rule in rules if isinstance(rules, list) else []:
                if (
                    isinstance(rule, dict)
                    and rule.get("priority") == CLIENT_TAILSCALE_LOCAL_RULE_PRIORITY
                    and rule.get("dst")
                ):
                    held.add(_rule_network(rule))
        priority = str(CLIENT_TAILSCALE_LOCAL_RULE_PRIORITY)
        for network in sorted(held - wanted):
            _run_ip(["rule", "del", "pref", priority, "to", network, "table", "main"])
        for network in sorted(wanted - held):
            result = _run_ip(
                ["rule", "add", "pref", priority, "to", network, "table", "main"]
            )
            if result.returncode != 0:
                raise OSError(f"ip rule add: {(result.stderr or '').strip()[:200]}")

    def easytier_state_dir(self) -> str:
        """``/var/lib/neutrino/client/easytier``."""
        return CLIENT_EASYTIER_STATE_DIR_LINUX

    def easytier_log_dir(self) -> str:
        """``/var/log/neutrino/client``."""
        return CLIENT_LOG_DIR_LINUX

    def share_mount_dir(self) -> str:
        """``/run/neutrino/client``, the directory of the daemon's socket."""
        return os.path.dirname(CLIENT_DAEMON_SOCKET_PATH_LINUX)

    def install_update(self, path: str, *, kind: str) -> None:
        """Hand the package to the update runner and wait for it.

        The runner, ``nclient update-runner`` in a process group of its own,
        runs the family's package tool under ``pkexec`` and writes its exit
        status beside the package; the package's scripts end this resident,
        and the runner starts the new client after a 0.

        Args:
            path: The checked package.
            kind: ``deb``, ``rpm`` or ``arch``.

        Raises:
            ClientUpdateError: ``update_pkexec_missing`` with no ``pkexec``,
                ``update_declined`` or ``update_install_failed {exit_code}``
                as the runner's result says.
        """
        if shutil.which(PKEXEC) is None:
            raise ClientUpdateError("update_pkexec_missing")
        try:
            runner = subprocess.Popen(
                [
                    CLIENT_PROGRAM_LINUX,
                    CLIENT_UPDATE_RUNNER_VERB,
                    "--kind",
                    kind,
                    "--file",
                    path,
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError:
            raise ClientUpdateError("update_install_failed", {"exit_code": -1})
        status = runner.wait()
        written = read_update_result(path)
        failure = update_failure(status if written is None else written)
        if failure is not None:
            raise failure

    def _ask_mount(self, request: dict, *, failure_code: str) -> None:
        """Send the client daemon a mount request and raise its refusal.

        Raises:
            ShareAttachError: The daemon's code with its detail, or
                ``failure_code`` when it does not answer.
        """
        try:
            answer = ask_as_holder(
                self.client_daemon_address(),
                request,
                timeout_s=CLIENT_MOUNT_REQUEST_TIMEOUT_S,
            )
        except (OSError, ValueError) as error:
            raise ShareAttachError(
                failure_code, detail=f"the client daemon: {error}"[:200]
            )
        code = answer.get("code")
        if isinstance(code, str) and code:
            params = answer.get("params")
            detail = params.get("detail", "") if isinstance(params, dict) else ""
            raise ShareAttachError(code, detail=str(detail)[:200])


def _real_location(location: str) -> str:
    """A mount point as the client daemon walks it: its folder's real path, then its own name."""
    folder, name = os.path.split(os.path.abspath(location))
    return os.path.join(os.path.realpath(folder), name)


def gtk_clipboard_text(timeout_s: float) -> str:
    """The clipboard's text as GTK reads it, asked on GTK's own main loop.

    Args:
        timeout_s: How long the main loop is given to answer.

    Returns:
        The text; empty when the clipboard holds none.

    Raises:
        OSError: When GTK cannot be loaded.
        TimeoutError: When no main loop answers in time.
    """
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk, GLib, Gtk
    except (ImportError, ValueError) as error:
        raise OSError(f"no clipboard tool and no GTK here: {error}") from error
    answer = {"text": ""}
    done = threading.Event()

    def received(_clipboard, text) -> None:
        answer["text"] = text or ""
        done.set()

    def ask() -> bool:
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).request_text(received)
        return False

    GLib.idle_add(ask)
    if not done.wait(timeout_s):
        raise TimeoutError("the clipboard did not answer")
    return answer["text"]


def gtk_set_clipboard_text(text: str, timeout_s: float) -> None:
    """Put text on the clipboard through GTK, on GTK's own main loop.

    Args:
        text: The text.
        timeout_s: How long the main loop is given to take it.

    Raises:
        OSError: When GTK cannot be loaded.
        TimeoutError: When no main loop answers in time.
    """
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk, GLib, Gtk
    except (ImportError, ValueError) as error:
        raise OSError(f"no clipboard tool and no GTK here: {error}") from error
    done = threading.Event()

    def put() -> bool:
        clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        clipboard.set_text(text, -1)
        clipboard.store()
        done.set()
        return False

    GLib.idle_add(put)
    if not done.wait(timeout_s):
        raise TimeoutError("the clipboard did not answer")


def open_process_descriptor(pid: int) -> int:
    """A process file descriptor on one process, from the kernel's ``pidfd_open``.

    Args:
        pid: The process id.

    Returns:
        The descriptor, closed on exec.

    Raises:
        OSError: When the process does not run, or the kernel has no
            ``pidfd_open``.
    """
    opener = getattr(os, "pidfd_open", None)
    if opener is not None:
        return opener(pid)
    libc = ctypes.CDLL(None, use_errno=True)
    descriptor = libc.syscall(PIDFD_OPEN_SYSCALL, pid, 0)
    if descriptor < 0:
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number))
    return descriptor


class LinuxProcessWatch:
    """One process the daemon waits on, through a process file descriptor."""

    def __init__(self, pid: int, *, programs=()):
        """
        Args:
            pid: The process id.
            programs: The installed client's program files.

        Raises:
            OSError: When the process does not run, or the kernel opens no
                process file descriptor.
        """
        self._pid = pid
        self._programs = tuple(programs)
        self._fd: "int | None" = open_process_descriptor(pid)

    def is_running(self) -> bool:
        """Whether the process has not ended.

        Returns:
            True while it runs.
        """
        if self._fd is None:
            return False
        readable, _, _ = select.select([self._fd], [], [], 0)
        return not readable

    def is_client_program(self) -> bool:
        """Whether the process runs one of the installed client's program files.

        The file is read through ``/proc/<pid>/exe``, the program the kernel
        started, whatever path the process names for it.

        Returns:
            True when it is the same file as one of the programs.
        """
        if self._pid is None:
            return False
        try:
            running = os.stat(PROC_PROGRAM_PATH.format(pid=self._pid))
        except OSError:
            return False
        for program in self._programs:
            try:
                if os.path.samestat(running, os.stat(program)):
                    return True
            except OSError:
                continue
        return False

    def close(self) -> None:
        """Let the descriptor go. Idempotent."""
        fd = self._fd
        self._fd = None
        self._pid = None
        if fd is not None:
            os.close(fd)
