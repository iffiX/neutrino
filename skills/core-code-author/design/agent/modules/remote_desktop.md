# The Remote desktop module

The `remote_desktop` module is one of the two modules the agent's package
carries ([agent.md](../../agent.md), "The kinds of module").
It holds one switch, off on a new machine. It is the one
place a desktop share is decided: the hub writes it, the state carries it,
and the agent makes it true and keeps it true across a restart of the
machine. `nagent rdp start` and `nagent rdp stop` are gone, from the command
line and from the control socket. The agent's code is
`modules/remote_desktop/`, with its config, constants and runner, one
applier per system, and `rdp/` under it, `modules/remote_desktop/rdp/`,
which reads who is at the screen and, through its `rustdesk.py`, writes
RustDesk's settings files.

## The desktop is the hub's order

With the switch on, the agent takes the machine's RustDesk over and runs its
own copy, the one in its package (the platform table's "RustDesk" row,
[agent.md](../../agent.md), "The platform layer"), under RustDesk's own
service names:

1. It stops RustDesk's service and session jobs and kills every RustDesk
   host on the machine whose program is not its copy. A process started with
   `--connect` is a viewer a person may be using and is left alone.
1. It records what it registers in `remote_desktop/registered.json` under
   the state root.
1. It writes the settings files with the host stopped: the options of the
   table below into the service's `RustDesk2.toml`, and the seat password as
   `password = '<p>'` in the service's own `RustDesk.toml`, since
   `--password` from a copy outside the standard place sets nothing. On Linux
   and macOS that file also gets an id and a key pair when it holds none,
   whoever is at the screen. The options also go into the `RustDesk2.toml` of
   every account that can come to the screen. The agent writes no password
   into an account's `RustDesk.toml`. Every file it writes is copied to
   `kept/` before its first write and put back when the switch goes off.
1. It registers and starts its copy under RustDesk's names, as the
   platform table's "RustDesk" row says for each system, so the system's own
   service manager brings the host back after a restart and at each login.
   On Linux it also links `/usr/lib/rustdesk/libdrmtap.so.0` to its copy's
   `lib/libdrmtap.so.0` when nothing is at that path, and the switch off
   removes that link.

| Option | Value | Reason |
| --- | --- | --- |
| `direct-server`, `direct-access-port` | `Y`, `21118` | A peer connects straight to the host on that port, with no server between. |
| `whitelist` | `127.0.0.1,::1` | The agent's forward dials 21118 on the machine's loopback. A connection from any other address is closed before the seat password is asked, so a seat password a removed client kept opens nothing from the LAN. |
| `custom-rendezvous-server`, `relay-server` | `127.0.0.1` | An empty value means upstream's public server. |
| `allow-auto-update` | `N` | The agent's package carries the copy. |
| `verification-method`, `approve-mode` | `use-permanent-password`, `password` | The seat password alone admits a peer, with nobody at the screen to accept it. |
| `enable-file-transfer` | `Y` | A peer copies files, and the clipboard stays on by RustDesk's own default. |
| `enable-tunnel`, `enable-audio`, `enable-terminal`, `enable-remote-restart` | `N` | The hub publishes the screen, the input, the clipboard and files. A port tunnel, a shell or a restart of the machine through RustDesk would reach past what a client's permission names. |
| `allow-drm-capture` | `Y` | On Linux RustDesk reads the screen from the kernel's display; on Windows and macOS nothing reads it. |

**RustDesk reads a Linux screen from the kernel.** RustDesk 1.5.5 reads what
the display shows through the kernel's display driver, from its root service,
and hands each frame to the session's host. A Wayland session then shows a
peer its desktop with nobody at the screen granting anything, and a display
manager's greeter is shared as well, so a peer signs in through it. The root
service loads the library that does this, `libdrmtap.so.0`, from
`/usr/lib/rustdesk/` alone. The agent's package carries it inside its own
prefix and links it there at the switch on, because upstream's own package
installs the same file at that path and two packages cannot own one file. A
file a person's own RustDesk put there stays, and RustDesk loads that one.
Without the library RustDesk asks through the desktop portal: the person at a
Wayland screen has to allow the capture once, and a Wayland greeter shows a
peer nothing.

