---
description: "微子中枢在每个应用上标出来源、种类和功能：谁负责安装和升级，运行几份，在命令行、浏览器还是桌面上用。"
---

# 应用的分类

应用的分类是面板在每个模块标签上显示的三个小标签：来源、种类和功能。来源说明由谁负责安装、升级和卸载这份软件，种类说明它运行几份、以谁的身份运行，功能说明你在哪里用它。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

你在系统页面的 **模块配置** 里点一个模块，标签的标题后面、运行状态前面就是这些小标签。下图的 **终端** 显示 **自带** 和 **账户服务**，终端没有功能标签。

![系统页面的模块配置，终端标签的标题后面有两个小标签](/guide/zh/deploy_app_kinds_00_page.webp "模块配置")
![终端标签的标题，自带标红，后面是账户服务和运行状态](/guide/zh/deploy_app_kinds_01_chips.webp "来源和种类")

**模块配置** 里的模块按这个顺序排列：终端、SSH 服务器、远程桌面、文件共享、Gitea、Ollama、ComfyUI、VS Code、VSCodium、code-server、Grok Build 桌面端、ZCode、OpenIDEA、CloudCLI、Codeg、DeepSeek Harness、CodeBuddy Code、Kimi Code、Claude Code、Codex、OpenCode、Grok Build、MiniMax Code、Qoder CLI、Copilot CLI、Gemini CLI、pi、Antigravity CLI、思源笔记、容器、Hermes WebUI、Ayakaleaf、AstrBot。

## 来源

| 来源       | 含义                                                                                 | 模块                                                                                                                                                                                                                                                                                                           |
| ---------- | ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **自带**   | 随被控端一起安装，由被控端负责                                                       | 终端、SSH 服务器、远程桌面                                                                                                                                                                                                                                                                                     |
| **系统**   | 由操作系统负责：通过系统的软件包管理器安装，或者是系统自带的服务。你原来就安装的也算 | 文件共享；Linux 上的容器                                                                                                                                                                                                                                                                                       |
| **外部源** | 中枢从发布方下载，版本由中枢决定                                                     | Gitea、Ollama、ComfyUI、VS Code、VSCodium、code-server、Grok Build 桌面端、ZCode、OpenIDEA、CloudCLI、Codeg、DeepSeek Harness、CodeBuddy Code、Kimi Code、Claude Code、Codex、OpenCode、Grok Build、MiniMax Code、Qoder CLI、Copilot CLI、Gemini CLI、pi、Antigravity CLI、思源笔记；Windows 和 macOS 上的容器 |
| **容器**   | 容器模块的 Podman 拉取的镜像                                                         | Hermes WebUI、Ayakaleaf、AstrBot                                                                                                                                                                                                                                                                               |

来源是 **系统** 的软件由系统的软件包管理器升级和卸载，不管它是不是微子·中枢安装的。

如果系统上已经有你自己安装的同名软件，微子·中枢直接接管它，没有单独的来源。系统加入中枢时，被控端只读取这些软件，不安装、不写文件、也不改服务。你第一次按这个模块的按钮时，被控端才开始管理它。种类是 **普通程序** 的应用，以及 CodeBuddy Code 和 Kimi Code 例外：模块总是安装自己的副本，命令排在启用账户的 PATH 最前面，你自己安装的那一份不受影响，见 [Claude Code](/deploy/claude_code)。Ollama 也不同：在 Windows 和 macOS 上，如果你安装过 Ollama 官方的 App，安装 Ollama 模块后，中枢停止这个 App，并关掉它的开机自动启动，卸载模块后恢复，见 [Ollama](/deploy/ollama)。

在 Windows 上，如果你自己给整台电脑安装过 VSCodium、OpenIDEA 或 Grok Build 桌面端，模块不再安装自己的那一份，直接使用你的。这时版本锁定在你安装的版本，**安装另一个版本…** 只列出这一个版本，自动更新也跳过它；卸载模块时，你安装的那一份保留。

## 种类

| 种类         | 含义                                                                                           | 模块                                                                                                                                      |
| ------------ | ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| **系统服务** | 整个系统运行一份，以模块自己的服务账户、root 或 SYSTEM 运行，或者在容器里运行                  | 远程桌面、文件共享、容器、Ollama、ComfyUI、Gitea、Hermes WebUI、Ayakaleaf、AstrBot                                                        |
| **账户服务** | 每个启用的账户各运行一份，以这个账户的身份运行                                                 | 终端、SSH 服务器、VS Code、VSCodium、code-server、OpenIDEA、CloudCLI、Codeg、DeepSeek Harness、CodeBuddy Code、Kimi Code、思源笔记        |
| **普通程序** | 没有启动和停止，你运行它时才运行，以你的身份运行。它可以是命令行程序，也可以是带窗口的桌面程序 | Claude Code、Codex、OpenCode、Grok Build、MiniMax Code、Qoder CLI、Copilot CLI、Gemini CLI、pi、Antigravity CLI、Grok Build 桌面端、ZCode |

