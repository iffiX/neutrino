"""What ``-h`` prints at every level of ``nclient``, in English.

Each level's text has one shape: the usage line, one sentence of what it
does, one line per argument, then an example. The texts are keyed by the
words of the command, ``""`` for ``nclient`` itself and ``"ssh config"``
for ``nclient ssh config``.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

CLIENT_HELP = {
    "": """Usage: nclient <command> [arguments]

The Neutrino Client's command line. Every button of the window is one command here.

The program itself
  gui          run the client and its window
  quit         stop the running client

Default
  ssh          log in to a machine with ssh, and the configuration and proxy for other programs

Pages
  hub          hubs: join, leave, open the panel
  app          apps: forward and open
  ai           AI: the gateway this computer's tools point at (not on a phone)
  file         files: mount a machine's shares
  terminal     terminals: sessions on a machine
  rdp          desktops: remote desktop
  settings     settings: the client's own settings
  update       update: check for a newer client and install it

Options
  -h, --help     print this help
  --version      the client's version
  --hub <hub>    which hub a command acts on when several are joined; not needed
                 with one, and with several a command that needs it lists their names

Add -h after any command for its arguments, such as nclient app open -h.""",
    "gui": """Usage: nclient gui [<link>]

Run the client and its window. When it already runs, bring its window to the front.
With a neutrino://enroll/ link, the link is put in the join row.""",
    "quit": """Usage: nclient quit

Stop the running client: close the window, and end every forward and mount.""",
    "ssh": """Usage: nclient ssh <command> [arguments]

Log in to a machine with ssh. The agent carries its own SSH server, which takes
only the key the hub made for you and no password.

  list         the machines with ssh, the accounts each enables and their local addresses
  open         log in to a machine
  config       the ssh configuration for other programs
  proxy        for ProxyCommand; not typed by hand
  jump         hosts outside the hubs, reached through a machine
  forward      ports of a machine or its network, reached on 127.0.0.1

Example: nclient ssh open lab-gpu""",
    "ssh list": """Usage: nclient ssh list

List the machines with ssh: one line per machine, then its enabled accounts,
the first being the default, each followed by its local address for a program
that takes only a host and a port, such as FileZilla. The client forwards it
while it runs. After the address comes the path of the account's key file,
which such a program logs in with.

Example: nclient ssh list
  lab-gpu     iris 127.0.0.1:26017 /home/iris/.ssh/neutrino/lab-gpu_iris
  iris-mac    iris 127.0.0.1:24802 /home/iris/.ssh/neutrino/iris-mac_iris""",
    "ssh open": """Usage: nclient ssh open [<account>@]<machine> [-- <command>]

Log in to a machine. With no account the first enabled one is used; with --
the command alone runs and the command ends with it.

  machine      the machine's name, as the window names it
  account      the account to use, an enabled one
  -- command   run only this command, keeping its input, output and exit code

Example: nclient ssh open lab-gpu
         nclient ssh open lab@lab-gpu -- nvidia-smi""",
    "ssh config": """Usage: nclient ssh config <command>

The client writes one ssh configuration for every machine (~/.ssh/neutrino_config)
and writes it again whenever the machines change. These commands show it, and
decide whether ~/.ssh/config takes it in.

  show         print that configuration
  install      add one Include line to ~/.ssh/config, so ssh, scp and VS Code know <machine>.nt
  uninstall    take that Include line out

Example: nclient ssh config install""",
    "ssh config show": """Usage: nclient ssh config show

Print the path and the text of ~/.ssh/neutrino_config.""",
    "ssh config install": """Usage: nclient ssh config install

Add the line Include ~/.ssh/neutrino_config at the top of ~/.ssh/config, once.
After it ssh lab-gpu.nt, scp, sftp, rsync and VS Code Remote-SSH work directly.""",
    "ssh config uninstall": """Usage: nclient ssh config uninstall

Take the Include line out of ~/.ssh/config. Neutrino's own file stays.""",
    "ssh proxy": """Usage: nclient ssh proxy [<account>@]<machine>[.nt]

For ssh's ProxyCommand: join standard input and output to the account's SSH
server on that machine. The configuration writes
ProxyCommand <nclient> ssh proxy %r@%h, <nclient> the installed program's
full path, so it receives "account@machine.nt": the .nt is taken off; with no account
the first enabled one is used. The client must be running. Rarely typed by hand.

  machine      the machine's name, with or without .nt
  account      an enabled account""",
    "ssh jump": """Usage: nclient ssh jump <command>

Jump hosts: hosts outside the hubs, such as a university's servers, that ssh
reaches through one of your machines. Each is a Host block in
~/.ssh/neutrino_config whose ProxyJump is <machine>.nt, so ssh <name> works
once ~/.ssh/config includes that file.

  list         each jump host, where it reaches and the machine it goes through
  add          add a jump host
  edit         change a jump host
  remove       remove a jump host

Example: nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump list": """Usage: nclient ssh jump list

