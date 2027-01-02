"""What every hub package carries beside the hub, with the downloads faked.

The pins are the hub modules' own tables; what is asserted is that each
system and machine a package is built for has one, that the Linux rows are
the files the Linux constants name, and which files the staging takes out
of each archive for each system.
"""

import io
import re
import shutil
import struct
import subprocess
import tarfile
import zipfile

import pytest

from neutrino_hub.modules.cliproxyapi.plugins import CLIPROXYAPI_PLUGINS
from shared import hub_assets

SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _zip(names):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as bundle:
        for name, payload in names.items():
            bundle.writestr(name, payload)
    return buffer.getvalue()


def _tarball(names):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as bundle:
        for name, payload in names.items():
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            bundle.addfile(info, io.BytesIO(payload))
    return buffer.getvalue()


def _archive(url):
    """What each upstream archive holds, shaped the way its release ships it."""
    exe = ".exe" if "windows" in url else ""
    if "Xray" in url:
        return _zip({f"xray{exe}": b"xray", "geoip.dat": b"db", "wintun.dll": b"x"})
    if "CLIProxyAPI" in url:
        names = {f"cli-proxy-api{exe}": b"gateway", "LICENSE": b"l"}
        return _zip(names) if url.endswith(".zip") else _tarball(names)
    if "netbird" in url:
        return _tarball({f"netbird{exe}": b"client", "LICENSE": b"l"})
    if "fatedier/frp" in url:
        top = url.rsplit("/", 1)[-1].removesuffix(".zip").removesuffix(".tar.gz")
        names = {
            f"{top}/frpc{exe}": b"frp client",
            f"{top}/frps{exe}": b"frp server",
            f"{top}/frpc.toml": b"t",
            f"{top}/LICENSE": b"l",
        }
        return _zip(names) if url.endswith(".zip") else _tarball(names)
    if "cloudflared" in url:
        if url.endswith(".tgz"):
            return _tarball({"cloudflared": b"tunnel client"})
        return b"tunnel client"
    if "tun2socks" in url:
        member = url.rsplit("/", 1)[-1].removesuffix(".zip")
        return _zip({f"{member}{exe}": b"tunnel", "README.md": b"r"})
    if "easytier" in url:
        top = url.rsplit("/", 1)[-1].rsplit("-v", 1)[0]
        return _zip(
            {
                f"{top}/easytier-core{exe}": b"engine",
                f"{top}/easytier-cli{exe}": b"cli",
                f"{top}/easytier-web{exe}": b"console",
                f"{top}/wintun.dll": b"tun",
                f"{top}/Packet.dll": b"npcap",
            }
        )
    return b"database"


@pytest.fixture(autouse=True)
def go_programs(monkeypatch, tmp_path):
    """The release's Go programs, built for every target under a dist/go of the test's."""
    directory = tmp_path / "dist_go"
    for os_name in ("linux", "darwin", "windows"):
        for machine in ("amd64", "arm64"):
            target = directory / f"{os_name}-{machine}"
            target.mkdir(parents=True)
            suffix = ".exe" if os_name == "windows" else ""
            (target / f"neutrino_transport{suffix}").write_bytes(b"transport")
            for name in ("tailscaled", "tailscale"):
                (target / f"{name}{suffix}").write_bytes(name.encode())
            for name in hub_assets.plugin_names(os_name):
                (target / "plugins").mkdir(exist_ok=True)
                (target / "plugins" / name).write_bytes(b"plugin " + name.encode())
    monkeypatch.setattr(hub_assets, "HUB_ASSET_GO_DIR", directory)
    return directory


STRIP_SYMBOLS = hub_assets.strip_symbols


@pytest.fixture(autouse=True)
def stripped(monkeypatch):
    """The programs the staging strips, recorded instead of stripped."""
    calls = []

    def strip_symbols(path, os_name):
        calls.append((path.name, os_name))

    monkeypatch.setattr(hub_assets, "strip_symbols", strip_symbols)
    return calls


