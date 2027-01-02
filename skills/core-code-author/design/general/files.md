# Files

Where an installed Neutrino puts things, and the one question each location
answers.

## One root, three names

Every place Neutrino writes to is one `neutrino` root with exactly three
directories under it: `hub`, `agent` and `client`. That holds on Linux,
macOS and Windows, at the machine level and inside every user's profile. No
other directory anywhere is named after Neutrino: not `neutrino_agent`, not
`neutrino_client`, not `Neutrino Client`, not a module's own name beside the
three. The one place the product names `Neutrino Hub` and `Neutrino Client`
appear is the application entry a person launches, on every platform alike:
the macOS bundles `/Applications/Neutrino Hub.app` and `/Applications/Neutrino
Client.app`, the Windows Start menu shortcuts, the Linux desktop entries. A
package that has nothing to say for a question has
no directory there. Names that are not directories keep the `neutrino_<package>…` form:
sockets, pipes, systemd units, launchd labels and Windows services.

A layout change is a reinstall. Nothing moves an older layout into place, and
nothing reads from one.

Five questions, and the root that answers each on every system. `_rooted()`
in the hub's `utils/constants.py` reads the hub's column from one table per
system, and the agent's and the client's constants spell theirs the same
way. `NEUTRINO_DEV_ROOT` and `NEUTRINO_CONFIG_DIR` override the hub's on
every system.

| Question | Linux | macOS | Windows |
| --- | --- | --- | --- |
| What did the package put here? | `/opt/neutrino/{hub,agent,client}` | `/Library/Application Support/Neutrino/{hub,agent,client}/app` | `C:\Program Files\Neutrino\{hub,agent,client}` |
| What has somebody decided? | `/etc/neutrino/{hub,agent,client}` | `/Library/Application Support/Neutrino/{hub,agent,client}/config` | `C:\ProgramData\Neutrino\{hub,agent,client}\config` |
| What has this machine accumulated? | `/var/lib/neutrino/{hub,agent,client}` | `/Library/Application Support/Neutrino/{hub,agent,client}/state` | `C:\ProgramData\Neutrino\{hub,agent,client}\state` |
| What happened? | `/var/log/neutrino/{hub,agent,client}` | `/Library/Logs/Neutrino/{hub,agent,client}` | `C:\ProgramData\Neutrino\{hub,agent,client}\log` |
| What is true only until the next boot? | `/run/neutrino/{hub,agent,client}` | `/var/run/neutrino/{hub,agent,client}` | named pipes `\\.\pipe\neutrino_<package>…`, and the hub's `C:\ProgramData\Neutrino\hub\run` |

What a user's own account holds, one tree per user with the same three names:

