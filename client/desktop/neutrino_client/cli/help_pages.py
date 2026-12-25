"""What ``-h`` prints at every level of ``nclient``, in both languages.

Each level's text has one shape: the usage line, one sentence of what it
does, one line per argument, then an example. The texts are keyed by the
words of the command, ``""`` for ``nclient`` itself and ``"ssh config"``
for ``nclient ssh config``.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

from neutrino_client.cli import wording

CLIENT_HELP = {
    "en": {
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

Example: nclient ssh open lab-gpu""",
        "ssh list": """Usage: nclient ssh list

List the machines with ssh: one line per machine, then its enabled accounts,
the first being the default, each followed by its local address for a program
that takes only a host and a port, such as FileZilla. The client forwards it
while it runs. After the address comes the path of the account's key file,
which such a program logs in with.

Example: nclient ssh list
  lab-gpu     iffi 127.0.0.1:26017 /home/iffi/.ssh/neutrino/lab-gpu_iffi
  iffi-mac    iffi 127.0.0.1:24802 /home/iffi/.ssh/neutrino/iffi-mac_iffi""",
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
server on that machine. The configuration writes ProxyCommand nclient ssh proxy %r@%h,
so it receives "account@machine.nt": the .nt is taken off; with no account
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

Example: nclient rdp connect iffi-mac""",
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
    },
    wording.CLIENT_LANGUAGE_CHINESE: {
        "": """用法：nclient <命令> [参数]

微子客户端的命令行。窗口里每个按钮对应这里一条命令。

程序本身
  gui          运行客户端和窗口
  quit         停止运行中的客户端

默认功能
  ssh          用 ssh 登录被控端，给别的软件用的配置和代理

页面
  hub          中枢：加入、离开、打开面板
  app          应用：转发和打开
  ai           AI：本机工具指向的网关（手机端没有）
  file         文件：挂载被控端的共享
  terminal     终端：被控端上的会话
  rdp          桌面：远程桌面
  settings     设置：客户端自己的设置项
  update       更新：检查有没有新版客户端，并安装它

选项
  -h, --help     看这份帮助
  --version      客户端版本
  --hub <中枢>   绑定了几个中枢时，这条命令对哪一个；只绑一个时不用写，
                 绑了几个又不写就报错并列出名字

每条命令后面加 -h 看它的参数，比如 nclient app open -h。""",
        "gui": """用法：nclient gui [<链接>]

运行客户端和它的窗口。已经在运行就把窗口叫到前面。
带上 neutrino://enroll/ 链接时，把链接填进加入那一行。""",
        "quit": """用法：nclient quit

停止运行中的客户端：关窗口，收回所有转发和挂载。""",
        "ssh": """用法：nclient ssh <命令> [参数]

用 ssh 登录被控端。被控端自带 SSH 服务器，只接受中枢发给你的密钥，不用密码。

  list         开了 ssh 的系统、各自启用的账户和本机地址
  open         登录一个系统
  config       给别的软件用的 ssh 配置
  proxy        给 ProxyCommand 用，不直接敲
  jump         中枢以外、经由一个系统连接的主机

例子：nclient ssh open lab-gpu""",
        "ssh list": """用法：nclient ssh list

列出开了 ssh 的系统：每个系统一行，后面是启用的账户，第一个是默认账户。
每个账户后面是它的本机地址，给 FileZilla 这类只支持主机和端口的软件用；
客户端运行时一直转发着。地址后面是账户的密钥文件路径，这类软件用它登录。

例子：nclient ssh list
  lab-gpu     iffi 127.0.0.1:26017 /home/iffi/.ssh/neutrino/lab-gpu_iffi
  iffi-mac    iffi 127.0.0.1:24802 /home/iffi/.ssh/neutrino/iffi-mac_iffi""",
        "ssh open": """用法：nclient ssh open [<账户>@]<系统> [-- <命令>]

登录一个系统。不写账户就用第一个启用的；写了 -- 就只跑那条命令然后退出。

  系统         系统名，和窗口里一样
  账户         要用的账户，必须是启用的
  -- 命令      只执行这条命令，保留输入输出和退出码

例子：nclient ssh open lab-gpu
      nclient ssh open lab@lab-gpu -- nvidia-smi""",
        "ssh config": """用法：nclient ssh config <命令>

客户端为每个系统写一份 ssh 配置（~/.ssh/neutrino_config），系统列表一变就重写。
这组命令看它，和决定要不要把它接进 ~/.ssh/config。

  show         打印这份配置
  install      在 ~/.ssh/config 加一行 Include，让 ssh、scp、VS Code 直接认 <系统>.nt
  uninstall    拿掉那行 Include

例子：nclient ssh config install""",
        "ssh config show": """用法：nclient ssh config show

打印 ~/.ssh/neutrino_config 的路径和内容。""",
        "ssh config install": """用法：nclient ssh config install

在 ~/.ssh/config 开头加一行 Include ~/.ssh/neutrino_config。已经有就不动。
之后 ssh lab-gpu.nt、scp、sftp、rsync、VS Code Remote-SSH 直接能用。""",
        "ssh config uninstall": """用法：nclient ssh config uninstall

拿掉 ~/.ssh/config 里那行 Include。微子自己的配置文件不删。""",
        "ssh proxy": """用法：nclient ssh proxy [<账户>@]<系统>[.nt]

给 ssh 的 ProxyCommand 用：把标准输入输出接到那个系统上该账户的 SSH 服务器。
配置文件里写的是 ProxyCommand nclient ssh proxy %r@%h，所以它收到的是
"账户@系统.nt"：.nt 后缀能识别，去掉就是系统名；账户不写就用第一个启用的。
需要客户端正在运行。一般不用自己敲。

  系统         系统名，带不带 .nt 都行
  账户         启用的账户""",
        "ssh jump": """用法：nclient ssh jump <命令>

跳转主机：中枢以外的主机，比如学校的服务器，ssh 经由你的一个系统连过去。
每个跳转主机是 ~/.ssh/neutrino_config 里的一个 Host 块，ProxyJump 是 <系统>.nt；
~/.ssh/config 接进这个文件后，ssh <名称> 就能用。

  list         每个跳转主机、它连到哪里、经由哪个系统
  add          添加跳转主机
  edit         修改跳转主机
  remove       删除跳转主机

例子：nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
        "ssh jump list": """用法：nclient ssh jump list

