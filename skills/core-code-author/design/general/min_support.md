# Minimum support

The floor of a package is the highest requirement measured in what that package
installs. Every number here is read off a built tree or off the files a build
stages, and a distribution enters the tables after a package has run on it.

A package installs on a machine with the glibc its compiled files name and the
packages its dependency fields spell. The programs it then drives have their
own minimum versions. A change to a dependency, to a build container, or to a
`Depends` or `Requires` line moves one of these. The tables here are where the
new floor is written down.

## Where each package starts

| Package | glibc | What sets it | Oldest system |
| --- | --- | --- | --- |
| hub `.deb`, `.rpm` | 2.34 | the cryptography and bcrypt extensions in the environment the package installs (`hub/packaging/venv_tree.py:91`) | Debian 12, Ubuntu 22.04, RHEL 9 |
| hub `.msi` | none | the agent `.msi` it carries and installs on its own machine at setup | Windows 10 1809 |
| hub `.pkg` | none | `neutrino_transport`, built by Go 1.27, which names macOS 13 as its least system ("The Go programs") | macOS 13, arm64 and amd64 |
| agent `.deb`, `.rpm` | 2.34 | the same floor as the hub's (`agent/packaging/constants.py`), chosen so the two packages require one system; RustDesk's host needs 2.27, and its display library `libdrmtap.so.0` and Codeg's binaries 2.34 | Debian 12, Ubuntu 22.04, RHEL 9 |
| agent Arch package | 2.34 | the same tree and floor check as the `.deb`, RustDesk's host out of upstream's Arch package (`agent/packaging/build_pkg.py`) | Arch, a rolling release, x86-64 |
| agent `.msi` | none | the pseudo console the shell stream runs PowerShell on (`agent/neutrino_agent/streams/windows_shell.py:244`) | Windows 10 1809 |
| agent `.pkg` | none | `neutrino_transport` and `neutrino_ssh_server`, built by Go 1.27 for macOS 13; the RustDesk app asks for 12.3 (`packaging/shared/rustdesk_assets.py`) | macOS 13, arm64 and amd64 |
| client `.deb` | 2.34 | `nclient`, compiled in `debian:12` (`packaging/build/build_client_desktop.py`) | Debian 12, Ubuntu 22.04 |
| client `.rpm` | 2.34 | the same binary out of the same container (`packaging/build/build_client_desktop.py`) | RHEL 9, AlmaLinux 9 |
| client Arch package | 2.34 | the same binary out of the same `debian:12` container (`packaging/build/build_client_desktop.py`) | Arch, a rolling release, x86-64 |
| client `.pkg` | none | `neutrino_transport`, built by Go 1.27 for macOS 13; the RustDesk app asks for 12.3 (`packaging/shared/rustdesk_assets.py`) | macOS 13, arm64 and amd64 |
| client `.msi` | none | the WebView2 Evergreen runtime and CPython 3.13 (`packaging/build/build_client_windows.py:45`, `packaging/build/build_client_windows.py:103`) | Windows 10 1809 |
| client `.apk` | none | `openProxyFileDescriptor`, which the Files provider serves a share's file through, from API level 26 (`minSdk` in `client/android/`) | Android 8.0 |
| client `.ipa` | none | the deployment target 16.0 in `client/ios/project.yml`; iOS 16 is the last system of the iPhone X, the oldest phone the app is tested on | iOS 16 |

Ubuntu 22.04 has glibc 2.35, above every Linux floor, and the hub's `.deb`
reaches it because the DHCP client is named `dhcpcd-base | dhcpcd5`
(`hub/neutrino_hub/system/constants.py:227`): Ubuntu has the first name from
24.04 and the same daemon in the second before it, whose `dhcpcd.service` the
`.deb`'s postinst disables ([hub_components/network.md](../hub_components/network.md),
"The system's dhcpcd unit"). One table spells the names for every
family, and both the control field of the `.deb` and the packages `nhub setup`
checks read it (`hub/neutrino_hub/system/package_manager.py:420`), so a
machine installs and is checked against whichever of the two names its
repositories carry (`hub/neutrino_hub/system/package_manager.py:143`).

