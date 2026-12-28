# The OpenIDEA module

The `openidea` module installs OpenIDEA, an open-source IDE after IntelliJ
IDEA from `l0ng-ai/openidea` (Apache-2.0), tested at 0.1.63, on Linux, macOS
and Windows, each on amd64 and arm64. It has two components
([../module_template.md](../module_template.md)): `web`, OpenIDEA's
`openidea-server --web` once per enabled account behind the agent's
forwarder, and `desktop`, OpenIDEA's desktop program. It is a program run as
a person's account: `agent/neutrino_agent/modules/openidea/` holds
`config.py`, `constants.py` and `hooks.py`, and `modules/shared/` does the
rest. Its configuration is `{instances: [{account, secret, password,
local_name, cookie_name, programs}]}`, and the agent takes each instance's
port, the forwarder's, itself from 3401 up
([../../protocol.md](../../protocol.md), "The account layer in the state").
Its card is in the catalog's `ai_editor` category, and its icon,
`images/icons/modules/openidea.svg`, is a line glyph after OpenIDEA's
rounded square with its `oi` letters.

## The files

`data/manifests/openidea.json` names three artifacts on every platform, all
on the `hub` method with GitHub's digests:

| Artifact | Component | What the machine receives | Made from |
| --- | --- | --- | --- |
| `server` | `web` | a tarball holding `openidea-server`, `.exe` on Windows, unpacked into `server/` | `openidea-server-<system>-<arch>.gz` by the recipe `openidea_server` |
| `frontend` | `web` | a tarball holding the web front end, unpacked into `dist/` | `OpenIDEA_<version>_amd64.deb` by the recipe `openidea_frontend` |
| `desktop` | `desktop` | Linux: `OpenIDEA_<version>_amd64.AppImage` or `_aarch64`; Windows: `OpenIDEA_<version>_x64_en-US.msi` or `_arm64_en-US`; macOS: `OpenIDEA_<version>_aarch64.dmg` or `_x64` | the release asset itself |

The server and the front end are files the hub makes
([../module_install.md](../module_install.md), "A file the hub makes"). In
the lab the hub made one server in about 11 seconds and 0.1.63's front end
in 8 seconds.

| Rule | Reason |
| --- | --- |
| The feed is OpenIDEA's GitHub releases, from 0.1.54 on (`min_release`). | `openidea-server --web` exists from 0.1.54 on, and a version is listed only when every artifact of the platform's entry is found. |
| A Windows machine lists versions from 0.1.63 on. | OpenIDEA publishes no Windows `openidea-server` before 0.1.63. |
| One front end serves every platform: each entry's `frontend` is made from the amd64 deb. | The front end is the same files on every system. |
| The manifest names `web_share: {guest_login: run_account}`. | The page has one user, the account it runs as. |

## The desktop program

| System | Install | Shortcut | `verify` of `desktop` |
| --- | --- | --- | --- |
| Linux | the AppImage kept as `OpenIDEA.AppImage` in the module's directory, never run to unpack | `neutrino-openidea.desktop`, its `Exec` setting `APPIMAGE_EXTRACT_AND_RUN=1`, its icon the one the AppImage carries, read out of its zstd image through the system's `zstd` ([../module_template.md](../module_template.md), "Shortcuts") | `test -x /var/lib/neutrino/agent/openidea/OpenIDEA.AppImage` |
| Windows | the msi installed for the machine, into `%ProgramFiles%\OpenIDEA` | none of the module's: the msi makes its own in the Start menu and on the desktop | `%ProgramFiles%\OpenIDEA\openidea.exe` exists |
| macOS | the dmg's `OpenIDEA.app` copied whole to `desktop/OpenIDEA.app` in the module's directory, keeping the bundle's name ([../module_install.md](../module_install.md), "Artifacts") | `/Applications/OpenIDEA.app`, a link to `desktop/OpenIDEA.app` | `desktop/OpenIDEA.app/Contents/MacOS/openidea` is executable |

| Rule | Reason |
| --- | --- |
| An AppImage runs with `APPIMAGE_EXTRACT_AND_RUN=1`. | An AppImage mounts itself through FUSE, which many systems lack; the variable has it unpack itself to a temporary folder instead. |
| Each Linux family has its own entry, `linux-debian-<arch>`, `linux-rhel-<arch>` and `linux-arch-<arch>`, whose `packages` install the GL libraries the AppImage loads, `libEGL.so.1` and `libGLESv2.so.2`: `libegl1` and `libgles2` on Debian, `libglvnd-egl` and `libglvnd-gles` on RHEL, `libglvnd` on Arch. `linux-<arch>` serves another family with no GL library. Every Linux entry also installs `zstd`, for the shortcut's icon. The packages install with either component, and an uninstall keeps them ([../module_install.md](../module_install.md), "Install methods"). | The AppImage carries neither library, and on Ubuntu 22.04 it did not start until `libegl1` and `libgles2` were installed. A `hub` entry's `packages` belong to the whole entry. |
| The Windows entry names no program for a shortcut. | A second shortcut of the module would stand beside the msi's own. |
| On Windows the module writes the file `package_mark` in its directory before it runs the msi, and drops it when no `%ProgramFiles%\OpenIDEA\openidea.exe` stands afterwards. Where that program stands and no mark does, the module runs no msi, and neither a version change, the desktop component taken off, nor an uninstall removes it. | An OpenIDEA the person installed from the same msi is the person's ([../../agent.md](../../agent.md), "Parallel, never take over"), as Grok Build Desktop's install is ([grok_build_desktop.md](grok_build_desktop.md)). |
| While the program stands and the desktop component is chosen, `details` carries `has_package_mark`, false for the person's copy. The hub then lists that machine's one version, locked, refuses `version/set` with `version_locked`, and leaves it out of the automatic update, as for a person's Podman ([containers.md](containers.md)). | The module installs no version over a person's copy, so a version offered there would change nothing. |

