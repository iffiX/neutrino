# Privilege

The panel runs as root, and what is narrowed is what root may reach for rather
than who it runs as. This page says why, and what may not be changed without
re-doing the reasoning.

## Why root, and not a service account

The panel writes nftables rules, drives systemd, edits a dozen files under
`/etc`, installs packages, and sweeps the LAN with raw sockets. Measured across
the tree: 43 `systemctl` calls, 46 writes under `/etc`, 14 package-manager
invocations, 4 user and ownership changes, 3 `nft`, 3 `ip route`/`ip rule`.

Every one of those is what somebody bought the appliance to do. There is no
subset that leaves a useful panel behind.

## Why not run unprivileged and sudo each command

This looks like least privilege and is not. Three reasons, in order of how much
they cost:

**A sudo password would have to be stored.** The panel is a boot-time service —
routing and the proxy have to come back on their own after a reboot — so the
password cannot be typed. It lives on disk, readable by the panel. Anything
that compromises the panel then reads it and becomes root. Compared with
running as root, the isolation gained is zero and there is now a credential to
steal.

**A NOPASSWD sudoers entry is root by another name.** `sudo systemctl` alone is
enough: link a unit file, start it, and you are root. The 46 writes under
`/etc` would need something like `sudo tee`, which is arbitrary file write. An
entry broad enough to cover the real call sites reduces to
`ALL=(ALL) NOPASSWD: ALL`.

**It would not stop the attacks it appears to stop.** The path traversal fixed
in `neutrino_hub/web/routers/hub/setting.py` unpacked an archive as root. Under
sudo-per-command, the unpack still runs with whatever privilege it needs, so
the traversal still lands.

## What is narrowed

In `services/neutrino_hub_web.service`. Each was tested under the exact property
set before being added.

| Setting | Stops |
| --- | --- |
| `NoNewPrivileges=yes` | Any step up from root's own privileges, including setuid binaries |
| `RestrictSUIDSGID=yes` | Creating setuid or setgid files as a foothold |
| `RestrictAddressFamilies=` | Every socket family except the five actually used |
| `RestrictRealtime=yes` | Realtime scheduling, a denial-of-service lever |
| `LockPersonality=yes` | Switching execution domain to dodge seccomp |
| `ProtectClock=yes` | Moving the system clock |
| `SystemCallArchitectures=native` | Reaching syscalls through a foreign ABI |

The five address families, and what needs each: `AF_NETLINK` for `nft` and
`ip`, `AF_PACKET` for the `arp-scan` sweep, `AF_UNIX` to reach systemd and
podman, `AF_INET`/`AF_INET6` for the panel itself and SSH to devices.

## What is deliberately absent

Not oversights. Each breaks something the panel does, and the unit file carries
the same list so nobody adds one back without reading this.

| Setting | What it would break |
| --- | --- |
| `ProtectSystem` | Installing binaries into `/usr/local/bin`; writing a dozen files under `/etc` |
| `ProtectHome` | `config/` still lives in the checkout under a home directory |
| `ProtectKernelTunables` | Setting `net.ipv4.ip_forward` |
| `RestrictNamespaces`, `ProtectControlGroups`, `PrivateDevices` | podman |

`ProtectSystem=strict` with an explicit `ReadWritePaths` is the one worth
having — it would have contained that path traversal — and it needs package
installation moved out of this process first. That is the next step whenever
privilege comes up again, not another sudo scheme.

## Installing software happens outside the sandbox

The narrowing above has a cost that only shows up on an install, and it is not
the one it looks like. Under `NoNewPrivileges` systemd installs the seccomp
filters the other directives need, and the effective capability set loses
`CAP_SETUID`. Measured on Debian 12: `NoNewPrivileges` **plus any one** of the
others is enough, and without `NoNewPrivileges` systemd applies no filter at
all — which is why taking it out appears to fix this and is the one thing that
must not be done.

apt is what finds it. It drops to the `_apt` account to fetch, cannot, and
every download dies:

```text
E: seteuid 42 failed - seteuid (1: Operation not permitted)
E: Method http has died unexpectedly!
```

Measured as netbird and podman both failing to install from the panel
while the same installs from a shell succeeded. A vendor's installer piped to
`sh` hits the same wall one level further down, where no flag of ours reaches
its package manager at all.

So an install is handed to systemd rather than run here: `system/sandbox.py`
wraps the command in a transient unit, which has its own properties and none
of this one's. The panel keeps every directive, apt keeps its own sandbox, and
what changed is where the install runs.

