"""Setting a tunnel up and down at Cloudflare, running cloudflared, and
reading where it stands.

The set-up and the tear-down call Cloudflare when the person acts, and at no
other time. The applier makes the stored settings true: the tunnel's token
in a root-only file under the state root, and cloudflared under the
controller's name ``cloudflared``, which is a unit of its own on Linux and a
child of the hub's service on macOS and Windows. The status reads the
process and cloudflared's metrics on loopback, and calls nobody. Nothing
here prints a token.
"""

import re
import secrets
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

from neutrino_hub.exceptions import CloudflareApiError, VaultLockedError
from neutrino_hub.modules.cloudflare.api import CloudflareApi
from neutrino_hub.modules.cloudflare.config import CloudflareConfig
from neutrino_hub.modules.cloudflare.constants import (
    CLOUDFLARE_CHANGE_STARTED,
    CLOUDFLARE_CHANGE_STOPPED,
    CLOUDFLARE_CODE_HOSTNAME_TAKEN,
    CLOUDFLARE_CODE_SUBDOMAIN_INVALID,
    CLOUDFLARE_CODE_ZONE_UNKNOWN,
    CLOUDFLARE_DIR_MODE,
    CLOUDFLARE_DIR_NAME,
    CLOUDFLARE_FILE_MODE,
    CLOUDFLARE_LOG_LINES,
    CLOUDFLARE_LOOPBACK_HOST,
    CLOUDFLARE_LOOPBACK_PORT,
    CLOUDFLARE_METRIC_CONNECTIONS,
    CLOUDFLARE_METRIC_LOCATIONS,
    CLOUDFLARE_METRICS_PORT,
    CLOUDFLARE_METRICS_TIMEOUT_S,
    CLOUDFLARE_STATE_CONNECTED,
    CLOUDFLARE_STATE_CONNECTING,
    CLOUDFLARE_STATE_DISABLED,
    CLOUDFLARE_STATE_FAILED,
    CLOUDFLARE_STATE_NOT_CONFIGURED,
    CLOUDFLARE_STATE_VAULT_LOCKED,
    CLOUDFLARE_TOKEN_FILE_NAME,
    CLOUDFLARE_TUNNEL_NAME,
    CLOUDFLARED_BINARY_PATH,
    CLOUDFLARED_CONTROLLER_NAME,
    CLOUDFLARED_UNIT,
)
from neutrino_hub.platforms.detect import hub_platform, is_linux
from neutrino_hub.system.constants import SYSTEM_SYSTEMD_DIR
from neutrino_hub.utils.constants import (
    UTILS_DATA_DIR,
    UTILS_STATE_ROOT,
    is_dev_root_set,
)
from neutrino_hub.utils.json_file import write_generated

# One apply at a time, each on the settings as they stand.
CLOUDFLARE_APPLY_LOCK = threading.Lock()

# One DNS label: letters, digits and inner hyphens, at most 63 characters.
CLOUDFLARE_LABEL = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
# A line of cloudflared's metrics naming one connection's edge location.
CLOUDFLARE_LOCATION_LINE = re.compile(
    rf"^{CLOUDFLARE_METRIC_LOCATIONS}\{{(?P<labels>[^}}]*)\}}\s+(?P<value>\S+)"
)
CLOUDFLARE_LABEL_PAIR = re.compile(r'(\w+)="([^"]*)"')


def cloudflare_dir() -> Path:
    """The directory holding the tunnel's token file: ``<state>/cloudflare``."""
    return UTILS_STATE_ROOT / CLOUDFLARE_DIR_NAME


def token_file() -> Path:
    """The file cloudflared reads the tunnel's token from."""
    return cloudflare_dir() / CLOUDFLARE_TOKEN_FILE_NAME


def is_cloudflared_present() -> bool:
    """Whether the package's cloudflared is on this machine."""
    return CLOUDFLARED_BINARY_PATH.is_file()


def start_line() -> list:
    """cloudflared's command line, the one the Linux unit names too."""
    return [
        str(CLOUDFLARED_BINARY_PATH),
        "tunnel",
        "--no-autoupdate",
        "--metrics",
        f"{CLOUDFLARE_LOOPBACK_HOST}:{CLOUDFLARE_METRICS_PORT}",
        "run",
        "--token-file",
        str(token_file()),
    ]


