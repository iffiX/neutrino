"""Build the hub's .rpm.

    python3 hub/packaging/build_rpm.py --output-dir dist/

The package carries the same environment the .deb does, described the way RPM
wants it. The interpreter travels with it, so the only thing this depends on
from the distribution is what the hub itself drives; the compiled wheels
inside it are what fixes the architecture.

Needs `rpmbuild`, from `rpm-build` on the RHEL family and `rpm` on Debian's.

Not pure: creates a virtual environment, installs into it, runs rpmbuild.
"""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from venv_tree import (
    GEODATA_DIR,
    PACKAGE_NAME,
    PRUNE_UNTRACKED,
    dependencies,
    recommendations,
    PYTHON_DIR,
    asset_name,
    build_environment,
    panel_unit,
    stop_hub_lines,
    require_built_frontend,
    version,
    write,
    WRAPPER,
    DESKTOP_ENTRY_NAME,
    FIRST_INSTALL,
    HUB_IS_SET_UP,
    HUB_WAIT_FOR_PANEL,
    HUB_RESTART_REPLACED,
    stage_desktop_entry,
)
from shared import edition_build  # noqa: E402
from shared.constants import PACKAGING_RPM_PAYLOAD  # noqa: E402

# RHEL family keeps units here; Debian's /lib/systemd/system is a symlink to
# it, so the two packages disagree in spelling only.
UNIT_DIR = "usr/lib/systemd/system"

SPEC = """Name:           {name}
Version:        {version}
Release:        1
Summary:        Neutrino Hub, a personal developer infrastructure hub
License:        MIT AND MPL-2.0 AND CC-BY-SA-4.0
URL:            https://github.com/iffiX/neutrino
BuildArch:      {architecture}
Requires:       {requires}
Recommends:     {recommends}
Packager:       {packager}

# The environment is prebuilt and carries its own interpreter, so none of
# rpmbuild's opinions about Python belong to it: its shebangs name a path that
# exists only once installed, and its .so files are not ours to strip. What
# rpmbuild does keep doing is reading those files for the glibc symbols they
# need, which is a dependency the .deb has no way to declare.
%global __brp_python_bytecompile %{{nil}}
%global __brp_mangle_shebangs %{{nil}}
%global __brp_strip %{{nil}}
%global __brp_strip_static_archive %{{nil}}
%global debug_package %{{nil}}

%description
Transparent proxy routing, LAN device management, an AI gateway and a web
control panel, on one box. Carries its own Python environment, the proxy and
the AI gateway it drives, and touches nothing the system installed.

The licence above covers what the package contains: Neutrino itself is MIT,
Xray-core is MPL-2.0 and the address database is CC-BY-SA-4.0. Their full
texts are installed under %{{_docdir}}/{name}/licenses.

%install
mkdir -p %{{buildroot}}
cp -a {payload}/. %{{buildroot}}/

%files
/opt/neutrino/hub
/usr/bin/nhub
/{unit_dir}/neutrino_hub_web.service
/usr/share/applications/{desktop}.desktop
/usr/share/icons/hicolor/*/apps/{desktop}.png
%dir /var/lib/neutrino/hub
{geodata}/var/lib/neutrino/hub/agent_cache
%license /usr/share/doc/{name}/licenses/*
%dir /usr/share/doc/{name}/licenses

%post
{is_set_up}
{wait_for_panel}
{restart_replaced}
install -d -m 755 /etc/neutrino
install -d -m 700 /etc/neutrino/hub
# Open to the transport's account, whichever package made them first.
install -d -m 755 /var/lib/neutrino /var/log/neutrino
install -d -m 755 /var/lib/neutrino/hub
install -d -m 755 /var/lib/neutrino/hub/generated
install -d -m 755 -o root -g root /var/log/neutrino/hub
systemctl daemon-reload >/dev/null 2>&1 || true

# An upgrade can change the unit files and the software they start, and
# `nhub apply` is what writes them onto a box somebody already set up. An
# upgrade over a box nobody set up goes on as a first install does.
if [ "$1" -ge 2 ] && hub_is_set_up; then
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
else
{first_install}fi

%preun
if [ "$1" = 0 ]; then
@STOP_HUB@fi

%postun
if [ "$1" = 0 ]; then
    # What is left once rpm removes its own files is the bytecode the
    # interpreter wrote while it ran, and the units `nhub setup` wrote into
    # /etc/systemd/system at runtime: rpm never owned those, and they name an
    # interpreter that has just gone.
    rm -rf /opt/neutrino/hub
    rmdir /opt/neutrino 2>/dev/null || true
    rm -f /etc/systemd/system/neutrino_hub_*.service
    rm -f /etc/systemd/system/*.wants/neutrino_hub_*.service
    rm -rf /etc/systemd/system/neutrino_hub_*.service.d
    echo "  Leaving /etc/neutrino/hub in place; remove it by hand if you"
    echo "  no longer need the node credentials and device keys it holds."
fi
systemctl daemon-reload >/dev/null 2>&1 || true

%posttrans
{prune}
rpm -ql {name} | prune_untracked /opt/neutrino/hub
"""


