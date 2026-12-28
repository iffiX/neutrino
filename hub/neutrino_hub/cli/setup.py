"""First run: everything the gateway needs, in one command.

    sudo nhub setup

Runs once. A box that already has a panel password is a box somebody
configured, and this refuses rather than landing on top of it; `nhub reset all`
returns one to a fresh state and `nhub apply` makes a config change true.

Every step checks the system before it acts, so a run that failed halfway
converges rather than duplicating work.

On macOS and Windows the hub is one service in server mode, and the steps
that install units, guard SSH or take the interfaces over are Linux's; the
table is in design/general/architecture.md. There the one service starts once,
at the end, in every way of answering: the steps write what it runs into
``services.json``, then the password is stored, then the service starts,
and then this machine's agent joins the panel it serves. The order is:

    checking the carried programs, directories, the Python environment,
    xray-core and frpc (all three carried), config/ from examples, writing
    what you chose, the agent channel and panel certificates, rendering,
    enabling the core children, the overlay, the AI gateway, the panel
    password, starting the hub's service, this machine's agent.

The hub's service serves the same questions in a browser from the install,
through :func:`serve_until_set_up`. Whichever of it and this command starts
the steps first holds the setup lock, and the other is refused with
``setup_in_progress``. When the service's run finishes, the service exits
and comes back as the panel, which installs this machine's agent.
"""

import argparse
import base64
import hashlib
import json
import os
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from functools import partial
from pathlib import Path

from neutrino_hub import edition
from neutrino_hub.exceptions import WizardAborted
from neutrino_hub.modules.router.constants import ROUTER_FAMILY_IPV4
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.router.link_status import RouterLinkStatus, device_addresses
from neutrino_hub.modules.router.controller import (
    RouterStateController,
    failure_text,
    router_lock,
)
from neutrino_hub.modules.router.routes import RouterInterfaceApplier
from neutrino_hub.system.constants import (
    SYSTEM_CHECKOUT_PACKAGES,
    SYSTEM_RUNTIME_PACKAGES,
    SYSTEM_FAIL2BAN_JAIL,
    SYSTEM_FAIL2BAN_JAIL_PATH,
)
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_BINARY_PATH
from neutrino_hub.modules.cliproxyapi.provisioner import CliproxyApiProvisioner
from neutrino_hub.modules.devices.agent_package import (
    AGENT_PACKAGE_FAMILY_OF_OS,
    AGENT_PACKAGE_FAMILY_OF_PLATFORM,
    AgentPackageCache,
)
from neutrino_hub.modules.devices.constants import (
    DEVICE_LOGIN_KIND,
    DEVICE_LOGIN_NAME,
    DEVICE_LOGIN_PASSWORD_FIELD,
)
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.modules.devices.setup_default import write_setup_default
from neutrino_hub.modules.easytier.constants import (
    EASYTIER_CLI_PATH,
    EASYTIER_CORE_PATH,
)
from neutrino_hub.modules.firewall.ops import open_setup_port
from neutrino_hub.modules.frp.constants import (
    FRP_ASSETS,
    FRP_BINARY_PATH,
    FRP_RELEASE_URL,
    FRP_VERSION,
)
from neutrino_hub.modules.netbird.constants import NETBIRD_BINARY_PATH
from neutrino_hub.modules.overlay.config import enabled_providers
from neutrino_hub.modules.overlay.ops import OverlaySwitcher
from neutrino_hub.system.machine import (
    distribution_family,
    machine_architecture,
    machine_id,
)
from neutrino_hub.system.installation import (
    is_packaged,
    project_root,
    venv_python,
)
from neutrino_hub.platforms.constants import PLATFORM_LINUX_USER_RUNTIME_ROOT
from neutrino_hub.platforms.detect import (
    hub_os,
    hub_platform,
    is_linux,
    process_controller,
)
from neutrino_hub.system.constants import (
    SYSTEM_RESTART_EXIT_STATUS,
    SYSTEM_SUPERVISED_CORE,
)
from neutrino_hub.system.units import SystemdUnitInstaller
from neutrino_hub.utils.constants import (
    is_dev_root_set,
    UTILS_CONFIG_DIR,
    UTILS_EXAMPLES_DIR,
    UTILS_GENERATED_DIR,
    UTILS_LOG_DIR,
    UTILS_PACKAGE_ROOT,
    UTILS_SETUP_LOG_PATH,
)
from neutrino_hub.utils.json_file import copy_example, read_config, write_config
from neutrino_hub.utils.source_fetch import SourceFetcher
from neutrino_hub.system import package_manager
from neutrino_hub.utils.subprocess_run import command_failure_text, run

from neutrino_hub.modules.transport.constants import TRANSPORT_BINARY_PATH
from neutrino_hub.modules.transport.ops import TransportApplier
from neutrino_hub.web.constants import (
    WEB_DEFAULT_HTTPS_LISTEN_PORT,
    WEB_CODE_SETUP_IN_PROGRESS,
    WEB_DEFAULT_LISTEN_PORT,
    WEB_HTTPS_SCHEME_PORT,
    WEB_IDENTITY_FILE,
    WEB_PANEL_TLS_AUTHORITY_PATH,
    WEB_PANEL_TLS_AUTHORITY_ROUTE,
    WEB_SETTING_HTTPS,
    WEB_SETTING_HTTPS_PORT,
    WEB_SETUP_GRACE_S,
    WEB_RESTORE_LOCAL_AGENT_PATH,
    WEB_SETUP_LOCAL_AGENT_PATH,
    WEB_SETUP_WAIT_S,
)
from neutrino_hub.web.identity import ensure_hub_identity
from neutrino_hub.web.identity import hub_name
from neutrino_hub.web.panel_port import write_panel_port
from neutrino_hub.web.panel_tls import (
    authority_der,
    authority_file_name,
    ensure_served,
    is_https_enabled,
)
from neutrino_hub.web.setup_app import (
    SetupLock,
    WebSetupServer,
    WebSetupSession,
    ensure_setup_token,
    remove_setup_token,
)

from neutrino_hub.cli.password import is_password_set, store_password
from neutrino_hub.modules.credentials.vault import SecretVault
from neutrino_hub.cli.reporter import InstallReporter, InstallSessionReporter
from neutrino_hub.cli import wizard

