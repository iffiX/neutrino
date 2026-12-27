# The MiniMax Code module

The `minimax_code` module makes MiniMax Code, MiniMax's coding agent for the
terminal (MIT), ready for each enabled account on Linux, macOS (13.5 or
later) and Windows, each on amd64 and arm64, tested at 0.8.5. Its command
is `mcode`. It is a command line program whose copy npm installs into each
enabled account, as Grok Build's is ([grok_build.md](grok_build.md)):
`agent/neutrino_agent/modules/minimax_code/` holds `config.py`,
`constants.py` and `hooks.py`. Its configuration is `{accounts: [{account,
password}]}`. Its card is in the catalog's `ai_agent` category, and its
icon, `images/icons/modules/minimax_code.svg`, is a line glyph after
MiniMax's wave.

## Node.js, and MiniMax Code installed per account

`data/manifests/minimax_code.json` names DeepSeek Harness's Node.js 24.22.3
as `node` and the npm package `@minimax-ai/code` as `minimax_code`, on the
`npm` set with npm's integrity as its digest. npm installs the package as
each enabled account by CloudCLI's install with `minimax_code` in place of
`cloudcli` ([cloudcli.md](cloudcli.md)), into the account's MiniMax Code
directory, `~/.local/share/neutrino/agent/minimax_code` on Linux and its
equivalents on macOS and Windows. Its failures are `download_failed {file,
sources}`, `minimax_code_npm_install_failed {account, detail}` and
`minimax_code_install_out_of_memory {account}`. In the lab the install took
40 seconds on Linux amd64, the module's Node.js included, and left 430 MB in
the account's directory; on Windows 11 with Defender on it ended 305 seconds
after its press, beside Grok Build's and Qoder CLI's, and left 414 MB.

| Rule | Reason |
| --- | --- |
| The package's `hosts` name better-sqlite3's binary hosts, its GitHub release and then npmmirror's copy, and the probe reads its 12.11.1 build for Node.js 24's ABI 137, as CloudCLI's do for its own version ([../module_install.md](../module_install.md), "Sources"). | The package depends on better-sqlite3 12.11.1 as an optional package, whose install script fetches its prebuilt binary from that host. |
| No native check runs after npm. | The package's own `postinstall` opens an SQLite database in memory and fails npm when better-sqlite3 does not load, which npm's failure then carries. |
| The module holds Node.js 24, never CloudCLI's Node.js 22. | The package names `engines.node` `>=22.19 <23 \|\| >=24 <27`, and one Node.js version serves the modules that need the same. |
| A prefix holds a whole install once it holds npm's `package-lock.json`, `node_modules/@minimax-ai/code/package.json` at the recipe's version and its `cli.js`. | `cli.js` is the file the launcher runs. |

## The launcher

`minimax_code/bin/mcode`, `mcode.cmd` on Windows, starts the running
account's own `npm/node_modules/@minimax-ai/code/cli.js` with the module's
Node.js and sets nothing. MiniMax Code keeps its settings and sessions in
the account's `~/.minimax`.

| Rule | Reason |
| --- | --- |
| The launcher sets no switch for MiniMax Code's updater. | MiniMax Code has none: it updates only on `mcode update`, which a person runs, and the next apply of the module installs the hub's version again, since the prefix then holds another version. |

**The version moves in the hub.** The versions come from the `npm` feed of
`@minimax-ai/code`.

**The gateway is the machine's AI tools setting.** The module writes no
settings file: every copy of MiniMax Code an account runs reads the
account's `~/.minimax/config.yaml`, which the setting writes while the
account's `mcode` row is on, its `defaultModel` the hub's model
([../ai_tools.md](../ai_tools.md), "The tools").

**An uninstall keeps every account's own files.** Its line in the uninstall
dialog is "Each account's settings and sessions in ~/.minimax stay, and so
does its copy of MiniMax Code in {data_dir}."

`details` is `{has_module_copy, version}`, as Grok Build's is.
