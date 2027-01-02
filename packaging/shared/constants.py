"""What the project names its package files, its machines and its release
sites.

The build scripts read these tables. A running hub learns what it needs of
them from the stamp its build writes into ``neutrino_hub/_version.py``.
"""

# The file each format writes, and so the name the hub asks a release for
# when it updates itself. `name` is the package, `version` the release,
# `architecture` the machine as that format spells it, and `suffix` the
# edition's, from PACKAGING_EDITION_SUFFIXES, empty for the client.
PACKAGING_ASSET_PATTERNS = {
    "deb": "{name}_{version}_{architecture}{suffix}.deb",
    "rpm": "{name}-{version}-1.{architecture}{suffix}.rpm",
    "pkg": "{name}-{version}-1-{architecture}{suffix}.pkg.tar.zst",
    "msi": "{name}-{version}-windows-{architecture}{suffix}.msi",
    "macos_pkg": "{name}-{version}-macos-{architecture}{suffix}.pkg",
    "apk": "{name}-{version}-android{suffix}.apk",
    "ipa": "{name}-{version}-ios{suffix}.ipa",
}

# The compression every .rpm is written with, as rpmbuild's `_binary_payload`:
# xz at preset 9, which unpacks in 65 MiB of memory. Every rpm of the RHEL
# family and Fedora reads it.
PACKAGING_RPM_PAYLOAD = "w9.xzdio"

# The Go toolchain the two Go programs and the phones' libraries are built
# with, and the targets each program is cross-compiled for, as
# `dist/go/<target>/` names them.
PACKAGING_GO_VERSION = "1.27.5"
PACKAGING_GO_TARGETS = (
    "linux-amd64",
    "linux-arm64",
    "windows-amd64",
    "darwin-arm64",
    "darwin-amd64",
)

# The Zig release whose C compiler the AI gateway's Linux and Windows plugins
# are built with: the wheel of each build machine and its hash, and Zig's name
# of each target, with the oldest glibc the library runs on.
PACKAGING_ZIG_VERSION = "0.17.1"
PACKAGING_ZIG_WHEELS = {
    "x86_64": (
        "https://files.pythonhosted.org/packages/59/e3/"
        "2a34676370a11c36b7cd04ffb2439c1089c0530cf4b01408c77cf7f8d9c3/"
        "ziglang-0.17.1-py3-none-manylinux_2_12_x86_64.manylinux2010_x86_64"
        ".musllinux_1_1_x86_64.whl",
        "ea6cc5d87b033cf0aedfbc8f9549a908cae6c50ac31f1698188fa48a74524b54",  # scan: allow
    ),
    "aarch64": (
        "https://files.pythonhosted.org/packages/91/72/"
        "bb7c4f098ba3e535fa2ebefd9f26327ba63fb0672562959255cb5dd37aff/"
        "ziglang-0.17.1-py3-none-manylinux_2_17_aarch64.manylinux2014_aarch64"
        ".musllinux_1_1_aarch64.whl",
        "b7c5f02fccd40f89b999ee16a1f5ddced56e6182370f8affe494bcf8a28cf07e",  # scan: allow
    ),
}
PACKAGING_ZIG_TARGETS = {
    "linux-amd64": "x86_64-linux-gnu.2.17",
    "linux-arm64": "aarch64-linux-gnu.2.17",
    "windows-amd64": "x86_64-windows-gnu",
}

# The release sites of each edition, GitHub for intl and CNB for cn, each
# holding its edition's files alone: each the address of a tag's files, with
# `{tag}` open, and the address of `latest.json`, which names the latest
# release as {tag, version}. A release build stamps its edition's sites into
# the hub, and every build of the install scripts into its edition's
# scripts; a checkout names none.
PACKAGING_RELEASE_SITES = {
    "intl": (
        {
            "files": "https://github.com/iffiX/neutrino/releases/download/{tag}/",
            "latest": "https://github.com/iffiX/neutrino/releases/latest/download/latest.json",
        },
    ),
    "cn": (
        {
            "files": "https://cnb.cool/iffi-X/neutrino/-/releases/download/{tag}/",
            "latest": "https://cnb.cool/iffi-X/neutrino/-/git/raw/main/latest.json",
        },
    ),
}
# The client's package, built once for both editions: its files name no
# edition and every site holds them. Its sites are every site of both
# editions, GitHub first, stamped into a tag's build of the client and into
# the install scripts of both editions for a client install.
PACKAGING_CLIENT_PACKAGE = "neutrino-client"
PACKAGING_CLIENT_RELEASE_SITES = tuple(
    site for sites in PACKAGING_RELEASE_SITES.values() for site in sites
)
# The two files each site's release writes over its others: the one that
# names the release and the one that lists every file's sha256; and the
# variable a build in a container reads as "1" when it stamps the release
# sites.
PACKAGING_LATEST_FILE = "latest.json"
PACKAGING_CHECKSUMS_FILE = "SHA256SUMS"
PACKAGING_RELEASE_SITES_ENV = "NEUTRINO_HAS_RELEASE_SITES"