# --- config ---
# What the panel is asked for, on loopback, once it is running.
SETUP_LOGIN_PATH = "/api/hub/auth/login"
# What a run says to a box somebody already set up.
SETUP_ALREADY_SET_UP = (
    "error: this hub is already set up. `nhub apply` makes a config "
    "change true; `nhub reset all` returns the box to a fresh one."
)
SETUP_ENROLLMENT_PATH = "/api/hub/device/enrollment/create"
SETUP_PANEL_TIMEOUT_S = 10
# How long the panel gets to start listening before its link is given up on.
SETUP_PANEL_WAIT_S = 30.0
SETUP_PANEL_POLL_S = 1.0
# The largest frp release archive a checkout's fetch takes.
FRPC_FETCH_LIMIT_BYTES = 256 * 1024 * 1024
# The browser wizard listens on every address, because whoever opens it is on
# one of this machine's networks and setup does not yet know which.
SETUP_BROWSER_HOST = "0.0.0.0"
# What starting the services means. In a browser the panel is left out and
# started last, because until then the wizard is what holds its port.
# The proxy core's unit is the proxy's, from the edition table.
SETUP_CORE_SERVICES = (
    "router",
    "transport",
    *edition.hooks("services"),
    "dnsmasq",
    "web",
)
# Where a signed-in user's session bus lives on Linux; the opener steps down
# to reach it, because setup runs as root and root has no browser session.
SETUP_USER_RUNTIME_ROOT = Path(PLATFORM_LINUX_USER_RUNTIME_ROOT)
# The distribution's own unit. It ships an ExecReload, which is what a
# newly written jail wants.
SETUP_FAIL2BAN_UNIT = "fail2ban"
# The steps outside :data:`CORE_STEPS`, named so a browser words them the way
# it words the rest.
SETUP_STEP_WRITE_ANSWERS = "write_answers"
SETUP_STEP_PANEL_PASSWORD = "panel_password"
SETUP_STEP_LOCAL_AGENT = "local_agent"
SETUP_STEP_START_SERVICE = "start_services"
# The panel's settings, which the transport step renders the agent port from.
PANEL_SETTINGS_FILE = "web/settings.json"
# Which agent package a family takes. The hub's package carries one of each
# for its own machine, so this box is served without a download; a family
# with no agent build gets none, and the step says so instead of failing the
# run.
SETUP_AGENT_PACKAGE_FAMILIES = AGENT_PACKAGE_FAMILY_OF_PLATFORM
# Joining the hub over the agent channel, which includes the first
# handshake with a panel that has just started.
SETUP_AGENT_JOIN_TIMEOUT_S = 120
# Asking for this port is asking the operating system for whichever one is
# free, which is what the wizard falls back to when the panel's is taken.
SETUP_BROWSER_ANY_PORT = 0
SETUP_SERVICES_BEFORE_PANEL = SETUP_CORE_SERVICES[:-1]
# What the macOS and Windows package carries, which their setup checks for
# in place of system packages.
SETUP_CARRIED_PROGRAMS = (
    *edition.hooks("setup_carried_programs"),
    NETBIRD_BINARY_PATH,
    CLIPROXYAPI_BINARY_PATH,
    EASYTIER_CORE_PATH,
    EASYTIER_CLI_PATH,
    FRP_BINARY_PATH,
)
# What writing the answers names: the proxy's part where the tree carries it.
SETUP_ANSWERS_WRITTEN = (
    "vault, network, proxy and panel ports"
    if edition.hooks("setup_answers")
    else "vault, network and panel ports"
)
# The setup lock this process takes, by the browser's answers or its own.
SETUP_LOCK = SetupLock()
CONFIG_FILES = (
    *(name for names in edition.hooks("setup_config_files") for name in names),
    "router/network.json",
    "router/connections.json",
    "web/settings.json",
    "devices/devices.json",
)


