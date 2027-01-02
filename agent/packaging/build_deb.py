"""Build the agent's .deb.

    python3 agent/packaging/build_deb.py --output-dir dist/ --architecture amd64

The package carries its own interpreter under /opt/neutrino/agent, so it
names no Python at all. That fixes it to one architecture: build it in a
container of the machine it is for, the way the hub's package is built.

Not pure: writes a package tree and runs dpkg-deb.
"""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import payload  # noqa: E402
from shared import deb_build  # noqa: E402
from shared import edition_build  # noqa: E402

AGENT_ROOT = payload.AGENT_ROOT
PACKAGE_NAME = payload.PACKAGE_NAME

# The agent is a headless service; the interpreter it runs from is its own.
# ``acl`` holds the setfacl the SSH server's run folder takes its account's
# entry from. The rest is what the RustDesk host the package carries loads:
# upstream's own list, with the alternatives Debian's t64 transition split
# names over.
RUNTIME_DEPENDENCIES = (
    "systemd",
    "acl",
    "libgtk-3-0t64 | libgtk-3-0",
    "libxcb-randr0",
    "libxdo3 | libxdo4",
    "libxfixes3",
    "libxcb-shape0",
    "libxcb-xfixes0",
    "libasound2t64 | libasound2",
    "libsystemd0",
    "curl",
    "libva2",
    "libva-drm2",
    "libva-x11-2",
    "libgstreamer-plugins-base1.0-0",
    "gstreamer1.0-pipewire",
)

CONTROL = """Package: {name}
Version: {version}
Section: admin
Priority: optional
Architecture: {architecture}
Installed-Size: {size}
Depends: {depends}
Maintainer: {maintainer}
Description: Neutrino device agent
 Keeps a managed machine's modules in the state its Neutrino Hub asks for:
 installs and removes software from the hub's catalog, and reports metrics.
 .
 Carries its own interpreter, so it installs on a machine with no Python and
 touches none the machine already has.
"""

POSTINST = """#!/bin/sh
set -e

{prune}
if [ "$1" = configure ]; then
    listing=/var/lib/dpkg/info/{package}.list
    if [ -r "$listing" ]; then
        prune_untracked {prefix} <"$listing"
    fi
fi

systemctl daemon-reload || true

# The agent runs from install: unbound it idles waiting for a link, and its
# control channel answers nagent. A service that only starts after a
# connect is a heartbeat counter that never accumulates. An upgrade must
# RESTART it — enable --now on a running unit is a no-op, and the whole
# self-update path ends here: without the restart the new code lies on
# disk while the old process goes on beating.
if [ "$1" = configure ] && [ -n "$2" ]; then
    systemctl try-restart neutrino_agent.service >/dev/null 2>&1 || true
fi
systemctl enable --now neutrino_agent.service >/dev/null 2>&1 || true

if ! {bound_test}; then
    echo ""
    echo "  Neutrino agent installed. Join a hub with:"
    echo ""
    echo "      sudo nagent join <enrollment link>"
    echo ""
fi
"""

PRERM = """#!/bin/sh
set -e

if [ "$1" = remove ] || [ "$1" = deconfigure ]; then
    if [ "$1" = remove ]; then
        # Removal is this machine leaving: the hub is told, so its panel
        # stops showing the device as managed. Best-effort — an unreachable
        # hub does not block the removal.
        nagent leave --yes 2>&1 || true
    fi
    systemctl stop neutrino_agent.service >/dev/null 2>&1 || true
    systemctl disable neutrino_agent.service >/dev/null 2>&1 || true
    if [ "$1" = remove ]; then
        # What the modules added in order to run goes with the agent: their
        # units. Shares, accounts and the modules' data stay. An upgrade
        # runs this script with "upgrade" and keeps them.
        nagent service uninstall --yes 2>&1 || true
    fi
fi
"""

# Before an upgrade's files land: the RustDesk unit an earlier package of the
# agent installed, enabled and started is stopped and disabled, and this
# package carries none. dpkg names the package that owns the unit file; a
# unit another package owns, or one written by hand, is left as it is. The
# agent registers its copy again when the hub's switch says so.
PREINST = """#!/bin/sh
set -e

if [ "$1" = upgrade ]; then
    if dpkg-query -S /lib/systemd/system/{rustdesk_unit} 2>/dev/null \\
        | grep -q '^{package}:'; then
        systemctl disable --now {rustdesk_unit} >/dev/null 2>&1 || true
    fi
fi
"""

POSTRM = """#!/bin/sh
set -e

systemctl daemon-reload >/dev/null 2>&1 || true

# What dpkg leaves once its own files are gone: the bytecode the interpreter
# wrote beside them, and the vendored tree's own directories.
if [ "$1" = remove ] || [ "$1" = purge ]; then
    rm -rf {prefix}
    rm -rf {vendor}
    rmdir /opt/neutrino /usr/lib/neutrino 2>/dev/null || true
fi

if [ "$1" = purge ]; then
    rm -rf /etc/neutrino/agent /var/lib/neutrino/agent
    rmdir /etc/neutrino /var/lib/neutrino 2>/dev/null || true
fi
"""