@pytest.fixture
def fetched(monkeypatch):
    """Every pinned download answered locally; the URLs asked for, in order."""
    asked = []

    def fetch(url, digest, what):
        asked.append(url)
        assert SHA256.match(digest)
        return _archive(url)

    monkeypatch.setattr(hub_assets, "fetch", fetch)
    return asked


# The programs of a left-out feature, by that feature.
PROGRAM_FEATURES = {"xray": "proxy", "tun2socks": "proxy"}


@pytest.mark.parametrize(
    "program",
    [
        pytest.param(
            program,
            marks=(
                [pytest.mark.feature(PROGRAM_FEATURES[program])]
                if program in PROGRAM_FEATURES
                else []
            ),
        )
        for program in sorted(hub_assets.HUB_ASSET_PROGRAMS)
    ],
)
def test_every_system_a_hub_is_built_for_has_a_pin(program):
    systems = hub_assets.HUB_ASSET_SYSTEMS.get(program, ("linux", "darwin", "windows"))
    for os_name, machine in (
        ("linux", "amd64"),
        ("linux", "arm64"),
        ("darwin", "amd64"),
        ("darwin", "arm64"),
        ("windows", "amd64"),
    ):
        if os_name not in systems:
            continue
        url, digest = hub_assets.pinned(program, os_name, machine)

        assert url.startswith("https://github.com/")
        assert SHA256.match(digest)


@pytest.mark.feature("proxy")
def test_the_linux_rows_are_the_files_the_linux_constants_name():
    """A Linux package carries what the panel reports and a checkout fetches."""
    from neutrino_hub.modules.easytier import constants as easytier
    from neutrino_hub.modules.netbird import constants as netbird
    from neutrino_hub.modules.xray import constants as xray
    from neutrino_hub.modules.cliproxyapi import constants as cliproxyapi

    for machine in ("amd64", "arm64"):
        assert hub_assets.pinned("xray", "linux", machine) == (
            xray.XRAY_DOWNLOAD_URL.format(
                version=xray.XRAY_VERSION,
                asset_arch=xray.XRAY_ASSET_ARCHITECTURES[machine],
            ),
            xray.XRAY_SHA256[machine],
        )
        assert hub_assets.pinned("netbird", "linux", machine) == (
            netbird.NETBIRD_DOWNLOAD_URL.format(
                version=netbird.NETBIRD_VERSION,
                asset_arch=netbird.NETBIRD_ASSET_ARCHITECTURES[machine],
            ),
            netbird.NETBIRD_SHA256[machine],
        )
        assert hub_assets.pinned("easytier", "linux", machine) == (
            easytier.EASYTIER_DOWNLOAD_URL.format(
                version=easytier.EASYTIER_VERSION,
                asset_arch=easytier.EASYTIER_ASSET_ARCHITECTURES[machine],
            ),
            easytier.EASYTIER_SHA256[machine],
        )
        url, _digest = hub_assets.pinned("cliproxyapi", "linux", machine)
        assert url == cliproxyapi.CLIPROXYAPI_DOWNLOAD_URL.format(
            version=cliproxyapi.CLIPROXYAPI_VERSION,
            asset_arch=cliproxyapi.CLIPROXYAPI_ASSET_ARCHITECTURES[machine],
        )


@pytest.mark.feature("proxy")
def test_every_asset_that_names_a_version_names_its_own():
    """xray's, tun2socks's and cloudflared's assets name no version; every
    other release names its own."""
    for program in ("cliproxyapi", "netbird", "easytier", "frp"):
        module, prefix, _files = hub_assets.HUB_ASSET_PROGRAMS[program]
        version, assets = hub_assets._runtime(
            module, f"{prefix}_VERSION", f"{prefix}_ASSETS"
        )
        for name, _digest in assets.values():
            assert version in name, (program, name)


def test_a_system_nothing_is_pinned_for_stops_the_build():
    with pytest.raises(SystemExit) as refused:
        hub_assets.pinned("netbird", "windows", "arm64")

    assert "windows amd64" in str(refused.value)