def main() -> int:
    """Set the gateway up.

    The step table is defined at the bottom of this file, after the step
    functions it names.

    Returns:
        Process exit status: 0 on success, 1 on failure.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--stdin",
        action="store_true",
        help="read every answer, as one JSON object, from standard input",
    )
    source.add_argument(
        "--json",
        metavar="PATH",
        help="read every answer from this JSON file",
    )
    arguments = parser.parse_args()

    platform = hub_platform()
    if not platform.is_elevated():
        print(
            f"error: setup must run as {platform.elevation_word} "
            f"({platform.elevation_hint('setup')})",
            file=sys.stderr,
        )
        return 1
    if is_password_set():
        print(SETUP_ALREADY_SET_UP, file=sys.stderr)
        return 1
    server = None
    try:
        answers, server = _answers(arguments)
    except WizardAborted as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    steps = [step for step in CORE_STEPS if step[2] not in _skipped_steps()]
    # The password and this machine's agent; outside Linux, the system
    # firewall and the service too.
    step_count = (
        len(steps)
        + 3
        + (0 if is_linux() else 1)
        + (0 if is_linux() or is_dev_root_set() else 1)
    )
    is_coloured = not os.environ.get("NO_COLOR") and sys.stdout.isatty()
    if server is None:
        reporter = InstallReporter(
            total_step_count=step_count,
            is_color_enabled=is_coloured,
            log_path=UTILS_SETUP_LOG_PATH,
        )
    else:
        steps = _panel_started_last(steps)
        reporter = InstallSessionReporter(
            session=server.session,
            total_step_count=step_count,
            is_color_enabled=is_coloured,
            log_path=UTILS_SETUP_LOG_PATH,
        )
    return _setup(reporter, steps, answers, server=server)


def serve_until_set_up(stop) -> int:
    """Serve the browser wizard from the hub's service until the box is set up.

    The service runs the steps itself when the browser's answers arrive.
    Answers it cannot use are sent back to the browser; a run that fails
    keeps the wizard served, and the next answers run the steps again.

    Args:
        stop: A :class:`threading.Event` set when the service is asked to
            stop.

    Returns:
        :data:`SYSTEM_RESTART_EXIT_STATUS` once the box is set up, by these
        steps or by ``nhub setup``; 0 when stopped; 1 when the wizard
        cannot be served.
    """
    try:
        token = ensure_setup_token()
    except OSError as error:
        print(f"error: the setup token cannot be kept ({error})", file=sys.stderr)
        return 1
    session = WebSetupSession(
        context=wizard.context(), token=token, setup_lock=SETUP_LOCK
    )
    server = WebSetupServer(
        session=session, host=SETUP_BROWSER_HOST, port=_browser_port()
    )
    if not server.start():
        print(
            f"error: the setup wizard cannot listen on port {server.port}",
            file=sys.stderr,
        )
        return 1
    print(f"serving the setup wizard on port {server.port}", flush=True)
    _open_setup_port(server.port)
    steps = _panel_started_last(
        [step for step in CORE_STEPS if step[2] not in _skipped_steps()]
    )
    while not stop.is_set():
        if is_password_set() and SETUP_LOCK.acquire():
            server.stop()
            return SYSTEM_RESTART_EXIT_STATUS
        document = session.wait(WEB_SETUP_WAIT_S)
        if not document:
            continue
        try:
            answers = wizard.from_document(document)
        except WizardAborted:
            session.reject()
            SETUP_LOCK.release()
            continue
        reporter = InstallSessionReporter(
            session=session,
            total_step_count=len(steps) + 2 + (0 if is_linux() else 1),
            is_color_enabled=False,
            log_path=UTILS_SETUP_LOG_PATH,
        )
        status = _setup(reporter, steps, answers, server=server, is_service=True)
        if status == SYSTEM_RESTART_EXIT_STATUS:
            return status
        session.forget_answers()
        SETUP_LOCK.release()
    server.stop()
    return 0


def finish_local_agent() -> None:
    """Install this machine's agent and join it, when the first run left it to the panel.

    Runs in the panel's process, once it serves, and only when the service's
    run left the mark. The mark is removed once the agent has joined, or
    when this hub carries no agent for this machine. A reboot or a failure
    leaves it for the next start.
    """
    if not WEB_SETUP_LOCAL_AGENT_PATH.is_file():
        return
    reporter = InstallReporter(
        total_step_count=1, is_color_enabled=False, log_path=UTILS_SETUP_LOG_PATH
    )
    _wait_for_panel()
    if _install_local_agent("", reporter, link_of=_minted_link):
        WEB_SETUP_LOCAL_AGENT_PATH.unlink(missing_ok=True)


def join_local_agent_again(follow) -> None:
    """Join this machine's agent again onto its row, when the row's binding no longer works.

    Runs in the panel's process once it serves, after the agent's follow
    started. The row of this machine that holds a token and no static key
    was joined by an agent of 0.5. The join waits while the follow's script
    runs, and runs once the agent is at the version of the hub's package; an
    agent at another version is joined at a later start.

    Args:
        follow: The follow of this machine's agent, a
            :class:`neutrino_hub.modules.hub_update.local_agent.HubLocalAgentInstaller`.
    """
    if is_dev_root_set() or not is_local_agent_installed():
        return
    device = DeviceRegistry().find_by_machine_id(machine_id())
    if device is None or not device.client.token_sha256 or device.client.public_key:
        return
    reporter = InstallReporter(
        total_step_count=1, is_color_enabled=False, log_path=UTILS_SETUP_LOG_PATH
    )
    reporter.start("Joining this machine's agent again", code=SETUP_STEP_LOCAL_AGENT)
    follow.wait()
    if not follow.is_current():
        reporter.failed(
            "the agent is not at the hub's version; the panel's next start joins it"
        )
        return
    _wait_for_panel()
    link, note = _minted_link(device_id=device.id)
    if not link:
        reporter.failed(note)
        return
    try:
        run(
            [hub_platform().agent_command(), "join", link, "--yes"],
            timeout_s=SETUP_AGENT_JOIN_TIMEOUT_S,
        )
    except (subprocess.SubprocessError, OSError) as error:
        reporter.failed(command_failure_text(error))
        return
    reporter.done("joined")


def rejoin_local_agent() -> None:
    """Join this machine's agent to the restored row of this machine.

    Runs in the panel's process once it serves, after a restore left the
    mark naming the row; the mark is removed either way. A machine whose
    agent is not installed joins nothing.
    """
    if not WEB_RESTORE_LOCAL_AGENT_PATH.is_file():
        return
    try:
        if is_dev_root_set() or not is_local_agent_installed():
            return
        try:
            mark = json.loads(WEB_RESTORE_LOCAL_AGENT_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            mark = {}
        device_id = (
            str(mark.get("device_id", "") or "") if isinstance(mark, dict) else ""
        )
        reporter = InstallReporter(
            total_step_count=1, is_color_enabled=False, log_path=UTILS_SETUP_LOG_PATH
        )
        reporter.start("Joining this machine's agent", code=SETUP_STEP_LOCAL_AGENT)
        _wait_for_panel()
        link, note = _minted_link(device_id=device_id or None)
        if not link:
            reporter.failed(note)
            return
        try:
            run(
                [hub_platform().agent_command(), "join", link, "--yes"],
                timeout_s=SETUP_AGENT_JOIN_TIMEOUT_S,
            )
        except (subprocess.SubprocessError, OSError) as error:
            reporter.failed(command_failure_text(error))
            return
        reporter.done("joined")
    finally:
        WEB_RESTORE_LOCAL_AGENT_PATH.unlink(missing_ok=True)


def _open_setup_port(port: int) -> None:
    """Open the wizard's port in the system firewall the hub writes.

    Args:
        port: The port the wizard listens on.
    """
    try:
        notes = open_setup_port(port)
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print(
            f"warning: port {port} is not open in the system firewall "
            f"({command_failure_text(error)}); open it there to reach the "
            "wizard from another machine",
            file=sys.stderr,
        )
        return
    for note in notes:
        print(f"  {note}", flush=True)


def is_local_agent_installed() -> bool:
    """Whether this machine's agent is installed.

    Returns:
        True when the agent's command is on ``PATH`` or at its absolute path.
    """
    command = hub_platform().agent_command()
    if os.path.isabs(command):
        return os.path.isfile(command)
    return shutil.which(command) is not None


def _wait_for_panel() -> None:
    """Wait, at most the panel's wait, for the panel's port to take connections."""
    deadline = time.monotonic() + SETUP_PANEL_WAIT_S
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(
                ("127.0.0.1", _browser_port()), timeout=SETUP_PANEL_TIMEOUT_S
            ):
                return
        except OSError:
            time.sleep(SETUP_PANEL_POLL_S)


def _minted_link(device_id: "str | None" = None) -> tuple:
    """One enrollment link minted by the panel in this process.

    Args:
        device_id: The stored row to join, or None for whichever row the
            machine id finds or a new one.

    Returns:
        The link and an empty note, or an empty link and why there is none.
    """
    from fastapi import HTTPException

    from neutrino_hub.web.app import shared_runtime
    from neutrino_hub.web.routers.hub.device import generate_enrollment_link

    try:
        link, _ = generate_enrollment_link(
            shared_runtime(), name="", device_id=device_id, is_hub=True
        )
    except HTTPException as error:
        return "", f"the panel cannot mint a link ({error.detail})"
    return link, ""


def _answers(arguments):
    """What this run was told, however it was told.

    Args:
        arguments: The parsed command line.

    Returns:
        The answers to act on, and the server the browser answered on — None
        for every other way of answering, because there is nothing to shut
        down afterwards.

    Raises:
        WizardAborted: On an answers document that cannot be used, one whose
            default account fails its test, or a wizard nobody finished.
    """
    if arguments.stdin:
        answers = wizard.from_document(_parsed(sys.stdin.read(), "standard input"))
        wizard.check_default_account(answers)
        return answers, None
    if arguments.json:
        path = Path(arguments.json)
        try:
            document = _parsed(path.read_text(encoding="utf-8-sig"), str(path))
        except OSError as error:
            raise WizardAborted(str(error)) from error
        answers = wizard.from_document(document)
        wizard.check_default_account(answers)
        return answers, None
    answered = _browser_answers()
    if answered is not None:
        return answered
    return wizard.ask(), None


def _browser_answers():
    """Open the questions in a browser, and wait for them to come back.

    The page is offered whatever this machine is. A box being set up over SSH
    has no browser of its own and every reason to be answered from one: the
    person is sitting at a machine that has one, and the terminal prints the
    address to open. Only somebody pressing Enter goes to the terminal's own
    screens.

    Returns:
        The answers and the server they arrived on, or None when the server
        cannot be started or whoever is at the keyboard would rather answer in
        the terminal.

    Raises:
        WizardAborted: When this machine has nothing to configure.
        SystemExit: 0 when the service's browser wizard set the box up while
            the terminal waited at its welcome.
    """
    if _is_service_serving():
        _say_where_the_service_asks()
        if not wizard.welcome(is_done=is_password_set):
            print(
                f"  The hub was set up in the browser; its panel is at {_panel_url()}"
            )
            raise SystemExit(0)
        return None
    session = WebSetupSession(context=wizard.context(), setup_lock=SETUP_LOCK)
    server = _browser_server(session)
    if server is None:
        # No port to answer on, so there is no page to offer. The terminal's
        # own screens are the whole wizard.
        wizard.welcome()
        return None
    # Something here may be able to open a page; where nothing can, the
    # addresses printed below are how it is reached.
    is_opened = _open_browser(_wizard_url(server.port, session.token))
    while True:
        is_answered = wizard.offer_browser(
            urls=_reachable_urls(server.port),
            token=session.token,
            arrived=lambda: bool(session.wait(WEB_SETUP_WAIT_S)),
            is_opened=is_opened,
        )
        if not is_answered:
            server.stop()
            return None
        try:
            return wizard.from_document(session.wait(WEB_SETUP_WAIT_S)), server
        except WizardAborted as error:
            # The browser is the one that can fix this, so it is told — and so
            # is the terminal, which is where a run that goes wrong is read.
            print(f"\n  the browser sent answers that cannot be used: {error}")
            session.reject()


def _is_service_serving() -> bool:
    """Whether the hub's service runs, and so serves the wizard on the panel's port.

    Returns:
        False under a development root, which runs no service.
    """
    if is_dev_root_set():
        return False
    try:
        return process_controller().status("web").is_active
    except (subprocess.SubprocessError, OSError, KeyError):
        return False


def _say_where_the_service_asks() -> None:
    """Print where the hub's service serves the same questions in a browser."""
    try:
        token = ensure_setup_token()
    except OSError:
        return
    print()
    print("  The hub's service asks the same questions in a browser at:")
    print()
    for url in _reachable_urls(_browser_port()):
        print(f"    {url}/?token={token}")
    print()