**Anything that installs software goes through it.** The package controller
does for every family — dnf and pacman do not drop privileges the way apt
does, but one rule beats three — and so does any vendor script that runs a
package manager of its own. A working copy started from a shell is not inside
a unit and gets the command unchanged.

systemd writes the command's output and errors to two files under
`/run/neutrino/hub/outside_sandbox/`, and `systemd-run --wait` exits with the
command's exit code. The panel reads the files when the unit has ended, then
deletes them. The apply of a restore writes both to one file, which the panel
reads while the unit runs and streams to the page line by line.

`systemd-run` gets no `--pipe` on any distribution. On Rocky 9 with SELinux
enforcing, systemd rejected the panel's pipes, and every install from the panel
failed with `Failed to start transient service unit: Connection reset by
peer`.

## Stepping down uses runuser, never sudo

The panel is already root, so reaching a service account is a step down.
`sudo` refuses to run at all under `NoNewPrivileges`:

```text
sudo: The "no new privileges" flag is set, which prevents sudo from running as root.
```

Use `runuser -u <account> -- <command>`, as the hub's `platforms/linux.py` does. A
`sudo` appearing anywhere in the hub's own code is a bug; `sudo` in
`modules/devices/` is different — that runs on a managed device, not here.

## On macOS and Windows

The hub runs as the root LaunchDaemon `com.neutrino.hub` on macOS and as the
SYSTEM service `neutrino_hub` on Windows, as the agent does. Everything above
about the unit is Linux's:

- No unit narrows the process and no sandbox exists, so `system/sandbox.py`
  runs its command directly.
- Nothing steps down. `runuser` is Linux's, and the hub runs nothing as
  another account there.
- xray runs as a child of the supervising service
  ([architecture.md](architecture.md)), with no `xray` account and no
  capabilities.
- The elevation check is `is_elevated()` of the hub's platform layer: euid 0
  on Linux and macOS, `IsUserAnAdmin` on Windows. No code calls
  `os.geteuid` itself.
- The launchd jobs of the hub and the agent carry `LANG=en_US.UTF-8`.
  launchd starts a job with no locale, under which Python decodes a
  command's output as ASCII and the first curly quote in it is an error.
- A secret file is protected by the ACL or the mode of its directory
  ([files.md](files.md), "One Neutrino tree on macOS and Windows").

`sudo` stays out of the hub's code there too.

## The application entry elevates once

Every hub package installs one entry named `Neutrino Hub`: the Start menu
shortcut on Windows, `/Applications/Neutrino Hub.app` on macOS, a bundle
holding a script and nothing else, and the desktop entry
`neutrino-hub.desktop` on Linux. Opening it runs these steps:

1. When the panel of a set-up box already answers on loopback, its session
   route `GET /api/hub/auth/session` answering on the HTTP port, nothing is
   asked. Otherwise one elevated step starts the hub's service when it is
   not running and hands back the address to open, with the setup token
   while the box is not set up; it does nothing else. Windows asks through
   UAC, macOS through the administrator prompt of `do shell script`, Linux
   through `pkexec`. A declined prompt opens nothing and says the service
   was not started.
1. The person's own session opens the default browser on
   `http://127.0.0.1:<http-port>/`, and on `http://localhost:<http-port>/`
   on macOS, with the setup token while the box is not set up.

The person's session reads the HTTP port from `panel_port` under the runtime
root ([files.md](files.md)). The file holds the port and nothing else, and
every local account reads it. `web/settings.json` holds the password hash and
stays readable by root alone. With `panel_port` missing or unreadable, the
session probes the default port.

The browser opens as the person who clicked, never as root, and everything
the page then does goes through the service's own authentication.

`nhub open` runs the same steps from a terminal, and skips the first when
it has no privilege to start the service. Before setup the address shows
the wizard; after it, the panel. The service's reply to `/` follows the
box's state, so there is one address to remember.

## The panel never stores this machine's sudo password

It does not need one: it is root already. The sudo passwords the panel does
hold belong to **managed devices**, are entered per device, and are used only
over SSH to those devices. Never add a prompt for the local one — it would be
a credential with nothing to spend it on and somewhere to leak from.

## A password on a managed machine's command line

The agent's file share sets an account's password on the machine it
manages. On Windows the password reaches the agent's PowerShell host in a
request on the host's standard input, and never a command line. On macOS
`sysadminctl` and `dscl -passwd` take a password only as an argument, so
while `dscl -passwd` runs the share account's password is in the process
list, where any local account can read it. The account can do nothing but
reach the shares: it has no shell and no home, and the fence limits who
reaches the server.

