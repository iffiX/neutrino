"""Build the agent's .rpm.

    python3 agent/packaging/build_rpm.py --output-dir dist/ --architecture x86_64

The same payload the .deb carries, under /opt/neutrino/agent: its own
interpreter. That fixes the package to one architecture, so it is built in a
container of the machine it is for.

Needs `rpmbuild`, from the `rpm` package on Debian family and `rpm-build` on
RHEL family.

Not pure: writes a package tree and runs rpmbuild.
"""

import argparse
import shutil
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import payload  # noqa: E402
from shared import edition_build  # noqa: E402
from shared.constants import PACKAGING_RPM_PAYLOAD  # noqa: E402

AGENT_ROOT = payload.AGENT_ROOT
PACKAGE_NAME = payload.PACKAGE_NAME

# RHEL family keeps units here. Debian's /lib/systemd/system is a symlink to
# this, so the two packages disagree in spelling only.
UNIT_DIR = "usr/lib/systemd/system"

# The agent is a headless service; the interpreter it runs from is its own.
# ``acl`` holds the setfacl the SSH server's run folder takes its account's
# entry from. The rest is what the RustDesk host the package carries loads,
# under the names the RHEL family gives those libraries.
RUNTIME_REQUIRES = (
    "systemd",
    "acl",
    "gtk3",
    "libxcb",
    "xdotool",
    "libXfixes",
    "alsa-lib",
    "systemd-libs",
    "curl",
    "libva",
    "gstreamer1-plugins-base",
    "pipewire-gstreamer",
)

SPEC = """Name:           {name}
Version:        {version}
Release:        1
Summary:        Neutrino device agent
License:        MIT
URL:            https://github.com/iffiX/neutrino
BuildArch:      {architecture}
{requires}
Packager:       {packager}

# The payload is prebuilt and carries its own interpreter, so none of
# rpmbuild's opinions about Python belong to it: its shebangs name a path that
# exists only once installed, and its .so files are not ours to strip.
%global __brp_python_bytecompile %{{nil}}
%global __brp_mangle_shebangs %{{nil}}
%global __brp_strip %{{nil}}
%global __brp_strip_static_archive %{{nil}}
%global debug_package %{{nil}}

%description
Keeps a managed machine's modules in the state its Neutrino Hub asks for:
installs and removes software from the hub's catalog, and reports metrics.

Carries its own interpreter, so it installs on a machine with no Python and
touches none the machine already has.

%install
mkdir -p %{{buildroot}}
cp -a {staged}/. %{{buildroot}}/

%files
{prefix}
%dir {vendor}
{vendor}/*
/usr/bin/nagent
/{unit_dir}/neutrino_agent.service
/usr/share/doc/{name}

%pre
# Before an upgrade's files land: the RustDesk unit an earlier package of the
# agent installed, enabled and started is stopped and disabled, and this
# package carries none. rpm names the package that owns the unit file; a
# unit another package owns, or one written by hand, is left as it is.
if [ "$1" -ge 2 ]; then
    if rpm -qf --qf '%%{{NAME}}\\n' /{unit_dir}/{rustdesk_unit} 2>/dev/null \\
        | grep -qx '{name}'; then
        systemctl disable --now {rustdesk_unit} >/dev/null 2>&1 || true
    fi
fi

%post
systemctl daemon-reload >/dev/null 2>&1 || true
# The agent runs from install: unbound it waits for a link, and its control
# socket serves nagent. An upgrade must restart the running agent: the
# self-update path ends here, and without the restart the old process goes
# on beating.
if [ "$1" -ge 2 ]; then
    systemctl try-restart neutrino_agent.service >/dev/null 2>&1 || true
fi
systemctl enable --now neutrino_agent.service >/dev/null 2>&1 || true
if [ "$1" = 1 ] && ! {bound_test}; then
    echo ""
    echo "  Neutrino agent installed. Join a hub with:"
    echo ""
    echo "      sudo nagent join <enrollment link>"
    echo ""
fi

%preun
if [ "$1" = 0 ]; then
    systemctl stop neutrino_agent.service >/dev/null 2>&1 || true
    systemctl disable neutrino_agent.service >/dev/null 2>&1 || true
    # What the modules added in order to run goes with the agent: their
    # units. Shares, accounts and the modules' data stay. An upgrade runs
    # this scriptlet with 1 and keeps them.
    nagent service uninstall --yes 2>&1 || true
fi

%postun
systemctl daemon-reload >/dev/null 2>&1 || true
if [ "$1" = 0 ]; then
    rm -rf {prefix}
    rm -rf {vendor}
    rmdir /opt/neutrino /usr/lib/neutrino 2>/dev/null || true
    echo "  Leaving /etc/neutrino/agent in place; remove it by hand if this"
    echo "  machine is not going to rejoin a hub."
fi

%posttrans
{prune}
rpm -ql {name} | prune_untracked {prefix}
"""

