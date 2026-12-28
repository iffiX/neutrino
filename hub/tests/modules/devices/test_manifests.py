"""The shipped manifests and the loader that refuses any other shape.

What the panel offers, what the catalog resolves, what the cache fetches and
what an agent installs all read these files, so the modules the design names
are pinned here as shipped: the two the agent's own package carries, the
three the system holds or installs, Gitea as a pinned release binary, the
programs run as an account from their pinned archives, and cc-switch beside
them as no module. Every platform entry names a runner and one of the five
install methods with the params its method fixes, and every artifact a kind
and a digest of its kind's form, or the loader refuses the manifest. A
``uv_lock`` names its lock beside the manifest and its entry no
``releases``, a ``git-tree:`` digest stands on a ``tar_gz`` alone, and
ComfyUI's four entries name the sha256 of each lock they ship.
"""

import copy
import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

from neutrino_hub.exceptions import AgentArtifactFetchError
from neutrino_hub.modules.devices import manifests as manifests_module
from neutrino_hub.modules.devices.agent_module_cache import AgentModuleCache
from neutrino_hub.modules.devices.catalog import resolve_module
from neutrino_hub.modules.devices.manifests import (
    artifact_file,
    chosen_components,
    component_capabilities,
    component_recipe,
    entry_components,
    is_obsolete,
    artifact_sources,
    entry_artifacts,
    entry_params,
    entry_requires,
    entry_version,
    guest_login_of,
    is_digest_checked,
    is_made_artifact,
    load_module_manifests,
    load_tool_manifests,
    manifest_methods,
    missing_requirement,
    module_recipe,
    platform_keys,
    resolve_platform_entry,
)
from neutrino_hub.modules.devices.module_releases import is_locked
from neutrino_hub.utils.source_fetch import unchecked_digest
from neutrino_hub.web.constants import WEB_LANGUAGES

GITEA_VERSION = "1.27.3"
# Git for Windows' MinGit for 64-bit Windows, which Gitea runs as its git on
# Windows: the release, the file, and the digest GitHub gives the asset.
MINGIT_RELEASE = "v2.56.0.windows.4"
MINGIT_FILE = "MinGit-2.56.0.4-64-bit.zip"  # scan: allow
MINGIT_DIGEST = "sha256:e3bf78351fe777fba47ddee5950082f8a98bb0f02604fdc7ba3ee2cb68ffa877"  # scan: allow
# The checksums dl.gitea.com publishes beside each release binary, in its
# own .sha256 files. Each platform key to the file's name after the version,
# and its digest.
GITEA_DIGESTS = {
    "linux-amd64": (
        "linux-amd64",
        "4da93c2c10b6980c359bcb86d5573ebfd7770e2e151756534edee24c8c12d971",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64",
        "04c086d36dba793546e331484a9da34571763efdfa77dc526cc98e0f10917e7b",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-10.12-amd64",
        "23964155add4490ed73733fa90ea63154b724ab6fe389b7a979db4ef3d7ed8ce",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-10.12-arm64",
        "fd83383e05a4185e8f852563a7599f5d8f3e18ede00d412c0f9f044771aef162",  # scan: allow
    ),
    "windows-amd64": (
        "windows-4.0-amd64.exe",
        "d9ed1fc48ec33a8cb97d7fed3882b4e159efc3fcae3a77d0d240e250d5bf6e21",  # scan: allow
    ),
}

VSCODE_VERSION = "1.140.0"
VSCODE_COMMIT = "07f806f999227108933c2e30515b26eecc1fda74"  # scan: allow
# What update.code.visualstudio.com answered for each CLI build of that
# commit: the platform key, Microsoft's platform name, the archive's kind,
# its file and its sha256.
# What it answered for each desktop build of that commit, in the same shape.
VSCODE_DESKTOP_BUILDS = {
    "linux-amd64": (
        "linux-x64",
        "tar_gz",
        "code-stable-x64-1790759436.tar.gz",
        "d32031e9e213d59532af3cf32fcb8b357a1cdd10417967b4f5b5ba30436dc0dc",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64",
        "tar_gz",
        "code-stable-arm64-1790759311.tar.gz",
        "9609a7655c4bc2a101b343ff22aa91f6678b46d9565b914c0608bd7f2e577fa6",  # scan: allow
    ),
    "windows-amd64": (
        "win32-x64-archive",
        "zip",
        "VSCode-win32-x64-1.140.0.zip",
        "52f47072473375767d63ea5be9ffb96a3092124223fe5ce036834a299715014e",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64",
        "zip",
        "VSCode-darwin-arm64.zip",
        "86a64f1cc9f4e0b5fc44969530994742f4bd61e7b98d9637238c5e24b26593b0",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin",
        "zip",
        "VSCode-darwin.zip",
        "5f56ee60956865d79711dd8a1ceef7d94b72ba2c5539a1e46642db07a3d256d2",  # scan: allow
    ),
}
VSCODE_BUILDS = {
    "linux-amd64": (
        "cli-alpine-x64",
        "tar_gz",
        "vscode_cli_alpine_x64_cli.tar.gz",
        "938b4f5b4690102e0b5b805af6df42fe7f91e043608ceefd5786ed01e4a6fcd1",  # scan: allow
    ),
    "linux-arm64": (
        "cli-alpine-arm64",
        "tar_gz",
        "vscode_cli_alpine_arm64_cli.tar.gz",
        "6205d8b4787ea0a4e7f7e7f152b456db2fef5fcfd0bff3f130150ebf2886bc86",  # scan: allow
    ),
    "windows-amd64": (
        "cli-win32-x64",
        "zip",
        "vscode_cli_win32_x64_cli.zip",
        "ae2eb828dc2874a43e2ee840d036d2b415cebed29d22417042da145c4bdc6efe",  # scan: allow
    ),
    "darwin-arm64": (
        "cli-darwin-arm64",
        "zip",
        "vscode_cli_darwin_arm64_cli.zip",
        "352754c307ff1edb03ea01f55388e17b7e4e5bb1485aa62bcd2663b42ce5420c",  # scan: allow
    ),
    "darwin-amd64": (
        "cli-darwin-x64",
        "zip",
        "vscode_cli_darwin_x64_cli.zip",
        "ef91848ae48438f6589ad013a2ef795e5bd61568f1026042a4bdab934e6bedd4",  # scan: allow
    ),
}

CODE_SERVER_VERSION = "4.140.0"
# The sha256 of each of the publisher's release archives.
CODE_SERVER_BUILDS = {
    "linux-amd64": (
        "linux-amd64",
        "864c5d01c808ade57e4d12c708717be7a187219fded60428f263b9e2da9f6b48",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64",
        "ae4b07153f2037b06d24749bc8004221fcbf3ffe317038401be0452f541bf200",  # scan: allow
    ),
    "darwin-amd64": (
        "macos-amd64",
        "a5393b6eed4aa68b084e724c3c565f805abd996c609356043119f0323e40cf52",  # scan: allow
    ),
    "darwin-arm64": (
        "macos-arm64",
        "82c7144406ac31c373acfa786b6705c7c5463d895f728fde2cb94402b945b301",  # scan: allow
    ),
}
CODE_SERVER_RELEASES = "https://github.com/coder/code-server/releases/download/"
CODE_SERVER_MIRROR = "https://mirrors.ustc.edu.cn/github-release/coder/code-server/"

NODE_VERSION = "22.23.3"
# What nodejs.org/dist/v22.23.3/SHASUMS256.txt names for each build.
NODE_BUILDS = {
    "linux-amd64": (
        "linux-x64.tar.gz",
        "1084aa36196bba4c3a5e69a1ee388a6e4ff729dad09445fbcd434b28fe3c24af",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64.tar.gz",
        "5ced2d48d1d7198739b7f86804de0171aefb6823b684b12341d3321afc3cb0b2",  # scan: allow
    ),
    "windows-amd64": (
        "win-x64.zip",
        "2b0ff57b049cda1bbcea2240eec20467018713c1efe1f7360c2681859b90ed71",  # scan: allow
    ),
    "windows-arm64": (
        "win-arm64.zip",
        "33dad22e4cef5ee8f9fbb1b0d037fdacd0e56d12a4580f0d63f68b894deab535",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-x64.tar.gz",
        "8a677b0219178efd6eb0e475457c4afb452b521a92f6e67845a73bd85727f2a8",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64.tar.gz",
        "23b25245dcfb9af7262f8ff142e9e2e0af025368117329e7a7458a51e5922f53",  # scan: allow
    ),
}
NODE_SOURCES = [
    f"https://nodejs.org/dist/v{NODE_VERSION}/{{file}}",
    f"https://registry.npmmirror.com/-/binary/node/v{NODE_VERSION}/{{file}}",
]
CLOUDCLI_VERSION = "1.37.3"
# The integrity registry.npmjs.org gives @cloudcli-ai/cloudcli 1.37.3.
CLOUDCLI_INTEGRITY = "sha512-z9ewBL8imlK2IgfuribkbE2N/7XCV6z6cSevQFxaIAP3UdA3gzSI41MLMb+2RBEyiYgCAU6hPRPN7O1ZyK8RNw=="  # scan: allow
# The file an install's probe reads on each host of better-sqlite3's binary.
BETTER_SQLITE3_PROBE = "/v12.6.2/better-sqlite3-v12.6.2-node-v127-linux-x64.tar.gz"

DSH_VERSION = "0.3.0-rc.4"
# The integrity registry.npmjs.org gives @deepseek-ai/dsh 0.3.0-rc.4.
DSH_INTEGRITY = "sha512-oFCpk2UMNSwwVECCq7HIbOD7zwg7z9CXkaDKXhUd00AdsE7fG6WFd4P32AN+qmO+uwvloK5QqHMReu1823p37Q=="  # scan: allow
DSH_NODE_VERSION = "24.22.3"
# What nodejs.org/dist/v24.22.3/SHASUMS256.txt names for each build.
DSH_NODE_BUILDS = {
    "linux-amd64": (
        "linux-x64.tar.gz",
        "061ec3e3062115705b56b51fa9cc330ab50d34b6969387d4e4b1a50c6809acc2",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64.tar.gz",
        "261af2af250dfd7e9f25cf151d1b2713a0adf8f10a9ad116c4947f68627affe8",  # scan: allow
    ),
    "windows-amd64": (
        "win-x64.zip",
        "e612af99f626ab415ea225af6bce5c971feb448cb5cae250bb1c3fa50c5f7d9f",  # scan: allow
    ),
    "windows-arm64": (
        "win-arm64.zip",
        "b3cc74a295b39d4f273271e96f58c06dd2b35757ca12abec64c7d0598b434f14",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-x64.tar.gz",
        "977614af0504c81045e7fd85596dbca0e5f951b96681516dadafedcca8c447f7",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64.tar.gz",
        "ff6e17d4874b76d272212b908cc020d6e815fba5a6c7eaaa06add725840307fd",  # scan: allow
    ),
}
DSH_NODE_SOURCES = [
    f"https://nodejs.org/dist/v{DSH_NODE_VERSION}/{{file}}",
    f"https://registry.npmmirror.com/-/binary/node/v{DSH_NODE_VERSION}/{{file}}",
]
# pnpm at the version DSH's repository names in packageManager, and the
# integrity registry.npmjs.org gives its tarball.
DSH_PNPM = {
    "name": "pnpm",
    "kind": "tar_gz",
    "directory": "pnpm",
    "file": "pnpm/-/pnpm-11.28.5.tgz",
    "digest": "sha512-SEVj0wtMKtJ8tIqpT/KzAtvOvI/2vyiBbCWJiG4UbOf3bzVPO8GkOOb16XaMMCqgpvet2CMpA81M+BQmy8FNng==",  # scan: allow
    "source_set": "npm",
}
# PyPI's msvc-runtime wheel for each Windows build, its path and sha256.
DSH_VC_RUNTIME_BUILDS = {
    "windows-amd64": (
        "win_amd64",
        "c2/6e/7ba5696e9d8c1bcb01352f06e441497c308e84f75aba598400646ab31ca7",
        "f3c3ac4f733a774f6ae209567e533bfde6f72dc1c10977733bfe09ce01e5b624",  # scan: allow
    ),
    "windows-arm64": (
        "win_arm64",
        "e3/ab/c21892fbc87d39ebd9763759d1ee499f9938ab4ce4e49e089ea020e6aaab",
        "52f9fd6e089eac9d72607d3ac4ffebcd5f0d6f940fca83db8a9c12ca11b1c26c",  # scan: allow
    ),
}

CODEG_VERSION = "0.49.0"
# The sha256 of each server bundle, from the publisher's own .sha256 sidecar.
CODEG_SERVER_BUILDS = {
    "linux-amd64": (
        "linux-x64.tar.gz",
        "a80cb8e18cc0ac84bcef6c3e9a4d302cc6c23b33dc6fb2c37a6203b528625a44",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64.tar.gz",
        "d30e79b75cd1dd61cc349561f85081ee4219f915b9dc2480bde05a2b15784483",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-x64.tar.gz",
        "d12ed8c5c5e7f83918270a12c549ef14e4c79538e8dbef100e11aeb7166f233e",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64.tar.gz",
        "5f1687c2d007f9b5df8ebc14b53de3d9f586dc9e7db2913f4e70bc7060954810",  # scan: allow
    ),
    "windows-amd64": (
        "windows-x64.zip",
        "e0df91ac3262d88571f17c360979be1d9ffe4cabbd2497b798cedacda9c81bbe",  # scan: allow
    ),
}

PODMAN_RELEASES = "https://github.com/podman-container-tools/podman/releases/download/"
PODMAN_IMAGES = (
    "https://github.com/podman-container-tools/podman-machine-os/releases/download/"
)
# Each digest is the one the GitHub release API gives the asset; the msi and
# pkg ones are also in the Podman release's own shasums file. Per platform:
# the version, the floor, the verify, and each artifact's name, kind, file,
# digest and its first source filled in.
PODMAN_PINS = {
    "windows-amd64": (
        "6.1.4",
        "19041",
        '"C:\\Program Files\\Podman\\podman.exe" --version',
        [
            (
                "wsl",
                "msi",
                "wsl.3.0.3.0.x64.msi",
                "ae977286974255bd26bf925f00f40f5692c6b2084155cbc0563c09aea091f211",  # scan: allow
                "https://github.com/microsoft/WSL/releases/download/3.0.3/"
                "wsl.3.0.3.0.x64.msi",
            ),
            (
                "podman",
                "msi",
                "podman-installer-windows-amd64.msi",
                "4a05240054cb990629cbe098db090c5c7848c44162c11910cabb45ca75a40d53",  # scan: allow
                f"{PODMAN_RELEASES}v6.1.4/podman-installer-windows-amd64.msi",
            ),
            (
                "image",
                "tar_zst",
                "podman-machine.x86_64.wsl.tar.zst",
                "84c99d407af99d36e18d32327c86f57128d0e76f70c357fc4bc27f307be98738",  # scan: allow
                f"{PODMAN_IMAGES}v6.1.4/podman-machine.x86_64.wsl.tar.zst",
            ),
        ],
    ),
    "darwin-arm64": (
        "6.1.4",
        "13",
        "/opt/podman/bin/podman --version",
        [
            (
                "podman",
                "pkg",
                "podman-installer-macos-arm64.pkg",
                "48f675622f66233ca2116e67fdab41ed9dbcc25b48b78a8e6ef0be6549031d22",  # scan: allow
                f"{PODMAN_RELEASES}v6.1.4/podman-installer-macos-arm64.pkg",
            ),
            (
                "image",
                "raw_zst",
                "podman-machine.aarch64.applehv.raw.zst",
                "d92af11c2980615ad1645fd36999f5abb53e4118a7a19fc981fbaccf57de1737",  # scan: allow
                f"{PODMAN_IMAGES}v6.1.4/podman-machine.aarch64.applehv.raw.zst",
            ),
        ],
    ),
    "darwin-amd64": (
        "5.8.9",
        "13",
        "/opt/podman/bin/podman --version",
        [
            (
                "podman",
                "pkg",
                "podman-installer-macos-amd64.pkg",
                "3d600c6a1efd41445b56ed9864b9daba0765cfeae9d62604e87cf6c01b613403",  # scan: allow
                f"{PODMAN_RELEASES}v5.8.9/podman-installer-macos-amd64.pkg",
            ),
            (
                "image",
                "raw_zst",
                "podman-machine.x86_64.applehv.raw.zst",
                "eac6f4ca8e3b6c1abd6bd6f331f05eecf0779b4d601d13ed9815be521c4715af",  # scan: allow
                f"{PODMAN_IMAGES}v5.8.9/podman-machine.x86_64.applehv.raw.zst",
            ),
        ],
    ),
}

DEBIAN = {"os": "linux", "family": "debian", "arch": "amd64"}
RHEL = {"os": "linux", "family": "rhel", "arch": "amd64"}
WINDOWS = {"os": "windows", "family": "", "arch": "amd64", "version": "26100"}
MAC = {"os": "darwin", "family": "", "arch": "arm64", "version": "15.3.1"}
# Two release sites as a build stamps them.
SITES = (
    {
        "files": "https://releases.example/a/download/{tag}/",
        "latest": "https://releases.example/a/latest.json",
    },
    {
        "files": "https://releases.example/b/download/{tag}/",
        "latest": "https://releases.example/b/latest.json",
    },
)


