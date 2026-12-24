"""The client's tailscaled, driven as root by the client daemon.

The daemon's service runs only while Tailscale is in use: ``tailscale_on``
keeps the file ``tailscale_in_use``, starts the service and brings the
daemon up on the tailnet the hub names, with a key when it holds no node of
that tailnet; ``tailscale_off`` brings it down, keeping its node, and stops
the service. On Windows the client daemon runs tailscaled as its own child
in place of a service. ``tailscale_status`` reads where it stands, and
``tailscale_routes`` sets whether it accepts the tailnet's subnet routes and
which of this machine's networks stay on its own routes. Every change of
prefs runs as root, since tailscaled takes them from root alone, and every
command names the client's own socket.

A key reaches ``tailscale up`` in a file only root reads, deleted after the
command; it never stands in a command line or in a log.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import json
import os
import re
import subprocess
import time

from neutrino_client import bundled
from neutrino_client.core import files
from neutrino_client.core.easytier_config import is_hostname
from neutrino_client.core.subnet_routes import is_route
from neutrino_client.tailscale.constants import (
    CLIENT_TAILSCALE_COMMAND_TIMEOUT_S,
    CLIENT_TAILSCALE_IN_USE_FILE_NAME,
    CLIENT_TAILSCALE_KEY_FILE_NAME,
    CLIENT_TAILSCALE_START_POLL_S,
    CLIENT_TAILSCALE_START_WAIT_S,
    CLIENT_TAILSCALE_UP_TIMEOUT_S,
    TAILSCALE_BACKEND_NO_STATE,
    TAILSCALE_BACKENDS_WITHOUT_LOGIN,
    TAILSCALE_DAEMON_DOWN_MARKS,
    TAILSCALE_KEY_REFUSED_MARKS,
)

# What a tailnet's name, its MagicDNS suffix, may be.
TAILNET_PATTERN = re.compile(r"[A-Za-z0-9.-]{0,255}")
# What a key may be: one word of printable characters.
AUTH_KEY_PATTERN = re.compile(r"[!-~]{1,1024}")


def parse_status(text: str) -> "dict | None":
    """``tailscale status --json`` as the driver reads it.

    Args:
        text: What the command printed.

    Returns:
        ``{"backend_state", "tailnet", "address", "peers", "routes"}``, each
        peer ``{"address", "fqdn", "is_online"}``, and ``routes`` the subnet
        routes the peers offer, sorted; None for text that is not the
        status.
    """
    try:
        status = json.loads(text)
    except ValueError:
        return None
    if not isinstance(status, dict):
        return None
    tailnet = status.get("CurrentTailnet")
    suffix = str(status.get("MagicDNSSuffix", "") or "")
    if isinstance(tailnet, dict) and tailnet.get("MagicDNSSuffix"):
        suffix = str(tailnet["MagicDNSSuffix"])
    peers = []
    routes = set()
    for entry in (status.get("Peer") or {}).values():
        if not isinstance(entry, dict):
            continue
        routes.update(str(route) for route in entry.get("PrimaryRoutes") or [])
        peers.append(
            {
                "address": _ipv4_first(entry.get("TailscaleIPs")),
                "fqdn": str(entry.get("DNSName", "") or "").rstrip("."),
                "is_online": bool(entry.get("Online")),
            }
        )
    return {
        "backend_state": str(status.get("BackendState", "") or ""),
        "tailnet": suffix,
        "address": _ipv4_first(status.get("TailscaleIPs")),
        "peers": peers,
        "routes": sorted(routes),
    }


def _ipv4_first(addresses) -> str:
    """The first IPv4 address of a list, else the first address."""
    found = [str(text) for text in addresses or []]
    for text in found:
        if "." in text:
            return text
    return found[0] if found else ""


def _refusal(code: str, params: "dict | None" = None) -> dict:
    return {"code": code, "params": dict(params or {})}


def _words(result) -> str:
    """A finished CLI's last words."""
    return (result.stderr or result.stdout or "").strip()[-200:]


