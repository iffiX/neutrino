"""The programs and databases a hub package carries beside the hub.

xray, netbird, easytier-core, easytier-cli, frpc and
cloudflared, and on macOS and Windows tun2socks, each taken out of its own
upstream release, or for a release that publishes the program itself as its
asset taken as it is, for one
system and machine and checked against the hash the hub's module states in
its ``<MODULE>_ASSETS`` table, and the v2fly geodata. The Linux packages put
the programs under ``/opt/neutrino/hub/bin``, the macOS and Windows packages
beside ``nhub``. The AI gateway, cli-proxy-api, and its plugins are built by
the release, the plugins into a ``plugins`` folder of that directory; on Windows
``wintun.dll`` comes out of EasyTier's archive with them, and tun2socks opens
its device with that same driver. The
client's Windows package takes its tun2socks from the same pin, which
lives in ``packaging/shared/constants.py`` so the mainland tree holds it too.
A program
or a database whose module the tree does not hold is a feature its edition
leaves out, and is not carried. cloudflared's Linux and macOS builds carry
their debug symbols, which the staging strips once the download's hash is
checked.

Not pure: downloads, writes files.
"""

import hashlib
import io
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

from shared import download
from shared.constants import PACKAGING_TUN2SOCKS_LICENSE

# The hub package, whose modules state every pin read here.
HUB_ROOT = Path(__file__).resolve().parents[2] / "hub"

# Each carried program: the module that pins it, the prefix of its
# constants there, and the files taken out of its archive.
HUB_ASSET_PROGRAMS = {
    "xray": ("neutrino_hub.modules.xray.constants", "XRAY", ("xray",)),
    "netbird": ("neutrino_hub.modules.netbird.constants", "NETBIRD", ("netbird",)),
    "easytier": (
        "neutrino_hub.modules.easytier.constants",
        "EASYTIER",
        ("easytier-core", "easytier-cli"),
    ),
    "frp": ("neutrino_hub.modules.frp.constants", "FRP", ("frpc",)),
    "cloudflared": (
        "neutrino_hub.modules.cloudflare.constants",
        "CLOUDFLARED",
        ("cloudflared",),
    ),
    "tun2socks": ("shared.constants", "PACKAGING_TUN2SOCKS", ("tun2socks",)),
}
# The Go programs every hub package carries, built by the release into
# ``dist/go/<os>-<machine>/``: the transport, which holds the agent port,
# from this repository (packaging/shared/go_build.py), tailscaled, which holds
# its CLI too, from Tailscale's pinned source
# (packaging/build/build_tailscale.py), and the AI gateway from CLIProxyAPI's
# (packaging/build/build_gateway.py).
HUB_ASSET_GO_PROGRAMS = ("neutrino_transport", "tailscaled", "cli-proxy-api")
# The links beside the programs, each to the program it runs, on the systems
# whose package can hold a link.
HUB_ASSET_LINKS = {"tailscale": "tailscaled"}
HUB_ASSET_LINK_SYSTEMS = ("linux", "darwin")
HUB_ASSET_GO_DIR = Path("dist") / "go"
# The module whose table names the AI gateway's plugins. The release builds
# each library into ``dist/go/<os>-<machine>/plugins/``
# (packaging/build/build_gateway_plugin.py).
HUB_ASSET_PLUGINS_MODULE = "neutrino_hub.modules.cliproxyapi.plugins"
# The programs a system's package carries only there; every other program
# goes into every package.
HUB_ASSET_SYSTEMS = {"tun2socks": ("darwin", "windows")}
# The hub module a program pinned outside the hub serves; the hub carries the
# program only where its tree holds that module.
HUB_ASSET_SERVED_MODULES = {"tun2socks": "neutrino_hub.modules.tun.constants"}
# The programs whose archive names the file after the system and machine;
# the module states the name under ``<PREFIX>_ASSET_MEMBER``.
HUB_ASSET_RENAMED = ("tun2socks",)
# The archive endings; an asset with none of them is the program itself.
HUB_ASSET_ARCHIVE_SUFFIXES = (".zip", ".tar.gz", ".tgz")
# What Windows adds beside the programs: the TUN driver EasyTier's archive
# carries.
HUB_ASSET_WINDOWS_EXTRAS = {"easytier": ("wintun.dll",)}
HUB_ASSET_WINDOWS_SUFFIX = ".exe"
# The programs whose release keeps its debug symbols, and the systems whose
# build strips them. The Windows build keeps them: stripping the executable
# breaks Cloudflare's Authenticode signature.
HUB_ASSET_STRIPPED = {"cloudflared": ("linux", "darwin")}
# The command that strips a program on each system. A Linux package is built
# in a container of its own machine, whose strip reads that machine's files;
# the macOS build signs every program again after it.
HUB_ASSET_STRIP_COMMANDS = {"linux": ("strip",), "darwin": ("strip", "-x")}
# The module that pins the geodata.
HUB_ASSET_GEODATA_MODULE = "neutrino_hub.modules.xray.constants"
# The licence under licenses/ of each carried program, of what Windows adds
# beside them, and of the geodata.
HUB_ASSET_LICENSES = {
    "xray": "xray_core.txt",
    "netbird": "netbird.txt",
    "easytier": "easytier.txt",
    "frp": "frp.txt",
    "cloudflared": "cloudflared.txt",
    "tun2socks": PACKAGING_TUN2SOCKS_LICENSE,
}
HUB_ASSET_WINDOWS_EXTRA_LICENSES = {"wintun.dll": "wintun.txt"}
# The notice of the Go modules compiled into the transport and the AI gateway's
# plugins, Tailscale's licence, and CLIProxyAPI's with the notice of its
# modules.
HUB_ASSET_GO_LICENSES = (
    "go_notices.txt",
    "tailscale.txt",
    "cliproxyapi.txt",
    "cliproxyapi_notices.txt",
)
HUB_ASSET_GEODATA_LICENSES = ("v2fly_geoip.txt", "v2fly_domain_list_community.txt")
HUB_ASSET_FETCH_TIMEOUT_S = 300