def _browser_command(url: str) -> "list | None":
    """The command that opens this Linux machine's own browser, or None.

    Under sudo the opener runs as the person who called sudo, on their
    session bus; stepping down is ``runuser``, never sudo.

    Args:
        url: What the browser should open.

    Returns:
        An argument vector, or None when nothing here can open a page.
    """
    return hub_platform().browser_command(
        url, user_runtime_root=SETUP_USER_RUNTIME_ROOT
    )


def _open_browser(url: str) -> bool:
    """Open the wizard on this machine, and carry on either way.

    Args:
        url: What the browser should open.

    Returns:
        True when an opener was started.
    """
    if not is_linux():
        return hub_platform().open_browser(url)
    return hub_platform().open_browser(url, user_runtime_root=SETUP_USER_RUNTIME_ROOT)


def _wizard_url(port: int, token: str) -> str:
    """The address this machine's own browser opens the wizard at.

    Args:
        port: The wizard's port.
        token: The run's token.

    Returns:
        ``http://127.0.0.1:<port>/?token=<token>``, the host ``localhost`` on
        macOS.
    """
    return f"http://{hub_platform().panel_browser_host}:{port}/?token={token}"


def _browser_server(session):
    """The wizard's server, on the best port it can get.

    The panel's own port first, and for its reasons: it is the one the
    firewall opens to the served networks, and the one whoever set this box up
    will have in their address bar afterwards. Anything already holding it
    means taking whichever port is free instead — a wizard on an odd port is
    still a wizard, and the terminal prints the address either way.

    Args:
        session: The run to serve.

    Returns:
        A server that is listening, or None when nothing could be started at
        all — which is not a failure, only the terminal doing the asking.
    """
    for wanted in (_browser_port(), SETUP_BROWSER_ANY_PORT):
        try:
            server = WebSetupServer(
                session=session, host=SETUP_BROWSER_HOST, port=wanted
            )
            if server.start():
                return server
        except (OSError, RuntimeError, ValueError) as error:
            print(f"\n  the browser wizard could not start: {error}", file=sys.stderr)
            return None
    print(
        "\n  no port could be found for the browser wizard.",
        file=sys.stderr,
    )
    return None


def _browser_port() -> int:
    """What the browser wizard asks for first.

    Returns:
        The panel's own port.
    """
    try:
        return _configured_port()
    except (FileNotFoundError, ValueError):
        return WEB_DEFAULT_LISTEN_PORT


def _reachable_urls(port: int) -> list:
    """Every address this machine can be opened at right now.

    Before setup there is no configuration to read a served address out of,
    so this is what the interfaces actually carry — and all of them, because
    which one the browser is on is not this machine's to know.

    Args:
        port: The port the wizard actually took.

    Returns:
        One URL per address, the hostname when no interface carries one.
    """
    urls = []
    for link in RouterLinkStatus().all_links():
        if link.name == "lo" or not link.ipv4_address:
            continue
        urls.append(f"http://{link.ipv4_address.split('/')[0]}:{port}")
    return urls or [f"http://{socket.gethostname()}:{port}"]


def _panel_started_last(steps: list) -> list:
    """The step table with the panel left out of starting the services.

    The browser wizard is holding the panel's port, so starting the panel
    among the others would fail to bind. It is started at the very end
    instead, once the wizard has let go.

    Args:
        steps: The table to rewrite.

    Returns:
        The same table, with the starting step narrowed.
    """
    return [
        (
            (
                step_id,
                description,
                partial(_step_start_services, names=SETUP_SERVICES_BEFORE_PANEL),
            )
            if step is _step_start_services
            else (step_id, description, step)
        )
        for step_id, description, step in steps
    ]


def _parsed(text: str, what: str) -> dict:
    """One JSON document, or a refusal naming where it came from.

    Args:
        text: The document.
        what: Where it was read from, for the message.

    Returns:
        The parsed object.

    Raises:
        WizardAborted: When it is not valid JSON.
    """
    try:
        return json.loads(text)
    except ValueError as error:
        raise WizardAborted(f"{what} is not valid JSON: {error}") from error


def _skipped_steps() -> tuple:
    """The steps a development root, macOS or Windows does not run.

    A checkout takes the interfaces over and writes the firewall exactly as a
    package does, because those are what it exists to develop. The one thing
    it does not do is install the hub as a service: `nhub --dev run` is what
    runs the panel instead. Outside Linux the installer registered the one
    service, SSH and the interfaces are the system's, and the service is
    started once by :func:`_start_panel`, after the password. The table is
    in design/general/architecture.md.

    Returns:
        The step functions to leave out, empty on a real Linux install.
    """
    skipped = ()
    if not is_linux():
        skipped += (
            _step_fail2ban,
            _step_systemd_units,
            _step_interfaces,
            _step_start_services,
        )
    if is_dev_root_set():
        skipped += (_step_systemd_units, _step_enable_services, _step_start_services)
    return skipped


def _setup(
    reporter: InstallReporter,
    steps: list,
    answers,
    *,
    server=None,
    is_service: bool = False,
) -> int:
    """Run every step, then store the password and hand the box over.

    Args:
        reporter: Where progress lines go.
        steps: The step table to run, in order.
        answers: What the wizard collected.
        server: The browser wizard's server when the questions were answered
            there, which has to give the panel's port back before the panel
            can start. None when they were answered anywhere else.
        is_service: Whether this process is the hub's service, which comes
            back as the panel by exiting.

    Returns:
        Process exit status; :data:`SYSTEM_RESTART_EXIT_STATUS` when the
        service's run finished.
    """
    if not SETUP_LOCK.acquire():
        print(
            f'error: {{"code": "{WEB_CODE_SETUP_IN_PROGRESS}"}}: the hub is '
            "being set up from the browser wizard or another nhub setup",
            file=sys.stderr,
        )
        return 1
    if is_password_set():
        SETUP_LOCK.release()
        print(SETUP_ALREADY_SET_UP, file=sys.stderr)
        return 1
    if not is_linux():
        process_controller().hold_service()
    # From here the machine is being changed, and the session watching it is
    # often held over an interface this run is about to reconfigure. A hang-up
    # from that must not end the run: a first run stopped halfway leaves a box
    # that is neither what it was nor what it was asked to be, and nobody is
    # there to see which. Every line is already going to the log as well, so
    # what happened is readable after reconnecting.
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
    reporter.banner("Neutrino Hub setup")
    # Before the first step rather than after the last: somebody who loses the
    # session at step nine needs to have already read where to look.
    reporter.note(f"this run is written to {UTILS_SETUP_LOG_PATH}")
    reporter.note(
        "The initialization process will finish on its own, network might be "
        "interrupted, please reconnect when interruption happens"
    )
    reporter.blank()
    for step_id, description, step in steps:
        reporter.start(description, code=step_id)
        try:
            note = step(reporter)
        except (subprocess.SubprocessError, OSError, ValueError) as error:
            reporter.failed(command_failure_text(error))
            if step not in SETUP_STEPS_THE_BOX_SURVIVES:
                return 1
            continue
        reporter.done(note)
        if step is _step_config_files:
            # After the examples land and before anything applies them: what
            # the wizard planned replaces the three-port appliance and the
            # placeholder nodes they describe. Guarded like a step, because
            # it fails the same ways and a traceback here says nothing. The
            # vault comes first: the steps after this seal material under its
            # data key.
            reporter.start("Writing what you chose", code=SETUP_STEP_WRITE_ANSWERS)
            try:
                SecretVault().initialize(answers.vault_passphrase)
                write_config("router/network.json", answers.network.to_dict())
                for write_answers in edition.hooks("setup_answers"):
                    write_answers(answers.proxy)
                _write_panel_settings(
                    answers.listen_port,
                    answers.https_listen_port,
                    answers.language,
                    answers.is_https_enabled,
                )
                _write_default_account(answers.default_account)
            except (
                subprocess.SubprocessError,
                OSError,
                ValueError,
                TypeError,
            ) as error:
                reporter.failed(command_failure_text(error))
                return 1
            reporter.done(SETUP_ANSWERS_WRITTEN)

    # Last, because the settings file it writes into is one of the files the
    # steps above copy from its example.
    reporter.start("Setting the panel password", code=SETUP_STEP_PANEL_PASSWORD)
    store_password(answers.password)
    remove_setup_token()
    reporter.done("stored")

    panel_url = _panel_url()
    authority = _authority(_panel_http_url()) if answers.is_https_enabled else None
    if not is_linux():
        _write_system_firewall(reporter)
    if server is not None:
        return _hand_over(
            server,
            panel_url,
            answers.password,
            reporter,
            authority,
            is_service=is_service,
        )
    if not _start_panel(reporter):
        return 1
    _install_local_agent(answers.password, reporter)
    link, note = _enrollment_link(answers.password)
    wizard.finish(
        panel_url=panel_url,
        link=link,
        note=note,
        joined=_joined_devices,
        authority=authority,
        is_waiting=sys.stdin.isatty(),
    )
    return 0


