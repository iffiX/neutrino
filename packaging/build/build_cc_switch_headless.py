"""Build cc-switch-headless for one target from the pinned desktop cc-switch.

    python3 packaging/build/build_cc_switch_headless.py --target linux-amd64 --output-dir dist/
    python3 packaging/build/build_cc_switch_headless.py --test
    python3 packaging/build/build_cc_switch_headless.py --upstream-tag v4.0.52 --target linux-amd64
    python3 packaging/build/build_cc_switch_headless.py --pins dist/

Runs on: Linux with podman or docker for ``linux-amd64``, ``linux-arm64``
and ``--test``, on a machine of the target's architecture; macOS with Xcode
and rustup for ``darwin-universal``; Windows with MSVC and rustup for
``windows-amd64`` and ``windows-arm64``, and LLVM's libclang named by
``LIBCLANG_PATH`` for ``windows-arm64``.

The desktop's archive at the pinned tag is fetched and checked against its
sha256 and the commit its header names, then unpacked. The changes of
``cc_switch_headless/`` are made to that checkout, each looking for the
upstream text it changes and stopping when it is gone. The binary is built
with the Rust toolchain the checkout's ``rust-toolchain.toml`` names, checked,
and written into the output directory as
``cc-switch-headless-v<version>-<target>.tar.gz``, ``.zip`` on Windows, with
the binary at its top. The version is ``<upstream version>-<recipe>``.
``--test`` runs the driver's unit tests and ``rustfmt --check`` instead.
``--upstream-tag`` builds another tag, unpinned, for the weekly check.
``--pins`` prints the pins of the archives in a directory, for
``packaging/shared/constants.py`` and ``cc_switch.json``.

What a build fetches and keeps between runs, the archives, Cargo's registry,
the toolchains and each target's build, is under
``~/.cache/neutrino/cc_switch_headless``.

Not pure: downloads, unpacks and compiles.
"""

import argparse
import hashlib
import io
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
from shared import cc_switch_assets  # noqa: E402
from shared import container_build  # noqa: E402
from shared import download  # noqa: E402
from shared import edition_build  # noqa: E402
from shared.constants import (  # noqa: E402
    PACKAGING_CC_SWITCH_ASSETS,
    PACKAGING_CC_SWITCH_BINARY_NAME,
    PACKAGING_CC_SWITCH_SOURCE_SHA256,
    PACKAGING_CC_SWITCH_SOURCE_URL,
    PACKAGING_CC_SWITCH_UPSTREAM_COMMIT,
    PACKAGING_CC_SWITCH_UPSTREAM_VERSION,
    PACKAGING_CC_SWITCH_WINDOWS_BINARY_NAME,
)

# --- the targets ---
# Each target: the Rust targets it is built for, the system it is built on
# as sys.platform names it, and the archive's extension.
HEADLESS_TARGETS = {
    "linux-amd64": (("x86_64-unknown-linux-musl",), "linux", ".tar.gz"),
    "linux-arm64": (("aarch64-unknown-linux-musl",), "linux", ".tar.gz"),
    "darwin-universal": (
        ("aarch64-apple-darwin", "x86_64-apple-darwin"),
        "darwin",
        ".tar.gz",
    ),
    "windows-amd64": (("x86_64-pc-windows-msvc",), "win32", ".zip"),
    "windows-arm64": (("aarch64-pc-windows-msvc",), "win32", ".zip"),
}
# The machine each Linux target is built on, named the Debian way.
HEADLESS_LINUX_MACHINES = {"linux-amd64": "amd64", "linux-arm64": "arm64"}
# The oldest macOS the binary runs on, the desktop's own floor.
HEADLESS_MACOS_FLOOR = "12.0"
# lipo's names of the two Mac machines.
HEADLESS_MACOS_ARCHS = {"arm64", "x86_64"}

