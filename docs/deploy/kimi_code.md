---
title: "一键部署 Kimi Code"
description: "微子中枢一键部署 Kimi Code：Windows、macOS、Linux 都能装，每个账户一个网页，手机和笔记本随时打开，能用中枢 AI 网关的模型。"
---

# Kimi Code

Kimi Code 是 Moonshot AI 的开源编程智能体，你在浏览器里或者终端里给它布置任务，它在这个系统上读写代码、运行命令。微子·中枢为每个启用的账户运行一个 Kimi Code 网页，你从客户端打开它，也能在这个账户的终端里运行 `kimi`。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

它的来源是外部源，种类是账户服务，见[应用的分类](/deploy/app_kinds)。Kimi Code 以 MIT 许可证发布。

Kimi Code 的版本跟随发布方。中枢每天读取一次发布方的版本列表，标签上的 **自动更新** 默认打开，有新版本时中枢自动安装它。中枢测试过的版本是 2.9.1，比它新的版本标 **未测试**。如果你要关闭自动更新，按一下 **自动更新**；你用 **安装另一个版本…** 选择一个版本时，自动更新也会关闭。

## 支持的系统

| 系统    | 架构              | 开始支持的微子·中枢版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.7.0                   |
| Windows | amd64、arm64      | 0.7.0                   |
| macOS   | Apple 芯片、Intel | 0.7.0                   |

## 支持多账户

Kimi Code 以这个系统的默认账户运行，安装时不用选择账户。如果其他账户也要使用，按 **配置**，在 **启用的账户** 里勾选它，再按 **应用 Kimi Code**，见[添加更多账户](/deploy/on_a_machine#添加更多账户)。每个账户的 **Kimi Code** 行要分别打开，才会使用中枢的 AI 网关。

## 安装

Kimi Code 要连接模型才能工作。推荐的做法是先在中枢的 AI 页添加 API 密钥或订阅，见 [AI 网关](/hub/ai_gateway)，再为这个账户打开 **Kimi Code** 这一行。如果你不使用中枢的网关，跳过第一组步骤，以后在 Kimi Code 里登录 Kimi 账号或者填写密钥。

### 接入 AI 网关

网关还没有可用的模型时，这一行的开关无法打开。

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。在 **可用账户** 里，按你要使用的账户那一行的 **编辑**，图里的账户是 lab。

   ![系统页面的可用账户，lab 这一行的编辑按钮标红](/guide/zh/deploy_kimi_code_01_account_edit.webp)

1. 账户表单里有 **AI 工具使用中枢网关** 区域。如果它上方显示标签，先选 **Coding agent**。列表一次显示八行，向下滚动到 **Kimi Code** 这一行，打开它的开关。开关右边会出现模型选择框，第一项 **网关默认** 使用中枢的默认模型，你也可以选择一个具体的模型。

   ![Coding agent 列表，Kimi Code 这一行的开关标红](/guide/zh/deploy_kimi_code_02_coding_agent_row.webp "打开 Kimi Code 这一行")
   ![Kimi Code 这一行的模型选择框展开，一个模型标红](/guide/zh/deploy_kimi_code_03_model.webp "选择模型")

1. 按表单右下角的 **保存**。这个账户那一行显示 **使用中枢的 AI 网关** 时，设置生效。

   ![lab 这一行显示使用中枢的 AI 网关](/guide/zh/deploy_kimi_code_04_saved.webp)

### 部署模块

1. 在同一个系统页面的 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **Kimi Code** 卡片，它在 **AI agent** 分类里。卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_kimi_code_10_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，Kimi Code 的卡片标红](/guide/zh/deploy_kimi_code_11_catalog.webp "勾选 Kimi Code")
   ![Kimi Code 的卡片亮了，关闭按钮标红](/guide/zh/deploy_kimi_code_12_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **Kimi Code** 这一行，右边会显示它的标签。按 **安装**。

   ![模块列表，Kimi Code 这一行标红](/guide/zh/deploy_kimi_code_13_tab.webp "点 Kimi Code")
   ![Kimi Code 标签显示未安装，安装按钮标红](/guide/zh/deploy_kimi_code_14_install.webp "按 安装")

1. 标签会列出每一步。被控端下载 Kimi Code 的程序包，linux-x64 的包约 62 MiB，解压后约 196 MB，每个系统只解压一份。标签变成 **已安装** 后，按 **启动**。

   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_kimi_code_15_installing.webp "安装中")
   ![标签显示已安装，启动按钮标红](/guide/zh/deploy_kimi_code_16_installed.webp "按 启动")