@pytest.mark.feature("proxy")
def test_linux_takes_its_programs_and_the_plugins_and_nothing_beside_them(
    tmp_path, fetched
):
    written = hub_assets.stage_programs(tmp_path, "linux", "amd64")

    assert sorted(path.name for path in written) == [
        "cli-proxy-api",
        "cloudflared",
        "easytier-cli",
        "easytier-core",
        "frpc",
        "netbird",
        "neutrino-incremental.so",
        "neutrino_transport",
        "tailscale",
        "tailscaled",
        "xray",
    ]
    assert (tmp_path / "neutrino_transport").read_bytes() == b"transport"
    assert (tmp_path / "tailscaled").read_bytes() == b"tailscaled"
    assert (tmp_path / "easytier-core").read_bytes() == b"engine"
    assert (tmp_path / "frpc").read_bytes() == b"frp client"
    assert (tmp_path / "cloudflared").read_bytes() == b"tunnel client"
    assert (tmp_path / "cloudflared").stat().st_mode & 0o777 == 0o755
    assert (tmp_path / "xray").stat().st_mode & 0o777 == 0o755
    assert not (tmp_path / "easytier-web").exists()
    assert not (tmp_path / "frps").exists()
    assert not (tmp_path / "frpc.toml").exists()
    assert not (tmp_path / "geoip.dat").exists()
    assert any("easytier-linux-x86_64" in url for url in fetched)


@pytest.mark.parametrize(
    ("os_name", "machine"),
    [
        ("linux", "amd64"),
        ("linux", "arm64"),
        ("darwin", "amd64"),
        ("darwin", "arm64"),
        ("windows", "amd64"),
    ],
)
def test_every_plugin_of_the_table_lies_in_a_folder_the_gateway_writes_nothing_in(
    tmp_path, os_name, machine
):
    """The empty file takes the name of the folder the gateway would make for
    its copies of the libraries."""
    written = hub_assets.stage_gateway_plugins(tmp_path, os_name, machine)

    folder = tmp_path / "plugins"
    assert [path.name for path in written] == [
        plugin.library(os_name) for plugin in CLIPROXYAPI_PLUGINS
    ]
    assert sorted(path.name for path in folder.iterdir()) == sorted(
        [".shadow", *(path.name for path in written)]
    )
    assert (folder / ".shadow").read_bytes() == b""
    for path in written:
        assert path.read_bytes() == b"plugin " + path.name.encode()
        assert path.stat().st_mode & 0o777 == 0o755


def test_a_plugin_that_was_not_built_stops_the_package(tmp_path, go_programs):
    (go_programs / "linux-amd64" / "plugins" / "neutrino-incremental.so").unlink()

    with pytest.raises(SystemExit, match="build_gateway_plugin.py"):
        hub_assets.stage_gateway_plugins(tmp_path, "linux", "amd64")


@pytest.mark.feature("proxy")
def test_an_intel_mac_takes_the_x86_64_builds(tmp_path, fetched):
    hub_assets.stage_programs(tmp_path, "darwin", "amd64")

    assert fetched == [
        "https://github.com/XTLS/Xray-core/releases/download/"
        "v26.3.27/Xray-macos-64.zip",
        "https://github.com/router-for-me/CLIProxyAPI/releases/download/"
        "v8.1.43/CLIProxyAPI_8.1.43_darwin_amd64.tar.gz",
        "https://github.com/netbirdio/netbird/releases/download/"
        "v0.78.1/netbird_0.78.1_darwin_amd64.tar.gz",
        "https://github.com/EasyTier/EasyTier/releases/download/"
        "v2.6.4/easytier-macos-x86_64-v2.6.4.zip",
        "https://github.com/fatedier/frp/releases/download/"
        "v0.71.1/frp_0.71.1_darwin_amd64.tar.gz",
        "https://github.com/cloudflare/cloudflared/releases/download/"
        "2026.12.2/cloudflared-darwin-amd64.tgz",
        "https://github.com/xjasonlyu/tun2socks/releases/download/"
        "v2.7.0/tun2socks-darwin-amd64.zip",
    ]
    assert (tmp_path / "netbird").read_bytes() == b"client"
    assert (tmp_path / "cloudflared").read_bytes() == b"tunnel client"