# --- the Linux containers ---
HEADLESS_IMAGE = "docker.io/library/rust:1-bookworm"
# Where the image keeps Cargo and rustup; the cache mounts over their
# registry, git checkouts and toolchains.
HEADLESS_IMAGE_CARGO = "/usr/local/cargo"
HEADLESS_IMAGE_RUSTUP = "/usr/local/rustup"
# What the static build adds to the image: musl's compiler wrapper.
HEADLESS_BUILD_PACKAGES = ("musl-tools",)
# What the unit tests add: the headers the desktop's GUI crates link against
# on the GNU target.
HEADLESS_TEST_PACKAGES = (
    "libwebkit2gtk-4.1-dev",
    "libgtk-3-dev",
    "libayatana-appindicator3-dev",
    "librsvg2-dev",
    "libsoup-3.0-dev",
    "libssl-dev",
    "libxdo-dev",
    "pkg-config",
)

# --- the checkout ---
HEADLESS_CACHE = Path.home() / ".cache" / "neutrino" / "cc_switch_headless"
HEADLESS_SOURCE_DIR = REPO_ROOT / "cc_switch_headless"
HEADLESS_LINK_DIR = HEADLESS_SOURCE_DIR / "link"
HEADLESS_TAGS_URL = "https://github.com/farion1231/cc-switch.git"
HEADLESS_FETCH_TIMEOUT_S = 600
# The binary's name in the crate, and the variable its version is read from.
HEADLESS_BIN = "cc-switch-headless"
HEADLESS_VERSION_VARIABLE = "CC_SWITCH_HEADLESS_VERSION"
# How many device directory sites the desktop has at least; fewer means an
# upstream tag moved them.
HEADLESS_DEVICE_DIR_SITES = 9
# The device directory, as every one of those sites names it.
HEADLESS_DEVICE_DIR_PATTERN = re.compile(
    r'(?:crate::config::)?get_home_dir\(\)\s*\.join\("\.cc-switch"\)'
)
HEADLESS_DEVICE_DIR_CALL = "crate::config::device_dir()"
HEADLESS_DEVICE_DIR_FUNCTION = """
/// The device directory: `~/.cc-switch`, or the directory `CC_SWITCH_CONFIG_DIR` names.
pub(crate) fn device_dir() -> PathBuf {
    match std::env::var_os("CC_SWITCH_CONFIG_DIR").filter(|v| !v.is_empty()) {
        Some(dir) => PathBuf::from(dir),
        None => get_home_dir().join(concat!(".cc", "-switch")),
    }
}
"""
HEADLESS_OVERRIDE_ANCHOR = "pub fn get_app_config_dir_override() -> Option<PathBuf> {"
HEADLESS_OVERRIDE_BODY = """
    if let Some(dir) = std::env::var_os("CC_SWITCH_CONFIG_DIR").filter(|v| !v.is_empty()) {
        return Some(PathBuf::from(dir));
    }"""
HEADLESS_BUILDER_ANCHOR = "pub(crate) fn build_provider_from_request("
HEADLESS_BUILDER_EXPORT = "pub(crate) use provider::build_provider_from_request;"
HEADLESS_BIN_ENTRY = """[[bin]]
name = "cc-switch-headless"
path = "src/bin/cc-switch-headless.rs"
test = false

"""
HEADLESS_MUSL_OPENSSL = """
[target.'cfg(target_env = "musl")'.dependencies]
openssl = { version = "0.10", features = ["vendored"] }
"""


