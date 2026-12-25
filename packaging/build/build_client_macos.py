"""Build the client's macOS installer.

    python3 packaging/build/build_client_macos.py --output-dir dist/

Runs on: macOS on Apple silicon or on Intel, the machine the package is
for, with Python 3.13 and the Xcode command line tools. The client has one
edition and takes no ``--edition``; ``--release-sites`` stamps every
release site, as a tag's build does.

The installer carries the client compiled into an app bundle: Nuitka turns
the package, the interpreter it runs on and the window's Python side into
``Neutrino Client.app`` with ``nclient`` as its binary and the libraries
beside it. The interpreter compiled in is the one running this script, so
the build machine's Python is pinned to a minor here and checked; the
compile is native, so an Apple silicon package comes off an Apple silicon
Mac.

The client is a person's application, not a service and not a login item:
it runs when the person opens it. An upgrade over a client running for the
person at the screen asks it to quit before the files are replaced and
opens the new one for that person afterwards; an install with no client
running, or with nobody at the screen, opens nothing. The installer puts the bundle under
``/Applications`` and links ``nclient`` into ``/usr/local/bin``. The overlay
daemons it carries are LaunchDaemons, all kept running: NetBird's own
daemon, and the client daemon,
``nclient client-daemon``, which runs EasyTier's core only while a network
or a console is configured. An upgrade over a 0.7.5 client unloads that
client's daemon, removes its LaunchDaemon and its socket, and moves its log
to the client daemon's.

The bundle is read back with ``otool`` and refused when a file of it loads
a library from outside the system, then signed ad hoc. Apple silicon
refuses native code with no signature at all, and an ad hoc one is what a
build with no developer identity can give; Gatekeeper still asks the person
once on first open.

Needs the Xcode command line tools for ``codesign``, ``otool``, ``pkgbuild``
and ``productbuild``, and ``hdiutil``, which every Mac has.

Not pure: makes a virtual environment, downloads wheels and a compiler,
compiles, signs, writes a package tree, runs pkgbuild and productbuild.
"""

import argparse
import platform
import plistlib
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "client" / "desktop" / "packaging")
)
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "client" / "desktop"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "packaging"))
import bundled  # noqa: E402
from shared import edition_build  # noqa: E402
from shared import icons  # noqa: E402
from shared import release_sites  # noqa: E402
from shared import nuitka_build  # noqa: E402
import netbird_payload  # noqa: E402
import tailscale_payload  # noqa: E402
import payload  # noqa: E402
from constants import (  # noqa: E402
    PACKAGING_EARLIER_LAUNCHD_LABEL,
    PACKAGING_EARLIER_LOG_DARWIN,
    PACKAGING_EARLIER_NETBIRD_SOCKET_DARWIN,
    PACKAGING_EARLIER_SOCKET_DARWIN,
)
from shared import pkg_build  # noqa: E402

# The labels, the directories and the portal are the client's own, named here
# so the installer and the runtime cannot drift.
from neutrino_client.constants import (  # noqa: E402
    CLIENT_DAEMON_VERB,
    CLIENT_DAEMON_LAUNCHD_LABEL,
    CLIENT_DAEMON_LOG_NAME,
    CLIENT_EASYTIER_STATE_DIR_DARWIN,
    CLIENT_LAUNCHD_DAEMONS_DIR,
    CLIENT_LOG_DIR_DARWIN,
    CLIENT_STATE_DIR_DARWIN,
)

CLIENT_ROOT = payload.CLIENT_ROOT
REPO_ROOT = payload.REPO_ROOT
PACKAGE_NAME = payload.PACKAGE_NAME

# The interpreter the client is compiled against is the one running this
# script, so it is what the bundle carries. One minor, checked, so a build
# machine with another does not quietly ship a different Python.
BUILD_PYTHON_VERSION = (3, 13)

# What the compiled client is called inside the bundle, and what the bundle
# itself is called under /Applications.
CLIENT_BINARY_NAME = "nclient"
APP_NAME = "Neutrino Client"
LOCAL_NETWORK_RESOURCE = (
    "NSLocalNetworkUsageDescription:Neutrino Client connects to hubs and"
    " shares on your local network."
)
APP_BUNDLE_NAME = f"{APP_NAME}.app"

# The identity the installer records the package under, and the app bundle's
# own identifier.
PACKAGE_IDENTIFIER = "com.neutrino.client"
# The scheme of the join links the app opens.
LINK_SCHEME = "neutrino"

