"""Run the hub in the foreground.

    sudo nhub run                     # the panel, the proxy core, the AI gateway
    sudo nhub run --only-web          # one of them; this is what each unit starts
    sudo nhub run --only-xray         # where the tree carries the proxy
    sudo nhub run --only-cliproxyapi
    sudo nhub run --only-transport    # the agent port, as its unit does
    sudo nhub run --only-dnsmasq
    sudo nhub run --only-router       # keeps the routing state as configured
    sudo nhub run --only-supplicant --interface wlp3s0
    sudo nhub run --only-dhcpcd --interface enp2s0
    sudo nhub --dev run               # all of them, plus the frontend dev server

The ``--only`` forms are what the units name, so systemd keeps deciding
who each daemon runs as and what it may reach for — the proxy core in
particular is unprivileged with two capabilities, which a parent process
cannot hand a child without re-implementing what the unit already declares.

With no ``--only`` this supervises all three itself, for a machine that has no
units: a working copy under ``--dev``, or anyone who would rather watch them
run than read journalctl.

On macOS this is what the LaunchDaemon ``com.neutrino.hub`` starts, and on
Windows ``nhub service run`` runs it: the panel in this process, and every
daemon the process controller enables as a child, each with its log file.
The ``--only`` forms are Linux's.

Until the box is set up the panel's forms serve the setup wizard instead,
and exit with ``SYSTEM_RESTART_EXIT_STATUS`` once it is, so the service
manager starts them again as the panel.
"""

import argparse
import asyncio
import contextlib
import logging
import os
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time

import uvicorn

# Unix's alone; dnsmasq, the one daemon that reads it, runs on Linux.
try:
    import pwd
except ImportError:
    pwd = None

from neutrino_hub import edition
from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_BINARY_PATH,
    CLIPROXYAPI_DIR,
    CLIPROXYAPI_GENERATED_NAME,
)
from neutrino_hub.modules.netbird.constants import NETBIRD_HUB_STATE_DIR
from neutrino_hub.modules.netbird.run_part import (
    child_start_lines as netbird_start_lines,
    ensure_socket_folder as ensure_netbird_socket_folder,
)
from neutrino_hub.modules.tailscale.run_part import (
    child_start_lines as tailscale_start_lines,
)
from neutrino_hub.modules.transport import ops as transport_ops
from neutrino_hub.modules.transport.constants import (
    TRANSPORT_BINARY_PATH,
    TRANSPORT_SERVICE_NAME,
)
from neutrino_hub.modules.router.constants import (
    ROUTER_DEBOUNCE_MAX_S,
    ROUTER_DEBOUNCE_QUIET_S,
    ROUTER_DHCP_BINARIES,
    ROUTER_DNSMASQ_PATH,
    ROUTER_STEP_APPLIED,
    ROUTER_STEP_UNCHANGED,
    ROUTER_SUPPLICANT_CONTROL_DIR,
    ROUTER_TRIGGER_EVENT,
    ROUTER_WAIT_POLL_S,
    router_dhcp_config_path,
    router_supplicant_config_path,
)
from neutrino_hub.modules.router.controller import RouterStateController, router_lock
from neutrino_hub.modules.router.link_monitor import RouterLinkMonitor, link_fingerprint
from neutrino_hub.modules.firewall.ops import is_network_set_moved, reload_firewall
from neutrino_hub.cli.password import is_password_set
from neutrino_hub.platforms.constants import PLATFORM_SETUP_POLL_S
from neutrino_hub.platforms.detect import hub_platform, is_linux, process_controller
from neutrino_hub.platforms.windows import quiet_connection_resets
from neutrino_hub.system.child_supervisor import ChildStartLine
from neutrino_hub.system.systemd_ctl import notify_ready, take_notify_address
from neutrino_hub.utils.monotonic_wait import MonotonicQueue
from neutrino_hub.utils.subprocess_run import command_failure_text
from neutrino_hub.utils.constants import (
    UTILS_CONFIG_DIR,
    UTILS_GENERATED_DIR,
    UTILS_LOG_ROOT,
    UTILS_RUNTIME_ROOT,
    is_dev_root_set,
)
from neutrino_hub.modules.cliproxyapi.management_key import resolve_management_key
from neutrino_hub.web.constants import (
    WEB_DEFAULT_AGENT_LISTEN_PORT,
    WEB_DEFAULT_HTTPS_LISTEN_PORT,
    WEB_DEFAULT_LISTEN_PORT,
    WEB_PANEL_TLS_SERVED_CERT_PATH,
    WEB_DEFAULT_LISTEN_HOST,
    WEB_PANEL_TLS_SERVED_KEY_PATH,
    WEB_SETTING_HTTPS_PORT,
)
from neutrino_hub.web.identity import ensure_hub_identity
from neutrino_hub.web.panel_port import write_panel_port
from neutrino_hub.web.panel_tls import ensure_served, watch_served_context
from neutrino_hub.utils.json_file import read_config
from neutrino_hub.utils.loopback_listen import bind_ipv6_loopback, with_ipv6_loopback