## The service

The account service layer runs each instance as its account, in the
account's home, under `umask 077`, its environment written from scratch and
root-only, its output discarded:

```text
<state>/openidea/server/openidea-server --web
```

| Variable | Value | Why |
| --- | --- | --- |
| `OPENIDEA_HOST` | `127.0.0.1` | the page listens on loopback alone |
| `OPENIDEA_PORT` | the page's port | a free loopback port the agent picks at the instance's first start and keeps in its record |
| `OPENIDEA_WEB_DIR` | `<state>/openidea/dist` | the front end the hub made |
| `OPENIDEA_WEB_TOKEN` | the unpadded base64url of HMAC-SHA256 of the instance's secret over `neutrino openidea token` | the page's own token, which the forwarder derives again and no person types |
| `HOME` | the account's home | OpenIDEA keeps its settings and project data in `~/.openidea` |
| `PATH` | the launcher folders of the command line programs the account is enabled in, then the account's `~/.local/bin` and `~/bin`, then the system's directories; on Windows those folders, then the account's own `PATH` | the coding agents OpenIDEA starts are found by name ("The coding agents") |

| Rule | Reason |
| --- | --- |
| The token travels in the environment and never on the command line, and the output is discarded. | Any account reads a process's command line, and the server prints its access address with the token at its start. |
| Another account of the machine reaches the page's port, and the page answers it only with the instance's token. | `openidea-server` listens on TCP alone. |
| Five failed logins in a minute from one address lock the page's logins for a minute, and every request through the forwarder comes from `127.0.0.1`. | Another account guessing tokens on the page's port can hold off a new sign-in for that minute; a browser holding its cookie keeps working. |
| The state names no instance while the machine's components leave out `web`. | A desktop-only choice runs no service. |

## The forwarder trades a token for OpenIDEA's own login

The forwarder listens on `127.0.0.1` at the instance's port:

| A request | The forwarder |
| --- | --- |
| holds `?tkn=<token>` that verifies | posts `{"token": <page token>}` to the page's `/api/auth`, sets the `openidea_token` cookie the page returns on the browser under the instance's `cookie_name`, and redirects to the same path without the token; 502 when the page sets none |
| holds `?tkn=<token>` that does not verify, has expired or was spent | 401 |
| holds the cookie `cookie_name` | passed on with that cookie renamed `openidea_token` |
| holds neither | 401 |

The page's cookie is a session of the page's run, not the token, and a
restart of the service ends it. The page's WebSocket checks `Origin` against
`Host`, which the forwarder passes on unchanged.

With the agent's own hooks and forwarder in front of 0.1.63 in a
container, headless Chromium read 401 with no token, the page after a token,
its cookie `HttpOnly` with no `tkn` left in the address, and 401 for the
same token again. With no project the page opens on OpenIDEA's welcome
page, and **Open** with **Trust Project** opened a folder of the account's.
An edit to `README.md` saved to the account's file, and the terminal ran a
login shell as the account with `umask` 0077.

## The coding agents

OpenIDEA runs coding agents it finds on its `PATH`, Claude Code as `claude`
and Codex as `codex app-server` among them, and talks to them over the
Agent Client Protocol. The launcher folders on the service's `PATH` make
the copies of the command line program modules the ones OpenIDEA runs,
whether or not a person installed a copy of their own. A stand-in
`codex` in Codex's launcher folder was the one agent the **New Task** list
offered.

**The gateway is the machine's AI tools setting.** The module writes no
settings file: the agents OpenIDEA starts read the account's
`~/.claude/settings.json` and `~/.codex/config.toml`, the files the
setting writes while the account's `claude` and `codex` rows are on, so
those rows cover OpenIDEA's tasks ([../ai_tools.md](../ai_tools.md)). A
provider a person sets in OpenIDEA's **Settings › Agents › Providers** wins
over those files for new tasks.

**The version is the one the web server prints.** `details` carries
`version`, the second word of `openidea-server --version`, such as `0.1.63`
of `openidea-server 0.1.63 (protocol 5)`, read once per server file; on a
Mac with the desktop program alone it is the bundle's
`CFBundleShortVersionString`.

**An uninstall keeps every account's own files.** Its line in the uninstall
dialog is "Each account's settings and project data in ~/.openidea stay, and
so do the projects themselves."
