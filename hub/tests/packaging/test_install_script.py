"""The one-command installer for macOS and Linux, run against stand-ins.

``install.sh`` runs under ``sh`` with ``uname``, ``id``, ``sudo`` and every
package manager replaced by scripts that record what they were asked, and
the real ``curl`` against stand-in release sites on 127.0.0.1, so what is
asserted is the package each system and machine takes, the command that
installs it, the site and the release it comes from, the move to the next
site on a stall, an error or other bytes, the checksum that stops a wrong
file, the one sentence each refusal prints, and the wait while another
program holds dpkg's or dnf's lock, its holder named whole from a stand-in
of the kernel's process list. The fake ``nhub`` lies outside the path,
where the script must name it whole.
"""

import hashlib
import json
import sys
import os
import re
import select
import time
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

from shared import install_script_stamp
from shared.constants import PACKAGING_RELEASE_SITES

from tests.packaging.conftest import SITE_TEST_RANGES, level_first_bytes

SCRIPT = Path(__file__).resolve().parents[3] / "packaging" / "install" / "install.sh"
RELATIVE = "packaging/install/install.sh"
TAG = "v9.9.9"
# The edition of the tree the suite runs in. The mainland tree is written
# from the intl checkout, whose scripts hold the committed lines a build
# stamps, and from nothing else.
TREE_EDITION = (SCRIPT.parents[2] / "EDITION").read_text().strip()
from_intl_tree = pytest.mark.skipif(
    TREE_EDITION != "intl",
    reason="the mainland tree is written from the intl checkout",
)

PACKAGES = (
    "neutrino-hub_9.9.9_amd64.deb",
    "neutrino-hub_9.9.9_arm64.deb",
    "neutrino-agent_9.9.9_amd64.deb",
    "neutrino-hub-9.9.9-1.x86_64.rpm",
    "neutrino-hub-9.9.9-1.aarch64.rpm",
    "neutrino-agent-9.9.9-1.x86_64.rpm",
    "neutrino-client-9.9.9-1.x86_64.rpm",
    "neutrino-hub-9.9.9-1-x86_64.pkg.tar.zst",
    "neutrino-agent-9.9.9-1-x86_64.pkg.tar.zst",
    "neutrino-client-9.9.9-1-x86_64.pkg.tar.zst",
    "neutrino-hub-9.9.9-macos-arm64.pkg",
    "neutrino-hub-9.9.9-macos-amd64.pkg",
    "neutrino-client-9.9.9-macos-amd64.pkg",
    "neutrino-hub-9.9.9-windows-amd64.msi",
    "neutrino-hub_9.9.9_amd64-cn.deb",
    "neutrino-hub_9.9.9_arm64-cn.deb",
    "neutrino-hub-9.9.9-1.x86_64-cn.rpm",
    "neutrino-hub-9.9.9-1-x86_64-cn.pkg.tar.zst",
    "neutrino-hub-9.9.9-macos-amd64-cn.pkg",
    "install.sh",
    "install-cn.sh",
)

OS_RELEASES = {
    "ubuntu": 'ID=ubuntu\nID_LIKE="debian"\nVERSION_ID="24.04"\n',
    "fedora": 'ID=fedora\nVERSION_ID="41"\n',
    "rocky": 'ID="rocky"\nID_LIKE="rhel centos fedora"\nVERSION_ID="9.4"\n',
    "almalinux": 'ID="almalinux"\nID_LIKE="rhel centos fedora"\nVERSION_ID="9.5"\n',
    "rhel": 'ID="rhel"\nID_LIKE="fedora"\nVERSION_ID="9.4"\n',
    "arch": "ID=arch\n",
    "manjaro": "ID=manjaro\nID_LIKE=arch\n",
    "endeavouros": 'ID="endeavouros"\nID_LIKE="arch"\n',
    "suse": 'ID="opensuse-leap"\nID_LIKE="suse opensuse"\n',
}

RECORDER = """#!/bin/sh
echo "$(basename "$0") $*" >> "$FAKE_LOG"
"""

FAKES = {
    "uname": """#!/bin/sh
case "$1" in -s) echo "$FAKE_SYSTEM" ;; -m) echo "$FAKE_MACHINE" ;; esac
""",
    "id": """#!/bin/sh
echo "$FAKE_UID"
""",
    "sudo": """#!/bin/sh
echo "sudo $*" >> "$FAKE_LOG"
case "$1" in
    -v) [ -z "$FAKE_SUDO_REFUSED" ] || exit 1; : > "$FAKE_TICKET"; exit 0 ;;
    -n)
        shift
        [ -n "$FAKE_SUDO_FREE" ] || [ -f "$FAKE_TICKET" ] || exit 1
        ;;
esac
exec "$@"
""",
    "getent": """#!/bin/sh
[ "$1" = passwd ] && [ "$2" = "$FAKE_SUDO_USER_NAME" ] || exit 2
echo "$2:x:1001:1001::$FAKE_SUDO_USER_HOME:/bin/sh"
""",
    "installer": RECORDER,
    "apt-get": """#!/bin/sh
running=""
[ ! -f "${FAKE_CLOUD_INIT:-/none}" ] || running=" (cloud-init running)"
echo "$(basename "$0") $*$running" >> "$FAKE_LOG"
if [ "$1" = install ] && [ -n "${FAKE_APT_FAILS:-}" ] && [ -s "$FAKE_APT_FAILS" ]; then
    if [ "${LC_ALL:-}" = C ]; then head -n 1 "$FAKE_APT_FAILS"; else echo "E: 无法修正错误"; fi
    sed -i 1d "$FAKE_APT_FAILS"
    exit 100
fi
""",
    "cloud-init": """#!/bin/sh
case "$1" in
    status)
        if [ "${2:-}" = --wait ]; then
            while [ -f "${FAKE_CLOUD_INIT:-/none}" ]; do sleep 0.1; done
        fi
        if [ -f "${FAKE_CLOUD_INIT:-/none}" ]; then echo "status: running"; else echo "status: done"; fi
        ;;
    modules)
        shift
        "$@"
        code=$?
        exit $code
        ;;
esac
""",
    "dnf": """#!/bin/sh
running=""
[ ! -f "${FAKE_CLOUD_INIT:-/none}" ] || running=" (cloud-init running)"
echo "$(basename "$0") $*$running" >> "$FAKE_LOG"
if [ -n "${FAKE_DNF_LOCKED:-}" ] && [ -s "$FAKE_DNF_LOCKED" ]; then
    sed -i 1d "$FAKE_DNF_LOCKED"
    echo "Failed to obtain rpm transaction lock. Another transaction is in progress."
    exit 1
fi
case "$*" in *"${FAKE_DNF_REFUSED:-no refusal}"*) exit 1 ;; esac
""",
    "subscription-manager": RECORDER,
    "launchctl": RECORDER,
    "pkgutil": RECORDER,
    "dpkg-query": """#!/bin/sh
for component in ${FAKE_INSTALLED:-}; do
    [ "$3" != "neutrino-$component" ] || { printf 'install ok installed'; exit 0; }
done
exit 1
""",
    "rpm": """#!/bin/sh
for component in ${FAKE_INSTALLED:-}; do
    [ "$2" != "neutrino-$component" ] || exit 0
done
exit 1
""",
    "pacman": """#!/bin/sh
if [ "$1" = -Q ]; then
    for component in ${FAKE_INSTALLED:-}; do
        [ "$2" != "neutrino-$component" ] || exit 0
    done
    exit 1
fi
echo "$(basename "$0") $*" >> "$FAKE_LOG"
if [ "$1" = -U ] && [ -n "${FAKE_PACMAN_FAILS:-}" ] && [ -s "$FAKE_PACMAN_FAILS" ]; then
    if [ "${LC_ALL:-}" = C ]; then head -n 1 "$FAKE_PACMAN_FAILS"; else echo "错误：无法满足依赖"; fi
    sed -i 1d "$FAKE_PACMAN_FAILS"
    exit 1
fi
""",
}

NHUB = """#!/bin/sh
echo "nhub $*" >> "$FAKE_LOG"
if [ -n "$FAKE_ADDRESS" ]; then echo "$FAKE_ADDRESS"; fi
"""

# What a set-up hub's panel settings hold, and what a fresh one's do.
SET_UP_SETTINGS = (
    '{\n  "admin_password_hash": "scrypt$73616c74$6b6579"\n}\n'  # scan: allow
)
FRESH_SETTINGS = (
    '{\n  "admin_password_hash": "PLACEHOLDER_ARGON2ID_HASH"\n}\n'  # scan: allow
)


def _write_sums(served):
    """SHA256SUMS over every file the release holds."""
    lines = []
    for path in sorted(served.iterdir()):
        if path.name in ("SHA256SUMS", "latest.json"):
            continue
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (served / "SHA256SUMS").write_text("\n".join(lines) + "\n")


