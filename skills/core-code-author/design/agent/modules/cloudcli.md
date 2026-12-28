# The CloudCLI module

The `cloudcli` module runs CloudCLI, the npm package `@cloudcli-ai/cloudcli`
tested at 1.37.3 (AGPL-3.0), once per enabled account: a web page for AI coding
sessions. The module's version is the package's version, which the `npm`
feed lists ([module_install.md](../module_install.md), "Module
versions"), and the manifest names `is_data_forward_only`: the server
migrates its database at each start, merging `session_names` into
`sessions` and dropping `workspace_original_paths`, so an older version
finds the tables it reads gone. It is a program run as a person's account
([module_template.md](../module_template.md)): `agent/neutrino_agent/modules/cloudcli/`
holds `config.py`, `constants.py` and `hooks.py`, and `npm_package.py`, its
per-account npm install for another module's package, which CodeBuddy
Code, Grok Build, MiniMax Code and Qoder CLI subclass; `modules/shared/` does
the rest. Its configuration is `{instances: [{account, web_password,
token_secret, password}]}`, and the agent takes each instance's port itself
([../../protocol.md](../../protocol.md), "The account layer in the state").

**The account service layer runs it as the account, never as root**
([module_template.md](../module_template.md), "The run"): a unit
`neutrino_cloudcli@<account>.service` with `User=<account>` on Linux, a
LaunchDaemon with `UserName` on macOS, and on Windows a scheduled task
registered with the account's login, the one its row on the machine page
holds, as for VS Code. Its journal on Windows reads the end of `<account>.log` beside
the CLI, which the task's `cmd.exe` appends to, and an install still running
shows `run\install_<account>.log`; on macOS the LaunchDaemon's
`StandardOutPath` and `StandardErrorPath` name
`/Library/Logs/Neutrino/agent/cloudcli_<account>.log`.

**Node.js comes from the hub and stays out of the system.** It is CloudCLI's
own `node` artifact, and no other module reads it.
`data/manifests/cloudcli.json` pins the nodejs.org standalone build of Node
22 LTS for Linux, macOS and Windows on x64 and arm64, the same for every
version. Each has the digest of `SHASUMS256.txt` and two sources, nodejs.org
and then npmmirror's copy. The module's installer fetches it into the module cache,
and the agent opens `package {module: cloudcli, artifact, digest}` for it.
The agent unpacks it under
`cloudcli/node/` in its state root, `/var/lib/neutrino/agent/cloudcli/node/`
on Linux, `%ProgramData%\Neutrino\agent\state\cloudcli\node` on Windows and
`/Library/Application Support/Neutrino/agent/state/cloudcli/node` on macOS,
without the archive's own top directory, so `bin/node` sits directly under
it ([module_install.md](../module_install.md), "From the hub's cache"); the directory is opened to
every account: owned by root, read-only, one copy per machine. An install,
and every apply after it, removes a `node-v<version>-<os>-<arch>/`
directory it finds directly under `cloudcli/`; one whose files are still
open, as on Windows while an instance runs on it, goes at a later apply.
Node is never put on `PATH`, in any shell profile, or under `/usr/local`.

**CloudCLI is installed per account, apart from the account's own npm.** The
`cloudcli` artifact is of kind `npm`, and its `source_set` is the `npm` set,
the one list of npm registries ([module_install.md](../module_install.md),
"Source sets"). The agent ranks the registries, compares the chosen one's `dist.integrity` for
the version with the artifact's digest, and goes on to the next registry
when the two differ ([module_install.md](../module_install.md), "Choosing a
source"). As the account, with that Node, it runs `npm install
@cloudcli-ai/cloudcli@<version> --prefix <npm-dir> --registry <registry>`
in the one npm layout ([../module_template.md](../module_template.md), "Disk
layout"): `npm_config_cache` names `npm_cache/` beside the prefix and
`npm_config_userconfig` the empty file `npmrc` beside them, so no `~/.npmrc`
is read, `~/.npm` is untouched and nothing is installed globally. The prefix
is `npm/` in the account's CloudCLI directory,
`~/.local/share/neutrino/agent/cloudcli/npm` on Linux,
`~/Library/Application Support/Neutrino/agent/cloudcli/npm` on macOS and
`%LOCALAPPDATA%\Neutrino\agent\cloudcli\npm` on Windows. npm fetches the
package's dependencies from the same registry, each under its own
integrity. An install that fails on one registry runs again on the next, and
the last failure is the one reported.

**`npm/` is the one prefix.** An earlier version installed CloudCLI into
`app/` in the same directory, with npm's cache inside it, and that install
is not carried. An agent that finds an account's `app/` removes it and
installs CloudCLI again in `npm/` at the module's next apply, which an
agent of another build runs for every module the state names
([agent.md](../../agent.md), "A retry is the same press again"): the
account's `npm {account}` step installs into `npm/`, then removes `app/`,
and its `account {account}` step writes the service that runs from `npm/`.
An `app/` whose files are still open, as on Windows while the instance still
runs from it, goes at a later apply, as an old Node.js directory does.

| Rule | Reason |
| --- | --- |
| The `npm {account}` step removes `app/` after the install into `npm/`, and also when `npm/` already holds a whole install. | An install that fails keeps `app/`, so the account keeps the CloudCLI files it had. |

**Every npm run starts from a clean prefix.** Each attempt, on every
system, first deletes `npm/package-lock.json`, then the rest of `npm/`, and
keeps `npm_cache/` beside it. npm treats a package folder it finds as
installed, and a reboot in the lab left `semver` with no `package.json` and no
`internal\re.js`: the next four attempts over that tree failed in
better-sqlite3's install script with `Cannot find module './internal/re'`,
over 58 minutes, until the folder was deleted by hand. On Windows Node.js does
the deleting, since it handles paths past 260 characters and tries again on a
file in use; a deletion that still fails ends that attempt.

**A prefix holds a whole install once it holds npm's lockfile.** npm
writes `package-lock.json` last, and the deletion above removes it first, so a
tree that a cut or a failure left has none. An install is taken as there only
with the lockfile, the package at the recipe's version, the three native
modules' `package.json` and the Agent SDK's `claude` for the platform, and
anything less runs npm. The package's `package.json`, which names its
version, is read as the account, since the prefix is in the account's home
([../../privilege.md](../../general/privilege.md), "The agent touches an account's
files as that account").

**The module reports the version npm installed.** The `npm {account}` step
keeps the recipe's version in the instance's record once the prefix holds a
whole install of it, and `details` names the oldest version the records
hold, so the machine page shows the version line and **Update** compares
against it ([module_install.md](../module_install.md), "Module versions").
A report reads the records alone and no account's file.

**The service's environment is written from scratch**: `HOST=127.0.0.1`,
`SERVER_PORT` (CloudCLI's own name for its port), `CLAUDE_CLI_PATH` ("Claude
sessions run the Agent SDK's Claude Code") and `PATH`. Nothing is
inherited from a login profile or a version manager, and nothing names the
gateway. The tools CloudCLI starts read the account's own files: Claude
Code its `~/.claude/settings.json`, Codex its `~/.codex/auth.json` and
`~/.codex/config.toml`. Pointing those at the gateway is the machine's AI
tools setting ([ai_tools.md](../ai_tools.md)).

**Claude sessions run the Agent SDK's Claude Code.** CloudCLI's npm package
depends on `@anthropic-ai/claude-agent-sdk`, whose package for the platform,
`@anthropic-ai/claude-agent-sdk-<platform>` in npm's names (`linux-x64`,
`linux-arm64`, `darwin-x64`, `darwin-arm64`, `win32-x64`, `win32-arm64`, the
glibc build on Linux), holds `claude`, `claude.exe` on Windows, a Claude
Code of the version that SDK was built with. `CLAUDE_CLI_PATH` names that
file, absolute, in the account's prefix, on every system: the package as
Node resolves it from the SDK's own directory, the glibc build first on
Linux, as Codeg's adapter `claude-agent-acp` resolves it for itself.

| Rule | Reason |
| --- | --- |
| `CLAUDE_CLI_PATH` names the SDK's own program, never a copy on `PATH` and never the Claude Code module's. CloudCLI requires no other module. | CloudCLI 1.37.3 hands the SDK the bare name `claude` on Linux and macOS when the variable is empty, so a Claude session fails on a machine whose service `PATH` holds no `claude`; on Windows it runs the first `claude.exe` that `where.exe` finds, else the SDK's own program. The SDK's program is the version the SDK names: SDK 0.3.318 names `claudeCodeVersion` 2.1.318. Codeg's adapter runs the SDK's program the same way ([codeg.md](codeg.md)), so the two pages run Claude Code by one mechanism. |
| The account's settings in `~/.claude` are read by that program as by any other copy, the gateway's among them ([../ai_tools.md](../ai_tools.md)). | One mechanism points every copy of Claude Code at the gateway. |

**The service's `PATH` names directories, never a tool.** After Node's own
directory it lists the account's `~/.local/bin` and `~/bin`, with `~` from
the account's passwd entry, then `/usr/local/bin`, `/usr/bin` and `/bin` on
Linux and `/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin` and `/bin` on
macOS. On Windows the task's script puts `%APPDATA%\npm` after Node's
directory and then the account's own `PATH`, and nothing in any of them is
checked for existence.

**Node's own directory leads `PATH` for npm and for the service, on every
system.** The install scripts of the native modules call `node` by name,
and a task or a service that inherits no profile has nothing else on its
path that answers to it.

**A failed install names its step.** `download_failed {file, sources}` is
an install that no source served Node.js, or that no registry served the
package's integrity. `cloudcli_native_module_failed {account, module, detail}`
is prebuild-install writing `prebuild-install warn install`, its line for a
binary it could not fetch; `module` is the native module npm's `path` line
ends with. `cloudcli_npm_install_failed {account, detail}` is every other
failed npm, and a native module npm installed and Node.js cannot load, whose
`detail` is the module and the first line of its error. npm starts every line
of its report with `npm error`, and closes it with advice about permissions
and the path of its log, so `detail` keeps only the lines that name the cause:
npm's `code`, its `path`, the failed request, prebuild-install's line, and the
errors a tool threw, `FetchError:`, `Error:` and `gyp ERR! stack Error:`, the
last four distinct ones. A report with none of them keeps its first four lines,
never the line naming its log file. On Windows the script writes a line at the
start of each attempt, and the failure reads the last attempt's lines alone. It keeps
the last whole lines that fit in 400 characters. node-pty and bcrypt hold their binaries inside their npm packages.
better-sqlite3 fetches its own from the host
`npm_config_better_sqlite3_binary_host` names: the artifact's `hosts` list
that setting's hosts, its GitHub releases and then npmmirror's copy, its
`hosts_probe` names the file a probe reads on them, and the agent sets it to
the fastest. An install that fails on a native module runs again with the
next host.

**npm's name lookups go one family at a time on Linux.** npm runs with
`RES_OPTIONS=single-request-reopen`, so glibc asks for the A and the AAAA
record one after the other, each on a socket of its own. Asked at once on
one socket, as glibc does by default, one answer can be lost behind a NAT
that tracks both as one flow, and the lookup then takes glibc's 5 seconds
to try again. On Rocky 9 and Debian 12 in the lab, `github.com` took 5.1
to 5.5 seconds that way and 0.1 to 0.3 seconds with the option. Node's
HTTPS agent closes a socket idle for 5 seconds, the lookup among that time,
so better-sqlite3's prebuilt download from GitHub failed, and the build
from source that follows needs `make`, which those systems lack. The
option is npm's alone: the machine's resolver settings stay the person's.

**npm cannot take the agent down.** On Linux an account's npm runs as a
transient service of its own, `neutrino_cloudcli_install_<account>.service`,
started by `systemd-run --wait -p OOMPolicy=stop` with the service's output
and errors in one file, `run/install_<account>.log` under `cloudcli/` in
the state root, which systemd opens, the agent reads once the service has
ended and then deletes; the agent's unit has `OOMPolicy=continue`.
`systemd-run` gets no `--pipe` on any distribution: on Rocky 9 with SELinux
enforcing, systemd rejected the agent's pipes and the service failed to
start with `Failed to start transient service unit: Connection reset by
peer`. The service outlives an agent that stops during the install, and
systemd refuses a second service of its name while it runs. So the install
first waits for a service of its name that runs, polling every 5 seconds
for at most the install's 30 minutes, and stops it when the time is up.
When the account's prefix then holds a whole install, the install
takes that service's work and runs no npm. A `systemd-run` that
finds a service of that name still loaded, or a run the machine's shutdown
stopped, makes the step wait for its next check and keeps no failure, so a
reboot during npm leaves the step to run again after it. When the kernel kills the
install for want of memory, the install ends
`cloudcli_install_out_of_memory {account}` and the agent keeps running. A
failed install is tried again only with a state of another hash, and the
hash last tried is kept on disk, so an agent of the same build that starts
again does not try it again either.

**The install's state is `installing` until it ends.** npm runs as the
step `npm {account}` of CloudCLI's task ([agent.md](../../agent.md), "The
steps"). On Linux and macOS it runs to its end; on Windows the step starts
the install task and leaves it running (four hours at most), checks its
state every 30 seconds, and starts no instance until it has ended; an ended task is judged by its
result and by the prefix holding a whole install, then unregistered. A task whose result says a shutdown or a
sign-out ended it is unregistered and started again, and keeps no failure. The hub publishes an instance's `web` entry
only while the device reports it running.

**An uninstall stops what still installs before it deletes anything.**

| System | An **Uninstall** or a **Cancel** pressed during npm |
| --- | --- |
| Windows | npm is a task the step checks, so the uninstall starts at once. It ends the process tree of each install task, whose root's command line names the script, unregisters the task and releases its batch logon right. Windows refuses to delete `node.exe` for a moment after its process ended, so the uninstall deletes the module's directory again, once a second for at most 30 seconds. In the lab the row read `absent` 20 and 25 seconds after the press. An uninstall that left npm running ended `uninstall_unconfirmed` in 6 seconds. |
| Linux | npm's step blocks the task, and "No button cancels a step" ([agent.md](../../agent.md), "A newer entry while a task runs"): the uninstall waits for npm's end, 2 to 3.5 minutes in the lab and at most 30, and the row reads `installing` until then. The uninstall stops every `neutrino_cloudcli_install_*.service` first, since one outlives an agent that restarted during npm: pressed before such a restart, the row read `absent` 3 seconds after the agent came back. |
| macOS | npm's step blocks the task as on Linux. npm is the step's own child in the agent's process group, which launchd ends with the agent, so nothing is left for the uninstall to stop. |

An account's `npm/` stays, with the rest of its own data, and the next
install's first attempt cleans it.

**The agent's forwarder stands in front of CloudCLI.** CloudCLI listens on
loopback alone, at the port the agent picks for `SERVER_PORT` at the instance's
first start and keeps in the instance's record. The agent picks it from 15000
up, past the ports any module keeps. A start picks again when the system
refuses the kept port, as Windows does for a port it reserved at boot, and an
instance that does not run at such a port plans a configure task, with no
press. A kept port the system accepts stays, whatever its number and whoever
listens on it. A thin HTTP forwarder of the agent's listens on
`127.0.0.1` at the instance's port, where the agent's end of a `connect`
stream reaches it. The hub generates each
instance's password and keeps it in its vault; on CloudCLI's first start the
agent registers the account with it through CloudCLI's register endpoint,
the first account registered being its administrator, and the forwarder
answers nobody before that. A CloudCLI that already has its administrator
and refuses the hub's password was set up for another hub: a reset or
reinstalled hub generates new secrets. The agent then starts that instance
afresh once: the instance's record names a new database file,
`auth-<UTC time>.db` beside the old one, which stays where it is untouched,
the instance is started again on it, and the forwarder registers the
account in it. The record's `database` names the file an instance runs on,
`auth.db` until it starts afresh.

| A request | The forwarder |
| --- | --- |
| carries `?tkn=<token>` that verifies | logs in to CloudCLI with the hub's password, writes CloudCLI's login state into the browser, and redirects to the page |
| carries `?tkn=<token>` that does not verify, has expired or was spent | 401 |
| carries CloudCLI's login state | passes it on unchanged, WebSocket included |
| carries neither | 401 |
| asks for CloudCLI's register or login endpoint | 401; those are never passed on |

**A token is verified on the device, with no call to the hub.** The hub
mints one secret per instance, keeps it sealed, and the module's desired
state carries it opened, as it carries the password; the agent keeps a
root-only record per instance (its ports, password and secret) so the
forwarder comes back after an agent restart, unless the record keeps the
stopped mark of the module's **Stop** ([agent.md](../../agent.md), "A stopped
module stays stopped"). A token is `base64url(expiry ||
nonce || HMAC-SHA256(secret, expiry || nonce))`, minted by the hub on every
`service` ask with `expiry` 60 seconds ahead
([protocol.md](../../protocol.md), the service material). The forwarder
checks the HMAC and the expiry itself and keeps every nonce it accepted until
that nonce's expiry, so a token works once. No token enters the device's
state, and minting one leaves the state's hash as it is
([client.md](../../client.md), "The Apps page").