The frpc and the cloudflared every hub package carries move no floor:
upstream builds both with cgo off, so they are linked statically and name no
glibc.

The cc-switch-headless the agent fetches from the hub
(`data/manifests/cc_switch.json`) moves no floor. On Linux it is a static
musl build and names no glibc, and on Windows and macOS it is the build the
client's `.msi` and `.pkg` already carry, macOS's at 12.0
([third_party/cc_switch_headless.md](../third_party/cc_switch_headless.md), "Where it is built").

On the RHEL family every `.rpm` names a package that is in EPEL: the hub's
`fail2ban` and `arp-scan` (`hub/neutrino_hub/system/constants.py`), and the
agent's and the client's `xdotool` (`agent/packaging/build_rpm.py:43`,
`client/desktop/packaging/build_rpm.py:62`). EPEL is therefore a requirement
of all three there, and `install.sh` and the hub's install of an agent over
SSH enable it, with CRB, before they install
([../agent_work_rule/release.md](../../agent_work_rule/release.md), "Hub").

The client's `.rpm` reaches RHEL 9 and AlmaLinux 9 because either WebKit2 ABI
satisfies it, and RHEL 9 has 4.0 (`client/desktop/packaging/build_rpm.py:55`).
The introspection library on RHEL 9 is older than the bindings need, so the
package installs its own (`client/desktop/packaging/payload.py:161`).

The amd64 macOS packages are built on GitHub's `macos-15-intel` runner, the
hub's and the agent's in both editions. GitHub provides its Intel macOS runners until autumn 2027, and
macOS Tahoe 26 is the last macOS for Intel Macs; whether the amd64 packages
continue is decided then.

The two phone rows are the floor each app's build declares: `minSdk 26` in
the Gradle project and a deployment target of 16.0 in `project.yml`. The
phone's installer rejects the app on an older system, so the floor is
enforced by the declaration itself.

## The Go programs

`neutrino_transport` and `neutrino_ssh_server` are built with Go 1.27.5,
the toolchain the two `go.mod` files and the release workflow pin, and the Android and iOS libraries with
gomobile from `golang.org/x/mobile` at the version `transport/go.mod` pins
([../coding_style/go.md](../../coding_style/go.md)). The Android app's NetBird
and Tailscale programs are built with the same Go and cgo against the NDK,
and its EasyTier program with `cargo ndk`
([third_party/rule.md](../third_party/rule.md)).

| Target | What sets the floor | Floor |
| --- | --- | --- |
| Linux, amd64, arm64 and armhf | `CGO_ENABLED=0`: the binaries are static and name no glibc; Go's own floor is a 3.2 kernel | below every package's |
| Windows, amd64 | Go 1.27's own floor | Windows 10, below the packages' 1809 |
| macOS, arm64 and amd64 | Go 1.27's linker writes macOS 13 as the binary's least system (`macOS = 13.0` in `cmd/link`), the oldest macOS Go 1.27 supports | macOS 13, which raises the hub's, the agent's and the client's `.pkg` from 12.3 |
| The AI gateway and its plugins | Linux: the pinned Zig, which links them against glibc 2.17; Windows: the Universal C Runtime; macOS: the build's `-mmacosx-version-min=13.0` (`packaging/build/build_gateway.py`, `build_gateway_plugin.py`) | below every package's on Linux and Windows, macOS 13 |
| Android | gomobile's `-androidapi` for the transport, and the NDK's API level for the NetBird, Tailscale and EasyTier programs; the builds set each to 26, the app's `minSdk` | Android 8.0, the app's own |
| iOS | gomobile's `-iosversion`, which the build sets to 16.0, the app's deployment target | iOS 16, the app's own |