1. 被控端先设置每个启用的账户，再启动它的实例。某个版本第一次启动时，Kimi Code 要解压约 34 MB 的网页文件，放在账户的 `~/.cache/kimi-code` 里，在 Linux 上约 11 秒。标签变成 **运行中** 时，安装完成。版本一行显示已安装的版本。**自动更新** 打开时，这是发布方最新的版本。

   ![标签显示运行中](/guide/zh/deploy_kimi_code_17_running.webp)

如果下载失败，标签会显示原因，比如某个地址无法连接。网络恢复后，再按一次 **安装** 就会重试。其他情况查看[故障排查](/reference/troubleshooting)。

## 使用

开始之前，你要先把手机或电脑加入中枢，见[加入中枢](/access/join)。

打开客户端，进入 **应用** 页，找到 **Kimi Code (lab)** 这一行，括号里是账户名。按 **使用**，按钮变成 **配置**、**打开** 和 **停止**。按 **打开**。

![客户端的应用页，使用按钮标红](/guide/zh/deploy_kimi_code_20_client_use.webp "按 使用")
![这一行有了本机地址，打开按钮标红](/guide/zh/deploy_kimi_code_21_client_open.webp "按 打开")

浏览器会打开 Kimi Code 的网页，你不用输入密码。第一次打开时，按下面的顺序完成设置：

1. 在 **欢迎使用 Kimi Code** 这一步，选择 **语言** 和 **外观**（**跟随系统**、**月之亮面** 或 **月之暗面**），再按 **继续**。你也可以按 **跳过**。
1. 在 **选择配置模型** 这一步，如果这个账户的 **Kimi Code** 行已经打开，中枢的模型已经在 Kimi Code 里，按 **跳过，稍后再说**。如果这一行关闭，选择 **使用 kimi.com 账号登录**、**使用 kimi.ai 账号登录** 或 **添加自定义供应商**。
1. 发送第一条消息前，Kimi Code 显示 **请先选择工作空间**，要求你先选择一个文件夹作为工作区。按 **新建项目**，**项目所在主机** 选择 **本机**，再填写 **项目名称** 和 **项目目录**。
1. Kimi Code 询问是否 **信任此项目**，选择 **A. 信任此项目**。

设置完成后，网页显示项目和输入框，输入框下面是当前使用的模型。在输入框里写下你要它做的事，按发送。它以这个账户运行，读写的是这个账户的文件。浏览器保存登录 7 天，过期后在客户端再按一次 **打开**。

![Kimi Code 的网页，输入框标红](/guide/zh/deploy_kimi_code_22_page.webp "Kimi Code 的网页")
![Kimi Code 回答了第一个问题](/guide/zh/deploy_kimi_code_23_answer.webp "开始对话")

你也可以在终端里使用 Kimi Code。打开这个账户的一个新终端，运行 `kimi`。安装之前已经打开的终端还是原来的 PATH，找不到模块安装的 `kimi`。终端可以在这个系统上直接打开，也可以从客户端打开，见[终端](/deploy/terminal)。

第一次在一个文件夹里运行时，Kimi Code 询问 **Trust this project?**。选择 **Trust and continue**，按回车；选择 **Exit** 会退出。

![终端里运行 kimi，显示 Trust this project 的提问](/guide/zh/deploy_kimi_code_25_terminal.webp)