## VS Code runs as the account it serves

The agent's VS Code module starts each server as the account it names,
never as root, so a browser that holds the token gets that account's files
and nothing more. Its token file belongs to that account, mode 0600 on Linux
and macOS, and on Windows is readable by the account, SYSTEM and the
administrators alone.

On Windows the account's password is needed to start it: the hub unseals the
login it keeps in its vault and sends it inside the device's desired state,
as it sends Gitea's secrets. The agent keeps its copy of that state in its
data directory, which only SYSTEM and the administrators can open, and
passes the password to its PowerShell host on standard input to register
the task.
Windows keeps the password with the task from then on.

CloudCLI runs the same way, as the account it serves and never as root
([agent/modules/cloudcli.md](../agent/modules/cloudcli.md)).

The machine's AI tools go further: cc-switch and every read, write and
removal in the account's home run as the account, because an account can
point a file of its home at a file only root reads
([agent/ai_tools.md](../agent/ai_tools.md)). The one file the agent
hands cc-switch, `payload` under the account's `neutrino/agent/ai_tools/`,
is written and removed as the account too. On Windows the login an
account was switched with stays in the agent's state, which SYSTEM and the
administrators alone open, until the account is switched back. No
`nagent` verb runs as an account.

## The agent touches an account's files as that account

Every read, write, `chmod`, `chown`, rename and removal the agent makes in a
place an account can write, its home and every folder it owns, runs as that
account, never as root or SYSTEM, and a file the account must not change
lives in a folder root or SYSTEM owns. An account can put a link or a
junction where the agent reads or writes, and can change it between a check
of the path and the write; run as the account, the work reaches only what
the account could reach itself. How the agent becomes the account on each
system, and the file share's grants on Windows as the one exception, are in
[agent.md](../agent.md), "Acting for an account". The machine's AI
tools above are one case of this rule.

## The relay's ssh runs as root and opens no session

The relay's `ssh` is a root process: the unit `neutrino_hub_relay.service` on
Linux, and a child of the root or SYSTEM service on macOS and Windows. It
reads a key file that only root reads, under the state root
([files.md](files.md)), and it dials one server the person named.

| Rule | Reason |
| --- | --- |
| The start line is rendered from `config/overlay/relay.json`, and a `host` or `account` that is empty, holds whitespace or starts with `-`, or an `account` that holds `@`, is refused before it is stored. | Either value reaches a root command line, where a leading `-` is read as an option. |
| The line carries `-N`, `-T`, `BatchMode=yes` and `IdentitiesOnly=yes`. | The process opens no session, allocates no terminal, asks no question, and offers the one key it was given. |
| The key file holds the key without its passphrase, mode 0600, and is deleted when the relay stops. | `BatchMode` cannot type a passphrase, and the vault keeps the sealed copy. |

On the server, the key is limited by the `authorized_keys` options the
person sets, `restrict,port-forwarding,permitlisten=` the public port, so the
key opens that one listener and nothing else
([network.md](../hub_components/network.md), "The VPS is the person's").

## The transport holds the agent port, and is not root

The hub's agent port belongs to `neutrino_transport`, the Go process of
`transport/` ([transport.md](../transport.md)). It
holds the hub's static key and every session, and decides nothing: every
permission, ticket, token and secret stays with the hub's Python, which the
transport asks over the local channel.