@pytest.fixture
def stand_ins(tmp_path, release_sites):
    """The fakes on the path, two release sites serving one release of fake
    packages, and how to run."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, text in FAKES.items():
        (bin_dir / name).write_text(text)
        (bin_dir / name).chmod(0o755)
    programs = tmp_path / "programs"
    programs.mkdir()
    (programs / "nhub").write_text(NHUB)
    (programs / "nhub").chmod(0o755)
    served = release_sites.served
    for name in PACKAGES:
        (served / name).write_bytes(name.encode())
    _write_sums(served)
    (served / "latest.json").write_text(json.dumps({"tag": TAG, "version": "9.9.9"}))
    first = release_sites()
    second = release_sites()
    log = tmp_path / "log"

    def run(
        *arguments,
        system="Linux",
        machine="x86_64",
        os_release="ubuntu",
        uid="1000",
        environment=None,
        edition="intl",
        sites=None,
        client_sites=None,
        script=SCRIPT,
        lock_wait_s=300,
        proc_dir=None,
        parent=(),
        settings=None,
        terminal_answer=None,
    ):
        release_file = tmp_path / "os-release"
        release_file.write_text(OS_RELEASES[os_release])
        functions = tmp_path / "functions.sh"
        text = re.sub(
            r'^EDITION="[a-z]+"$',
            f'EDITION="{edition}"' if edition else r"\g<0>",
            script.read_text(),
            count=1,
            flags=re.MULTILINE,
        )
        assert text.rstrip().endswith('main "$@"')
        functions.write_text(text.rstrip()[: -len('main "$@"')])
        addresses = _addresses((first, second) if sites is None else sites)
        client_addresses = _addresses(
            (first, second) if client_sites is None else client_sites
        )
        env = {
            "PATH": f"{bin_dir}:/usr/bin:/bin",
            "FAKE_LOG": str(log),
            "FAKE_SYSTEM": system,
            "FAKE_MACHINE": machine,
            "FAKE_UID": uid,
            "FAKE_TICKET": str(tmp_path / "ticket"),
            "HOME": str(tmp_path),
            **(environment or {}),
        }
        command = [
            *parent,
            "sh",
            "-c",
            f'. "{functions}"; RELEASE_SITES="{addresses}"; '
            f'CLIENT_RELEASE_SITES="{client_addresses}"; '
            "LATEST_WAIT_S=1; STALL_S=2; TEST_S=2; CONNECT_S=2; "
            "LINK_TRY_S=1; LINK_WAIT_S=2; PARALLEL_BELOW=0; "
            f"{settings or ''}"
            f'OS_RELEASE="{release_file}"; '
            f'AGENT_BINDING_LINUX="{tmp_path}/agent.json"; '
            f'AGENT_BINDING_MACOS="{tmp_path}/agent.json"; '
            f'HUB_COMMAND_LINUX="{programs}/nhub"; '
            f'HUB_COMMAND_MACOS="{programs}/nhub"; '
            f'HUB_SETTINGS_LINUX="{tmp_path}/settings.json"; '
            f'HUB_SETTINGS_MACOS="{tmp_path}/settings.json"; '
            f'APT_LOCKS="{run.dpkg_lock} {run.lists_lock}"; '
            f'DNF_LOCK_FILES="{run.dnf_lock}"; '
            f'PACMAN_LOCK="{run.pacman_lock}"; '
            f'PROC_LOCKS="{run.locks}"; PROC_DIR="{proc_dir or run.proc}"; '
            f'LOCK_WAIT_S={lock_wait_s}; main "$@"',
            "install.sh",
            *arguments,
        ]
        if terminal_answer is not None:
            result = _run_on_terminal(command, env, terminal_answer)
        else:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                env=env,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
                timeout=60,
            )
        asked = log.read_text().splitlines() if log.exists() else []
        log.unlink(missing_ok=True)
        (tmp_path / "ticket").unlink(missing_ok=True)
        return result, asked

    run.served = served
    run.first = first
    run.second = second
    run.pacman_lock = tmp_path / "db.lck"
    run.dpkg_lock = tmp_path / "lock-frontend"
    run.dpkg_lock.write_text("")
    run.lists_lock = tmp_path / "lists-lock"
    run.lists_lock.write_text("")
    run.dnf_lock = tmp_path / "rpmdb_lock.pid"
    run.locks = tmp_path / "locks"
    run.locks.write_text("")
    run.proc = tmp_path / "proc"
    run.dead = release_sites.dead
    run.dead_host = release_sites.dead_host
    run.open_site = release_sites
    run.nhub = programs / "nhub"
    run.settings = tmp_path / "settings.json"
    return run


def _run_on_terminal(command, env, answer):
    """Run with a terminal of its own as its controlling terminal, typing the
    answer at the question."""
    terminal, side = os.openpty()
    process = subprocess.Popen(
        ["setsid", "-c", *command],
        stdin=side,
        stdout=side,
        stderr=side,
        env=env,
    )
    os.close(side)
    output = b""
    is_answered = False
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        ready, _, _ = select.select([terminal], [], [], 0.5)
        if not ready:
            if process.poll() is not None:
                break
            continue
        try:
            chunk = os.read(terminal, 4096)
        except OSError:
            break
        if not chunk:
            break
        output += chunk
        if not is_answered and b"[y/N]" in output:
            os.write(terminal, answer.encode() + b"\n")
            is_answered = True
    os.close(terminal)
    return subprocess.CompletedProcess(
        command,
        process.wait(timeout=10),
        output.decode().replace("\r\n", "\n"),
        "",
    )


def _addresses(sites):
    """Sites as install.sh spells them: each site's two addresses, parted by
    spaces."""
    return " ".join(
        f"{site.files} {site.latest}" if hasattr(site, "files") else " ".join(site)
        for site in sites
    )


def _installs(asked):
    return [line for line in asked if not line.startswith(("sudo", "nhub"))]


def _said(result):
    """The one sentence a refusal ends on."""
    return result.stderr.strip().splitlines()[-1]


def _downloaded_from(result):
    """The sites the download step took the package from, in order."""
    return re.findall(
        r"^(?:\[\d+/\d+\] Downloading \S+ \([\d.]+ MB\) from|      Going on from) "
        r"([^,\s]+)",
        result.stdout,
        flags=re.MULTILINE,
    )


def _publish(served, name, data):
    """One more file in the release, with SHA256SUMS written again."""
    (served / name).write_bytes(data)
    _write_sums(served)


def test_the_script_is_posix_sh_and_ends_by_running_main():
    result = subprocess.run(["sh", "-n", str(SCRIPT)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
    assert SCRIPT.read_text().startswith("#!/bin/sh\n")
    assert os.access(SCRIPT, os.X_OK)


def test_a_debian_machine_installs_the_hub_deb_from_the_latest_release(stand_ins):
    result, asked = stand_ins()

    assert result.returncode == 0, result.stderr
    (install,) = _installs(asked)
    assert install.startswith("apt-get install -y -o DPkg::Lock::Timeout=300 /")
    assert install.endswith("/neutrino-hub_9.9.9_amd64.deb")
    assert any(
        line.startswith("sudo env LC_ALL=C apt-get install -y") for line in asked
    )
    paths = [
        path
        for site in (stand_ins.first, stand_ins.second)
        for path, _ in site.requests
    ]
    assert "/latest.json" in paths
    assert f"/download/{TAG}/SHA256SUMS" in paths
    assert f"/download/{TAG}/neutrino-hub_9.9.9_amd64.deb" in paths


def test_a_pinned_version_comes_from_that_release_and_reads_no_latest(stand_ins):
    result, _asked = stand_ins(environment={"NEUTRINO_VERSION": "v9.9.8"})

    assert result.returncode == 0, result.stderr
    paths = [
        path
        for site in (stand_ins.first, stand_ins.second)
        for path, _ in site.requests
    ]
    assert "/latest.json" not in paths
    assert "/download/v9.9.8/neutrino-hub_9.9.9_amd64.deb" in paths
    assert not any(path.startswith(f"/download/{TAG}/") for path in paths)


def test_the_component_names_the_package(stand_ins):
    result, asked = stand_ins("agent")

    assert result.returncode == 0, result.stderr
    (install,) = _installs(asked)
    assert install.endswith("/neutrino-agent_9.9.9_amd64.deb")


@pytest.mark.parametrize(
    "os_release, machine, command, name",
    [
        ("fedora", "aarch64", "dnf install -y", "neutrino-hub-9.9.9-1.aarch64.rpm"),
        ("rocky", "x86_64", "dnf install -y", "neutrino-hub-9.9.9-1.x86_64.rpm"),
        (
            "ubuntu",
            "aarch64",
            "apt-get install -y -o DPkg::Lock::Timeout=300",
            "neutrino-hub_9.9.9_arm64.deb",
        ),
        (
            "arch",
            "x86_64",
            "pacman -U --noconfirm",
            "neutrino-hub-9.9.9-1-x86_64.pkg.tar.zst",
        ),
    ],
)
def test_each_linux_family_installs_its_own_package(
    stand_ins, os_release, machine, command, name
):
    result, asked = stand_ins(os_release=os_release, machine=machine)

    assert result.returncode == 0, result.stderr
    install = _installs(asked)[-1]
    assert install.startswith(command + " /")
    assert install.endswith("/" + name)


# EPEL's own steps on each RHEL-family system, CRB first.
EPEL_STEPS = {
    "rocky": ["dnf config-manager --set-enabled crb", "dnf install -y epel-release"],
    "almalinux": [
        "dnf config-manager --set-enabled crb",
        "dnf install -y epel-release",
    ],
    "rhel": [
        "subscription-manager repos --enable codeready-builder-for-rhel-9-x86_64-rpms",
        "dnf install -y "
        "https://dl.fedoraproject.org/pub/epel/epel-release-latest-9.noarch.rpm",
    ],
}


@pytest.mark.parametrize("os_release", ["arch", "manjaro", "endeavouros"])
@pytest.mark.parametrize("component", ["hub", "agent", "client"])
def test_the_arch_family_installs_each_package_from_its_own_file(
    stand_ins, os_release, component
):
    result, asked = stand_ins(component, os_release=os_release)

    assert result.returncode == 0, result.stderr
    install = _installs(asked)[-1]
    assert install.startswith("pacman -U --noconfirm /")
    assert install.endswith(f"/neutrino-{component}-9.9.9-1-x86_64.pkg.tar.zst")


@pytest.mark.parametrize("component", ["hub", "agent", "client"])
@pytest.mark.parametrize("os_release", ["rocky", "almalinux", "rhel"])
def test_the_rhel_family_enables_epel_before_the_package_under_the_one_sudo(
    stand_ins, os_release, component
):
    """xdotool of the agent and the client, and fail2ban and arp-scan of the
    hub, come from EPEL there."""
    result, asked = stand_ins(component, os_release=os_release)

    assert result.returncode == 0, result.stderr
    installs = _installs(asked)
    assert installs[:2] == EPEL_STEPS[os_release]
    assert installs[2].startswith("dnf install -y /")
    assert installs[2].endswith(f"/neutrino-{component}-9.9.9-1.x86_64.rpm")
    assert len(installs) == 3
    for step in EPEL_STEPS[os_release]:
        assert f"sudo {step}" in asked
    assert asked.count("sudo -v") == 1


def test_rhel_on_arm64_enables_the_code_ready_builder_of_its_machine(stand_ins):
    result, asked = stand_ins(os_release="rhel", machine="aarch64")

    assert result.returncode == 0, result.stderr
    assert _installs(asked)[0] == (
        "subscription-manager repos --enable codeready-builder-for-rhel-9-aarch64-rpms"
    )
    assert _installs(asked)[-1].endswith("/neutrino-hub-9.9.9-1.aarch64.rpm")


def test_root_enables_epel_without_sudo(stand_ins):
    result, asked = stand_ins(os_release="rocky", uid="0")

    assert result.returncode == 0, result.stderr
    assert _installs(asked)[:2] == EPEL_STEPS["rocky"]
    assert not any(line.startswith("sudo") for line in asked)


@pytest.mark.parametrize("refused", ["crb", "epel-release"])
def test_a_refused_epel_step_installs_nothing(stand_ins, refused):
    result, asked = stand_ins(
        os_release="rocky", environment={"FAKE_DNF_REFUSED": refused}
    )

    assert result.returncode == 1
    assert _said(result) == "EPEL could not be enabled; nothing was installed."
    assert not any(line.startswith("dnf install -y /") for line in asked)


@pytest.mark.parametrize(
    "os_release, machine",
    [("fedora", "x86_64"), ("ubuntu", "x86_64"), ("arch", "x86_64")],
)
def test_no_other_system_takes_an_epel_step(stand_ins, os_release, machine):
    result, asked = stand_ins(os_release=os_release, machine=machine)

    assert result.returncode == 0, result.stderr
    assert len(_installs(asked)) == 1
    assert not any(
        word in line
        for line in asked
        for word in ("epel", "crb", "subscription-manager")
    )


@pytest.mark.parametrize(
    "machine, name",
    [
        ("arm64", "neutrino-hub-9.9.9-macos-arm64.pkg"),
        ("x86_64", "neutrino-hub-9.9.9-macos-amd64.pkg"),
    ],
)
def test_a_mac_installs_the_pkg_of_its_machine(stand_ins, machine, name):
    result, asked = stand_ins(system="Darwin", machine=machine)

    assert result.returncode == 0, result.stderr
    (install,) = _installs(asked)
    assert install.startswith("installer -pkg /")
    assert install.endswith(f"/{name} -target /")


def test_without_a_terminal_the_hub_prints_the_wizard_address(stand_ins):
    address = "http://192.0.2.1:8080/?token=t0ken"
    result, asked = stand_ins(
        system="Darwin", machine="arm64", environment={"FAKE_ADDRESS": address}
    )

    assert result.stdout.strip().splitlines()[-1] == (
        f"Next, set the hub up in a browser at: {address}"
    )
    assert f"sudo -n {stand_ins.nhub} open --print" in asked
    assert not any(line.startswith("nhub setup") for line in asked)


def test_without_an_address_the_hub_says_how_to_open_the_wizard(stand_ins):
    result, _asked = stand_ins(system="Darwin", machine="arm64")

    assert result.stdout.strip().splitlines()[-1] == (
        "Next, set the hub up: sudo nhub open"
    )


def test_an_agent_prints_no_wizard_address(stand_ins):
    result, asked = stand_ins("agent")

    assert "Set the hub up" not in result.stdout
    assert not any(line.startswith("nhub") for line in asked)


def test_root_installs_without_sudo(stand_ins):
    result, asked = stand_ins(uid="0")

    assert result.returncode == 0, result.stderr
    assert not any(line.startswith("sudo") for line in asked)


def test_local_files_install_with_nothing_downloaded(stand_ins):
    result, asked = stand_ins(
        "client",
        system="Darwin",
        machine="x86_64",
        environment={"NEUTRINO_ASSET_DIR": str(stand_ins.served)},
    )

    assert result.returncode == 0, result.stderr
    assert stand_ins.first.requests == [] and stand_ins.second.requests == []
    (install,) = _installs(asked)
    assert f"{stand_ins.served}/neutrino-client-9.9.9-macos-amd64.pkg" in install


def test_local_files_need_no_release_site(stand_ins):
    result, _asked = stand_ins(
        "client",
        system="Darwin",
        machine="x86_64",
        sites=(),
        environment={"NEUTRINO_ASSET_DIR": str(stand_ins.served)},
    )

    assert result.returncode == 0, result.stderr


def test_a_download_prints_numbered_steps_and_what_the_test_measured(stand_ins):
    result, _asked = stand_ins(sites=(stand_ins.first,))

    lines = result.stdout.splitlines()
    name = "neutrino-hub_9.9.9_amd64.deb"
    host = re.escape(stand_ins.first.host)
    expected = [
        rf"\[1/6\] Finding the latest release \.+ v9\.9\.9 \({host}, \d+\.\d s\)",
        rf"\[2/6\] Reading SHA256SUMS \.+ {host}",
        r"\[3/6\] Testing the download sites \(2 s\)",
        rf"      {host} +\d+ KB/s|      {host} +[\d.]+ MB/s",
        rf"      Using {host}( \(fastest connection [\d.]+ [KM]B/s\))?",
        rf"\[4/6\] Downloading {re.escape(name)} \(0\.0 MB\) from {host}",
        r"      \[#{24}\] 100%  0\.0/0\.0 MB  .+  \d+ s",
        r"\[5/6\] Checking the file's SHA256 \.+ ok",
        rf"\[6/6\] Installing {re.escape(name)}",
        rf"Installed {re.escape(name)}",
    ]
    assert len(lines) >= len(expected), lines
    for pattern, line in zip(expected, lines):
        assert re.fullmatch(pattern, line), (pattern, line)


def test_the_dots_of_every_result_line_end_at_one_column(stand_ins):
    result, _asked = stand_ins()

    results = [
        line for line in result.stdout.splitlines() if re.search(r" \.{3,} ", line)
    ]
    assert len(results) == 3
    for line in results:
        assert line[:45].endswith("...") and line[45] == " ", line


def test_local_files_name_the_directory_they_came_from(stand_ins):
    result, _asked = stand_ins(
        "client",
        system="Darwin",
        machine="x86_64",
        environment={"NEUTRINO_ASSET_DIR": str(stand_ins.served)},
    )

    name = "neutrino-client-9.9.9-macos-amd64.pkg"
    lines = result.stdout.splitlines()
    assert re.fullmatch(
        rf"\[1/3\] Finding the package in {re.escape(str(stand_ins.served))} \.+ "
        f"{re.escape(name)}",
        lines[0],
    )
    assert re.fullmatch(r"\[2/3\] Checking the file's SHA256 \.+ ok", lines[1])
    assert lines[2:4] == [f"[3/3] Installing {name}", f"Installed {name}"]


def test_a_local_package_that_does_not_match_its_checksum_is_never_installed(
    stand_ins,
):
    (stand_ins.served / "neutrino-hub_9.9.9_amd64.deb").write_bytes(b"tampered")

    result, asked = stand_ins(environment={"NEUTRINO_ASSET_DIR": str(stand_ins.served)})

    assert result.returncode == 1
    assert _said(result) == (
        "neutrino-hub_9.9.9_amd64.deb does not match its SHA256SUMS line; "
        "nothing was installed."
    )
    assert _installs(asked) == []


@pytest.mark.parametrize(
    "arguments, options, said",
    [
        (
            (),
            {"machine": "armv7l"},
            "No Neutrino package is published for armv7l.",
        ),
        (
            (),
            {"os_release": "suse"},
            "No Neutrino package is published for this Linux distribution.",
        ),
        (
            (),
            {"os_release": "arch", "machine": "aarch64"},
            "No Neutrino hub package is published for arch on arm64.",
        ),
        (
            ("agent",),
            {"system": "Darwin", "machine": "arm64"},
            "The release publishes no Neutrino agent package for macos on arm64.",
        ),
        (
            ("router",),
            {},
            "Name hub, agent or client to install, not router.",
        ),
        (
            (),
            {"system": "FreeBSD"},
            "No Neutrino package is published for FreeBSD.",
        ),
    ],
)
def test_a_system_with_no_package_stops_with_one_sentence(
    stand_ins, arguments, options, said
):
    result, asked = stand_ins(*arguments, **options)

    assert result.returncode == 1
    assert _said(result) == said
    assert _installs(asked) == []


# --- the release sites ---


def test_a_checkout_names_no_site_and_stops_with_one_sentence(stand_ins):
    result, asked = stand_ins(sites=())

    assert result.returncode == 1
    assert _said(result) == (
        "This script names no release site; take it from a release, or set "
        "NEUTRINO_ASSET_DIR."
    )
    assert asked == []


def test_the_tree_s_script_names_the_sites_of_its_edition():
    """The GitHub checkout's script names none; the mainland tree's, which
    CNB serves, names the cn release site."""
    sites = (
        install_script_stamp.sites_text(RELATIVE, PACKAGING_RELEASE_SITES["cn"])
        if TREE_EDITION == "cn"
        else ""
    )

    assert f'\nRELEASE_SITES="{sites}"\n' in SCRIPT.read_text()


def test_the_tree_s_script_names_every_site_for_a_client_or_none():
    """The GitHub checkout's script names none; the mainland tree's names
    every site, as each release's scripts do."""
    sites = (
        install_script_stamp.sites_text(
            RELATIVE, PACKAGING_RELEASE_SITES["intl"] + PACKAGING_RELEASE_SITES["cn"]
        )
        if TREE_EDITION == "cn"
        else ""
    )

    assert f'\nCLIENT_RELEASE_SITES="{sites}"\n' in SCRIPT.read_text()


