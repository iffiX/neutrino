"""Build the Android app's apk, with the cores it carries.

    python3 packaging/build/build_client_android.py --variant debug --output-dir dist/

Runs on: Linux or macOS with JDK 17 and the Android SDK, ``ANDROID_HOME``
naming it. The transport library, the NetBird, Tailscale and EasyTier
programs and the RustDesk core come from the cores cache, or are built when
it does not have them, which needs what ``build_core_transport.py``,
``build_core_netbird.py``, ``build_core_tailscale.py``,
``build_core_easytier.py`` and ``build_core_rustdesk.py`` name. The app has
one edition and takes no ``--edition``; ``--release-sites`` stamps every release site into it as
``BuildConfig.RELEASE_SITES``, as a tag's build does.

Then ``gradlew assembleDebug`` or ``assembleRelease`` runs in
``client/android``. A release build is signed when the four variables
``ANDROID_KEYSTORE_B64``, ``ANDROID_KEYSTORE_PASSWORD``,
``ANDROID_KEY_ALIAS`` and ``ANDROID_KEY_PASSWORD`` are set, and unsigned
otherwise. The arm64-v8a apk is written as
``neutrino-client-<version>-android.apk``, the one published, and the x86_64
apk beside it as ``neutrino-client-<version>-android-x86_64.apk``, the one an
emulator runs. ``--cache-key`` prints the one name the cores are cached
under in CI, a digest of every core's own cache name, and builds nothing.

Not pure: runs the core builds and Gradle, writes the apks.
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packaging"))
from shared import edition_build  # noqa: E402
from shared import release_sites  # noqa: E402

BUILD_DIR = Path(__file__).resolve().parent
ANDROID_DIR = REPO_ROOT / "client" / "android"

# The scripts that put each core into the app, each with what it is run
# with, in the order they run.
CORE_SCRIPTS = (
    ("build_core_transport.py", ("--platform", "android")),
    ("build_core_netbird.py", ()),
    ("build_core_tailscale.py", ()),
    ("build_core_easytier.py", ()),
    ("build_core_rustdesk.py", ()),
)

# How many hex digits of the digest of every core's cache name the one
# cache name keeps.
CACHE_DIGEST_LENGTH = 16

# The four variables the Gradle build signs a release with.
SIGNING_VARIABLES = (
    "ANDROID_KEYSTORE_B64",
    "ANDROID_KEYSTORE_PASSWORD",
    "ANDROID_KEY_ALIAS",
    "ANDROID_KEY_PASSWORD",
)

# The machine whose apk is published, and the one an emulator runs.
PUBLISHED_ABI = "arm64-v8a"
EMULATOR_ABI = "x86_64"
# The package the apk files are named after.
PACKAGE_NAME = "neutrino-client"
# The Gradle property the release sites reach the app by, each site's two
# addresses parted by a space, as install.sh spells them; empty for none.
GRADLE_SITES_PROPERTY = "neutrinoReleaseSites"


def main() -> int:
    """Build the apks.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--variant", choices=("debug", "release"), default="debug", help="what to build"
    )
    parser.add_argument("--output-dir", default="dist", help="where to write the apks")
    parser.add_argument(
        "--cache-key", action="store_true", help="print the cores' cache name and stop"
    )
    release_sites.add_release_sites_argument(parser)
    arguments = parser.parse_args()
    release_sites.name_release_sites(arguments.has_release_sites)
    if arguments.cache_key:
        keys = [
            _run_core(script, *options, "--cache-key")
            for script, options in CORE_SCRIPTS
        ]
        names = " ".join(" ".join(keys).split())
        print(
            "cores-" + hashlib.sha256(names.encode()).hexdigest()[:CACHE_DIGEST_LENGTH]
        )
        return 0
    _check_tools()

    for script, options in CORE_SCRIPTS:
        _run_core(script, *options)
    signing = [name for name in SIGNING_VARIABLES if os.environ.get(name)]
    if arguments.variant == "release" and len(signing) != len(SIGNING_VARIABLES):
        print("the four signing variables are not all set; the release is unsigned")
    task = f"assemble{arguments.variant.capitalize()}"
    sites = " ".join(
        f"{site['files']} {site['latest']}"
        for site in release_sites.stamped_client_sites()
    )
    result = subprocess.run(
        [
            str(ANDROID_DIR / "gradlew"),
            "--no-daemon",
            f"-P{GRADLE_SITES_PROPERTY}={sites}",
            task,
        ],
        cwd=ANDROID_DIR,
        check=False,
    )
    shutil.rmtree(ANDROID_DIR / "app" / "build" / "signing", ignore_errors=True)
    if result.returncode != 0:
        raise SystemExit(f"gradlew {task} exited {result.returncode}")

    version = _version()
    output_dir = (REPO_ROOT / arguments.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    published = edition_build.asset_name("apk", name=PACKAGE_NAME, version=version)
    for abi, name in (
        (PUBLISHED_ABI, published),
        (EMULATOR_ABI, published.replace("-android", f"-android-{EMULATOR_ABI}", 1)),
    ):
        built = _built_apk(arguments.variant, abi)
        shutil.copyfile(built, output_dir / name)
        print(f"wrote {output_dir / name} ({built.stat().st_size // 1024 // 1024} MiB)")
    return 0


def _run_core(script: str, *arguments: str) -> str:
    """Run one core script, which puts its core into the app.

    The script's own bytes are what its cache name digests.

    Args:
        script: The script's name in this directory.
        *arguments: What it is run with.

    Returns:
        What it printed, when it was asked a question.

    Raises:
        SystemExit: When it fails.
    """
    command = [sys.executable, str(BUILD_DIR / script), *arguments]
    is_question = "--cache-key" in arguments
    result = subprocess.run(command, capture_output=is_question, text=True, check=False)
    if result.returncode != 0:
        raise SystemExit(f"{script} exited {result.returncode}")
    return (result.stdout or "").strip()


def _built_apk(variant: str, abi: str) -> Path:
    """The apk Gradle wrote for one machine.

    Args:
        variant: ``debug`` or ``release``.
        abi: The machine.

    Returns:
        Its path; a release built with no key carries ``-unsigned``.

    Raises:
        SystemExit: When Gradle wrote neither.
    """
    directory = ANDROID_DIR / "app" / "build" / "outputs" / "apk" / variant
    for name in (f"app-{abi}-{variant}.apk", f"app-{abi}-{variant}-unsigned.apk"):
        if (directory / name).is_file():
            return directory / name
    raise SystemExit(f"gradle wrote no {variant} apk for {abi} under {directory}")


def _version() -> str:
    """The version the app declares in its gradle.properties.

    Raises:
        SystemExit: When it declares none.
    """
    for line in (ANDROID_DIR / "gradle.properties").read_text("utf-8").splitlines():
        if line.startswith("neutrinoVersion="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("client/android/gradle.properties declares no neutrinoVersion")


def _check_tools() -> None:
    """Refuse to start without Java and the Android SDK.

    Raises:
        SystemExit: When either is missing.
    """
    if shutil.which("java") is None:
        raise SystemExit("JDK 17 is needed and java is not on the path")
    if not os.environ.get("ANDROID_HOME"):
        raise SystemExit("the Android SDK is needed and ANDROID_HOME is not set")


if __name__ == "__main__":
    sys.exit(main())
