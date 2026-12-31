# Installing a device module

A module's install is the `{method, params}` its manifest names for a
machine's platform. The method fixes where the software comes from, what puts
it on the machine, the one check that it is there, and what an uninstall
removes. How the module runs once it is there is
[module_template.md](module_template.md), and each module's own page is
under `modules/`.

## The manifest

`data/manifests/<module>.json` in the hub is the one record of where a
module's software comes from and how a machine checks for it. Its top level
is the module's identity, the same on every platform:

| Key | Holds |
| --- | --- |
| `name` | the module's name, as the state and the routes spell it |
| `title` | the name every surface shows |
| `description` | one line on what the module does |
| `publisher` | who publishes the software, such as `VSCodium` or `Microsoft` |
| `is_data_forward_only` | true when the software migrates its data forward and never back, as Gitea does: the module then installs no version older than the newest it has run on the machine; absent is false, and every listed version installs, older ones too ("Module versions") |
| `is_obsolete` | true for a module no longer supported: a copy installed runs and uninstalls, and nothing installs it anew ("A module no longer supported"); absent is false |
| `components` | the parts of a module a machine installs one by one, by id, each `{title, capabilities, desktop}`; absent for a module of one component, which installs whole as before ("Components") |
| `uninstall_data` | `{is_deleted, text}`: what an uninstall does to the module's data, the line the Cancel dialog of a first install shows ([../ui_behavior.md](../ui/ui_behavior.md), "The machine page"); `is_deleted` is true when the data goes with the module, and `text` is the line in each language of the panel, keyed `en` and `zh-CN` |
| `memory_mib` | optional, and only on a module whose entries name the `container` method: the memory in MiB its containers run in without swapping from their first start, a whole number above 0; on Windows and macOS the hub sums it over the container modules of a machine against the Podman machine's memory ([modules/containers.md](modules/containers.md), "Memory for the container modules") |
| `web_share` | `{guest_login}`, present for every module with a page and absent for a module without one: `guest_login` is how an App share's visitor is signed in, `app` for the app's own login page, `guest_account` for one account of the app per share, which the forwarder signs every visitor of that share in as, and `run_account` for the account the app runs as, which the visitor is signed in as, the way the owner's clients are ([module_template.md](module_template.md), "The run") |
| `platforms` | one entry per platform the module runs on |

A platform entry is `{runner, min_version, install, requires}`:

| Key | Holds |
| --- | --- |
| `runner` | the agent runner that makes the machine match the module's `want` ([module_template.md](module_template.md), "How a module runs") |
| `min_version` | optional: the lowest system version the entry runs on, a dotted number the loader checks |
| `install` | `{method, params}`: the install method, and the parameters whose shape the method fixes |
| `requires` | optional: the modules the entry runs on, by name and with no version ("Dependencies") |

| Rule | Reason |
| --- | --- |
| A platform key is `<os>-<family>-<arch>`, `<os>-<family>`, `<os>-<arch>` or `<os>`, tried in that order, and the first key the manifest names wins. | A `system` entry differs by distribution family, a download by architecture, and a `builtin` entry by system alone. |
| `resolve_platform_entry(manifest, platform)` in `modules/devices/manifests.py` is the one function that picks a machine's entry. The catalog's row, the machine page's tabs, the cache and the state's recipe all read it. | Two resolvers can disagree about which entry a machine has. |
| A machine whose platform has no entry, or whose system version is below the entry's `min_version`, cannot run the module. The machine page's catalog greys it out, and a press on it is refused `no_platform_build {module}` ([protocol.md](../protocol.md), "The modules section, one entry per module"). | A machine that reports no system version is not ruled out, since its floor is unknown. |
| A machine where a module the entry requires resolves no entry cannot run the module either, and the press is refused `no_platform_build {module}` naming the required module. | Hermes WebUI and Ayakaleaf name one `linux` entry, and Containers has none for a Linux whose agent reports no family, such as Alpine. |
| A manifest names no licence and no source address, and the loader refuses `license` and `corresponding_source`. No row, catalog entry or credit names one for a module. | A module only installs the publisher's software from the publisher's sources, and no package of Neutrino's carries it. The **About** card credits only what Neutrino's own packages carry ([../ui_text.md](../ui/ui_text.md), "Software the owner installs"). |
| The loader refuses a manifest whose keys or `params` fall outside the shapes on this page, so a wrong file fails the suite. | The hub acts on a manifest as root on every managed machine. |
| Every manifest of a module a person can uninstall names `uninstall_data`, with a line in each language of the panel, of which English and Simplified Chinese the loader requires; a module whose entries name the method `agent` names none. The loader refuses a manifest without it. The line is the **Cancel** dialog's of a first install, which deletes no data, and every shipped line says `is_deleted: false`. | The Cancel of a first install names nothing to delete, and the line is the one place a person reads what stays. |
| A line names the data by what the person keeps in it, and where it stays when it stays. `{data_dir}` in a line is the module's per-account data directory on the machine's system ([module_template.md](module_template.md), "Disk layout"), which the hub writes in before it sends the row. | A path is the answer to "where are my notes now"; the hub knows the machine's system, and one line serves all three. |
| Every module with a page names `web_share`, so an App share can offer every `web` entry; a module without a page names none. | A person shares the app they use, and the share dialog says what a visitor holds in it ([../ui_behavior.md](../ui/ui_behavior.md), "The Clients page"). |
| VSCodium, code-server, VS Code, Codeg, CloudCLI, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA, Hermes WebUI, AstrBot, SiYuan and ComfyUI name `{guest_login: run_account}`. | Each has one user, the account it runs as, and signs every browser in as that user, a visitor's as the owner's; the visitor can do whatever the app lets that account do until the share ends. ComfyUI has no user at all, and its forwarder signs every browser into its one workspace ([modules/comfyui.md](modules/comfyui.md), "The page"). |
| Ayakaleaf names `{guest_login: guest_account}` ([modules/ayakaleaf.md](modules/ayakaleaf.md), "The guest account"). | The app has accounts of its own and shares a project with an account, so a visitor works in what the owner shares with that account and sees nothing else. |
| Gitea names `{guest_login: app}`, and a declared app's `web` entry and a container's, declared or started by hand, are offered as they are, with `guest_login` `app`, and have no manifest. | Gitea has accounts and a login page of its own, and the hub holds no login of the others, so the visitor meets the app's own login page, the guard the person already set. |
| The loader refuses a `web_share` of another shape, and a `guest_login` outside the three. | A manifest decides what a visitor holds, so a wrong one fails the suite. |
| The loader refuses a `memory_mib` that is no whole number above 0, and one named by a manifest with no `container` entry. | The sum counts container modules alone, since their containers share the one Podman machine on Windows and macOS. |

`cc_switch.json` describes a tool and no module: it names `is_module: false`,
and `artifacts` alone in each platform entry, with no runner and no method.
The release builds its files, so it names no version and no digest: the
hub's build stamps both into `_version.py` as `HUB_BUILT_TOOLS`, and the
loader fills them in. A hub with no stamp holds no such tool, and a
platform whose file the stamp does not name is left out
([../third_party/cc_switch_headless.md](../third_party/cc_switch_headless.md), "How it ships").
The catalog leaves it out, and the agent takes it from the hub's cache for
the machine's AI tools ([ai_tools.md](ai_tools.md)).
It names no licence and no source address either: the client's package
carries cc-switch-headless, and the client's **About** card credits it from
the client's own pin.

## Install methods

| `method` | `params` | Where the bytes come from | What puts them on the machine | Modules |
| --- | --- | --- | --- | --- |
| `agent` | `{}` | the agent's own package | the agent's install | Terminal, Remote desktop, the SSH server |
| `builtin` | `{}` | the system itself | nothing; the runner checks that the software is there | the file share on Windows and macOS |
| `system` | `{version: "system", packages, pre_install, verify, uninstall: {packages, post_uninstall}}` | the system's package repositories | the system's package manager, run by the agent | the file share and Containers on Linux |
| `hub` | `{version, releases, artifacts, packages, verify, uninstall: {post_uninstall}}`, `verify` one command per component in a module of several components ("Components") | the publisher's release, fetched into the hub's cache | the agent, from the `package` stream | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA, SiYuan, Codex, Claude Code, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Desktop, ZCode, Containers on Windows and macOS |
| `container` | `{version, releases, artifacts, source_sets}`, `releases` and `source_sets` optional | the registries each image's `sources` name | the Containers module's Podman | Hermes WebUI ([modules/hermes_webui.md](modules/hermes_webui.md)), Ayakaleaf ([modules/ayakaleaf.md](modules/ayakaleaf.md)), AstrBot ([modules/astrbot.md](modules/astrbot.md)) |

`pre_install` is optional, for a system that needs a step before its package
manager installs, such as a repository to add. A `hub` entry's `packages` is
optional too: the system packages the program needs beside its artifacts,
such as Gitea's `git`, Ollama's `zstd` and OpenIDEA's GL libraries on Linux. The system's package manager installs them
before the artifacts, and an uninstall keeps them.

| | `agent` | `builtin` | `system` | `hub` | `container` |
| --- | --- | --- | --- | --- | --- |
| Present when | always | the runner's own check passes and the module's uninstalled mark does not stand | `verify` exits 0 | `verify` exits 0 | every image's digest is in the Containers module's Podman, as the agent reads it there |
| `running` means | the module's own rule ([modules/terminal.md](modules/terminal.md), [modules/remote_desktop.md](modules/remote_desktop.md)) | the system's server runs the module's configuration | the module's unit is active | the module's service or instances run; for a command line program, its copy is there and each enabled account's `PATH` put first | every container of the module runs |
| An uninstall removes | nothing: the four presses are refused `module_not_optional` | what the module's own page names, and writes the uninstalled mark; the system keeps its server | the named packages and the configuration the hub wrote | the module's files, its service definitions and the forwarder's records; for a command line program, its copy, its launcher, its record, and each account's line, `env.sh` and Windows entry ("What an uninstall removes") | the module's containers, their units, its network, and the images no other container uses |
| A failed install reports | `reinstall_failed`, from the agent's own install | nothing, since nothing is installed | `install_failed {detail}` with the package manager's output | `download_failed {file, sources}` or `module_fetch_too_large` from the cache, then `install_failed {detail}` or the module's own code | `download_failed {file, sources}` when no source serves an image |
| The version | the agent's | the system's | the system's, locked | the tested one or the machine's choice; the tested one, locked, where the entry names no `releases`, as ComfyUI's does | the tested tag or the machine's choice; the tested one, locked, where the entry names no `releases` |

Terminal, Remote desktop and the SSH server are in the agent's package on every system.
Their platform entries name the method `agent`, they are never in the Modules
page's picker, always a tab, and the four presses on them are refused
`module_not_optional` ([agent.md](../agent.md), "The kinds of module").

### The source chip and the kind chip

A module's tab shows two chips beside its state
([../ui_behavior.md](../ui/ui_behavior.md), "The machine page"), whose words are
in [../ui_text.md](../ui/ui_text.md), "The machine page's words".

| Rule | Reason |
| --- | --- |
| The source chip names who installs, updates and removes the module's software on the machine: Built-in (自带), the agent, which carries it; System (系统), the system, through its package manager or as part of itself; Upstream (外部源), the module's installer, from the publisher's release at the version the hub sets; Container (容器), the Containers module's Podman, which pulls the images. | Who manages the software decides what an update and an uninstall do to it, and who first pressed **Install** changes neither. |
| `agent` reads Built-in, `builtin` and `system` read System, `hub` reads Upstream, and `container` reads Container. A command line program reads Upstream, as every `hub` module does. The hub derives the word and the module row carries it as `source`. | The method of the machine's entry is what the hub knows of who places the software. A command line program always runs the module's copy ([../agent.md](../agent.md), "Parallel, never take over"). |
| A Samba or a Podman that was on a Linux machine before its module reads System, as the one the module installed does. | The system's package manager updates and removes a package whoever installed it. |
| The kind chip names how many copies of the module run and as whom. System service (系统服务): one runs for the whole system, as the module's own service account, as root or SYSTEM, or in containers. Account service (账户服务): one runs for each enabled account, as that account. Program (普通程序): none runs until a person runs it, as that person, and its tab holds no **Start** and no **Stop**. | A person reads from the kind whether the module runs once for the whole system or once for each account, and as whom. Who the software runs as decides whose files it reaches. |
| The hub's description table names each module's kind chip once, and the module row carries its word as `kind`: `system_service`, `account_service` or `program`. Which module reads which word is the one module table of [accounts.md](accounts.md), "Which modules serve which accounts". The modules the agent carries read their kind too, though their tab holds no **Start**, since the agent runs them. | No other field of the table names how a module runs. File share keeps a record for each enabled account and runs one SMB server for the whole system. The agent carries Terminal, one shell for each account, and Remote desktop, one for the whole system. |
| A module whose manifest says `is_data_forward_only` shows a third chip after the kind chip, Upgrade only (只能升级). The module row carries the flag as `is_data_forward_only`. | A person reads before opening the version dialog that the module goes to no older version. |
| A module a file of whose entry for the machine's platform has a `none:` digest shows a chip after it, No digest (无校验值). The hub derives the row's `is_digest_checked` from the digests, and no manifest names it. | A person reads before installing that nothing checks the bytes that reach the machine against the publisher's ("Artifacts"). |

## Artifacts

