"""Reading and driving the hub's own tailscaled.

Every ``tailscale`` command names the hub's daemon by its socket. Joining
mints a key with the stored OAuth client and runs ``tailscale up`` with it;
the converge step states the hub's prefs again only when the daemon's
differ, since a ``tailscale up`` that changes them re-establishes the
session. Leaving is ``tailscale logout``, which deletes the device from the
tailnet. On Windows tailscaled refuses SYSTEM's logout, so leaving stops the
daemon, deletes its state and starts it again with no node.
"""

import json
import os
import shutil
import subprocess
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone

from neutrino_hub.exceptions import TailscaleApiError, VaultLockedError
from neutrino_hub.modules.tailscale.api import TailscaleApi
from neutrino_hub.modules.tailscale.config import TailscaleConfig, read_tailscale
from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE_BACKEND_RUNNING,
    TAILSCALE_BACKENDS_WITHOUT_LOGIN,
    TAILSCALE_CLI_ENVIRONMENT,
    TAILSCALE_CLI_PATH,
    TAILSCALE_CODE_JOIN_FAILED,
    TAILSCALE_CODE_NOT_CONFIGURED,
    TAILSCALE_COMMAND_TIMEOUT_S,
    TAILSCALE_KEY_FILE_NAME,
    TAILSCALE_LOGOUT_TIMEOUT_S,
    TAILSCALE_NETFILTER_OFF,
    TAILSCALE_SOCKET_PATH,
    TAILSCALE_STATE_DIR,
    TAILSCALE_SUPERVISED_NAME,
    TAILSCALE_UP_TIMEOUT_S,
    TAILSCALE_WINDOWS_PIPE,
)
from neutrino_hub.platforms.constants import PLATFORM_OS_WINDOWS
from neutrino_hub.platforms.detect import hub_os, is_linux, process_controller
from neutrino_hub.utils.subprocess_run import (
    CommandResult,
    command_failure_text,
    run,
)

# The daemon's NetfilterMode in its prefs: 0 off, 1 no divert, 2 on.
TAILSCALE_PREF_NETFILTER_OFF = 0
# The control servers the daemon talks to, for the proxy's TUN to keep out.
TAILSCALE_CONTROL_URLS = (
    "https://controlplane.tailscale.com",
    "https://login.tailscale.com",
)
# A handshake time the daemon writes for a peer it never shook hands with.
TAILSCALE_NEVER_YEAR = 1971


def socket_address() -> str:
    """Where the hub's daemon answers on this system.

    Returns:
        The named pipe on Windows, the socket under the runtime root
        elsewhere.

    Raises:
        RuntimeError: The system is none of the three.
    """
    if hub_os() == PLATFORM_OS_WINDOWS:
        return TAILSCALE_WINDOWS_PIPE
    return str(TAILSCALE_SOCKET_PATH)


def tailscale_command(*words: str) -> list:
    """One ``tailscale`` command, naming the hub's own daemon.

    Args:
        *words: What follows the program and its socket.

    Returns:
        The argument vector.

    Raises:
        RuntimeError: The system is none of the three.
    """
    return [str(TAILSCALE_CLI_PATH), f"--socket={socket_address()}", *words]


def _run_cli(command: list, **options) -> CommandResult:
    """Run one ``tailscale`` command, as :func:`run` runs it.

    Args:
        command: What :func:`tailscale_command` returned.
        **options: The options of :func:`run`.

    Returns:
        The captured result.

    Raises:
        subprocess.CalledProcessError: As :func:`run`.
        subprocess.TimeoutExpired: As :func:`run`.
        FileNotFoundError: As :func:`run`.
    """
    return run(command, environment=TAILSCALE_CLI_ENVIRONMENT, **options)


