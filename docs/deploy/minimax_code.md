---
title: "一键部署 MiniMax Code"
description: "微子中枢一键安装 MiniMax Code：Windows、macOS、Linux 都支持，每个账户一份，打开开关就用中枢 AI 网关，手机打开终端也能写代码。"
---

# MiniMax Code

MiniMax Code 是 MiniMax 发布的开源命令行 AI 编程工具，命令是 `mcode`。微子·中枢用 npm 为每个启用的账户安装一份，你在这个系统的终端里运行 `mcode` 就能使用。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

MiniMax Code 是普通程序，没有启动和停止，只在你运行它时运行。它的来源是外部源，见[应用的分类](/deploy/app_kinds)。被控端先安装中枢提供的 Node.js，再以每个账户的身份运行 npm，把 MiniMax Code 安装到这个账户自己的目录里。MiniMax Code 以 MIT 许可证发布。

## 支持的系统

| 系统                         | 架构              | 开始支持的微子·中枢版本 |
| ---------------------------- | ----------------- | ----------------------- |
| Linux                        | amd64、arm64      | 0.7.0                   |
| Windows 10 1809 或更新的版本 | amd64、arm64      | 0.7.0                   |
| macOS 13.5 或更新的版本      | Apple 芯片、Intel | 0.7.0                   |

## 支持多账户

MiniMax Code 安装给这个系统的默认账户，安装时不用选择账户。如果其他账户也要使用，按 **配置**，在 **启用的账户** 里勾选它，再按 **应用 MiniMax Code**，见[添加更多账户](/deploy/on_a_machine#添加更多账户)。每个勾选的账户都会用 npm 安装自己的一份，在 Linux 上每份约占 430 MB 磁盘。

## 安装

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。
1. 在 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **MiniMax Code** 卡片，它在 **AI agent** 分类里。卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_minimax_code_01_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，MiniMax Code 的卡片标红](/guide/zh/deploy_minimax_code_02_catalog.webp "勾选 MiniMax Code")
   ![MiniMax Code 的卡片亮了，关闭按钮标红](/guide/zh/deploy_minimax_code_03_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **MiniMax Code** 这一行，右边会显示它的标签。按 **安装**，标签会列出每一步。**为 lab 运行 npm** 这一步为默认账户 lab 安装。

   ![模块列表，MiniMax Code 这一行标红](/guide/zh/deploy_minimax_code_04_tab.webp "点 MiniMax Code")
   ![MiniMax Code 标签显示未安装，安装按钮标红](/guide/zh/deploy_minimax_code_05_install.webp "按 安装")
   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_minimax_code_06_installing.webp "安装中")

1. 安装完成后，标签显示 **可用**。在 Linux amd64 上整个安装约 40 秒。在 Windows 11 上，开着 Microsoft Defender、同时安装另外两个模块时约 5 分钟。被控端已经让默认账户的 PATH 先找到 `mcode`。标签上只有 **安装**、**卸载** 和 **配置**，没有 **启动** 和 **停止**。

   ![标签显示可用，配置按钮标红](/guide/zh/deploy_minimax_code_07_installed.webp)

npm 这一步除了下载 MiniMax Code，还会下载它用到的 better-sqlite3 的预编译文件，先从 GitHub 下载，失败时从 npmmirror 下载。如果这一步失败，标签会显示原因，比如某个地址无法连接，或者系统内存不足。问题解决后，再按一次 **安装** 就会重试。其他情况查看[故障排查](/reference/troubleshooting)。

## 使用

开始之前，你要能打开这个系统上这个账户的终端。你可以在这个系统上直接打开终端，也可以从客户端打开，见[终端](/deploy/terminal)。

1. 打开一个新的终端。安装之前已经打开的终端还是原来的 PATH，找不到 `mcode`，所以要新开一个。
1. 运行 `mcode`。MiniMax Code 在终端里打开它的界面。**MiniMax Code** 行打开时，它直接显示 **Ready**，使用中枢的模型，最下面一行显示当前的模型。这一行关闭时，第一次运行要按屏幕上的提示完成设置，费用由你选择的服务商决定。

   ![终端里运行 mcode，显示 Ready 和中枢的模型](/guide/zh/deploy_minimax_code_12_terminal.webp)

用微子的 SSH 连接时也一样，比如 `nclient ssh` 和 VS Code 的 Remote-SSH。新开的 SSH 会话会把勾选的程序排在 PATH 的最前面，已经打开的 SSH 会话保持原来的 PATH。

如果你要让 MiniMax Code 使用中枢的 AI 网关，按下面的步骤打开这个账户的 MiniMax Code 开关：

1. 在系统页面的 **可用账户** 里，按这个账户那一行的 **编辑**。

   ![系统页面，账户那一行的编辑按钮标红](/guide/zh/hub_ai_gateway_19_account_edit.webp)

1. 在 **AI 工具使用中枢网关** 的 **Coding agent** 一栏，打开 **MiniMax Code** 这一行的开关。开关打开后，这一行会出现 **模型** 选择框，你可以在里面换成网关里的其他模型。

   ![账户表单的 Coding agent 一栏，MiniMax Code 这一行的开关标红](/guide/zh/deploy_minimax_code_13_gateway_row.webp)