def pinned(program: str, os_name: str, machine: str) -> tuple:
    """Where one program's pinned release asset is, and its hash.

    Args:
        program: A key of :data:`HUB_ASSET_PROGRAMS`.
        os_name: ``linux``, ``darwin`` or ``windows``.
        machine: ``amd64`` or ``arm64``.

    Returns:
        ``(url, sha256)``.

    Raises:
        SystemExit: When nothing is pinned for that system and machine.
    """
    module, prefix, _names = HUB_ASSET_PROGRAMS[program]
    version, url, assets = _runtime(
        module, f"{prefix}_VERSION", f"{prefix}_RELEASE_URL", f"{prefix}_ASSETS"
    )
    if (os_name, machine) not in assets:
        published = ", ".join(f"{system} {arch}" for system, arch in sorted(assets))
        raise SystemExit(
            f"no {program} pinned for {os_name} {machine}; there is one for: "
            f"{published}"
        )
    asset, digest = assets[(os_name, machine)]
    return url.format(version=version, asset=asset), digest


def carried_names(os_name: str) -> list:
    """The files :func:`stage_programs` writes for one system.

    Args:
        os_name: ``linux``, ``darwin`` or ``windows``.

    Returns:
        File names, in the order they are staged.
    """
    names = []
    for program, (_module, _prefix, files) in HUB_ASSET_PROGRAMS.items():
        if not _is_carried(program, os_name):
            continue
        names += [_on(os_name, name) for name in files]
        if os_name == "windows":
            names += list(HUB_ASSET_WINDOWS_EXTRAS.get(program, ()))
    names += [_on(os_name, program) for program in HUB_ASSET_GO_PROGRAMS]
    if os_name in HUB_ASSET_LINK_SYSTEMS:
        names += list(HUB_ASSET_LINKS)
    names += plugin_names(os_name)
    return names


def carried_licenses(os_name: str) -> list:
    """The licences of what :func:`stage_programs` and :func:`stage_geodata`
    put into one system's package, and the notice of the Go programs' modules.

    Args:
        os_name: ``linux``, ``darwin`` or ``windows``.

    Returns:
        File names under ``licenses/``.
    """
    names = []
    for program in HUB_ASSET_PROGRAMS:
        if not _is_carried(program, os_name):
            continue
        names.append(HUB_ASSET_LICENSES[program])
        if os_name == "windows":
            names += [
                HUB_ASSET_WINDOWS_EXTRA_LICENSES[extra]
                for extra in HUB_ASSET_WINDOWS_EXTRAS.get(program, ())
            ]
    if _has_module(HUB_ASSET_GEODATA_MODULE):
        names += list(HUB_ASSET_GEODATA_LICENSES)
    if HUB_ASSET_GO_PROGRAMS:
        names += list(HUB_ASSET_GO_LICENSES)
    return names