终端、SSH 服务器和远程桌面由被控端运行，标签上没有 **启动** 按钮，也照样显示种类。

## 功能

功能标签说明你在哪里用这个应用。一个标签里列出它有的几项，顺序固定：**命令行** · **网络应用** · **桌面端**。一项都没有的应用不显示这个标签。

| 功能         | 含义                                                                       | 模块                                                                                                                                                                       |
| ------------ | -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **命令行**   | 模块把命令放进每个启用账户的 PATH，你在终端里输入命令运行                  | Claude Code、Codex、OpenCode、Grok Build、MiniMax Code、CodeBuddy Code、Qoder CLI、Copilot CLI、Gemini CLI、pi、Antigravity CLI、Kimi Code                                 |
| **网络应用** | 模块发布一个 HTTP、HTTPS、TCP 或 UDP 入口，客户端通过微子·中枢打开或连接它 | Gitea、Ollama、ComfyUI、VS Code、VSCodium、code-server、OpenIDEA、CloudCLI、Codeg、DeepSeek Harness、CodeBuddy Code、Kimi Code、思源笔记、Hermes WebUI、Ayakaleaf、AstrBot |
| **桌面端**   | 模块安装一个带窗口的程序，并在系统的应用菜单里放一个快捷方式               | VS Code、VSCodium、OpenIDEA、Grok Build 桌面端、ZCode                                                                                                                      |

终端、SSH 服务器、远程桌面、文件共享和容器没有功能标签。它们在客户端里各有自己的页面，不算网络应用。

桌面端只能装在有桌面的系统上。在没有桌面的 Linux 服务器上，VS Code、VSCodium 和 OpenIDEA 只装网页部分，Grok Build 桌面端和 ZCode 不能安装。

## 组件

VS Code、VSCodium 和 OpenIDEA 各有两个组件：一个是 **网页服务**，另一个是桌面版，在 VS Code 和 VSCodium 上叫 **桌面版**，在 OpenIDEA 上叫 **OpenIDEA 桌面版**。模块标签上，**自动更新** 后面是每个组件的勾选框。第一次安装时，系统能装的组件全部勾选。

- 勾选一个组件，被控端补装它，已经装好的另一个组件不动。
- 去掉一个组件，被控端卸载它，另一个组件照常运行。至少要留一个组件勾着。
- 系统不能装的组件，勾选框是灰色的。
- 去掉 **网页服务** 后，**启用的账户** 里的账户都变成灰色，不能勾选，因为没有网页可以给账户用。

## 无校验值

标签上的 **无校验值** 说明发布方没有公布安装文件的校验值，被控端没法核对下载到的文件和发布方的是否一致。目前只有 Grok Build 桌面端有这个小标签。

## 不再支持

**不再支持** 是黄色的标记，说明微子·中枢不再维护这个模块。目前只有 code-server，它从 0.7.8 起由 VSCodium 代替。这个标记出现在三个地方：

- 添加模块的弹窗里，模块卡片的右上角，运行状态的左边。
- **模块配置** 的列表里，运行状态圆点的左边，是一个警告符号。
- 模块标签上，运行状态的左边。

已经安装的副本照常运行，可以启动、停止和卸载，微子·中枢不会自动卸载它。新安装、换版本、自动更新、勾选组件和启用新账户都不能再做。

## 只能升级

有些应用的标签上还有第三个小标签 **只能升级**：Gitea、Ayakaleaf、AstrBot、Codeg、CloudCLI、OpenCode 和 DeepSeek Harness。这些应用的数据升级后不能退回旧版本，所以 **安装另一个版本…** 的列表里，比当前版本旧的版本是灰色的，不能选。

## 安装文件的类型

被控端按安装文件的类型放置软件，一共有七种。面板上不显示这些类型。