An artifact is one file a `hub` or `container` entry installs:
`{name, kind, digest, sources}`, with `file` where its sources name it,
`directory` where its kind needs one, and `member`, the folder a `dmg` holds
the program in, or the folder of a `zip` whose files the artifact places, as
the Visual C++ runtime of ComfyUI and of DeepSeek Harness does
([modules/comfyui.md](modules/comfyui.md), [modules/dsh.md](modules/dsh.md)).
The agent places the files directly in that folder, and none of its
sub-folders, under the artifact's `directory`; ComfyUI's runner places its
own beside its Python.
An artifact whose sources are an
ecosystem's names `source_set`, the set's name, in place of `sources`
("Source sets"), and a `uv_lock` names `source_sets`, the sets its lock's
files come from ("A Python environment").

Each kind belongs to one of eight classes, by how the agent places the
software it holds. Where each class lands on each system is
[module_template.md](module_template.md), "Disk layout".

| Class | Kinds | What the agent does with it | Used today by |
| --- | --- | --- | --- |
| archive (压缩包) | `tar_gz`, `zip` | unpacks it into the module's directory and seals it | VS Code, VSCodium on Linux and macOS and its web server, code-server, Codeg's server, OpenIDEA's server and front end, Ollama on Windows and macOS, SiYuan on Linux, Codex, Claude Code, OpenCode, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Kimi Code, the Node.js of CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Grok Build, MiniMax Code, Qoder CLI and Gemini CLI, Gitea's MinGit on Windows, ComfyUI's Python, uv, source and, on Windows, Visual C++ runtime, and DeepSeek Harness's pnpm and, on Windows, Visual C++ runtime |
| installer (安装包) | `msi`, `pkg`, `inno` | keeps it in the module's directory and has the system's installer install it, or runs an Inno Setup installer with no window | Containers: Podman and WSL on Windows, Podman on macOS; the desktop programs of VSCodium and OpenIDEA, and Grok Build Desktop, on Windows |
| disk image (磁盘映像) | `dmg`, `nsis` | copies the program out of it into the module's directory and seals it; nothing in it runs | SiYuan and ZCode on macOS and Windows, Grok Build Desktop and OpenIDEA's desktop program on macOS |
| machine image (虚拟机映像) | `tar_zst`, `raw_zst` | keeps it in the module's directory, and Podman builds its machine from it | Containers on Windows and macOS; Ollama's Linux archive is a `tar_zst` its module unpacks (below) |
| container image (容器镜像) | `image` | has the Containers module's Podman pull it from a registry | Hermes WebUI, Ayakaleaf, AstrBot |
| single program (单个程序文件) | `binary`, `appimage` | keeps the publisher's bytes as one program and makes it executable | Gitea; Grok Build Desktop, ZCode and OpenIDEA's desktop program on Linux |
| npm package (npm 包) | `npm` | installs it with npm, run as the account the module runs as | CloudCLI, DeepSeek Harness, CodeBuddy Code, Grok Build, MiniMax Code, Qoder CLI |
| Python environment (Python 环境) | `uv_lock` | installs the Python packages its lock names into a virtual environment with the module's own uv, each file checked against its hash | ComfyUI's environment and comfy-mcp's |

| Rule | Reason |
| --- | --- |
| A machine image and a container image are two classes. | A machine image is one file that comes down the `package` stream from the hub's cache into the module's directory, and Podman builds a machine from it; a container image Podman pulls itself from a registry into its own store, and the hub caches none. |
| A new class is added only when a new way of placing software on a machine appears, and a new kind joins the class whose way it shares. | A class fixes where its software lands, so a kind placed the way another is lands where that one does. |
| Ollama's runner unpacks its Linux artifact of kind `tar_zst` as an archive: the system's `zstd -dc`, which the entry's `packages` installs, writes the tar to Python's `tarfile`, and the tree lands under its `directory` with every archive's checks and seal ([modules/ollama.md](modules/ollama.md)). No other module unpacks a `tar_zst`. | Ollama publishes its Linux builds as `.tar.zst` alone, and the agent's Python reads no zstd. The kind keeps its name, so no second name means the same bytes. |
| On Windows a rename that moves an unpacked tree into its place, an install's or a version switch's, is tried again for a few seconds while another process holds a file in it. | Microsoft Defender scans the files just unpacked. Gemini CLI's install failed once with `WinError 32` on its rename of `.unpack_…\package` to `package`, and a second press worked. |

| `kind` | The file | What happens to it on the machine |
| --- | --- | --- |
| `tar_gz`, `zip` | an archive | unpacked under `agent/<module>/<directory>/` in the state root and sealed |
| `binary` | one program, as Gitea publishes it | kept as the publisher's bytes where [module_template.md](module_template.md), "Disk layout", puts a single program, and made executable |
| `appimage` | a Linux program packed as an AppImage of type 2, such as an Electron app's | kept as the publisher's bytes in the module's directory under the name its runner gives, such as `zcode/ZCode.AppImage`, readable and executable by every account; nothing runs it to unpack it |
| `msi` | a Windows Installer package | kept under `agent/<module>/<directory>/`, then installed with `installers.install_msi` |
| `pkg` | a macOS installer package | kept under `agent/<module>/<directory>/`, then installed with `installers.install_pkg` |
| `inno` | a Windows installer made with Inno Setup | kept under `agent/<module>/<directory>/`, then run with `installers.install_inno` |
| `tar_zst` | a zstd-compressed tar, such as Podman's machine image for WSL | kept under `agent/<module>/<directory>/`, its path given to the module's program; Ollama's archive unpacked under `agent/ollama/<directory>/` by its runner and sealed |
| `raw_zst` | a zstd-compressed disk image, such as Podman's machine image for applehv | kept under `agent/<module>/<directory>/`, its path given to the module's program |
| `dmg` | a macOS disk image, such as SiYuan's desktop build | attached with `hdiutil attach -nobrowse -readonly` at a temporary mount point; the folder `member` names is copied with `ditto` to `agent/<module>/<directory>/` and sealed, and the image is detached |
| `nsis` | a Windows installer made with NSIS that holds a 7z archive stored whole, such as SiYuan's | the 7z archive found inside the installer by its signature and read by the agent's own reader with Python's `lzma`, its files unpacked under `agent/<module>/<directory>/` and sealed; nothing in the installer runs |
| `image` | a container image, its `sources` image references with no tag | pulled by the Containers module's Podman |
| `npm` | an npm package, named by `package`, its `source_set` the `npm` set | installed by npm, run as the account the module runs as, where [module_template.md](module_template.md), "Disk layout", puts a runtime environment of the module's kind |
| `uv_lock` | a lock of Python packages in the requirements format, every file of each version with its hash and each package's index in a `# from` line, which the hub keeps beside the manifest | installed by the module's uv into a virtual environment, where [module_template.md](module_template.md), "Disk layout", puts a runtime environment of the module's kind, each file fetched from the first ranked source of the set its index belongs to ("A Python environment") |

| Rule | Reason |
| --- | --- |
| A digest is `sha256:<hex>`, and the digest of an artifact from the `npm` set, an `npm` artifact or an npm package's tarball of kind `tar_gz`, is npm's `integrity` as the registry gives it, `sha512-<base64>`. The hub's cache checks a tarball's integrity itself, and names the file by the hex of the digest's bytes. | The digest pins the bytes on every source; npm publishes no sha256 of a tarball, and every npm registry serves a published tarball under the integrity the publisher's upload fixed. |
| A file artifact of any kind can name a SHA-512 in the same form, `sha512-<base64>`, and the cache and the agent check it as they check npm's integrity. | electron-builder's `latest.yml` names each file of a release by its SHA-512 in base64 and no sha256: ZCode publishes its builds so. |
| A file whose publisher names no digest has the digest `none:<hex>`, the hex the SHA-256 of the file's address. It names the file in the cache and in the `package` stream, and checks none of its bytes: the cache keeps what the source serves once its head is the kind's, and the agent takes the bytes the stream brought whole. | A publisher's digest is checked where one exists, and software whose publisher names none installs without one. The Grok Build desktop app's download links and update feed name no hash. The address names the build, since each build of it has an address of its own. |
| The digest is the publisher's: the sha256 file it publishes, the `digest` GitHub's API gives a release asset, Microsoft's `sha256hash`, an OCI manifest digest, npm's `integrity`, the `sha512` of electron-builder's `latest.yml`, PyPI's sha256 of a file, or the tree of a tag's commit. A mirror serves bytes and names no digest. | A mirror that names its own digest can serve anything. |
| An archive of a tag that a repository's host makes on request, ComfyUI's source, has the tree hash of the tag's commit as its digest, `git-tree:<hex>`, the SHA-1 git computes over the tree. The hub's cache computes it over the archive's files before it keeps the file, names the file by it, and the agent computes it again over the archive's members before it unpacks any of them. A file of the archive the tree lacks, or a mode git does not record, fails the check. | The host can compress the archive again and change its bytes, and the commit's tree is the same in every copy of the repository. Windows keeps no execute bit to read back from an unpacked file, and the members' own modes are what git records. It is the publisher's own object id. In the lab a script of 40 lines of the standard library computed ComfyUI 0.46.0's tree from GitHub's archive in 0.4 seconds ([modules/comfyui.md](modules/comfyui.md), "The Python environment"). |
| A `uv_lock`'s digest is the sha256 of the lock, a file of the hub's own package; each file the lock names carries its publisher's hash. | The lock is Neutrino's, and the hashes in it pin the publisher's bytes on every source. |
| Every text file of the repository is checked out with LF on every system, by `.gitattributes`, and a binary file is never converted. | A lock checked out with CRLF on Windows no longer hashes to its digest, and an agent refused it `module_artifact_unknown` from a hub built there. |
| The cache checks the head of each file before it keeps it: `msi` and `pkg` by the magic bytes it checks for the agent's own packages, `binary` by the ELF, Mach-O or PE header, the two zstd kinds by `28 b5 2f fd`, `nsis` and `inno` by the PE header, `appimage` by the ELF header with `AI` and 2 at byte 8, and `dmg` by `koly` at the start of its last 512 bytes. | A source that answers with an error page passes no head check. An AppImage of type 2 marks the padding of its ELF header so, and a plain ELF program is no AppImage. |
| The agent runs an `inno` installer as `<installer> /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /ALLUSERS /LOG=<log>`, the log beside the installer, then the module's own arguments, such as `/MERGETASKS=!runcode`, and waits for it. Its uninstall runs the uninstaller the machine's uninstall key `<app id>_is1` names, in the registry's 64-bit view or else its 32-bit one, or the `unins000.exe` in the app's folder, with `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART`, and fails when the key is still there afterwards. The key's `DisplayVersion` is the version installed. | Inno Setup installs for the whole machine where the installer asks for administrator rights or allows `/ALLUSERS`, and records the install under that key. A build of VS Code started from its silent install launches the app unless its task `runcode` is turned off, and SYSTEM would start a window nobody sees. |
| An `appimage` is never run to unpack it. Whatever starts it, a desktop entry or a launcher, sets `APPIMAGE_EXTRACT_AND_RUN=1`. | The AppImage then unpacks itself into a temporary folder at each start and runs from there, so it starts on a system with no FUSE, a little slower each time. A `verify` of an AppImage tests the file and runs nothing of it, and its shortcut's icon is read out of its image ([module_template.md](module_template.md), "Shortcuts"). |
| An app bundle, a folder named `<name>.app`, keeps its name: a `dmg` whose `member` is one is copied whole to `<directory>/<name>.app`, as Grok Build Desktop's, ZCode's and OpenIDEA's are, and an archive whose one top directory is one is unpacked with it, as the zips of VS Code and VSCodium hold `Visual Studio Code.app` and `VSCodium.app`. A `member` may hold spaces, as `Grok Build.app` does. | macOS opens a folder as an app only when its name ends in `.app`, and a shortcut to it links the bundle. The name is the publisher's. |
| An archive whose members all sit under one top directory that is no app bundle is unpacked without it, so its files sit directly under `<directory>`. | A path in `verify` and in a service definition stays the same for every version. |
| The unpack is owned by the agent's own account, root or SYSTEM, readable and executable by every account, writable by none, and on no `PATH`. A command line program's launcher folder, `bin/` beside its unpack, is the one folder named on a `PATH`: at the front of each enabled account's `PATH` and of Neutrino's own sessions' ([module_template.md](module_template.md), "The launcher and the account's `PATH`"). | Every account runs the program, and none can change it. A person runs a command line program by its name. |
| A tarball's relative link is judged from the link's own folder, and one whose target lands outside the unpack is refused. | Python 3.10.12, Ubuntu 22.04's, judged it from the archive's top and refused python-build-standalone's `share/terminfo` links, which stay inside it. |
| Each member of a `zip` keeps the permission bits its entry names, less the setuid, setgid and sticky bits, as a tarball's members do; the seal then takes every write bit away. | VS Code's CLI for macOS comes as a zip whose `code` is 0755. Unpacked without its bits it read `-r--r--r--`, and VS Code did not start. |
| The recipe the state holds for a `hub` entry drops each artifact's `sources`, and the `source_set` of an archive the hub's cache fetches, since the bytes come down the `package` stream. A `container` or an `npm` artifact keeps its `sources` or its `source_set`, and a `uv_lock` its `source_sets`, since the machine fetches their files, and the state's `source_sets` section holds each set a recipe names. A `uv_lock`'s lock itself comes down the `package` stream. | The agent fetches only what the hub cannot send. |

A runtime a module needs, Node.js among them, is one of its artifacts,
pinned in its own manifest. Two modules that need the same runtime each hold
it. A program a person also runs from a shell by its name, such as Codex,
Claude Code or OpenCode, is a module of its own, a command line program, or,
as CodeBuddy Code and Kimi Code with their pages, a program run as an account that puts its
command on the account's `PATH` too, and a module
whose own packages carry a copy of it, as the Agent SDK in CloudCLI's and
Codeg's npm packages carries Claude Code, runs that copy.

