# Releases

A release is one tag, one version, and one set of packages built from it. The
hub, the agent, the desktop client and the two phone apps are versioned
together and released together.

Wording rules for the entries themselves are in
[../coding_style/comment.md](../coding_style/comment.md); who may
commit and when is in [commit.md](commit.md).

## One tag, every package, compatibility by protocol number

One tag builds the hub, the agent, the desktop client and the two phone apps
at one version. Whether an agent or a client works with a hub is decided by `PROTOCOL`, the number each
package speaks; the hub accepts every number from `PROTOCOL_MIN` to its own
([../design/protocol.md](../design/protocol.md), "Versioning"). A peer outside
that range is rejected at the door with `protocol_too_old` or
`protocol_too_new` and keeps its binding. A peer of 0.5 speaks TLS, which a
hub of 0.6 refuses. Its machine is installed again with 0.6 and joins again
([../design/transport.md](../design/transport.md), "A peer of 0.5").

An agent whose hub names a newer `software` upgrades itself from the package
the hub keeps, and the agent on the hub's own machine follows every install
of the hub's package ([../misc/operations.md](../misc/operations.md), "The
hub's own agent follows its hub"); a client, on a computer or a phone, is
upgraded when its person installs the new package.

Every package reads its version from package metadata. It is never written
into the source twice.

## Two editions of the hub from one source

An edition is the set of features a package is built with. One tag builds
the hub and the agent in two editions from the one source on GitHub, at the
same version and the same `PROTOCOL`, and each edition is released on its
own site, `intl` on GitHub and `cn` on CNB ("Release sites"):

| Edition | Features |
| --- | --- |
| `intl` | every feature |
| `cn` | every feature except the proxy and the side gateway mode |

`cn` differs from `intl` in the proxy and the side gateway mode alone, and is
the same in everything else, downloads included. The mainland edition leaves
the proxy out:

| Package | What `cn` leaves out |
| --- | --- |
| hub | the proxy: xray, the proxy TUN and its `tun2socks`, the geodata, the **Proxy** page, the proxy scopes of the network modes, and the `side_gateway` mode |
| agent | nothing |

`cn` keeps NetBird in the hub, and keeps EasyTier, the SSH relay, SakuraFrp
and OpenFrp with the frpc they run, VS Code, VSCodium, code-server, CloudCLI, Codeg,
Gitea, Samba, Podman and the AI gateway. Each edition of the hub has its own
upgrade line, and the agent follows its hub in either.

The clients have one edition. The desktop client, the Android app and the
iOS app are built once per tag from the full tree, with no edition stamped,
and both release sites publish the same files under the same names
("Release sites"). A client works with a hub of either edition, since
`PROTOCOL` carries no edition, and links its source on GitHub alone
([../design/client.md](../design/client.md), "The Settings page").