def checked_subdomain(subdomain: str) -> str:
    """A subdomain as the hub stores it: lower case, its labels checked.

    Args:
        subdomain: What the person typed.

    Returns:
        The subdomain.

    Raises:
        CloudflareApiError: ``cloudflare_subdomain_invalid {subdomain}`` for
            one that is not one or more DNS labels.
    """
    name = subdomain.strip().lower()
    labels = name.split(".")
    if not name or not all(CLOUDFLARE_LABEL.match(label) for label in labels):
        raise CloudflareApiError(CLOUDFLARE_CODE_SUBDOMAIN_INVALID, subdomain=subdomain)
    return name


def tunnel_name(hub_name: str) -> str:
    """The name of the tunnel the hub creates.

    Args:
        hub_name: The hub's own name.

    Returns:
        ``neutrino-<name>-<four hex digits>``, the name in lower case with
        every other character a hyphen.
    """
    cleaned = re.sub(r"[^a-z0-9]+", "-", hub_name.lower()).strip("-") or "hub"
    return CLOUDFLARE_TUNNEL_NAME.format(name=f"{cleaned}-{secrets.token_hex(2)}")


def set_up(
    api: CloudflareApi,
    config: CloudflareConfig,
    *,
    zones: list,
    zone: str,
    subdomain: str,
    hub_name: str,
    store: Callable[[CloudflareConfig], None],
) -> None:
    """Make the tunnel answer at a hostname: the tunnel, its ingress and the
    hostname's record.

    The name is checked free first. A tunnel the hub created before is kept;
    a record of the hub's at another name is deleted once the new one
    exists. Each step stores what it created, so a failure leaves nothing
    the settings do not name.

    Args:
        api: Cloudflare under the stored token.
        config: The stored settings, changed in place.
        zones: The :class:`CloudflareZone` rows the token reads.
        zone: The domain picked.
        subdomain: The name before it, already checked.
        hub_name: The hub's name, for a new tunnel's.
        store: Writes the settings.

    Raises:
        CloudflareApiError: ``cloudflare_zone_unknown {zone}``;
            ``cloudflare_hostname_taken {hostname, detail}`` for a record of
            that name that is not the hub's; Cloudflare's refusals.
    """
    picked = next((row for row in zones if row.name == zone), None)
    if picked is None:
        raise CloudflareApiError(CLOUDFLARE_CODE_ZONE_UNKNOWN, zone=zone)
    hostname = f"{subdomain}.{picked.name}"
    if config.tunnel_id and config.account_id != picked.account_id:
        tear_down(api, config)
        config.tunnel_id = ""
        config.tunnel_name = ""
        config.tunnel_token_sealed = {}
        config.record_id = ""
        store(config)
    own = config.record_id if hostname == config.hostname else ""
    existing = api.records(picked.zone_id, hostname)
    others = [row for row in existing if row.record_id != own]
    if others:
        raise CloudflareApiError(
            CLOUDFLARE_CODE_HOSTNAME_TAKEN,
            hostname=hostname,
            detail=f"{others[0].record_type} {others[0].content}",
        )
    config.account_id = picked.account_id
    if not config.tunnel_id:
        name = tunnel_name(hub_name)
        config.tunnel_id = api.create_tunnel(picked.account_id, name)
        config.tunnel_name = name
        store(config)
    if not config.tunnel_token_sealed:
        config.set_tunnel_token(api.tunnel_token(picked.account_id, config.tunnel_id))
        store(config)
    api.put_ingress(
        picked.account_id,
        config.tunnel_id,
        hostname=hostname,
        port=CLOUDFLARE_LOOPBACK_PORT,
    )
    if own and any(row.record_id == own for row in existing):
        return
    old_zone_id, old_record_id = config.zone_id, config.record_id
    config.record_id = api.create_tunnel_record(
        picked.zone_id, hostname, config.tunnel_id
    )
    config.zone = picked.name
    config.zone_id = picked.zone_id
    config.subdomain = subdomain
    store(config)
    if old_record_id:
        api.delete_record(old_zone_id, old_record_id)


def tear_down(api: CloudflareApi, config: CloudflareConfig) -> None:
    """Delete the hostname's record and the tunnel the hub created.

    cloudflared is stopped first by the caller, so the tunnel holds no
    connection of its own.

    Args:
        api: Cloudflare under the stored token.
        config: The stored settings.

    Raises:
        CloudflareApiError: Cloudflare's refusals; a record or a tunnel
            already gone is none.
    """
    if config.record_id and config.zone_id:
        api.delete_record(config.zone_id, config.record_id)
    if config.tunnel_id and config.account_id:
        api.delete_tunnel(config.account_id, config.tunnel_id)