| Holds | Linux | macOS | Windows |
| --- | --- | --- | --- |
| the client's bindings, settings and state | `~/.config/neutrino/client` | `~/Library/Application Support/Neutrino/client` | `%APPDATA%\Neutrino\client` |
| the client's log | the same directory | `~/Library/Logs/Neutrino/client` | `%LOCALAPPDATA%\Neutrino\client` |
| the client's control socket, and beside it on Linux and macOS its lock file `client.lock` | `$XDG_RUNTIME_DIR/neutrino/client.sock` | `~/Library/Application Support/Neutrino/client/client.sock` | the pipe `neutrino_client_<user>` |
| what the agent installs for the account (CloudCLI's app, its npm cache and database) | `~/.local/share/neutrino/agent/cloudcli` | `~/Library/Application Support/Neutrino/agent/cloudcli` | `%LOCALAPPDATA%\Neutrino\agent\cloudcli` |
| what the agent installs for the account for DeepSeek Harness (its npm prefix and cache) | `~/.local/share/neutrino/agent/dsh` | `~/Library/Application Support/Neutrino/agent/dsh` | `%LOCALAPPDATA%\Neutrino\agent\dsh` |
| what the agent installs for the account for CodeBuddy Code, Grok Build, MiniMax Code and Qoder CLI (each one's npm prefix and cache, and Grok Build's program under `grok_home/`) | `~/.local/share/neutrino/agent/<module>` | `~/Library/Application Support/Neutrino/agent/<module>` | `%LOCALAPPDATA%\Neutrino\agent\<module>` |
| what Codeg writes for the account (its database, uploads and logs, and the prefix and cache of the npm packages it installs) | `~/.local/share/neutrino/agent/codeg` | `~/Library/Application Support/Neutrino/agent/codeg` | `%LOCALAPPDATA%\Neutrino\agent\codeg` |
| SiYuan's workspace, the account's notes, under `workspace/`, and the kernel's own files under `.config/siyuan/` | `~/.local/share/neutrino/agent/siyuan` | `~/Library/Application Support/Neutrino/agent/siyuan` | `%LOCALAPPDATA%\Neutrino\agent\siyuan` |
| the input of one cc-switch call, there only during that call | `~/.local/share/neutrino/agent/ai_tools/payload` | `~/Library/Application Support/Neutrino/agent/ai_tools/payload` | `%LOCALAPPDATA%\Neutrino\agent\ai_tools\payload` |
| cc-switch's store for the agent's runs, mode 700, there while a tool of the account stands on the hub | `~/.local/share/neutrino/agent/ai_tools/cc_switch` | `~/Library/Application Support/Neutrino/agent/ai_tools/cc_switch` | `%LOCALAPPDATA%\Neutrino\agent\ai_tools\cc_switch` |
| the client's transport socket | `$XDG_RUNTIME_DIR/neutrino/transport.sock` | `~/Library/Application Support/Neutrino/client/transport.sock` | the pipe `neutrino_client_transport_<user>` |
| the client's SSH configuration for other programs, rewritten when the machines change ([client.md](../client.md), "SSH for other programs") | `~/.ssh/neutrino_config` | the same | `%USERPROFILE%\.ssh\neutrino_config` |
| the keys the hub made for the person's accounts on each machine, mode 0600, and Neutrino's own known_hosts | `~/.ssh/neutrino/` | the same | `%USERPROFILE%\.ssh\neutrino\` |
| build caches of the packaging scripts | `~/.cache/neutrino` | the same | the same |

A few locations are the operating system's rather than this project's, and
are where they are because nothing else works: `/usr/bin/nhub`, `nagent` and
`nclient` because a command has to be on the path (`/usr/local/bin` on macOS,
the program directory on `PATH` on Windows); `/lib/systemd/system/`,
`/etc/systemd/system/`, `/Library/LaunchDaemons/` and `/Library/LaunchAgents/`
because the service managers read from there and nowhere else, which is
also why the Remote desktop module writes RustDesk's registration there
under RustDesk's own names while its switch is on ([agent/modules/remote_desktop.md](../agent/modules/remote_desktop.md),
"The desktop is the hub's order"); `/usr/share/doc/<package>/licenses/` because that is where a
package's licences are looked for; the agent's copy of RustDesk on Linux
under `/usr/lib/neutrino/agent/rustdesk/`, where every Linux agent package
has put it; and `~/.ssh/neutrino_config` and `~/.ssh/neutrino/`, because
`ssh` and every program that reads its configuration look under `~/.ssh`.
The application entry named `Neutrino Client` writes everything under
`Neutrino/client`.

## What each operation leaves behind

Four operations can take things away, and each answers to one rule: the
package manager owns what the package put here, the person owns what they
decided, and `purge` and `reset` are the two ways of saying "all of it", one
to dpkg, one to the hub.

| Operation | `/opt/neutrino/hub` | `/etc/neutrino/hub` | `/var/lib/neutrino/hub`, `/var/log/neutrino/hub`, `/run/neutrino/hub` |
| --- | --- | --- | --- |
| upgrade / reinstall | replaced whole | untouched, byte for byte | kept; the next render rewrites what it derives |
| `apt remove` | deleted | **kept** | kept |
| `apt purge` | deleted | **deleted** | deleted |
| `nhub reset all` | kept (still installed) | replaced from the examples; the vault key, the panel's certificate authority and the transport's static key go with it | cleared of everything the hub wrote |
| update from the panel or `nhub update` | replaced whole by the package manager, from a file under `/var/lib/neutrino/hub/hub_update/` | untouched, byte for byte | kept; the record of the update lands in `hub_update/state.json` |

`remove` keeps the decisions because that is dpkg's own convention: a package
can come back and find its configuration waiting. `purge` is the explicit
request to forget everything, and it honours that to the letter; what the
vault held is gone with it, so a backup taken first is the only way back.
`/etc/neutrino/agent` and `/etc/neutrino/client` belong to their own packages
and survive the hub's purge untouched. The same table holds for the agent
and the client with their own three directories.

## /opt/neutrino: what the packages put here

```
/opt/neutrino/
    hub/
        python/     the interpreter and the hub installed into it
        bin/        neutrino_transport, xray, cli-proxy-api, netbird,
                    easytier-core, easytier-cli, frpc, cloudflared,
                    tailscaled, on Linux and macOS its link tailscale, and
                    on macOS and Windows tun2socks
            plugins/    the AI gateway's plugins, one shared library each,
                        and the empty file .shadow, which keeps the gateway
                        from writing its copies there
                        (third_party/cliproxyapi.md, "In a package")
    agent/
        python/     the interpreter and the agent
        bin/        neutrino_transport and neutrino_ssh_server, the two Go
                    programs the agent runs
        rustdesk/   macOS and Windows: the agent's copy of RustDesk,
                    RustDesk.app on macOS, rustdesk.exe and its files on
                    Windows, upstream's build unchanged
    client/
        the compiled client, its libraries and the carried programs,
        neutrino_transport among them
```

Static. Nothing writes here after the install, and an upgrade replaces the
directory whole. The hub's `neutrino_hub/data/` is part of it: `manifests/`,
one file per device module, and `source_sets.json`, the one list of sources
for each software ecosystem the modules fetch from
([agent/module_install.md](../agent/module_install.md), "Source sets"). Removing a package removes its directory entirely, which is
the property that makes it the right place for everything a package holds
and nobody configures. On macOS and Windows the hub is one compiled `nhub`
beside its programs, and the agent and the client are compiled the same way.

The hub runs on macOS and Windows in `server` mode only. Its package, a
`.pkg` or an `.msi`, depends on nothing the system lacks and holds:

- `nhub`, the hub compiled by Nuitka into one binary with
  `neutrino_hub/data/` inside it;
- netbird, easytier-core, easytier-cli, frpc and cloudflared, and in
  `intl` xray and tun2socks, each pinned by version and digest for the
  system and the architecture; cli-proxy-api, built around its pinned
  release; tailscaled, built from Tailscale's source pinned by version and
  digest, and on Windows `wintun.dll` and the
  `packet.dll` stand-in beside them;
- in `intl`, the geodata;
- the agent's `.pkg` or `.msi` of the same architecture and edition, in the
  agent cache.

The installer registers the service and starts it. The `.pkg`'s
postinstall creates the directories, links `/usr/local/bin/nhub`, installs
the plist and bootstraps it; the `.msi` registers `neutrino_hub` and starts
it. Until the box is set up that service serves the wizard
([architecture.md](architecture.md), "One service supervises the daemons on
macOS and Windows").

Why the hub carries an interpreter at all, and what that costs, is in
[../agent_work_rule/release.md](../../agent_work_rule/release.md).

## /etc/neutrino: what somebody decided

```
/etc/neutrino/
    hub/        the hub's configuration, one directory per module, and
                transport/, the hub's static key, mode 0700, owned by the
                transport's account
    agent/      the agent's binding to its hub and its credentials
    client/     nothing today; a user's decisions are in the user's tree
```

Backing up `/etc/neutrino/` reproduces the appliance; nothing else at the
machine level needs backing up.

A built hub, one whose package carries the build's `_version.py`, keeps its
configuration in the system directory from its first run, whether or not the
directory exists yet. A checkout uses the system directory when it exists and
its own `config/` otherwise. The environment variable `NEUTRINO_CONFIG_DIR`
overrides both, which is what makes a second instance testable. Details of the files themselves:
[../misc/config.md](../../misc/config.md).

## /var/lib/neutrino: what the machine accumulated

```
/var/lib/neutrino/
    hub/
        generated/          rendered nftables, dnsmasq, hostapd, wpa_supplicant,
                            dhcpcd, xray and gateway configs, and
                            easytier_console.env, root-only, the EasyTier
                            console address with its token; each file that
                            holds a secret is root-only, and
                            xray_config.json is 0640 with group xray
        geodata/            geoip.dat and geosite.dat
        cliproxyapi/        the AI gateway's accounts and tokens, and what the
                            hub read from it: its usage, its catalog, and
                            account_quota.json, each account's last quota
                            read from its vendor; thread_turns.json, each
                            Claude account's Claude Code turns by the hour,
                            for 7 days; model_prices.json, the last price
                            list read from models.dev that passed the hub's
                            checks; exchange_rate.json, the last exchange
                            rate that did; ai_tests.json, the last 50 results
                            of the AI page's tests, and tested_source.json,
                            the source a running test reaches; and tmp/, the
                            gateway's temporary
                            folder on Linux and macOS, with its copies of
                            the plugins
        netbird/            the hub's own NetBird configuration and profile
        tailscale/          the hub's tailscaled state, its node key among
                            it, its log id and log buffer, the tailnet it
                            last ran on, and for a moment the key a join
                            hands over
        agent_module_cache/ the files a module's installer fetched for
                            managed machines, each named by its digest
        module_releases.json
                            each module's versions as its publisher's feeds
                            listed them at the last daily read, with each
                            version's digests
        agent_cache/        the agent packages this hub hands out
        services.json       which daemons the supervising service runs,
                            macOS and Windows only
        setup_token         the one-time token the setup wizard is reached
                            with, mode 0600, removed when setup finishes
        setup_local_agent   a mark the browser wizard leaves so the panel's
                            start installs and joins the box's own agent;
                            removed once that agent has joined, so every
                            start tries again until it has
        setup_default_account.json
                            the default account the setup asked, and its
                            vault login on Windows, mode 0600; removed at
                            the first report of the box's own machine that
                            names its accounts
        stood_down.json     which units the hub stopped so it could drive
                            the network
        device_retry_marks.json
                            per device, the last retry mark of each module
                            and of its AI tools
        enrollment_tickets.json
                            the open enrolment tickets, each as the SHA-256
                            of the ticket with its kind, the row it binds
                            and its expiry, mode 0600
        relay/              the relay's key file and known_hosts, mode 0700,
                            each file 0600
        frps/, sakurafrp/, openfrp/, chmlfrp/
                            each frp way in's frpc.toml, mode 0700, the
                            file 0600
        cloudflare/         tunnel_token, the token cloudflared runs the
                            tunnel with, mode 0700, the file 0600
        xray_node_health.json
                            each exit node's recent measurements and the
                            exit the hub last pinned
        traffic_history.json
                            the traffic history's hourly, daily and monthly
                            totals per interface, the last counters read
                            and the boot time, written every 5 minutes
        panel_tls_certificate.pem, panel_tls_key.pem
                            the certificate the panel serves and its key,
                            mode 0600, signed by the authority in
                            /etc/neutrino/hub/web/panel_tls/
        hub_update/         the hub's own package at the version running and
                            at the one being installed, the install script,
                            its log, and state.json; local_agent.sh, or
                            local_agent.ps1 and local_agent.pid on Windows,
                            and local_agent.log, the install of the
                            machine's own agent at the hub's version
        transport/          the transport's own, mode 0700, owned by its
                            account on Linux: control_secret, the local
                            channel's secret, mode 0640 with root as owner
                            and the transport's group
    agent/
        configured/         the desired state the hub sent, root only
        failures/           each module's last failed step, its state and
                            {code, params}, root only
        install_marks/      each module whose task ran an install step,
                            until a task of it ends, root only
        uninstalled/        the mark that a builtin module or a person's Samba
                            was uninstalled, root only
        newest_run/         the newest version each module ran at, kept
                            while its data stays, root only
        packages/           the module packages the hub sent
        knock_time          the latest knock time the agent's transport
                            sent, root only
        vscode/             VS Code: cli/ the CLI and desktop/ the desktop
                            program, read and run by every account
        vs_codium/          VSCodium: web/ the web server, its own Node.js
                            inside it, and desktop/ the desktop program on
                            Linux and macOS, read and run by every account
        code_server/        code-server's release, its own Node.js inside
                            it, read and run by every account; no longer
                            supported from 0.7.8
        cloudcli/           CloudCLI's Node.js, its one artifact, read
                            and run by every account
        codeg/              Codeg's two artifacts, one subdirectory each:
                            server/ the server bundle and node/ its
                            Node.js, read and run by every account
        dsh/                DeepSeek Harness's Node.js under node/ and the
                            script patch.mjs, read and run by every
                            account; records/, the files and folders the
                            agent made in each account's ~/.dsh for the
                            gateway, root only
        kimi_code/          Kimi Code's program under package/ and its
                            launcher under bin/, read and run by every
                            account
        openidea/           OpenIDEA's server under server/, its front end
                            under dist/, and on Linux OpenIDEA.AppImage and
                            on macOS desktop/, read and run by every account
        siyuan/             SiYuan's desktop build under app/, read and
                            run by every account
        codebuddy_code/,    the Node.js of each, under node/, and the
        grok_build/,        launcher under bin/, read and run by every
        minimax_code/,      account, and record.json, root only
        qoder_cli/
        copilot_cli/, gemini_cli/, pi/, agy/
                            each command line program's copy under
                            package/, Gemini CLI's Node.js under node/,
                            and its launcher under bin/, read and run by
                            every account
        podman/env/         each declared and hub container's environment,
                            one file per container that its unit reads,
                            mode 0600 under 0700, root only
        ai_tools/           per account, the record of each AI tool the
                            agent pointed at the hub, root only; on
                            Windows also login.json, the login the account
                            was switched with, kept until it is switched back;
                            .locks/ holds one lock file per account; bin/
                            holds the cc-switch fetched from the hub, read
                            and run by every account
        run_as/             Windows only: per account, SYSTEM's folder the
                            account reads, the script and input of one
                            one-shot task, or a session's session.ps1 and
                            each command's numbered script and input, and
                            out/ under it, made afresh for each task, the
                            output and exit code the account writes;
                            removed once the task ends
        ssh_server/         run/<account>/, what each instance reads: its
                            own instance_host_key, its authorized key and
                            path_folders, root's, which the account reads
                            and does not change
        remote_desktop/     registered.json, what the Remote desktop module
                            registered under RustDesk's names; kept/, what
                            was registered there before and is put back
                            when the switch goes off: macOS the two plists,
                            Windows and Linux service.json, Linux a
                            rustdesk.service found in /etc; settings/, the
                            RustDesk settings files as they were before the
                            first write; root only
    client/
        netbird/            the client's NetBird configuration and profile
        tailscale/          the client's tailscaled state, its node key
                            among it, its log id and log buffer
        easytier/           the client's EasyTier networks and console
                            file, netbird_in_use and tailscale_in_use while
                            the client's NetBird or Tailscale is in use,
                            and for a moment the key a Tailscale join hands
                            over
```

State, not configuration: everything here is either derived from
`/etc/neutrino/` and rebuilt by the next render, or accumulated by a service
while it runs. Losing it costs a render or a re-login, never a decision.

`hub/agent_cache/` is the one thing here the package writes. The hub's own
package lays the agent builds it was made from straight into it, so enrolling
a device and letting an agent update itself need no network at all; an
upgrade replaces those files the way it replaces `/opt/neutrino/hub`, because
the package manager owns them. The machine's own agent is installed from it
at the hub's version after every install of the hub's package
([../misc/operations.md](../../misc/operations.md), "The hub's own agent
follows its hub"). A platform the package seeded none for is
fetched once from the release sites, checked against the digest its manifest
pins, and kept beside them ([agent.md](../agent.md), "The agent's packages come
from the hub"). A file already here is served only while it still hashes to
what the manifest pins; one that does not is fetched again. `nhub reset all`
clears `agent_module_cache/` and leaves `agent_cache/` alone: one is a cache
the hub filled, the other is largely what dpkg put there.

`hub/agent_module_cache/` keeps every file of a module version some machine
names, and deletes the rest after it places a new file
([agent/module_install.md](../agent/module_install.md), "From the hub's
cache"). `hub/module_releases.json` is the last daily read of the
publishers' feeds; losing it costs a read. While a module with a feed
holds no list the read comes again after a minute, the wait doubling up
to an hour, and until then the machine page offers the tested versions
alone.

`hub/hub_update/` is where the hub updates itself from. The panel, or `nhub
update`, fetches the newest release's package from the release sites into it
beside the running version's own package, writes the install script, and
starts it outside the panel's own process
([architecture.md](architecture.md), "The hub updates itself outside its own
process"); the script installs, holds a health gate, and installs
the previous package when the gate fails, writing each turn into
`state.json`. Two packages stay: the one running and the one before it.

`hub/enrollment_tickets.json` keeps a link working across a hub restart for
its 30 minutes. It holds no ticket, only each ticket's hash, so reading the
file joins nothing; a `join` is judged against the hash and the entry leaves
the file when it is spent or expires ([protocol.md](../protocol.md),
`/api/hub/device`).

`hub/relay/` holds what the relay's `ssh` reads: `key`, the private key the
converge step writes from the vault while the relay runs and deletes when it
stops, and `known_hosts`, the VPS's host key as `ssh` recorded it on its first
connection ([network.md](../hub_components/network.md), "The relay, the third way in").
Both are state: the key is in the vault, and a lost `known_hosts` is recorded
again on the next connection.

`hub/sakurafrp/`, `hub/openfrp/` and `hub/chmlfrp/` hold `frpc.toml`, the
file frpc runs from, which the hub writes from the vendor's config of the
picked tunnel and which holds the account's token
([network.md](../hub_components/network.md), "SakuraFrp, OpenFrp and
ChmlFrp"). `hub/frps/` holds the own frp server's `frpc.toml`, rendered from
`config/overlay/frps.json` and holding the server's token
([network.md](../hub_components/network.md), "The own frp server"). Each is
state: a lost file is fetched from the vendor again, or rendered again, by
the next converge step.

`hub/cloudflare/` holds `tunnel_token`, the file cloudflared reads the
tunnel's token from ([network.md](../hub_components/network.md), "Cloudflare
Tunnel"). It is state: the next converge step writes it again from the token
sealed in `config/overlay/cloudflare.json`.

`hub/device_retry_marks.json` keeps the mark a press on a failed module,
or on one whose state is not its `want`, put into the device's state, so a hub restart composes the same state and a
press is not lost. It holds one mark per module and device, each press
replacing the one before, and a device's marks go when the device is
removed. Losing the file costs the next press.

`hub/traffic_history.json` is the Dashboard's traffic history
([network.md](../hub_components/network.md), "The traffic history"). Losing it
loses the history and nothing else; the hub starts counting again from the
next reading.

`hub/stood_down.json` is a note of what the hub did, not a copy of what
anybody else had: router mode stops the manager that was running and writes
down which units those were, so handing the machine back starts exactly
those. Losing the file costs one `systemctl unmask` by hand.

`agent/run_as/<account>/out/` is the one place under the agent's state an
account writes: SYSTEM makes it afresh for each task and its access list,
set whole on its handle, grants that account modify, so the account's
task can write each command's output and exit code there. `run_as/<account>/`
above it is SYSTEM's, its access list set the same way, and the account
reads its script and input there and changes nothing. SYSTEM reads and
removes what `out/` holds only acting as the account, and removes `out/`
itself, a junction there included, without following it, when the task
ends ([privilege.md](privilege.md), "The agent touches an account's files
as that account").

`agent/ssh_server/run/<account>/` is root's, SYSTEM's on Windows, and the
account reads it and changes nothing: on Linux and macOS mode 700 with an
access entry for the account, on Windows Read for the account on its
access list ([agent/modules/ssh_server.md](../agent/modules/ssh_server.md)).

`agent/vscode/`, `agent/vs_codium/`, `agent/code_server/`, `agent/cloudcli/`, `agent/codeg/`,
`agent/dsh/`, `agent/kimi_code/`, `agent/openidea/`, `agent/siyuan/` and each command line program's directory hold programs the accounts of the machine run, so those directories alone
are readable and executable by
every account (mode 755; on Windows the Users group gets read and execute),
while the rest of the agent's state stays root's, `records/` under
`agent/dsh/` among it (mode 700; on Windows SYSTEM and the administrators
alone). On Windows the folders
above them, `C:\ProgramData\Neutrino\agent` and its `state`, let the Users
group pass through and read their attributes, on each folder alone and with
nothing listed: Node.js reads the attributes of every folder on the path of
the script it runs, and an account's npm failed with `EPERM` on `state`
without it. Where SELinux is
enforcing or permissive, each module's unpack in them is labelled `bin_t`,
after the unpack and at every apply of the module, since systemd does not
run a program labelled `var_lib_t`
([agent/module_install.md](../agent/module_install.md), "From the hub's
cache"); nothing else under the state root is labelled.

**The databases live here rather than beside the binary that reads them.**
They ship with the package and are replaced by newer ones while the machine
runs, which makes them data rather than payload. xray looks beside its own
binary unless told otherwise, so every path that starts it says otherwise:
the unit, the supervisor, and the `xray -test` that validates a render before
it is accepted.

**A secret is protected by its directory on Windows.** Mode 0600 means
nothing there, so the installers create `C:\ProgramData\Neutrino\<package>`
with the descriptor `D:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)`, SYSTEM and the
administrators alone, and the vault key, the TLS private keys and the session
secret inherit it. The hub's installer also creates `config` under its folder
with the same descriptor, so the vault is protected from the first write. The
client's folder holds the overlay daemons' state, NetBird's private key among
it, and has the same descriptor. The rule covers the whole tree: every folder
and file under the folder carries only what it inherits from it. A descriptor
set on a folder does not reach what already stands under it, so the client's
installer resets each access list under its folder on every install, upgrade
and repair.

**An installer on Windows keeps only a folder of its own.**
`C:\ProgramData` lets every account make a folder, and the account that made
one can change its access list, and keep files open in it, after its owner
changes. An account that may write to an empty folder can also turn it into a
link, through a handle it opened before the folder's access list was set. So
each installer keeps its own `<package>` folder only when SYSTEM or the
administrators own it, it is no link, and its access list gives every other
account reading at most, which is what each version since 0.5.0 left on it.
`C:\ProgramData\Neutrino` is kept on the same terms. It is also kept with
the grants `C:\ProgramData` gives the Users group on a folder made under it,
adding entries and writing attributes, when it holds a data folder that is
kept: a version before 0.7.6 left it so, and a folder holding an entry no
other account can remove cannot be made a link. Each installer checks both
folders before it creates anything there. A folder it keeps has its access
list set again: SYSTEM and the administrators, with the Users group reading
`C:\ProgramData\Neutrino` alone. Anything else at the name, a link, a file,
another account's folder or a folder whose access list lets another account
change it, is renamed beside itself to `<name>.set_aside_<id>` without being
entered, and the installer creates the folder with its access list in the
same call. What is set aside keeps its content and its owner, and a later
install leaves it as it is. The hub's and
the agent's installers leave what stands under a folder they keep, since the
agent sets access lists of its own under `state`. The client's installer goes
through its tree at every install, upgrade and repair: an entry SYSTEM or the
administrators own has its access list reset, and every other entry, each
link among them, is set aside the same way. A junction that relocates
`C:\ProgramData\Neutrino` or a package's folder is not supported and is set
aside at install: an installer that followed it would write its folders and
their secrets wherever the link points, and it does not tell a link an
administrator made from one another account planted.

A name that cannot be freed, as when another account holds a file open under
it, ends the install in an error before the installer writes anything under
that name, and so does an access list that cannot be set.
Each package, the hub's, the agent's and the client's, removes the earlier
version inside its own transaction, so that failed install puts the earlier
version back with its services running. The agent's removal of an earlier
RustDesk runs after the earlier version's removal in that transaction. It
runs upstream's own uninstaller, which the transaction does not record, so a
failed agent install puts the earlier agent back without that RustDesk.

On macOS the postinstall creates `config` and `state` owned by root:wheel
with mode 0700, and the `chmod 0600` on each secret holds as on Linux. The agent's `state` alone is mode 755, so every account reaches
`vscode/`, `vs_codium/`, `code_server/`, `cloudcli/`, `codeg/`, `dsh/`, `kimi_code/`, `openidea/`, `siyuan/` and each command line program's directory under it.

## /var/log/neutrino: what happened

`hub/setup.log` holds the run of `nhub setup` that wrote it. Each run
truncates it, so its length is one setup rather than every setup this box
has had.

On Linux everything else logs to its unit's journal, where journald bounds it
by its own configuration. xray's access log is switched off in the rendered
config, its error log takes the console, and dnsmasq takes the console with
`log-facility=-`. The panel's DNS page reads dnsmasq's journal with
`journalctl --after-cursor`.

On macOS and Windows no journal exists. Each package's log directory holds one
file per process, `<name>.log`, rotated by size: for the hub one per child of
the supervising service, and `nhub` and the panel read the tail of that file
where Linux reads the unit's journal ([architecture.md](architecture.md)).
dnsmasq does not run there, so there is no DNS log. NetBird's own console
output goes to `netbird_console.log`; `netbird.log` is the file the hub's
start line names and the one `journal("netbird")` reads. The agent writes
`agent.log` and the client `client.log`.

## /run/neutrino: what is true until the next boot

```
/run/neutrino/
    hub/
        login_lockout.json  the panel's login lockout
        panel_port          the panel's HTTP port and nothing else, mode
                            0644, written at setup, at a change on the
                            Settings page and at each start of the panel
        wpa_supplicant/     one control socket per radio the hub drives
        netbird/            0700, root's own: netbird.sock, the hub's
                            NetBird daemon, which opens its own socket to
                            every account
        tailscaled.sock     the hub's tailscaled, Linux and macOS
        transport/          the transport's run directory, 0700, its own:
                            transport.sock, the local channel
        outside_sandbox/    0700, the output and errors of each command
                            the panel runs outside its sandbox, each file
                            deleted when its command ends
    agent/
        agent.sock          the root-only control socket
        transport.sock      the agent's local channel to its transport
    client/
        daemon.sock         the client daemon's socket, open to local users
        netbird/            0700, root's own: netbird.sock, the client's
                            NetBird daemon, which opens its own socket to
                            every account, while it runs
        tailscaled.sock     the client's tailscaled, while it runs
