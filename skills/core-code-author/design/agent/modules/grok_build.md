# The Grok Build module

The `grok_build` module makes Grok Build, xAI's coding agent for the
terminal (Apache-2.0), ready for each enabled account on Linux, macOS
(13.5 or later) and Windows, each on amd64 and arm64, tested at 1.0.106. It
is a command line program ([../module_template.md](../module_template.md),
"The launcher and the account's `PATH`") whose copy npm installs into each
enabled account: `agent/neutrino_agent/modules/grok_build/` holds
`config.py`, `constants.py` and `hooks.py`, and `modules/shared/programs.py`
with CloudCLI's install does the rest. Its configuration is `{accounts:
[{account, password}]}`, as Codex's is ([codex.md](codex.md)). Its card is in
the catalog's `ai_agent` category, and its icon,
`images/icons/modules/grok_build.svg`, is a line glyph after Grok's ring and
slash ([../module_template.md](../module_template.md), "Icons").
The desktop app of the same name, formerly Cursor, is the module
`grok_build_desktop` ([grok_build_desktop.md](grok_build_desktop.md)).

## Node.js, and Grok Build installed per account

`data/manifests/grok_build.json` names two artifacts on every platform,
DeepSeek Harness's Node.js and the npm package:

| Artifact | `kind` | What it is | Where it lands |
| --- | --- | --- | --- |
| `node` | `tar_gz` on Linux and macOS, `zip` on Windows | the nodejs.org build of Node.js 24.22.3, as DeepSeek Harness's ([dsh.md](dsh.md)) | `grok_build/node/` in the state root, read and run by every account |
| `grok_build` | `npm`, `package` `@xai-official/grok`, `source_set` `npm` | the package at the module's version, its digest npm's `integrity` | `npm/` in each enabled account's Grok Build directory, installed by npm run as the account |

**The package's install script makes the program.** `@xai-official/grok`
holds npm's wrapper and names six platform packages as optional
dependencies, each holding the program as `bin/grok.br`, Brotli. Its
`postinstall` unpacks it with Node.js into `$GROK_HOME/bin/grok-<version>`
and points `$GROK_HOME/bin/grok` at it, `grok.exe` copied on Windows. The
agent is pure standard library and reads no Brotli, so npm installs the
package as each account, by CloudCLI's install with `grok_build` in place of
`cloudcli` ([cloudcli.md](cloudcli.md)): the step `npm {account}` before
each `account {account}`, the one npm layout in the account's Grok Build
directory, `~/.local/share/neutrino/agent/grok_build` on Linux,
`~/Library/Application Support/Neutrino/agent/grok_build` on macOS and
`%LOCALAPPDATA%\Neutrino\agent\grok_build` on Windows, and the failures
`download_failed {file, sources}`, `grok_build_npm_install_failed {account,
detail}` and `grok_build_install_out_of_memory {account}`. In the lab the
install took 46 seconds on Linux amd64, the module's Node.js included, and
left 511 MB in the account's Grok Build directory; on Windows 11 with
Defender on it took 183 seconds and left 639 MB, beside the installs of
MiniMax Code and Qoder CLI pressed at the same time.

| Rule | Reason |
| --- | --- |
| npm runs with `GROK_HOME` set to `grok_home/` in the account's Grok Build directory, so the program lands in `grok_home/bin/` there. | Unset, the script writes the program into the account's `~/.grok/bin/`, where the person's own copy lives. |
| A prefix holds a whole install once it holds npm's `package-lock.json`, `node_modules/@xai-official/grok/package.json` at the recipe's version and `grok_home/bin/grok`. | The program is the script's output, not a file of the package. |
| `verify` is the module's Node.js with `--version`. | Each account's install is that account's step, and the module is present once its Node.js is. |

## The launcher

`grok_build/bin/grok`, `grok.cmd` on Windows, starts the running account's
own `grok_home/bin/grok` with `GROK_DISABLE_AUTOUPDATER=1`. The program
reads `GROK_HOME` unset, so the account's settings and sessions stay in its
`~/.grok`, which a `grok` the person installed also reads.

| Rule | Reason |
| --- | --- |
| `GROK_DISABLE_AUTOUPDATER=1` is Grok Build's own switch off. | The hub's version list is the one updater ([../module_install.md](../module_install.md), "Module versions"). |

**The version moves in the hub.** The versions come from the `npm` feed of
`@xai-official/grok`: its dotted versions up to its `latest`, which leaves
out xAI's alpha builds, dotted numbers above `latest` under the `alpha` tag,
1.0.107 to 1.0.109 beside the tested 1.0.106 on 2026-12-09
([../module_install.md](../module_install.md), "Module versions").

**The gateway is the machine's AI tools setting.** The module writes no
settings file: every copy of Grok Build an account runs reads the
account's `~/.grok/config.toml`, which the setting writes while the
account's `grokbuild` row is on ([../ai_tools.md](../ai_tools.md)).

**An uninstall keeps every account's own files.** It removes
`grok_build/` under the state root, the record, and each enabled account's
line, `env.sh` and Windows entry, and keeps each account's Grok Build
directory and `~/.grok`. Its line in a first install's Cancel dialog is "Each
account's settings and sessions in ~/.grok stay, and so does its copy of
Grok Build in {data_dir}."

`details` is `{has_module_copy, version}`, `version` the oldest version an
enabled account's prefix holds.