def write_manifest(directory, name: str, manifest: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.json").write_text(json.dumps(manifest), encoding="utf-8")


@pytest.fixture
def manifests_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(manifests_module, "MANIFESTS_DIR", tmp_path)
    return tmp_path


def sample_artifact(**overrides) -> dict:
    artifact = {
        "name": "server",
        "kind": "tar_gz",
        "directory": "server",
        "file": "server-{version}.tar.gz",
        "digest": "sha256:" + "a" * 64,
        "sources": ["https://vendor.example/v{version}/{file}"],
    }
    artifact.update(overrides)
    return artifact


def sample_manifest() -> dict:
    """One valid module manifest: a system entry on Debian, a hub entry on amd64."""
    return {
        "name": "sample",
        "title": "Sample",
        "description": "A sample module",
        "publisher": "vendor/sample",
        "uninstall_data": {
            "is_deleted": False,
            "text": {"en": "Data stays.", "zh-CN": "数据留下。"},
        },
        "platforms": {
            "linux-debian": {
                "runner": "sample",
                "install": {
                    "method": "system",
                    "params": {
                        "version": "system",
                        "packages": ["sample"],
                        "verify": "sample --version",
                        "uninstall": {"packages": ["sample"], "post_uninstall": []},
                    },
                },
            },
            "windows-amd64": {
                "runner": "sample_machine",
                "min_version": "19041",
                "install": {
                    "method": "hub",
                    "params": {
                        "version": "2.0",
                        "releases": [
                            {
                                "kind": "github",
                                "sources": ["https://api.example"],
                                "repository": "vendor/sample",
                                "tag": "v{version}",
                            }
                        ],
                        "artifacts": [
                            sample_artifact(),
                            sample_artifact(
                                name="cli",
                                kind="npm",
                                package="@vendor/cli",
                                digest="sha512-" + "b" * 86 + "==",
                                source_set="npm",
                                sources=None,
                                hosts={
                                    "npm_config_cli_binary_host": ["https://h.example"]
                                },
                                hosts_probe={
                                    "npm_config_cli_binary_host": "/v1/cli.tar.gz"
                                },
                                directory=None,
                                file=None,
                            ),
                        ],
                        "verify": "sample --version",
                        "uninstall": {"post_uninstall": [], "is_data_kept": True},
                    },
                },
            },
        },
    }


def _without_nones(value):
    if isinstance(value, dict):
        return {
            key: _without_nones(item) for key, item in value.items() if item is not None
        }
    if isinstance(value, list):
        return [_without_nones(item) for item in value]
    return value


def valid_manifest() -> dict:
    return _without_nones(sample_manifest())


def hub_params(manifest: dict) -> dict:
    return manifest["platforms"]["windows-amd64"]["install"]["params"]


def system_params(manifest: dict) -> dict:
    return manifest["platforms"]["linux-debian"]["install"]["params"]


def packaging_constants():
    """The packaging pins, read from their file as the build reads them."""
    path = Path(__file__).resolve().parents[4] / "packaging/shared/constants.py"
    spec = importlib.util.spec_from_file_location("packaging_pins", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- the shipped manifests ---


def test_the_manifests_come_back_in_the_order_every_list_of_modules_shows():
    """The description table's order: the File share below Remote desktop."""
    assert list(load_module_manifests()) == [
        "terminal",
        "ssh_server",
        "remote_desktop",
        "samba",
        "gitea",
        "ollama",
        "comfyui",
        "vscode",
        "vs_codium",
        "code_server",
        "cloudcli",
        "codeg",
        "dsh",
        "codebuddy_code",
        "kimi_code",
        "claude_code",
        "codex",
        "opencode",
        "grok_build",
        "minimax_code",
        "qoder_cli",
        "copilot_cli",
        "gemini_cli",
        "pi",
        "agy",
        "grok_build_desktop",
        "zcode",
        "openidea",
        "siyuan",
        "podman",
        "hermes_webui",
        "ayakaleaf",
        "astrbot",
    ]


def test_every_shipped_entry_names_its_runner_and_method():
    shipped = {
        name: {
            key: (entry["runner"], entry["install"]["method"])
            for key, entry in manifest["platforms"].items()
        }
        for name, manifest in load_module_manifests().items()
    }

    agent = {key: None for key in ("linux", "windows", "darwin")}
    assert shipped["terminal"] == {key: ("terminal", "agent") for key in agent}
    assert shipped["remote_desktop"] == {
        key: ("remote_desktop", "agent") for key in agent
    }
    families = ("linux-debian", "linux-rhel", "linux-arch")
    assert shipped["samba"] == {
        **{key: ("samba", "system") for key in families},
        "windows": ("samba_native", "builtin"),
        "darwin": ("samba_native", "builtin"),
    }
    assert shipped["podman"] == {
        **{key: ("podman", "system") for key in families},
        **{key: ("podman_machine", "hub") for key in PODMAN_PINS},
    }
    for name, keys in (
        ("gitea", GITEA_DIGESTS),
        ("vscode", VSCODE_BUILDS),
        ("code_server", CODE_SERVER_BUILDS),
        ("cloudcli", NODE_BUILDS),
        ("codeg", CODEG_SERVER_BUILDS),
        ("dsh", DSH_NODE_BUILDS),
        ("codex", CODEX_BUILDS),
        ("claude_code", CLAUDE_CODE_BUILDS),
        ("opencode", OPENCODE_BUILDS),
        ("copilot_cli", COPILOT_CLI_BUILDS),
        ("gemini_cli", DSH_NODE_BUILDS),
        ("pi", PI_BUILDS),
        ("agy", AGY_BUILDS),
        ("kimi_code", KIMI_CODE_BUILDS),
    ):
        assert shipped[name] == {key: (name, "hub") for key in keys}, name


def test_every_shipped_manifest_names_its_publisher():
    publishers = {
        name: manifest["publisher"]
        for name, manifest in load_module_manifests().items()
    }

    assert publishers == {
        "remote_desktop": "Neutrino",
        "ssh_server": "Neutrino",
        "terminal": "Neutrino",
        "podman": "podman-container-tools/podman",
        "samba": "Samba Team",
        "gitea": "go-gitea/gitea",
        "ollama": "ollama/ollama",
        "comfyui": "Comfy-Org/ComfyUI",
        "vscode": "Microsoft",
        "vs_codium": "VSCodium",
        "code_server": "coder/code-server",
        "cloudcli": "siteboon/claudecodeui",
        "codeg": "spacering-net/codeg",
        "dsh": "deepseek-ai/deepseek-harness",
        "codex": "OpenAI",
        "claude_code": "Anthropic",
        "opencode": "Anomaly",
        "grok_build": "xAI",
        "minimax_code": "MiniMax",
        "codebuddy_code": "Tencent",
        "qoder_cli": "Qoder",
        "copilot_cli": "GitHub",
        "gemini_cli": "Google",
        "pi": "earendil-works/pi",
        "agy": "Google",
        "grok_build_desktop": "xAI",
        "zcode": "Z.ai",
        "openidea": "l0ng-ai/openidea",
        "kimi_code": "MoonshotAI/kimi-code",
        "siyuan": "siyuan-note/siyuan",
        "hermes_webui": "nesquena/hermes-webui and NousResearch/hermes-agent",
        "ayakaleaf": "ayaka-notes/ayakaleaf-pro",
        "astrbot": "AstrBotDevs/AstrBot",
    }


@pytest.mark.parametrize(
    "name",
    ["samba_mount", "cc_switch", "rustdesk"],
)
def test_the_modules_that_left_are_not_shipped_any_more(name):
    assert name not in load_module_manifests()


@pytest.mark.parametrize(
    "name, debian, rhel",
    [
        ("samba", ["samba"], ["samba", "samba-client"]),
    ],
)
def test_a_system_module_names_its_packages_per_family(name, debian, rhel):
    manifest = load_module_manifests()[name]

    for platform, packages in ((DEBIAN, debian), (RHEL, rhel)):
        params = resolve_module(manifest, platform)["recipe"]["params"]
        assert params["version"] == "system"
        assert params["packages"] == packages
        assert params["uninstall"] == {"packages": packages, "post_uninstall": []}


def test_containers_on_linux_names_podman_and_runc_and_keeps_runc():
    """podman-docker adds a docker command and conflicts with Docker CE. Every
    unit runs runc, since Ubuntu 22.04's crun 0.17 answers EPERM to
    fchmodat2; an uninstall keeps runc, which another program can run on.
    verify finds Podman alone: a missing runc is an install the agent owes
    only under installed or running, so a join that adopts a person's Podman
    stopped installs nothing."""
    manifest = load_module_manifests()["podman"]

    for key in ("linux-debian", "linux-rhel", "linux-arch"):
        assert entry_params(manifest["platforms"][key]) == {
            "version": "system",
            "packages": ["podman", "runc"],
            "verify": "podman --version",
            "uninstall": {"packages": ["podman"], "post_uninstall": []},
        }, key
    shipped = json.dumps(load_module_manifests())
    assert "podman-docker" not in shipped


@pytest.mark.parametrize("platform", [WINDOWS, MAC])
def test_samba_is_the_system_s_own_server_on_windows_and_macos(platform):
    key, entry = resolve_platform_entry(load_module_manifests()["samba"], platform)

    assert key == platform["os"]
    assert entry == {
        "runner": "samba_native",
        "install": {"method": "builtin", "params": {}},
    }


def test_terminal_and_remote_desktop_are_the_agent_s_on_every_system():
    for name in ("terminal", "remote_desktop"):
        manifest = load_module_manifests()[name]
        for platform in (DEBIAN, WINDOWS, MAC):
            assert resolve_module(manifest, platform)["recipe"] == {
                "runner": name,
                "method": "agent",
                "params": {},
            }, (name, platform)


def test_gitea_pins_the_release_binary_and_its_published_digest_per_machine():
    manifest = load_module_manifests()["gitea"]

    assert manifest["is_data_forward_only"] is True
    assert set(manifest["platforms"]) == set(GITEA_DIGESTS)
    for key, (asset, digest) in GITEA_DIGESTS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == GITEA_VERSION
        assert params["releases"] == [
            {
                "kind": "github",
                "sources": ["https://api.github.com"],
                "repository": "go-gitea/gitea",
                "tag": "v{version}",
            }
        ]
        *_mingit, artifact = entry_artifacts(manifest, entry)
        assert artifact["kind"] == "binary" and "directory" not in artifact
        assert artifact["digest"] == f"sha256:{digest}"
        file = f"gitea-{GITEA_VERSION}-{asset}"
        assert artifact_file(artifact, GITEA_VERSION) == file
        assert artifact_sources(artifact, GITEA_VERSION) == [
            f"https://dl.gitea.com/gitea/{GITEA_VERSION}/{file}",
            f"https://github.com/go-gitea/gitea/releases/download/v{GITEA_VERSION}/{file}",
        ]
        assert params.get("packages", []) == (
            ["git"] if key.startswith("linux") else []
        )
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}
    assert entry_params(manifest["platforms"]["linux-amd64"])["verify"] == (
        "/usr/local/bin/gitea --version"
    )
    assert entry_params(manifest["platforms"]["darwin-arm64"])["verify"] == (
        '"/Library/Application Support/Neutrino/agent/state/gitea/gitea" --version'
    )


def test_gitea_on_windows_brings_mingit_before_its_binary():
    manifest = load_module_manifests()["gitea"]

    for key, entry in manifest["platforms"].items():
        names = [artifact["name"] for artifact in entry_artifacts(manifest, entry)]
        assert names == (["git", "gitea"] if key == "windows-amd64" else ["gitea"])
    mingit, _binary = entry_artifacts(manifest, manifest["platforms"]["windows-amd64"])
    assert mingit == {
        "name": "git",
        "kind": "zip",
        "directory": "git",
        "file": MINGIT_FILE,
        "digest": MINGIT_DIGEST,
        "sources": [
            "https://github.com/git-for-windows/git/releases/download/"
            f"{MINGIT_RELEASE}/{{file}}",
            "https://registry.npmmirror.com/-/binary/git-for-windows/"
            f"{MINGIT_RELEASE}/{{file}}",
        ],
    }
    assert artifact_sources(mingit, "28.0.0") == [
        "https://github.com/git-for-windows/git/releases/download/"
        f"{MINGIT_RELEASE}/{MINGIT_FILE}",
        "https://registry.npmmirror.com/-/binary/git-for-windows/"
        f"{MINGIT_RELEASE}/{MINGIT_FILE}",
    ]


def test_the_modules_whose_data_moves_forward_only_are_flagged():
    flagged = {
        name
        for name, manifest in load_module_manifests().items()
        if manifest.get("is_data_forward_only") is True
    }

    assert flagged == {
        "gitea",
        "ayakaleaf",
        "astrbot",
        "codeg",
        "cloudcli",
        "dsh",
        "opencode",
    }


def test_gitea_resolves_by_machine_and_refuses_the_rest():
    manifest = load_module_manifests()["gitea"]

    assert resolve_platform_entry(manifest, DEBIAN)[0] == "linux-amd64"
    assert resolve_platform_entry(manifest, {**RHEL, "arch": "arm64"})[0] == (
        "linux-arm64"
    )
    assert resolve_platform_entry(manifest, {**DEBIAN, "arch": "armhf"}) == ("", None)
    assert resolve_platform_entry(manifest, WINDOWS)[0] == "windows-amd64"
    assert resolve_platform_entry(manifest, {**WINDOWS, "arch": "arm64"}) == ("", None)
    for arch in ("arm64", "amd64"):
        assert resolve_platform_entry(manifest, {**MAC, "arch": arch})[0] == (
            f"darwin-{arch}"
        )


@pytest.mark.parametrize(
    ("name", "program"),
    [
        ("cloudcli", "cloudcli\\node\\node.exe"),
        ("codeg", "codeg\\server\\codeg-server.exe"),
        ("dsh", "dsh\\node\\node.exe"),
        ("siyuan", "siyuan\\app\\resources\\kernel\\SiYuan-Kernel.exe"),
        ("gitea", "gitea\\gitea.exe"),
        ("ollama", "ollama\\ollama\\ollama.exe"),
    ],
)
def test_a_windows_verify_runs_the_unpacked_program_through_cmd(name, program):
    """The agent's shell on Windows is cmd.exe: it expands ``%ProgramData%``,
    and a program that is not there exits non-zero."""
    entries = load_module_manifests()[name]["platforms"]
    windows = [key for key in entries if key.startswith("windows")]

    assert windows
    for key in windows:
        assert entry_params(entries[key])["verify"] == (
            f'"%ProgramData%\\Neutrino\\agent\\state\\{program}" --version'
        ), key


def test_no_windows_verify_starts_powershell():
    for name, manifest in load_module_manifests().items():
        for key, entry in manifest["platforms"].items():
            verify = str(entry_params(entry).get("verify", "")).lower()
            if key.startswith("windows"):
                assert "powershell" not in verify, (name, key)


OLLAMA_BUILDS = {
    "linux-amd64": (
        "ollama-linux-amd64.tar.zst",
        "tar_zst",
        "sha256:cd138f8e33433ad7d5c227859e7dc04f6333e69fb1ad1729da5d972602064d7b",  # scan: allow
    ),
    "linux-arm64": (
        "ollama-linux-arm64.tar.zst",
        "tar_zst",
        "sha256:3c1ea88ea926ff2996ded5d2062a4fca3cccde198b2b3997603b10d121a8be67",  # scan: allow
    ),
    "windows-amd64": (
        "ollama-windows-amd64.zip",
        "zip",
        "sha256:fa72024c5efea1161a595d09838e045f2a100feb8ab0c01f4d5b3c9d92c64130",  # scan: allow
    ),
    "darwin": (
        "ollama-darwin.tgz",
        "tar_gz",
        "sha256:f6eb3742fafa6ed9bfe337ddcb8047a4fc369bb75f4eb4097761624e19c012ac",  # scan: allow
    ),
}


def test_ollama_pins_the_publishers_release_archive_per_platform_from_github_and_sourceforge():
    """Linux names zstd for its unpack and a verify that also passes on a
    person's unit; macOS starts at 14, Ollama's own floor."""
    manifest = load_module_manifests()["ollama"]

    assert set(manifest["platforms"]) == set(OLLAMA_BUILDS)
    assert "web_share" not in manifest
    assert "is_data_forward_only" not in manifest
    for key, (file, kind, digest) in OLLAMA_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert entry["runner"] == "ollama"
        assert entry["install"]["method"] == "hub"
        assert params["version"] == "0.40.21"
        assert params["releases"] == [
            {
                "kind": "github",
                "sources": ["https://api.github.com"],
                "repository": "ollama/ollama",
                "tag": "v{version}",
            }
        ]
        [artifact] = params["artifacts"]
        assert artifact == {
            "name": "ollama",
            "kind": kind,
            "directory": "ollama",
            "file": file,
            "digest": digest,
            "sources": [
                "https://github.com/ollama/ollama/releases/download/v{version}/{file}",
                "https://downloads.sourceforge.net/project/ollama.mirror/v{version}/{file}",
            ],
        }
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}
        assert params.get("packages", []) == (
            ["zstd"] if key.startswith("linux") else []
        )
    assert manifest["platforms"]["darwin"]["min_version"] == "14"
    assert "min_version" not in manifest["platforms"]["windows-amd64"]
    for key in ("linux-amd64", "linux-arm64"):
        assert entry_params(manifest["platforms"][key])["verify"] == (
            '"/var/lib/neutrino/agent/ollama/ollama/bin/ollama" --version'
            " || test -f /etc/systemd/system/ollama.service"
            " -o -f /usr/lib/systemd/system/ollama.service"
            " -o -f /lib/systemd/system/ollama.service"
        )
    assert entry_params(manifest["platforms"]["darwin"])["verify"] == (
        '"/Library/Application Support/Neutrino/agent/state/ollama/ollama/ollama"'
        " --version"
    )


def test_vscode_pins_microsofts_cli_and_desktop_per_platform_at_one_build():
    """Microsoft's address is the one source; the CLI lands in ``cli`` and
    the desktop program in ``desktop``, each feed answering for its one
    artifact."""
    manifest = load_module_manifests()["vscode"]

    assert set(manifest["platforms"]) == set(VSCODE_BUILDS)
    assert list(manifest["components"]) == ["web", "desktop"]
    for key, (platform_name, kind, file, digest) in VSCODE_BUILDS.items():
        desktop_name, desktop_kind, desktop_file, desktop_digest = (
            VSCODE_DESKTOP_BUILDS[key]
        )
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == VSCODE_VERSION
        assert params["releases"] == [
            {
                "kind": "vscode_update",
                "sources": ["https://update.code.visualstudio.com"],
                "platform": platform_name,
                "artifact": "cli",
            },
            {
                "kind": "vscode_update",
                "sources": ["https://update.code.visualstudio.com"],
                "platform": desktop_name,
                "artifact": "desktop",
            },
        ]
        cli, desktop = entry_artifacts(manifest, entry)
        assert (cli["name"], cli["kind"], cli["component"], cli["directory"]) == (
            "cli",
            kind,
            "web",
            "cli",
        )
        assert (desktop["kind"], desktop["component"], desktop["directory"]) == (
            desktop_kind,
            "desktop",
            "desktop",
        )
        for artifact, named, sha in (
            (cli, file, digest),
            (desktop, desktop_file, desktop_digest),
        ):
            assert artifact["digest"] == f"sha256:{sha}"
            assert artifact_sources(artifact, VSCODE_VERSION) == [
                "https://vscode.download.prss.microsoft.com/dbazure/download/stable/"
                f"{VSCODE_COMMIT}/{named}"
            ]
        assert "min_version" not in entry


@pytest.mark.parametrize(
    "key, web, desktop",
    [
        (
            "linux-amd64",
            "/var/lib/neutrino/agent/vscode/cli/code --version",
            "test -f /var/lib/neutrino/agent/vscode/desktop/resources/app/package.json",
        ),
        (
            "windows-amd64",
            '"%ProgramData%\\Neutrino\\agent\\state\\vscode\\cli\\code.exe" --version',
            'if exist "%ProgramData%\\Neutrino\\agent\\state\\vscode\\desktop\\Code.exe"'
            " (exit 0) else (exit 1)",
        ),
        (
            "darwin-arm64",
            '"/Library/Application Support/Neutrino/agent/state/vscode/cli/code"'
            " --version",
            'test -f "/Library/Application Support/Neutrino/agent/state/vscode/desktop/'
            'Visual Studio Code.app/Contents/Info.plist"',
        ),
    ],
)
def test_vscode_verifies_each_component_where_the_agent_unpacks_it(key, web, desktop):
    """The desktop program is a file test: Electron run as root or SYSTEM
    refuses, or takes minutes."""
    verify = entry_params(load_module_manifests()["vscode"]["platforms"][key])["verify"]

    assert verify == {"web": web, "desktop": desktop}


@pytest.mark.parametrize(
    "key, desktop",
    [
        (
            "linux-amd64",
            "test -f /var/lib/neutrino/agent/vs_codium/desktop/resources/app/package.json",
        ),
        (
            "windows-amd64",
            'if exist "%ProgramFiles%\\VSCodium\\VSCodium.exe" (exit 0) else (exit 1)',
        ),
        (
            "darwin-arm64",
            'test -f "/Library/Application Support/Neutrino/agent/state/vs_codium/'
            'desktop/VSCodium.app/Contents/Info.plist"',
        ),
    ],
)
def test_vscodium_verifies_its_desktop_program_by_a_file_alone(key, desktop):
    verify = entry_params(load_module_manifests()["vs_codium"]["platforms"][key])[
        "verify"
    ]

    assert verify["desktop"] == desktop


@pytest.mark.parametrize(
    "key, web",
    [
        (
            "linux-amd64",
            "test -f /var/lib/neutrino/agent/vs_codium/web/out/server-main.js",
        ),
        (
            "windows-amd64",
            'if exist "%ProgramData%\\Neutrino\\agent\\state\\vs_codium\\web\\out\\'
            'server-main.js" (exit 0) else (exit 1)',
        ),
        (
            "darwin-arm64",
            'test -f "/Library/Application Support/Neutrino/agent/state/vs_codium/'
            'web/out/server-main.js"',
        ),
    ],
)
def test_vscodium_verifies_its_web_server_by_a_file_alone(key, web):
    verify = entry_params(load_module_manifests()["vs_codium"]["platforms"][key])[
        "verify"
    ]

    assert verify["web"] == web


def test_vscode_names_its_desktop_shortcut_on_each_system():
    desktop = load_module_manifests()["vscode"]["components"]["desktop"]["desktop"]

    assert desktop["name"] == "VS Code"
    assert desktop["programs"] == {
        "linux": "desktop/code",
        "windows": "desktop/Code.exe",
        "darwin": "desktop/Visual Studio Code.app",
    }
    assert desktop["icon"] == "desktop/resources/app/resources/linux/code.png"


