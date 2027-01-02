"""Check every public host the product's source names against the allowed list.

    python3 packaging/ci/scan_hosts.py

Runs on: any machine with git and Python 3.9 or newer. The scan reads the
tracked files of the hub, the agent, the clients, the transport, the pages
Neutrino serves, the manifests, the third-party programs Neutrino builds and
the install scripts, tests left out. It takes the host of every URL literal
and every quoted host name, leaves out loopback, private and documentation
addresses, and compares the rest with ``scan_hosts_allowed.json`` beside
it, where each host names its row of the inventories in
skills/core-code-author/design/security/privacy.md and PRIVACY.md. It also
checks that the list holds every host PRIVACY.md names. A host found and
not listed, a row no inventory has, or a PRIVACY.md host missing from the
list fails the scan; a listed host the tree no longer names is printed.

Not pure: reads the working tree.
"""

import ipaddress
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
HOSTS_ALLOWED_PATH = Path(__file__).resolve().parent / "scan_hosts_allowed.json"
HOSTS_PRIVACY_PATH = REPO_ROOT / "PRIVACY.md"
# The tracked folders whose files a Neutrino program runs, serves or installs.
HOSTS_AREAS = (
    "hub/neutrino_hub/",
    "hub/frontend/src/",
    "agent/neutrino_agent/",
    "agent/sshserver/",
    "client/desktop/neutrino_client/",
    "client/desktop/frontend/",
    "client/android/app/src/main/",
    "client/android/engine/",
    "client/ios/Neutrino/",
    "transport/",
    "share_page/",
    "third_party/",
    "packaging/install/",
)
HOSTS_SKIPPED_FILE = re.compile(
    r"(_test\.go$|/tests?/|Tests/|/testdata/|\.(png|jpe?g|svg|ico|gif|webp|mp4|"
    r"woff2?|ttf|otf|bin|lock|icns|pdf|so|jar)$)"
)
HOSTS_URL = re.compile(r"\b(?:https?|wss?|tcp|udp)://([A-Za-z0-9.-]+)")
# A quoted host name: two labels or more, ending in one of these domains.
HOSTS_QUOTED = re.compile(r"""["']((?:[A-Za-z0-9-]+\.)+(?:com|net|org|cn|io))["']""")
HOSTS_PRIVACY_NAMED = re.compile(
    r"(?:https?://([A-Za-z0-9.-]+))|`((?:[A-Za-z0-9-]+\.)+(?:com|net|org|cn|io|dev))[/`]"
)
# The names reserved for documentation and private use (RFC 2606, 6761).
HOSTS_RESERVED = re.compile(
    r"(^|\.)(example|invalid|test|local|lan|internal|localhost|arpa)$"
    r"|(^|\.)example\.(com|org|net)$|^localhost$"
)
# The rows a listed host may name: the inventories of privacy.md, PRIVACY.md's
# install script, a link a person follows from a page, and a name no program
# contacts (an XML name space, a license's address).
HOSTS_ROWS = (
    "release lookup",
    "module versions",
    "model prices",
    "the exchange rate",
    "installing a module",
    "the ai gateway",
    "a virtual network",
    "a way to the hub from outside",
    "the proxy",
    "geodata",
    "an app share",
    "the install script",
    "a link a person follows",
    "not contacted",
)


def main() -> int:
    """Scan the tree and compare it with the list.

    Returns:
        The process exit status: 0 when every host is listed under a known
        row and the list holds PRIVACY.md's hosts.
    """
    allowed = json.loads(HOSTS_ALLOWED_PATH.read_text(encoding="utf-8"))
    found = scan_tree(REPO_ROOT)
    failures = []
    for host, files in sorted(found.items()):
        if host not in allowed:
            failures.append(f"{host}: not in the list, named in {', '.join(files[:3])}")
    for host, row in sorted(allowed.items()):
        if row not in HOSTS_ROWS:
            failures.append(f"{host}: row {row!r} is in no inventory")
    for host in sorted(privacy_hosts(HOSTS_PRIVACY_PATH.read_text(encoding="utf-8"))):
        if host not in allowed:
            failures.append(f"{host}: PRIVACY.md names it and the list does not")
    for host in sorted(set(allowed) - set(found)):
        print(f"note: {host} is listed and named nowhere in the tree")
    for failure in failures:
        print(failure)
    print(f"{len(found)} public hosts, {len(failures)} failures")
    return 1 if failures else 0


def scan_tree(root: Path) -> dict:
    """The public hosts the product's tracked files name.

    Args:
        root: The repository's root.

    Returns:
        Each host with the files that name it.
    """
    listed = subprocess.run(
        ["git", "ls-files", "-z", *HOSTS_AREAS],
        cwd=root,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    found: dict = {}
    for name in listed.split("\0"):
        if not name or HOSTS_SKIPPED_FILE.search(name):
            continue
        try:
            text = (root / name).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for host in hosts_in(text):
            found.setdefault(host, []).append(name)
    return found


def hosts_in(text: str) -> set:
    """The public hosts one file's text names. Pure.

    Args:
        text: The file's text.

    Returns:
        Each host in lower case, loopback, private and reserved names left out.
    """
    named = {match.group(1) for match in HOSTS_URL.finditer(text)}
    named |= {match.group(1) for match in HOSTS_QUOTED.finditer(text)}
    return {
        host.lower().rstrip(".")
        for host in named
        if is_public_host(host.lower().rstrip("."))
    }


def privacy_hosts(text: str) -> set:
    """The hosts PRIVACY.md names, as links or in code spans. Pure.

    Args:
        text: PRIVACY.md's text.

    Returns:
        Each host in lower case.
    """
    hosts = set()
    for match in HOSTS_PRIVACY_NAMED.finditer(text):
        host = (match.group(1) or match.group(2)).lower().rstrip(".")
        if is_public_host(host):
            hosts.add(host)
    return hosts


def is_public_host(host: str) -> bool:
    """Whether a host is a public name or address. Pure.

    Args:
        host: The host, in lower case.

    Returns:
        False for a name of one label, a reserved name, and a loopback,
        private, link-local or unspecified address.
    """
    if not host or "." not in host or HOSTS_RESERVED.search(host):
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return not host.replace(".", "").isdigit()
    return address.is_global


if __name__ == "__main__":
    sys.exit(main())