# Where the installer puts the bundle, and the link a terminal reaches the
# command through.
INSTALL_APPLICATIONS_DIR = Path("/Applications")
INSTALL_LINK_PATH = Path("/usr/local/bin") / CLIENT_BINARY_NAME

# Where each daemon's output goes.
LOG_DIR = CLIENT_LOG_DIR_DARWIN
DAEMON_LOG_PATH = LOG_DIR + "/" + CLIENT_DAEMON_LOG_NAME

# NetBird's and Tailscale's LaunchDaemons, written before EasyTier's, each ``{label,
# program_arguments, log_path, extra, state_dir}``.
ENGINE_DAEMONS = netbird_payload.darwin_daemons(
    INSTALL_APPLICATIONS_DIR / APP_BUNDLE_NAME / "Contents", LOG_DIR
) + tailscale_payload.darwin_daemons(
    INSTALL_APPLICATIONS_DIR / APP_BUNDLE_NAME / "Contents", LOG_DIR
)
DAEMON_LABELS = " ".join(
    [daemon["label"] for daemon in ENGINE_DAEMONS] + [CLIENT_DAEMON_LAUNCHD_LABEL]
)
DAEMON_STATE_DIRS = " ".join(
    f'"{directory}"'
    for directory in [CLIENT_STATE_DIR_DARWIN]
    + [daemon["state_dir"] for daemon in ENGINE_DAEMONS]
    + [CLIENT_EASYTIER_STATE_DIR_DARWIN]
)

# The app as an install puts it, its program, and the file the preinstall
# leaves for the postinstall naming the person whose client it asked to
# quit. A person is someone at the screen, as the system configuration's
# console user names, with a uid of an ordinary account; nobody is there at
# the login window or for an install over ssh with nobody signed in.
APP_PATH = INSTALL_APPLICATIONS_DIR / APP_BUNDLE_NAME
APP_PROGRAM = APP_PATH / "Contents" / "MacOS" / CLIENT_BINARY_NAME
REOPEN_MARKER = Path(CLIENT_STATE_DIR_DARWIN) / ".reopen_for"
CONSOLE_UID_FLOOR = 501
# How many half seconds the preinstall waits for the asked client to end
# before it ends it.
QUIT_WAIT_TURNS = 30

# The LaunchDaemon a 0.7.5 client registered for its daemon.
EARLIER_DAEMON_PLIST = (
    f"{CLIENT_LAUNCHD_DAEMONS_DIR}/{PACKAGING_EARLIER_LAUNCHD_LABEL}.plist"
)

# What the install runs around the files: the running client of the person
# at the screen asked to quit, every daemon unloaded and a 0.7.5 client's
# daemon unloaded and removed with its socket and its NetBird's, its log
# moved to the client daemon's, before; their directories made, root's
# alone, every daemon loaded after, the install failing when one does not
# start, and the client opened again for the person it was running for.
PREINSTALL = f"""#!/bin/sh
{pkg_build.CONSOLE_USER_FUNCTION}
rm -f "{REOPEN_MARKER}"
user=$(console_user)
uid=$(id -u "$user" 2>/dev/null || echo 0)
if [ -n "$user" ] && [ "$uid" -ge {CONSOLE_UID_FLOOR} ] && [ -x "{APP_PROGRAM}" ]; then
    if sudo -H -u "$user" "{APP_PROGRAM}" quit >/dev/null 2>&1; then
        mkdir -p "{CLIENT_STATE_DIR_DARWIN}"
        echo "$user" > "{REOPEN_MARKER}"
        turns=0
        while pgrep -U "$uid" -f "{APP_PROGRAM}" >/dev/null 2>&1; do
            turns=$((turns + 1))
            if [ "$turns" -ge {QUIT_WAIT_TURNS} ]; then
                pkill -TERM -U "$uid" -f "{APP_PROGRAM}"
                break
            fi
            sleep 0.5
        done
    fi
fi
for label in {DAEMON_LABELS} {PACKAGING_EARLIER_LAUNCHD_LABEL}; do
    launchctl bootout "system/$label" >/dev/null 2>&1 || true
done
rm -f "{EARLIER_DAEMON_PLIST}" "{PACKAGING_EARLIER_SOCKET_DARWIN}"
rm -f "{PACKAGING_EARLIER_NETBIRD_SOCKET_DARWIN}"
if [ -f "{PACKAGING_EARLIER_LOG_DARWIN}" ]; then
    mv -f "{PACKAGING_EARLIER_LOG_DARWIN}" "{DAEMON_LOG_PATH}"
fi
exit 0
"""
POSTINSTALL = f"""#!/bin/sh
{pkg_build.LAUNCHD_START_FUNCTION}
{pkg_build.CONSOLE_USER_FUNCTION}
mkdir -p "{LOG_DIR}"
for directory in {DAEMON_STATE_DIRS}; do
    mkdir -p "$directory"
    chown root:wheel "$directory"
    chmod 700 "$directory"
done
failed=""
for label in {DAEMON_LABELS}; do
    start_daemon "$label" "{CLIENT_LAUNCHD_DAEMONS_DIR}/$label.plist" ||
        failed="$failed $label"
done
if [ -f "{REOPEN_MARKER}" ]; then
    user=$(cat "{REOPEN_MARKER}")
    rm -f "{REOPEN_MARKER}"
    if [ "$user" = "$(console_user)" ]; then
        uid=$(id -u "$user")
        launchctl asuser "$uid" sudo -H -u "$user" open -a "{APP_PATH}" \\
            >/dev/null 2>&1 ||
            echo "  Open Neutrino Client again to use the new version." >&2
    fi
fi
if [ -n "$failed" ]; then
    echo "  These services did not start:$failed" >&2
    exit 1
fi
exit 0
"""