A module of every kind can install a runtime environment with npm. The
module's kind ("The source chip and the kind chip") decides who installs it,
and [module_template.md](module_template.md), "Disk layout", names where it
lands.

| Kind | How the npm package reaches the machine | Used today by |
| --- | --- | --- |
| System service | an `npm` artifact, installed by npm run as the module's service account | no module |
| Account service | an `npm` artifact, installed by npm run as each enabled account, or the program's own npm run as the account | CloudCLI, DeepSeek Harness, CodeBuddy Code, and Codeg's adapters |
| Program, and a tool a module's service runs | a `tar_gz` artifact on the `npm` set: the hub's cache fetches the package's tarball, and the agent unpacks it into the module's directory and seals it, with no npm run | Codex, Claude Code, OpenCode, Copilot CLI, Gemini CLI, and the pnpm DeepSeek Harness's service runs |
| Program whose package runs an install script | an `npm` artifact, installed by npm run as each enabled account with the module's own Node.js, as an account service's | Grok Build, MiniMax Code, Qoder CLI ([modules/grok_build.md](modules/grok_build.md)) |

| Rule | Reason |
| --- | --- |
| npm runs as the account the module runs as, never as root. A Program's package is unpacked by the agent, as every archive is. | A program writes in its environment as it runs, as Codeg's npm writes its adapters, and it writes only where its own account can. A Program is one copy that every account runs and none can change. |
| A Program whose package makes its program in an install script is installed by npm as each enabled account, into that account's own prefix. | The agent is pure standard library and runs no Node.js: Grok Build's script unpacks a Brotli file, and MiniMax Code's fetches and checks a native binary. npm never runs as root, so the copy is the account's. |

### A Python environment

A Python environment is a virtual environment of a module's own Python,
made with the module's own uv from one `uv_lock` artifact. The module
carries the Python and uv as archives pinned in its own manifest, two
modules that need them each hold their own, and the lock names every
package with every file's hash. A module of every kind can install one,
and [module_template.md](module_template.md), "Disk layout", names where it
lands.

| Kind | How the environment reaches the machine | Used today by |
| --- | --- | --- |
| System service | uv, run as the module's service account, makes the environment and installs the lock | ComfyUI's `venv` ([modules/comfyui.md](modules/comfyui.md)) |
| Account service | uv, run as each enabled account | no module |
| Program, and a program a person runs that a System service carries | uv, run as root with wheels alone, then the environment sealed | comfy-mcp in ComfyUI's `mcp` |

| Rule | Reason |
| --- | --- |
| The environment is made with no seed, `uv venv --python <module's python> <folder>`, and every package, pip among them, comes from the lock. | `uv venv --seed` fetches pip from the default index at no pinned version and with no hash. |
| uv runs with `UV_PYTHON_DOWNLOADS=never`, `UV_NO_CONFIG=1`, and `UV_CACHE_DIR` the `uv_cache/` beside the environment. | uv then runs the module's Python alone and reads no configuration of an account's or of the system's. In the lab it fetched no Python. |
| The lock installs in one part per source set its `# from` lines name, each with `uv pip install --require-hashes --no-deps --index-url <source>`, `<source>` the set's first ranked source, then `uv pip check`. `uv pip sync` never runs. | In the lab uv refused a file whose hash differed and a line with no hash. `sync` removes every package the lock does not name, the packages a program installed into its own environment among them. |
| uv run as root installs wheels alone, with `--no-build`. | A wheel runs no code of its package at its install, and the build of a source distribution runs its code as root. |
| A lock is compiled ahead, one per platform and per build where the module names builds, with `uv pip compile --generate-hashes --emit-index-annotation --exclude-newer <date>`, and sits beside the manifest as `data/manifests/<module>/<version>/<name>.txt`. The hub sends it down the `package` stream as it sends an archive. | A lock made ahead pins every file published by its date, and the machine runs no resolver. |
| The hub's cache holds none of the files a lock names: the machine's uv fetches each from the ranked source of its set. | One PyTorch build is up to 6.2 GB, past the cache's 2 GiB a file, and an environment is about a hundred files. |
| A source that lacks one file of a lock fails the install, and the install runs again on the next ranked source ("Choosing a source"). | In the lab Tsinghua's PyPI mirror lacked `comfyui-workflow-templates-media-assets-02`. |
| On Windows uv runs with `UV_STACK_SIZE=16777216`, its output to a file. | In the lab uv crashed with `0xC0000409` as LOCAL SERVICE with the default stack and through PowerShell's own redirect of its output ([modules/comfyui.md](modules/comfyui.md), "The Python environment"). |

## Sources

| Rule | Reason |
| --- | --- |
| Every address that serves the same bytes is in the one `sources` list of its download, or in the one source set of its ecosystem, which the download names ("Source sets"). No key names a country's or an edition's address. | The digest makes every source equal, so the fastest one serves. |
| A source names a file as `{file}`, the artifact's `file` with `{version}` filled in. | One template lists the same file on the publisher and on every mirror. |
| `{release}` names each release site the hub's build stamped, at the release the hub came from: GitHub for an `intl` hub, CNB for a `cn` hub ([../../agent_work_rule/release.md](../../agent_work_rule/release.md), "Release sites"). A checkout has no stamp, so `{release}` names no source there. | The project's own release has one address per site, each site holds one edition's hub and agent files, and the hub learns its edition's sites only from its build. |
| A `hub` artifact names `source_set` in place of `sources` when its file is a package of an ecosystem with a set: the hub's cache reads the artifact's `file` under each of the set's sources, the first source first. Claude Code's, Codex's, OpenCode's, Copilot CLI's and Gemini CLI's tarballs and DeepSeek Harness's pnpm name the `npm` set ([modules/claude_code.md](modules/claude_code.md), [modules/codex.md](modules/codex.md), [modules/opencode.md](modules/opencode.md), [modules/copilot_cli.md](modules/copilot_cli.md), [modules/gemini_cli.md](modules/gemini_cli.md), [modules/dsh.md](modules/dsh.md)). | Every npm registry serves a published tarball at the same path, so the set's one list of registries, mirrors in mainland China among them, serves the module too. |
| No Claude Code artifact names `{release}`, and no release of Neutrino's carries Claude Code's files. | Claude Code is Anthropic's proprietary software, and its module's installer fetches it only from the npm registries, which serve the package Anthropic publishes. |
| No Copilot CLI or Antigravity CLI artifact names `{release}` either, and no release of Neutrino's carries their files. | Copilot CLI is GitHub's proprietary software and Antigravity CLI Google's, and their modules fetch each from its publisher's own channel, the npm registries and Google's GitHub release. |
| No Grok Build Desktop or ZCode artifact names `{release}`, and no release of Neutrino's carries their files. | Grok Build Desktop is xAI's proprietary software and ZCode Z.ai's, and their modules fetch each from its publisher's own download address. |
| The Containers module's docker.io mirrors stay the person's ordered list, which Podman applies under any `docker.io` source. | They are the person's configuration, and Podman already tries them in order. |

| Download | Fetched by | Its sources |
| --- | --- | --- |
| a `hub` artifact | the hub's cache | the publisher's address first, then each mirror that serves the same file, such as the TUNA mirror of VSCodium and npmmirror's copy of Node.js; `{release}` last, where the project's release holds the file |
| Codeg's archives | the hub's cache | Codeg's GitHub release, the one address that serves them |
| Ollama's archives | the hub's cache | Ollama's GitHub release, then SourceForge's `ollama.mirror` project, which holds the same files ([modules/ollama.md](modules/ollama.md)) |
| Claude Code's, Codex's, OpenCode's, Copilot CLI's and Gemini CLI's tarballs, and DeepSeek Harness's pnpm | the hub's cache | the `npm` set: registry.npmjs.org, npmmirror and Tencent's mirror ([modules/claude_code.md](modules/claude_code.md), [modules/codex.md](modules/codex.md), [modules/opencode.md](modules/opencode.md), [modules/copilot_cli.md](modules/copilot_cli.md), [modules/gemini_cli.md](modules/gemini_cli.md), [modules/dsh.md](modules/dsh.md)) |
| pi's and Antigravity CLI's archives | the hub's cache | each publisher's GitHub release, the one address that serves them ([modules/pi.md](modules/pi.md), [modules/agy.md](modules/agy.md)) |
| Kimi Code's archives | the hub's cache | Kimi Code's GitHub release, then the publisher's own `https://code.kimi.com/kimi-code/binaries/{version}/{file}` ([modules/kimi_code.md](modules/kimi_code.md)) |
| Grok Build Desktop's builds | the hub's cache | the address a download link of the version's line leads to, `https://downloads.cursor.com/production/<commit>/…`, the one address that serves them ([modules/grok_build_desktop.md](modules/grok_build_desktop.md)) |
| ZCode's builds | the hub's cache | Z.ai's CDN, `https://cdn-zcode.z.ai/zcode/electron/releases/{version}/<folder>/{file}`, the one address that serves them ([modules/zcode.md](modules/zcode.md)) |
| SiYuan's desktop builds | the hub's cache | SiYuan's GitHub release, then the publisher's own `https://release.liuyun.io/siyuan/{file}` ([modules/siyuan.md](modules/siyuan.md)) |
| Gitea's MinGit on Windows | the hub's cache | Git for Windows' GitHub release, then npmmirror's copy ([modules/gitea.md](modules/gitea.md)) |
| VS Code's CLI | the hub's cache | Microsoft's address alone, a list of one |
| Podman, its machine image and WSL | the hub's cache | each publisher's GitHub release |
| cc-switch-headless | the hub's cache | `{release}`, whose release built it ([../third_party/cc_switch_headless.md](../third_party/cc_switch_headless.md), "How it ships") |
| another platform's agent package | the hub's agent cache | `{release}` ([../agent.md](../agent.md), "The agent's packages come from the hub") |
| a container image | the agent, for Podman to pull | each image reference the artifact names, the publisher's registry first |
| CloudCLI's, DeepSeek Harness's, CodeBuddy Code's, Grok Build's, MiniMax Code's and Qoder CLI's npm packages | the agent, for npm to install | the `npm` set |
| the packages a container's own tools fetch | the agent, into the container's environment | each set the module lists: Hermes WebUI's `pypi` |
| ComfyUI's Python and uv | the hub's cache | python-build-standalone's and Astral's GitHub releases, each its one address ([modules/comfyui.md](modules/comfyui.md)) |
| ComfyUI's source | the hub's cache | GitHub's archive of the tag on `codeload.github.com` |
| ComfyUI's and DeepSeek Harness's Visual C++ runtime on Windows | the hub's cache | the wheel's address on PyPI's file host, `files.pythonhosted.org` |
| the files of a Python environment's lock | the agent, for uv to install | the `pytorch` set for the files of PyTorch's own index, the `pypi` set for the rest ("A Python environment") |
| the TeX packages Ayakaleaf's first start adds | the agent, for `tlmgr` in the app's container | the `ctan` set, its first ranked source on `tlmgr`'s command line ([modules/ayakaleaf.md](modules/ayakaleaf.md), "The first start") |
| the Python packages AstrBot's plugins require | the agent, into `pypi_index_url` of AstrBot's settings file before its first start, for the pip AstrBot runs | the `pypi` set, its first ranked source ([modules/astrbot.md](modules/astrbot.md), "Plugin requirements") |
| better-sqlite3's prebuilt binary | the agent, for prebuild-install to fetch | its GitHub releases, then npmmirror's copy ([modules/cloudcli.md](modules/cloudcli.md), [modules/minimax_code.md](modules/minimax_code.md)) |
| a module's version list | the hub, once a day, and while a module holds no list a minute after the last read, the wait doubling up to an hour | the publisher's API ("Module versions") |
| the hub's own update | the hub | its edition's release sites ([../architecture.md](../general/architecture.md), "The hub updates itself outside its own process") |
| a package an install script installs | the install script | its edition's release sites for a hub or an agent, and every release site for a client ([../../agent_work_rule/release.md](../../agent_work_rule/release.md), "Install scripts") |
| a client's own update | the desktop client or the Android app | every release site, GitHub and CNB ([../client.md](../client.md), "The Settings page") |

Codeg installs the coding agents it runs with `--registry
https://registry.npmjs.org` fixed in its own command line, and npm reads that
before any setting, and a copy of OpenCode, when a person installs one in
its **Agent Settings**, from OpenCode's GitHub release. Those are the
downloads whose source the hub does not choose
([modules/codeg.md](modules/codeg.md)).

## Source sets

A source set is the one list of addresses that serve one software
ecosystem's packages, such as PyPI's, for the whole system.
`hub/neutrino_hub/data/source_sets.json` defines each set once, by its name:

