# A device module

A device module is software the hub administers on a managed machine. One
manifest in the hub names where the software comes from, the runner named in
its platform entry makes the machine match the hub's `want`, and one flow
takes every module from the manifest to a published entry: the install on
[module_install.md](module_install.md), the run and the publish on this
page. Each module's own page under `modules/` holds what differs for it;
the agent around the modules, its states and `want`, is
[agent.md](../agent.md). The hub maintains the set of modules itself, and
a module the agent has no runner for reads `unsupported`.

## How a module runs

| Kind | Modules and their `runner` | What the machinery does for it | What the module supplies |
| --- | --- | --- | --- |
| Carried by the agent | Terminal, `terminal`; Remote desktop, `remote_desktop`, which also detects a person's own AnyDesk and TeamViewer; the SSH server, `ssh_server` | runs the module's applier; the four presses are refused `module_not_optional` | its configuration file, its runner, one applier per system where the systems differ ([modules/terminal.md](modules/terminal.md), [modules/remote_desktop.md](modules/remote_desktop.md), [modules/ssh_server.md](modules/ssh_server.md)) |
| Software the module configures | File share, `samba` on Linux and `samba_native` on Windows and macOS; Containers, `podman` on Linux and `podman_machine` on Windows and macOS | renders the module's files and drives the system's own service; on Windows and macOS the file share drives the system's SMB server, and Containers runs a Podman machine of one account | its configuration, its renderer and its applier ([modules/file_share.md](modules/file_share.md), [modules/containers.md](modules/containers.md)) |
| A service with a system account of its own | Gitea, `gitea`; Ollama, `ollama`; ComfyUI, `comfyui` | makes the account and the service: Gitea in the publisher's layout on every system, Ollama and ComfyUI in the module's directory and its data directory under the state root, ComfyUI's Python environment in its data directory, and ComfyUI's forwarder | its configuration, one applier per system, Gitea's rendered `app.ini`, Ollama's and ComfyUI's environment, and ComfyUI's shared folders and comfy-mcp ([modules/gitea.md](modules/gitea.md), [modules/ollama.md](modules/ollama.md), [modules/comfyui.md](modules/comfyui.md)) |
| A program run as a person's account | VS Code, `vscode`; VSCodium, `vs_codium`; code-server, `code_server`, no longer supported from 0.7.8; CloudCLI, `cloudcli`; Codeg, `codeg`; DeepSeek Harness, `dsh`; CodeBuddy Code, `codebuddy_code`; Kimi Code, `kimi_code`; OpenIDEA, `openidea`; SiYuan, `siyuan` | the whole flow of this page: one account service per instance, the forwarder, the `web` entry, the shared router and the shared panel; for CodeBuddy Code and Kimi Code also a command line program's launcher and `PATH` ([modules/codebuddy_code.md](modules/codebuddy_code.md), [modules/kimi_code.md](modules/kimi_code.md)) | `config.py`, `constants.py` and `hooks.py` ([modules/vscode.md](modules/vscode.md), [modules/code_server.md](modules/code_server.md), [modules/cloudcli.md](modules/cloudcli.md), [modules/codeg.md](modules/codeg.md), [modules/dsh.md](modules/dsh.md), [modules/codebuddy_code.md](modules/codebuddy_code.md), [modules/kimi_code.md](modules/kimi_code.md), [modules/openidea.md](modules/openidea.md), [modules/siyuan.md](modules/siyuan.md)) |
| Container images | Hermes WebUI, Ayakaleaf and AstrBot, `container` | runs the images as hub containers on the Containers module, one network per module, and the forwarder where the module has a page | its images in the manifest, the containers it composes on the hub, and its `hooks.py` where it has a page or a step after its first start ([module_install.md](module_install.md), "From container images", [modules/hermes_webui.md](modules/hermes_webui.md), [modules/ayakaleaf.md](modules/ayakaleaf.md), [modules/astrbot.md](modules/astrbot.md)) |
| A program you run (普通程序) | Codex, `codex`; Claude Code, `claude_code`; OpenCode, `opencode`; Grok Build, `grok_build`; MiniMax Code, `minimax_code`; Qoder CLI, `qoder_cli`; Copilot CLI, `copilot_cli`; Gemini CLI, `gemini_cli`; pi, `pi`; Antigravity CLI, `agy`; Grok Build Desktop, `grok_build_desktop`; ZCode, `zcode` | a launcher on each enabled account's `PATH`, a shortcut to a desktop program, or both. For a command line program, `modules/shared/programs.py` and `modules/shared/program_path.py`: the module's copy, the launcher, the record and each enabled account's `PATH` put first ([agent.md](../agent.md), "Parallel, never take over"); for Grok Build, MiniMax Code and Qoder CLI, each account's own copy installed by CloudCLI's npm install; for a desktop program with no launcher, `modules/shared/desktop_program.py`: one copy for the whole machine and the shortcut the engine makes; no service, no port, no forwarder and no published entry | `config.py`, `constants.py` and `hooks.py`: the program's name, how its version reads, what its launcher sets, and where the program needs it the runtime it runs with ([modules/codex.md](modules/codex.md), [modules/claude_code.md](modules/claude_code.md), [modules/opencode.md](modules/opencode.md), [modules/grok_build.md](modules/grok_build.md), [modules/minimax_code.md](modules/minimax_code.md), [modules/qoder_cli.md](modules/qoder_cli.md), [modules/copilot_cli.md](modules/copilot_cli.md), [modules/gemini_cli.md](modules/gemini_cli.md), [modules/pi.md](modules/pi.md), [modules/agy.md](modules/agy.md)); for a desktop program, `constants.py` and `runner.py` ([modules/grok_build_desktop.md](modules/grok_build_desktop.md), [modules/zcode.md](modules/zcode.md)) |

A program you run is a program a person starts, and no service runs it:
a command line program puts a launcher on each enabled account's `PATH`, a
desktop program a shortcut every account sees ("Shortcuts"), and a module
may do both. A command line program of this table writes no shortcut.

`runner` names the agent runner, and an agent that has no runner of that
name reports the module `unsupported`. Where a module's software comes
from, its manifest, its install and what its uninstall removes are
[module_install.md](module_install.md). A runner and an install method are
independent: Containers runs one way on every system and installs by two
methods.

| Rule | Reason |
| --- | --- |
| A program published in two editions, an international one and a mainland one, is two modules, each with its own name, manifest, page and catalog card. Qoder CLI's international edition is `qoder_cli` ([modules/qoder_cli.md](modules/qoder_cli.md)). | The two editions sign in to two services with two accounts, and each machine needs the one its person holds an account of; one module holds one install, one version list and one updater. |

## A service's own account on Windows