**A session's host takes the service's settings or sends its own.** On Linux
and macOS RustDesk's service starts a second process, the session's host, as
the account that holds the machine's active session. That account is a person
at the screen, a display manager's greeter, or on Linux, with nobody at the
screen, an account signed in over SSH. Before the session's host dials anything
it asks the service for the service's settings. It takes them, password
included, when the service's `RustDesk.toml` holds an id and a key pair.
Otherwise it keeps its own file, and no options there mean upstream's public
server. It then sends its settings to the service, which writes them over its
own files, options and password included.

So the agent writes an id and a key pair into that file before the first start.
The id is nine random digits and the key pair is an Ed25519 pair
(`rdp/ed25519.py`). An id and a key pair already there stay. Any account that
arrives after the switch then takes the loopback from the service, with no
second press and no packet to the public server.

The session's host waits 3 seconds for the service's answer and then goes on
with its own file, so the options are also written ahead for each account that
can come to the screen. Those accounts are each from uid 1000 (501 on a Mac)
with a shell other than `nologin` or `false`, and on Linux each display
manager's greeter: `gdm`, `Debian-gdm`, `gdm-greeter`, `sddm`, `lightdm`,
`greetd`. Both of the account's settings files are copied to `kept/` first,
because a session's host that takes the service's settings writes them over
that account's own. An account is skipped when its home is no folder it owns,
when the path to its settings passes through a symbolic link, and, with a line
in the log, when its home refuses the write. An account made after the switch
went on holds no such file and takes the service's settings alone; at the switch
off its two files are deleted when its `RustDesk2.toml` holds the two servers at
the loopback, and stay otherwise, with the same skips.

| Rule | Reason |
| --- | --- |
| Every read, write and removal of a settings file under a home, the seat's and every other account's, runs as the home's account through the platform's step-down: the copy to `kept/` is read as the account, a file is written whole beside its place and renamed in as the account with the mode it had, 644 when it is new, and put back at the switch off as the account. A file under no home of the machine's any more is not put back. Root's own two files are written by root. | The account can put a link where root would write, and as the account the write reaches only what the account reaches itself ([../../privilege.md](../../general/privilege.md), "The agent touches an account's files as that account"). |
| On a Wayland seat whose screen RustDesk does not read from the kernel, the account's `RustDesk2.toml`, where RustDesk stores the screen permission, is read as the account; root's is read through no link and waiting on no pipe. | The seat's attention is read every 15 seconds, and a pipe at that path would stop the agent. |

While the switch is on, the agent reads the service's two settings files when
it starts, before any host starts, and at each report, on Linux, macOS and
Windows alike. When `RustDesk2.toml` no longer holds every option of the table
with its value, or `RustDesk.toml` holds another password, or on Linux and
macOS no longer holds an id and a key pair, the agent stops the host, writes
both files and starts the host. A person at the machine who opens 21118 to
the LAN in RustDesk's own window is undone at the next report. A file of no
bytes is RustDesk in the middle of a write and is read again at the next look.
While the files hold all of it, the check is two file reads.

RustDesk stores the password sealed: `00`, then base64 of the format byte 1,
a 24-byte nonce and the secretbox ciphertext. The key is the machine id, cut
or padded with zeros to 32 bytes, and the agent opens the value with it to
compare.

**A person's RustDesk is a conflict** ([../../agent.md](../../agent.md), "A
conflicting copy"). The agent reports a RustDesk the person installed on the
module's row as `conflict {name: RustDesk, version, source}`, and never its
own copy: on Linux a package that owns `/usr/bin/rustdesk`,
`/usr/lib/rustdesk/rustdesk` or `/usr/share/rustdesk/rustdesk` (`package`),
on Windows `RustDesk` in `Program Files` (`app`), on macOS
`/Applications/RustDesk.app` (`app`); the version is the package's, the
uninstall entry's or the file's, or the app's `Info.plist`. While it stands
the agent plans nothing for the module, and the switch, its apply and
**Reset seat password** are disabled with the reason
`ui.modules.conflict_first`. **Remove the conflicting install** on the tab
removes that copy the way it came, after which the switch runs the agent's
copy; nothing of the person's is kept aside or given back.