VS_CODIUM_VERSION = "1.143.17232"
# What VSCodium's GitHub release 1.143.17232 names for each platform: the
# web server's file and digest, then the desktop program's kind, file and
# digest, each digest the asset's own and its .sha256 file's.
VS_CODIUM_BUILDS = {
    "linux-amd64": (
        "vscodium-reh-web-linux-x64-{version}.tar.gz",
        "0d1e00fa4e3564617aba798a88395d9a5fb507d771d711e0454bb1065a030f7c",  # scan: allow
        "tar_gz",
        "VSCodium-linux-x64-{version}.tar.gz",
        "ca1895aa040bd91a09c709d79eac7862d8c1aa0237fdc25b503deeb8bcd87efd",  # scan: allow
    ),
    "linux-arm64": (
        "vscodium-reh-web-linux-arm64-{version}.tar.gz",
        "5ad0ccbda2010e99dbb8306fbabfcfd91c80a56ad579ad7903f6635b95d0615f",  # scan: allow
        "tar_gz",
        "VSCodium-linux-arm64-{version}.tar.gz",
        "9f270ae242561812acd02be9cf5c13c848da359b356327adfe44b815a9532309",  # scan: allow
    ),
    "windows-amd64": (
        "vscodium-reh-web-win32-x64-{version}.tar.gz",
        "391348e8fcecce9a6a14907d9663d5d0a67726abb2a001a71aaabe2616613489",  # scan: allow
        "msi",
        "VSCodium-x64-updates-disabled-{version}.msi",
        "43da128c14e9091bcb34f4d80a47e2417c21a246d93fc49d9568576fa662b468",  # scan: allow
    ),
    "darwin-arm64": (
        "vscodium-reh-web-darwin-arm64-{version}.tar.gz",
        "2a33e8d5c39cad9a1f6c81a56c908367a60738f08ff72304ff42b62652c41b01",  # scan: allow
        "zip",
        "VSCodium-darwin-arm64-{version}.zip",
        "ade8f5e0ebf47e5ea9e2478844f150c68e43def192b6f8be05d0329d25ec0917",  # scan: allow
    ),
    "darwin-amd64": (
        "vscodium-reh-web-darwin-x64-{version}.tar.gz",
        "414a4d2ec2abd60d9a2704d0dd205c256e13ece2f162a3889b914e4a92fb2184",  # scan: allow
        "zip",
        "VSCodium-darwin-x64-{version}.zip",
        "6f11e188a16decf417623a94593370ee87fc40445d09c0ff49e30af57a5087f5",  # scan: allow
    ),
}
VS_CODIUM_SOURCES = [
    "https://github.com/VSCodium/vscodium/releases/download/{version}/{file}",
    "https://mirrors.tuna.tsinghua.edu.cn/github-release/VSCodium/vscodium/{version}/{file}",
]


@pytest.mark.parametrize(
    "family, packages",
    [
        ("debian", ["libegl1", "libgles2", "zstd"]),
        ("rhel", ["libglvnd-egl", "libglvnd-gles", "zstd"]),
        ("arch", ["libglvnd", "zstd"]),
        ("alpine", ["zstd"]),
    ],
)
@pytest.mark.parametrize("arch", ["amd64", "arm64"])
def test_openidea_installs_the_gl_libraries_its_appimage_loads_per_family(
    family, packages, arch
):
    manifest = load_module_manifests()["openidea"]
    platform = {"os": "linux", "family": family, "arch": arch}

    key, entry = resolve_platform_entry(manifest, platform)
    generic = manifest["platforms"][f"linux-{arch}"]

    assert entry_params(entry).get("packages") == packages
    assert key == (f"linux-{arch}" if family == "alpine" else f"linux-{family}-{arch}")
    assert _without_packages(entry_params(entry)) == _without_packages(
        entry_params(generic)
    )


def _without_packages(params: dict) -> dict:
    return {name: value for name, value in params.items() if name != "packages"}


@pytest.mark.parametrize("name", ["openidea", "grok_build_desktop"])
def test_a_zstd_appimage_s_linux_entries_install_zstd_for_its_icon(name):
    for key, entry in load_module_manifests()[name]["platforms"].items():
        if key.startswith("linux"):
            assert "zstd" in entry_params(entry)["packages"], key


def test_vs_codium_pins_its_web_server_and_desktop_program_per_platform():
    """VSCodium's GitHub release is the feed and the first source, TUNA's
    mirror the second; the web server lands in ``web`` and the desktop
    program in ``desktop``, an msi on Windows."""
    manifest = load_module_manifests()["vs_codium"]

    assert set(manifest["platforms"]) == set(VS_CODIUM_BUILDS)
    assert list(manifest["components"]) == ["web", "desktop"]
    assert manifest["components"]["desktop"]["desktop"]["programs"] == {
        "linux": "desktop/codium",
        "darwin": "desktop/VSCodium.app",
    }
    for key, (web_file, web_sha, kind, file, sha) in VS_CODIUM_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert entry["runner"] == "vs_codium"
        assert params["version"] == VS_CODIUM_VERSION
        assert params["releases"] == [
            {
                "kind": "github",
                "sources": ["https://api.github.com"],
                "repository": "VSCodium/vscodium",
                "tag": "{version}",
            }
        ]
        web, desktop = entry_artifacts(manifest, entry)
        assert web == {
            "name": "web",
            "component": "web",
            "kind": "tar_gz",
            "directory": "web",
            "file": web_file,
            "digest": f"sha256:{web_sha}",
            "sources": VS_CODIUM_SOURCES,
        }
        assert desktop == {
            "name": "desktop",
            "component": "desktop",
            "kind": kind,
            "directory": "desktop",
            "file": file,
            "digest": f"sha256:{sha}",
            "sources": VS_CODIUM_SOURCES,
        }
        assert set(params["verify"]) == {"web", "desktop"}
        assert "--version" not in params["verify"]["web"]
        assert "--version" not in params["verify"]["desktop"]


def test_code_server_is_the_one_module_no_longer_supported():
    assert load_module_manifests()["code_server"]["is_obsolete"] is True


def test_code_server_pins_coders_release_per_platform_with_its_mirror():
    manifest = load_module_manifests()["code_server"]

    assert set(manifest["platforms"]) == set(CODE_SERVER_BUILDS)
    for key, (build, digest) in CODE_SERVER_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == CODE_SERVER_VERSION
        (artifact,) = entry_artifacts(manifest, entry)
        assert (artifact["kind"], artifact["directory"]) == ("tar_gz", "release")
        assert artifact["digest"] == f"sha256:{digest}"
        name = f"code-server-{CODE_SERVER_VERSION}-{build}.tar.gz"
        assert artifact_sources(artifact, CODE_SERVER_VERSION) == [
            f"{CODE_SERVER_RELEASES}v{CODE_SERVER_VERSION}/{name}",
            f"{CODE_SERVER_MIRROR}v{CODE_SERVER_VERSION}/{name}",
        ]
        assert "code_server/release/lib/node" in params["verify"]
        assert "min_version" not in entry


def test_code_server_has_no_windows_entry_and_no_glibc_floor():
    manifest = load_module_manifests()["code_server"]

    assert resolve_platform_entry(manifest, WINDOWS) == ("", None)
    assert resolve_platform_entry(manifest, {**DEBIAN, "version": "2.27"})[0] == (
        "linux-amd64"
    )


def test_cloudcli_pins_node_and_its_npm_package_on_six_platforms():
    """Node.js unpacks under ``cloudcli/node`` with nodejs.org and npmmirror
    as its sources; the npm package keeps its registries and the hosts
    better-sqlite3's binary comes from, its digest npm's integrity."""
    manifest = load_module_manifests()["cloudcli"]

    assert set(manifest["platforms"]) == set(NODE_BUILDS)
    for key, (build, digest) in NODE_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == CLOUDCLI_VERSION
        assert params["releases"] == [
            {
                "kind": "npm",
                "sources": ["https://registry.npmjs.org"],
                "package": "@cloudcli-ai/cloudcli",
            }
        ]
        node, package = entry_artifacts(manifest, entry)
        assert (node["name"], node["directory"]) == ("node", "node")
        assert node["kind"] == ("zip" if build.endswith(".zip") else "tar_gz")
        assert node["file"] == f"node-v{NODE_VERSION}-{build}"
        assert node["digest"] == f"sha256:{digest}"
        assert node["sources"] == NODE_SOURCES
        assert package == {
            "name": "cloudcli",
            "kind": "npm",
            "package": "@cloudcli-ai/cloudcli",
            "digest": CLOUDCLI_INTEGRITY,
            "source_set": "npm",
            "hosts": {
                "npm_config_better_sqlite3_binary_host": [
                    "https://github.com/WiseLibs/better-sqlite3/releases/download",
                    "https://registry.npmmirror.com/-/binary/better-sqlite3",
                ]
            },
            "hosts_probe": {
                "npm_config_better_sqlite3_binary_host": BETTER_SQLITE3_PROBE,
            },
        }
        assert "node-v" not in params["verify"]
        assert "min_version" not in entry
    assert entry_params(manifest["platforms"]["linux-amd64"])["verify"] == (
        "/var/lib/neutrino/agent/cloudcli/node/bin/node --version"
    )
    assert entry_params(manifest["platforms"]["darwin-arm64"])["verify"] == (
        '"/Library/Application Support/Neutrino/agent/state/cloudcli/node/bin/node"'
        " --version"
    )


def test_codeg_pins_the_server_bundle_and_cloudclis_node_per_platform():
    """The server bundle from the publisher's release, its one source, and
    the Node.js build CloudCLI's manifest pins, each under its own
    directory; no Windows arm64, and no glibc floor."""
    manifest = load_module_manifests()["codeg"]
    cloudcli = load_module_manifests()["cloudcli"]

    assert set(manifest["platforms"]) == set(CODEG_SERVER_BUILDS)
    for key, (build, digest) in CODEG_SERVER_BUILDS.items():
        entry = manifest["platforms"][key]
        assert entry_params(entry)["version"] == CODEG_VERSION
        assert "min_version" not in entry
        server, node = entry_artifacts(manifest, entry)
        assert (server["name"], server["directory"]) == ("server", "server")
        assert server["kind"] == ("zip" if build.endswith(".zip") else "tar_gz")
        assert server["digest"] == f"sha256:{digest}"
        assert artifact_sources(server, CODEG_VERSION) == [
            "https://github.com/spacering-net/codeg/releases/download/"
            f"v{CODEG_VERSION}/codeg-server-{build}"
        ]
        cloudcli_node, _ = entry_artifacts(cloudcli, cloudcli["platforms"][key])
        assert node == cloudcli_node
        assert entry_params(entry)["uninstall"] == {
            "post_uninstall": [],
            "is_data_kept": True,
        }
    assert entry_params(manifest["platforms"]["linux-amd64"])["verify"] == (
        "/var/lib/neutrino/agent/codeg/server/codeg-server --version"
    )
    assert resolve_platform_entry(manifest, {**WINDOWS, "arch": "arm64"}) == ("", None)


def test_dsh_pins_node_24_pnpm_and_follows_its_npm_package_from_0_3_0_on_six_platforms():
    """Node.js 24 unpacks under ``dsh/node`` with nodejs.org and npmmirror as
    its sources, and pnpm's tarball from the npm set under ``dsh/pnpm``; on
    Windows the Visual C++ runtime's DLLs of the msvc-runtime wheel land in
    ``dsh/vc_runtime``; the npm package's digest is npm's integrity. Each
    entry names the package's npm feed, which lists its versions before a
    release from 0.3.0 up; macOS starts at 13.5."""
    manifest = load_module_manifests()["dsh"]

    assert manifest["title"] == "DeepSeek Harness"
    assert manifest["web_share"] == {"guest_login": "run_account"}
    assert set(manifest["platforms"]) == set(DSH_NODE_BUILDS)
    for key, (build, digest) in DSH_NODE_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert entry["runner"] == "dsh"
        assert params["version"] == DSH_VERSION
        assert params["releases"] == [
            {
                "kind": "npm",
                "sources": ["https://registry.npmjs.org"],
                "package": "@deepseek-ai/dsh",
                "is_prerelease_listed": True,
                "min_release": "0.3.0",
            }
        ], key
        assert not is_locked(manifest, entry), key
        assert entry.get("min_version") == (
            "13.5" if key.startswith("darwin") else None
        ), key
        artifacts = entry_artifacts(manifest, entry)
        node, pnpm, package = artifacts[0], artifacts[1], artifacts[-1]
        assert len(artifacts) == (4 if key in DSH_VC_RUNTIME_BUILDS else 3), key
        assert pnpm == DSH_PNPM
        if key in DSH_VC_RUNTIME_BUILDS:
            wheel, path, sha = DSH_VC_RUNTIME_BUILDS[key]
            assert artifacts[2] == {
                "name": "vc_runtime",
                "kind": "zip",
                "directory": "vc_runtime",
                "member": "msvc_runtime-14.51.36231.data/data/Scripts",
                "file": f"msvc_runtime-14.51.36231-cp313-cp313-{wheel}.whl",
                "digest": f"sha256:{sha}",
                "sources": [f"https://files.pythonhosted.org/packages/{path}/{{file}}"],
            }
        assert (node["name"], node["directory"]) == ("node", "node")
        assert node["kind"] == ("zip" if build.endswith(".zip") else "tar_gz")
        assert node["file"] == f"node-v{DSH_NODE_VERSION}-{build}"
        assert node["digest"] == f"sha256:{digest}"
        assert node["sources"] == DSH_NODE_SOURCES
        assert package == {
            "name": "dsh",
            "kind": "npm",
            "package": "@deepseek-ai/dsh",
            "digest": DSH_INTEGRITY,
            "source_set": "npm",
        }
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}
    assert entry_params(manifest["platforms"]["linux-amd64"])["verify"] == (
        "/var/lib/neutrino/agent/dsh/node/bin/node --version"
    )
    assert entry_params(manifest["platforms"]["darwin-arm64"])["verify"] == (
        '"/Library/Application Support/Neutrino/agent/state/dsh/node/bin/node"'
        " --version"
    )
    assert resolve_platform_entry(manifest, {**MAC, "version": "13.4"}) == ("", None)
    assert resolve_platform_entry(manifest, {**MAC, "version": "13.5"})[0] == (
        "darwin-arm64"
    )


# The command line programs npm installs into each enabled account, and
# CodeBuddy Code, with DeepSeek Harness's Node.js 24: npm's package, its
# tested version and the integrity registry.npmjs.org gives that version.
NPM_ACCOUNT_PACKAGES = {
    "grok_build": (
        "@xai-official/grok",
        "1.0.106",
        "sha512-ng2XjGXHLKWG0eXkBslLYJ50RKSDJ9qCyC2k0NWhZLTqSLOSrMZRIZ180/3maDshzT8Uvh0mf+AL+dFtUXgRHw==",  # scan: allow
    ),
    "minimax_code": (
        "@minimax-ai/code",
        "0.8.5",
        "sha512-gfQ65UZExEyujoBoQ9i+vtSChVm5xMY1+oGa7uavw+8V5EIHPddIODh2bqM9IZsMgb3oNs/+F9a3Hf/zZprxqA==",  # scan: allow
    ),
    "codebuddy_code": (
        "@tencent-ai/codebuddy-code",
        "2.190.0",
        "sha512-LwdkbqcHKvNdYO48/PnsodRCNwWLizYAq6HtBQYctQaOIXia926OVCCV9VctZzl6k7gCwYybnvWbqNC7ijXh8Q==",  # scan: allow
    ),
    "qoder_cli": (
        "@qoder-ai/qodercli",
        "1.1.108",
        "sha512-i5jDSLeJfD6DNC8PVCP7JnoiY36MpYOcV79hJYjyW0Nujy2e4992m1YdJz8Frl1QC64aklF0TKYkqv7lWKhSEQ==",  # scan: allow
    ),
}
# MiniMax Code's better-sqlite3 12.11.1 for Node.js 24's ABI 137.
MINIMAX_SQLITE_PROBE = "/v12.11.1/better-sqlite3-v12.11.1-node-v137-linux-x64.tar.gz"


@pytest.mark.parametrize("name", sorted(NPM_ACCOUNT_PACKAGES))
def test_each_npm_account_module_pins_node_24_and_lists_its_package_s_versions(name):
    """DeepSeek Harness's Node.js under ``<module>/node`` on six platforms,
    the npm package on the ``npm`` set at its tested version, and an ``npm``
    feed of the same package; macOS starts at 13.5. MiniMax Code's package
    also names better-sqlite3's binary hosts."""
    package_name, version, integrity = NPM_ACCOUNT_PACKAGES[name]
    manifest = load_module_manifests()[name]

    assert set(manifest["platforms"]) == set(DSH_NODE_BUILDS)
    assert ("web_share" in manifest) is (name == "codebuddy_code")
    assert "is_data_forward_only" not in manifest
    for key, (build, digest) in DSH_NODE_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert entry["runner"] == name
        assert params["version"] == version
        assert params["releases"] == [
            {
                "kind": "npm",
                "sources": ["https://registry.npmjs.org"],
                "package": package_name,
            }
        ]
        assert entry.get("min_version") == (
            "13.5" if key.startswith("darwin") else None
        ), key
        node, package = entry_artifacts(manifest, entry)
        assert node["file"] == f"node-v{DSH_NODE_VERSION}-{build}"
        assert node["digest"] == f"sha256:{digest}"
        assert node["sources"] == DSH_NODE_SOURCES
        hosts = {
            key: package.pop(key) for key in ("hosts", "hosts_probe") if key in package
        }
        assert package == {
            "name": name,
            "kind": "npm",
            "package": package_name,
            "digest": integrity,
            "source_set": "npm",
        }
        if name == "minimax_code":
            assert hosts == {
                "hosts": {
                    "npm_config_better_sqlite3_binary_host": [
                        "https://github.com/WiseLibs/better-sqlite3/releases/download",
                        "https://registry.npmmirror.com/-/binary/better-sqlite3",
                    ]
                },
                "hosts_probe": {
                    "npm_config_better_sqlite3_binary_host": MINIMAX_SQLITE_PROBE
                },
            }
        else:
            assert hosts == {}
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}
    assert entry_params(manifest["platforms"]["linux-arm64"])["verify"] == (
        f"/var/lib/neutrino/agent/{name}/node/bin/node --version"
    )
    assert entry_params(manifest["platforms"]["windows-arm64"])["verify"] == (
        f'"%ProgramData%\\Neutrino\\agent\\state\\{name}\\node\\node.exe" --version'
    )


