---
title: "一键部署 CodeBuddy Code"
description: "微子中枢一键部署 CodeBuddy Code：Windows、macOS、Linux 都能装，浏览器里用腾讯的编程智能体，能接中枢 AI 网关。"
---

# CodeBuddy Code

CodeBuddy Code 是腾讯的编程智能体，你在浏览器里或者终端里和它对话，它在这个系统上读写代码、运行命令。微子·中枢为每个启用的账户安装并运行一个 CodeBuddy Code 网页，你从客户端打开它，也能在这个账户的终端里运行 `codebuddy`。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

它的来源是外部源，种类是账户服务，见[应用的分类](/deploy/app_kinds)。CodeBuddy Code 使用腾讯自己的许可证，许可证的名称写在它的 README 里。

CodeBuddy Code 的版本跟随发布方。中枢每天读取一次 npm 上的版本列表，标签上的 **自动更新** 默认打开，有新版本时中枢自动安装它。中枢测试过的版本是 2.190.0，比它新的版本标 **未测试**。如果你要关闭自动更新，按一下 **自动更新**；你用 **安装另一个版本…** 选择一个版本时，自动更新也会关闭。

## 支持的系统

| 系统                    | 架构              | 开始支持的微子·中枢版本 |
| ----------------------- | ----------------- | ----------------------- |
| Linux                   | amd64、arm64      | 0.7.0                   |
| Windows                 | amd64、arm64      | 0.7.0                   |
| macOS 13.5 或更新的版本 | Apple 芯片、Intel | 0.7.0                   |

## 支持多账户

CodeBuddy Code 以这个系统的默认账户运行，安装时不用选择账户。如果其他账户也要使用，按 **配置**，在 **启用的账户** 里勾选它，再按 **应用 CodeBuddy Code**，见[添加更多账户](/deploy/on_a_machine#添加更多账户)。每个账户自己有一份 CodeBuddy Code，也有自己的 **CodeBuddy Code** 行，要分别打开。

## 安装

CodeBuddy Code 要连接模型才能工作。推荐的做法是先在中枢的 AI 页添加 API 密钥或订阅，见 [AI 网关](/hub/ai_gateway)，再为这个账户打开 **CodeBuddy Code** 这一行。如果你不使用中枢的网关，跳过第一组步骤，以后在它的网页里登录你的 CodeBuddy 账号。

### 接入 AI 网关

网关还没有可用的模型时，这一行的开关无法打开。打开或关闭这一行时，中枢会重启这个账户的 CodeBuddy Code 服务，网页上正在进行的对话会中断。

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。在 **可用账户** 里，按你要使用的账户那一行的 **编辑**，图里的账户是 lab。

   ![系统页面的可用账户，lab 这一行的编辑按钮标红](/guide/zh/deploy_codebuddy_code_01_account_edit.webp)

1. 账户表单里有 **AI 工具使用中枢网关** 区域。如果它上方显示标签，先选 **Coding agent**。列表一次显示八行，向下滚动到 **CodeBuddy Code** 这一行，打开它的开关。开关右边会出现模型选择框，第一项 **网关默认** 使用中枢的默认模型，你也可以选择一个具体的模型。

   ![Coding agent 列表，CodeBuddy Code 这一行的开关标红](/guide/zh/deploy_codebuddy_code_02_coding_agent_row.webp "打开 CodeBuddy Code 这一行")
   ![CodeBuddy Code 这一行的模型选择框展开，一个模型标红](/guide/zh/deploy_codebuddy_code_03_model.webp "选择模型")

1. 按表单右下角的 **保存**。这个账户那一行显示 **使用中枢的 AI 网关** 时，设置生效。

   ![lab 这一行显示使用中枢的 AI 网关](/guide/zh/deploy_codebuddy_code_04_saved.webp)

### 部署模块

1. 在同一个系统页面的 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **CodeBuddy Code** 卡片，它在 **AI agent** 分类里。卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_codebuddy_code_10_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，CodeBuddy Code 的卡片标红](/guide/zh/deploy_codebuddy_code_11_catalog.webp "勾选 CodeBuddy Code")
   ![CodeBuddy Code 的卡片亮了，关闭按钮标红](/guide/zh/deploy_codebuddy_code_12_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **CodeBuddy Code** 这一行，右边会显示它的标签。按 **安装**。

   ![模块列表，CodeBuddy Code 这一行标红](/guide/zh/deploy_codebuddy_code_13_tab.webp "点 CodeBuddy Code")
   ![CodeBuddy Code 标签显示未安装，安装按钮标红](/guide/zh/deploy_codebuddy_code_14_install.webp "按 安装")

1. 标签会列出每一步：安装自带的 Node.js，再检查安装结果。标签变成 **已安装** 后，按 **启动**。

   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_codebuddy_code_15_installing.webp "安装中")
   ![标签显示已安装，启动按钮标红](/guide/zh/deploy_codebuddy_code_16_installed.webp "按 启动")