def test_the_fastest_site_serves_the_package(stand_ins):
    name = "neutrino-hub_9.9.9_amd64.deb"
    _publish(stand_ins.served, name, os.urandom(1536 * 1024))
    level_first_bytes(stand_ins.first, stand_ins.second)
    stand_ins.first.chunk_delay_s = 0.05

    result, _asked = stand_ins()

    assert result.returncode == 0, result.stderr
    assert stand_ins.first.downloads(name) == []
    assert stand_ins.second.downloads(name) == [""]
    assert _downloaded_from(result) == [stand_ins.second.host]


def test_a_site_s_speed_counts_its_wait_for_the_first_byte(stand_ins):
    """The test measures bytes over the whole time of each connection: the
    faster site's first byte comes 1 s late, the slower one's at once."""
    name = "neutrino-hub_9.9.9_amd64.deb"
    _publish(stand_ins.served, name, os.urandom(1536 * 1024))
    stand_ins.first.first_byte_delay_s = 1.0
    stand_ins.second.chunk_delay_s = 0.01

    result, _asked = stand_ins()

    assert result.returncode == 0, result.stderr
    assert stand_ins.first.downloads(name) == []
    assert stand_ins.second.downloads(name) == [""]
    assert _downloaded_from(result) == [stand_ins.second.host]


def test_the_test_takes_test_s_in_all_and_asks_no_probe(stand_ins):
    """A site that sends nothing is held by the test for TEST_S, two
    seconds here, and no 1 MiB probe is asked of any site."""
    name = "neutrino-hub_9.9.9_amd64.deb"
    stand_ins.first.is_hanging = True

    result, _asked = stand_ins(environment={"NEUTRINO_VERSION": TAG})

    assert result.returncode == 0, result.stderr
    tested = [
        asked for path, asked in stand_ins.first.requests if path.endswith("/" + name)
    ]
    assert sorted(tested) == ["bytes=0-4194303", "bytes=4194304-8388607"]
    assert max(stand_ins.first.held) < 2 + 1.5
    assert not any(
        asked.startswith("bytes=0-1048575")
        for site in (stand_ins.first, stand_ins.second)
        for _path, asked in site.requests
    )
    assert f"      {stand_ins.first.host} no answer" in result.stdout


def test_a_site_whose_redirect_times_out_is_late_and_tried_after_the_others(
    stand_ins,
):
    """A 302 followed by a target that sends nothing is curl's exit 28, which
    the test reads as late whatever status came before it."""
    stand_ins.first.is_redirecting_to_hold = True

    result, _asked = stand_ins(environment={"NEUTRINO_VERSION": TAG})

    assert result.returncode == 0, result.stderr
    assert f"      {stand_ins.first.host} no answer" in result.stdout
    assert "http_302" not in result.stdout
    assert _downloaded_from(result) == [stand_ins.second.host]


def test_a_stalled_download_resumes_on_the_next_site_where_it_stopped(stand_ins):
    name = "neutrino-hub_9.9.9_amd64.deb"
    data = os.urandom(3 * 1024 * 1024)
    _publish(stand_ins.served, name, data)
    stand_ins.first.stall_at = 2 * 1024 * 1024
    level_first_bytes(stand_ins.first, stand_ins.second)
    stand_ins.second.chunk_delay_s = 0.05

    result, asked = stand_ins()

    assert result.returncode == 0, result.stderr
    assert stand_ins.first.downloads(name) == [""]
    (resumed,) = stand_ins.second.downloads(name)
    offset = int(re.fullmatch(r"bytes=(\d+)-", resumed).group(1))
    assert offset >= 2 * 1024 * 1024
    assert _downloaded_from(result) == [stand_ins.first.host, stand_ins.second.host]
    (install,) = _installs(asked)
    assert install.endswith("/" + name)


