---
title: "一键部署 Gemini CLI"
description: "微子中枢一键安装 Gemini CLI：Windows、macOS、Linux 都支持，能直接用中枢 AI 网关的模型，手机上打开终端也能用。"
---

# Gemini CLI

Gemini CLI 是 Google 开源的命令行 AI 编程工具。微子·中枢为启用的账户安装 Gemini CLI，你在这个系统的终端里运行 `gemini` 就能使用。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Gemini CLI 是普通程序，没有启动和停止，只在你运行它时运行。它的来源是外部源，由中枢从发布方下载，见[应用的分类](/deploy/app_kinds)。Gemini CLI 以 Apache-2.0 许可证发布。

## 支持的系统

| 系统                         | 架构              | 开始支持的微子·中枢版本 |
| ---------------------------- | ----------------- | ----------------------- |
| Linux                        | amd64、arm64      | 0.7.0                   |
| Windows 10 1809 或更新的版本 | amd64、arm64      | 0.7.0                   |
| macOS 13.5 或更新的版本      | Apple 芯片、Intel | 0.7.0                   |

## 支持多账户

Gemini CLI 安装给这个系统的默认账户，安装时不用选择账户。如果其他账户也要使用，按 **配置**，在 **启用的账户** 里勾选它，再按 **应用 Gemini CLI**，见[添加更多账户](/deploy/on_a_machine#添加更多账户)。

## 安装

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。
1. 在 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **Gemini CLI** 卡片，卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_gemini_cli_01_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，Gemini CLI 的卡片标红](/guide/zh/deploy_gemini_cli_02_catalog.webp "勾选 Gemini CLI")
   ![Gemini CLI 的卡片亮了，关闭按钮标红](/guide/zh/deploy_gemini_cli_03_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **Gemini CLI** 这一行，右边会显示它的标签。按 **安装**，标签会列出每一步，其中有 **安装 Node.js** 和 **安装 Gemini CLI**。

   ![模块列表，Gemini CLI 这一行标红](/guide/zh/deploy_gemini_cli_04_tab.webp "点 Gemini CLI")
   ![Gemini CLI 标签显示未安装，安装按钮标红](/guide/zh/deploy_gemini_cli_05_install.webp "按 安装")
   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_gemini_cli_06_installing.webp "安装中")

1. 安装完成后，标签显示 **可用**，这时安装完成。被控端已经让默认账户的 PATH 先找到模块安装的副本。Gemini CLI 是普通程序，标签上只有 **安装**、**卸载** 和 **配置**，没有 **启动** 和 **停止**。

   ![标签显示可用，配置按钮标红](/guide/zh/deploy_gemini_cli_07_installed.webp)

## 使用

### 使用中枢的 AI 网关

如果你要让 Gemini CLI 使用中枢的 AI 网关，在第一次运行之前打开这个账户的 **Gemini CLI** 开关。AI 网关里还没有模型时，开关是灰色的，你要先在 **AI** 页添加密钥或订阅，见 [AI 网关](/hub/ai_gateway)。

1. 在这个系统的页面上，到 **可用账户** 区域，按这个账户那一行的 **编辑**。

   ![可用账户区域，账户那一行的编辑按钮标红](/guide/zh/deploy_gemini_cli_08_account_edit.webp)

1. 在 **AI 工具使用中枢网关** 区域的 **Coding agent** 标签里，打开 **Gemini CLI** 这一行的开关。

   ![Coding agent 标签，Gemini CLI 这一行的开关标红](/guide/zh/deploy_gemini_cli_09_tool_row.webp)

1. 可选：在这一行的 **模型** 里选择一个模型。保持 **网关默认** 时，Gemini CLI 使用 AI 网关的默认模型。

   ![Gemini CLI 这一行的模型选择框展开，一个模型标红](/guide/zh/deploy_gemini_cli_10_tool_model.webp)

1. 按 **保存**。

   ![账户表单底部，保存按钮标红](/guide/zh/deploy_gemini_cli_11_save.webp)

1. 回到 **Gemini CLI** 标签。账户那一行显示 **使用中枢的 AI 网关** 时，设置就生效了。开关关闭时，这一行显示 **使用自己原来的设置**。这个开关不在 Gemini CLI 标签上，改完也不用再按 **应用 Gemini CLI**。

   ![Gemini CLI 标签，账户那一行显示使用中枢的 AI 网关](/guide/zh/deploy_gemini_cli_12_switched.webp)