WRAPPER = """#!/bin/sh
# The agent runs from the interpreter the package carries, never the system
# one.
exec {python}/bin/python3 -m neutrino_agent.cli.entry "$@"
"""


# RustDesk's Flutter plugins carry the runpath of upstream's build tree;
# rpm's check refuses a path that exists nowhere, and the loader ignores it.
RPMBUILD_ENVIRONMENT = {"QA_RPATHS": "0x0002"}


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
        help="the architecture to build for",
    )
    parser.add_argument(
        "--packager",
        default="iffiX <muhanli2022@u.northwestern.edu>",  # scan: allow
        help="the Packager tag",
    )
    arguments = parser.parse_args()

    version = payload.version()
    architecture = payload.RPM_ARCHITECTURES[
        payload.machine_name(arguments.architecture)
    ]
    output_dir = Path(arguments.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as workdir:
        root = Path(workdir)
        staged = root / "staged"
        _lay_out(staged, version, architecture)
        spec = root / f"{PACKAGE_NAME}.spec"
        spec.write_text(
            SPEC.format(
                name=PACKAGE_NAME,
                version=version,
                architecture=architecture,
                requires="\n".join(f"Requires:       {n}" for n in RUNTIME_REQUIRES),
                packager=arguments.packager,
                staged=staged,
                prefix=payload.INSTALL_PREFIX,
                vendor=payload.VENDOR_PREFIX,
                unit_dir=UNIT_DIR,
                rustdesk_unit=payload.RUSTDESK_UNIT_NAME,
                bound_test=payload.AGENT_BOUND_TEST.format(
                    path=payload.AGENT_BINDING_PATH
                ),
                prune=payload.PRUNE_UNTRACKED,
            ),
            encoding="utf-8",
        )
        target = _build(spec, root, output_dir, version, architecture)

    print(f"wrote {target} ({target.stat().st_size // 1024 // 1024} MiB)")
    return 0


def _lay_out(staged: Path, version: str, architecture: str) -> None:
    """Write everything the package installs.

    Args:
        staged: The directory standing in for the filesystem root.
        version: The version being packaged.
        architecture: The rpm architecture name.
    """
    programs = payload.go_programs(payload.go_target("linux", architecture))
    staged_python = staged / str(payload.PYTHON_DIR).lstrip("/")
    payload.stage_linux_interpreter(staged_python, architecture)
    payload.stage_agent_tree(payload.site_packages_of(staged_python), version)
    payload.compile_bytecode(staged_python, payload.PYTHON_DIR)
    payload.strip_build_paths(staged_python, staged)
    payload.stage_rustdesk(staged, architecture, "rpm")
    payload.stage_go_programs(
        staged / str(payload.INSTALL_PREFIX / payload.GO_BIN_DIR_NAME).lstrip("/"),
        programs,
    )
    payload.stage_licenses(staged)
    payload.require_glibc_floor(staged)

    payload.write(
        staged / "usr/bin/nagent",
        WRAPPER.format(python=payload.PYTHON_DIR),
        is_executable=True,
    )
    payload.write(
        staged / UNIT_DIR / "neutrino_agent.service",
        (AGENT_ROOT / "neutrino_agent/data/systemd/neutrino_agent.service").read_text(
            encoding="utf-8"
        ),
    )


def _build(
    spec: Path, topdir: Path, output_dir: Path, version: str, architecture: str
) -> Path:
    """Run rpmbuild over the spec and move the result where it was asked for.

    Args:
        spec: The spec file to build.
        topdir: The directory rpmbuild may use for its own trees.
        output_dir: Where the .rpm should land.
        version: The version being packaged, which names the file.
        architecture: The rpm architecture name, which names it too.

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
            "--target",
            architecture,
            str(spec),
        ],
        capture_output=True,
        text=True,
        env={**os.environ, **RPMBUILD_ENVIRONMENT},
    )
    if result.returncode != 0:
        raise SystemExit((result.stderr or result.stdout).strip())

    built = (
        topdir
        / "RPMS"
        / architecture
        / edition_build.built_name(
            "rpm", name=PACKAGE_NAME, version=version, architecture=architecture
        )
    )
    if not built.is_file():
        raise SystemExit(f"rpmbuild wrote no {built.name}")
    target = output_dir / edition_build.asset_name(
        "rpm", name=PACKAGE_NAME, version=version, architecture=architecture
    )
    shutil.copyfile(built, target)
    return target


def _host_architecture() -> str:
    """The rpm architecture name for the machine this runs on."""
    result = subprocess.run(["uname", "-m"], capture_output=True, text=True)
    return result.stdout.strip() or "x86_64"


if __name__ == "__main__":
    raise SystemExit(main())
