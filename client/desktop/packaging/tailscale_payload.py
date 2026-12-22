"""Tailscale in the client packages: its two programs and its daemon.

The packages carry tailscaled and tailscale, built from Tailscale's pinned
source by the release into ``dist/go/<target>/`` beside the transport, and
register the daemon as a system service on every system: a systemd unit on
Linux, a service on Windows, a LaunchDaemon on macOS. None of them starts
it: the EasyTier daemon starts it while Tailscale is in use. This module
gives the version and licence the package carries for it, what the Linux
maintainer scripts run before the package goes, and its staging and daemon
for each system.

Not pure: copies files.
"""

import shlex
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from neutrino_client.constants import CLIENT_INSTALL_PREFIX_LINUX  # noqa: E402
from neutrino_client.tailscale.constants import (  # noqa: E402
    CLIENT_TAILSCALE_INTERFACE_NAMES,
    CLIENT_TAILSCALE_LAUNCHD_LABEL,
    CLIENT_TAILSCALE_PIPE_WINDOWS,
    CLIENT_TAILSCALE_PORT,
    CLIENT_TAILSCALE_SERVICE_LINUX,
    CLIENT_TAILSCALE_SERVICE_WINDOWS,
    CLIENT_TAILSCALE_SOCKET_PATH_DARWIN,
    CLIENT_TAILSCALE_SOCKET_PATH_LINUX,
    CLIENT_TAILSCALE_STATE_DIR_DARWIN,
    TAILSCALE_BUNDLED_PATHS,
)

# The release packaging/build/build_tailscale.py builds, the hub's own pin
# in neutrino_hub/modules/tailscale/constants.py.
TAILSCALE_VERSION = "1.104.5"
# The two programs, by the name the release builds them as.
TAILSCALE_PROGRAMS = ("tailscaled", "tailscale")

# What Tailscale adds to every package: the version the About card shows and
# the licence the package carries.
CARRIED_VERSIONS = {"tailscale": TAILSCALE_VERSION}
CARRIED_LICENSES = ("tailscale.txt",)

# Tailscale's unit on Linux, which the EasyTier daemon starts while
# Tailscale is in use.
LINUX_UNIT = CLIENT_TAILSCALE_SERVICE_LINUX

# What the Linux maintainer scripts run before the package goes: the
# client's tailscaled brought down, its node kept.
LINUX_UNITS_STOP = (
    f"{CLIENT_INSTALL_PREFIX_LINUX}/{TAILSCALE_BUNDLED_PATHS['linux']['tailscale']}"
    f" --socket={CLIENT_TAILSCALE_SOCKET_PATH_LINUX} down"
    " >/dev/null 2>&1 || true\n"
)

# How the Windows service runs: its state under the client's state folder
# in ProgramData, its own pipe, its own adapter and port.
TAILSCALE_SERVICE_ARGUMENTS = (
    '--statedir="[CommonAppDataFolder]Neutrino\\client\\state\\tailscale"'
    f" --socket={CLIENT_TAILSCALE_PIPE_WINDOWS}"
    f" --tun={CLIENT_TAILSCALE_INTERFACE_NAMES['windows']}"
    f" --port={CLIENT_TAILSCALE_PORT}"
)
WINDOWS_SERVICES = (CLIENT_TAILSCALE_SERVICE_WINDOWS,)
# The variable naming the folder of the daemon's log files and log id, else
# the vendor's own; on Windows the service's Environment value sets it.
TAILSCALE_LOGS_DIR_VARIABLE = "TS_LOGS_DIR"
TAILSCALE_SERVICE_ENVIRONMENT = (
    f"{TAILSCALE_LOGS_DIR_VARIABLE}="
    "[CommonAppDataFolder]Neutrino\\client\\state\\tailscale"
)
# The folder of its state under the client's state folder, as WiX names it.
TAILSCALE_DATA_FOLDER_ID = "TAILSCALEDATAFOLDER"
TAILSCALE_LOG_NAME = "tailscaled.log"


def stage_linux(prefix: Path, machine: str) -> None:
    """Put both programs under a Linux package's prefix.

    Args:
        prefix: The install prefix inside the package tree.
        machine: The interpreter release's name for the machine.

    Raises:
        SystemExit: When the release built them for no such target.
    """
    for name in TAILSCALE_PROGRAMS:
        stage(prefix / TAILSCALE_BUNDLED_PATHS["linux"][name], name, "linux", machine)


def stage_windows(installed: Path, machine: str) -> None:
    """Put both programs into the Windows payload's ``bin``.

    Args:
        installed: The directory the installer lays down whole.
        machine: The interpreter release's name for the machine.

    Raises:
        SystemExit: As :func:`stage_linux`.
    """
    for name in TAILSCALE_PROGRAMS:
        stage(installed / "bin" / f"{name}.exe", name, "windows", machine)


def stage_darwin(app_contents: Path, machine: str) -> None:
    """Put both programs under an app bundle's Resources.

    Args:
        app_contents: The bundle's ``Contents`` directory.
        machine: The interpreter release's name for the machine.

    Raises:
        SystemExit: As :func:`stage_linux`.
    """
    for name in TAILSCALE_PROGRAMS:
        stage(
            app_contents / TAILSCALE_BUNDLED_PATHS["darwin"][name],
            name,
            "darwin",
            machine,
        )


