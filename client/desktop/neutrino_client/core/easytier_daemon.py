"""What the EasyTier daemon keeps this machine joined to, and what it answers.

The daemon holds two kinds of membership in one root-owned directory: a
manual network is one file under ``networks/``, which the core reads through
``--config-dir``; the console is ``console.json``, whose address the core
takes as ``--config-server``, with ``--secure-mode=true`` when it is set.
The core's environment carries none of its own ``ET_`` variables, so only
its arguments configure it. What is in the directory is the whole state: a start
reads it back and runs the core to match, and a request changes it and
restarts the core.

One request is one JSON object with a ``verb``:

    {"verb": "join", "network_name", "network_secret", "peer", "hostname",
     "routes"}
    {"verb": "join_console", "config_server", "is_secure_mode"}
    {"verb": "leave", "network_name"}
    {"verb": "leave_console"}
    {"verb": "netbird_on"}
    {"verb": "netbird_off"}
    {"verb": "tailscale_on", "tailnet", "hostname", "auth_key",
     "is_routes_accepted"}
    {"verb": "tailscale_off"}
    {"verb": "tailscale_routes", "is_routes_accepted", "local_networks"}
    {"verb": "tailscale_status"}
    {"verb": "status"}

Every accepted request is answered with the status, ``{"networks",
"console", "is_running", "is_netbird_on"}``, ``console`` being ``{"digest",
"is_secure_mode"}`` or None; a refusal is ``{"code", "params"}``. Neither
ever carries a secret or a console's address.

The daemon also runs the client's NetBird service while NetBird is in use:
``netbird_on`` keeps the file ``netbird_in_use`` and starts the service,
``netbird_off`` removes the file and stops it, and a start of the daemon
starts or stops the service as the file says. It runs the client's Tailscale
the same way, with the file ``tailscale_in_use``, and runs every
``tailscale`` command that changes the daemon's prefs, which tailscaled takes
from root alone (:mod:`neutrino_client.tailscale.service`); ``tailscale_on``
is answered with the status or a refusal, ``tailscale_status`` with
``{"tailscale"}``, and neither ever carries a key.

The daemon also keeps which account's client holds the machine, through
``hold`` and ``holder`` (:mod:`neutrino_client.core.client_hold`).
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import hashlib
import json
import os
import threading

from neutrino_client.constants import (
    CLIENT_EASYTIER_CONFIG_SUFFIX,
    CLIENT_EASYTIER_CONSOLE_FILE_NAME,
    CLIENT_EASYTIER_NETWORKS_DIR_NAME,
    CLIENT_EASYTIER_RPC_PORTAL,
)
from neutrino_client.core import files
from neutrino_client.exceptions import PlatformUnsupportedError
from neutrino_client.core.client_hold import VERB_HOLD, VERB_HOLDER, ClientHold
from neutrino_client.netbird.constants import CLIENT_NETBIRD_IN_USE_FILE_NAME
from neutrino_client.core.easytier_config import (
    easytier_route,
    is_console_address,
    is_hostname,
    is_network_name,
    is_peer_uri,
    render_easytier_config,
)

VERB_JOIN = "join"
VERB_JOIN_CONSOLE = "join_console"
VERB_LEAVE = "leave"
VERB_LEAVE_CONSOLE = "leave_console"
VERB_STATUS = "status"
VERB_NETBIRD_ON = "netbird_on"
VERB_NETBIRD_OFF = "netbird_off"
VERB_TAILSCALE_ON = "tailscale_on"
VERB_TAILSCALE_OFF = "tailscale_off"
VERB_TAILSCALE_STATUS = "tailscale_status"
VERB_TAILSCALE_ROUTES = "tailscale_routes"
VERBS_TAILSCALE = (
    VERB_TAILSCALE_ON,
    VERB_TAILSCALE_OFF,
    VERB_TAILSCALE_STATUS,
    VERB_TAILSCALE_ROUTES,
)
# The core's own environment variables; every one the daemon inherited is
# dropped, so only its arguments configure the core.
CORE_ENV_PREFIX = "ET_"
# What the core prints: warnings and worse.
CORE_LOG_LEVEL = "warn"
# The most a network's secret may be.
SECRET_LIMIT_CHARS = 4096
# The most subnet routes a network's file may name.
ROUTES_LIMIT = 256


def console_digest(config_server: str) -> str:
    """A console's address as a status may name it.

    Args:
        config_server: The address, token included.

    Returns:
        Its SHA-256, in hex.
    """
    return hashlib.sha256(config_server.encode("utf-8")).hexdigest()


def _refusal(code: str, params: "dict | None" = None) -> dict:
    return {"code": code, "params": dict(params or {})}


def _is_route_list(routes) -> bool:
    """Whether a join's ``routes`` is a list of subnet routes a file may name."""
    return (
        isinstance(routes, list)
        and len(routes) <= ROUTES_LIMIT
        and all(isinstance(route, str) and easytier_route(route) for route in routes)
    )