# What each name for the machine maps to: the wheel's own, and the platform
# the package is named for, Apple silicon and Intel.
MACOS_MACHINES = {"aarch64": "arm64", "x86_64": "amd64"}

# The window's Python side, pinned to the file and compiled in: pyobjc's
# core, the Cocoa wrappers the window and the menu bar item run on, and the
# WebKit wrappers the page loads through. One version across the three.
PYOBJC_VERSION = "12.2.2"
MACOS_WHEELS = (
    (
        "pyobjc-core",
        PYOBJC_VERSION,
        "https://files.pythonhosted.org/packages/1b/ed/"
        "a8bf040caf3704023d74086b7fb96cf4ed2e844e24bd94e5248ba214b700/"
        "pyobjc_core-12.2.2-cp313-cp313-macosx_10_13_universal2.whl",
        "950bd2d9c74634398c4e3d24ef2f213d4e23d705083697464fa67afedc53c1ad",  # scan: allow
    ),
    (
        "pyobjc-framework-Cocoa",
        PYOBJC_VERSION,
        "https://files.pythonhosted.org/packages/db/e1/"
        "5d9b04ebb60042b9cb49adc2d33115e2f2c2e4ff7d548017bfaff8b7f536/"
        "pyobjc_framework_cocoa-12.2.2-cp313-cp313-macosx_10_13_universal2.whl",
        "600b1723184ca094931330e79355274949965460e23de38628d601b5a967baf9",  # scan: allow
    ),
    (
        "pyobjc-framework-WebKit",
        PYOBJC_VERSION,
        "https://files.pythonhosted.org/packages/69/84/"
        "036541aaf4795c0022b6b1dda9a4e099e14b137012065a799a0b174947e5/"
        "pyobjc_framework_webkit-12.2.2-cp313-cp313-macosx_10_13_universal2.whl",
        "206f88451e1c3e152c72c16c2af2664646cd752a3007c9cda8029a9e3f0ec9a4",  # scan: allow
    ),
)

# The packages those wheels install, named to the compiler: the shell
# imports them at the moment a window opens, which no import scan sees.
PYOBJC_PACKAGES = (
    "objc",
    "PyObjCTools",
    "CoreFoundation",
    "Foundation",
    "AppKit",
    "WebKit",
)