The macOS floor follows the toolchain: a later Go that drops macOS 13 moves
every `.pkg` with it, and the release that moves the toolchain says so.
Containers on macOS already needs 13, so a machine that runs Containers
loses nothing.

## What each package holds and depends on

A package either holds a part or names it as a dependency, and the choice
follows from who can install the part safely.

### The hub's package

`nftables`, `dnsmasq`, `iproute2`, NetworkManager, `fail2ban`, `iw`,
`arp-scan` and `curl` are the hub's dependencies, declared in the
`Depends:` of the `.deb`, the `Requires:` of the `.rpm` and the `depends=` of
the Arch package. All three are generated from `SYSTEM_RUNTIME_PACKAGES` in
[`system/constants.py`](../../../../hub/neutrino_hub/system/constants.py), so a
dependency field and what the hub believes it needs cannot say different
things. `hostapd` is a recommendation: a gateway with no radio routes
without it.

The package manager installs them, and the hub's own setup never does.
Installing NetworkManager from a process that runs on the machine takes the
machine's network down while it runs, and on a gateway that is the network.
It happened once here, and the box needed a reboot. A package manager
installs before anything of the hub runs, the one moment when taking the
network down costs nothing. On macOS and Windows the hub's package names no
dependency and holds every program it drives ([files.md](files.md),
"/opt/neutrino: what the packages put here").

### The agent's package

The agent's package lays the payload down, `nagent join` joins a hub, and
the hub's state says what the machine hosts. The package holds an
interpreter under `/opt/neutrino/agent` with the agent installed beside it,
and the RustDesk host, both built for one machine. It holds no cc-switch:
the agent fetches it from the hub the first time the machine's AI tools
setting needs it ([agent/ai_tools.md](../agent/ai_tools.md)). The hub's build
stamps the version and the digests of the files the same release built for
the client. The agent draws no window, so it holds no
bindings and depends on nothing named `python`.

The `.deb` and the `.rpm` depend on `acl` as well, the package of `setfacl`
and `getfacl`, which give an SSH server instance's account its read entry
on the run folder ([agent/modules/ssh_server.md](../agent/modules/ssh_server.md),
"What runs"). The Ubuntu 22.04 cloud image holds no `acl`, and nothing else
the agent depends on brings it; there the SSH server's apply failed
`apply_failed` with `No such file or directory: 'getfacl'`. Every way the
agent's package is installed runs `apt-get install`, `dnf install` or
`reinstall`, or `pacman -U`, which install a missing dependency from the
machine's repositories: `install.sh`, the hub's install over SSH, the hub's
upgrade of its own machine's agent from its cache, and the agent's
self-update. `rpm -Uvh`, the last fallback of an install over SSH and of a
downgrade of the hub's machine, installs none.

The Arch package's `depends=` is the list the `.deb` and the `.rpm` name for
the RustDesk host, under the Arch names upstream's Arch package uses:
`gtk3`, `libxcb`, `xdotool`, `libxfixes`, `alsa-lib`, `systemd-libs`, `curl`,
`libva`, `gst-plugins-base` and `gst-plugin-pipewire`, with `systemd`
(`agent/packaging/build_pkg.py`), and names no `acl`: Arch's `systemd`
depends on `acl`, which holds `setfacl` and `getfacl`. It adds `libpulse`: `librustdesk.so` links
`libpulse.so.0` and `libpulse-simple.so.0`, which upstream's list leaves out
and nothing else on that list brings on an Arch cloud image.

RustDesk's display library, `libdrmtap.so.0`, loads `libdrm.so.2`,
`libEGL.so.1` and `libGLESv2.so.2` when it runs. No agent package depends on
them: every machine with a desktop to share has them, and upstream's own
packages only recommend them.

The interpreter is held because the system's is no fit. The agent is
standard library only, so one architecture-independent package once ran on
whatever Python a device already had. A project that installs into
somebody's system Python is what `EXTERNALLY-MANAGED` exists to stop, and a
machine's own interpreter is not one this project can pin. A checkout pays
none of it: `pip install -e agent` installs the agent alone.