def stage_programs(binaries: Path, os_name: str, machine: str) -> list:
    """Put every carried program for one system and machine into a directory.

    Args:
        binaries: The directory they belong in.
        os_name: ``linux``, ``darwin`` or ``windows``.
        machine: ``amd64`` or ``arm64``.

    Returns:
        The files written.

    Raises:
        SystemExit: When a program is not pinned for the system and machine,
            what arrived is not what was pinned, or an archive lacks a file.
    """
    binaries.mkdir(parents=True, exist_ok=True)
    written = []
    for program in HUB_ASSET_PROGRAMS:
        if _is_carried(program, os_name):
            written += stage_program(binaries, program, os_name, machine)
    written += stage_go_programs(binaries, os_name, machine)
    written += stage_gateway_plugins(binaries, os_name, machine)
    return written


def plugin_names(os_name: str) -> list:
    """The library of every plugin the AI gateway loads on one system.

    Args:
        os_name: ``linux``, ``darwin`` or ``windows``.

    Returns:
        File names, in the order of the hub's plugin table.
    """
    plugins = _runtime(HUB_ASSET_PLUGINS_MODULE, "CLIPROXYAPI_PLUGINS")
    return [plugin.library(os_name) for plugin in plugins]


def plugin_ids() -> list:
    """The id of every plugin the AI gateway loads.

    Returns:
        The ids, in the order of the hub's plugin table.
    """
    return [
        plugin.id
        for plugin in _runtime(HUB_ASSET_PLUGINS_MODULE, "CLIPROXYAPI_PLUGINS")
    ]


def plugin_keys() -> list:
    """The key of every plugin the AI gateway loads.

    Returns:
        The keys, in the order of the hub's plugin table.
    """
    return [
        plugin.key
        for plugin in _runtime(HUB_ASSET_PLUGINS_MODULE, "CLIPROXYAPI_PLUGINS")
    ]


def plugin_folder_name() -> str:
    """The name of the plugins' folder, beside the programs.

    Returns:
        The name.
    """
    return _runtime(
        "neutrino_hub.modules.cliproxyapi.constants", "CLIPROXYAPI_PLUGIN_DIR_NAME"
    )


def plugin_folder_files(os_name: str) -> list:
    """Every file of the plugins' folder on one system.

    Args:
        os_name: ``linux``, ``darwin`` or ``windows``.

    Returns:
        The libraries, and the empty file that keeps the gateway from writing
        its copies of them there.
    """
    copies_name = _runtime(
        "neutrino_hub.modules.cliproxyapi.constants", "CLIPROXYAPI_PLUGIN_COPIES_NAME"
    )
    return [*plugin_names(os_name), copies_name]


def stage_gateway_plugins(binaries: Path, os_name: str, machine: str) -> list:
    """Put the AI gateway's plugins for one system and machine into their folder.

    The folder also gets the empty file that keeps the gateway from writing
    its copies of the libraries beside them.

    Args:
        binaries: The directory of the programs, which the folder goes in.
        os_name: ``linux``, ``darwin`` or ``windows``.
        machine: ``amd64`` or ``arm64``.

    Returns:
        The libraries written.

    Raises:
        SystemExit: When a library was not built for the target.
    """
    built = HUB_ASSET_GO_DIR / f"{os_name}-{machine}" / plugin_folder_name()
    folder = binaries / plugin_folder_name()
    folder.mkdir(parents=True, exist_ok=True)
    *libraries, copies_name = plugin_folder_files(os_name)
    (folder / copies_name).write_bytes(b"")
    written = []
    for name in libraries:
        source = built / name
        if not source.is_file():
            raise SystemExit(
                f"{source} is not there; the release builds it with "
                "packaging/build/build_gateway_plugin.py before the hub's package"
            )
        target = folder / name
        target.write_bytes(source.read_bytes())
        target.chmod(0o755)
        written.append(target)
    return written