@pytest.mark.feature("proxy")
@pytest.mark.parametrize("machine", ["amd64", "arm64"])
def test_a_mac_takes_tun2socks_under_its_plain_name(tmp_path, fetched, machine):
    """The archive names the program after the system and machine; the
    package carries it as ``tun2socks``, the name the start line uses."""
    written = hub_assets.stage_programs(tmp_path, "darwin", machine)

    assert (tmp_path / "tun2socks").read_bytes() == b"tunnel"
    assert (tmp_path / "tun2socks").stat().st_mode & 0o777 == 0o755
    assert not (tmp_path / f"tun2socks-darwin-{machine}").exists()
    assert not (tmp_path / "README.md").exists()
    assert [path.name for path in written] == hub_assets.carried_names("darwin")


def test_the_tun2socks_pins_are_the_packaging_s_own():
    from shared import constants

    for (os_name, machine), (
        asset,
        digest,
    ) in constants.PACKAGING_TUN2SOCKS_ASSETS.items():
        assert hub_assets.pinned("tun2socks", os_name, machine) == (
            constants.PACKAGING_TUN2SOCKS_RELEASE_URL.format(
                version=constants.PACKAGING_TUN2SOCKS_VERSION, asset=asset
            ),
            digest,
        )
    assert hub_assets.pinned_version("tun2socks") == (
        constants.PACKAGING_TUN2SOCKS_VERSION
    )
    assert sorted(constants.PACKAGING_TUN2SOCKS_ASSETS) == [
        ("darwin", "amd64"),
        ("darwin", "arm64"),
        ("windows", "amd64"),
    ]


@pytest.mark.feature("proxy")
def test_windows_takes_the_executables_and_easytiers_tun_driver(tmp_path, fetched):
    """wintun.dll comes out of EasyTier's archive, never xray's, and Npcap's
    Packet.dll stays behind."""
    written = hub_assets.stage_programs(tmp_path, "windows", "amd64")

    assert [path.name for path in written] == hub_assets.carried_names("windows")
    assert hub_assets.carried_names("windows") == [
        "xray.exe",
        "cli-proxy-api.exe",
        "netbird.exe",
        "easytier-core.exe",
        "easytier-cli.exe",
        "wintun.dll",
        "frpc.exe",
        "cloudflared.exe",
        "tun2socks.exe",
        "neutrino_transport.exe",
        "tailscaled.exe",
        "tailscale.exe",
        "neutrino-incremental.dll",
    ]
    assert (tmp_path / "wintun.dll").read_bytes() == b"tun"
    assert (tmp_path / "frpc.exe").read_bytes() == b"frp client"
    assert (tmp_path / "cloudflared.exe").read_bytes() == b"tunnel client"
    assert not (tmp_path / "frps.exe").exists()
    assert (tmp_path / "tun2socks.exe").read_bytes() == b"tunnel"
    assert not (tmp_path / "Packet.dll").exists()


@pytest.mark.feature("proxy")
def test_an_archive_without_the_program_stops_the_build(tmp_path, monkeypatch):
    monkeypatch.setattr(
        hub_assets, "fetch", lambda url, digest, what: _zip({"README.md": b""})
    )

    with pytest.raises(SystemExit) as refused:
        hub_assets.stage_programs(tmp_path, "darwin", "arm64")

    assert "carries no xray" in str(refused.value)


@pytest.mark.feature("proxy")
def test_the_databases_are_the_pinned_pair(tmp_path, fetched):
    written = hub_assets.stage_geodata(tmp_path)

    assert sorted(path.name for path in written) == ["geoip.dat", "geosite.dat"]
    assert (tmp_path / "geoip.dat").stat().st_mode & 0o777 == 0o644