One line per jump host: its name, [account@]host:port, the machine it goes
through as <machine>.nt, and its key file.""",
    "ssh jump add": """Usage: nclient ssh jump add <name> <host> --via <machine> [--port <port>] [--account <account>] [--key <file>]

Add a jump host. The machine it goes through is reached with its default account.

  name         the name ssh reaches it by; letters, digits, . - _, not ending in .nt
  host         its name or address
  --via        the machine with ssh it goes through, with or without .nt
  --port       its ssh port, 22 when not given
  --account    the account it logs in as; without it ssh uses the one you type, or your own
  --key        its key file; without it ssh uses your usual keys

Example: nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump edit": """Usage: nclient ssh jump edit <name> [--name <name>] [--host <host>] [--port <port>] [--via <machine>] [--account <account>] [--key <file>]

Change a jump host; what is not named stays. An empty --account or --key takes it out.

Example: nclient ssh jump edit gpu1 --port 2222""",
    "ssh jump remove": """Usage: nclient ssh jump remove <name>

Remove a jump host and its block.

Example: nclient ssh jump remove gpu1""",
    "ssh forward": """Usage: nclient ssh forward <command>

Port forwards: a port of a machine, or of a host its network reaches, carried
to 127.0.0.1 on this computer through the machine's SSH server or a jump host.
Each running forward is one ssh process the client starts, and starts again
when it ends. A forward whose machine or jump host is gone stops, and cannot
start until it is back.

  list         each forward, where it reaches, its way and its state
  add          add a forward, stopped
  edit         change a forward
  start        start a forward
  stop         stop a forward
  remove       remove a forward

Example: nclient ssh forward add jupyter 8888 8888 --via lab-server""",
    "ssh forward list": """Usage: nclient ssh forward list

One line per forward: its name, <host>:<port> -> 127.0.0.1:<local port>, the
machine or the jump host it goes through, and its state: running, stopped, or
why it fails.""",
    "ssh forward add": """Usage: nclient ssh forward add <name> <local port> <target port> --via <machine|jump host> [--host <host>] [--account <account>] [--autostart on|off]

Add a forward, stopped.

  name         letters, digits, . - _
  local port   the port on 127.0.0.1, 1024 to 65535
  target port  the port it reaches, 1 to 65535
  --via        a jump host by its name, or a machine with ssh, with or without .nt
  --host       the host it reaches from there; 127.0.0.1, the default, is the machine itself
  --account    the machine's account; its default account when not given
  --autostart  whether it starts when the client starts, off when not given

Example: nclient ssh forward add jupyter 8888 8888 --via lab-server
         nclient ssh forward add grafana 3000 3000 --via login --host 10.8.0.21""",
    "ssh forward edit": """Usage: nclient ssh forward edit <name> [--name <name>] [--local-port <port>] [--host <host>] [--port <port>] [--via <machine|jump host>] [--account <account>] [--autostart on|off]

Change a forward; what is not named stays. A running forward starts again with
the change.

Example: nclient ssh forward edit jupyter --local-port 8889""",
    "ssh forward start": """Usage: nclient ssh forward start <name>

Start a forward. One whose machine or jump host is gone is refused.

Example: nclient ssh forward start jupyter""",
    "ssh forward stop": """Usage: nclient ssh forward stop <name>

Stop a forward: its ssh ends and it is not started again.

Example: nclient ssh forward stop jupyter""",
    "ssh forward remove": """Usage: nclient ssh forward remove <name>

Remove a forward; a running one stops first.

Example: nclient ssh forward remove jupyter""",
    "hub": """Usage: nclient hub <command> [arguments]

The hubs you joined.

  list         each hub's connection and the way it is reached
  join         join a hub with a link
  leave        leave a hub
  open         open the hub's panel in the browser, through a forward
  show         the hub's details: its session, today's usage, its paths, its last test
  set          switch the hub's paths and Use at start
  test         measure each of the hub's paths

