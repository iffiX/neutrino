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
that holds the machine; it checks that the holder's program file is the
installed client, so another program holds nothing. It cannot tell the
installed client from another copy of that same program file run by the
same account. Such a program does no more than the client already can for
that account and gains no root: every share mounts `nosuid,nodev` under
that account's own home, every virtual network is the person's own. A report
that one of the person's own programs can drive their own client daemon is
treated as a limitation, not a hole, until the programs are signed.

桌面客户端的程序没有签名。客户端唯一的特权部分是客户端守护进程，它以 root 或
SYSTEM 运行，只为持有本机的那一个客户端服务；它会检查持有者的程序文件是不是已
安装的客户端，所以别的程序什么都持有不了。但它分不清已安装的客户端和同一账号运
行的同一程序文件的另一份副本。这样的程序能做的，不超过客户端本来就能替这个账号
做的，也拿不到 root：每个共享都以 `nosuid,nodev` 挂在这个账号自己的家目录下，每
个虚拟网都是本人的。有人报告说本人自己的程序能驱动本人自己的客户端守护进程，在
程序签名之前，这算一个局限，不算漏洞。

## Supported versions / 支持的版本

Only the latest release is fixed. Every release upgrades the one before it in
place.

只修最新版本。每个版本都能从上一版原地升级。