```json
{
  "pypi": {
    "probe": "/numpy/",
    "sources": ["https://pypi.org/simple", "https://pypi.tuna.tsinghua.edu.cn/simple", "https://mirrors.aliyun.com/pypi/simple", "https://mirrors.cloud.tencent.com/pypi/simple"],
    "variables": ["PIP_INDEX_URL", "UV_DEFAULT_INDEX", "UV_INDEX_URL"]
  },
  "npm": {
    "probe": "/npm/-/npm-10.9.2.tgz",
    "latency_probes": ["/wrappy", "/once", "/inherits"],
    "sources": ["https://registry.npmjs.org", "https://registry.npmmirror.com", "https://mirrors.cloud.tencent.com/npm"],
    "variables": ["npm_config_registry", "YARN_NPM_REGISTRY_SERVER", "BUN_CONFIG_REGISTRY"]
  },
  "huggingface": {
    "probe": "/openai-community/gpt2/resolve/607a30d783dfa663caf39e06633721c8d4cfcd7e/tokenizer.json", "_probe_scan": "scan: allow",
    "sources": ["https://huggingface.co", "https://hf-mirror.com"],
    "variables": ["HF_ENDPOINT"]
  },
  "ctan": {
    "probe": "/systems/texlive/tlnet/tlpkg/texlive.tlpdb.xz",
    "sources": ["https://mirror.ctan.org", "https://mirrors.mit.edu/CTAN", "https://mirrors.tuna.tsinghua.edu.cn/CTAN", "https://mirrors.ustc.edu.cn/CTAN", "https://mirrors.aliyun.com/CTAN", "https://mirrors.cloud.tencent.com/CTAN", "https://mirrors.sjtug.sjtu.edu.cn/ctan", "https://mirror.nju.edu.cn/CTAN"],
    "variables": []
  },
  "pytorch": {
    "probe": "/cpu/torch/",
    "sources": ["https://download.pytorch.org/whl", "https://mirror.sjtu.edu.cn/pytorch-wheels", "https://mirror.nju.edu.cn/pytorch/whl"],
    "variables": []
  }
}
```

| Key | Holds |
| --- | --- |
| `probe` | the path of the file a probe reads under each source ("The file a probe reads") |
| `latency_probes` | optional: the paths of the small documents whose mean time to the first byte is a source's latency ("Choosing a source"); without it the latency is the probe's own first byte |
| `sources` | the addresses, the publisher's first |
| `variables` | the environment variables the ecosystem's tools read the address from: pip and uv for `pypi`; npm, pnpm and Yarn 1 (`npm_config_registry`), Yarn 2 and later, and Bun for `npm`; the Hugging Face libraries for `huggingface`; none for `ctan` and `pytorch`, since `tlmgr` reads its repository and the agent gives uv its index on the command line |

| Rule | Reason |
| --- | --- |
| Each ecosystem has one set, and every download from it names the set: an artifact by `source_set`, a `container` entry by `source_sets`. | Two lists for one ecosystem drift apart, and a mirror added to one reaches half the modules. |
| An artifact that names a set probes as its kind says: CloudCLI's, DeepSeek Harness's, CodeBuddy Code's, Grok Build's, MiniMax Code's and Qoder CLI's npm artifacts name `npm` and probe their own package's document, and Claude Code's, Codex's, OpenCode's, Copilot CLI's and Gemini CLI's tarballs and DeepSeek Harness's pnpm, of kind `tar_gz`, probe the tarball itself as any `hub` artifact does. | The package being installed is the document or the file that has to be there. |
| A `container` entry lists the sets its containers use in `source_sets`, and the hub copies the list into each hub container of the module. | The tools inside a container fetch from the network at their start, and the container's environment is where they read the address. |
| Before the agent writes a hub container's environment file, it probes each set the container lists and writes every variable of the set, with the first ranked source, into the container's environment. | Which source is fastest depends on the machine's own network. |
| An environment value `{<set>}`, such as `{pypi}`, is the first ranked source of that set, for a variable the set does not list. The set is one the module lists. | A tool that reads a variable of its own gets the same choice. |
| An apply whose one change to a container's environment file is a set's value keeps the file as it is. | The value is in the container's environment, so a new value restarts the container, and a source ranked first today is no reason to restart a running page. |
| The hub sends the sets the machine's recipes name in the state's `source_sets` section, and the agent probes them; nothing remembers a past result. | Only the machine measures its own network, and a network changes. |
| The loader rejects a `source_set`, a `source_sets` item or a placeholder that names a set the file does not define, and a placeholder that names a set its module does not list. | A wrong name fails the suite, and the agent resolves only the sets the state sends. |
| A set exists for an ecosystem a module fetches from. Go's module proxy, crates.io, conda channels and Ollama's library have none. | A set no module names is a list nobody keeps true. |
| A set with no `variables` is ranked when a module's hook asks for it, and the hook gives the first ranked source to its tool on the tool's command line: Ayakaleaf's `tlmgr --repository`. | A tool that reads no variable for its address takes it where it reads it. |
| A tool that reads its address from its app's own settings file gets the first ranked source of the set there, written by the module's hook before the app's first start: AstrBot's `pypi_index_url`. | AstrBot runs pip with `-i` from that key, so the set's variables change nothing for it ([modules/astrbot.md](modules/astrbot.md), "Plugin requirements"). |
| The `pytorch` set names PyTorch's own index first, then the mirrors at SJTU and Nanjing. Under each source `/<build>/` is the index of one PyTorch build, such as `/cu132/`, and the agent gives uv the first ranked source with the build after it, `--index-url <source>/<build>`. | uv's `--torch-backend` reaches download.pytorch.org alone, so the install names each index itself. In the lab both mirrors served `cpu`, `cu130`, `cu132`, `rocm7.2` and `xpu` with the same sha256 for torch, triton, triton-rocm and triton-xpu, and a lock made against download.pytorch.org installed from each. |
| No other mirror of PyTorch's index is in the set. | Aliyun serves each build as a flat list of files with no hash, which uv reads only with `--no-index --find-links`, under a layout no other source of the set has. Tsinghua, USTC, Tencent, BFSU, ZJU and ISCAS answered 404, and Huawei an app's page. AMD's Windows index has no mirror and serves no hash ([modules/comfyui.md](modules/comfyui.md), "The PyTorch build"). |
| The `ctan` set's first source is CTAN's own redirector, then the MIT mirror and the mirrors at Tsinghua, USTC, Aliyun, Tencent, SJTU and Nanjing. Its sources can hold snapshots of TeX Live a day apart, and `tlmgr` checks every package it installs against the signed package database of the one source it reads. | In the lab the eight sources served two `texlive.tlpdb.sha512` a day apart, so no digest names the same bytes on every source, and the signature makes each source safe alone. |

better-sqlite3's prebuilt binary host serves that one package alone, so it
stays in CloudCLI's and MiniMax Code's artifacts as `hosts`, and
`hosts_probe` names the path a probe reads under each setting's hosts
([modules/cloudcli.md](modules/cloudcli.md), [modules/minimax_code.md](modules/minimax_code.md)).

## Choosing a source

One method chooses among the sources of every download:

| Rule | Reason |
| --- | --- |
| Every source is probed at once, and a probe waits at most 5 seconds for an answer. | 5 seconds bounds the wait on a source that never answers. |
| A probe reads 100 KB to 1 MiB of a real file. It asks for the file's first 1 MiB with a Range request, and the read stops 5 seconds after its first byte, the speed taken over what arrived. | A smaller read times the first packets: over CTAN's eight sources 144 B gave 5 and 6 different winners in two runs of 10, and 1 MiB gave 3, the two fastest of a 16 MiB read among them. The time limit bounds a slow line: eight sources sharing 200 KB/s end in 6 seconds, and 1 MiB from each takes 42. |
| A probe checks no digest, except an npm registry's. | The download, the pull or the tool checks the bytes it takes, and a probe's file is often another file. |
| Each source that answered gets two measures: its speed, from the probe's first byte to its last, and its latency, the time from the request to the probe's first byte. For a set that names `latency_probes`, the `npm` set, the latency is the mean time to the first byte of one request for each of those small documents, made one after another. | A large download waits on speed, and an install of many small files, such as npm's about 2000 fetches, waits on every answer. One small request answers by luck where a few seldom do. |
| Each measure is scored against the best source's: the speed score is the source's speed over the best speed, and the latency score the best latency over the source's latency. The total is half the one and half the other, and the source with the highest total ranks first; the download, the pull or the tool starts on it. The same rule ranks every list: a set's sources, npm registries, an image's registries, an npm setting's hosts and a `hub` artifact's sources. | In the lab one CloudCLI upgrade took 13.9 minutes on Tencent's npm mirror, which won on one document's speed and answers every request slowly; in another run the same install took 1870 s there against 95 s on registry.npmjs.org. |
| While a download has at least 30 seconds left at its speed now, the fetcher measures the other sources every 30 seconds. Each measure is a 1 MiB Range request at the current offset, to every source that has not failed. | A short download ends before a change pays back; 1 MiB per source every 30 seconds costs a few percent of the transfer. |
| A source takes over when its total is at least 1.5 times the current source's, the totals scored over each measured source's speed and first byte and over the current source's speed in the last 10 seconds and the latency of its last probe or measure. The download resumes there by a Range request at the current offset, and the next measure comes 30 seconds later. | A short probe measures low against a running transfer, and a smaller gap changes source on noise. |
| An install that a tool runs, npm, pip in a container, uv or `tlmgr`, keeps the source it started on until it ends; the next ranked source is tried only by a new install after one fails. | Each of its thousands of requests goes to the source it was told, and a change in the middle would leave half the files from each. |
| A source fails when it sends no byte for 20 seconds, answers with an error, or serves a file whose digest differs; the download resumes on the next ranked source by a Range request. The hub's last source left is tried over several connections before it fails ("A slow download"). A source that did not answer the probe in time has not failed, and the next measure asks it again. | The bytes are the same on every source, and a source slow to answer once can be the fastest later. |
| A source that answers a Range request with the whole file serves a download from its start alone, and is never moved to while a download runs. | It cannot resume at an offset. |
| A source that serves under 2 MB/s goes on over several connections ("A slow download"). | One connection to a far server can hold 10 to 90 KB/s on a line that takes many of them. |
| The digest is checked when the last byte arrives. A mismatch drops that source and fetches the file again from the next one. Where the bytes came over several connections or from an earlier start, the first mismatch fetches the file again and drops no source. | A source serving other bytes is wrong for this file alone. A damaged partial says nothing about the source. |
| When every source fails, the download fails `download_failed {file, sources}`, each source as `{source, reason, detail}`, `reason` being `unreachable`, `timeout`, `stalled`, `digest_mismatch`, `http_<status>` or `pull_failed`, and `detail` the tool's own last line where one exists. | A person reading the failure sees each address and why it failed. |
| Nothing remembers a past result: each download probes again. | A network changes, and a stored ranking outlives the network it measured. |
| Every ranking the agent makes writes one line to the agent's log: what it ranked, each source with its speed, its latency and its total, or with its failure's reason, and the source chosen, such as `source set pypi: https://pypi.org/simple 2.1 MB/s latency 180 ms total 1.00, https://mirrors.aliyun.com/pypi/simple timeout; chose https://pypi.org/simple`. | A slow install then shows in the log which source it used and what the others measured. |

What is probed differs by what the source serves:

| Source | The probe | What follows |
| --- | --- | --- |
| a file | a Range request for its first 1 MiB | the download, with the measures and the moves |
| a container image | a Range request for the first 1 MiB of its largest layer, which the registry's manifest for the image's digest and the manifest of its first Linux image name | Podman pulls `<source>@<digest>` from the first ranked; a pull that fails goes on to the next source. A source whose probe got no answer is pulled from after the ranked ones, in the artifact's order, and only a pull's own failure is listed in `download_failed` |
| an npm registry | a GET of the package's whole document, whose integrity it checks, then one GET of each of the `npm` set's `latency_probes` | npm runs with the first ranked as `--registry`; an install that fails runs again with the next |
| a source set a container lists | a Range request for the first 1 MiB of the set's `probe` file under each source | every variable of the set names the first ranked in the container's environment; the container's tools read it, and nothing moves later |
| a host an npm setting names | a Range request for the first 1 MiB of the setting's `hosts_probe` file under each host | the setting names the first ranked host; an install that fails on a native module runs again with the next |
| a version list or `latest.json` | a GET, which for a feed's version list waits up to 30 seconds for data at each wait | the fastest valid answer is read |

An image's probe can fail where its pull works, and Podman checks the
digest of every pull. On Windows the agent's probe verifies against the
roots the system has fetched so far, and a probe of docker.io failed
`CERTIFICATE_VERIFY_FAILED` while Podman in the machine pulled the image.

The hub's fetcher is `utils/source_fetch.py`, and it does all of this, with
`utils/range_fetch.py` for several connections, `utils/download_route.py` for
the ways to a source's bytes and `utils/partial_file.py` for a cut download.
The agent's is `modules/shared/source_fetch.py`, standard library only: it
probes and ranks, since the agent downloads no file itself and hands the
chosen source to Podman, to npm or to a container's environment.
`install.sh` and `install.ps1` choose among the release sites their own
way: a test of 3 seconds in all, ranked by speed alone, and a download over
16 connections below 2 MB/s
([../../agent_work_rule/release.md](../../agent_work_rule/release.md),
"Install scripts").

### A slow download

The hub's fetcher takes a slow source's file in ranges, over several
connections at once. A healthy source serves over one connection, and nothing
below happens.

| Rule | Reason |
| --- | --- |
| The ranges start at once when a probe under 2 MB/s ran out of time before its 1 MiB, or when the one connection of the last source left breaks, stalls or does not open. Otherwise the download starts over one connection, and the ranges start once it stayed under 2 MB/s for 3 seconds, its first 2 seconds left out. At least 1 MiB must be left, and the source must answer Range requests. | A whole probe says little: on a busy line that then served 6 MB/s over one connection, four probes of five measured 0.8 to 1.5 MB/s. |
| Four connections open first. Every 4 seconds the count doubles, up to 16, while the total speed grew by 5 percent since the last time. A step that raised nothing goes back, and the next try comes after 20 seconds. | More connections raise the total only until the line is full. |
| A connection stays open from one range to the next. | On a bad line a quarter to a half of new connections fail, and a TLS handshake takes 0.5 to 2.5 seconds. |
| A range is 8 seconds of one connection's usual speed, at least 256 KiB and at most 8 MiB, and no more than one connection's share of what is left. | A broken range costs little, and the last ranges end together. |
| A range that breaks goes on from its byte, on the address with the fewest connections. Each failure since an address last answered counts as two connections. | The bytes received are kept, and a dead address is tried seldom. |
| Every 8 seconds a connection under half of the usual speed is closed, and its range goes on the same way. Once a connection is idle this happens every 3 seconds. | One slow connection otherwise holds the end of the file. |
| A connection with no range left takes the second half of the range with the most bytes left, when that has 128 KiB or more. | All connections work until the last seconds. |
| A server that refuses with 401, 403 or a redirect is asked for its address again. Any other refusal counts against the source, and three in a row with no byte for 5 seconds fail it. | A signed address of a file server is valid for about an hour. |
| A source fails when no connection received a byte for 20 seconds. | The same limit as over one connection. |
| Where the environment names an HTTP proxy for the source, one connection serves. | The connections of a slow download open to addresses of their own, past the proxy. |