1. 第一次启动时，被控端先用 npm 为每个启用的账户安装 CodeBuddy Code，再设置账户并启动。标签依次显示 **启动中** 和 **安装中**，最后变成 **运行中**，这时安装完成。npm 这一步在 Linux 上约 43 秒，Windows 上开着 Microsoft Defender 时约 7 分钟。

   ![标签显示运行中](/guide/zh/deploy_codebuddy_code_17_running.webp)

如果 npm 这一步失败，标签会显示原因，比如某个地址无法连接。网络恢复后，再按一次 **启动** 就会重试。其他情况查看[故障排查](/reference/troubleshooting)。

## 使用

开始之前，你要先把手机或电脑加入中枢，见[加入中枢](/access/join)。

打开客户端，进入 **应用** 页，找到 **CodeBuddy Code (lab)** 这一行，括号里是账户名。按 **使用**，按钮变成 **配置**、**打开** 和 **停止**。按 **打开**。

![客户端的应用页，使用按钮标红](/guide/zh/deploy_codebuddy_code_20_client_use.webp "按 使用")
![这一行有了本机地址，打开按钮标红](/guide/zh/deploy_codebuddy_code_21_client_open.webp "按 打开")

浏览器会打开 CodeBuddy Code 的网页，你不用输入网页的密码。这个账户的 **CodeBuddy Code** 行打开时，网页直接进入对话，使用中枢的模型，不用登录 CodeBuddy 账号，默认模型是你在这一行选择的模型。这一行关闭时，网页先显示 CodeBuddy Code 的登录页。如果你自己在 `settings.json` 里设置过模型，CodeBuddy Code 使用你设置的模型。

![CodeBuddy Code 的对话页，输入框标红](/guide/zh/deploy_codebuddy_code_22_page.webp "在输入框里写下要做的事")

在输入框里写下你要它做的事，按发送。它以这个账户运行，读写的是这个账户的文件。

![CodeBuddy Code 回答了第一个问题](/guide/zh/deploy_codebuddy_code_23_answer.webp "开始对话")

你也可以在终端里使用 CodeBuddy Code。打开这个账户的一个新终端，运行 `codebuddy`。安装之前已经打开的终端还是原来的 PATH，找不到模块安装的 `codebuddy`。终端可以在这个系统上直接打开，也可以从客户端打开，见[终端](/deploy/terminal)。

第一次在一个文件夹里运行时，CodeBuddy Code 先询问是否信任这个文件夹。选择 **Trust folder only**，按回车；按 Esc 会退出。

![终端里运行 codebuddy，询问是否信任这个文件夹](/guide/zh/deploy_codebuddy_code_25_terminal.webp)

网页和 `codebuddy` 命令共用 `~/.codebuddy` 文件夹，设置和会话都是同一份。

使用完后回到客户端按 **停止**。手机上的操作相同：在 **应用** 页按 **使用**，再按 **打开**。

## 分享

CodeBuddy Code 能用[应用分享](/share/web_share)生成链接，对方用浏览器就能打开。