# --- config ---
GRACEFUL_SHUTDOWN_S = 5
APPLICATION_PATH = "neutrino_hub.web.app:create_app"
PANEL_SETTINGS_FILE = "web/settings.json"
# Where the frontend's dev server is started from, relative to the checkout.
FRONTEND_DIR_NAME = "hub/frontend"
FRONTEND_COMMAND = ("npm", "run", "dev")
# How long a child gets to stop before it is killed.
CHILD_STOP_TIMEOUT_S = 10
# Where dnsmasq is, in the order the families put it. Debian and Fedora say
# sbin, Arch says bin, and PATH under a unit is neither reliably.
DNSMASQ_BINARIES = ("/usr/sbin/dnsmasq", "/usr/bin/dnsmasq")
# The account dnsmasq drops to once it holds its sockets. Every family's
# package creates it; a machine that somehow has not gets dnsmasq's built-in
# default instead of a startup failure.
DNSMASQ_USER = "dnsmasq"
# Where the two engines are, in the order the families put them. Same reason
# as dnsmasq above: PATH under a unit is not reliable, and the families
# disagree about sbin.
SUPPLICANT_BINARIES = ("/usr/sbin/wpa_supplicant", "/usr/bin/wpa_supplicant")
# The driver to ask for first. nl80211 is what every current card uses; wext
# is the twenty-year-old fallback, and naming both lets the supplicant pick.
SUPPLICANT_DRIVERS = "nl80211,wext"
# The servers serving now, for a stop asked from another thread.
_SERVING: list = []
# Set once a stop is asked, so a stop that comes before the servers start holds.
_STOP_ASKED = threading.Event()


