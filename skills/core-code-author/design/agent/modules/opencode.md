# The OpenCode module

The `opencode` module makes OpenCode, Anomaly's open source coding agent for
the terminal (MIT), ready for each enabled account on Linux, macOS and
Windows, each on amd64 and arm64, tested at 2.4.2. It is a command line
program ([../module_template.md](../module_template.md), "The launcher and the
account's `PATH`"): `agent/neutrino_agent/modules/opencode/` holds `config.py`,
`constants.py` and `hooks.py`, and `modules/shared/programs.py` does the
rest. Its configuration is `{accounts: [{account, password}]}`, `password`
being the account's login, sent to a Windows machine alone
([../../protocol.md](../../protocol.md), "The account layer in the state").

**The module's copy runs first for each enabled account.** Installing the
module and checking an account put the module's launcher folder first on
the account's `PATH`, as on a clean system: no copy of the person's is
looked for ([../../agent.md](../../agent.md), "Parallel, never take over").

**The module's copy is the publisher's npm package for the platform.**
`data/manifests/opencode.json` names one artifact per platform, of kind
`tar_gz`: the tarball of `@opencode/cli-<platform>`, the `linux-x64-baseline`,
`linux-arm64`, `darwin-x64-baseline`, `darwin-arm64`,
`windows-x64-baseline` or `windows-arm64` package, with the `npm` set as its
`source_set` and npm's integrity as its digest
([../module_install.md](../module_install.md), "Sources"). The tarball holds
`bin/opencode`, `bin/opencode.exe` on Windows, and `package.json`, both
under `package/`, and the agent unpacks it without that directory into
`opencode/package/` under the state root, so the program is
`opencode/package/bin/opencode`.

| Rule | Reason |
| --- | --- |
| The module's installer fetches the platform's npm package from the `npm` set, never from OpenCode's GitHub release or `opencode.ai/v2/install`. | One source set serves every tool module, its three registries serve each tarball under the one integrity npm's upload fixed, and two of them, npmmirror and Tencent's mirror, serve mainland China. On 2026-11-28 all three served `@opencode/cli-linux-x64-baseline` at 2.4.2. |
| The packages are the `@opencode/cli` family, never the `opencode-ai` one. | OpenCode 2 is published under `@opencode/cli` and `@opencode/cli-<platform>`, from 2.0.0 on. On 2026-11-28 npm's `latest` of `@opencode/cli` named 2.4.2, the version of GitHub's v2.4.2 release, while `opencode-ai` and `opencode-<platform>` held 1.x alone, their `latest` 1.19.6. |
| The artifact is the tarball of the platform's package, never of `@opencode/cli`. | `@opencode/cli@2.4.2` holds a 229-byte placeholder `bin/opencode.exe` and a `postinstall.mjs` that runs npm to fetch the platform's package and copies its program over the placeholder. |
| On amd64 the artifact is the `-baseline` build on every system. | The baseline build runs on a processor without AVX2, and npm's `postinstall.mjs` takes it where `/proc/cpuinfo`, `sysctl` or Windows reports no AVX2. One artifact per platform has to run on every machine of it. At 2.4.2 the two amd64 builds of Linux hold the same program, byte for byte. |
| On Linux the artifact is the glibc build, never the `-musl` one. | The musl build runs only where the system's loader is musl's. The glibc build names glibc 2.17 at most, below the agent's floor of 2.34 ([../../min_support.md](../../general/min_support.md)). |

The tarball is 124.1 MiB for linux-x64-baseline, 122.3 MiB for linux-arm64,
110.0 MiB for darwin-x64-baseline, 109.9 MiB for darwin-arm64, 126.5 MiB for
windows-x64-baseline and 119.6 MiB for windows-arm64. Unpacked it is the one
program, npm's `unpackedSize` of 275,282,340 bytes for linux-x64-baseline,
and 240 to 279 MB on the other platforms. That is the disk the module's copy
takes under the state root, once per machine whatever the number of
accounts, and a version switch holds a second copy beside it until the new
one passes `verify` ([../module_install.md](../module_install.md), "Module
versions").

**The version moves in the hub.** The tested version, 2.4.2, was the
version npm's `latest` dist-tag of `@opencode/cli` named on 2026-11-28. The
versions and their digests come from the `npm` feed of each platform's own
package, `@opencode/cli-<platform>`, read from registry.npmjs.org: its
versions that are dotted numbers, 2.0.0 and every later one, which leaves
the `0.0.0-<channel>-<number>` builds of the `dev` and `beta` channels out
([../module_install.md](../module_install.md), "Module versions"). `verify`
is `package/bin/opencode` with `--version`, which prints `opencode v2.4.2`.
The agent
runs it with `HOME` set to `opencode/verify_home/` under the state root,
`USERPROFILE` on Windows, which it makes beside the module's copy.

| Rule | Reason |
| --- | --- |
| `verify` runs with the home folder pointing into the module's directory. | Every start of OpenCode, `--version` too, makes `.config/opencode`, `.local/share/opencode/log`, `.local/share/opencode/repos`, `.local/state/opencode` and `.cache/opencode/bin` in its home folder, which it reads from `HOME`, `USERPROFILE` on Windows. With the variable it writes under `verify_home/` alone, and an uninstall removes it with the module's directory. |

**The launcher keeps the copy's update check off.** `opencode/bin/opencode`,
`opencode.cmd` on Windows, sets `OPENCODE_DISABLE_AUTOUPDATE=1` and starts
`package/bin/opencode` with its arguments. OpenCode's check at start installs
nothing for the module's copy. Its `update` setting is `notify` unless the
account's `opencode.json` names another, which the module does not write,
and while the variable is `1` the check that runs at start and every 10
minutes after returns before it reads that setting, so the copy asks no
registry for a version and shows no "/update to install" line
(`packages/cli/src/services/updater.ts` of v2.4.2). An install runs by the
method OpenCode finds for the copy it runs: a copy at `~/.opencode/bin/opencode`
is the install script's, one under a Homebrew `Cellar` Homebrew's, one under
WinGet's `packages` WinGet's, and one whose `package.json` beside `bin/`
names `@opencode/cli` npm's, pnpm's, bun's, yarn's or vp's. The module's copy
is none of these: its `package.json` names `@opencode/cli-<platform>`. So
`update: auto`, `opencode upgrade` and `/update` find no method and install
nothing, and `opencode upgrade --method <method>` installs a copy of the
account's own and never writes the module's, which is root's.

**The gateway is the machine's AI tools setting.** The module writes no
settings file: both copies read the account's
`~/.config/opencode/opencode.json`, to which the setting adds the hub as the
provider `neutrino` while the account's `opencode` row is on, and the top-level
`model`, `neutrino/<model>`, when the file names no `model`, so either copy
starts on the account's model ([../ai_tools.md](../ai_tools.md)). OpenCode 2
reads `opencode.json` and then `opencode.jsonc` in that folder, the second
winning a key both name, and it reads the keys cc-switch writes, `provider`
and the string `model`, as its own `providers` and `model`, leaving the
file as it is. OpenCode 1.19.5, starting on a file that held TUI settings
such as `theme`, moved them into `tui.json` and kept the file as it was in
`opencode.json.tui-migration.bak` beside it, with the account's own file
mask, mode 664 on Ubuntu 22.04. While the switch is on, such a backup holds
the hub's provider with the gateway key, and the switch back takes it away
as the account. A backup without the hub's provider stays.

**The sessions move forward with the version.** OpenCode keeps an
account's sessions in `~/.local/share/opencode/opencode.db`, under the
account's home on every system. The first start of OpenCode 2 on a database
of 1.x copies every session into its own tables, `session_v2` and
`session_message`, once, and leaves the tables of 1.x as they were: a
session made under 1.19.5 is listed and continued under 2.4.2 with its
messages. OpenCode 1.19.5 started again on that database lists the sessions
of before the upgrade alone, as they were then, and none made or continued
under 2. On a database OpenCode 2 made, 1.19.5 does not start: "Database is
not empty and has no session table".

| Rule | Reason |
| --- | --- |
| The manifest names `is_data_forward_only`, so the module installs no version older than the newest it has run on the machine ([../module_install.md](../module_install.md), "Module versions"). | OpenCode 2 copies the sessions once, so a session made or continued under 1.x afterwards never reaches 2, and 1.x does not start on a database 2 made. |
| The version list holds 2.x alone, since the feed of `@opencode/cli-<platform>` names no 1.x. A machine whose `modules.json` names a 1.x version installs the tested version, as for any version the feeds do not list. | 1.x is published under other packages, and a 1.x copy sees none of the sessions made or continued under 2. |

**CloudCLI does not reach the module's copy, and Codeg runs it.** The `PATH`
of CloudCLI's service names no launcher folder ([cloudcli.md](cloudcli.md),
"The service's `PATH` names directories, never a tool"). Codeg runs OpenCode
2 alone, and runs the module's copy whenever it holds no copy of its own: on
Linux and macOS its service's `PATH` names this module's launcher folder, and
on Windows the account's own `PATH` does once this module enables the
account ([codeg.md](codeg.md), "Its agents are ACP adapters"). Neither
requires this module.

**An uninstall keeps every account's own files.** It removes `opencode/`
under the state root, the record, and each enabled account's line, `env.sh`
and Windows entry as [../module_install.md](../module_install.md), "What an
uninstall removes", says. Its line in a first install's Cancel dialog is "Each
account's settings in ~/.config/opencode stay, and so does a copy of
OpenCode installed outside this module."

`details` is `{has_module_copy, version}`, as Claude Code's is ([claude_code.md](claude_code.md)). An apply refuses what
Claude Code's refuses ([claude_code.md](claude_code.md)). Its journal is the
agent's lines that name the module ([../../agent.md](../../agent.md), "Which
modules each system runs").
