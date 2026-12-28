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

The risks that stay by design, each with what you do about it, are listed in
[skills/core-code-author/design/security/limitation.md](skills/core-code-author/design/security/limitation.md).

按设计保留的风险，以及每一条你该怎么做，见
[skills/core-code-author/design/security/limitation.md](skills/core-code-author/design/security/limitation.md)。

## Supported versions / 支持的版本

Only the latest release receives security fixes. Every release upgrades the
one before it in place.

只有最新发布版接收安全修复。每个版本都能从上一版原地升级。