A GitHub release file has more ways than one. The fetcher uses them for a slow
download alone:

| What | Where it comes from |
| --- | --- |
| The file's signed address | The one the probe was redirected to. Without it, or once it is refused, `github.com` and `api.github.com` are asked at once, each through DNS and through the public hosts file's address, and the first answer is used. They are asked again for up to 60 seconds. |
| The file servers' addresses | DNS, the public hosts file, and the list `UTILS_GITHUB_FILE_ADDRESSES`, which is the list of `install.sh` and `install.ps1`. |

| Rule | Reason |
| --- | --- |
| The certificate is checked against the server's name, whichever address the connection opened to. | A wrong address then fails and serves nothing. |
| Only a public IPv4 address is read from the hosts file. | The file is a third party's. |
| A GitHub file whose probe reached nothing is tried after the ranked sources, over several connections. | `github.com` can be unreachable while its API and its file servers serve. |

### A cut download

| Rule | Reason |
| --- | --- |
| A checked download arrives in `.partial_<digest>` beside the file's place, with the record `.partial_<digest>.json`: the file's name, its size and the ranges held. The record is written every 2 seconds. | The next download of that digest in that directory goes on with it, after a failure, a restart of the panel or a power cut. |
| Both files have mode 0600 and lie in a directory the hub alone writes. They are opened without following a link, and a link or another account's file at the name is deleted. | A planted name must not lead a root process to another file. |
| Ranges are written in place, and the disk's free room is checked before the first byte. | The file needs its own size and no second copy. |
| The digest of the whole file is checked at the end, whatever the record says. | A record can name bytes a power cut took. |
| The record stays locked while a download runs. A second download of the same digest writes a temporary file of its own. | Two processes, such as the panel and `nhub update`, must not write one file. |
| A `none:` digest keeps no partial. | Nothing would tell a damaged file. |
| A partial is deleted when its file is placed, when the caller no longer wants its digest or its name, when the disk is full, and after 7 days. | An old partial takes room nobody uses. |

## The file a probe reads

Each list names its probe file once, in the data file that holds the list.

| List | The file | Its size | Why the path holds |
| --- | --- | --- | --- |
| `pypi` | `/numpy/` | 1.3 to 2.4 MB | An index page is the one kind of file all four sources serve under `/simple`: pypi.org keeps the packages on another host. This page grows with each release. |
| `npm` | `/npm/-/npm-10.9.2.tgz` | 2.7 MB | A published version's tarball does not change. |
| `npm`'s `latency_probes` | `/wrappy`, `/once`, `/inherits` | 7 to 16 KB each | Each is the document of a small package that changes seldom, and every npm registry serves it at that path. |
| `huggingface` | `/openai-community/gpt2/resolve/607a30d783dfa663caf39e06633721c8d4cfcd7e/tokenizer.json` | 1.4 MB | A file at a commit does not change. | <!-- scan: allow -->
| `ctan` | `/systems/texlive/tlnet/tlpkg/texlive.tlpdb.xz` | 2.8 MB | The bytes change each day and the path does not: `tlmgr` reads this package database from the repository first. |
| `pytorch` | `/cpu/torch/` | the page's; it grows with each release | The CPU build's index page of torch is a page every source of the set serves under the same path, and uv reads such a page first. |
| better-sqlite3's hosts | `/v12.6.2/better-sqlite3-v12.6.2-node-v127-linux-x64.tar.gz` for CloudCLI, `/v12.11.1/better-sqlite3-v12.11.1-node-v137-linux-x64.tar.gz` for MiniMax Code | 1.1 MB | A release's file does not change. |
| an image's registries | its largest layer, by its digest | the layer's | The digest names the bytes, and the layer goes only with the image. |
| CloudCLI's, DeepSeek Harness's, CodeBuddy Code's, Grok Build's, MiniMax Code's and Qoder CLI's registries | the package's document | 220 to 296 KB for CloudCLI | The install needs this document, and the probe checks its integrity. |
| a `hub` artifact | the artifact | the artifact's | The download takes this file. |
| Claude Code's, Codex's, OpenCode's, Copilot CLI's and Gemini CLI's tarballs and DeepSeek Harness's pnpm on the `npm` set | the tarball, `@anthropic-ai/claude-code-<platform>/-/claude-code-<platform>-{version}.tgz`, `@openai/codex/-/codex-{version}-<platform>.tgz`, `@opencode/cli-<platform>/-/cli-<platform>-{version}.tgz`, `@github/copilot-<platform>/-/copilot-<platform>-{version}.tgz`, `@google/gemini-cli/-/gemini-cli-{version}.tgz` and `pnpm/-/pnpm-11.28.5.tgz` | 127 MiB, 164 MiB, 124.1 MiB, 170 MiB and 20 MiB for linux-x64, and 5.5 MiB for pnpm on every platform | A published version's tarball does not change, and the download takes this file. |

| Rule | Reason |
| --- | --- |
| A source that no longer serves the file fails its probe, and is tried after the ranked sources. A file gone from every source leaves the list in its own order, the publisher's first, and the install goes on. An npm registry is the exception: when none names the integrity, the install fails `download_failed`. | A probe orders the sources, and the digest of what they serve decides the rest. |
| A hub test pins each name, the sets' in `test_source_sets.py` and the hosts' in `test_manifests.py`. No test reads the file upstream. | A name changes only together with its test, and a suite that needs the network fails for reasons of its own. |
| An image's probe reads a layer, and a registry that serves the manifest and no layer is left unranked. | From one host, `ghcr.m.daocloud.io` served every manifest and answered 503 for every layer, and `ghcr.nju.edu.cn` won 7 of 10 rankings on a 1.6 KB manifest while it reads a layer at a tenth of `ghcr.io`'s speed. |
| A list of one image source is not probed. | One source has no order to find. |
| A registry's token goes to the address asked and to no address it redirects to. | A registry redirects a layer to a storage host, a party the token is not for. |

## From the hub's cache

The hub's cache and the agent install a `hub` entry in steps, each with one
owner:

1. The cache fetches each artifact of the version the state names into the
   module cache, with the method of "Choosing a source", and writes
   `hub: fetching <file> from <host>` into the module's output.
1. The cache checks the digest and the head, keeps no file that differs, and
   refuses a file larger than 2 GiB with `module_fetch_too_large`.
1. The agent opens `package {module, artifact, digest}` for each artifact,
   and the hub streams the cached file with that digest down
   ([transport.md](../transport.md), "The stream layer"), writing `hub:
   sending <title>, <sent> / <total> MB to <device>` into the module's output
   as it goes, `<device>` the machine's name in the panel.
1. The agent installs each artifact as its kind says, each in one step
   `artifact {name}`, and the system packages the entry names before them in
   one step `packages` ([../agent.md](../agent.md), "The steps").
1. The agent runs the entry's `verify` command; its success is `installed`.

| Rule | Reason |
| --- | --- |
| The cache names each file by its digest, and keeps every file of a version some machine names, with cc-switch-headless's stamped files. It deletes the other files after it places a new one. | Two machines can run two versions of one module at once. |
| A machine names a module's version while its `modules.json` names the module with a `want` other than a settled `absent`: its chosen `version`, or the tested one while that is empty. | A machine that chose nothing follows the tested version. |
| On Windows `cmd.exe` runs `verify`, which is the program's quoted path with `--version`, such as `"%ProgramData%\Neutrino\agent\state\vscode\code.exe" --version`. | It fails when the file is missing. |
| On Linux, where SELinux is enforcing or permissive, the agent labels each module's unpack `bin_t` with `chcon -R -t bin_t` right after the unpack and at every apply of the module; the unpack of an artifact that names no directory is the module's directory. Where SELinux is disabled or absent, nothing is labelled. | The unpack under `/var/lib/neutrino/agent` is labelled `var_lib_t`, which systemd does not run: on Rocky 9 code-server, Codeg and VS Code exited 203/EXEC. A relabel of the whole system puts `var_lib_t` back, and the next apply undoes it. |
| The `verify` of a module installed from an `msi`, a `pkg` or an `inno` installer names the program where that installer puts it. | The installer chooses the place. |
| The `verify` of a desktop program with no launcher tests that its file is there, `test -x` or `test -f` on Linux and macOS and `if exist` on Windows, and runs nothing of it ([modules/zcode.md](modules/zcode.md), [modules/grok_build_desktop.md](modules/grok_build_desktop.md)). | An app with a window, run as root or SYSTEM, can open a window or write in the agent's home, and an Electron app prints no version without starting. |
| Containers on Windows and macOS uninstalls Podman only where the module installed it. Its install writes the mark `package_mark` in the module's directory before it hands Podman's msi or pkg to the system's installer, when Podman's program was not on the computer, and runs no installer on a Podman with no such mark. With no such mark the Podman is the person's: its uninstall leaves Podman installed, and the module reads `absent` through the uninstalled mark `uninstalled/podman`, whatever `verify` finds, until the next install's `verify` ([modules/containers.md](modules/containers.md), "A person's Podman and the module's"). | A Podman on the computer before the module is the person's, as a Samba is ("From the system's packages"). |

## A file the hub makes

A made file is a tarball the hub's cache makes from another file of the same
version, for software whose publisher ships the files a machine needs only
inside a larger file, or in a form the agent does not unpack. OpenIDEA's two
files of its web service are the made files ([modules/openidea.md](modules/openidea.md)):
its front end, which Tauri builds into the desktop program of OpenIDEA's
Linux deb and no release asset holds alone, and its server, a program
gzipped alone. The agent
receives an ordinary `tar_gz` down the `package` stream, and nothing on the
machine knows the file was made.

A made artifact is `{name, kind, directory, digest, recipe, from}`:

| Key | Holds |
| --- | --- |
| `kind` | `tar_gz` |
| `directory` | the folder the agent unpacks it into, as for any archive |
| `digest` | `git-tree:<hex>`, the tree of the tested version's made file |
| `recipe` | the name of the hub's function that makes it, `openidea_frontend` or `openidea_server` |
| `component` | the component it belongs to, in a module of several components |
| `from` | the upstream file of the same version, `{file, digest, sources}`, its digest the publisher's |

| Rule | Reason |
| --- | --- |
| The cache fetches the upstream file with the method of "Choosing a source" into a folder of its own under the cache, checks the publisher's digest, names it as the manifest's `file` names it, runs the recipe on it, and keeps the tarball under the git tree of its files. The upstream file is deleted once the recipe ends. | The machine receives only what it installs. OpenIDEA's deb is 95 to 127 MB, and its front end 13 to 26 MB. A recipe may read the file's name, as `openidea_server` tells a Windows program by `-windows-` in it, and a download is written under a scratch name. |
| A made file's digest is the git tree the cache computes over the recipe's files, never the sha256 of the tarball. The agent checks it as it checks a tag's archive ("Artifacts"), before it unpacks a member. | gzip writes other bytes under another zlib build, such as zlib-ng, and the tree of the same files is the same on every hub. |
| The manifest names the tree of the tested version's made file, and a made file of another tree is refused `module_make_failed {file, detail}` and kept nowhere. A recipe that fails in any way but a write to the cache is refused the same way, `detail` naming the failure | A fault in a recipe shows as a refusal, never as other files on a machine. |
| For a listed version the first feed that lists the upstream file names its digest. The cache records each made tree by its recipe and its upstream digest in `made.json` under the cache's root. A listed version's recipe names the recorded tree, and a version whose made file is not made yet has no recipe. | The tree of a version is known only once the version is made. |
| A machine's state holds a module with `is_taken_over` while the version the machine chose names a made file not made yet, and the hub makes it on a thread of its own, once for every machine that chose it. Its `hub:` lines, `hub: making <file> from <upstream file>` among them, run as a hub task under the module's task label of the machine whose state asked first, and once every made file of the version is made each agent whose state changed is handed it. A failed make, whatever failed, ends that task with its refusal and is not tried again for 10 minutes. | The state names a recipe only with every digest in it, and a choice, an automatic update and an install all reach the state the same way, so one place makes the file for all three. |
| The cache keeps a made file while it keeps the version, as it keeps every file ("From the hub's cache"). | A made file is a file of the version. |
| A recipe is a function of the hub in a file of its own, and the loader refuses a name the hub holds no function for. An artifact that names no `recipe` never passes this step. | Each recipe reads one publisher's file, and a wrong name fails the suite. |
| A recipe uses the standard library alone. | The hub adds no dependency, and its compiled builds for macOS and Windows carry no wheel of a decoder. |
| A recipe writes its files under one top folder, `dist/`, in name order, each `0644` with time 0, a program `0755`. The agent unpacks the tarball without its top folder, as any archive. | The same upstream file makes the same tree on every hub. |

### The recipe `openidea_frontend`

The recipe reads the program `usr/bin/openidea` out of the deb's `data.tar`,
finds Tauri's table of the front end in it, and decodes each file:

