# The ZCode module

The `zcode` module installs ZCode, Z.ai's desktop coding agent, once for
the whole machine on Linux, macOS (13 or later) and Windows, each on amd64
and arm64, tested at 4.2.1. The app is proprietary, and Z.ai's terms govern
its use; no release of Neutrino's carries it. It is a program you run with
a desktop program and no launcher
([../module_template.md](../module_template.md), "How a module runs"):
`agent/neutrino_agent/modules/zcode/` holds `constants.py` and `runner.py`,
and `modules/shared/desktop_program.py` does the rest. It has no
configuration. Its row's `accounts` is `none`
([../accounts.md](../accounts.md), "Which modules serve which accounts").
Its card is in the catalog's `ai_editor` category, and its icon is
`images/icons/modules/zcode.svg` ([../module_template.md](../module_template.md),
"Icons").

## The builds and their digest

`data/manifests/zcode.json` names one component, `desktop`, and one
artifact per platform from Z.ai's CDN,
`https://cdn-zcode.z.ai/zcode/electron/releases/<version>/<folder>/<file>`,
its digest the `sha512` the version's `latest.yml` names for the file. The
`zcode_cdn` feed reads the versions from the download page
`https://zcode.z.ai/cn` ([../module_install.md](../module_install.md),
"Module versions").

| System | Artifact | Kind | What lands |
| --- | --- | --- | --- |
| Linux | `ZCode-<version>-linux-x64.AppImage`, `-linux-arm64` on arm64 | `appimage` | `zcode/ZCode.AppImage` under the state root, readable and runnable by every account |
| macOS | `ZCode-<version>-mac-arm64.dmg`, `-mac-x64` on amd64 | `dmg` | its member `ZCode.app` copied to `zcode/app/ZCode.app` and sealed |
| Windows | `ZCode-<version>-win-x64.exe`, `-win-arm64` on arm64 | `nsis` | the app's files, `ZCode.exe` and `resources/`, unpacked from the installer's 7z archive into `zcode/app/` and sealed; nothing in the installer runs |

## The shortcut

The `desktop` component's shortcut is named ZCode
([../module_template.md](../module_template.md), "Shortcuts"): on Linux its
`Exec` sets `APPIMAGE_EXTRACT_AND_RUN=1` before the AppImage, and its icon is
the one the AppImage carries, read out of its gzip image
([../module_template.md](../module_template.md), "Shortcuts"); on macOS `/Applications/ZCode.app`, a link to the bundle; on
Windows `ZCode.lnk` in the Start menu every account sees, its target
`zcode\app\ZCode.exe`.

## The version

`verify` tests a file and runs nothing of the app: `test -x` of the
AppImage on Linux, `test -f` of the bundle's `Contents/Info.plist` on macOS,
and `if exist` of `ZCode.exe` on Windows. The version the module reports is
the bundle's `CFBundleShortVersionString` on macOS and the recipe's on
Linux and Windows. The module leaves the app's own updater as it is.

## The gateway

The account's `zcode` row of the machine's AI tools setting points the app
at the hub's gateway: the row writes the account's
`~/.zcode/v2/provider_config.json` ([../ai_tools.md](../ai_tools.md),
"The tools"), the file ZCode 4.2.1 reads as the person's own providers. The
module writes no settings file. The app keeps each account's settings and
sessions in its `~/.zcode`.

## The uninstall

An uninstall removes the shortcut and `zcode/` under the state root. Its
line in a first install's Cancel dialog is "Each account's settings and sessions in
~/.zcode stay." `details` is `{version, has_module_copy}`, and the module reads `running` once configured, as a command line program does ([../module_template.md](../module_template.md), "How a module runs"). Its journal is the agent's lines
that name the module ([../../agent.md](../../agent.md), "Which modules each
system runs").