def main() -> int:
    """Build, test or print the pins, as asked.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    edition_build.add_edition_argument(parser)
    parser.add_argument("--target", choices=sorted(HEADLESS_TARGETS), help="one target")
    parser.add_argument(
        "--test", action="store_true", help="run the unit tests and rustfmt instead"
    )
    parser.add_argument(
        "--upstream-tag",
        default="",
        help="build this upstream tag, unpinned; 'newest' for the newest one",
    )
    parser.add_argument(
        "--image",
        default=HEADLESS_IMAGE,
        help="the Linux container's image; another must hold the same tools",
    )
    parser.add_argument("--pins", default="", help="print the pins of these archives")
    parser.add_argument(
        "--output-dir", default="dist", help="the build's output directory"
    )
    arguments = parser.parse_args()
    edition_build.require_edition_tree(arguments.edition)
    if arguments.pins:
        print(pins_text(Path(arguments.pins), _version(arguments.upstream_tag)))
        return 0
    if not arguments.test and arguments.target is None:
        parser.error("--target, --test or --pins is required")
    version, tree = checkout(arguments.upstream_tag)
    if arguments.test:
        apply_headless(tree, is_musl=False)
        run_tests(tree, image=arguments.image)
        return 0
    rust_targets, _host, _extension = HEADLESS_TARGETS[arguments.target]
    apply_headless(tree, is_musl=rust_targets[0].endswith("-musl"))
    binary = build(tree, arguments.target, version, image=arguments.image)
    check_binary(binary, arguments.target)
    output_dir = (REPO_ROOT / arguments.output_dir).resolve()
    archive = write_archive(binary, arguments.target, version, output_dir)
    print(f"{arguments.target}: {archive} ({archive.stat().st_size} bytes)")
    return 0


# --- the checkout ---


def checkout(upstream_tag: str) -> tuple:
    """The version to build and a fresh checkout of its upstream tag.

    Args:
        upstream_tag: Empty for the pin, ``newest`` for the newest tag, or a
            tag such as ``v4.0.52``.

    Returns:
        ``(version, tree)``: ``<upstream version>-<recipe>`` and the checkout.

    Raises:
        SystemExit: When the archive is not the pinned one.
        OSError: When the download fails after its retries.
    """
    upstream = _upstream_version(upstream_tag)
    archive = fetch_source(upstream)
    tree = HEADLESS_CACHE / "checkout" / f"cc-switch-{upstream}"
    if tree.exists():
        shutil.rmtree(tree)
    tree.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as opened:
        top = opened.getnames()[0].split("/")[0]
        opened.extractall(tree.parent, filter="data")
    (tree.parent / top).rename(tree)
    return _version(upstream_tag, upstream=upstream), tree


def fetch_source(upstream: str) -> Path:
    """The upstream archive of one version, fetched once and kept.

    The pinned version's archive is checked against its sha256 and the commit
    its header names; another version's is taken as it comes.

    Args:
        upstream: The desktop's version, ``4.0.51`` and the like.

    Returns:
        The archive under the cache.

    Raises:
        SystemExit: When the pinned archive hashes to another digest or
            names another commit.
        OSError: When the download fails after its retries.
    """
    target = HEADLESS_CACHE / "archives" / f"cc-switch-{upstream}.tar.gz"
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        url = PACKAGING_CC_SWITCH_SOURCE_URL.format(version=upstream)
        print(f"  fetching {url}")
        download.save_url(
            url, target, timeout=HEADLESS_FETCH_TIMEOUT_S, what=target.name
        )
    if upstream != PACKAGING_CC_SWITCH_UPSTREAM_VERSION:
        return target
    arrived = hashlib.sha256(target.read_bytes()).hexdigest()
    if arrived != PACKAGING_CC_SWITCH_SOURCE_SHA256:
        target.unlink()
        raise SystemExit(
            f"{target.name} hashes to {arrived}, not the pinned "
            f"{PACKAGING_CC_SWITCH_SOURCE_SHA256}"
        )
    with tarfile.open(target) as opened:
        commit = opened.pax_headers.get("comment", "")
    if commit != PACKAGING_CC_SWITCH_UPSTREAM_COMMIT:
        raise SystemExit(
            f"{target.name} names commit {commit!r}, not the pinned "
            f"{PACKAGING_CC_SWITCH_UPSTREAM_COMMIT}"
        )
    return target


def newest_tag() -> str:
    """The newest release tag of the desktop cc-switch.

    Returns:
        The tag, ``v4.0.52`` and the like.

    Raises:
        SystemExit: When git lists no release tag.
    """
    listed = subprocess.run(
        ["git", "ls-remote", "--tags", "--refs", HEADLESS_TAGS_URL],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    tags = [
        line.rsplit("refs/tags/", 1)[-1]
        for line in listed.splitlines()
        if re.search(r"refs/tags/v\d+\.\d+\.\d+$", line)
    ]
    if not tags:
        raise SystemExit(f"{HEADLESS_TAGS_URL} lists no release tag")
    return max(tags, key=_tag_order)


def _tag_order(tag: str) -> tuple:
    """A release tag's numbers, ``v4.0.52`` as ``(4, 0, 52)``."""
    return tuple(int(part) for part in tag[1:].split("."))