def main() -> int:
    """Build the installer.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", default="dist", help="where to write the .pkg")
    parser.add_argument(
        "--architecture", default="arm64", help="the architecture to build for"
    )
    parser.add_argument(
        "--stage-only",
        action="store_true",
        help="write and check the package root, then stop before pkgbuild",
    )
    release_sites.add_release_sites_argument(parser)
    arguments = parser.parse_args()
    release_sites.name_release_sites(arguments.has_release_sites)
    _check_tools(arguments.stage_only)

    version = payload.version()
    machine = macos_machine(arguments.architecture)
    output_dir = Path(arguments.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / edition_build.asset_name(
        "macos_pkg", name=PACKAGE_NAME, version=version, architecture=machine
    )

    with tempfile.TemporaryDirectory() as workdir:
        root = Path(workdir)
        staged = _lay_out(root, version, machine)
        if arguments.stage_only:
            print(f"staged {staged['root']}")
            return 0
        pkg_build.build(
            staged["root"],
            target,
            identifier=PACKAGE_IDENTIFIER,
            version=version,
            scripts_dir=staged["scripts"],
            title="Neutrino Client",
        )

    if not target.is_file():
        raise SystemExit(f"productbuild wrote no {target.name}")
    print(f"wrote {target} ({target.stat().st_size // 1024 // 1024} MiB)")
    return 0


def macos_machine(architecture: str) -> str:
    """The platform name the package carries for a machine.

    Args:
        architecture: The architecture, named however the command line
            names it.

    Returns:
        ``arm64`` or ``amd64``.

    Raises:
        SystemExit: When it is not a machine the client is published for
            on macOS.
    """
    name = payload.machine_name(architecture)
    if name not in MACOS_MACHINES:
        raise SystemExit(
            f"the macOS client is published for {', '.join(sorted(MACOS_MACHINES))}, "
            f"not {architecture}"
        )
    return MACOS_MACHINES[name]


def _lay_out(root: Path, version: str, machine: str) -> dict:
    """Write everything the installer carries.

    Args:
        root: The working directory to build under.
        version: The version being packaged.
        machine: ``arm64`` or ``amd64``.

    Returns:
        ``{"root", "app", "scripts"}``: the package root standing in for the
        filesystem, the signed bundle under it, and the install scripts.

    Raises:
        SystemExit: When this is not a Mac of the pinned Python and
            machine, when the compile writes no bundle, or when a carried
            file is not what was pinned.
    """
    _check_build_machine(machine)

    # The package with its version stamped and its page beside it, which is
    # what the compiler is pointed at; the checkout itself is never what
    # ships.
    tree = root / "tree"
    package = payload.stage_client_tree(tree, version)

    python = _make_build_environment(root / "venv")
    compiled = _compile(python, tree, root / "build", version)

    package_root = root / "root"
    app = package_root / str(INSTALL_APPLICATIONS_DIR).lstrip("/") / APP_BUNDLE_NAME
    app.parent.mkdir(parents=True)
    shutil.move(str(compiled), str(app))
    contents = app / "Contents"
    # Compiled modules keep a __file__ under Contents/MacOS, so the
    # package's own data goes beside where that points.
    shutil.copytree(package / "data", contents / "MacOS" / package.name / "data")
    claim_links(contents / "Info.plist")

    bundled.stage_darwin_binaries(contents, machine)
    _stage_licenses(contents / "Resources" / "licenses")
    pkg_build.require_system_links(app)
    pkg_build.sign_ad_hoc(app)

    link = package_root / str(INSTALL_LINK_PATH).lstrip("/")
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(
        INSTALL_APPLICATIONS_DIR
        / APP_BUNDLE_NAME
        / "Contents/MacOS"
        / CLIENT_BINARY_NAME
    )
    write_daemons(package_root)
    scripts = pkg_build.write_scripts(
        root / "scripts", preinstall=PREINSTALL, postinstall=POSTINSTALL
    )
    return {"root": package_root, "app": app, "scripts": scripts}


def client_daemon_arguments() -> list:
    """The client daemon, as its LaunchDaemon runs it.

    Returns:
        The installed client and the daemon's verb.
    """
    return [
        str(
            INSTALL_APPLICATIONS_DIR
            / APP_BUNDLE_NAME
            / "Contents/MacOS"
            / CLIENT_BINARY_NAME
        ),
        CLIENT_DAEMON_VERB,
    ]


def write_daemons(package_root: Path) -> None:
    """Write every daemon's LaunchDaemon into the package root.

    Args:
        package_root: The directory standing in for the filesystem root.
    """
    for daemon in ENGINE_DAEMONS:
        pkg_build.write_launchd_plist(
            package_root,
            label=daemon["label"],
            program_arguments=daemon["program_arguments"],
            log_path=daemon["log_path"],
            extra=daemon["extra"],
        )
    pkg_build.write_launchd_plist(
        package_root,
        label=CLIENT_DAEMON_LAUNCHD_LABEL,
        program_arguments=client_daemon_arguments(),
        log_path=DAEMON_LOG_PATH,
    )


def _check_build_machine(machine: str) -> None:
    """Refuse a build off a Mac, one that would carry another interpreter
    than the pinned one, or one for a machine this is not.

    Args:
        machine: ``arm64`` or ``amd64``, as asked for.

    Raises:
        SystemExit: On any mismatch.
    """
    if sys.platform != "darwin":
        raise SystemExit(
            f"the macOS installer is built on a Mac; this is {sys.platform}"
        )
    if sys.version_info[:2] != BUILD_PYTHON_VERSION:
        wanted = ".".join(str(part) for part in BUILD_PYTHON_VERSION)
        raise SystemExit(
            f"the client is compiled against Python {wanted}; "
            f"this is {sys.version.split()[0]}"
        )
    here = MACOS_MACHINES.get(
        payload.MACHINE_NAMES.get(platform.machine().lower(), ""), ""
    )
    if here != machine:
        raise SystemExit(
            f"an installer for {machine} is compiled on an {machine} Mac; "
            f"this one is {platform.machine()}"
        )


def _make_build_environment(venv: Path) -> Path:
    """A virtual environment holding the compiler and the window's Python
    side at their pinned versions.

    Args:
        venv: Where to make it.

    Returns:
        The environment's interpreter.

    Raises:
        SystemExit: When a wheel is not what was pinned, or pip refuses.
    """
    payload.run([sys.executable, "-m", "venv", str(venv)])
    python = venv / "bin" / "python3"
    payload.run(nuitka_build.pip_install_command(python))
    # Into the environment's own site-packages; pinned files by path rather
    # than names pip resolves.
    major, minor = BUILD_PYTHON_VERSION
    payload.stage_wheels(
        python,
        venv / "lib" / f"python{major}.{minor}" / "site-packages",
        MACOS_WHEELS,
    )
    return python


def _compile(python: Path, tree: Path, build: Path, version: str) -> Path:
    """Run Nuitka over the staged package into an app bundle.

    Args:
        python: The build environment's interpreter.
        tree: The directory the staged ``neutrino_client`` package is in.
        build: Where the compiler works.
        version: The version stamped into the bundle's own properties.

    Returns:
        The bundle: the binary under ``Contents/MacOS`` and everything
        beside it.

    Raises:
        SystemExit: When the compiler refuses or writes no bundle.
    """
    return nuitka_build.compile_app_bundle(
        python,
        tree / "neutrino_client" / "cli" / "entry.py",
        build,
        CLIENT_BINARY_NAME,
        source_root=tree,
        app_name=APP_NAME,
        icon=icons.write_icns(build.parent / "bundle.icns"),
        version=version,
        options=(
            nuitka_build.NUITKA_ARGV_PASSTHROUGH,
            "--include-package=neutrino_client",
            *(f"--include-package={name}" for name in PYOBJC_PACKAGES),
            # macOS 15 asks the person before an app reaches the local
            # network; this is the sentence its prompt carries.
            f"--macos-app-protected-resource={LOCAL_NETWORK_RESOURCE}",
            # Nuitka writes this name as the bundle's CFBundleIdentifier.
            f"--macos-signed-app-name={PACKAGE_IDENTIFIER}",
        ),
    )


def claim_links(info_path: Path) -> None:
    """Have the bundle open ``neutrino://`` links, by its ``CFBundleURLTypes``.

    Args:
        info_path: The bundle's ``Info.plist``.
    """
    information = plistlib.loads(info_path.read_bytes())
    information["CFBundleURLTypes"] = [
        {"CFBundleURLName": PACKAGE_IDENTIFIER, "CFBundleURLSchemes": [LINK_SCHEME]}
    ]
    info_path.write_bytes(plistlib.dumps(information))


def _stage_licenses(destination: Path) -> None:
    """Copy the licences of what the bundle carries into it.

    Args:
        destination: The directory the licences belong in.

    Raises:
        SystemExit: When a licence the package owes is not in the checkout.
    """
    destination.mkdir(parents=True, exist_ok=True)
    for name in payload.CARRIED_LICENSES:
        source = REPO_ROOT / "licenses" / name
        if not source.is_file():
            raise SystemExit(
                f"the package carries {name} and there is none at {source}"
            )
        shutil.copyfile(source, destination / name)


def _check_tools(is_stage_only: bool) -> None:
    """Refuse to start on a machine that cannot finish the build.

    Args:
        is_stage_only: Whether the build stops before pkgbuild.

    Raises:
        SystemExit: When this is not a Mac, or a tool is missing.
    """
    if sys.platform != "darwin":
        raise SystemExit(f"{Path(__file__).name} runs on macOS; this is {sys.platform}")
    tools = ("codesign", "hdiutil") + (
        () if is_stage_only else ("pkgbuild", "productbuild")
    )
    for tool in tools:
        if shutil.which(tool) is None:
            raise SystemExit(
                f"{tool} is needed and is not on the path: xcode-select --install"
            )


if __name__ == "__main__":
    raise SystemExit(main())