# Codex's npm build per platform: npm's platform name, the target the
# tarball's vendor/ holds, and npm's integrity for 0.166.0, as
# registry.npmjs.org's document of @openai/codex names it.
CODEX_VERSION = "0.166.0"
CODEX_BUILDS = {
    "linux-amd64": (
        "linux-x64",
        "x86_64-unknown-linux-musl",
        "sha512-CxDm3+D1cpbGJeHrdzINoG+3wn9BVncP4qpZaaNYkxe8iPtRJOYyCJnnPoVjWRIBvI9vPKbRoifsMSA5xDaUpw==",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64",
        "aarch64-unknown-linux-musl",
        "sha512-w0ScAsBr9aZKtIFrh6HN6KU2yjKKeSCzYfbb7DB0Ccj4BYPzeZtUeQprbycLCwuX3AFQdbdjapmLho2iot74jQ==",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-x64",
        "x86_64-apple-darwin",
        "sha512-Vj5wXJPizKmrzNtnRNQf9PP6FJkG3iJU/UO3NE4WvkENZGoQfmImdwf4MVRI5NgwjSuC6LT0HbBRHPVVnwGHuw==",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64",
        "aarch64-apple-darwin",
        "sha512-5fWH6qqUInACcRADIewjlnRxDb4QLe0uriwehiZz0+viuAAB8I+WWefqw4xwHvyKaxeiGX4uK56+vrgfvFk3FQ==",  # scan: allow
    ),
    "windows-amd64": (
        "win32-x64",
        "x86_64-pc-windows-msvc",
        "sha512-NS8Ps5oG5r19pCrMCUXwUqOui6odnUIoBlQkrjCJ+h1k6KiwCzC/+mI9d3nSZCqFoVONPBTmqyq8NYq3YaFGyA==",  # scan: allow
    ),
    "windows-arm64": (
        "win32-arm64",
        "aarch64-pc-windows-msvc",
        "sha512-LWO1cyGlxbKgeUM7QJ1a6QMSsJi++3PqgIi6BmIUBoj/kzZqRIR69UDMQgeU/9izzJFYMSbwt++lHnUFyjQXlA==",  # scan: allow
    ),
}
# Claude Code's npm package per platform and npm's integrity for 2.1.311,
# as registry.npmjs.org's document of each platform package names it.
CLAUDE_CODE_VERSION = "2.1.311"
CLAUDE_CODE_BUILDS = {
    "linux-amd64": (
        "linux-x64",
        "sha512-dk1lVMt7n+NlYucKM7dLp/PfrK32pa/4oKQkacfazlSj8rG+hkH67wnDnaFG9Gs2al3OjK8PTVHgZ2WGHXoWUg==",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64",
        "sha512-yZwDmtXmoZcFcCjCaoznOKqjrjjdQyc6PVuh6brANqQcaKpP+WZGuFlgUjgQh86u8HBybHZBB60WWOumKpO6uQ==",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-x64",
        "sha512-DEMAnoIk6qVaZ7r+o/QsFH532HOO9c6I+0mE2WuTygq5H8Gr7jgzpK7HVB6d1xzAuliu6MEw32G+oo//gYuvqw==",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64",
        "sha512-PHxqWpXJ7ED6ZD+2xNiTfiPoK9Aq5siPMhZ2lLHwA1HB10XluHP4dSJ6YSA24Hb4cD/P3nTlhFMauk2VPdMMNA==",  # scan: allow
    ),
    "windows-amd64": (
        "win32-x64",
        "sha512-fKXnBqsAPxVeIc20kCdzI4GznhuCJxumy1ZbwkyIfgZRsZXKHzMaayrJ/Ro2O+Dfb/s9rG/gAqGkqJCsA3FgJg==",  # scan: allow
    ),
    "windows-arm64": (
        "win32-arm64",
        "sha512-Gc9o60Ji5RuP6xm7MBJsLUJE/AGymq8HF11idETBANHnLqg4uITD4O3tdOFE0yR7y6zEz2wl5D/7n4NlrY16Yg==",  # scan: allow
    ),
}
# OpenCode's npm package per platform, the baseline build on amd64, and
# npm's integrity for 2.4.2, as registry.npmjs.org's document of each
# platform package names it.
OPENCODE_VERSION = "2.4.2"
OPENCODE_BUILDS = {
    "linux-amd64": (
        "linux-x64-baseline",
        "sha512-MrvUZ8Utg/kKpsIIRu7NrShw20CLbibw482lprMHwJtTLLJfoRqrq9n12eV4LFe7iTtD35GkA/q4pn4/zIpWzw==",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64",
        "sha512-OCK0FwedJUQyY2oafpnSau6Fmd9KkLvkq6f2h2Lh6DFiRSh6FIutbbBicQbgJVlzgWJxG9B33sjmE4TBuw/xYQ==",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-x64-baseline",
        "sha512-A/31ZymVNpAnjxW8uZ3V9WpOKwk9TmPs05HTeDjBIDXyWyA19Rlf8OcXx1fu+KI5H4eTAE4ixMtpG8HzySt3qA==",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64",
        "sha512-vQr0GEmoWTqtd1u0JTmakB9Gy4E1gXGssEPTNc4rJAcXpWhcjnXaDqJ8VgD8cuC/qLz9BTC8aiGhEALMJ32GcA==",  # scan: allow
    ),
    "windows-amd64": (
        "windows-x64-baseline",
        "sha512-j/vMPQ0g7DOemDv1s1cFva9KNfek1NTPJvNASB5h4KOrvCSldT0VDaCXHlYCcYP4jZXO3oEU3ZFvnVYvT3VPbg==",  # scan: allow
    ),
    "windows-arm64": (
        "windows-arm64",
        "sha512-fwu7s/VGHWbKP21WJ1mo36xcdvATGIM+UpzHHqQeaYtxMXxljI3qOFDaVZce2PhbmryC/4k12J6bHl5PPF5Wuw==",  # scan: allow
    ),
}
NPM_REGISTRIES = [
    "https://registry.npmjs.org",
    "https://registry.npmmirror.com",
    "https://mirrors.cloud.tencent.com/npm",
]


def _state_path(key: str, *parts: str) -> str:
    """Where the agent unpacks a module on one platform key's system."""
    if key.startswith("windows"):
        return "%ProgramData%\\Neutrino\\agent\\state\\" + "\\".join(parts)
    if key.startswith("darwin"):
        return "/Library/Application Support/Neutrino/agent/state/" + "/".join(parts)
    return "/var/lib/neutrino/agent/" + "/".join(parts)


def test_codex_pins_openais_npm_build_per_platform_from_the_npm_set():
    """One tarball per platform, the {version}-<platform> build of
    @openai/codex under npm's integrity, fetched from the npm set alone and
    unpacked into codex/package; the versions from the npm feed of the
    package."""
    manifest = load_module_manifests()["codex"]

    assert manifest["title"] == "Codex"
    assert set(manifest["platforms"]) == set(CODEX_BUILDS)
    for key, (build, target, integrity) in CODEX_BUILDS.items():
        entry = manifest["platforms"][key]
        assert "min_version" not in entry and "requires" not in entry
        params = entry_params(entry)
        assert params["version"] == CODEX_VERSION
        assert params["releases"] == [
            {
                "kind": "npm",
                "sources": ["https://registry.npmjs.org"],
                "package": "@openai/codex",
            }
        ]
        (artifact,) = entry_artifacts(manifest, entry)
        assert artifact == {
            "name": "codex",
            "kind": "tar_gz",
            "directory": "package",
            "file": f"@openai/codex/-/codex-{{version}}-{build}.tgz",
            "digest": integrity,
            "source_set": "npm",
        }
        assert artifact_sources(artifact, CODEX_VERSION) == [
            f"{registry}/@openai/codex/-/codex-{CODEX_VERSION}-{build}.tgz"
            for registry in NPM_REGISTRIES
        ]
        program = "codex.exe" if key.startswith("windows") else "codex"
        path = _state_path(key, "codex", "package", "vendor", target, "bin", program)
        is_quoted = not key.startswith("linux")
        assert params["verify"] == (
            f'"{path}" --version' if is_quoted else f"{path} --version"
        )
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}


def test_claude_code_pins_anthropics_npm_package_per_platform_from_the_npm_set():
    """One tarball per platform, @anthropic-ai/claude-code-<platform> under
    npm's integrity, fetched from the npm set alone and unpacked into
    claude_code/package; the versions from each platform package's own npm
    feed; macOS 13 and Windows 10 1809 the floors."""
    manifest = load_module_manifests()["claude_code"]

    assert manifest["title"] == "Claude Code"
    assert set(manifest["platforms"]) == set(CLAUDE_CODE_BUILDS)
    for key, (build, integrity) in CLAUDE_CODE_BUILDS.items():
        entry = manifest["platforms"][key]
        package = f"@anthropic-ai/claude-code-{build}"
        floor = {"darwin": "13", "windows": "17763"}.get(key.split("-")[0])
        assert entry.get("min_version") == floor, key
        params = entry_params(entry)
        assert params["version"] == CLAUDE_CODE_VERSION
        assert params["releases"] == [
            {
                "kind": "npm",
                "sources": ["https://registry.npmjs.org"],
                "package": package,
            }
        ]
        (artifact,) = entry_artifacts(manifest, entry)
        assert artifact == {
            "name": "claude_code",
            "kind": "tar_gz",
            "directory": "package",
            "file": f"{package}/-/claude-code-{build}-{{version}}.tgz",
            "digest": integrity,
            "source_set": "npm",
        }
        assert artifact_sources(artifact, CLAUDE_CODE_VERSION) == [
            f"{registry}/{package}/-/claude-code-{build}-{CLAUDE_CODE_VERSION}.tgz"
            for registry in NPM_REGISTRIES
        ]
        program = "claude.exe" if key.startswith("windows") else "claude"
        path = _state_path(key, "claude_code", "package", program)
        is_quoted = not key.startswith("linux")
        assert params["verify"] == (
            f'"{path}" --version' if is_quoted else f"{path} --version"
        )
    assert resolve_platform_entry(manifest, {**MAC, "version": "12.7"}) == ("", None)
    assert resolve_platform_entry(manifest, {**WINDOWS, "version": "17134"}) == (
        "",
        None,
    )


def test_opencode_pins_the_publishers_npm_package_per_platform_from_the_npm_set():
    """One tarball per platform, @opencode/cli-<platform> under npm's
    integrity, the baseline build on amd64 and the glibc build on Linux,
    fetched from the npm set alone and unpacked into opencode/package; the
    versions from each platform package's own npm feed."""
    manifest = load_module_manifests()["opencode"]

    assert manifest["title"] == "OpenCode"
    assert manifest["is_data_forward_only"] is True
    assert set(manifest["platforms"]) == set(OPENCODE_BUILDS)
    for key, (build, integrity) in OPENCODE_BUILDS.items():
        entry = manifest["platforms"][key]
        package = f"@opencode/cli-{build}"
        assert "min_version" not in entry and "requires" not in entry
        assert build.endswith("-baseline") == key.endswith("amd64")
        assert "musl" not in build
        params = entry_params(entry)
        assert params["version"] == OPENCODE_VERSION
        assert params["releases"] == [
            {
                "kind": "npm",
                "sources": ["https://registry.npmjs.org"],
                "package": package,
            }
        ]
        (artifact,) = entry_artifacts(manifest, entry)
        assert artifact == {
            "name": "opencode",
            "kind": "tar_gz",
            "directory": "package",
            "file": f"{package}/-/cli-{build}-{{version}}.tgz",
            "digest": integrity,
            "source_set": "npm",
        }
        assert artifact_sources(artifact, OPENCODE_VERSION) == [
            f"{registry}/{package}/-/cli-{build}-{OPENCODE_VERSION}.tgz"
            for registry in NPM_REGISTRIES
        ]
        program = "opencode.exe" if key.startswith("windows") else "opencode"
        path = _state_path(key, "opencode", "package", "bin", program)
        is_quoted = not key.startswith("linux")
        assert params["verify"] == (
            f'"{path}" --version' if is_quoted else f"{path} --version"
        )
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}


# Copilot CLI's npm package per platform, and npm's integrity for 1.0.123,
# as registry.npmjs.org's document of each platform package names it.
COPILOT_CLI_VERSION = "1.0.123"
COPILOT_CLI_BUILDS = {
    "linux-amd64": (
        "linux-x64",
        "sha512-kbSksDyFLEId44E/rfwhpTQpzLyDmEKlUxf4l04UO0sd1f3WJs+GKqaJzmylG55WBNLQ4o6HS2YAgAVFzU4Ghw==",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64",
        "sha512-dC4m3Hc6w119dwbw48IJNrcetS0XArFmC3PtemqrEoJHTRzie9lw5NJKksFqTGI+ihXQomM/e6ANjcUrDP4lSQ==",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-x64",
        "sha512-A/Nv3AdG4oltH/Xob1+W01JcPJpw9pwJTeeblEfPujd2mv1K10KPo2tqbxbWH40arslmMVzAT8U3eA37n28jIQ==",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64",
        "sha512-a02WPjeSSRTM9bKiMTSRv4072B0dJJAOqIrPkhqpqhsQl+feLo1fArX80npQY3sY+4PLdZmVLMPeplDiUf1ThA==",  # scan: allow
    ),
    "windows-amd64": (
        "win32-x64",
        "sha512-8Mm3yjUnvTlUTo7HL7QliOmYGaNzopk40a3vxm0jSq4/RhvoV3Lr9U/LjOquxhbwb12gd2CHYAX+qTQiDU10Yw==",  # scan: allow
    ),
    "windows-arm64": (
        "win32-arm64",
        "sha512-hba4P34dWAW48XjXg92gVjiNHWIzPDqqxtELhPcW92q1Rx6ImgUYlO6x2sePP87Lj2SxiA8MdJNoTwoPG3/uZw==",  # scan: allow
    ),
}
# Gemini CLI 0.73.0 and npm's integrity of @google/gemini-cli at it.
GEMINI_CLI_VERSION = "0.73.0"
GEMINI_CLI_INTEGRITY = "sha512-g5hKCU8IxLlS8PTDfyd91jkEO9t5hM64jgaHqit0EILvb5XPpamR271DTwF8I1eWsJ1z189DeM9kd0hiCGCtCQ=="  # scan: allow
# pi's archive per platform at 1.8.0, and the digest GitHub's API gives it.
PI_VERSION = "1.8.0"
PI_BUILDS = {
    "linux-amd64": (
        "pi-linux-x64.tar.gz",
        "acb943e33e71fe6f4db786f869724d3f43fa20dccac5d6b6b7e0d7461831a2f0",  # scan: allow
    ),
    "linux-arm64": (
        "pi-linux-arm64.tar.gz",
        "028f26cc2d025091b994193660d5dc08ad50a71b4ec14928661ae3c9ab6e2f9e",  # scan: allow
    ),
    "darwin-amd64": (
        "pi-darwin-x64.tar.gz",
        "54f3bfabcac202c0787aa80e5948798e4d35afeed8e492dab8e11e1cad21eccb",  # scan: allow
    ),
    "darwin-arm64": (
        "pi-darwin-arm64.tar.gz",
        "d5e34f47eea56ec0aad6ef1a3bebb7256dc33392cae5b642f51a35a8443604c4",  # scan: allow
    ),
    "windows-amd64": (
        "pi-windows-x64.zip",
        "0281e77aa0f6f0c7d7dbdc06dd1506595641fc33668bade8ab5e319d686ed879",  # scan: allow
    ),
    "windows-arm64": (
        "pi-windows-arm64.zip",
        "d7360bf2c005df7c263385b7de5673f3cdc0cf3ec82aa4f19715f3ab8631f44c",  # scan: allow
    ),
}
# Antigravity CLI's archive per platform at 1.5.27, the glibc build on
# Linux, and the digest GitHub's API gives it.
AGY_VERSION = "1.5.27"
AGY_BUILDS = {
    "linux-amd64": (
        "agy_cli_linux_x64.tar.gz",
        "7265b9b1ce68fce4e5b29e12bcfbb2c67a04c675d5b1f7698ed6d693e93422d2",  # scan: allow
    ),
    "linux-arm64": (
        "agy_cli_linux_arm64.tar.gz",
        "bd48b7c4d813475221540ed0dc6e1b7bdc5403f7a7542dab0a7f420bd44ae54d",  # scan: allow
    ),
    "darwin-amd64": (
        "agy_cli_mac_x64.tar.gz",
        "b6f9534b1cf31b9c9bb9c342c6171fecbf319c789ef21ae8518325cfaf29e3f9",  # scan: allow
    ),
    "darwin-arm64": (
        "agy_cli_mac_arm64.tar.gz",
        "911dbc2c047cda9bf7fd70e383fe4d6f6ca57d051d17104a1b357ed70ba4ac18",  # scan: allow
    ),
    "windows-amd64": (
        "agy_cli_windows_x64.zip",
        "594a332fc9cc3925c0f4ef2fde72e1a2f7503522cf79ae0afc135273353f2bd4",  # scan: allow
    ),
    "windows-arm64": (
        "agy_cli_windows_arm64.zip",
        "f7c190db4b2438b4e30c24f9aa09354d3fbece5a3c8dc6079e9b32670656a2ef",  # scan: allow
    ),
}
# Kimi Code's tarball per platform at 2.9.1, and the digest GitHub's API
# gives it.
KIMI_CODE_VERSION = "2.9.1"
KIMI_CODE_BUILDS = {
    "linux-amd64": (
        "linux-x64",
        "a7200042b866fb4612fb57e4dfc93fb543206b09dd58ecfcf78609521add4f88",  # scan: allow
    ),
    "linux-arm64": (
        "linux-arm64",
        "7fe4185d6a7f1a6a685242212d91bb36a87320b0ad1e85ed940d46697bd9a8a5",  # scan: allow
    ),
    "darwin-amd64": (
        "darwin-x64",
        "453387ce68017376dd468079f5c95e3c475d4ee1c85af2fb193e732557b6f4fa",  # scan: allow
    ),
    "darwin-arm64": (
        "darwin-arm64",
        "9bbcf6f9d5fe80e4d6bb7ef604c7a14105b03ed1bf6523b10742fc6b57d526dd",  # scan: allow
    ),
    "windows-amd64": (
        "win32-x64",
        "8aa0fb039bb665ae7650eef3bd2b9f2d4e967e6fae786bf22a92c9298350098d",  # scan: allow
    ),
    "windows-arm64": (
        "win32-arm64",
        "00d1214f759be14285cf372bf148d56bb7df7eb6790221fe1235162277172e76",  # scan: allow
    ),
}


def _verify_of(key: str, *paths) -> str:
    """A verify line: each path quoted off Linux, then ``--version``."""
    is_quoted = not key.startswith("linux")
    words = [f'"{path}"' if is_quoted else path for path in paths]
    return " ".join(words) + " --version"


def _exe(key: str, name: str) -> str:
    return f"{name}.exe" if key.startswith("windows") else name


def test_copilot_cli_pins_githubs_npm_package_per_platform_from_the_npm_set():
    """One tarball per platform, @github/copilot-<platform> under npm's
    integrity, fetched from the npm set alone and unpacked into
    copilot_cli/package; the versions from each platform package's own npm
    feed."""
    manifest = load_module_manifests()["copilot_cli"]

    assert manifest["title"] == "Copilot CLI"
    assert set(manifest["platforms"]) == set(COPILOT_CLI_BUILDS)
    for key, (build, integrity) in COPILOT_CLI_BUILDS.items():
        entry = manifest["platforms"][key]
        package = f"@github/copilot-{build}"
        assert "min_version" not in entry and "requires" not in entry
        params = entry_params(entry)
        assert params["version"] == COPILOT_CLI_VERSION
        assert params["releases"] == [
            {
                "kind": "npm",
                "sources": ["https://registry.npmjs.org"],
                "package": package,
            }
        ]
        (artifact,) = entry_artifacts(manifest, entry)
        assert artifact == {
            "name": "copilot",
            "kind": "tar_gz",
            "directory": "package",
            "file": f"{package}/-/copilot-{build}-{{version}}.tgz",
            "digest": integrity,
            "source_set": "npm",
        }
        assert artifact_sources(artifact, COPILOT_CLI_VERSION) == [
            f"{registry}/{package}/-/copilot-{build}-{COPILOT_CLI_VERSION}.tgz"
            for registry in NPM_REGISTRIES
        ]
        path = _state_path(key, "copilot_cli", "package", _exe(key, "copilot"))
        assert params["verify"] == _verify_of(key, path)
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}


def test_gemini_cli_pins_node_24_and_the_npm_bundle_on_six_platforms():
    """Node.js 24 at DeepSeek Harness's release unpacks under
    ``gemini_cli/node``; the bundle's tarball comes from the npm set under
    npm's integrity into ``gemini_cli/package``; verify runs the bundle
    with that Node.js, and macOS starts at 13.5."""
    manifest = load_module_manifests()["gemini_cli"]

    assert manifest["title"] == "Gemini CLI"
    assert set(manifest["platforms"]) == set(DSH_NODE_BUILDS)
    for key, (build, digest) in DSH_NODE_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == GEMINI_CLI_VERSION
        assert params["releases"] == [
            {
                "kind": "npm",
                "sources": ["https://registry.npmjs.org"],
                "package": "@google/gemini-cli",
            }
        ]
        assert entry.get("min_version") == (
            "13.5" if key.startswith("darwin") else None
        ), key
        node, bundle = entry_artifacts(manifest, entry)
        assert (node["name"], node["directory"]) == ("node", "node")
        assert node["file"] == f"node-v{DSH_NODE_VERSION}-{build}"
        assert node["digest"] == f"sha256:{digest}"
        assert node["sources"] == DSH_NODE_SOURCES
        assert bundle == {
            "name": "gemini",
            "kind": "tar_gz",
            "directory": "package",
            "file": "@google/gemini-cli/-/gemini-cli-{version}.tgz",
            "digest": GEMINI_CLI_INTEGRITY,
            "source_set": "npm",
        }
        runtime = (
            ("node", "node.exe")
            if key.startswith("windows")
            else ("node", "bin", "node")
        )
        assert params["verify"] == _verify_of(
            key,
            _state_path(key, "gemini_cli", *runtime),
            _state_path(key, "gemini_cli", "package", "bundle", "gemini.js"),
        )
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}


