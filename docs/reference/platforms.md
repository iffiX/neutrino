---
description: "微子中枢的中枢、被控端和客户端在 Linux、Windows、macOS 上都能装，手机有安卓和 iPhone 客户端，这一页列出每个应用支持的系统。"
---

# 支持的平台

微子·中枢全部是 64 位，没有 32 位版。Linux、Windows 和 macOS 上都能安装中枢、被控端和客户端，手机上只有客户端。

## 中枢、被控端、客户端

找到你的系统那一行，最后三列显示要下载的安装包类型。

| 系统                                                         | 架构          | 中枢           | 被控端         | 客户端                               |
| ------------------------------------------------------------ | ------------- | -------------- | -------------- | ------------------------------------ |
| Debian 12 及以上、Ubuntu 22.04 及以上、Raspberry Pi OS 64 位 | x86-64、ARM64 | `.deb`         | `.deb`         | `.deb`                               |
| RHEL 9 系（AlmaLinux、Rocky）、Fedora                        | x86-64、ARM64 | `.rpm`         | `.rpm`         | `.rpm`                               |
| Arch、EndeavourOS、Manjaro                                   | x86-64        | `.pkg.tar.zst` | `.pkg.tar.zst` | `.pkg.tar.zst`                       |
| Windows 10 1809 及以上、Windows 11                           | x86-64        | `.msi`         | `.msi`         | `.msi`                               |
| macOS 13 及以上，Apple 芯片                                  | ARM64         | `.pkg`         | `.pkg`         | `.pkg`                               |
| macOS 13 及以上，Intel                                       | x86-64        | `.pkg`         | `.pkg`         | `.pkg`                               |
| Android 8.0 及以上                                           | arm64-v8a     | 没有           | 没有           | `.apk`                               |
| iOS 16 及以上                                                | arm64         | 没有           | 没有           | `.ipa`，没有签名，你要自行签名后安装 |

Linux 包要求的 glibc 最低是 2.34。RHEL 9 系要先启用 EPEL，安装脚本会自动启用，Fedora 不用启用。客户端在 Linux 上需要桌面会话才能运行。

Windows 版只有 x86-64，因为 RustDesk 没有 Windows 的 ARM64 版。

中枢设置完成时，同一个系统上也会安装一个被控端，Arch 上也一样。

上面这些文件和 `SHA256SUMS` 都在同一个发布标签下发布。

## 运行身份

中枢和被控端以管理员身份运行，客户端以你自己的账户运行。

| 程序         | Linux        | macOS              | Windows      |
| ------------ | ------------ | ------------------ | ------------ |
| 中枢、被控端 | root         | root，LaunchDaemon | SYSTEM       |
| 客户端       | 你自己的账户 | 你自己的账户       | 你自己的账户 |

被控端没有窗口。手机上的客户端就是 App 本身。

## 版本兼容

0.7 的中枢接受 0.6 和 0.7 的被控端和客户端。0.7 的客户端也能连接 0.6 的中枢，这时性能测试只测量正在使用的通路。0.7 的被控端连接 0.6 的中枢时，中枢拒绝连接，你要先升级中枢。

0.5 和更早的被控端和客户端连接 0.7 的中枢时，收不到任何回应，所以你要重新安装，再用新链接加入，见[从 0.5 升级](/hub/upgrade)。

## 网络模式

服务器模式三个系统都有，路由器和旁路网关只在 Linux 上有。

| 模式                 | Linux | Windows | macOS |
| -------------------- | ----- | ------- | ----- |
| 服务器               | 有    | 有      | 有    |
| 路由器（含单臂路由） | 有    | 没有    | 没有  |
| 旁路网关             | 有    | 没有    | 没有  |

各模式支持的版本见[网络形态：服务器、路由器、旁路网关](/hub/network)。

## 应用

系统不能运行的应用，在 **添加模块** 弹窗里显示为灰色。

