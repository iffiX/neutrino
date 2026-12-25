"""The macOS platform behind the contract.

The client runs as the person and asks the system to mount an SMB share as
a network volume, the one the Finder's Connect to Server makes: ``osascript``
runs ``mount volume`` with the script on its standard input, so the
password is on no argument vector, and the system picks the mount point
under ``/Volumes``, read back from the mount table. The place the person
chose, a directory under the home, is made a symbolic link to that volume,
and removed at the unmount; ``diskutil unmount`` ejects the volume. The control channel is a
Unix socket in the person's client directory, whose peer identity comes
from the kernel's ``LOCAL_PEERCRED``. Every virtual network is asked of the
client daemon over its socket, which needs no administrator.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import ctypes
import ctypes.util
import ipaddress
import os
import re
import select
import shutil
import struct
import subprocess
import urllib.parse

try:
    import pwd
except ImportError:  # Windows has no account database module.
    pwd = None

from neutrino_client import bundled
from neutrino_client.constants import (
    CLIENT_AGENT_PROGRAM_DIR_DARWIN,
    CLIENT_CLIPBOARD_TIMEOUT_S,
    CLIENT_CONTROL_SOCKET_NAME,
    CLIENT_DAEMON_SOCKET_PATH_DARWIN,
    CLIENT_EASYTIER_STATE_DIR_DARWIN,
    CLIENT_LAUNCHD_DAEMONS_DIR,
    CLIENT_LOCAL_NETWORKS_TIMEOUT_S,
    CLIENT_LOG_DIR_DARWIN,
    CLIENT_PROGRAM_DARWIN,
    CLIENT_TRANSPORT_SOCKET_NAME,
    CLIENT_UPDATE_OPEN_DARWIN,
)
from neutrino_client.exceptions import ClientUpdateError, ShareAttachError
from neutrino_client.tailscale.constants import (
    CLIENT_TAILSCALE_LAUNCHD_LABEL,
    CLIENT_TAILSCALE_SOCKET_PATH_DARWIN,
)
from neutrino_client.netbird.constants import (
    CLIENT_NETBIRD_LAUNCHD_LABEL,
    CLIENT_NETBIRD_SOCKET_DIR_MODE,
    CLIENT_NETBIRD_SOCKET_PATH_DARWIN,
)
from neutrino_client.platforms.base import (
    ClientPlatform,
    ifconfig_broadcast_addresses,
    ifconfig_interfaces,
    make_private_directory,
    netstat_routes,
    read_share_credentials,
    run_quietly,
    share_parts,
)
from neutrino_client.platforms.posix_terminal import PosixRawTerminal
from neutrino_client.words import language_for_tag

DARWIN_CONFIG_DIR = os.path.join("Library", "Application Support", "Neutrino", "client")
DARWIN_LOG_DIR = os.path.join("Library", "Logs", "Neutrino", "client")

# The socket option level and name for the peer's credentials, and the
# ``struct xucred`` it answers with: a version, the uid, then the groups.
SOL_LOCAL = 0
LOCAL_PEERCRED = 0x0001
LOCAL_PEERPID = 0x0002
XUCRED_FORMAT = "II"
XUCRED_SIZE = 76
# The library that names a process's program file, and the most its path
# may be, ``PROC_PIDPATHINFO_MAXSIZE``.
PROCESS_LIBRARY = "proc"
PROCESS_PATH_LIMIT_BYTES = 4096

MOUNT_SCRIPT_COMMAND = ["osascript", "-"]
# The script waits on the system's own dialogs; one killed under a dialog
# leaves NetAuthSysAgent unable to mount until it restarts.
MOUNT_SCRIPT_TIMEOUT_S = 600
UNMOUNT_TOOL = "diskutil"
UNMOUNT_TIMEOUT_S = 60
# What osascript prints for each way ``mount volume`` refuses, in the order
# they are told apart; the first found names the refusal. Anything else is
# ``mount_failed`` with osascript's own words.
MOUNT_VOLUME_REFUSALS = (
    # afpUserNotAuth: the server refused the username or password.
    ("(-5023)", "share_login_rejected"),
    # afpAccessDenied: this login may not use the share.
    ("(-5000)", "share_access_denied"),
    # afpMiscErr, after the system's alert: the server has no share by this name.
    ("(-5014)", "share_not_found"),
    # fnfErr: the server has no share by this name.
    ("(-43)", "share_not_found"),
    # ioErr: the server did not answer.
    ("(-36)", "share_unreachable"),
    ("Connection failed", "share_unreachable"),
    # userCanceledErr: the person dismissed the system's dialog.
    ("(-128)", "mount_not_authorized"),
)
# What stands in for the password in any words passed on.
PASSWORD_MASK = "***"
MOUNT_TABLE_TOOL = "mount"
MOUNT_TABLE_TIMEOUT_S = 10
# How ``mount`` prints one line: ``//alice@hub/media on /Volumes/media
# (smbfs, nodev, nosuid, mounted by alice)``.
MOUNT_TABLE_LINE = re.compile(
    r"^(?P<source>.+?) on (?P<location>.+) \((?P<options>[^()]*)\)$"
)
# The source of an SMB line: ``//[user[:password]@]host/share``.
MOUNT_TABLE_SMB_SOURCE = re.compile(r"^//(?:[^@/]*@)?(?P<host>[^/]+)/(?P<share>.+)$")

LANGUAGE_COMMAND = ["defaults", "read", "-g", "AppleLanguages"]
LANGUAGE_TIMEOUT_S = 5
# The first quoted entry of the array ``defaults`` prints.
LANGUAGE_ENTRY = re.compile(r'"([^"]+)"')

# The platform UUID the firmware reports; the agent reads the same.
MACHINE_ID_COMMAND = ["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"]
MACHINE_ID_TIMEOUT_S = 10
MACHINE_ID_ENTRY = re.compile(r'"IOPlatformUUID"\s*=\s*"([^"]+)"')

OPEN_TOOL = "open"
OPEN_TIMEOUT_S = 10

IFCONFIG_TOOL = "/sbin/ifconfig"
IFCONFIG_TIMEOUT_S = 10
ROUTES_COMMAND = ["/usr/sbin/netstat", "-rn", "-f", "inet"]

PASTE_TOOL = "pbpaste"
COPY_TOOL = "pbcopy"


def mount_volume_script(*, host: str, share: str, username: str, password: str) -> str:
    """The AppleScript that asks the system to mount a share as a volume.

    Args:
        host: The server, with ``:<port>`` after it for a port of its own.
        share: The share's name.
        username: The share's own username; empty mounts as a guest.
        password: The share's own password.

    Returns:
        One ``mount volume`` line.
    """
    login = f"{urllib.parse.quote(username, safe='')}@" if username else ""
    url = f"smb://{login}{host}/{urllib.parse.quote(share, safe='')}"
    script = f"mount volume {_applescript_text(url)}"
    if username:
        script += f" as user name {_applescript_text(username)}"
    return script + f" with password {_applescript_text(password)}\n"


def _mount_volume_refusal(output: str) -> str:
    """The typed refusal osascript's words name, ``mount_failed`` for none."""
    lowered = output.lower()
    for phrase, code in MOUNT_VOLUME_REFUSALS:
        if phrase.lower() in lowered:
            return code
    return "mount_failed"