网页和 `kimi` 命令共用这个账户的 `~/.kimi-code` 文件夹，设置和会话都是同一份。

使用完后回到客户端按 **停止**。手机上的操作相同：在 **应用** 页按 **使用**，再按 **打开**。

## 分享

Kimi Code 能用[应用分享](/share/web_share)生成链接，对方用浏览器就能打开。

1. 在面板左侧栏点 **服务**，找到 **Kimi Code (lab)** 这一行，按 **分享**。

   ![服务页，Kimi Code (lab) 这一行的分享按钮标红](/guide/zh/deploy_kimi_code_30_services_share.webp)

1. 弹窗打开后，在 **名称** 里填写便于你自己识别的名称，对方看不到这个名称。下面的黄色提示说明，对方会以这个账户的身份使用这个应用。**有效期** 默认是 7 天，你可以选择其他选项。选好后按 **生成链接**。立即按 **复制**，把链接发给对方，再按 **完成** 关闭弹窗。弹窗关闭后，面板不再显示这条链接。

   ![分享弹窗，名称一栏标红](/guide/zh/deploy_kimi_code_31_share_dialog.webp "填写名称")
   ![分享弹窗填好了，生成链接按钮标红](/guide/zh/deploy_kimi_code_32_share_generate.webp "按 生成链接")
   ![分享弹窗显示链接和二维码，链接一行标红](/guide/zh/deploy_kimi_code_33_share_link.webp "按 复制")

对方打开链接后不用登录，和你使用同一个账户、同一份会话和同样的模型额度。

## 注意

会话里的智能体以这个账户运行，能读写它的文件，也能运行命令，对方同样能做这些操作，所以链接只发给你信任的人。

被控端每次启动实例前，把网页的令牌写进这个账户的 `~/.kimi-code/server.token`。你在这个账户里自己运行 `kimi web` 时，它使用同一个令牌。

模块安装的 Kimi Code 关闭了它自己的自动更新，版本由中枢管理。

在 Windows 上，如果另一份 Kimi Code 在系统 PATH 里，这个账户的终端运行的是那一份，因为 Windows 先找系统 PATH，再找用户 PATH。如果你要使用模块安装的 `kimi`，先卸载那一份，或者把它的目录从系统 PATH 里删除。

## 设置

除了启用账户和 **Kimi Code** 这一行，下面的设置保持默认即可。

| 设置             | 位置                                      | 作用                                                                                                                             |
| ---------------- | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| **启用的账户**   | 标签的 **配置**                           | 每个勾选的账户运行一个实例，`kimi` 也排到这个账户的 PATH 最前面                                                                  |
| **Kimi Code** 行 | 账户表单的 **AI 工具使用中枢网关**        | 打开时，中枢在这个账户的 `~/.kimi-code/config.toml` 里添加中枢的服务商，你自己的服务商都保留。关闭时，这个文件恢复成打开前的内容 |
| **自动更新**     | 标签上版本一行的 **安装另一个版本…** 后面 | 默认打开，发布方有新版本时，中枢自动安装它                                                                                       |

被控端怎样把 `kimi` 排到 PATH 最前面，见 [Claude Code](/deploy/claude_code#设置) 的设置一节。

## 卸载

在 **Kimi Code** 标签上按 **卸载**。弹窗写明：每个账户在 `~/.kimi-code` 里的设置和会话都保留，在本模块之外安装的 Kimi Code 也保留。确认后按 **卸载**。

![Kimi Code 标签，卸载按钮标红](/guide/zh/deploy_kimi_code_40_uninstall.webp "按 卸载")
![卸载的弹窗，卸载按钮标红](/guide/zh/deploy_kimi_code_41_uninstall_dialog.webp "确认")

卸载时，被控端删除每个实例和模块安装的程序，并从每个启用账户的 PATH 里去掉 `kimi`。卸载不改变账户表单里的 **Kimi Code** 行。如果不再需要中枢的网关，关闭这一行，`~/.kimi-code/config.toml` 就会恢复原样。