# The name each family gives the same machine.
PACKAGING_ARCHITECTURE_NAMES = {
    "amd64": {"debian": "amd64", "rhel": "x86_64", "arch": "x86_64"},
    "arm64": {"debian": "arm64", "rhel": "aarch64", "arch": "aarch64"},
}

# The two editions, the file at the root of a tree naming its own, and what
# each edition's file names hold before the extension.
PACKAGING_EDITIONS = ("intl", "cn")
PACKAGING_EDITION_FILE = "EDITION"
PACKAGING_EDITION_SUFFIXES = {"intl": "", "cn": "-cn"}

# Every repository path that exists for the feature the mainland edition `cn`
# leaves out, the proxy, and for nothing else: its packages, their mirrored
# tests, its frontend files, its examples and unit templates, and the scripts
# that build its programs. Deleting these from the tree is the whole of
# what makes the mainland tree. The one list of what `cn` leaves out.
PACKAGING_CN_LEFT_OUT_PATHS = (
    # The hub: the proxy.
    "hub/neutrino_hub/modules/xray",
    "hub/neutrino_hub/modules/tun",
    "hub/neutrino_hub/web/routers/hub/proxy.py",
    "hub/neutrino_hub/web/routers/hub/proxy_node.py",
    "hub/neutrino_hub/data/examples/xray",
    "hub/neutrino_hub/data/services/neutrino_hub_xray.service",
    "hub/tests/modules/xray",
    "hub/tests/modules/tun",
    "hub/tests/web/routers/hub/test_proxy.py",
    "hub/tests/web/routers/hub/test_proxy_node.py",
    "licenses/xray_core.txt",
    "licenses/v2fly_geoip.txt",
    "licenses/v2fly_domain_list_community.txt",
    # The panel: the Proxy page and the panels only it shows.
    "hub/frontend/src/pages/proxy_page.tsx",
    "hub/frontend/src/pages/proxy_page.css",
    "hub/frontend/src/components/nodes_panel.tsx",
    "hub/frontend/src/components/nodes_panel.css",
    "hub/frontend/src/components/node_card.tsx",
    "hub/frontend/src/components/node_card.css",
    "hub/frontend/src/node_draft.ts",
    "hub/frontend/src/components/geodata_panel.tsx",
    "hub/frontend/src/components/geodata_panel.css",
)

# The released packages a Windows check installs first, so the package it
# checks goes on over an earlier version as an upgrade does: each target's
# asset and its hash. The agent's 0.4.0 ran upstream's RustDesk installer,
# which an upgrade takes away. The hub has no Windows package before 0.5.0.
PACKAGING_EARLIER_RELEASE_URL = (
    "https://github.com/iffiX/neutrino/releases/download/v{version}/{asset}"
)
PACKAGING_EARLIER_VERSION = "0.4.0"
PACKAGING_EARLIER_PACKAGES = {
    "agent_windows": (
        "neutrino-agent-0.4.0-windows-amd64.msi",
        "db3e80e662c1dcde0d3f88f4a47d7ad96be2d74f1af3ad5549bac81376ebf455",  # scan: allow
    ),
    "client_windows": (
        "neutrino-client-0.4.0-windows-amd64.msi",
        "550215b28ba9980f7b681d48ad388758d258e88256a11c212dd3acd977473374",  # scan: allow
    ),
}

