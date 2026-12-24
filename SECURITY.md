# Security / 安全

Neutrino gives people access to their own machines, so a hole in Neutrino is a
hole in every machine it runs on. Scan it as hard as you like, by hand or with
any AI tool, and report what you find privately.

微子·中枢让人访问自己的机器，它的漏洞就是每台装了它的机器的漏洞。欢迎随意扫描，
手工也好，用任何 AI 工具也好，发现问题请私下报告。

## Reporting / 怎么报告

Report at
[github.com/iffiX/neutrino/security/advisories/new](https://github.com/iffiX/neutrino/security/advisories/new).
Do not open a public issue, and keep the details to yourself until the fix is
released.

在 [github.com/iffiX/neutrino/security/advisories/new](https://github.com/iffiX/neutrino/security/advisories/new)
私下报告。不要开公开的 issue，修复发布之前不要公开细节。

A report holds / 报告里写：

1. The component and the version: hub, agent, desktop client, Android app, iOS app or panel. / 哪个部件、哪个版本：中枢、被控端、桌面客户端、安卓应用、iOS 应用或面板。
2. What an attacker needs: a local desktop session, an account, a position on the network. / 攻击者需要什么：本地桌面会话、某个账号、在网络中的位置。
3. How to reproduce it: steps, or a lab that runs on its own. / 怎么复现：步骤，或者能独立运行的实验环境。
4. The impact, and a CVSS score if you have one. / 影响，有的话附 CVSS 分数。
5. A suggested fix, if you have one. / 建议的修法，有的话。
6. How to credit you, and whether an AI tool helped; either is welcome. / 怎么署名，以及是否用了 AI 工具；用不用都欢迎。

## What happens next / 之后怎么处理

1. Within 3 days: a reply that the report arrived. / 3 天内：回复已收到。
2. Within 7 days: whether it holds, and its severity. / 7 天内：确认是否属实，以及严重程度。
3. Once it holds, a public issue names its internal number (`NSEC-<year>-<n>`), its severity and the release expected to fix it, and nothing else. / 确认后，开一个公开 issue，只写内部编号（`NSEC-<年>-<序号>`）、严重程度和预计修复的版本，不写任何细节。
4. The fix ships in the next release, or in a patch release when the severity is high. The reporter is asked to check the fix before it ships. / 修复跟下一个版本发布；严重的单独出补丁版。发布前请报告人验证修复。
5. On the day the fix ships, the advisory is published with the details, a CVE is requested through GitHub, the reporter is credited, and the issue links to the advisory. / 修复发布当天公开安全公告和细节，通过 GitHub 申请 CVE，为报告人署名，issue 里链接到公告。

## Known limitations / 已知限制

The desktop client's programs are not signed. The client's one privileged
part, the client daemon, runs as root or SYSTEM and acts for the one client
that holds the machine. It checks that the holding process runs the installed
client's program file, and it answers that process alone. A program of
another account cannot reach it through a client that holds the machine. A
program of the same account can: it opens its connection to the daemon and
then starts the installed client in its own process, and the daemon takes it
for the client. On macOS the program file is told by its path, read after the
process has started, not by the running file itself. Such a program does no
more than the client already can for that account and gains no root: every
share mounts `nosuid,nodev` under that account's own home, every virtual
network is the person's own. A report that one of the person's own programs
can drive their own client daemon is treated as a limitation, not a hole,
until the programs are signed.

Two parts of the virtual network programs the client runs can be reached by
any local account, outside the client daemon. EasyTier always serves its
management port on `127.0.0.1:15889` and has no setting to close it, so any
local account can read a network's secret or change a network. On Windows,
NetBird's pipe `neutrino_client_netbird` admits any account to NetBird's
unauthenticated commands, so any local account can turn NetBird on or off
and read its status. Neither gives root. Both stand until EasyTier and
NetBird can close them.

桌面客户端的程序没有签名。客户端唯一的特权部分是客户端守护进程，它以 root 或
SYSTEM 运行，只为持有本机的那一个客户端服务。它会检查持有本机的进程运行的是不
是已安装客户端的程序文件，并且只回应这一个进程。别的账号的程序，无法通过一个正
持有本机的客户端使用它。同一账号的程序可以：它先连上守护进程，再在自己的进程里
启动已安装的客户端，守护进程就把它当成客户端。在 macOS 上，程序文件是按进程启
动之后读到的路径来认的，不是按正在运行的文件本身。这样的程序能做的，不超过客户
端本来就能替这个账号做的，也拿不到 root：每个共享都以 `nosuid,nodev` 挂在这个账
号自己的家目录下，每个虚拟网都是本人的。有人报告说本人自己的程序能驱动本人自己
的客户端守护进程，在程序签名之前，这算一个局限，不算漏洞。

客户端运行的虚拟网程序里，有两处不经过客户端守护进程，本机任何账号都能用到。
EasyTier 总在 `127.0.0.1:15889` 上开着管理端口，没有关掉它的设置，所以本机任何
账号都能读到网络的密钥，或者改动网络。在 Windows 上，NetBird 的管道
`neutrino_client_netbird` 让任何账号使用 NetBird 不需验证的命令，所以本机任何账
号都能打开或关掉 NetBird、读它的状态。两处都拿不到 root。在 EasyTier 和 NetBird
能关掉它们之前，这两处一直存在。

## Supported versions / 支持的版本

Only the latest release is fixed. Every release upgrades the one before it in
place.

只修最新版本。每个版本都能从上一版原地升级。