Example: nclient hub join "neutrino://…\"""",
    "hub list": """Usage: nclient hub list

One line per hub: its name, its connection, the way it is reached (LAN, NetBird,
EasyTier, SSH relay, own frp server, Direct, SakuraFrp, OpenFrp, ChmlFrp,
Cloudflare) and the round trip.""",
    "hub join": """Usage: nclient hub join <link>

Join a hub with a link the panel made. A link works once, for 30 minutes.

  link         the line the panel's New client link gives""",
    "hub leave": """Usage: nclient hub leave <hub> [--yes]

Leave a hub: end its forwards and mounts, leave its virtual network, and delete
the binding.

  hub          the hub's name, or its number in nclient hub list
  --yes        do not ask""",
    "hub open": """Usage: nclient hub open <hub>

Open this hub's panel in the browser, through the client's forward. This client
needs the panel permission.

  hub          the hub's name, or its number""",
    "hub show": """Usage: nclient hub show <hub>

Print the hub's details: its connection, the live session's path, round trip,
length and bytes, today's usage by feature, each path's address and result in
the last round, and the last test's summary.

  hub          the hub's name, or its number""",
    "hub set": """Usage: nclient hub set <hub> [--path <path>=on|off] [--auto-connect on|off]

Change the switches of the hub's Configure: the paths a round dials, and
Use at start, which uses the hub's virtual network when the client starts.
One path stays on, and one hub at a time has Use at start on.

  hub             the hub's name, or its number
  --path          a path and on or off; repeat it for more paths
  --auto-connect  on or off

Example: nclient hub set home --path ssh_relay=off""",
    "hub test": """Usage: nclient hub test <hub> [--traffic 1|10|100] [--export <file>]

Measure each path of the hub in turn and print the summary table once the test
ends. A hub that is not connected gets a test of whether each path connects.

  hub          the hub's name, or its number
  --traffic    about how many MB each path moves: 1, 10 (the default) or 100
  --export     write the report, which names no address, to this file

Example: nclient hub test home --export report.json""",
    "app": """Usage: nclient app <command> [arguments]

The apps published on the machines. An app has one or more entries (web, port).

  list         each machine's apps, entries and local addresses
  use          use an app: forward each of its entries
  open         open the browser at its web page, once it is in use
  stop         end its forwards
  set          fix an entry's local port

Example: nclient app use gitea""",
    "app list": """Usage: nclient app list

List the apps by machine: name, source, each entry's kind and local address,
and whether it is in use.""",
    "app use": """Usage: nclient app use <app>

Use an app: forward each of its entries and print their local addresses. A web
entry's local address is <app>.<machine>.localhost:<port>, a port entry's is
127.0.0.1:<port>, and the port does not change after it is first given.

  app          the app's name; <machine>/<app> when two machines have one name""",
    "app open": """Usage: nclient app open <app>

Open the browser at the app's first http or https entry. The app must be in
use: nclient app use first.

  app          the app's name; <machine>/<app> when two machines have one name""",
    "app stop": """Usage: nclient app stop <app>

End this app's forwards.

  app          the app's name; <machine>/<app> when two machines have one name""",
    "app set": """Usage: nclient app set <app> --port <entry>=<port>

Fix one entry's local port. The entry names are in nclient app list.

  app                 the app's name
  --port entry=port   one at a time, and it repeats; an empty port goes back to the hub's""",
    "ai": """Usage: nclient ai <command>

Which gateway this computer's AI tools (claude, codex, gemini, opencode) point
at. A phone has no such page.

  show         where they point now
  set          write the hub's gateway into these tools' configuration""",
    "ai show": """Usage: nclient ai show

One line per tool: the gateway address it points at, and whether it is the hub's.""",
    "ai set": """Usage: nclient ai set

Write the hub's AI gateway into this computer's tools. Running it again refreshes them.""",
    "file": """Usage: nclient file <command> [arguments]

The machines' file shares. No password: the client takes it from the hub.

  list         each machine's shares and whether they are mounted here
  mount        mount a share
  unmount      unmount it
  open         open it in the file manager, once it is mounted

Example: nclient file mount lab-gpu""",
    "file list": """Usage: nclient file list

List the shares by machine: the share's name, with its account for a folder
share, where it is mounted here, and whether it is mounted.""",
    "file mount": """Usage: nclient file mount <machine>[/<share>] [--account <account>] [--path <path> | --drive <letter>]

Mount a share. With nothing else given it goes to the default place:
~/remote/<machine>-<share> on Linux and macOS, with -<account> after it for a
folder share, and the first free drive letter on Windows.

  machine/share   the machine's name; the share can be left out when the machine has one
  --account       the account a folder share is mounted as; can be left out when one account can use it
  --path          mount it at this folder (Linux, macOS)
  --drive         mount it as this drive letter (Windows), such as Z:""",
    "file unmount": """Usage: nclient file unmount <machine>[/<share>] [--account <account>]

Unmount it. Name the account with --account when a folder share is mounted
as several.""",
    "file open": """Usage: nclient file open <machine>[/<share>] [--account <account>]

Open a mounted share in the file manager. The share must be mounted: nclient
file mount first.

  machine/share   the machine's name; the share can be left out when the machine has one
  --account       the account a folder share is mounted as; can be left out when one account can use it""",
    "terminal": """Usage: nclient terminal <command> <machine> [arguments]

Terminal sessions on a machine, run as an enabled account, with no password.

  list         the machine's sessions
  open         open a new shell
  attach       attach to a session
  exec         run one command
  set          change whether a session is persistent and shared
  stop         end a session

Example: nclient terminal open lab-gpu""",
    "terminal list": """Usage: nclient terminal list <machine>

The machine's sessions: the id's first characters, the account, how long it has
been open, whether it is persistent, whether it is shared, and how many are attached.""",
    "terminal open": """Usage: nclient terminal open <machine> [--account <account>]

Open a new shell in this terminal. The shell exiting ends it.

  --account    which enabled account; the first one by default""",
    "terminal attach": """Usage: nclient terminal attach <machine> <session>

Attach to a session that is still kept. Ctrl+] leaves it running.

  session      the session's id, or its first characters as nclient terminal list prints them""",
    "terminal exec": """Usage: nclient terminal exec <machine> [--account <account>] [--tty] -- <command>

Run one command; its input, its output and its exit code come back as they are.
For scripts and agents.

  --account    which enabled account; the first one by default
  --tty        give the command a terminal, for interactive programs (htop, vim,
               progress bars); without it the command runs on pipes, for scripts

Example: nclient terminal exec lab-gpu -- nvidia-smi
         nclient terminal exec lab-gpu --tty -- htop""",
    "terminal set": """Usage: nclient terminal set <machine> <session> [--persist on|off] [--share on|off]

Change a session: --persist is whether it stays after its last window detaches,
--share is whether other clients can attach.""",
    "terminal stop": """Usage: nclient terminal stop <machine> <session>

End a session, and every program in it.""",
    "rdp": """Usage: nclient rdp <command> [arguments]

Remote desktop.

  list         the machines sharing their desktop
  connect      open the viewer

Example: nclient rdp connect iris-mac""",
    "rdp list": """Usage: nclient rdp list

One line per machine sharing its desktop: who is at the screen, and whether a
viewer is open here.""",
    "rdp connect": """Usage: nclient rdp connect <machine>

Open the viewer on this machine's desktop. The client takes the seat password
itself; nothing is typed.""",
    "settings": """Usage: nclient settings <command> [arguments]

The client's own settings, the same as the Settings page.

  show         every setting and its value
  set          change one

Example: nclient settings set language zh-CN""",
    "settings show": """Usage: nclient settings show

One line per setting: its name, its value, and the values it takes.""",
    "settings set": """Usage: nclient settings set <name> <value>

Change one setting. The names and the values they take are in nclient settings show.""",
    "update": """Usage: nclient update <command> [arguments]

A newer client, the same as the Update card of the Settings page.

  check        read the release site for a newer client
  install      download the newer client and install it

Example: nclient update install""",
    "update check": """Usage: nclient update check

Read the release site for a newer client. Prints this client's version, and
the newer one when there is one.""",
    "update install": """Usage: nclient update install [--yes]

Download the newer client, check it against the release's SHA256SUMS, and hand
it to the system's installer, which asks for the administrator's consent. The
installer closes this client and starts the new one.

  --yes        install without asking first

Example: nclient update install --yes""",
}


def page(level: str) -> str:
    """The help one level of ``nclient`` prints.

    Args:
        level: The words of the command, ``""`` for ``nclient`` itself.

    Returns:
        The text.

    Raises:
        KeyError: When there is no help for that level.
    """
    return CLIENT_HELP[level]


def levels() -> tuple:
    """Every level that prints a help.

    Returns:
        The levels' words, ``""`` first.
    """
    return tuple(CLIENT_HELP)