def up_flags(*, tag: str, routes: list, is_routes_accepted: bool = False) -> list:
    """The prefs every ``tailscale up`` of the hub states.

    Args:
        tag: The tag the device carries.
        routes: The networks offered as subnet routes.
        is_routes_accepted: Whether the tailnet's subnet routes are taken,
            as the routes switch last chose.

    Returns:
        ``--reset`` and every pref: the tag, the routes, no DNS from the
        tailnet, its routes as given, and on Linux no firewall rules of the
        daemon's own.

    Raises:
        RuntimeError: The system is none of the three.
    """
    flags = [
        "--reset",
        f"--advertise-tags={tag}",
        f"--advertise-routes={','.join(routes)}",
        "--accept-dns=false",
        f"--accept-routes={'true' if is_routes_accepted else 'false'}",
    ]
    if is_linux():
        flags.append(f"--netfilter-mode={TAILSCALE_NETFILTER_OFF}")
    if hub_os() == PLATFORM_OS_WINDOWS:
        flags.append("--unattended")
    return flags


@dataclass
class TailscalePeer:
    """One other machine on the tailnet, as the hub's daemon sees it.

    Attributes:
        fqdn: Its MagicDNS name, without the trailing dot.
        address: Its first tailnet address.
        is_connected: Whether the daemon has a tunnel to it now.
        is_relayed: Whether that tunnel runs through a DERP relay.
        latency_ms: Never known from the status; the hub measures relayed
            peers itself.
        rx_bytes: Received from it.
        tx_bytes: Sent to it.
        last_handshake_s: Seconds since the tunnel last shook hands.
    """

    fqdn: str
    address: str
    is_connected: bool
    is_relayed: bool
    latency_ms: "int | None" = None
    rx_bytes: "int | None" = None
    tx_bytes: "int | None" = None
    last_handshake_s: "int | None" = None


@dataclass
class TailscaleStatus:
    """What the hub's daemon reports.

    Attributes:
        is_installed: Whether the daemon answered at all.
        version: Its version, without the build suffix.
        backend_state: Its word: ``NeedsLogin``, ``Running``, ``Stopped``...
        address: The hub's IPv4 address on the tailnet; empty before it
            joins.
        fqdn: The hub's MagicDNS name, without the trailing dot.
        tailnet: The tailnet's MagicDNS suffix.
        peers: The other machines, connected ones first.
        peer_endpoints: Where the daemon reaches each peer directly now.
        offered_routes: The subnet routes the other machines offer and the
            tailnet approved, sorted, each once.
    """

    is_installed: bool
    version: str = ""
    backend_state: str = ""
    address: str = ""
    fqdn: str = ""
    tailnet: str = ""
    peers: list = field(default_factory=list)
    peer_endpoints: list = field(default_factory=list)
    offered_routes: list = field(default_factory=list)

    @property
    def is_logged_in(self) -> bool:
        """Whether the daemon holds a node the tailnet knows."""
        return self.is_installed and self.backend_state not in (
            "",
            *TAILSCALE_BACKENDS_WITHOUT_LOGIN,
        )

    @property
    def is_running(self) -> bool:
        """Whether the daemon is on the tailnet with an address."""
        return self.backend_state == TAILSCALE_BACKEND_RUNNING and bool(self.address)