@pytest.mark.parametrize(
    "name, title, repository, tag, builds, version, program, source",
    [
        (
            "pi",
            "pi",
            "earendil-works/pi",
            "v{version}",
            PI_BUILDS,
            PI_VERSION,
            "pi",
            "https://github.com/earendil-works/pi/releases/download/v{version}/{file}",
        ),
        (
            "agy",
            "Antigravity CLI",
            "google-antigravity/antigravity-cli",
            "{version}",
            AGY_BUILDS,
            AGY_VERSION,
            "antigravity",
            "https://github.com/google-antigravity/antigravity-cli/releases/download/"
            "{version}/{file}",
        ),
    ],
)
def test_a_github_program_pins_each_platform_s_archive_from_its_release(
    name, title, repository, tag, builds, version, program, source
):
    """One archive per platform under the digest GitHub's API gives it, a
    zip on Windows, fetched from the GitHub release alone and unpacked into
    ``<module>/package``; the versions from the repository's GitHub feed."""
    manifest = load_module_manifests()[name]

    assert manifest["title"] == title
    assert set(manifest["platforms"]) == set(builds)
    for key, (file, digest) in builds.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == version
        assert params["releases"] == [
            {
                "kind": "github",
                "sources": ["https://api.github.com"],
                "repository": repository,
                "tag": tag,
            }
        ]
        (artifact,) = entry_artifacts(manifest, entry)
        assert artifact == {
            "name": name,
            "kind": "zip" if key.startswith("windows") else "tar_gz",
            "directory": "package",
            "file": file,
            "digest": f"sha256:{digest}",
            "sources": [source],
        }
        path = _state_path(key, name, "package", _exe(key, program))
        assert params["verify"] == _verify_of(key, path)
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}


def test_kimi_code_pins_each_platform_s_tarball_from_github_and_code_kimi_com():
    """One tarball per platform under the digest GitHub's API gives it, from
    the release's tag ``@moonshot-ai/kimi-code@<version>`` and then the
    publisher's code.kimi.com, unpacked into ``kimi_code/package``; its page
    signs an App share's visitor in as the account it runs as."""
    manifest = load_module_manifests()["kimi_code"]

    assert manifest["title"] == "Kimi Code"
    assert manifest["web_share"] == {"guest_login": "run_account"}
    assert set(manifest["platforms"]) == set(KIMI_CODE_BUILDS)
    for key, (build, digest) in KIMI_CODE_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == KIMI_CODE_VERSION
        assert params["releases"] == [
            {
                "kind": "github",
                "sources": ["https://api.github.com"],
                "repository": "MoonshotAI/kimi-code",
                "tag": "@moonshot-ai/kimi-code@{version}",
            }
        ]
        (artifact,) = entry_artifacts(manifest, entry)
        file = f"kimi-code-{build}.tar.gz"
        assert (artifact["name"], artifact["kind"], artifact["file"]) == (
            "kimi",
            "tar_gz",
            file,
        )
        assert artifact["digest"] == f"sha256:{digest}"
        assert artifact_sources(artifact, KIMI_CODE_VERSION) == [
            "https://github.com/MoonshotAI/kimi-code/releases/download/"
            f"%40moonshot-ai%2Fkimi-code%40{KIMI_CODE_VERSION}/{file}",
            f"https://code.kimi.com/kimi-code/binaries/{KIMI_CODE_VERSION}/{file}",
        ]
        path = _state_path(key, "kimi_code", "package", _exe(key, "kimi"))
        assert params["verify"] == _verify_of(key, path)
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}


@pytest.mark.parametrize("name", ["codex", "claude_code", "opencode", "copilot_cli"])
def test_a_command_line_program_names_the_npm_set_as_its_one_source(name):
    manifest = load_module_manifests()[name]

    assert "{release}" not in json.dumps(manifest)
    for entry in manifest["platforms"].values():
        for artifact in entry_artifacts(manifest, entry):
            assert artifact["source_set"] == "npm" and "sources" not in artifact


def test_a_command_line_program_recipe_drops_the_set():
    manifest = load_module_manifests()["claude_code"]

    recipe = module_recipe(manifest["platforms"]["linux-amd64"])

    assert recipe["params"]["artifacts"] == [
        {
            "name": "claude_code",
            "kind": "tar_gz",
            "digest": CLAUDE_CODE_BUILDS["linux-amd64"][1],
            "directory": "package",
        }
    ]
    assert "releases" not in recipe["params"]


SIYUAN_VERSION = "3.8.8"
SIYUAN_BUILDS = {
    "linux-amd64": (
        "siyuan-{version}-linux.tar.gz",
        "tar_gz",
        "499516eac85cd711a6b1406f075ffa82d640a6a9a55734bebb0c3d3cb6d95247",  # scan: allow
    ),
    "linux-arm64": (
        "siyuan-{version}-linux-arm64.tar.gz",
        "tar_gz",
        "2ac2bd147429425289810d941e52d787e53fbd58fa46e0e20dffc8c5732720f5",  # scan: allow
    ),
    "darwin-arm64": (
        "siyuan-{version}-mac-arm64.dmg",
        "dmg",
        "835257eeed0e661ef9e6d245a430d1188f897539876b9448aa22b802b501826d",  # scan: allow
    ),
    "darwin-amd64": (
        "siyuan-{version}-mac.dmg",
        "dmg",
        "743b826e5fb319ecabcdd1119d046296ab73ddcc0c700ee30818c010c87a5bce",  # scan: allow
    ),
    "windows-amd64": (
        "siyuan-{version}-win.exe",
        "nsis",
        "dd96a360af003257caa41eaa8332b723bf3bb9bfae0b6a37e4be8b2c16a046d2",  # scan: allow
    ),
}


def test_siyuan_pins_the_publishers_desktop_build_per_platform_from_two_sources():
    """One artifact per platform under app, GitHub's release then the
    publisher's own mirror, each digest GitHub's; the disk image's resources
    copied out; no floor; the notes kept at an uninstall."""
    manifest = load_module_manifests()["siyuan"]

    assert manifest["uninstall_data"]["is_deleted"] is False
    assert manifest["uninstall_data"]["text"]["en"] == (
        "Each account's notes stay in {data_dir}."
    )
    assert (
        manifest["uninstall_data"]["text"]["zh-CN"] == "每个账户的笔记留在 {data_dir}。"
    )
    assert manifest["web_share"] == {"guest_login": "run_account"}
    assert set(manifest["platforms"]) == set(SIYUAN_BUILDS)
    for key, (file, kind, digest) in SIYUAN_BUILDS.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == SIYUAN_VERSION
        assert params["releases"] == [
            {
                "kind": "github",
                "sources": ["https://api.github.com"],
                "repository": "siyuan-note/siyuan",
                "tag": "v{version}",
            }
        ]
        assert "min_version" not in entry
        (artifact,) = entry_artifacts(manifest, entry)
        assert (artifact["name"], artifact["directory"], artifact["kind"]) == (
            "app",
            "app",
            kind,
        )
        assert artifact.get("member") == (
            "SiYuan.app/Contents/Resources" if kind == "dmg" else None
        )
        assert artifact["digest"] == f"sha256:{digest}"
        name = file.format(version=SIYUAN_VERSION)
        assert artifact_sources(artifact, SIYUAN_VERSION) == [
            f"https://github.com/siyuan-note/siyuan/releases/download/v3.8.8/{name}",
            f"https://release.liuyun.io/siyuan/{name}",
        ]
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}
    assert entry_params(manifest["platforms"]["linux-amd64"])["verify"] == (
        "/var/lib/neutrino/agent/siyuan/app/resources/kernel/SiYuan-Kernel --version"
    )
    assert entry_params(manifest["platforms"]["darwin-arm64"])["verify"] == (
        '"/Library/Application Support/Neutrino/agent/state/siyuan/app/kernel/'
        'SiYuan-Kernel" --version'
    )
    recipe = module_recipe(manifest["platforms"]["darwin-arm64"])
    assert recipe["params"]["artifacts"][0]["member"] == (
        "SiYuan.app/Contents/Resources"
    )
    assert "sources" not in recipe["params"]["artifacts"][0]


GROK_BUILD_COMMIT = "5bc9968f8fd296fb222e9752a5194c9ae05aa76c"  # scan: allow
GROK_BUILD_FILES = {
    "linux-amd64": ("linux/x64", "appimage", "Cursor-3.36.4-x86_64.AppImage"),
    "linux-arm64": ("linux/arm64", "appimage", "Cursor-3.36.4-aarch64.AppImage"),
    "darwin-arm64": ("darwin/arm64", "dmg", "GrokBuild-darwin-arm64.dmg"),
    "darwin-amd64": ("darwin/x64", "dmg", "GrokBuild-darwin-x64.dmg"),
    "windows-amd64": (
        "win32/x64/system-setup",
        "inno",
        "GrokBuildSetup-x64-3.36.4.exe",
    ),
    "windows-arm64": (
        "win32/arm64/system-setup",
        "inno",
        "GrokBuildSetup-arm64-3.36.4.exe",
    ),
}


def test_grok_build_desktop_names_no_publisher_digest_and_one_build_per_platform():
    """Each file's digest is the unchecked one of its address at one commit;
    the bundle is copied out of the disk image from 3.32 on; Windows runs the
    installer for the whole machine; the panel marks the module unchecked."""
    manifest = load_module_manifests()["grok_build_desktop"]

    assert set(manifest["platforms"]) == set(GROK_BUILD_FILES)
    for key, (folder, kind, name) in GROK_BUILD_FILES.items():
        entry = manifest["platforms"][key]
        params = entry_params(entry)
        assert params["version"] == "3.36.4"
        (release,) = params["releases"]
        assert release["kind"] == "cursor_download"
        assert release.get("min_release") == (
            "3.32" if key.startswith("darwin") else None
        )
        (artifact,) = entry_artifacts(manifest, entry)
        assert artifact["kind"] == kind
        assert artifact["component"] == "desktop"
        (address,) = artifact_sources(artifact, "3.36.4")
        assert address == (
            f"https://downloads.cursor.com/production/{GROK_BUILD_COMMIT}/"
            f"{folder}/{name}"
        )
        assert artifact["digest"] == unchecked_digest(address)
        assert artifact.get("member") == ("Grok Build.app" if kind == "dmg" else None)
        assert (
            artifact.get("directory")
            == {
                "appimage": None,
                "dmg": "app",
                "inno": "installer",
            }[kind]
        )
        assert is_digest_checked(manifest, entry) is False
    assert manifest["components"]["desktop"]["desktop"]["programs"] == {
        "linux": "GrokBuild.AppImage",
        "darwin": "app/Grok Build.app",
    }


def test_zcode_pins_each_platforms_build_and_its_sha512_from_the_cdn():
    """Each file names the SHA-512 its ``latest.yml`` lists, from the
    publisher's CDN; the app is one desktop component on each system."""
    manifest = load_module_manifests()["zcode"]

    assert len(manifest["platforms"]) == 6
    for key, entry in manifest["platforms"].items():
        params = entry_params(entry)
        assert params["version"] == "4.2.1"
        (release,) = params["releases"]
        assert (release["kind"], release["page"]) == (
            "zcode_cdn",
            "https://zcode.z.ai/cn",
        )
        (artifact,) = entry_artifacts(manifest, entry)
        assert artifact["digest"].startswith("sha512-")
        (address,) = artifact_sources(artifact, "4.2.1")
        assert address.startswith(
            "https://cdn-zcode.z.ai/zcode/electron/releases/4.2.1/"
        )
        assert (
            artifact["kind"]
            == {
                "linux": "appimage",
                "darwin": "dmg",
                "windows": "nsis",
            }[key.split("-")[0]]
        )
        assert is_digest_checked(manifest, entry) is True
    assert manifest["components"]["desktop"]["desktop"]["programs"] == {
        "linux": "ZCode.AppImage",
        "windows": "app/ZCode.exe",
        "darwin": "app/ZCode.app",
    }


# The line each shipped module's uninstall dialog shows (ui_text.md, "The
# uninstall dialog's words"), and whether it is in the error tone.
SHIPPED_UNINSTALL_LINES = {
    "ollama": (
        False,
        "The pulled models stay in its data directory.",
        "拉取的模型都留在它的数据目录里。",
    ),
    "comfyui": (
        False,
        "The models, inputs, outputs and custom nodes stay in its data directory.",
        "模型、输入、输出和自定义节点都留在它的数据目录里。",
    ),
    "samba": (
        False,
        "The shared folders and the files in them stay where they are.",
        "共享的文件夹和里面的文件都原样保留。",
    ),
    "podman": (
        False,
        "The declared containers' volumes stay, and on Windows and macOS so does "
        "the Podman machine.",
        "声明的容器的卷都保留，Windows 和 macOS 上的 Podman 虚拟机也保留。",
    ),
    "gitea": (
        False,
        "The repositories, Gitea's accounts and its database stay in its data "
        "directory.",
        "仓库、Gitea 的账户和数据库都留在它的数据目录里。",
    ),
    "vscode": (
        False,
        "Each account's settings and extensions stay in its home folder.",
        "每个账户的设置和扩展都留在它的主目录里。",
    ),
    "vs_codium": (
        False,
        "Each account's VSCodium settings and extensions stay in its home folder.",
        "每个账户的 VSCodium 设置和扩展都留在它的主目录里。",
    ),
    "code_server": (
        False,
        "Each account's code-server settings and extensions stay in its home folder.",
        "每个账户的 code-server 设置和扩展都留在它的主目录里。",
    ),
    "cloudcli": (
        False,
        "Each account's CloudCLI data stays in {data_dir}.",
        "每个账户的 CloudCLI 数据留在 {data_dir}。",
    ),
    "codeg": (
        False,
        "Each account's Codeg data stays in {data_dir}.",
        "每个账户的 Codeg 数据留在 {data_dir}。",
    ),
    "dsh": (
        False,
        "Each account's settings and sessions in ~/.dsh stay, and so do its"
        " DeepSeek Harness files in {data_dir}.",
        "每个账户在 ~/.dsh 里的设置和会话都保留，{data_dir} 里的 DeepSeek Harness 文件也保留。",
    ),
    "codex": (
        False,
        "Each account's settings in ~/.codex stay, and so does a copy of Codex "
        "installed outside this module.",
        "每个账户在 ~/.codex 里的设置都保留，在本模块之外安装的 Codex 也保留。",
    ),
    "claude_code": (
        False,
        "Each account's settings in ~/.claude stay, and so does a copy of Claude "
        "Code installed outside this module.",
        "每个账户在 ~/.claude 里的设置都保留，在本模块之外安装的 Claude Code 也保留。",
    ),
    "opencode": (
        False,
        "Each account's settings in ~/.config/opencode stay, and so does a copy of "
        "OpenCode installed outside this module.",
        "每个账户在 ~/.config/opencode 里的设置都保留，在本模块之外安装的 OpenCode 也保留。",
    ),
    "grok_build": (
        False,
        "Each account's settings and sessions in ~/.grok stay, and so does"
        " its copy of Grok Build in {data_dir}.",
        "每个账户在 ~/.grok 里的设置和会话都保留，{data_dir} 里它的 Grok Build 也保留。",
    ),
    "minimax_code": (
        False,
        "Each account's settings and sessions in ~/.minimax stay, and so does"
        " its copy of MiniMax Code in {data_dir}.",
        "每个账户在 ~/.minimax 里的设置和会话都保留，{data_dir} 里它的 MiniMax Code 也保留。",
    ),
    "codebuddy_code": (
        False,
        "Each account's settings and sessions in ~/.codebuddy stay, and so does"
        " its copy of CodeBuddy Code in {data_dir}.",
        "每个账户在 ~/.codebuddy 里的设置和会话都保留，{data_dir} 里它的 CodeBuddy Code 也保留。",
    ),
    "qoder_cli": (
        False,
        "Each account's settings and sessions in ~/.qoder stay, and so does"
        " its copy of Qoder CLI in {data_dir}.",
        "每个账户在 ~/.qoder 里的设置和会话都保留，{data_dir} 里它的 Qoder CLI 也保留。",
    ),
    "copilot_cli": (
        False,
        "Each account's settings in ~/.copilot stay, and so does a copy of "
        "Copilot CLI installed outside this module.",
        "每个账户在 ~/.copilot 里的设置都保留，在本模块之外安装的 Copilot CLI 也保留。",
    ),
    "gemini_cli": (
        False,
        "Each account's settings in ~/.gemini stay, and so does a copy of Gemini "
        "CLI installed outside this module.",
        "每个账户在 ~/.gemini 里的设置都保留，在本模块之外安装的 Gemini CLI 也保留。",
    ),
    "pi": (
        False,
        "Each account's settings in ~/.pi stay, and so does a copy of pi installed "
        "outside this module.",
        "每个账户在 ~/.pi 里的设置都保留，在本模块之外安装的 pi 也保留。",
    ),
    "agy": (
        False,
        "Each account's settings in ~/.gemini/antigravity-cli stay, and so does a "
        "copy of Antigravity CLI installed outside this module.",
        "每个账户在 ~/.gemini/antigravity-cli 里的设置都保留，在本模块之外安装的 "
        "Antigravity CLI 也保留。",
    ),
    "kimi_code": (
        False,
        "Each account's settings and sessions in ~/.kimi-code stay, and so does a "
        "copy of Kimi Code installed outside this module.",
        "每个账户在 ~/.kimi-code 里的设置和会话都保留，在本模块之外安装的 Kimi "
        "Code 也保留。",
    ),
    "openidea": (
        False,
        "Each account's settings and project data in ~/.openidea stay, and so do "
        "the projects themselves.",
        "每个账户在 ~/.openidea 里的设置和项目数据都保留，项目本身也保留。",
    ),
    "siyuan": (
        False,
        "Each account's notes stay in {data_dir}.",
        "每个账户的笔记留在 {data_dir}。",
    ),
    "hermes_webui": (
        True,
        "The conversations, settings and workspace files are deleted and cannot be "
        "recovered.",
        "对话、设置和工作区里的文件都会删除，无法恢复。",
    ),
    "ayakaleaf": (
        True,
        "The papers and projects are deleted and cannot be recovered.",
        "论文和项目都会删除，无法恢复。",
    ),
    "astrbot": (
        True,
        "The bots, conversations, plugins and settings are deleted and cannot be "
        "recovered.",
        "机器人、对话、插件和设置都会删除，无法恢复。",
    ),
    "grok_build_desktop": (
        False,
        "Each account's settings and extensions in ~/.cursor and its projects stay.",
        "每个账户在 ~/.cursor 里的设置和扩展都保留，项目也保留。",
    ),
    "zcode": (
        False,
        "Each account's settings and sessions in ~/.zcode stay.",
        "每个账户在 ~/.zcode 里的设置和会话都保留。",
    ),
}


def test_every_shipped_module_a_person_can_uninstall_names_its_line():
    """Each manifest with an entry of another method than ``agent`` carries
    the line of ui_text.md; the agent's own modules carry none."""
    manifests = load_module_manifests()

    for name, manifest in manifests.items():
        if manifest_methods(manifest) == ["agent"]:
            assert "uninstall_data" not in manifest, name
            continue
        is_deleted, english, chinese = SHIPPED_UNINSTALL_LINES[name]
        held = manifest["uninstall_data"]
        assert held["is_deleted"] is is_deleted, name
        assert (held["text"]["en"], held["text"]["zh-CN"]) == (english, chinese), name


def test_every_shipped_uninstall_line_is_in_every_language_of_the_panel():
    """Each language carries the line, with English's placeholders and no
    empty sentence (ui_text.md, "Localization")."""
    for name, manifest in load_module_manifests().items():
        if "uninstall_data" not in manifest:
            continue
        text = manifest["uninstall_data"]["text"]
        assert set(text) == set(WEB_LANGUAGES), name
        for language, line in text.items():
            assert line.strip(), (name, language)
            assert set(re.findall(r"\{(\w+)\}", line)) == set(
                re.findall(r"\{(\w+)\}", text["en"])
            ), (name, language)


def test_an_uninstall_line_may_leave_out_a_language_past_the_two_it_needs(
    manifests_dir,
):
    manifest = valid_manifest()
    manifest["uninstall_data"] = {
        "is_deleted": False,
        "text": {"en": "Data stays.", "zh-CN": "数据留下。", "de": "Daten bleiben."},
    }
    write_manifest(manifests_dir, "sample", manifest)

    assert load_module_manifests()["sample"]["uninstall_data"]["text"]["de"] == (
        "Daten bleiben."
    )