def main() -> int:
    """Start what was asked for.

    Returns:
        Process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--host", default=WEB_DEFAULT_LISTEN_HOST, help="address to bind"
    )
    parser.add_argument(
        "--port", type=int, default=None, help="port to bind (default: from config)"
    )
    parser.add_argument(
        "--reload", action="store_true", help="restart the panel on source changes"
    )
    parser.add_argument(
        "--interface",
        default=None,
        help="which interface, for the per-interface engines",
    )
    group = parser.add_mutually_exclusive_group()
    for name in (
        "web",
        *_run_only(),
        "cliproxyapi",
        "transport",
        "dnsmasq",
        "supplicant",
        "dhcpcd",
        "router",
    ):
        group.add_argument(
            f"--only-{name}",
            dest="only",
            action="store_const",
            const=name,
            help=f"run only the {name} process, as its unit does",
        )
    arguments = parser.parse_args()

    if arguments.only and not is_linux():
        print(
            f"error: --only-{arguments.only} names a systemd unit; the hub's "
            "service runs every daemon here",
            file=sys.stderr,
        )
        return 2
    if arguments.only in _run_only():
        return _run_only()[arguments.only]()
    if arguments.only == "cliproxyapi":
        return _exec_cliproxyapi()
    if arguments.only == "transport":
        return _exec_transport()
    if arguments.only == "dnsmasq":
        return _exec_dnsmasq()
    if arguments.only in ("supplicant", "dhcpcd"):
        if not arguments.interface:
            print(f"error: --only-{arguments.only} needs --interface", file=sys.stderr)
            return 1
        if arguments.only == "supplicant":
            return _exec_supplicant(arguments.interface)
        return _exec_dhcpcd(arguments.interface)
    if arguments.only == "router":
        # Before the set-up check, which it makes itself: the unit is ordered
        # before others, and exiting 1 would restart it forever.
        return _serve_router()
    if not is_linux():
        _stop_on_terminate()
    if not _is_set_up():
        if not is_dev_root_set():
            from neutrino_hub.cli import setup

            return setup.serve_until_set_up(_STOP_ASKED)
        if is_linux():
            print(
                f"error: nothing is configured under {UTILS_CONFIG_DIR}; "
                "run nhub --dev setup",
                file=sys.stderr,
            )
            return 1
        _wait_for_setup()
        if _STOP_ASKED.is_set():
            return 0
    if arguments.only == "web":
        return _serve_panel(arguments)
    return _supervise(arguments)


def _wait_for_setup() -> None:
    """Sleep until ``nhub --dev setup`` has stored the panel password."""
    print(f"waiting for nhub setup under {UTILS_CONFIG_DIR}", file=sys.stderr)
    while not _is_set_up():
        if _STOP_ASKED.wait(PLATFORM_SETUP_POLL_S):
            return


def _stop_on_terminate() -> None:
    """Make SIGTERM a stop, which ends the panel and then every child.

    launchd stops the service with SIGTERM. Only the main thread can be
    told of a signal; the Windows service runs this on another thread and
    is stopped through :func:`stop_serving` instead.
    """
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, _on_terminate)


def _on_terminate(signum, frame) -> None:
    """Stop serving, on SIGTERM."""
    stop_serving()


def stop_serving() -> None:
    """Ask every server :func:`_serve_together` runs to stop, now or once it starts."""
    _STOP_ASKED.set()
    for server in list(_SERVING):
        server.should_exit = True


def child_start_lines() -> dict:
    """How the service starts each daemon whose start line it knows itself.

    EasyTier's is not among them: its module hands it over through the
    process controller. The proxy core's comes from the edition table.

    Returns:
        Name to :class:`ChildStartLine`.
    """
    lines = {
        TRANSPORT_SERVICE_NAME: transport_ops.start_line(),
        "cliproxyapi": ChildStartLine(
            argv=[
                str(CLIPROXYAPI_BINARY_PATH),
                "--config",
                str(UTILS_GENERATED_DIR / CLIPROXYAPI_GENERATED_NAME),
            ],
            cwd=str(CLIPROXYAPI_DIR),
        ),
        **netbird_start_lines(),
        **tailscale_start_lines(),
    }
    for start_lines in edition.hooks("child_start_lines"):
        lines.update(start_lines())
    return lines


def _is_set_up() -> bool:
    """Whether the box is set up, which is the panel password being stored.

    Returns:
        True when the panel password is stored.
    """
    return is_password_set()


def _run_only() -> dict:
    """The ``--only`` forms a left-out feature adds, from the edition table.

    Returns:
        Name to the function that becomes that daemon.
    """
    forms = {}
    for found in edition.hooks("run_only"):
        forms.update(found)
    return forms


def _run_children() -> dict:
    """The children a plain ``nhub run`` starts on Linux, by binary.

    Returns:
        Name to the binary it needs: the proxy core's from the edition
        table, then the AI gateway's.
    """
    children = {}
    for found in edition.hooks("run_children"):
        children.update(found)
    children["cliproxyapi"] = str(CLIPROXYAPI_BINARY_PATH)
    children[TRANSPORT_SERVICE_NAME] = str(TRANSPORT_BINARY_PATH)
    return children


def _exec_transport() -> int:
    """Become the transport, on the file the panel rendered and the secret file.

    Returns:
        Never; the process is replaced. 1 when the transport is not installed.
    """
    binary = str(TRANSPORT_BINARY_PATH)
    if not os.path.isfile(binary):
        print(f"error: {binary} is not installed", file=sys.stderr)
        return 1
    argv = transport_ops.unit_argv()
    os.execv(binary, argv)
    return 1


def _exec_cliproxyapi() -> int:
    """Become the AI gateway.

    Returns:
        Never; the process is replaced.
    """
    binary = str(CLIPROXYAPI_BINARY_PATH)
    config = str(UTILS_GENERATED_DIR / CLIPROXYAPI_GENERATED_NAME)
    CLIPROXYAPI_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(CLIPROXYAPI_DIR)
    os.execv(binary, [binary, "--config", config])
    return 1


def _exec_dnsmasq() -> int:
    """Become the LAN's name service.

    The generated file is named outright and no configuration directory is
    read, so what dnsmasq runs on is what the hub rendered and nothing a
    distribution left in /etc/dnsmasq.conf beside it.

    Returns:
        Never; the process is replaced. 1 when dnsmasq is not installed.
    """
    binary = next((path for path in DNSMASQ_BINARIES if os.path.isfile(path)), None)
    binary = binary or shutil.which("dnsmasq")
    if binary is None:
        print("error: dnsmasq is not installed", file=sys.stderr)
        return 1
    arguments = [
        binary,
        # Foreground, so systemd watches dnsmasq itself rather than a fork,
        # and no pid file has to exist anywhere for it to start.
        "--keep-in-foreground",
        "--pid-file=",
        f"--conf-file={ROUTER_DNSMASQ_PATH}",
    ]
    try:
        pwd.getpwnam(DNSMASQ_USER)
    except KeyError:
        pass
    else:
        arguments.append(f"--user={DNSMASQ_USER}")
    os.execv(binary, arguments)
    return 1


def _exec_supplicant(interface: str) -> int:
    """Become the supplicant on one radio.

    Args:
        interface: The radio.

    Returns:
        Never; the process is replaced. 1 when wpa_supplicant is not there or
        nothing has been rendered for this radio.
    """
    binary = _first_binary(SUPPLICANT_BINARIES, "wpa_supplicant")
    if binary is None:
        return 1
    config = router_supplicant_config_path(interface)
    if not config.is_file():
        print(f"error: nothing rendered for {interface} at {config}", file=sys.stderr)
        return 1
    ROUTER_SUPPLICANT_CONTROL_DIR.mkdir(parents=True, exist_ok=True)
    os.execv(
        binary,
        [
            binary,
            # Foreground, so systemd watches the supplicant itself.
            "-i",
            interface,
            "-c",
            str(config),
            "-D",
            SUPPLICANT_DRIVERS,
        ],
    )
    return 1


def _exec_dhcpcd(interface: str) -> int:
    """Become the lease client on one interface.

    Args:
        interface: The uplink.

    Returns:
        Never; the process is replaced. 1 when dhcpcd is not there or nothing
        has been rendered for this uplink.
    """
    binary = _first_binary(ROUTER_DHCP_BINARIES, "dhcpcd")
    if binary is None:
        return 1
    config = router_dhcp_config_path(interface)
    if not config.is_file():
        print(f"error: nothing rendered for {interface} at {config}", file=sys.stderr)
        return 1
    os.execv(
        binary,
        [
            binary,
            # Foreground, and our own configuration rather than
            # /etc/dhcpcd.conf — which on a Raspberry Pi may hold somebody's
            # static address for this very interface.
            "--nobackground",
            "--config",
            str(config),
            interface,
        ],
    )
    return 1


def _first_binary(candidates: tuple, name: str):
    """The first of several paths that is there, or what PATH says.

    Args:
        candidates: Absolute paths, in the order the families use them.
        name: What to look for on PATH, and to name in the error.

    Returns:
        The path, or None after saying it is not installed.
    """
    binary = next((path for path in candidates if os.path.isfile(path)), None)
    binary = binary or shutil.which(name)
    if binary is None:
        print(f"error: {name} is not installed", file=sys.stderr)
    return binary


def _serve_panel(arguments) -> int:
    """Run the control panel and the local channel.

    Two servers, one loop: the panel over HTTP on its port and over HTTPS on
    its HTTPS port with its own certificate, whatever ``is_https_enabled``
    says. The local channel to the transport runs on the same loop. ``--reload`` serves the panel alone over HTTP, because
    uvicorn's reloader supervises a single server.

    Args:
        arguments: The parsed command line.

    Returns:
        Process exit status.
    """
    _log_to_service_file()
    port = arguments.port if arguments.port is not None else _configured_port()
    try:
        ensure_hub_identity()
    except (OSError, ValueError) as error:
        print(f"error: the hub has no identity ({error})", file=sys.stderr)
    try:
        write_panel_port(port)
    except OSError as error:
        print(f"error: the panel's port file is not written ({error})", file=sys.stderr)
    # The same belt the agent key gets: the usage collector reads the working
    # copy, and a panel started fresh after a restore has none yet.
    if not resolve_management_key():
        print(
            'error: {"code": "management_key_unavailable"}: the AI gateway has '
            "no management key; usage metering stays off",
            file=sys.stderr,
        )
    panel_tls = _panel_certificate()
    if arguments.reload:
        print("  --reload serves the panel over HTTP only; no other port is served")
        uvicorn.run(
            APPLICATION_PATH,
            factory=True,
            host=arguments.host,
            port=port,
            reload=True,
            proxy_headers=False,
            log_level="info",
            access_log=False,
        )
        return 0
    servers = [uvicorn.Server(_panel_config(arguments.host, port))]
    listeners = [port]
    https_port = _configured_https_port()
    if panel_tls and https_port == port:
        print(
            f'error: {{"code": "port_already_in_use", "params": {{"value": {port}}}}}: '
            "the HTTPS port is the HTTP port; the HTTPS port is not served",
            file=sys.stderr,
        )
    elif panel_tls:
        https_config = _panel_config(arguments.host, https_port, **panel_tls)
        # Loaded here so the context a renewal reloads is the one serving.
        https_config.load()
        watch_served_context(https_config.ssl)
        servers.append(uvicorn.Server(https_config))
        listeners.append(https_port)
    try:
        sockets = [
            _panel_sockets(server.config, arguments.host, listener)
            for server, listener in zip(servers, listeners)
        ]
    except OSError as error:
        print(
            f"error: another program holds [::1] at the panel's port ({error}); "
            "the panel does not start",
            file=sys.stderr,
        )
        return 1
    _prepare_transport()
    _finish_first_run()
    _listen_app_forwards(arguments.host)
    asyncio.run(_serve_together(servers, sockets=sockets))
    _stop_samplers()
    return 0


def _prepare_transport() -> None:
    """Make what the transport needs before it is started: its account, its
    directories, the local channel's secret and ``transport.json``; on Linux
    the unit is written and started here too, so a hub upgraded from 0.5
    has its transport at the first start."""
    from neutrino_hub.web.app import shared_runtime

    runtime = shared_runtime()
    try:
        if is_linux() and not is_dev_root_set() and os.geteuid() == 0:
            from neutrino_hub.system.units import SystemdUnitInstaller

            SystemdUnitInstaller().install()
            controller = process_controller()
            if not controller.status(TRANSPORT_SERVICE_NAME).is_enabled:
                controller.control(TRANSPORT_SERVICE_NAME, "enable")
        note = runtime.apply_transport()
        if note:
            print(f"  transport: {note}")
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print(
            f"error: the transport is not ready ({command_failure_text(error)})",
            file=sys.stderr,
        )


def _listen_app_forwards(host: str) -> None:
    """Have the app forwards listen on the address the panel listens on."""
    from neutrino_hub.web.app import shared_runtime

    shared_runtime().app_forwards.listen_host = host


def _stop_samplers() -> None:
    """Write the traffic history once more, after the servers stopped."""
    from neutrino_hub.web.app import stop_samplers

    stop_samplers()


def _finish_first_run() -> None:
    """Install this machine's agent beside the panel, when the first run left
    it, or join it again, when a restore left it; otherwise bring it to the
    version of the hub's package and join it again when its row's binding no
    longer works."""
    from neutrino_hub.web.constants import (
        WEB_RESTORE_LOCAL_AGENT_PATH,
        WEB_SETUP_LOCAL_AGENT_PATH,
    )

    if WEB_SETUP_LOCAL_AGENT_PATH.is_file():
        from neutrino_hub.cli import setup

        threading.Thread(
            target=setup.finish_local_agent, name="local_agent", daemon=True
        ).start()
    elif WEB_RESTORE_LOCAL_AGENT_PATH.is_file():
        from neutrino_hub.cli import setup

        threading.Thread(
            target=setup.rejoin_local_agent, name="local_agent", daemon=True
        ).start()
    elif not is_dev_root_set():
        threading.Thread(
            target=_follow_local_agent, name="local_agent", daemon=True
        ).start()


def _follow_local_agent() -> None:
    """Start the install of this machine's agent at the hub package's version,
    when the agent is at another version, then join the agent again when its
    row's binding no longer works."""
    from neutrino_hub.cli import setup
    from neutrino_hub.modules.hub_update.local_agent import HubLocalAgentInstaller

    follow = HubLocalAgentInstaller()
    try:
        note = follow.follow()
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print(
            f"error: the local agent stays at its version "
            f"({command_failure_text(error)}); the panel's next start tries again",
            file=sys.stderr,
        )
        return
    if note:
        print(f"  local agent: {note}")
    setup.join_local_agent_again(follow)