### The client's package

The client is a person's application: it runs when the person opens it, in
their own session, never as root. Its packages hold the client compiled by
Nuitka, with the interpreter compiled in, so none of them holds a Python
tree and none depends on one: `nclient` on Linux under `/opt/neutrino/client`,
`nclient.exe` from the Windows installer, `Neutrino Client.app` from
the macOS one. Beside the binary are the two tools it drives,
cc-switch-headless, built by the same release, and the RustDesk viewer,
pinned by digest; the hub's build stamps the digests of the same
cc-switch-headless files for the agent's copy.

A machine still supplies the window's toolkit. On Linux that is the
WebKitGTK 4.1 stack and the appindicator library, plain dependencies of the
deb, the rpm and the Arch package (`webkit2gtk-4.1`,
`gobject-introspection-runtime`, `libayatana-appindicator`, with `polkit` and
`cifs-utils` for a mount); on Windows the WebView2 runtime, for which the
installer runs Microsoft's bootstrapper when the machine has none; on macOS
WKWebView, which is the system's. The compile is native, so each package comes off a
machine of its own architecture. A checkout pays none of it: `pip install -e
client` runs on the checkout's interpreter, and `nclient gui` uses whatever
can import `gi`.

### How a package is compressed

Each format is written at the strongest setting the installer of its oldest
system reads.

| Package | Setting | Who reads it | Where |
| --- | --- | --- | --- |
| `.deb` | xz, preset 9, one block | every dpkg with xz, Debian 12's and Ubuntu 22.04's among them | `DEB_COMPRESSION` in `packaging/shared/deb_build.py` |
| `.rpm` | xz, preset 9 | rpm stops an xz payload that needs over 100 MiB of memory, and preset 9 needs 65 | `PACKAGING_RPM_PAYLOAD` in `packaging/shared/constants.py` |
| Arch package | Zstandard, level 22, a window of 128 MiB | the largest window Zstandard unpacks without an option, and the release's file name stays `.pkg.tar.zst` | `ARCH_MAKEPKG_CONFIG` in `packaging/shared/arch_build.py` |
| `.msi` | LZX, a window of 2 MiB, WiX's `high` | every Windows Installer; a cabinet has no stronger one | `packaging/shared/wix_build.py` |
| `.pkg` | LZMA, pkgbuild's `--compression latest` | macOS 10.10 and later; the package names macOS 13 as its least system | `PKG_COMPRESSION` in `packaging/shared/pkg_build.py` |

| Rule | Reason |
| --- | --- |
| An install unpacks an xz package in 65 MiB of memory and an Arch package in 128 MiB. | The smallest board the hub runs on has 1 GB. |
| A `.deb` and an `.rpm` are compressed on one thread. | Several threads cut the content into blocks that share nothing, which makes the hub's package 3 % larger. |
| No program is packed by UPX or a tool like it. | A packed program is unpacked into memory at each start, and virus scanners report it. |

## What the hub drives

The hub's renderers and its units require these versions of the software a
distribution provides.