1. 在面板左侧栏点 **服务**，找到 **CodeBuddy Code (lab)** 这一行，按 **分享**。

   ![服务页，CodeBuddy Code (lab) 这一行的分享按钮标红](/guide/zh/deploy_codebuddy_code_30_services_share.webp)

1. 弹窗打开后，在 **名称** 里填写便于你自己识别的名称，对方看不到这个名称。下面的黄色提示说明，对方会以这个账户的身份使用这个应用。**有效期** 默认是 7 天，你可以选择其他选项。选好后按 **生成链接**。立即按 **复制**，把链接发给对方，再按 **完成** 关闭弹窗。弹窗关闭后，面板不再显示这条链接。

   ![分享弹窗，名称一栏标红](/guide/zh/deploy_codebuddy_code_31_share_dialog.webp "填写名称")
   ![分享弹窗填好了，生成链接按钮标红](/guide/zh/deploy_codebuddy_code_32_share_generate.webp "按 生成链接")
   ![分享弹窗显示链接和二维码，链接一行标红](/guide/zh/deploy_codebuddy_code_33_share_link.webp "按 复制")

对方打开链接后不用登录，和你使用同一个账户、同一份会话和同样的模型额度。

## 注意

会话里的智能体以这个账户运行，能读写它的文件，也能运行命令，对方同样能做这些操作，所以链接只发给你信任的人。

打开或关闭账户表单里的 **CodeBuddy Code** 行，会重启这个账户的 CodeBuddy Code 服务，网页上正在进行的对话会中断。改这一行之前，先等对话结束。

模块安装的 CodeBuddy Code 关闭了它自己的自动更新，版本由中枢管理。

每个账户的安装约占 542 MB 磁盘。

在 Windows 上，如果另一份 CodeBuddy Code 在系统 PATH 里，这个账户的终端运行的是那一份，因为 Windows 先找系统 PATH，再找用户 PATH。如果你要使用模块安装的 `codebuddy`，先卸载那一份，或者把它的目录从系统 PATH 里删除。

## 设置

除了启用账户和 **CodeBuddy Code** 这一行，下面的设置保持默认即可。

| 设置                  | 位置                                      | 作用                                                                                                                                                  |
| --------------------- | ----------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **启用的账户**        | 标签的 **配置**                           | 每个勾选的账户安装一份 CodeBuddy Code，运行一个实例，`codebuddy` 也排到这个账户的 PATH 最前面                                                         |
| **CodeBuddy Code** 行 | 账户表单的 **AI 工具使用中枢网关**        | 打开时，中枢在这个账户的 `~/.codebuddy/models.json` 里添加中枢的模型，你自己的模型都保留。关闭时，`models.json` 和 `settings.json` 恢复成打开前的内容 |
| **自动更新**          | 标签上版本一行的 **安装另一个版本…** 后面 | 默认打开，发布方有新版本时，中枢自动安装它                                                                                                            |

被控端怎样把 `codebuddy` 排到 PATH 最前面，见 [Claude Code](/deploy/claude_code#设置) 的设置一节。

## 卸载

在 **CodeBuddy Code** 标签上按 **卸载**。弹窗写明：每个账户在 `~/.codebuddy` 里的设置和会话都保留，下面这个文件夹里它的 CodeBuddy Code 也保留：

```text
~/.local/share/neutrino/agent/codebuddy_code/
```

确认后按 **卸载**。

![CodeBuddy Code 标签，卸载按钮标红](/guide/zh/deploy_codebuddy_code_40_uninstall.webp "按 卸载")
![卸载的弹窗，卸载按钮标红](/guide/zh/deploy_codebuddy_code_41_uninstall_dialog.webp "确认")

卸载时，被控端删除每个实例和自带的 Node.js，并从每个启用账户的 PATH 里去掉 `codebuddy`。卸载不改变账户表单里的 **CodeBuddy Code** 行。如果不再需要中枢的网关，关闭这一行，`~/.codebuddy` 里的这两个文件就会恢复原样。
