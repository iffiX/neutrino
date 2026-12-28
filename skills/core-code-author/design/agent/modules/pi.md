# The pi module

The `pi` module makes pi, Earendil's open source minimal coding agent for
the terminal (MIT), ready for each enabled account on Linux, macOS and
Windows, each on amd64 and arm64, tested at 1.8.0. It is a command line
program ([../module_template.md](../module_template.md), "The launcher and
the account's `PATH`"): `agent/neutrino_agent/modules/pi/` holds
`config.py`, `constants.py` and `hooks.py`, and `modules/shared/programs.py`
does the rest. Its configuration is `{accounts: [{account, password}]}`,
`password` being the account's login, sent to a Windows machine alone
([../../protocol.md](../../protocol.md), "The account layer in the state").
Its card is in the catalog's `ai_agent` category, and its icon,
`images/icons/modules/pi.svg`, is a line glyph after pi's block P
([../module_template.md](../module_template.md), "Icons").

**The module's copy runs first for each enabled account.** Installing the
module and checking an account put the module's launcher folder first on
the account's `PATH`, as on a clean system: no copy of the person's is
looked for ([../../agent.md](../../agent.md), "Parallel, never take over").

**The module's copy is the archive of pi's GitHub release.** pi is
published by `earendil-works/pi` on GitHub, the repository its own
documentation and its npm package `@earendil-works/pi-coding-agent` name.
`data/manifests/pi.json` names one artifact per platform: `pi-linux-x64`,
`pi-linux-arm64`, `pi-darwin-x64` and `pi-darwin-arm64`, each a
`.tar.gz` of kind `tar_gz`, and `pi-windows-x64` and `pi-windows-arm64`,
each a `.zip` of kind `zip`, its digest the one GitHub's API gives the
asset, which the release's `SHA256SUMS` names too. A tarball holds its
files under `pi/`, a zip at its top; the agent unpacks either into
`pi/package/` under the state root, so the program is `pi/package/pi`,
`pi.exe` on Windows, beside its `package.json`, `theme/`, `native/` and
the rest of the release.

| Rule | Reason |
| --- | --- |
| The artifact is the release's archive, a program with its runtime inside, never the npm package. | The npm package runs on a Node.js of 22.19 or later that the module would have to hold, and the release's archive runs alone. |
| GitHub's release is the one source of the archives. | No mirror serves them, and no other address of the publisher's does. |
| On Linux the program needs glibc 2.17 or later. | It is below the agent's floor of 2.34 ([../../min_support.md](../../general/min_support.md)). |

The tarball is 56 MiB for linux-x64 and unpacks to 126 MB, once per machine
whatever the number of accounts.

**The version moves in the hub.** The tested version, 1.8.0, was the newest
release of `earendil-works/pi` on GitHub on 2026-12-08. The versions and
their digests come from the `github` feed of the repository, its tags
`v<version>` ([../module_install.md](../module_install.md), "Module
versions"). `verify` is `package/pi` with `--version`, which writes nothing
in a home folder. The version the module reports is the `version` of the
copy's `package.json`.

**The launcher keeps the copy's update check off.** `pi/bin/pi`, `pi.cmd`
on Windows, sets `PI_SKIP_VERSION_CHECK=1` and starts `package/pi` with its
arguments. pi asks for its newest version at start unless the variable is
set, and replaces a copy itself only under the folder its own install
script installs to, so the module's copy is never replaced.

**The gateway is the machine's AI tools setting.** The module writes no
settings file: every copy of pi an account runs reads the account's
`~/.pi/agent/models.json`, which the setting writes while the account's `pi`
row is on ([../ai_tools.md](../ai_tools.md)), and the tab's rows read that
row. With the row off a person gives pi a provider and its key in pi
itself. pi keeps its settings in the account's `~/.pi/agent`.

**An uninstall keeps every account's own files.** It removes `pi/` under
the state root, the record, and each enabled account's line, `env.sh` and
Windows entry as [../module_install.md](../module_install.md), "What an
uninstall removes", says. Its line in a first install's Cancel dialog is "Each
account's settings in ~/.pi stay, and so does a copy of pi installed
outside this module."

`details` is `{has_module_copy, version}`, as Claude Code's is
([claude_code.md](claude_code.md)). An apply refuses what Claude Code's
refuses. Its journal is the agent's lines that name the module
([../../agent.md](../../agent.md), "Which modules each system runs").
