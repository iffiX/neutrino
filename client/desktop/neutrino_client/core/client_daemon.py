"""The client daemon: the client's one privileged part, and what it answers.

The daemon runs as root, SYSTEM on Windows, and changes the machine for the
client that holds it (:mod:`neutrino_client.core.client_hold`). It reads the
asking account and process from its socket. ``hold``, ``holder`` and
``status`` are answered to anyone; every other request is answered to the
holding process alone, and refused ``client_not_holder`` otherwise.

One request is one JSON object with a ``verb``:

    {"verb": "hold"}
    {"verb": "holder"}
    {"verb": "status"}
    {"verb": "join", "network_name", "network_secret", "peer", "hostname",
     "routes"}
    {"verb": "join_console", "config_server", "is_secure_mode"}
    {"verb": "leave", "network_name"}
    {"verb": "leave_console"}
    {"verb": "easytier_status", "table", "instance"}
    {"verb": "netbird_on", "management_url", "setup_key"}
    {"verb": "netbird_off"}
    {"verb": "netbird_routes", "is_routes_accepted", "local_networks"}
    {"verb": "netbird_status"}
    {"verb": "tailscale_on", "tailnet", "hostname", "auth_key",
     "is_routes_accepted"}
    {"verb": "tailscale_off"}
    {"verb": "tailscale_routes", "is_routes_accepted", "local_networks"}
    {"verb": "tailscale_status"}
    {"verb": "mount", "share", "port", "location", "user", "password"}
    {"verb": "unmount", "location"}
    {"verb": "files_up", "port", "user", "password"}
    {"verb": "files_down"}

EasyTier's memberships live in one root-owned directory: a manual network
is one file under ``networks/``, which the core reads through
``--config-dir``; the console is ``console.json``, whose address the core
takes as ``--config-server``, with ``--secure-mode=true`` when it is set.
The core's environment carries none of its own ``ET_`` variables, so only
its arguments configure it. The directory is the whole state: a start reads
it back and runs the core to match, and a request changes it and restarts
the core.

A request that changes a network is answered with the status,
``{"networks", "console", "is_running", "is_netbird_on"}``, ``console``
being ``{"digest", "is_secure_mode"}`` or None; a ``*_status`` with what it
read; ``mount`` and ``unmount`` with ``{"is_mounted"}``; ``files_up`` and
``files_down`` with ``{"is_up", "port"}``. A refusal is ``{"code",
"params"}``. No answer carries a secret, a key or a console's address.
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
    CLIENT_OVERLAY_ROUTES_LIMIT,
)
from neutrino_client.core import files
from neutrino_client.exceptions import PlatformUnsupportedError
from neutrino_client.core.client_hold import (
    VERB_HOLD,
    VERB_HOLDER,
    ClientHold,
    client_not_holder,
)
from neutrino_client.core.easytier_config import (
    easytier_route,
    is_console_address,
    is_hostname,
    is_network_name,
    is_peer_uri,
    render_easytier_config,
)
from neutrino_client.core.easytier_status import VERB_EASYTIER_STATUS
from neutrino_client.core.files_adapter import (
    VERB_FILES_DOWN,
    VERB_FILES_UP,
    files_refusal,
)
from neutrino_client.core.share_mount import VERB_MOUNT, VERB_UNMOUNT
from neutrino_client.core.subnet_routes import is_network_list

VERB_JOIN = "join"
VERB_JOIN_CONSOLE = "join_console"
VERB_LEAVE = "leave"
VERB_LEAVE_CONSOLE = "leave_console"
VERB_STATUS = "status"
VERB_NETBIRD_ON = "netbird_on"
VERB_NETBIRD_OFF = "netbird_off"
VERB_NETBIRD_STATUS = "netbird_status"
VERB_NETBIRD_ROUTES = "netbird_routes"
VERB_TAILSCALE_ON = "tailscale_on"
VERB_TAILSCALE_OFF = "tailscale_off"
VERB_TAILSCALE_STATUS = "tailscale_status"
VERB_TAILSCALE_ROUTES = "tailscale_routes"
# The verbs answered to anyone. Every other verb is the holder's alone.
VERBS_OPEN = (VERB_HOLD, VERB_HOLDER, VERB_STATUS)
# The core's own environment variables; every one the daemon inherited is
# dropped, so only what the daemon sets configures the core.
CORE_ENV_PREFIX = "ET_"
# The one the daemon sets: a console's address, its token in the path, which
# an argument would show to every account in the process list.
CORE_ENV_CONFIG_SERVER = "ET_CONFIG_SERVER"
# What the core prints: warnings and worse.
CORE_LOG_LEVEL = "warn"
# The most a network's secret may be.
SECRET_LIMIT_CHARS = 4096
# The most a refusal's detail carries.
DETAIL_LIMIT_CHARS = 200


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
    """Whether a join's ``routes`` is a list of subnet routes a file may name.

    A route that is not an IPv4 network, and one whose prefix is shorter
    than ``CLIENT_OVERLAY_ROUTE_PREFIX_MIN``, a default route among them,
    are refused, and so is a list longer than ``CLIENT_OVERLAY_ROUTES_LIMIT``.
    """
    return (
        isinstance(routes, list)
        and len(routes) <= CLIENT_OVERLAY_ROUTES_LIMIT
        and all(isinstance(route, str) and easytier_route(route) for route in routes)
    )


def _is_routes_request(request: dict) -> bool:
    """Whether a ``*_routes`` request names a switch and a list of this machine's networks."""
    return isinstance(
        request.get("is_routes_accepted", True), bool
    ) and is_network_list(
        request.get("local_networks", []), CLIENT_OVERLAY_ROUTES_LIMIT
    )