def stage(target: Path, name: str, os_name: str, machine: str) -> None:
    """Copy one program the release built for this package's target.

    Args:
        target: Where it belongs in the package.
        name: ``tailscaled`` or ``tailscale``.
        os_name: ``linux``, ``windows`` or ``darwin``.
        machine: The interpreter release's name for the machine.

    Raises:
        SystemExit: When ``dist/go/<target>/`` holds no such program.
    """
    import payload  # payload imports this module, so not at the top

    suffix = ".exe" if os_name == "windows" else ""
    source = (
        payload.GO_PROGRAMS_DIR / payload.go_target(os_name, machine) / (name + suffix)
    )
    if not source.is_file():
        raise SystemExit(
            f"the client for {os_name} {machine} carries {name} and there is "
            f"none at {source}; build it with packaging/build/build_tailscale.py "
            "first"
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    target.chmod(0o755)


def windows_excluded(payload_dir: Path) -> tuple:
    """The payload's files the Windows service component carries itself.

    Args:
        payload_dir: The staged payload.

    Returns:
        tailscaled, which the glob of the payload leaves out.
    """
    return (payload_dir / "bin" / "tailscaled.exe",)


def windows_state_folders(wix_build) -> tuple:
    """The folder of Tailscale's state under the client's state folder.

    Args:
        wix_build: The shared WiX module.

    Returns:
        Its ``Directory`` element.
    """
    return (wix_build.directory(TAILSCALE_DATA_FOLDER_ID, "tailscale"),)


def windows_components(wix_build, payload_dir: Path) -> tuple:
    """Tailscale's service and the folder its state is in.

    Args:
        wix_build: The shared WiX module.
        payload_dir: The staged payload: ``bin`` holds tailscaled.

    Returns:
        The two ``Component`` elements.
    """
    service = wix_build.element(
        "Component",
        {"Id": "TailscaleService", "Guid": "*", "Subdirectory": "bin"},
        (
            wix_build.element(
                "File",
                {
                    "Id": "TailscaleServiceFile",
                    "Source": str(payload_dir / "bin" / "tailscaled.exe"),
                    "KeyPath": "yes",
                },
            ),
            wix_build.element(
                "ServiceInstall",
                {
                    "Id": "TailscaleServiceInstall",
                    "Name": CLIENT_TAILSCALE_SERVICE_WINDOWS,
                    "DisplayName": "Neutrino Client Tailscale",
                    "Description": "The tailscaled the Neutrino Client joins with",
                    "Type": "ownProcess",
                    "Start": "demand",
                    "ErrorControl": "normal",
                    "Account": "LocalSystem",
                    "Arguments": TAILSCALE_SERVICE_ARGUMENTS,
                },
            ),
            wix_build.element(
                "RegistryValue",
                {
                    "Root": "HKLM",
                    "Key": "SYSTEM\\CurrentControlSet\\Services\\"
                    + CLIENT_TAILSCALE_SERVICE_WINDOWS,
                    "Name": "Environment",
                    "Type": "multiString",
                    "Value": TAILSCALE_SERVICE_ENVIRONMENT,
                },
            ),
            wix_build.element(
                "ServiceControl",
                {
                    "Id": "TailscaleServiceStop",
                    "Name": CLIENT_TAILSCALE_SERVICE_WINDOWS,
                    "Stop": "both",
                    "Remove": "uninstall",
                    "Wait": "yes",
                },
            ),
        ),
    )
    folder = wix_build.element(
        "Component",
        {
            "Id": "TailscaleDataFolder",
            "Guid": "*",
            "Directory": TAILSCALE_DATA_FOLDER_ID,
        },
        (
            wix_build.element("CreateFolder", {}),
            wix_build.element(
                "RegistryValue",
                {
                    "Root": "HKLM",
                    "Key": "Software\\Neutrino\\Client",
                    "Name": "TailscaleDataFolder",
                    "Type": "integer",
                    "Value": "1",
                    "KeyPath": "yes",
                },
            ),
        ),
    )
    return (service, folder)


def darwin_daemons(installed_contents: Path, log_dir: str) -> tuple:
    """Tailscale's LaunchDaemon, as the macOS package writes and loads it.

    Args:
        installed_contents: The installed bundle's ``Contents`` directory.
        log_dir: The client's log directory.

    Returns:
        One ``{label, program_arguments, log_path, extra, state_dir}``: the
        daemon runs tailscaled on a socket of its own, is not started at
        load, and is kept running unless it exits cleanly.
    """
    daemon = shlex.quote(
        str(installed_contents / TAILSCALE_BUNDLED_PATHS["darwin"]["tailscaled"])
    )
    state = shlex.quote(CLIENT_TAILSCALE_STATE_DIR_DARWIN)
    socket_dir = shlex.quote(str(Path(CLIENT_TAILSCALE_SOCKET_PATH_DARWIN).parent))
    command = (
        f"mkdir -p {socket_dir} {state}; "
        f"exec {daemon} --statedir={state}"
        f" --socket={CLIENT_TAILSCALE_SOCKET_PATH_DARWIN}"
        f" --tun={CLIENT_TAILSCALE_INTERFACE_NAMES['darwin']}"
        f" --port={CLIENT_TAILSCALE_PORT}"
    )
    return (
        {
            "label": CLIENT_TAILSCALE_LAUNCHD_LABEL,
            "program_arguments": ["/bin/sh", "-c", command],
            "log_path": log_dir + "/" + TAILSCALE_LOG_NAME,
            "extra": {
                "RunAtLoad": False,
                "KeepAlive": {"SuccessfulExit": False},
                "EnvironmentVariables": {
                    TAILSCALE_LOGS_DIR_VARIABLE: CLIENT_TAILSCALE_STATE_DIR_DARWIN
                },
            },
            "state_dir": CLIENT_TAILSCALE_STATE_DIR_DARWIN,
        },
    )