def parse_metrics(text: str) -> tuple:
    """The connections cloudflared's metrics name.

    Args:
        text: The body of ``/metrics``.

    Returns:
        ``(count, locations)``: the connections cloudflared holds, and the
        current edge location of each, in the order of the connections'
        ids.
    """
    count = 0
    current = {}
    for line in text.splitlines():
        if line.startswith(CLOUDFLARE_METRIC_CONNECTIONS + " "):
            try:
                count = int(float(line.split()[-1]))
            except ValueError:
                count = 0
            continue
        matched = CLOUDFLARE_LOCATION_LINE.match(line)
        if matched is None:
            continue
        labels = dict(CLOUDFLARE_LABEL_PAIR.findall(matched.group("labels")))
        try:
            is_current = float(matched.group("value")) == 1.0
        except ValueError:
            is_current = False
        if is_current and labels.get("edge_location"):
            current[labels.get("connection_id", "")] = labels["edge_location"]
    locations = [current[key] for key in sorted(current, key=_id_order)]
    return count, locations[:count] if count else []


def read_metrics() -> str:
    """cloudflared's metrics on loopback; empty when nothing answers."""
    url = f"http://{CLOUDFLARE_LOOPBACK_HOST}:{CLOUDFLARE_METRICS_PORT}/metrics"
    try:
        with urllib.request.urlopen(
            url, timeout=CLOUDFLARE_METRICS_TIMEOUT_S
        ) as answer:
            return answer.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError, ValueError):
        return ""


def _id_order(connection_id: str) -> tuple:
    """A connection id's place: numbers in order, then any other text."""
    return (
        (0, int(connection_id), "")
        if connection_id.isdigit()
        else (1, 0, connection_id)
    )


class CloudflareApplier:
    """Makes the stored settings the cloudflared that runs."""

    def __init__(self, *, controller):
        """
        Args:
            controller: The process controller the hub runs its daemons with.
        """
        self._controller = controller

    def apply(self, config: CloudflareConfig, *, is_restarted: bool = False) -> str:
        """Run cloudflared while the way in is on and configured, else stop it.

        Nothing is started again when cloudflared runs and its token file
        already held the token, unless asked.

        Args:
            config: The stored settings.
            is_restarted: Whether a running cloudflared is started again anyway.

        Returns:
            ``cloudflared_started`` or ``cloudflared_stopped`` for what
            changed, empty when nothing did.

        Raises:
            OSError: If the file cannot be written.
            subprocess.CalledProcessError: If the system refuses the unit.
        """
        with CLOUDFLARE_APPLY_LOCK:
            if not (
                config.is_enabled and config.is_configured and is_cloudflared_present()
            ):
                return self._stop()
            try:
                token = config.tunnel_token()
            except (VaultLockedError, ValueError):
                return self._stop()
            is_changed = self._write_token(token)
            if not self._is_unit_owned():
                return ""
            if not is_changed and not is_restarted and self._is_running():
                return ""
            self._start()
            return CLOUDFLARE_CHANGE_STARTED

    def _write_token(self, token: str) -> bool:
        """Write the token file root-only; whether its content changed."""
        path = token_file()
        try:
            if path.read_text(encoding="utf-8") == token:
                return False
        except OSError:
            pass
        cloudflare_dir().mkdir(mode=CLOUDFLARE_DIR_MODE, parents=True, exist_ok=True)
        write_generated(path, token, mode=CLOUDFLARE_FILE_MODE)
        hub_platform().make_root_only(path)
        return True

    def _start(self) -> None:
        """Hand the start line over and run cloudflared on it."""
        name = CLOUDFLARED_CONTROLLER_NAME
        if is_linux():
            self._refresh_unit()
        else:
            self._controller.set_start_line(name, start_line(), {}, None)
        if self._controller.is_enabled(name):
            self._controller.restart(name)
            return
        self._controller.enable(name)
        if is_linux():
            self._controller.restart(name)

    def _stop(self) -> str:
        """Stop cloudflared, forget its start line and delete the token file."""
        name = CLOUDFLARED_CONTROLLER_NAME
        note = ""
        if self._is_unit_owned() and self._is_standing():
            try:
                self._controller.stop(name)
            except (RuntimeError, subprocess.SubprocessError, KeyError):
                pass
            self._controller.disable(name)
            if not is_linux():
                self._controller.set_start_line(name, None, {}, None)
            note = CLOUDFLARE_CHANGE_STOPPED
        token_file().unlink(missing_ok=True)
        return note

    def _is_standing(self) -> bool:
        """Whether cloudflared runs or would start with the machine."""
        try:
            status = self._controller.status(CLOUDFLARED_CONTROLLER_NAME)
        except (KeyError, OSError):
            return False
        return status.is_active or status.is_enabled

    def _is_running(self) -> bool:
        """Whether cloudflared runs now."""
        try:
            return self._controller.is_active(CLOUDFLARED_CONTROLLER_NAME)
        except (KeyError, OSError):
            return False

    def _is_unit_owned(self) -> bool:
        """Whether this hub drives cloudflared; a development root on Linux
        drives no units."""
        return not (is_linux() and is_dev_root_set())

    def _refresh_unit(self) -> None:
        """Install or update the unit."""
        text = (UTILS_DATA_DIR / "services" / CLOUDFLARED_UNIT).read_text(
            encoding="utf-8"
        )
        path = SYSTEM_SYSTEMD_DIR / CLOUDFLARED_UNIT
        try:
            if path.read_text(encoding="utf-8") == text:
                return
        except OSError:
            pass
        path.write_text(text, encoding="utf-8")
        self._controller.reload()