def apply_headless(tree: Path, *, is_musl: bool) -> None:
    """Make Neutrino's changes to a checkout of the desktop cc-switch.

    The driver, its tests and its binary go into the crate. The link import's
    provider builder is made reachable, and the app configuration directory
    and the device directory follow ``CC_SWITCH_CONFIG_DIR``. The binary's
    ``[[bin]]`` entry and an empty ``dist/index.html`` are added, and for musl
    OpenSSL built from source.

    Args:
        tree: The checkout, holding ``src-tauri/``.
        is_musl: Whether the build is for a musl target.

    Raises:
        SystemExit: When an upstream text a change looks for is gone, or the
            device directory has fewer sites than it had.
    """
    crate = tree / "src-tauri"
    src = crate / "src"
    shutil.copyfile(HEADLESS_SOURCE_DIR / "headless.rs", src / "headless.rs")
    (src / "headless").mkdir(exist_ok=True)
    shutil.copyfile(
        HEADLESS_SOURCE_DIR / "headless_tests.rs", src / "headless" / "tests.rs"
    )
    (src / "bin").mkdir(exist_ok=True)
    shutil.copyfile(HEADLESS_SOURCE_DIR / "main.rs", src / "bin" / f"{HEADLESS_BIN}.rs")
    _append_once(src / "lib.rs", "pub mod headless;\n")

    _require(src / "deeplink" / "provider.rs", HEADLESS_BUILDER_ANCHOR)
    _append_once(src / "deeplink" / "mod.rs", HEADLESS_BUILDER_EXPORT + "\n")

    _replace_once(
        src / "app_store.rs",
        HEADLESS_OVERRIDE_ANCHOR,
        HEADLESS_OVERRIDE_ANCHOR + HEADLESS_OVERRIDE_BODY,
    )

    sites = 0
    for path in sorted(src.rglob("*.rs")):
        if path.name == "headless.rs" or path.parent.name == "headless":
            continue
        text = path.read_text(encoding="utf-8")
        changed, count = HEADLESS_DEVICE_DIR_PATTERN.subn(HEADLESS_DEVICE_DIR_CALL, text)
        if count:
            path.write_text(changed, encoding="utf-8")
        sites += changed.count(HEADLESS_DEVICE_DIR_CALL)
    if sites < HEADLESS_DEVICE_DIR_SITES:
        raise SystemExit(
            f"the device directory has {sites} sites in {src}, fewer than "
            f"{HEADLESS_DEVICE_DIR_SITES}; the upstream tag moved them"
        )
    _append_once(src / "config.rs", HEADLESS_DEVICE_DIR_FUNCTION)

    _replace_once(crate / "Cargo.toml", "[[bin]]\n", HEADLESS_BIN_ENTRY + "[[bin]]\n")
    (tree / "dist").mkdir(exist_ok=True)
    index = tree / "dist" / "index.html"
    if not index.exists():
        index.write_text("<!doctype html><title>headless</title>\n", encoding="utf-8")
    if is_musl:
        _append_once(crate / "Cargo.toml", HEADLESS_MUSL_OPENSSL)
    print(f"  applied to {tree.name}: {sites} device directory sites", flush=True)


# --- the builds ---


def build(tree: Path, target: str, version: str, *, image: str) -> Path:
    """Build the binary for one target on this machine.

    Args:
        tree: The patched checkout.
        target: A key of :data:`HEADLESS_TARGETS`.
        version: The version the binary prints.
        image: The Linux container's image.

    Returns:
        The binary.

    Raises:
        SystemExit: When this machine cannot build the target, or the build
            fails.
    """
    rust_targets, host, _extension = HEADLESS_TARGETS[target]
    if sys.platform != host:
        raise SystemExit(f"{target} builds on {host}, not on {sys.platform}")
    channel = toolchain_channel(tree)
    if host == "linux":
        return _build_linux(tree, target, rust_targets[0], version, channel, image)
    if host == "darwin":
        return _build_macos(tree, rust_targets, version, channel)
    return _build_windows(tree, rust_targets[0], version, channel)


