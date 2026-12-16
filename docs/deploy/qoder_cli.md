---
title: "一键部署 Qoder CLI"
description: "微子中枢一键安装 Qoder CLI 国际版：Windows、macOS、Linux 都支持，每个账户一份，能用中枢 AI 网关的模型，手机上开终端也能用。"
---

# Qoder CLI

Qoder CLI 是 Qoder 的命令行编程智能体，这个模块安装的是它的国际版。微子·中枢用 npm 为每个启用的账户安装一份 Qoder CLI，你在这个系统的终端里运行 `qodercli` 就能使用。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Qoder CLI 是普通程序，没有启动和停止，只在你运行它时运行。它的来源是外部源，见[应用的分类](/deploy/app_kinds)。

Qoder CLI 的版本跟随发布方。中枢每天读取一次 npm 上的版本列表，测试版不在列表里。标签上的 **自动更新** 默认打开，有新版本时中枢自动安装它。中枢测试过的版本是 1.1.108，比它新的版本标 **未测试**。如果你要关闭自动更新，按一下 **自动更新**；你用 **安装另一个版本…** 选择一个版本时，自动更新也会关闭。

## 支持的系统

| 系统                    | 架构              | 开始支持的微子·中枢版本 |
| ----------------------- | ----------------- | ----------------------- |
| Linux                   | amd64、arm64      | 0.7.0                   |
| Windows                 | amd64、arm64      | 0.7.0                   |
| macOS 13.5 或更新的版本 | Apple 芯片、Intel | 0.7.0                   |

## 支持多账户

Qoder CLI 安装给这个系统的默认账户，安装时不用选择账户。如果其他账户也要使用，按 **配置**，在 **启用的账户** 里勾选它，再按 **应用 Qoder CLI**，见[添加更多账户](/deploy/on_a_machine#添加更多账户)。每个账户有自己的一份 Qoder CLI，也有自己的 **Qoder CLI** 行，要分别打开。

## 安装

推荐先在中枢的 AI 页添加 API 密钥或订阅，见 [AI 网关](/hub/ai_gateway)，再为这个账户打开 **Qoder CLI** 这一行，Qoder CLI 就能使用中枢的模型。如果你不使用中枢的网关，跳过第一组步骤。

### 接入 AI 网关

Qoder CLI 要满足两个条件才会使用中枢的模型：你在 Qoder CLI 里登录了 Qoder 账号，而且这个账号的套餐允许使用自定义模型（BYOK）。这是 Qoder 的要求，微子·中枢无法改变。网关还没有可用的模型时，这一行的开关无法打开。

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。在 **可用账户** 里，按你要使用的账户那一行的 **编辑**，图里的账户是 lab。

   ![系统页面的可用账户，lab 这一行的编辑按钮标红](/guide/zh/deploy_qoder_cli_01_account_edit.webp)

1. 账户表单里有 **AI 工具使用中枢网关** 区域。如果它上方显示标签，先选 **Coding agent**。**Qoder CLI** 是列表的最后一行，向下滚动到它，打开它的开关。开关右边会出现模型选择框，第一项 **网关默认** 使用中枢的默认模型，你也可以选择一个具体的模型。

   ![Coding agent 列表，Qoder CLI 这一行的开关标红](/guide/zh/deploy_qoder_cli_02_coding_agent_row.webp "打开 Qoder CLI 这一行")
   ![Qoder CLI 这一行的模型选择框展开，一个模型标红](/guide/zh/deploy_qoder_cli_03_model.webp "选择模型")

1. 按表单右下角的 **保存**。这个账户那一行显示 **使用中枢的 AI 网关** 时，设置生效。

   ![lab 这一行显示使用中枢的 AI 网关](/guide/zh/deploy_qoder_cli_04_saved.webp)

### 部署模块

1. 在同一个系统页面的 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **Qoder CLI** 卡片，它在 **AI agent** 分类里。卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_qoder_cli_10_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，Qoder CLI 的卡片标红](/guide/zh/deploy_qoder_cli_11_catalog.webp "勾选 Qoder CLI")
   ![Qoder CLI 的卡片亮了，关闭按钮标红](/guide/zh/deploy_qoder_cli_12_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **Qoder CLI** 这一行，右边会显示它的标签。按 **安装**，标签会列出每一步：安装自带的 Node.js，用 npm 为每个启用的账户安装 Qoder CLI，再设置账户。

   ![模块列表，Qoder CLI 这一行标红](/guide/zh/deploy_qoder_cli_13_tab.webp "点 Qoder CLI")
   ![Qoder CLI 标签显示未安装，安装按钮标红](/guide/zh/deploy_qoder_cli_14_install.webp "按 安装")
   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_qoder_cli_15_installing.webp "安装中")

1. 标签显示 **可用** 时，安装完成。整个安装在 Linux 上约 28 秒。在开着 Microsoft Defender 的 Windows 上，最长约 5 分钟。被控端已经让默认账户的 PATH 先找到模块安装的 `qodercli`。Qoder CLI 是普通程序，标签上没有 **启动** 和 **停止**。

   ![标签显示可用，配置按钮标红](/guide/zh/deploy_qoder_cli_16_ready.webp)