def _write_default_account(chosen) -> None:
    """Keep the default account the setup asked for this machine's first report.

    A Windows password is stored as a vault login named ``<host name> /
    <account>``; the vault is made in the same step, before this.

    Args:
        chosen: The answers' :class:`wizard.WizardDefaultAccount`; None
            keeps nothing.

    Raises:
        OSError: When the file cannot be written.
        ValueError: When the password cannot be sealed.
    """
    if chosen is None:
        return
    login_id = ""
    if chosen.password:
        login_id = (
            SecretVault()
            .add(
                kind=DEVICE_LOGIN_KIND,
                name=DEVICE_LOGIN_NAME.format(
                    device=socket.gethostname(), account=chosen.account
                ),
                secret={DEVICE_LOGIN_PASSWORD_FIELD: chosen.password},
            )
            .id
        )
    write_setup_default(chosen.account, login_id)


def _write_system_firewall(reporter) -> None:
    """Write the system firewall once on macOS and Windows, before the service starts.

    A failure is reported as a note and the run goes on.

    Args:
        reporter: Where the step is reported.
    """
    reporter.start("Opening the hub's ports", code=SETUP_STEP_START_SERVICE)
    try:
        failed = failure_text(RouterStateController().write_system_firewall())
    except (TimeoutError, ValueError, OSError) as error:
        failed = command_failure_text(error)
    if failed:
        reporter.note(f"the system firewall was not written: {failed}")
    reporter.done("system firewall written" if not failed else "")


def _authority(panel_url: str) -> "dict | None":
    """The certificate authority a browser installs before it opens the panel.

    Args:
        panel_url: The panel's HTTP address, which serves the download to a
            browser that does not trust the HTTPS port yet.

    Returns:
        ``url`` and ``file_name`` for the download, ``fingerprint`` as hex,
        and ``der`` in base64 for a page that downloads it while the panel
        is still starting; None when there is no authority.
    """
    try:
        der = authority_der()
    except (OSError, ValueError):
        return None
    try:
        name = hub_name()
    except (OSError, ValueError):
        name = ""
    return {
        "url": f"{panel_url}{WEB_PANEL_TLS_AUTHORITY_ROUTE}",
        "file_name": authority_file_name(name),
        "fingerprint": hashlib.sha256(der).hexdigest(),
        "der": base64.b64encode(der).decode("ascii"),
    }


def _hand_over(
    server,
    panel_url: str,
    password: str,
    reporter,
    authority: "dict | None" = None,
    *,
    is_service: bool = False,
) -> int:
    """Give the port back and start the panel the browser goes on to.

    The enrollment link is not generated for the person here: a browser that
    has the panel has the Devices page, which is where links come from. The
    terminal is given one only because it has nothing else. This machine's
    own agent is joined either way, because a hub hosts nothing itself.

    Args:
        server: The browser wizard's server.
        panel_url: Where the panel will answer.
        password: The panel password, to mint the local agent's link with.
        reporter: Where the local agent step is reported.
        authority: The authority the last page offers to install, None when
            the panel speaks HTTP.
        is_service: Whether this process is the hub's service. It does not
            start the panel; it leaves this machine's agent to the panel and
            exits.

    Returns:
        Process exit status; :data:`SYSTEM_RESTART_EXIT_STATUS` for the
        service.
    """
    server.session.finish(panel_url=panel_url, authority=authority)
    # The closing screen exists only if a poll reads the finished state, so
    # the server waits for that rather than racing it on a timer; a page
    # somebody closed stops nothing beyond the grace. The moment after is
    # for the reply to flush before the socket goes away.
    server.session.wait_done_served(WEB_SETUP_GRACE_S * 3)
    time.sleep(0.3)
    server.stop()
    if is_service:
        if not is_dev_root_set():
            WEB_SETUP_LOCAL_AGENT_PATH.parent.mkdir(parents=True, exist_ok=True)
            WEB_SETUP_LOCAL_AGENT_PATH.touch()
        return SYSTEM_RESTART_EXIT_STATUS
    if not _start_panel(reporter):
        return 1
    _install_local_agent(password, reporter)
    print()
    print(f"  The panel is at   {panel_url}")
    print()
    if authority:
        for line in wizard.authority_lines(authority):
            print(line)
        print()
    return 0


def _start_panel(reporter) -> bool:
    """Start the panel, where starting it is this command's job.

    A development root installs no units — `nhub --dev run` is what runs the
    panel there — so asking systemd for one is asking for a unit nobody
    wrote. On Linux the panel's unit starts again so it reads the password
    just stored. On macOS and Windows this is the one start of the hub's
    service, a step of its own; a service a boot already started is started
    again.

    Args:
        reporter: Where the step is reported outside Linux.

    Returns:
        False when the hub's service could not be started.

    Raises:
        subprocess.CalledProcessError: If systemd refuses the panel's start.
    """
    if is_dev_root_set():
        return True
    if is_linux():
        process_controller().restart("web")
        return True
    reporter.start("Starting the hub's service", code=SETUP_STEP_START_SERVICE)
    try:
        process_controller().restart("web")
    except (subprocess.SubprocessError, OSError) as error:
        reporter.failed(command_failure_text(error))
        return False
    reporter.done("started the hub's service")
    return True


def _joined_devices() -> list:
    """The devices that have enrolled, as the panel wrote them down.

    Returns:
        Their names, empty when none has joined or nothing was written.
    """
    try:
        devices = read_config("devices/devices.json").get("devices", {})
    except (FileNotFoundError, ValueError):
        return []
    return [
        record.get("name") or address
        for address, record in devices.items()
        if isinstance(record, dict)
    ]