class ClientTailscaleRoot:
    """The client's tailscaled, as root: its service, its node and its prefs."""

    def __init__(
        self,
        *,
        platform,
        state_dir: str,
        log=print,
        run=None,
        sleep=None,
        child=None,
    ):
        """
        Args:
            platform: The machine's platform: it starts and stops the
                service and names the socket and the device.
            state_dir: The client daemon's root-owned directory, where the
                in-use file and the key file live.
            log: Callable used for progress messages; it never sees a key.
            run: ``run(command, timeout_s)`` returns a completed process;
                None runs the command.
            sleep: Waits a number of seconds; None uses ``time.sleep``.
            child: The supervisor that runs tailscaled as the client
                daemon's child, its command :meth:`child_command`; None
                starts and stops the platform's service.
        """
        self._platform = platform
        self._child = child
        self._in_use_path = os.path.join(state_dir, CLIENT_TAILSCALE_IN_USE_FILE_NAME)
        self._key_path = os.path.join(state_dir, CLIENT_TAILSCALE_KEY_FILE_NAME)
        self._log = log
        self._run = run if run is not None else self._run_cli
        self._sleep = sleep if sleep is not None else time.sleep

    @property
    def is_in_use(self) -> bool:
        """Whether Tailscale is in use, as the in-use file says."""
        return os.path.exists(self._in_use_path)

    def restore(self) -> None:
        """At the daemon's start: the service running exactly while in use.

        Raises:
            OSError: When a start fails.
        """
        self._switch(self.is_in_use)

    def child_command(self) -> "tuple[list, dict] | None":
        """tailscaled's start line as the client daemon's child.

        Returns:
            The platform's ``(argv, env)`` while Tailscale is in use; None
            otherwise.
        """
        if not self.is_in_use:
            return None
        return self._platform.tailscale_child_command()

    def on(self, request: dict) -> "dict | None":
        """Bring the client's tailscaled onto the hub's tailnet.

        Args:
            request: ``{tailnet, hostname, auth_key, is_routes_accepted}``;
                ``auth_key`` empty when the client holds none, and the
                routes accepted unless ``is_routes_accepted`` is false.

        Returns:
            None once ``tailscale up`` returned; else a refusal:
            ``overlay_request_invalid`` for a tailnet, a hostname or a key
            it does not take, ``overlay_key_needed`` when the daemon holds no node of that
            tailnet and no key came, ``overlay_key_refused`` when Tailscale
            refused the key, ``overlay_join_failed {detail}`` otherwise, and
            ``overlay_daemon_down`` when the daemon does not answer.

        Raises:
            OSError: When the service cannot be started or a file written.
        """
        tailnet = request.get("tailnet")
        hostname = request.get("hostname", "")
        key = request.get("auth_key", "")
        if not isinstance(tailnet, str) or not TAILNET_PATTERN.fullmatch(tailnet):
            return _refusal("overlay_request_invalid")
        if not isinstance(hostname, str) or (hostname and not is_hostname(hostname)):
            return _refusal("overlay_request_invalid")
        if not isinstance(key, str) or (key and not AUTH_KEY_PATTERN.fullmatch(key)):
            return _refusal("overlay_request_invalid")
        is_routes_accepted = request.get("is_routes_accepted") is not False
        files.write_text(self._in_use_path, "", mode=0o600)
        self._switch(True)
        status = self._started_status()
        if status is None:
            return _refusal("overlay_daemon_down")
        if status["tailnet"] and status["tailnet"] != tailnet:
            self._log("Tailscale: leaving another tailnet")
            self._run(["logout"], CLIENT_TAILSCALE_COMMAND_TIMEOUT_S)
            status = {**status, "backend_state": TAILSCALE_BACKENDS_WITHOUT_LOGIN[0]}
        is_logged_out = status["backend_state"] in TAILSCALE_BACKENDS_WITHOUT_LOGIN
        if is_logged_out and not key:
            return _refusal("overlay_key_needed")
        words = ["up", *self.up_flags(hostname, is_routes_accepted)]
        if is_logged_out:
            files.write_text(self._key_path, key, mode=0o600)
            words.append(f"--auth-key=file:{self._key_path}")
        try:
            result = self._run(words, CLIENT_TAILSCALE_UP_TIMEOUT_S)
        finally:
            if os.path.exists(self._key_path):
                os.unlink(self._key_path)
        if result.returncode == 0:
            self._log("Tailscale up")
            return None
        detail = _words(result).replace(key, "***") if key else _words(result)
        if any(mark in detail.lower() for mark in TAILSCALE_KEY_REFUSED_MARKS):
            return _refusal("overlay_key_refused", {"detail": detail})
        return _refusal("overlay_join_failed", {"detail": detail})

    def off(self, _request: dict) -> "dict | None":
        """Bring the daemon down, keeping its node, and stop its service.

        Returns:
            None.

        Raises:
            OSError: When the in-use file cannot be removed.
        """
        if self.is_in_use:
            self._run(["down"], CLIENT_TAILSCALE_COMMAND_TIMEOUT_S)
            os.unlink(self._in_use_path)
            self._log("Tailscale not in use")
        self._switch(False)
        self._platform.keep_tailscale_networks_local([])
        return None

    def routes(self, request: dict) -> "dict | None":
        """Set whether the tailnet's subnet routes are accepted.

        Args:
            request: ``{is_routes_accepted, local_networks}``: the switch,
                and this machine's networks that stay on its own routes
                while it is on. Text that is not a network is dropped.

        Returns:
            None once set; ``overlay_routes_failed {detail}`` when
            ``tailscale set`` fails.

        Raises:
            OSError: When a network cannot be kept local.
        """
        is_accepted = request.get("is_routes_accepted") is not False
        networks = request.get("local_networks")
        kept = (
            [text for text in networks or [] if is_route(text)] if is_accepted else []
        )
        if is_accepted:
            self._platform.keep_tailscale_networks_local(kept)
        result = self._run(
            ["set", f"--accept-routes={'true' if is_accepted else 'false'}"],
            CLIENT_TAILSCALE_COMMAND_TIMEOUT_S,
        )
        if result.returncode != 0:
            return _refusal("overlay_routes_failed", {"detail": _words(result)})
        if not is_accepted:
            self._platform.keep_tailscale_networks_local([])
        self._log(f"Tailscale routes accepted: {is_accepted}, kept local: {kept}")
        return None

    def status(self) -> dict:
        """Where the daemon stands.

        Returns:
            ``{"tailscale": None}`` while it does not answer, else
            ``{"tailscale": {backend_state, tailnet, address, peers}}``.
        """
        return {"tailscale": self._status()}

    def up_flags(self, hostname: str, is_routes_accepted: bool = True) -> list:
        """The prefs every ``tailscale up`` of the client states.

        Args:
            hostname: What the machine is called on the tailnet; empty takes
                the system's name.
            is_routes_accepted: Whether the tailnet's subnet routes are
                accepted.

        Returns:
            ``--reset``, no DNS from the tailnet, its routes as the switch
            says, the name, on Linux no firewall rules of the daemon's own,
            and on Windows the daemon kept running with nobody signed in.
        """
        flags = [
            "--reset",
            "--accept-dns=false",
            f"--accept-routes={'true' if is_routes_accepted else 'false'}",
        ]
        if hostname:
            flags.append(f"--hostname={hostname}")
        if self._platform.os_name == "linux":
            flags.append("--netfilter-mode=off")
        if self._platform.os_name == "windows":
            flags.append("--unattended")
        flags.append(f"--timeout={int(CLIENT_TAILSCALE_UP_TIMEOUT_S) - 15}s")
        return flags

    def _switch(self, is_on: bool) -> None:
        """Start the daemon, or stop it: the child when there is one, else the service."""
        if self._child is None:
            self._platform.switch_tailscale_service(is_on)
        elif not (is_on and self._child.is_running):
            self._child.apply()

    def _status(self) -> "dict | None":
        result = self._run(["status", "--json"], CLIENT_TAILSCALE_COMMAND_TIMEOUT_S)
        if any(mark in _words(result).lower() for mark in TAILSCALE_DAEMON_DOWN_MARKS):
            return None
        return parse_status(result.stdout or "")

    def _started_status(self) -> "dict | None":
        """The status once the new daemon has left NoState; None if it does not answer."""
        waited = 0.0
        while True:
            asked_at = time.monotonic()
            status = self._status()
            waited += time.monotonic() - asked_at
            is_read = (
                status is not None
                and status["backend_state"] != TAILSCALE_BACKEND_NO_STATE
            )
            if is_read or waited >= CLIENT_TAILSCALE_START_WAIT_S:
                return status
            self._sleep(CLIENT_TAILSCALE_START_POLL_S)
            waited += CLIENT_TAILSCALE_START_POLL_S

    def _run_cli(self, words: list, timeout_s: float):
        """Run the carried ``tailscale`` as root against the client's daemon."""
        path = bundled.bundled_path("tailscale")
        command = [
            path,
            f"--socket={self._platform.tailscale_socket_address()}",
            *words,
        ]
        try:
            return subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as error:
            return subprocess.CompletedProcess(command, 1, "", str(error))