def _panel_sockets(config, host: str, port: int) -> "list | None":
    """The sockets one panel listener serves on.

    Args:
        config: The listener's uvicorn configuration.
        host: The address it binds.
        port: Its port.

    Returns:
        None for uvicorn's own bind; on a system whose browser opens the
        panel at ``localhost``, the listener's address and ``[::1]`` at the
        port, bound.

    Raises:
        OSError: When another program holds ``[::1]`` at the port.
    """
    if not hub_platform().has_panel_ipv6_loopback:
        return None
    if len(with_ipv6_loopback(host)) == 1:
        return None
    ipv6 = bind_ipv6_loopback(port)
    return [config.bind_socket(), ipv6]


def _panel_config(host: str, port: int, **tls) -> uvicorn.Config:
    """One listener of the panel application.

    Args:
        host: The address to bind.
        port: The port to bind.
        **tls: uvicorn's ``ssl_certfile`` and ``ssl_keyfile`` for the HTTPS
            port; none for the HTTP port.

    Returns:
        The server's configuration.
    """
    return uvicorn.Config(
        APPLICATION_PATH,
        factory=True,
        host=host,
        port=port,
        log_level="info",
        access_log=False,
        # A browser's open websockets otherwise hold a graceful shutdown
        # until systemd's own timeout; a stop is allowed seconds, not it.
        timeout_graceful_shutdown=GRACEFUL_SHUTDOWN_S,
        proxy_headers=False,
        **tls,
    )