def parse_status(text: str) -> TailscaleStatus:
    """Read ``tailscale status --json``.

    Args:
        text: What the command printed.

    Returns:
        The status; ``is_installed`` False for text that is not its JSON.
    """
    try:
        status = json.loads(text)
    except ValueError:
        return TailscaleStatus(is_installed=False)
    if not isinstance(status, dict):
        return TailscaleStatus(is_installed=False)
    own = status.get("Self") if isinstance(status.get("Self"), dict) else {}
    addresses = [str(text) for text in status.get("TailscaleIPs") or []]
    tailnet = status.get("CurrentTailnet")
    suffix = str(status.get("MagicDNSSuffix", "") or "")
    if isinstance(tailnet, dict) and tailnet.get("MagicDNSSuffix"):
        suffix = str(tailnet["MagicDNSSuffix"])
    peers = []
    endpoints = []
    routes = set()
    for entry in (status.get("Peer") or {}).values():
        if not isinstance(entry, dict):
            continue
        routes.update(str(route) for route in entry.get("PrimaryRoutes") or [])
        direct = str(entry.get("CurAddr", "") or "")
        if direct:
            endpoints.append(direct)
        is_active = bool(entry.get("Active")) or bool(direct)
        peers.append(
            TailscalePeer(
                fqdn=_name(entry.get("DNSName")) or str(entry.get("HostName", "")),
                address=_ipv4_first(entry.get("TailscaleIPs")),
                is_connected=bool(entry.get("Online")) and is_active,
                is_relayed=is_active and not direct and bool(entry.get("Relay")),
                rx_bytes=_counter(entry.get("RxBytes")),
                tx_bytes=_counter(entry.get("TxBytes")),
                last_handshake_s=_age_s(entry.get("LastHandshake")),
            )
        )
    peers.sort(key=lambda peer: (not peer.is_connected, peer.fqdn))
    return TailscaleStatus(
        is_installed=True,
        version=str(status.get("Version", "") or "").split("-")[0],
        backend_state=str(status.get("BackendState", "") or ""),
        address=_ipv4_first(addresses),
        fqdn=_name(own.get("DNSName")),
        tailnet=suffix,
        peers=peers,
        peer_endpoints=endpoints,
        offered_routes=sorted(routes),
    )


def _name(value) -> str:
    """A MagicDNS name without its trailing dot."""
    return str(value or "").rstrip(".")


def _ipv4_first(addresses) -> str:
    """The first IPv4 address of a list, else the first address."""
    found = [str(text) for text in addresses or []]
    for text in found:
        if "." in text:
            return text
    return found[0] if found else ""


def _counter(value) -> "int | None":
    """One traffic counter, None when the daemon gave none."""
    return int(value) if isinstance(value, (int, float)) else None


def _age_s(value) -> "int | None":
    """Seconds since an RFC 3339 time the daemon wrote; None for never."""
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.year <= TAILSCALE_NEVER_YEAR:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    seconds = (datetime.now(timezone.utc) - moment).total_seconds()
    return int(seconds) if seconds >= 0 else 0


class TailscaleStatusReader:
    """Reads what the hub's daemon is doing right now."""

    def survey(self) -> TailscaleStatus:
        """Read the daemon's status.

        Returns:
            The status; ``is_installed`` False when the CLI or the daemon is
            not there to ask.
        """
        try:
            result = _run_cli(
                tailscale_command("status", "--json"),
                is_checked=False,
                timeout_s=TAILSCALE_COMMAND_TIMEOUT_S,
            )
        except (OSError, subprocess.SubprocessError, RuntimeError):
            return TailscaleStatus(is_installed=False)
        if not result.stdout:
            return TailscaleStatus(is_installed=False)
        return parse_status(result.stdout)

    def prefs(self) -> dict:
        """The prefs the daemon holds.

        Returns:
            ``tailscale debug prefs`` as a dict; empty when it does not read.
        """
        try:
            result = _run_cli(
                tailscale_command("debug", "prefs"),
                is_checked=False,
                timeout_s=TAILSCALE_COMMAND_TIMEOUT_S,
            )
        except (OSError, subprocess.SubprocessError, RuntimeError):
            return {}
        try:
            prefs = json.loads(result.stdout or "")
        except ValueError:
            return {}
        return prefs if isinstance(prefs, dict) else {}


