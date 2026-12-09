"""What the release sites publish for this client: the newest version named by
``latest.json``, the digests ``SHA256SUMS`` lists, whether a release is newer
than the running client, and the one package of this machine a release holds,
matched as the install scripts match it."""

import json

import pytest

from neutrino_client.core import client_release

GITHUB = {
    "files": "https://github.com/iffiX/neutrino/releases/download/{tag}/",
    "latest": "https://github.com/iffiX/neutrino/releases/latest/download/latest.json",
}
CNB = {
    "files": "https://cnb.cool/iffi-X/neutrino/-/releases/download/{tag}/",
    "latest": "https://cnb.cool/iffi-X/neutrino/-/git/raw/main/latest.json",
}
DIGEST = "a" * 64
LISTING = {
    "neutrino-client_0.7.0_amd64.deb": "1" * 64,
    "neutrino-client_0.7.0_arm64.deb": "2" * 64,
    "neutrino-client-0.7.0-1.x86_64.rpm": "3" * 64,
    "neutrino-client-0.7.0-1.aarch64.rpm": "4" * 64,
    "neutrino-client-0.7.0-1-x86_64.pkg.tar.zst": "5" * 64,
    "neutrino-client-0.7.0-windows-amd64.msi": "6" * 64,
    "neutrino-client-0.7.0-macos-arm64.pkg": "7" * 64,
    "neutrino-client-0.7.0-macos-amd64.pkg": "8" * 64,
    "neutrino-client-0.7.0-android.apk": "9" * 64,
    "neutrino-agent_0.7.0_amd64.deb": "b" * 64,
    "neutrino-hub-0.7.0-macos-arm64.pkg": "c" * 64,
}
OLD_CN_LISTING = {
    "neutrino-client_0.6.4_amd64-cn.deb": "d" * 64,
    "neutrino-client-0.6.4-windows-amd64-cn.msi": "e" * 64,
}


def test_each_site_names_one_release_s_files_and_its_latest_json():
    assert client_release.release_addresses("0.7.0", (GITHUB, CNB)) == [
        "https://github.com/iffiX/neutrino/releases/download/v0.7.0",
        "https://cnb.cool/iffi-X/neutrino/-/releases/download/v0.7.0",
    ]
    assert client_release.latest_addresses((GITHUB, CNB)) == [
        GITHUB["latest"],
        CNB["latest"],
    ]


def test_a_checkout_names_no_site():
    assert client_release.release_addresses("0.7.0", ()) == []
    assert client_release.latest_addresses(()) == []
    assert client_release.latest_addresses(({"files": "x"}, "junk")) == []


def test_latest_json_names_the_version_of_its_tag():
    body = json.dumps({"tag": "v0.7.0", "version": "0.7.0"}).encode()

    assert client_release.latest_version(body) == "0.7.0"
    assert client_release.latest_version(b'{"tag": "v0.7.1"}') == "0.7.1"


@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        b"[]",
        b'{"version": "0.7.0"}',
        b'{"tag": "0.7.0"}',
        b'{"tag": "vlatest"}',
        b'{"tag": "v0.7.0", "version": "0.7.1"}',
    ],
)
def test_a_latest_json_that_names_no_release_is_refused(body):
    with pytest.raises(ValueError):
        client_release.latest_version(body)


def test_sha256sums_lists_each_file_s_digest():
    body = f"{DIGEST}  neutrino-client_0.7.0_amd64.deb\n\n{DIGEST} *latest.json\n"

    assert client_release.digest_listing(body.encode()) == {
        "neutrino-client_0.7.0_amd64.deb": DIGEST,
        "latest.json": DIGEST,
    }


@pytest.mark.parametrize("line", ["nothex  file", f"{DIGEST}", f"{DIGEST} a b"])
def test_a_line_that_is_no_digest_is_refused(line):
    with pytest.raises(ValueError):
        client_release.digest_listing(line.encode())


@pytest.mark.parametrize(
    ("current", "latest", "is_newer"),
    [
        ("0.6.4", "0.7.0", True),
        ("0.7.0", "0.7.1", True),
        ("0.7.0", "0.7.0", False),
        ("0.7.1", "0.7.0", False),
        ("0.7.0+dev", "0.8.0", False),
        ("garbled", "0.8.0", False),
        ("0.6.4", "garbled", False),
    ],
)
def test_a_release_is_newer_only_than_a_released_version_behind_it(
    current, latest, is_newer
):
    assert client_release.is_newer(current, latest) is is_newer


@pytest.mark.parametrize(
    ("machine", "kind"),
    [
        ({"os": "linux", "family": "debian", "arch": "amd64"}, "deb"),
        ({"os": "linux", "family": "rhel", "arch": "amd64"}, "rpm"),
        ({"os": "linux", "family": "arch", "arch": "amd64"}, "arch"),
        ({"os": "linux", "family": "", "arch": "amd64"}, ""),
        ({"os": "windows", "family": "", "arch": "amd64"}, "msi"),
        ({"os": "darwin", "family": "", "arch": "arm64"}, "macos"),
        ({"os": "freebsd", "family": "", "arch": "amd64"}, ""),
    ],
)
def test_the_kind_follows_the_system_and_the_linux_family(machine, kind):
    assert client_release.package_kind(machine) == kind


@pytest.mark.parametrize(
    ("kind", "arch", "name"),
    [
        ("deb", "amd64", "neutrino-client_0.7.0_amd64.deb"),
        ("deb", "arm64", "neutrino-client_0.7.0_arm64.deb"),
        ("rpm", "amd64", "neutrino-client-0.7.0-1.x86_64.rpm"),
        ("rpm", "arm64", "neutrino-client-0.7.0-1.aarch64.rpm"),
        ("arch", "amd64", "neutrino-client-0.7.0-1-x86_64.pkg.tar.zst"),
        ("msi", "amd64", "neutrino-client-0.7.0-windows-amd64.msi"),
        ("macos", "arm64", "neutrino-client-0.7.0-macos-arm64.pkg"),
        ("macos", "amd64", "neutrino-client-0.7.0-macos-amd64.pkg"),
    ],
)
def test_the_package_is_the_one_the_install_scripts_pick(kind, arch, name):
    assert client_release.find_package(LISTING, kind, arch) == (
        name,
        LISTING[name],
    )


@pytest.mark.parametrize(
    ("kind", "arch"),
    [("arch", "arm64"), ("msi", "arm64"), ("deb", "riscv64"), ("", "amd64")],
)
def test_a_machine_no_package_is_built_for_finds_none(kind, arch):
    assert client_release.find_package(LISTING, kind, arch) == ("", "")


def test_a_name_with_an_edition_is_no_client_package():
    assert client_release.find_package(OLD_CN_LISTING, "deb", "amd64") == ("", "")
    assert client_release.find_package(OLD_CN_LISTING, "msi", "amd64") == ("", "")