def _panel_certificate() -> dict:
    """Make the panel's pair true, and the TLS arguments the HTTPS port uses.

    Returns:
        uvicorn's ``ssl_certfile`` and ``ssl_keyfile`` when a certificate is
        there to serve; empty otherwise, and the HTTPS port is not served,
        with the reason as one coded line in the log.
    """
    try:
        ensure_served()
    except (OSError, ValueError) as error:
        code = getattr(error, "code", "panel_tls_unavailable")
        print(
            f'error: {{"code": "{code}"}}: the panel certificate is not ready '
            f"({error})",
            file=sys.stderr,
        )
    if not WEB_PANEL_TLS_SERVED_KEY_PATH.is_file():
        print(
            'error: {"code": "panel_tls_unavailable"}: there is no certificate '
            "to serve; the panel answers over HTTP alone",
            file=sys.stderr,
        )
        return {}
    return {
        "ssl_certfile": str(WEB_PANEL_TLS_SERVED_CERT_PATH),
        "ssl_keyfile": str(WEB_PANEL_TLS_SERVED_KEY_PATH),
    }


async def _serve_together(servers: list, sockets: "list | None" = None) -> None:
    """Run every server in one loop, and stop them all when one stops.

    The local channel to the transport runs on the same loop and ends with
    the servers.

    Args:
        servers: Configured uvicorn servers.
        sockets: The bound sockets each server serves on, in the servers'
            order, None for a server that binds its own; None for every one.
    """
    from neutrino_hub.web.app import shared_runtime

    quiet_connection_resets(asyncio.get_running_loop())
    _SERVING[:] = servers
    if _STOP_ASKED.is_set():
        for server in servers:
            server.should_exit = True
    held = sockets if sockets is not None else [None] * len(servers)
    tasks = [
        asyncio.create_task(server.serve(sockets=bound))
        for server, bound in zip(servers, held)
    ]
    channel = shared_runtime().channel
    channel_task = asyncio.create_task(channel.run())
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for server in servers:
            server.should_exit = True
        channel.stop()
        channel_task.cancel()
        await asyncio.gather(*tasks, channel_task, return_exceptions=True)
        _SERVING.clear()