def _text(request: dict, key: str) -> "str | None":
    """One string field of a request, stripped; None when it is not a string."""
    value = request.get(key)
    return value.strip() if isinstance(value, str) else None


class EasytierDaemon:
    """The daemon's state and the requests that change it."""

    def __init__(
        self,
        *,
        state_dir: str,
        core_path: str,
        supervisor=None,
        log=print,
        watch_process=None,
        switch_netbird=None,
        tailscale=None,
        restore_routes=None,
    ):
        """
        Args:
            state_dir: The root-owned directory the state lives in.
            core_path: The carried easytier-core, empty when this install
                carries none.
            supervisor: What runs the core; its ``apply()`` is called after
                every change and ``is_running`` read for a status. None runs
                nothing.
            log: Callable used for progress messages; it never sees a
                secret or a console's address.
            watch_process: ``watch_process(pid)`` returns a watch on the
                process of the client that holds the machine; None watches
                nothing.
            switch_netbird: ``switch_netbird(is_on)`` starts the client's
                NetBird service, or stops it, raising OSError when a start
                fails; None runs nothing.
            tailscale: The client's tailscaled as root, a
                :class:`neutrino_client.tailscale.service.ClientTailscaleRoot`;
                None answers its verbs with ``bundle_missing``.
            restore_routes: Called after each start or stop of the core;
                adds back the routes to this machine's own networks a core
                removed, and returns each one added. None adds nothing.
        """
        self._state_dir = state_dir
        self._networks_dir = os.path.join(state_dir, CLIENT_EASYTIER_NETWORKS_DIR_NAME)
        self._console_path = os.path.join(state_dir, CLIENT_EASYTIER_CONSOLE_FILE_NAME)
        self._netbird_path = os.path.join(state_dir, CLIENT_NETBIRD_IN_USE_FILE_NAME)
        self._switch_netbird = switch_netbird
        self._tailscale = tailscale
        self._restore_routes = restore_routes
        # Tailscale's steps take up to a minute, so they hold a lock of their
        # own and every other request goes on meanwhile.
        self._tailscale_lock = threading.Lock()
        self._core_path = core_path
        self._supervisor = supervisor
        self._log = log
        self._lock = threading.Lock()
        self._hold = ClientHold(watch_process=watch_process, log=log)

    @property
    def networks_dir(self) -> str:
        """The directory the core reads the manual networks from."""
        return self._networks_dir

    def restore(self) -> None:
        """Run the core and the NetBird service to match what the state directory holds.

        Raises:
            OSError: When the networks' directory cannot be made.
        """
        os.makedirs(self._networks_dir, mode=0o700, exist_ok=True)
        networks = self.networks()
        console = self.console()
        is_netbird_on = os.path.exists(self._netbird_path)
        self._log(
            f"restored {len(networks)} network(s)"
            + (" and a console" if console else "")
            + (", NetBird in use" if is_netbird_on else ", NetBird not in use")
        )
        self._apply()
        try:
            self._switch(is_netbird_on)
        except OSError as error:
            self._log(f"could not start NetBird: {error}")
        if self._tailscale is not None:
            try:
                self._tailscale.restore()
            except (OSError, PlatformUnsupportedError) as error:
                self._log(f"could not start Tailscale: {error}")

    def networks(self) -> list:
        """The manual networks configured, by name.

        Returns:
            The names, sorted.
        """
        try:
            names = os.listdir(self._networks_dir)
        except OSError:
            return []
        return sorted(
            name[: -len(CLIENT_EASYTIER_CONFIG_SUFFIX)]
            for name in names
            if name.endswith(CLIENT_EASYTIER_CONFIG_SUFFIX)
            and is_network_name(name[: -len(CLIENT_EASYTIER_CONFIG_SUFFIX)])
        )

    def console(self) -> "dict | None":
        """The console configured.

        Returns:
            ``{"config_server", "is_secure_mode"}``, or None when there is
            none or its file is not one the daemon wrote.
        """
        data = files.read_json(self._console_path)
        address = data.get("config_server")
        if not isinstance(address, str) or not is_console_address(address):
            return None
        return {
            "config_server": address,
            "is_secure_mode": data.get("is_secure_mode") is True,
        }

    def core_command(self) -> "tuple[list, dict] | None":
        """The core's argument vector and environment for what is configured.

        Returns:
            ``(argv, env)``; None when nothing is configured or this install
            carries no core, since a core with neither a network nor a
            console runs a default network of its own.
        """
        networks = self.networks()
        console = self.console()
        if not self._core_path or (not networks and console is None):
            return None
        argv = [
            self._core_path,
            "--rpc-portal",
            CLIENT_EASYTIER_RPC_PORTAL,
            "--console-log-level",
            CORE_LOG_LEVEL,
        ]
        if networks:
            argv += ["--config-dir", self._networks_dir]
        if console is not None:
            argv += ["--config-server", console["config_server"]]
            if console["is_secure_mode"]:
                argv.append("--secure-mode=true")
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.upper().startswith(CORE_ENV_PREFIX)
        }
        return argv, env

    def status(self) -> dict:
        """What is configured and whether the core runs.

        Returns:
            ``{"networks", "console", "is_running"}``.
        """
        console = self.console()
        return {
            "networks": self.networks(),
            "console": (
                {
                    "digest": console_digest(console["config_server"]),
                    "is_secure_mode": console["is_secure_mode"],
                }
                if console is not None
                else None
            ),
            "is_running": bool(
                self._supervisor is not None and self._supervisor.is_running
            ),
            "is_netbird_on": os.path.exists(self._netbird_path),
        }

    def handle(self, request, peer=None) -> dict:
        """Answer one request.

        Args:
            request: The decoded request.
            peer: Who asks, as the socket says, ``{"account", "pid"}``;
                None where it could not tell.

        Returns:
            The status after it, the hold's answer, or ``{"code", "params"}``.
        """
        if not isinstance(request, dict):
            return _refusal("overlay_request_invalid")
        verb = request.get("verb")
        if verb in (VERB_HOLD, VERB_HOLDER):
            return self._hold.handle(verb, peer)
        if verb in VERBS_TAILSCALE:
            return self._handle_tailscale(verb, request)
        handlers = {
            VERB_JOIN: self._join,
            VERB_JOIN_CONSOLE: self._join_console,
            VERB_LEAVE: self._leave,
            VERB_LEAVE_CONSOLE: self._leave_console,
            VERB_NETBIRD_ON: self._netbird_on,
            VERB_NETBIRD_OFF: self._netbird_off,
            VERB_STATUS: lambda _request: None,
        }
        handler = handlers.get(verb) if isinstance(verb, str) else None
        if handler is None:
            return _refusal("overlay_request_invalid")
        with self._lock:
            try:
                refusal = handler(request)
            except OSError as error:
                self._log(f"{verb}: {error.strerror or error}")
                return _refusal(
                    "overlay_restart_failed",
                    {"detail": str(error.strerror or error)[:200]},
                )
            if refusal is not None:
                return refusal
            return self.status()

    def _handle_tailscale(self, verb: str, request: dict) -> dict:
        """Answer one of Tailscale's verbs, under Tailscale's own lock."""
        if self._tailscale is None:
            return _refusal("bundle_missing", {"binary": "tailscale"})
        with self._tailscale_lock:
            try:
                if verb == VERB_TAILSCALE_STATUS:
                    return self._tailscale.status()
                if verb == VERB_TAILSCALE_ON:
                    refusal = self._tailscale.on(request)
                elif verb == VERB_TAILSCALE_ROUTES:
                    refusal = self._tailscale.routes(request)
                else:
                    refusal = self._tailscale.off(request)
            except (OSError, PlatformUnsupportedError) as error:
                self._log(f"{verb}: {error}")
                return _refusal("overlay_restart_failed", {"detail": str(error)[:200]})
        if refusal is not None:
            return refusal
        return self.status()

    def _join(self, request: dict) -> "dict | None":
        name = _text(request, "network_name")
        secret = _text(request, "network_secret")
        peer = _text(request, "peer")
        hostname = _text(request, "hostname")
        routes = request.get("routes", [])
        if name is None or not is_network_name(name):
            return _refusal("overlay_network_invalid")
        if peer is None or not is_peer_uri(peer):
            return _refusal("overlay_peer_invalid")
        if not secret or len(secret) > SECRET_LIMIT_CHARS:
            return _refusal("overlay_secret_missing")
        if hostname is None or not is_hostname(hostname):
            return _refusal("overlay_request_invalid")
        if not _is_route_list(routes):
            return _refusal("overlay_request_invalid")
        if not self._core_path:
            return _refusal("bundle_missing", {"binary": "easytier-core"})
        text = render_easytier_config(
            network_name=name,
            network_secret=secret,
            peer=peer,
            hostname=hostname,
            routes=routes,
        )
        path = self._network_path(name)
        if files.read_text(path) == text:
            return None
        os.makedirs(self._networks_dir, mode=0o700, exist_ok=True)
        files.write_text(path, text, mode=0o600)
        self._log(f"joined network {name}")
        self._apply()
        return None

    def _join_console(self, request: dict) -> "dict | None":
        address = _text(request, "config_server")
        is_secure_mode = request.get("is_secure_mode", False)
        if address is None or not is_console_address(address):
            return _refusal("overlay_console_invalid")
        if not isinstance(is_secure_mode, bool):
            return _refusal("overlay_request_invalid")
        if not self._core_path:
            return _refusal("bundle_missing", {"binary": "easytier-core"})
        current = self.console()
        if current is not None and current["config_server"] != address:
            return _refusal("overlay_other_network")
        wanted = {"config_server": address, "is_secure_mode": is_secure_mode}
        if current == wanted:
            return None
        files.write_text(self._console_path, json.dumps(wanted) + "\n", mode=0o600)
        self._log("joined a console")
        self._apply()
        return None

    def _leave(self, request: dict) -> "dict | None":
        name = _text(request, "network_name")
        if name is None or not is_network_name(name):
            return _refusal("overlay_network_invalid")
        path = self._network_path(name)
        if not os.path.exists(path):
            return None
        os.unlink(path)
        self._log(f"left network {name}")
        self._apply()
        return None

    def _leave_console(self, _request: dict) -> "dict | None":
        if not os.path.exists(self._console_path):
            return None
        os.unlink(self._console_path)
        self._log("left the console")
        self._apply()
        return None

    def _netbird_on(self, _request: dict) -> "dict | None":
        files.write_text(self._netbird_path, "", mode=0o600)
        self._log("NetBird in use")
        self._switch(True)
        return None

    def _netbird_off(self, _request: dict) -> "dict | None":
        if os.path.exists(self._netbird_path):
            os.unlink(self._netbird_path)
            self._log("NetBird not in use")
        self._switch(False)
        return None

    def _switch(self, is_on: bool) -> None:
        """Start the NetBird service, or stop it.

        Raises:
            OSError: When a start fails.
        """
        if self._switch_netbird is not None:
            self._switch_netbird(is_on)

    def _network_path(self, name: str) -> str:
        return os.path.join(self._networks_dir, name + CLIENT_EASYTIER_CONFIG_SUFFIX)

    def _apply(self) -> None:
        if self._supervisor is not None:
            self._supervisor.apply()
        if self._restore_routes is not None:
            for route in self._restore_routes():
                self._log(f"restored the route to {route}")
