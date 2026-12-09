"""What the release sites publish for this client, read from their files.

A release site holds every file of its releases under the names the
release gives them: ``latest.json`` names the newest release as
``{tag, version}``, and each release's ``SHA256SUMS`` lists the sha256 of
every file it holds. A tag's build stamps every release site into the
client's ``_version.py``, each ``{files, latest}``: ``files`` the address
of one tag's files with ``{tag}`` where the tag goes, ``latest`` the
address of the site's ``latest.json``; a checkout names none. The package
this machine takes from a release is the one ``install.sh`` and
``install.ps1`` match in ``SHA256SUMS``: the deb, the rpm or the Arch
package by the Linux family, the ``.msi`` on Windows and the ``.pkg`` on
macOS, of this machine's architecture; a client's names carry no
edition.

Pure.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import json
import re

from neutrino_client.constants import (
    CLIENT_UPDATE_CHECKSUMS_NAME,
    CLIENT_UPDATE_TAG_PREFIX,
)
from neutrino_client.core.version import parse_version

TAG_FIELD = "{tag}"
DIGEST_PATTERN = re.compile(r"^[0-9a-f]{64}$")
# The package kinds, by the system and the Linux family they install on.
KIND_DEB = "deb"
KIND_RPM = "rpm"
KIND_ARCH = "arch"
KIND_MSI = "msi"
KIND_MACOS = "macos"
FAMILY_KINDS = {"debian": KIND_DEB, "rhel": KIND_RPM, "arch": KIND_ARCH}
# The names each kind's package takes in a release, with any version, as the
# install scripts match them.
PACKAGE_PATTERNS = {
    KIND_DEB: r"neutrino-client_[0-9][^_ ]*_{arch}\.deb",
    KIND_RPM: r"neutrino-client-[0-9][^ ]*-1\.{rpm_arch}\.rpm",
    KIND_ARCH: r"neutrino-client-[0-9][^ ]*-1-x86_64\.pkg\.tar\.zst",
    KIND_MSI: r"neutrino-client-[0-9][^ ]*-windows-{arch}\.msi",
    KIND_MACOS: r"neutrino-client-[0-9][^ ]*-macos-{arch}\.pkg",
}
# How the rpm names each machine; the Arch package is built for x86-64 alone.
RPM_ARCHITECTURES = {"amd64": "x86_64", "arm64": "aarch64"}
ARCH_ARCHITECTURES = ("amd64",)


def release_addresses(version: str, sites) -> list:
    """Each site's address of one release's files.

    Args:
        version: The release's version, without the tag's prefix.
        sites: The stamped sites.

    Returns:
        One address per site that names one, in the stamp's order, with no
        trailing ``/``; empty for a checkout.
    """
    tag = CLIENT_UPDATE_TAG_PREFIX + version
    addresses = []
    for site in sites or ():
        files = str(site.get("files", "") or "") if isinstance(site, dict) else ""
        if TAG_FIELD in files:
            addresses.append(files.replace(TAG_FIELD, tag).rstrip("/"))
    return addresses


def latest_addresses(sites) -> list:
    """Each site's address of its ``latest.json``.

    Args:
        sites: The stamped sites.

    Returns:
        One address per site that names one, in the stamp's order; empty
        for a checkout.
    """
    addresses = []
    for site in sites or ():
        latest = str(site.get("latest", "") or "") if isinstance(site, dict) else ""
        if latest:
            addresses.append(latest)
    return addresses


def latest_version(body: bytes) -> str:
    """The version a ``latest.json`` names.

    Args:
        body: The file as a site served it.

    Returns:
        The version, the tag without its prefix.

    Raises:
        ValueError: If the file names no tag of the release's form, or a
            version other than its tag's.
    """
    try:
        named = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ValueError("latest.json is not JSON") from error
    tag = named.get("tag") if isinstance(named, dict) else None
    if not isinstance(tag, str) or not tag.startswith(CLIENT_UPDATE_TAG_PREFIX):
        raise ValueError("latest.json names no release tag")
    version = tag[len(CLIENT_UPDATE_TAG_PREFIX) :]
    if parse_version(version) is None:
        raise ValueError("latest.json names a tag that is no version")
    if str(named.get("version", version)) != version:
        raise ValueError("latest.json names a version other than its tag's")
    return version


def digest_listing(body: bytes) -> dict:
    """The digests a ``SHA256SUMS`` lists, by file name.

    Args:
        body: The file as a site served it.

    Returns:
        File name to its sha256 in hex.

    Raises:
        ValueError: If a line is not ``<sha256>  <file>``.
    """
    listing = {}
    for line in body.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2 or not DIGEST_PATTERN.match(parts[0]):
            raise ValueError(
                f"{CLIENT_UPDATE_CHECKSUMS_NAME} has a line that is no digest"
            )
        listing[parts[1].lstrip("*")] = parts[0]
    return listing


def is_newer(current: str, latest: str) -> bool:
    """Whether a release is newer than the client that runs.

    Args:
        current: This client's version.
        latest: The release's version.

    Returns:
        True when both parse and the release is ahead; a running version
        that ends in ``+dev`` or does not parse is never behind.
    """
    if "+dev" in (current or ""):
        return False
    running = parse_version(current)
    newest = parse_version(latest)
    return running is not None and newest is not None and newest > running


def package_kind(platform: dict) -> str:
    """The kind of package this machine installs.

    Args:
        platform: ``{os, family, arch}`` as the client reads them.

    Returns:
        ``deb``, ``rpm`` or ``arch`` on Linux by the family, ``msi`` on
        Windows, ``macos`` on macOS; empty for any other system or a Linux
        family no package is built for.
    """
    os_name = str(platform.get("os", "") or "")
    if os_name == "linux":
        return FAMILY_KINDS.get(str(platform.get("family", "") or ""), "")
    if os_name == "windows":
        return KIND_MSI
    if os_name == "darwin":
        return KIND_MACOS
    return ""


def package_pattern(kind: str, arch: str) -> "re.Pattern | None":
    """The name one kind of package takes in a release, as a whole match.

    Args:
        kind: The package's kind.
        arch: ``amd64`` or ``arm64``.

    Returns:
        The compiled pattern, or None where no such package is built.
    """
    template = PACKAGE_PATTERNS.get(kind)
    if template is None or arch not in RPM_ARCHITECTURES:
        return None
    if kind == KIND_ARCH and arch not in ARCH_ARCHITECTURES:
        return None
    if kind == KIND_MSI and arch != "amd64":
        return None
    return re.compile(
        template.format(arch=arch, rpm_arch=RPM_ARCHITECTURES[arch])
    )


def find_package(listing: dict, kind: str, arch: str) -> tuple:
    """The package of this machine among a release's files.

    Args:
        listing: ``SHA256SUMS`` as :func:`digest_listing` read it.
        kind: The package's kind.
        arch: ``amd64`` or ``arm64``.

    Returns:
        ``(name, sha256)`` of the first file whose whole name matches, or
        ``("", "")`` when the release holds none.
    """
    pattern = package_pattern(kind, arch)
    if pattern is None:
        return "", ""
    for name in sorted(listing):
        if pattern.fullmatch(name):
            return name, listing[name]
    return "", ""