def _supervise(arguments) -> int:
    """Run every process this machine needs, and stop them together.

    Args:
        arguments: The parsed command line.

    Returns:
        Process exit status.
    """
    if not is_linux():
        return _supervise_service(arguments)
    children = []
    for name in _run_children():
        started = _start_child(name)
        if started is not None:
            children.append(started)
    if is_dev_root_set():
        frontend = _start_frontend()
        if frontend is not None:
            children.append(frontend)

    try:
        return _serve_panel(arguments)
    finally:
        _stop(children)


def _log_to_service_file() -> None:
    """Send the service's own lines to the file the service manager keeps.

    Standard output is line-buffered, since launchd and the service manager
    hand it a file and a full buffer is the only thing that would flush it,
    and the hub's loggers write to standard error from ``INFO`` up.
    """
    with contextlib.suppress(AttributeError, ValueError):
        sys.stdout.reconfigure(line_buffering=True)
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(
            level=logging.INFO,
            stream=sys.stderr,
            format="%(levelname)s: %(name)s: %(message)s",
        )


def _supervise_service(arguments) -> int:
    """Serve the panel here and run every enabled daemon as a child.

    Args:
        arguments: The parsed command line.

    Returns:
        Process exit status.
    """
    _log_to_service_file()
    for directory in (
        UTILS_LOG_ROOT,
        UTILS_RUNTIME_ROOT,
        NETBIRD_HUB_STATE_DIR,
        CLIPROXYAPI_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
    ensure_netbird_socket_folder()
    try:
        reload_firewall()
    except (OSError, subprocess.SubprocessError) as error:
        print(
            f"warning: firewall anchor not loaded: {command_failure_text(error)}",
            file=sys.stderr,
        )
    for on_start in edition.hooks("service_start"):
        on_start()
    controller = process_controller()
    watcher = edition.hook("service_watcher")
    keeper = watcher(is_running=controller.is_active) if watcher is not None else None
    controller.supervise(
        child_start_lines(), watcher=keeper, on_secret=transport_ops.hold_secret
    )
    try:
        return _serve_panel(arguments)
    finally:
        controller.shutdown()


def _start_child(name: str):
    """Start one daemon as a child of this process.

    Args:
        name: A key of :func:`_run_children`.

    Returns:
        The process, or None when its binary is not installed.
    """
    binary = _run_children()[name]
    if not os.path.isfile(binary):
        print(f"  {name}: {binary} is not there, so it is not started")
        return None
    print(f"  {name}: starting")
    return subprocess.Popen(
        [sys.executable, "-m", "neutrino_hub.cli.entry", "run", f"--only-{name}"]
    )


def _start_frontend():
    """Start the frontend's dev server beside the panel.

    Returns:
        The process, or None where node is not installed.
    """
    from neutrino_hub.cli.dev_root import checkout_root

    directory = checkout_root() / FRONTEND_DIR_NAME
    try:
        process = subprocess.Popen(FRONTEND_COMMAND, cwd=directory)
    except (OSError, FileNotFoundError):
        print("  frontend: npm is not installed, so the built panel is served")
        return None
    print("  frontend: npm run dev")
    return process


def _stop(children: list) -> None:
    """Stop every child, and wait for it.

    Args:
        children: What :func:`_start_child` returned.
    """
    for child in children:
        child.send_signal(signal.SIGTERM)
    for child in children:
        try:
            child.wait(timeout=CHILD_STOP_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            child.kill()


def _serve_router() -> int:
    """Keep the routing state what `config/` says, from boot until stopped.

    One pass at start, then another whenever `ip monitor` reports a change
    that moves the link fingerprint or the networks the last pass wrote the
    firewall for. systemd hears READY once the firewall step has run, or at
    once when another apply holds the lock, so no unit ordered after this one
    waits on a cable or a lease.

    Returns:
        0 when stopped; 1 when the kernel's event stream cannot be read.
    """
    stopping = threading.Event()

    def stop(signum, frame) -> None:
        stopping.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    readiness = _Readiness()
    if not _is_set_up():
        readiness.send()
        print("router: nothing is configured, so there is nothing to keep", flush=True)
        return 0

    changes: queue.Queue = MonotonicQueue()
    monitor = RouterLinkMonitor(
        on_change=lambda: changes.put(True), on_gone=lambda: changes.put(False)
    )
    try:
        # Before the first pass, so a change during it is not missed.
        monitor.start()
    except OSError as error:
        readiness.send()
        print(f"router: ip monitor did not start: {error}", file=sys.stderr, flush=True)
        return 1
    controller = RouterStateController(
        trigger=ROUTER_TRIGGER_EVENT, on_base_ready=readiness.send
    )
    log = _StepLog()
    try:
        # Taken before each pass, so a link that changes during it is applied again.
        fingerprint = link_fingerprint()
        _reconcile_resident(controller, log, readiness, stopping, is_first=True)
        while not stopping.is_set():
            try:
                change = changes.get(timeout=ROUTER_WAIT_POLL_S)
            except queue.Empty:
                continue
            if not change or not _settle(changes, stopping):
                print("router: ip monitor stopped", file=sys.stderr, flush=True)
                return 1
            if stopping.is_set():
                break
            current = link_fingerprint()
            if current == fingerprint and not is_network_set_moved():
                continue
            fingerprint = current
            _reconcile_resident(controller, log, readiness, stopping, is_first=False)
        return 0
    finally:
        monitor.stop()


def _reconcile_resident(
    controller: RouterStateController,
    log: "_StepLog",
    readiness: "_Readiness",
    stopping: threading.Event,
    *,
    is_first: bool,
) -> None:
    """Run one pass as the resident unit, and journal what moved.

    The first pass tries the lock once. Another apply holding it is applying
    the same state, so systemd hears READY at once and the pass runs when the
    lock is free. Every wait looks for a stop in between.

    Args:
        controller: The pass.
        log: Where the steps are journaled.
        readiness: What tells systemd this unit is ready.
        stopping: Set when the unit is stopping.
        is_first: Whether this is the pass at start.
    """
    timeout_s = 0.0 if is_first else ROUTER_WAIT_POLL_S
    while not stopping.is_set():
        try:
            with router_lock(timeout_s=timeout_s):
                results = controller.reconcile_locked()
        except TimeoutError:
            readiness.send()
            timeout_s = ROUTER_WAIT_POLL_S
            continue
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            readiness.send()
            print(f"router: {command_failure_text(error)}", file=sys.stderr, flush=True)
            return
        readiness.send()
        log.record(results)
        return


def _settle(changes: queue.Queue, stopping: threading.Event) -> bool:
    """Wait for a burst of changes to go quiet.

    Args:
        changes: What the monitor reports: True for a change, False when it
            stopped.
        stopping: Set when the unit is stopping.

    Returns:
        False when the monitor stopped during the burst, True otherwise.
    """
    deadline = time.monotonic() + ROUTER_DEBOUNCE_MAX_S
    while not stopping.is_set():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return True
        try:
            change = changes.get(timeout=min(ROUTER_DEBOUNCE_QUIET_S, remaining))
        except queue.Empty:
            return True
        if not change:
            return False
    return True


class _Readiness:
    """Tells systemd this unit is ready, once."""

    def __init__(self):
        self._address = take_notify_address()
        self._is_sent = False

    def send(self) -> None:
        """Say READY the first time; say nothing again."""
        if self._is_sent:
            return
        self._is_sent = True
        try:
            notify_ready(self._address)
        except OSError as error:
            print(
                f"router: systemd was not told it is ready: {error}",
                file=sys.stderr,
                flush=True,
            )


class _StepLog:
    """Journals each step when what it reports changes."""

    def __init__(self):
        self._last: dict[str, tuple] = {}

    def record(self, results: list) -> None:
        """Print the steps that changed something or changed what they say.

        Args:
            results: One pass's results.
        """
        for result in results:
            said = (result.state, result.code, result.detail)
            previous = self._last.get(result.name)
            self._last[result.name] = said
            if result.state == ROUTER_STEP_APPLIED:
                print(f"router: {result.describe()}", flush=True)
            elif said != previous and not (
                previous is None and result.state == ROUTER_STEP_UNCHANGED
            ):
                print(f"router: {result.describe()}", flush=True)


def _configured_port() -> int:
    """The port the panel listens on, from the settings or the default."""
    try:
        return read_config("web/settings.json").get(
            "listen_port", WEB_DEFAULT_LISTEN_PORT
        )
    except (FileNotFoundError, ValueError):
        return WEB_DEFAULT_LISTEN_PORT


def _configured_https_port() -> int:
    """The port the panel serves HTTPS on, from the settings or the default."""
    try:
        return int(
            read_config(PANEL_SETTINGS_FILE).get(
                WEB_SETTING_HTTPS_PORT, WEB_DEFAULT_HTTPS_LISTEN_PORT
            )
        )
    except (FileNotFoundError, ValueError):
        return WEB_DEFAULT_HTTPS_LISTEN_PORT


def _configured_agent_port() -> int:
    """The agent channel's port, from the settings or the default."""
    try:
        return int(
            read_config(PANEL_SETTINGS_FILE).get(
                "agent_listen_port", WEB_DEFAULT_AGENT_LISTEN_PORT
            )
        )
    except (FileNotFoundError, ValueError):
        return WEB_DEFAULT_AGENT_LISTEN_PORT


if __name__ == "__main__":
    sys.exit(main())