@pytest.mark.parametrize("missing", ["en", "zh-CN"])
def test_an_uninstall_line_without_english_or_simplified_chinese_is_refused(
    manifests_dir, missing
):
    manifest = valid_manifest()
    text = {"en": "Data stays.", "zh-CN": "数据留下。"}
    del text[missing]
    manifest["uninstall_data"] = {"is_deleted": False, "text": text}
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError, match=missing):
        load_module_manifests()


def test_a_vscode_feed_naming_no_artifact_of_its_entry_is_refused(manifests_dir):
    manifest = valid_manifest()
    params = hub_params(manifest)
    feed = {
        "kind": "vscode_update",
        "sources": ["https://update.example"],
        "platform": "linux-x64",
    }
    params["releases"] = [{**feed, "artifact": params["artifacts"][0]["name"]}]
    write_manifest(manifests_dir, "sample", manifest)
    load_module_manifests()

    params["releases"] = [{**feed, "artifact": "absent"}]
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError, match="names no artifact"):
        load_module_manifests()


def test_every_shipped_uninstall_data_agrees_with_its_entries(manifests_dir):
    manifest = valid_manifest()
    manifest["uninstall_data"] = {
        "is_deleted": False,
        "text": {"en": "Data stays.", "zh-CN": "数据留下。"},
    }
    write_manifest(manifests_dir, "sample", manifest)

    assert load_module_manifests()["sample"]["uninstall_data"]["is_deleted"] is False


def test_containers_pins_podmans_release_per_platform_off_linux():
    manifest = load_module_manifests()["podman"]
    off_linux = {
        key: entry
        for key, entry in manifest["platforms"].items()
        if not key.startswith("linux")
    }

    assert set(off_linux) == set(PODMAN_PINS)
    for key, (version, floor, verify, artifacts) in PODMAN_PINS.items():
        entry = off_linux[key]
        params = entry_params(entry)
        assert entry["min_version"] == floor
        assert params["version"] == version
        assert params["verify"] == verify
        assert params["packages"] == []
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}
        assert [
            (
                artifact["name"],
                artifact["kind"],
                artifact["file"],
                artifact["digest"],
                artifact_sources(artifact, version)[0],
            )
            for artifact in entry_artifacts(manifest, entry)
        ] == [
            (name, kind, file, f"sha256:{digest}", source)
            for name, kind, file, digest, source in artifacts
        ], key
        assert all(
            artifact["directory"] == artifact["name"]
            for artifact in entry_artifacts(manifest, entry)
        ), key


@pytest.mark.parametrize(
    ("platform", "expected"),
    [
        ({"os": "windows", "family": "", "arch": "amd64", "version": "19041"}, True),
        ({"os": "windows", "family": "", "arch": "amd64", "version": "18363"}, False),
        ({"os": "windows", "family": "", "arch": "arm64", "version": "26100"}, False),
        ({"os": "darwin", "family": "", "arch": "arm64", "version": "13.0"}, True),
        ({"os": "darwin", "family": "", "arch": "amd64", "version": "12.7.6"}, False),
    ],
)
def test_containers_resolves_off_linux_from_each_entrys_floor(platform, expected):
    _, entry = resolve_platform_entry(load_module_manifests()["podman"], platform)

    assert (entry is not None) is expected


# The packaging pin's systems and machines, as the manifest's platform keys.
CC_SWITCH_KEYS = {
    ("linux", "x86_64"): "linux-amd64",
    ("linux", "aarch64"): "linux-arm64",
    ("darwin", "x86_64"): "darwin-amd64",
    ("darwin", "aarch64"): "darwin-arm64",
    ("windows", "x86_64"): "windows-amd64",
    ("windows", "aarch64"): "windows-arm64",
}


# The version the stand-in stamp names.
CC_SWITCH_BUILT_VERSION = "4.0.61-1a2b3c4d"


def cc_switch_stamp(pins, *, left_out=()) -> dict:
    """A build's stamp of the cc-switch-headless archives, one made-up digest
    each, without the archive endings named in ``left_out``."""
    assets = sorted(set(pins.PACKAGING_CC_SWITCH_ASSETS.values()) - set(left_out))
    return {
        "version": CC_SWITCH_BUILT_VERSION,
        "digests": {
            f"cc-switch-headless-v{CC_SWITCH_BUILT_VERSION}-{asset}": (
                f"sha256:{index:064x}"
            )
            for index, asset in enumerate(assets, start=1)
        },
    }


@pytest.fixture
def stamped(monkeypatch):
    """A hub built with every cc-switch-headless archive of its release."""
    stamp = cc_switch_stamp(packaging_constants())
    monkeypatch.setattr(manifests_module, "HUB_BUILT_TOOLS", {"cc_switch": stamp})
    return stamp


def test_cc_switch_is_the_release_s_own_build_from_its_release_sites(stamped):
    pins = packaging_constants()
    manifest = load_tool_manifests()["cc_switch"]
    version = CC_SWITCH_BUILT_VERSION

    assert manifest["version"] == version
    assert set(manifest["platforms"]) == {
        CC_SWITCH_KEYS[key] for key in pins.PACKAGING_CC_SWITCH_ASSETS
    }
    for key, asset in pins.PACKAGING_CC_SWITCH_ASSETS.items():
        entry = manifest["platforms"][CC_SWITCH_KEYS[key]]
        (artifact,) = entry_artifacts(manifest, entry)
        file = f"cc-switch-headless-v{version}-{asset}"
        assert artifact["digest"] == stamped["digests"][file]
        assert artifact["kind"] == ("zip" if asset.endswith(".zip") else "tar_gz")
        assert artifact_file(artifact, version) == file
        assert artifact_sources(
            artifact, version, hub_version="0.6.0", sites=SITES
        ) == [
            f"https://releases.example/a/download/v0.6.0/{file}",
            f"https://releases.example/b/download/v0.6.0/{file}",
        ]
        assert artifact_sources(artifact, version, sites=()) == []


def test_the_shipped_cc_switch_names_no_version_and_no_digest():
    path = manifests_module.MANIFESTS_DIR / "cc_switch.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))

    assert "version" not in manifest
    for entry in manifest["platforms"].values():
        for artifact in entry["artifacts"]:
            assert "digest" not in artifact
            assert artifact["sources"] == ["{release}/{file}"]


def test_a_hub_with_no_stamp_holds_no_cc_switch(monkeypatch):
    monkeypatch.setattr(manifests_module, "HUB_BUILT_TOOLS", {})

    assert "cc_switch" not in load_tool_manifests()


def test_a_platform_the_stamp_names_no_file_for_is_left_out(monkeypatch):
    stamp = cc_switch_stamp(packaging_constants(), left_out=("windows-arm64.zip",))
    monkeypatch.setattr(manifests_module, "HUB_BUILT_TOOLS", {"cc_switch": stamp})

    platforms = load_tool_manifests()["cc_switch"]["platforms"]

    assert "windows-arm64" not in platforms
    assert "windows-amd64" in platforms


def test_cc_switch_is_no_module(stamped):
    assert "cc_switch" not in load_module_manifests()
    assert list(load_tool_manifests()) == ["cc_switch"]
    manifest = load_tool_manifests()["cc_switch"]
    assert entry_version(manifest, manifest["platforms"]["linux-amd64"]) == (
        manifest["version"]
    )


def test_every_shipped_source_names_no_edition_or_country_key():
    texts = json.dumps(
        [load_module_manifests(), load_tool_manifests()], ensure_ascii=False
    )

    for retired in ("cn_url", "cn_latest_url", "package_kind"):
        assert retired not in texts
    for manifest in load_module_manifests().values():
        assert "installer" not in manifest and "kind" not in manifest
        for entry in manifest["platforms"].values():
            assert "components" not in entry_params(entry)


# --- the catalog's row: only a hub or container entry shows a licence ---


def test_a_resolved_module_names_its_entrys_method_and_version_and_no_licence():
    manifest = load_module_manifests()["podman"]

    linux = resolve_module(manifest, DEBIAN)
    windows = resolve_module(manifest, WINDOWS)

    assert (linux["method"], linux["version"]) == ("system", "system")
    assert (windows["method"], windows["version"]) == ("hub", "6.1.4")
    assert not {"license", "corresponding_source"} & (set(linux) | set(windows))


def test_no_shipped_manifest_names_a_licence_or_a_source_address():
    for name, manifest in {**load_module_manifests(), **load_tool_manifests()}.items():
        assert "license" not in manifest, name
        assert "corresponding_source" not in manifest, name


@pytest.mark.parametrize("key", ["license", "corresponding_source"])
def test_the_loader_refuses_a_licence_or_a_source_address(manifests_dir, key):
    write_manifest(manifests_dir, "sample", {**valid_manifest(), key: "MIT"})

    with pytest.raises(ValueError, match=key):
        load_module_manifests()


@pytest.mark.parametrize("key", ["license", "corresponding_source"])
def test_the_loader_refuses_a_licence_or_a_source_address_in_a_tool(manifests_dir, key):
    write_manifest(manifests_dir, "tool", {**tool_manifest(), key: "MIT"})

    with pytest.raises(ValueError, match=key):
        load_tool_manifests()


def test_a_platform_with_no_entry_resolves_to_no_runner_and_no_recipe():
    resolved = resolve_module(load_module_manifests()["code_server"], WINDOWS)

    assert (resolved["runner"], resolved["method"], resolved["recipe"]) == ("", "", {})
    assert resolved["platform_key"] == ""


# --- resolve_platform_entry ---


def test_the_platform_keys_are_tried_in_their_order():
    assert platform_keys(DEBIAN) == [
        "linux-debian-amd64",
        "linux-debian",
        "linux-amd64",
        "linux",
    ]
    assert platform_keys(WINDOWS) == ["windows-amd64", "windows"]
    assert platform_keys({}) == []


@pytest.mark.parametrize(
    ("named", "expected"),
    [
        (
            ("linux-debian-amd64", "linux-debian", "linux-amd64", "linux"),
            "linux-debian-amd64",
        ),
        (("linux-debian", "linux-amd64", "linux"), "linux-debian"),
        (("linux-amd64", "linux"), "linux-amd64"),
        (("linux",), "linux"),
        (("linux-rhel", "linux-arm64"), ""),
    ],
)
def test_the_first_key_a_manifest_names_wins(named, expected):
    manifest = {"platforms": {key: {"runner": key} for key in named}}

    key, entry = resolve_platform_entry(manifest, DEBIAN)

    assert key == expected
    assert (entry or {}).get("runner", "") == expected


def test_a_floor_above_the_reported_version_resolves_no_entry():
    manifest = {"platforms": {"windows-amd64": {"runner": "r", "min_version": "19041"}}}

    assert resolve_platform_entry(manifest, {**WINDOWS, "version": "18363"}) == (
        "",
        None,
    )
    assert resolve_platform_entry(manifest, {**WINDOWS, "version": "19041"})[0] == (
        "windows-amd64"
    )
    # A machine that reported no version is not ruled out.
    assert resolve_platform_entry(manifest, {**WINDOWS, "version": ""})[0] == (
        "windows-amd64"
    )


def test_the_catalog_and_the_cache_read_the_one_entry(manifests_dir):
    """A more specific key wins in the catalog's row and recipe, and the
    cache knows only that entry's artifact."""
    manifest = valid_manifest()
    specific = copy.deepcopy(manifest["platforms"]["windows-amd64"])
    specific["runner"] = "specific"
    hub_params_of = specific["install"]["params"]
    hub_params_of["artifacts"][0]["digest"] = "sha256:" + "c" * 64
    manifest["platforms"] = {
        "linux-amd64": copy.deepcopy(specific),
        "linux-debian-amd64": specific,
    }
    manifest["platforms"]["linux-amd64"]["runner"] = "general"
    manifest["platforms"]["linux-amd64"]["install"]["params"]["artifacts"][0][
        "digest"
    ] = ("sha256:" + "d" * 64)
    write_manifest(manifests_dir, "sample", manifest)
    loaded = load_module_manifests()["sample"]

    resolved = resolve_module(loaded, DEBIAN)

    assert resolved["platform_key"] == "linux-debian-amd64"
    assert resolved["runner"] == resolved["recipe"]["runner"] == "specific"
    assert resolved["recipe"]["params"]["artifacts"][0]["digest"] == (
        "sha256:" + "c" * 64
    )
    with pytest.raises(AgentArtifactFetchError) as refused:
        AgentModuleCache(root=manifests_dir / "cache").artifact(
            module="sample",
            artifact="server",
            digest="sha256:" + "d" * 64,
            platform=DEBIAN,
        )
    assert refused.value.code == "module_artifact_unknown"


# --- module_recipe and artifact_sources ---


def test_the_recipe_drops_the_feeds_and_the_sources_the_package_stream_serves():
    recipe = module_recipe(valid_manifest()["platforms"]["windows-amd64"])

    assert recipe == {
        "runner": "sample_machine",
        "method": "hub",
        "params": {
            "version": "2.0",
            "artifacts": [
                {
                    "name": "server",
                    "kind": "tar_gz",
                    "digest": "sha256:" + "a" * 64,
                    "directory": "server",
                },
                {
                    "name": "cli",
                    "kind": "npm",
                    "package": "@vendor/cli",
                    "digest": "sha512-" + "b" * 86 + "==",
                    "source_set": "npm",
                    "hosts": {"npm_config_cli_binary_host": ["https://h.example"]},
                    "hosts_probe": {"npm_config_cli_binary_host": "/v1/cli.tar.gz"},
                },
            ],
            "verify": "sample --version",
            "uninstall": {"post_uninstall": [], "is_data_kept": True},
        },
    }
    assert module_recipe(None) == {}


def test_a_system_recipe_is_the_entry_s_params():
    entry = valid_manifest()["platforms"]["linux-debian"]

    assert module_recipe(entry) == {
        "runner": "sample",
        "method": "system",
        "params": entry["install"]["params"],
    }


def test_the_sources_fill_the_file_and_the_version_and_expand_each_release_site():
    artifact = sample_artifact(
        sources=[
            "https://vendor.example/v{version}/{file}",
            "{release}/{file}",
        ]
    )

    assert artifact_file(artifact, "2.0") == "server-2.0.tar.gz"
    assert artifact_sources(artifact, "2.0", hub_version="0.6.0", sites=SITES) == [
        "https://vendor.example/v2.0/server-2.0.tar.gz",
        "https://releases.example/a/download/v0.6.0/server-2.0.tar.gz",
        "https://releases.example/b/download/v0.6.0/server-2.0.tar.gz",
    ]


def test_a_checkout_names_no_release_site():
    artifact = sample_artifact(sources=["{release}/{file}"])

    assert artifact_sources(artifact, "2.0", hub_version="0.6.0+dev", sites=()) == []
    # This test run is a checkout: the hub's own stamp names no site.
    assert artifact_sources(artifact, "2.0") == []


# --- the loader's gates ---


def test_the_loader_takes_a_manifest_of_the_shapes(manifests_dir):
    write_manifest(manifests_dir, "sample", valid_manifest())

    loaded = load_module_manifests()["sample"]

    assert loaded["platforms"]["windows-amd64"]["min_version"] == "19041"


def test_the_loader_takes_an_agent_and_a_builtin_entry_with_empty_params(manifests_dir):
    manifest = valid_manifest()
    manifest["platforms"] = {
        "linux": {"runner": "sample", "install": {"method": "agent", "params": {}}},
        "windows": {"runner": "sample", "install": {"method": "builtin", "params": {}}},
    }
    write_manifest(manifests_dir, "sample", manifest)

    assert "sample" in load_module_manifests()


def test_the_loader_takes_a_container_entry_of_images(manifests_dir):
    manifest = valid_manifest()
    manifest["uninstall_data"]["is_deleted"] = True
    manifest["platforms"] = {
        "linux": {
            "runner": "container",
            "install": {
                "method": "container",
                "params": {
                    "version": "7.0",
                    "releases": [
                        {
                            "kind": "oci",
                            "sources": ["https://registry.example"],
                            "repository": "library/mongo",
                            "tag": "{version}",
                        }
                    ],
                    "artifacts": [
                        {
                            "name": "mongo",
                            "kind": "image",
                            "digest": "sha256:" + "e" * 64,
                            "sources": ["docker.io/library/mongo"],
                        }
                    ],
                },
            },
        }
    }
    write_manifest(manifests_dir, "sample", manifest)

    loaded = load_module_manifests()["sample"]
    recipe = module_recipe(loaded["platforms"]["linux"])
    assert recipe["params"]["artifacts"][0]["sources"] == ["docker.io/library/mongo"]
    assert "releases" not in recipe["params"]


def _stray_top_key(manifest):
    manifest["installer"] = "hub"


def _missing_publisher(manifest):
    del manifest["publisher"]


def _missing_runner(manifest):
    del manifest["platforms"]["linux-debian"]["runner"]


def _stray_entry_key(manifest):
    manifest["platforms"]["linux-debian"]["kind"] = "system_package"


def _wrong_method(manifest):
    manifest["platforms"]["linux-debian"]["install"]["method"] = "platform"


def _system_version(manifest):
    system_params(manifest)["version"] = "1.0"


def _system_without_verify(manifest):
    del system_params(manifest)["verify"]


def _system_uninstall_keeps_data_key(manifest):
    system_params(manifest)["uninstall"]["is_data_kept"] = True


def _hub_without_uninstall(manifest):
    del hub_params(manifest)["uninstall"]


def _hub_uninstall_without_data_flag(manifest):
    del hub_params(manifest)["uninstall"]["is_data_kept"]


def _agent_with_params(manifest):
    manifest["platforms"]["linux-debian"]["install"] = {
        "method": "agent",
        "params": {"verify": "true"},
    }


def _image_in_hub(manifest):
    hub_params(manifest)["artifacts"][0] = {
        "name": "server",
        "kind": "image",
        "digest": "sha256:" + "a" * 64,
        "sources": ["docker.io/vendor/server"],
    }


def _bad_sha256(manifest):
    hub_params(manifest)["artifacts"][0]["digest"] = "sha256:abc"


def _bare_hex_digest(manifest):
    hub_params(manifest)["artifacts"][0]["digest"] = "a" * 64


def _bad_integrity(manifest):
    hub_params(manifest)["artifacts"][1]["digest"] = "sha256:" + "b" * 64


def _source_without_file(manifest):
    hub_params(manifest)["artifacts"][0]["sources"] = ["https://vendor.example/x"]


def _shared_name(manifest):
    artifacts = hub_params(manifest)["artifacts"]
    artifacts.append(sample_artifact(directory="other"))


def _shared_directory(manifest):
    artifacts = hub_params(manifest)["artifacts"]
    artifacts.append(sample_artifact(name="other"))


def _binary_with_directory(manifest):
    hub_params(manifest)["artifacts"][0]["kind"] = "binary"


def _msi_without_directory(manifest):
    artifact = hub_params(manifest)["artifacts"][0]
    artifact["kind"] = "msi"
    del artifact["directory"]


def _appimage_with_directory(manifest):
    hub_params(manifest)["artifacts"][0]["kind"] = "appimage"


def _inno_without_directory(manifest):
    artifact = hub_params(manifest)["artifacts"][0]
    artifact["kind"] = "inno"
    del artifact["directory"]


def _short_unchecked_digest(manifest):
    hub_params(manifest)["artifacts"][0]["digest"] = "none:abc"


def _zcode_feed_without_its_page(manifest):
    hub_params(manifest)["releases"] = [
        {"kind": "zcode_cdn", "sources": ["https://cdn.example"], "platform": "x"}
    ]


def _unknown_feed(manifest):
    hub_params(manifest)["releases"][0]["kind"] = "gitlab"


def _feed_without_its_key(manifest):
    del hub_params(manifest)["releases"][0]["tag"]


def _bad_floor(manifest):
    manifest["platforms"]["windows-amd64"]["min_version"] = "v19041"


def _unknown_system(manifest):
    manifest["platforms"]["solaris-amd64"] = manifest["platforms"].pop("linux-debian")


def _stray_params_key(manifest):
    hub_params(manifest)["url"] = "https://vendor.example/server.tar.gz"