def test_a_site_serving_other_bytes_is_dropped_and_the_next_serves(stand_ins):
    name = "neutrino-hub_9.9.9_amd64.deb"
    _publish(stand_ins.served, name, os.urandom(1536 * 1024))
    stand_ins.first.is_wrong = True
    level_first_bytes(stand_ins.first, stand_ins.second)
    stand_ins.second.chunk_delay_s = 0.05

    result, asked = stand_ins(environment={"NEUTRINO_VERSION": TAG})

    assert result.returncode == 0, result.stderr
    assert stand_ins.first.downloads(name) == [""]
    assert stand_ins.second.downloads(name) == [""]
    assert _downloaded_from(result) == [stand_ins.first.host, stand_ins.second.host]
    assert len(_installs(asked)) == 1


def test_a_site_missing_the_files_is_one_failed_source(stand_ins):
    stand_ins.first.is_missing = True

    result, asked = stand_ins()

    assert result.returncode == 0, result.stderr
    assert len(_installs(asked)) == 1


def test_a_site_nothing_listens_on_is_one_failed_source(stand_ins):
    result, asked = stand_ins(sites=(stand_ins.dead, stand_ins.second))

    assert result.returncode == 0, result.stderr
    assert len(_installs(asked)) == 1


def test_a_site_that_does_not_answer_in_time_is_tried_after_the_others(stand_ins):
    stand_ins.first.is_hanging = True
    name = "neutrino-hub_9.9.9_amd64.deb"

    result, _asked = stand_ins(environment={"NEUTRINO_VERSION": TAG})

    assert result.returncode == 0, result.stderr
    assert _downloaded_from(result) == [stand_ins.second.host]


def test_a_site_that_answers_a_range_with_the_whole_file_is_never_moved_to(
    stand_ins,
):
    name = "neutrino-hub_9.9.9_amd64.deb"
    _publish(stand_ins.served, name, os.urandom(3 * 1024 * 1024))
    stand_ins.first.stall_at = 2 * 1024 * 1024
    stand_ins.second.is_rangeless = True
    level_first_bytes(stand_ins.first, stand_ins.second)
    stand_ins.second.chunk_delay_s = 0.05

    result, asked = stand_ins(environment={"NEUTRINO_VERSION": TAG})

    assert result.returncode == 1
    assert _said(result) == (
        f"No release site served {name}: {stand_ins.first.host} (stalled), "
        f"{stand_ins.second.host} (http_200)."
    )
    assert _installs(asked) == []


def test_no_site_serving_the_package_stops_naming_each_site_and_why(stand_ins):
    name = "neutrino-hub_9.9.9_amd64.deb"
    (stand_ins.served / name).unlink()

    result, asked = stand_ins(sites=(stand_ins.first, stand_ins.dead))

    assert result.returncode == 1
    assert _said(result) == (
        f"No release site served {name}: {stand_ins.first.host} (http_404), "
        f"{stand_ins.dead_host} (unreachable)."
    )
    assert _installs(asked) == []


def test_every_site_serving_other_bytes_installs_nothing(stand_ins):
    stand_ins.first.is_wrong = True
    stand_ins.second.is_wrong = True
    name = "neutrino-hub_9.9.9_amd64.deb"

    result, asked = stand_ins(environment={"NEUTRINO_VERSION": TAG})

    assert result.returncode == 1
    hosts = sorted([stand_ins.first.host, stand_ins.second.host])
    said = _said(result)
    assert said.startswith(f"No release site served {name}: ")
    assert sorted(re.findall(r"(127\.0\.0\.1:\d+) \(digest_mismatch\)", said)) == hosts
    assert _installs(asked) == []


@pytest.mark.parametrize("fast_tag", ["v9.9.9", "v9.9.8"])
def test_the_latest_release_is_the_fastest_answer_that_names_a_tag(stand_ins, fast_tag):
    slow_tag = "v9.9.8" if fast_tag == "v9.9.9" else "v9.9.9"
    stand_ins.first.latest_text = json.dumps({"tag": slow_tag})
    stand_ins.first.latest_delay_s = 0.5
    stand_ins.second.latest_text = json.dumps({"tag": fast_tag})

    result, _asked = stand_ins()

    assert result.returncode == 0, result.stderr
    paths = [
        path
        for site in (stand_ins.first, stand_ins.second)
        for path, _ in site.requests
    ]
    assert f"/download/{fast_tag}/SHA256SUMS" in paths
    assert not any(path.startswith(f"/download/{slow_tag}/") for path in paths)


def test_a_site_that_does_not_answer_leaves_the_tag_to_the_others(stand_ins):
    stand_ins.first.is_hanging = True

    result, _asked = stand_ins()

    assert result.returncode == 0, result.stderr
    assert (f"/download/{TAG}/SHA256SUMS", "") in stand_ins.second.requests


def test_no_site_naming_the_latest_release_stops_naming_each_site(stand_ins):
    (stand_ins.served / "latest.json").write_text('{"version": "9.9.9"}')

    result, asked = stand_ins(sites=(stand_ins.first, stand_ins.dead))

    assert result.returncode == 1
    assert _said(result) == (
        "No release site named the latest release: "
        f"{stand_ins.first.host} (no_tag), {stand_ins.dead_host} (unreachable)."
    )
    assert _installs(asked) == []


# --- the edition ---


def test_the_script_names_the_edition_of_its_tree():
    edition = (SCRIPT.parents[2] / "EDITION").read_text().strip()

    assert f'\nEDITION="{edition}"\n' in SCRIPT.read_text()


@pytest.mark.parametrize(
    "os_release, system, machine, name",
    [
        ("ubuntu", "Linux", "x86_64", "neutrino-hub_9.9.9_amd64-cn.deb"),
        ("ubuntu", "Linux", "aarch64", "neutrino-hub_9.9.9_arm64-cn.deb"),
        ("fedora", "Linux", "x86_64", "neutrino-hub-9.9.9-1.x86_64-cn.rpm"),
        ("arch", "Linux", "x86_64", "neutrino-hub-9.9.9-1-x86_64-cn.pkg.tar.zst"),
        ("ubuntu", "Darwin", "x86_64", "neutrino-hub-9.9.9-macos-amd64-cn.pkg"),
    ],
)
def test_a_cn_script_takes_the_cn_package_of_the_same_release(
    stand_ins, os_release, system, machine, name
):
    result, asked = stand_ins(
        edition="cn", os_release=os_release, system=system, machine=machine
    )

    assert result.returncode == 0, result.stderr
    (install,) = _installs(asked)
    assert f"/{name}" in install


@pytest.mark.parametrize("edition", ["intl", "cn"])
@pytest.mark.parametrize(
    "os_release, system, machine, name",
    [
        ("fedora", "Linux", "x86_64", "neutrino-client-9.9.9-1.x86_64.rpm"),
        ("arch", "Linux", "x86_64", "neutrino-client-9.9.9-1-x86_64.pkg.tar.zst"),
        ("ubuntu", "Darwin", "x86_64", "neutrino-client-9.9.9-macos-amd64.pkg"),
    ],
)
def test_a_script_of_either_edition_takes_the_one_client_package(
    stand_ins, edition, os_release, system, machine, name
):
    result, asked = stand_ins(
        "client", edition=edition, os_release=os_release, system=system, machine=machine
    )

    assert result.returncode == 0, result.stderr
    (install,) = _installs(asked)
    assert f"/{name}" in install


def test_a_client_comes_from_the_client_s_sites(stand_ins):
    result, asked = stand_ins(
        "client",
        edition="cn",
        os_release="fedora",
        sites=(stand_ins.dead,),
        client_sites=(stand_ins.first, stand_ins.second),
    )

    assert result.returncode == 0, result.stderr
    (install,) = _installs(asked)
    assert install.endswith("/neutrino-client-9.9.9-1.x86_64.rpm")


def test_a_hub_comes_from_its_edition_s_sites_alone(stand_ins):
    result, asked = stand_ins(
        edition="cn",
        sites=(stand_ins.dead,),
        client_sites=(stand_ins.first, stand_ins.second),
    )

    assert result.returncode == 1
    assert _said(result) == (
        f"No release site named the latest release: {stand_ins.dead_host} "
        "(unreachable)."
    )
    assert _installs(asked) == []


def test_a_script_with_no_client_site_installs_no_client(stand_ins):
    result, asked = stand_ins("client", os_release="fedora", client_sites=())

    assert result.returncode == 1
    assert _said(result) == (
        "This script names no release site; take it from a release, or set "
        "NEUTRINO_ASSET_DIR."
    )
    assert asked == []


def test_an_intl_script_never_takes_a_cn_package(stand_ins):
    (stand_ins.served / "neutrino-hub_9.9.9_amd64.deb").unlink()
    _write_sums(stand_ins.served)

    result, asked = stand_ins()

    assert result.returncode == 1
    assert _said(result) == (
        "The release publishes no Neutrino hub package for deb on amd64."
    )
    assert _installs(asked) == []


@from_intl_tree
@pytest.mark.parametrize(
    ("edition", "host"),
    [("intl", "https://github.com/"), ("cn", "https://cnb.cool/")],
)
def test_a_release_build_stamps_the_edition_and_its_own_site_alone(edition, host):
    text = install_script_stamp.stamped_text(
        SCRIPT.read_text(),
        RELATIVE,
        edition=edition,
        sites=PACKAGING_RELEASE_SITES[edition],
    )

    assert f'\nEDITION="{edition}"\n' in text
    sites = " ".join(
        f"{site['files']} {site['latest']}" for site in PACKAGING_RELEASE_SITES[edition]
    )
    assert f'\nRELEASE_SITES="{sites}"\n' in text
    assert len(sites.split()) == 2
    assert all(address.startswith(host) for address in sites.split())
    every = install_script_stamp.sites_text(
        RELATIVE, PACKAGING_RELEASE_SITES["intl"] + PACKAGING_RELEASE_SITES["cn"]
    )
    assert f'\nCLIENT_RELEASE_SITES="{every}"\n' in text
    assert [address.split("/")[2] for address in every.split()] == [
        "github.com",
        "github.com",
        "cnb.cool",
        "cnb.cool",
    ]


@pytest.fixture(scope="module")
def mainland_tree(tmp_path_factory):
    """The mainland tree ``build_sources.py --edition cn --tree`` writes."""
    target = tmp_path_factory.mktemp("mainland") / "tree"
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT.parents[1] / "build" / "build_sources.py"),
            "--edition",
            "cn",
            "--tree",
            str(target),
        ],
        check=True,
        capture_output=True,
    )
    return target


@from_intl_tree
def test_the_mainland_tree_stamps_both_scripts_cn_with_the_cnb_site_alone(
    mainland_tree,
):
    install = mainland_tree / "packaging" / "install"
    shell = (install / "install.sh").read_text()
    powershell = (install / "install.ps1").read_text()
    sites = install_script_stamp.sites_text(RELATIVE, PACKAGING_RELEASE_SITES["cn"])

    assert '\nEDITION="cn"\n' in shell
    assert "\n$script:NeutrinoEdition = 'cn'\n" in powershell
    assert f'\nRELEASE_SITES="{sites}"\n' in shell
    assert sites.startswith("https://cnb.cool/")
    assert (
        "\n$script:NeutrinoReleaseSites = @(@{ Files = 'https://cnb.cool/"
        "iffi-X/neutrino/-/releases/download/{tag}/'; Latest = 'https://cnb.cool/"
        "iffi-X/neutrino/-/git/raw/main/latest.json' })\n"
    ) in powershell