每个跳转主机一行：名称、[账户@]主机:端口、经由的系统 <系统>.nt、密钥文件。""",
        "ssh jump add": """用法：nclient ssh jump add <名称> <主机> --via <系统> [--port <端口>] [--account <账户>] [--key <文件>]

添加跳转主机。经由的系统用它的默认账户连接。

  名称         ssh 用的名字；字母、数字、. - _，不能以 .nt 结尾
  主机         它的域名或地址
  --via        经由的开了 ssh 的系统，带不带 .nt 都行
  --port       它的 ssh 端口，不写就是 22
  --account    登录用的账户；不写时 ssh 用你敲的账户，或本机的用户名
  --key        密钥文件；不写时 ssh 用你平时的密钥

例子：nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
        "ssh jump edit": """用法：nclient ssh jump edit <名称> [--name <名称>] [--host <主机>] [--port <端口>] [--via <系统>] [--account <账户>] [--key <文件>]

修改跳转主机；没写的保持不变。--account 或 --key 给空值就去掉它。

例子：nclient ssh jump edit gpu1 --port 2222""",
        "ssh jump remove": """用法：nclient ssh jump remove <名称>

删除跳转主机和它的配置块。

例子：nclient ssh jump remove gpu1""",
        "hub": """用法：nclient hub <命令> [参数]

你绑定的中枢。

  list         每个中枢的连接状态和连接方式
  join         用链接加入一个中枢
  leave        离开一个中枢
  open         经转发在浏览器打开中枢面板
  show         中枢的详情：会话、今天的用量、各条通路、上次测试
  set          开关中枢的通路和"启动时自动使用"
  test         逐条测量中枢的通路

例子：nclient hub join "neutrino://…\"""",
        "hub list": """用法：nclient hub list

每个中枢一行：名字、连接状态、连接方式（局域网、NetBird、EasyTier、SSH 中继、自己的 frp 服务器、直连、SakuraFrp、OpenFrp、ChmlFrp、Cloudflare）、往返时间。""",
        "hub join": """用法：nclient hub join <链接>

用面板生成的链接加入一个中枢。链接只能用一次，30 分钟内有效。

  链接         面板"新建客户端链接"给出的那一串""",
        "hub leave": """用法：nclient hub leave <中枢> [--yes]

离开一个中枢：收回它的转发和挂载，退出它的虚拟网，删掉绑定。

  中枢         中枢名，或 nclient hub list 里的序号
  --yes        不再确认""",
        "hub open": """用法：nclient hub open <中枢>

经客户端的转发在浏览器里打开这个中枢的面板。需要这个客户端有面板权限。

  中枢         中枢名，或序号""",
        "hub show": """用法：nclient hub show <中枢>

打印中枢的详情：连接状态，当前会话的通路、往返时间、时长和流量，今天按功能分的用量，上一轮里每条通路的地址和结果，以及上次测试的汇总。

  中枢         中枢名，或序号""",
        "hub set": """用法：nclient hub set <中枢> [--path <通路>=on|off] [--auto-connect on|off]

改中枢"配置"里的开关：每轮连接拨哪些通路，以及"启动时自动使用"，即客户端启动时使用这个中枢的虚拟网。至少留一条通路开着，同一时间只有一个中枢能开"启动时自动使用"。

  中枢            中枢名，或序号
  --path          通路和 on 或 off；多条通路就写多次
  --auto-connect  on 或 off

例子：nclient hub set home --path ssh_relay=off""",
        "hub test": """用法：nclient hub test <中枢> [--traffic 1|10|100] [--export <文件>]

逐条测量中枢的每条通路，测完打印汇总表。中枢没连上时，只测每条通路能不能连通。

  中枢         中枢名，或序号
  --traffic    每条通路大约走多少 MB：1、10（默认）或 100
  --export     把报告写到这个文件，报告里没有任何地址

例子：nclient hub test home --export report.json""",
        "app": """用法：nclient app <命令> [参数]

被控端上发布的应用。一个应用有一个或几个入口（网页、端口）。

  list         每个系统下的应用、入口、本机地址
  use          使用一个应用：给它的每个入口开转发
  open         应用在用时，在浏览器里打开它的网页
  stop         收回它的转发
  set          固定某个入口的本机端口

例子：nclient app use gitea""",
        "app list": """用法：nclient app list

按系统列出应用：名字、来源、每个入口的种类和本机地址、是否在用。""",
        "app use": """用法：nclient app use <应用>

使用一个应用：给它的每个入口开转发，并列出本机地址。
网页入口的本机地址是 <应用>.<系统>.localhost:<端口>，端口入口的是
127.0.0.1:<端口>，端口第一次分配后不再变。

  应用         应用名；同名时写 <系统>/<应用>""",
        "app open": """用法：nclient app open <应用>

在浏览器里打开这个应用的第一个 http/https 入口。应用要先在用：先 nclient app use。

  应用         应用名；同名时写 <系统>/<应用>""",
        "app stop": """用法：nclient app stop <应用>

收回这个应用的转发。

  应用         应用名；同名时写 <系统>/<应用>""",
        "app set": """用法：nclient app set <应用> --port <入口>=<本机端口>

固定某个入口的本机端口。入口名在 nclient app list 里。

  应用                应用名
  --port 入口=端口    一次一个，可以重复""",
        "ai": """用法：nclient ai <命令>

这台电脑上的 AI 工具（claude、codex、gemini、opencode）指向哪个网关。手机端没有这一页。

  show         现在指向哪里
  set          把中枢的网关写进这些工具的配置""",
        "ai show": """用法：nclient ai show

每个工具一行：指向的网关地址，和它是不是中枢的。""",
        "ai set": """用法：nclient ai set

把中枢的 AI 网关写进本机工具的配置。再跑一次就是刷新。""",
        "file": """用法：nclient file <命令> [参数]

被控端的文件共享。不用密码，客户端从中枢拿。

  list         每个系统的共享和本机的挂载状态
  mount        挂载一个共享
  unmount      卸载
  open         已挂载时，在文件管理器里打开

例子：nclient file mount lab-gpu""",
        "file list": """用法：nclient file list

按系统列出共享：共享名、挂在本机哪里、挂着没有。""",
        "file mount": """用法：nclient file mount <系统>[/<共享>] [--account <账户>] [--path <路径> | --drive <盘符>]

挂载一个共享。什么都不写就用默认位置：
Linux 和 macOS 是 ~/remote/<系统-共享>，文件夹共享再加 -<账户>，Windows 是第一个空盘符。

  系统/共享    系统名；系统只有一个共享时共享名可以不写
  --account    文件夹共享以哪个账户挂载；只有一个账户能用时可以不写
  --path       挂到这个目录（Linux、macOS）
  --drive      挂到这个盘符（Windows），比如 Z:""",
        "file unmount": """用法：nclient file unmount <系统>[/<共享>] [--account <账户>]

卸载。文件夹共享挂了几个账户时，用 --account 指定卸哪个。""",
        "file open": """用法：nclient file open <系统>[/<共享>] [--account <账户>]

在文件管理器里打开一个已挂载的共享。共享要先挂载：先 nclient file mount。

  系统/共享    系统名；系统只有一个共享时共享名可以不写
  --account    文件夹共享以哪个账户挂载；只有一个账户能用时可以不写""",
        "terminal": """用法：nclient terminal <命令> <系统> [参数]

被控端上的终端会话，以启用的账户运行，不用密码。

  list         系统上的会话
  open         开一个新 shell
  attach       接上一个会话
  exec         跑一条命令
  set          改会话的持久和共享
  stop         结束一个会话

例子：nclient terminal open lab-gpu""",
        "terminal list": """用法：nclient terminal list <系统>

系统上的会话：序号、账户、开了多久、持久不持久、共享不共享、谁在看。""",
        "terminal open": """用法：nclient terminal open <系统> [--account <账户>]

开一个新 shell，接在这个终端里。退出 shell 就结束。

  --account    用哪个启用的账户，默认第一个""",
        "terminal attach": """用法：nclient terminal attach <系统> <会话>

接上一个还在的会话。Ctrl+] 脱开，会话留着。

  会话         nclient terminal list 里的序号或 id""",
        "terminal exec": """用法：nclient terminal exec <系统> [--account <账户>] [--tty] -- <命令>

跑一条命令，输入输出和退出码原样回来。给脚本和 agent 用。

  --account    用哪个启用的账户，默认第一个
  --tty        给命令一个终端：要交互的程序（htop、vim、带进度条的）用它；
               不写就是管道，适合脚本

例子：nclient terminal exec lab-gpu -- nvidia-smi
      nclient terminal exec lab-gpu --tty -- htop""",
        "terminal set": """用法：nclient terminal set <系统> <会话> [--persist on|off] [--share on|off]

改一个会话：persist 是脱开以后还留不留，share 是别的客户端能不能接上。""",
        "terminal stop": """用法：nclient terminal stop <系统> <会话>

结束一个会话，里面的程序一起结束。""",
        "rdp": """用法：nclient rdp <命令> [参数]

远程桌面。

  list         共享着桌面的系统
  connect      打开查看器

例子：nclient rdp connect iffi-mac""",
        "rdp list": """用法：nclient rdp list

共享着桌面的系统一行一个：屏幕前的用户、有几个人在看。""",
        "rdp connect": """用法：nclient rdp connect <系统>

打开查看器连上这个系统的桌面。座位密码客户端自己拿，不用输。""",
        "settings": """用法：nclient settings <命令> [参数]

客户端自己的设置，和设置页一一对应。

  show         所有项和当前值
  set          改一项

例子：nclient settings set language zh-CN""",
        "settings show": """用法：nclient settings show

每项一行：项名、当前值、可选值。""",
        "settings set": """用法：nclient settings set <项> <值>

改一项。项名和可选值看 nclient settings show。""",
        "update": """用法：nclient update <命令> [参数]

新版客户端，和设置页的更新卡片一一对应。

  check        到发布站检查有没有新版客户端
  install      下载新版客户端并安装

例子：nclient update install""",
        "update check": """用法：nclient update check

到发布站检查有没有新版客户端。打印这台客户端的版本，有新版时也打印新版本号。""",
        "update install": """用法：nclient update install [--yes]

下载新版客户端，用发布的 SHA256SUMS 校验，交给系统的安装程序，由它向管理员要授权。
安装程序会关掉这台客户端，再启动新版。

  --yes        不先问，直接安装

例子：nclient update install --yes""",
    },
}


def page(level: str) -> str:
    """The help one level of ``nclient`` prints, in the client's language.

    Args:
        level: The words of the command, ``""`` for ``nclient`` itself.

    Returns:
        The text; the English one where the client's language has none.

    Raises:
        KeyError: When no language has a help for that level.
    """
    table = CLIENT_HELP.get(wording.language()) or CLIENT_HELP["en"]
    return table.get(level) or CLIENT_HELP["en"][level]


def levels() -> tuple:
    """Every level that prints a help.

    Returns:
        The levels' words, ``""`` first.
    """
    return tuple(CLIENT_HELP["en"])
