"""Build the hub's .deb.

    python3 hub/packaging/build_deb.py --output-dir dist/

The package carries its own interpreter under /opt/neutrino/hub and touches
nothing the system installed: the hub needs thirty packages including FastAPI
and asyncssh, and pinning a system Python to them is what
`EXTERNALLY-MANAGED` exists to prevent.

Build it in a container, one per architecture. What binds the package to its
build is the machine: the carried interpreter's build and the compiled wheels
beside it (cryptography, uvloop) are for one architecture, and the highest
glibc those files name is the floor the staged tree is read back against.
Building in Debian 12 puts that floor at 2.34, which reaches Debian 12 and
Ubuntu 22.04:

    podman run --rm --network=host -v "$PWD:/src:ro" -v "$PWD/dist:/out" \
        debian:12 sh -c 'apt-get -qq update && apt-get -qq install -y \
        python3 python3-venv python3-pip dpkg-dev && cp -r /src /build && \
        cd /build && python3 hub/packaging/build_deb.py --output-dir /out'

Not pure: creates a virtual environment, installs into it, runs dpkg-deb.
"""

import argparse
import subprocess
import tempfile
from pathlib import Path

from venv_tree import (
    INSTALL_PREFIX,
    PACKAGE_NAME,
    PRUNE_UNTRACKED,
    dependency_choices,
    recommendations,
    PYTHON_DIR,
    asset_name,
    build_environment,
    panel_unit,
    stop_hub_lines,
    lease_client_lines,
    require_built_frontend,
    run,
    version,
    write,
    WRAPPER,
    FIRST_INSTALL,
    HUB_IS_SET_UP,
    HUB_WAIT_FOR_PANEL,
    HUB_RESTART_REPLACED,
    stage_desktop_entry,
)
from shared import deb_build  # noqa: E402

CONTROL = """Package: {name}
Version: {version}
Section: admin
Priority: optional
Architecture: {architecture}
Depends: {depends}
Recommends: {recommends}
Maintainer: {maintainer}
Installed-Size: {size}
Description: Neutrino Hub, a personal developer infrastructure hub
 Transparent proxy routing, LAN device management, an AI gateway and a web
 control panel, on one box. Carries its own Python environment.
"""

POSTINST = """#!/bin/sh
set -e

{prune}
{is_set_up}
{wait_for_panel}
{restart_replaced}
if [ "$1" = configure ]; then
    listing=/var/lib/dpkg/info/{package}.list
    if [ -r "$listing" ]; then
        prune_untracked {prefix} <"$listing"
    fi
fi

install -d -m 755 /etc/neutrino
install -d -m 700 /etc/neutrino/hub
# Open to the transport's account, whichever package made them first.
install -d -m 755 /var/lib/neutrino /var/log/neutrino
install -d -m 755 /var/lib/neutrino/hub
install -d -m 755 /var/lib/neutrino/hub/generated
install -d -m 755 -o root -g root /var/log/neutrino/hub

systemctl daemon-reload || true

# The system's dhcpcd unit, when the hub's dhcpcd dependency installed it. A
# running client keeps running until the next boot.
if [ "$1" = configure ]; then
{lease_client}fi

# An upgrade can change the unit files and the software they start, and
# `nhub apply` is what writes them onto a box somebody already set up. An
# upgrade over a box nobody set up goes on as a first install does.
if [ "$1" = configure ] && [ -n "$2" ] && hub_is_set_up; then
    nhub apply >/dev/null 2>&1 ||
        echo "  Run 'sudo nhub apply' to pick up this version."
    # The router unit is resident, so restarting it is what moves the box
    # onto this version. It stops without tearing the firewall down.
    if systemctl is-enabled --quiet neutrino_hub_router.service 2>/dev/null; then
        systemctl restart neutrino_hub_router.service >/dev/null 2>&1 || true
    fi
    # And the panel, because it is the process running the code this package
    # just replaced. `nhub apply` re-renders what the modules produce and
    # restarts what consumes it, but the panel serves itself: without this it
    # goes on running the old Python behind the new frontend, which is a strip
    # asking for fields the old API does not send. Only when it is already up.
    systemctl try-restart neutrino_hub_web.service >/dev/null 2>&1 || true
    # The transport unit still runs the program this package replaced. It
    # restarts last and only while it runs, once the new panel serves its
    # page, so the peers that dial again reach the new panel.
    wait_for_panel >/dev/null 2>&1 || true
    systemctl try-restart neutrino_hub_transport.service >/dev/null 2>&1 || true
    # NetBird, EasyTier, frpc and cloudflared restart last, each only while
    # its unit runs a program this package replaced.
    restart_replaced >/dev/null 2>&1 || true
    exit 0
fi

{first_install}"""

PRERM = """#!/bin/sh
set -e

if [ "$1" = remove ] || [ "$1" = deconfigure ]; then
@STOP_HUB@fi
"""