def _text(request: dict, key: str) -> "str | None":
    """One string field of a request, stripped; None when it is not a string."""
    value = request.get(key)
    return value.strip() if isinstance(value, str) else None


class ClientDaemon:
    """The daemon's state and the requests that change it."""

    def __init__(
        self,
        *,
        state_dir: str,
        core_path: str,
        watch_process,
        supervisor=None,
        log=print,
        easytier_status=None,
        netbird=None,
        tailscale=None,
        restore_routes=None,
        share_mount=None,
        files_adapter=None,
    ):
        """
        Args:
            state_dir: The root-owned directory the state lives in.
            core_path: The carried easytier-core, empty when this install
                carries none.
            watch_process: ``watch_process(pid)`` returns a watch on the
                process of a client that asks to hold the machine, with
                ``is_client_program()``, ``is_running()`` and ``close()``.
            supervisor: What runs the core; its ``apply()`` is called after
                every change and ``is_running`` read for a status. None runs
                nothing.
            log: Callable used for progress messages; it never sees a
                secret or a console's address.
            easytier_status: The core's tables as root, an
                :class:`neutrino_client.core.easytier_status.EasytierStatusReader`;
                None answers its verb with ``bundle_missing``.
            netbird: The client's NetBird daemon as root, a
                :class:`neutrino_client.netbird.service.ClientNetbirdRoot`;
                None answers its verbs with ``bundle_missing``.
            tailscale: The client's tailscaled as root, a
                :class:`neutrino_client.tailscale.service.ClientTailscaleRoot`;
                None answers its verbs with ``bundle_missing``.
            restore_routes: Called after each start or stop of the core;
                adds back the routes to this machine's own networks a core
                removed, and returns each one added. None adds nothing.
            share_mount: A share's mount as root, a
                :class:`neutrino_client.core.share_mount.ShareMountRoot`;
                None answers its verbs with ``unsupported_platform``.
            files_adapter: The files adapter as SYSTEM, a
                :class:`neutrino_client.core.files_adapter.FilesAdapterRoot`;
                None answers its verbs with ``files_adapter_unavailable``.
        """
        self._state_dir = state_dir
        self._networks_dir = os.path.join(state_dir, CLIENT_EASYTIER_NETWORKS_DIR_NAME)
        self._console_path = os.path.join(state_dir, CLIENT_EASYTIER_CONSOLE_FILE_NAME)
        self._easytier_status = easytier_status
        self._netbird = netbird
        self._tailscale = tailscale
        self._restore_routes = restore_routes
        self._share_mount = share_mount
        self._files_adapter = files_adapter
        # NetBird's and Tailscale's steps take up to a minute. Each engine
        # locks its own lock, and every other request goes on meanwhile.
        self._netbird_lock = threading.Lock()
        self._tailscale_lock = threading.Lock()
        self._core_path = core_path
        self._supervisor = supervisor
        self._log = log
        self._lock = threading.Lock()
        self._hold = ClientHold(watch_process=watch_process, log=log)
        # What answers each of the holder's verbs, by verb.
        self._answers = {
            VERB_JOIN: self._answer_easytier,
            VERB_JOIN_CONSOLE: self._answer_easytier,
            VERB_LEAVE: self._answer_easytier,
            VERB_LEAVE_CONSOLE: self._answer_easytier,
            VERB_EASYTIER_STATUS: self._answer_easytier_status,
            VERB_NETBIRD_ON: self._answer_netbird,
            VERB_NETBIRD_OFF: self._answer_netbird,
            VERB_NETBIRD_STATUS: self._answer_netbird,
            VERB_NETBIRD_ROUTES: self._answer_netbird,
            VERB_TAILSCALE_ON: self._answer_tailscale,
            VERB_TAILSCALE_OFF: self._answer_tailscale,
            VERB_TAILSCALE_STATUS: self._answer_tailscale,
            VERB_TAILSCALE_ROUTES: self._answer_tailscale,
            VERB_MOUNT: self._answer_mount,
            VERB_UNMOUNT: self._answer_mount,
            VERB_FILES_UP: self._answer_files,
            VERB_FILES_DOWN: self._answer_files,
        }

    @property
    def networks_dir(self) -> str:
        """The directory the core reads the manual networks from."""
        return self._networks_dir

    def is_held(self) -> bool:
        """Whether a running client holds the machine.

        Returns:
            True while the holding process runs.
        """
        return self._hold.is_held()

    def restore(self) -> None:
        """Run the core and the engines' services to match what the state directory holds.

        Raises:
            OSError: When the networks' directory cannot be made.
        """
        os.makedirs(self._networks_dir, mode=0o700, exist_ok=True)
        if self._share_mount is not None:
            self._share_mount.sweep()
        networks = self.networks()
        console = self.console()
        is_netbird_on = self._netbird is not None and self._netbird.is_in_use
        self._log(
            f"restored {len(networks)} network(s)"
            + (" and a console" if console else "")
            + (", NetBird in use" if is_netbird_on else ", NetBird not in use")
        )
        self._apply()
        for name, engine in (
            ("NetBird", self._netbird),
            ("Tailscale", self._tailscale),
        ):
            if engine is None:
                continue
            try:
                engine.restore()
            except (OSError, PlatformUnsupportedError) as error:
                self._log(f"could not start {name}: {error}")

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
            ``(argv, env)``, a console's address in ``ET_CONFIG_SERVER``
            and in no argument; None when nothing is configured or this
            install carries no core, since a core with neither a network
            nor a console runs a default network of its own.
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
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.upper().startswith(CORE_ENV_PREFIX)
        }
        if console is not None:
            env[CORE_ENV_CONFIG_SERVER] = console["config_server"]
            if console["is_secure_mode"]:
                argv.append("--secure-mode=true")
        return argv, env

    def status(self) -> dict:
        """What is configured and whether the core runs.

        Returns:
            ``{"networks", "console", "is_running", "is_netbird_on"}``.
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
            "is_netbird_on": bool(
                self._netbird is not None and self._netbird.is_in_use
            ),
        }

    def handle(self, request, peer=None) -> dict:
        """Answer one request.

        Args:
            request: The decoded request.
            peer: The asking account and process, ``{"account", "pid"}``, as
                read from the socket; None where it could not be read, which
                is never the holder.

        Returns:
            The verb's answer, or the refusal ``{"code", "params"}``:
            ``client_not_holder`` for any verb but ``hold``, ``holder`` and
            ``status`` from a process that does not hold the machine.
        """
        if not isinstance(request, dict):
            return _refusal("overlay_request_invalid")
        verb = request.get("verb")
        if verb == VERB_STATUS:
            return self.status()
        if verb in VERBS_OPEN:
            return self._hold.handle(verb, peer)
        holder = self._hold.holder(peer)
        if holder is None:
            return client_not_holder()
        answer = self._answers.get(verb) if isinstance(verb, str) else None
        if answer is None:
            return _refusal("overlay_request_invalid")
        return answer(verb, request, holder)

    def _answer_easytier(self, verb: str, request: dict, _holder: dict) -> dict:
        """Answer a verb that changes EasyTier's memberships, under the lock."""
        handlers = {
            VERB_JOIN: self._join,
            VERB_JOIN_CONSOLE: self._join_console,
            VERB_LEAVE: self._leave,
            VERB_LEAVE_CONSOLE: self._leave_console,
        }
        with self._lock:
            try:
                refusal = handlers[verb](request)
            except OSError as error:
                self._log(f"{verb}: {error.strerror or error}")
                return _refusal(
                    "overlay_restart_failed",
                    {"detail": str(error.strerror or error)[:DETAIL_LIMIT_CHARS]},
                )
            if refusal is not None:
                return refusal
            return self.status()

    def _answer_easytier_status(self, _verb: str, request: dict, _holder: dict) -> dict:
        """Answer ``easytier_status`` with a table of the core."""
        if self._easytier_status is None:
            return _refusal("bundle_missing", {"binary": "easytier-cli"})
        return self._easytier_status.read(request)

    def _answer_netbird(self, verb: str, request: dict, _holder: dict) -> dict:
        """Answer one of NetBird's verbs, under NetBird's own lock."""
        return self._answer_engine(
            self._netbird, self._netbird_lock, "netbird", verb, request
        )

    def _answer_tailscale(self, verb: str, request: dict, _holder: dict) -> dict:
        """Answer one of Tailscale's verbs, under Tailscale's own lock."""
        return self._answer_engine(
            self._tailscale, self._tailscale_lock, "tailscale", verb, request
        )

    def _answer_engine(self, engine, lock, name: str, verb: str, request: dict) -> dict:
        """Run one step of an engine's root half, under the engine's lock.

        Args:
            engine: The engine's root half, with ``on``, ``off``, ``routes``
                and ``status``; None for an engine this install does not
                carry.
            lock: The engine's lock.
            name: The engine's name, the start of each of its verbs and its
                carried program.
            verb: The verb asked, ``<name>_on``, ``<name>_off``,
                ``<name>_routes`` or ``<name>_status``.
            request: The request.

        Returns:
            What ``status`` read, the daemon's status after another step, or
            the refusal.
        """
        if engine is None:
            return _refusal("bundle_missing", {"binary": name})
        step = verb[len(name) + 1 :]
        if step == "routes" and not _is_routes_request(request):
            return _refusal("overlay_request_invalid")
        steps = {"on": engine.on, "off": engine.off, "routes": engine.routes}
        with lock:
            try:
                if step == "status":
                    return engine.status()
                refusal = steps[step](request)
            except (OSError, PlatformUnsupportedError) as error:
                self._log(f"{verb}: {error}")
                return _refusal(
                    "overlay_restart_failed",
                    {"detail": str(error)[:DETAIL_LIMIT_CHARS]},
                )
        if refusal is not None:
            return refusal
        return self.status()

    def _answer_mount(self, verb: str, request: dict, holder: dict) -> dict:
        """Answer ``mount`` or ``unmount`` for the holder."""
        if self._share_mount is None:
            return _refusal(PlatformUnsupportedError.code)
        if verb == VERB_MOUNT:
            refusal = self._share_mount.mount(request, holder)
        else:
            refusal = self._share_mount.unmount(request, holder)
        if refusal is not None:
            return refusal
        return {"is_mounted": verb == VERB_MOUNT}

    def _answer_files(self, verb: str, request: dict, _holder: dict) -> dict:
        """Answer ``files_up`` or ``files_down`` for the holder."""
        if self._files_adapter is None:
            return files_refusal(PlatformUnsupportedError.code)
        if verb == VERB_FILES_UP:
            return self._files_adapter.up(request)
        return self._files_adapter.down()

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

    def _network_path(self, name: str) -> str:
        return os.path.join(self._networks_dir, name + CLIENT_EASYTIER_CONFIG_SUFFIX)

    def _apply(self) -> None:
        if self._supervisor is not None:
            self._supervisor.apply()
        if self._restore_routes is not None:
            for route in self._restore_routes():
                self._log(f"restored the route to {route}")
