# The device agent

The agent is the hub's presence on a managed Linux, Windows or macOS
machine: one root service with one session open to the hub. It hosts the
modules the hub's state names, reports what is true, and shares the
machine's desktop when told. It draws no window. Every port it listens on
is on `127.0.0.1`: the forwarders in front of the programs run as an
account, CloudCLI, VSCodium, code-server, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code,
OpenIDEA and SiYuan ([module_template.md](agent/module_template.md), "The run"), and the AI
gateway forward, 8317, on every machine but the hub's own ("The AI gateway
forward"). For the machine's containers it opens the same ports on the
gateway of each Podman bridge on Linux, and on the computer's address on
WSL's vEthernet adapter on Windows ("The listeners a container reaches").
Its own
code is pure standard library. The
package includes the interpreter that runs it, so it installs on a machine
with no Python and touches none the machine already has.

Everything a person does with what the hub publishes belongs to the client,
a separate package in that person's own session
([architecture.md](general/architecture.md), "The shape of the system"). The client
also joins the hub's virtual network as an ordinary peer, through the NetBird
daemon and the client daemon its own package registers as services. A terminal it
opens on a managed machine is a `shell` stream the hub bridges to that
machine's agent, the same shell the panel's terminal reaches; a command it
runs there is an `exec` stream bridged the same way; and every other
connection it makes to a service on a machine is a `connect` stream
the hub relays to that machine's agent. This page is
the agent's own design: who commands it, how state moves, how the machine's
root reaches it, and where the platform seam runs. The session itself and
admission are [transport.md](transport.md); the frames, sections and kinds
the session carries are [protocol.md](protocol.md).

## Who may tell the agent what

Two authorities, and nothing else: the hub over the pinned session, and the
machine's own root over the local control socket. There is no third door and
no per-account scope: an ordinary account on the machine talks to the client,
never to the agent.

**Modules and services** are the two words that hold everywhere, on the
hub's pages, in the agent, and in the client:

- **Modules** are software the hub administers on a machine: Samba, Gitea,
  Ollama, ComfyUI, Podman, VS Code, VSCodium, code-server (no longer supported from 0.7.8), CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, Codex, Claude Code, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Desktop, ZCode, OpenIDEA, SiYuan, Hermes WebUI, Ayakaleaf, AstrBot, and the three the
  agent's own package carries, Terminal, Remote desktop and the SSH server, of the kinds
  in "The kinds of module". The hub says what is wanted and sends
  the bytes; the agent observes, installs and configures. A device's Modules
  page writes one `want` per module into `config/devices/<id>/modules.json`.
  The state the agent receives names, per module, that `want`, the
  configuration, and the recipe for its platform
  ([protocol.md](protocol.md), "The channel").
- **Services** are what the hub publishes and what a client consumes: a web
  link, a port, the AI gateway, a share, a shared desktop. The agent composes
  none of them and renders none of them. Its only part is the one entry a
  machine declares once its Remote desktop module serves
  ([modules/remote_desktop.md](agent/modules/remote_desktop.md)).

The machine's AI tools are neither: a setting the hub sends and the agent
makes true for the accounts it names ([ai_tools.md](agent/ai_tools.md)).

| The hub may | Root on the machine may |
| --- | --- |
| Push the state and open `shell`, `exec`, `file`, `command` and `connect` streams | Bind the machine to a hub, or unbind it |
| Say which modules are absent, installed, stopped or running, and configure them | Send a report now (`nagent sync`) |
| Reboot, shut down, reinstall the agent | |
| Read and set up a person's own AnyDesk or TeamViewer | Read the binding and status |
| | Start and stop the agent's service |

Root is uid 0. `nagent` refuses any other account, with one exception:
`nagent --version`.

## One session, everything on it

The agent holds one session to the hub, under the hub's static key the link
named, and reconnects when it drops. The session is its transport's: the
agent starts `neutrino_transport` as its child, gives it the binding with
`dial`, and talks to it over the local channel, a root-only socket of the
transport's ([transport.md](transport.md), "The local channel"). The hub never
dials a machine; SSH exists only to install or reinstall an agent from the
Agents page. Frames on the control stream are JSON lines, and every other
stream carries records. The frames, the sections and the kinds are in
[protocol.md](protocol.md), "The channel".

| What the agent's transport does itself | What it hands the agent |
| --- | --- |
| the knock, the handshake, the dial order and the backoff | every frame of the control stream, and the frames the agent sends back |
| a `connect` from the hub, after asking the agent `port` whether the port is published | a `shell`, an `exec`, a `file` and a `command` the hub opens, whole, since the agent holds the pseudo-terminals, the sessions and the modules |
| the AI gateway forward's listener, opened by `forward_start` | a `log` and a `package` stream the agent opens, through an `open` connection |

Up: a `hello` when the session opens, then a `report` every few seconds and
at once when something changed. A report has the machine (hostname,
platform, accounts, metrics) and the network (the link the session runs on,
which its transport names as the connection's local address, and every
interface). It also has each module's observed state, the desktop
declaration, and the most recent error worth showing. Down: the `state`, once when the first
report's hash differs and again whenever the hub's copy changes, and the
streams the hub opens.

The hub opens `shell`, `exec`, `file`, `command` and `connect` streams to an agent;
the agent opens `log`, `package` and, for the AI gateway forward, `connect`
streams to the hub. A `command` names a
module and a verb (`{agent, reboot}`, `{samba, reload}`, `{podman,
validate}`). Every stream sits behind yamux's window, so a long transfer
never starves the reader, and a stream's result is its close.

**Presence is memory only.** Online, version and last seen are in the hub's
session registry. A hub restart forgets every machine until it reports again,
and nothing about a session reaches `config/`.

**The state is one document per device.** The hub composes it from
`config/devices/<id>/`: `modules.json` with each module's `want`, one file per
module with its configuration, and `rdp.json` with the sealed seat password.
The recipe of each module, resolved for the machine's platform and its
chosen version as `{runner, method, params}`, is added to it, and it is sent
under one hash. The agent keeps a root-only copy,
compares on connect and on every `state` frame, and makes each mentioned
module's actual state equal its `want`:

| `want` | The agent ensures |
| --- | --- |
| `absent` | the package is removed by its recipe; the configuration the hub wrote and the configured mark are deleted |
| `installed` | the package is present; nothing is configured and nothing is started |
| `stopped` | the package is present, the configuration is applied, the unit is stopped |
| `running` | the package is present, the configuration is applied, the unit is active |