Ollama and ComfyUI run on Windows as a local account the module makes,
`neutrino_ollama` and `neutrino_comfyui`, as they do on Linux and macOS.
`platforms/windows_service_account.py` makes and removes such an account
for both, through the agent's PowerShell host and the local security
policy. The module's `account` step makes it, and its scheduled task and
every one-shot task of the module run under its login.

| Rule | Reason |
| --- | --- |
| The agent makes the password, 32 random bytes in URL-safe base64 with `Aa1!` after them, and keeps it in `service_accounts\<account>.password` under the state root, a file SYSTEM and the administrators alone read. It never appears in a log or on a command line. A kept password Windows refuses, or none kept, is replaced at the next `account` step. | A task under an account's login stores the password with the Task Scheduler, and the agent registers the task again at each change. The four characters meet Windows' complexity rule wherever a policy turns it on. |
| The password never expires, and the account cannot change it. The sign-in screen hides it, an entry of 0 under `Winlogon\SpecialAccounts\UserList`. | No person signs in as the account, and an expired password stops the task at a boot. |
| The local security policy grants the account "Log on as a batch job", `SeBatchLogonRight`, and denies it the console, RDP and the network: `SeDenyInteractiveLogonRight`, `SeDenyRemoteInteractiveLogonRight` and `SeDenyNetworkLogonRight`. | A task under the account's login signs in with a batch logon. The account is the service's alone. |
| The account is in no local group. | Its token holds the Users group through Authenticated Users, which reads the module's directory. A group adds rights the service has no use for. |
| Each setting is read back before the account counts as made, and one that does not read back fails the step `user_create_failed {user, detail}`. An account of the name whose description is not `Neutrino service account` is refused the same way and never changed. | A setting Windows ignores leaves the account other than the module needs. A local account of the name can be a person's, or the file share's, whose password is its person's. |
| The account goes at an uninstall whose Uninstall dialog checks it, a `service_account` data path ([module_install.md](module_install.md), "What an uninstall removes"), and stays otherwise. Its removal takes the account's rights, its profile, found by the account's SID in `ProfileList` and removed through `Win32_UserProfile`, then the account and its password file. A profile folder left after its entry is gone, the one `ProfileImagePath` named, is deleted with `rmdir /s /q`, which follows no junction. A profile Windows keeps loaded is tried three times, 2 seconds apart; then the account goes, and the task `neutrino_profile_removal_<SID>` of SYSTEM's tries the profile the same way at each start, every 10 seconds for 2 minutes, and unregisters itself once its entry and its folder are gone. | Windows makes a profile at the account's first batch logon. A profile's path is the one `ProfileList` names, and a removed account leaves its rights in the policy under its SID. In the lab Windows 11 kept the hive of an account whose task had stopped loaded until the next start, 10 minutes and more after the task and the account were gone, and refused the profile's removal with "being used by another process"; no process held a handle to the hive. At a start one of two such removals failed once and worked a minute later, and once `Win32_UserProfile` removed the entry and left the folder whole. |
| The task under the account's login runs at the normal priority. A start of the task when it does not run registers it again with the login first. | The Task Scheduler's own priority is below normal, which slows the server. Windows can refuse the login a task keeps at a boot ("The run"). |

## Capabilities

The capability chip (功能) names what a module gives a person, in one chip
beside the source chip and the kind chip, its words in a fixed order,
Command line (命令行) · Network app (网络应用) · Desktop (桌面端), each
present only where the module gives it; a module that gives none shows no
chip. The hub derives the words and the module row carries them as
`capabilities`, `cli`, `network_app` and `desktop`
([../protocol.md](../protocol.md), "`/api/agent/module`").

| Capability | A module gives it when | Read from |
| --- | --- | --- |
| `cli` | a launcher puts its command on each enabled account's `PATH` | its row in the description table: a command line program, or `has_launcher` |
| `network_app` | it publishes an app entry a client opens or connects to, HTTP, HTTPS, TCP or UDP | its row's `entry_types`, the types of the entries it publishes, holding `web` or `port`; `ssh` and `file` entries are no network app |
| `desktop` | it installs a program with a window and a shortcut to it | a component with a `desktop` ([module_install.md](module_install.md), "Components") |

| Rule | Reason |
| --- | --- |
| A module of several components gives what its components name on the machine's entry, joined, and nothing else. A module of one component reads its row. | A component's manifest says what it installs, and the row says what a module of one part publishes. |
| No manifest and no row names a capability as a bool. The hub derives every word. | One fact, the launcher, the entry or the shortcut, decides the word, and a flag beside it can disagree. |
| The word `feature` is not used for capabilities. | The panel's feature names an edition, the international one or the mainland one. |

## Shortcuts

A shortcut is how a person opens a module's desktop program: one per module
on each system, made for every account of the machine.

| System | The shortcut | Its icon |
| --- | --- | --- |
| Linux | `/usr/share/applications/neutrino-<module>.desktop`, `Exec` the program with `env` and the shortcut's variables before it where it names any, `Categories=Development;` | the manifest's `icon` copied to `/usr/share/pixmaps/neutrino-<module>.<ext>`; for an AppImage the manifest names no icon for, the `.DirIcon` its image carries, written there as `.png` or `.svg` |
| Windows | `<name>.lnk` in `%ProgramData%\Microsoft\Windows\Start Menu\Programs`, the Start menu every account sees, written through the agent's PowerShell host | the program's own |
| macOS | `/Applications/<name>.app`, a link to the program's bundle under the module's directory | the bundle's own |

| Rule | Reason |
| --- | --- |
| The shortcut is made by the install task's step `desktop {component}`, after `verify`, and removed by the component's removal and by the uninstall. | The program is there before its shortcut, and nothing of the module stays after it. |
| On a machine with no desktop the desktop component is not installed. The agent reports `has_desktop` in its platform: on Linux a session file under `/usr/share/xsessions` or `/usr/share/wayland-sessions`, on Windows the system's `explorer.exe`, which Server Core lacks, and on macOS always. | A server with no desktop installs the page alone, as 0.6.4 decided; a session file is there whether or not a person is signed in. |
| A Windows or macOS shortcut of the same name that the module did not make, one whose target is outside the module's directory, stays as it is: the module neither replaces nor removes it, and its step logs that the person's shortcut stays. | The person's own copy of the program is the person's ([../agent.md](../agent.md), "Parallel, never take over"). |
| A system whose manifest names no program for it gets no shortcut from the module, the component still installed. | An installer that makes its own Start menu entry, an msi among them, needs no second one. |
| The Linux shortcut is named after the module, `neutrino-<module>`, and is always the module's. | No person's file under `/usr/share/applications` carries the prefix. |
| The agent reads an AppImage's icon out of its squashfs image itself, through `modules/shared/appimage_icon.py`: the image after the ELF section headers, `.DirIcon` at its root, a link followed inside the image, blocks compressed with gzip through Python's zlib and with zstd through the system's `zstd`, which the manifest's `packages` install where the image is zstd. A link that names an absolute path or `..`, an icon that is no PNG or SVG, an icon over 4 MiB, and an image of another compression give the shortcut no icon. Nothing in the AppImage runs. | A menu shows no icon for a shortcut that names none, and the icon is inside the image alone. Running the AppImage to unpack it would run the publisher's program as root. Of the AppImages the modules carry, ZCode's image is gzip, and Grok Build Desktop's and OpenIDEA's are zstd. |
| On Linux the runner of an Electron program, VS Code's and VSCodium's, makes its `chrome-sandbox` setuid root after the unpack, through `allow_sandbox_helper()`. | Ubuntu from 24.04 refuses an unprivileged program the namespaces Electron's own sandbox opens, and Electron then starts through that helper, which runs only setuid root; the publishers' own packages set the same bit. |
| A program run as an account stops its instances before a component's removal, and the task's `start` brings back those still chosen; its uninstall and its removal take an `msi` off by the kept file, `msiexec /x`. | Windows refuses to delete a program file a running process holds, and an msi's files are its installer's to remove. |