def _install_local_agent(password: str, reporter, *, link_of=None) -> bool:
    """Put this machine's own agent on it, and join it to this hub.

    The hub hosts no module itself: what a device runs, it runs through an
    agent, and the box the hub is on is a device like the others. The package
    is the one this hub hands out to the fleet, taken from its own cache, so
    the machine needs no network for it and the two cannot be different
    versions.

    A failure here is said and the run goes on: the gateway is a gateway
    without it, and the Devices page installs an agent on any machine,
    including this one.

    Args:
        password: The panel password, to mint the enrollment link with.
        reporter: Where the step is reported.
        link_of: Returns the link and a note in place of asking the panel
            with the password; None asks the panel.

    Returns:
        True when the agent joined, under a development root, and when this
        hub carries no agent for this machine; False when a step failed.
    """
    # A development root installs no packages and runs no units.
    if is_dev_root_set():
        return True
    reporter.start("Installing this machine's agent", code=SETUP_STEP_LOCAL_AGENT)
    if is_linux():
        family = SETUP_AGENT_PACKAGE_FAMILIES.get(distribution_family(), "")
    else:
        family = AGENT_PACKAGE_FAMILY_OF_OS.get(hub_os(), "")
    architecture = machine_architecture()
    cache = AgentPackageCache()
    if not family or not cache.serves(family=family, architecture=architecture):
        reporter.failed("this hub carries no agent for this machine")
        return True
    # The package depends on the libraries its remote desktop host draws
    # with, which a headless board installs for the first time here.
    reporter.note(
        "installing neutrino-agent and the libraries its remote desktop host "
        "needs; a small board takes minutes"
    )
    try:
        package = str(cache.package(family=family, architecture=architecture))
        if is_linux():
            package_manager.current().install_file(package)
        else:
            run(
                hub_platform().agent_install_command(package),
                timeout_s=package_manager.PACKAGE_INSTALL_TIMEOUT_S,
            )
        reporter.note("installed; joining this hub")
        link, note = link_of() if link_of else _enrollment_link(password)
        if not link:
            reporter.failed(note)
            return False
        run(
            [hub_platform().agent_command(), "join", link, "--yes"],
            timeout_s=SETUP_AGENT_JOIN_TIMEOUT_S,
        )
    except (
        subprocess.SubprocessError,
        OSError,
        ValueError,
        RuntimeError,
    ) as error:
        reporter.failed(command_failure_text(error))
        return False
    reporter.done("installed and joined")
    return True


def _write_panel_settings(
    port: int, https_port: int, language: str, is_https_enabled: bool
) -> None:
    """Put the panel on the ports, language and scheme that were asked for.

    Args:
        port: The port the panel answers HTTP on.
        https_port: The port the panel answers HTTPS on.
        language: The language the panel is drawn in.
        is_https_enabled: Whether the HTTP port sends browsers to the HTTPS
            port.
    """
    settings = read_config("web/settings.json")
    settings["listen_port"] = port
    settings[WEB_SETTING_HTTPS_PORT] = https_port
    settings["language"] = language
    settings[WEB_SETTING_HTTPS] = is_https_enabled
    write_config("web/settings.json", settings)
    write_panel_port(port)


def _enrollment_link(password: str) -> tuple:
    """One enrollment link, generated by the panel that has just started.

    The panel holds the open tickets, so this asks the panel for one.

    Args:
        password: The panel password, to open a session with.

    Returns:
        The link and an empty note, or an empty link and why there is none.
    """
    if is_dev_root_set():
        return "", "No panel is running under --dev; start one with `nhub --dev run`."
    base = _loopback_url()
    # The panel was started a moment ago and binds its socket when uvicorn is
    # ready, not when systemd returns, so the first ask is often too early.
    deadline = time.monotonic() + SETUP_PANEL_WAIT_S
    while True:
        try:
            session = _post(f"{base}{SETUP_LOGIN_PATH}", {"password": password})
            cookie = session.headers.get("set-cookie", "").split(";")[0]
            generated = _post(
                f"{base}{SETUP_ENROLLMENT_PATH}",
                {"name": "", "is_hub": True},
                cookie=cookie,
            )
            return json.loads(generated.read())["link"], ""
        except (OSError, ValueError, KeyError) as error:
            if time.monotonic() >= deadline:
                return "", (
                    f"The panel did not answer in {SETUP_PANEL_WAIT_S:.0f}s "
                    f"({error}); its Agents page generates a link."
                )
            time.sleep(SETUP_PANEL_POLL_S)


def _post(url: str, body: dict, *, cookie: str = ""):
    """One JSON POST to the panel on loopback.

    Args:
        url: Where to post.
        body: What to send.
        cookie: A session cookie, for the calls that need one.

    Returns:
        The open response.
    """
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    if cookie:
        request.add_header("Cookie", cookie)
    context = None
    if url.startswith("https:"):
        # The panel's certificate is signed by this hub's own authority, and
        # 127.0.0.1 is one of its names.
        context = ssl.create_default_context(cafile=str(WEB_PANEL_TLS_AUTHORITY_PATH))
    return urllib.request.urlopen(
        request, timeout=SETUP_PANEL_TIMEOUT_S, context=context
    )


def _configured_port() -> int:
    """The port the panel was told to listen on."""
    return read_config("web/settings.json").get("listen_port", WEB_DEFAULT_LISTEN_PORT)


def _configured_https_port() -> int:
    """The port the panel was told to serve HTTPS on."""
    return int(
        read_config("web/settings.json").get(
            WEB_SETTING_HTTPS_PORT, WEB_DEFAULT_HTTPS_LISTEN_PORT
        )
    )


def _loopback_url() -> str:
    """The panel on loopback, on the port a browser ends up on.

    Returns:
        ``https://127.0.0.1:<https port>`` while HTTPS is on, else
        ``http://127.0.0.1:<port>``.
    """
    if is_https_enabled():
        return f"https://127.0.0.1:{_configured_https_port()}"
    return f"http://127.0.0.1:{_configured_port()}"


def _panel_url() -> str:
    """Where a browser opens the panel.

    Returns:
        ``https://<host>`` while HTTPS is on, with the HTTPS port unless it
        is 443, else the HTTP address.
    """
    if not is_https_enabled():
        return _panel_http_url()
    port = _configured_https_port()
    suffix = "" if port == WEB_HTTPS_SCHEME_PORT else f":{port}"
    return f"https://{_panel_host()}{suffix}"


def _panel_http_url() -> str:
    """The panel's HTTP address, which serves the authority whatever the scheme.

    Returns:
        ``http://<host>:<port>``.
    """
    return f"http://{_panel_host()}:{_configured_port()}"


def _panel_host() -> str:
    """The address the machine in front of the panel reaches it at.

    Returns:
        The address of a network this box serves, or of an interface whose
        IPv4 segment is exposed where it serves none, which is every address
        a server has, and the hostname when it has neither.
    """
    network = _network_config()
    for interface in network.interfaces:
        if interface.role == "lan" and interface.lan.address:
            return interface.lan.address
    status = RouterLinkStatus()
    present = list(device_addresses())
    for name in network.exposed_device_names_on(present, ROUTER_FAMILY_IPV4):
        address = status.link(name).ipv4_address
        if address:
            return address.partition("/")[0]
    return socket.gethostname()


def _step_cliproxyapi(reporter: InstallReporter) -> str:
    result = CliproxyApiProvisioner().provision(report=reporter.note)
    if result.is_changed:
        reporter.note("add providers on the panel's Credentials page")
    return result.message


def _step_frpc(reporter: InstallReporter) -> str:
    """Setup's step that puts the pinned frpc in place.

    Args:
        reporter: Where progress lines go.

    Returns:
        What was installed, or the version already there.

    Raises:
        FileNotFoundError: When the package should carry frpc and does not.
        ValueError: When the download is not the pinned file.
        RuntimeError: On a system and machine frp publishes no build for.
        subprocess.CalledProcessError: When the download fails.
    """
    if FRP_BINARY_PATH.is_file():
        version = run([str(FRP_BINARY_PATH), "--version"], is_checked=False).stdout
        return f"frpc {version.strip()}" if version.strip() else "present"
    if is_packaged():
        raise FileNotFoundError(
            f"the package should carry frpc at {FRP_BINARY_PATH} and it is not "
            "there; reinstall the package rather than fetching one"
        )
    reporter.note(f"downloading frpc {FRP_VERSION} (~14 MB)")
    _fetch_frpc()
    return f"frpc {FRP_VERSION}"