def _applescript_text(value: str) -> str:
    """A value as an AppleScript string literal."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _without_password(text: str, password: str) -> str:
    """Words to pass on, the password masked wherever it appears."""
    if not password:
        return text
    return text.replace(password, PASSWORD_MASK)


class DarwinPlatform(ClientPlatform):
    """macOS behind the platform contract."""

    os_name = "darwin"
    mount_location_shape = "path"

    def config_dir(self) -> str:
        """``~/Library/Application Support/Neutrino/client``."""
        return os.path.join(self.home(), DARWIN_CONFIG_DIR)

    def log_dir(self) -> str:
        """``~/Library/Logs/Neutrino/client``."""
        return os.path.join(self.home(), DARWIN_LOG_DIR)

    def os_machine_id(self) -> str:
        """The platform UUID the firmware reports."""
        try:
            result = run_quietly(MACHINE_ID_COMMAND, timeout_s=MACHINE_ID_TIMEOUT_S)
        except (OSError, subprocess.SubprocessError):
            return ""
        found = MACHINE_ID_ENTRY.search(result.stdout or "")
        return found.group(1) if result.returncode == 0 and found else ""

    def agent_program_dir(self) -> str:
        """``/Library/Application Support/Neutrino/agent/app``."""
        return CLIENT_AGENT_PROGRAM_DIR_DARWIN

    def system_language(self) -> str:
        """The first of the languages this account prefers, as set in
        System Settings.

        Returns:
            One of ``CLIENT_LANGUAGES``; the environment's locale where
            ``defaults`` cannot be asked.
        """
        try:
            result = run_quietly(LANGUAGE_COMMAND, timeout_s=LANGUAGE_TIMEOUT_S)
        except (OSError, subprocess.SubprocessError):
            return super().system_language()
        found = LANGUAGE_ENTRY.search(result.stdout or "")
        if result.returncode != 0 or found is None:
            return super().system_language()
        return language_for_tag(found.group(1))

    def control_socket_path(self) -> str:
        """``~/Library/Application Support/Neutrino/client/client.sock``."""
        return os.path.join(self.config_dir(), CLIENT_CONTROL_SOCKET_NAME)

    def transport_listen_path(self) -> str:
        """``~/Library/Application Support/Neutrino/client/transport.sock``."""
        return os.path.join(self.config_dir(), CLIENT_TRANSPORT_SOCKET_NAME)

    def read_peer_identity(self, connection) -> dict:
        """The peer's identity, from the kernel's ``LOCAL_PEERCRED``.

        Args:
            connection: The accepted socket.

        Returns:
            ``{"account", "uid", "is_same_user", "is_elevated"}``, root being
            the elevated caller.
        """
        data = connection.getsockopt(SOL_LOCAL, LOCAL_PEERCRED, XUCRED_SIZE)
        _version, uid = struct.unpack_from(XUCRED_FORMAT, data)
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
        """A daemon socket's peer, from ``LOCAL_PEERCRED`` and ``LOCAL_PEERPID``.

        Args:
            connection: The accepted socket.

        Returns:
            ``{"account", "pid", "uid"}``.

        Raises:
            OSError: When the socket carries no credentials.
        """
        identity = self.read_peer_identity(connection)
        pid = connection.getsockopt(SOL_LOCAL, LOCAL_PEERPID)
        return {"account": identity["account"], "pid": pid, "uid": identity["uid"]}

    def watch_process(self, pid: int) -> "DarwinProcessWatch":
        """A kqueue watch on one running process's exit.

        Args:
            pid: The process id.

        Returns:
            The watch.

        Raises:
            OSError: When the process does not run.
        """
        return DarwinProcessWatch(pid, programs=self.client_programs())

    def client_programs(self) -> list:
        """``nclient`` in the app bundle's ``Contents/MacOS``, when it is there."""
        program = os.path.join(bundled.package_parent_dir(), CLIENT_PROGRAM_DARWIN)
        return [program] if os.path.isfile(program) else []

    def validate_mount_location(self, *, location: str) -> "dict | None":
        """Judge a place: an absolute path under the home.

        Args:
            location: The proposed place.

        Returns:
            None when it is one, ``mountpoint_invalid`` otherwise.
        """
        if not location or not os.path.isabs(location):
            return {"code": "mountpoint_invalid", "params": {}}
        home = os.path.realpath(self.home())
        parent = os.path.realpath(os.path.dirname(os.path.normpath(location)))
        if parent != home and not parent.startswith(home + os.sep):
            return {"code": "mountpoint_invalid", "params": {}}
        return None

    def prepare_mount_location(self, *, location: str) -> "dict | None":
        """Have a place ready to become a link to the volume.

        Its parent is made; the place itself must be free, an empty
        directory, or a link this client made, which a mount replaces.

        Args:
            location: The place.

        Returns:
            None when it is ready, otherwise the typed refusal.
        """
        if not location:
            return None
        if os.path.islink(location):
            return None
        if os.path.exists(location):
            if not os.path.isdir(location):
                return {"code": "mountpoint_not_empty", "params": {}}
            try:
                if os.listdir(location):
                    return {"code": "mountpoint_not_empty", "params": {}}
            except OSError:
                return {"code": "fs_refused", "params": {}}
            return None
        try:
            self.make_directory(path=os.path.dirname(location))
        except OSError:
            return {"code": "fs_refused", "params": {}}
        return None

    def has_mount_tooling(self) -> bool:
        """Whether ``osascript`` is on this machine."""
        return shutil.which(MOUNT_SCRIPT_COMMAND[0]) is not None

    def attach_share(
        self, *, share_url: str, location: str, credentials_path: str, port: int = 0
    ) -> str:
        """Ask the system to mount an SMB share as a network volume.

        The script goes to ``osascript`` on its standard input. A share the
        mount table already lists for the same host, port and share is
        taken as mounted where it is.

        Args:
            share_url: The share, as ``//host/name``.
            port: The port the server answers SMB on; 0 for its own.
            location: The place, made a symbolic link to the volume.
            credentials_path: The credentials file.

        Returns:
            The place.

        Raises:
            ShareAttachError: ``credentials_missing`` without the file; the
                refusal osascript's words name, ``share_login_rejected`` for
                a wrong username or password among them; ``mount_timed_out``
                when the script does not finish in time; ``mount_failed``
                with osascript's own words, the password masked, for
                anything else.
        """
        host, share = share_parts(share_url)
        if not host or not share:
            raise ShareAttachError("mount_failed", detail="unreadable share url")
        if not os.path.isfile(credentials_path):
            raise ShareAttachError("credentials_missing")
        if port:
            host = f"{host}:{int(port)}"
        mounted = self._volume_location(host, share)
        if mounted:
            return self._link_place(location, mounted)
        username, password = read_share_credentials(credentials_path)
        script = mount_volume_script(
            host=host, share=share, username=username, password=password
        )
        try:
            result = run_quietly(
                MOUNT_SCRIPT_COMMAND,
                input=script,
                timeout_s=MOUNT_SCRIPT_TIMEOUT_S,
                encoding="utf-8",
            )
        except subprocess.TimeoutExpired:
            raise ShareAttachError("mount_timed_out")
        except (OSError, subprocess.SubprocessError) as error:
            detail = _without_password(str(error), password)[:200]
            raise ShareAttachError("mount_failed", detail=detail)
        if result.returncode != 0:
            output = _without_password(result.stderr or result.stdout or "", password)
            raise ShareAttachError(
                _mount_volume_refusal(output), detail=output.strip()[-200:]
            )
        mounted = self._volume_location(host, share)
        if not mounted:
            raise ShareAttachError(
                "mount_failed", detail=f"//{host}/{share} is not in the mount table"
            )
        return self._link_place(location, mounted)

    def detach_share(self, *, location: str) -> None:
        """Eject the volume a place links to with ``diskutil unmount``, and
        remove the link.

        Args:
            location: The place, or a mount point itself.

        Raises:
            ShareAttachError: ``unmount_failed`` with the tool's own words.
        """
        volume = _linked_volume(location)
        try:
            result = run_quietly(
                [UNMOUNT_TOOL, "unmount", volume], timeout_s=UNMOUNT_TIMEOUT_S
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ShareAttachError("unmount_failed", detail=str(error)[:200])
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()[-200:]
            raise ShareAttachError("unmount_failed", detail=detail)
        if os.path.islink(location):
            try:
                os.unlink(location)
            except OSError:
                pass

    def is_share_attached(self, *, location: str) -> bool:
        """Whether a place links to a volume the mount table lists.

        Args:
            location: The place, or a mount point itself.

        Returns:
            True when the mount table names what it stands for.
        """
        if not location:
            return False
        volume = _linked_volume(location)
        for _source, mounted_at, _options in self._mount_table():
            if mounted_at == volume:
                return True
        return False

    def open_url(self, url: str) -> None:
        """Open a link with ``open``, which hands it to the default browser.

        Args:
            url: The link.
        """
        try:
            run_quietly([OPEN_TOOL, url], timeout_s=OPEN_TIMEOUT_S)
        except (OSError, subprocess.SubprocessError):
            super().open_url(url)

    def install_update(self, path: str, *, kind: str) -> None:
        """Hand the ``.pkg`` to Installer, and wait until Installer ends.

        Installer asks for the administrator's password; the package's
        preinstall asks this client to quit, and its postinstall opens the
        new one for the person at the screen.

        Args:
            path: The checked package.
            kind: ``macos``.

        Raises:
            ClientUpdateError: ``update_install_failed {exit_code}`` when the
                package cannot be handed to Installer.
        """
        argv = [word.replace("{file}", path) for word in CLIENT_UPDATE_OPEN_DARWIN]
        try:
            exit_code = subprocess.run(
                argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).returncode
        except OSError:
            exit_code = -1
        if exit_code != 0:
            raise ClientUpdateError("update_install_failed", {"exit_code": exit_code})

    def open_folder(self, *, location: str) -> None:
        """Show a folder in the Finder, through ``open``.

        Args:
            location: The folder.

        Raises:
            OSError: When ``open`` cannot run, fails, or takes too long.
        """
        try:
            result = run_quietly([OPEN_TOOL, location], timeout_s=OPEN_TIMEOUT_S)
        except subprocess.SubprocessError as error:
            raise OSError(f"open did not finish: {error}") from error
        if result.returncode != 0:
            raise OSError(f"open failed: {(result.stderr or '').strip()}")

    def read_clipboard(self) -> str:
        """The text on the clipboard, from ``pbpaste``.

        Returns:
            The text; empty when the clipboard holds none.

        Raises:
            OSError: When ``pbpaste`` cannot run, fails, or takes too long.
        """
        try:
            result = run_quietly(
                [PASTE_TOOL], timeout_s=CLIENT_CLIPBOARD_TIMEOUT_S, encoding="utf-8"
            )
        except subprocess.SubprocessError as error:
            raise OSError(f"{PASTE_TOOL}: {error}") from error
        if result.returncode != 0:
            raise OSError(f"{PASTE_TOOL}: {(result.stderr or '').strip()[:200]}")
        return result.stdout or ""

    def write_clipboard(self, text: str) -> None:
        """Put text on the clipboard with ``pbcopy``.

        Args:
            text: The text.

        Raises:
            OSError: When ``pbcopy`` cannot run, fails, or takes too long.
        """
        try:
            result = run_quietly(
                [COPY_TOOL],
                input=text,
                timeout_s=CLIENT_CLIPBOARD_TIMEOUT_S,
                encoding="utf-8",
            )
        except subprocess.SubprocessError as error:
            raise OSError(f"{COPY_TOOL}: {error}") from error
        if result.returncode != 0:
            raise OSError(f"{COPY_TOOL}: {(result.stderr or '').strip()[:200]}")

    def raw_terminal(self) -> PosixRawTerminal:
        """Standard input in raw mode."""
        return PosixRawTerminal()

    def local_interfaces(self) -> list:
        """The networks this machine holds an address in, as ``ifconfig`` names them.

        Returns:
            ``{"network", "name"}`` for each network once, with its
            interface; empty when ``ifconfig`` does not answer.
        """
        try:
            result = run_quietly(
                ["/sbin/ifconfig"],
                timeout_s=CLIENT_LOCAL_NETWORKS_TIMEOUT_S,
                encoding="utf-8",
            )
        except (OSError, subprocess.SubprocessError):
            return []
        return ifconfig_interfaces(result.stdout)

    def restore_interface_routes(self) -> list:
        """Add back a missing route to each network a broadcast interface sits in.

        The address is set again with its own mask, and the system adds its
        route with it. A network the table holds a route to, on any
        interface, is left as it is.

        Returns:
            Each route added, as ``<network> on <interface>``.
        """
        try:
            addresses = run_quietly(
                [IFCONFIG_TOOL], timeout_s=IFCONFIG_TIMEOUT_S, encoding="utf-8"
            )
            table = run_quietly(
                ROUTES_COMMAND, timeout_s=IFCONFIG_TIMEOUT_S, encoding="utf-8"
            )
        except (OSError, subprocess.SubprocessError):
            return []
        if table.returncode != 0:
            return []
        routed = netstat_routes(table.stdout)
        added = []
        for interface, address in ifconfig_broadcast_addresses(addresses.stdout):
            held = ipaddress.ip_interface(address)
            if str(held.network) in routed:
                continue
            command = [IFCONFIG_TOOL, interface, "alias", str(held.ip)]
            command += ["netmask", str(held.netmask)]
            try:
                done = run_quietly(command, timeout_s=IFCONFIG_TIMEOUT_S)
            except (OSError, subprocess.SubprocessError):
                continue
            if done.returncode == 0:
                routed.add(str(held.network))
                added.append(f"{held.network} on {interface}")
        return added

    def client_daemon_address(self) -> str:
        """``/var/run/neutrino/client/daemon.sock``."""
        return CLIENT_DAEMON_SOCKET_PATH_DARWIN

    def netbird_daemon_address(self) -> str:
        """``unix:///var/run/neutrino/client/netbird/netbird.sock``."""
        return "unix://" + CLIENT_NETBIRD_SOCKET_PATH_DARWIN

    def secure_netbird_socket_dir(self) -> None:
        """Make ``/var/run/neutrino/client/netbird``, mode 0700."""
        make_private_directory(
            os.path.dirname(CLIENT_NETBIRD_SOCKET_PATH_DARWIN),
            CLIENT_NETBIRD_SOCKET_DIR_MODE,
        )

    def netbird_service_commands(self, is_on: bool) -> list:
        """The LaunchDaemon loaded and ``launchctl kickstart``, or ``launchctl bootout``."""
        target = "system/" + CLIENT_NETBIRD_LAUNCHD_LABEL
        if is_on:
            plist = f"{CLIENT_LAUNCHD_DAEMONS_DIR}/{CLIENT_NETBIRD_LAUNCHD_LABEL}.plist"
            return [
                ["launchctl", "bootstrap", "system", plist],
                ["launchctl", "kickstart", target],
            ]
        return [["launchctl", "bootout", target]]

    def tailscale_socket_address(self) -> str:
        """``/var/run/neutrino/client/tailscaled.sock``."""
        return CLIENT_TAILSCALE_SOCKET_PATH_DARWIN

    def tailscale_service_commands(self, is_on: bool) -> list:
        """The LaunchDaemon loaded and ``launchctl kickstart``, or ``launchctl bootout``."""
        target = "system/" + CLIENT_TAILSCALE_LAUNCHD_LABEL
        if is_on:
            plist = (
                f"{CLIENT_LAUNCHD_DAEMONS_DIR}/{CLIENT_TAILSCALE_LAUNCHD_LABEL}.plist"
            )
            return [
                ["launchctl", "bootstrap", "system", plist],
                ["launchctl", "kickstart", target],
            ]
        return [["launchctl", "bootout", target]]

    def easytier_state_dir(self) -> str:
        """``/Library/Application Support/Neutrino/client/state/easytier``."""
        return CLIENT_EASYTIER_STATE_DIR_DARWIN

    def easytier_log_dir(self) -> str:
        """``/Library/Logs/Neutrino/client``."""
        return CLIENT_LOG_DIR_DARWIN

    def _link_place(self, location: str, volume: str) -> str:
        """Make a place a symbolic link to a volume, replacing an empty
        directory or an older link there.

        Returns:
            The place; the volume itself when no place is given.

        Raises:
            ShareAttachError: ``mountpoint_not_empty`` when the place holds
                anything else.
        """
        if not location:
            return volume
        try:
            if os.path.islink(location):
                os.unlink(location)
            elif os.path.isdir(location):
                os.rmdir(location)
            os.symlink(volume, location)
        except OSError as error:
            raise ShareAttachError("mountpoint_not_empty", detail=str(error)[:200])
        return location

    def _mount_table(self) -> list:
        """The mount table as ``(source, location, options)``; empty when unreadable."""
        try:
            result = run_quietly([MOUNT_TABLE_TOOL], timeout_s=MOUNT_TABLE_TIMEOUT_S)
        except (OSError, subprocess.SubprocessError):
            return []
        if result.returncode != 0:
            return []
        rows = []
        for line in (result.stdout or "").splitlines():
            found = MOUNT_TABLE_LINE.match(line.strip())
            if found is not None:
                rows.append(found.group("source", "location", "options"))
        return rows

    def _volume_location(self, host: str, share: str) -> str:
        """Where the mount table has an SMB volume of a host's share; empty for none.

        Args:
            host: The server, with ``:<port>`` after it for a port of its own.
            share: The share's name.
        """
        for source, mounted_at, options in self._mount_table():
            found = MOUNT_TABLE_SMB_SOURCE.match(source)
            if not options.startswith("smbfs") or found is None:
                continue
            listed_share = urllib.parse.unquote(found.group("share"))
            if (
                found.group("host").lower() == host.lower()
                and listed_share.lower() == share.lower()
            ):
                return mounted_at
        return ""


def _linked_volume(location: str) -> str:
    """The volume a place links to, read from the link alone; the place itself when it is no link.

    Nothing inside the volume is touched, so no read waits on the system's
    network volume prompt.
    """
    try:
        return os.readlink(location)
    except OSError:
        return location


def process_program_path(pid: int) -> str:
    """The program file a process runs, as ``proc_pidpath`` names it.

    Args:
        pid: The process id.

    Returns:
        The absolute path.

    Raises:
        OSError: When the process does not run or its path cannot be read.
    """
    library = ctypes.CDLL(ctypes.util.find_library(PROCESS_LIBRARY), use_errno=True)
    buffer = ctypes.create_string_buffer(PROCESS_PATH_LIMIT_BYTES)
    length = library.proc_pidpath(pid, buffer, PROCESS_PATH_LIMIT_BYTES)
    if length <= 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    return os.fsdecode(buffer.value)


class DarwinProcessWatch:
    """One process the daemon waits on, through a kqueue exit event."""

    def __init__(self, pid: int, *, programs=(), program_path=None):
        """
        Args:
            pid: The process id.
            programs: The installed client's program files.
            program_path: ``program_path(pid)`` returns the program file a
                process runs; None is :func:`process_program_path`.

        Raises:
            OSError: When the process does not run.
        """
        self._pid = pid
        self._programs = tuple(programs)
        self._program_path = (
            program_path if program_path is not None else process_program_path
        )
        self._queue = select.kqueue()
        self._has_ended = False
        try:
            self._queue.control(
                [
                    select.kevent(
                        pid,
                        filter=select.KQ_FILTER_PROC,
                        flags=select.KQ_EV_ADD,
                        fflags=select.KQ_NOTE_EXIT,
                    )
                ],
                0,
            )
        except OSError:
            self._queue.close()
            raise

    def is_running(self) -> bool:
        """Whether the process has not ended.

        Returns:
            True while it runs.
        """
        if self._has_ended or self._queue.closed:
            return False
        if self._queue.control(None, 1, 0):
            self._has_ended = True
        return not self._has_ended

    def is_client_program(self) -> bool:
        """Whether the process runs one of the installed client's program files.

        Returns:
            True when its program is the same file as one of the programs.

        Raises:
            OSError: When the process's program cannot be read.
        """
        running = self._program_path(self._pid)
        for program in self._programs:
            try:
                if os.path.samefile(running, program):
                    return True
            except OSError:
                continue
        return False

    def close(self) -> None:
        """Let the queue go. Idempotent."""
        self._queue.close()