| Rule | Reason |
| --- | --- |
| The deb is read as an `ar` archive, its `data.tar` with `tarfile`, and the program is copied to a scratch file beside the tarball and read through `mmap`. | The program is 263 MB at 0.1.54 and 403 MB at 0.1.63, more than a small hub holds in memory twice. |
| Each table entry is four words: the path's address and length, then the data's address and length. In the x86-64 PIE program each address is an `R_X86_64_RELATIVE` relocation, and the recipe reads it from the relocation's addend. A program of another machine or class is refused. | The front end is the same on every system, so the one Linux deb serves every machine. |
| The table is the longest run of entries 32 bytes apart that holds `/index.html`. A path that is empty, holds `.` or `..` as a part, or appears twice is refused. | A program holds other tables of the same shape. |
| Each file is Brotli bytes, decoded by the hub's own decoder after RFC 7932 (`utils/brotli_decode.py`). Its static dictionary is a file of the hub's package, `data/brotli_dictionary.bin`, checked by its sha256 at its first read. A file decodes to at most 256 MiB, and bytes after a stream's last meta-block are refused. | Tauri stores every file Brotli compressed. |
| In the lab the recipe made 0.1.54's front end, 1,647 files, in 20 seconds, and 0.1.63's, 1,531 files, in 8 seconds, on an Intel i7-11700K, every file identical to what the `brotli` package 1.1.0 decodes. While other work loaded the host the same runs took up to 60 and 24 seconds. | The decode is pure Python, and each version is made once per hub. |

### The recipe `openidea_server`

The recipe gunzips `openidea-server-<system>-<arch>.gz` into
`dist/openidea-server`, `dist/openidea-server.exe` from a file whose name
holds `-windows-`, and writes it in a tarball at gzip level 6.

| Rule | Reason |
| --- | --- |
| The program is unpacked to a scratch file beside the tarball and copied into it. A file that is no gzip stream, or ends early, is refused. | The program is 247 to 287 MB unpacked at 0.1.63, more than a small hub holds in memory. |
| The tarball is written at gzip level 6. | At level 9 one server took 20 to 30 seconds on the lab host, at level 6 about 11, and the tree is the same at every level. |

## From the system's packages

| Rule | Reason |
| --- | --- |
| A `system` entry names `packages`, with `pre_install` where the system needs a step first, and no download. | The system's package manager fetches, checks and updates its own packages. |
| The agent installs and removes the named packages with the system's package manager under the step lock `package_manager`, through one helper in `modules/shared/system_package.py` that waits up to 300 seconds for the system's own lock ([../agent.md](../agent.md), "The system's own lock"). | One package manager holds a machine-wide lock, and the system's own updaters take it without asking the agent; apt and dnf 5 fail at once on a held lock. |
| An entry names the packages the module runs and leaves out a package that adds a convenience. | `podman-docker` adds a `docker` command and conflicts with Docker CE over `/usr/bin/docker`, so naming it failed the install on a machine with Docker. |
| A unit a distribution installs disabled is enabled and started at the install and at every apply while the module's `want` is `running`, and the module's **Stop** disables it. Containers' `podman.socket` is that unit ([modules/containers.md](modules/containers.md)). | The software starts with the machine from its install on, on every distribution, and a stopped module stays stopped after a restart. |
| An uninstall removes the named packages and reports no data path: share directories and declared containers' volumes stay. The file share on Linux removes them only from a Samba the module installed: its install step records that it installed the package itself when the presence check found no Samba before it, and runs no package manager when it finds a Samba with no such record. With no such record the Samba is the person's, its uninstall removes no package, and the module reads `absent` through the uninstalled mark `uninstalled/samba`, whatever `verify` finds, until the next install's `verify` ([modules/file_share.md](modules/file_share.md), "A person's Samba and the module's, on Linux"). Containers on Linux removes `podman` only where the module installed it, the same way: its install writes the mark `package_mark` in the module's directory before the package manager runs, when Podman's program was not on the machine, and on a Podman with no such mark it installs no `podman` and its uninstall removes none, through `uninstalled/podman` ([modules/containers.md](modules/containers.md), "A person's Podman on Linux"). | The data is the person's, and the packages are the module's. A Samba or a Podman on the machine before the module is the person's, and its packages with it. |
| The version of a `system` entry is the system's, and no other can be installed. | The system's package manager updates its own packages. |

A `builtin` entry names software the system holds, such as the SMB server of
Windows and macOS. It names no `packages`, `verify` or `uninstall`, and the
runner checks for the software itself: the system installs and removes it,
and the module drives it. An uninstall leaves that software where it is, so the
agent keeps a root-only mark, `uninstalled/<module>` under the state root, from
the uninstall until the next install's `verify`. While the mark stands the
module reads `absent`, whether the state names it or not and across a restart
of the agent. A state that names no module, as after a join or a leave, deletes
every mark.

## From container images