The build writes the edition into the hub and the agent as `EDITION`,
`intl` or `cn`, beside the version in `neutrino_hub/_version.py` and
`neutrino_agent/_version.py`. The agent's `_version.py` also holds
`AGENT_BUILT_AT`, the UTC time the build staged the tree, which tells two
builds of one version apart ([../design/agent.md](../design/agent.md), "A
retry is the same press again"). A checkout has no stamp and reads the file
`EDITION` at the repository's root, one line holding `intl` in the GitHub
repository. The stamp, or that file, names which edition's package an
update or an install script takes. A build stamps its edition's release
sites ("Release sites"), and no other download address follows the edition
([../design/agent/module_install.md](../design/agent/module_install.md),
"Sources"). Which features a package has follows from the files
its tree holds ([../design/general/architecture.md](../design/general/architecture.md), "A
left-out feature is reached through one table").

Every script under `packaging/build/` takes `--edition intl` or
`--edition cn`, `intl` when absent; a build that runs in a container passes
it in as `NEUTRINO_EDITION`. Two kinds take none. The five client scripts,
`build_client_desktop.py`, `build_client_windows.py`,
`build_client_macos.py`, `build_client_android.py` and
`build_client_ios.py`, build the one edition of each client. The phone core
scripts, `build_core_*.py`, build a core that is the same for every client,
and its cache is named by the digest of the script's own bytes, so an
option added to them would rebuild every core. A hub or an agent of an
edition upgrades only to a package of the same edition, which the hub's
update and the install scripts tell apart by the file's name.

## The mainland source tree

`PACKAGING_CN_LEFT_OUT_PATHS` in `packaging/shared/constants.py` lists every
repository path that exists for a left-out feature alone: its packages, their
mirrored tests, its frontend files, its examples and unit templates, and the
scripts that build its programs. It is the one list of what `cn` leaves out;
no other file repeats it.

`packaging/build/build_sources.py --edition cn` writes
`neutrino-<version>-cn-source.tar.xz`. It holds the tree at the tagged
commit without the listed paths, with the root `EDITION` file holding
`cn` and `EDITION` stamped `cn` in `install.sh` and `install.ps1`, so a clone
of the CNB repository, a development run from it and its install scripts
all read `cn`, and `upstream_sources/` holding the upstream
source of what the `cn` packages hold. Its `README.md` is the
repository's `readme/README.zh-CN-CNB.md`, the page CNB shows, and it
holds no `readme/` folder, so a tree holding `readme/README.zh-CN-CNB.md` is
a full tree. Every `cn` package, a hub or an agent, is built from
this tree, unpacked, and never from the full checkout.

A `cn` build exits with one sentence naming the path when any listed path
exists in its tree, and an `intl` build exits the same way when one is
missing. A `cn` package therefore holds no left-out file, and the mainland
tree builds no `intl` package.

## Tags

```
v<major>.<minor>.<patch>
```

`v0.4.0`, `v1.2.3`. No prefixes per component and no separate agent tags: one
tag builds everything.

- **major**: the config format changed in a way a fresh install does not
  notice and an upgrade does. Say so at the top of the notes.
- **minor**: a feature.
- **patch**: fixes only, on the latest release. No earlier release gets a
  patch.

The version is set before the tag, in one commit `Packaging: every package
is <version>.` that changes its four lines: `version` in
`hub/pyproject.toml`, `agent/pyproject.toml` and
`client/desktop/pyproject.toml`, and `neutrinoVersion` in
`client/android/gradle.properties`; the iOS build reads the hub's. The tag
goes on that commit or a later one. The release workflow's first job,
`version`, stops every other job when the four lines differ, and on a tag
when the tag is not `v` and that version, or when `ci.yml` has no passing run
on the tagged commit; it waits up to two hours for a run still going. The
tagged commit is the head of a push to `main`, because `ci.yml` runs for the
head of each push.

The protocol number binds the tag one way. A change to `PROTOCOL` requires a
new minor before 1.0 and a new major after it; a new minor or major can keep
the number; a patch never changes `PROTOCOL`
([../design/protocol.md](../design/protocol.md), "Versioning").

Pre-releases append `-rc1`, `-rc2`. They are marked pre-release on GitHub so
the hub's own update check ignores them.

## Changelog entries

One line per change, prefixed by what kind it is, in this order:

```
security: ...
feature: ...
change: ...
fix: ...
docs: ...
```

`security` is a fix of a weakness, and names its advisory number when it has
one: `security: the Linux client mounts shares through the client daemon
(NSEC-2026-001)`. `feature` is something a person could not do before; `change` is something
that already existed and now behaves differently, so a person who knew it
must learn it again; `fix` makes something behave as it was meant to.
Nothing else gets a section. Refactors, test changes and dependency bumps do
not appear: a reader of release notes is asking what changed for them, and
those did not.

Each line is a sentence in the same register as a commit message: what it does
now, not what was wrong before.

```text
# GOOD
feature: devices report GPU utilisation and per-process memory
feature: cc-switch is installed and pointed at the hub from the panel
change: each machine has one default account, asked at setup and never changed
fix: restoring a backup no longer accepts paths outside config/
fix: a device's SSH host key is checked on every connection, not just the first
docs: the documentation style now covers reference, usage and development guides

# BAD — vague, or written from the developer's side
fix: various bug fixes and improvements
fix: fixed the bug in the settings router where the tarfile member check was
     insufficient because it only used startswith
feature: refactored the machine page
```

A release with nothing under a heading omits the heading.

## What goes in a release

One section per package, so nobody downloads the wrong thing. Name the
platform in words, not only in the filename.

| Platform | Hub | Agent | Client |
| --- | --- | --- | --- |
| Debian, Ubuntu, Raspberry Pi OS, amd64 and arm64 | `.deb` | `.deb` | `.deb` |
| Fedora, RHEL, AlmaLinux, Rocky | `.rpm` | `.rpm` | `.rpm` |
| Arch, EndeavourOS, Manjaro, x86-64 | `.pkg.tar.zst` | `.pkg.tar.zst` | `.pkg.tar.zst` |
| Windows 10 and 11, x64 | `.msi`, `server` mode | `.msi` | `.msi` |
| macOS on Apple silicon | `.pkg`, `server` mode | `.pkg` | `.pkg` |
| macOS on Intel | `.pkg`, `server` mode | `.pkg` | `.pkg` |
| Android 8 or newer | none | none | `.apk` |
| iOS 16 or newer | none | none | `.ipa`, unsigned |

Every hub and agent platform is built in both editions, and every client
platform once.

`install.sh` and `install.ps1`, and `install-cn.sh` and `install-cn.ps1` for
`cn`, are published beside the packages and install any of the three by one
command ("Install scripts"). A `cn` file's name holds `-cn`: before the
extension of a package or a script, such as
`neutrino-hub_<version>_amd64-cn.deb` and `install-cn.sh`, and as
`neutrino-<version>-cn-source.tar.xz` for the source tree. A client's file
names no edition. GitHub's release of a tag holds the `intl` files, CNB's
release the `cn` files, and both hold the client's files ("Release sites").

### Hub

The hub runs on Debian, Fedora and Arch family Linux. Each package carries its
own Python environment and touches nothing the system installed; everything
else it needs is named in the package's dependencies, so installing the file
installs the appliance's prerequisites with it. Every hub package carries
`neutrino_transport`, the Go program that holds the agent port, built for its
system and architecture. On macOS and Windows the hub
runs in `server` mode, and its package carries the hub compiled by Nuitka
with every program it drives, `tun2socks` among them in `intl` for the
proxy scopes that divert the machine's own packets there. Every hub package
of both editions carries upstream frpc (fatedier/frp, Apache-2.0) at
`FRP_VERSION`, taken from its release for the system and the architecture
by `packaging/shared/hub_assets.py` and checked against the sha256
`modules/frp/constants.py` pins, as it takes NetBird and EasyTier; its
licence is `licenses/frp.txt`, and the **About** card credits it. It
carries upstream cloudflared (cloudflare/cloudflared, Apache-2.0) at
`CLOUDFLARED_VERSION` the same way, pinned in `modules/cloudflare/constants.py`,
its Linux and Windows assets the program itself; its licence is
`licenses/cloudflared.txt`, its source archive is in the release's source
archive, and the **About** card credits it. Its Linux and macOS builds
arrive with their debug symbols, and the staging strips them after the
digest check: `strip` inside the Linux family's container of the package's
own machine, `strip -x` on the Mac before the tree is signed again. The
Windows executable keeps them, since stripping breaks Cloudflare's
Authenticode signature on it.

There is no 32-bit ARM package. The boards that would need one have no
prebuilt wheels for the hub's dependencies, so the environment would have to
be compiled from source under emulation. Arch Linux is x86-64 only; Arch Linux
ARM is another project.

| File | For |
| --- | --- |
| `neutrino-hub_<version>_amd64.deb` | Debian, Ubuntu, Raspberry Pi OS on x86-64 |
| `neutrino-hub_<version>_arm64.deb` | Raspberry Pi 4/5, and other 64-bit ARM boards |
| `neutrino-hub-<version>-1.x86_64.rpm` | Fedora, RHEL, AlmaLinux, Rocky |
| `neutrino-hub-<version>-1.aarch64.rpm` | The same on ARM64 |
| `neutrino-hub-<version>-1-x86_64.pkg.tar.zst` | Arch, EndeavourOS, Manjaro |
| `neutrino-hub-<version>-windows-amd64.msi` | Windows 10 1809 or newer, x86-64 |
| `neutrino-hub-<version>-macos-arm64.pkg` | macOS 13 or newer on Apple silicon |
| `neutrino-hub-<version>-macos-amd64.pkg` | macOS 13 or newer on Intel |

```bash
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
```

```bash
sudo apt install ./neutrino-hub_<version>_amd64.deb      # Debian family
sudo dnf install ./neutrino-hub-<version>-1.x86_64.rpm   # Fedora family
sudo pacman -U neutrino-hub-<version>-1-x86_64.pkg.tar.zst
sudo nhub setup
```

The RHEL family, RHEL 9 and its rebuilds, needs EPEL for each of the three
`.rpm` packages: the hub's `fail2ban` and `arp-scan`, and the `xdotool` the
agent's and the client's `.rpm` name, are there rather than in the base
repositories. Neutrino enables it: `install.sh` before it installs any of
the three packages there, and the hub's install of an agent over SSH
before it installs the `.rpm`, each with the administrator rights it
already holds for the install. Each follows EPEL's own instructions, CRB or
CodeReady Builder first, picked by `ID` in `/etc/os-release`:

| `ID` | The steps |
| --- | --- |
| `rocky`, `almalinux`, `centos` | `dnf config-manager --set-enabled crb`, then `dnf install -y epel-release` |
| `rhel` | `subscription-manager repos --enable codeready-builder-for-rhel-<major>-<machine>-rpms`, then `dnf install -y https://dl.fedoraproject.org/pub/epel/epel-release-latest-<major>.noarch.rpm` |

`<major>` is the part of `VERSION_ID` before its first dot and `<machine>`
is `uname -m`. A step that fails stops the install with its output, and
Fedora and every other system take no step. A package installed by hand on
Rocky or AlmaLinux needs the same two lines first:

```bash
sudo dnf config-manager --set-enabled crb
sudo dnf install -y epel-release
```

Enabling it in the same transaction does not work: the new repository's
metadata is not read until the transaction that added it has finished, so it
is its own command, and only on the RHEL family. Fedora carries these
packages itself.

### Agent

The agent runs on the machines the hub manages, as root or LocalSystem and
headless: it draws no window and listens on `127.0.0.1` alone. Each Linux package
carries its own interpreter under `/opt/neutrino/agent` and the RustDesk
host, and depends on no distribution package named `python`. The Windows
and macOS installers include the agent compiled with Nuitka and upstream's
RustDesk in the agent's own folder. Every agent package carries the two Go
programs the agent runs, `neutrino_transport` and `neutrino_ssh_server`,
under `bin/` in its program directory. The installers register nothing of
RustDesk's: the agent does when a machine's Remote desktop switch goes on. No agent package
carries cc-switch: the agent fetches it from the hub when the machine's AI
tools need it, at the pin the client's packages carry.

Every agent package starts the agent when it installs and restarts it when
it upgrades: the deb, the rpm and the Arch package enable and start
`neutrino_agent.service`, the `.pkg` bootstraps `com.neutrino.agent` and
the `.msi` starts the `neutrino_agent` service. An agent that has not
joined waits for a link, and its control socket answers `nagent`, so
`nagent join` is the one step after the install on every system.

| File | For |
| --- | --- |
| `neutrino-agent_<version>_amd64.deb` | Debian, Ubuntu, Raspberry Pi OS on x86-64 |
| `neutrino-agent_<version>_arm64.deb` | The same on ARM64 |
| `neutrino-agent-<version>-1.x86_64.rpm` | Fedora, RHEL, AlmaLinux, Rocky |
| `neutrino-agent-<version>-1.aarch64.rpm` | The same on ARM64 |
| `neutrino-agent-<version>-1-x86_64.pkg.tar.zst` | Arch, EndeavourOS, Manjaro |
| `neutrino-agent-<version>-windows-amd64.msi` | Windows 10 1809 or newer, x86-64 |
| `neutrino-agent-<version>-macos-arm64.pkg` | macOS 13 or newer on Apple silicon |
| `neutrino-agent-<version>-macos-amd64.pkg` | macOS 13 or newer on Intel |

32-bit ARM is not published, because no interpreter build is. Windows is
x86-64 only, because RustDesk publishes no Windows ARM64 build. Arch is
x86-64 only ("Hub").

```bash
sudo apt install ./neutrino-agent_<version>_amd64.deb
sudo nagent join '<enrollment link from the Agents page>'
```

Most people never download a Linux agent package: the hub installs the
right one over SSH from the Agents page, from the one its own package
holds or from the release sites, and enables EPEL first on the RHEL family
("Hub"). The two installers are downloaded and
run on the machine, then `nagent join` runs in a terminal opened as
administrator on Windows and under `sudo` on macOS.

### Client

The client runs in a person's own session, never as root, on Linux, Windows
and macOS. It is compiled with Nuitka, so the packages carry no interpreter
of their own; each carries cc-switch-headless, the RustDesk viewer and
`neutrino_transport`. The Windows
package also carries tun2socks for the files adapter. Its pin is
`PACKAGING_TUN2SOCKS_*` in `packaging/shared/constants.py`, and the hub's
macOS and Windows packages of `intl` take the same pin for the proxy's
TUN. The Linux
packages depend on the WebKitGTK stack and the appindicator library for the
window and the tray.
Every package makes the client the opener of `neutrino://` links: the Linux
desktop entry's `x-scheme-handler/neutrino`, the msi's URL protocol, the
macOS app's `CFBundleURLTypes` ([../design/client.md](../design/client.md),
"The Hubs page"). The Android app takes them with its intent filter.

| File | For |
| --- | --- |
| `neutrino-client_<version>_amd64.deb` | Debian, Ubuntu on x86-64 |
| `neutrino-client_<version>_arm64.deb` | The same on ARM64 |
| `neutrino-client-<version>-1.x86_64.rpm` | Fedora, RHEL, AlmaLinux, Rocky |
| `neutrino-client-<version>-1.aarch64.rpm` | The same on ARM64 |
| `neutrino-client-<version>-1-x86_64.pkg.tar.zst` | Arch, EndeavourOS, Manjaro |
| `neutrino-client-<version>-windows-amd64.msi` | Windows 10 1809 or newer, x86-64 |
| `neutrino-client-<version>-macos-arm64.pkg` | macOS 13 or newer on Apple silicon |
| `neutrino-client-<version>-macos-amd64.pkg` | macOS 13 or newer on Intel |

Windows is x86-64 only: RustDesk publishes no Windows ARM64 build of the
viewer the client carries. Every macOS package is published for
both architectures, `arm64` built on GitHub's `macos-15`
runner and `amd64` on `macos-15-intel`; how long the Intel one lasts is in
[../design/general/min_support.md](../design/general/min_support.md).

```bash
sudo apt install ./neutrino-client_<version>_amd64.deb
nclient hub join '<client link from the Clients page>'
```

### Android app

The Android app is the client on a phone. It carries the NetBird, EasyTier
and RustDesk cores compiled from their pinned sources, and is licensed
AGPL-3.0 by `client/android/LICENSE`. A tag build and a `workflow_dispatch` build are
signed with the project's release key, so a phone upgrades from one to the
other in place; a pull request build uses the debug key. The workflow
checks the signing certificate's
fingerprint before it attaches the file. The apk stores its
native libraries compressed (`packaging.jniLibs.useLegacyPackaging = true`
in `client/android/app/build.gradle.kts`), which halves the file; the phone
unpacks them at install.

| File | For |
| --- | --- |
| `neutrino-client-<version>-android.apk` | Android 8 or newer, arm64-v8a |

The person installs the `.apk` on the phone, then scans the QR code on the
**Clients** page or pastes the client link.

### iOS app

The iOS app is the client on an iPhone, with the pages and the limits
[../design/client.md](../design/client.md) gives it in "The iOS app". It
contains SwiftTerm, AMSMB2 and the libsmb2 it builds, and the RustDesk core
compiled from its pinned source for a device (arm64) alone, and no network
core, and is licensed AGPL-3.0 by `client/ios/LICENSE`. AMSMB2 and libsmb2
are LGPL-2.1: the app carries them as one framework of their own, linked
when the app starts. The **About** card credits AMSMB2 and libsmb2 with
their source, and RustDesk with its source and its patch. The release
attaches it unsigned, and each person signs their own copy. The release is
the only place the app is published: the project holds no Apple developer
account, so the app is in neither the App Store nor TestFlight.

| File | For |
| --- | --- |
| `neutrino-client-<version>-ios.ipa` | iOS 16 or newer, arm64, unsigned |

In the release workflow `build_client_ios.py` builds it on GitHub's
`macos-15` runner: `build_core_rustdesk_ios.py` puts the RustDesk core into
`client/ios/cores/rustdesk/`, from the cores cache the job restores or built
on a miss, XcodeGen
generates the project, `xcodebuild` builds the app for `generic/platform=iOS`
with code signing off (`CODE_SIGNING_ALLOWED=NO`), the build fails when the
app does not define `_nd_start`, the app takes its icon from
`images/icons/neutrino_client/wolf_wink_1024.png`, scaled to 992 px and centred
on a 1024 px opaque black square, which iOS rounds, and the `.app` is zipped
under `Payload/`. The build passes the release's version to `xcodebuild`, as
the Android build passes it to Gradle.

The person signs the `.ipa` with their own Apple ID and installs it with
Sideloadly (Windows, macOS), AltStore (Windows, macOS), or Impactor or its
command line `plumesign` (Linux, macOS, Windows), turns on Developer Mode on the iPhone,
then scans the QR code on the **Clients** page or pastes the client link. A
free Apple ID's signature holds 7 days, for at most 3 such apps on the
phone, and the person signs the app again before it ends; a paid Apple ID's
signature holds a year. An upgrade is
the next release's `.ipa`, signed and installed over the app.

### Install scripts

| File | For |
| --- | --- |
| `install.sh`, `install-cn.sh` | macOS and Linux: `curl -fsSL <url> \| sh -s -- hub\|agent\|client`, or `-- --uninstall` |
| `install.ps1`, `install-cn.ps1` | Windows: `irm <url> \| iex` in any PowerShell, or `& ([scriptblock]::Create((irm <url>))) -Uninstall` |

`packaging/install/install.sh` and `packaging/install/install.ps1` hold
their edition as `EDITION` near their top, `intl` in the committed files,
the release sites the build stamps for that edition, and the client's
sites, every site of both editions, which the build stamps alike in the
scripts of both; the build writes the two `cn` scripts with `cn` and CNB.
A hub or an agent comes from the script's own edition's sites, and a client
from every site, under its one name. A person fetches a script
from GitHub's address of the latest release, or the mainland one from the
CNB repository, under `packaging/install/` of the mainland tree ("The
mainland site on CNB"):

```bash
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- agent
```

```powershell
irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
```

| Input | Effect |
| --- | --- |
| `hub`, `agent` or `client` | the package to install; `hub` when none is given |
| `NEUTRINO_VERSION` | the release to install, such as `v0.5.0`; the latest when unset |
| `NEUTRINO_ASSET_DIR` | a directory holding `SHA256SUMS` and the packages; nothing is downloaded, which is how `packaging/ci/check.py` runs the scripts |
| `--uninstall`, `-Uninstall` in `install.ps1` | remove the Neutrino packages the machine holds instead: the component named, or every one found |
| `--yes`, `-Yes` | with `--uninstall`, remove without asking |

A script reads the system and the architecture (`uname -s` and `uname -m`,
`x86_64` naming `amd64`; on Linux `/etc/os-release` picks the deb, the rpm or
the Arch package). It prints its work as numbered steps, `[n/N] <step>`,
each step that finds something with its result after a row of dots, the
test with one line per site, and the download with a bar that is drawn
again in place on a terminal and printed once for each tenth otherwise:

```
[1/7] Reading GitHub's addresses ............ raw.hellogithub.com (0.4 s)
[2/7] Finding the latest release ............ v0.7.8 (api.github.com, 0.7 s)
[3/7] Reading SHA256SUMS .................... CNB
[4/7] Testing the download sites (3 s)
      GitHub   63 KB/s  (link from api.github.com, 5 of 13 addresses answered)
      CNB      7.4 MB/s
      Using CNB (fastest connection 3.9 MB/s)
[5/7] Downloading neutrino-client_0.7.8_amd64.deb (87.5 MB) from CNB
      [###########.............]  46%  40.4/87.5 MB  5.1 MB/s  9 s left
[6/7] Checking the file's SHA256 ............ ok
[7/7] Installing neutrino-client_0.7.8_amd64.deb
```

It reads the latest tag from `latest.json` on the release sites, and for the
site on `github.com` from GitHub's API listing of the latest release too,
all at once, unless `NEUTRINO_VERSION` names one; the fastest answer naming
a tag is taken, as a version list's is. It fetches `SHA256SUMS` from the site
whose answer named the tag, then from the others in order. It then tests
every site with the package for 3 seconds in all and downloads it from the
fastest into a temporary directory, checking it against `SHA256SUMS`. The
test reads a site's file over two ranged connections at once, and a site's
speed is the bytes of its connections over their time, the wait for the
first byte counted. A site that sent nothing in the 3 seconds comes after
those that did, and a site that failed is left out. When the site's fastest
test connection measured 2 MB/s or more, the package comes over one
connection, and the line that names the site chosen gives that speed; below,
over 16 connections at once, each taking ranges of the file, a range being the file's size over 128, within
256 KiB and 1 MiB. Every 8 seconds a connection that received less than half
of the average connection's speed is closed, and curl ends one under 1 KB/s
for 8 seconds; the range goes on from the byte it stopped at, on the next
address. A site that fails, answers a range with the whole file, or sends
bytes that do not match the digest hands the download to the next site: one
connection goes on where the last one stopped, and ranges already whole are
kept. A mismatch, a system and architecture no package is published for, or
no site serving the file stops the script with one sentence, which names
each site and why it failed.

For the site on `github.com` the script first reads the hosts file
`https://raw.hellogithub.com/hosts` for at most 1.5 seconds and takes from it
an IPv4 address for `github.com`, for `api.github.com`, and for
`objects.githubusercontent.com`, which serves
`release-assets.githubusercontent.com` too. curl reaches a name at such an
address with `--resolve`, so the server's certificate is still checked
against the name, and a wrong address fails and serves no other file. When
the file is not reached, DNS alone is used. A file on GitHub takes two
steps. First its signed address: asked of the release page,
`github.com/<owner>/<repository>/releases/download/<tag>/<file>`, and, once
the API's listing names the file's id, of
`api.github.com/repos/<owner>/<repository>/releases/assets/<id>` with
`Accept: application/octet-stream`, each through DNS and through the hosts
file's address, all at once, the first `Location` taken. Then the file
servers: the test reads the file over one ranged connection to each address
at once, DNS's, the hosts file's, and the twelve addresses the script keeps,
dated, that served a release file when they were written. The download
spreads its ranges over the addresses that answered, DNS left out when two
named addresses did, since DNS's answer may change. A range answered 401 or
403 asks for a new signed address, which holds about an hour. When GitHub's
turn comes with no signed address, it is asked again for up to 60 seconds.
`install.ps1` does all of this with Windows' own `curl.exe`, which every
Windows from 10 1803 carries, with `--ssl-no-revoke` as .NET's own client
checks no revocation: .NET's HTTP client in Windows PowerShell 5.1 cannot
reach a name at a chosen address.

The reasons, measured on a line in China where GitHub is slow: DNS at
times answered `127.0.0.1` for `release-assets.githubusercontent.com`, and
`github.com` at times answered on no address while `api.github.com` did.
One connection to a file server held 10 to 90 KB/s and 16 connections about
435 KB/s, and a quarter to half of new connections failed. A range that went on where it stopped took a
45 MB package in half the time of one fetched again from its start, and
closing connections under half of the average gave the most of the rules
tried. From the United States every way works, the test measures far above
2 MB/s, and the download is one connection. The test's speed of GitHub is
the sum over every file-server address, while one connection gets about
what one address gives, so the fastest address alone sets the choice.

`--uninstall` lists the Neutrino packages the machine holds, each with what
its removal takes away and keeps, asks `Remove them? [y/N]` on the terminal,
and removes them in the order client, agent, hub, the one administrator
prompt before the first; a component named limits it to that one, and
`--yes` asks nothing. With no terminal and no `--yes` it removes nothing and
says so. On Linux it runs `apt-get remove`, `dnf remove` or `pacman -R`,
each keeping the package's configuration and state. On macOS, which has no
uninstaller, the hub's removal is `nhub reset network --yes`, which hands
the network back and stops the hub's job, then the uninstall page's
commands for its app, its job and its command; the agent's is
`nagent service uninstall --yes`, which removes the agent's program and
job; the client's is the page's commands. After each, `pkgutil --forget`
drops the package's receipt, so a later install is a new one and no
upgrade. Each keeps its configuration and
state, as a Linux removal does. On Windows
it runs `msiexec /x <product code> /qn /norestart`, the client's with
`ISCONFIGKEPT=1`, which keeps each account's client configuration, the
product codes read from Windows' list of installed programs;
`install.ps1 -Uninstall` lists and asks in the person's own window, then
asks Windows for administrator rights once.

Run as a person, `install.sh` asks sudo for the password once before it
downloads anything, and asks nothing when `sudo -n true` already succeeds.
It then installs with `sudo installer -pkg`, `sudo apt install ./`,
`sudo dnf install`, `sudo pacman -U` or `msiexec /i <file> /qn /norestart`;
on the RHEL family it enables EPEL under the same sudo before `dnf install`
("Hub"). Before each run of the package manager, a script waits up to 300
seconds while another program holds the package manager's lock, as the
agent's own installs wait
([../design/agent.md](../design/agent.md), "The system's own lock"): apt's
locks, dpkg's and the package lists' that `apt-get update` writes, as
`/proc/locks` lists them, dnf 4's lock files, a process named `pacman`,
`packagekitd` or `pamac-daemon` while pacman's lock file stands, the Windows
Installer's `Global\_MSIExecute` mutex. A pacman lock file no such process
holds is what a cut run left, and the script removes it. It prints one line
per holder, `Waiting up to
300 seconds for <name> (process <pid>) to finish with the package
manager`, `<name>` the whole name from the process's command line, and
`another Windows Installer install` on Windows, where the mutex names no
process. apt also gets `-o DPkg::Lock::Timeout=300`, dnf 5 runs again each
second while its output names `rpm transaction lock`, and msiexec runs
once more when it answers 1618. A lock still held after 300 seconds stops
the script with one sentence, `<name> (process <pid>) still holds the
package manager after 300 seconds; nothing was installed. Run this script
again once it has finished.` A fresh machine's first boot is the common
case: cloud-init's apt holds these locks for minutes, and an install over
package lists `apt-get update` has half written finds none of the
package's dependencies.

On Linux, while `cloud-init status` reads `running`, `install.sh` first
runs `cloud-init status --wait` for up to 300 seconds and prints one line,
`Waiting up to 300 seconds for cloud-init to finish setting up this
machine`. cloud-init runs the package manager several times with gaps
between the runs, and an install in a gap takes dpkg's lock and fails
cloud-init's own install. Past the 300 seconds the script stops with
`cloud-init is still setting up this machine after 300 seconds; nothing was
installed. Run this script again once it has finished.` A script that
cloud-init runs from user-data has a process named `cloud-init` among its
parents, and it waits for no cloud-init, since cloud-init waits for it.

`install.sh` runs `apt-get install` under `LC_ALL=C`. When its output names
`unmet dependencies`, `not installable`, `has no installation candidate`,
`Unable to locate package` or `Unable to fetch some archives`, the script
prints `Updating the package lists to find the package's dependencies`, runs
`apt-get update` once, then the install again. On Arch it runs `pacman -U`
the same way, and an output naming `could not satisfy dependencies`, `unable
to satisfy dependency`, `failed retrieving file` or `failed to retrieve some
files` takes one `pacman -Sy` and the install again. Before their first update,
Ubuntu's cloud image lists no universe package, and Debian's lists no
package at all. cloud-init updates them only when its user-data names a
package, so this retry covers a machine it has already finished on.

For the hub it ends by printing the wizard's address with its token, and
runs `nhub setup` in its place when its standard input is a terminal. Over a
hub already set up, one whose panel settings hold a password hash, it runs
neither and prints one line naming the panel's address. It runs `nhub` where
its package put it, `/usr/bin/nhub`, `/usr/local/bin/nhub` or
`C:\Program Files\Neutrino\hub\nhub.exe`, since a root shell's PATH can
name none of them. Run without administrator rights, `install.ps1` asks
Windows for them once and goes on in the PowerShell window Windows opens as
administrator, which stays open for the next command; a refusal stops it
with one sentence, and nothing is installed.

### Source archive

`neutrino-<version>-source.tar.xz` is this tree at the tagged commit, with
`upstream_sources/` beside it holding the upstream archives of everything the
packages carry, at the exact tags the binaries were built from: RustDesk,
EasyTier, NetBird, Xray-core, CLIProxyAPI, frp and cc-switch. It exists because
some of those are copyleft and a binary release owes its source; it is not
what anybody installs from. GitHub's own `Source code (zip)` and `(tar.gz)`
carry the tree alone.

`neutrino-<version>-cn-source.tar.xz` is the same for `cn`: the mainland tree
of "The mainland source tree", with the upstream source of what the `cn`
packages hold. It is attached to CNB's release, as the full tree's is to
GitHub's, and every `cn` hub and agent package is built from it.

## Every asset carries a checksum

Each release site's `SHA256SUMS` is attached beside the packages and covers
every file that site's release holds: its edition's hub and agent
packages, the client's packages, its two install scripts, its source
archive, the cc-switch-headless archives and `latest.json`.
The hub checks an agent package before it installs it on a device, so a cut
or changed download fails with its code and installs nothing.

## Release sites

A release site is an address that holds every file of one edition's
releases and the client's files, under the names the release gives them.
GitHub is the `intl` site and CNB the `cn` site, the mainland one.
`PACKAGING_RELEASE_SITES` in `packaging/shared/constants.py` lists the sites
of each edition, each site as two addresses, and
`PACKAGING_CLIENT_RELEASE_SITES` beside it every site of both, GitHub
first:

| Edition | Site | A tag's files | `latest.json` |
| --- | --- | --- | --- |
| `intl` | GitHub | `https://github.com/iffiX/neutrino/releases/download/{tag}/` | `https://github.com/iffiX/neutrino/releases/latest/download/latest.json` |
| `cn` | CNB | `https://cnb.cool/iffi-X/neutrino/-/releases/download/{tag}/` | `https://cnb.cool/iffi-X/neutrino/-/git/raw/main/latest.json` |

| Rule | Reason |
| --- | --- |
| GitHub's release of a tag holds the `intl` files, and CNB's the `cn` files, those whose name holds `-cn` ("What goes in a release"). Neither holds a hub, an agent, a script or a source archive of the other edition. | Each site carries the edition its readers install. |
| Both sites' releases of a tag hold the client's files, the same bytes under the same names, which name no edition. | A client is the same for a hub of either edition, and a person anywhere gets it from the faster site. |
| Each edition has one list of its sites, and a site joins it by one line. | A mirror holding the same files is one more source of each of them. |
| A build stamps its own edition's list alone into the hub's `_version.py` as `HUB_RELEASE_SITES`, and into its edition's install scripts: an `intl` build names GitHub, a `cn` build names CNB. A checkout has no stamp and names no site. | The hub and the scripts learn the sites from the build alone ([../design/agent/module_install.md](../design/agent/module_install.md), "Sources"), and every file a hub or an agent fetches is one its own edition's site holds. |
| A client's sites are every site, `PACKAGING_CLIENT_RELEASE_SITES`. Every build of the install scripts stamps them into the scripts of both editions for a client install. A tag's build of a client, the one run with `--release-sites` as the hub's is, stamps them into the desktop client's `_version.py` as `CLIENT_RELEASE_SITES` and into the Android app as `BuildConfig.RELEASE_SITES`; a checkout and any other build name no site, and the iOS app takes none. | A client's update and its install read `latest.json`, `SHA256SUMS` and the package from every site, ranked as every download ranks its sources ([../design/agent/module_install.md](../design/agent/module_install.md), "Choosing a source"); the iOS app has no update ([../design/client.md](../design/client.md), "The Settings page"). |
| Each site's release holds its own `SHA256SUMS`, over every file it holds and no other. | An install script and the hub read the `SHA256SUMS` of the site they fetch from, and the digest makes each site of an edition equal, so the fastest one serves. |
| `latest.json` at a site's fixed address names the latest release as `{tag, version}`, and each site's release holds its own. On CNB it is a file of the repository. | CNB answers no API read without a login, and a file of its repository reads with no login. |
| Every release on both sites holds the five cc-switch-headless archives its own run built, each with its licence inside ([../design/third_party/cc_switch_headless.md](../design/third_party/cc_switch_headless.md), "How it ships"). | The hub's cache of either edition fetches cc-switch-headless from its own edition's release sites. |
| A site that has lost a file is one failed source among the others. | The fetch goes on to the next site, and the failure names each site only when every one fails. |


## Building the packages

Every target is one script under `packaging/build/`, and each runs the same
way on a machine that can build it as in the tag workflow. The docstring at
the top of each names the hosts it runs on, and the script stops with one
sentence when a tool it needs is missing.

Every download a build makes, through `packaging/shared/download.py` or
Gradle, its wrapper and its dependencies, is tried again after a 5xx, a 429, a timeout or a dropped
connection for about ten minutes in all, because GitHub's release downloads
answer 504 at times; a 404 or a digest mismatch fails at once.

| Script | Builds | Runs on |
| --- | --- | --- |
| `build_hub.py` | the hub's `.deb`, `.rpm` and Arch package | Linux with podman or docker, after `npm run build` in `hub/frontend` |
| `build_agent.py` | the agent's `.deb`, `.rpm` and Arch package | Linux with podman or docker |
| `build_client_desktop.py` | the client's `.deb`, `.rpm` and Arch package | Linux of the target architecture, with podman or docker |
| `build_agent_windows.py`, `build_client_windows.py` | the two `.msi` | Windows with Python 3.13 and WiX 6 |
| `build_agent_macos.py`, `build_client_macos.py` | the two `.pkg` | macOS with Python 3.13, of the architecture it builds |
| `build_hub_windows.py` | the hub's `.msi`, compiled by Nuitka, with the programs it drives and the agent's `.msi` in its cache | Windows with Python 3.13 and WiX 6 |
| `build_hub_macos.py` | the hub's `.pkg`, the same way | macOS with Python 3.13, of the architecture it builds |
| `build_client_android.py` | the `.apk`, with its cores | Linux or macOS with JDK 17 and the Android SDK |
| `build_client_ios.py` | the unsigned `.ipa` | macOS with Xcode and XcodeGen |
| `build_core_netbird.py`, `build_core_tailscale.py`, `build_core_easytier.py`, `build_core_rustdesk.py` | one core the Android app carries: the NetBird, Tailscale and EasyTier programs from `third_party/<engine>/android/` ([../design/third_party/rule.md](../design/third_party/rule.md)), and the RustDesk library | Linux |
| `build_core_rustdesk_ios.py` | the RustDesk core of the iOS app, a static library for a device | macOS with Xcode |
| `build_sources.py`, `build_checksums.py` | the source archive, or with `--edition cn` the mainland source tree; `latest.json` and `SHA256SUMS` over the files of one edition's site, taken by name from the files of both, and a file of the other edition refused | anywhere |
| `build_cc_switch_headless.py` | cc-switch-headless for one target, `--target linux-amd64` and the like, from the pinned upstream archive and `third_party/cc_switch_headless/`, into `dist/cc_switch_headless/` as the archive the release holds, which the client's and the hub's builds read there; `--test` runs its unit tests ([../design/third_party/cc_switch_headless.md](../design/third_party/cc_switch_headless.md)) | Linux with podman or docker for `linux-amd64`, `linux-arm64` and `--test`, on a machine of the target's architecture; macOS with Xcode for `darwin-universal`; Windows with MSVC for `windows-amd64` and `windows-arm64` |
| `build_transport.py` | `neutrino_transport` for one system and architecture, `--target linux-amd64` and the like, cross-compiled from `transport/` with `CGO_ENABLED=0` and the version stamped by `-ldflags "-X"`, into `dist/go/<target>/` | anywhere with the pinned Go |
| `build_ssh_server.py` | `neutrino_ssh_server` from `agent/sshserver/`, the same way | anywhere with the pinned Go |
| `build_gateway.py` | `cli-proxy-api`, the hub's AI gateway, for one target, from `third_party/cliproxyapi/gateway/` and the CLIProxyAPI release its `go.mod` names, with cgo and the release's version stamped, into `dist/go/<target>/` ([../design/third_party/cliproxyapi.md](../design/third_party/cliproxyapi.md)) | Linux with the pinned Go for the Linux and Windows targets; macOS for the macOS ones |
| `build_tailscale.py` | `tailscaled`, with its CLI inside, for one target, from Tailscale's source archive pinned by version and SHA-256 in `neutrino_hub/modules/tailscale/constants.py`, with `CGO_ENABLED=0` and the release's version stamped as Tailscale's own builds stamp it, into `dist/go/<target>/` beside the transport, where the hub's and the client's packages of that target take it from | anywhere with the pinned Go |
| `build_core_transport.py` | the transport's library for the phones: `Mobile.xcframework` for iOS, its device and Simulator slices, by gomobile `bind -target ios,iossimulator -iosversion 16.0`, cached as every core is and put into the app by `build_client_ios.py` beside the RustDesk core; with `--platform android`, `transport.aar` by gomobile `bind -target android/arm64,android/amd64 -androidapi 26`, put into the app by `build_client_android.py`; an app loads one gomobile library, and the transport is the only one each app carries | Linux or macOS with the pinned Go and gomobile, and Xcode for iOS |

```bash
python3 packaging/build/build_agent.py --architecture amd64 --output-dir dist/
python3 packaging/build/build_hub.py --architecture amd64 --output-dir dist/ \
    --agent-packages dist/
python3 packaging/build/build_checksums.py --output-dir dist/
```

Every asset name comes from `PACKAGING_ASSET_PATTERNS` in
`packaging/shared/constants.py`, whose `msi` and `macos_pkg` keys name the
Windows and macOS packages; the `pkg` key stays Arch's.

`--families` chooses the distribution families of the Linux builds. Arch
Linux is x86-64 only: on arm64 each build says it makes no Arch package
rather than failing.
`packaging/ci/check.py <target> <artifact>` installs a built package where it
runs, checks that it works, and removes it again; the workflow runs it after
every build.

Every package build takes the Go programs of its own target from
`dist/go/<target>/`, built by `build_transport.py` and `build_ssh_server.py`
before it, and refuses to build without them; the Android and iOS builds take
the transport's library from `build_core_transport.py` as they take every
core. The Go programs are built once per target and every package of that
target carries the same file. The hub packages take the AI gateway from there
too, built by `build_gateway.py`, and its plugins from
`dist/go/<target>/plugins/`, built by `build_gateway_plugin.py`. The macOS
targets of both need a Mac
([../design/third_party/cliproxyapi.md](../design/third_party/cliproxyapi.md),
"The gateway's program"). The `go_programs` jobs of the two macOS targets run on macOS for
that reason.

The cores the phone apps carry are cached under
`~/.cache/neutrino/cores/<core>-<commit>-<abi>-<recipe>/`, the recipe being
eight hex digits of the digest of the core's script and patch, and the
workflow's cache uses the same names, so a core is built once per pinned
commit and recipe.

The hub and the agent are built in containers of the target family, because
each carries an interpreter compiled against that family's C libraries, so
podman or docker is not optional. The workflow builds the arm64 packages on
an arm64 runner. `--architecture arm64` on an x86-64 machine runs those
containers under emulation; that machine needs QEMU registered with
binfmt_misc first.

The agent's Arch package comes out of an `archlinux` container with RustDesk's
host out of upstream's own Arch package. The client's three Linux packages
all come out of `debian:12`, the Arch one by Debian's `makepkg`, which holds
one glibc floor.

The client is compiled, and Nuitka under emulation takes hours, so its Linux
packages are built on a machine of their own architecture. The Windows `.msi`
needs Windows and WiX (`dotnet tool install --global wix`):
`packaging/build/build_client_windows.py` builds it, and `--stage-only` writes
and checks the whole payload without one. Either way it takes `--packet-dll`,
the stand-in `packet.dll` built from `client/desktop/packaging/packet_stub.c`
(MSVC in the release workflow, MinGW for the lab box), and refuses to build
without it. The macOS `.pkg` needs macOS:
`packaging/build/build_client_macos.py`.

The agent's `.msi` is built on Windows by
`packaging/build/build_agent_windows.py` and its `.pkg` on a Mac by
`packaging/build/build_agent_macos.py`, from the same Nuitka, WiX, pkg and
RustDesk builders under `packaging/shared/` the client's use.

A hub package carries one agent package: the one of its own system,
architecture and package family, of the same edition and the same workflow
run, under `/var/lib/neutrino/hub/agent_cache/`. Both editions follow this
rule.

| Hub package | The agent package it carries |
| --- | --- |
| `.deb` of an architecture | the agent `.deb` of that architecture |
| `.rpm` of an architecture | the agent `.rpm` of that architecture |
| `.msi` | the agent `.msi` |
| `.pkg` of an architecture | the agent `.pkg` of that architecture |
| Arch `.pkg.tar.zst` | the agent Arch package |

The build reads every agent package of its edition and writes
`agent_packages.json` beside the cache. The manifest names every platform the
release publishes an agent of that edition for, the file name each is
published under, and its sha256, which is the line the `SHA256SUMS` of
that edition's site lists for that file. A hub fetches another platform's
package from its edition's release sites the first time a device of that
platform needs it
([../design/agent.md](../design/agent.md), "The agent's packages come from
the hub"). A build with no release sites holds the entry it seeded and
refuses the rest by name. A package dropped under `config/devices/packages`
still wins over both.

What binds a hub package to the machines it installs on is glibc, which only
works forwards. Nothing is compiled during the build: the pip install passes
`--only-binary=:all:`, so the floor is the highest manylinux tag pip resolves
for the dependencies, together with the upstream binaries the package installs.
After the tree is staged, `require_glibc_floor` reads every ELF in it and fails
the build when one names a version above `PACKAGING_GLIBC_FLOOR`. The floor of
each package, and the one item that sets it, is in
[../design/general/min_support.md](../design/general/min_support.md).

Building the hub on a developer's own machine produces a package that installs
only on machines like it. That is the mistake this container exists to stop.

## The security gate

A tag is pushed once the security gate has passed for its commit. The model
behind each part is in
[../design/security/model.md](../design/security/model.md), and the checks
are in [../design/security/review.md](../design/security/review.md).

| Part | Passes when |
| --- | --- |
| The `ci` workflow | It passed for the tagged commit: its scanners, the outbound host scan and the fuzz targets among its jobs. The `version` job of `release.yml` checks this ("Tags"). |
| The review | For a major or a minor release, all seven reviewers reported on their whole code; for a patch release, one reviewer reported on the change since the last release. No finding at 7.0 or higher is open, suspected or waiting for a design decision (review.md, "What blocks"). |
| The fuzz run | On the releasing person's machine, `python3 packaging/ci/fuzz_all.py` ran every target, five minutes for all of them together, with no crashing input (review.md, "Fuzz targets"). |
| The lab checks | The privilege audit, the mode and read sweep, the process list, the port sweep and the refusal probe ran inside the recheck of the candidate's packages on Linux, Windows and macOS. The traffic captures, the revocation drill and the browser check ran when the release changes what each of them covers. None failed (review.md, "Lab checks"). |
| The scanners | The `go_programs` jobs of `release.yml` found no known vulnerability in a built program of Neutrino's. No CodeQL alert of high or critical severity is open. Each entry at 7.0 or higher of the `dependencies` job has the `supply` reviewer's answer on whether the code reaches it. |
| The privacy checks | The captures name no destination outside [../design/security/privacy.md](../design/security/privacy.md). |
| The pinned programs | Each pinned program's security notices since its pin were read, and a fix that applies moved the pin. |

## The release itself

Tagging is what triggers everything; nothing is built by hand.

```bash
git tag -a v0.4.0 -m "v0.4.0"
git push origin v0.4.0
```

`.github/workflows/release.yml` builds the hub and the agent for both
architectures in containers, the client's Linux packages on native runners of
each architecture, the Windows installers, the macOS installers for both
architectures, the apk, the unsigned `.ipa` and the source archive, generates `latest.json` and `SHA256SUMS` over all
of it, the two install scripts and the cc-switch-headless archives of its five targets, and opens a draft release of the GitHub site's files. Each job runs one `packaging/build/` script and then
`packaging/ci/check.py` on what it built, so a broken package fails the build
rather than the person who downloads it: every Linux package is installed in
a fresh container of its family and its command answers `--version`, and a hub
package's AI gateway runs its plugins there; the client's Windows job installs its `.msi` over the released 0.4.0 and
removes it, then installs it on its own, runs the client from it and
uninstalls again, and its macOS job installs the `.pkg` and runs `nclient`
from it; the agent's Windows job installs its `.msi` over the released
0.4.0, checks that the RustDesk 0.4.0 installed is gone and removes it, then
installs it on its own, checks that `neutrino_agent` runs and that
RustDesk's files lie in the agent's folder with nothing of RustDesk's
registered, and uninstalls again, and its macOS job
installs the `.pkg`, checks the LaunchDaemon runs, and removes it; the apk is
installed and launched once in an emulator; the `.ipa` is unpacked and its
one `Payload/Neutrino.app` must name the release's version and the bundle
id `io.github.iffix.neutrino` in its `Info.plist`; the hub's macOS and Windows jobs
set a hub up from the package, whose panel must show the AI gateway's plugins
running, and from the install script
([../design/general/tests.md](../design/general/tests.md)). The hub jobs wait for the agent's,
and the hub and client jobs for the `cc_switch_headless` jobs, whose archives
the clients carry and the hubs stamp.

The same workflow builds `cn`. The `sources_cn` job writes the mainland
source tree, and each hub and agent job runs a second time for `cn`, for
every platform: it downloads that tree, unpacks it, and runs its
`packaging/build/` script inside it with `--edition cn`, then
`packaging/ci/check.py`. The client jobs, the `go_programs` jobs and the
`cc_switch_headless` jobs run once for both editions, in the full tree. The
`draft` job collects every file the build jobs made, the client's packages
and the cc-switch-headless archives among them. `build_checksums.py` takes from
them, by name, the files of one
edition's site and writes that site's `latest.json` and `SHA256SUMS` over
them. The `intl` site's files make the draft and the run's artifact
`release_dist`. The `cn` site's files, taken with `--edition cn` inside the
unpacked mainland tree, make the run's artifact `release_dist_cn`, and no
GitHub release holds them.

Fill in the changelog, check the section headings still match what shipped,
and publish with `.github/workflows/publish.yml`, which takes the tag and the
notes. Its `publish` job publishes the GitHub draft, and then runs
`packaging/ci/publish_cn.py`, which publishes the `cn` files of
`release_dist_cn` to CNB ("The mainland site on CNB").

Its `share_page` job runs once the `publish` job succeeds. It checks out the
tag, builds `share_page/` with `packaging/build/build_share_page.py`, and
deploys the tree to the Cloudflare Pages project `neutrinohub-share`
([../design/web_share.md](../design/web_share.md), "The files and the
sites"). The deploy runs wrangler at the version the workflow pins, as a
production deployment of the project's branch `main`. It reads the
repository secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. A
pre-release deploys nothing. When either secret is missing, the job prints
one line naming it, deploys nothing and succeeds.

A test that deploys the page as a preview deployment of `neutrinohub-share`,
on a branch of its own, deletes that deployment when the test ends. It
deletes the deployments of that branch alone and never the production one.

Running the same workflow from the Actions tab builds the packages and attaches
them as the artifacts `release_dist` and `release_dist_cn` without creating
a release, which is how a change to the pipeline is tried before a tag
depends on it.

Draft, not published, is deliberate: the notes are written by a person who knows
what the release is for.

## The mainland site on CNB

`https://cnb.cool/iffi-X/neutrino` is the `cn` release site. Its `main`
holds the mainland source tree of the latest release, with `latest.json` at
its root, and its release of each tag holds the `cn` files, the client's
files, the cc-switch-headless archives, and the `cn` `SHA256SUMS` and
`latest.json`, and no `intl` file.

`packaging/ci/publish_cn.py` publishes a tag there, for a tag with no
suffix; a pre-release is published on GitHub alone, and its `cn` files stay
in the run's artifact `release_dist_cn`. The script:

1. Takes the files of the artifact `release_dist_cn` from the workflow run
   that built the tag, and stops with one sentence before any change when
   one of them is an `intl` file, `SHA256SUMS` does not list exactly the
   others, `latest.json` names another tag, or a cc-switch-headless archive
   of a target is missing.
1. Commits the mainland source tree, without `upstream_sources/`, and
   `latest.json` as one commit on `main`, and pushes the tag on it.
1. Creates the tag's release, or reuses the one the tag already has.
1. Uploads each file the release does not already hold under the same name
   and size.

Running it again for the same tag completes what an interrupted run left and
uploads nothing twice.