```

The lockout is on tmpfs deliberately: a reboot clearing it is part of the
design, and `nhub unlock` deletes the same file without one. The supplicant
sockets have their own directory rather than `/run/wpa_supplicant`, which is
where the machine's own supplicant puts its sockets; two of them in one
directory is a collision that shows up as whichever started second failing
to bind. On Windows the same things are named pipes: `neutrino_agent`,
`neutrino_hub_transport`, `neutrino_agent_transport`,
`neutrino_client_daemon`, `neutrino_client_netbird`, `neutrino_client_<user>`
and `neutrino_client_transport_<user>`, and the hub's and the client's
tailscaled `ProtectedPrefix\Administrators\Neutrino\tailscaled_hub` and
`ProtectedPrefix\Administrators\Neutrino\tailscaled_client`; the hub's
NetBird daemon answers on `tcp://127.0.0.1:41732`, and the client's on the
pipe `neutrino_client_netbird`, which NetBird creates under
`ProtectedPrefix\Administrators\` with a descriptor that lets any local
account open it and run NetBird's unauthenticated commands
([privilege.md](privilege.md), "The client daemon is the client's one
privileged part").

`hub/panel_port` is readable by every local account. The application entry
`Neutrino Hub` runs as the person who opened it and probes the panel at that
port ([privilege.md](privilege.md), "The application entry elevates once").
The file exists on every system, at `/var/run/neutrino/hub/panel_port` on
macOS and at `C:\ProgramData\Neutrino\hub\run\panel_port` on Windows, where
its access list grants the Users group read beside SYSTEM and the
administrators. No backup carries it, and the panel writes it again from
`web/settings.json` at its next start.
