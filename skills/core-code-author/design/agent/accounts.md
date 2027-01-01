# A machine's accounts

An available account is one of a managed machine's own accounts that the
person added on its machine page, with what the account layer needs to know
of it. The default account is the one available account that every module
serving accounts always enables, chosen once per machine and never changed.

## Available accounts

The hub keeps them per machine in `config/devices/<id>/accounts.json`,
`{default_account, accounts: [{account, login_id, share_path, shell_path,
tool_configs}]}`:

| Field | Holds |
| --- | --- |
| `default_account` | the machine's default account, one of `accounts`; empty while the machine has none ("The default account") |
| `account` | an account the machine reports in its `machine` section |
| `login_id` | on Windows, the vault login that holds the account's password, which the form asks once; empty elsewhere |
| `share_path` | the folder the account's share serves, absolute in the machine's own form; empty is the account's home |
| `shell_path` | the shell the account's terminal and SSH server start, absolute; empty is the account's login shell, and PowerShell on Windows |
| `tool_configs` | one entry per row of the account's AI tools, `{<key>: {is_enabled, <choices>}}`: `is_enabled` whether that tool or app uses the hub's AI gateway, false on a new account; the choices Claude Code's `default`, `opus`, `sonnet` and `haiku`, and `is_cache_time_automatic` only while false, Codex's `model` and `model_reasoning_effort`, and every other tool's and Ayakaleaf's `model`, each empty for the gateway's default. The keys are the tools of [ai_tools.md](ai_tools.md), "The tools", then `siyuan`, and on the default account `hermes_webui`, `ayakaleaf` and `astrbot` ("The AI tools and what follows them") |

A module of the account layer keeps its enabled accounts in its own file
under `config/devices/<id>/`, each one an available account, the default
first, and runs one instance for each.

| Rule | Reason |
| --- | --- |
| The machine reports the accounts that can log in and have their home: on Linux and macOS an account with a login shell and a home that exists, on Windows an account that signed in at least once and so has a profile ([../agent.md](../agent.md), "The platform layer"). Every list of a machine's accounts offers these alone: the setup's picker and the form's **System account** picker, which leaves out the accounts already available. | A module run as an account needs the account's home. The agent makes no profile and no home for an account, so an account becomes usable once the person signed in as it. |
| A module of the account layer with no enabled account runs as a service with no instance: **Start** takes and the module reads `running`, and **Stop** reads `stopped`. An account enabled while it runs starts that one instance. | A module installed is a service, whatever instances it has. |
| The machine reports `account_details` in its `machine` section beside `accounts`, one `{account, home, shell}` for each, `home` in the machine's own form and `shell` the login shell, empty on Windows. | The form shows each default before the person changes it. |
| Every feature that runs as an account reads that account's row: the file share its `share_path`, the terminal and the SSH server its `shell_path`, every program its login on Windows. | One form per account holds it, so no module asks again and two modules never disagree. |
| On Windows the account's password is the one login every feature of the account signs in with: the scheduled tasks of the programs and of the SSH server, the terminal's logon, Containers' Podman machine, and the AI tools' sessions. A changed password is a new login; the old one is deleted ([../ui_behavior.md](../ui/ui_behavior.md), "Secrets"). | Windows starts a process as another account only with its password, and one password per account is the one a person can keep up to date. |
| A terminal and a command run as an enabled account of the Terminal module, never as root or SYSTEM. With no account enabled, the module opens no shell. | A shell the hub opens is a person's own; root's work is the agent's alone. |
| The file share serves one Home share per enabled account, named after the account, at its `share_path`, and the folder shares the person names, each open to the enabled accounts checked for it; every enabled account has one SMB user, whose password the hub generates and seals ([../agent.md](../agent.md), "The file share's accounts", [modules/file_share.md](modules/file_share.md)). | The person mounts without a password, and a client holds a password that opens only the shares of that account. |
| Every account added is tested before anything is written: `account/add`, and `account/set` with a new Windows password, first have the agent run `account_test {account, password}`. On Windows it is one logon with the password; on Linux and macOS it checks that the account's login shell is neither `nologin` nor `false` and that its home exists. A failure refuses the write with the test's code, `credential_invalid {account}`, `account_logon_refused {account, detail}` or `account_no_login {account}`, and nothing is written. | A wrong password, or an account that cannot log in, is refused at the form, before any module runs as it. |
| On Windows the test is one `LogonUserW` of the network logon kind, its token closed at once. It stores no credential, loads no profile and makes none, and the password is an argument of that call alone, in no command line and no log line. `ERROR_LOGON_TYPE_NOT_GRANTED` passes the test, and Windows refusing the logon for another reason than the password, such as a locked account, gives `account_logon_refused`, `detail` Windows' own sentence. | A network logon is the kind that keeps nothing, and Windows checks the password before the kind, so an account with no batch logon right passes. |
| One test is one logon: a wrong password counts as one failed logon in the computer's lockout policy, and no second kind is tried. | An account locks after as many wrong tests as the policy allows, as after wrong logons at its screen. |
| Removing an available account takes it out of every module's enabled accounts, switches its AI tools back, and deletes its login and the generated passwords of its features, in one write; on Windows the agent switches the tools back with the login it kept from the switch ([ai_tools.md](ai_tools.md)). The default account is never removed: `account/remove` rejects it with `account_is_default {account}`. | A module never runs for an account the machine page no longer lists, and every module serving accounts always serves the default. |

