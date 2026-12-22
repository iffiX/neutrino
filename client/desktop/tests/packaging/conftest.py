"""The build scripts on the import path, the way they put each other there.

``client/desktop/packaging``, the repository's own ``packaging`` and its
``build`` directory are not packages — importing either of the first two as
one would shadow the ``packaging`` distribution the tooling itself uses — so
all three go on the path. The package's own modules and the target scripts
are imported by their own names, the shared ones as ``shared.<module>``.
"""

import io
import sys
import tarfile
import zipfile
from pathlib import Path

PACKAGING_DIR = Path(__file__).resolve().parent.parent.parent / "packaging"
SHARED_PACKAGING_DIR = PACKAGING_DIR.parents[2] / "packaging"
BUILD_SCRIPTS_DIR = SHARED_PACKAGING_DIR / "build"

for directory in (SHARED_PACKAGING_DIR, BUILD_SCRIPTS_DIR, PACKAGING_DIR):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))


import pytest  # noqa: E402

# The targets the release builds the Go programs for.
GO_TARGETS = (
    "linux-amd64",
    "linux-arm64",
    "windows-amd64",
    "darwin-arm64",
    "darwin-amd64",
)


@pytest.fixture(autouse=True)
def go_programs(tmp_path, monkeypatch):
    """The transport and tailscaled the release built for every target, under a
    temporary dist/go."""
    import payload

    root = tmp_path / "dist" / "go"
    for target in GO_TARGETS:
        suffix = ".exe" if target.startswith("windows") else ""
        (root / target).mkdir(parents=True)
        for name in ("neutrino_transport", "tailscaled", "tailscale"):
            program = root / target / (name + suffix)
            label = b"transport" if name == "neutrino_transport" else name.encode()
            program.write_bytes(label + b" for " + target.encode())
    monkeypatch.setattr(payload, "GO_PROGRAMS_DIR", root)
    return root


# The version the stand-in cc-switch-headless archives are built as.
CC_SWITCH_BUILT_VERSION = "4.0.51-1a2b3c4d"


@pytest.fixture(autouse=True)
def cc_switch_builds(tmp_path, monkeypatch):
    """The cc-switch-headless archive the release built for every target,
    under a temporary dist/cc_switch_headless."""
    from shared import cc_switch_assets
    from shared.constants import PACKAGING_CC_SWITCH_ASSETS

    root = tmp_path / "dist" / "cc_switch_headless"
    root.mkdir(parents=True)
    for asset in sorted(set(PACKAGING_CC_SWITCH_ASSETS.values())):
        path = root / f"cc-switch-headless-v{CC_SWITCH_BUILT_VERSION}-{asset}"
        binary = b"switcher for " + asset.encode()
        if asset.endswith(".zip"):
            with zipfile.ZipFile(path, "w") as opened:
                opened.writestr("cc-switch-headless.exe", binary)
            continue
        member = tarfile.TarInfo("cc-switch-headless")
        member.size = len(binary)
        with tarfile.open(path, "w:gz") as opened:
            opened.addfile(member, io.BytesIO(binary))
    monkeypatch.setattr(cc_switch_assets, "CC_SWITCH_RELEASE_DIR", root)
    return root