| 应用              | Linux                        | Windows                      | macOS             | 其他要求                                                                   |
| ----------------- | ---------------------------- | ---------------------------- | ----------------- | -------------------------------------------------------------------------- |
| 远程桌面          | 有                           | 有                           | 有                | 被控端自带                                                                 |
| 文件共享          | Debian、RHEL、Arch 三族      | 系统自带                     | 系统自带          | Linux 上系统的 Samba 4.15 及以上                                           |
| 终端              | 有                           | 有                           | 有                | 被控端自带                                                                 |
| SSH 服务器        | amd64、arm64                 | amd64                        | Apple 芯片、Intel | 被控端自带                                                                 |
| VS Code           | amd64、arm64                 | amd64                        | Apple 芯片、Intel | 你要先接受微软的条款；桌面版要有桌面                                       |
| VSCodium          | amd64、arm64                 | amd64                        | Apple 芯片、Intel | 桌面版要有桌面                                                             |
| code-server       | amd64、arm64                 | 没有                         | Apple 芯片、Intel | 从 0.7.8 起不再支持，不能新安装                                            |
| Grok Build 桌面端 | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，要有桌面；macOS 12 及以上                                        |
| ZCode             | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，要有桌面；macOS 13 及以上                                        |
| OpenIDEA          | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 桌面版要有桌面；Windows 上从 OpenIDEA 0.1.63 开始                          |
| Gitea             | amd64、arm64                 | amd64                        | Apple 芯片、Intel | 在 Windows、macOS 上，你要自行安装 git 2.0 及以上                          |
| CloudCLI          | amd64、arm64                 | amd64                        | Apple 芯片、Intel | 自带 Claude Code，推荐在 **AI 工具使用中枢网关** 里打开 Claude Code 这一行 |
| Codeg             | amd64、arm64                 | amd64                        | Apple 芯片、Intel |                                                                            |
| DeepSeek Harness  | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | macOS 13.5 及以上                                                          |
| CodeBuddy Code    | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | macOS 13.5 及以上                                                          |
| Kimi Code         | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel |                                                                            |
| Hermes WebUI      | 能运行 **容器** 的系统都支持 | amd64                        | Apple 芯片、Intel | 需要 **容器**，建议内存 1 GiB                                              |
| Ayakaleaf         | 能运行 **容器** 的系统都支持 | amd64                        | Apple 芯片、Intel | 需要 **容器**，建议内存 3 GiB                                              |
| AstrBot           | 能运行 **容器** 的系统都支持 | amd64                        | Apple 芯片、Intel | 需要 **容器**，建议内存 1 GiB                                              |
| 思源笔记          | amd64、arm64                 | amd64                        | Apple 芯片、Intel |                                                                            |
| Claude Code       | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行                                                     |
| Codex             | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行                                                     |
| OpenCode          | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行                                                     |
| Grok Build        | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行；macOS 13.5 及以上                                  |
| MiniMax Code      | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行；macOS 13.5 及以上                                  |
| Qoder CLI         | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行；macOS 13.5 及以上                                  |
| Copilot CLI       | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行                                                     |
| Gemini CLI        | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行；macOS 13.5 及以上                                  |
| pi                | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行                                                     |
| Antigravity CLI   | amd64、arm64                 | amd64、arm64                 | Apple 芯片、Intel | 普通程序，在终端里运行                                                     |
| Ollama            | amd64、arm64                 | amd64                        | Apple 芯片、Intel | Linux 上自动安装系统的 zstd；macOS 14 及以上                               |
| ComfyUI           | amd64、arm64                 | amd64                        | Apple 芯片        | macOS 14 及以上                                                            |
| 容器              | Debian、RHEL、Arch 三族      | amd64，内部版本 19041 及以上 | 13 及以上         | Linux 上系统的 Podman 3.4 及以上                                           |

不属于这三族的 Linux，比如 Alpine，没有容器，所以也不能运行 Hermes WebUI、Ayakaleaf 和 AstrBot。

Windows 上的容器只在内部版本 26100 上实测过，19041 是安装包接受的最低版本。

**AI 工具使用中枢网关** 使用 cc-switch，支持 Linux 和 Windows 的 amd64、arm64，以及 macOS 的 Apple 芯片和 Intel。