## The default account

A machine has exactly one default account once it has any, and its row under
**Available accounts** carries the chip `ui.accounts.default` and no
**Remove** ([../ui_behavior.md](../ui/ui_behavior.md), "The machine page").

| Rule | Reason |
| --- | --- |
| `default_account` names one available account, and empty means none. The same name is the key in the file, the attribute on `AccountListView` and `EnabledAccountsView`, and the property in `api_types.ts`. | One field names exactly one account; a flag on each row can end up true on two. A field is spelled once ([../protocol.md](../protocol.md), "The page, its members and its writes"). |
| The default is enabled in every module whose `accounts` reads `several` ("Which modules serve which accounts"), first in its list; an account checked later goes after it. | The clients take a module's first enabled account as the machine's default for terminals, SSH and mounts ([../protocol.md](../protocol.md), "The sections"; [../client.md](../client.md), "SSH for other programs"), so they need no change. |
| Setting a default installs nothing the person did not install. Terminal and the SSH server, which the agent carries, enable it at once, and a module of the account layer whose `want` is neither empty nor `absent` gets it in the same write. Any other module gets it in the write of its **Install** or **Start**, under the same hold of `CONFIG_WRITE_LOCK` as its `want`, with its secrets generated there. | The default is written into each module's file and never derived at composition: `config/` is the only source of truth, and composition stays a read that generates no secret. |
| The default's row in a module is checked and cannot be cleared: `<name>/set` with a list that leaves it out is refused `account_is_default {account}`. | A module serving accounts always serves the account a client reaches with no account named. |
| The SSH server runs one instance for the default on every machine that has one. On Windows a standard default account is granted the batch logon right with its task, and the right is taken back with its last task ([module_template.md](module_template.md), "The run"). | A client reaches a shell through the SSH server, and the default is the account it reaches. |
| The default's Home share is always on: File share enables the default as every module serving several accounts does. Its **Install** first reads the default's share path, or its home for an empty one, with the agent's `folder` verb. | A share whose folder is missing or is a link is refused before anything is written ([modules/file_share.md](modules/file_share.md), "A share's folder"). |
| On Windows and macOS Containers runs in the default account's Podman machine ([modules/containers.md](modules/containers.md), "The account and its machine"), and Hermes WebUI, Ayakaleaf and AstrBot use the gateway while their rows on the default account are on ("The AI tools and what follows them"). ComfyUI gives the default account alone the write of its models, inputs and outputs, and names comfy-mcp in the default account's Claude Code, Codex and OpenCode alone ([modules/comfyui.md](modules/comfyui.md), "The shared folders", "comfy-mcp"). | Each serves one account, and the default is the one account every machine with any has. |
| The default is never changed, and no route or control changes it. | A change is not lossless: Containers' data on Windows and macOS stays in the old account's Podman machine, and the gateway apps follow another switch. A wrong default, or one the system deleted, is undone by a new join ("A wrong default"). |
| The hub's own machine gets its default at setup. Both wizards show one more screen after the proxy screen and before **Ready**, **Your account on this machine**: a picker over the machine's accounts and, on Windows, a password field, with the line that the account cannot be changed later. The review names it **Default account** ([../ui_behavior.md](../ui/ui_behavior.md), "The setup page"). | A hub on one machine then needs no further step on its machine page. Linux and macOS step down from root and need no password, and Windows starts a process as another account only with its password. |
| The hub reads the machine's accounts for that screen with the agent's rule, copied into `neutrino_hub/platforms/` and pinned by the agent's test cases. A machine where the rule finds none gets no screen, the review reads `—`, and the machine is incomplete until an account is added on its page. | The hub's own agent is installed after the questions are answered, and a root-only server has no account to pick. |
| The picker starts at the account that ran setup: in the terminal `SUDO_USER` on Linux and macOS and the elevated process's own account on Windows; in the browser, or where neither names one, the account at the screen; else the first in the list. | Enter takes the default on every screen of the terminal wizard. |
| The screen tests the account before it moves on, as every account added is tested ("Available accounts"): on Windows the hub, elevated during setup, makes the one logon itself; on Linux and macOS it checks the login shell and the home. A failed test keeps the person on the screen with the words of its code. `nhub setup --stdin` runs the same test on the document's account before any step, and exits with the code's words on a failure. | A wrong password is typed again at the screen that asked it. |
| The answers document, the one `nhub setup --stdin` reads, gains `default_account: {account, password}`, `password` on Windows alone, required while the rule finds an account. `wizard.from_document` rejects an account the rule does not find and an empty Windows password. `SetupContext` gains `accounts` and the suggested `default_account`. | The terminal, the browser and `--stdin` build one document ([../architecture.md](../general/architecture.md), "`nhub setup` configures and starts, and installs nothing"). |
| The setup step that writes the answers stores a Windows password as a vault login named `<host name> / <account>`, and writes `setup_default_account.json`, `{account, login_id}`, mode 0600, under the state root ([../files.md](../general/files.md)). | The vault is made in that step, and the hub's own agent joins later, in another process. |
| At the first report of the hub's own machine that lists the account, while that file exists, the hub writes the account as available and default, enables it in Terminal and the SSH server, pushes the state, and deletes the file. | Only the agent's report names the machine's accounts, and the hub already writes at a machine's first report ([../protocol.md](../protocol.md), "The modules section, one entry per module"). |
| A machine joined by a link, `nagent join`, `install.sh agent`, `install.ps1` or **Add over SSH** carries no account, and it and an upgraded machine with no account are incomplete until their first account is added on the machine page. The first account added becomes the default, after a confirmation that it cannot be changed. | Each further machine takes one step on its machine page. |