## The run

A program you run runs nothing of its own, and this section and "The
publish" do not reach it; "The launcher and the account's `PATH`" holds what
it puts on the machine.

One instance runs per enabled account of the module, an available account of
the machine ([accounts.md](accounts.md), "Available accounts"). The
account service layer, `modules/shared/account_service/` with one file per system, writes
the service definition, starts, stops, disables, enables, removes and
queries it:

| System | The service | A stop, and the start after it |
| --- | --- | --- |
| Linux | the unit `neutrino_<module>@<account>.service` with `User=<account>`, its output in the unit's journal | `systemctl disable --now`; the start runs `systemctl enable --now` |
| macOS | the LaunchDaemon `com.neutrino.<module>.<account>` with `UserName`, its output where the module says, and `AbandonProcessGroup` where the module asks for it, so the processes the program started keep running when the job stops | `launchctl disable system/<label>`, then the job unloaded; the start runs `launchctl enable system/<label>` before it loads the job |
| Windows | a scheduled task under the account's login, the one the account's row on the machine page holds, started at boot with no time limit and a limited token; a stop ends the task's whole process tree | `Disable-ScheduledTask` after the stop; the start runs `Enable-ScheduledTask` before it starts the task |

On Windows a module whose hooks name `is_in_desktop_session`, DeepSeek
Harness alone ([modules/dsh.md](modules/dsh.md), "The service"), runs each
instance in its account's desktop session instead: the task is registered
with the account's interactive token and no password, starts at the
account's logon, and runs its command line under `conhost.exe --headless`,
so no window shows. The instance runs only while the account has an active
or a disconnected session; a start of an account with no session enables
the task alone, and a stop disables it as every task's. Linux and macOS
read no such name: there the module's instances are the system services of
the table above.

| Rule | Reason |
| --- | --- |
| Only Windows runs an instance in the desktop session. | A Windows service runs in session 0, which has no desktop, and a program there cannot reach the person's screen. A LaunchDaemon on macOS starts a program that reaches the signed-in person's GUI session through LaunchServices, and DSH's computer use worked from one in the lab; Linux has no module that drives a desktop. |
| An instance whose account is not signed in reads `account_not_signed_in` while the module is not stopped, keeps the module `running` and never reads `page_silent`; the hub lists its entry unhealthy. | Its account's next sign-in starts it with no press, and a client shows the entry it will open then. |
| Every account's instance is its own: two accounts signed in at once each run their own in their own session. | A desktop session is one account's. |
| An instance an earlier version ran under the account's login is registered again at the first write, and the account's batch logon right is released. | An upgrade in place leaves no second copy running. |
| A file the module names stale, such as its server's socket, is deleted as the account before each start of the program: by the unit's `ExecStartPre=-/bin/rm -f -- <file>` on Linux, and on macOS by `/bin/sh`, which deletes it and then runs the program in its own place. | A server stopped by a signal leaves its socket, and its next start fails with `EADDRINUSE`: VSCodium's web server did after every stop. systemd and launchd also start the program at boot and after it ends, with no agent step before them. |
| On Linux and macOS a define takes away what a build that ran the instances in the desktop session left: the user manager's template `/etc/systemd/user/neutrino_<module>@.service` with each unit `graphical-session.target` wants stopped in its account's manager, the module's `session/` folder and its log files under `/var/log/neutrino/agent/`, and each LaunchAgent `/Library/LaunchAgents/com.neutrino.<module>.<account>.plist` booted out of `gui/<uid>`. | Test builds ran DSH in the desktop session on all three systems, and a machine they reached goes back to the system service with no second copy left. |