如果 npm 这一步失败，标签会显示原因，比如某个地址无法连接。网络恢复后，再按一次 **安装** 就会重试。其他情况查看[故障排查](/reference/troubleshooting)。

## 使用

开始之前，你要能打开这个系统上这个账户的终端。你可以在这个系统上直接打开终端，也可以从客户端打开，见[终端](/deploy/terminal)。

1. 打开一个新的终端。安装之前已经打开的终端还是原来的 PATH，找不到模块安装的副本，所以要新开一个。
1. 运行 `qodercli`。第一次运行时，Qoder CLI 显示 **Not Login Please Auth**，要求你先登录 Qoder 账号。选择 **Sign in to continue**，按屏幕上的提示登录。登录后，如果这个账户的 **Qoder CLI** 行已经打开，而且账号的套餐允许自定义模型，Qoder CLI 默认使用你在这一行选择的模型。

   ![终端里运行 qodercli，提示先登录 Qoder 账号](/guide/zh/deploy_qoder_cli_20_terminal.webp)

在 Qoder CLI 里写下你要它做的事，按回车。它以这个账户运行，读写的是这个账户的文件。

用微子的 SSH 连接时也一样，比如 `nclient ssh` 和 VS Code 的 Remote-SSH。新开的 SSH 会话会把勾选的程序排在 PATH 的最前面。勾选或取消勾选账户不会断开已经打开的 SSH 会话，这些会话保持原来的 PATH。

## 分享

Qoder CLI 没有网页，不能用[应用分享](/share/web_share)生成链接。如果要让对方在浏览器里使用，可以分享 [code-server](/deploy/code_server)，里面有这个账户的终端。

## 注意

在终端里运行的 Qoder CLI 能做这个账户能做的一切，包括读写这个账户的所有文件。

Qoder CLI 只在登录 Qoder 账号后才能使用，中枢的模型还要求这个账号的套餐允许自定义模型（BYOK）。套餐不允许时，打开 **Qoder CLI** 这一行也无法使用中枢的模型。

这个模块只管理 Qoder CLI 的国际版，它的设置和会话在这个账户的 `~/.qoder` 里。Qoder 的国内版登录另一个服务，不在这个模块里。

模块关闭了 Qoder CLI 自己的自动更新，版本由中枢管理。被控端以这个账户的身份修改 `~/.qoder/settings.json`，把 `general.enableAutoUpdate` 设为 `false`，文件里的其他内容不变。你把它改成 `true` 后，模块下次执行任务时会把它改回 `false`。

在 Windows 上，如果另一份 Qoder CLI 在系统 PATH 里，这个账户运行的是那一份，因为 Windows 先找系统 PATH，再找用户 PATH。如果你要使用模块安装的副本，先卸载那一份，或者把它的目录从系统 PATH 里删除。

每个账户的安装约占 171 MB 磁盘。

## 设置

除了启用账户和 **Qoder CLI** 这一行，下面的设置保持默认即可。

| 设置             | 位置                                      | 作用                                                                                                                                                         |
| ---------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **启用的账户**   | Qoder CLI 标签的 **配置**                 | 每个勾选的账户用 npm 安装一份 Qoder CLI，`qodercli` 排到这个账户的 PATH 最前面                                                                               |
| **Qoder CLI** 行 | 账户表单的 **AI 工具使用中枢网关**        | 打开时，中枢在这个账户的 `~/.qoder/settings.json` 里添加中枢的服务商。关闭时，这个文件恢复成打开前的内容，被控端再写入一次 `general.enableAutoUpdate: false` |
| **自动更新**     | 标签上版本一行的 **安装另一个版本…** 后面 | 默认打开，发布方有新版本时，中枢自动安装它                                                                                                                   |

被控端怎样把 `qodercli` 排到 PATH 最前面，见 [Claude Code](/deploy/claude_code#设置) 的设置一节。

## 卸载

在 **Qoder CLI** 标签上按 **卸载**，再在弹窗里确认。弹窗写明：每个账户在 `~/.qoder` 里的设置和会话都保留，下面这个文件夹里它的 Qoder CLI 也保留：

```text
~/.local/share/neutrino/agent/qoder_cli/
```

![Qoder CLI 标签，卸载按钮标红](/guide/zh/deploy_qoder_cli_30_uninstall.webp "按 卸载")
![卸载 Qoder CLI 的弹窗，卸载按钮标红](/guide/zh/deploy_qoder_cli_31_uninstall_dialog.webp "确认")

卸载时，被控端从每个启用账户的 PATH 里去掉 `qodercli`。`~/.qoder/settings.json` 保持原样，`general.enableAutoUpdate: false` 也留在里面。卸载不改变账户表单里的 **Qoder CLI** 行，如果不再需要中枢的网关，关闭这一行。
