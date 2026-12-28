# The Antigravity CLI module

The `agy` module makes Antigravity CLI, Google's coding agent for the
terminal, ready as `agy` for each enabled account on Linux, macOS and
Windows, each on amd64 and arm64, tested at 1.5.27. Antigravity CLI is
proprietary, its repository names no licence, and Google's terms govern its
use; no release of Neutrino's carries it. It is a command line program
([../module_template.md](../module_template.md), "The launcher and the
account's `PATH`"): `agent/neutrino_agent/modules/agy/` holds `config.py`,
`constants.py` and `hooks.py`, and `modules/shared/programs.py` does the
rest. Its configuration is `{accounts: [{account, password}]}`, `password`
being the account's login, sent to a Windows machine alone
([../../protocol.md](../../protocol.md), "The account layer in the state").
Its card is in the catalog's `ai_agent` category, and its icon,
`images/icons/modules/agy.svg`, is a line glyph after Antigravity's arch
([../module_template.md](../module_template.md), "Icons").

**The module's copy runs first for each enabled account.** Installing the
module and checking an account put the module's launcher folder first on
the account's `PATH`, as on a clean system: no copy of the person's is
looked for ([../../agent.md](../../agent.md), "Parallel, never take over").

**The module's copy is the archive of the GitHub release.**
`data/manifests/agy.json` names one artifact per platform from the release
of `google-antigravity/antigravity-cli`: `agy_cli_linux_x64`,
`agy_cli_linux_arm64`, `agy_cli_mac_x64` and `agy_cli_mac_arm64`, each a
`.tar.gz` of kind `tar_gz`, and `agy_cli_windows_x64` and
`agy_cli_windows_arm64`, each a `.zip` of kind `zip`, its digest the one
GitHub's API gives the asset. Each holds one program, `antigravity`,
`antigravity.exe` on Windows, and the agent unpacks it into `agy/package/`
under the state root. The publisher's install script puts the same program
on a person's `PATH` as `agy`, so the module's launcher is named `agy`.

| Rule | Reason |
| --- | --- |
| On Linux the artifact is the glibc build, never the `_musl` one. | The musl build runs only where the system's loader is musl's. The glibc build needs glibc 2.26 or later, below the agent's floor of 2.34 ([../../min_support.md](../../general/min_support.md)). |
| GitHub's release is the one source of the archives. | No mirror serves them. The install script reads each platform's file from an update service of Google's whose address names no version. |

The tarball is 105 MiB for linux-x64 and unpacks to one program of 323 MB,
once per machine whatever the number of accounts.

**The version moves in the hub.** The tested version, 1.5.27, was the
newest release of `google-antigravity/antigravity-cli` on GitHub on
2026-12-09; the publisher releases about once a day. The versions and their
digests come from the `github` feed of the repository, whose tags are the
bare version ([../module_install.md](../module_install.md), "Module
versions"). `verify` is `package/antigravity` with `--version`, which
prints the version and writes nothing in a home folder. The archive holds
no `package.json`, so the version the module reports is the one the
program prints, read once for each copy.

**The launcher keeps the copy's updater off.** `agy/bin/agy`, `agy.cmd` on
Windows, sets `AGY_CLI_DISABLE_AUTO_UPDATE=true` and starts
`package/antigravity` with its arguments; Antigravity's documentation names
the variable as the one that turns its automatic update off.

**The gateway is the machine's AI tools setting.** The module writes no
settings file: every copy of Antigravity CLI an account runs reads the
account's `~/.gemini/config/config.json`, which the setting writes while the
account's `agy` row is on ([../ai_tools.md](../ai_tools.md)), and the tab's
rows read that row. With the row off a person signs in with Google, or
gives it a Gemini API key, in the program itself. Antigravity CLI keeps its
settings in the account's `~/.gemini/antigravity-cli`.

**An uninstall keeps every account's own files.** It removes `agy/` under
the state root, the record, and each enabled account's line, `env.sh` and
Windows entry as [../module_install.md](../module_install.md), "What an
uninstall removes", says. Its line in a first install's Cancel dialog is "Each
account's settings in ~/.gemini/antigravity-cli stay, and so does a copy of
Antigravity CLI installed outside this module."

`details` is `{has_module_copy, version}`, as Claude Code's is
([claude_code.md](claude_code.md)). An apply refuses what Claude Code's
refuses. Its journal is the agent's lines that name the module
([../../agent.md](../../agent.md), "Which modules each system runs").