@from_intl_tree
def test_the_mainland_script_installs_the_cn_package(stand_ins, mainland_tree):
    result, asked = stand_ins(
        edition=None, script=mainland_tree / "packaging" / "install" / "install.sh"
    )

    assert result.returncode == 0, result.stderr
    (install,) = _installs(asked)
    assert install.endswith("/neutrino-hub_9.9.9_amd64-cn.deb")


# --- one request for administrator rights ---


@pytest.mark.parametrize("component", ["hub", "agent", "client"])
@pytest.mark.parametrize(
    "system, machine, os_release",
    [
        ("Linux", "x86_64", "ubuntu"),
        ("Linux", "x86_64", "fedora"),
        ("Darwin", "arm64", "ubuntu"),
    ],
)
def test_a_run_asks_for_the_password_once_before_it_downloads(
    stand_ins, component, system, machine, os_release
):
    _publish_all(stand_ins.served)
    result, asked = stand_ins(
        component, system=system, machine=machine, os_release=os_release
    )

    assert result.returncode == 0, result.stderr
    assert asked[:2] == ["sudo -n true", "sudo -v"]
    assert asked.count("sudo -v") == 1
    assert result.stderr.count("asks for administrator rights once") == 1
    assert all(
        line.startswith(
            ("sudo -n", "sudo installer", "sudo env LC_ALL=C apt-get", "sudo dnf")
        )
        for line in asked[2:]
        if line.startswith("sudo")
    )


def test_root_is_asked_for_nothing(stand_ins):
    _result, asked = stand_ins("agent", uid="0")

    assert not any(line.startswith("sudo") for line in asked)


def test_a_refused_password_installs_nothing_and_downloads_nothing(stand_ins):
    result, asked = stand_ins(environment={"FAKE_SUDO_REFUSED": "1"})

    assert result.returncode == 1
    assert _said(result) == (
        "sudo did not grant administrator rights; nothing was installed."
    )
    assert asked == ["sudo -n true", "sudo -v"]


def test_a_system_with_no_package_asks_for_no_password(stand_ins):
    _result, asked = stand_ins(machine="armv7l")

    assert asked == []


@pytest.mark.parametrize(
    "component, uid, last",
    [
        (
            "agent",
            "1000",
            "Next, join this machine to a hub: sudo nagent join "
            "'<enrollment link from the hub's Agents page>'",
        ),
        (
            "agent",
            "0",
            "Next, join this machine to a hub: nagent join "
            "'<enrollment link from the hub's Agents page>'",
        ),
        (
            "client",
            "1000",
            "Next, join this computer to a hub: nclient hub join "
            "'<client link from the hub's Clients page>'",
        ),
    ],
)
def test_the_last_line_names_the_one_next_thing(stand_ins, component, uid, last):
    _publish_all(stand_ins.served)
    result, _asked = stand_ins(component, uid=uid)

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines()[-1] == last


def test_the_hub_set_up_on_a_terminal_asks_nothing_again(tmp_path, stand_ins):
    """With a terminal the script runs setup itself, under the ticket it took."""
    script = SCRIPT.read_text()
    assert '\n        $as_root "$nhub" setup </dev/tty\n' in script
    assert script.index("hold_root") < script.index('"$nhub" setup')


@pytest.mark.parametrize("component", ["hub", "agent"])
def test_an_account_sudo_lets_in_without_a_password_is_asked_nothing(
    stand_ins, component
):
    _publish_all(stand_ins.served)
    result, asked = stand_ins(component, environment={"FAKE_SUDO_FREE": "1"})

    assert result.returncode == 0, result.stderr
    assert asked[0] == "sudo -n true"
    assert "sudo -v" not in asked
    assert "administrator rights" not in result.stderr


def test_the_keeper_refreshes_the_ticket_the_way_both_kinds_of_account_may():
    """``sudo -v`` asks an account that is password-free through one entry
    alone; running a command refreshes a ticket and needs none."""
    script = SCRIPT.read_text()
    start = script.index("hold_root() {")
    keeper = script[start : script.index('echo "$!"', start)]

    assert "sudo -n true 2>/dev/null || exit 0" in keeper
    assert "sudo -n -v" not in keeper


@pytest.mark.parametrize(
    "system, machine, uid",
    [
        ("Linux", "x86_64", "1000"),
        ("Darwin", "arm64", "1000"),
        ("Linux", "x86_64", "0"),
    ],
)
def test_a_hub_already_set_up_is_upgraded_and_names_its_panel(
    stand_ins, system, machine, uid
):
    stand_ins.settings.write_text(SET_UP_SETTINGS)

    result, asked = stand_ins(
        system=system,
        machine=machine,
        uid=uid,
        environment={"FAKE_ADDRESS": "http://192.0.2.1:8080/"},
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines()[-1] == (
        "The hub was upgraded; its panel is at: http://192.0.2.1:8080/"
    )
    assert not any(" setup" in line for line in asked if "nhub" in line)


def test_a_hub_already_set_up_with_no_address_says_how_to_open_it(stand_ins):
    stand_ins.settings.write_text(SET_UP_SETTINGS)

    result, _asked = stand_ins()

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines()[-1] == (
        "The hub was upgraded; sudo nhub open opens its panel."
    )


def test_a_hub_with_the_example_settings_is_not_set_up(stand_ins):
    stand_ins.settings.write_text(FRESH_SETTINGS)
    address = "http://192.0.2.1:8080/?token=t0ken"

    result, _asked = stand_ins(environment={"FAKE_ADDRESS": address})

    assert result.stdout.strip().splitlines()[-1] == (
        f"Next, set the hub up in a browser at: {address}"
    )


def test_root_without_the_hubs_folder_on_its_path_reaches_nhub(stand_ins):
    """The fake nhub is on no PATH entry: only its whole name reaches it."""
    address = "http://192.0.2.1:8080/?token=t0ken"

    result, asked = stand_ins(uid="0", environment={"FAKE_ADDRESS": address})

    assert result.returncode == 0, result.stderr
    assert "nhub open --print" in asked
    assert result.stdout.strip().splitlines()[-1].endswith(address)


def test_the_script_names_the_hub_where_its_packages_put_it():
    from neutrino_hub.cli.password import PASSWORD_SETTINGS_FILE
    from neutrino_hub.platforms.constants import (
        PLATFORM_OS_DARWIN,
        PLATFORM_OS_LINUX,
        PLATFORM_ROOT_CONFIG,
        PLATFORM_ROOTS,
    )

    text = SCRIPT.read_text()
    linux = f"{PLATFORM_ROOTS[PLATFORM_OS_LINUX][PLATFORM_ROOT_CONFIG]}/{PASSWORD_SETTINGS_FILE}"
    darwin = f"{PLATFORM_ROOTS[PLATFORM_OS_DARWIN][PLATFORM_ROOT_CONFIG]}/{PASSWORD_SETTINGS_FILE}"
    assert f"\nHUB_SETTINGS_LINUX={linux}\n" in text
    assert f'\nHUB_SETTINGS_MACOS="{darwin}"\n' in text
    assert "\nHUB_COMMAND_LINUX=/usr/bin/nhub\n" in text
    assert "\nHUB_COMMAND_MACOS=/usr/local/bin/nhub\n" in text
    for line in text.splitlines():
        assert not re.search(r"\$as_root( \$\{as_root:\+-n\})? nhub ", line), line


def _publish_all(served):
    """Every component for a deb, an rpm and an Apple silicon Mac."""
    for component in ("hub", "agent", "client"):
        for name in (
            f"neutrino-{component}_9.9.9_amd64.deb",
            f"neutrino-{component}-9.9.9-1.x86_64.rpm",
            f"neutrino-{component}-9.9.9-macos-arm64.pkg",
        ):
            (served / name).write_bytes(name.encode())
    lines = []
    for path in sorted(served.iterdir()):
        if path.name == "SHA256SUMS":
            continue
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (served / "SHA256SUMS").write_text("\n".join(lines) + "\n")


# --- a machine that has joined is not told to join ---

BINDING = (
    '{\n  "gateway_url": "tcp://hub:8443",\n  "id": "d1",\n  "token": "t0k",'
    '\n  "hub_key": "k3y"\n}\n'
)
# What an agent of 0.5 left: a certificate fingerprint and no hub key.
BINDING_05 = (
    '{\n  "gateway_url": "https://hub:8443",\n  "id": "d1",\n  "token": "t0k",'
    '\n  "fingerprint": "AB:CD"\n}\n'
)


@pytest.mark.parametrize("system, machine", [("Linux", "x86_64"), ("Darwin", "arm64")])
def test_a_joined_machine_is_given_no_join_line(stand_ins, tmp_path, system, machine):
    _publish_all(stand_ins.served)
    (tmp_path / "agent.json").write_text(BINDING)

    result, asked = stand_ins("agent", system=system, machine=machine)

    assert result.returncode == 0, result.stderr
    assert "nagent join" not in result.stdout
    assert result.stdout.splitlines()[-1].startswith("Installed neutrino-agent")
    assert any("grep -Eq" in line for line in asked if line.startswith("sudo -n"))


def test_a_binding_without_its_token_is_no_binding(stand_ins, tmp_path):
    _publish_all(stand_ins.served)
    (tmp_path / "agent.json").write_text('{\n  "token": ""\n}\n')

    result, _asked = stand_ins("agent")

    assert (
        result.stdout.strip()
        .splitlines()[-1]
        .startswith("Next, join this machine to a hub: ")
    )


def test_a_binding_of_0_5_is_no_binding(stand_ins, tmp_path):
    _publish_all(stand_ins.served)
    (tmp_path / "agent.json").write_text(BINDING_05)

    result, _asked = stand_ins("agent")

    assert (
        result.stdout.strip()
        .splitlines()[-1]
        .startswith("Next, join this machine to a hub: ")
    )


def test_the_script_reads_the_binding_where_the_agent_writes_it():
    sys.path.insert(0, str(SCRIPT.parents[2] / "agent"))
    constants = "agent/neutrino_agent/constants.py"
    AGENT_CONFIG_NAME = _stated(constants, "AGENT_CONFIG_NAME")
    AGENT_DATA_DIR_DARWIN = _stated(constants, "AGENT_DATA_DIR_DARWIN")
    AGENT_DATA_DIR_POSIX = _stated(constants, "AGENT_DATA_DIR_POSIX")

    text = SCRIPT.read_text()
    linux = os.path.join(AGENT_DATA_DIR_POSIX, AGENT_CONFIG_NAME)
    darwin = os.path.join(AGENT_DATA_DIR_DARWIN, AGENT_CONFIG_NAME)
    assert f"\nAGENT_BINDING_LINUX={linux}\n" in text
    assert f'\nAGENT_BINDING_MACOS="{darwin}"\n' in text


# --- a person who has joined is not told to join ---

CLIENT_BINDINGS = (
    '{\n  "bindings": [{"id": "c1", "token": "t0k", "hub_key": "k3y",'
    ' "gateway_urls": ["tcp://hub:8443"]}],\n  "exit_hub_id": ""\n}\n'
)
# What a client of 0.5 left: a certificate fingerprint and no hub key.
CLIENT_BINDINGS_05 = (
    '{\n  "bindings": [{"id": "c1", "token": "t0k", "fingerprint": "AB:CD",'
    ' "urls": ["https://hub:8443"]}],\n  "exit_hub_id": ""\n}\n'
)
CLIENT_JOIN_LINE = (
    "Next, join this computer to a hub: nclient hub join "
    "'<client link from the hub's Clients page>'"
)
CLIENT_BINDINGS_PLACES = {
    "Linux": ".config/neutrino/client/client.json",
    "Darwin": "Library/Application Support/Neutrino/client/client.json",
}


def _bind_client(home, system, text=CLIENT_BINDINGS):
    bindings = home / CLIENT_BINDINGS_PLACES[system]
    bindings.parent.mkdir(parents=True, exist_ok=True)
    bindings.write_text(text)


@pytest.mark.parametrize("system, machine", [("Linux", "x86_64"), ("Darwin", "arm64")])
def test_a_person_who_has_joined_is_given_no_join_line(
    stand_ins, tmp_path, system, machine
):
    _publish_all(stand_ins.served)
    _bind_client(tmp_path, system)

    result, _asked = stand_ins("client", system=system, machine=machine)

    assert result.returncode == 0, result.stderr
    assert "nclient hub join" not in result.stdout


def test_a_client_binding_without_its_token_is_no_binding(stand_ins, tmp_path):
    _publish_all(stand_ins.served)
    _bind_client(tmp_path, "Linux", '{\n  "bindings": [{"token": ""}]\n}\n')

    result, _asked = stand_ins("client")

    assert result.stdout.strip().splitlines()[-1] == CLIENT_JOIN_LINE


def test_a_client_binding_of_0_5_is_no_binding(stand_ins, tmp_path):
    _publish_all(stand_ins.served)
    _bind_client(tmp_path, "Linux", CLIENT_BINDINGS_05)

    result, _asked = stand_ins("client")

    assert result.stdout.strip().splitlines()[-1] == CLIENT_JOIN_LINE


def test_the_bindings_are_read_where_xdg_config_home_puts_them(stand_ins, tmp_path):
    _publish_all(stand_ins.served)
    config = tmp_path / "elsewhere"
    (config / "neutrino/client").mkdir(parents=True)
    (config / "neutrino/client/client.json").write_text(CLIENT_BINDINGS)

    result, _asked = stand_ins("client", environment={"XDG_CONFIG_HOME": str(config)})

    assert "nclient hub join" not in result.stdout


@pytest.mark.parametrize("is_bound", [True, False])
def test_through_sudo_the_invoking_persons_own_bindings_decide(
    stand_ins, tmp_path, is_bound
):
    """Root's own home holds nothing; the person sudo names does or does not."""
    _publish_all(stand_ins.served)
    person = tmp_path / "alice"
    if is_bound:
        _bind_client(person, "Linux")

    result, _asked = stand_ins(
        "client",
        uid="0",
        environment={
            "SUDO_USER": "alice",
            "FAKE_SUDO_USER_NAME": "alice",
            "FAKE_SUDO_USER_HOME": str(person),
        },
    )

    assert result.returncode == 0, result.stderr
    if is_bound:
        assert "nclient hub join" not in result.stdout
    else:
        assert result.stdout.strip().splitlines()[-1] == CLIENT_JOIN_LINE


def _stated(relative, name):
    """A path constant as a module of the repository states it, read from its
    source, so the hub's tests need neither the agent nor the client
    installed; ``os.path.join`` of literals reads as their ``/`` join."""
    import ast

    source = (SCRIPT.parents[2] / relative).read_text()
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
            getattr(target, "id", "") == name for target in node.targets
        ):
            value = node.value
            if isinstance(value, ast.Call):
                return "/".join(ast.literal_eval(part) for part in value.args)
            return ast.literal_eval(value)
    raise AssertionError(f"{relative} states no {name}")


