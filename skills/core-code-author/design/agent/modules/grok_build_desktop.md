# The Grok Build Desktop module

The `grok_build_desktop` module installs Grok Build, xAI's desktop code
editor, formerly Cursor, once for the whole machine on Linux, macOS (12 or
later) and Windows, each on amd64 and arm64, tested at 3.36.4. The app is
proprietary, and xAI's terms govern its use; no release of Neutrino's
carries it. It is a program you run with a desktop program and no launcher
([../module_template.md](../module_template.md), "How a module runs"):
`agent/neutrino_agent/modules/grok_build_desktop/` holds `constants.py` and
`runner.py`, and `modules/shared/desktop_program.py` does the rest. It has
no configuration. Its row's `accounts` is `none` ([../accounts.md](../accounts.md),
"Which modules serve which accounts"). Its card is in the catalog's
`ai_editor` category, and its icon,
`images/icons/modules/grok_build_desktop.svg`, is a line glyph of Grok's
ring and slash on a screen ([../module_template.md](../module_template.md),
"Icons"). The command line program of the same name is the module
`grok_build` ([grok_build.md](grok_build.md)).

## The builds and their digest

`data/manifests/grok_build_desktop.json` names one component, `desktop`,
and one artifact per platform, read from the app's download links by the
`cursor_download` feed ([../module_install.md](../module_install.md),
"Module versions"). Every artifact's source is
`https://downloads.cursor.com/production/<commit>/<folder>/<file>`, the
address a download link of the version's line leads to.

| System | Artifact | Kind | What lands |
| --- | --- | --- | --- |
| Linux | `Cursor-<version>-x86_64.AppImage`, `-aarch64` on arm64 | `appimage` | `grok_build_desktop/GrokBuild.AppImage` under the state root, readable and runnable by every account |
| macOS | `GrokBuild-darwin-arm64.dmg`, `-x64` on amd64 | `dmg` | its member `Grok Build.app` copied to `grok_build_desktop/app/Grok Build.app` and sealed |
| Windows | `GrokBuildSetup-x64-<version>.exe`, `-arm64` on arm64, the system setup | `inno` | kept in `grok_build_desktop/installer/`; the installer puts the app in `%ProgramFiles%\cursor\` |

| Rule | Reason |
| --- | --- |
| Every artifact's digest is `none:` and the SHA-256 of its address, so the panel shows the module's No digest chip (无校验值). | The download links, the update feed and the release pages name no hash of any file ([../module_install.md](../module_install.md), "Artifacts"). |
| On macOS the feed lists versions from 3.32 on. | The bundle in the disk image was `Cursor.app` before 3.32 and is `Grok Build.app` from then on, and the member and the shortcut name one bundle. |
| On Windows the artifact is the system setup, never the user setup. | The system setup installs for the whole machine, which SYSTEM can do with no account signed in; the user setup installs into the one account that runs it. |

## The shortcut

The `desktop` component's shortcut is named Grok Build
([../module_template.md](../module_template.md), "Shortcuts"). On Linux its
`Exec` sets `APPIMAGE_EXTRACT_AND_RUN=1` before the AppImage, and its icon is
the one the AppImage carries, read out of its zstd image through the
system's `zstd`, which each Linux entry's `packages` installs
([../module_template.md](../module_template.md), "Shortcuts"). On
macOS it is `/Applications/Grok Build.app`, a link to the bundle. On
Windows the manifest names no program: the installer makes its own Start
menu entry for every account.

## Windows: the installer, and the person's copy

The agent runs the installer as every `inno` installer runs
([../module_install.md](../module_install.md), "Artifacts"), with
`/MERGETASKS=!runcode`, so the app does not start under SYSTEM once
installed. The install's uninstall key is `<app id>_is1`, the app id
`{D7D7D7D7-7D7D-7D7D-7D7D-7D7D7D7D7D7D}}` on amd64 and
`{D8D8D8D8-8D8D-8D8D-8D8D-8D8D8D8D8D8D}}` on arm64: the app's
`product.json` names `{{…}}`, and Inno Setup reads the doubled opening
brace as one and keeps the closing two, so the key a Windows machine holds
is `{D7D7D7D7-7D7D-7D7D-7D7D-7D7D7D7D7D7D}}_is1`.

| Rule | Reason |
| --- | --- |
| The module writes the file `package_mark` in its directory before it runs the installer, and drops it when no install stands afterwards. | The mark is the one record that the install under the key is the module's, as Containers keeps one for Podman ([containers.md](containers.md)). |
| Where the key stands and no mark does, the module runs no installer, and its uninstall leaves the app installed. | A Grok Build the person installed for the whole machine is the person's ([../../agent.md](../../agent.md), "Parallel, never take over"). |
| On Windows, while a Grok Build is installed for the whole machine, `details` carries `has_package_mark`, false for the person's install. The hub then lists that install's one version, locked, refuses `version/set` with `version_locked`, and leaves it out of the automatic update, as for a person's Podman ([containers.md](containers.md)). | The module installs no version over a person's copy, so a version offered there would change nothing. |
| A copy the person installed for one account only, under that account's own key, is not looked at, and the module installs its own beside it. | SYSTEM reads the machine's keys and no account's. |

## The version

`verify` tests a file and runs nothing of the app: `test -x` of the
AppImage on Linux, `test -f` of the bundle's `Contents/Info.plist` on macOS,
and `if exist` of `%ProgramFiles%\cursor\Cursor.exe` on Windows. The
version the module reports is the bundle's `CFBundleShortVersionString` on
macOS, the uninstall key's `DisplayVersion` on Windows, and the recipe's on
Linux. The module leaves the app's own updater as it is.

## The gateway

No row of the machine's AI tools setting reaches the app: cc-switch lists
no Grok Build desktop app ([../ai_tools.md](../ai_tools.md), "The tools").
A person signs in in the app itself. The app keeps each account's settings
and extensions in its `~/.cursor`.

## The uninstall

An uninstall removes the shortcut, `grok_build_desktop/` under the state
root, and on Windows runs the app's uninstaller where the mark stands. The
uninstaller runs from a copy of itself that may still hold its
`uninstall.log` in that folder when it returns, so the removal is tried
again once a second, up to 30 times. Its
line in a first install's Cancel dialog is "Each account's settings and extensions in
~/.cursor and its projects stay." `details` is `{version, has_module_copy}`, with `has_package_mark` on Windows while an install stands, and the module reads `running` once configured, as a command line program does ([../module_template.md](../module_template.md), "How a module runs"). Its journal is
the agent's lines that name the module ([../../agent.md](../../agent.md),
"Which modules each system runs").