class CloudflareStatus:
    """Where the way in stands, read from the settings, the process and
    cloudflared's metrics, and the last refusal Cloudflare gave the hub."""

    def __init__(self, *, controller, metrics: Callable[[], str] = read_metrics):
        """
        Args:
            controller: The process controller the hub runs its daemons with.
            metrics: Returns the body of cloudflared's ``/metrics``, empty
                when nothing answers.
        """
        self._controller = controller
        self._metrics = metrics
        self._lock = threading.Lock()
        self._refusal = ("", "")

    def note_refusal(self, state: str, detail: str) -> None:
        """Keep the state a refused call leaves the way in in.

        Args:
            state: ``token_refused`` or ``hostname_taken``; empty clears it.
            detail: Cloudflare's words, the view's ``last_error``.
        """
        with self._lock:
            self._refusal = (state, detail)

    def view(self, config: CloudflareConfig) -> dict:
        """Where the way in stands now.

        Args:
            config: The stored settings.

        Returns:
            ``{state, last_error, connections}``, ``connections`` the edge
            location of each connection cloudflared holds.
        """
        state, last_error = self._settled(config)
        if state:
            return {"state": state, "last_error": last_error, "connections": []}
        if not self._process_id():
            lines = self._output()
            if lines:
                return {
                    "state": CLOUDFLARE_STATE_FAILED,
                    "last_error": lines[-1],
                    "connections": [],
                }
            return {
                "state": CLOUDFLARE_STATE_CONNECTING,
                "last_error": "",
                "connections": [],
            }
        count, locations = parse_metrics(self._metrics())
        if count > 0:
            return {
                "state": CLOUDFLARE_STATE_CONNECTED,
                "last_error": "",
                "connections": locations,
            }
        return {
            "state": CLOUDFLARE_STATE_CONNECTING,
            "last_error": "",
            "connections": [],
        }

    def _settled(self, config: CloudflareConfig) -> tuple:
        """The state the settings or a refusal decide alone, empty when the
        process decides it."""
        if not config.is_enabled:
            return CLOUDFLARE_STATE_DISABLED, ""
        with self._lock:
            refusal = self._refusal
        if refusal[0]:
            return refusal
        if not config.has_token:
            return CLOUDFLARE_STATE_NOT_CONFIGURED, ""
        try:
            config.token()
            config.tunnel_token()
        except (VaultLockedError, ValueError):
            return CLOUDFLARE_STATE_VAULT_LOCKED, ""
        if not config.is_configured:
            return CLOUDFLARE_STATE_NOT_CONFIGURED, ""
        return "", ""

    def _process_id(self) -> int:
        """cloudflared's process id now, 0 when none runs."""
        try:
            return self._controller.process_id(CLOUDFLARED_CONTROLLER_NAME)
        except (KeyError, OSError, NotImplementedError):
            return 0

    def _output(self) -> list:
        """cloudflared's last lines, of the run going on or the last one."""
        try:
            lines = self._controller.run_output(
                CLOUDFLARED_CONTROLLER_NAME, line_count=CLOUDFLARE_LOG_LINES
            )
        except (KeyError, OSError):
            return []
        return [line for line in lines if line.strip()]