WRAPPER = """#!/bin/sh
# The agent runs from the interpreter the package carries, never the system
# one.
exec {python}/bin/python3 -m neutrino_agent.cli.entry "$@"
"""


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
        help="the architecture to build for",
    )
    parser.add_argument(
        "--maintainer",
        default="iffiX <muhanli2022@u.northwestern.edu>",  # scan: allow
        help="the Maintainer field",
    )
    arguments = parser.parse_args()

    version = payload.version()
    architecture = payload.DEBIAN_ARCHITECTURES[
        payload.machine_name(arguments.architecture)
    ]
    output_dir = Path(arguments.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as workdir:
        tree = Path(workdir) / f"{PACKAGE_NAME}_{version}_{architecture}"
        _lay_out(tree, version, architecture, arguments.maintainer)
        target = output_dir / edition_build.asset_name(
            "deb", name=PACKAGE_NAME, version=version, architecture=architecture
        )
        _build(tree, target)

    print(f"wrote {target} ({target.stat().st_size // 1024 // 1024} MiB)")
    return 0


def _lay_out(tree: Path, version: str, architecture: str, maintainer: str) -> None:
    """Write the whole package tree.

    Args:
        tree: The directory to build under.
        version: The version being packaged.
        architecture: The Debian architecture name.
        maintainer: The Maintainer field's value.
    """
    programs = payload.go_programs(payload.go_target("linux", architecture))
    staged_python = tree / str(payload.PYTHON_DIR).lstrip("/")
    payload.stage_linux_interpreter(staged_python, architecture)
    payload.stage_agent_tree(payload.site_packages_of(staged_python), version)
    payload.compile_bytecode(staged_python, payload.PYTHON_DIR)
    payload.strip_build_paths(staged_python, tree)
    payload.stage_rustdesk(tree, architecture, "deb")
    payload.stage_go_programs(
        tree / str(payload.INSTALL_PREFIX / payload.GO_BIN_DIR_NAME).lstrip("/"),
        programs,
    )
    payload.stage_licenses(tree)
    payload.require_glibc_floor(tree)

    payload.write(
        tree / "usr/bin/nagent",
        WRAPPER.format(python=payload.PYTHON_DIR),
        is_executable=True,
    )
    payload.write(
        tree / "lib/systemd/system/neutrino_agent.service",
        (AGENT_ROOT / "neutrino_agent/data/systemd/neutrino_agent.service").read_text(
            encoding="utf-8"
        ),
    )

    control = CONTROL.format(
        name=PACKAGE_NAME,
        size=deb_build.installed_size_kib(tree),
        version=version,
        architecture=architecture,
        depends=", ".join(RUNTIME_DEPENDENCIES),
        maintainer=maintainer,
    )
    payload.write(tree / "DEBIAN/control", control)
    payload.write(
        tree / "DEBIAN/postinst",
        POSTINST.format(
            prune=payload.PRUNE_UNTRACKED,
            package=PACKAGE_NAME,
            prefix=payload.INSTALL_PREFIX,
            bound_test=payload.AGENT_BOUND_TEST.format(path=payload.AGENT_BINDING_PATH),
        ),
        is_executable=True,
    )
    payload.write(
        tree / "DEBIAN/preinst",
        PREINST.format(rustdesk_unit=payload.RUSTDESK_UNIT_NAME, package=PACKAGE_NAME),
        is_executable=True,
    )
    payload.write(tree / "DEBIAN/prerm", PRERM, is_executable=True)
    payload.write(
        tree / "DEBIAN/postrm",
        POSTRM.format(prefix=payload.INSTALL_PREFIX, vendor=payload.VENDOR_PREFIX),
        is_executable=True,
    )


def _build(tree: Path, target: Path) -> None:
    """Run dpkg-deb over a laid-out tree.

    Args:
        tree: The package tree.
        target: Where to write the .deb.

    Raises:
        SystemExit: If dpkg-deb refuses.
    """
    # --root-owner-group makes every file root:root without fakeroot, which
    # keeps the build runnable as an ordinary user and in CI.
    result = subprocess.run(
        [
            "dpkg-deb",
            "--root-owner-group",
            *deb_build.DEB_COMPRESSION,
            "--build",
            str(tree),
            str(target),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit((result.stderr or result.stdout).strip())


def _host_architecture() -> str:
    """The Debian architecture name for the machine this runs on."""
    result = subprocess.run(
        ["dpkg", "--print-architecture"], capture_output=True, text=True
    )
    return result.stdout.strip() or "amd64"


if __name__ == "__main__":
    sys.exit(main())
