# The Gemini CLI module

The `gemini_cli` module makes Gemini CLI, Google's open source coding agent
for the terminal (Apache-2.0), ready for each enabled account on Linux
(amd64 and arm64), macOS (arm64 and amd64, macOS 13.5 or later) and Windows
(amd64 and arm64), tested at 0.73.0. It is a command line program
([../module_template.md](../module_template.md), "The launcher and the
account's `PATH`"): `agent/neutrino_agent/modules/gemini_cli/` holds
`config.py`, `constants.py` and `hooks.py`, and `modules/shared/programs.py`
does the rest. Its configuration is `{accounts: [{account, password}]}`,
`password` being the account's login, sent to a Windows machine alone
([../../protocol.md](../../protocol.md), "The account layer in the state").
Its card is in the catalog's `ai_agent` category, and its icon,
`images/icons/modules/gemini_cli.svg`, is a line glyph after Gemini's star
([../module_template.md](../module_template.md), "Icons").

**The module's copy runs first for each enabled account.** Installing the
module and checking an account put the module's launcher folder first on
the account's `PATH`, as on a clean system: no copy of the person's is
looked for ([../../agent.md](../../agent.md), "Parallel, never take over").

**The module's copy is the npm bundle and a Node.js of its own.**
`data/manifests/gemini_cli.json` names two artifacts on every platform:

| Artifact | `kind` | What it is | Where it lands |
| --- | --- | --- | --- |
| `node` | `tar_gz` on Linux and macOS, `zip` on Windows | the nodejs.org build of Node.js 24.22.3 for the platform, the release DeepSeek Harness pins ([dsh.md](dsh.md)), its digest from `SHASUMS256.txt`, its sources nodejs.org and then npmmirror's copy | `gemini_cli/node/` in the state root, without the archive's top directory |
| `gemini` | `tar_gz`, `source_set` `npm` | the tarball of `@google/gemini-cli` at the module's version, its digest npm's integrity | `gemini_cli/package/` without `package/`, so the program is `package/bundle/gemini.js` |

| Rule | Reason |
| --- | --- |
| The bundle's tarball is unpacked as an archive, with no npm run. | `@google/gemini-cli` is one bundle, `bundle/gemini.js` and the files beside it, and names no dependency; its optional native packages, a terminal emulator and a keychain binding, are not installed, and the program runs without them. A command line program is one copy every account runs and none can change ([../module_install.md](../module_install.md), "Artifacts"). |
| The module holds its own Node.js 24.22.3, the one release every module that needs Node.js 24 pins. | The package names `engines.node` `>=20`, and two modules that need one runtime each hold it ([../module_install.md](../module_install.md), "Dependencies"). |
| The macOS entries name `min_version` 13.5. | Node.js 24's builds run on macOS 13.5 or later, as DeepSeek Harness's do. |

The tarball is 20 MiB and unpacks to 96 MB; Node.js takes about 190 MB
beside it. That is the disk the module's copy takes under the state root,
once per machine whatever the number of accounts.

**The launcher runs the bundle with the module's Node.js.**
`gemini_cli/bin/gemini`, `gemini.cmd` on Windows, starts `node/bin/node`,
`node\node.exe` on Windows, with `package/bundle/gemini.js` and its
arguments, and sets nothing.

**The updater off in the account's settings.** Each `account {account}`
step writes `general.enableAutoUpdate: false` and
`general.enableAutoUpdateNotification: false` into the account's
`~/.gemini/settings.json`, as the account, every other key as it was, as
Qoder CLI's module writes its own ([qoder_cli.md](qoder_cli.md)). A file
that is no JSON object, or holds a comment, is left as it is, and the log
names it.

| Rule | Reason |
| --- | --- |
| The copy's updater is turned off in the account's own settings, never by a variable. | Gemini CLI reads no variable that turns its update off. Its updater, on, runs `npm install -g @google/gemini-cli@latest` for a copy it takes for npm's, which writes nothing of the module's but puts a second copy where npm installs globally. |
| No system settings file carries it. | Gemini CLI reads a system settings file only when the file and every folder above it, the drive's root aside, are owned by root, SYSTEM or the administrators and writable by nobody else. `C:\ProgramData` lets the Users group create files, so on Windows Gemini CLI skipped the module's file and printed a warning at every start, and one place serves every system. |
| Once a switch back of the account's `gemini` row has written `settings.json` back as it was before the row's first switch, the agent writes the two keys into it again, as the account, while the module is installed and enables the account ([../ai_tools.md](../ai_tools.md), "The account's own files come back byte for byte"). | The AI tools setting puts back each file it switched byte for byte, and the file as it was before can hold the updater on. |

**The version moves in the hub.** The tested version, 0.73.0, was the
version npm's `latest` dist-tag of `@google/gemini-cli` named on
2026-12-08. The versions and their digests come from the `npm` feed of the
package, its versions that are dotted numbers, which leaves the nightly and
preview builds out ([../module_install.md](../module_install.md), "Module
versions"). `verify` is the module's Node.js running
`package/bundle/gemini.js` with `--version`, with `HOME`, `USERPROFILE` on
Windows, set to `gemini_cli/verify_home/`
under the state root, since every start of Gemini CLI, `--version` too,
makes `~/.gemini`. The version the module reports is the `version` of the
copy's `package.json`.

**The gateway is the machine's AI tools setting.** Every copy of Gemini
CLI an account runs reads the account's `~/.gemini/.env` and
`settings.json`, which the setting writes while the account's `gemini` row
is on ([../ai_tools.md](../ai_tools.md)), and the tab's rows read that row.

**An uninstall keeps every account's own files.** It removes
`gemini_cli/` under the state root, the record, and each enabled account's
line, `env.sh` and Windows entry as [../module_install.md](../module_install.md),
"What an uninstall removes", says. Its line in a first install's Cancel dialog is
"Each account's settings in ~/.gemini stay, and so does a copy of Gemini
CLI installed outside this module."

`details` is `{has_module_copy, version}`, as Claude Code's is
([claude_code.md](claude_code.md)). An apply refuses what Claude Code's
refuses. Its journal is the agent's lines that name the module
([../../agent.md](../../agent.md), "Which modules each system runs").
