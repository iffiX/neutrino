# The Qoder CLI module

The `qoder_cli` module makes Qoder CLI, the international edition of
Qoder's coding agent for the terminal, ready for each enabled account on
Linux, macOS (13.5 or later) and Windows, each on amd64 and arm64, tested at
1.1.108. Its command is `qodercli`. It is a command line program whose copy
npm installs into each enabled account, as Grok Build's is
([grok_build.md](grok_build.md)): `agent/neutrino_agent/modules/qoder_cli/`
holds `config.py`, `constants.py` and `hooks.py`. Its configuration is
`{accounts: [{account, password}]}`. Its card is in the catalog's
`ai_agent` category, and its icon, `images/icons/modules/qoder_cli.svg`, is
a line glyph after Qoder's Q.

**The international edition alone.** Qoder publishes an international
edition and a mainland one, which sign in to two services; they are two
modules ([../module_template.md](../module_template.md), "How a module
runs"), and this one is the international edition's.

## Node.js, and Qoder CLI installed per account

`data/manifests/qoder_cli.json` names DeepSeek Harness's Node.js 24.22.3 as
`node` and the npm package `@qoder-ai/qodercli` as `qoder_cli`, on the
`npm` set with npm's integrity as its digest. npm installs the package as
each enabled account by CloudCLI's install with `qoder_cli` in place of
`cloudcli` ([cloudcli.md](cloudcli.md)), into the account's Qoder CLI
directory, `~/.local/share/neutrino/agent/qoder_cli` on Linux and its
equivalents on macOS and Windows. Its failures are `download_failed {file,
sources}`, `qoder_cli_npm_install_failed {account, detail}` and
`qoder_cli_install_out_of_memory {account}`. In the lab the install took 28
seconds on Linux amd64, the module's Node.js included, and left 171 MB in the
account's directory; on Windows 11 with Defender on it ended within 306
seconds of its press, beside Grok Build's and MiniMax Code's, and left 172 MB.

| Rule | Reason |
| --- | --- |
| A prefix holds a whole install once it holds npm's `package-lock.json`, `node_modules/@qoder-ai/qodercli/package.json` at the recipe's version and its `bundle/qodercli.js`. | `bundle/qodercli.js` is the file the launcher runs. |
| No host is named beside the `npm` set. | Its native parts, sharp's and ripgrep's, are optional npm packages that hold their binaries. |

## The launcher

`qoder_cli/bin/qodercli`, `qodercli.cmd` on Windows, starts the running
account's own `npm/node_modules/@qoder-ai/qodercli/bundle/qodercli.js` with
the module's Node.js and sets nothing. Qoder CLI keeps its settings and
sessions in the account's `~/.qoder`, `%USERPROFILE%\.qoder` on Windows.

## The updater off in the account's settings

Each `account {account}` step writes `general.enableAutoUpdate: false` into
the account's `~/.qoder/settings.json`, as the account through
`account_files.py` ([../module_template.md](../module_template.md), "What
`modules/shared/` holds").

| Rule | Reason |
| --- | --- |
| The step reads the file, sets the one key and writes the file back whole, every other key and value as it was; a file that is not there is written holding the one key. A file that already holds the key `false` is not written. | Qoder CLI has no variable for its updater: it reads `general.enableAutoUpdate`, `true` where absent, from this file alone. The rest of the file is the person's. |
| A file that is no JSON object, or whose `general` is no object, is left as it is, and the agent's log names it. A file holding comments is one, since Qoder CLI reads comments in it and Python's JSON reader does not. | A write would drop what the person wrote. |
| Each `account {account}` step writes the key again, so a `true` the person set is `false` after the module's next task. | Each tool's own updater is off: the hub's version list is the one updater ([../module_install.md](../module_install.md), "Module versions"). With the key `true`, Qoder CLI's update runs `npm install -g` with the `npm` the account's `PATH` names, which installs into that npm's own prefix and never into the module's, and the account's `qodercli` would still be the module's copy. |
| A failed read or write fails the step `apply_failed {detail}`. | The module promises the updater off. |
| Once a switch back of the account's `qoder` row has written the file back as it was before the row's first switch, the agent writes the key into it again, as the account, while the module is installed and enables the account ([../ai_tools.md](../ai_tools.md), "The account's own files come back byte for byte"). | The AI tools setting puts back each file it switched byte for byte, and the file as it was before can hold the updater on. |
| An uninstall leaves the file as it is, the key with it. | The file is the account's settings, which stay as the rest of `~/.qoder` does. |

**The version moves in the hub.** The versions come from the `npm` feed of
`@qoder-ai/qodercli`: its dotted versions, which leave the beta versions
out.

**The gateway is the machine's AI tools setting.** The module writes no
key of the gateway: Qoder CLI reads the hub's provider from the account's
`~/.qoder/settings.json`, which the setting writes while the account's
`qoder` row is on, and uses it only once the account is signed in to Qoder
with a plan that allows a provider of its own address
([../ai_tools.md](../ai_tools.md), "The tools").

**An uninstall keeps every account's own files.** Its line in the uninstall
dialog is "Each account's settings and sessions in ~/.qoder stay, and so
does its copy of Qoder CLI in {data_dir}."

`details` is `{has_module_copy, version}`, as Grok Build's is.
