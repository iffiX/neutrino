"""Build the desktop client's Linux packages, the .deb, the .rpm and the Arch package.

    python3 packaging/build/build_client_desktop.py --architecture amd64 --output-dir dist/

Runs on: a Linux machine of the architecture being built, with podman or
docker. The client is compiled with Nuitka inside the container, and Nuitka
under emulation takes hours, so an arm64 package is built on an arm64
machine. The client has one edition and takes no ``--edition``;
``--release-sites`` stamps every release site, as a tag's build does.

Not pure: runs container and packaging tools.
"""

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
from shared import cc_switch_assets  # noqa: E402
from shared import container_build  # noqa: E402
from shared import release_sites  # noqa: E402

# What builds the client for each format, and what the container needs
# installed first. The window's bindings are compiled here and the client is
# compiled around them, which takes a C compiler, patchelf and the typelibs
# the window loads; the viewer is unpacked out of upstream's .deb, so the
# container needs dpkg and readelf too.
#
# Every format is built in one image, which is what keeps the client's glibc
# floor at 2.34. The client is the only package with C compiled in its
# container, so it takes the symbol versions of that container's glibc:
# Fedora 41 redirects strtol and sscanf to the __isoc23_ names glibc 2.38
# introduced. The typelibs Nuitka bundles and the binaries it writes
# therefore both come from Debian 12; what each format names as a dependency
# is still spelled its own way, in the packaging scripts.
#
# Debian 12 is also the one image carrying both WebKit2 ABIs, so both sets of
# typelibs go into the container and travel in every Linux package: the
# window opens on 4.1 where a machine has it and on 4.0 where it has that.
# Debian 12 also carries makepkg, which writes the Arch package.
CLIENT_BUILDS = {
    "debian": {
        "image": "debian:12",
        "install": "apt-get -qq update && "
        "apt-get -qq install -y python3 dpkg dpkg-dev binutils pkg-config "
        "build-essential patchelf ccache libgirepository1.0-dev libcairo2-dev "
        "gir1.2-gtk-3.0 gir1.2-webkit2-4.1 gir1.2-webkit2-4.0 "
        "gir1.2-ayatanaappindicator3-0.1 "
        "ca-certificates",
        "script": "build_deb.py",
    },
    "rhel": {
        "image": "debian:12",
        "install": "apt-get -qq update && "
        "apt-get -qq install -y python3 dpkg dpkg-dev binutils pkg-config "
        "build-essential patchelf ccache libgirepository1.0-dev libcairo2-dev "
        "gir1.2-gtk-3.0 gir1.2-webkit2-4.1 gir1.2-webkit2-4.0 "
        "gir1.2-ayatanaappindicator3-0.1 "
        "rpm cpio ca-certificates",
        "script": "build_rpm.py",
    },
    "arch": {
        "image": "debian:12",
        "install": "apt-get -qq update && "
        "apt-get -qq install -y python3 dpkg dpkg-dev binutils pkg-config "
        "build-essential patchelf ccache libgirepository1.0-dev libcairo2-dev "
        "gir1.2-gtk-3.0 gir1.2-webkit2-4.1 gir1.2-webkit2-4.0 "
        "gir1.2-ayatanaappindicator3-0.1 "
        "makepkg pacman-package-manager fakeroot libarchive-tools zstd "
        "ca-certificates && "
        "(useradd -m builder 2>/dev/null || true)",
        "script": "build_pkg.py",
        # Arch Linux is x86-64 only; Arch Linux ARM is another project with
        # no image of its own to build in.
        "architectures": ("amd64",),
    },
}

CLIENT_CONTAINER_BUILD = (
    "{install} && mkdir -p /build/client/desktop /build/images /build/packaging "
    "/build/dist && "
    "cp -r /src/client/desktop/neutrino_client /src/client/desktop/packaging "
    "/src/client/desktop/frontend /src/client/desktop/pyproject.toml "
    "/build/client/desktop/ && "
    "cp -r /src/dist/go /build/dist/go && "
    "cp -r /src/dist/cc_switch_headless /build/dist/cc_switch_headless && "
    "cp -r /src/packaging/shared /build/packaging/ && "
    "cp -r /src/images/icons /build/images/ && "
    "cp -r /src/licenses /build/licenses && cd /build && "
    "python3 client/desktop/packaging/{script} --output-dir /out "
    "--architecture {architecture}"
)


# Where the release jobs put the Go programs of each target; the client
# carries the transport of its own.
GO_PROGRAMS_DIR = REPO_ROOT / "dist" / "go"
TRANSPORT_PROGRAM = "neutrino_transport"
GO_ARCHITECTURES = {
    "amd64": "amd64",
    "x86_64": "amd64",
    "arm64": "arm64",
    "aarch64": "arm64",
}


def require_transport(architecture: str) -> None:
    """Refuse a build whose release built no transport for its architecture.

    Args:
        architecture: The architecture being built.

    Raises:
        SystemExit: When ``dist/go/linux-<arch>/`` holds no transport.
    """
    go_architecture = GO_ARCHITECTURES.get(architecture, architecture)
    path = GO_PROGRAMS_DIR / f"linux-{go_architecture}" / TRANSPORT_PROGRAM
    if not path.is_file():
        raise SystemExit(
            f"the client carries {TRANSPORT_PROGRAM} and there is none at {path}; "
            "build it with packaging/build/build_transport.py first"
        )


# The machine of each architecture, as cc-switch-headless's archives are
# keyed.
CC_SWITCH_MACHINES = {"amd64": "x86_64", "arm64": "aarch64"}


def require_cc_switch(architecture: str) -> None:
    """Refuse a build whose release built no cc-switch-headless for its architecture.

    Args:
        architecture: The architecture being built.

    Raises:
        SystemExit: When ``dist/cc_switch_headless/`` holds no archive for it.
    """
    machine = CC_SWITCH_MACHINES.get(
        GO_ARCHITECTURES.get(architecture, architecture), architecture
    )
    cc_switch_assets.archive_for("linux", machine)


def main() -> int:
    """Build the packages.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", default="dist", help="where to write packages")
    parser.add_argument(
        "--architecture",
        default=container_build.host_architecture(),
        help="the architecture to build for",
    )
    parser.add_argument(
        "--families",
        default=",".join(container_build.CONTAINER_FAMILIES),
        help="which distribution families to build for",
    )
    release_sites.add_release_sites_argument(parser)
    arguments = parser.parse_args()
    require_transport(arguments.architecture)
    require_cc_switch(arguments.architecture)
    if container_build.container_engine() is None:
        raise SystemExit("podman or docker is needed and neither is on the path")

    output_dir = (REPO_ROOT / arguments.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    for family in container_build.families(arguments.families):
        published = CLIENT_BUILDS[family].get(
            "architectures", container_build.BUILD_PLATFORMS
        )
        if arguments.architecture not in published:
            print(f"  no client package for {family} {arguments.architecture}")
            continue
        print(
            f"building the client package for {family} "
            f"{arguments.architecture} in {CLIENT_BUILDS[family]['image']}"
        )
        container_build.build_in_container(
            CLIENT_BUILDS[family],
            CLIENT_CONTAINER_BUILD,
            output_dir,
            arguments.architecture,
            family,
            has_release_sites=arguments.has_release_sites,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