def _no_artifacts(manifest):
    hub_params(manifest)["artifacts"] = []


def _dmg_without_member(manifest):
    hub_params(manifest)["artifacts"][0]["kind"] = "dmg"


def _member_on_a_tarball(manifest):
    hub_params(manifest)["artifacts"][0]["member"] = "App.app/Contents/Resources"


def _member_outside_the_image(manifest):
    artifact = hub_params(manifest)["artifacts"][0]
    artifact["kind"] = "dmg"
    artifact["member"] = "App.app/../../etc"


def _uninstall_data_of_another_shape(manifest):
    manifest["uninstall_data"] = {"is_deleted": False, "line": "x"}


def _uninstall_data_in_one_language(manifest):
    manifest["uninstall_data"] = {"is_deleted": False, "text": {"en": "Data stays."}}


def _uninstall_data_deleted_beside_kept_data(manifest):
    manifest["uninstall_data"] = {
        "is_deleted": True,
        "text": {"en": "Data goes.", "zh-CN": "数据会删除。"},
    }


def _without_uninstall_data(manifest):
    del manifest["uninstall_data"]


def _uninstall_data_on_an_agent_module(manifest):
    manifest["platforms"] = {
        "linux": {"runner": "sample", "install": {"method": "agent", "params": {}}}
    }


@pytest.mark.parametrize(
    "spoil, said",
    [
        (_stray_top_key, "installer"),
        (_missing_publisher, "publisher"),
        (_missing_runner, "runner"),
        (_stray_entry_key, "kind"),
        (_wrong_method, "method"),
        (_system_version, "system"),
        (_system_without_verify, "verify"),
        (_system_uninstall_keeps_data_key, "is_data_kept"),
        (_hub_without_uninstall, "uninstall"),
        (_hub_uninstall_without_data_flag, "is_data_kept"),
        (_agent_with_params, "verify"),
        (_image_in_hub, "image"),
        (_bad_sha256, "digest"),
        (_bare_hex_digest, "digest"),
        (_bad_integrity, "digest"),
        (_source_without_file, "{file}"),
        (_shared_name, "twice"),
        (_shared_directory, "server"),
        (_binary_with_directory, "directory"),
        (_msi_without_directory, "directory"),
        (_appimage_with_directory, "directory"),
        (_inno_without_directory, "directory"),
        (_short_unchecked_digest, "digest"),
        (_zcode_feed_without_its_page, "page"),
        (_unknown_feed, "gitlab"),
        (_feed_without_its_key, "tag"),
        (_bad_floor, "min_version"),
        (_unknown_system, "solaris-amd64"),
        (_stray_params_key, "url"),
        (_no_artifacts, "artifact"),
        (_dmg_without_member, "member"),
        (_member_on_a_tarball, "member"),
        (_member_outside_the_image, "member"),
        (_uninstall_data_of_another_shape, "uninstall_data"),
        (_uninstall_data_in_one_language, "zh-CN"),
        (_uninstall_data_deleted_beside_kept_data, "disagrees"),
        (_without_uninstall_data, "uninstall_data is missing"),
        (_uninstall_data_on_an_agent_module, "carries"),
    ],
)
def test_the_loader_refuses_a_manifest_outside_the_shapes(spoil, said, manifests_dir):
    manifest = valid_manifest()
    spoil(manifest)
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "sample.json" in str(refusal.value)
    assert said in str(refusal.value)


def test_the_loader_refuses_a_name_that_is_not_the_file_s(manifests_dir):
    write_manifest(manifests_dir, "other", valid_manifest())

    with pytest.raises(ValueError, match="other.json: name"):
        load_module_manifests()


def test_the_loader_refuses_a_file_that_is_no_json_object(manifests_dir):
    (manifests_dir / "broken.json").write_text("[1, 2]", encoding="utf-8")

    with pytest.raises(ValueError, match="broken.json"):
        load_module_manifests()


def tool_manifest(**entry_overrides) -> dict:
    artifact = sample_artifact(name="tool", directory=None)
    artifact.update(entry_overrides)
    return _without_nones(
        {
            "name": "tool",
            "title": "Tool",
            "description": "A program the agent runs",
            "is_module": False,
            "publisher": "vendor/tool",
            "version": "1.0",
            "platforms": {"linux-amd64": {"artifacts": [artifact]}},
        }
    )


def test_the_loader_takes_a_tool_manifest_and_keeps_it_out_of_the_modules(
    manifests_dir,
):
    write_manifest(manifests_dir, "tool", tool_manifest())

    assert list(load_tool_manifests()) == ["tool"]
    assert load_module_manifests() == {}


@pytest.mark.parametrize(
    "manifest, said",
    [
        (tool_manifest(digest="a" * 64), "digest"),
        (tool_manifest(kind="npm"), "npm"),
        (tool_manifest(sources=["https://vendor.example/tool"]), "{file}"),
        ({**tool_manifest(), "version": ""}, "version"),
        (
            {
                **tool_manifest(),
                "platforms": {"linux-amd64": {"url": "u", "sha256": "s"}},
            },
            "url",
        ),
    ],
)
def test_the_loader_refuses_a_tool_manifest_outside_its_shape(
    manifest, said, manifests_dir
):
    write_manifest(manifests_dir, "tool", manifest)

    with pytest.raises(ValueError) as refusal:
        load_tool_manifests()

    assert "tool.json" in str(refusal.value)
    assert said in str(refusal.value)


def test_a_tool_the_release_builds_is_checked_once_its_stamp_fills_it(
    manifests_dir, monkeypatch
):
    manifest = tool_manifest()
    del manifest["version"]
    del manifest["platforms"]["linux-amd64"]["artifacts"][0]["digest"]
    write_manifest(manifests_dir, "tool", manifest)
    file = artifact_file(manifest["platforms"]["linux-amd64"]["artifacts"][0], "2.0")
    monkeypatch.setattr(
        manifests_module,
        "HUB_BUILT_TOOLS",
        {"tool": {"version": "2.0", "digests": {file: "sha256:" + "a" * 63}}},
    )

    with pytest.raises(ValueError) as refusal:
        load_tool_manifests()

    assert "tool.json" in str(refusal.value)
    assert "digest" in str(refusal.value)


# --- container entries and source sets ---


def container_manifest(**params) -> dict:
    """The sample module with one ``container`` entry on Linux of these params."""
    manifest = valid_manifest()
    manifest["uninstall_data"]["is_deleted"] = True
    manifest["platforms"] = {
        "linux": {
            "runner": "container",
            "install": {
                "method": "container",
                "params": {
                    "version": "1.0",
                    "artifacts": [
                        {
                            "name": "web",
                            "kind": "image",
                            "digest": "sha256:" + "e" * 64,
                            "sources": ["ghcr.io/acme/web"],
                        }
                    ],
                    **params,
                },
            },
        }
    }
    return manifest


def test_a_container_entry_with_no_releases_and_its_source_sets_loads(manifests_dir):
    write_manifest(manifests_dir, "sample", container_manifest(source_sets=["pypi"]))

    loaded = load_module_manifests()["sample"]
    recipe = module_recipe(loaded["platforms"]["linux"])

    assert recipe["params"]["source_sets"] == ["pypi"]
    assert "releases" not in entry_params(loaded["platforms"]["linux"])


def test_a_container_entry_naming_a_set_the_file_does_not_define_is_refused(
    manifests_dir,
):
    write_manifest(manifests_dir, "sample", container_manifest(source_sets=["conda"]))

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "conda" in str(refusal.value)


def test_a_container_module_may_name_the_memory_it_needs(manifests_dir):
    write_manifest(manifests_dir, "sample", dict(container_manifest(), memory_mib=2600))

    assert load_module_manifests()["sample"]["memory_mib"] == 2600


@pytest.mark.parametrize("memory_mib", [0, -1, 2.5, "2600", True])
def test_a_memory_that_is_no_positive_whole_number_is_refused(
    manifests_dir, memory_mib
):
    manifest = dict(container_manifest(), memory_mib=memory_mib)
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "memory_mib" in str(refusal.value)


def test_a_memory_named_by_a_module_without_a_container_entry_is_refused(
    manifests_dir,
):
    write_manifest(manifests_dir, "sample", dict(valid_manifest(), memory_mib=512))

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "container module alone" in str(refusal.value)


# --- the modules an entry requires ---

# The platforms the agent reports: a Linux of the Debian, RHEL or Arch family
# or of none, Windows and macOS.
REPORTED_PLATFORMS = [
    {"os": "linux", "family": family, "arch": arch}
    for family in ("debian", "rhel", "arch", "")
    for arch in ("amd64", "arm64")
] + [
    {"os": os_name, "family": "", "arch": arch}
    for os_name in ("windows", "darwin")
    for arch in ("amd64", "arm64")
]


def requiring_manifest(requires) -> dict:
    """The sample container module, its entry naming ``requires``."""
    manifest = container_manifest()
    manifest["platforms"]["linux"]["requires"] = requires
    return manifest


def test_an_entry_s_requires_reaches_its_recipe(manifests_dir):
    write_manifest(manifests_dir, "sample", requiring_manifest(["podman"]))
    write_manifest(manifests_dir, "plain", dict(container_manifest(), name="plain"))

    loaded = load_module_manifests()

    assert module_recipe(loaded["sample"]["platforms"]["linux"])["requires"] == [
        "podman"
    ]
    assert "requires" not in module_recipe(loaded["plain"]["platforms"]["linux"])


@pytest.mark.parametrize(
    "requires, said",
    [
        ([], "list of strings"),
        ("podman", "list of strings"),
        ([""], "not empty"),
        (["podman", "podman"], "twice"),
        (["sample"], "its own module"),
    ],
)
def test_a_requires_of_another_shape_is_refused(manifests_dir, requires, said):
    write_manifest(manifests_dir, "sample", requiring_manifest(requires))

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "requires" in str(refusal.value)
    assert said in str(refusal.value)


def test_every_shipped_container_entry_requires_containers_and_no_other_anything():
    for name, manifest in load_module_manifests().items():
        for key, entry in manifest["platforms"].items():
            is_container = entry["install"]["method"] == "container"
            assert entry_requires(entry) == (["podman"] if is_container else []), (
                name,
                key,
            )


def test_every_module_in_the_catalog_has_a_manifest():
    from neutrino_hub.modules.devices.constants import DEVICE_MODULE_CATALOG_PATH

    manifests = load_module_manifests()
    catalog = json.loads(DEVICE_MODULE_CATALOG_PATH.read_text(encoding="utf-8"))

    listed = [item["name"] for item in catalog["modules"]]
    assert [name for name in listed if name not in manifests] == []


def test_every_required_module_is_in_the_catalog_and_runs_where_it_is_required():
    from neutrino_hub.modules.devices.constants import DEVICE_MODULE_CATALOG_PATH

    manifests = load_module_manifests()
    catalog = json.loads(DEVICE_MODULE_CATALOG_PATH.read_text(encoding="utf-8"))
    listed = {item["name"] for item in catalog["modules"]}
    for platform in REPORTED_PLATFORMS:
        for name, manifest in manifests.items():
            _, entry = resolve_platform_entry(manifest, platform)
            for required in entry_requires(entry):
                assert required in listed and required in manifests, (name, required)
            if platform["os"] != "linux" or platform["family"]:
                assert missing_requirement(manifests, entry, platform) == "", (
                    name,
                    platform,
                )


@pytest.mark.parametrize("name", ["ayakaleaf", "hermes_webui", "astrbot"])
def test_a_container_module_cannot_run_on_a_linux_of_no_family(name):
    manifests = load_module_manifests()
    platform = {"os": "linux", "family": "", "arch": "amd64"}

    _, entry = resolve_platform_entry(manifests[name], platform)

    assert entry is not None
    assert missing_requirement(manifests, entry, platform) == "podman"


def test_the_shipped_requires_form_no_cycle():
    manifests = load_module_manifests()
    edges = {
        name: {
            required
            for entry in manifest["platforms"].values()
            for required in entry_requires(entry)
        }
        for name, manifest in manifests.items()
    }
    for start in edges:
        reached: set = set()
        pending = list(edges[start])
        while pending:
            name = pending.pop()
            if name not in reached:
                reached.add(name)
                pending += list(edges.get(name, ()))
        assert start not in reached, start


def _npm_with_sources(manifest):
    artifact = hub_params(manifest)["artifacts"][1]
    artifact["sources"] = ["https://registry.example"]


def _npm_without_its_set(manifest):
    del hub_params(manifest)["artifacts"][1]["source_set"]


def _npm_of_another_set(manifest):
    hub_params(manifest)["artifacts"][1]["source_set"] = "pypi"


def _npm_hosts_without_a_probe(manifest):
    del hub_params(manifest)["artifacts"][1]["hosts_probe"]


def _npm_probe_of_another_setting(manifest):
    hub_params(manifest)["artifacts"][1]["hosts_probe"] = {"other": "/v1/cli.tar.gz"}


def _npm_probe_that_is_no_path(manifest):
    held = hub_params(manifest)["artifacts"][1]["hosts_probe"]
    held["npm_config_cli_binary_host"] = "v1/cli.tar.gz"


@pytest.mark.parametrize(
    "spoil, said",
    [
        (_npm_with_sources, "sources"),
        (_npm_without_its_set, "source_set"),
        (_npm_of_another_set, "npm set"),
        (_npm_hosts_without_a_probe, "must name each setting of hosts"),
        (_npm_probe_of_another_setting, "must name each setting of hosts"),
        (_npm_probe_that_is_no_path, "is not of the form"),
    ],
)
def test_an_npm_artifact_names_the_npm_set_alone(spoil, said, manifests_dir):
    manifest = valid_manifest()
    spoil(manifest)
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert said in str(refusal.value)


def test_every_shipped_npm_artifact_names_the_npm_set():
    for manifest in load_module_manifests().values():
        for entry in manifest["platforms"].values():
            for artifact in entry_params(entry).get("artifacts") or []:
                if artifact["kind"] == "npm":
                    assert artifact["source_set"] == "npm"
                    assert "sources" not in artifact


# --- a tarball from the npm set ---

PROGRAM_INTEGRITY = "sha512-" + "c" * 86 + "=="


def program_manifest() -> dict:
    """A command line program's manifest: one hub entry whose tarball names
    the npm set."""
    manifest = valid_manifest()
    manifest["name"] = "codex"
    del manifest["platforms"]["linux-debian"]
    params = hub_params(manifest)
    params["artifacts"] = [
        {
            "name": "codex",
            "kind": "tar_gz",
            "directory": "package",
            "file": "@openai/codex/-/codex-{version}-win32-x64.tgz",
            "digest": PROGRAM_INTEGRITY,
            "source_set": "npm",
        }
    ]
    return manifest


def test_the_loader_takes_a_hub_tarball_named_by_the_npm_set(manifests_dir):
    write_manifest(manifests_dir, "codex", program_manifest())

    manifest = load_module_manifests()["codex"]
    (artifact,) = entry_artifacts(manifest, manifest["platforms"]["windows-amd64"])

    assert artifact_sources(artifact, "0.166.0") == [
        f"{registry}/@openai/codex/-/codex-0.166.0-win32-x64.tgz"
        for registry in NPM_REGISTRIES
    ]


def _set_tarball_with_sources(manifest):
    hub_params(manifest)["artifacts"][0]["sources"] = ["https://r.example/{file}"]


def _set_tarball_of_another_set(manifest):
    hub_params(manifest)["artifacts"][0]["source_set"] = "pypi"


def _set_tarball_under_a_sha256(manifest):
    hub_params(manifest)["artifacts"][0]["digest"] = "sha256:" + "a" * 64


def _set_zip(manifest):
    hub_params(manifest)["artifacts"][0]["kind"] = "zip"


def _tarball_with_no_source(manifest):
    del hub_params(manifest)["artifacts"][0]["source_set"]


@pytest.mark.parametrize(
    "spoil, said",
    [
        (_set_tarball_with_sources, "sources"),
        (_set_tarball_of_another_set, "npm set"),
        (_set_tarball_under_a_sha256, "digest"),
        (_set_zip, "tar_gz"),
        (_tarball_with_no_source, "sources"),
    ],
)
def test_the_loader_refuses_a_program_entry_outside_its_shape(
    spoil, said, manifests_dir
):
    manifest = program_manifest()
    spoil(manifest)
    write_manifest(manifests_dir, "codex", manifest)

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "codex.json" in str(refusal.value) and said in str(refusal.value)


# The guest login each shipped module with a page names; Ayakaleaf's
# manifest comes with its module.
SHIPPED_GUEST_LOGINS = {
    "gitea": "app",
    "vscode": "run_account",
    "vs_codium": "run_account",
    "code_server": "run_account",
    "cloudcli": "run_account",
    "codeg": "run_account",
    "dsh": "run_account",
    "codebuddy_code": "run_account",
    "kimi_code": "run_account",
    "openidea": "run_account",
    "hermes_webui": "run_account",
    "astrbot": "run_account",
    "siyuan": "run_account",
    "comfyui": "run_account",
}


def test_every_shipped_module_with_a_page_names_its_guest_login():
    manifests = load_module_manifests()

    named = {
        name: manifest["web_share"]["guest_login"]
        for name, manifest in manifests.items()
        if "web_share" in manifest and name != "ayakaleaf"
    }

    assert named == SHIPPED_GUEST_LOGINS
    for name, login in SHIPPED_GUEST_LOGINS.items():
        assert guest_login_of(manifests, name) == login
    assert guest_login_of(manifests, "samba") == ""


@pytest.mark.parametrize(
    "web_share, said",
    [
        ({"guest_login": "owner"}, "guest login"),
        ({"guest_login": "app", "is_open": True}, "web_share"),
        ({}, "guest_login"),
        ("app", "web_share"),
    ],
)
def test_the_loader_refuses_a_web_share_of_another_shape(
    web_share, said, manifests_dir
):
    manifest = valid_manifest()
    manifest["web_share"] = web_share
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "sample.json" in str(refusal.value) and said in str(refusal.value)


def test_the_loader_takes_each_guest_login(manifests_dir):
    for login in ("app", "guest_account", "run_account"):
        manifest = valid_manifest()
        manifest["web_share"] = {"guest_login": login}
        write_manifest(manifests_dir, "sample", manifest)

        assert guest_login_of(load_module_manifests(), "sample") == login


# --- locks of Python packages, trees of a tag and zips that place files ---

# A tree digest of the form a manifest names.
TREE = "git-tree:" + "a" * 40


def lock_manifest(manifests_dir, **lock) -> dict:
    """The sample manifest whose hub entry names a lock beside it and no releases."""
    manifest = valid_manifest()
    params = hub_params(manifest)
    params.pop("releases")
    locks = manifests_dir / "sample" / "2.0"
    locks.mkdir(parents=True, exist_ok=True)
    (locks / "cpu_x.txt").write_text("a==1 --hash=sha256:" + "c" * 64 + "\n")
    (locks / "gpu_x.txt").write_text("a==1 --hash=sha256:" + "d" * 64 + "\n")
    params["artifacts"] = [
        sample_artifact(),
        {
            "name": "venv",
            "kind": "uv_lock",
            "file": "{build}_x.txt",
            "builds": {"gpu": "sha256:" + "1" * 64, "cpu": "sha256:" + "2" * 64},
            "source_sets": ["pypi"],
            **lock,
        },
    ]
    return manifest


def test_the_loader_takes_a_lock_beside_the_manifest(manifests_dir):
    write_manifest(manifests_dir, "sample", lock_manifest(manifests_dir))

    manifest = load_module_manifests()["sample"]
    entry = manifest["platforms"]["windows-amd64"]

    assert manifests_module.lock_builds(manifest, entry) == ["gpu", "cpu"]
    assert module_recipe(entry, build="cpu")["params"]["artifacts"][-1]["digest"] == (
        "sha256:" + "2" * 64
    )


@pytest.mark.parametrize(
    "lock, said",
    [
        ({"builds": {}}, "builds"),
        ({"builds": {"Gpu": "sha256:" + "1" * 64}}, "build"),
        ({"builds": {"gpu": "sha1:x"}}, "build gpu"),
        ({"digest": "sha256:" + "1" * 64}, "digest or builds"),
        ({"file": "cpu_x.txt"}, "{build}"),
        ({"file": "{build}_y.txt"}, "names no lock"),
        ({"source_sets": []}, "source_sets"),
        ({"source_sets": ["conda"]}, "names no set"),
        ({"sources": ["https://a.example/{file}"]}, "sources"),
        ({"directory": "Mcp"}, "directory"),
    ],
)
def test_the_loader_refuses_a_lock_of_another_shape(manifests_dir, lock, said):
    write_manifest(manifests_dir, "sample", lock_manifest(manifests_dir, **lock))

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "sample.json" in str(refusal.value) and said in str(refusal.value)