def is_prefs_current(prefs: dict, *, tag: str, routes: list) -> bool:
    """Whether the daemon's prefs are the hub's.

    Args:
        prefs: What ``tailscale debug prefs`` printed.
        tag: The tag the device carries.
        routes: The networks offered.

    Returns:
        True when it wants to run, carries the tag, offers exactly the
        routes, takes no DNS from the tailnet, and on Linux keeps no
        firewall rules of its own. Whether it takes the tailnet's routes is
        the routes switch's, set apart by :meth:`TailscaleSession.set_routes`.

    Raises:
        RuntimeError: The system is none of the three.
    """
    if not prefs.get("WantRunning"):
        return False
    if list(prefs.get("AdvertiseTags") or []) != [tag]:
        return False
    if sorted(prefs.get("AdvertiseRoutes") or []) != sorted(routes):
        return False
    if prefs.get("CorpDNS"):
        return False
    if is_linux() and prefs.get("NetfilterMode") != TAILSCALE_PREF_NETFILTER_OFF:
        return False
    return True


@dataclass
class TailscaleJoinOutcome:
    """The last join or prefs pass, as the Access page reads it.

    Attributes:
        code: Empty after a good pass; a refusal code otherwise.
        detail: Tailscale's or the daemon's words for it.
    """

    code: str = ""
    detail: str = ""