| Program | Minimum | What needs it | Where |
| --- | --- | --- | --- |
| nftables | 0.9 | `socket transparent` and `tproxy` in the proxy chains | `hub/neutrino_hub/modules/xray/router_part.py:174` |
| dnsmasq | 2.73 | `min-cache-ttl`, the floor under every cached answer's TTL | `hub/neutrino_hub/modules/router/dnsmasq_renderer.py:73` |
| systemd | 245 | `ProtectClock=` in the panel's unit, the newest directive any unit uses | `hub/neutrino_hub/data/services/neutrino_hub_web.service:31` |
| iproute2 | 4.13 | `ip -json` for links, addresses and routes | `hub/neutrino_hub/modules/router/link_status.py:353` |
| fail2ban | 0.11 | the `nftables-multiport` ban action the SSH jail sets | `hub/neutrino_hub/system/constants.py:272` |
| wpa_supplicant, hostapd | 2.9 | SAE with `ieee80211w` for a WPA3 network; the access point renders WPA2 only | `hub/neutrino_hub/modules/router/supplicant_renderer.py:101` |
| dhcpcd | 7.1 | `nohook`, which keeps the client off resolv.conf and the hostname | `hub/neutrino_hub/modules/router/dhcp_renderer.py:58` |
| frpc | 0.52.0 | the TOML file the hub writes, which frpc reads from 0.52.0; SakuraFrp's and OpenFrp's config APIs return TOML for it | frpc's file ([hub_components/network.md](../hub_components/network.md), "Picking a tunnel"); the carried `FRP_VERSION` is at or above it |
| OpenSSH client | 7.6 | `StrictHostKeyChecking=accept-new` in the relay's `ssh` start line | the relay's start line ([hub_components/network.md](../hub_components/network.md)) |
| OpenSSH client, a relay with a password | 8.4, or `DISPLAY` set before it | `SSH_ASKPASS_REQUIRE=force`, which makes ssh ask the askpass program and never a terminal; an older client asks it when it has no terminal and `DISPLAY` is set, and the start line sets both | the relay's password start line ([hub_components/network.md](../hub_components/network.md), "What the hub runs") |

The relay needs an OpenSSH client on every system the hub runs on, and each
system has one from its own vendor:

| System | Where `ssh` comes from | Oldest supported release has |
| --- | --- | --- |
| Debian family | `openssh-client`, a dependency of the hub's `.deb` | Debian 12: 9.2 |
| Fedora and RHEL family | `openssh-clients`, a dependency of the `.rpm` | RHEL 9: 8.7 |
| Arch family | `openssh`, a dependency of the Arch package | a rolling release |
| macOS | `/usr/bin/ssh`, part of the system | macOS 12: 8.6 |
| Windows | `%SystemRoot%\System32\OpenSSH\ssh.exe`, the optional feature `OpenSSH.Client`, installed by default since Windows 10 1803 | Windows 10 1809: 7.7 |

A relay that logs in with a password was proven with Debian 12's 9.2 and
Windows 11's `OpenSSH_for_Windows_9.5p2`, which runs an askpass `.cmd`.
Whether Windows 10 1809's 7.7 takes `SSH_ASKPASS` through `DISPLAY` is not
proven; a relay with a key needs neither.

On Linux the name is one more entry in `SYSTEM_RUNTIME_PACKAGES`, spelled
per family in `SYSTEM_PACKAGE_NAMES`
(`hub/neutrino_hub/system/constants.py`), so the dependency fields and
`nhub setup`'s check name it alike. On macOS and Windows the hub's package
names no dependency.

## What the agent drives

A managed machine runs whatever its distribution gives it, and those machines
are older than the hub's, so the agent reads both the podman and the Samba
releases a supported family provides.

