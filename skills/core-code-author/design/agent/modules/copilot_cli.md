# The Copilot CLI module

The `copilot_cli` module makes Copilot CLI, GitHub's coding agent for the
terminal, ready for each enabled account on Linux, macOS and Windows, each
on amd64 and arm64, tested at 1.0.123. Copilot CLI is proprietary, and
GitHub's terms in the package's `LICENSE.md` govern its use; no release of
Neutrino's carries it. It is a command line program
([../module_template.md](../module_template.md), "The launcher and the
account's `PATH`"): `agent/neutrino_agent/modules/copilot_cli/` holds
`config.py`, `constants.py` and `hooks.py`, and `modules/shared/programs.py`
does the rest. Its configuration is `{accounts: [{account, password}]}`,
`password` being the account's login, sent to a Windows machine alone
([../../protocol.md](../../protocol.md), "The account layer in the state").
Its card is in the catalog's `ai_agent` category, and its icon,
`images/icons/modules/copilot_cli.svg`, is a line glyph after Copilot's
head ([../module_template.md](../module_template.md), "Icons").

**The module's copy runs first for each enabled account.** Installing the
module and checking an account put the module's launcher folder first on
the account's `PATH`, as on a clean system: no copy of the person's is
looked for ([../../agent.md](../../agent.md), "Parallel, never take over").

**The module's copy is GitHub's npm package for the platform.**
`data/manifests/copilot_cli.json` names one artifact per platform, of kind
`tar_gz`: the tarball of `@github/copilot-<platform>`, `<platform>` being
`linux-x64`, `linux-arm64`, `darwin-x64`, `darwin-arm64`, `win32-x64` or
`win32-arm64`, with the `npm` set as its `source_set` and npm's integrity
as its digest ([../module_install.md](../module_install.md), "Sources"). The
tarball holds one program, `package/copilot`, `copilot.exe` on Windows, an
executable that carries Node.js and the program's own files, beside
`package.json`. The agent unpacks it without `package/` into
`copilot_cli/package/` under the state root, so the program is
`copilot_cli/package/copilot`.

| Rule | Reason |
| --- | --- |
| The artifact is the tarball of the platform's package, never of `@github/copilot`. | `@github/copilot` is npm's wrapper, a script that names the six platform packages as optional dependencies and starts the machine's one. |
| The module's installer fetches the package from the `npm` set alone. | Its three registries serve each tarball under the one integrity npm's upload fixed, and two of them serve mainland China. |
| On Linux the program needs glibc 2.28 or later. | It is the floor the program's own Node.js names, below the agent's 2.34 ([../../min_support.md](../../general/min_support.md)). |

The tarball is 170 MiB for linux-x64, and unpacked it is 247 MB, npm's
`unpackedSize` of 246,712,213 bytes. The program's first start unpacks
another 357 MB, the files it runs from ("The unpack the program makes").

**The unpack the program makes is the module's.** At its first start the
program unpacks its own files into `<folder>/pkg/<platform>/<version>/`,
`<folder>` being `COPILOT_PKG_CACHE_HOME`, or else `~/.cache/copilot`,
`~/Library/Caches/copilot` on macOS and `%LOCALAPPDATA%\copilot` on
Windows. The launcher sets `COPILOT_PKG_CACHE_HOME` to the module's
`package/` folder, and `verify` runs the program once with the same
variable, as root, so that one unpack is made inside the module's copy and
every account reads it.

| Rule | Reason |
| --- | --- |
| The variable names a folder of the module's copy, and `verify` makes the unpack. | Without it each account would unpack 357 MB into its own home at its first start. In the lab an account that cannot write the module's folder ran from root's unpack, and the program's one complaint was an `INFO` line that it could not make its lock file. |
| The unpack sits inside `package/`, which a version switch replaces whole. | A new version unpacks under its own `<version>`, and the old one goes with the old copy ([../module_install.md](../module_install.md), "Module versions"). |

**The version moves in the hub.** The tested version, 1.0.123, was the
version npm's `latest` dist-tag of `@github/copilot` named on 2026-12-08,
when GitHub's v1.0.123 release was its newest that is not a pre-release.
The versions and their digests come from the `npm` feed of each platform's
own package, its versions that are dotted numbers, which leaves the
`1.0.124-<n>` pre-releases out ([../module_install.md](../module_install.md),
"Module versions"). `verify` is `package/copilot` with `--version`, run
with the launcher's variables and with `HOME`, `USERPROFILE` on Windows, set
to `copilot_cli/verify_home/` under the state root, which the agent makes
beside the module's copy. The version the module reports is the
`version` of the copy's `package.json`.

**The launcher keeps the copy's updater off.** `copilot_cli/bin/copilot`,
`copilot.cmd` on Windows, sets `COPILOT_AUTO_UPDATE=false` and
`COPILOT_PKG_CACHE_HOME`, and starts `package/copilot` with its arguments.
Copilot CLI's own help names `--no-auto-update` or `COPILOT_AUTO_UPDATE=false`
as the switch that stops it downloading newer versions.

**The gateway is the machine's AI tools setting.** The module writes no
settings file: every copy of Copilot CLI an account runs reads the
account's `~/.copilot/providers.json` and `settings.json`, which the setting
writes while the account's `copilot` row is on ([../ai_tools.md](../ai_tools.md)),
and the tab's rows read that row. With the row off a person signs in with
GitHub in the program itself. Copilot CLI keeps its settings in the
account's `~/.copilot`.

**An uninstall keeps every account's own files.** It removes
`copilot_cli/` under the state root, the unpack the program made among it,
the record, and each enabled account's line, `env.sh` and Windows entry as
[../module_install.md](../module_install.md), "What an uninstall removes",
says. Its line in a first install's Cancel dialog is "Each account's settings in
~/.copilot stay, and so does a copy of Copilot CLI installed outside this
module."

`details` is `{has_module_copy, version}`, as Claude Code's is
([claude_code.md](claude_code.md)). An apply refuses what Claude Code's
refuses. Its journal is the agent's lines that name the module
([../../agent.md](../../agent.md), "Which modules each system runs").
