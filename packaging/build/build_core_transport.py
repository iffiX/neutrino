"""The transport's library for the phone apps: ``Mobile.xcframework`` for iOS,
``transport.aar`` for Android.

    python3 packaging/build/build_core_transport.py
    python3 packaging/build/build_core_transport.py --platform android

Runs on: macOS with Xcode for iOS, Linux or macOS with ``ANDROID_HOME`` and
``ANDROID_NDK_HOME`` set for Android, both with the pinned Go; ``gomobile``
and ``gobind`` are installed at the version ``transport/go.mod`` pins when
they are missing.

``gomobile bind`` over ``transport/mobile`` writes, for iOS
(``-target ios,iossimulator -iosversion 16.0``), the framework with its device
and Simulator slices, copied to
``client/ios/cores/transport/Mobile.xcframework``; for Android
(``-target android/arm64,android/amd64 -androidapi 26``, Java package
``io.github.iffix.neutrino.gomobile``), the library for the two machines the
app ships (arm64-v8a for phones, x86_64 for the emulator), loadable on
phones with 16 KB pages, copied to ``client/android/app/libs/transport.aar``;
``-checklinkname=0`` lets ``wlynxg/anet``, which reads the phone's
interfaces where Android refuses Go's own call, reach into the standard
library by linkname.
An app loads one gomobile library, and the transport is the only one each
app carries; the virtual network engines run as programs of their own. Each
is cached under
``~/.cache/neutrino/cores/transport-<sources>-<abi>-<recipe>/`` as every core
is, ``<sources>`` being a digest of the transport's Go files and ``<abi>``
``ios-arm64+simulator`` or ``arm64-v8a+x86_64``. ``--cache-key`` prints that
cache name and builds nothing.

Not pure: compiles and writes into the app's tree.
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
from shared import cores_cache  # noqa: E402
from shared import go_build  # noqa: E402

TRANSPORT_MOBILE_PACKAGE = "./mobile"
TRANSPORT_MOBILE_RECIPE = cores_cache.recipe(Path(__file__).resolve())
# Each platform's bind: its arguments beyond the package, the file written,
# the machines it holds as the cache names them, and where the app takes it.
TRANSPORT_MOBILE_PLATFORMS = {
    "ios": {
        "arguments": ["-target", "ios,iossimulator", "-iosversion", "16.0"],
        "ldflags": "-s -w",
        "library": "Mobile.xcframework",
        "abi": "ios-arm64+simulator",
        "output": REPO_ROOT / "client" / "ios" / "cores" / "transport",
    },
    "android": {
        "arguments": [
            "-target",
            "android/arm64,android/amd64",
            "-androidapi",
            "26",
            "-javapkg",
            "io.github.iffix.neutrino.gomobile",
        ],
        "ldflags": "-s -w -checklinkname=0 -extldflags=-Wl,-z,max-page-size=16384",
        "library": "transport.aar",
        "abi": "arm64-v8a+x86_64",
        "output": REPO_ROOT / "client" / "android" / "app" / "libs",
    },
}


def bind(target: dict, output: Path) -> None:
    """Run ``gomobile bind`` for one platform into its library.

    Args:
        target: One value of :data:`TRANSPORT_MOBILE_PLATFORMS`.
        output: The library to write.

    Raises:
        SystemExit: When the bind fails.
    """
    tools = go_build.install_gomobile()
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(tools / "gomobile"),
        "bind",
        *target["arguments"],
        "-trimpath",
        "-ldflags",
        target["ldflags"],
        "-o",
        str(output),
        TRANSPORT_MOBILE_PACKAGE,
    ]
    print(" ".join(command))
    environment = dict(
        os.environ,
        PATH=f"{tools}{os.pathsep}{os.environ.get('PATH', '')}",
        GOTOOLCHAIN="local",
    )
    result = subprocess.run(
        command, cwd=REPO_ROOT / "transport", env=environment, check=False
    )
    if result.returncode != 0:
        raise SystemExit(f"gomobile bind exited {result.returncode}")


def main() -> int:
    """Build the library, or take it from the cache, and copy it into the app.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--platform",
        choices=sorted(TRANSPORT_MOBILE_PLATFORMS),
        default="ios",
        help="the app the library is for",
    )
    parser.add_argument(
        "--output", default="", help="the directory the library is copied to"
    )
    parser.add_argument(
        "--rebuild", action="store_true", help="build even when the cache has it"
    )
    parser.add_argument(
        "--cache-key", action="store_true", help="print the cache name and stop"
    )
    arguments = parser.parse_args()
    target = TRANSPORT_MOBILE_PLATFORMS[arguments.platform]
    sources = go_build.transport_source_digest()
    if arguments.cache_key:
        print(
            cores_cache.cache_key(
                "transport", sources, target["abi"], TRANSPORT_MOBILE_RECIPE
            )
        )
        return 0
    cached = cores_cache.cache_dir(
        "transport", sources, target["abi"], TRANSPORT_MOBILE_RECIPE
    )
    if arguments.rebuild or not cores_cache.is_cached(cached):
        _check_tools(arguments.platform)
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="build_core_transport_") as scratch:
            built = Path(scratch) / "built"
            bind(target, built / target["library"])
            for extra in built.glob("*-sources.jar"):
                extra.unlink()
            cores_cache.store(built, cached)
        print(
            f"transport {sources} built in {time.monotonic() - started:.0f}s: {cached}"
        )
    else:
        print(f"transport {sources} from the cache: {cached}")
    output = Path(arguments.output or target["output"]).resolve()
    install_library(cached / target["library"], output)
    return 0


def install_library(source: Path, destination: Path) -> None:
    """Copy the library, a file or a directory tree, from the cache into the app.

    Args:
        source: The library in the cache.
        destination: The directory in the app the library goes to.

    Raises:
        FileNotFoundError: When the cache holds no library.
    """
    if not source.exists():
        raise FileNotFoundError(f"{source} is not in the cache")
    target = destination / source.name
    if target.is_dir():
        shutil.rmtree(target)
    destination.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, target)
    else:
        shutil.copy2(source, target)
    print(f"  {source.name} -> {destination}")


def _check_tools(target: str) -> None:
    """Refuse to build without the tools one platform's bind needs.

    Args:
        target: ``ios`` or ``android``.

    Raises:
        SystemExit: When a tool or an Android variable is missing.
    """
    go_build.require_go()
    if target == "ios":
        if platform.system() != "Darwin":
            raise SystemExit("the iOS framework is built on macOS with Xcode")
        if shutil.which("xcodebuild") is None:
            raise SystemExit(
                "xcodebuild is needed to build the iOS framework and is not on the path"
            )
        return
    for variable in ("ANDROID_HOME", "ANDROID_NDK_HOME"):
        if not os.environ.get(variable):
            raise SystemExit(
                f"{variable} is needed to build the Android library and is not set"
            )


if __name__ == "__main__":
    sys.exit(main())