def test_the_script_reads_the_bindings_where_the_client_writes_them():
    client = "client/desktop/neutrino_client"
    CLIENT_CONFIG_FILE_NAME = _stated(
        f"{client}/constants.py", "CLIENT_CONFIG_FILE_NAME"
    )
    DARWIN_CONFIG_DIR = _stated(f"{client}/platforms/darwin.py", "DARWIN_CONFIG_DIR")
    CONFIG_DIR_NAME = _stated(f"{client}/platforms/linux.py", "CONFIG_DIR_NAME")

    text = SCRIPT.read_text()
    linux = f".config/{CONFIG_DIR_NAME}/{CLIENT_CONFIG_FILE_NAME}"
    darwin = f"{DARWIN_CONFIG_DIR}/{CLIENT_CONFIG_FILE_NAME}"
    assert f"\nCLIENT_BINDINGS_LINUX={linux}\n" in text
    assert f'\nCLIENT_BINDINGS_MACOS="{darwin}"\n' in text


# --- another program holding the package manager ---


def _holder(run, pid, comm, *words):
    """One process as the kernel shows it: its cut name and its command line."""
    directory = run.proc / str(pid)
    directory.mkdir(parents=True)
    (directory / "comm").write_text(comm + "\n")
    (directory / "cmdline").write_bytes(b"\0".join(words) + b"\0")


def _hold_dpkg(run, pid, lock=None):
    """One of apt's locks held by a process, as /proc/locks lists it."""
    inode = os.stat(run.dpkg_lock if lock is None else lock).st_ino
    run.locks.write_text(f"1: POSIX  ADVISORY  WRITE {pid} 08:01:{inode} 0 EOF\n")


def _later(seconds, action):
    """Run an action on a thread after a while, as a holder finishing."""
    timer = threading.Timer(seconds, action)
    timer.start()
    return timer


def test_an_install_waits_for_dpkg_s_holder_naming_it_whole(stand_ins):
    _holder(
        stand_ins,
        4242,
        "unattended-upgr",
        b"/usr/bin/python3",
        b"/usr/bin/unattended-upgrade",
        b"--download-only",
    )
    _hold_dpkg(stand_ins, 4242)
    released = _later(1.5, lambda: stand_ins.locks.write_text(""))

    result, asked = stand_ins("agent")
    released.join()

    assert result.returncode == 0, result.stderr
    waiting = [line for line in result.stdout.splitlines() if "Waiting" in line]
    assert waiting == [
        "Waiting up to 300 seconds for unattended-upgrade (process 4242) "
        "to finish with the package manager"
    ]
    (install,) = _installs(asked)
    assert install.startswith("apt-get install -y -o DPkg::Lock::Timeout=300 /")


def test_an_install_waits_for_apt_get_update_writing_the_package_lists(stand_ins):
    """A fresh machine's cloud-init runs apt-get update first: apt-get
    install on lists half written finds none of the package's
    dependencies."""
    _holder(stand_ins, 1646, "apt-get", b"/usr/bin/apt-get", b"--assume-yes", b"update")
    _hold_dpkg(stand_ins, 1646, stand_ins.lists_lock)
    released = _later(1.5, lambda: stand_ins.locks.write_text(""))

    result, asked = stand_ins("agent")
    released.join()

    assert result.returncode == 0, result.stderr
    assert (
        "Waiting up to 300 seconds for apt-get (process 1646) to finish with the "
        "package manager"
    ) in result.stdout.splitlines()
    assert len(_installs(asked)) == 1


def test_a_package_manager_held_past_the_wait_installs_nothing(stand_ins):
    _holder(stand_ins, 4242, "apt-get", b"apt-get", b"install", b"-y", b"x")
    _hold_dpkg(stand_ins, 4242)

    result, asked = stand_ins("agent", lock_wait_s=2)

    assert result.returncode == 1
    assert _said(result) == (
        "apt-get (process 4242) still holds the package manager after 2 seconds; "
        "nothing was installed. Run this script again once it has finished."
    )
    assert _installs(asked) == []


def test_an_install_waits_for_the_holder_of_dnf_s_own_lock(stand_ins):
    _holder(
        stand_ins,
        4343,
        "dnf-automatic",
        b"/usr/bin/python3",
        b"-s",
        b"/usr/bin/dnf-automatic",
        b"--timer",
    )
    stand_ins.dnf_lock.write_text("4343")
    released = _later(1.5, lambda: stand_ins.dnf_lock.unlink())

    result, asked = stand_ins("agent", os_release="rocky")
    released.join()

    assert result.returncode == 0, result.stderr
    waiting = [line for line in result.stdout.splitlines() if "Waiting" in line]
    assert waiting == [
        "Waiting up to 300 seconds for dnf-automatic (process 4343) "
        "to finish with the package manager"
    ]
    assert _installs(asked)[-1].startswith("dnf install -y /")


def test_an_install_waits_for_the_holder_of_dnf_s_download_lock(stand_ins, tmp_path):
    """The script's own list of dnf's lock files, under a root of the test's."""
    named = re.search(r'^DNF_LOCK_FILES="(.*)"$', SCRIPT.read_text(), re.M).group(1)
    root = tmp_path / "root"
    stand_ins.dnf_lock = " ".join(f"{root}{path}" for path in named.split())
    download_lock = root / "var/cache/dnf/download_lock.pid"
    download_lock.parent.mkdir(parents=True)
    _holder(stand_ins, 4343, "dnf", b"/usr/bin/python3", b"/usr/bin/dnf", b"upgrade")
    download_lock.write_text("4343")
    released = _later(1.5, download_lock.unlink)

    result, asked = stand_ins("agent", os_release="rocky")
    released.join()

    assert result.returncode == 0, result.stderr
    waiting = [line for line in result.stdout.splitlines() if "Waiting" in line]
    assert waiting == [
        "Waiting up to 300 seconds for dnf (process 4343) "
        "to finish with the package manager"
    ]
    assert _installs(asked)[-1].startswith("dnf install -y /")


def test_a_dnf_lock_file_of_an_ended_process_holds_nothing(stand_ins):
    stand_ins.dnf_lock.write_text("4343")

    result, _ = stand_ins("agent", os_release="fedora")

    assert result.returncode == 0, result.stderr
    assert "Waiting" not in result.stdout


def test_dnf_5_runs_again_while_another_transaction_holds_the_rpm_lock(
    stand_ins, tmp_path
):
    locked = tmp_path / "dnf_locked"
    locked.write_text("1\n2\n")

    result, asked = stand_ins(
        "agent", os_release="fedora", environment={"FAKE_DNF_LOCKED": str(locked)}
    )

    assert result.returncode == 0, result.stderr
    assert (
        "Waiting up to 300 seconds for another transaction to finish with the "
        "package manager"
    ) in result.stdout.splitlines()
    assert len([line for line in _installs(asked) if line.startswith("dnf")]) == 3


# --- cloud-init setting the machine up, and stale package lists ---

CLOUD_INIT_WAIT = (
    "Waiting up to 300 seconds for cloud-init to finish setting up this machine"
)
LISTS_UPDATE = "Updating the package lists to find the package's dependencies"