| | Linux | Windows | macOS |
| --- | --- | --- | --- |
| The removal | the package through the system's package manager | the copy's uninstaller from its uninstall entry, else `rustdesk.exe --uninstall`, waited for up to 120 seconds; then its processes ended, its folder, its Start menu and desktop shortcuts and its uninstall entry deleted | the LaunchAgents and LaunchDaemons whose program is the person's app booted out and deleted, never the agent's; its processes ended; the bundle deleted |

With the switch off, the agent's copy does not run: it stops and removes what
`registered.json` names, kills every host of its copy, and puts back the
settings files `kept/` holds. No RustDesk process of the
agent's and no registration of the agent's is left. A person's own RustDesk
files are never changed or deleted. `nagent service uninstall` turns the
switch off first. A machine that leaves the hub cuts its share off at once
the same way, whatever the switch said: on `nagent leave`, and when a
`binding_unknown` refusal ends the binding because the device was removed on
the Agents page ([agent.md](../../agent.md), "What a refusal means to the
agent").

A failed step reports the module `failed` with `rdp_takeover_failed {step,
detail}` on the way on, or `rdp_restore_failed {step, detail}` on the way
off; the same press again tries it again ([agent.md](../../agent.md), "A
retry is the same press again").

**The seat password is the hub's.** A machine whose switch is on is given
one, generated once and sealed under the vault's data key in that device's
`rdp.json`. It is delivered in the `desktop` section of the state. The agent
writes it into RustDesk's settings whenever it changed and keeps it in a
root-only file so it knows what it already set. It enters neither the
agent's store nor any report.

The panel shows it on the Credentials page, masked until **Reveal**, beside
**Copy** and **Rotate** ([../../ui_behavior.md](../../ui/ui_behavior.md), "The
Credentials page"); the machine page's Remote desktop tab offers **Reset
seat password**, which generates a new one and disconnects every viewer, as
**Rotate** does. The hub also generates a new one for each machine whose
desktop a client could open and no longer can: the client is removed or
switched off, or its permission, its own or the default it follows, loses
`rdp` or that machine. Such a client may have read the old password, and the
new one reaches the machine with its next state. A client that presses
**Connect** sends a `service` frame, the hub unseals the password for that
one reply, and the viewer is spawned with it.

**What leaves the machine.** With the rendezvous and relay servers on the
loopback the host sends nothing to RustDesk's servers. One thing remains
that no option of RustDesk 1.5.5 turns off: when its server starts on a
machine with a global IPv6 address, it asks four public STUN servers
(`stun.cloudflare.com`, `stun.l.google.com`, `stun.antisip.com`,
`stun.nextcloud.com`) for that address, and on every machine it looks their
names up. The request carries no id and registers nothing.

The module reads `running` while the agent's RustDesk service runs under
RustDesk's names, whether anybody sits at the screen or not, so a headless
machine with the switch on reads `running`; `stopped` while the switch is
off and none of the agent's RustDesk processes runs.

**A share is declared only once it listens.** RustDesk's root service holds
no port of its own; it spawns a second process into the session of whoever
is logged in at the seat, and that process is what listens. The agent reads
the system's socket table, as the platform table's "Seat" row does, for its
copy listening on 21118; it opens no connection to the host. So a machine
with nobody logged in has nothing listening, which `rdp_nobody_seated`
refuses in front of. A display manager's greeter is a seat like a person's
session while RustDesk reads the screen from the kernel, that is while a
file is at `/usr/lib/rustdesk/libdrmtap.so.0`; without one, a greeter reads
`rdp_nobody_seated`, and a Wayland session that has not granted screen
capture reports `rdp_screen_not_allowed` instead of a desktop nobody can
see. An account signed in over SSH on a machine with nobody at the screen also
starts that process, so the share listens with `rdp_nobody_seated` until that
session ends. Whose desktop a peer sees is whoever sits at the screen; the
report's `account` names them and decides nothing.

**An upgrade replaces the copy under a running host.** The package lays
the new copy over the old one while the host registered under RustDesk's
names keeps running the old program, which then fails to start its session
host from a file that is gone. So the agent, when it starts with the switch
on, compares the copy's running processes with the copy on disk and, when
one runs an older program, stops the host and starts it again under the
same registration and settings. On Linux that is the file each process
runs; on macOS, when each started against when the copy was written; on
Windows, the image each process really runs, read with
`QueryFullProcessImageName`: Windows Installer moves an executable in use
into `C:\Config.Msi` and gives the new one the build's own time, while
`Win32_Process` still names the old path, so neither the path WMI reports
nor a time tells a replaced host apart. This is not an apply of the state.

**A share made by the old command is kept.** An agent of a version that had
`nagent rdp start` recorded a share in its store. The package that upgrades
it takes away the RustDesk the old package installed at the system's
standard place, so the agent, when it starts and finds that record, takes
the machine's RustDesk over with its own copy as the switch's way on does,
and until the first state that names `remote_desktop` it keeps that share
running and reports it.
A share the agent runs for that record is declared with `origin`
`command`. A hub that receives `desktop.is_shared` true with `origin`
`command` from a device with no `remote_desktop.json` writes the switch on
for it, so an upgrade closes no share; a share declared with `origin`
`switch` is never adopted. A leave or a removal ends the record with the
share.

The declaration is the `desktop` section of every report,
`{is_shared, origin, account, share_id, port, attention, connected_count}`,
`origin` being `switch` for a share the switch made, `command` for one an
old command's record keeps running, and empty while nothing is shared. The hub
pairs it with the device's address, chosen for the caller's network
([protocol.md](../../protocol.md), "Devices on the channel"), and keeps it in
memory alone. It dies when the machine stops sharing, stops reporting, or the
hub restarts, and the next report from a machine still sharing puts it back.

The module also detects a person's own AnyDesk or TeamViewer, which is a
detection of this module and no module of its own: the commands that find
each program are the module's constants, under `REMOTE_DESKTOP_`. The agent
detects what is there, brings a stopped daemon up, reads the id a peer
connects to and sets the unattended password when the Remote desktop tab asks, as the
seated account for AnyDesk and as root for TeamViewer, because that is where
each keeps its configuration.

## On a Mac

On a Mac the connections land in the `RustDesk --server` job of the signed-in
session (the LaunchAgent `com.carriez.RustDesk_server`), not in the root
service alone. That job takes its configuration from the root service once,
when it starts, and from then on pushes what it holds in memory back to the
service whenever that changes, so a file written under a running job is
overwritten within a second. So the host configures a Mac by booting out
the job and then the service, writing both copies, and bootstrapping the
service and then the job. The two plists keep upstream's labels, under
which the root helper answers the session's host; under a label of the
agent's own the host logs that it cannot reach `ipc_service`. The session
plist's `KeepAlive` is true, so the host comes back after macOS quits and
reopens it for the Screen Recording grant, and launchd starts both at boot
and at each login from `/Library/LaunchDaemons` and `/Library/LaunchAgents`,
the only folders it reads. launchd also loads the session job at the login
window, as root. The switch off boots the job out of each session its copy
runs in, because `KeepAlive` starts a job that is only ended. The share is
declared only once the direct port listens, as everywhere.

A Mac shows a peer nothing until RustDesk holds both screen recording and
accessibility, which only somebody at that Mac grants, and the privacy
database that records them is closed to root, so the seat does not read it:
its attention is empty. Instead, the switch turning on puts a dialog on that
Mac's screen, in the signed-in session through `step-down`
([agent.md](../../agent.md), "Acting for an account"), naming the two
permissions, and opens the Screen Recording pane of the system settings;
RustDesk is started whether or not the person has granted them yet. The hub's
`rdp` entry carries the machine's `platform_os`, and a client shows a
standing hint under a Mac's entry ([client.md](../../client.md)).