def _fetch_frpc() -> None:
    """Put the pinned frpc release where the package would have put it.

    Raises:
        DownloadFailedError: When the release did not serve the pinned file.
        RuntimeError: On a system and machine frp publishes no build for.
    """
    system, machine = hub_os(), machine_architecture()
    if (system, machine) not in FRP_ASSETS:
        raise RuntimeError(f"frp publishes no frpc for {system} {machine}")
    asset, digest = FRP_ASSETS[(system, machine)]
    folder = asset.removesuffix(".zip").removesuffix(".tar.gz")
    member = f"{folder}/{FRP_BINARY_PATH.name}"
    url = FRP_RELEASE_URL.format(version=FRP_VERSION, asset=asset)
    with tempfile.TemporaryDirectory() as workdir:
        archive = (
            SourceFetcher()
            .fetch_file(
                file=asset,
                sources=[url],
                digest=f"sha256:{digest}",
                directory=Path(workdir),
                limit=FRPC_FETCH_LIMIT_BYTES,
            )
            .path
        )
        if asset.endswith(".zip"):
            with zipfile.ZipFile(archive) as bundle:
                content = bundle.read(member)
        else:
            with tarfile.open(archive) as bundle:
                content = bundle.extractfile(member).read()
    FRP_BINARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    FRP_BINARY_PATH.write_bytes(content)
    FRP_BINARY_PATH.chmod(0o755)


def _step_required_packages(reporter: InstallReporter) -> str:
    """Check what the hub cannot run without is here, and install nothing.

    A package declares these as its dependencies, so on a packaged machine the
    package manager installed them before anything of the hub was running —
    which is the only moment when taking NetworkManager down costs nothing. A
    checkout has no package, so it is told what to run. The division is in
    design/general/architecture.md.

    Args:
        reporter: Where progress lines go.

    Returns:
        What was found, and False: this step never changes the machine.

    Raises:
        FileNotFoundError: When something the hub cannot run without is
            missing.
    """
    if not is_linux():
        return _carried_programs_present()
    controller = package_manager.current()
    wanted = controller.names_for(SYSTEM_RUNTIME_PACKAGES)
    if not is_packaged():
        wanted += controller.names_for(SYSTEM_CHECKOUT_PACKAGES)
    missing = [name for name in wanted if not controller.is_installed(name)]
    if not missing:
        return f"{len(wanted)} present"
    raise FileNotFoundError(
        f"missing: {', '.join(missing)}\n"
        f"  install them first: {controller.install_command(tuple(missing))}"
    )


def _carried_programs_present() -> str:
    """Check the programs the macOS or Windows package carries are there.

    Returns:
        How many were found.

    Raises:
        FileNotFoundError: When one is missing.
    """
    missing = [str(path) for path in SETUP_CARRIED_PROGRAMS if not Path(path).is_file()]
    if missing:
        raise FileNotFoundError(
            f"missing: {', '.join(missing)}\n  the package carries them; reinstall it"
        )
    return f"{len(SETUP_CARRIED_PROGRAMS)} present"


def _step_fail2ban(reporter: InstallReporter) -> str:
    """Point fail2ban at SSH with the escalating ban ladder."""
    if (
        SYSTEM_FAIL2BAN_JAIL_PATH.is_file()
        and SYSTEM_FAIL2BAN_JAIL_PATH.read_text(encoding="utf-8")
        == SYSTEM_FAIL2BAN_JAIL
    ):
        return "already guarding ssh"
    SYSTEM_FAIL2BAN_JAIL_PATH.parent.mkdir(parents=True, exist_ok=True)
    SYSTEM_FAIL2BAN_JAIL_PATH.write_text(SYSTEM_FAIL2BAN_JAIL, encoding="utf-8")
    run(["systemctl", "enable", SETUP_FAIL2BAN_UNIT], is_checked=False)
    # Reload if it is up, start it if it is not — and never both. Starting it
    # with `--now` and then restarting it races the unit against itself: the
    # restart's stop half runs `fail2ban-client stop` before the server it
    # just started has made its socket, that fails with 255, and systemd
    # falls back to signalling and waits out the stop timeout. What the jail
    # written a line above actually needs is a reload.
    is_running = run(
        ["systemctl", "is-active", "--quiet", SETUP_FAIL2BAN_UNIT], is_checked=False
    ).is_success
    run(
        ["systemctl", "reload" if is_running else "start", SETUP_FAIL2BAN_UNIT],
        is_checked=False,
    )
    reporter.note("ssh failures now ban the source, 30 seconds up to a day")
    return "ssh guarded"


def _step_users_and_dirs(reporter: InstallReporter) -> str:
    if not is_linux():
        return _make_directories() or "present"
    # The layout is in skills/core-code-author/design/general/files.md: configuration under
    # /etc, everything a render produces or a service accumulates under
    # /var/lib, logs under /var/log.
    is_changed = bool(_make_directories())
    # The proxy core's account and directory are the proxy's.
    for ensure_service_user in edition.hooks("setup_service_user"):
        is_changed = ensure_service_user() or is_changed
    return "created user and directories" if is_changed else "present"


def _make_directories() -> str:
    """Make the directories setup writes into, and no account.

    Returns:
        What was done, empty when every one was there.
    """
    is_made = False
    for directory in (UTILS_CONFIG_DIR, UTILS_GENERATED_DIR, UTILS_LOG_DIR):
        if not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
            is_made = True
    if not is_linux():
        for ensure_service_user in edition.hooks("setup_service_user"):
            is_made = ensure_service_user() or is_made
    return "created directories" if is_made else ""


def _step_python_env(reporter: InstallReporter) -> str:
    if is_packaged():
        return "carried by the package"
    interpreter = venv_python()
    is_changed = False
    if not interpreter.is_file():
        reporter.note(f"creating a virtual environment in {interpreter.parent.parent}")
        run(
            [sys.executable, "-m", "venv", str(interpreter.parent.parent)],
            timeout_s=180,
        )
        is_changed = True
    probe = run(
        [str(interpreter), "-c", "import uvicorn, fastapi, asyncssh, psutil"],
        is_checked=False,
    )
    if probe.is_success and not is_changed:
        return "dependencies present"
    reporter.note("installing panel dependencies from pyproject.toml")
    run(
        [str(interpreter), "-m", "pip", "install", "--quiet", "--upgrade", "pip"],
        timeout_s=300,
    )
    run(
        [
            str(interpreter),
            "-m",
            "pip",
            "install",
            "--quiet",
            "-e",
            str(project_root().parent),
        ],
        timeout_s=900,
    )
    return "environment ready"


def _step_config_files(reporter: InstallReporter) -> str:
    created = []
    for relative_path in CONFIG_FILES:
        real_path = UTILS_CONFIG_DIR / relative_path
        if real_path.is_file():
            continue
        example_path = UTILS_EXAMPLES_DIR / relative_path.replace(
            ".json", ".example.json"
        )
        if not example_path.is_file():
            raise FileNotFoundError(f"missing example config {example_path}")
        copy_example(example_path, real_path)
        created.append(relative_path)
    if created:
        reporter.note(f"copied from examples: {', '.join(created)}")
    if ensure_hub_identity():
        reporter.note(f"generated {WEB_IDENTITY_FILE}")
        created.append(WEB_IDENTITY_FILE)
    if not created:
        return f"{len(CONFIG_FILES) + 1} files present"
    return f"created {len(created)}"