def stage_go_programs(
    binaries: Path, os_name: str, machine: str, *, programs_dir: "Path | None" = None
) -> list:
    """Put the release's Go programs for one system and machine into a directory,
    with the links beside them.

    Args:
        binaries: The directory they belong in.
        os_name: ``linux``, ``darwin`` or ``windows``.
        machine: ``amd64`` or ``arm64``.
        programs_dir: Where the release left the built programs, one
            directory per target; None is :data:`HUB_ASSET_GO_DIR`.

    Returns:
        The files written.

    Raises:
        SystemExit: When a program was not built for the target.
    """
    binaries.mkdir(parents=True, exist_ok=True)
    root = HUB_ASSET_GO_DIR if programs_dir is None else programs_dir
    written = []
    for program in HUB_ASSET_GO_PROGRAMS:
        name = _on(os_name, program)
        source = root / f"{os_name}-{machine}" / name
        if not source.is_file():
            raise SystemExit(
                f"{source} is not there; the release builds it with "
                "packaging/build/build_transport.py, build_tailscale.py and "
                "build_gateway.py before the hub's package"
            )
        target = binaries / name
        target.write_bytes(source.read_bytes())
        target.chmod(0o755)
        written.append(target)
    if os_name in HUB_ASSET_LINK_SYSTEMS:
        for name, program in HUB_ASSET_LINKS.items():
            link = binaries / name
            link.symlink_to(program)
            written.append(link)
    return written


def stage_program(binaries: Path, program: str, os_name: str, machine: str) -> list:
    """Put one pinned program for one system and machine into a directory.

    Args:
        binaries: The directory it belongs in.
        program: A key of :data:`HUB_ASSET_PROGRAMS`.
        os_name: ``linux``, ``darwin`` or ``windows``.
        machine: ``amd64`` or ``arm64``.

    Returns:
        The files written.

    Raises:
        SystemExit: When the program is not pinned for the system and
            machine, what arrived is not what was pinned, or its archive
            lacks a file.
    """
    module, prefix, files = HUB_ASSET_PROGRAMS[program]
    binaries.mkdir(parents=True, exist_ok=True)
    url, digest = pinned(program, os_name, machine)
    payload = fetch(url, digest, program)
    wanted = [_on(os_name, name) for name in files]
    if os_name == "windows":
        wanted += list(HUB_ASSET_WINDOWS_EXTRAS.get(program, ()))
    names = dict(zip(wanted, wanted))
    if program in HUB_ASSET_RENAMED:
        member = _runtime(module, f"{prefix}_ASSET_MEMBER")
        (staged,) = [_on(os_name, name) for name in files]
        names = {_on(os_name, member.format(os_name=os_name, machine=machine)): staged}
    written = []
    for name, content in _members(payload, url, list(names)).items():
        target = binaries / names[name]
        target.write_bytes(content)
        target.chmod(0o755)
        if os_name in HUB_ASSET_STRIPPED.get(program, ()):
            strip_symbols(target, os_name)
        written.append(target)
    return written


def strip_symbols(path: Path, os_name: str) -> None:
    """Strip a staged program of its symbols and debug sections.

    Args:
        path: The staged program.
        os_name: ``linux`` or ``darwin``, the system the build runs on.

    Raises:
        SystemExit: When the strip command is missing or fails.
    """
    command = [*HUB_ASSET_STRIP_COMMANDS[os_name], str(path)]
    before = path.stat().st_size
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except FileNotFoundError as error:
        raise SystemExit(f"{command[0]} is needed to strip {path.name}") from error
    except subprocess.CalledProcessError as error:
        raise SystemExit(
            f"{' '.join(command)} failed: {error.stderr.strip()}"
        ) from error
    print(f"  stripped {path.name}: {before} to {path.stat().st_size} bytes")


def pinned_version(program: str) -> str:
    """The release of one program the packages carry.

    Args:
        program: A key of :data:`HUB_ASSET_PROGRAMS`.

    Returns:
        The version, as its module pins it.
    """
    module, prefix, _files = HUB_ASSET_PROGRAMS[program]
    return _runtime(module, f"{prefix}_VERSION")


