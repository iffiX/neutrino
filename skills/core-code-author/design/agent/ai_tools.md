# The machine's AI tools

The `ai_tools` section of the state says which tools of which of the
machine's accounts point at the hub's gateway, and with which models
([protocol.md](../protocol.md), "The sections"). It is a setting, not a
module: nothing is installed, started or stopped, and it has no `want`. The agent makes it true and reports each
account's result in the `ai_tools` section of its report.

Each available account has one switch per tool, the rows of the **AI tools
use the hub's gateway** block in the account's form on the machine page,
each with its own model choices ([agent.md](../agent.md), "The two
layers and the accounts"; [accounts.md](accounts.md), "Available
accounts"). The agent looks nothing up and adds no account or tool of its
own. Codeg's Claude Code and
Codex entries are the ACP adapters `claude-agent-acp` and `codex-acp`, which
read the account's `~/.claude/settings.json` and `~/.codex/config.toml`, the
files cc-switch writes, so the Claude Code and Codex rows cover Codeg's sessions as well
([modules/codeg.md](modules/codeg.md)). OpenIDEA's web service runs `claude` and
`codex app-server` from the launcher folders of the account's command line
programs, which read the same two files, so those rows cover OpenIDEA's
tasks too, until a person picks a provider in OpenIDEA's own settings
([modules/openidea.md](modules/openidea.md), "The coding agents"). A module that installs a tool writes no settings file of its own: the module's copy and a
person's own copy read the same files, so a row points either copy at the
gateway, and installing a tool changes no row
([modules/codex.md](modules/codex.md),
[modules/claude_code.md](modules/claude_code.md),
[modules/opencode.md](modules/opencode.md)). The rows of the **Other apps**
tab decide the account's SiYuan instance, and on the default account Hermes
WebUI, Ayakaleaf and AstrBot ([accounts.md](accounts.md), "The AI tools and
what follows them").

## The tools

The **Coding agent** tab lists every app the desktop cc-switch supports, in
cc-switch's own order. A tool's key is cc-switch's own app id with `_` for
`-`. The state names the tools of an account that are on; the agent runs
cc-switch for every one of them but DeepSeek Harness, whose row decides the
DeepSeek Harness module's own gateway for the account
([modules/dsh.md](modules/dsh.md), "The gateway").

| Key | Tool | Kind | Directory below the home | Files a switch may write | Files that hold the key | Choices |
| --- | --- | --- | --- | --- | --- | --- |
| `claude` | Claude Code | switching | `.claude` | `settings.json` | `settings.json` | `default`, `opus`, `sonnet`, `haiku`, `has_hour_cache` |
| `claude_desktop` | Claude Desktop | switching | `.config` on Linux, `Library/Application Support` on macOS, `AppData/Local` on Windows | `Claude-3p/claude_desktop_config.json`, `Claude-3p/configLibrary/00000000-0000-4000-8000-000000157210.json`, `Claude-3p/configLibrary/_meta.json`, `Claude/claude_desktop_config.json` | the `configLibrary` profile | `model` | <!-- scan: allow -->
| `codex` | Codex | switching | `.codex` | `config.toml`, `auth.json` | `config.toml` | `model`, `model_reasoning_effort` |
| `gemini` | Gemini CLI | switching | `.gemini` | `.env`, `settings.json` | `.env` | `model` |
| `grokbuild` | Grok Build | switching | `.grok` | `config.toml` | `config.toml` | `model` |
| `opencode` | OpenCode | additive | `.config/opencode` | `opencode.json` | `opencode.json` | `model` |
| `openclaw` | OpenClaw | additive | `.openclaw` | `openclaw.json` | `openclaw.json` | `model` |
| `hermes` | Hermes Agent | additive | `.hermes`, `AppData/Local/hermes` on Windows | `config.yaml` | `config.yaml` | `model` |
| `pi` | pi | additive | `.pi/agent` | `models.json` | `models.json` | `model` |
| `mcode` | MiniMax Code | additive | `.minimax` | `config.yaml` | `config.yaml` | `model` |
| `kimi` | Kimi Code | additive | `.kimi-code` | `config.toml` | `config.toml` | `model` |
| `dsh` | DeepSeek Harness | the module's own | | | | |
| `agy` | Antigravity CLI | switching | `.gemini/config` | `config.json` | `config.json` | `model` |
| `omp` | Oh My Pi | additive | `.omp/agent` | `models.yml` | `models.yml` | `model` |
| `copilot` | Copilot CLI | additive | `.copilot` | `providers.json`, `settings.json` | `providers.json` | `model` |
| `workbuddy` | WorkBuddy | additive | `.workbuddy` | `models.json` | `models.json` | `model` |
| `codebuddy` | CodeBuddy Code | additive | `.codebuddy` | `models.json`, `settings.json` | `models.json` | `model` |
| `zcode` | ZCode | additive | `.zcode/v2` | `provider_config.json` | `provider_config.json` | `model` |
| `qoder` | Qoder CLI | additive | `.qoder` | `settings.json` | `settings.json` | `model` |

A switching tool has one current provider in cc-switch, and the hub is that
provider while the tool is on. An additive tool keeps the hub's provider
beside the person's own in its file, and the hub stands for it while
cc-switch lists that provider. Every model the person left at
`ui.ai_tools.gateway_default` is the default model in the state
([../hub_components/ai.md](../hub_components/ai.md), "The default model").

| Rule | Reason |
| --- | --- |
| All the apps cc-switch supports are listed and switched, each checked in the lab before a release. A tool whose own program does not read what cc-switch wrote is named in the release's notes, never left out of the list in silence. | One list follows cc-switch's, and a person sees every tool the switcher reaches. |
| The tool's key is cc-switch's app id, `claude_desktop` spelled with `_`. | The records and the state of 0.6.4 already name `claude`, `codex`, `gemini` and `opencode`, so a machine switched by 0.6.4 is switched back by the same names. |
| Each tool's directory and files come from the desktop cc-switch's own path functions; a tool directory a variable such as `COPILOT_HOME` or `DSH_HOME` moves is not followed. | The agent keeps the files cc-switch writes, and the default places are the ones a person's tool reads with no variable set. |
| The hub's provider goes in by `provider add --base-url --api-key` with the model flags, `--model` and, for Claude Code, `--opus-model`, `--sonnet-model` and `--haiku-model`. OpenCode's goes in whole as `--config` ([../hub_components/ai.md](../hub_components/ai.md), "How a client points its tools at the gateway"). | cc-switch builds every other tool's provider from those fields, as its own link import builds it. |
| Antigravity CLI's provider also takes `--api-format openai_chat`, which cc-switch writes as `wireProtocol` `openai` in `config.json`. | With cc-switch's default, `genai`, Antigravity CLI sends its tools in Google's format, and the gateway passes their upper-case types on to an OpenAI-compatible provider unchanged: DeepSeek answered 400 `"INTEGER" is not valid` through CLIProxyAPI 8.1.5 and 8.1.18. With `openai` it sends OpenAI's own format, and it answered on Linux and Windows. |
| The endpoint is the gateway's address with `/v1` for every tool but Claude Code, Claude Desktop, Gemini CLI and Antigravity CLI, which add their own paths. | Those four add their protocol's own path to the address, Antigravity CLI OpenAI's `/v1` among them; every other tool asks for `<base>/chat/completions` or `<base>/responses`. |
| Claude Desktop takes only a model whose name starts with `claude-`; cc-switch refuses another, and the row's result is that refusal. | A Claude Desktop provider that names another model needs the desktop app's local router, which the headless command does not run. |
| The hub's provider is `neutrino` for every tool but CodeBuddy Code, whose provider is the tool's model, and the record keeps the provider it added as `provider_id`. | cc-switch makes a CodeBuddy Code provider's id the `id` of its entry in `models.json`, and CodeBuddy Code sends that `id` as the model; the gateway answered the model `neutrino` with 400 `unknown provider for model neutrino` (CodeBuddy Code 2.190.0). |

Four tools start on a model their file names. cc-switch adds the hub's
provider to each and names no model, so the switch writes the top-level
key as the account after cc-switch ran, when the file names none, and the
record keeps it as `written_model`:

| Tool | File | Key | Value |
| --- | --- | --- | --- |
| OpenCode | `opencode.json` | `model` | `neutrino/<model>` |
| Copilot CLI | `settings.json` | `model` | `neutrino/<model>` |
| CodeBuddy Code | `settings.json` | `model` | `<model>`, the hub's entry in `models.json` |
| MiniMax Code | `config.yaml` | `defaultModel` | `custom_provider:neutrino/<model>`, a double-quoted string on the file's first line |

The rules of OpenCode's `model` hold for all four: a value the person
wrote stays, a value the switch wrote follows the tool's model, and the
switch back writes the kept file back
([../hub_components/ai.md](../hub_components/ai.md), "How a client points its tools at the gateway").
Kimi Code, Qoder CLI and Hermes Agent get their default from cc-switch itself.

| Rule | Reason |
| --- | --- |
| MiniMax Code's `defaultModel` names the hub's model. | With no `defaultModel` MiniMax Code starts on its own `minimax_oauth` provider, and `mcode exec` and the terminal asked for a MiniMax sign-in with the hub's provider in the file; with it, 0.8.5 and 0.8.8 answered from the endpoint with no sign-in. cc-switch refuses to delete the provider `defaultModel` names, so a new add puts the kept file back first, as for Kimi Code and Qoder CLI. |
| CodeBuddy Code's `settings.json` also gets `CODEBUDDY_API_KEY` `neutrino` in its `env`, unless the `env` names one, and the record's `added` holds it. | CodeBuddy Code's page and terminal open only on a session, and with none they showed the Tencent sign-in, while `codebuddy -p` answered from the hub's entry in `models.json`. A key in `env` makes that session: 2.190.0 and 2.191.3 then answered from the endpoint in both, and the page's `/api/v1/auth/account/status` read `authenticated` true. The value is no key of the gateway's, since CodeBuddy Code sends it to Tencent. |
| A switch or a switch back that changes CodeBuddy Code's record owes the account's CodeBuddy Code instance a restart while it runs, and asks for the module's configure task, whose `account {account}` step restarts it as a changed template does. A conversation open in the page ends. | The page reads `settings.json` only at its start: a page started before the key was written still showed the sign-in 30 seconds later. A stopped instance reads the file at its next start. |
| Qoder CLI reads the hub's provider from `settings.json` and still asks for a Qoder sign-in. | Qoder CLI 1.1.108 and 1.1.114 use a provider of their own address only for a signed-in account whose plan has `allow_byok` 2 or more; signed out they show the sign-in, and with `security.auth.useExternal` they refuse `Custom Provider access is not allowed for the current account`. |

## The accounts and their tools

For each account the state names, the agent runs the client's steps as that
account for each of its tools that are on, with the account's own
`tool_configs`, with the copy of cc-switch the agent fetched
from the hub ([hub_components/ai.md](../hub_components/ai.md), "How a client
points its tools at the gateway", and "How a managed machine's tools are
pointed at the gateway" for what differs). Each tool is given its model's
length from the section's `context_lengths`: OpenCode's `limit` inside the
hub's provider, Codex's `model_context_window` and Claude Code's
`CLAUDE_CODE_MAX_CONTEXT_TOKENS` ([hub_components/ai.md](../hub_components/ai.md),
"Each model's context length"). Codex also gets `supports_websockets` in the
hub's provider ([hub_components/ai.md](../hub_components/ai.md), "What each
turn sends to Claude and Codex"). A tool whose record already
carries the wanted settings, the lengths among them, is not run again.
On Windows every cc-switch run of one account's switch or switch back
happens in one session of the account, one scheduled task under its login
that runs the commands one after another ([../agent.md](../agent.md), "The
platform layer").

Each tool is switched on its own. A tool that fails is put back and named in
the account's `switch_failed`; the tools switched beside it stay on the hub.
A tool is switched back by the same steps as the client's deactivation:

- when its row goes off, so the state no longer names it for the account;
- when the account's last row goes off, so the state no longer names the
  account, or when the whole section turns off;
- by `nagent service uninstall`, once the agent's service has stopped and
  before anything is removed;
- on `nagent leave`, and when a refusal of `binding_unknown` ends the
  binding ([agent.md](../agent.md), "What a refusal means to the agent").

**The tools reach the gateway through the agent.** The gateway answers on
the hub's loopback alone, so while the section names a tool, or a SiYuan or
DeepSeek Harness instance holds a key, the agent listens on
`127.0.0.1:8317`, the AI gateway forward, and relays each connection made
there to the hub over its channel ([agent.md](../agent.md), "The AI gateway
forward"). The forward is also open while a container module is installed
with `is_gateway_used` true, for that module's own key. The endpoint the switch writes into each tool is that port. A
tool reaches the gateway while the agent runs and its channel to the hub is
up. On the hub's own machine the agent opens no forward, and the endpoint is
the gateway's own loopback port.

`nagent leave` and `nagent service uninstall` print one line per account
they switched back, `ai tools   <account>: <state> <code>`, and the agent
package's removal on Linux shows what both print.

**cc-switch comes from the hub when it is needed.** The agent runs
`cc-switch-headless`, the desktop cc-switch's own library built as a command
with no window, no tray and no notification, which prints and exits. The agent's package
does not carry it. While the section is on and names an account, the agent
needs a copy of the version the section's `cc_switch_version` names. When it
has none, or one of another version, it opens `package {module: cc_switch,
artifact, digest}` with the section's `cc_switch_artifact`
([transport.md](../transport.md), "The stream layer"), checks the bytes
against the digest, unpacks the `cc-switch-headless` at the archive's top
(`cc-switch-headless.exe` on Windows) into `ai_tools/bin/` under the state
root, and
writes the version beside it in `version`, replacing a copy of another
version whole. The directory is root's own: every account may read and run
what is in it and none may write it, as with any software the hub sends
([agent.md](../agent.md), "The platform layer"). A switch back while the
section is off runs whatever copy is there, and fetches the version the
section names when none is. The hub's cache fetches cc-switch-headless from the
release sites of the hub's own release, which built it, and checks each file
against the digest the hub's build stamped
([module_install.md](module_install.md), "Sources";
[../third_party/cc_switch_headless.md](../third_party/cc_switch_headless.md), "How it ships"). A download or an
unpack that fails gives every account the section names, and every account
it is to switch back, `failed` with `download_failed {file, sources}`, and a
section with no `cc_switch_artifact` with `no_platform_build {module}`; it
runs nothing, and leaves the state to be tried again at the next state or the
next retry.

The records are the client's, one per tool, `{is_present, previous, added}`,
kept under the state root in `ai_tools/<account>/<tool>.json`, root's own,
never in the account's home. An account whose records are all gone after
a switch back has its directory removed.

**cc-switch runs on a store of the agent's own.** Every cc-switch the agent
starts for an account has `CC_SWITCH_CONFIG_DIR` set to `cc_switch` beside
the payload in the account's Neutrino tree
(`~/.local/share/neutrino/agent/ai_tools/cc_switch` on Linux,
`~/Library/Application Support/Neutrino/agent/ai_tools/cc_switch` on macOS,
`%LOCALAPPDATA%\Neutrino\agent\ai_tools\cc_switch` on Windows), made as
the account, mode 700, which cc-switch requires of a store it is pointed at.
The variable moves cc-switch's settings and device state into the store
too. The account's own `~/.cc-switch`, and the CC Switch app that keeps its store
there, are never read or written. A tool's record says `is_own_store`; a
tool switched before this store existed is switched back in
`~/.cc-switch`, where it was switched. The switch back of a tool whose
account then holds no record removes the store as the account, and with it each directory of the tree
left empty.

| Rule | Reason |
| --- | --- |
| A store that holds no `settings.json` first gets `settings set language en` and `settings set qoder-edition global`, before any other command. | With no language set the desktop picks Chinese, and with Chinese it manages Qoder CLI's China edition, whose files are `~/.qoder-cn`. |
| Every command that reads a list runs with `--json`: `provider list` gives `{app, current, providers: [{id, name, category, is_current}]}` and `provider current` `{app, id, name}` ([../third_party/cc_switch_headless.md](../third_party/cc_switch_headless.md), "Its commands"). | The table's drawing characters are cc-switch's to change, and its JSON is the shape both sides read. |
| A store the 0.6.4 command line made is read and switched back by `cc-switch-headless` as it stands. | The lab read a store of cc-switch-cli 5.10.4 holding the hub for Claude Code, Codex, Gemini and OpenCode, switched each back and deleted the hub's provider. |

**The account's own files come back byte for byte.** Before a tool's first
switch, its record also keeps `is_dir_present`, whether the tool's
directory was there, and `kept`, the text of every file a switch may write
below it ("The tools"), read as the account, or null for one that was absent.
A switch makes the tool's directory, as the account, for a tool that has
none, and every tool the log names as switched has its first file read back
naming the hub's endpoint, and Claude Code's settings its key and model. A record whose directory has two parts below the
home also keeps `is_parent_present`, whether the first part was there.
OpenCode's, Copilot CLI's, CodeBuddy Code's and MiniMax Code's records keep `written_model`, the top-level `model` or `defaultModel` the agent wrote as the account
after cc-switch added the hub's provider, empty when it
wrote none ("The tools").
cc-switch writes some files with the account's own file mask, so once it has run
and the agent has written a `model`, every file
that holds the gateway key ("The tools") is set to mode 600 as the account, and the
record keeps `kept_modes`, each kept file's own mode; on Windows a profile's
files are its owner's by their access list and no mode is set or kept.

The switch back runs in this order, as the account:

1. A switching tool on the hub is switched to the provider that was current
   before, or to the one cc-switch seeds for it where none was
   (`claude-official`, `claude-desktop-official`, `codex-official`,
   `gemini-official`, `grokbuild-official`).
2. Each kept file is written back as it was, with its own mode, and each
   that was absent is taken away.
3. The hub's provider is deleted with `provider delete neutrino --yes`,
   CodeBuddy Code's by the `provider_id` its record keeps. A tool whose hub
   provider is still current, Antigravity CLI with nothing before it, has
   the row forgotten with `provider forget neutrino --yes`, which removes it from
   the store alone.
4. Each kept file is written back once more where the delete changed it,
   OpenCode's `opencode.json.tui-migration.bak` is taken away when its
   `provider` names `neutrino` ([modules/opencode.md](modules/opencode.md)),
   and each directory the switch made, and each directory below the tool's
   own that a kept file absent before was put in, is taken away once it is
   empty, OpenCode's `~/.config` among them.
5. A tool whose file a module of the machine also writes into, Qoder CLI's
   `settings.json` and Gemini CLI's, gets the module's settings written
   into it again, as the account, while the module is installed and enables
   the account ([modules/qoder_cli.md](modules/qoder_cli.md), "The updater off
   in the account's settings", [modules/gemini_cli.md](modules/gemini_cli.md)). A write that fails is in the agent's log, and the
   switch back stands.

| Rule | Reason |
| --- | --- |
| The files go back before the delete. | Kimi Code, Qoder CLI and MiniMax Code refuse to delete a provider that holds their default model, and their files name the hub's model as the default until the person's own file is back. |
| Antigravity CLI's row is forgotten, never deleted, while it is current. | cc-switch seeds no provider for Antigravity CLI and refuses to delete the current one, so with nothing before the hub the row would stay. |
| The kept files are written back after the delete as well. | cc-switch's own switch back re-writes a file in its own layout, so its result is never what is left. |
| On Windows a kept file's text holds its UTF-8 byte order mark as its first character, and every other read there takes the mark off. | Every other read there takes the mark off so a file reads as JSON or TOML. A kept text read that way was written back without the mark, three bytes short of the person's file. |

A switch back that cannot run cc-switch, or cannot read its list of
providers, is the account's `failed` with `switch_failed {account, detail}`,
and the records, with the kept files, stay for the next try.

cc-switch takes the account's MCP servers into its store at its first run
and writes them into a tool's file at each run for that tool, ComfyUI's `comfyui`
among them, after ComfyUI is uninstalled too. After the last cc-switch run
of a switch and of a switch back, the agent takes out of Claude Code's
`~/.claude.json`, Codex's `config.toml` and OpenCode's `opencode.json`, as
the account, a `comfyui` entry whose `command` names a program file that is
not there, and changes nothing else of the file. ComfyUI writes its entry
again at its next `configure` while it is installed
([modules/comfyui.md](modules/comfyui.md), "comfy-mcp").

Each account's switch or switch back holds that account's lock from its
first step to its last: the file `ai_tools/.locks/<account>` under the state
root, locked with `flock` on Linux and macOS and `msvcrt.locking` on
Windows, so the service and a `nagent leave` or `nagent service uninstall`
never run cc-switch for one account at once, nor replace each other's
task on Windows. A run that finds the lock held waits up to five
minutes and then fails as `switch_failed` with the detail `another run holds
the account`, and since the system frees a lock when its process ends, a
file a killed process left behind blocks no one. Holding the lock, the agent
makes no switch once the machine has no binding: `nagent leave` and a
`binding_unknown` refusal remove the binding before they switch back, so a
service that waited on the lock finds none and switches nothing.

**Every step in an account's home runs as that account, reads included.**
cc-switch runs as the account, with the account's home and its own
environment ("Running as an account" in the platform table,
[agent.md](../agent.md), "The platform layer"), and so does each file step of
the client's sequence: reading a tool's file, writing Codex's effort,
`model_context_window` and `supports_websockets` into `config.toml`, Claude Code's
`CLAUDE_CODE_MAX_CONTEXT_TOKENS` and `ENABLE_PROMPT_CACHING_1H` into
`settings.json` and a tool's `model`,
removing a file
cc-switch made or OpenCode's migration backup. An account can replace any
file in its home with a link to a file only root reads, so a read made as
root would hand that file to cc-switch and through it back to the account. On
Linux and macOS the file steps are `cat`, `test -f`, `sh -c` writing what
arrives on standard input, and `rm -f`. On Windows the agent reads a file, or
checks that one exists, in its own process while it impersonates the
account's login from `LogonUserW`. A write, a directory made and a removal there run the same way,
in the agent's own process while it impersonates the account.

`config common extract` and `config common set` read their input from a
file. The agent writes that input as the account to `payload` in the
account's own tree, `~/.local/share/neutrino/agent/ai_tools/` on Linux,
`~/Library/Application Support/Neutrino/agent/ai_tools/` on macOS and
`%LOCALAPPDATA%\Neutrino\agent\ai_tools\` on Windows, making the
directories it lacks. It runs the one cc-switch call that reads the file,
and straight after removes it as the account, then each of `ai_tools`,
`agent` and the Neutrino directory that is left empty, in that order, so an
account that had no Neutrino tree has none afterwards. The file holds a
tool's live configuration in the shape `extract` reads, or the shared
settings `set` stores ([files.md](../general/files.md), "One root, three names").

**The delete takes `--yes`.** `provider delete` asks `(y/N)` on its terminal
without the flag, and with it deletes at once, so every cc-switch run is a
plain run as the account with its standard input closed.

On macOS a program is put in an account's GUI session as the account by
`launchctl asuser <uid> <nagent> step-down --uid <uid> --gid <gid> --
<program>`: `launchctl` starts the agent's own program in the session, and
`step-down` sets the account's group as its only supplementary group, then
its group, then its user, and replaces itself with the program. It opens
no socket and reads no state. `chroot -u` is not used: macOS kills a
program with the hardened runtime under it. A command that does not start,
or exits other than 0, leaves one line in the agent's log.

**Windows keeps the login until the switch back.** A task runs as an account
only with the account's password, and the state carries each account's login
only while the section names it. The agent therefore keeps the login an account
was switched with in `ai_tools/<account>/login.json` under the state root,
readable by SYSTEM and the administrators alone as everything under
`%ProgramData%\Neutrino\agent` is ([files.md](../general/files.md)), and deletes it with
the account's records. Every switch back reads it from there: after the
section turns off, after the account leaves the list, at an uninstall, at a
leave.

The report names each account the state names and each one switched back
under the current state's hash, `{account, state, code, params,
has_records}`, `state` being `switched`, `switched_back` or `failed`, and
`has_records` whether the agent keeps the account's records at the moment
of the report: a tool of it still pointed at the hub, whose original files
wait to be written back. A failure carries the client's
code where it fits, `switch_failed {account, detail}`, `detail` naming each
tool that failed with cc-switch's words, the download's
`download_failed {file, sources}`, and the module codes for an account it
cannot run as:
`account_unknown {account}`, and on Windows `account_no_profile {account}`
for an account that never signed in, `credential_missing {account}`
and `credential_invalid {account}`. A failed account is not tried again
while the state's hash is unchanged, as a failed module is not.

After the agent restarts it reports each account whose records stand as
`switched` until a new state arrives, and acts on no state whose hash it
already tried, so a restart of the same build switches nothing and
switches nothing back.