| 类型         | 文件格式                                      | 被控端的处理                                                                               | 使用的模块                                                                                                                                                                                                                    |
| ------------ | --------------------------------------------- | ------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 压缩包       | `tar_gz`、`zip`；Linux 上 Ollama 的 `tar_zst` | 解压到模块的程序目录，设为只读。Linux 上 Ollama 的 `tar_zst` 由系统的 zstd 解压            | VS Code、VSCodium、code-server、OpenIDEA 的网页服务、Codeg 的服务端、Linux 上的思源笔记、Ollama、Claude Code、Codex、OpenCode、Kimi Code、Copilot CLI、Gemini CLI、pi、Antigravity CLI，以及要用 Node.js 的应用自带的 Node.js |
| 安装包       | Windows 的 `msi` 和 `inno`、macOS 的 `pkg`    | 放进模块的程序目录，再交给系统的安装程序静默安装；卸载时运行它自带的卸载程序               | Windows 上的 VSCodium 桌面版、OpenIDEA 桌面版和 Grok Build 桌面端；Windows 和 macOS 上的容器                                                                                                                                  |
| 磁盘映像     | macOS 的 `dmg`、Windows 的 `nsis`             | 从里面取出程序，复制到模块的程序目录，设为只读，映像里的程序不运行                         | macOS 上的 OpenIDEA 桌面版、Grok Build 桌面端和 ZCode；Windows 上的 ZCode；Windows 和 macOS 上的思源笔记                                                                                                                      |
| 虚拟机映像   | `tar_zst`、`raw_zst`                          | 中枢下载后原样放进模块的程序目录，交给 Podman 创建虚拟机                                   | Windows 和 macOS 上的容器                                                                                                                                                                                                     |
| 容器镜像     | `image`                                       | 由系统上的 Podman 从镜像仓库拉取                                                           | Hermes WebUI、Ayakaleaf、AstrBot                                                                                                                                                                                              |
| 单个程序文件 | `binary`、Linux 的 `appimage`                 | 保持发布方的原始文件，加上执行权限。AppImage 启动时自己解压到临时目录，不需要系统支持 FUSE | Gitea；Linux 上的 OpenIDEA 桌面版、Grok Build 桌面端和 ZCode                                                                                                                                                                  |
| npm 包       | `npm`                                         | 以账户的身份用 npm 安装到账户的数据目录                                                    | CloudCLI、DeepSeek Harness、CodeBuddy Code、Grok Build、MiniMax Code、Qoder CLI                                                                                                                                               |

OpenIDEA 的网页服务由中枢准备：中枢从发布文件里取出服务端和网页前端，打成压缩包发给被控端。中枢对每个版本只做一次，第一次安装时要多等十几秒。

## 安装位置

模块的程序目录和账户的数据目录在每个系统上的位置如下，`<module>` 是模块的名称。

| 目录           | Linux                                     | macOS                                                         | Windows                                        |
| -------------- | ----------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------- |
| 程序目录       | `/var/lib/neutrino/agent/<module>/`       | `/Library/Application Support/Neutrino/agent/state/<module>/` | `%ProgramData%\Neutrino\agent\state\<module>\` |
| 账户的数据目录 | `~/.local/share/neutrino/agent/<module>/` | `~/Library/Application Support/Neutrino/agent/<module>/`      | `%LOCALAPPDATA%\Neutrino\agent\<module>\`      |

有几种情况的位置不同：

- **单个程序文件：** Gitea 在 Linux 上放在 `/usr/local/bin/`，在 macOS 和 Windows 上放在模块的程序目录。AppImage 放在模块的程序目录。新版本整个替换旧文件。
- **容器镜像：** 放在 Podman 自己的存储里，不放进模块的程序目录。Linux 上是 root 的存储，Windows 和 macOS 上是 Podman 虚拟机里的存储。
- **普通程序：** 程序放在模块的程序目录。Grok Build、MiniMax Code、Qoder CLI 例外，npm 把它们安装到每个账户的数据目录。被控端把程序所在的目录排到启用账户的 PATH 最前面，见 [Claude Code](/deploy/claude_code) 的“设置”一节。
- **安装包：** 系统的安装程序把程序装到它自己的位置。Podman 的位置是：Windows 上 `C:\Program Files\Podman\`；macOS 上 `/opt/podman/`。Windows 上其他几个的位置是：VSCodium `C:\Program Files\VSCodium\`；OpenIDEA `C:\Program Files\OpenIDEA\`；Grok Build 桌面端 `C:\Program Files\cursor\`。
- **桌面端的快捷方式：** Linux 上放进系统的应用菜单，macOS 上放在“应用程序”文件夹，Windows 上放在每个账户都能看到的开始菜单。快捷方式指向模块程序目录里的程序。

在一个系统上安装应用的步骤见[在一个系统上安装应用](/deploy/on_a_machine)。