POSTRM = """#!/bin/sh
set -e

# Named rather than excluding "upgrade": postrm runs on an upgrade as well,
# after the new files are already unpacked. What is left once dpkg removes the
# package's own files is the bytecode the interpreter wrote while it ran, and
# the units `nhub setup` wrote into /etc/systemd/system at runtime: dpkg never
# owned those, and they name an interpreter that has just gone.
if [ "$1" = remove ] || [ "$1" = purge ]; then
    rm -rf /opt/neutrino/hub
    rmdir /opt/neutrino 2>/dev/null || true
    rm -f /etc/systemd/system/neutrino_hub_*.service
    rm -f /etc/systemd/system/*.wants/neutrino_hub_*.service
    rm -rf /etc/systemd/system/neutrino_hub_*.service.d
fi

systemctl daemon-reload >/dev/null 2>&1 || true

if [ "$1" = purge ]; then
    rm -rf /etc/neutrino/hub /var/lib/neutrino/hub /var/log/neutrino/hub
    rm -rf /run/neutrino/hub
    rmdir /etc/neutrino /var/lib/neutrino 2>/dev/null || true
    rmdir /var/log/neutrino /run/neutrino 2>/dev/null || true
fi
"""


def prerm_script() -> str:
    """The prerm, with the code's own units in its stop list.

    Returns:
        The script's text.
    """
    return PRERM.replace("@STOP_HUB@", stop_hub_lines())


def main() -> int:
    """Build the package.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", default="dist", help="where to write the .deb")
    parser.add_argument(
        "--architecture",
        default=_host_architecture(),
        help="the Architecture field; must match the machine building it",
    )
    parser.add_argument(
        "--maintainer",
        default="iffiX <muhanli2022@u.northwestern.edu>",  # scan: allow
        help="the Maintainer field",
    )
    arguments = parser.parse_args()

    require_built_frontend()
    package_version = version()
    output_dir = Path(arguments.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as workdir:
        tree = (
            Path(workdir) / f"{PACKAGE_NAME}_{package_version}_{arguments.architecture}"
        )
        build_environment(
            tree,
            package_version,
            arguments.architecture,
            kind="deb",
            asset=asset_name("deb", "{version}", arguments.architecture),
        )
        _lay_out(tree, package_version, arguments.architecture, arguments.maintainer)
        target = output_dir / asset_name("deb", package_version, arguments.architecture)
        _build(tree, target)

    print(f"wrote {target} ({target.stat().st_size // 1024 // 1024} MiB)")
    return 0


def _lay_out(
    tree: Path, package_version: str, architecture: str, maintainer: str
) -> None:
    """Write everything outside the environment.

    Args:
        tree: The staging directory.
        package_version: The version being packaged.
        architecture: The Architecture field's value.
        maintainer: The Maintainer field's value.
    """
    write(
        tree / "usr/bin/nhub",
        WRAPPER.format(python=PYTHON_DIR),
        is_executable=True,
    )

    # Unit files are rendered at setup time by `nhub setup`, which knows
    # the paths; what ships here is the panel's own unit, already absolute.
    write(tree / "lib/systemd/system/neutrino_hub_web.service", panel_unit())
    stage_desktop_entry(tree)

    size = deb_build.installed_size_kib(tree)
    control = CONTROL.format(
        name=PACKAGE_NAME,
        version=package_version,
        architecture=architecture,
        maintainer=maintainer,
        size=size,
        # `a | b` is the control file's own way of saying either name
        # satisfies this, which is how one package installs on the
        # releases that carry the older spelling of a daemon.
        depends=", ".join(
            " | ".join(choice) for choice in dependency_choices("debian")
        ),
        recommends=", ".join(recommendations("debian")),
    )
    write(tree / "DEBIAN/control", control)
    write(
        tree / "DEBIAN/postinst",
        POSTINST.format(
            prune=PRUNE_UNTRACKED,
            package=PACKAGE_NAME,
            prefix=INSTALL_PREFIX,
            first_install=FIRST_INSTALL,
            is_set_up=HUB_IS_SET_UP,
            wait_for_panel=HUB_WAIT_FOR_PANEL,
            restart_replaced=HUB_RESTART_REPLACED,
            lease_client=lease_client_lines(),
        ),
        is_executable=True,
    )
    write(tree / "DEBIAN/prerm", prerm_script(), is_executable=True)
    write(tree / "DEBIAN/postrm", POSTRM, is_executable=True)


def _build(tree: Path, target: Path) -> None:
    """Run dpkg-deb over a laid-out tree.

    Args:
        tree: The package tree.
        target: Where to write the .deb.
    """
    run(
        [
            "dpkg-deb",
            "--root-owner-group",
            *deb_build.DEB_COMPRESSION,
            "--build",
            str(tree),
            str(target),
        ]
    )


def _host_architecture() -> str:
    """The Debian architecture name for the machine running this."""
    result = subprocess.run(
        ["dpkg", "--print-architecture"], capture_output=True, text=True
    )
    return result.stdout.strip() or "amd64"


if __name__ == "__main__":
    raise SystemExit(main())