A `container` module is one or more container images, which the Containers
module runs as hub containers. The hub composes them into the Containers
module's state, and Containers renders them as it renders a declared
container ([modules/containers.md](modules/containers.md), "Hub
containers").

| Rule | Reason |
| --- | --- |
| Each `image` artifact names `sources`, image references with no tag such as `docker.io/library/mongo`, and `digest`, the publisher's digest of the index that covers amd64 and arm64. | A digest pins the same bytes on every registry and mirror, and a tag moves. |
| The manifest has one `container` entry for each platform Containers runs on: `linux`, `windows-amd64`, `darwin-arm64` and `darwin-amd64`, all naming the same images, each built for amd64 and arm64. | Podman pulls the variant of the Linux it runs on: the machine's own on Linux, the Podman machine's on Windows and macOS. |
| The agent chooses a source for each image and has the Containers module's Podman pull `<source>@<digest>`; the hub caches no image. | An image is often several GB, and the machine reaches the registries itself. |
| A hub container names its image as `{digest, sources}`, and the agent renders the reference it finds in Podman's store with that digest. | An image pulled from a mirror is stored under the mirror's name. |
| Every entry of the module names `requires: ["podman"]` ("Dependencies"). The module's task waits for Containers in its first step, `wait_module {module: podman}`, and asks Containers for a configure task once its images are pulled, in its step `render` ([../agent.md](../agent.md), "A step that brings up another module"). | A container module runs on Containers' Podman, and two container modules share nothing but it. |
| Containers' **Stop** stops the hub containers with the declared ones, and each container module then reads `stopped`. | The containers stop with the engine that runs them. |
| The agent keeps the recipe of each container module that a state names with the `want` `installed`, `stopped` or `running`, root-only in `container_recipes/<module>.json` under the state root, and deletes it once the module's uninstall took. While no state names the module, as after the machine left its hub, the agent makes the module's runner from the kept recipe, at its start as well, and reads the module against it as it reads a module the state names ([../agent.md](../agent.md), "Leaving a hub, and joining again"). | The images are the module's presence, and only its recipe names them. In the lab a Debian 12 machine that joined its hub again by a new link had Ayakaleaf read `absent` while its three containers ran. |
| The module's data is in its named volumes, and it binds no host folder. | Each volume is one data path of the row, `volume:<name>`, which the Uninstall dialog offers to delete ("What an uninstall removes"). |
| An uninstall stops and removes the module's containers, their units, its network, and the images no other container uses; its named volumes go in the `remove_data` step where the person checked them. A `container` entry names no `uninstall`. | The software goes whole, a person's container on the same image keeps the image, and the data goes only where the person asked. |
| A container module whose page needs a forwarder, or whose software needs a step after its first start, keeps `config.py`, `constants.py` and `hooks.py` under `modules/<module>/`, and the `container` runner calls them. | Hermes WebUI's login and its gateway keys are its own; the pull, the containers and the uninstall are the runner's for every container module. |

A container module that uses the AI gateway has a gateway key of its own
([modules/containers.md](modules/containers.md), "Reaching the machine").
The tools inside its containers fetch from the source sets its entry lists
("Source sets").

## One presence check

| Rule | Reason |
| --- | --- |
| The method's presence check is the one test that the software is there: `verify` for `system` and `hub`, every image's digest for `container`. On Windows and macOS, while Containers' machine does not answer the read, the digests are read from the list Containers saved at its last read ([modules/containers.md](modules/containers.md), "The keeper"). | Two checks that disagree give a module that is present and never `running`. A stopped machine lists no images. |
| A `verify` that names its program by an absolute path, as every `hub` entry's does, runs again only once that file changes its size, its time or its inode. A pass stands until then, and a failure runs again at the next read. | The agent reads every module at each report, every 5 seconds: on the lab Mac `gitea --version` and `code --version` each ran 12 times a minute as root. |
| The `verify` right after an install, the install's `verify` step and a version switch's check, runs up to 600 seconds, where a report's runs up to 120. One that fails leaves its exit code and its last output in the agent's log, or the time it ran out of. | A program's first run after an install is the slow one: Microsoft Defender scans the new file while it starts. On Windows Copilot CLI's first `verify` ran out of its 120 seconds while npm and three downloads ran, and the install read `install_unconfirmed` with nothing logged; a second press took 10 seconds. With five installs at once, Antigravity CLI's first `antigravity.exe --version` ran about 150 seconds and its install read `install_unconfirmed` the same way. |
| On Windows a `verify`, or a shell step an entry names, that runs out of its time ends with every process its shell started. | Windows ends the shell alone, and the program it started runs on and holds the shell's output, which the agent reads to its end: a `verify` that hangs held its install until the program ended, whatever its limit. |
| A module's version read from its program, such as `kimi --version`, is kept the same way: a version read stands until the program file changes, and a read that fails or prints no version is kept nowhere and runs again at the next report. | On Windows Kimi Code's first read failed while three downloads and npm ran, and the empty version stayed until the agent restarted. |
| The `verify` of a module with a Python environment runs the module's own Python with `--version`, never the environment's. | The environment is the account's that runs the software, and code that runs as that account, a custom node among it, can change it. Root runs no program another account can change. |
| `is_active` and `details` are read whenever the presence check passes, and a runner adds no check of its own in front of them. | A runner check stricter than `verify` read Containers as `stopped` with an empty list on a machine whose Docker CE kept `podman-docker` off. |
| A runner's own check answers only for a `builtin` entry and for a module the hub does not name in the machine's state, which the agent still observes and reports, such as a Samba a person installed by hand. A container module the state does not name is read against the recipe the agent kept ("From container images"). | Neither comes with a `verify` to run. |
| A `builtin` module reads absent while its uninstalled mark stands, whatever the runner's own check finds. | The system keeps its own software, so the runner's check stays true after an uninstall, and the row read `failed` `uninstall_unconfirmed` with no press that cleared it. |

## What an uninstall removes

An uninstall removes what its method's column of "Install methods" names:
the module's programs, services, units, tasks, shortcuts and caches always
go. Its data goes only where the person checks it in the Uninstall dialog,
and no folder but one of Neutrino's own is ever deleted.

| Rule | Reason |
| --- | --- |
| The agent reports a module's data on its row as `data_paths`, one `{id, kind, path, account}` per path, while the module is installed, stopped, running or failed, and an empty list for a module with none ([../protocol.md](../protocol.md), "`/api/agent/module`"). `kind` `data` is the module's data directory under the state root, `agent/<module>_data/`, id `data`, and each part its runner lists apart, such as Ollama's `models`, ComfyUI's `models` and `output` and Gitea's `repositories`; a container module's named volumes are `data` too, id `volume:<name>`. `account_data` is the module's folder in an account's own Neutrino tree, id `account:<account>`. `service_account` is an account the module made, Ollama's and ComfyUI's on every system, id `service_account:<account>`, its home in `path`. | The person sees every path an uninstall can delete, and each id names one path the agent can find again. |
| No two paths hold the same file. The data directory's entry stands for what its parts leave: deleting it with a part unchecked keeps that part and the folders that lead to it. | A person who keeps the models and deletes the rest gets exactly that. |
| **Uninstall** sends `delete`, the ids of the checked paths. The hub refuses an id the row does not report `module_data_unknown {id}`, keeps `delete` beside `want: absent` in `modules.json`, and sends it in the module's entry. After the `uninstall` step the agent's `remove_data` step deletes exactly those paths; an id the module does not report then is gone already, and no path the module does not report is ever deleted. With no `delete` the data stays whole. | The person decides what goes, once, in the dialog. |
| `remove_data` tries every chosen path and names what the system refused in `data_remove_failed {detail}`; the row then reads `failed`, whose **Uninstall** runs the step again. On macOS what the system keeps from root, an account it will not delete or a folder it protects in the account's `Library`, stays with a line in the module's log, as Gitea's account does ([modules/gitea.md](modules/gitea.md)). | A file held open goes at the next try, and what macOS keeps no try of the agent's removes. |
| A `data` path is deleted by root, an `account_data` path as its account, and on Windows by SYSTEM. The deletion follows no link and no junction: a path that is a link or stands below one is refused, and a link or a junction inside is removed as itself, never what it points to. Each folder is opened below the one above it, by a descriptor opened with `O_NOFOLLOW` on Linux and macOS and by a handle opened with `FILE_FLAG_OPEN_REPARSE_POINT` on Windows, and each entry is deleted by name inside its folder's descriptor, or on its own handle once Windows resolves that handle to the path asked. A `service_account` is deleted with the system's own tool; its home, the module's data directory, goes only with the `data` path. | A link inside a module's folder can point anywhere on the machine, and the person's files there stay. An account or a service account can swap a folder for a link while the deletion runs, and a check made once by path holds only until then. |
| An uninstall removes only directories whose name shows they are Neutrino's: the module's directory under the state root, `agent/<module>/`, the folders of its data directory `agent/<module>_data/` its page names, ComfyUI's `venv/`, `uv_cache/`, `tmp/` and `pycache/` ([modules/comfyui.md](modules/comfyui.md), "Uninstall"), and the module's folder in an account's own Neutrino tree, `~/.local/share/neutrino/agent/<module>/` on Linux, `~/Library/Application Support/Neutrino/agent/<module>/` on macOS and `%LOCALAPPDATA%\Neutrino\agent\<module>\` on Windows ([module_template.md](module_template.md), "Disk layout"). A shared directory, `~/.local/bin`, `~/.local`, `~/.config`, an account's home or `/usr/local/bin`, is never removed, whoever made it, and only the module's own files in it go, such as a unit file, a launcher or a line. On Linux, writing a command line program's env file makes `~/.local/share` and `~/.local` for an account that had neither, and both stay after an uninstall, as every shared directory does; on macOS the env file sits in `~/Library/Application Support/Neutrino/agent/` and makes no `~/.local`. | A shared directory may hold the person's files, and one the module made may have been taken into use since. |
| A command line program's uninstall, and CodeBuddy Code's and Kimi Code's, removes, for each account it enabled, its line from each startup file, and once no command line program names the account `env.sh`, `env.fish` and the Neutrino folders that hold nothing else; on Windows it removes the account's entry in the user `PATH` ([../agent.md](../agent.md), "The account's startup files"). | Each startup file is byte for byte what it was, and the person's copy stays as it is. |

## Components

A component is a part of a module a machine installs or removes alone, such
as VS Code's page and its desktop program. A module of several components
names them in its manifest's top-level `components`, and a machine's choice
of them is one more field beside `want`, `version` and `is_auto_update`; the
module keeps its four states, its one version and its one `want`.

```json
"components": {
  "web": {"title": {"en": "Web service", "zh-CN": "网页服务"}, "capabilities": ["network_app"]},
  "desktop": {
    "title": {"en": "Desktop app", "zh-CN": "桌面版"},
    "capabilities": ["desktop"],
    "desktop": {
      "name": "VS Code",
      "programs": {"linux": "desktop/code", "windows": "desktop/Code.exe", "darwin": "desktop/Visual Studio Code.app"},
      "icon": "desktop/resources/app/resources/linux/code.png",
      "environment": {}
    }
  }
}
```

| Key | Holds |
| --- | --- |
| `title` | the component's name in each language of the panel, English and Simplified Chinese required, the word its checkbox shows |
| `capabilities` | what the component gives, `cli`, `network_app` or `desktop`, each at most once; the module's capability chip joins its components' ([module_template.md](module_template.md), "Capabilities") |
| `desktop` | the shortcut of a component with a desktop program, present exactly when `capabilities` names `desktop`: `name`, the shortcut's name; `programs`, per system `linux`, `windows` or `darwin`, the program's path under the module's directory with `/` between its parts; `icon`, optional, the Linux icon's path there; `environment`, optional, the variables a Linux shortcut starts the program with ([module_template.md](module_template.md), "Shortcuts") |

| Rule | Reason |
| --- | --- |
| Every platform entry of a module with `components` is a `hub` entry. Its `verify` is one command per component the entry installs, keyed by the component's id, and each artifact names its `component`. A component is installed on a platform where its entry's `verify` names it, and each `verify` names at least one artifact. | The entry's other keys stay as they are, so the cache, the feeds and the switch read a module of several components as any `hub` module. A component that one system lacks, such as a page with no Windows server, is left out of that entry. |
| A module with no `components` names no `component` on an artifact and one `verify` command. | Every existing module keeps the path it has. |
| In a module of more than one component, each artifact of a file kind other than `binary` names its `directory`. | The removal of one component removes its directories, and the files of an archive unpacked into the module's directory itself have no name to remove them by. |
| A module names a `desktop` in one component at most. | One shortcut stands per module on each system, `neutrino-<module>.desktop` on Linux. |
| A component with a `desktop` is supported on a machine whose report says `has_desktop` true in its platform, and on no other: the machine page shows its checkbox greyed and no install takes it. A machine on which no component is supported cannot run the module, as one with no entry, and a press is refused `no_platform_build {module}`. | A program with a window needs a desktop to open on, and a server with none installs the page alone ("No desktop" in [module_template.md](module_template.md), "Shortcuts"). |
| `config/devices/<id>/modules.json` keeps the machine's chosen ids as `components` beside `version`. Absent, or naming no component the machine supports now, as a desktop program's on a machine that reports no desktop any more, the machine installs every component it supports. `POST /api/agent/module/component/set` writes it, in the manifest's order, and pushes the state ([../protocol.md](../protocol.md), "`/api/agent/module`"); an empty choice is refused `components_empty`. | The first install takes every component the machine can run, and a later press changes one choice the way **Install another version…** changes another. |
| The recipe the state carries names `components`, the chosen ids the machine supports, and `desktops`, the shortcut of each component whose `desktop` names a program for the machine's system. The agent installs the artifacts of the chosen components alone. | The agent reads which files to install and to remove from the recipe alone, as it reads everything else of a module. |
| The module is there while every chosen component's `verify` passes, and an absent `want` uninstalls it while one component's does. | A component checked and not installed yet is an install the next task owes, and a half-removed module still holds software to remove. |
| A component checked is installed by an install task of its own artifacts and its shortcut: an artifact whose kept digest is the recipe's and whose component's `verify` passes is not received again. | A component added beside a running one leaves the running one's files untouched. |
| A component unchecked, one an artifact of which the kept version names and the recipe's `components` does not, is removed by a `remove_component {component}` step before any other step of the task: its shortcut, then its files as the runner's `remove_component` takes them off, an `msi` or `pkg` by its installer's uninstall, and the kept version loses its artifacts with its version unchanged. A program run as an account stops its instances first only when they run the removed component's files, so unchecking a desktop program leaves the web service running. | The removal touches nothing of the other components, and a version switch planned in the same task still finds the version installed. |
| An uninstall removes every component the recipe names and every shortcut, whichever the machine chose. | A component left over from an earlier choice goes with the module. |
| While no chosen component gives `network_app`, as VS Code's or VSCodium's with **Web service** unchecked, the module's `EnabledAccountsView` says `is_network_app_chosen` false, the panel greys every account row and disables its checkbox, and the hub refuses an account turned on with `network_app_not_chosen {module}`. An account already on stays on and runs nothing. | The accounts choose who gets the network app, and with none installed there is nothing to give them. |

## A module no longer supported

A module whose manifest says `is_obsolete` is one Neutrino no longer
supports: code-server from 0.7.8 on, replaced by VSCodium
([modules/code_server.md](modules/code_server.md)).

| Rule | Reason |
| --- | --- |
| A copy installed before keeps running, starting, stopping and uninstalling as before, and its runner stays in the agent. Nothing uninstalls it by itself. | The person decides when to move to the module that replaces it. |
| The hub refuses `module_obsolete {module}` to **Install**, to **Start** on a machine that does not report the module installed, to `version/set`, to `version/auto_update/set`, to `component/set`, and to an account the module does not enable yet. The automatic update writes no version of it. Its version reads locked. | No machine gets the module anew, and no copy moves to a version Neutrino has not run. |
| The module row carries `is_obsolete`. The catalog's card shows a yellow Obsolete (不再支持) tag at its top right, left of its activity chip; the machine page's module list shows a yellow circle holding an exclamation mark left of the state dot, and the module's chips show a yellow Obsolete chip with the same circle, left of the state ([../ui_behavior.md](../ui/ui_behavior.md), "The machine page"). | A person sees at every place the module shows that it will not be updated. |
| The module shows only on a machine that has it. Where its state is `absent` the catalog has no card for it and the machine page's module list no row, whatever card was checked before: its row leaves the list once its uninstall ends. While its state is unknown, a checked card keeps the row. | Nothing installs it anew, so a card or a row on a machine without it offers nothing to do. |

## Module versions

A module's version follows its publisher's releases, apart from Neutrino's
own. `params.version` is the tested version: the one the manifest's
artifacts pin, and the one a machine installs while it chose no other or no
version list can be read.

| Rule | Reason |
| --- | --- |
| A `hub` entry that names a `uv_lock` names no `releases`, and has one version, its tested one, locked as a `system` entry's is. | A lock exists for the tested version alone, and a version with no lock installs with no hash. ComfyUI's new tested version reaches the machines in a hub release ([modules/comfyui.md](modules/comfyui.md)). |
| `params.releases` is how the hub lists the publisher's versions: a list of feeds, each `{kind, sources}` and the keys of its kind. The hub reads them once a day with the method of "Choosing a source", and keeps what it read in `module_releases.json` under its state root ([../files.md](../general/files.md)). | A daily read follows the publisher, and a read that fails leaves the last list and the tested version. |
| A feed's read waits up to 30 seconds for data at each wait, where a probe and every other fetch wait 5. | A feed can be a large document: GitHub's release list of Gitea is about 15 MB, and GitHub at times sends nothing for more than 5 seconds. In the lab a new hub's first read of it timed out at 5 seconds, while the same read with a 30 second wait took 6.7, 3.2, 2.2 and 47.6 seconds in four tries. |
| While a module whose entries name a feed holds no version list, the next read comes a minute after the last. Each read that still leaves such a module without a list doubles the wait, up to an hour. Once every such module holds one, the reads are daily again. At a panel's start the first such wait runs from the last good read. A module whose list is held keeps it through a read that fails. | A new hub that misses one read holds no list, and would offer the tested version alone for a day. Doubling from a minute, a hub that reaches no feed makes 6 reads in an hour. Its 7 GitHub feeds then make 42 requests to GitHub's API, under the 60 that GitHub allows an address in an hour without a token. |
| A read asks every module's feeds at once, and writes a module's lists into `module_releases.json` as soon as that module's feeds are read, every module not read yet keeping what it held. The panel's read is the file's one writer, and each write replaces the whole file. `read_at` is the time of the last write. | A slow feed holds back no other module's list. On a Debian 12 hub whose resolver keeps no cache, a name lookup at times waits glibc's 5 second timeout: in the 0.6.4 lab one whole read took 566 seconds, VS Code's 55 documents 297 of them, and none failed. Codeg's list, read in 9 seconds, showed 572 seconds after the boot: the file was written once, at the end of the read, and Codeg's feeds were read after VS Code's. In the 0.6.3 lab such a hub listed only Codeg's tested version for more than ten minutes. |
| `module_releases.json` keeps beside each entry's list the feeds it was read from. A list read from feeds other than the ones the entry names now lists no version, and the next read comes at once. | A new manifest can move a module to another package, as OpenCode 2 moved from `opencode-<platform>` to `@opencode/cli-<platform>`. A list read from the old package names versions the new file does not exist for, with the old package's digests. |
| The first feed lists the versions: the tags its template matches, each read as a dotted number, newest first. A tag that is no dotted number, such as a nightly build's, is not listed. An `npm` feed that names `is_prerelease_listed` true also lists a dotted number followed by `-` and its stage, such as `0.3.0-rc.4`. | One feed decides what a version is. A publisher that releases nothing but alphas and release candidates, as DeepSeek Harness's, would otherwise list no version ([modules/dsh.md](modules/dsh.md)). |
| Versions are ordered by their dotted numbers, and a version with a stage comes before the release of its number: `0.3.0-alpha.1`, then `0.3.0-rc.1`, `0.3.0-rc.4`, then `0.3.0`. A stage's parts after the `-` are compared one by one, numbers by value and before words, words by their letters. The order decides the list, `latest`'s ceiling, an untested version, the newest run, the version a module whose manifest says `is_data_forward_only` refuses, and the automatic update. | Semantic versioning orders them so. By the dotted number alone `0.3.0-rc.1` and `0.3.0-rc.4` are one version, and a machine that ran rc.4 could be sent rc.1. |
| A feed may name `min_release`, a dotted number: the first feed then lists no version whose dotted number is below it, its stage left aside, so `0.3.0` lists `0.3.0-alpha.1` and leaves out `0.2.2-rc.5`. | A module's agent code can depend on a line of its software: the agent's gateway patch for DeepSeek Harness is the one of 0.3.0, which differs from 0.2.x's ([modules/dsh.md](modules/dsh.md)). |
| A version's artifacts are the tested ones with `{version}` filled in, and each takes its digest from the feed whose release holds its file. An artifact whose `file` and `sources` hold no `{version}` keeps its own digest for every version, as WSL's msi, Node.js and Gitea's MinGit do. | A runtime pinned once serves every version of the program. |
| A version is listed for a platform only when every artifact of that platform's entry is found in it. | Podman publishes no 6.x package for an Intel Mac, so that entry lists 5.x alone. |
| A version newer than the tested one reads untested. | Neutrino has run the tested version and no newer one. |
| `config/devices/<id>/modules.json` holds each machine's chosen `version` per module, and empty follows the tested one. A module's automatic update writes it too (below). | The choice is per machine, as `want` is. |
| A `system` entry has one version, the system's, locked. An `agent` module follows the agent, and a `builtin` one the system. | Their software comes from outside the hub's cache. |
| A `container` entry that names no `releases` has one version, its tested one, locked as a `system` entry's is. | Hermes WebUI's two images run as one tested pair, and its publishers state no pairs ([modules/hermes_webui.md](modules/hermes_webui.md)). |
| Containers on a person's Podman on Windows and macOS has one version, the one `podman --version` prints, locked as a `system` entry's is ([modules/containers.md](modules/containers.md), "A person's Podman and the module's"). | The module installs no other version over a person's Podman. |
| A `container` version is a tag, which the `oci` feed resolves to the image's digest. | A digest pins the bytes, and the person chooses a tag. |
| In a `container` entry that names `releases`, the image whose `sources` name the `oci` feed's repository takes each version's digest from the feed, and every other image keeps its own digest for every version. | Ayakaleaf's MongoDB and Redis stay the same beside every version of its app, as WSL's msi and Node.js stay beside every version of their programs ([modules/ayakaleaf.md](modules/ayakaleaf.md)). |
| A module whose manifest says `is_data_forward_only` installs no version older than the newest it has run on the machine. The version dialog shows each such version greyed out, and **Follow the tested version** too while the tested version is older ([../ui_behavior.md](../ui/ui_behavior.md), "The machine page"); `version/set` refuses one 409 `version_older_than_run {module, version, newest_run}` ([../protocol.md](../protocol.md), "`/api/agent/module`"). | Such software migrates its data at its first start on a newer version, and an older version cannot read the data then. In the lab Gitea 1.27.3 to 1.27.2 failed, and 28.0.0 back to the tested 1.27.3 failed, while 1.27.3 to 28.0.0 worked. |
| The newest run is the newest version at which the agent ran the module's `configure` step under `running`. The agent notes the recipe's version before the step runs, keeps it root-only in `newest_run/<module>` under the state root, and reports it on every row of the module as `newest_run`. A note stays whatever the start does after it. | The data moves forward at the new version's first start, before that start can fail, so a failed upgrade has moved it already. |
| An uninstall keeps the note while any of the module's `data` or `account_data` paths stays, and removes it once the `remove_data` step leaves none ("What an uninstall removes"). | The note describes the data, so the two go together. |
| The hub takes the newer of the row's `newest_run` and, on a row reading `running`, its installed version. | A version that runs has run, and an agent of an earlier build noted none. |
| No state the hub sends names a recipe older than the newest run of a module whose manifest says `is_data_forward_only`. Where the version the machine chose, or the tested one while it chose none, is older than the newest run, the state names the newest run's version in its place: the listed version's recipe, or the tested recipe when the newest run is the tested version. This holds for every state: a machine joined again by a new link after **Forget** that follows the tested version, a machine whose chosen version is older, and a state built from `modules.json` before any press. `modules.json` keeps the machine's choice. | Data the newest run moved forward breaks under an older version, whatever made the state name one. In the lab Gitea 28.0.0 back to 1.27.3 failed. |
| Where the newest run's version is not listed for the machine's platform, as before the feeds' first read on a hub set up again, the hub holds the module: its entry carries `is_taken_over`, so the machine installs, switches, starts and stops nothing of it, and a `container` module's containers are left out of Containers' `hub_containers`, so they stop and keep their volumes. The state that can name the newest run's recipe ends the hold. | The hub has no recipe of that version to send, and every recipe it has is older. Containers run on an older image they find in the store would run an older version on the data. |
| The hub reads the newest run from the machine's last report, and offers an agent its first state on a connection after that connection's first report. | A state composed before the report would not know the newest run. |
| A module without the flag installs any listed version, older ones too. | Its software reads the data every version wrote, or holds none. |

| Module | `is_data_forward_only` | Why |
| --- | --- | --- |
| Gitea | true | It migrates its database at its first start on a new version ([modules/gitea.md](modules/gitea.md)). |
| Ayakaleaf | true | The app runs its migrations at its first start on a new version, and its publisher supports no downgrade ([modules/ayakaleaf.md](modules/ayakaleaf.md)). |
| AstrBot | true | It migrates its settings and its database one way at its first start on a new version ([modules/astrbot.md](modules/astrbot.md)). |
| Codeg | true | Its server runs sea-orm-migration at its start, which refuses a database holding a migration the binary does not know, so an older Codeg does not start on data a newer one migrated. |
| OpenCode | true | OpenCode 2 copies an account's sessions into its own tables once, at its first start, so 1.x afterwards sees none made or continued under 2, and 1.x does not start on a database 2 made ([modules/opencode.md](modules/opencode.md), "The sessions move forward with the version"). |
| CloudCLI | true | Its server migrates its database at each start: it merges `session_names` into `sessions` and drops `workspace_original_paths`, so an older version finds the tables it reads gone. |
| DeepSeek Harness | true | Its session store writes a session's newer format generation beside the older ones and opens the highest it finds, and states no downgrade ([modules/dsh.md](modules/dsh.md), "The data is the account's own `~/.dsh`"). |
| Copilot CLI, Gemini CLI, pi, Antigravity CLI, Kimi Code | absent | Each keeps its settings and sessions in the account's own folder, and none of their publishers states a format an older version refuses. |
| SiYuan | absent | Its kernel logs a downgrade at its start and goes on. |
| Ollama | absent | Its models are files named by their digests, and its data holds no database. |
| Hermes WebUI | absent | Its one version is locked. |
| ComfyUI | absent | Its one version is locked. |

| Feed `kind` | Its keys | The versions | A version's digest |
| --- | --- | --- | --- |
| `github` | `repository`, `tag` such as `v{version}` | the repository's releases, drafts and prereleases left out | each asset's `digest` |
| `vscode_update` | `platform`, Microsoft's platform name such as `cli-alpine-x64`; `artifact`, where the entry names several, the name of the one artifact the feed answers for, such as VS Code's `cli` and `desktop` each on a feed of its own | Microsoft's list of stable releases | `sha256hash` for that version and platform |
| `oci` | `repository`, `tag` such as `{version}` | the registry's tags | the manifest digest the registry gives the tag |
| `npm` | `package`; `is_prerelease_listed` where versions with a stage are listed | the registry's versions of the package, none above its `latest` | `dist.integrity`, read from `registry.npmjs.org`: an `npm` artifact's from the version itself, and a `tar_gz` artifact's from the version whose `dist.tarball` path is the artifact's `file`, such as `0.166.0-linux-x64` for Codex's linux-x64 tarball at 0.166.0 ([modules/codex.md](modules/codex.md)) |
| `cursor_download` | `platform`, the platform name of the Grok Build desktop app's download links, such as `linux-x64`, `win32-x64` or `darwin-arm64` | the newest build of each of the 10 newest minor versions of the newest major version | none: `none:` and the SHA-256 of the build's address, which the feed gives the entry's one artifact as its source |
| `zcode_cdn` | `platform`, the CDN's folder of the platform, such as `linux-x64`, `windows-x64` or `macos-arm64`; `page`, the download page that links every version | the versions the page links that platform's `latest.yml` of under a source, the 10 newest read | each file's `sha512` in the version's `latest.yml`, `<source>/<version>/<platform>/latest.yml`, as `sha512-<base64>` |

A feed's `sources` are the publisher's API addresses, such as
`https://api.github.com`.

| Rule | Reason |
| --- | --- |
| An `npm` feed asks for the package's short document, with `Accept: application/vnd.npm.install-v1+json`, which still holds each version's `dist`. | On 2026-11-04 the whole document of `@openai/codex` was 18.5 MB and its short document 5.4 MB, each naming 5,702 versions. |
| An `npm` feed lists no version above the one the document's `dist-tags` name `latest`. A document whose `dist-tags` name no `latest`, or a `latest` that is no dotted number, lists every version that is a dotted number. | A publisher names its release `latest` and can publish a build before its release under another tag as a dotted number above it, which the hub would list and a module's automatic update would install. On 2026-12-09 the `alpha` tag of `@xai-official/grok` named 1.0.109, with 1.0.107 and 1.0.108 also above `latest` 1.0.106, and the `next` tag of `@anthropic-ai/claude-code-linux-x64` named 2.1.340, with 2.1.339 also above `latest` 2.1.337. |
| A `cursor_download` feed's source is `https://api2.cursor.sh`, and a line's link is `<source>/updates/download/golden/<platform>/cursor/<line>`, `<line>` a minor version such as `3.35` or `latest`. The feed asks each link for its first byte and takes the address the redirects end at, `https://downloads.cursor.com/production/<commit>/…`. The newest version is the one the file of `linux-x64`'s `latest` link names. A line is listed when the file of `linux-x64`'s link names a version of the line and the platform's own link names the same commit; the version is that file's. | The app's download page links each line so, and `cursor.com/api/download` names only the newest build. Every build has an address of its own under its commit, and an older build's address still serves it. A macOS file names no version, as `GrokBuild-darwin-arm64.dmg`, and the Linux AppImage of the same commit names it, as `Cursor-3.35.19-x86_64.AppImage`. One byte of the file reads no more of it. |
| A `zcode_cdn` feed reads its `page`, `https://zcode.z.ai/cn`, and the versions are those of the links `<source>/<version>/<platform>/latest.yml` it holds, `<source>` `https://cdn-zcode.z.ai/zcode/electron/releases`. A `latest.yml` that cannot be read, or that names another version, lists nothing of its version. | ZCode's CDN serves each version's files and its `latest.yml` under the version's folder and names no newest one; the download page is the one list of every version, 20 of them from 3.10.1 to 4.2.1 on 2026-12-26. |

Installing another version of a `hub` module replaces its files as one step:

| Rule | Reason |
| --- | --- |
| The agent keeps the version it installed in the module's record, and a recipe naming another version starts the switch. | The recipe holds the version the machine is to run. |
| Each artifact's new files are placed beside the old ones under `<directory>.new`; then the module's services stop, `<directory>` is renamed `<directory>.old` and `<directory>.new` takes its place, the runner finishes the files as after an install's artifact, `verify` runs and the services start. The `.old` files go once the services run. | The paths in `verify` and in every service definition stay the same. The seal of the new files takes a setuid bit away, and the desktop program's `chrome-sandbox` needs it back ([module_template.md](module_template.md), "Shortcuts"). |
| A failure before the rename leaves the old version as it was and removes the new files. | Nothing of the running version has changed yet. |
| A failure after the rename puts the old files back, starts the old version, and reports the module `failed` with `version_switch_failed {version, detail}`, `detail` being the failed step's output. The module's record keeps the old version, and the agent tries the switch again only when the module's entry changes, as after any failure. | The machine keeps a working module, and the report says which version failed and why. |
| An `msi`, a `pkg` or an `inno` installer is switched by uninstalling the old package and installing the chosen one, keeping the data. A person's Podman is neither uninstalled nor installed over, and stays at its own version. | Windows Installer, macOS's installer and an Inno Setup uninstaller own their packages' files, and the person's Podman is the person's. |

A module's automatic update moves a machine to the newest listed version
with no press:

| Rule | Reason |
| --- | --- |
| `config/devices/<id>/modules.json` keeps the switch per machine and module, `is_auto_update` beside `version`. Where the key is absent, the switch is on for a module of the catalog category `ai_agent` and off for every other module. | The choice is per machine, as `version` is. A hub upgraded from a release without the key needs no migration, and a module added to `ai_agent` takes the default with no list of its own. |
| A module whose version is locked ("Install methods", the row "The version"), a person's Podman among them, has no switch: the hub updates it by itself at no time, and the panel shows no button ([../ui_behavior.md](../ui/ui_behavior.md), "The machine page"). | It has one version. |
| While the switch is on, the hub writes the newest version the feeds list for the machine's platform as the machine's chosen `version` and pushes the state, as **Update** does, where that version is newer than the one the machine reports and newer than the one its state names, the chosen one or the tested one while it chose none. | The agent switches as it does at a version a person chose, so the agent needs no change. |
| The hub checks after each read of the feeds, for every machine online; when the switch is turned on; at an **Install** or a **Start**, before the state is pushed; and at the first report of a machine's connection, before the hub offers that connection its first state. | A machine offline at a read is updated at its next connection, since the hub reads the version a machine runs from its report. A first install takes the newest version at once, where it would otherwise install the tested one and switch again at the next read. |
| The hub writes nothing for a module whose `want` is `absent`, a module the file does not name and the machine does not report `installed`, `stopped` or `running`, a module whose task runs, and a module whose takeover mark stands ([../protocol.md](../protocol.md), "The sections"). | A write during a task changes the state the task runs to, and a takeover ends at a person's press alone. |
| The hub writes no version older than the one the machine reports, and none older than the newest run. | The automatic update moves forward only. |
| A choice of a version other than the newest, by **Install another version…** or **Follow the tested version**, turns the switch off in the same write. | The next read would otherwise put the newest version back over the person's choice. |

## Dependencies

A module depends on another when its platform entry names it in
`requires`. The container modules are the modules that require one, and
each requires Containers alone.

| Rule | Reason |
| --- | --- |
| `requires` names modules alone, each once, never the module itself, and no version. | The required module's own entry decides its version on each machine. |
| Every `container` entry names `podman`. Every other module requires nothing: it reads only its own directory, and installs with no other module present. | A module that needs a runtime holds it, so two modules that need the same runtime each hold it. |
| Every name in `requires` is a module of the catalog. On each platform the agent reports, the Linux of no family among them, a module whose entry resolves while a module it requires resolves none reads unsupported ("The manifest"), and on the Debian, RHEL and Arch families, Windows and macOS every required module resolves. The names of every manifest form no cycle. The manifest tests check all three. | A press installs each required module first, and a cycle would make two tasks wait for each other. |
| **Install** or **Start** of a module first writes `want: running` on each module it requires whose `want` is another, which installs a required module that is absent. | The required module's install stays its own task, and **Install** again retries both. |
| The module's task waits for each module it requires in its first steps, `wait_module {module}` ([../agent.md](../agent.md), "A step that brings up another module"). | The required module runs before the module's first step that needs it. |
| **Uninstall** of a module is refused `module_in_use {modules}` while another module whose `want` is not `absent` requires it on the machine. | The modules that require it could no longer run. |
| A required module's **Stop** leaves each module that requires it reading `stopped`: Containers' **Stop** stops the hub containers with the declared ones ("From container images"). The hub writes no `want` of the modules that require it. | The state that starts the required module again plans their start. |