# tun2socks, which the hub's macOS and Windows packages carry for the
# proxy's TUN and the client's Windows package carries for its files adapter
# in both editions: the release, the asset each system and machine takes and
# its hash, the program's name inside each archive, and its licence under
# licenses/. A hub learns the version only from its _version.py stamp.
PACKAGING_TUN2SOCKS_VERSION = "2.7.0"
PACKAGING_TUN2SOCKS_RELEASE_URL = (
    "https://github.com/xjasonlyu/tun2socks/releases/download/v{version}/{asset}"
)
PACKAGING_TUN2SOCKS_ASSETS = {
    ("darwin", "amd64"): (
        "tun2socks-darwin-amd64.zip",
        "6e654da8bab9ca1645862f0e251a69980e0966680713011feea7b1e5901b2a95",  # scan: allow
    ),
    ("darwin", "arm64"): (
        "tun2socks-darwin-arm64.zip",
        "7c5ebfe2ffb60ecf6e958cc5bbf3e06e74b8b33575ffbb4ba4f6f785a647f1ad",  # scan: allow
    ),
    ("windows", "amd64"): (
        "tun2socks-windows-amd64.zip",
        "c5d46e9452f6c9cc7c15ab9158d6d6a0169ceecd6bca019ce476b49337d2be43",  # scan: allow
    ),
}
PACKAGING_TUN2SOCKS_ASSET_MEMBER = "tun2socks-{os_name}-{machine}"
PACKAGING_TUN2SOCKS_LICENSE = "tun2socks.txt"

# cc-switch-headless, which every client package carries for the person's AI
# tools in both editions, and which the hub offers its agents when their AI
# tools are used (skills/core-code-author/design/third_party/cc_switch_headless.md).
# Every release builds it from this tree. The desktop cc-switch it is built
# from: its version, the commit its tag names, and the tag's archive with its
# hash. The end of each target's archive name, keyed by system and machine as
# the interpreter releases name them, and the directory the release's builds
# write the archives into. The program's name inside each archive, and its
# licence under licenses/.
PACKAGING_CC_SWITCH_UPSTREAM_VERSION = "4.0.66"
PACKAGING_CC_SWITCH_UPSTREAM_COMMIT = (
    "72f771a66f8aedafb08afe6332881ed6c99e96f9"  # scan: allow
)
PACKAGING_CC_SWITCH_SOURCE_URL = (
    "https://github.com/farion1231/cc-switch/archive/refs/tags/v{version}.tar.gz"
)
PACKAGING_CC_SWITCH_SOURCE_SHA256 = (
    "c0832fb7f70dd274fbf1c76afb9db28adeaa5759e8c747a0f0a75c88292dc134"  # scan: allow
)
PACKAGING_CC_SWITCH_ASSETS = {
    ("linux", "x86_64"): "linux-amd64.tar.gz",
    ("linux", "aarch64"): "linux-arm64.tar.gz",
    ("windows", "x86_64"): "windows-amd64.zip",
    ("windows", "aarch64"): "windows-arm64.zip",
    ("darwin", "aarch64"): "darwin-universal.tar.gz",
    ("darwin", "x86_64"): "darwin-universal.tar.gz",
}
PACKAGING_CC_SWITCH_DIR = "dist/cc_switch_headless"
PACKAGING_CC_SWITCH_BINARY_NAME = "cc-switch-headless"
PACKAGING_CC_SWITCH_WINDOWS_BINARY_NAME = "cc-switch-headless.exe"
PACKAGING_CC_SWITCH_LICENSE = "cc_switch.txt"

# The lines of each one-command install script a build stamps: the edition,
# `cn` in the mainland source tree, the edition's release sites and the
# client's, none in the committed files.
PACKAGING_INSTALL_EDITION_LINES = {
    "packaging/install/install.sh": 'EDITION="{edition}"',
    "packaging/install/install.ps1": "$script:NeutrinoEdition = '{edition}'",
}
PACKAGING_INSTALL_SITES_LINES = {
    "packaging/install/install.sh": 'RELEASE_SITES="{sites}"',
    "packaging/install/install.ps1": "$script:NeutrinoReleaseSites = @({sites})",
}
PACKAGING_INSTALL_CLIENT_SITES_LINES = {
    "packaging/install/install.sh": 'CLIENT_RELEASE_SITES="{sites}"',
    "packaging/install/install.ps1": "$script:NeutrinoClientReleaseSites = @({sites})",
}

# The variable a build in a container reads its edition from.
PACKAGING_EDITION_ENV = "NEUTRINO_EDITION"

# The cn release site's repository on CNB, its API, and the address the
# mainland source tree is pushed to.
PACKAGING_CNB_REPOSITORY = "iffi-X/neutrino"
PACKAGING_CNB_API = "https://api.cnb.cool"
PACKAGING_CNB_GIT_URL = "https://cnb.cool/iffi-X/neutrino.git"

# The waits, in seconds, before each new try of a build's download that met a
# 5xx, a 429, a timeout or a dropped connection: about ten minutes in all.
PACKAGING_DOWNLOAD_RETRY_WAITS_S = (5, 10, 20, 40, 60, 60, 60, 60, 60, 60, 60, 60, 60)