def _step_transport(reporter: InstallReporter) -> str:
    """Make what the transport needs: its account, its directories, the
    local channel's secret and ``transport.json``; the transport makes its
    own static key at its first start."""
    applier = TransportApplier(controller=process_controller())
    made = applier.prepare()
    try:
        settings = read_config(PANEL_SETTINGS_FILE)
    except (FileNotFoundError, ValueError):
        settings = {}
    applier.apply(settings)
    if not TRANSPORT_BINARY_PATH.is_file():
        reporter.note(f"{TRANSPORT_BINARY_PATH} is not there; no peer reaches the hub")
    return f"made {', '.join(made)}" if made else "present"


def _step_panel_tls(reporter: InstallReporter) -> str:
    """Make the panel's certificate authority and the certificate it signs."""
    if ensure_served():
        return "generated"
    return "present"


def _step_systemd_units(reporter: InstallReporter) -> str:
    written = SystemdUnitInstaller().install()
    for unit, note in DISTRIBUTION_UNITS_MASKED.items():
        _mask_distribution_unit(reporter, unit, note)
    return f"wrote {', '.join(written)}" if written else "unchanged"


def _mask_distribution_unit(reporter: InstallReporter, unit: str, note: str) -> bool:
    """Stop a packaged unit competing with the gateway's own.

    Args:
        reporter: Where the note goes when the unit had to be masked.
        unit: The distribution's unit name.
        note: What to say about it, in the words :data:`DISTRIBUTION_UNITS_MASKED`
            gives.

    Returns:
        True when the unit had to be masked.
    """
    state = run(["systemctl", "is-enabled", unit], is_checked=False).stdout.strip()
    if state in ("masked", "masked-runtime", ""):
        return False
    run(["systemctl", "disable", "--now", unit], is_checked=False)
    run(["systemctl", "mask", unit], is_checked=False)
    reporter.note(note)
    return True


# Units a distribution enables for a package the hub carries its own unit
# for. Both would run the same daemon on the same hardware, and the one the
# hub did not write reads a configuration nobody generated.
DISTRIBUTION_UNITS_MASKED = {
    # Installing hostapd brings a system-wide unit reading
    # /etc/hostapd/hostapd.conf, enabled by default with nothing to read. If
    # it ever did have something, it would take the radio the gateway's
    # per-interface unit wants.
    "hostapd.service": (
        "masked the packaged hostapd unit; the gateway runs its own per radio"
    ),
    # The packaged dnsmasq holds port 53 with a configuration the hub did not
    # write, which is what stops the hub's own from starting at all.
    "dnsmasq.service": (
        "masked the packaged dnsmasq unit; the gateway runs its own on the "
        "configuration it generates"
    ),
}


def _network_config() -> RouterNetworkConfig:
    return RouterNetworkConfig.from_dict(read_config("router/network.json"))


def _step_interfaces(reporter: InstallReporter) -> str:
    network = _network_config()
    if not network.interfaces:
        reporter.note(
            "no interface has a role yet; open the Network tab to assign them"
        )
        return "nothing configured"
    if not network.is_addressing_owned:
        return "this machine addresses its own interfaces"
    with router_lock():
        changes = RouterInterfaceApplier(network=network).apply_all()
    if not changes:
        return "already as configured"
    for change in changes:
        reporter.note(change)
    return f"{len(changes)} interface changes"


def _step_render_all(reporter: InstallReporter) -> str:
    if is_linux():
        render_script = UTILS_PACKAGE_ROOT / "cli" / "apply.py"
        command = [sys.executable, str(render_script), "--skip-apply"]
    else:
        command = hub_platform().hub_command("apply", "--skip-apply")
    result = run(command, timeout_s=120, is_checked=False)
    if not result.is_success:
        raise subprocess.CalledProcessError(
            result.exit_code,
            result.command,
            output=result.stdout,
            stderr=(
                "rendering failed; fix config/ and re-run:\n"
                f"{result.stdout}{result.stderr}"
            ),
        )
    return f"generated {UTILS_GENERATED_DIR}"


def _step_overlay(reporter: InstallReporter) -> str:
    """Run the overlays the configuration enables, and stand the others down.

    A box being set up may be carrying an engine from a life before this one,
    and a configuration that enables no overlay is a box nobody reaches from
    outside. Making that true is this step; what it says is the record.

    Args:
        reporter: Where the engines' own progress lines go.

    Returns:
        The overlays enabled, or that there is none.

    Raises:
        subprocess.CalledProcessError: If installing or starting one fails.
        NotImplementedError: For an engine this hub does not run yet.
    """
    network = RouterNetworkConfig.from_dict(read_config("router/network.json"))
    switcher = OverlaySwitcher()
    switcher.start(network, report=reporter.note)
    switcher.stop(network, report=reporter.note)
    return ", ".join(enabled_providers(network)) or "no overlay"


def _step_enable_services(reporter: InstallReporter) -> str:
    controller = process_controller()
    enabled = []
    names = SETUP_CORE_SERVICES if is_linux() else SYSTEM_SUPERVISED_CORE
    for name in names:
        status = controller.status(name)
        # Outside Linux a child the service does not run yet reads not
        # installed; enabling it is what puts it in services.json.
        if status.is_enabled or (is_linux() and not status.is_installed):
            continue
        controller.control(name, "enable")
        enabled.append(name)
    if not enabled:
        return "already enabled"
    return f"enabled {', '.join(enabled)}"


def _step_start_services(
    reporter: InstallReporter, *, names: tuple = SETUP_CORE_SERVICES
) -> str:
    controller = process_controller()
    started = []
    for name in names:
        status = controller.status(name)
        if not status.is_installed:
            continue
        controller.control(name, "restart")
        started.append(name)
    return f"restarted {', '.join(started)}"


# Steps the box is still a gateway without. One of these failing is said out
# loud and the run goes on: hardening SSH and installing the AI gateway are
# both worth having and neither is what makes this a gateway, and a first run
# that stops at step two over one of them leaves a machine with nothing.
SETUP_STEPS_THE_BOX_SURVIVES = (_step_fail2ban, _step_overlay, _step_cliproxyapi)

# Defined here, after the functions it names. Everything the appliance is not
# itself without: routing, the proxy core where the tree carries it, and the
# AI gateway. An overlay is
# chosen on the Overlay page or on the services screen; what a device hosts is
# the agent's.
CORE_STEPS = (
    (
        "required_packages",
        "Checking the packages the hub needs",
        _step_required_packages,
    ),
    ("fail2ban", "Guarding SSH with fail2ban", _step_fail2ban),
    ("users_and_dirs", "Creating service user and directories", _step_users_and_dirs),
    ("python_env", "Preparing the Python environment", _step_python_env),
    *(step for steps in edition.hooks("setup_steps") for step in steps),
    ("frpc", "Installing frpc", _step_frpc),
    ("config_files", "Preparing config/ from examples", _step_config_files),
    ("panel_tls", "Generating the panel's certificates", _step_panel_tls),
    ("transport", "Preparing the transport", _step_transport),
    ("systemd_units", "Installing systemd units", _step_systemd_units),
    ("interfaces", "Applying the interface roles", _step_interfaces),
    ("render_all", "Rendering and applying configuration", _step_render_all),
    ("enable_services", "Enabling services at boot", _step_enable_services),
    ("start_services", "Starting services", _step_start_services),
    ("overlay", "Setting the overlay", _step_overlay),
    ("cliproxyapi", "Installing the AI gateway", _step_cliproxyapi),
)

if __name__ == "__main__":
    sys.exit(main())