def stage_geodata(geodata: Path) -> list:
    """Put the pinned v2fly databases into a directory.

    Args:
        geodata: The directory they belong in.

    Returns:
        The files written.

    Raises:
        SystemExit: When what arrived is not what was pinned.
    """
    if not _has_module(HUB_ASSET_GEODATA_MODULE):
        return []
    geodata.mkdir(parents=True, exist_ok=True)
    written = []
    pins = _runtime(HUB_ASSET_GEODATA_MODULE, "XRAY_GEODATA")
    for file_name, pin in pins.items():
        target = geodata / file_name
        target.write_bytes(fetch(pin["url"], pin["sha256"], file_name))
        target.chmod(0o644)
        written.append(target)
    return written


def fetch(url: str, digest: str, what: str) -> bytes:
    """Download one pinned file and check it against its hash.

    Args:
        url: Where it lives.
        digest: The pinned SHA-256.
        what: The component, for the messages.

    Returns:
        The file's bytes.

    Raises:
        SystemExit: When what arrived is not what was pinned.
        OSError: When the download fails, after its retries on a 5xx or a
            timeout.
    """
    name = url.rsplit("/", 1)[-1]
    print(f"  fetching {what} {name}")
    payload = download.read_url(url, timeout=HUB_ASSET_FETCH_TIMEOUT_S, what=name)
    arrived = hashlib.sha256(payload).hexdigest()
    if arrived != digest:
        raise SystemExit(
            f"{what} at {url} hashes to {arrived}, not the pinned {digest}"
        )
    return payload


def _is_carried(program: str, os_name: str) -> bool:
    """Whether a system's package carries one program."""
    served = HUB_ASSET_SERVED_MODULES.get(program, HUB_ASSET_PROGRAMS[program][0])
    if not _has_module(served):
        return False
    return os_name in HUB_ASSET_SYSTEMS.get(program, (os_name,))


def stamped_versions() -> dict:
    """The versions the hub reads from its stamp: of each carried program
    pinned outside the hub, where the tree holds the module it serves.

    Returns:
        The version of each such program, by name.
    """
    return {
        program: pinned_version(program)
        for program, served in HUB_ASSET_SERVED_MODULES.items()
        if _has_module(served)
    }


def _has_module(module_name: str) -> bool:
    """Whether the tree holds one of the hub's modules."""
    return (HUB_ROOT / (module_name.replace(".", "/") + ".py")).is_file()


def _on(os_name: str, name: str) -> str:
    """A program's file name on one system."""
    return name + HUB_ASSET_WINDOWS_SUFFIX if os_name == "windows" else name


def _members(payload: bytes, url: str, wanted: list) -> dict:
    """The named files out of a zip or a gzipped tarball, wherever they sit,
    or the one file an asset that is no archive is.

    Args:
        payload: The archive's bytes, or the program's.
        url: Where it came from, whose name says its format.
        wanted: The file names to take, matched on the last path part.

    Returns:
        File name to contents.

    Raises:
        SystemExit: When the archive lacks one of them.
    """
    found = {}
    if not url.endswith(HUB_ASSET_ARCHIVE_SUFFIXES) and len(wanted) == 1:
        return {wanted[0]: payload}
    if url.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(payload)) as bundle:
            for member in bundle.namelist():
                name = member.rsplit("/", 1)[-1]
                if name in wanted and name not in found:
                    found[name] = bundle.read(member)
    else:
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as bundle:
            for member in bundle.getmembers():
                name = member.name.rsplit("/", 1)[-1]
                if member.isfile() and name in wanted and name not in found:
                    found[name] = bundle.extractfile(member).read()
    missing = [name for name in wanted if name not in found]
    if missing:
        raise SystemExit(f"{url} carries no {', '.join(missing)}")
    return {name: found[name] for name in wanted}


def _runtime(module_name: str, *names):
    """Constants the hub's own modules state, read from the checkout.

    Args:
        module_name: The module to read.
        *names: The constants to take from it.

    Returns:
        One value, or a tuple of them when more than one was asked for.
    """
    if str(HUB_ROOT) not in sys.path:
        sys.path.insert(0, str(HUB_ROOT))
    module = __import__(module_name, fromlist=list(names))
    values = tuple(getattr(module, name) for name in names)
    return values[0] if len(values) == 1 else values