A command line program, Codex, Claude Code, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi or Antigravity CLI, has no unit ("The kinds of
module"). Its `want` is `absent` or `running`, and `running` means that the
module's copy is on the machine and each enabled account's `PATH` names its
launcher folder first ("Parallel, never take over"). Its **Install** writes
`running`, since nothing starts it.

A module the state does not mention is left alone, observed and reported all
the same. The applied hash moves only once every mentioned module applied. A
failed module is tried again only when its own entry in the state changes
or an agent of another build starts, and until then the report says why
with a code. **An edit to a module of an
offline device is rejected with `agent_offline`, never queued**: the person
is told the machine is away, and asks again when it is back.

**One task per module.** The agent brings each module the state mentions
to its entry with one task: a list of steps planned from the module's
`want` and what the machine shows, run on a thread of its own beside the
other modules' tasks ("The steps"). A step takes the step locks it needs
before it runs and lets them go when it ends ("Step locks"). A newer entry
for a module whose task runs replaces the plan at the next step boundary.
`APPLY_ORDER` is the order tasks are made in and rows and the state error
are read in: the file share, Terminal, the SSH server, Gitea, Ollama, ComfyUI, Containers,
Hermes WebUI, Ayakaleaf, AstrBot, VS Code, VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, Claude Code,
Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Desktop, ZCode, OpenIDEA, SiYuan, Remote desktop. A module whose task has not run its first step, since that
step waits for a step lock, reads `queued` with the lock's code. A module
whose task installs it or switches its version reads `installing` until the
task ends, one whose task uninstalls it reads `uninstalling`, and a read of
every module taken meanwhile leaves that row as it is.

A `container` module that a state asks to be present while it is not
installed reads `installing` from that state until it reads its `want` or
a step fails: while its task waits for Containers' task, while its images
are pulled, while Containers' configure task renders its containers, and
while its first start runs. While its images are pulled, a read leaves the
Containers row as it is. The pull runs on Containers' Podman, and on
Windows a read of the Podman machine failed while a 2.8 GB image was
pulled, so Containers read `stopped`.

A module installed is a service: **Start** starts it and **Stop** stops it,
whatever instances it has. An account, a share, a setting and **Configure**
never start one. Terminal, Remote desktop and the SSH server have no **Start**
or **Stop**: their panel's apply runs them. Codex, Claude Code, OpenCode,
Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi and Antigravity CLI are command line programs, which a person runs from a shell: their tab has no
**Start** or **Stop**, the routes refuse both `module_not_service {module}`,
and **Install** and their panel's apply make them ready for each enabled
account. **Install** on a module that
requires another starts that one too, since its install needs it running.

**A stopped module stays stopped.** A module's **Stop** keeps what it
stopped from starting again at the next boot, and its **Start** undoes
that before it starts anything:

| Rule | Reason |
| --- | --- |
| On Linux every unit a module's **Stop** stops is also disabled, and **Start** enables it again. Containers' declared and hub containers are among them. | A person who stopped a module expects it stopped until they start it, and a module that comes back at boot spends the memory and the port the **Stop** gave back. |
| On macOS every LaunchDaemon a module's **Stop** stops is disabled with `launchctl disable system/<label>`, and **Start** runs `launchctl enable` before it loads the job. | `RunAtLoad` loads a job at boot until it is disabled. |
| A `configure` under `stopped` enables and starts nothing: Gitea's server and the file share's unit among them. It writes the module's files, except Containers', which keeps its configuration and writes nothing until the next **Start** ([agent/modules/containers.md](agent/modules/containers.md), "Linux", "The keeper"). | A configure that started the server would run it only for the `stop` after it to end it, so a **Stop** of a stopped module would start it for a moment. A join adopts a person's Podman `stopped` and changes nothing on the machine. |
| The file share's **Stop** stops the SMB server on every system and on a person's Samba too: `smbd` and `nmbd` on Linux, `LanmanServer` on Windows and `com.apple.smbd` on macOS. On every system a **Stop** of the person's server, on a machine whose record keeps nothing of it and on a row that does not read running, leaves the server as it is, and Containers' **Stop** leaves a person's `podman.socket` and `podman.service` the same way ([agent/modules/containers.md](agent/modules/containers.md), "A person's Podman on Linux"). An **Uninstall** puts it back as the first **Start** found it ([agent/modules/file_share.md](agent/modules/file_share.md), "A person's Samba and the module's, on Linux", "Windows and macOS"). | The module is a service, and **Stop** stops it. A join adopts a server that does not run `stopped` and changes nothing on the machine: on the lab's Fedora 42 the join's stop disabled the `podman.socket` the person had enabled for the next boot. |
| An apply of a module's configuration on the panel writes no `want`, on a module reading `installed` or `stopped` and on one with no `want` at all: the enabled accounts of the account layer, the file share's folder shares and Containers' Run settings among them. On a module with no `want` that reads `running` right then, the apply writes `running`, since that records what already runs. The change takes effect at the next **Start** ([protocol.md](protocol.md), "The modules section, one entry per module"). On a running module it takes effect at once, starting that one instance or reloading. | A module starts only on a **Start**. |
| On Windows every scheduled task a module's **Stop** stops is disabled with `Disable-ScheduledTask`, and **Start** runs `Enable-ScheduledTask` before it starts the task; a service a module made, Gitea's, gets the start type `disabled` at **Stop** and `auto` at **Start**. | A task triggered at startup runs at boot until it is disabled, and a service of start type `auto` starts at boot. |
| The account service layer holds the disable and the enable for every program run as an account: VS Code, VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA, SiYuan, the SSH server's instances and Containers' keeper ([module_template.md](agent/module_template.md), "The run"). | One place for every account service, on every system. |
| A stopped module's forwarder does not listen, after its **Stop**, after Containers' **Stop** and after a restart of the agent. Each instance's record keeps the stopped mark, and its forwarder comes back at the module's **Start** with the same port. Containers' `stop` step marks each container module's record the same way, and the state that starts Containers again plans the start of each one whose `want` is `running`. | A forwarder in front of a stopped page holds its port for nothing. In the lab 3101 and 3102 came back at a reboot, and 8787 and 8900 stayed after Containers' **Stop**. |

**The agent is handed conclusions, never a table to search.** The recipes it
receives are already resolved for its platform; it has no manifest logic and
no version table. A module it has no runner for is `unsupported`, which is an
older agent meeting a newer hub. The `software` in `welcome` names the newer
package, and the agent installs it over itself ([transport.md](transport.md),
"Admission and the binding"). A package the hub could not hand over, a
release whose files are not up yet among them, is asked again on a later
turn, after 60 seconds doubling up to an hour ([protocol.md](protocol.md),
"The rules the details settle"); the self-update follows the hub's version,
which no person presses.

**A press writes `want`, and the machine's report is the answer.** Pressing
a button writes the value, the agent makes the machine match it, and what
the machine reports afterwards is shown. The agent keeps no retry policy. A
step that failed is reported with its code and is not repeated while its
entry in the state and the agent's build are unchanged; trying again is a
person's word, never a timer's. The agent keeps each module's last failure on disk, so a restart
reports it unchanged ("A failure outlives a restart").

**A retry is the same press again.** The agent tries each module's entry
once and keeps, for each module and for the `ai_tools` section, the hash of
the entry it tried on disk, so a restart does not try it again. The mark
holds for one install, one build and one binding: `nagent service
uninstall`, which every package's removal runs, deletes it, and so do a join
and a leave, so the next agent that holds the same state applies it again
after a removal undid it. A join and a leave also empty the applied hash the
report carries, in the running service as well when `nagent join` or
`nagent leave` wrote the binding from a process of its own. The first
report of a new binding then names no hash, and the hub sends the state at
once, as at a first join ([protocol.md](protocol.md), "The rules the
details settle"). On the lab's Ubuntu 22.04 a machine that left and joined
the same hub again landed on its old row, reported the hash of the state it
held before the leave, and got no state until the next press. The file keeps the build that wrote it, the
agent's version and the time its package was built, which the packaging
stamps into `_version.py` as `AGENT_BUILT_AT`; an agent of another build,
after an upgrade or a reinstall of another package, uses none of the
hashes, so every module the state names and the `ai_tools` section are
applied once again, whatever their hashes. A reinstall of the same package
is the same build and applies nothing again. An instance of a program the
agent's package carries, the SSH server's, keeps in its record the build
that started it, and that apply of another build starts it again: the
package replaces the program under the running instance, whose service does
not change, and on one machine the SSH server ran the deleted program of the old
build until it was restarted by hand. When a
person presses a module's own action again on a module whose last report is
`failed` or `install_failed`, the hub writes a fresh `retry_mark` into that
module's entry of the state. A press of **Install**, **Start**, **Stop** or
**Uninstall**, or a module panel's apply, on a module whose last report is
`absent`, `installed`, `stopped` or `running` and is not its `want` after
the press, such as `running` wanted while it reads `installed`, writes the
same mark. The mark means nothing to the agent; it changes
that entry's hash, so the hash the agent tried for that module no longer
matches and that module alone is tried again. A change to one module's entry, or a mark on it,
never runs another module's failed step again. A press writes its `want`
and its mark, the `want` and the mark of each module it requires, and the
module's file in one hold of `CONFIG_WRITE_LOCK`, and the hub reads every
module's `want` and mark for a state in one hold of it. A state composed
between the two writes would carry the new `want` with the old mark, and
the module would plan a second task when the press's own state arrives.
Every part of the state composed from a `want`, the Containers entry's hub
containers and their `is_autostart` and the `ai_tools` section among them,
takes it from that one read. A second read could carry a container module's new `want` into
Containers' entry beside Containers' old `want`, and Containers would plan
a stop or a start nobody pressed.
Each binding's state is composed and sent under a push lock of its own,
the report's push of a changed state among them, so the state composed
last reaches the agent last. A state composed before a press and sent
after it would undo the press's `want` on the machine.
The machine's AI tools take the same mark on the `ai_tools` section when a
press asks again while an account's result is `failed`. A press on a module
that reads its `want`, or is in transit, writes no mark and asks for
nothing new. A **Cancel** of a first install writes `want` `absent` and no
mark. A module verb that acts waits for that module's task alone, at
most 30 seconds, else it is refused `state_not_settled {module}`.

Software somebody installs or removes by hand is displayed, never fought
("Parallel, never take over"). A hand-installed Samba reports `installed` or
`running` and is adopted as the file share module with an empty
configuration: its shares and users stay the person's and are not copied
([modules/file_share.md](agent/modules/file_share.md)). For a module with an
import, Gitea's and the containers', what the machine has becomes the hub's
configuration at the first report on a session that carries the module's
row, and the first
**Configure** imports it when that report found none
([protocol.md](protocol.md), "The modules section, one entry per module").
A module taken over, the file share's among them, carries `is_taken_over`
in the state until the person's first press on it, and its task installs
and writes nothing until then: its `configure` checks the configuration,
and the first press's `configure` writes it ("The steps"). A
failure is
in the machine's report and in the agent's record of it, and a hub restart
loses nothing, because `want` is in `config/`. Machinery whose only purpose
is surviving a restart, beyond that record and the tried hash, is removed on
sight ([../kill_on_sight.md](../kill_on_sight.md), "Unasked survival
machinery").

**A layout change cuts over at once.** A layout change cuts over at the
agent's first apply, and no code reads the old layout. An agent of another
build applies every module the state names ("A retry is the same press
again"), and that apply moves the module to the new layout and removes what
the old one left, as CloudCLI's `npm {account}` step removes an account's
`app/` ([agent/modules/cloudcli.md](agent/modules/cloudcli.md), "`npm/` is
the one prefix").

| Rule | Reason |
| --- | --- |
| Code reads one layout, the version's own. What an earlier version left is only removed, never read, run or moved. | Code that keeps two layouts keeps them for as long as one machine holds the old one. |

The file share's own rules, what it changes on each system and what a
removal of the agent leaves, are
[modules/file_share.md](agent/modules/file_share.md).

`nagent service uninstall` stops the agent's service first and disables it
(the Linux unit disabled, the macOS job unloaded, the Windows service's start
type `disabled`), as the package's own removal leaves it, so no apply of its
own runs beside what follows and nothing starts it at the next boot; then it
switches every account's AI tools
back ([ai_tools.md](agent/ai_tools.md)) and removes the copy of cc-switch it
ran, before it removes anything else. It also takes every account's `PATH`
back from the command line programs, the marked line in each startup file,
`env.sh` and each Windows entry ("Parallel, never take over"), since the
package's removal takes away the copy they reach.

**Status is typed.** A module reports `state`, `is_active` and
`{code, params}`, never an English sentence, and every surface does its own
wording. The agent's `error` section crosses the session the same way, so a
device that is unhappy says why on the panel. Module states are one closed
table on every surface:

| Steady | Transient | Shared |
| --- | --- | --- |
| `absent`, `installed`, `stopped`, `running`, `install_failed` | `installing`, `uninstalling`, `queued` | `failed`, `unsupported` |

`installed` is present and never configured by the hub; `install_failed` is
a module whose last install failed, whatever that install left on the
machine ("An install that fails ends install_failed"); `stopped` and
`running` are configured by the hub and told apart by the unit, and a module
of the account layer with no instance reads `running` under `want` `running`;
a command line program reads `running` once configured and never `stopped`;
`installing`
also covers a module's own install that runs inside its apply or as a task
the apply left running, and the module's task checks such a task every 30
seconds in its step, holding no step lock, until it ends. An `installing`
row can hold `{code, params}` naming what holds up the install:
`reboot_required` while a Windows machine owes the restart that the Windows
features of Containers asked for, and the code of the wait while its step
waits ("The steps"). The agent never restarts the machine; a
person does, from the module's tab or the device, and Containers' task goes
on with the install after it
([modules/containers.md](agent/modules/containers.md)). An `absent` row
can hold a kept failure's `{code, params}` ("A failure outlives a
restart"). `queued` is a module whose task has not run its first step, with
`{code, params}` naming the lock or the module that step waits for ("Step
locks").

**An install that fails ends install_failed.** An install that fails
reports `install_failed` with the failure's `{code, params}`, whether the
module's check then finds the software or not, and never `installed`,
`absent` or `failed`. The agent keeps the tried hash for that module, and the
hub keeps the module's `want` ([protocol.md](protocol.md), "The modules
section"). **Install** is the next press: its retry mark changes the entry,
and the agent runs the install again even where the module's check passes.
**Uninstall** runs the module's uninstall on whatever the install left; on
software the check does not find, a step of it that fails is a line in the
log, and the outcome is what the check finds afterwards. A step that fails
on a module the machine has (start, stop, configure, uninstall) reports
`failed`. No button cancels a step.

**A failure outlives a restart.** The agent keeps each module's last failed
step, its state (`install_failed` or `failed`), its `{code, params}` and the
step it failed at, root-only in `failures/<module>.json` under the state root, and reports the
module from it after a restart: a module whose install failed reads
`install_failed`, and one whose configure, start, stop or uninstall failed
reads `failed` while its software is there. The module's next attempt
replaces the record, and deletes it when the attempt took; a state that no
longer names the module, a join and a leave delete it as well. While the
module's task runs, its row leaves the kept failure out and reads what the
task and the machine show. A failure the
session caused, `hub_unreachable`, is kept like any other, and its tried hash
is not, so the next state runs the step again.

A surface that meets a token outside the state table shows "waiting for the
agent", the word for a machine that has not reported. Wherever a state is
drawn:

- Every transient token is in the surface's busy set, or a row mid-step
  offers the opposite button.
- A surface's optimistic step after a press holds until the machine reports
  the module in a state other than the one it showed at the press, at most
  two minutes; then the machine's own report, or its silence, takes over.
- A new `code` arrives with its wording in the same change, which the
  catalog completeness test enforces.

## The steps

A task is the work that brings one module from what the machine shows to
its entry in the state: its `want`, its configuration and its recipe. It is
a list of steps. A step is a named part of a task with one start and one
end, and nothing cuts it or skips a part of it. Its name comes from a closed
list, so each surface words it, and a step about one artifact, image or
account carries it as a parameter.

| Rule | Reason |
| --- | --- |
| A module has at most one task at a time. The `ai_tools` section is one task of its own, under the same rules, and reports through its own section. | Two tasks on one module would fight over the same files and units. |
| A task's plan comes from the `want` and what the machine shows, by the table of "One session, everything on it": `absent` plans the uninstall when the software is there or the last install failed; a present `want` plans the install when the software is missing, the last install failed, or, under `installed` or `running`, the runner lacks a part its install adds, as Containers' machine image on Windows and macOS ([modules/containers.md](agent/modules/containers.md), "What the install puts on the computer") and its `runc` on Linux ([modules/containers.md](agent/modules/containers.md), "Linux"), the version switch when a `hub` module's kept version differs from its recipe's, then the configure steps under `stopped` and `running`, then `start` or `stop`. | The decision is the same for every module, and only the work is cut into steps. A part the install adds comes at the press that needs it: a join adopts a person's Podman `stopped` and fetches and installs nothing. |
| A task whose entry carries `is_taken_over` plans no install and no version switch, whatever the machine shows, the install a runner owes among them. Under `stopped` and `running` its plan is one step, `configure`, which runs the module's `validate`, the check the hub asks before it stores a configuration ([protocol.md](protocol.md), "The verbs on a `command` stream"), and writes nothing, whatever the `want`: no file, no unit, no account, no record of the module's and no `systemctl`. No `wait_module`, `account`, `start` or `stop` step follows it, and the task runs no package manager and fetches no artifact. The task writes no configured mark, and while the mark stands the module reads `running` or `stopped` by its unit, as a configured module does. The person's first press on the module ends the mark ([protocol.md](protocol.md), "The sections"), and the next plan takes the install the row above owes and the `configure` that writes, the module's first apply. The rule holds for every module the hub takes over, Containers, the file share and Gitea alike, and the module's state and the software it runs are read and reported as the machine shows them meanwhile. | A join changes nothing on the machine. On the lab's Ubuntu 22.04 a person's running Podman was taken over `running`: its task installed `runc` at the join with no press, and its `configure` wrote a unit and an environment file for a container the person had started by hand. The first apply is where a module starts from what it made before, as the file share's sweep of its accounts. |
| A command line program's plan under `running` is a `hub` module's: the install or the version switch of the module's copy, then `configure` and one `account` step per enabled account, which puts the module's copy first on the account's `PATH` ("Parallel, never take over"). | Every enabled account runs the module's copy, and the account's own files are written as the account. |
| Each task runs on a thread of its own from its first step, and any number of tasks run at once. | The steps of two modules then wait only for what they share ("Step locks"), and the long steps wait on the network or inside a container. |
| A task is not kept on disk. After a restart the next state plans each module again from what the machine shows. | Every step is safe to run again (below), so a record of the task would only be survival machinery ([../kill_on_sight.md](../kill_on_sight.md)). |
| A module's task opens one `log {module}` stream for its whole run, writes `step <i>/<n>: <name> <params>` once the step has taken its step locks, and then the step's output line by line. A step that runs again after its check writes its line once. | The hub's task record keeps the steps in order, configure and start among them. |
| The report goes up at the start and the end of every step. | Several tasks run at once, and a step of three seconds would otherwise start and end between two reports. |

### From a state to tasks

For each module the state names and the agent has a runner for, and for
the `ai_tools` section, the agent compares the entry's hash:

| The hash equals | The agent |
| --- | --- |
| the hash it last tried for that module | does nothing |
| the hash of the entry the module's running task works from | does nothing |
| neither, and the module has a running task | gives the task the newer entry |
| neither, and the module has no task | makes a task for it |

A module asks for a configure task of its own when a forwarder changes an
instance's record at the instance's first start, as CloudCLI's and SiYuan's
do. The ask makes a task from the module's entry in the latest state
whatever hash was tried, or hands the running task that entry again, which
plans once more at the next step boundary. An ask made before a state names
the module is kept for the next state. One place applies a module, its
task, and a forwarder changes nothing but the record.

An ask that any `configure` answers, as the File share's first read of its
folders in a run ([agent/modules/file_share.md](agent/modules/file_share.md),
"A share's folder"), changes nothing while a task of the module runs: that
task's `configure` reads what the ask is for. On a lab Windows machine
the File share's first ask reached the task the state had just made after
its `configure` began, and the task ran `configure` twice.

### A newer entry while a task runs

| Rule | Reason |
| --- | --- |
| The running step ends as it would. The task then plans again from what the machine shows toward the newer entry, and goes on with that plan. | A step cut in the middle leaves its work half done, such as a dpkg run, an msi or a half-made Podman machine. A step done once is not run again, since the new plan starts from what the machine shows. |
| A step that waits for something outside the agent, a restart owed, a first start or an install task left running on Windows, checks it every 30 seconds and holds no step lock between checks. Each check is a step boundary. | A module stuck waiting still takes a new `want`, an **Uninstall** among them, and every other module's task goes on. |
| A new plan toward `absent` from a task that already ran an install step runs the module's uninstall whatever the presence check finds. The mark that a task ran an install step is kept root-only in `install_marks/<module>` from that step until a task of the module ends, so it holds across a restart. | A partial pull or a half unpack is the task's own leftover, as an `install_failed` module's is. |
| A configure step reads the configuration of the entry the task holds when the step starts. | A newer entry that changes only the configuration, an App share's guest or an account added, reaches the configure steps that have not run yet. |
| No button cancels a step, so a newer entry waits at most the running step's own time, about 5 minutes for Ayakaleaf's `tex`. | A cut differs on every system and leaves its work half done. |

### The end of a task

| How the task ends | The tried hash for the module | Its kept failure |
| --- | --- | --- |
| every step took | the hash of the entry the task last planned from | deleted |
| a step failed | the same | the failure with its step, `{name, params, index, count}` |
| a step failed `hub_unreachable` | none, so the next state runs the task again | the failure with its step |
| the agent stopped mid-task | none, so the next state plans the module again | as before the task |

The steps after a failed step do not run, and the other modules' tasks go
on. The applied hash moves to the state's hash once every mentioned
module's task has ended with no failure and none waits. The state error is
the first failure in `APPLY_ORDER`.

### The step names

| Step | What runs | A failure reads |
| --- | --- | --- |
| `packages` | the recipe's `pre_install`, then the system packages, through the one package helper ("Step locks") | `install_failed` |
| `artifact {name}` | one artifact: received down `package`, its digest checked, put in place by its kind ([module_install.md](agent/module_install.md), "Artifacts") | `install_failed` |
| `verify` | the method's presence check; a `hub` module's version is kept | `install_failed` |
| `switch {version}` | the whole version switch: stage, stop, swap, `verify`, start ([module_install.md](agent/module_install.md), "Module versions") | `failed` |
| `configure` | the runner's apply of the configuration | `failed` |
| `account {account}` | one enabled account of a program run as an account, its preparation, its service written and started; Gitea's, Ollama's and ComfyUI's system account; one enabled account of a command line program, the module's copy put first on its `PATH` at its first enabling, the copy its shell runs read, and Qoder CLI's updater switched off in its settings, as that account | `failed` |
| `npm {account}` | the npm of CloudCLI, DeepSeek Harness, CodeBuddy Code, Grok Build, MiniMax Code or Qoder CLI for one account | `failed` |
| `start`, `stop` | the runner's start or stop | `failed` |
| `uninstall` | the module stopped, the hub's configuration removed, an install still running stopped ([modules/cloudcli.md](agent/modules/cloudcli.md), "An uninstall stops what still installs"), the software, and `post_uninstall`; no data | `failed` |
| `remove_data` | after `uninstall`, the data paths the entry's `delete` names, each checked against the module's `data_paths` ([module_install.md](agent/module_install.md), "What an uninstall removes") | `failed` with `data_remove_failed {detail}`, also once the software is gone, and the next uninstall runs it again |
| `remove_conflict` | the person's conflicting copy removed the way it came, Ollama's models moved first ("A conflicting copy") | `failed` with `conflict_remove_failed {detail}` |
| `wait_module {module}` | waits until a module the task's module requires reads `running` and has no task | `install_failed` in an install, `failed` in a start or a configure |
| `pull {image}` | one image of a container module, from the fastest source | `install_failed` |
| `render` | a configure task of Containers, asked for and waited for | `install_failed` |
| `windows_features`, `restart` | Containers on Windows: the two Windows features turned on with dism, and the restart they owe | `install_failed` |
| `machine` | Containers on Windows and macOS: the Podman machine made or taken over, sized and started, and the wait until it answers | `failed` |
| `command_line_tools` | Gitea on macOS with no usable `git`: Apple's Command Line Tools installed with `softwareupdate` ([modules/gitea.md](agent/modules/gitea.md), "Gitea brings its git on macOS and Windows") | `install_failed` |
| `first_start`, `update_check` | Hermes WebUI's first start and its one read of the update setting ([modules/hermes_webui.md](agent/modules/hermes_webui.md), "The first start"); `first_start` also AstrBot's first start ([modules/astrbot.md](agent/modules/astrbot.md), "The first start") | `install_failed` |
| `settings` | AstrBot's settings file and its plugins' requirements folder written into its empty volume before the container's first start, the requirements folder of a new image's Python at a version change, and the `dashboard` keys written again with the container stopped after a new password ([modules/astrbot.md](agent/modules/astrbot.md), "The settings file", "A machine that joins another hub") | `install_failed` |
| `replica_set`, `wait_app`, `admin`, `tex`, `guests` | Ayakaleaf's first start ([modules/ayakaleaf.md](agent/modules/ayakaleaf.md), "The first start") | `install_failed` |
| `desktop {component}` | the shortcut of one chosen component with a desktop program, where the machine has a desktop ([module_install.md](agent/module_install.md), "Components") | `install_failed` |
| `remove_component {component}` | one component no longer chosen taken off, its shortcut first ([module_install.md](agent/module_install.md), "Components") | `failed` |
| `tools {account}` | the `ai_tools` section's switch of one account ([ai_tools.md](agent/ai_tools.md)) | the account's own result |

Every module's install task, from `absent` to `running`, with the steps
that can pass 30 seconds by the lab's times:

| Module | Its steps | Long steps |
| --- | --- | --- |
| File share on Linux | `packages`, `verify`, `configure`, `start` | `packages` |
| File share on Windows and macOS | `verify`, `configure`, `start` | none |
| Terminal, Remote desktop | `configure` | none |
| SSH server | `configure`, then `account {account}` per enabled account | none |
| Gitea | `packages` on Linux for `git`, `command_line_tools` on macOS while no `git` is found, `artifact git` on Windows for MinGit, `artifact gitea`, `verify`, `account {account}`, `configure`, `start` | `command_line_tools` about 7 minutes; `configure` waits for the server, about 30 seconds for the whole task otherwise |
| Ollama | `packages` on Linux for `zstd`, `artifact ollama`, `verify`, `account neutrino_ollama` on Linux and macOS, `configure`, `start` ([modules/ollama.md](agent/modules/ollama.md)) | `artifact ollama`, a 1.6 GB archive on Linux and Windows; `configure` waits for the server, at most 60 seconds |
| ComfyUI | `artifact python`, `artifact uv`, `artifact source`, `artifact vc_runtime` on Windows, `artifact mcp`, `verify`, `account neutrino_comfyui` on Linux and macOS, `artifact venv`, `configure`, `start` ([modules/comfyui.md](agent/modules/comfyui.md)) | `artifact venv`, 63 to 103 seconds for the CPU build on Linux and about 17 minutes on Windows with Microsoft Defender on; `configure` waits for the server, at most 300 seconds |
| Containers on Linux | `packages`, `verify`, `configure`, `start` | `packages`, and `configure` while it restarts containers |
| Containers on Windows | `windows_features`, `restart`, `artifact wsl`, `artifact podman`, `artifact image`, `verify`, `machine`, `configure`, `start` | `restart` until a person restarts, `machine` about 40 seconds, `configure` 15 to 23 seconds |
| Containers on macOS | `artifact podman`, `artifact image`, `verify`, `machine`, `configure`, `start` | `machine` |
| Hermes WebUI | `wait_module podman`, `pull webui`, `pull agent`, `verify`, `render`, `start`, `first_start`, `update_check` | `pull agent` 73 seconds, `first_start` 30 to 38 seconds |
| Ayakaleaf | `wait_module podman`, `pull app`, `pull mongo`, `pull redis`, `verify`, `render`, `start`, `replica_set`, `wait_app`, `admin`, `tex`, `guests` | `pull app` 84 to 135 seconds, `tex` 4 to 5 minutes |
| AstrBot | `wait_module podman`, `pull astrbot`, `verify`, `settings`, `render`, `start`, `first_start` | `pull astrbot` 77 seconds on Linux and 198 on Windows, `first_start` 50 seconds on Windows |
| VS Code, VSCodium, code-server, Codeg, SiYuan | `artifact <name>` per archive, `verify`, `configure`, then `account {account}` per enabled account | an archive, up to 42 seconds for Codeg's |
| CloudCLI, DeepSeek Harness, CodeBuddy Code | the same, with `npm {account}` before each `account {account}` | `npm`, 2 to 3.5 minutes on Linux for CloudCLI and 40 seconds for DeepSeek Harness |
| Codex, Claude Code, OpenCode, Copilot CLI, Gemini CLI, pi, Antigravity CLI | `artifact <name>` and `verify` while the module's copy is missing, `configure`, then `account {account}` per enabled account | the tarball, 127 MiB for Claude Code, 164 MiB for Codex and 75.5 MiB for OpenCode on Linux amd64; Copilot CLI's `verify` unpacks its 357 MB once ([modules/copilot_cli.md](agent/modules/copilot_cli.md)) |
| Grok Build, MiniMax Code, Qoder CLI | `artifact node` and `verify` while the module's Node.js is missing, `configure`, then `npm {account}` and `account {account}` per enabled account | `npm` |
| Kimi Code | `artifact kimi`, `verify`, `configure`, then `account {account}` per enabled account, which also puts `kimi` first on the account's `PATH` | the tarball, 62 MiB on Linux amd64 |
| OpenIDEA | `artifact server`, `artifact frontend`, `artifact desktop`, `verify`, the desktop program's shortcut, `configure`, then `account {account}` per enabled account | the server and the front end the hub made, and the desktop program's AppImage, msi or dmg |

Gitea's `account` is a step apart from its `configure`, so `system_accounts`
is held for the one command that makes the account and not for Gitea's
start. It comes before `configure` in every task that configures Gitea on
Linux and macOS; on Windows Gitea runs as LocalSystem and has no `account`
step. Every module's `npm {account}` and every program's `account {account}`
run under `running` alone, so a stop of a program run as an account starts
no instance. The `ai_tools` section's task is `artifact cc_switch` while the
copy of cc-switch the section names is missing, then `tools {account}` per
account the section names.

| Task | Its steps |
| --- | --- |
| A start of a configured module | `configure`, the `account` steps and `start`; a container module's `wait_module podman`, `start` and the first-start steps its record does not hold, with AstrBot's `settings` before `start` while its record holds another password than the state's |
| A stop | `configure`, then `stop`; a container module's `wait_module podman`, then `stop` |
| A configure | `configure` and, under `running`, the `account` steps, then `start` or `stop` by the `want` |
| An uninstall | `uninstall`, then `remove_data` while the entry names `delete`; a container module's `uninstall` drops its hub containers and removes its containers, network and unused images, and its volumes go in `remove_data` |
| A removal of a conflicting copy | `remove_conflict`, then the task the module's `want` asks for |
| A version switch | `switch {version}`, then the steps of a configure |

### A step that brings up another module

A module's recipe names the modules it requires
([agent/module_install.md](agent/module_install.md), "Dependencies"), and
every task of the module but an uninstall begins with one `wait_module
{module}` for each of them. The container modules require Containers alone.

| Rule | Reason |
| --- | --- |
| A module's task never runs a required module's steps and never makes a task for it. Its `wait_module` waits until that module reads `running` and has no task. | One owner per module: two tasks never act on one module at once, and a failure lands on the row of the module whose step failed. |
| The hub writes each required module's `want` `running` at the module's **Install** or **Start**, so the same state gives the required module a task of its own. | The required module's install stays its own task. |
| `wait_module` ends the task with `module_needed {module, state}`, `install_failed` in an install and `failed` after it, when the required module's task ends and it does not read `running`, or when its `want` is not `running` in an install. Its row is read first when nothing read it since the agent started. A required module whose task took is read again every second for 30 seconds before this, since a read begun during its task can land after the task ends. | The person reads which module stopped the task. **Install** on a module not yet installed and **Start** on an installed one each retries both, since the hub marks the required module too, and the row's words name the press it offers. The panel words a `failed` row `code.module_needed_start` and every other row `code.module_needed`; `nagent` holds no row and names both presses. |
| An installed module plans no step of a configure task while the `want` of a module it requires is not `running`, and its task that waits in `wait_module` plans again once that `want` leaves `running`: its task ends with no failure and no tried hash, and the module reads `stopped`. | Containers' **Stop** stops every hub container, and the state that starts Containers again plans the module's start. Containers and a container module pressed **Stop** together both end `stopped`. |
| `render` asks Containers for a configure task and waits for it to end. Two asks while one Containers task runs become one more configure after it. | Containers renders a container module's containers once their images are in its store, and does it once for a run of pulls. |
| An install plan holds one `wait_module` per required module, its first steps; the configure steps after the install steps add none. | A required module is waited for once, before the first step that needs it. |
| An install plan of AstrBot holds one `settings`, before `render`, and its configure steps add none, as for `wait_module`: both steps are in `AGENT_PLANNED_ONCE_STEPS`. A start with no install before it plans its own `settings` before `start` while the record holds another password than the state's. | The settings file is written once, before Containers renders the container, and the install's step already writes the state's password. |
| A required module's task never waits for a module that requires it. | The manifests' `requires` form no cycle, so module waits form no loop ("Step locks"). |

### A restart mid-task

The process ends, its tasks end with it, and none of them wrote a tried
hash. The stop's signal also ends the commands a step runs, such as a pull
or a `tlmgr` run, and a command ended so can exit 0 or fail. So a step whose
result comes after the agent began to stop counts as the stop: the task
starts no further step, keeps no tried hash and leaves the kept failure as
it was. A module the check does not find reads `installing` while that mark
stands ("A newer entry while a task runs"), so the hub does not settle a want
of `absent` before the uninstall runs. The hub finds the applied hash empty and
sends the state, and each module is planned again from what the machine shows:

| Step | Safe to run again |
| --- | --- |
| `packages` with apt | apt installs what is missing; after a cut dpkg run the helper runs `dpkg --configure -a` once when apt says `dpkg was interrupted`, then apt again |
| `packages` with dnf, an `artifact` of kind `msi` or `pkg` | an rpm transaction and the system installers' transactions finish whole or roll back |
| `packages` with pacman | pacman installs what is missing with `--needed`; the stop's SIGTERM ends pacman with its lock file left, and the helper removes a file no process holds ("The system's own lock") |
| an `artifact` that unpacks | the unpack goes to a staging directory and replaces the target |
| `switch` | `swap_in` removes a stale `.old` first, and the kept version is written only after success |
| `verify`, `configure`, `start`, `stop`, `uninstall`, `pull`, `render`, `machine` | each makes the machine match and changes nothing that already matches |
| Ayakaleaf's first-start steps | each step done is kept in the module's record, and a death between the administrator's registration and the record's write makes `admin` fail `ayakaleaf_setup_failed {step: admin}`. `replica_set`, `tex` and `wait_app`, and Hermes WebUI's `first_start`, write nothing in the record once the agent began to stop, since their commands run in a container the stop's signal reaches. `admin`, `guests` and Hermes WebUI's `update_check` call the app over HTTP, which the stop does not end, and keep what they did |
| AstrBot's `settings` and `first_start` | `settings` writes the file whole under a temporary name and then renames it, into a volume that holds none or, after a new password, with the container stopped; the record keeps the new password only after the rename, so a death before it runs the step again; `first_start` only reads `GET /` |
| `npm {account}` on Linux | the transient service of that name outlives the agent, and the step waits for it, at most the install's 30 minutes, before it starts one ([modules/cloudcli.md](agent/modules/cloudcli.md), "npm cannot take the agent down") |

A self-update takes `package_manager` before it launches, so it never cuts
a `packages` step or an msi of the agent's own. A step that needs the hub,
an `artifact`, fails `hub_unreachable` while the session is down, and the
next state runs the task again; a step that does not need it goes on. The
`log` stream's lines are lost while the session is down and stay in the
agent's own log, and the report's `task` keeps the steps.

### The row's task

Every module row of the report carries `task`, `{steps, index, wait,
is_running}`, null for a module that has had no task since the agent
started ([protocol.md](protocol.md), "The sections"):

| Field | Holds |
| --- | --- |
| `steps` | the plan, each step `{name, params}`; a new plan replaces it |
| `index` | 1-based: the step that runs, or the last one run once the task ended, the failed one among them |
| `wait` | `{code, params}` naming what the step waits for now, empty while it works: `waiting_for_lock {lock, module}`, `waiting_for_package_manager {holder}`, `waiting_for_module {module}`, `reboot_required`, or `waiting_for_check {seconds}` for a step's own check |
| `is_running` | true while the task runs; false once it ended, and the row keeps the last task's `task` until the next one starts |

| Rule | Reason |
| --- | --- |
| `state` keeps the closed table. A task that installs or switches the module reads `installing`, one that uninstalls it `uninstalling`, and a configure, start or stop task leaves the state the machine shows, with `task` beside it. | No surface's state table changes. |
| A module whose task has not run its first step, since that step waits for a step lock, reads `queued` with the wait's `waiting_for_lock {lock, module}`. An `installing` row whose step waits carries the wait's `{code, params}`. | The person reads why it waits, and the busy set stays as it is. |
| The kept failure, `failures/<module>.json`, adds `step: {name, params, index, count}`, `count` the steps in the plan. | The row names the failed step, and a restart reports it unchanged. |

## Step locks

A step names its step locks before it runs, takes them in a fixed order, and
lets them go when it ends. A task holds no step lock between steps.

| Lock | What it guards | The steps that take it | Reason |
| --- | --- | --- | --- |
| `containers` | Containers' engine: its Podman on Linux or its Podman machine, its rendered files and units, its record and in-memory configuration, its page ports | alone: every step of Containers' own task, and a container module's `uninstall`; shared: a container module's `remove_data`, `pull`, `verify`, `start`, `replica_set` and `tex`, Hermes WebUI's key write in `first_start`, AstrBot's `settings`, and Containers' `control` verb | A pull or a `tlmgr` run must not meet a Containers apply that restarts units, resizes the machine or runs `wsl --shutdown`, and two pulls, or a pull and an exec, on one Podman are safe together. |
| `package_manager` | the system's installer: apt and dpkg, dnf, yum and rpm, pacman, msiexec and dism, macOS `installer` | `packages`, an `artifact` of kind `msi` or `pkg`, `windows_features`, an `uninstall` that removes system packages or an msi, `remove_conflict`, and the self-update before it launches | One package manager runs on a machine at a time, and apt and dnf 5 fail at once on a lock another run holds. dism and msiexec share Windows servicing. |
| `system_accounts` | the machine's account database: `useradd` and `userdel` on Linux, `sysadminctl` and `dscl` on macOS, local accounts on Windows | the file share's `configure`, Gitea's, Ollama's and ComfyUI's `account`, and their `uninstall`, `remove_conflict` and a `remove_data` of a module that is no container module | `useradd` fails at once with `cannot lock /etc/passwd` while another one runs. On Windows the PowerShell host already runs one request at a time, so the lock costs nothing there and keeps one rule. |

| Rule | Reason |
| --- | --- |
| A step waiting to take `containers` alone keeps new shared takers out. | A run of pulls then never holds a **Stop** of Containers back for ever. |
| Containers' **Stop** while a container module's step holds `containers` shared waits for that step to end, up to about 5 minutes for `tex`. The container module's next plan then finds Containers' `want` not `running`, and its task ends with no failure. | A cut step differs on every system: a `podman exec` goes on inside the container, and a pull on Windows runs in the machine. |
| A step waiting for a step lock names it in its row: `waiting_for_lock {lock, module}`, `module` the module whose task holds the lock, `agent` for the self-update. | The person reads which module holds theirs back. |

### The order

The order is `containers`, then `package_manager`, then `system_accounts`.
The locks the agent had before them come after all three, each held for one
call: the run-as lock of each account, the batch logon record, the
PowerShell host, Containers' page ports and the core's state lock.

| Rule | Reason |
| --- | --- |
| A step takes all its step locks before it starts, in the order. | A step waiting for a lock then holds only locks before it in the order, and a loop of waits needs a step that holds a later lock while it waits for an earlier one. |
| A step that waits for a module, `wait_module` or `render`, holds no step lock. | A module wait then never joins a lock wait into a loop. |
| A task waits only for the modules its recipe requires, and the manifests' `requires` form no cycle. | Module waits form no loop either. |
| The inner locks take no step lock inside them, and a unit test checks every step's locks against the order. | A new step cannot break the first rule. |

### Timeouts

| Wait | Timeout | Reason |
| --- | --- | --- |
| for a step lock | none of its own | Every holder runs under its own command timeout, a pull 3600 seconds, `tlmgr` and npm 1800, an msi or apt 1800, a unit start 900, a machine init 900, and the row names the wait meanwhile. A second timeout would fail a module only because another one is slow. |
| for the system's package lock | 300 seconds, then the step fails `package_manager_busy {holder}` | The self-update already waits 300 seconds, and a failure that names the holder beats an endless wait. |
| for a required module, in `wait_module` and `render` | none of its own: it ends with that module's task | That module's task has its own timeouts. |
| a step's own check every 30 seconds | the module's own, as Ayakaleaf's replica set and CloudCLI's four-hour install task have | A step that waits for something outside the agent ends by its own rule. |

### The system's own lock

`package_manager` orders the agent's own runs. The system's updaters,
unattended-upgrades, PackageKit and Windows Update, take the system's lock
without asking the agent. The one helper every `package_manager` step runs,
`modules/shared/system_package.py` on Linux and `modules/shared/installers.py`
for an msi or a pkg, therefore waits on the system's lock too:

| System | The wait |
| --- | --- |
| apt | `-o DPkg::Lock::Timeout=300` on every `apt-get` |
| dnf 4, yum | before each run, every 5 seconds up to 300 seconds while a live process holds one of dnf's own locks, `/var/lib/dnf/rpmdb_lock.pid`, `/var/cache/dnf/metadata_lock.pid` and `/var/cache/dnf/download_lock.pid`, each file naming its holder; dnf 4 alone would wait on them with no word and no end |
| dnf 5.4 | before each run, every 5 seconds up to 300 seconds while `/proc/locks` lists a live process holding `system-repo.lock`, under `/var/lib/dnf` where that directory exists and under `/usr/lib/sysimage/libdnf5` where it does not; the file names no holder, and dnf 5.4 alone would wait on it with no word the row shows |
| dnf 5 | runs again every 5 seconds, up to 300 seconds, while its output names `rpm transaction lock` |
| msiexec | waits for the `Global\_MSIExecute` mutex up to 300 seconds, and runs once more on 1618 |
| pacman | before each run, every 5 seconds up to 300 seconds while `/var/lib/pacman/db.lck` stands and a process named `pacman`, `packagekitd` or `pamac-daemon` runs, and again while its output names `unable to lock database`. The file names no holder, and a file no such process holds is removed |
| dism, macOS `installer` | none yet; the lab records what each prints while another run holds the system's lock |

| Rule | Reason |
| --- | --- |
| While the helper waits on the system's lock, the step's wait is `waiting_for_package_manager {holder}`, and empty again once the package manager runs. `holder` is the whole name of the process that holds the lock, the last part of the first word of its command line that begins with the kernel's name of it, such as `unattended-upgrade` where apt prints the kernel's `unattended-upgr`, cut at 15 characters; empty where nothing names the process. | A person sees that the machine's own updater holds the install back, by a name they can find. |
| The self-update's script keeps its own copy of the same waits. | It runs outside the agent. |

### What needs no lock

| Shared thing | Why no step lock |
| --- | --- |
| One Windows account's scheduled tasks | Each task's name is its module's own. The run-as task of an account, one-shot or a session's, already takes turns under the account's lock, and the batch logon record changes under its own lock, which keeps "last task removed, right taken away" right when two modules act on one account. |
| The firewall | No module task writes a firewall rule on Linux, and the relays write their own `neutrino_agent_relay` rules. On Windows the PowerShell host runs one request at a time, and on macOS only the file share writes its pf anchor. |
| systemd's `daemon-reload` | systemd serves one call at a time, and a reload does not stop a start that runs. |
| Loopback ports | Each module picks from its own base, 100 or more apart, and Containers' page ports come from the system's free ports. |
| The packages directory | Each received file has a temporary name of its own. |
| WSL | Only Containers runs WSL commands. |
| Per-module files under the state root | Each module's configured mark, kept failure, kept version and record are written by that module's task alone, and the tried hashes are written whole under one lock. |

## Parallel, never take over

The agent runs beside what the person set up on a machine, never in its
place. It manages the accounts, shares, services, units, tasks and files it
made itself, and it changes, blocks or takes over nothing the person made:
no server configuration of theirs is rewritten, no share or account of theirs
is removed or renamed, no firewall rule is put in front of anything, and
nothing of theirs is copied into the hub's configuration. What the agent
made is told from the rest by a mark of its own, the marker line of a file,
a file share account's comment, description or full name, the record under its
state root, and only a thing that carries the mark is ever changed or removed.
A name that starts with `neutrino_` is no mark alone: the hub's
`neutrino_transport` and the Gitea module's `neutrino_gitea` start the same
way.

| Rule | Reason |
| --- | --- |
| A thing of the person's that stands where the agent needs to put its own, a share with the name an account's share takes, an account with the name an SMB user takes, is left as it is, with a code that names it, worded so the person renames or removes their own thing: the apply leaves the module's share of that name off with `share_name_taken {name}` on the row and serves the rest, and refuses the account with `user_name_taken {user}`. | The person decides what gives way; the agent never does it for them. |
| A setting of the person's that stops the agent's own things from working is reported on the module row by a code that names the setting, and is never changed. The file share's SELinux boolean `samba_export_all_rw` is the one exception ([agent/modules/file_share.md](agent/modules/file_share.md), "SELinux on Linux"). | The person sees why and keeps their setting. |
| A program the person installed by hand that a module drives, a Samba on Linux among them, reads `installed` and `running` as the module's and is adopted as the module with an empty configuration; what it already serves stays the person's, is not copied into `config/`, and the panel does not manage it. The module's **Start** and **Stop** start and stop its service, and its **Uninstall** removes what the module added and no package, and puts the service back as the first **Start** found it ([agent/modules/file_share.md](agent/modules/file_share.md), "A person's Samba and the module's, on Linux"). | Adoption gives the person the module's switch and keeps their setup. |
| A person's copy of Ollama, of the remote desktop's RustDesk, and on Windows of VSCodium, OpenIDEA or Grok Build Desktop is a conflict, never taken over. The module's row carries `conflict {name, version, source}`, `source` being `package`, `script` or `app`; every press on the module is refused `module_conflict {module}`; and the person removes the copy with **Remove the conflicting install** on the module's tab, the way the copy came, after which the module installs and runs its own copy ([ui/ui_behavior.md](ui/ui_behavior.md), "The machine page"). Gitea, Containers and the file share keep taking a person's copy over, as the row above says. | The module installs and configures its own copy again from nothing, and one copy is clearer than two that hold one port, one GPU or one program folder. |
| A module adds its own things through a seam the program offers for exactly that, an `include` line, a share of the system's SMB server, a unit of its own, and takes them away through the same seam at uninstall, leaving the person's things as they were. | The person's configuration is theirs before, during and after. |
| No module fences the machine: no `hosts allow` of the whole server, no firewall rule, no pf anchor. A module's own share answers the loopback alone, since every client reaches it through the agent's relay. | A fence around the person's shares would block what the person opened on purpose. |

A person's own copy of the software a module installs is treated by one
question: can two copies live on one machine side by side? A command line
program can, one per place on `PATH`, and its module takes the machine as a
clean one: it installs its own copy and puts it first on each enabled
account's `PATH`, and looks for no copy of the person's. A server with a
fixed port, unit, system account or GPU cannot: a person's server, such as
Samba or a Podman machine, is adopted, as the file share adopts a person's
Samba, or refused with a code that names it; a person's Ollama is a
conflict the person removes ("A conflicting copy"); and the module never runs a
second server. One that appears later is reported by a code that
names it, and the person decides.

| Rule | Reason |
| --- | --- |
| The module's copy is reached from a person's shell by `PATH`. On Linux and macOS one file per account, `env.sh` in the account's own Neutrino tree, written as the account, puts the launcher folder of every command line program the account is enabled in at the front of `PATH`. A line carrying Neutrino's mark at the end of each startup file the account's login shell reads loads it ("The account's startup files"). On Windows the launcher folder is put at the front of the account's user `PATH`. | rustup's `. "$HOME/.cargo/env"` reaches its programs the same way. A folder at the front of `PATH` is found before every other copy, the one in `~/.local/bin` too. |
| The module never updates, moves, relinks or removes the person's copy. Of the person's files it writes only its line in each startup file and its entry in the user `PATH`: its settings and the gateway's are the machine's AI tools setting's ([agent/ai_tools.md](agent/ai_tools.md)). The person updates or uninstalls their copy with its own tools while the module is enabled. | The person's copy and its own updates are the person's, before, during and after the module. |
| Neutrino's own sessions, a Terminal shell, an `exec` command and an SSH server session, start with the launcher folders of the command line programs the account is enabled in at the front of `PATH`, read as each session starts. Checking or unchecking a program starts no SSH server instance again ([agent/module_template.md](agent/module_template.md), "The launcher and the account's `PATH`"). | Those sessions run the module's copy whatever the startup files hold, and a session the person has open stays connected. |
| When an account has no command line program enabled any more, unchecked, at **Uninstall** or at `nagent service uninstall`, the module removes its line from each file and the env file, and on Windows the entry. Each startup file is then byte for byte what it was. The person's copy, `~/.claude`, `~/.codex`, `~/.config/opencode` and every other file of theirs stay. | The module removes what it made and nothing else, and an account that ran the module's copy runs none afterwards, as after any uninstall. |

### A conflicting copy

The modules that rebuild their own copy from nothing, Ollama, the remote
desktop, VSCodium, OpenIDEA and Grok Build Desktop, treat a person's copy as
a conflict. Gitea, Containers and the file share hold a person's data or
setup that no rebuild brings back, and take a person's copy over.

| Rule | Reason |
| --- | --- |
| Each runner's `conflict()` finds the person's copy at every report: Ollama's from the publisher's `install.sh` or a distribution package on Linux, the publisher's app in any profile on Windows and `/Applications/Ollama.app` on macOS; a packaged RustDesk on Linux, RustDesk in `Program Files` on Windows and `/Applications/RustDesk.app` on macOS, never the agent's own copy; on Windows the VSCodium or OpenIDEA program its own package left no mark beside, and the Grok Build Desktop the person's installer put in place. The version comes from the package database, the uninstall entry, the file's version resource or `Info.plist`, and is empty when none names it; nothing of the copy is run to read it. | A report runs every few seconds, and a program of the person's is no program the agent runs. |
| While a conflict stands and no new press asks for its removal, the agent plans no task for the module: no install, no start, no stop, no uninstall. The hub refuses every press on it `module_conflict {module}`. | Nothing the module does can be right while the two copies hold one port, one service name or one folder. |
| **Remove the conflicting install** writes a fresh `conflict_mark` into the module's entry of the state, and names the module `absent` in `modules.json` where it named none. A mark the agent has not acted on runs one task: the `remove_conflict` step, then the steps the module's `want` asks for. The agent keeps the last mark it acted on in `conflict_marks/<module>` under its state root, and a copy installed again after the removal waits for a new press. | The removal is the person's choice, made once per press, and the module comes back as its want says without a second press. |
| The removal undoes the copy the way it came: a package through the system's package manager, the publisher's script by its unit, its program, its libraries and its `ollama` account, an app by its own uninstaller run quietly (msiexec for an msi, `unins*.exe /VERYSILENT` for an Inno installer, RustDesk's `--uninstall`), then the folders and shortcuts it leaves; an app installed into an account's profile by deleting its folders, shortcuts and uninstall entry, its uninstaller not run; on macOS the login items that run the app and the bundle. It fails `conflict_remove_failed {detail}` while the copy still stands. | The person's copy goes as the person would remove it by hand, and nothing of theirs outside it is touched. An uninstaller in a profile is a file its account can replace, and the agent runs as SYSTEM. |
| Ollama's models move into the module's `models` folder before the copy goes: a rename on the same filesystem, else a copy then a delete, file by file, a file the module already holds winning over the copy's, and no link followed or carried along. The moved files are given to the module's account. | Nothing is downloaded again, and the module's own files stay as they were. |
| A machine whose module took a person's copy over before reports that copy as a conflict at its first report, and nothing is restored or removed until the press. | One rule for every machine, with no step the person did not ask for. |

### The account's startup files

The line goes at the end of each startup file the account's login shell
reads, the shell its passwd entry names, and `env.sh` sits in the account's
own Neutrino tree: `~/.local/share/neutrino/agent/env.sh` on Linux and
`~/Library/Application Support/Neutrino/agent/env.sh` on macOS.

| Login shell | The files the line goes in |
| --- | --- |
| bash | `~/.bashrc`, and the login file bash reads: `~/.bash_profile`, else `~/.bash_login`, else `~/.profile` |
| zsh | `~/.zshrc` |
| fish | `~/.config/fish/config.fish`, its line loading `env.fish` beside `env.sh`, the same folders in fish's words |
| any other | `~/.profile` |

```sh
[ -f "$HOME/.local/share/neutrino/agent/env.sh" ] && . "$HOME/.local/share/neutrino/agent/env.sh" # Neutrino
```

On macOS the line names `$HOME/Library/Application Support/Neutrino/agent/env.sh`.

| Rule | Reason |
| --- | --- |
| bash gets the line in `~/.bashrc` and in its login file. | `bash -i` reads `~/.bashrc` alone, and a login shell reads its login file alone. Debian's and Ubuntu's `~/.profile` loads `~/.bashrc` and then puts `~/.local/bin` first, where the publishers' installers put the program, so the line at the end of the login file runs after it. |
| `env.sh` takes each launcher folder out of `PATH` and puts it at the front, so loading it twice leaves each folder once and first. | The login file loads `~/.bashrc`, and a line between the two loads can put another folder first. |
| fish gets a line and `env.fish` of its own, at the end of `config.fish`. | fish reads no `sh` script, and a file in `conf.d/` runs before `config.fish`, where no line can be moved after the person's. |
| A file that is missing is made with the line alone, and a file whose last byte is no newline gets one before the line. `program_path.json` under the state root keeps, per account and per file, whether the module made the file and whether it added the newline, and removing the line removes those too. | Each file is then byte for byte what it was. |
| Every read and write of the account's files runs as the account, and a startup file is written in place. | A link in the account's home cannot point the agent at a file of root's, and a startup file that is a link into the person's own dotfiles stays a link. |
| The line and `env.sh` are the account's and shared by every command line program, CodeBuddy Code and Kimi Code. The first program enabled writes them, each program writes `env.sh` again with the folders it names, and the last one let go removes them. `program_path.json` records, per account, the programs `env.sh` names and the files the line is in. | One file and one line serve every program, and the files the line went in are removed from even after the login shell changed. |
| The account's Neutrino tree and its own folders are removed with `env.sh` when nothing else is in them. A folder above the tree, `~/.local/share`, `~/.local` or `~/.config/fish`, stays, whether the module made it or not ([agent/module_install.md](agent/module_install.md), "What an uninstall removes"). | A shared folder may have been taken into use by anything since. |

## The kinds of module

Every module is of one kind by how it runs, and each platform entry of its
manifest names one runner and one install method. The flow every module
shares, from the manifest to the published entry, is
[module_template.md](agent/module_template.md); the install methods, the
presence check and what an uninstall removes are
[module_install.md](agent/module_install.md); each module's own page is
linked from the table.

| Kind | Modules | Install method | Run |
| --- | --- | --- | --- |
| carried by the agent | [Terminal](agent/modules/terminal.md), [Remote desktop](agent/modules/remote_desktop.md), which also detects a person's own AnyDesk and TeamViewer, and the [SSH server](agent/modules/ssh_server.md), the agent's own Go program run once per enabled account | `agent`, on every system | the module's own applier per system; the SSH server's instances through the account service layer |
| software the module configures | [File share](agent/modules/file_share.md), [Containers](agent/modules/containers.md) | `system`; on Windows and macOS the file share's SMB server is `builtin`, and Containers is `hub` | the module's own applier; for Containers on Windows and macOS, inside a Podman machine of one account |
| a service with a system account of its own | [Gitea](agent/modules/gitea.md), [Ollama](agent/modules/ollama.md), [ComfyUI](agent/modules/comfyui.md) | `hub` | the account and the service the module makes, in the publisher's layout on every system; ComfyUI's forwarder in front of its page |
| a program run as a person's account | [VS Code](agent/modules/vscode.md), [VSCodium](agent/modules/vs_codium.md), [code-server](agent/modules/code_server.md), [CloudCLI](agent/modules/cloudcli.md), [Codeg](agent/modules/codeg.md), [DeepSeek Harness](agent/modules/dsh.md), [CodeBuddy Code](agent/modules/codebuddy_code.md), [Kimi Code](agent/modules/kimi_code.md), [OpenIDEA](agent/modules/openidea.md), [SiYuan](agent/modules/siyuan.md) | `hub`, each archive unpacked and sealed under `agent/<module>/<directory>/` | one account service per enabled account, the forwarder in front of it, one app per running instance; CodeBuddy Code's and Kimi Code's commands also first on each enabled account's `PATH` |
| container images | [Hermes WebUI](agent/modules/hermes_webui.md), [Ayakaleaf](agent/modules/ayakaleaf.md), [AstrBot](agent/modules/astrbot.md) | `container`, pulled by the Containers module's Podman | hub containers on the Containers module, which the module needs |
| a program you run | [Codex](agent/modules/codex.md), [Claude Code](agent/modules/claude_code.md), [OpenCode](agent/modules/opencode.md), [Grok Build](agent/modules/grok_build.md), [MiniMax Code](agent/modules/minimax_code.md), [Qoder CLI](agent/modules/qoder_cli.md), [Copilot CLI](agent/modules/copilot_cli.md), [Gemini CLI](agent/modules/gemini_cli.md), [pi](agent/modules/pi.md), [Antigravity CLI](agent/modules/agy.md), [Grok Build Desktop](agent/modules/grok_build_desktop.md), [ZCode](agent/modules/zcode.md) | `hub`, the module's own copy unpacked and sealed under `agent/<module>/<directory>/`, or for Grok Build, MiniMax Code and Qoder CLI the module's Node.js there and each account's own copy installed by npm | nothing runs until a person runs the program: each enabled account's `PATH` reaches the module's copy first, or a shortcut every account sees opens a desktop program ([agent/module_template.md](agent/module_template.md), "Shortcuts") |

Each module's kind chip, install method and the accounts it serves are one
table, [agent/accounts.md](agent/accounts.md), "Which modules serve which
accounts".

A command line program is a module with no service, no port and no page.
It has no **Start** and no **Stop**, as the modules the agent carries have
none, and its kind chip reads Program
([agent/module_install.md](agent/module_install.md), "The source chip and
the kind chip").

| Rule | Reason |
| --- | --- |
| The module's own copy, at the version the hub sets, is on the machine while the module is installed, whatever copies the accounts have, and its source chip reads Upstream. | Every enabled account runs the module's copy, and the module installs what the press names. |
| The module's copy never updates itself. Its version moves in the hub, as every `hub` module's does ([agent/module_install.md](agent/module_install.md), "Module versions"), and the launcher sets what the program reads to leave its updater off, or, for a program that reads it from no variable, each `account {account}` step writes it into the account's own settings file as the account, as Qoder CLI's does ([agent/modules/qoder_cli.md](agent/modules/qoder_cli.md)). | The unpack is root's and read-only, and a program whose updater writes beside it in the account's home ends with a copy the hub never chose. |
| Installing a command line program changes no account's AI tools row. Its tab shows each account's row as the account's form set it. | The row is the person's choice per account, and one mechanism, the machine's AI tools setting, writes the gateway into the tools' files ([agent/ai_tools.md](agent/ai_tools.md)). |

Terminal, Remote desktop and the SSH server install nothing: their platform
entries name the method `agent`, they are locked checked in the machine page's catalog,
always a tab, and take none of the four presses ([protocol.md](protocol.md),
"The modules section, one entry per module"); the hub composes the three
from their own files under `config/devices/<id>/`, not from
`modules.json`.

A run is the module's own applier for the first three kinds, one per system
where the systems differ, under `modules/<module>/`: the agent's code for
the two it carries is `modules/terminal/` and `modules/remote_desktop/`,
each with its config, constants and runner, the latter with one applier per
system (`linux_applier.py`, `windows_applier.py`, `darwin_applier.py`) and
`rdp/` under it, which keeps the seat and RustDesk's settings files; their
constants carry the prefixes `TERMINAL_` and `REMOTE_DESKTOP_`, and the hub
names the modules `DEVICE_TERMINAL_MODULE` and `DEVICE_REMOTE_DESKTOP_MODULE`.
A program run as a person's account keeps `config.py`, `constants.py` and
`hooks.py` under `modules/<module>/`, CloudCLI also its `npm_package.py`:
`modules/shared/instances.py` runs every instance through the module's
hooks, the account service layer
`modules/shared/account_service/`, one file per system, writes the service
definition and starts, stops, removes and queries it, and
`modules/shared/http_forward.py` is in front of each instance on
`127.0.0.1`. A command line program keeps the same three files, and
`modules/shared/programs.py` runs every one through its hooks: the module's
copy, the launcher, the record and the Windows `PATH` entries,
with `modules/shared/program_path.py` for the startup files on Linux and
macOS. `modules/shared/` is the one package of what every module
runner shares, each file one concept.

## The two layers and the accounts

A managed machine runs what the hub asks in two layers. The machine layer
runs as root, SYSTEM on Windows: installs, system services, Containers, the
SMB server and the remote desktop service. The account layer runs as one of
the machine's own accounts, each process being that account and nothing
more: the terminal, the SSH server, VS Code, VSCodium, code-server, CloudCLI, Codeg,
DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA, SiYuan, Codex, Claude Code, OpenCode, Grok Build, MiniMax Code,
Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, the AI tools and the account's file share.

The available accounts, the machine's default account, which modules serve
several accounts, one or none, and what follows each account's AI tools rows
are [agent/accounts.md](agent/accounts.md).

### The file share's accounts

The SMB user of an enabled account is `neutrino_<account>` on every system,
an account of the module's own and never the person's, so nobody changes its
password by habit. Every account Neutrino makes joins its words with an
underscore. An account an earlier build made as `neutrino-<account>` is old,
and the file share's sweep deletes it at the first apply and makes it again
under the new name ([modules/file_share.md](agent/modules/file_share.md),
"The sweep").

| System | The SMB user of an enabled account | Its password |
| --- | --- | --- |
| Linux | `neutrino_<account>`, a system account the module makes with no home and no login shell, its comment `neutrino file share`; the account's share is served with `valid users = neutrino_<account>` and `force user = <account>`, so every file is written as the account, with the account's primary group; the account itself must exist ([modules/file_share.md](agent/modules/file_share.md)) | generated by the hub, set with `smbpasswd` |
| Windows | `neutrino_<account>`, cut to 20 characters, a local account the module makes as it makes its accounts today, hidden from the sign-in screen and denied logon ([modules/file_share.md](agent/modules/file_share.md)); two accounts that cut to one name are refused `user_name_taken {user}` | generated by the hub |
| macOS | `neutrino_<account>`, a hidden account the module makes the same way | generated by the hub |

The hub generates each password, 24 random bytes in base64url, the first
time the account is enabled, and keeps it sealed under the vault's data key
in `config/devices/<id>/samba.json`. The state carries it opened in the
module's `users`, and a client reads it only through the `service` frame of
the share's `file` entry ([protocol.md](protocol.md), "The service frame").
On Windows and macOS the module grants the SMB user the folder of the
account's Home share and of each folder share checked for the account, so
the files a client writes there are written through that user; on Linux
`force user` writes them as the account, on a folder share through the
per-user include ([modules/file_share.md](agent/modules/file_share.md),
"Linux").
**Rotate** on the Credentials page generates the password again and pushes
the state, and the agent sets the new one on the SMB user; a client reads it
at its next mount ([ui_behavior.md](ui/ui_behavior.md), "The Credentials
page"). Disabling an account takes it out of every folder share. On Linux
it removes the SMB user's Samba credential, and the user itself when the
module made it; on Windows and macOS it disables the SMB user. Removing the
agent's package leaves the SMB users, as
[modules/file_share.md](agent/modules/file_share.md) says.

## The connect stream

A `connect {port, protocol}` stream is one TCP connection the hub relays
for a client to a service on this machine, or, with `protocol` `udp`, every
datagram of one UDP entry ([protocol.md](protocol.md), "The connect
stream"); `protocol` absent means `tcp`. The agent's transport asks the
agent `port` whether the port is published, and for TCP dials
`127.0.0.1:<port>`, within `ConnectDialTimeout`, and relays bytes both ways
until either side ends ([transport.md](transport.md), "The local channel"). It
serves only a port the machine publishes at that moment on the stream's
protocol:

| Published while | The port |
| --- | --- |
| the file share reports a share | 445, the SMB port |
| the desktop is shared | the RustDesk direct port the `desktop` section reports |
| the Gitea module reports its URL | that URL's port, and `ssh_listen_port`, its own SSH server's |
| the Ollama module reads `installed`, `stopped` or `running` and its details name its port, the module's own server or a person's ([modules/ollama.md](agent/modules/ollama.md)) | 11434 |
| a VS Code, VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA or SiYuan instance is configured | the instance's port |
| the ComfyUI module is configured ([modules/comfyui.md](agent/modules/comfyui.md)) | its forwarder's port |
| an instance of the SSH server runs | the instance's port |
| a container module with a page, Hermes WebUI, Ayakaleaf or AstrBot, is configured | its forwarder's port |
| a running Podman container publishes a host port, other than a hub container's `page_port` and `local_ports` ([modules/containers.md](agent/modules/containers.md), "Hub containers") | that port on the protocol it is published on, dialled on the host address it is published on when it names one, and on Windows and macOS dialled on `127.0.0.1` whatever it names, since the Podman machine's ports reach the computer there; a stopped container's ports are not published, so a stream on one ends `port_not_published` within a second of the stop |

Every other port in the table is published on TCP alone. Any other port,
and a number published on the other protocol alone, is refused
`port_not_published {port}` and nothing is dialled. A dial that fails closes
the stream `connect_failed {reason}`, `reason` being `refused`, `timeout` or
`unreachable`. The port of a stopped module stays published with nothing
listening on it ("A stopped module stays stopped"), so its dial closes the
stream `connect_failed {refused}`.

What the Podman report gives this stream is
[modules/containers.md](agent/modules/containers.md).

The agent's transport keeps, for a UDP stream, a table from each datagram's `source` to one UDP socket
connected to the target, `127.0.0.1` or the address the binding names, so
it reads only the target's replies:

| Rule | Value |
| --- | --- |
| a datagram whose `source` has no socket | gets one; a reply read from a source's socket goes into the stream with that `source` |
| a source with no datagram either way | its socket is closed and forgotten after `UdpIdleTimeout`, 60 seconds; a later datagram gets a new one |
| sources one stream keeps | at most `UdpSourcesMax`, 64; one more replaces the one idle the longest |
| an error on a source's socket | loses that datagram alone, and the stream stays open |
| a datagram its stream cannot take at once | dropped, with no wait and no queue |
| the stream's end | none while idle; it ends with the hub's close, the session, or `port_not_published {port}` once the port is no longer published |

The two constants are the transport's, the same on every machine
([transport.md](transport.md), "The timings").

A machine's own services stay reachable on its LAN at their own ports, under
each service's own login ([transport.md](transport.md), "One port, one
connection"), and each also answers the agent's dial on loopback:

| Service | Where it listens |
| --- | --- |
| Samba on Linux | every address; `hosts allow` names the networks the hub composed and `127.0.0.1` |
| the file share on Windows and macOS | the system's SMB server on every address; the fence blocks every network outside the composed ones and leaves `127.0.0.0/8` and `::1` out of what it blocks |
| Gitea | `127.0.0.1` alone (`HTTP_ADDR = 127.0.0.1`, `SSH_LISTEN_HOST = 127.0.0.1`) on every system, and the module opens no port in any firewall ([modules/gitea.md](agent/modules/gitea.md)) |
| Ollama | `127.0.0.1:11434` alone (`OLLAMA_HOST`), and the module opens no port in any firewall ([modules/ollama.md](agent/modules/ollama.md)) |
| ComfyUI and its forwarder | `127.0.0.1` alone, ComfyUI at the port the agent takes for it and the forwarder in front of it, and the module opens no port in any firewall ([modules/comfyui.md](agent/modules/comfyui.md)) |
| the SSH server's instances | `127.0.0.1` alone ([modules/ssh_server.md](agent/modules/ssh_server.md)) |
| RustDesk's direct port | every address, as RustDesk opens it; the share is declared once the port answers on `127.0.0.1` |
| a Podman container's published port | every address, or the one address it is published on, which the agent dials; on Windows `127.0.0.1` alone, through WSL's forwarding from the Podman machine, and on macOS where Podman's forwarder listens, `127.0.0.1` among them |
| VS Code | `127.0.0.1` alone |
| the CloudCLI, VSCodium, code-server, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA and SiYuan forwarders | `127.0.0.1` alone, in front of CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA, SiYuan and Windows VSCodium on loopback, and code-server and Linux and macOS VSCodium on the account's socket |
| DeepSeek Harness | `127.0.0.1` alone, at the page port the agent picks, behind its launch token ([modules/dsh.md](agent/modules/dsh.md), "The forwarder trades a token for DSH's own login") |
| Kimi Code | `127.0.0.1` alone, at the page port the agent picks, its API behind the token the agent writes in the account's home ([modules/kimi_code.md](agent/modules/kimi_code.md), "The token and the fence") |
| SiYuan's kernel | `127.0.0.1` alone, at the port the agent picks and at 6806 while that is free, both behind its access code ([modules/siyuan.md](agent/modules/siyuan.md)) |
| the Hermes WebUI, Ayakaleaf and AstrBot forwarders | `127.0.0.1` alone, each in front of its page's port published on loopback ([modules/hermes_webui.md](agent/modules/hermes_webui.md), [modules/ayakaleaf.md](agent/modules/ayakaleaf.md), [modules/astrbot.md](agent/modules/astrbot.md)) |

## The AI gateway forward

The hub's AI gateway listens on the hub's own loopback alone
([hub_components/ai.md](hub_components/ai.md), "What serves"), so a managed
machine's AI tools reach it through the agent. While the `ai_tools`
section's `is_forwarded` is true, the agent listens on `127.0.0.1:8317`,
and the endpoint the switch writes into each tool is that port
([ai_tools.md](agent/ai_tools.md)). For
each connection it accepts there, the agent opens `connect {id}` to the
hub, `id` being the `ai` entry's id, the same kind and arguments a client's
AI forward opens; the hub joins it to the gateway on the hub's loopback
([protocol.md](protocol.md), "The connect stream").

| Rule | Reason |
| --- | --- |
| The forward listens on `127.0.0.1`, and for the machine's containers on the Podman bridges on Linux and on WSL's vEthernet adapter on Windows, each relay with the firewall rule it needs there ("The listeners a container reaches"). It closes when its `is_forwarded` turns false. | The gateway serves the hub's own machine, its clients, its managed machines and their containers, and no other host on the LAN; a port on a LAN address opens it to the LAN. |
| While the agent has no channel to the hub, the forward stops accepting new connections and stays bound; the connections waiting in its listen queue are served once the channel is back. | A client's forward does the same ([client.md](client.md), "The local port table"), for the same reason: a connection accepted with no channel can only be closed at once. |
| The hub closes the stream `permission_denied {kind: ai}` while no account of that machine has a tool's row on, no SiYuan or DeepSeek Harness instance there holds a key and no container module installed there has `is_gateway_used` true. | The rows are the machine's permissions for the gateway, the default account's rows for the container modules ([agent/accounts.md](agent/accounts.md), "The AI tools and what follows them"). |
| The forward adds no key and reads none; each request holds the device's own key, which the switch wrote into the tool, and the gateway checks it. | The gateway's key check is the one gate on it, wherever a request comes from. |
| The hub sends `is_forwarded` false to the agent on its own machine, which opens no forward. Its tools are pointed at the gateway's own loopback port, `listen_port`. | The gateway already listens on that machine's loopback, at 8317 by default, the port a forward there takes. The hub knows which device is its own machine by the machine id; the agent is told, and reads it from nothing else. |
| On a managed machine `is_forwarded` is true while some account has a tool's row on, while a SiYuan or DeepSeek Harness instance holds a key, or while some container module is installed with `is_gateway_used` true. | A container module's key exists while its row on the default account is on, and SiYuan's and DeepSeek Harness's keys while their own rows are ([modules/containers.md](agent/modules/containers.md), "Reaching the machine", [modules/siyuan.md](agent/modules/siyuan.md), "The gateway", [modules/dsh.md](agent/modules/dsh.md), "The gateway"); the gateway's key check is the one gate on every request. |
| A port the agent cannot listen on is one line in its log, and the agent tries it again every report interval while the section asks for the forward. | Another program can hold 8317 for a while, and the forward is there once it lets go. |
| Bytes go both ways under yamux's window, and either side's end closes the stream. | It is a `connect` stream like any other, in the other direction. |

## The listeners a container reaches

Every container on a machine reaches the agent's `127.0.0.1` listeners at
`host.containers.internal`, on the same port. On Linux and Windows the agent
makes that true itself with a relay; on macOS the Podman machine's own
network does ([modules/containers.md](agent/modules/containers.md), "Reaching the
machine").

| Rule | Reason |
| --- | --- |
| On Linux the agent opens each of its loopback listeners also on the gateway address of every Podman bridge on the machine, bound to that bridge with `SO_BINDTODEVICE`. It relays each connection to `127.0.0.1` on the same port. | A container's loopback is its own, and its way to the machine is its bridge's gateway. Binding to the bridge keeps the port off every other interface. |
| On Windows the agent opens each of them also on the computer's address on WSL's vEthernet adapter, the adapter whose name starts `vEthernet (WSL`, and relays each connection to `127.0.0.1` on the same port. | The Podman machine runs in WSL's NAT mode, where `host.containers.internal` is that address. A listener on Windows' `127.0.0.1` alone timed out from a container. |
| The listeners relayed are the AI gateway forward and the forwarders of the programs run as an account. | They are the agent's own; VS Code's listener belongs to VS Code. |
| The agent reads the bridges, and on Windows the adapter's address, every report interval, and opens and closes the relays to match. | A bridge appears with its first container, and WSL picks the adapter's network when it starts. |
| A bridge is known by its name and its interface index. A bridge that netavark or CNI makes again has a new index, and the agent closes the relay on the old index and opens it on the new one. | A socket bound with `SO_BINDTODEVICE` stays on the index it was bound to. On the lab machines netavark made the bridge again when its last container stopped and one started, and at `podman network reload`, and the old relay reached nothing. |
| On the hub's own machine, where the agent opens no AI forward, it relays the gateway's own port the same way, the port the `ai_tools` section names as `gateway_port`. | A container on the hub's machine reaches the gateway at the same address as one on a managed machine. |
| A relayed connection meets the check of the listener behind it: a forwarder's token or login, and the gateway's key. | The relay adds a way in for the machine's containers, and no way past a check. |

Each relay gets one rule in the machine's firewall where the firewall drops
its traffic, and the rule goes when the relay closes:

| Firewall | The rule for one relayed port |
| --- | --- |
| ufw, where `ufw status` says `Status: active` | `ufw allow in on <bridge> to <gateway> port <port> proto tcp comment neutrino_agent_relay` |
| firewalld, where `firewall-cmd --state` says `running` | the rich rule `rule family="ipv4" source address="<subnet>" destination address="<gateway>/32" port port="<port>" protocol="tcp" accept`, in the zone of the bridge, the default zone while the bridge is in none |
| plain nftables, where neither runs | none |
| Windows Firewall | the inbound allow rule `neutrino_agent_relay_<port>` for TCP to the port, scoped to the vEthernet adapter by `-InterfaceAlias` |

| Rule | Reason |
| --- | --- |
| A rule names the bridge or the adapter, the relay's address and its one port. | A rule wider than the relay opens the port to senders the relay does not serve. |
| ufw and firewalld are each given the rule in their own language. | A packet passes only when every base chain on its hook accepts it. An accept in an nftables table of the agent's own passed nothing that ufw's `INPUT` policy or firewalld's zone dropped. |
| The firewalld rule is written to the runtime and to the permanent configuration. | A runtime rule alone is lost at firewalld's next reload, and that reload also drops netavark's binding of the subnet to the trusted zone; a permanent rule alone waits for a reload. |
| On plain nftables the agent adds no rule. | No base chain on the input hook drops the relay's traffic there: on the lab's Debian 12 a container reached the relay with nothing added. |
| The agent compares its rules with its relays every report interval and removes each rule whose relay it no longer opens, its own stop among them. It finds its rules by the comment `neutrino_agent_relay` in ufw, by the rule's text in firewalld, and by the name in Windows Firewall. | A rule kept after its relay closed opens a port that nothing of the agent's serves. |

## The local control channel

One Unix socket, 0600 under a 0700 directory, so the kernel refuses anyone
but root before a request is read and no handler judges identity. `nagent`
is its only client:

| Verb | Does |
| --- | --- |
| `join <link>` | binds the machine to the hub the link names |
| `leave` | unbinds it |
| `status` | reads the binding |
| `sync` | sends a report now |
| `start`, `stop` | start and stop the agent's service through systemd, the service control manager or launchd; the binding is not touched |
| `run` | the foreground entry systemd and launchd start; `service run` is Windows' |

Connections persist between requests and each is served on its own thread.
Every refusal is `{"code": ...}`; a handler exception never drops the
connection, the caller gets `agent_internal` with the exception's class name
and the traceback goes to the agent's log.

An agent that has never enrolled still serves this socket, with no binding to
report. The binding, the applied state and what the machine decided for
itself are in one root-owned store written atomically; secrets never enter
it.

## Acting for an account

The agent is root, so reaching down to an account is `runuser -u <account>
--`, never `sudo`, for the reason the hub bans it
([privilege.md](general/privilege.md)). The agent reaches an account in the cases
that follow and in no other. One is the seat
whose desktop is shared, whose RustDesk configuration lives in that
account's own session. Another is the programs run as an account, VS Code,
VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA and SiYuan, whose instances the account service layer,
`modules/shared/account_service/`, starts through the system's own service
manager: a systemd unit with `User=` on Linux, a LaunchDaemon with
`UserName` on macOS, and on Windows a scheduled task registered with the
account's login, the one the account's row names, because LocalSystem
cannot start a process as another account without its password; the SSH
server's instances run the same way ([modules/ssh_server.md](agent/modules/ssh_server.md)). Every
instance listens on `127.0.0.1` alone
and the module opens no port in any firewall, since the hub reaches it
through the agent's `connect` stream
([module_template.md](agent/module_template.md), "The run"). The third is the
machine's AI tools, pointed at the gateway by cc-switch run as each account
([ai_tools.md](agent/ai_tools.md)). The fourth is a terminal or a command for
an enabled account of the Terminal module: on Linux and macOS the shell, or
the command an `exec` stream names, runs through the platform's step-down
with that account's home and environment, the launcher folders of the
command line programs the account is enabled in at the front of its
`PATH`, the shell as a login shell on a
pseudo-terminal the agent makes; on Windows the agent logs the account on
with its password (`LogonUserW`) and starts the shell or the command under
that token, on a pseudo console of its own. The fifth is Containers on Windows and
macOS, whose Podman machine is `podman-machine-default` of the machine's
default account ([agent/accounts.md](agent/accounts.md)): every `podman machine` and `wsl` command, and the root
script that writes into the machine, run as that account through
`run_as_account`; the
keeper that starts the machine at boot is an account service; and the
agent reads the machine itself, as SYSTEM or root, with that account's
machine key ([modules/containers.md](agent/modules/containers.md)).
The sixth is a command line program: `env.sh` and the line it writes and
removes in the account's home, on Linux and macOS through the step-down; on
Windows one `run_as_account` per account writes or removes the module's
entry in the account's user `PATH` ("Parallel, never take over"), and
ComfyUI's comfy-mcp: the default account's workspace and the entry of
each of its tools ([modules/comfyui.md](agent/modules/comfyui.md),
"comfy-mcp").
The seventh is every read, write, `chmod`, `chown`, rename and removal in a
place an account can write, its home and every folder it owns, whichever
module makes it: its RustDesk settings, Codeg's data directory, the access
entries of a share's folder on macOS, the read of whether a share's folder
is a real folder on Linux and macOS and Gitea's and Ollama's folders among them, each made through
`modules/shared/account_files.py`. The one exception is the file share on
Windows, whose grants on a share's folder SYSTEM sets itself, and whose
folder it reads itself, on the folder's handle with no reparse point followed
([modules/file_share.md](agent/modules/file_share.md), "A share's folder").
On Linux and macOS it runs through the step-down; on Windows under a logon
of the account with the login its row names (`LogonUserW`), as the
terminal's. Gitea's handover, a change of owner that gives the account what another
uid owns, cannot run as the account: root makes it on each entry's open
descriptor, every level opened with no link followed. ComfyUI's shared
folders cannot either, since its service's account and the default account
each own files there: root writes their access entries the same way, and on
Windows on each folder's handle with no reparse point followed
([modules/comfyui.md](agent/modules/comfyui.md), "The shared folders"). A file the account must not change
lives in a folder root owns, as the SSH server's run folder and the script
of a one-shot task on Windows do ([privilege.md](general/privilege.md), "The agent
touches an account's files as that account").
Everything else the agent does is root's own work.

## The platform layer

`neutrino_agent/platforms/` holds one class per platform behind one
contract: `linux.py`, `windows.py` and `darwin.py`, and `detect_platform`
returns the one for the running system. The contract names intents, not
mechanisms: enumerate human accounts, resolve an account's home, run a
process as an account, control the agent's own service, power actions, read
host metrics, read the machine's interfaces, read the machine id, install and
remove a package of a kind, and where the agent keeps its state and its work.

A platform advertises the capabilities it has; invoking an absent one is
refused with `{"code": "unsupported_platform"}`, never guessed at. Every
system has `run_as`: the contract's `run_as_account`, done the way the
"Running as an account" row below says.
Linux and macOS also have `account_shell`, the contract's `account_process`,
which hands back how a long-lived process starts as an account by the same
step-down without running it; the shell stream starts the Terminal
module's shell for an account with it. Windows alone has `act_as`, the
contract's `as_account`, under which the calling thread acts as the account
through `LogonUserW` and impersonation for the AI tools' file steps, and
its `check_account` is one network logon that tests a password. The engine
builds the package-backed runners only on a platform with `packages`. A
platform with `smb_server` gets the file share, driving the SMB server the
system carries, with nothing to install or uninstall; there, any other
module the state names reads `unsupported`, never `failed`, beside the
Terminal, Remote desktop and SSH server rows every platform has. A platform with
`hub_packages` gets Gitea, Ollama, ComfyUI and the programs run as an account, VS Code,
VSCodium, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA and SiYuan, and macOS code-server beside them, the command
line programs, Codex, Claude Code, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi and Antigravity CLI, the desktop programs Grok Build Desktop and ZCode, and Containers as
`PodmanMachineModuleRunner`, runner `podman_machine`, which runs Podman inside
a Podman machine of one account; on Linux all of them are among the runners
`packages` builds, Containers as `PodmanModuleRunner`, runner `podman`, by
the `system` method ([modules/containers.md](agent/modules/containers.md)). On every system, software the hub
sends down a package stream is unpacked into a directory of the module's
own name under the state root, one subdirectory per artifact, cc-switch into
`ai_tools/bin/`, and that directory alone is opened to every account to read and run: mode 755, and on Windows
read and execute for the Users group. Every import
only POSIX has is guarded, so one package imports on all three systems.

| | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Program | `/opt/neutrino/agent` | `C:\Program Files\Neutrino\agent` | `/Library/Application Support/Neutrino/agent/app` |
| Configuration root: the binding, the credentials, the desired state | `/etc/neutrino/agent` | `%ProgramData%\Neutrino\agent\config`, under `%ProgramData%\Neutrino\agent`, whose ACL, SYSTEM and the administrators alone, the `.msi` sets | `/Library/Application Support/Neutrino/agent/config`, mode 700 |
| State root: configured marks, the modules' kept failures, packages, the last reinstall, `vscode/`, `vs_codium/`, `code_server/`, `cloudcli/`, `codeg/`, `dsh/`, `codebuddy_code/`, `kimi_code/`, `openidea/`, `siyuan/`, `codex/`, `claude_code/`, `opencode/`, `grok_build/`, `minimax_code/`, `qoder_cli/`, `copilot_cli/`, `gemini_cli/`, `pi/`, `agy/`, `grok_build_desktop/`, `zcode/`, `ai_tools/`, `podman/`, `ollama/` and `ollama_data/`, `comfyui/` and `comfyui_data/`, on Windows and macOS `gitea/` and `gitea_data/`, and on Windows `batch_logon.json`, the accounts the agent granted the batch logon right ([module_template.md](agent/module_template.md), "The run") | `/var/lib/neutrino/agent` | `%ProgramData%\Neutrino\agent\state` | `/Library/Application Support/Neutrino/agent/state`, mode 755 |
| Log | the journal | `%ProgramData%\Neutrino\agent\log\agent.log` | `/Library/Logs/Neutrino/agent/agent.log` |
| Service | systemd `neutrino_agent.service` runs `nagent run` | the `neutrino_agent` service, LocalSystem, runs `nagent service run` | the `com.neutrino.agent` LaunchDaemon runs `nagent run` |
| Control transport | Unix socket `/run/neutrino/agent/agent.sock` | named pipe `\\.\pipe\neutrino_agent`, its descriptor SYSTEM and the administrators | Unix socket `/var/run/neutrino/agent/agent.sock` |
| Metrics | `/proc`, `/sys`, `nvidia-smi` | kernel32 `GetSystemTimes`, `GlobalMemoryStatusEx`, `GetTickCount64` and the system drive; per-core CPU and the process table from `NtQuerySystemInformation`, rated against the previous report; GPUs from `nvidia-smi` where it is installed, else the PDH counters `GPU Engine` (the busiest engine type per adapter, the way Task Manager reads it) and `GPU Adapter Memory`, with the adapter's name and total memory from the graphics kernel (`D3DKMTEnumAdapters2`, `D3DKMTQueryAdapterInfo`); a temperature from WMI `MSAcpi_ThermalZoneTemperature` through the PowerShell host where the firmware exposes one, else none; no load average | `host_statistics`, `vm_stat`, `sysctl` and `/`; per-core CPU from `host_processor_info`; the process table from `ps -axo pid,user,%cpu,%mem,comm`, the command last so `ps` does not cut it; GPUs from the `PerformanceStatistics` of `ioreg -r -c IOAccelerator`; a temperature from `powermetrics --samplers smc`, which root may run |
| Interfaces | `ip -j addr` | `GetAdaptersAddresses` through iphlpapi, loopback and tunnel adapters left out | `ifconfig -a` |
| Machine id | `/etc/machine-id` | the registry's `MachineGuid` | `IOPlatformUUID` from `ioreg` |
| Accounts | uid 1000 and above with a login shell and a home that exists | the enabled local accounts from `NetUserEnum` that have a profile, an entry under the account's SID in the registry's `ProfileList`, so an account that never signed in is left out, without Administrator, Guest, DefaultAccount, WDAGUtilityAccount and the file share's own; the home is that entry's `ProfileImagePath` | `dscl`, uid 501 and above with a login shell and a home under `/Users` that exists |
| Power | `systemctl reboot` or `poweroff --force` | `shutdown /r` or `/s /t 0` | `shutdown -r` or `-h now` |
| Running as an account | `runuser -u <account> --`, with the account's home and environment | a one-shot scheduled task `neutrino_run_as_<account>`, registered through the PowerShell host with the login the Credentials page holds for the account's instance and a limited token, started in the account's profile; the account holds the batch logon right while the task runs ([module_template.md](agent/module_template.md), "The run"); its script, standard input, output and exit code are files in `state\run_as\<account>\`, whose ACL grants the account modify and SYSTEM and the administrators full control; the task and the files are removed once the exit code is read, and an uninstall removes a task or files a stopped run left; two runs for one account take turns under a lock per account, since they share the task's name and its directory; a login Windows rejects at registration (`0x8007052E`) is `credential_invalid {account}`, an account with no login `credential_missing {account}`. The exit code is the number the task's script writes last. The agent waits for the number until the command's timeout, at least 600 seconds, then reads -1 with the error `no exit code within <n> seconds`. A session runs a burst of commands as one account in one such task, started at its first command: the task runs `powershell.exe` on `session.ps1`, which runs `command.<n>.cmd`, each the one-shot script of one command with `command.<n>.input` beside it and `out\command.<n>.output` and `.done` for its end, from 0 up as each appears; the agent writes each script whole by renaming it into place, waits for its end, and removes the task and every file when the session ends. The session's task has a time limit of one hour; a command whose end does not come in its time removes the task, and so does one whose time would pass the limit, and the next command starts a new task. A session holds the account's turn from its start to its end. | a child process with the account's uid and group and no other groups, in its home, with `HOME`, `USER` and `LOGNAME` set |
| Refused | nothing | packages | packages |
| Kill | SIGTERM, then SIGKILL after two seconds | `OpenProcess` with `PROCESS_TERMINATE` and `TerminateProcess` | SIGTERM, then SIGKILL after two seconds |
| Seat | `loginctl`, `/proc/net/tcp`, whether a file is at `/usr/lib/rustdesk/libdrmtap.so.0`, and without one the Wayland token | the console session's user through WTS, `netstat` | the system configuration's console user, `State:/Users/ConsoleUser` through `scutil`, the login window, root and no name being nobody, and the owner of `/dev/console` only when `scutil` cannot be asked, since under auto-login that owner stays root while a person is signed in; `netstat`; the privacy grants |
| Shell stream, as an enabled account | `runuser -u <account> -- <shell> -l` on a pseudo-terminal, which is its controlling terminal so a resize reaches it as `SIGWINCH`, started in the account's home with its environment | the account logged on with its password (`LogonUserW`), the shell started under that token on a pseudo console in a job that kills it on close, in the account's profile directory, PowerShell when the account's row names no shell | the account's uid and group in the child, its home, `HOME`, `USER` and `LOGNAME`, `<shell> -l` on a pseudo-terminal, its controlling terminal as on Linux |
| RustDesk, the agent's copy | `/usr/lib/neutrino/agent/rustdesk/rustdesk`; with the switch on the agent writes `/etc/systemd/system/rustdesk.service`, which overrides upstream's packaged `rustdesk.service` under `/usr/lib/systemd/system`, and enables and starts it, and links `/usr/lib/rustdesk/libdrmtap.so.0` to the copy's `lib/libdrmtap.so.0` when nothing is at that path; off, it disables it, deletes the file and removes that link; `kept/service.json` records whether a packaged `rustdesk.service` was enabled and active, and a unit file of that name in `/etc` that is not the agent's is moved to `kept/`. The host is stopped with `systemctl kill`, never `systemctl stop` of upstream's unit, whose `ExecStop` is `pkill -f "rustdesk --"` and ends a person's viewers too. Upstream's own package deletes `/etc/systemd/system/rustdesk.service` when it is installed, upgraded or removed, so doing that while the switch is on takes the agent's registration away until the switch is applied again | `C:\Program Files\Neutrino\agent\rustdesk\rustdesk.exe` with its files; the service `RustDesk`, `AUTO_START` as LocalSystem, its `ImagePath` `"<copy>" --service`, created when none exists; `kept\service.json` holds a service found before (its `ImagePath`, start type and whether it ran); the service's configuration is read from the service control manager, and RustDesk's processes from the process table | `/Library/Application Support/Neutrino/agent/app/rustdesk/RustDesk.app`; `/Library/LaunchDaemons/com.carriez.RustDesk_service.plist`, label `com.carriez.RustDesk_service`, the copy's `Contents/MacOS/service`, system domain; `/Library/LaunchAgents/com.carriez.RustDesk_server.plist`, label `com.carriez.RustDesk_server`, the copy's `Contents/MacOS/RustDesk --server`, `LimitLoadToSessionType` `Aqua` and `LoginWindow`, `RunAtLoad`, `KeepAlive` true; files found under those names are moved to `kept/` first |
| RustDesk's settings | root's and each account's `~/.config/rustdesk/RustDesk2.toml` and `RustDesk.toml` | LocalService's `C:\Windows\ServiceProfiles\LocalService\AppData\Roaming\RustDesk\config\RustDesk2.toml` and `RustDesk.toml` | root's and each account's `~/Library/Preferences/com.carriez.RustDesk/RustDesk2.toml` and `RustDesk.toml` |
| File share | Samba: the module's file, its users' files and one include line in `smb.conf` | the SMB server through the PowerShell host, one function per operation and the password inside the request: shares whose description starts `neutrino:`, local accounts in no group, hidden from the sign-in screen and denied the console and RDP through `LsaAddAccountRights`, and folders granted with `icacls` | Apple's smbd through `launchctl enable` and `kickstart`: share points made with `sharing` under the record prefix `neutrino_`, SMB only, no guest, no encryption; accounts made with `sysadminctl` without a shell or a home, hidden, in `com.apple.access_smb` where it exists, the NT hash turned on before `dscl -passwd`; folders granted with `chmod +a` |
| VS Code | the CLI in `/var/lib/neutrino/agent/vscode`, the unit `neutrino_vscode@<account>.service` with `User=`, environment and token files in `/var/lib/neutrino/agent/vscode/tokens`, and `/etc/sysctl.d/90-neutrino-vscode.conf` when the machine's inotify watch or instance limit is under the module's floor (524288 and 512), since a served home directory runs a distribution's default out | the CLI in `%ProgramData%\Neutrino\agent\state\vscode`, the task `neutrino_vscode_<account>` registered with the account's login, at startup, no time limit, a limited token; a stop ends the task's whole process tree, so the port is free for the next start | the CLI in `/Library/Application Support/Neutrino/agent/state/vscode`, the LaunchDaemon `com.neutrino.vscode.<account>` with `UserName` |
| Self-update | `systemd-run` of `apt-get`, `dnf` or `pacman` | a detached PowerShell running `msiexec` | `launchctl submit` of `installer`. On every system the package the hub streamed is renamed from its temporary name to the file name its release gave it, which the hub sends with the stream: Windows Installer reinstalls a product only from a file named as the one it was installed from, and msiexec installs that file. On Linux and macOS the script links it to `update.<kind>` beside itself and installs the link, because an agent that starts clears the packages directory. A refused reinstall ends with its code on the output's last line and a non-zero exit. An install that goes through restarts the agent, so the hub's task ends when the agent is back on the channel and has reported the install's result, and that result is the task's exit |

| Rule | Reason |
| --- | --- |
| On Windows a command run as an account is waited for at least 600 seconds, whatever shorter time its caller names, and its one-shot task's time limit is the same. | The task signs the account in, loads its profile and starts its program, and each of these reads the disk. In the lab a PowerShell script run as an account took 10 to 15 seconds. On Windows 11 right after a boot, while Microsoft Defender ran a full scan, the first OpenCode install failed at its 90-second limit with no output. A second press worked. 600 seconds is 40 times the slowest run measured, and a command that hangs still ends in ten minutes. |
| On Windows the commands of one account's AI tools switch or switch back run in one session ([agent/ai_tools.md](agent/ai_tools.md)). | Each one-shot task signs the account in, loads its profile and restarts the PowerShell host at its registration and its removal. In the lab one took 5 to 9 seconds: nine tools on were 61 runs in 457 seconds, where Linux took about 4. On one Windows 11 overlay nine tools on took 351 seconds in 49 one-shot runs, and 12 seconds in one session. |
| A session's task is stopped before it is registered again. | A task of an agent that stopped during a session keeps running, and the Task Scheduler starts no second run of a task that runs. |
| `nagent` writes its output and its errors as UTF-8 on every system, to a console and to a file alike, and a character it cannot write is replaced. | On Windows output redirected to a file took the system's code page, cp1252, and a step whose log line held `→` failed. |

Every system reports the same metrics document: CPU in total and per core,
memory, the system disk, a temperature where one is readable, the load
average where the system has one, the uptime, the GPUs and the process
table, and a field a system cannot read is empty rather than guessed. On
Linux the metrics come from `/proc` and `/sys` with nothing but the
standard library; NVIDIA is the one exception, read through `nvidia-smi`
where the driver installed it. The interfaces come from `ip -j addr`,
skipping `lo`, and on every system a missing or all-zero MAC is recorded as
`""` and a machine that cannot list its interfaces reports an empty list.

**A shell can outlive its stream.** A `shell` stream opened with a
`session_id` attaches to a shell the agent keeps under that id, or starts
one there. The agent reads the shell's output all the time, keeps its last
256 KB, and sends it first to a stream that attaches, with every
sequence that asks the terminal to answer taken out (device attributes,
status, mode, version and capability requests, window reports, OSC
queries), since a terminal answers each one again and the answer lands on
the shell's line. Any number of streams
attach to one shell at once: each receives all the output, input from any
reaches the shell, and the terminal takes the smallest window's size. A
shell that `persist` marked persistent or shared keeps running when its last
stream closes; any other ends with it. The agent keeps the `owner` the hub
stamped on the open as given. The report's `machine` section lists every
kept shell, and the process holds them, so a restart ends them all ([protocol.md](protocol.md), "Kept
shells").

**A command runs once and is never kept.** An `exec {argv, is_tty, cols,
rows, account}` stream runs `argv` as given, with no shell between, as the
enabled account a new shell runs as, through the same step-down as its
shell, in that account's home with its environment. The account's shell is
not read. An empty `argv`,
or one whose program the agent cannot find on the `PATH` the process gets or
cannot run, is refused `shell_program_unusable {path}` before anything
starts, an account the Terminal module does not enable
`account_not_enabled {account}`, and an account the machine does not have
`account_unknown {account}`, as for a shell ([protocol.md](protocol.md),
"The exec stream").

| `is_tty` | The agent |
| --- | --- |
| false | starts the process with stdin, stdout and stderr on three pipes; reads stdout and stderr apart and sends stdout as `data` records and stderr as `stderr` records; writes the `data` records up to stdin in order and closes stdin on the `eof` record; closes with `params: {exit_code}` once the process ended and both pipes reached end of file |
| true | runs `argv` on the pseudo-terminal path a shell takes, a pseudo console on Windows, at `cols` by `rows`, every record down `data`; ignores `eof`; closes with `params: {exit_code}` once the process ends |

The exit code is the process's own, or 128 plus the signal's number when a
signal ended it. A stream the hub closes first ends the process and
everything it started, as a shell's end does. An `exec` keeps no session id,
no output and no place in the report's `sessions`.

### Which modules each system runs

A module runs on a system when its manifest has a platform entry for the
machine and the machine's `version` is not below that entry's
`min_version` ([module_install.md](agent/module_install.md), "The
manifest"). The machine page's catalog greys out every other module
and never shows it as a tab. The agent's minimum system stays where it is; a
module a system cannot run is left out on that system.

| Module | Linux | Windows | macOS |
| --- | --- | --- | --- |
| [File share](agent/modules/file_share.md) | Samba | the system's own SMB server | the system's own SMB server |
| [Gitea](agent/modules/gitea.md) | amd64 and arm64 | amd64 | arm64 and amd64 |
| [Ollama](agent/modules/ollama.md) | amd64 and arm64 | amd64 | arm64 and amd64, macOS 14 or later |
| [ComfyUI](agent/modules/comfyui.md) | amd64 and arm64 | amd64 | arm64, macOS 14 or later |
| [Containers](agent/modules/containers.md) (Podman) | yes | amd64, build 19041 or later, on WSL 2 | arm64 with Podman 6.x and amd64 with Podman 5.8.x, macOS 13 or later |
| [VS Code](agent/modules/vscode.md) | amd64 and arm64 | amd64 | arm64 and amd64 |
| [VSCodium](agent/modules/vs_codium.md) | amd64 and arm64 | amd64 | arm64 and amd64 |
| [code-server](agent/modules/code_server.md) | amd64 and arm64 | no | arm64 and amd64 |
| [CloudCLI](agent/modules/cloudcli.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64 |
| [Codeg](agent/modules/codeg.md) | glibc 2.34, the agent's own floor, amd64 and arm64 | amd64 | arm64 and amd64 |
| [DeepSeek Harness](agent/modules/dsh.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64, macOS 13.5 or later |
| [CodeBuddy Code](agent/modules/codebuddy_code.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64, macOS 13.5 or later |
| [Kimi Code](agent/modules/kimi_code.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64 |
| [OpenIDEA](agent/modules/openidea.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64 |
| [Codex](agent/modules/codex.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64 |
| [Claude Code](agent/modules/claude_code.md) | amd64 and arm64 | amd64 and arm64, Windows 10 1809 or later | arm64 and amd64, macOS 13 or later |
| [OpenCode](agent/modules/opencode.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64 |
| [Grok Build](agent/modules/grok_build.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64, macOS 13.5 or later |
| [MiniMax Code](agent/modules/minimax_code.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64, macOS 13.5 or later |
| [Qoder CLI](agent/modules/qoder_cli.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64, macOS 13.5 or later |
| [Copilot CLI](agent/modules/copilot_cli.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64 |
| [Gemini CLI](agent/modules/gemini_cli.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64, macOS 13.5 or later |
| [pi](agent/modules/pi.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64 |
| [Antigravity CLI](agent/modules/agy.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64 |
| [Grok Build Desktop](agent/modules/grok_build_desktop.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64, macOS 12 or later |
| [ZCode](agent/modules/zcode.md) | amd64 and arm64 | amd64 and arm64 | arm64 and amd64, macOS 13 or later |
| [SiYuan](agent/modules/siyuan.md) | amd64 and arm64 | amd64 | arm64 and amd64 |
| [Hermes WebUI](agent/modules/hermes_webui.md) | wherever Containers runs, amd64 and arm64 | amd64, on Containers | arm64 and amd64, on Containers |
| [Ayakaleaf](agent/modules/ayakaleaf.md) | wherever Containers runs, amd64 and arm64 | amd64, on Containers | arm64 and amd64, on Containers |
| [AstrBot](agent/modules/astrbot.md) | wherever Containers runs, amd64 and arm64 | amd64, on Containers | arm64 and amd64, on Containers |
| [Terminal](agent/modules/terminal.md) | yes | yes | yes |
| [SSH server](agent/modules/ssh_server.md) | amd64 and arm64 | amd64 | arm64 and amd64 |
| [Remote desktop](agent/modules/remote_desktop.md) (the agent's RustDesk; the detection of a person's own AnyDesk or TeamViewer runs on every system) | yes | amd64 | yes |

A module's log, the answer to its `journal` verb, is the journal of its
systemd units on Linux. A command line program has no unit on any system,
and its journal is the agent's own lines that name it, the agent's journal
on Linux. Windows and macOS run no module under a unit, so
each module there reads its own sources first and then the agent's own log
lines that name the module, from `agent.log` under the log root (the rotated
`agent.log.1` read before it) on Windows and
`/Library/Logs/Neutrino/agent/agent.log` on macOS; the agent's lines take at
most half the box, and a box is empty only while the agent has logged
nothing about the module. The lines a module's task writes about itself,
its steps, its outcome and a crash, begin `<module> task: ` in the agent's
log and are left out of every module's box, the box of a module they name
among them. `agent.log` holds one record per line: the lines of a message, a
failure's words among them, stand joined by ` / `. Which sources a module reads there is on its own
page: [file_share.md](agent/modules/file_share.md),
[gitea.md](agent/modules/gitea.md),
[ollama.md](agent/modules/ollama.md),
[comfyui.md](agent/modules/comfyui.md),
[containers.md](agent/modules/containers.md), [vscode.md](agent/modules/vscode.md),
[code_server.md](agent/modules/code_server.md),
[cloudcli.md](agent/modules/cloudcli.md),
[codeg.md](agent/modules/codeg.md),
[dsh.md](agent/modules/dsh.md),
[kimi_code.md](agent/modules/kimi_code.md),
[openidea.md](agent/modules/openidea.md),
[siyuan.md](agent/modules/siyuan.md),
[hermes_webui.md](agent/modules/hermes_webui.md) and
[ayakaleaf.md](agent/modules/ayakaleaf.md).
A log file its program has not written yet reads as no lines and leaves no
line, on every system: Gitea's `gitea.log` before Gitea's first start, an
account's log before its program first runs. Any other source that cannot be
read, a file the agent may not open among them, leaves one line in the
agent's log naming it, so the next journal shows why. `journal` answers while an apply runs; it
does not wait for the state to settle. Every log comes oldest line first,
one line per `data` record, at most the number of lines the verb asked for
([protocol.md](protocol.md), "The verbs on a `command` stream"). A journal
never shows a secret: a token parameter in a URL's query (`tkn=`, `token=`,
`connection-token=`) is left out whole, the address showing without it, and a
token on a line of its own reads `***`, before the text leaves the agent. A
reinstall's output goes through the same mask. The mask runs on a whole line before a line too long
for one record is cut ([transport.md](transport.md), "The stream layer"), so
a cut never leaves part of a token.

The hub's own machine on macOS and Windows runs the local agent
`nhub setup` installs ([architecture.md](general/architecture.md), "`nhub setup`
configures and starts, and installs nothing"), so its
shares and VS Code are that agent's modules, as on any device.

Each module's own page is under `agent/modules/`, linked from the table of
"The kinds of module", the flow they share is
[module_template.md](agent/module_template.md), and where their software
comes from is [module_install.md](agent/module_install.md).

### The PowerShell host on Windows

The PowerShell host is one `powershell.exe` that the agent keeps as its
child on Windows to run cmdlets and WMI queries. Starting `powershell.exe`
and loading a cmdlet's module costs about half a second of CPU, and more
where antivirus scans every new process. The agent therefore starts one host
and keeps it, and reads interfaces, accounts, processes and services through
Win32 in its own process.

| Work on Windows | Runs in |
| --- | --- |
| The scheduled tasks: registering one with an account's password, starting, stopping and deleting it, reading its state and last result, and the one-shot task that runs a program as an account | the host |
| The file share: the shares and their access, the share accounts with their sign-in denial and hiding, the fence rule, the passwords, the server log, the shared folders' access lists | the host |
| The thermal zones, read from WMI | the host |
| The uninstall's cleanup of what the agent added under its prefix | the host |
| The interfaces, the accounts and their homes, whether an instance's own process listens on its port, RustDesk's service configuration and processes, a file read as an account, an account's batch logon right in the local security policy | the agent's own process, through Win32 with ctypes |
| Granting a folder to accounts | `icacls.exe`, started directly |
| The self-update | a detached PowerShell of its own, which outlives the service |
| The terminal's shell | PowerShell on a pseudo console, one per shell |

The agent starts the host on the first request and talks to it over the
host's inherited standard input and output alone. No other account on the
machine holds those handles. A password the agent sets or registers
therefore reaches the host inside a request, never on a command line
([privilege.md](general/privilege.md)).

Each request is one JSON line, `{id, op, args}`, and each answer one line
with the request's `id` and the host's `private_bytes`. A result comes back
as `ok: true, value`, a refusal as `ok: false, kind: "refusal", code, params`,
and an error as `ok: false, kind: "error", message`. Requests run one at a
time, each under its own timeout. A timeout or a broken pipe fails the request and ends
the host, and the next request starts a new one.

The function library, `neutrino_agent/data/windows/powershell_host.ps1`,
holds one function per operation and no `exit`, because an `exit` ends the
host. Every request runs in the host's one runspace, and a function returns
a refusal as a value.

The host runs in a job object the agent holds, so Windows kills it when the
agent stops. The agent stops the host after 10 minutes without a request,
and once it has read an answer that reports `private_bytes` over 200 MB. The
ceiling bounds the modules cmdlets load, which stay in the host's memory
until the host exits. The agent also stops the host after each request that
changes the system, because PowerShell releases the memory such a request
leaves slowly.

## The hub's ports and its transport

The hub's panel answers HTTP on one port and HTTPS under the hub's own
certificate authority on another, behind a session, and both are uvicorn
servers in one process. The agent port is the transport's: a process of its
own, under an account of its own, that holds the hub's static key and every
session. The ports and the hub's own identity are in
[protocol.md](protocol.md), "Three ports, two audiences", and the static key
in [transport.md](transport.md), "The hub's static key".

Exposure is the only control plane for the hub's ports. The agent port
answers a sender inside every exposed segment, an uplink's included, and on
every exposed overlay, on Linux, macOS and Windows alike; a served LAN whose
segment is not exposed gets DHCP and forwarding only. A device on such a LAN
is enrolled after its segment is exposed
([network.md](hub_components/network.md), "What answers, and where").

## Joining: one ticket, thirty minutes, spent in one step

Generation happens on the panel port, behind the session: the Agents page's
per-device link, the blank link `nhub setup` prints, and the SSH install
action all call one path. A ticket is `secrets.token_urlsafe(18)`
(144 bits), dead after **thirty minutes**, `ENROLLMENT_TTL_S`. It is on
disk as its SHA-256 from the moment it is made, in
`<state>/enrollment_tickets.json`, mode 0600, and the ticket itself is
written nowhere ([protocol.md](protocol.md), "The hub group"). That is long
enough to walk to another machine, or to raise a network on a phone, and
short enough that a forgotten link is not a standing invitation.

**Generating replaces whatever ticket of its kind was out**: there is
exactly one open device invitation and one open client invitation at a time.
The machine the link was made for is the only one that can join, and
refreshing the page quietly retires the link before it. A hub restart keeps
an open ticket: the hub reads the file back when it starts and drops the
entries past their expiry.

The link is `neutrino://enroll/<base64url payload>`, the payload one JSON
object written with no spaces, compressed with zlib and encoded base64url
without padding ([transport.md](transport.md), "The links");
`nagent join` inflates it before it reads:

```json
{"urls": ["tcp://192.168.93.1:8443", "..."], "token": "...", "key": "<public-key-hex>", "role": "agent"}
```

`urls` is the hub's address in every exposed segment, because only one of them
is on the joining machine's network and neither end knows which. The link
`nhub setup` makes for the hub's own agent names `tcp://127.0.0.1:<agent-port>`
first and the exposed addresses after it, so that agent joins over loopback
even when nothing is exposed, and every state the hub sends it keeps loopback
first in `urls`. A client
link is the same object with `"role": "client"`, generated on the Clients
page; the client rejects a device link and the agent a client one. The
base64url alphabet holds no character a shell splits or a URL escapes, so the
link pastes anywhere unquoted.

The agent dials every address at once, at enrolment and on every reconnect:
the name `hub.neutrino.internal`, which its transport resolves at each
round, and the set. The first whose handshake completes is the round's. The
address that answered last is not preferred, and while the session is up
nothing moves it ([transport.md](transport.md), "Where the port is
reached"). **Its transport knocks under the link's `key`, and no frame
leaves the machine before message 2 opens**, which only the holder of the
hub's private key can make ("The session" there). An address whose scheme
the agent does not know is skipped.

An answer that does not open, before another address completes its
handshake, aborts the whole enrolment loudly. Something on a link's own
address that answers without the hub's key is an impersonation, and a join
through another address hides that.

The `join` frame is admitted by `protocol` first, so a rejected protocol
spends no ticket. Then the hub spends the ticket **atomically**: the entry
with the ticket's hash leaves the file and the memory in the same step that
fetches it, then it is judged. Expired and unknown read identically as
`ticket_spent`, so two machines racing one link cannot both join.

A ticket generated for a device names its row. A blank ticket is matched to
the row whose `machine_id` the request names, or a new row is created. The
`machine_id` decides **which row**, never **whether**. The ticket is the whole
authenticator, which is why a link is treated like a password and lasts
thirty minutes.

The answer is `joined {id, token}`, the token `secrets.token_urlsafe(24)`
(192 bits), and the hub records the agent's static public key on the row. The
agent stores `{gateway_url, id, token, hub_key, private_key, machine_id}` in
its binding file, root-owned mode 0600, and a file missing any field is an
unbound agent. Beside them it stores `gateway_urls`, the link's set at first
and the `urls` of the last state afterwards; a file with none holds
`[gateway_url]`. `nagent leave` sends `leave` on a session of its own and
deletes the file; the hub keeps the device's row and its
`config/devices/<id>/`, which only the Agents page's **Forget** deletes.

`nagent join` and `nagent leave` run in their own process and reach a
running service through the binding file, not by restarting it: the
service reads the file's stamp at every report while connected and every two
seconds while it waits between attempts, a failing hub's backoff included,
so a new binding is taken within seconds. Taking it ends the old session and
starts a round from the top of the new binding's addresses.

## Every later connection

Every session, the channel's and a `leave`'s, starts with a fresh handshake
under the binding's `hub_key`, the agent's own static key and its token's
psk. Nothing about an agent is trusted from its network position; its static
key and its binding are the entire identity.

**The hub's time.** Each `welcome` names the hub's `time`, and the agent
keeps the offset between it and its own clock in
`modules/shared/hub_clock.py`. Every check of a token the hub minted reads
the hub's time, the machine's clock plus that offset, so a machine whose
clock is hours off still accepts a fresh token. Every 2 seconds and at each
token check, the agent compares how far its clock moved with how far the
monotonic clock moved since the last reading. A difference of
`AGENT_HUB_CLOCK_JUMP_S`, 2 seconds, or more is the machine's clock being
set. The agent then ends its session, its transport dials again at once, and
the next `welcome` gives the new offset. A token check made between the
setting and that `welcome` waits for the `welcome`, at most
`AGENT_HUB_CLOCK_SETTLE_S`, 10 seconds, before it reads the hub's time. A
hub whose own clock is set ends every agent's session
([transport.md](transport.md), "The redial"), and each agent takes the new
offset from its next `welcome` the same way. A login a forwarder sets is
judged by the machine's own clock, which also gave its expiry. Every wait
that paces the agent's loop, a retry or a job counts its time on the
monotonic clock ([python.md](../coding_style/python.md), "Timed waits").

| Rule | Reason |
| --- | --- |
| A setting of the machine's clock changes the offset only through a fresh `welcome`. | A hub on the same machine had its clock set too, and only the hub's own `time` shows whether it moved. An offset moved by the jump failed every token until the agent connected again. |
| The 2-second reading runs on a thread of its own that sleeps on the monotonic clock, and a setting it finds wakes the loop. | The agent's Python times a wait on an event by the machine's clock. In the lab a 3-second wait took 23.6 seconds across a setting back of 20 seconds, and a loop that read the clock between its waits slept through a setting back of 14 hours while every token check failed. |

## What a refusal means to the agent

A refusal at the door keeps the binding. The agent records it as
`last_error`, `nagent status` says which no is being heard, and the agent
knocks again a minute later, or after the refusal's `retry_after_s`, 5
seconds after the hub transport's `control_unavailable`
([transport.md](transport.md), "What a refusal does to the binding"). The
one refusal that unbinds is `binding_unknown`, which arrives under the
hub's own key and so only the hub can say. The agent then deletes its
binding file, switches the AI tools back,
turns the desktop share off
([modules/remote_desktop.md](agent/modules/remote_desktop.md), "The desktop
is the hub's order"), stops the modules the hub wanted running ("Leaving a
hub, and joining again") and is bound again by a fresh link.

Admission by `PROTOCOL`, the two protocol codes and the upgrade an agent
performs when `welcome` names a newer `software` are in
[transport.md](transport.md), "Admission and the binding". An agent of 0.5
speaks TLS, which a hub of 0.6 refuses. Its machine is reinstalled with the
0.6 agent and joins again ([transport.md](transport.md), "A peer of 0.5").

## Leaving a hub, and joining again

A machine leaves its hub when its binding ends: the hub's `binding_unknown`
after **Forget** deletes it, `nagent leave` deletes it, and `nagent join`
writes another binding over it. The agent then stops every module the hub
wanted running and keeps each one installed, with its data and its records.

| Rule | Reason |
| --- | --- |
| The agent stops each module that the last state it kept wants `running`, by the task of a **Stop**: `configure` under `stopped`, then `stop`, with that state's recipe and configuration. The task plans no install and no version switch, and a module the presence check does not find gets no step. | A module the hub started runs on with no hub to reach or stop it: in the lab a Debian 12 machine kept Gitea, the file share, code-server, its SSH server and Ayakaleaf's three containers running after **Forget**. A **Stop** disables what it stops, so nothing starts again at the next boot ("A stopped module stays stopped"). No hub is there to send an artifact. |
| The stop leaves Terminal and Remote desktop, which run no service of their own, the command line programs, which a person runs from a shell, and each module whose entry carries `is_taken_over`, which ran before the join. | The binding's end already turns the desktop share off. A join and a leave change nothing of the person's own on the machine ("The steps"). |
| The service stops the modules at its first turn after the binding is gone or replaced, whichever process changed the file. The kept state stays as the hub sent it. | `nagent join` and `nagent leave` run in a process of their own, which exits before a stop's tasks end. |
| Nothing is uninstalled and nothing is deleted: the software, the data, the configured marks, each instance's record and each module's record stay. | **Forget** lets the machine go. An uninstall is a press of its own. |
| At the next join every module the machine holds reports as it stands: `stopped` where its configured mark stands and `installed` where none does. A container module reports from the recipe the agent kept ([agent/module_install.md](agent/module_install.md), "From container images"). The hub lists each module that does not read `absent`, and one it holds no `want` for starts at the person's **Start** ([protocol.md](protocol.md), "Taking over a machine"). | The person chooses what runs again. |
| A rejoin after `nagent leave` is matched to the row the hub kept, with its `want`s, and its state starts each module wanted `running` again. A rejoin after **Forget** gets a new row, on the same hub or another: the hub kept nothing of the machine, its available accounts included, and the person adds each account again. | **Forget** deletes the row and `config/devices/<id>/`, and `nagent leave` keeps both ([protocol.md](protocol.md), "Joining and leaving"). |

## The agent's packages come from the hub

Every hub package holds one agent package, the one of its own system,
architecture and package family, in `/var/lib/neutrino/hub/agent_cache/`.
That package installs the hub's own local agent, and enrolls and updates
every device of the same platform with no network of its own.

The local agent follows every install of the hub's package. At each start
the panel compares `nagent --version` with that package's version, and
when they differ it starts a script apart from itself that installs the
package once no other install runs
([../misc/operations.md](../misc/operations.md), "The hub's own agent
follows its hub"). A machine with no agent gets none, and `nhub setup`
installs the first one.

The hub joins its own agent by itself, at setup and after every install of
its package, and nobody makes a link for the hub's own machine. When the
row of the hub's machine holds a binding that no longer works, a token and
no static key as an agent of 0.5 left it, the panel waits for the agent at
the package's version and joins it again onto that row, as setup does. The
row keeps its name, its icon and its modules, and nothing is uninstalled.
A first install or join that a reboot or a failure cut short is tried again
at every panel start until the agent has joined.

Another platform's agent package is fetched when a device of that platform
needs it, for an install over SSH or for a self-update:

1. The hub reads the platform's entry in `agent_packages.json`: the file
   name, and the digest that the release's `SHA256SUMS` lists for the file.
1. It fetches the file from the release sites, at the release the hub came
   from, with the method every download uses
   ([module_install.md](agent/module_install.md), "Choosing a source").
1. It keeps a file that matches the digest in the cache. When no site
   serves one, the fetch fails `download_failed {file, sources}`.

A platform the manifest does not name is refused with `agent_package_missing`,
never served another machine's build. A package dropped under
`config/devices/packages` wins over both. Where those files are and what an
upgrade does to them is in [files.md](general/files.md).

## What an attacker in each position gets

**On the wire, or owning the network** (ARP, DHCP, DNS, a squatted IP): they
can accept the agent's TCP connection, but the knock tells them nothing they
can answer: message 2 opens only under keys derived with the hub's private
key, so the agent's transport closes the connection having sent no frame.
Pinning an exact key is stronger here than a CA chain: there is no authority
to mis-issue. Downgrade is closed the same way: the binding's addresses came
out of a link the hub generated, and an address of a scheme the transport
does not know is never dialled.

**Holding a captured link**: an unspent link within its thirty minutes joins
their machine as the device the link was generated for; the link *is* the
credential. Everything narrows that window: one outstanding ticket of each
kind, thirty minutes, single atomic spend, and the SSH install path generating and spending
in the same action. A spent or replaced link is dead, and it still knocks:
its `key` makes a valid `mac1`, which costs the hub one handshake and earns
`ticket_spent`.

**Impersonating an agent** without its binding: enrolment needs the one live
ticket; a bound session needs the agent's static private key and its token's
psk, both in a root-only file. Neither is guessable.

**Replay**: enrolment is replay-proof at the application layer, because the
ticket dies on first spend. A captured knock replayed fails the replay
window, and one replayed into a transport that restarted completes nothing,
since the answer opens only for the holder of the knock's ephemeral key.
Every session's keys are fresh, so a captured frame can neither be read nor
sent again.

**A local account on the managed machine**: the control socket and the
transport's socket are 0600 under 0700 directories, so the kernel rejects
their connection before a request is read, and the transport's socket wants
the secret its start was given. The agent's only local ports are on
`127.0.0.1`, and the same ports
on the Podman bridges on Linux and on WSL's vEthernet adapter on Windows,
each relay with a firewall rule scoped to that interface; anything inside
WSL on the computer reaches the adapter's address as a container does. On
macOS gvproxy gives every container in the Podman machine every port on the
Mac's loopback, the agent's listeners and every other program's loopback
service alike. The CloudCLI, VSCodium, code-server, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, OpenIDEA, SiYuan, Hermes WebUI,
Ayakaleaf and AstrBot forwarders answer 401 to a request holding neither a token the hub
generated nor a login the forwarder set, so neither the account, nor a
website in their browser, nor a process in a container reaches an instance
through them. Hermes WebUI's own password and Ayakaleaf's and AstrBot's own
logins guard the port each page is published at behind its forwarder, and
SiYuan's access code guards its kernel's two ports, DeepSeek Harness's launch token its page
port ([modules/dsh.md](agent/modules/dsh.md), "The service"), and Kimi Code's token, in a file
its account alone reads, its page's API ([modules/kimi_code.md](agent/modules/kimi_code.md), "The token and the fence"); any account on the machine can still end
a SiYuan instance, which its service starts again
([modules/siyuan.md](agent/modules/siyuan.md), "The service"). AstrBot's OneBot port,
`127.0.0.1:6199`, admits a program on the machine with the adapter's token,
which is empty until the person sets one in AstrBot's page
([modules/astrbot.md](agent/modules/astrbot.md), "Chat platforms"). The AI gateway forward passes a request to the gateway, which
answers it only with a key it knows: the device's, held in the tool files of
the accounts the setting names, a container module's, held in that
module's containers, a SiYuan instance's, held in its account's SiYuan
settings, or a DeepSeek Harness instance's, held in its account's
`~/.dsh/.env`.

**Rooting the hub box** is outside the model: the static key, the vault and
the panel all live there. Owning the transport's account alone gives the
sessions' bytes and no decision: every permission, ticket and secret stays
with the hub's Python ([privilege.md](general/privilege.md)). The panel port itself
is plain HTTP unless its HTTPS is turned on, by
[architecture.md](general/architecture.md)'s local-trust decision; the agent channel
is hardened separately because it crosses networks the panel never does.

## Atomicity is a rule, not a habit

Everything the channel and the panel mutate follows two laws:

- **On disk**: every `config/` write goes through `write_config`, a
  temporary file in the same directory, then `os.replace`, so a crash
  mid-write cannot leave a truncated file.
- **In the process**: every mutation takes the one `CONFIG_WRITE_LOCK`
  (re-entrant, in `utils/json_file.py`), **re-reads its file inside the
  lock**, applies the change, and writes, never writing a snapshot taken
  before somebody else's change. One global lock instead of one per file,
  because references cross files (a provider names a vault object, a device
  names a key) and a composite operation must nest under a single lock to
  be one step. Reads take no lock, save a state's read of the modules'
  `want` and retry marks from their two files; a stale read is tolerable,
  a lost write is not. In-memory stores spend-and-judge in one operation, the way the
  enrolment ticket is popped before it is inspected.

The reason it is a law: the panel's sync routes run concurrently in a thread
pool, and a report writes the same file a rename on the panel writes. The
read-modify-write that loses is the one that read before the lock.

The agent reads and replaces each file that one thread writes and another
reads one open at a time, under a lock of that file's store: the kept state
and its tried hashes, the binding file, the machine's share record, the
desktop share's records, the native file share's record and the instance
records. The reason: on Windows a replace or a delete of a file another
thread has open fails with Access is denied, and a report reads these files
while a task writes them.

A file the agent writes from its own text, a script, a launcher or a
configuration, holds that text's UTF-8 bytes with the line ends the text
holds, and is compared as bytes before it is written; a `.cmd` script's text
holds CRLF itself. The reason: on Windows a write in text mode turned the
CRLF of a `.cmd` script's text into CR CR LF, and a read in text mode never
matched it again, so each apply wrote the file anew.