def main() -> int:
    """Build the package.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", default="dist", help="where to write the .rpm")
    parser.add_argument(
        "--architecture",
        default=_host_architecture(),
        help="the BuildArch field; must match the machine building it",
    )
    parser.add_argument(
        "--packager",
        default="iffiX <muhanli2022@u.northwestern.edu>",  # scan: allow
        help="the Packager tag",
    )
    arguments = parser.parse_args()

    require_built_frontend()
    package_version = version()
    output_dir = Path(arguments.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as workdir:
        root = Path(workdir)
        payload = root / "payload"
        build_environment(
            payload,
            package_version,
            arguments.architecture,
            kind="rpm",
            asset=asset_name("rpm", "{version}", arguments.architecture),
        )
        write(
            payload / "usr/bin/nhub",
            WRAPPER.format(python=PYTHON_DIR),
            is_executable=True,
        )
        write(payload / UNIT_DIR / "neutrino_hub_web.service", panel_unit())
        stage_desktop_entry(payload)

        spec = root / f"{PACKAGE_NAME}.spec"
        spec.write_text(
            SPEC.format(
                name=PACKAGE_NAME,
                version=package_version,
                architecture=arguments.architecture,
                packager=arguments.packager,
                payload=payload,
                geodata=geodata_line(payload),
                unit_dir=UNIT_DIR,
                requires=" ".join(dependencies("rhel")),
                recommends=" ".join(recommendations("rhel")),
                prune=PRUNE_UNTRACKED,
                desktop=DESKTOP_ENTRY_NAME,
                first_install=FIRST_INSTALL,
                is_set_up=HUB_IS_SET_UP,
                wait_for_panel=HUB_WAIT_FOR_PANEL,
                restart_replaced=HUB_RESTART_REPLACED,
            ).replace("@STOP_HUB@", stop_hub_lines()),
            encoding="utf-8",
        )
        target = _build(spec, root, output_dir, package_version, arguments.architecture)

    print(f"wrote {target} ({target.stat().st_size // 1024 // 1024} MiB)")
    return 0


def geodata_line(payload: Path) -> str:
    """The `%files` line of the geodata, when the payload carries any.

    Args:
        payload: The tree the package installs.

    Returns:
        The geodata directory and a newline, or nothing for an edition whose
        hub carries no proxy and so no geodata.
    """
    if (payload / str(GEODATA_DIR).lstrip("/")).is_dir():
        return f"{GEODATA_DIR}\n"
    return ""


def _build(
    spec: Path, topdir: Path, output_dir: Path, package_version: str, architecture: str
) -> Path:
    """Run rpmbuild over the spec and move the result where it was asked for.

    Args:
        spec: The spec file to build.
        topdir: The directory rpmbuild may use for its own trees.
        output_dir: Where the .rpm should land.
        package_version: The version being packaged, which names the file.
        architecture: The architecture directory rpmbuild writes into.

    Returns:
        The path written.

    Raises:
        SystemExit: If rpmbuild refuses, or writes nothing.
    """
    result = subprocess.run(
        [
            "rpmbuild",
            "-bb",
            "--define",
            f"_topdir {topdir}",
            "--define",
            f"_binary_payload {PACKAGING_RPM_PAYLOAD}",
            str(spec),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit((result.stderr or result.stdout).strip()[-2000:])

    built = (
        topdir
        / "RPMS"
        / architecture
        / edition_build.built_name(
            "rpm",
            name=PACKAGE_NAME,
            version=package_version,
            architecture=architecture,
        )
    )
    if not built.is_file():
        raise SystemExit(f"rpmbuild wrote no {built.name}")
    target = output_dir / asset_name("rpm", package_version, architecture)
    shutil.copyfile(built, target)
    return target


def _host_architecture() -> str:
    """The RPM architecture name for the machine running this."""
    result = subprocess.run(
        ["rpm", "--eval", "%{_arch}"], capture_output=True, text=True
    )
    return result.stdout.strip() or "x86_64"


if __name__ == "__main__":
    raise SystemExit(main())