1. 按 **保存**。MiniMax Code 标签上这个账户那一行显示 **使用中枢的 AI 网关** 时，设置就生效了。

   ![MiniMax Code 标签，账户那一行显示使用中枢的 AI 网关](/guide/zh/deploy_minimax_code_14_gateway_on.webp)

开关打开后，被控端运行 cc-switch，在设置文件里加入中枢的服务商 `neutrino`。设置文件是 `~/.minimax/config.yaml`。文件里原有的服务商和设置都保留。关闭开关后，这个文件恢复成打开之前的样子，标签上显示 **使用自己原来的设置**。改这个开关不用再按 **应用 MiniMax Code**。网关还没有可用模型时，这个开关无法打开。

## 分享

这个模块只安装命令行程序，面板上没有 MiniMax Code 的网页，所以不能用[应用分享](/share/web_share)生成链接。

## 注意

在终端里运行的 MiniMax Code 能做这个账户能做的一切，包括读写这个账户的所有文件。

版本由中枢管理，换版本的步骤见[换版本](/deploy/on_a_machine#换版本)。标签上的 **自动更新** 默认打开，中枢每天读取一次 npm 上的版本，有新版本时自动换到最新的版本。如果你在 **安装另一个版本…** 里选了一个版本，**自动更新** 会关闭。

MiniMax Code 没有自动更新，只在你运行 `mcode update` 时更新。这个命令换掉的是这个账户的副本。下一次应用这个模块时，被控端会重新安装中枢选择的版本。

MiniMax Code 的设置和会话在这个账户的 `~/.minimax` 里。

MiniMax Code 通过这个系统上的被控端连接中枢的 AI 网关。被控端停止运行或者和中枢断开时，MiniMax Code 无法使用网关的模型。

在 Windows 上，如果另一份 MiniMax Code 在系统 PATH 里，这个账户运行的是那一份，因为 Windows 先找系统 PATH，再找用户 PATH。如果你要让这个账户使用模块安装的副本，先卸载那一份，或者把它的目录从系统 PATH 里删除。

## 设置

下面的设置保持默认即可。

| 设置                                   | 位置                               | 作用                                                                                             |
| -------------------------------------- | ---------------------------------- | ------------------------------------------------------------------------------------------------ |
| **启用的账户**                         | MiniMax Code 标签的 **配置**       | 勾选的账户各自安装一份 MiniMax Code                                                              |
| **自动更新**                           | MiniMax Code 标签的版本这一行      | 打开时中枢自动换到最新的版本                                                                     |
| **Coding agent** 里的 **MiniMax Code** | 账户表单的 **AI 工具使用中枢网关** | 让这个账户的 MiniMax Code 使用 [AI 网关](/hub/ai_gateway)，MiniMax Code 标签的账户那一行显示结果 |

账户启用后，被控端按系统做下面的设置，让这个账户的 shell 先找到 `mcode`：

| 系统    | 被控端的设置                                                                                                                    |
| ------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Linux   | 写入 `~/.local/share/neutrino/agent/env.sh`，再在这个账户的启动文件末尾加一行载入它。这个文件把模块的程序目录排到 PATH 的最前面 |
| macOS   | 和 Linux 一样，文件是 `~/Library/Application Support/Neutrino/agent/env.sh`                                                     |
| Windows | 把模块的程序目录放到这个账户的用户 PATH 的最前面                                                                                |

加这一行的启动文件由这个账户的登录 shell 决定：

| 登录 shell | 启动文件                                                                                          |
| ---------- | ------------------------------------------------------------------------------------------------- |
| bash       | `~/.bashrc`，以及登录文件：`~/.bash_profile`；没有它时是 `~/.bash_login`；再没有时是 `~/.profile` |
| zsh        | `~/.zshrc`                                                                                        |
| fish       | `~/.config/fish/config.fish`，这一行载入 `env.sh` 旁边的 `env.fish`                               |
| 其他 shell | `~/.profile`                                                                                      |

取消勾选这个账户时，被控端从 `env.sh` 里去掉 MiniMax Code 的程序目录；在 Windows 上，从用户 PATH 里删除这个目录。[Claude Code](/deploy/claude_code) 等其他命令行程序模块也用这个 `env.sh` 和这一行。这个账户的这些模块都不再勾选时，被控端删除这一行和 `env.sh`，账户的启动文件恢复原样。

## 卸载

在 **MiniMax Code** 标签上按 **卸载**，再在弹窗里确认。弹窗写明：每个账户在 `~/.minimax` 里的设置和会话都保留，MiniMax Code 目录里它的 MiniMax Code 也保留。弹窗写出这个系统上的目录，每个系统的目录见后面的表格。

![卸载 MiniMax Code 的弹窗，卸载按钮标红](/guide/zh/deploy_minimax_code_15_uninstall_dialog.webp)

每个系统上的 MiniMax Code 目录如下，在 Linux 上每个账户约占 430 MB 磁盘。如果你不再需要它，可以自己删除这个目录。

| 系统    | 目录                                                        |
| ------- | ----------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/minimax_code`                |
| macOS   | `~/Library/Application Support/Neutrino/agent/minimax_code` |
| Windows | `%LOCALAPPDATA%\Neutrino\agent\minimax_code`                |

被控端只删除名称一看就属于微子·中枢的目录。`~/.local/share`、`~/.local`、`~/.config/fish` 这类共用的目录会保留。