@pytest.mark.parametrize("os_release", ["ubuntu", "rocky"])
def test_an_install_waits_for_cloud_init_setting_the_machine_up(
    stand_ins, tmp_path, os_release
):
    """cloud-init runs the package manager with gaps between its runs: an
    install in a gap takes dpkg's lock and fails cloud-init's own."""
    running = tmp_path / "cloud_init_running"
    running.write_text("")
    finished = _later(4, running.unlink)

    result, asked = stand_ins(
        "agent",
        os_release=os_release,
        environment={"FAKE_CLOUD_INIT": str(running)},
    )
    finished.join()

    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert [line for line in lines if "Waiting" in line] == [CLOUD_INIT_WAIT]
    assert lines.index(CLOUD_INIT_WAIT) < lines.index(
        "[6/6] Installing neutrino-agent_9.9.9_amd64.deb"
        if os_release == "ubuntu"
        else "[6/6] Installing neutrino-agent-9.9.9-1.x86_64.rpm"
    )
    assert _installs(asked)
    assert not any("(cloud-init running)" in line for line in asked)


def test_cloud_init_still_running_past_the_wait_installs_nothing(stand_ins, tmp_path):
    running = tmp_path / "cloud_init_running"
    running.write_text("")

    result, asked = stand_ins(
        "agent", lock_wait_s=2, environment={"FAKE_CLOUD_INIT": str(running)}
    )
    running.unlink()

    assert result.returncode == 1
    assert _said(result) == (
        "cloud-init is still setting up this machine after 2 seconds; nothing was "
        "installed. Run this script again once it has finished."
    )
    assert _installs(asked) == []


def test_a_script_cloud_init_runs_waits_for_no_cloud_init(stand_ins, tmp_path):
    """A user-data script runs inside cloud-init, which waits for it."""
    running = tmp_path / "cloud_init_running"
    running.write_text("")

    result, asked = stand_ins(
        "agent",
        lock_wait_s=2,
        environment={"FAKE_CLOUD_INIT": str(running)},
        proc_dir="/proc",
        parent=(str(tmp_path / "bin" / "cloud-init"), "modules"),
    )

    assert result.returncode == 0, result.stderr
    assert "cloud-init" not in result.stdout
    assert len(_installs(asked)) == 1


@pytest.mark.parametrize(
    "said",
    [
        "The following packages have unmet dependencies:",
        " neutrino-agent : Depends: xdotool but it is not installable",
        "E: Package 'xdotool' has no installation candidate",
        "E: Unable to locate package xdotool",
        "E: Unable to fetch some archives, maybe run apt-get update or try with "
        "--fix-missing?",
    ],
)
def test_stale_package_lists_are_updated_once_and_the_install_runs_again(
    stand_ins, tmp_path, said
):
    """apt's words are matched in C, whatever the person's language."""
    fails = tmp_path / "apt_fails"
    fails.write_text(said + "\n")

    result, asked = stand_ins(
        "agent", environment={"FAKE_APT_FAILS": str(fails), "LANG": "zh_CN.UTF-8"}
    )

    assert result.returncode == 0, result.stderr
    assert LISTS_UPDATE in result.stdout.splitlines()
    assert [line.split(" -o ")[0] for line in _installs(asked)] == [
        "apt-get install -y",
        "apt-get update",
        "apt-get install -y",
    ]
    assert "Installed neutrino-agent_9.9.9_amd64.deb" in result.stdout


def test_lists_still_stale_after_the_update_fail_with_apt_s_code(stand_ins, tmp_path):
    fails = tmp_path / "apt_fails"
    fails.write_text("The following packages have unmet dependencies:\n" * 2)

    result, asked = stand_ins("agent", environment={"FAKE_APT_FAILS": str(fails)})

    assert result.returncode == 100
    assert [line.split(" -o ")[0] for line in _installs(asked)] == [
        "apt-get install -y",
        "apt-get update",
        "apt-get install -y",
    ]
    assert "Installed" not in result.stdout


@pytest.mark.parametrize(
    "said",
    [
        "error: failed to prepare transaction (could not satisfy dependencies)",
        ":: unable to satisfy dependency 'gtk3' required by neutrino-agent",
        "error: failed retrieving file 'gtk3-1.pkg.tar.zst' from a mirror : 404",
        "error: failed to commit transaction (failed to retrieve some files)",
    ],
)
def test_stale_pacman_lists_are_refreshed_once_in_any_language(
    stand_ins, tmp_path, said
):
    fails = tmp_path / "pacman_fails"
    fails.write_text(said + "\n")

    result, asked = stand_ins(
        "agent",
        os_release="arch",
        environment={"FAKE_PACMAN_FAILS": str(fails), "LANG": "zh_CN.UTF-8"},
    )

    assert result.returncode == 0, result.stderr
    assert LISTS_UPDATE in result.stdout.splitlines()
    assert [" ".join(line.split()[:3]) for line in _installs(asked)] == [
        "pacman -U --noconfirm",
        "pacman -Sy --noconfirm",
        "pacman -U --noconfirm",
    ]


def test_another_pacman_failure_refreshes_no_lists(stand_ins, tmp_path):
    fails = tmp_path / "pacman_fails"
    fails.write_text("error: failed to commit transaction (conflicting files)\n")

    result, asked = stand_ins(
        "agent", os_release="arch", environment={"FAKE_PACMAN_FAILS": str(fails)}
    )

    assert result.returncode == 1
    assert [" ".join(line.split()[:3]) for line in _installs(asked)] == [
        "pacman -U --noconfirm"
    ]
    assert LISTS_UPDATE not in result.stdout


@pytest.mark.parametrize("comm", ["pacman", "packagekitd", "pamac-daemon"])
def test_an_install_waits_for_a_process_that_holds_pacman_s_lock_file(stand_ins, comm):
    _holder(stand_ins, 4242, comm, f"/usr/bin/{comm}".encode(), b"-Syu")
    stand_ins.pacman_lock.write_text("")
    released = _later(1.5, lambda: shutil.rmtree(stand_ins.proc / "4242"))

    result, asked = stand_ins("agent", os_release="arch")
    released.join()

    assert result.returncode == 0, result.stderr
    assert (
        f"Waiting up to 300 seconds for {comm} (process 4242) to finish with the "
        "package manager"
    ) in result.stdout.splitlines()
    assert len(_installs(asked)) == 1


def test_a_pacman_lock_file_no_process_holds_is_removed(stand_ins):
    """A cut pacman run leaves the file behind, and pacman refuses at once."""
    stand_ins.pacman_lock.write_text("")

    result, asked = stand_ins("agent", os_release="arch")

    assert result.returncode == 0, result.stderr
    assert not stand_ins.pacman_lock.exists()
    assert "Waiting" not in result.stdout
    assert len(_installs(asked)) == 1


def test_pacman_s_lock_held_past_the_wait_installs_nothing(stand_ins):
    _holder(stand_ins, 4242, "pacman", b"pacman", b"-Syu")
    stand_ins.pacman_lock.write_text("")

    result, asked = stand_ins("agent", os_release="arch", lock_wait_s=2)

    assert result.returncode == 1
    assert _said(result) == (
        "pacman (process 4242) still holds the package manager after 2 seconds; "
        "nothing was installed. Run this script again once it has finished."
    )
    assert stand_ins.pacman_lock.exists()
    assert _installs(asked) == []


def test_another_apt_failure_updates_no_lists(stand_ins, tmp_path):
    fails = tmp_path / "apt_fails"
    fails.write_text("dpkg: error processing archive\n")

    result, asked = stand_ins("agent", environment={"FAKE_APT_FAILS": str(fails)})

    assert result.returncode == 100
    assert [line.split(" -o ")[0] for line in _installs(asked)] == [
        "apt-get install -y"
    ]
    assert LISTS_UPDATE not in result.stdout


# --- GitHub: the hosts file, the API, the ranges ---

DEB = "neutrino-hub_9.9.9_amd64.deb"
# Every test of the sites measures under this, so the download takes ranges.
EVERY_SPEED = "PARALLEL_BELOW=1000000000000; "


def _github(github, addresses="127.0.0.1 127.0.0.2"):
    """The script's GitHub settings pointed at a stand-in."""
    return (
        f'GITHUB_HOST="{github.host}"; GITHUB_API="{github.api}"; '
        f'GITHUB_FILE_HOSTS="{github.file_name}"; '
        f'HOSTS_FILE_NAME="{github.file_name}"; HOSTS_URL="{github.hosts_url}"; '
        f'GITHUB_FILE_ADDRESSES="{addresses}"; '
    )


def _starts(ranges):
    """The first byte of each range asked."""
    return [int(re.fullmatch(r"bytes=(\d+)-\d*", asked).group(1)) for asked in ranges]


def test_github_is_reached_through_the_hosts_file_s_addresses(stand_ins, github_site):
    """Its names resolve nowhere, so every answer came by the addresses the
    hosts file gave."""
    github = github_site()

    result, asked = stand_ins(sites=(github,), settings=_github(github))

    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert re.fullmatch(
        rf"\[1/7\] Reading GitHub's addresses \.+ 127\.0\.0\.1:{github.port} "
        r"\(\d+\.\d s\)",
        lines[0],
    )
    assert re.fullmatch(
        r"\[2/7\] Finding the latest release \.+ v9\.9\.9 "
        r"\((github|api)\.invalid, \d+\.\d s\)",
        lines[1],
    )
    assert re.fullmatch(r"\[3/7\] Reading SHA256SUMS \.+ GitHub", lines[2])
    assert re.fullmatch(
        r"      GitHub   \S+ [KM]B/s  \(link from (github|api)\.invalid, "
        r"1 of 3 addresses answered\)",
        lines[4],
    )
    assert any(path == "/hosts" for _h, path, *_rest in github.requests)
    assert {"github.invalid", "files.invalid"} <= {
        host.split(":")[0] for host, *_rest in github.requests
    }
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)


def test_without_the_hosts_file_github_is_reached_through_dns(stand_ins, github_site):
    github = github_site(is_resolvable=True)
    github.is_hosts_missing = True

    result, asked = stand_ins(sites=(github,), settings=_github(github))

    assert result.returncode == 0, result.stderr
    assert re.fullmatch(
        r"\[1/7\] Reading GitHub's addresses \.+ not reached, DNS is used",
        result.stdout.splitlines()[0],
    )
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)


def test_the_api_gives_the_signed_address_when_the_page_gives_none(
    stand_ins, github_site
):
    github = github_site()
    github.is_page_broken = True

    result, asked = stand_ins(sites=(github,), settings=_github(github))

    assert result.returncode == 0, result.stderr
    assert "v9.9.9 (api.invalid, " in result.stdout
    assert "(link from api.invalid, " in result.stdout
    assert any(
        path.startswith(f"/repos/{github.REPOSITORY}/releases/assets/")
        and accept == "application/octet-stream"
        for _host, path, _range, accept, _address in github.requests
    )
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)


def test_a_github_that_gives_no_signed_address_is_named_with_why(
    stand_ins, github_site
):
    github = github_site()
    github.is_page_broken = True
    github.is_api_broken = True

    result, asked = stand_ins(
        sites=(github,),
        settings=_github(github),
        environment={"NEUTRINO_VERSION": TAG},
    )

    assert result.returncode == 1
    assert _said(result) == (
        f"No release site served SHA256SUMS: {github.host} (timeout)."
    )
    assert _installs(asked) == []