开关打开后，被控端修改这个账户的 `~/.gemini` 目录：它在 `.env` 和 `settings.json` 里，把中枢设为 Gemini CLI 当前使用的服务商。关闭开关后，这两个文件逐字节恢复成打开开关之前的样子，被控端再写回关闭自动更新的两项设置，见[注意](#注意)。

### 在终端里运行

开始之前，你要能打开这个系统上这个账户的终端。你可以在这个系统上直接打开终端，也可以从客户端打开，见[终端](/deploy/terminal)。

1. 打开一个新的终端。安装之前已经打开的终端还是原来的 PATH，找不到模块安装的副本，所以要新开一个。
1. 运行 `gemini`。如果这个账户的 **Gemini CLI** 开关是关闭的，第一次运行时按屏幕上的提示选择登录方式。费用由 Google 决定。

   ![终端里运行 gemini，显示第一次运行的画面](/guide/zh/deploy_gemini_cli_13_terminal.webp)

用微子的 SSH 连接时也一样，比如 `nclient ssh` 和 VS Code 的 Remote-SSH。新开的 SSH 会话会把勾选的程序排在 PATH 的最前面。勾选或取消勾选账户不会断开已经打开的 SSH 会话，这些会话保持原来的 PATH。

## 分享

Gemini CLI 没有网页，不能用[应用分享](/share/web_share)生成链接。

## 注意

在终端里运行的 Gemini CLI 能做这个账户能做的一切，包括读写这个账户的所有文件。

版本由中枢管理。中枢每天读取一次发布方的版本列表。Gemini CLI 标签上的 **自动更新** 默认打开，有新版本时，中枢把这个系统切换到最新版本，不用你按 **更新**。

被控端以每个启用账户的身份，修改它的 `~/.gemini/settings.json`，写入下面两项设置，关闭 Gemini CLI 自己的自动更新。文件里的其他设置不变。

```json
{
  "general": {
    "enableAutoUpdate": false,
    "enableAutoUpdateNotification": false
  }
}
```

如果这个文件不是 JSON 对象，或者里面有注释，被控端不修改它，只在日志里写明这个文件。这时 Gemini CLI 自己的自动更新保持打开，它会用 npm 在全局位置再安装一份 Gemini CLI。

模块自带 Node.js 24.22.3，不使用这个系统上已有的 Node.js。程序解压后占用 96 MB，Node.js 大约 190 MB。这两部分在每个系统上只有一份，所有启用的账户共用。

在 Windows 上，如果另一份 Gemini CLI 在系统 PATH 里，这个账户运行的是那一份，因为 Windows 先找系统 PATH，再找用户 PATH。如果你要让这个账户使用模块安装的副本，先卸载那一份，或者把它的目录从系统 PATH 里删除。

## 设置

下面的设置保持默认即可。

| 设置                      | 位置                                                      | 作用                                                                              |
| ------------------------- | --------------------------------------------------------- | --------------------------------------------------------------------------------- |
| **启用的账户**            | Gemini CLI 标签的 **配置**                                | 勾选的账户使用模块安装的 Gemini CLI                                               |
| **Gemini CLI** 开关和模型 | 账户表单的 **AI 工具使用中枢网关**，**Coding agent** 标签 | 让这个账户的 Gemini CLI 使用 AI 网关的模型，Gemini CLI 标签的账户那一行显示结果   |
| **自动更新**              | Gemini CLI 标签的版本这一行                               | 默认打开，中枢自动安装最新版本。用 **安装另一个版本…** 选择其他版本时，它自动关闭 |

![Gemini CLI 标签的版本这一行，自动更新按钮标红](/guide/zh/deploy_gemini_cli_14_auto_update.webp)

账户启用后，被控端按系统做下面的设置，让这个账户的 shell 先找到模块安装的副本：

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

取消勾选这个账户时，被控端从 `env.sh` 里去掉 Gemini CLI 的程序目录；在 Windows 上，从用户 PATH 里删除这个目录。[Claude Code](/deploy/claude_code)、[Codex](/deploy/codex) 和其他命令行程序也用这个 `env.sh`，也用这一行。这个账户的这些模块都不再勾选时，被控端删除这一行和 `env.sh`，账户的启动文件恢复原样。

## 卸载

在 **Gemini CLI** 标签上按 **卸载**，再在弹窗里确认。弹窗写明：每个账户在 `~/.gemini` 里的设置都保留，在本模块之外安装的 Gemini CLI 也保留。

![卸载 Gemini CLI 的弹窗，卸载按钮标红](/guide/zh/deploy_gemini_cli_15_uninstall_dialog.webp)

被控端删除模块安装的程序和它自带的 Node.js。被控端只删除名称一看就属于微子·中枢的目录。`~/.local/share`、`~/.local`、`~/.config/fish` 这类共用的目录会保留。