| Rule | Reason |
| --- | --- |
| On Linux the transport is its own unit, `neutrino_hub_transport.service`, run as the system account `neutrino_transport`, with `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `PrivateTmp=yes`, `ReadWritePaths=` its key directory, its state directory and its run directory alone, and no capability but `CAP_NET_BIND_SERVICE`, for an agent port under 1024. | The process every stranger's bytes reach first holds no root, so a fault in its parsing of a knock or a frame gains an account that can write three directories. |
| The transport generates its static key and keeps it in `/etc/neutrino/hub/transport/`, mode 0700, its own, the one directory of the configuration the hub's Python does not write; the directories above it let the account pass and read nothing else. It writes the public half beside the private half. The hub's Python reads the public half, and opens the private half only to seal it into a backup and to put it back at a restore ([transport.md](../transport.md), "The hub's static key"). | The panel's Python, which is root and serves the panel, never uses the private half, so a fault in a route cannot sign as the hub, and a backup of the configuration still keeps the hub's identity. |
| The local channel's socket is the transport's, mode 0600 under a 0700 directory of its account; root reaches it as root reaches any file, and every connection opens with the secret the transport reads at its start ([transport.md](../transport.md), "The local channel"). | The kernel turns every other account away before a line is read, and the secret turns away a process that reaches the socket by some other path. |
| On macOS and Windows, where the hub's one service supervises every daemon, the transport is that service's child, and it runs with the service's account, root or SYSTEM, as every other daemon there does ([architecture.md](architecture.md), "One service supervises the daemons on macOS and Windows"). | Those systems have no unit to narrow a child, and the supervisor starts every daemon the same way. |
| On a managed machine the agent starts its transport as its child, with the agent's own account, root or SYSTEM; its socket is the agent's run directory's, 0600 under 0700. The SSH server's instances run as their accounts ([agent/modules/ssh_server.md](../agent/modules/ssh_server.md)). | The agent's binding file, which the transport's static key and token are read from, is root's, and a shell or a file of an account is that account's alone. |
| On a person's computer the client's resident starts its transport as its child, with the person's own account, and a phone app runs it inside the app. | A client is never root. |

## The client daemon is the client's one privileged part

The client runs as the person: a tray and a window, its resident, and its
transport, all in the person's own session, never as root. One part of the
client is privileged, the client daemon ([client.md](../client.md), "The
client daemon"): the unit `neutrino_client_daemon.service` run as root on
Linux, the LaunchDaemon `com.neutrino.client.daemon` run as root on macOS,
and the SYSTEM service `NeutrinoClientDaemon` on Windows. It changes the
machine for the client that holds it: it runs easytier-core and, on
Windows, tailscaled and tun2socks; it drives the client's NetBird; and on
Linux it mounts a share. Every other privileged step the client takes while
it runs is one of its requests. One step stays outside it: an **Update** on
Linux hands the package to the system's package tool under `pkexec`
([client.md](../client.md), "The Settings page").

The daemon answers one JSON request per connection on a socket every local
account may open, mode 0666 on Linux and macOS and a named pipe on Windows
([files.md](files.md)). It trusts nothing in the request about who asks: it
reads the asking account and process from the kernel, by `SO_PEERCRED` on
Linux, `LOCAL_PEERCRED` and `LOCAL_PEERPID` on macOS, and pipe
impersonation with `GetNamedPipeClientProcessId` on Windows.

On Windows a client opens the daemon's pipe with
`SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION`, so the server reads who
called and cannot act as the caller, and sends its request only when the
pipe's owner is SYSTEM or the administrators. While the daemon is stopped
any account can make a pipe of its name, and a request carries the overlay
keys and the files password; no other account can make SYSTEM or the
administrators a pipe's owner. A client of the agent's control pipe opens
and checks it the same way.

| Rule | Reason |
| --- | --- |
| Only `hold` makes a holder, and the daemon keeps the holder's account, its process id and a handle on that process: a pidfd on Linux, a kqueue process event on macOS, a process handle on Windows. The holder frees only when that process ends. | The handle is held open, so a process id the system reuses for another process never passes as the holder. |
| While a holder lives, a `hold` from any other process is refused `client_held`, naming the account, even a process of the same account. | One client holds the machine at a time ([client.md](../client.md), "The hold"), and the first to take it keeps it. |
| `hold` requires the asking process's own program file to be the installed client: `/proc/<pid>/exe` on Linux, `proc_pidpath` on macOS, `QueryFullProcessImageName` on Windows, compared with the installed path as the system compares files. Otherwise it is refused `client_binary_invalid` and holds nothing. A client run from a checkout, where no client is installed, holds nothing and keeps that behaviour. | The socket is open to every account, so the one process the daemon acts for is pinned to the program the package installed, not to a name a request carries. |
| Every verb but `status`, `holder` and `hold` is answered to the holding process alone, by the same account and process id, and is refused `client_not_holder` otherwise. `status` answers anyone with the names of the EasyTier networks the daemon holds, a digest of the console's address and whether it is in secure mode, whether the core runs and whether NetBird is in use; `holder` answers anyone with the holding account. | A request that changes the machine comes from the one client that holds it; the two open verbs let any process learn who holds it and ask to hold it. |

The verbs are bounded at the daemon, not at the caller. A subnet route is
refused when it is not an IPv4 network or is broader than a /8, the default
route among them ([client.md](../client.md), "The subnet routes").
The Linux mount names its server as `127.0.0.1` and never takes a host from
the request, writes the login to a 0600 file of root's own under the
daemon's run directory and deletes it once `mount.cifs` has ended, builds
the option string from fixed parts that end with `nosuid,nodev`, opens the
location from the holder's home one directory at a time with
`O_NOFOLLOW|O_DIRECTORY`, requires it be the holder's own empty directory,
and reads the mount table afterwards to check the share landed on that
directory, unmounting at once when it did not ([client.md](../client.md), "The
mount"). A request carrying a field its verb does not take, a `host` among
them, is refused. The NetBird and EasyTier commands run as root inside the
daemon, so the person's own `netbird` or `easytier-cli` never drives the
client's daemon.

easytier-core runs with no secret on its command line, which every local
account reads in the process list. A manual network's secret is in its file
under the daemon's state directory, and a console's address, its token in
the path, reaches the core in the environment variable `ET_CONFIG_SERVER`
alone, which EasyTier 2.6.4 takes in place of `--config-server` and its
configuration file does not take at all. A process's environment is read by
its own account and root alone, on Linux through `/proc/<pid>/environ` at
0400, and on macOS and Windows likewise. The daemon drops every other `ET_`
variable it inherited, and no log line or state field carries the address,
the daemon's `status` giving a digest of it.

The client's NetBird daemon is reached by root alone where the system
allows it: on Linux and macOS its socket sits in a 0700 directory of
root's, and NetBird's own setup key reaches `netbird up` through a file
only root reads, as Tailscale's auth key does.

| System | The client's NetBird daemon | What another local account can do |
| --- | --- | --- |
| Linux, macOS | A Unix socket in `netbird/`, a 0700 directory root owns ([files.md](files.md)). | Nothing: the directory turns every other account away before the socket is reached. |
| Windows | The pipe `neutrino_client_netbird`. NetBird creates it under `ProtectedPrefix\Administrators\` with a descriptor that lets any account open it, and the unix socket breaks NetBird's identification on Windows while a loopback TCP port carries no identity at all. | Open the pipe and run NetBird's unauthenticated commands: bring it up, bring it down, read its status and its networks. NetBird still refuses, by the caller's token, the changes it gates: enabling its SSH server or root login, disabling SSH authentication, running a remote job, moving metrics off the loopback, and changing the management URL or deregistering while the SSH server is on. |

The Windows pipe is the safest address NetBird 0.78.1 accepts there, and
what it leaves open is a local account turning the person's overlay on or
off, not root and not the person's identity on the network. The EasyTier
core's RPC portal is the same kind of residue: easytier-core always serves
it on `127.0.0.1:15889`, 2.6.4 has no flag to close it or to put it behind
a socket, and its whitelist admits every address on the loopback, so any
local account reaches it and can read a network's secret or change a
network. Closing either needs a change in the upstream program, so both
stand as known exposures until then.

### A program of the same account can reach the client daemon

The client's programs are not signed. The client daemon gives the hold to a
process that runs the installed program file, and answers that process
alone, so a program of another account reaches no verb through a client
that holds the machine. A program of the same account can reach the
daemon. The daemon reads the asking process's id when the connection
opens and reads that process's program file when the request arrives, so a
program that opens its connections and then starts the installed client in
its own process is taken for the client, and what it wrote on those
connections is answered. On macOS the program file is told by the path
`proc_pidpath` names, read after the process has started, and the file at
that path is compared, not the file the process runs. Such a
program can do no more than the client already can for that account, and
gets no root: every mount is `nosuid,nodev` under that account's own home
with that account's uid, every virtual network is the person's own, and
nothing the daemon does steps outside what the person could ask through the
client. A report that one of the person's own programs can drive the
person's own client daemon is treated as a limitation, not a hole, until
the programs are signed.

### A package's scripts delete an account's files as that account

An uninstall removes the person's client bindings and state under their
home. The package's own scripts do this, not the client daemon, and as the
person, never as root or SYSTEM: on Linux through
`runuser` to the account, following no link out of the home, and on Windows
run as the person with any path that holds a link skipped. No client code
removes a file inside a person's home as root, for the reason the agent
follows the same rule ([agent.md](../agent.md), "Acting for an account"): an
account can point a file of its home at a file only root reads.

## Where privilege is allowed to live

Root-requiring calls stay in `neutrino_hub/system/` and in each module's `ops` or `apply`
layer, behind named operations. Renderers never touch the system
([design/general/architecture.md](architecture.md)). Keeping that seam is what
makes a privileged helper possible later; spreading `systemctl` calls through
routers is what would make it impossible.