def test_a_slow_test_takes_the_file_over_ranges_spread_over_the_addresses(
    stand_ins, github_site
):
    github = github_site(extra_addresses=("127.0.0.2", "127.0.0.3"))
    data = os.urandom(3 * 1024 * 1024)
    _publish(stand_ins.served, DEB, data)

    result, asked = stand_ins(
        sites=(github,),
        settings=_github(github, "127.0.0.2 127.0.0.3") + EVERY_SPEED,
    )

    assert result.returncode == 0, result.stderr
    assert "      Using GitHub, 16 connections (fastest connection " in result.stdout
    assert f"Downloading {DEB} (3.1 MB) from GitHub, 16 connections" in result.stdout
    ranges = [asked for asked in github.ranges(DEB) if asked not in SITE_TEST_RANGES]
    assert sorted(set(_starts(ranges))) == [index * 262144 for index in range(12)]
    used = {
        address
        for _host, path, asked, _accept, address in github.requests
        if path.startswith(f"/signed/{TAG}/{DEB}") and asked not in SITE_TEST_RANGES
    }
    assert len(used) >= 2
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)


def test_a_slow_connection_is_closed_and_its_range_goes_on_where_it_stopped(
    stand_ins, github_site
):
    github = github_site()
    _publish(stand_ins.served, DEB, os.urandom(3 * 1024 * 1024))
    github.slow_starts = {2 * 262144}

    result, asked = stand_ins(
        sites=(github,), settings=_github(github) + EVERY_SPEED + "LOOK_S=1; "
    )

    assert result.returncode == 0, result.stderr
    starts = _starts(
        asked for asked in github.ranges(DEB) if asked not in SITE_TEST_RANGES
    )
    assert 2 * 262144 in starts
    assert 2 * 262144 + 131072 in starts
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)


def test_a_refused_signed_address_is_asked_for_again(stand_ins, github_site):
    github = github_site()
    _publish(stand_ins.served, DEB, os.urandom(3 * 1024 * 1024))
    github.is_expiring = True

    result, asked = stand_ins(sites=(github,), settings=_github(github) + EVERY_SPEED)

    assert result.returncode == 0, result.stderr
    assert github.expired_below > 0
    assert github.signatures >= github.expired_below
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)


def test_a_site_sending_other_bytes_over_ranges_hands_the_file_to_the_next(
    stand_ins,
):
    _publish(stand_ins.served, DEB, os.urandom(1536 * 1024))
    stand_ins.first.is_wrong = True
    level_first_bytes(stand_ins.first, stand_ins.second)
    stand_ins.second.chunk_delay_s = 0.05

    result, asked = stand_ins(
        environment={"NEUTRINO_VERSION": TAG}, settings=EVERY_SPEED
    )

    assert result.returncode == 0, result.stderr
    assert f"      {stand_ins.first.host} sent other bytes" in result.stdout
    assert _downloaded_from(result) == [stand_ins.first.host, stand_ins.second.host]
    assert len(_starts(stand_ins.second.downloads(DEB))) == 6
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)


def test_a_site_answering_a_range_with_the_whole_file_stops_the_ranges(stand_ins):
    _publish(stand_ins.served, DEB, os.urandom(1536 * 1024))
    stand_ins.first.is_rangeless = True
    level_first_bytes(stand_ins.first, stand_ins.second)
    stand_ins.second.chunk_delay_s = 0.05

    result, asked = stand_ins(
        environment={"NEUTRINO_VERSION": TAG}, settings=EVERY_SPEED
    )

    assert result.returncode == 0, result.stderr
    assert f"      {stand_ins.first.host} stopped: http_200" in result.stdout
    assert _downloaded_from(result) == [stand_ins.first.host, stand_ins.second.host]
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)


# --- --uninstall ---

UNINSTALL_ORDER = ("client", "agent", "hub")


def _removals(asked):
    return [
        line
        for line in _installs(asked)
        if line.startswith(("apt-get remove", "dnf remove", "pacman -R"))
    ]


def test_uninstall_lists_every_package_and_removes_client_agent_hub_in_order(
    stand_ins,
):
    result, asked = stand_ins(
        "--uninstall", "--yes", environment={"FAKE_INSTALLED": "hub client agent"}
    )

    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert lines[0] == "Neutrino packages on this machine:"
    assert [line.split()[0] for line in lines[1:4]] == [
        f"neutrino-{component}" for component in UNINSTALL_ORDER
    ]
    assert "configuration and state stay" in lines[3]
    assert _removals(asked) == [
        f"apt-get remove -y -o DPkg::Lock::Timeout=300 neutrino-{component}"
        for component in UNINSTALL_ORDER
    ]
    assert [line for line in lines if line.startswith("[")] == [
        f"[{number}/3] Removing neutrino-{component}"
        for number, component in enumerate(UNINSTALL_ORDER, start=1)
    ]
    assert lines[-1] == "Removed neutrino-hub"
    assert asked[:2] == ["sudo -n true", "sudo -v"]
    assert asked.count("sudo -v") == 1
    assert stand_ins.first.requests == [] and stand_ins.second.requests == []


@pytest.mark.parametrize(
    "os_release, command",
    [
        ("ubuntu", "apt-get remove -y -o DPkg::Lock::Timeout=300"),
        ("rocky", "dnf remove -y"),
        ("arch", "pacman -R --noconfirm"),
    ],
)
def test_a_named_component_is_the_one_removed(stand_ins, os_release, command):
    result, asked = stand_ins(
        "--uninstall",
        "agent",
        "--yes",
        os_release=os_release,
        environment={"FAKE_INSTALLED": "hub agent client"},
    )

    assert result.returncode == 0, result.stderr
    assert _removals(asked) == [f"{command} neutrino-agent"]
    assert "neutrino-hub" not in result.stdout


@pytest.mark.parametrize(
    "arguments, installed, said",
    [
        (
            ("--uninstall",),
            "hub",
            "There is no terminal to answer on; nothing was removed. "
            "Run the script again with --yes.",
        ),
        (("--uninstall", "--yes"), "", "No Neutrino package is installed here."),
        (
            ("--uninstall", "agent", "--yes"),
            "hub",
            "The Neutrino agent is not installed here.",
        ),
        (
            ("--uninstall", "router"),
            "hub",
            "Name hub, agent or client to remove, not router.",
        ),
        (("--yes",), "hub", "--yes is an option of --uninstall."),
    ],
)
def test_an_uninstall_that_removes_nothing_says_why_in_one_sentence(
    stand_ins, arguments, installed, said
):
    result, asked = stand_ins(*arguments, environment={"FAKE_INSTALLED": installed})

    assert result.returncode == 1
    assert _said(result) == said
    assert asked == []


@pytest.mark.parametrize("answer, is_removed", [("y", True), ("n", False), ("", False)])
def test_the_question_is_answered_on_the_terminal(stand_ins, answer, is_removed):
    result, asked = stand_ins(
        "--uninstall",
        environment={"FAKE_INSTALLED": "client"},
        terminal_answer=answer,
    )

    assert "Remove them? [y/N]" in result.stdout
    if is_removed:
        assert result.returncode == 0, result.stdout
        assert _removals(asked) == [
            "apt-get remove -y -o DPkg::Lock::Timeout=300 neutrino-client"
        ]
    else:
        assert result.returncode == 1
        assert result.stdout.rstrip().endswith("Nothing was removed.")
        assert asked == []


def test_a_mac_removal_keeps_each_configuration(stand_ins, tmp_path):
    """The hub hands the network back with nhub reset network, as a Linux
    package's removal does, the agent removes itself, and the configuration
    of each stays."""
    root = tmp_path / "mac"
    hub_app = root / "Applications" / "Neutrino Hub.app"
    hub_tree = root / "hub" / "app"
    hub_config = root / "hub" / "config"
    hub_unit = root / "LaunchDaemons" / "com.neutrino.hub.plist"
    client_app = root / "Applications" / "Neutrino Client.app"
    client_unit = root / "LaunchDaemons" / "com.neutrino.client.daemon.plist"
    agent_tree = root / "agent"
    agent_command = root / "bin" / "nagent"
    for directory in (hub_app, hub_tree, hub_config, client_app, agent_tree / "app"):
        directory.mkdir(parents=True)
    hub_unit.parent.mkdir(parents=True)
    for path in (hub_unit, client_unit, hub_config / "settings.json"):
        path.write_text("")
    agent_command.parent.mkdir(parents=True)
    agent_command.write_text(RECORDER)
    agent_command.chmod(0o755)
    settings = (
        f'MACOS_HUB_APP="{hub_app}"; MACOS_HUB_TREE="{hub_tree}"; '
        f'MACOS_HUB_UNIT="{hub_unit}"; MACOS_CLIENT_APP="{client_app}"; '
        f'MACOS_CLIENT_UNITS="{root}/LaunchDaemons/com.neutrino.client.*.plist"; '
        f'MACOS_CLIENT_COMMAND="{root}/bin/nclient"; '
        f'MACOS_AGENT_TREE="{agent_tree}"; '
        f'MACOS_AGENT_COMMAND="{agent_command}"; '
    )

    result, asked = stand_ins(
        "--uninstall", "--yes", system="Darwin", machine="arm64", settings=settings
    )

    assert result.returncode == 0, result.stderr
    removals = [
        line
        for line in asked
        if not line.startswith("sudo")
        and line.split()[0] in ("nhub", "nagent", "launchctl", "pkgutil")
    ]
    assert removals == [
        "launchctl bootout system/com.neutrino.client.daemon",
        "pkgutil --forget com.neutrino.client",
        "nagent service uninstall --yes",
        "pkgutil --forget com.neutrino.agent",
        "nhub reset network --yes",
        "launchctl bootout system/com.neutrino.hub",
        "pkgutil --forget com.neutrino.hub",
    ]
    assert not any("reset all" in line for line in asked)
    for gone in (hub_app, hub_tree, hub_unit, client_app, client_unit):
        assert not gone.exists(), gone
    assert (hub_config / "settings.json").exists()
    assert agent_tree.exists()


def test_the_parallel_speed_is_compared_with_the_fastest_connection(
    stand_ins, github_site
):
    """Three addresses at about 1.3 MB/s each: the site's line sums them,
    and the fastest one alone, under 2 MB/s, chooses 16 connections."""
    github = github_site(extra_addresses=("127.0.0.2", "127.0.0.3"))
    github.chunk_delay_s = 0.05
    _publish(stand_ins.served, DEB, os.urandom(3 * 1024 * 1024))

    result, asked = stand_ins(
        sites=(github,),
        settings=_github(github, "127.0.0.2 127.0.0.3") + "PARALLEL_BELOW=2000000; ",
    )

    assert result.returncode == 0, result.stderr
    site = re.search(r"^      GitHub   ([\d.]+) MB/s", result.stdout, re.MULTILINE)
    fastest = re.search(
        r"^      Using GitHub, 16 connections \(fastest connection ([\d.]+) MB/s\)$",
        result.stdout,
        re.MULTILINE,
    )
    assert site and fastest, result.stdout
    assert float(site.group(1)) >= 2.0 > float(fastest.group(1))
    (install,) = _installs(asked)
    assert install.endswith("/" + DEB)