def test_a_hub_entry_naming_a_lock_is_refused_with_releases(manifests_dir):
    manifest = lock_manifest(manifests_dir)
    hub_params(manifest)["releases"] = hub_params(valid_manifest())["releases"]
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "releases is named beside a uv_lock" in str(refusal.value)


def test_a_hub_entry_naming_no_releases_loads_with_its_version_locked(manifests_dir):
    manifest = valid_manifest()
    hub_params(manifest).pop("releases")
    write_manifest(manifests_dir, "sample", manifest)

    loaded = load_module_manifests()["sample"]

    assert is_locked(loaded, loaded["platforms"]["windows-amd64"])


@pytest.mark.parametrize(
    "kind, digest",
    [
        ("appimage", "sha512-" + "b" * 86 + "=="),
        ("inno", "none:" + "c" * 64),
        ("dmg", "sha512-" + "b" * 86 + "=="),
        ("nsis", "none:" + "c" * 64),
        ("tar_gz", "none:" + "c" * 64),
    ],
)
def test_a_file_takes_a_sha512_or_no_digest_and_the_two_new_feeds(
    manifests_dir, kind, digest
):
    """ZCode's files name the SHA-512 of their ``latest.yml``; Grok Build's
    desktop app names none."""
    manifest = valid_manifest()
    artifact = sample_artifact(kind=kind, digest=digest)
    if kind == "appimage":
        artifact.pop("directory")
    if kind == "dmg":
        artifact["member"] = "ZCode.app"
    hub_params(manifest)["artifacts"][0] = artifact
    hub_params(manifest)["releases"] = [
        {"kind": "cursor_download", "sources": ["https://a.example"], "platform": "x"},
        {
            "kind": "zcode_cdn",
            "sources": ["https://cdn.example"],
            "platform": "linux-x64",
            "page": "https://zcode.example/cn",
            "min_release": "4.0",
        },
    ]
    write_manifest(manifests_dir, "sample", manifest)

    assert load_module_manifests()["sample"]


@pytest.mark.parametrize("kind", ["tar_gz"])
def test_a_git_tree_digest_is_taken_on_a_tar_gz(manifests_dir, kind):
    manifest = valid_manifest()
    hub_params(manifest)["artifacts"][0] = sample_artifact(kind=kind, digest=TREE)
    write_manifest(manifests_dir, "sample", manifest)

    assert load_module_manifests()["sample"]


@pytest.mark.parametrize("kind", ["zip", "binary", "nsis"])
def test_a_git_tree_digest_is_refused_on_any_other_kind(manifests_dir, kind):
    manifest = valid_manifest()
    artifact = sample_artifact(kind=kind, digest=TREE)
    if kind == "binary":
        artifact.pop("directory")
    hub_params(manifest)["artifacts"][0] = artifact
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "digest" in str(refusal.value)


def test_a_zip_naming_a_member_places_its_files_in_another_s_directory(
    manifests_dir,
):
    manifest = valid_manifest()
    artifacts = hub_params(manifest)["artifacts"]
    artifacts.append(
        sample_artifact(name="runtime", kind="zip", member="lib/data", file="r.whl")
    )
    write_manifest(manifests_dir, "sample", manifest)

    assert load_module_manifests()["sample"]
    artifacts[-1].pop("member")
    write_manifest(manifests_dir, "sample", manifest)
    with pytest.raises(ValueError) as refusal:
        load_module_manifests()
    assert "beside another" in str(refusal.value)


# --- ComfyUI's manifest, its locks and its tree ---

COMFYUI_VERSION = "0.46.0"
COMFYUI_LOCKS = Path(manifests_module.MANIFESTS_DIR) / "comfyui" / COMFYUI_VERSION
# The builds each ComfyUI entry has a lock of, in the module page's order.
COMFYUI_BUILDS = {
    "linux-amd64": ["nvidia", "amd", "intel", "cpu"],
    "linux-arm64": ["nvidia", "cpu"],
    "windows-amd64": ["nvidia", "intel", "cpu"],
    "darwin-arm64": [],
}
COMFYUI_TREE = "git-tree:2bd4ec8b4c66bad8d78eaf323b33fb0da5a995e0"  # scan: allow


def test_comfyui_names_its_four_entries_and_no_intel_mac():
    manifest = load_module_manifests()["comfyui"]

    assert set(manifest["platforms"]) == set(COMFYUI_BUILDS)
    assert manifest["platforms"]["darwin-arm64"]["min_version"] == "14"
    assert all(
        "min_version" not in entry
        for key, entry in manifest["platforms"].items()
        if key != "darwin-arm64"
    )
    for platform in (
        {"os": "darwin", "family": "", "arch": "amd64", "version": "15.1"},
        {"os": "darwin", "family": "", "arch": "arm64", "version": "13.6"},
        {"os": "windows", "family": "", "arch": "arm64", "version": "26100"},
    ):
        assert resolve_platform_entry(manifest, platform) == ("", None), platform


def test_comfyui_names_its_artifacts_in_the_install_s_order_and_no_releases():
    manifest = load_module_manifests()["comfyui"]

    for key, entry in manifest["platforms"].items():
        params = entry_params(entry)
        names = [artifact["name"] for artifact in params["artifacts"]]
        expected = ["python", "uv", "source", "mcp", "venv"]
        if key.startswith("windows"):
            expected.insert(3, "vc_runtime")
        assert names == expected, key
        assert "releases" not in params, key
        assert params["version"] == COMFYUI_VERSION
        assert params["uninstall"] == {"post_uninstall": [], "is_data_kept": True}
        source = params["artifacts"][2]
        assert (source["kind"], source["digest"]) == ("tar_gz", COMFYUI_TREE)
        assert artifact_sources(source, COMFYUI_VERSION) == [
            "https://codeload.github.com/Comfy-Org/ComfyUI/tar.gz/refs/tags/v0.46.0"
        ]
    verify = {
        key: entry_params(entry)["verify"]
        for key, entry in manifest["platforms"].items()
    }
    assert verify["linux-amd64"] == (
        '"/var/lib/neutrino/agent/comfyui/python/bin/python3" --version'
    )
    assert verify["windows-amd64"] == (
        '"%ProgramData%\\Neutrino\\agent\\state\\comfyui\\python\\python.exe"'
        " --version"
    )
    assert verify["darwin-arm64"] == (
        '"/Library/Application Support/Neutrino/agent/state/comfyui/python/bin/'
        'python3" --version'
    )


def test_comfyui_places_the_visual_cpp_runtime_beside_python_on_windows():
    manifest = load_module_manifests()["comfyui"]
    params = entry_params(manifest["platforms"]["windows-amd64"])
    runtime = params["artifacts"][3]

    assert runtime == {
        "name": "vc_runtime",
        "kind": "zip",
        "directory": "python",
        "member": "msvc_runtime-14.51.36231.data/data",
        "file": "msvc_runtime-14.51.36231-cp313-cp313-win_amd64.whl",
        "digest": "sha256:f3c3ac4f733a774f6ae209567e533bfde6f72dc1c10977733bfe09ce01e5b624",  # scan: allow
        "sources": [
            "https://files.pythonhosted.org/packages/c2/6e/"
            "7ba5696e9d8c1bcb01352f06e441497c308e84f75aba598400646ab31ca7/{file}"
        ],
    }


def test_each_comfyui_lock_digest_is_the_sha256_of_its_lock_beside_the_manifest():
    manifest = load_module_manifests()["comfyui"]
    named = set()

    for key, entry in manifest["platforms"].items():
        locks = [
            artifact
            for artifact in entry_params(entry)["artifacts"]
            if artifact["kind"] == "uv_lock"
        ]
        assert [lock["name"] for lock in locks] == ["mcp", "venv"], key
        assert locks[0]["source_sets"] == ["pypi"]
        assert locks[0]["directory"] == "mcp"
        venv = locks[1]
        assert "directory" not in venv
        assert list(venv.get("builds") or {}) == COMFYUI_BUILDS[key], key
        for lock in locks:
            for build in lock.get("builds") or [""]:
                path = manifests_module.lock_path(
                    manifest, COMFYUI_VERSION, lock, build
                )
                digest = manifests_module.lock_digest(lock, build)
                assert path.parent == COMFYUI_LOCKS
                assert (
                    digest == "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
                )
                named.add(path.name)
        if COMFYUI_BUILDS[key]:
            assert venv["source_sets"] == ["pytorch", "pypi"]
        else:
            assert venv["source_sets"] == ["pypi"]
    assert named == {path.name for path in COMFYUI_LOCKS.glob("*.txt")}


def test_comfyui_s_recipe_names_the_lock_of_one_build_with_its_sets():
    manifest = load_module_manifests()["comfyui"]
    entry = manifest["platforms"]["linux-amd64"]
    venv = entry_params(entry)["artifacts"][-1]

    recipe = module_recipe(entry, build="amd")
    sent = recipe["params"]["artifacts"]

    assert [artifact["name"] for artifact in sent] == [
        "python",
        "uv",
        "source",
        "mcp",
        "venv",
    ]
    assert sent[-1] == {
        "name": "venv",
        "kind": "uv_lock",
        "digest": venv["builds"]["amd"],
        "source_sets": ["pytorch", "pypi"],
    }
    assert sent[3]["directory"] == "mcp" and "file" not in sent[3]
    assert sent[2]["digest"] == COMFYUI_TREE
    assert "releases" not in recipe["params"]
    assert [
        artifact["name"] for artifact in module_recipe(entry)["params"]["artifacts"]
    ] == [
        "python",
        "uv",
        "source",
        "mcp",
    ]


# --- a file the hub makes ---


def made_artifact(**overrides) -> dict:
    """A front end the hub makes from the version's deb."""
    artifact = {
        "name": "front",
        "kind": "tar_gz",
        "directory": "dist",
        "digest": "git-tree:" + "2" * 40,
        "recipe": "openidea_frontend",
        "from": {
            "file": "desk_{version}_amd64.deb",
            "digest": "sha256:" + "3" * 64,
            "sources": ["https://vendor.example/v{version}/{file}"],
        },
    }
    artifact.update(overrides)
    return artifact


def with_made(manifest: dict, **overrides) -> dict:
    hub_params(manifest)["artifacts"].append(made_artifact(**overrides))
    return manifest


def test_the_loader_takes_a_made_file_beside_the_entry_s_artifacts(manifests_dir):
    write_manifest(manifests_dir, "sample", with_made(valid_manifest()))

    artifacts = entry_artifacts(
        load_module_manifests()["sample"],
        load_module_manifests()["sample"]["platforms"]["windows-amd64"],
    )

    assert artifacts[-1] == made_artifact()
    assert is_made_artifact(artifacts[-1])
    assert not is_made_artifact(artifacts[0])


def test_the_recipe_the_state_holds_names_no_recipe_and_no_upstream_file():
    recipe = module_recipe(
        {
            "runner": "sample",
            "install": {
                "method": "hub",
                "params": {"version": "1.0", "artifacts": [made_artifact()]},
            },
        }
    )

    assert recipe["params"]["artifacts"] == [
        {
            "name": "front",
            "kind": "tar_gz",
            "digest": "git-tree:" + "2" * 40,
            "directory": "dist",
        }
    ]


@pytest.mark.parametrize(
    "overrides, said",
    [
        ({"kind": "zip"}, "must be tar_gz"),
        ({"recipe": "vscode_frontend"}, "names no recipe"),
        ({"digest": "sha256:" + "2" * 64}, "git-tree"),
        ({"directory": "server"}, "beside another"),
        ({"file": "front.tar.gz"}, "file"),
        ({"from": {"file": "desk.deb", "digest": "sha256:" + "3" * 64}}, "sources"),
        (
            {
                "from": {
                    "file": "desk.deb",
                    "digest": "git-tree:" + "3" * 40,
                    "sources": ["https://vendor.example/{file}"],
                }
            },
            "from digest",
        ),
        (
            {
                "from": {
                    "file": "desk.deb",
                    "digest": "sha256:" + "3" * 64,
                    "sources": ["https://vendor.example/desk.deb"],
                }
            },
            "{file}",
        ),
    ],
)
def test_the_loader_refuses_a_made_file_of_another_shape(
    overrides, said, manifests_dir
):
    write_manifest(manifests_dir, "sample", with_made(valid_manifest(), **overrides))

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "sample.json" in str(refusal.value)
    assert said in str(refusal.value)


# --- components, their shortcuts and a module no longer supported ---


def components_manifest() -> dict:
    """The sample with two components on its hub entry: a page and a desktop program."""
    manifest = valid_manifest()
    del manifest["platforms"]["linux-debian"]
    manifest["components"] = {
        "web": {
            "title": {"en": "Web service", "zh-CN": "网页服务"},
            "capabilities": ["network_app"],
        },
        "desktop": {
            "title": {"en": "Desktop app", "zh-CN": "桌面版"},
            "capabilities": ["desktop"],
            "desktop": {
                "name": "Sample",
                "programs": {
                    "windows": "desktop/Sample.exe",
                    "linux": "desktop/sample",
                },
                "icon": "desktop/sample.png",
                "environment": {"SAMPLE_MODE": "1"},
            },
        },
    }
    params = hub_params(manifest)
    params["artifacts"] = [
        sample_artifact(component="web"),
        sample_artifact(name="desktop", directory="desktop", component="desktop"),
    ]
    params["verify"] = {"web": "sample --version", "desktop": "sample-ui --version"}
    return manifest


def test_a_module_of_several_components_loads(manifests_dir):
    write_manifest(manifests_dir, "sample", components_manifest())

    loaded = load_module_manifests()["sample"]

    assert list(loaded["components"]) == ["web", "desktop"]


def _verify_one_command(manifest):
    hub_params(manifest)["verify"] = "sample --version"


def _verify_unknown_component(manifest):
    hub_params(manifest)["verify"]["tray"] = "tray --version"


def _artifact_without_component(manifest):
    del hub_params(manifest)["artifacts"][1]["component"]


def _component_without_artifact(manifest):
    hub_params(manifest)["artifacts"][1]["component"] = "web"


def _component_artifact_without_directory(manifest):
    del hub_params(manifest)["artifacts"][1]["directory"]


def _component_beside_a_one_component_module(manifest):
    del manifest["components"]
    hub_params(manifest)["verify"] = "sample --version"


def _desktop_capability_without_desktop(manifest):
    del manifest["components"]["desktop"]["desktop"]


def _desktop_without_its_capability(manifest):
    manifest["components"]["desktop"]["capabilities"] = []


def _unknown_capability(manifest):
    manifest["components"]["web"]["capabilities"] = ["web"]


def _title_in_one_language(manifest):
    manifest["components"]["web"]["title"] = {"en": "Web service"}


def _bad_component_id(manifest):
    manifest["components"]["Web"] = manifest["components"].pop("web")


def _program_of_no_system(manifest):
    manifest["components"]["desktop"]["desktop"]["programs"]["solaris"] = "x"


def _program_outside_the_module(manifest):
    manifest["components"]["desktop"]["desktop"]["programs"]["linux"] = "../bin/sh"


def _two_desktops(manifest):
    manifest["components"]["web"]["capabilities"] = ["desktop"]
    manifest["components"]["web"]["desktop"] = {
        "name": "Web",
        "programs": {"linux": "web/web"},
    }


def _bad_variable(manifest):
    manifest["components"]["desktop"]["desktop"]["environment"] = {"1X": "y"}


def _obsolete_not_a_bool(manifest):
    manifest["is_obsolete"] = "yes"


@pytest.mark.parametrize(
    "spoil, said",
    [
        (_verify_one_command, "verify"),
        (_verify_unknown_component, "tray"),
        (_artifact_without_component, "None"),
        (_component_without_artifact, "names no artifact"),
        (_component_artifact_without_directory, "directory"),
        (_component_beside_a_one_component_module, "name no component"),
        (_desktop_capability_without_desktop, "desktop"),
        (_desktop_without_its_capability, "desktop"),
        (_unknown_capability, "capabilities"),
        (_title_in_one_language, "zh-CN"),
        (_bad_component_id, "Web"),
        (_program_of_no_system, "solaris"),
        (_program_outside_the_module, "inside the module"),
        (_two_desktops, "one component at most"),
        (_bad_variable, "1X"),
        (_obsolete_not_a_bool, "is_obsolete"),
    ],
)
def test_the_loader_refuses_components_outside_their_shape(spoil, said, manifests_dir):
    manifest = components_manifest()
    spoil(manifest)
    write_manifest(manifests_dir, "sample", manifest)

    with pytest.raises(ValueError) as refusal:
        load_module_manifests()

    assert "sample.json" in str(refusal.value)
    assert said in str(refusal.value)


DESKTOP_WINDOWS = {"os": "windows", "arch": "amd64", "has_desktop": True}


@pytest.mark.parametrize(
    "platform, stored, chosen",
    [
        (DESKTOP_WINDOWS, None, ["web", "desktop"]),
        ({**DESKTOP_WINDOWS, "has_desktop": False}, None, ["web"]),
        ({"os": "windows", "arch": "amd64"}, None, ["web"]),
        (DESKTOP_WINDOWS, ["desktop"], ["desktop"]),
        # A choice the machine can no longer install is no choice.
        ({**DESKTOP_WINDOWS, "has_desktop": False}, ["desktop"], ["web"]),
    ],
)
def test_a_machine_installs_its_choice_among_the_components_it_can(
    platform, stored, chosen
):
    manifest = components_manifest()
    _, entry = resolve_platform_entry(manifest, platform)

    assert chosen_components(manifest, entry, platform, stored) == chosen


def test_a_recipe_carries_the_chosen_components_and_each_shortcut_of_its_system():
    manifest = components_manifest()
    _, entry = resolve_platform_entry(manifest, DESKTOP_WINDOWS)

    recipe = component_recipe(module_recipe(entry), manifest, DESKTOP_WINDOWS, ["web"])

    assert recipe["components"] == ["web"]
    assert recipe["desktops"] == {
        "desktop": {
            "name": "Sample",
            "program": "desktop/Sample.exe",
            "icon": "desktop/sample.png",
            "environment": {"SAMPLE_MODE": "1"},
        }
    }
    assert [artifact["component"] for artifact in recipe["params"]["artifacts"]] == [
        "web",
        "desktop",
    ]
    assert recipe["params"]["verify"] == {
        "web": "sample --version",
        "desktop": "sample-ui --version",
    }


def test_a_shortcut_of_no_program_for_the_system_is_left_out_of_the_recipe():
    manifest = components_manifest()
    platform = {"os": "darwin", "arch": "arm64", "has_desktop": True}
    manifest["platforms"]["darwin-arm64"] = manifest["platforms"]["windows-amd64"]
    _, entry = resolve_platform_entry(manifest, platform)

    recipe = component_recipe(module_recipe(entry), manifest, platform, ["web"])

    assert recipe["desktops"] == {}


def test_a_module_of_one_component_keeps_its_recipe_as_it_was():
    manifest = valid_manifest()
    _, entry = resolve_platform_entry(manifest, DESKTOP_WINDOWS)
    recipe = module_recipe(entry)

    assert component_recipe(recipe, manifest, DESKTOP_WINDOWS, []) == recipe
    assert entry_components(manifest, entry) == []
    assert component_capabilities(manifest, entry) == []


def test_a_module_s_components_give_their_capabilities_in_the_chip_s_order():
    manifest = components_manifest()
    manifest["components"]["desktop"]["capabilities"] = ["desktop", "cli"]
    _, entry = resolve_platform_entry(manifest, DESKTOP_WINDOWS)

    assert component_capabilities(manifest, entry) == [
        "cli",
        "network_app",
        "desktop",
    ]


def test_the_shipped_obsolete_modules_are_the_ones_named():
    obsolete = [
        name
        for name, manifest in load_module_manifests().items()
        if is_obsolete(manifest)
    ]

    assert obsolete == ["code_server"]