| Program | Minimum | What needs it | Where |
| --- | --- | --- | --- |
| podman on Linux | 3.4 | every container is one systemd unit that runs `podman run` with flags Podman 3.4 has, and reads its environment with `--env-file`; nothing splits by Podman version; the floor is Linux's alone | `agent/neutrino_agent/modules/podman/renderer.py` |
| runc on Linux | the distribution's, any | every container's unit runs `podman run --runtime runc`, installed with `podman` on every family; the crun 0.17 of Ubuntu 22.04 answers EPERM to `fchmodat2`, which an image built on glibc 2.39 or later calls at its start; the Podman machine on Windows and macOS keeps its image's own runtime | `agent/neutrino_agent/modules/podman/renderer.py`, `hub/neutrino_hub/data/manifests/podman.json` |
| Podman on Windows and macOS | the tested version each platform entry of `podman.json` names, or the version the machine chose: 6.1.4 for Windows amd64, a 6.x release for macOS arm64, a 5.8.x release for macOS amd64 | Containers there; Podman inside the machine is the machine image's own, and runs the same units as Linux | `hub/neutrino_hub/data/manifests/podman.json` |
| WSL | 2, from the WSL msi the Windows entry pins at 3.0.3, on Windows 10 2004, build 19041, or later | the Podman machine on Windows; Podman's msi refuses an older build, and the entry's `min_version` is 19041 | `hub/neutrino_hub/data/manifests/podman.json` |
| macOS, for Containers | 13 | the Podman machine on applehv; the macOS entries' `min_version` | `hub/neutrino_hub/data/manifests/podman.json` |
| macOS, for DeepSeek Harness and Gemini CLI | 13.5 | Node.js 24's builds for macOS, above the agent's 13 (`BUILDING.md` of v24.22.3); the macOS entries' `min_version` ([agent/modules/dsh.md](../agent/modules/dsh.md), [agent/modules/gemini_cli.md](../agent/modules/gemini_cli.md)) | `hub/neutrino_hub/data/manifests/dsh.json`, `gemini_cli.json` |
| macOS, for Ollama | 14 | Ollama's own floor for `ollama-darwin.tgz`, above the agent's 13; the macOS entry's `min_version` | `hub/neutrino_hub/data/manifests/ollama.json` |
| Windows, for Ollama | Windows 10 22H2 by its publisher | `ollama-windows-amd64.zip`; the entry names no `min_version`, since the agent's own floor, 1809, is not proven to fail | `hub/neutrino_hub/data/manifests/ollama.json` |
| macOS, for ComfyUI | 14, on arm64 alone | torch from 2.12 publishes `macosx_14_0` wheels alone, and no x86 macOS wheel from 2.5 on; the macOS entry's `min_version` ([agent/modules/comfyui.md](../agent/modules/comfyui.md), "The PyTorch build") | `hub/neutrino_hub/data/manifests/comfyui.json` |
| The Visual C++ runtime on Windows, for ComfyUI and DeepSeek Harness | none of the system's | torch needs `msvcp140.dll` and its kin, which the module's Python does not carry, and so does DeepSeek Harness's office engine `dsoffice.exe`; the DLLs of PyPI's `msvc-runtime` wheel sit beside ComfyUI's `python.exe` and in DeepSeek Harness's `vc_runtime\` on its service's `PATH`, and nothing is installed for the system | `hub/neutrino_hub/data/manifests/comfyui.json`, `dsh.json` |
| zstd on Linux | the distribution's, any | Ollama's `.tar.zst` archive, which `zstd -dc` reads for the agent's unpack; the Linux entries name it in `packages` | `hub/neutrino_hub/data/manifests/ollama.json` |
| The Podman machine's memory, for Ayakaleaf | 3 GiB, its manifest's `memory_mib` of 2600 rounded up | Ayakaleaf's first start peaked at 2584 MB in a 4 GiB machine, and in a 2 GiB machine it finished only by swapping. The default, half the computer's memory up to 4 GiB, gives 3 GiB from a computer of 6 GiB, and the panel advises more while the container modules need it ([agent/modules/containers.md](../agent/modules/containers.md), "Memory for the container modules") | `hub/neutrino_hub/data/manifests/ayakaleaf.json` |
| Samba | 4.15 | the session list; `smbstatus --json` exists from 4.16, and below it the text tables of `-p` and `-S` are parsed | `agent/neutrino_agent/modules/samba/applier.py:1159` |
| systemd | 236 | `systemd-run --collect` for the transient unit a self-update runs in | `agent/neutrino_agent/core/self_update.py:238` |
| systemd | 243 | `OOMPolicy=` on the transient service a CloudCLI install runs as and in the Ollama module's unit; systemd 249 refuses it on a scope | `agent/neutrino_agent/modules/cloudcli/hooks.py:1432`, `agent/neutrino_agent/modules/ollama/linux_applier.py:133` |
| util-linux | any | `runuser` for stepping down to an account | `agent/neutrino_agent/platforms/linux.py:247` |
| acl | any | `setfacl` and `getfacl` for the read entry of each SSH server instance's run folder; a dependency of the `.deb` and the `.rpm`, and of Arch's `systemd` | `agent/neutrino_agent/modules/shared/account_service/linux.py` |
| Windows PowerShell | 5.1, with the SmbShare, NetSecurity, ScheduledTasks and LocalAccounts modules, all in Windows 10 1607 | the PowerShell host's function library on Windows: the file share, the scheduled tasks, the thermal zones | `agent/neutrino_agent/data/windows/powershell_host.ps1` |
| `sharing`, `sysadminctl`, `pwpolicy`, `dscl`, `pfctl` | macOS 12 | the file share on macOS | `agent/neutrino_agent/modules/samba/darwin_applier.py` |
| git | 2.0, Gitea's own floor | Gitea on every system; the machine's own on macOS and Windows, never installed by the module there | `agent/neutrino_agent/modules/gitea/` |
| Gitea's release binaries | macOS 10.12 and Windows 10 by their builds, below the agent's own floors | the Gitea module on macOS and Windows | `hub/neutrino_hub/data/manifests/gitea.json` |
| glibc | 2.28, below the agent's floor | the VS Code server Microsoft's CLI downloads for `serve-web`, the Node.js builds CloudCLI, DeepSeek Harness and Gemini CLI run on, code-server's standalone release builds (with `GLIBCXX_3.4.21`), VSCodium's web server and desktop builds, Ollama's `bin/ollama`, Copilot CLI's `copilot` and Kimi Code's `kimi`; the agent's own 2.34 covers them, so their Linux entries name no `min_version` | `hub/neutrino_hub/data/manifests/vscode.json`, `cloudcli.json`, `dsh.json`, `gemini_cli.json`, `code_server.json`, `ollama.json`, `copilot_cli.json`, `kimi_code.json` |
| glibc | 2.26 and 2.17, below the agent's floor | Antigravity CLI's `antigravity` and pi's `pi`; their Linux entries name no `min_version` | `hub/neutrino_hub/data/manifests/agy.json`, `pi.json` |
| glibc | 2.34, the agent's floor | Codeg's `codeg-server`, `codeg-mcp` and `codeg-computer-helper`, x64 and arm64 | `hub/neutrino_hub/data/manifests/codeg.json`, which names no `min_version` since the floor is the same |
| glibc | none | SiYuan's kernel, a static-pie ELF on amd64 and arm64 | `hub/neutrino_hub/data/manifests/siyuan.json`, whose Linux entries name no `min_version` |

Containers on Windows was proven on build 26100 alone. Build 19041 is what
both msi files accept: Podman's refuses an older build with a launch
condition, the WSL msi checks no build, and Microsoft states 19041 as WSL's
floor. Podman 6 supports Windows 11 alone, so a Windows 10 machine runs a
Podman its publisher no longer supports there. The macOS floor of 13 is not
proven by a run: the `podman_macos` CI job installs Podman and makes a
machine on macOS 15, on `macos-15` for arm64 and `macos-15-intel` for amd64,
and starts no machine. A lower or a proven floor moves the entry's
`min_version` and this row together.

A floor in these tables is the tested version's. `min_version` belongs to a
platform entry and holds for every version a machine chooses there. A
version that does not run on the machine ends `install_failed` with the
failure's code ([agent/module_install.md](../agent/module_install.md), "Module
versions").

## What the client's window loads

| Component | Minimum | What needs it | Where |
| --- | --- | --- | --- |
| WebKitGTK | the 4.0 or the 4.1 ABI | the window itself; `ctypes.CDLL` opens the newest library the machine has and pins the bindings to that API version | `client/desktop/neutrino_client/constants.py:246`, `client/desktop/neutrino_client/gui/webkitgtk.py:282` |
| girepository | 1.72, installed by the package | PyGObject 3.50 compiles against calls that arrived in 1.72, and RHEL 9 has 1.68 | `client/desktop/packaging/payload.py:161` |
| libffi | 8 | the bindings compiled in `debian:12` link it | `client/desktop/packaging/payload.py:172` |
| AyatanaAppIndicator3 | optional | the tray; without `libayatana-appindicator3.so.1` the tray is drawn as a GTK status icon | `client/desktop/neutrino_client/gui/tray_linux.py:18`, `client/desktop/neutrino_client/gui/tray_linux.py:98` |
| pyobjc | 12.2.2, from wheels tagged macOS 10.13 | the macOS window | `packaging/build/build_client_macos.py:228` |
| Windows Installer | 5.0 | the `.msi`, which WiX 6 writes at that version by default | `packaging/shared/wix_build.py` |

## Why the client's floor comes from its build container

The client is the one package that compiles C where it is built. Nuitka
generates C for `nclient`, and the container's linker
binds every libc call to the newest symbol version that container's glibc
defines (`packaging/build/build_client_desktop.py:32`). An older machine refuses those
symbol versions whatever its distribution is called.

Building the `.rpm` in `fedora:41` produced a package RHEL 9 could not load:
glibc 2.40 resolves `strtol` and `sscanf` to the `__isoc23_*` symbols that
arrived in 2.38, so the binaries asked for 2.38 on a family whose oldest
member has 2.34. Both Linux clients are built in `debian:12` now
(`packaging/build/build_client_desktop.py:44`), which puts every symbol at 2.34 or below
and leaves the RHEL-family names to the spec file.

The hub and the agent compile nothing in their containers. The hub installs
wheels and an interpreter build, the agent copies upstream binaries, and the
floor of each is the highest version those files name. The hub's `.msi` and
`.pkg` are compiled by Nuitka on the runner, as the agent's are.

## How the floor is kept

**Nothing is compiled during a hub build.** The pip install passes
`--only-binary=:all:` (`hub/packaging/venv_tree.py:512`), so a dependency
with no wheel for the machine fails the build instead of being compiled
quietly against the container's glibc. Every package the hub declares has a
cp313 wheel for x86-64 and for aarch64, the highest tag among them being
`manylinux_2_28`. The macOS and Windows builds pass the same flag, and the
macOS build reads every Mach-O of the finished tree back with `otool -L`: a
reference to `/usr/local/`, `/opt/homebrew/` or any path outside the
system's own libraries fails the build, since a wheel linked against the
runner's Homebrew OpenSSL loads on the runner and on nothing else.

**Every finished tree is read back.** `require_glibc_floor` walks each ELF in
the staged tree, takes the highest `GLIBC_` version any of them names, and
exits when it is above `PACKAGING_GLIBC_FLOOR`
(`hub/packaging/venv_tree.py:786`, `agent/packaging/payload.py:457`,
`client/desktop/packaging/payload.py:625`), the Arch builds among them. The
constant is 2.34 in all three
packages (`hub/packaging/constants.py:13`, `agent/packaging/constants.py:12`,
`client/desktop/packaging/constants.py:13`). A build whose tree needs more than
that fails at that line, before anything is published.

**The formats declare the floor differently.** An `.rpm` gets its glibc
requirement from a scan of its own payload, with only the interpreter's library
excluded (`client/desktop/packaging/build_rpm.py:94`), so `dnf` rejects a
package the machine is too old for. A `.deb` declares no libc dependency at
all, and `apt` installs it on a machine below the floor, where the first run
fails on the missing symbol version. An Arch package declares none either, and
Arch's own glibc is above the floor. The assertion at build time takes the
place of the declaration the format omits.

**A VM of the oldest system is the proof.**
`packaging/lab/setup_vms.sh ubuntu 22.04` builds that machine
(`packaging/lab/setup_vms.sh:50`), and `run_mode_matrix.sh` installs
the packages on it and exercises the modes. A floor in this page moves after
that run has passed on the system it names.