class TailscaleJoinRecord:
    """The outcome of the hub's last join, kept for the page in memory.

    The page reads it on every refresh; a restart of the panel forgets it,
    and the converge step that follows sets it again.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._outcome = TailscaleJoinOutcome()

    def set(self, code: str = "", detail: str = "") -> None:
        """Keep one outcome.

        Args:
            code: The refusal code; empty for a good pass.
            detail: Its words.
        """
        with self._lock:
            self._outcome = TailscaleJoinOutcome(code=code, detail=detail)

    def get(self) -> TailscaleJoinOutcome:
        """The last outcome.

        Returns:
            The outcome kept last.
        """
        with self._lock:
            return self._outcome


JOIN_RECORD = TailscaleJoinRecord()


def mint_key(config: TailscaleConfig, *, name: str, transport=None) -> str:
    """Make one auth key with the stored OAuth client.

    Args:
        config: The stored OAuth client.
        name: Whose key it is, for its description.
        transport: As :class:`TailscaleApi` takes it.

    Returns:
        The key.

    Raises:
        ValueError: ``tailscale_not_configured`` when no complete client is
            stored, or the secret does not decrypt.
        VaultLockedError: If there is no data key on this box.
        TailscaleApiError: Tailscale's refusal, or ``tailscale_unreachable``.
    """
    if not config.is_configured:
        raise ValueError(TAILSCALE_CODE_NOT_CONFIGURED)
    api = TailscaleApi(
        client_id=config.client_id,
        client_secret=config.client_secret(),
        transport=transport,
    )
    return api.mint_key(tag=config.tag, name=name).key


class TailscaleSession:
    """Joins the hub to the tailnet and keeps its prefs the hub's."""

    def __init__(self, *, reader=None, transport=None, record=None):
        """
        Args:
            reader: What reads the daemon; None reads the real one.
            transport: As :class:`TailscaleApi` takes it.
            record: Where the outcome is kept; None is the hub's one record.
        """
        self._reader = reader if reader is not None else TailscaleStatusReader()
        self._transport = transport
        self._record = record if record is not None else JOIN_RECORD

    def join(self, config: TailscaleConfig, routes: list) -> None:
        """Join with a new key, whatever the daemon held before.

        Args:
            config: The stored OAuth client.
            routes: The networks offered.

        Raises:
            ValueError: ``tailscale_not_configured``.
            VaultLockedError: If there is no data key on this box.
            TailscaleApiError: Tailscale's refusal of the OAuth client.
            subprocess.CalledProcessError: If ``tailscale up`` fails.
        """
        try:
            key = mint_key(config, name="hub", transport=self._transport)
        except TailscaleApiError as error:
            self._record.set(error.code, error.detail)
            raise
        key_path = TAILSCALE_STATE_DIR / TAILSCALE_KEY_FILE_NAME
        try:
            _write_private(key_path, key)
            _run_cli(
                tailscale_command(
                    "up",
                    f"--auth-key=file:{key_path}",
                    f"--timeout={TAILSCALE_UP_TIMEOUT_S - 10}s",
                    *up_flags(tag=config.tag, routes=routes),
                ),
                timeout_s=TAILSCALE_UP_TIMEOUT_S,
            )
        except (subprocess.SubprocessError, OSError) as error:
            self._record.set(TAILSCALE_CODE_JOIN_FAILED, _without(error, key))
            raise
        finally:
            key_path.unlink(missing_ok=True)
        self._record.set()

    def converge(self, config: TailscaleConfig, routes: list) -> str:
        """Bring the daemon onto the tailnet with the hub's prefs, when it is
        not.

        A daemon with no node joins with a new key while a complete OAuth
        client is stored; a daemon with one is brought up again only when
        its prefs differ.

        Args:
            config: The stored OAuth client.
            routes: The networks offered.

        Returns:
            A note for the apply summary, empty when nothing changed.

        Raises:
            subprocess.CalledProcessError: If ``tailscale up`` fails.
        """
        status = self._reader.survey()
        if not status.is_installed:
            return ""
        if not status.is_logged_in:
            if not config.is_configured:
                return ""
            try:
                self.join(config, routes)
            except (ValueError, VaultLockedError, TailscaleApiError):
                return ""
            return "Tailscale joined"
        if not config.tag:
            return ""
        prefs = self._reader.prefs()
        if is_prefs_current(prefs, tag=config.tag, routes=routes):
            return ""
        _run_cli(
            tailscale_command(
                "up",
                f"--timeout={TAILSCALE_UP_TIMEOUT_S - 10}s",
                *up_flags(
                    tag=config.tag,
                    routes=routes,
                    is_routes_accepted=bool(prefs.get("RouteAll")),
                ),
            ),
            timeout_s=TAILSCALE_UP_TIMEOUT_S,
        )
        self._record.set()
        return "Tailscale prefs set"

    def set_routes(self, is_accepted: bool) -> bool:
        """Have the daemon take the tailnet's subnet routes, or none.

        Args:
            is_accepted: Whether it takes them.

        Returns:
            True when the daemon's pref matches; nothing runs while it
            already did.
        """
        if bool(self._reader.prefs().get("RouteAll")) == is_accepted:
            return True
        return _run_cli(
            tailscale_command(
                "set", f"--accept-routes={'true' if is_accepted else 'false'}"
            ),
            is_checked=False,
            timeout_s=TAILSCALE_COMMAND_TIMEOUT_S,
        ).is_success

    def leave(self) -> None:
        """Take the hub's device off the tailnet; the daemon keeps running.

        Elsewhere the device is logged out. On Windows the daemon is stopped,
        its state deleted and the daemon started again with no node.

        Raises:
            subprocess.CalledProcessError: If the daemon refuses.
            OSError: If the state cannot be deleted.
        """
        status = self._reader.survey()
        if status.is_logged_in and hub_os() == PLATFORM_OS_WINDOWS:
            _forget_node()
        elif status.is_logged_in:
            _run_cli(tailscale_command("logout"), timeout_s=TAILSCALE_LOGOUT_TIMEOUT_S)
        self._record.set()


def _forget_node() -> None:
    """Stop the daemon, delete its state and start it again."""
    controller = process_controller()
    controller.stop(TAILSCALE_SUPERVISED_NAME)
    if TAILSCALE_STATE_DIR.exists():
        shutil.rmtree(TAILSCALE_STATE_DIR)
    TAILSCALE_STATE_DIR.mkdir(parents=True)
    TAILSCALE_STATE_DIR.chmod(0o700)
    controller.start(TAILSCALE_SUPERVISED_NAME)


def _write_private(path, text: str) -> None:
    """Write a file only its owner reads.

    Raises:
        OSError: When it cannot be written.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(text)


def _without(error: BaseException, key: str) -> str:
    """A failed command's words with the key taken out."""
    return command_failure_text(error).replace(key, "***")