A stopped instance stays stopped across a reboot, and the module's
**Start** enables it again ([agent.md](../agent.md), "A stopped module stays
stopped"). Containers' keeper is an account service like the others, so
Containers' **Stop** keeps the Podman machine stopped across a reboot too.
An instance with no stopped mark that stays down for 5 minutes reads
`page_silent {port}`.

A task under an account's login signs the account in with a batch logon,
and Windows admits that logon only for an account with "Log on as a batch
job", `SeBatchLogonRight`:

| Rule | Reason |
| --- | --- |
| The agent grants the account the right when it registers a task under the account's login, and takes it away when it removes the account's last such task. The tasks are an instance's, a one-shot task of `run_as_account` and CloudCLI's install task alike. | An administrator has the right through its group, and a standard account does not. On Windows 11 a task registered under a standard account's login read "has not yet run" after its start, and with the grant that account's SiYuan instance ran and the right was gone after the module's uninstall. The right is granted when a task needs it and taken away when none does. |
| An account that passes a batch logon before the agent registers its first task, an administrator or an account the person granted the right, is never granted it. `batch_logon.json` under the state root lists each account with a task, its tasks and whether its right is the agent's grant. The agent takes away only its own grants, at the last task's removal and at the uninstall's cleanup. | The right an account had before the agent is the person's ([agent.md](../agent.md), "Parallel, never take over"). |
| A start of a task that does not run registers the task again with the login the state names, under the same description, before it starts it. | Windows can refuse the login a task keeps at a boot. On the lab's Windows 11 the WSL features were turned on and off again, and virtualization-based security with them: at the reboot that turned them off both SSH server tasks stayed `Ready`, and at every reboot after it the administrator's task did. The boot start and each later start failed `LogonUserExEx` with `0x8007052E`, and a task registered again signed in. |
| The first read of a module's instances after the agent starts asks for one configure task when a task is enabled, reads `Ready`, and does not run, `is_start_owed` in the layer's reading. The configure task runs each enabled account's step, whose start registers the task again. A module whose `want` is `stopped` has every task disabled, so none is owed a start. | A boot start that failed leaves the module down while its `want` is `running`, and a person's apply was the one way back: in the lab the SSH server stayed down for more than 3 minutes until its accounts were switched off and on. One ask per agent start tries nothing again on a timer ([../agent.md](../agent.md), "One session, everything on it"). |

The files the service names are written by the layer in folders root
owns: a file the account runs or owns, such as VS Code's token, is the
account's in a folder of root's, and a file the account must only read,
such as the SSH server's host key, is root's, SYSTEM's on Windows, in a
folder of root's that the account alone reads beside root
([modules/ssh_server.md](modules/ssh_server.md), "What runs"). The layer
writes into no folder an account can change.

The service's environment is written from scratch, with nothing inherited
from a login profile or a version manager, and the module's `hooks.py`
composes it: the command line, the variables, the `umask` the module asks
for, and where stdout and stderr go. The runtime the module carries is
first on `PATH`, then the account's `~/.local/bin` and `~/bin`, then the
system's own directories ([cloudcli.md](modules/cloudcli.md)). What the first start
does, a registration or a first-run file, is the module's hook as well.

The agent takes each instance's port itself, the first free port on
`127.0.0.1` from the module's base port up, at the instance's first start,
and keeps it in the instance's record ([../protocol.md](../protocol.md), "The
account layer in the state"). The instance listens on loopback alone, and
the agent's forwarder,
`modules/shared/http_forward.py`, is in front of it on `127.0.0.1` at
the instance's port, where the agent's end of a `connect` stream reaches it.
The hub generates a token from the instance's secret on every `service` ask,
`base64url(expiry || nonce || HMAC-SHA256(secret, expiry || nonce))` with
`expiry` 60 seconds ahead by the hub's clock, and the forwarder checks it on
the device against the hub's time, the machine's clock plus the offset the
agent keeps from each `welcome` ([agent.md](../agent.md), "Every later
connection"), with no call to the hub, and spends it once. The module's one rule for turning that
token into a login, a cookie of the forwarder's own, the page's own login
state or a value in the browser's storage, is its hook, and every module's
forwarder answers 401 to a request carrying neither a token nor the login.
A module whose rule reads a request's body adds two hooks: `is_body_judged`,
true for a request the forwarder reads whole before it passes it on, and
`admit_body`, the rule for that request and its body. The forwarder reads at
most 4 MiB of such a body and answers 401 to a longer one
([modules/astrbot.md](modules/astrbot.md), "The page").
A module whose page admits the browser by a token of its own, VS Code,
names no rule, and its server takes the token itself. A hook that signs in
to the page's own login sends the page what a program sends: one request
where the page takes the password alone, as Hermes WebUI's does, and two
where it first gives a session and the CSRF token that session's login
needs, as Ayakaleaf's does ([modules/ayakaleaf.md](modules/ayakaleaf.md),
"The page"). AstrBot's one request takes the user and the password and
returns a token, which a page of the forwarder's own stores in the browser
([modules/astrbot.md](modules/astrbot.md), "The page").

An App share's visitor reaches a module's page through the same forwarder,
and every module with a page names `web_share`
([module_install.md](module_install.md), "The manifest"). With
`guest_login` `run_account` the hub hands a visitor the material it hands a
client for the entry, VS Code's connection token or a token under the
instance's own secret ([../protocol.md](../protocol.md), "The service
frame"), so the forwarder, or VS Code's own server, signs the visitor in as
the account the app runs as, the way it signs in the owner's clients. A
module whose `guest_login` is `guest_account` takes a second kind of token: the hub mints
it in the same form with the secret of the share's guest account, which the
state carries with the module, and the forwarder that verifies a token
under a guest's secret signs that browser in as that guest's account. A
token under the module's own secret signs the browser in as the owner, as
for the owner's clients. The forwarder's checks below hold for a visitor
as for a client: the share's page sends every request with `Host`
`127.0.0.1` and an `Origin` of the same host, or none.

Every forwarder holds the same checks before its module's rule, because a
client opens every app on its own loopback, where any page the person's
browser loads can send it requests:

| Rule | Reason |
| --- | --- |
| A request whose `Host`, its port aside, is not `127.0.0.1`, `[::1]`, `localhost` or the instance's `local_name`, its app's local name the state carries with the instance, is answered 421 and passed to nobody. | A page whose own domain resolves to `127.0.0.1` sends its own name as `Host`, so no other site reaches an instance through an open forward. |
| A request whose `Origin` is present and names another scheme, host or port than its own `Host` is answered 403. A WebSocket upgrade always carries `Origin`. | A browser sends every cookie of `127.0.0.1` to every port of it, so on macOS and iOS a page of one app could otherwise act with another app's login. |
| The forwarder's login cookie is named per entry, `cookie_name`, which the state carries with the instance: `neutrino_` and the first 12 hex characters of the SHA-256 of the entry's id. | Cookies on `127.0.0.1` are kept by name alone, and two instances' cookies of one name sign each other out. |
| A page whose login is a cookie of its own gets it renamed by the forwarder both ways: `cookie_name` toward the browser, in every `Set-Cookie` the page returns, and the page's own name toward the page, in every request, every cookie the browser holds under a name of the page's dropped. SiYuan's name is the fixed `siyuan` ([modules/siyuan.md](modules/siyuan.md)), and DeepSeek Harness's is `dsh-auth-` and a hash of the request's `Host` ([modules/dsh.md](modules/dsh.md)). | The page's cookie then has the entry's own name on the browser, as the forwarder's own login cookie has, and the page reads the name it set. Every other forwarder takes a `neutrino_` cookie that is not its own out of its requests, so no other app's page receives the login. |
| The forwarder takes each cookie whose name starts with `neutrino_` and is not its own `cookie_name` out of `Cookie` in every request it passes on, a WebSocket upgrade's included: the hub panel's session, `neutrino_session_<hub>` ([../protocol.md](../protocol.md), "The panel ports"), and every other forwarder's login. | A browser sends a host's cookies to every port of that host. On macOS and iOS every forwarder's page shares `127.0.0.1`, so a page would otherwise receive the login of every other app the person opened, and a page on the same machine could replay it at that app's forwarder. A person can open the panel on `127.0.0.1` too. A page no forwarder serves opens on `[::1]` there, a host no forwarder's cookie is set on ([../client.md](../client.md), "The Apps page"). The hub's app forwards take the panel's session out of every request, and every `neutrino_` cookie out of a request to a page no forwarder serves ([../protocol.md](../protocol.md), "The app forwards"). |
| A token on the address, `?tkn=`, is traded for the login at the first request and answered with a redirect to the same path without it. | The token leaves the address bar and the browser's history at once. |
| A forwarder keeps the browser's connection open across requests: it passes each request on over a connection to the instance that it keeps for that browser connection, and never puts `Connection: close` in place of the request's own. Each request on a kept connection goes through the checks above, as the first did. | Every connection the browser opens is a new stream through the hub, and a stream costs at least one round trip before its first byte; measured on 2026-10-26 at a 100 ms round trip, code-server's first screen took 5.85 s through 0.5's channel, where every request closed its connection. |
| Before a request goes on the connection to the instance kept for a browser's connection, the forwarder checks that the instance has not ended it, and opens a new one when it has. | An instance may end a kept connection after any answer, and a request with a body cannot be sent again once it was read. Codeg 0.49.0 answers a route that reads no body, such as `/api/list_opened_tabs`, before the body arrives, and then at times ends the connection though its answer kept it open: in the 0.6.4 lab, with the body 0.1 seconds after the head, 2 to 22 of 100 such answers. The next request on that connection, `/api/acp_get_agent_status` with its body, then read 502 from the forwarder in 6 of 100 rounds, and in none once the forwarder checked first. |
| Both of a forwarder's sockets, the one the agent's transport dialled and the one to the instance, set `TCP_NODELAY`. | A small response is sent at once and never waits for the acknowledgement of the one before it. |
| A forwarder's listening socket queues up to 128 connections before it accepts them. | A page's first load opens many streams at once, and each reaches the forwarder as a new connection. Measured on Linux with Python's default queue of 5, 22 to 25 of 32 connections opened at once waited 1 to 2 seconds for the kernel to send them again. |

The per-account data, what the program writes for that account, is under
the account's own Neutrino tree, `~/.local/share/neutrino/agent/<module>/` on
Linux, `~/Library/Application Support/Neutrino/agent/<module>/` on macOS and
`%LOCALAPPDATA%\Neutrino\agent\<module>\` on Windows, made as the account:
on Linux and macOS through the step-down, on Windows on a thread acting as
the account under its login. Every read, write and removal the agent makes
there, a log it reads for the journal among them, runs as the account
([../agent.md](../agent.md), "Acting for an account").
An uninstall removes the service definitions, the forwarder's records and
the unpack under the state root, deletes the per-account data directory
only where the Uninstall dialog checks it ([module_install.md](module_install.md),
"What an uninstall removes"), and keeps every other file in the account's
home.

## The publish

Each instance a running module serves is one app,
`<module>_<device id>_<account>`, titled `<Title> (<account>)`, with one
`web` entry named `web`, so the entry's id is
`<module>_<device id>_<account>_web`; the entry has `is_token_required: true`
and `description_code` `<module>_module` ([../protocol.md](../protocol.md),
"Apps"). The entry exists while the device reports the instance running,
and, unhealthy, while it reports a Windows instance run in the desktop
session `account_not_signed_in`; and
a client opens it at its own forward's address with the token the `service`
frame hands. The panel's **Open** on the Services page opens it at the
hub's app forward with the same token ([../protocol.md](../protocol.md),
"The app forwards").

| Rule | Reason |
| --- | --- |
| A client's **Open** and the panel's are one mechanism: one function mints the token, the forwarder spends it once at `?tkn=`, and its login signs the browser in as the account. Only the forward in front of the app differs, the client's on its own loopback and the hub's on the hub's loopback. | A person at the hub's own browser opens the app as a client does, and the forwarder judges both the same. An App share's guest account is never used for it. |

## The launcher and the account's `PATH`

A command line program's own copy is unpacked under its module's directory
like any archive, or installed by npm into each enabled account's own
prefix where its package must run an install script
([module_install.md](module_install.md), "Artifacts"), and the module
writes one launcher for it, `bin/<name>` in the module's directory,
`bin\<name>.cmd` on Windows. The launcher is a script that sets what the
module's page names and starts the copy with the arguments it was given, through the module's own runtime where the copy is
a script, as Gemini CLI's bundle runs on the module's Node.js. Each enabled
account's `PATH` reaches the copy through the launcher's folder
([agent.md](../agent.md), "Parallel, never take over"). CodeBuddy Code and
Kimi Code, programs run as an account, put a launcher on the same `PATH`
beside their pages ([modules/codebuddy_code.md](modules/codebuddy_code.md),
[modules/kimi_code.md](modules/kimi_code.md)).

| Rule | Reason |
| --- | --- |
| The launcher is the one file in `bin/`, root's and read-only to every account as the unpack is, and on Linux with SELinux `bin/` is labelled `bin_t` with the unpack ([module_install.md](module_install.md), "From the hub's cache"). | The folder a `PATH` names holds the program's name and none of its helpers. |
| The launcher of a copy npm installs per account names the file under the running account's home, `$HOME` or `%USERPROFILE%`, run by the module's Node.js where the file is a script, so each account runs its own copy through the one launcher. | npm's install as the account puts each copy in that account's own prefix, and the folder a `PATH` names is one for every account. |
| A program run as an account whose package also gives a person a command, CodeBuddy Code's, writes the same launcher and the same `PATH` entries for each enabled account, and gives an account's `PATH` back when its instance goes. | One mechanism puts every module's command on `PATH`. |
| The launcher sets only what the module's copy needs, such as `DISABLE_UPDATES` for Claude Code. The gateway's address and key stay in the files the machine's AI tools setting writes ([ai_tools.md](ai_tools.md)). | One mechanism writes the gateway, and the person's copy reads the same files. |
| Each value the launcher sets is quoted for its shell, `NAME='value'` where it needs quoting on Linux and macOS and `set "NAME=value"` on Windows. A value may name a path in the module's directory, such as Copilot CLI's unpack folder ([modules/copilot_cli.md](modules/copilot_cli.md)). | A path under `/Library/Application Support` holds a space. |
| `verify` runs with every variable the launcher sets, beside the home folder its page names. | The copy `verify` starts is the one the launcher starts, and a first start that writes, as Copilot CLI's unpack does, writes where the launcher points it. |
| The version a program reports is the `version` of the `package.json` beside its copy, and, for a copy with none, the first dotted number the program prints for the argument its module names, read once for each copy. | A program that is one file, as Antigravity CLI's and Kimi Code's are, carries no `package.json`, and running it at each report would cost a start each time. |
| On Linux and macOS `env.sh` in the account's Neutrino tree and the line in each startup file put the launcher's folder first ([agent.md](../agent.md), "The account's startup files"). The module makes no link, and `~/.local/bin` is not touched. | A folder at the front of `PATH` is found before every copy, where a link in `~/.local/bin` comes after every folder in front of it, and macOS puts `~/.local/bin` on no `PATH`. |
| On Windows the account's user `PATH` gains the launcher's folder at its front, its full path spelled out. The value is read unexpanded with its own type, `REG_EXPAND_SZ` or `REG_SZ`, written back with that type and every other entry as it was, and Windows is told the environment changed, which processes started afterwards read. A value the module made is deleted once its entry goes and leaves it empty. | A write that expands or retypes the value breaks the person's entries that name `%USERPROFILE%` or another variable, and an account unchecked gets its value back as it was. |
| Neutrino's own sessions put the launcher folders first as each one starts: a Terminal shell and an `exec` from the account's `programs` in the state, and an SSH server session from `path_folders` in its instance's run directory, which the agent writes again when the programs change and which changes no service ([modules/ssh_server.md](modules/ssh_server.md), "The `PATH` of a session"). | A program checked or unchecked reaches the next session, and no open session ends. |
| On Windows the module's record keeps each account's login, root-only as the whole record is, and the entry of an account no longer enabled is removed with that login. | Removing the entry runs as the account, and the state names no login for an account it no longer enables. |
| A program whose module the state does not name changes no account's `PATH`, and reads `installed` only while its module's copy is in the module's directory. | A `PATH` changes only for an account the person enabled, and a person's own copy alone does not make a machine show the module. |

## The hub side

The hub describes every module once, in the description table
`modules/devices/module_table.py`: its kind, the word of its kind chip
([module_install.md](module_install.md), "The source chip and the kind
chip"), the accounts it serves, `accounts`, `several`, `one` or `none`
([accounts.md](accounts.md), "Which modules serve which accounts"), its
configuration file name under `config/devices/<id>/`, the fields the vault seals in it, the published
entry's `description_code` and the types of the entries it publishes,
`entry_types`, which the capability chip reads ("Capabilities"), and the
panel kind the machine page draws. The
table's rows are in the one order every list of modules shows, and the
manifest loader returns the modules in it ([ui_behavior.md](../ui/ui_behavior.md),
"The machine page"). The ten programs run as an account, the ten command
line programs, Terminal, the file share and the SSH server share one router,
`routers/agent/module_instances.py`, which serves `GET
/api/agent/module/<module>` and `POST /api/agent/module/<module>/set` for
each from that table; VS Code's terms acceptance stays in
`module_vscode_terms.py`. Their secrets, each enabled account's token secret,
CloudCLI's password and SiYuan's access code, are generated the first time the account is enabled
and kept sealed under the vault's data key in
`config/devices/<id>/<module>.json`, and the state carries them opened. SiYuan's and DeepSeek Harness's gateway key per enabled account is generated while the account's `siyuan` or `dsh` row is on, and voided when the account is disabled or its row turns off ([modules/siyuan.md](modules/siyuan.md), "The gateway", [modules/dsh.md](modules/dsh.md), "The gateway"). A command line program generates no secret. A row that names `has_launcher`, CodeBuddy Code's and Kimi Code's, joins the command line programs in each enabled account's `programs` ([../protocol.md](../protocol.md), "The account layer in the state"). The panel draws all twenty-three with one `instances_panel.tsx`
([ui_behavior.md](../ui/ui_behavior.md), "The machine page").

## An engine of the AI gateway

A local engine serves language models on its machine, and the hub makes them
providers of its AI gateway. This section is the whole contract of one; what
the hub does with it is in
[../hub_components/ai.md](../hub_components/ai.md), "Every machine's engines".

| Rule | Reason |
| --- | --- |
| The module's row in the hub's table is marked `is_engine` and holds the sealed field `engine_key_sealed`. Nothing else in the hub or in the agent's `connect` stream names the module. | One more engine is one more row, a manifest and a runner. |
| The module's `details` carry `engine`, `{port, models}`, while its own server answers on loopback, and leave it out otherwise. `models` is every model that answers a chat, `{name, setting_context_length, trained_context_length}` each: the name a request asks for, the length the engine loads the model at, and the length it was trained for, 0 for a number the engine does not name. | The report is the one thing the hub reads. A model that answers no chat, such as an embedding model, fails every request of a tool given its name. |
| The list in a report is at most one report old after a model is added or removed, and a read of it that fails keeps the last one. Before the first good read the row names no engine. | A person who pulls a model looks for it at once. An engine busy loading a model can miss one answer, and its models do not leave the tools for it. |
| A person's own copy, reported as a `conflict`, has no engine, and a model of it reaches no one. | The hub serves what the module runs. The person removes the copy to use the module. |
| The server listens on `127.0.0.1` alone. The agent picks its port at the first `configure`, the first free one from the module's own base port up, and keeps it in the module's record, which root alone reads. It is picked again only when another program holds the kept one while the server is stopped. | Two programs want the same well-known port on one machine, and a port that stays lets a person's own tool keep its address. |
| The module's configuration carries `engine_key`, the key the hub made for this engine on this machine, empty where the hub has none. An engine that takes a key is started with it, where no command line shows it. An engine that takes none ignores it. | Every account of a machine reaches its loopback. The gateway sends the key in every request, so an engine with a key answers the hub alone. |
| The agent publishes the engine's port to the hub's transport while the row names it ([../agent.md](../agent.md), "The connect stream"), and the module publishes no entry: it has no app, no local name and no App share, and its card shows no `network_app` chip. | The models reach people through the gateway, where each person has a key, a permission and a meter. An engine's own API has none of the three. |

## Guest accounts of an App share

A module whose manifest names `web_share: {guest_login: guest_account}`
([module_install.md](module_install.md), "The manifest") signs each Web
share's visitors in as an account of the app's own, one account per share.
Ayakaleaf is the first such module
([modules/ayakaleaf.md](modules/ayakaleaf.md), "The guest account"). A later
one adds the manifest value and the three hooks below, and nothing else on
either side.

The hub does the same for every such module:

| Duty | Where |
| --- | --- |
| When a share of the module's page is made, the hub makes the guest's facts: the account, `guest-` and 4 characters unlike every other guest of the module on that machine, its e-mail `<account>@share.neutrino`, its password and its token secret. It seals them in the share's record. | `modules/clients/web_shares.py` ([../protocol.md](../protocol.md), "App shares") |
| It pushes the machine's state when a share is made and when one ends. | the App share routes |
| The state carries `guests` in the module's configuration, `[{account, email, password, secret}]`: the guest of each live share of the module's page, the app `<module>_<device id>`, opened. | `DesiredStateStore.agent_config` in `modules/devices/desired_state.py`, the one place for every such module |
| It reads the module's report `details.guests`, `[{account, code, params}]`, for the share's state: `preparing` until the guest is reported, `failed` with its code while one is reported, `active` once it is reported with an empty code. | `modules/clients/web_shares.py` |

On the agent, the module's hooks answer the three calls of
`GuestAccountHooks` in `modules/shared/guest_accounts.py`:

| Hook | What it does |
| --- | --- |
| `make_guest(guest, record)` | makes the guest's account in the app and returns what the record keeps of it beside the guest, such as the app's id for it; a failed step raises the module's own code with `{step, detail}` |
| `remove_guest(made, record)` | removes the account, true once it is gone |
| `sign_in_guest(request, made, record)` | answers a visitor whose token verified under that guest's secret, signing the browser in as the account the way the module's rule signs in the owner; Ayakaleaf's also accepts every invitation waiting for the guest |

`ShareGuestAccounts` in the same file does the rest for every such module.
At each start, once the app answers, it makes each guest the module's record
does not hold and removes each one the state no longer names. The record
keeps each guest made under `guests` and each failure under
`guest_failures`, and the next start makes a failed guest again. In the
forwarder, a token that verifies under no secret of the module's own is
checked against each made guest's secret, and the guest it verifies under
goes to `sign_in_guest`. The report's `details.guests` lists each guest made
with an empty code, then each failure with its code and params.

| Rule | Reason |
| --- | --- |
| A guest's account lives as long as its share: when the share is revoked or expires, the hub takes its guest out of the state, and the hooks remove the account. | Ending the share is the person's one press. |
| No visitor signs in as a guest the record does not hold made: the share reads `preparing` until the account is made, and `failed` with the hook's code after a failed step, until a start makes it. | A visitor reaches no app whose guest is half made, and the owner sees why on the App shares panel. |

## What a module owns

| Where | A program run as an account, and a command line program, owns | The other kinds own |
| --- | --- | --- |
| agent, `modules/<module>/` | `config.py`, `constants.py`, `hooks.py` | its config, constants, runner, renderer where it renders, and one applier per system |
| hub | one line in the description table and `data/manifests/<module>.json` | the same, and its own router under `routers/agent/` |
| panel | nothing of its own: `instances_panel.tsx` draws it from the description table | its own panel component |
| tests | the mirror of each file it owns, under `agent/tests/modules/<module>/` and the hub's mirrored directories ([tests.md](../general/tests.md)) | the same |
| docs | one page per language under `docs/` | the same |

A container module keeps its manifest, its line in the description table and
the hub's composition of its containers. Where it has a page or a step after
its first start, it also keeps `config.py`, `constants.py` and `hooks.py`
under `modules/<module>/`, which the `container` runner calls.

## What `modules/shared/` holds

| File | One concept |
| --- | --- |
| `base.py` | what a module runner is: the contract every module's runner meets, and the removal of one component's files every runner shares |
| `package.py` | installing, removing and verifying one `hub` module, and switching it to another version |
| `unpacked_tree.py` | an archive from the hub, unpacked under the module's own directory and sealed: a `tar_gz` or a `zip` by the standard library, an `nsis` installer by `seven_zip.py`, and a `dmg` by copying its `member` out of the attached image |
| `seven_zip.py` | the 7z archive an NSIS installer carries whole, found by its signature and read with Python's `lzma`: its header, then each folder of LZMA, LZMA2, a copy, or 7-Zip's BCJ for x86 before one of them, each file checked against its CRC |
| `system_package.py` | installing and uninstalling the packages of a `system` entry with the machine's package manager, through the one helper that waits for the system's lock and runs `dpkg --configure -a` once after a cut dpkg run ([agent.md](../agent.md), "The system's own lock") |
| `step_locks.py` | the step locks a module's steps take, `containers`, `package_manager` and `system_accounts`, their order, and the wait a row names while a step waits for one ([agent.md](../agent.md), "Step locks") |
| `installers.py` | installing a downloaded package the way this machine installs things, one function per artifact kind: `install_msi` and `uninstall_msi` run `msiexec` under the step lock `package_manager`, waiting for the Windows Installer mutex, trying once more on 1618 and taking 0 and 3010 as success; `install_pkg` runs `installer -pkg <file> -target /`; the agent's self-update uses the same functions, and the scripts it renders stay as they are |
| `source_fetch.py` | probing and ranking the sources of an image, an npm registry or a host an npm setting names ([module_install.md](module_install.md), "Choosing a source") |
| `http_forward.py` | what every forwarder in front of a module's page shares: the listener, the token check, the pass-through |
| `guest_accounts.py` | the guest accounts of a module's App shares: the three hooks a `guest_account` module answers, and the making, the removing, the forwarder's lookup and the report every such module shares ("Guest accounts of an App share") |
| `hub_clock.py` | the hub's time on this machine, which every token check reads: the machine's clock plus the offset the last `welcome` gave; a setting of the machine's clock ends the session, and a token check waits for the next `welcome` |
| `log_tail.py` | the last lines of a log file, and the mask every journal passes through |
| `subprocess_run.py` | running one command for a module applier, with its output kept |
| `windows_acl.py` | running `icacls.exe` for a module on Windows, the exit code read and the output dropped |
| `account_service/` | one file per system: write the service definition for an account, start, stop, disable, enable, remove and query it; its `__init__.py` also holds `write_if_changed`, which writes a file only when its text differs, so an apply that changes nothing rewrites no file |
| `instances.py` | the generic runner of the account-program kind, which drives the hooks of each module |
| `programs.py` | the generic runner of the command line program kind, which drives the hooks of each module: the module's copy or each account's npm install, the launcher, the record, the `npm` and `account` steps, and `ProgramWayIn`, the launcher, the record and the `PATH` entries, which a program run as an account with a command uses too ("The launcher and the account's `PATH`") |
| `desktop_entry.py` | a desktop program's shortcut on each system, made and removed, `has_desktop()`, whether the machine has a desktop, and `allow_sandbox_helper()`, an Electron program's sandbox helper made setuid root ("Shortcuts") |
| `desktop_program.py` | the runner of a desktop program with no launcher: its files kept in the module's directory, an AppImage opened to every account, its version read back, and the module's directory removed at an uninstall |
| `appimage_icon.py` | the icon an AppImage carries, read out of its squashfs image for the Linux shortcut |
| `package_mark.py` | the mark in a module's directory that the module installed the computer's copy of its software, Podman's, Grok Build Desktop's, or the Windows desktop program of VSCodium or OpenIDEA, on a computer with no copy; a copy with no mark is the person's ([../agent.md](../agent.md), "Parallel, never take over") |
| `program_path.py` | each account's `env.sh`, its `env.fish`, and the marked line in its startup files on Linux and macOS, which every command line program shares, with their record `program_path.json` ([agent.md](../agent.md), "The account's startup files") |
| `account_files.py` | the one way every module reads, writes, makes and removes a file or a folder in a place an account can write: as the account, through the platform's step-down on Linux and macOS and on a thread acting as the account under its login on Windows ([../agent.md](../agent.md), "Acting for an account") |
| `handle_walk.py` | a path walked one folder at a time by open descriptor, following no link, on Linux and macOS: a folder made or opened in root's place, a tree another uid owns given to an account, and who can change a path, root or the account that owns a level of it |

An applier on Windows runs its cmdlets through the agent's one PowerShell
host in `platforms/` ([agent.md](../agent.md), "The PowerShell host on
Windows").

## Icons

Each module has one monochrome line glyph, drawn after the software's own
mark for identification alone, as `images/icons/modules/<module>.svg`. The
panel imports it by module name, and a module with no file of its own is
drawn with `generic.svg` in the same directory.

## Disk layout

| | Linux | macOS | Windows |
| --- | --- | --- | --- |
| The unpack | `/var/lib/neutrino/agent/<module>/<directory>/` | `/Library/Application Support/Neutrino/agent/state/<module>/<directory>/` | `%ProgramData%\Neutrino\agent\state\<module>\<directory>\` |
| The per-account data | `~/.local/share/neutrino/agent/<module>/` | `~/Library/Application Support/Neutrino/agent/<module>/` | `%LOCALAPPDATA%\Neutrino\agent\<module>\` |
| The service definition | the unit `neutrino_<module>@<account>.service` | `/Library/LaunchDaemons/com.neutrino.<module>.<account>.plist` | the scheduled task `neutrino_<module>_<account>` |
| The log | the unit's journal | `/Library/Logs/Neutrino/agent/<module>_<account>.log`, or the file the module names, the account's, mode 0600 | `<account>.log` beside the program, or the file the module names, its access list the account's, SYSTEM's and the administrators' alone, with nothing inherited |
| A command line program's launcher | `/var/lib/neutrino/agent/<module>/bin/<name>` | `/Library/Application Support/Neutrino/agent/state/<module>/bin/<name>` | `%ProgramData%\Neutrino\agent\state\<module>\bin\<name>.cmd` |
| A command line program's way in from a shell | the launcher's folder in `~/.local/share/neutrino/agent/env.sh`, which a line at the end of each startup file loads | the launcher's folder in `~/Library/Application Support/Neutrino/agent/env.sh`, which a line at the end of each startup file loads | the launcher's folder at the front of the account's user `PATH` |
| A command line program's record | `/var/lib/neutrino/agent/<module>/record.json` | `/Library/Application Support/Neutrino/agent/state/<module>/record.json` | `%ProgramData%\Neutrino\agent\state\<module>\record.json` |
| The record of the accounts' startup files | `/var/lib/neutrino/agent/program_path.json` | `/Library/Application Support/Neutrino/agent/state/program_path.json` | none |
| A folder root owns that one account reads, the SSH server's run folder | `/var/lib/neutrino/agent/ssh_server/run/<account>/`, root's, mode 700, with an access entry for the account | `/Library/Application Support/Neutrino/agent/state/ssh_server/run/<account>/`, root's, mode 700, with an access entry for the account | `%ProgramData%\Neutrino\agent\state\ssh_server\run\<account>\`, SYSTEM's, the account granted Read |

The module's directory is `<module>/` under the state root, the first row's
path without `<directory>`. Each install class
([module_install.md](module_install.md), "Artifacts") lands in one place:

| Class | Where it lands |
| --- | --- |
| archive | unpacked into `<directory>/` in the module's directory, or into the module's directory itself for an artifact that names no `directory`, as VS Code's CLI does, and sealed |
| installer | kept as `<directory>/<name>.msi` or `<directory>/<name>.pkg` in the module's directory; the system's installer then puts the program where it installs it, which the entry's `verify` names: Podman in `C:\Program Files\Podman\` and `/opt/podman/` |
| disk image | the program copied or unpacked into `<directory>/` in the module's directory, or into the module's directory itself for an artifact that names no `directory`, and sealed |
| machine image | kept as `<directory>/<name>.tar.zst` or `<directory>/<name>.raw.zst` in the module's directory, which `podman machine init --image` reads; Podman keeps the machine it builds in its own place for the run account |
| container image | Podman's own store, root's on Linux and the Podman machine's on Windows and macOS; nothing lands in the module's directory |
| single program | on Linux `/usr/local/bin/<program>`; on macOS `<program>` and on Windows `<program>.exe` in the module's directory; a new version replaces it in one rename |
| Python environment | as the account the module's kind names (below), in the folder it names, in one layout for every module: `venv/`, the environment, and `uv_cache/` beside it, uv's cache; for a Program, the environment alone, unpacked into `<directory>/` of the module's directory and sealed. ComfyUI's `venv` lands in `comfyui_data/` and comfy-mcp's in `comfyui/mcp/` ([modules/comfyui.md](modules/comfyui.md)) |
| npm package | as the account the module runs as, in the folder the module's kind names (below), in one layout for every module: `npm/`, npm's prefix, which holds what npm installs; `npm_cache/` beside it, npm's cache; and, where the agent runs npm itself, `npmrc` beside them, an empty file npm reads as the user configuration. CloudCLI's `npm` artifact is installed into `npm/` with `--prefix`, and Codeg's own npm installs its adapters there through `NPM_CONFIG_PREFIX` |

| Rule | Reason |
| --- | --- |
| Every npm install under a module keeps its prefix and its cache side by side, `npm/` and `npm_cache/`, and never one inside the other. | A run that starts from a clean prefix deletes `npm/` and keeps the cache, so the next run downloads nothing it already has, and one rule names every module's npm files. |
| `npmrc` is written only where the agent runs npm, as for CloudCLI. Where the program runs npm itself, as Codeg does, npm reads the account's own `~/.npmrc`. | The agent's npm takes its registry from the `npm` set and nothing else, and a program's own npm follows the settings the person gave it, a proxy among them. |
| The layout holds for every module from the version that brings it, and the code installs into no other. An install an earlier version left elsewhere, CloudCLI's `app/`, is removed, and the module installs again in `npm/` at its next apply ([modules/cloudcli.md](modules/cloudcli.md), "`npm/` is the one prefix"). | Code that keeps two layouts keeps them for as long as one machine holds the old one. |

A module of every kind can install a runtime environment with npm or with
uv, a Python environment ([module_install.md](module_install.md),
"Artifacts", "A Python environment"). Where the environment lands follows
the module's kind ([module_install.md](module_install.md), "The source chip
and the kind chip"):

| Kind | Where an npm environment lands | Where a Python environment lands | Owned by |
| --- | --- | --- | --- |
| System service | `npm/` and `npm_cache/` in the module's data directory, `<module>_data/` under the state root | `venv/` and `uv_cache/` in the module's data directory | the module's service account, as the rest of its data |
| Account service | `npm/` and `npm_cache/` in the module's per-account data directory, the second row of the first table | `venv/` and `uv_cache/` in the module's per-account data directory | the account |
| Program | the package's tarball unpacked into `<directory>/` in the module's directory and sealed, as every archive is; a package that must run an install script, `npm/` and `npm_cache/` in the module's per-account data directory, as an account service's | the environment made into `<directory>/` in the module's directory and sealed | root or SYSTEM, read-only to every account; a per-account npm install, the account |

| Rule | Reason |
| --- | --- |
| The account that runs an environment's program picks its folder: the module's kind for the module's own program, and a Program's row for a program a person runs that a System service carries, comfy-mcp in ComfyUI. No module installs an environment anywhere else. | The account that runs the software writes its environment, in a folder that account owns: a service account's data directory, an account's own files. A Program is one copy that every account runs and none can change, and comfy-mcp runs as the default account, beside a service whose environment is the service account's. |