## Which modules serve which accounts

Every row of the hub's description table names the accounts its module
serves in the field `accounts` ([module_template.md](module_template.md),
"The hub side"): `several`, one instance or record per enabled account;
`one`, a tie to the machine's default account; `none`, nothing that runs as
a person's account. The table below is the one list of every module with
its kind chip, how it runs and its install method
([../agent.md](../agent.md), "The kinds of module";
[module_install.md](module_install.md), "The source chip and the kind
chip"), in the description table's order.

| Module | Kind chip | How it runs | Install method (source chip) | `accounts` |
| --- | --- | --- | --- | --- |
| Terminal | Account service | carried by the agent | `agent` (Built-in) | `several`: shells and `exec` commands as each enabled account |
| SSH server | Account service | carried by the agent | `agent` (Built-in) | `several`: one instance per enabled account |
| Remote desktop | System service | carried by the agent | `agent` (Built-in) | `none`: the seat, whoever is at the screen |
| File share | System service | software the module configures | `system` on Linux, `builtin` on Windows and macOS (System) | `several`: one Home share and one SMB user per enabled account |
| Gitea | System service | a service with a system account of its own | `hub` (Upstream) | `none`: its own account, LocalSystem on Windows |
| Ollama | System service | a service with a system account of its own | `hub` (Upstream) | `none`: its own account |
| ComfyUI | System service | a service with a system account of its own | `hub` (Upstream) | `one`: its own account; the default account alone writes its shared folders and names comfy-mcp in its tools |
| VS Code | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance per enabled account |
| VSCodium | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance per enabled account |
| CloudCLI | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance per enabled account, with its own npm install |
| Codeg | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance per enabled account |
| DeepSeek Harness | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance per enabled account, with its own npm install and a gateway key while that account's `dsh` row is on |
| CodeBuddy Code | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance per enabled account, with its own npm install, and each enabled account's `PATH` reaches its own copy first |
| Kimi Code | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance per enabled account, and each enabled account's `PATH` reaches the module's `kimi` first |
| OpenIDEA | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance of the web service per enabled account while `web` is installed, its `PATH` leading with the account's command line programs; the desktop program for the machine |
| Claude Code | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches the module's copy first |
| Codex | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches the module's copy first |
| OpenCode | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches the module's copy first |
| Grok Build | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches its own copy first, which npm installs into the account |
| MiniMax Code | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches its own copy first, which npm installs into the account |
| Qoder CLI | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches its own copy first, which npm installs into the account |
| Copilot CLI | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches the module's copy first |
| Gemini CLI | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches the module's copy first |
| pi | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches the module's copy first |
| Antigravity CLI | Program | a program you run | `hub` (Upstream) | `several`: each enabled account's `PATH` reaches the module's copy first |
| Grok Build Desktop | Program | a program you run | `hub` (Upstream) | `none`: one copy for the whole machine and a shortcut every account sees |
| ZCode | Program | a program you run | `hub` (Upstream) | `none`: one copy for the whole machine and a shortcut every account sees |
| SiYuan | Account service | a program run as a person's account | `hub` (Upstream) | `several`: one instance per enabled account, with a gateway key while that account's `siyuan` row is on |
| Containers | System service | software the module configures | `system` on Linux (System), `hub` on Windows and macOS (Upstream) | `one`: on Windows and macOS the default account's Podman machine; on Linux root, tied to no account |
| Hermes WebUI | System service | container images | `container` (Container) | `one`: its gateway follows its row on the default account |
| Ayakaleaf | System service | container images | `container` (Container) | `one`: its gateway follows its row on the default account |
| AstrBot | System service | container images | `container` (Container) | `one`: its gateway follows its row on the default account |

| Rule | Reason |
| --- | --- |
| A module whose `accounts` reads `several` is a module of the account layer: its tab holds **Enabled accounts**, the default is enabled in it as "The default account" says, its row checked and locked, and the person checks other available accounts beside it. | One field gives the locked row, the install's write and the guide's words on adding more accounts, so the three cannot drift. |
| A module whose `accounts` reads `one` holds no list of accounts and serves the default alone: the hub composes its tie from `default_account`. | It is one copy for the whole system, and the default is the one account every machine with any has. |
| A module whose `accounts` reads `none` runs as no person's account: as its own system account, as root or SYSTEM, or at the seat. | Nothing it runs changes with the accounts. |

## The AI tools and what follows them

Each available account's form holds **AI tools use the hub's gateway**, one
switch per tool or app, each deciding whether that tool or app uses the
gateway for the account. Its **Coding agent** tab holds the tools of
[ai_tools.md](ai_tools.md), "The tools". Its **Other apps** tab holds the apps
that use the gateway and are no coding agent: SiYuan on an account the SiYuan
module enables, and on the default account Hermes WebUI, Ayakaleaf and AstrBot
while their modules are installed. A system service that uses the gateway runs
as no person's account, and its row on the default account decides for it.

| Rule | Reason |
| --- | --- |
| An account service, or a program run as an account, follows its own row on the account it runs as: each AI tool, Codeg's sessions through Claude Code's and Codex's, and the account's SiYuan and DeepSeek Harness instances through the `siyuan` and `dsh` rows. A system service that uses the gateway, Hermes WebUI, Ayakaleaf or AstrBot, follows its row on the default account. | Each row is the one control over what that tool or app does with the account's files, and a system service has no account of its own. |
| ComfyUI holds no gateway key and is composed no `is_gateway_used`. comfy-mcp runs inside the default account's Claude Code, Codex and OpenCode, and the models those tools drive it with follow their rows on the default account, as every tool of the account does. | comfy-mcp calls no model itself; the tool that calls comfy-mcp is the one that reaches the gateway ([modules/comfyui.md](modules/comfyui.md), "comfy-mcp"). |
| The state gives Hermes WebUI, Ayakaleaf and AstrBot `is_gateway_used` in their configuration: the `is_enabled` of the module's row on the default account, and true while the machine has no default. | The agent reads "off" from a field of its own, since an empty `model` already means the gateway serves nothing yet and leaves everything as it is. A machine with no default keeps the wiring it had. |
| While `is_gateway_used` is false, the hub composes no `NEUTRINO_GATEWAY_URL`, no `NEUTRINO_GATEWAY_KEY` and no `AI_` variable into the module's containers, and voids the module's gateway key. It generates a new key when the field turns true again. | No key works outside its row, as the device's own key follows its accounts' tool rows ([../hub_components/ai.md](../hub_components/ai.md), "A key per device as well as per client"). |
| With the field true and no model served, the agent rewrites nothing: an empty served list is not off. | A gateway restart must not rewrite the apps' settings. |
| SiYuan's and DeepSeek Harness's gateway key for an account exists while the account is enabled and its `siyuan` or `dsh` row is on, and is voided when either turns off. `settle_instance_keys` runs for each of the two at every change of the account's rows as at every change of the enabled accounts. | The account's own row decides that account's SiYuan and DeepSeek Harness, as it decides each of its AI tools. |
| The agent's AI gateway forward is open on a managed machine while some account has a tool's row on, while a SiYuan or DeepSeek Harness instance holds a key, or while some container module is installed with `is_gateway_used` true; the hub's check of an `ai` stream reads the same. On the hub's own machine `gateway_port` is the gateway's `listen_port` while some container module is installed with `is_gateway_used` true, and 0 otherwise ([../agent.md](../agent.md), "The AI gateway forward"). | The relay serves only an app that uses the gateway. |
| **Other apps** lists an app's row only where its module runs for the account: SiYuan where the SiYuan module enables the account, the three container modules on the default account while their `want` is neither empty nor `absent`. A row stored for an app not listed keeps its value. | A switch for an app the account does not have would change nothing. |
| Once at the panel's start, beside `move_legacy_device_files`, each row of `accounts.json` that holds `is_ai_tools_enabled`, as 0.6.4 wrote it, is written in this shape: with the switch on, the rows of Claude Code, Codex, Gemini CLI, OpenCode, DeepSeek Harness and SiYuan are on, and on the default account those of Hermes WebUI, Ayakaleaf and AstrBot too; every other row is off; the old choices stay; and the default account's Ayakaleaf row takes the `model` of `ayakaleaf.json`, which leaves that file. | An account that used the gateway uses it for the same tools and apps after the upgrade. This step is the one transition code, deleted once 0.6.4 is no longer an upgrade source. |

What each app holds while it uses the gateway, and what is taken out while
it does not, is the app's own page:

| App | While its row is on | While it is off | What of the person's stays |
| --- | --- | --- | --- |
| Ayakaleaf | the four `AI_` variables and the two `NEUTRINO_GATEWAY_` ones, a change restarting the app ([modules/ayakaleaf.md](modules/ayakaleaf.md), "The model") | none of them, and the app restarts | the row's model, kept on the default account's row for the next time it is on |
| Hermes WebUI | the two variables, and the agent's six keys in `config.yaml` ([modules/hermes_webui.md](modules/hermes_webui.md), "The gateway") | no variable; each key that still holds what the agent wrote is unset, and `model_overrides.custom` goes | a default the person saved in the page, a chat's own model, every other key |
| AstrBot | the gateway's source, the agent's provider and the default it set ([modules/astrbot.md](modules/astrbot.md), "The gateway") | the default reset where it names the agent's provider, the agent's provider deleted, and the source deleted while no provider of the person's is on it | the person's providers, a default naming one of them, the other profiles |
| SiYuan, for each account | the module's provider in the account's `conf.json` ([modules/siyuan.md](modules/siyuan.md), "The gateway") | the provider taken out, and `ai.agent.modelId` and `ai.editing.modelId` emptied where they named one of its models | the person's providers, and a model id naming one of them |
| DeepSeek Harness, for each account | the `neutrino` provider in the account's four profile patches and the key's line in `~/.dsh/.env` ([modules/dsh.md](modules/dsh.md), "The gateway") | the provider and the key's line taken out, and a file or a folder the agent made gone once it holds nothing else | the person's providers and keys, one saved in DSH's **Models** page while the row was on among them, and every other line |

## A wrong default

| Rule | Reason |
| --- | --- |
| A joined machine's default changes only through a new join: **Forget** on the Agents page, the agent uninstalled from the machine, then installed and joined again. So does a default the system deleted. The new row has no account, and its first account added becomes the default. | **Forget** deletes `config/devices/<id>/`, the default with it. A rejoin after `nagent leave` keeps the row and its default, and a blank link is matched to the row by the machine's id ([../agent.md](../agent.md), "Joining: one ticket, thirty minutes, spent in one step"). The uninstall takes away what the old default's modules made. |
| The hub's own machine changes its default only through a new hub, a deleted default included: the hub uninstalled with its configuration, installed again and set up, its account screen shown again. | The default comes from its setup, and an uninstall that keeps `config/` keeps the default ([../files.md](../general/files.md), "What each operation leaves behind"). |

## A machine with no default

| Rule | Reason |
| --- | --- |
| A machine with no default has no available account. The hub composes its modules with no account, Hermes WebUI, Ayakaleaf and AstrBot with `is_gateway_used` true, and ComfyUI with an empty `account`, which gives no account its shared folders and names comfy-mcp in no tool; modules already running keep running. | An upgraded machine changes nothing until the person adds its first account. |
| The panel greys every module's actions, every apply bar and **+ Add module**, with `ui.modules.default_needed` as the reason; **Available accounts** stays live ([../ui_behavior.md](../ui/ui_behavior.md), "The machine page"). The hub rejects those writes with 409 `default_account_missing`: every POST under `/api/agent/module/` but those under `account/`, and `device/remote_desktop/password/set` and `device/desktop/seat_password/reset`. | The person adds the machine's first account, its default, before anything else, and a write from another caller meets the same 409. |
| The agent has nothing of its own for it: a joined machine with no available account runs the three modules the agent carries with no instance, and the SSH server reads `stopped`. | The agent carries out the state the hub sends it ([../agent.md](../agent.md), "Who may tell the agent what"). |
| A machine online with no default is incomplete: the sidebar's machine group shows a `warn` dot and `state.incomplete` at the right of its row, where an offline machine shows `state.offline`, and offline wins. The machine page's header shows the same dot and word, and the Agents table the same dot, with the word in the row's last seen cell. `GET /api/hub/device` gives each row `default_account`, empty on an incomplete machine ([../ui_behavior.md](../ui/ui_behavior.md), "The Agents page"). | One state has one word everywhere, and amber means a state that waits for the person ([../visual.md](../ui/visual.md), "Colour carries one meaning each"). |
| Once at the panel's start, beside `move_legacy_device_files`, each `accounts.json` with no `default_account` key, as 0.6.1 wrote it, gets the key: its first available account, the one added earliest, with no other condition and no question, and empty when it has none. That account moves first in every module file that enables it, and is added to Terminal, the SSH server and every module of the account layer whose `want` is neither empty nor `absent`; nothing new installs. | This step is the one transition code, deleted once 0.6.1 is no longer an upgrade source. A file that holds the key, empty included, is never read by it again. |
| After that step Hermes WebUI, Ayakaleaf and AstrBot follow their rows on that account: an off row takes its app off the gateway, and turning it on brings it back. A machine with no account is incomplete. | The default's rows are their one rule, and one press of a row brings its app's gateway back. |