def test_a_download_that_is_not_what_was_pinned_stops_the_build(monkeypatch):
    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *details):
            return False

        def read(self):
            return b"something else"

    monkeypatch.setattr(
        hub_assets.download.urllib.request, "urlopen", lambda *a, **k: Response()
    )

    with pytest.raises(SystemExit) as refused:
        hub_assets.fetch("https://example.invalid/netbird.tar.gz", "0" * 64, "netbird")

    assert "not the pinned" in str(refused.value)


def test_fetch_tries_again_after_a_network_error_and_gives_up_after_the_last(
    monkeypatch,
):
    payload = b"the pinned bytes"
    calls = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *details):
            return False

        def read(self):
            return payload

    def urlopen(url, timeout):
        calls.append(url)
        if len(calls) < 3:
            raise TimeoutError("timed out")
        return Response()

    monkeypatch.setattr(hub_assets.download.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(hub_assets.download.time, "sleep", lambda s: None)
    digest = hub_assets.hashlib.sha256(payload).hexdigest()

    assert hub_assets.fetch("https://example.invalid/a.dat", digest, "a") == payload
    assert len(calls) == 3

    def failing(url, timeout):
        raise TimeoutError("timed out")

    monkeypatch.setattr(hub_assets.download.urllib.request, "urlopen", failing)
    with pytest.raises(TimeoutError):
        hub_assets.fetch("https://example.invalid/a.dat", digest, "a")


@pytest.fixture
def mainland_tree(tmp_path, monkeypatch):
    """A hub tree holding the modules the mainland edition keeps, and not
    xray, NetBird or the proxy TUN."""
    for module in ("cliproxyapi", "easytier", "frp"):
        directory = tmp_path / "hub" / "neutrino_hub" / "modules" / module
        directory.mkdir(parents=True)
        (directory / "constants.py").write_text("")
    monkeypatch.setattr(hub_assets, "HUB_ROOT", tmp_path / "hub")


@pytest.mark.parametrize("os_name", ["linux", "darwin", "windows"])
def test_a_program_whose_module_the_tree_lacks_is_not_carried(
    tmp_path, fetched, mainland_tree, os_name
):
    binaries = tmp_path / "bin"

    written = hub_assets.stage_programs(binaries, os_name, "amd64")

    names = sorted(path.name.removesuffix(".exe") for path in written)
    assert names == sorted(
        [
            "cli-proxy-api",
            "easytier-cli",
            "easytier-core",
            "frpc",
            "neutrino_transport",
            "tailscale",
            "tailscaled",
        ]
        + (["wintun.dll"] if os_name == "windows" else [])
        + hub_assets.plugin_names(os_name)
    )
    assert not any(
        "Xray" in url or "netbird" in url or "tun2socks" in url for url in fetched
    )
    assert sorted(hub_assets.carried_names(os_name)) == sorted(
        path.name for path in written
    )


@pytest.mark.parametrize("os_name", ["linux", "darwin", "windows"])
def test_every_hub_package_carries_frpc_and_its_licence(os_name):
    exe = ".exe" if os_name == "windows" else ""

    assert f"frpc{exe}" in hub_assets.carried_names(os_name)
    assert "frp.txt" in hub_assets.carried_licenses(os_name)


@pytest.mark.parametrize("os_name", ["linux", "darwin", "windows"])
def test_the_mainland_tree_carries_frpc_and_its_licence_too(mainland_tree, os_name):
    exe = ".exe" if os_name == "windows" else ""

    assert f"frpc{exe}" in hub_assets.carried_names(os_name)
    assert "frp.txt" in hub_assets.carried_licenses(os_name)


def test_no_geodata_is_carried_without_the_xray_module(
    tmp_path, fetched, mainland_tree
):
    assert hub_assets.stage_geodata(tmp_path / "geodata") == []
    assert not (tmp_path / "geodata").exists()
    assert fetched == []


def test_a_tree_without_the_tun_module_still_stages_the_client_s_tun2socks(
    tmp_path, fetched, mainland_tree
):
    written = hub_assets.stage_program(tmp_path, "tun2socks", "windows", "amd64")

    assert [path.name for path in written] == ["tun2socks.exe"]
    assert hub_assets.pinned_version("tun2socks")
    assert "tun2socks.exe" not in hub_assets.carried_names("windows")
    assert hub_assets.stamped_versions() == {}


@pytest.mark.feature("proxy")
def test_the_full_tree_stamps_the_tun2socks_version_the_build_pins():
    from shared.constants import PACKAGING_TUN2SOCKS_VERSION

    assert hub_assets.stamped_versions() == {"tun2socks": PACKAGING_TUN2SOCKS_VERSION}
    assert "tun2socks.exe" in hub_assets.carried_names("windows")
    assert "tun2socks" in hub_assets.carried_names("darwin")
    assert "tun2socks" not in hub_assets.carried_names("linux")


def test_a_target_the_release_did_not_build_the_transport_for_stops_the_build(
    tmp_path, fetched, go_programs
):
    (go_programs / "linux-arm64" / "neutrino_transport").unlink()

    with pytest.raises(SystemExit) as refused:
        hub_assets.stage_programs(tmp_path, "linux", "arm64")

    assert "neutrino_transport is not there" in str(refused.value)


# --- cloudflared's debug symbols ---


@pytest.mark.parametrize(
    "os_name, machine, staged",
    [
        ("linux", "amd64", [("cloudflared", "linux")]),
        ("linux", "arm64", [("cloudflared", "linux")]),
        ("darwin", "arm64", [("cloudflared", "darwin")]),
        ("windows", "amd64", []),
    ],
)
def test_cloudflared_alone_is_stripped_and_never_on_windows(
    tmp_path, fetched, stripped, os_name, machine, staged
):
    """Every other program arrives stripped; Windows keeps Cloudflare's
    Authenticode signature."""
    hub_assets.stage_programs(tmp_path, os_name, machine)

    assert stripped == staged


def _elf_section_names(path) -> list:
    """The section names of a 64-bit little-endian ELF file."""
    data = path.read_bytes()
    (section_offset,) = struct.unpack_from("<Q", data, 0x28)
    entry_size, count, names_index = struct.unpack_from("<HHH", data, 0x3A)
    names_header = section_offset + names_index * entry_size
    (names_offset,) = struct.unpack_from("<Q", data, names_header + 0x18)
    names = []
    for index in range(count):
        (name,) = struct.unpack_from("<I", data, section_offset + index * entry_size)
        end = data.index(b"\0", names_offset + name)
        names.append(data[names_offset + name : end].decode())
    return names


@pytest.mark.skipif(
    shutil.which("cc") is None or shutil.which("strip") is None,
    reason="no C compiler or strip here",
)
def test_the_staged_linux_cloudflared_has_no_debug_sections(tmp_path, monkeypatch):
    """The staging strips the program after the download's hash is checked."""
    source = tmp_path / "main.c"
    source.write_text("int main(void) { return 0; }\n")
    built = tmp_path / "cloudflared-built"
    subprocess.run(["cc", "-g", "-o", str(built), str(source)], check=True)
    assert any(name.startswith(".debug") for name in _elf_section_names(built))
    checked = []

    def fetch(url, digest, what):
        checked.append(digest)
        return built.read_bytes()

    monkeypatch.setattr(hub_assets, "fetch", fetch)
    monkeypatch.setattr(hub_assets, "strip_symbols", STRIP_SYMBOLS)
    staged_dir = tmp_path / "bin"

    (staged,) = hub_assets.stage_program(staged_dir, "cloudflared", "linux", "amd64")

    assert checked == [hub_assets.pinned("cloudflared", "linux", "amd64")[1]]
    assert not any(
        name.startswith((".debug", ".zdebug")) for name in _elf_section_names(staged)
    )
    assert staged.stat().st_size < built.stat().st_size
    assert staged.stat().st_mode & 0o777 == 0o755