def toolchain_channel(tree: Path) -> str:
    """The Rust toolchain the checkout's ``rust-toolchain.toml`` names.

    Args:
        tree: The checkout.

    Returns:
        The channel, ``1.95`` and the like.

    Raises:
        SystemExit: When the file names none.
    """
    text = (tree / "rust-toolchain.toml").read_text(encoding="utf-8")
    match = re.search(r'^channel\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if match is None:
        raise SystemExit(f"{tree / 'rust-toolchain.toml'} names no channel")
    return match.group(1)


def _build_linux(
    tree: Path, target: str, rust_target: str, version: str, channel: str, image: str
) -> Path:
    """The static musl build, in a container of the target's machine."""
    machine = HEADLESS_LINUX_MACHINES[target]
    if container_build.host_architecture() != machine:
        raise SystemExit(f"{target} builds on an {machine} machine")
    cache = _cache_dirs(target)
    variable = rust_target.upper().replace("-", "_")
    environment = {
        "PKG_CONFIG": "/link/pkg_config.sh",
        "PKG_CONFIG_ALLOW_CROSS": "1",
        f"CC_{rust_target.replace('-', '_')}": "musl-gcc",
        f"CARGO_TARGET_{variable}_LINKER": "/link/musl_linker.sh",
        "CC_SWITCH_LINK_DIR": "/target/link",
        HEADLESS_VERSION_VARIABLE: version,
    }
    binary = f"/target/{rust_target}/release/{HEADLESS_BIN}"
    script = (
        f"{_apt_step(HEADLESS_BUILD_PACKAGES)} && "
        f"rustup toolchain install {channel} --profile minimal "
        f"--target {rust_target} >/dev/null && "
        f"cargo +{channel} build --release --target {rust_target} "
        f"--bin {HEADLESS_BIN} && {binary} --version"
    )
    _run_container(tree, cache, environment, script, image)
    built = cache["target"] / rust_target / "release" / HEADLESS_BIN
    stubs = cache["target"] / "link" / "undefined.txt"
    if stubs.is_file():
        count = len(stubs.read_text(encoding="utf-8").split())
        print(f"  {count} GUI functions stubbed")
    return built


def _build_macos(tree: Path, rust_targets: tuple, version: str, channel: str) -> Path:
    """Both Apple targets at the macOS floor, joined by lipo."""
    cache = _cache_dirs("darwin-universal")
    environment = {
        **os.environ,
        "CARGO_TARGET_DIR": str(cache["target"]),
        "MACOSX_DEPLOYMENT_TARGET": HEADLESS_MACOS_FLOOR,
        HEADLESS_VERSION_VARIABLE: version,
    }
    _install_toolchain(channel, rust_targets)
    slices = []
    for rust_target in rust_targets:
        _run(
            [
                "cargo",
                f"+{channel}",
                "build",
                "--release",
                "--target",
                rust_target,
                "--bin",
                HEADLESS_BIN,
            ],
            cwd=tree / "src-tauri",
            env=environment,
        )
        slices.append(cache["target"] / rust_target / "release" / HEADLESS_BIN)
    universal = cache["target"] / "universal" / HEADLESS_BIN
    universal.parent.mkdir(parents=True, exist_ok=True)
    _run(["lipo", "-create", "-output", str(universal), *map(str, slices)])
    return universal


def _build_windows(tree: Path, rust_target: str, version: str, channel: str) -> Path:
    """The console program, with MSVC."""
    cache = _cache_dirs(rust_target)
    environment = {
        **os.environ,
        "CARGO_TARGET_DIR": str(cache["target"]),
        HEADLESS_VERSION_VARIABLE: version,
    }
    _install_toolchain(channel, (rust_target,))
    _run(
        [
            "cargo",
            f"+{channel}",
            "build",
            "--release",
            "--target",
            rust_target,
            "--bin",
            HEADLESS_BIN,
        ],
        cwd=tree / "src-tauri",
        env=environment,
    )
    return cache["target"] / rust_target / "release" / f"{HEADLESS_BIN}.exe"


def run_tests(tree: Path, *, image: str) -> None:
    """Run ``rustfmt --check`` and the driver's unit tests on the GNU target.

    Args:
        tree: The patched checkout.
        image: The Linux container's image.

    Raises:
        SystemExit: When this is no Linux machine, or a check fails.
    """
    if sys.platform != "linux":
        raise SystemExit("the unit tests run on Linux")
    channel = toolchain_channel(tree)
    cache = _cache_dirs("test")
    environment = {"CARGO_PROFILE_DEV_DEBUG": "0", "CARGO_INCREMENTAL": "0"}
    script = (
        f"{_apt_step(HEADLESS_TEST_PACKAGES)} && "
        f"rustup toolchain install {channel} --profile minimal "
        "--component rustfmt >/dev/null && "
        f"rustfmt +{channel} --edition 2021 --check src/headless.rs && "
        f"cargo +{channel} test --lib headless:: -- --test-threads=1"
    )
    _run_container(tree, cache, environment, script, image)


def _cache_dirs(name: str) -> dict:
    """The directories a build keeps between runs, made."""
    dirs = {
        "registry": HEADLESS_CACHE / "cargo_registry",
        "git": HEADLESS_CACHE / "cargo_git",
        "rustup": HEADLESS_CACHE / "rustup",
        "target": HEADLESS_CACHE / "target" / name,
    }
    for path in dirs.values():
        path.mkdir(parents=True, exist_ok=True)
    return dirs


def _apt_step(packages: tuple) -> str:
    """The shell that installs Debian packages the image lacks."""
    names = " ".join(packages)
    install = (
        f"missing=$(for p in {names}; do dpkg -s $p >/dev/null 2>&1 || echo $p; done); "
        '[ -z "$missing" ] || { apt-get -qq update && '
        "DEBIAN_FRONTEND=noninteractive apt-get -qq install -y "
        "--no-install-recommends $missing; }"
    )
    return container_build.install_step(install)


def _run_container(
    tree: Path, cache: dict, environment: dict, script: str, image: str
) -> None:
    """Run a shell script in a Linux container over the checkout."""
    engine = container_build.container_engine()
    if engine is None:
        raise SystemExit("podman or docker is needed and neither is on the path")
    command = [
        engine,
        "run",
        "--rm",
        "--network=host",
        "-v",
        f"{tree}:/src",
        "-v",
        f"{cache['registry']}:{HEADLESS_IMAGE_CARGO}/registry",
        "-v",
        f"{cache['git']}:{HEADLESS_IMAGE_CARGO}/git",
        "-v",
        f"{cache['rustup']}:{HEADLESS_IMAGE_RUSTUP}",
        "-v",
        f"{cache['target']}:/target",
        "-v",
        f"{HEADLESS_LINK_DIR}:/link:ro",
        "-e",
        "CARGO_TARGET_DIR=/target",
        "-e",
        "CARGO_TERM_COLOR=never",
    ]
    for name, value in environment.items():
        command += ["-e", f"{name}={value}"]
    command += ["-w", "/src/src-tauri", image, "sh", "-c", script]
    _run(command)


def _install_toolchain(channel: str, rust_targets: tuple) -> None:
    """Install the toolchain and its targets with rustup."""
    command = ["rustup", "toolchain", "install", channel, "--profile", "minimal"]
    for rust_target in rust_targets:
        command += ["--target", rust_target]
    _run(command)


# --- the checks ---


def check_binary(binary: Path, target: str) -> None:
    """Check a built binary as its target asks.

    A Linux binary has no interpreter and needs no library. A macOS binary
    holds both machines, each at the macOS floor. A Windows binary is a
    console program. Each prints its version where it was built.

    Args:
        binary: The binary.
        target: A key of :data:`HEADLESS_TARGETS`.

    Raises:
        SystemExit: When the binary fails one of its checks.
    """
    host = HEADLESS_TARGETS[target][1]
    if host == "linux":
        problems = elf_problems(binary.read_bytes())
    elif host == "darwin":
        problems = _macos_problems(binary)
    else:
        problems = pe_problems(binary.read_bytes())
    if problems:
        raise SystemExit(f"{binary}: " + "; ".join(problems))
    if host != "linux":
        printed = subprocess.run(
            [str(binary), "--version"], capture_output=True, text=True, check=False
        )
        if printed.returncode != 0 or HEADLESS_BIN not in printed.stdout:
            raise SystemExit(f"{binary} --version printed {printed.stdout!r}")
        print(f"  {printed.stdout.strip()}")


def elf_problems(data: bytes) -> list:
    """What makes a 64-bit little-endian ELF other than static.

    Args:
        data: The file's bytes.

    Returns:
        One sentence per problem: no ELF, an interpreter, each needed
        library; empty for a static binary.
    """
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        return ["not a 64-bit little-endian ELF"]
    phoff = struct.unpack_from("<Q", data, 0x20)[0]
    phentsize, phnum = struct.unpack_from("<HH", data, 0x36)
    problems = []
    dynamic = None
    for index in range(phnum):
        offset = phoff + index * phentsize
        kind = struct.unpack_from("<I", data, offset)[0]
        if kind == 3:
            problems.append("it names an interpreter")
        elif kind == 2:
            dynamic = struct.unpack_from("<QQQQ", data, offset + 8)
    if dynamic is not None:
        file_offset, _vaddr, _paddr, size = dynamic
        for entry in range(0, size, 16):
            tag = struct.unpack_from("<q", data, file_offset + entry)[0]
            if tag == 0:
                break
            if tag == 1:
                problems.append("it needs a shared library")
    return problems


def pe_problems(data: bytes) -> list:
    """What makes a PE file other than a console program.

    Args:
        data: The file's bytes.

    Returns:
        One sentence per problem; empty for a console program.
    """
    if data[:2] != b"MZ":
        return ["not a PE file"]
    header = struct.unpack_from("<I", data, 0x3C)[0]
    if data[header : header + 4] != b"PE\0\0":
        return ["not a PE file"]
    optional = header + 24
    subsystem = struct.unpack_from("<H", data, optional + 68)[0]
    if subsystem != 3:
        return [f"its subsystem is {subsystem}, not the console's 3"]
    return []


def _macos_problems(binary: Path) -> list:
    """What makes a Mac binary other than universal at the floor."""
    archs = subprocess.run(
        ["lipo", "-archs", str(binary)], capture_output=True, text=True, check=True
    ).stdout.split()
    problems = []
    if set(archs) != HEADLESS_MACOS_ARCHS:
        problems.append(f"it holds {' '.join(archs)}")
    for arch in archs:
        shown = subprocess.run(
            ["vtool", "-arch", arch, "-show-build", str(binary)],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        match = re.search(r"minos\s+(\S+)", shown)
        if match is None or match.group(1) != HEADLESS_MACOS_FLOOR:
            problems.append(f"its {arch} slice names no minos {HEADLESS_MACOS_FLOOR}")
    return problems


# --- the archive and the pins ---


def archive_name(target: str, version: str) -> str:
    """The archive's file name for one target.

    Args:
        target: A key of :data:`HEADLESS_TARGETS`.
        version: The build's version.

    Returns:
        ``cc-switch-headless-v<version>-<target>.tar.gz`` or ``.zip``.
    """
    return f"{HEADLESS_BIN}-v{version}-{target}{HEADLESS_TARGETS[target][2]}"


def write_archive(binary: Path, target: str, version: str, output_dir: Path) -> Path:
    """Write the archive holding the binary at its top.

    Args:
        binary: The binary.
        target: A key of :data:`HEADLESS_TARGETS`.
        version: The build's version.
        output_dir: The directory to write into.

    Returns:
        The archive.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / archive_name(target, version)
    payload = binary.read_bytes()
    if archive.name.endswith(".zip"):
        member = zipfile.ZipInfo(PACKAGING_CC_SWITCH_WINDOWS_BINARY_NAME)
        member.external_attr = 0o755 << 16
        member.compress_type = zipfile.ZIP_DEFLATED
        with zipfile.ZipFile(archive, "w") as opened:
            opened.writestr(member, payload)
        return archive
    member = tarfile.TarInfo(PACKAGING_CC_SWITCH_BINARY_NAME)
    member.size = len(payload)
    member.mode = 0o755
    with tarfile.open(archive, "w:gz") as opened:
        opened.addfile(member, io.BytesIO(payload))
    return archive


def pins_text(directory: Path, version: str) -> str:
    """The pins of the archives in a directory, as the two files write them.

    Args:
        directory: Holds the archive of every target, named for the version.
        version: The version the archives were built as.

    Returns:
        The ``PACKAGING_CC_SWITCH_*`` lines of ``packaging/shared/constants.py``
        and each platform's digest of ``cc_switch.json``.

    Raises:
        SystemExit: When an archive of a pinned target is missing.
    """
    upstream, recipe = version.rsplit("-", 1)
    digests = {}
    for target in HEADLESS_TARGETS:
        path = directory / archive_name(target, version)
        if not path.is_file():
            raise SystemExit(f"{directory} holds no {path.name}")
        digests[target] = hashlib.sha256(path.read_bytes()).hexdigest()
    lines = [
        f'PACKAGING_CC_SWITCH_UPSTREAM_VERSION = "{upstream}"',
        f'PACKAGING_CC_SWITCH_RECIPE = "{recipe}"',
        "PACKAGING_CC_SWITCH_ASSETS = {",
    ]
    for (os_name, machine), (asset, _digest) in PACKAGING_CC_SWITCH_ASSETS.items():
        target = asset.split(".", 1)[0]
        lines.append(
            f'    ("{os_name}", "{machine}"): ("{asset}", "{digests[target]}"),'
        )
    lines.append("}")
    lines.append("")
    lines.append("cc_switch.json:")
    for target, digest in digests.items():
        lines.append(f"  {target}: sha256:{digest}")
    return "\n".join(lines)


# --- helpers of this script ---


def _upstream_version(upstream_tag: str) -> str:
    """The desktop's version a tag names; the pin's for an empty tag."""
    if not upstream_tag:
        return PACKAGING_CC_SWITCH_UPSTREAM_VERSION
    if upstream_tag == "newest":
        upstream_tag = newest_tag()
    return upstream_tag.removeprefix("v")


def _version(upstream_tag: str, *, upstream: str = "") -> str:
    """The build's version, ``<upstream version>-<recipe>``."""
    return f"{upstream or _upstream_version(upstream_tag)}-{cc_switch_assets.recipe()}"


def _require(path: Path, text: str) -> None:
    """Stop when a file lacks an upstream text a change looks for."""
    if text not in path.read_text(encoding="utf-8"):
        raise SystemExit(f"{path} no longer holds {text!r}")


def _append_once(path: Path, text: str) -> None:
    """Append a text to a file that does not hold it yet."""
    held = path.read_text(encoding="utf-8")
    if text.strip() not in held:
        path.write_text(held.rstrip("\n") + "\n" + text, encoding="utf-8")


def _replace_once(path: Path, anchor: str, replacement: str) -> None:
    """Replace the first upstream text of a file, stopping when it is gone."""
    held = path.read_text(encoding="utf-8")
    if replacement in held:
        return
    if anchor not in held:
        raise SystemExit(f"{path} no longer holds {anchor!r}")
    path.write_text(held.replace(anchor, replacement, 1), encoding="utf-8")


def _run(command: list, **kwargs) -> None:
    """Run a build step with its output shown, stopping when it fails."""
    shown = " ".join(command[:6]) + (" ..." if len(command) > 6 else "")
    print(f"  $ {shown}", flush=True)
    if subprocess.run(command, check=False, **kwargs).returncode != 0:
        raise SystemExit(f"{' '.join(command[:3])} failed")


if __name__ == "__main__":
    sys.exit(main())
