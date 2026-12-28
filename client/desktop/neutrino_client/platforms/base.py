"""The contract every platform implements.

The contract names intents, not mechanisms: where this person's configuration
and log live; which language this machine is set up in; where the control socket is
and who its peer is; judge a proposed mount location; attach, detach and
query a share at a location; open a link; show a folder in the file
manager; start a windowed program; say where the client daemon answers and
keeps its state, read the account and the process on its socket's other
end, watch that process and name the installed client's programs; give the
files adapter its address, on Windows; put this process's terminal in raw
mode, and open the system's own terminal. A new platform is a new class,
and nothing above this seam changes. The client runs as the person, so
every file operation is the standard library's own on the person's home;
the client daemon alone runs as root, and makes and narrows its own
directories through this seam.

Invoking a capability a platform does not have raises
:class:`PlatformUnsupportedError`, whose ``code`` every surface reports.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import ipaddress
import json
import os
import re
import socket
import subprocess
import webbrowser

from neutrino_client.constants import CLIENT_DEFAULT_LANGUAGE
from neutrino_client.exceptions import (
    ControlSocketUnavailableError,
    PlatformUnsupportedError,
)
from neutrino_client.netbird.constants import CLIENT_NETBIRD_SERVICE_TIMEOUT_S
from neutrino_client.words import language_for_tag

# A console tool started from the windowless resident would open a console
# of its own; the flag is Windows' and zero anywhere else.
CREATE_NO_WINDOW = 0x08000000


def run_quietly(
    command: list,
    *,
    input: "str | None" = None,
    timeout_s: float,
    encoding: "str | None" = None,
    environment: "dict | None" = None,
) -> "subprocess.CompletedProcess":
    """Run one tool with no console of its own, its output captured as text.

    Every standard handle is the tool's own: a resident opened from a
    shortcut has none worth inheriting, and on Windows an invalid one is
    refused at the moment the child is made rather than left alone.

    Args:
        command: Argument vector.
        input: Sent to standard input; None sends nothing.
        timeout_s: How long the tool may take.
        encoding: The output's encoding; None takes the locale's.
        environment: The tool's whole environment; None inherits this
            process's.

    Returns:
        The completed process.

    Raises:
        OSError: When the tool cannot be started.
        subprocess.SubprocessError: When it times out or the run fails.
    """
    return subprocess.run(
        command,
        input=input,
        stdin=None if input is not None else subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding=encoding,
        errors="replace",
        timeout=timeout_s,
        env=environment,
        creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0,
    )


def make_private_directory(path: str, mode: int) -> None:
    """Make a directory with a mode, and set the mode on one already there.

    Args:
        path: The directory.
        mode: Its permission bits.

    Raises:
        OSError: When it cannot be made or narrowed, or the path is a link.
    """
    os.makedirs(path, mode=mode, exist_ok=True)
    if os.path.islink(path):
        raise OSError(f"{path} is a link")
    os.chmod(path, mode)


def share_parts(share_url: str) -> "tuple[str, str]":
    """The host and share a ``//host/name`` URL names.

    Args:
        share_url: The share URL.

    Returns:
        The host and the share name, either empty when unreadable.
    """
    trimmed = share_url.replace("\\", "/").strip("/")
    host, _, share = trimmed.partition("/")
    return host, share


def read_share_credentials(path: str) -> "tuple[str, str]":
    """One credentials file's login.

    Args:
        path: The credentials file.

    Returns:
        The username and password, empty where unreadable.
    """
    values = {"username": "", "password": ""}
    try:
        with open(path, "r", encoding="utf-8") as stream:
            for line in stream:
                key, _, value = line.partition("=")
                if key.strip() in values:
                    values[key.strip()] = value.rstrip("\n")
    except OSError:
        pass
    return values["username"], values["password"]


def address_interfaces(rows: list) -> list:
    """The networks a list of ``(address/prefix, interface)`` rows names.

    Args:
        rows: One ``(address/prefix, interface)`` each; an IPv6 zone after
            ``%`` is dropped, and a row whose address is not one is skipped.

    Returns:
        ``{"network", "name"}`` for each network once, ``network`` as
        ``a.b.c.d/n`` or an IPv6 prefix and ``name`` the first interface
        holding it.
    """
    found = []
    seen = set()
    for line, name in rows:
        address, _, prefix = str(line).strip().partition("/")
        address = address.split("%", 1)[0]
        try:
            network = str(ipaddress.ip_interface(f"{address}/{prefix}").network)
        except ValueError:
            continue
        if network not in seen:
            seen.add(network)
            found.append({"network": network, "name": str(name or "")})
    return found


def ip_json_interfaces(text: str) -> list:
    """The networks ``ip -j address show`` names, with their interfaces.

    Args:
        text: The command's output.

    Returns:
        Each address's network and interface, as :func:`address_interfaces`
        gives them; empty for output that is not the command's.
    """
    try:
        links = json.loads(text or "[]")
    except ValueError:
        return []
    rows = []
    for link in links if isinstance(links, list) else []:
        if not isinstance(link, dict):
            continue
        for info in link.get("addr_info") or []:
            if isinstance(info, dict) and info.get("local"):
                line = f"{info['local']}/{info.get('prefixlen', '')}"
                rows.append((line, link.get("ifname", "")))
    return address_interfaces(rows)


def ifconfig_interfaces(text: str) -> list:
    """The networks ``ifconfig`` names, as macOS prints it, with their interfaces.

    Args:
        text: The command's output.

    Returns:
        Each ``inet`` address's network, then each ``inet6`` one's, with its
        interface, as :func:`address_interfaces` gives them.
    """
    inet = []
    inet6 = []
    interface = ""
    for line in (text or "").splitlines():
        header = re.match(r"^(\S+): flags=", line)
        if header:
            interface = header.group(1)
            continue
        match = re.match(r"\s+inet (\S+)(?: --> \S+)? netmask 0x([0-9a-fA-F]{8})", line)
        if match:
            prefix = bin(int(match.group(2), 16)).count("1")
            inet.append((f"{match.group(1)}/{prefix}", interface))
            continue
        match = re.match(r"\s+inet6 (\S+) prefixlen (\d+)", line)
        if match:
            inet6.append((f"{match.group(1)}/{match.group(2)}", interface))
    return address_interfaces(inet + inet6)


def windows_address_interfaces(text: str) -> list:
    """The networks PowerShell names, one ``address/prefix<TAB>alias`` a line.

    Args:
        text: The command's output.

    Returns:
        Each line's network and interface alias, as
        :func:`address_interfaces` gives them.
    """
    rows = []
    for line in (text or "").splitlines():
        address, _, name = line.partition("\t")
        rows.append((address, name.strip()))
    return address_interfaces(rows)


def ifconfig_broadcast_addresses(text: str) -> list:
    """The IPv4 addresses of each broadcast interface, from macOS ``ifconfig``.

    Args:
        text: The command's output.

    Returns:
        ``(interface, address/prefix)`` for each ``inet`` address with a
        prefix shorter than 32 on an interface flagged ``BROADCAST``.
    """
    found = []
    interface, is_broadcast = "", False
    for line in (text or "").splitlines():
        header = re.match(r"^(\S+): flags=\S*<([^>]*)>", line)
        if header:
            interface = header.group(1)
            is_broadcast = "BROADCAST" in header.group(2).split(",")
            continue
        match = re.match(r"\s+inet (\S+) netmask 0x([0-9a-fA-F]{8})", line)
        if not (match and is_broadcast and interface):
            continue
        prefix = bin(int(match.group(2), 16)).count("1")
        if prefix < 32:
            found.append((interface, f"{match.group(1)}/{prefix}"))
    return found


def netstat_routes(text: str) -> set:
    """The IPv4 networks macOS ``netstat -rn -f inet`` prints a route to.

    A destination drops its trailing zero bytes, and names its prefix only
    when the prefix is not eight bits for each byte left.

    Args:
        text: The command's output.

    Returns:
        The network of each route but the default route, as ``a.b.c.d/n``.
    """
    routes = set()
    for line in (text or "").splitlines():
        fields = line.split()
        if not fields or not fields[0][:1].isdigit():
            continue
        destination, _, prefix = fields[0].partition("/")
        octets = destination.split(".")
        if len(octets) > 4:
            continue
        address = ".".join(octets + ["0"] * (4 - len(octets)))
        try:
            network = ipaddress.ip_network(
                f"{address}/{prefix or 8 * len(octets)}", strict=False
            )
        except ValueError:
            continue
        routes.add(str(network))
    return routes


class ClientPlatform:
    """What the client asks of the operating system, behind one seam.

    The base class is also the honest answer for a platform the client does
    not know: it refuses every capability.
    """

    os_name = ""
    # What a mount location is on this platform: a directory path, a drive
    # letter on Windows, or a volume the system places on macOS. Surfaces
    # draw the form's place control off it.
    mount_location_shape = "path"
    # Whether shares mount through the files adapter, which the client
    # daemon then runs.
    has_files_adapter = False

    def config_dir(self) -> str:
        """Where this person's client keeps its files.

        Returns:
            The absolute directory path.

        Raises:
            PlatformUnsupportedError: When the platform has no such place.
        """
        raise PlatformUnsupportedError("no configuration directory here")

    def log_dir(self) -> str:
        """Where this person's client writes its log.

        Returns:
            The absolute directory path: the configuration directory unless
            the platform keeps logs apart.

        Raises:
            PlatformUnsupportedError: When the platform has no such place.
        """
        return self.config_dir()

    def home(self) -> str:
        """This person's home directory."""
        return os.path.expanduser("~")

    def os_machine_id(self) -> str:
        """The operating system's id for this machine, read where an agent
        reads its own.

        Returns:
            The id; empty where the platform has none or it cannot be read.
        """
        return ""

    def agent_program_dir(self) -> str:
        """Where the agent's package puts its program on this platform.

        Returns:
            The absolute directory path; empty where no agent is packaged.
        """
        return ""

    def is_agent_installed(self) -> bool:
        """Whether the agent's program directory stands on this machine.

        Returns:
            True while the agent is installed: its AI tools are then set
            from the hub's panel, and the AI page holds still.
        """
        path = self.agent_program_dir()
        return bool(path) and os.path.isdir(path)

    def system_language(self) -> str:
        """The language this machine is set up in, as the client names it.

        The environment's own locale is the answer everywhere but Windows,
        which keeps the UI language of its own.

        Returns:
            One of ``CLIENT_LANGUAGES``.
        """
        for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
            tag = os.environ.get(name, "")
            if tag:
                return language_for_tag(tag)
        return CLIENT_DEFAULT_LANGUAGE

    def control_socket_path(self) -> str:
        """Where this person's control socket lives.

        Returns:
            The absolute socket path or pipe name.

        Raises:
            ControlSocketUnavailableError: When the platform cannot place one.
        """
        raise ControlSocketUnavailableError("no control socket here")

    def transport_listen_path(self) -> str:
        """Where this person's transport listens for the local channel.

        Returns:
            The absolute socket path or pipe name.

        Raises:
            ControlSocketUnavailableError: When the platform cannot place one.
        """
        raise ControlSocketUnavailableError("no transport socket here")

    def connect_transport(self, path: str, server_pid: int = 0):
        """One local connection to the transport, both ways at once.

        Args:
            path: The socket path the transport listens on.
            server_pid: The transport the resident started; a socket's
                folder of the person's own does that work.

        Returns:
            A connection with ``recv``, ``sendall``, ``shutdown`` and
            ``close``.

        Raises:
            OSError: When nothing listens there.
        """
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            connection.connect(path)
        except OSError:
            connection.close()
            raise
        return connection

    def restrict_to_person(self, path: str) -> None:
        """Leave a file to this person alone where its mode bits do not.

        Nothing here: a 0600 file is this person's alone.

        Args:
            path: The file.

        Raises:
            OSError: When the file's access cannot be set.
        """

    def read_peer_identity(self, connection) -> dict:
        """The kernel-reported identity of a control socket peer.

        Args:
            connection: The accepted socket.

        Returns:
            ``{"account", "uid", "is_same_user", "is_elevated"}``: an
            elevated token on Windows, root on Linux and macOS; ``uid`` is
            -1 where the platform reports names, not uids.

        Raises:
            PlatformUnsupportedError: When the platform cannot read peers.
        """
        raise PlatformUnsupportedError("cannot read a peer identity here")

    def validate_mount_location(self, *, location: str) -> "dict | None":
        """Judge a proposed mount location by this platform's own rules.

        Args:
            location: The proposed location, as typed.

        Returns:
            None when the location is acceptable, otherwise the typed
            refusal ``{"code", "params"}``.
        """
        if not location or not os.path.isabs(location):
            return {"code": "mountpoint_invalid", "params": {}}
        return None

    def prepare_mount_location(self, *, location: str) -> "dict | None":
        """Have a mount location ready for an attach.

        Args:
            location: The mount location.

        Returns:
            None when the location is ready, otherwise the typed refusal
            ``{"code", "params"}``.
        """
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
            self.make_directory(path=location)
        except OSError:
            return {"code": "fs_refused", "params": {}}
        return None

    def attach_share(
        self, *, share_url: str, location: str, credentials_path: str, port: int = 0
    ) -> str:
        """Attach a published share at a location with a kept login.

        Args:
            share_url: The share, as ``//host/name``.
            port: The port the server answers SMB on; 0 for its own.
            location: Where the share appears; empty where the system picks.
            credentials_path: The credentials file the login is read from.

        Returns:
            Where the share is attached: the location given, or the one the
            system picked.

        Raises:
            PlatformUnsupportedError: When the platform cannot attach.
            ShareAttachError: When the tooling is missing, the credentials
                file is gone, the client daemon or the person refuses, or
                the mount refuses.
        """
        raise PlatformUnsupportedError("cannot attach a share here")

    def detach_share(self, *, location: str) -> None:
        """Detach a share attached at a location.

        Args:
            location: Where the share is attached.

        Raises:
            PlatformUnsupportedError: When the platform cannot detach.
            ShareAttachError: When the unmount refuses.
        """
        raise PlatformUnsupportedError("cannot detach a share here")

    def is_share_attached(self, *, location: str) -> bool:
        """Whether a share is attached at a location.

        Args:
            location: The location to ask about.

        Raises:
            PlatformUnsupportedError: When the platform cannot answer.
        """
        raise PlatformUnsupportedError("cannot query shares here")

    def has_mount_tooling(self) -> bool:
        """Whether this machine can attach a share right now."""
        return True

    def write_share_credentials(
        self, *, credentials_path: str, username: str, password: str
    ) -> None:
        """Keep a share's login as a file only this person reads.

        Args:
            credentials_path: Where the file lives.
            username: The share's own username.
            password: The share's own password.
        """
        directory = os.path.dirname(credentials_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
            try:
                os.chmod(directory, 0o700)
            except OSError:
                pass
        descriptor = os.open(
            credentials_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(f"username={username}\npassword={password}\n")

    def mount_location_choices(self) -> list:
        """The mount locations to offer as a fixed set, when there is one.

        Returns:
            Empty where a location is a free-form path; the drive letters
            still open on a platform that mounts at one.
        """
        return []

    def suggest_mount_location(self) -> str:
        """A location to offer before the person types one.

        Returns:
            Empty here: the page composes a path under the home. Windows
            answers with a free drive letter.
        """
        return ""

    def list_directories(self, *, path: str) -> list:
        """The subdirectory names under a directory.

        Args:
            path: The absolute directory path.

        Returns:
            Subdirectory names, sorted, dot names left out.

        Raises:
            OSError: When the directory cannot be listed.
        """
        return sorted(
            entry.name
            for entry in os.scandir(path)
            if entry.is_dir() and not entry.name.startswith(".")
        )

    def make_directory(self, *, path: str) -> None:
        """Create a directory, parents included.

        Args:
            path: The absolute directory path.

        Raises:
            OSError: When the directory cannot be created.
        """
        os.makedirs(path, exist_ok=True)

    def open_url(self, url: str) -> None:
        """Open a link in the person's browser.

        Args:
            url: The link.
        """
        webbrowser.open(url)

    def open_folder(self, *, location: str) -> None:
        """Show a folder in this person's file manager.

        Args:
            location: The folder, or a drive letter where the system mounts
                at one.

        Raises:
            PlatformUnsupportedError: Where no file manager is known.
            OSError: When the file manager cannot be started.
        """
        raise PlatformUnsupportedError("no file manager is opened here")

    def read_clipboard(self) -> str:
        """The text on this person's clipboard.

        Returns:
            The text; empty when the clipboard holds none.

        Raises:
            PlatformUnsupportedError: Where no clipboard can be read.
            OSError: When the clipboard cannot be read.
        """
        raise PlatformUnsupportedError("no clipboard is read here")

    def write_clipboard(self, text: str) -> None:
        """Put text on this person's clipboard.

        Args:
            text: The text.

        Raises:
            PlatformUnsupportedError: Where no clipboard can be written.
            OSError: When the clipboard cannot be written.
        """
        raise PlatformUnsupportedError("no clipboard is written here")

    def local_interfaces(self) -> list:
        """The networks this machine holds an address in, with their interfaces.

        Returns:
            ``{"network", "name"}`` for each network once, ``network`` as
            ``a.b.c.d/n`` or an IPv6 prefix and ``name`` its interface;
            empty where the system does not say.
        """
        return []

    def local_networks(self) -> list:
        """The networks this machine holds an address in.

        Returns:
            Each network of :meth:`local_interfaces`, as ``a.b.c.d/n`` or an
            IPv6 prefix.
        """
        return [item["network"] for item in self.local_interfaces()]

    def restore_interface_routes(self) -> list:
        """Add back a missing route to each network a broadcast interface sits in.

        Returns:
            Each route added, as ``<network> on <interface>``; empty where
            the system keeps those routes itself.
        """
        return []

    def client_daemon_address(self) -> str:
        """Where the client daemon answers on this machine.

        Returns:
            Its socket path or pipe name.

        Raises:
            PlatformUnsupportedError: Where the client carries no EasyTier.
        """
        raise PlatformUnsupportedError("no EasyTier here")

    def easytier_state_dir(self) -> str:
        """The directory the client daemon keeps what it joins in.

        Returns:
            The absolute path.

        Raises:
            PlatformUnsupportedError: Where the client carries no EasyTier.
        """
        raise PlatformUnsupportedError("no EasyTier here")

    def easytier_log_dir(self) -> str:
        """The directory the client daemon and its core write their logs in.

        Returns:
            The absolute path: the client's log root.

        Raises:
            PlatformUnsupportedError: Where the client carries no EasyTier.
        """
        raise PlatformUnsupportedError("no EasyTier here")

    def netbird_daemon_address(self) -> str:
        """Where the client's NetBird daemon answers, as ``--daemon-addr`` names it.

        Returns:
            A ``unix://`` socket, or an ``npipe://`` pipe on Windows.

        Raises:
            PlatformUnsupportedError: Where the client carries no NetBird.
        """
        raise PlatformUnsupportedError("no NetBird here")

    def netbird_service_commands(self, is_on: bool) -> list:
        """How the client's NetBird service is started, or stopped and kept from starting.

        Args:
            is_on: Start it; False stops it.

        Returns:
            Argument vectors, run in order; a start fails when its last one
            does.

        Raises:
            PlatformUnsupportedError: Where the client carries no NetBird.
        """
        raise PlatformUnsupportedError("no NetBird here")

    def secure_netbird_socket_dir(self) -> None:
        """Make the directory of the NetBird daemon's socket, root's alone.

        Nothing here: only Linux and macOS keep the socket in a directory.

        Raises:
            OSError: When it cannot be made or narrowed.
        """

    def switch_netbird_service(self, is_on: bool) -> None:
        """Start the client's NetBird service, or stop it; run as root.

        The socket's directory is made root's alone before a start.

        Args:
            is_on: Start it; False stops it.

        Raises:
            OSError: When a command cannot run or fails.
            PlatformUnsupportedError: Where the client carries no NetBird.
        """
        commands = self.netbird_service_commands(is_on)
        if is_on:
            self.secure_netbird_socket_dir()
        for command in commands:
            try:
                result = run_quietly(
                    command,
                    timeout_s=CLIENT_NETBIRD_SERVICE_TIMEOUT_S,
                    encoding="utf-8",
                )
            except subprocess.SubprocessError as error:
                raise OSError(f"{command[0]}: {error}") from error
            if result.returncode != 0 and is_on and command is commands[-1]:
                detail = (result.stderr or result.stdout or "").strip()[-200:]
                raise OSError(f"{' '.join(command)}: {detail}")

    def tailscale_socket_address(self) -> str:
        """Where the client's tailscaled answers, as ``--socket`` names it.

        Returns:
            A socket path, or a pipe name on Windows.

        Raises:
            PlatformUnsupportedError: Where the client carries no Tailscale.
        """
        raise PlatformUnsupportedError("no Tailscale here")

    def tailscale_service_commands(self, is_on: bool) -> list:
        """How the client's Tailscale service is started, or stopped and kept from starting.

        Args:
            is_on: Start it; False stops it.

        Returns:
            Argument vectors, run in order; a start fails when its last one
            does.

        Raises:
            PlatformUnsupportedError: Where the client carries no Tailscale.
        """
        raise PlatformUnsupportedError("no Tailscale here")

    def tailscale_child_command(self) -> "tuple[list, dict] | None":
        """How the client daemon runs the client's tailscaled as its own child.

        Returns:
            ``(argv, env)``; None where a system service runs it.
        """
        return None

    def switch_tailscale_service(self, is_on: bool) -> None:
        """Start the client's Tailscale service, or stop it; run as root.

        Args:
            is_on: Start it; False stops it.

        Raises:
            OSError: When a command cannot run or fails.
            PlatformUnsupportedError: Where the client carries no Tailscale.
        """
        commands = self.tailscale_service_commands(is_on)
        for command in commands:
            try:
                result = run_quietly(
                    command,
                    timeout_s=CLIENT_NETBIRD_SERVICE_TIMEOUT_S,
                    encoding="utf-8",
                )
            except subprocess.SubprocessError as error:
                raise OSError(f"{command[0]}: {error}") from error
            if result.returncode != 0 and is_on and command is commands[-1]:
                detail = (result.stderr or result.stdout or "").strip()[-200:]
                raise OSError(f"{' '.join(command)}: {detail}")

    def secure_easytier_state_dir(self, path: str) -> None:
        """Make the daemon's state directory, readable by its owner alone.

        Args:
            path: The directory.

        Raises:
            OSError: When it cannot be made or narrowed.
        """
        os.makedirs(path, mode=0o700, exist_ok=True)
        os.chmod(path, 0o700)

    def child_start_options(self) -> dict:
        """What ``subprocess.Popen`` takes so a resident's child ends with the resident.

        Returns:
            Nothing here: on macOS a forward's ``ssh`` ends when its
            ``ProxyCommand`` loses the resident.
        """
        return {}

    def bind_child_process(self, process) -> None:
        """Tie a child the daemon started to the daemon's own life.

        Nothing here: the service manager ends a daemon's children with it.

        Args:
            process: The started process.

        Raises:
            OSError: When it cannot be tied.
        """

    def share_mount_dir(self) -> str:
        """The client daemon's run directory, where it keeps a mount's credentials file.

        Returns:
            The absolute path.

        Raises:
            PlatformUnsupportedError: Everywhere but Linux, where alone the
                client daemon mounts a share.
        """
        raise PlatformUnsupportedError("the client daemon mounts no share here")

    def configure_files_adapter(self) -> None:
        """Give the files adapter tun2socks opened its address, metric and DNS settings.

        Raises:
            PlatformUnsupportedError: Everywhere but Windows.
            OSError: When the adapter does not appear or refuses a setting.
        """
        raise PlatformUnsupportedError("no files adapter here")

    def register_relaunch(self) -> bool:
        """Have this client started again once an installer has replaced it.

        Returns:
            Whether a start was arranged; nothing is arranged here.

        Raises:
            OSError: When the system refuses the arrangement.
        """
        return False

    def forget_relaunch(self) -> None:
        """Drop a start an earlier quit arranged. Nothing here."""

    def install_update(self, path: str, *, kind: str) -> None:
        """Hand a downloaded client package to the system's installer.

        The installer asks for the administrator's consent, closes this
        client and brings the new one back; this returns when the hand-over
        ended while the client still runs.

        Args:
            path: The checked package.
            kind: ``deb``, ``rpm``, ``arch``, ``msi`` or ``macos``.

        Raises:
            PlatformUnsupportedError: Here, where no installer is known.
            ClientUpdateError: Where one is, when the consent is refused or
                the installer ends in an error.
        """
        raise PlatformUnsupportedError("no installer on this platform")

    def daemon_peer(self, connection) -> dict:
        """Who is on the other end of a daemon's socket or pipe.

        Args:
            connection: The accepted connection.

        Returns:
            ``{"account", "pid", "uid"}``: the calling account and process,
            as the system names them; ``uid`` is -1 where the platform
            names accounts by name alone.

        Raises:
            PlatformUnsupportedError: When the platform cannot read peers,
                or the peer cannot be read.
            OSError: When the process id cannot be read.
        """
        raise PlatformUnsupportedError("cannot read a daemon peer here")

    def watch_process(self, pid: int):
        """A handle on one running process, to see whether it has ended.

        Args:
            pid: The process id.

        Returns:
            An object with ``is_running()``, ``is_client_program()`` and
            ``close()``; the handle it holds keeps the id from naming
            another process meanwhile, and ``is_client_program()`` is
            whether the process's program is one of :meth:`client_programs`.

        Raises:
            PlatformUnsupportedError: When the platform cannot watch one.
            OSError: When the process cannot be opened.
        """
        raise PlatformUnsupportedError("cannot watch a process here")

    def client_programs(self) -> list:
        """The installed client's own program files.

        Returns:
            Each program's absolute path that stands on this machine; empty
            in a checkout, which installs none.
        """
        return []

    def control_socket_path_of(self, account: str) -> str:
        """Where another account's control socket lives.

        Args:
            account: The account.

        Returns:
            The socket path or pipe name.

        Raises:
            PlatformUnsupportedError: When no caller here may reach another
                account's client.
        """
        raise PlatformUnsupportedError("no other account's client is reached here")

    def raw_terminal(self):
        """This process's terminal in raw mode, for a ``with`` block.

        Returns:
            An object with ``read()``, ``write(data)`` and
            ``on_resize(callback)``, entered to set the mode and exited to
            put it back.

        Raises:
            PlatformUnsupportedError: Where there is no terminal to set.
        """
        raise PlatformUnsupportedError("no terminal on this platform")

    def start_on_screen(self, argv: list) -> "subprocess.Popen":
        """Start a windowed program on this person's screen.

        Args:
            argv: Argument vector.

        Returns:
            The running process.

        Raises:
            OSError: When the program cannot be started.
        """
        return subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
