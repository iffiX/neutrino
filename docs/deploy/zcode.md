---
title: "一键部署 ZCode"
description: "微子中枢一键安装智谱 Z.ai 的桌面编程智能体 ZCode：Windows、macOS、Linux 都支持，每个账户都能打开，模型走中枢的 AI 网关。"
---

# ZCode

ZCode 是智谱 Z.ai 发布的桌面编程智能体，你在它的窗口里和 AI 对话，让它读写代码、运行命令。微子·中枢为整个系统安装一份，这个系统上的每个账户都能从应用菜单打开它。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

ZCode 是普通程序，没有启动和停止，只在你打开它时运行。它的来源是外部源，安装文件来自 Z.ai 的下载服务器，见[应用的分类](/deploy/app_kinds)。它是 Z.ai 的专有软件，使用时遵守 Z.ai 的条款。

## 支持的系统

| 系统                  | 架构              | 开始支持的微子·中枢版本 |
| --------------------- | ----------------- | ----------------------- |
| Linux                 | amd64、arm64      | 0.7.8                   |
| Windows               | amd64、arm64      | 0.7.8                   |
| macOS 13 或更新的版本 | Apple 芯片、Intel | 0.7.8                   |

ZCode 只能装在有桌面的系统上。没有桌面的 Linux 服务器上，它的卡片是灰色的。

## 安装

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。
1. 在 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **ZCode** 卡片，卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_zcode_01_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，ZCode 的卡片标红](/guide/zh/deploy_zcode_02_catalog.webp "勾选 ZCode")
   ![ZCode 的卡片亮了，关闭按钮标红](/guide/zh/deploy_zcode_03_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **ZCode** 这一行，右边会显示它的标签。按 **安装**，标签会列出每一步。

   ![模块列表，ZCode 这一行标红](/guide/zh/deploy_zcode_04_tab.webp "点 ZCode")
   ![ZCode 标签显示未安装，安装按钮标红](/guide/zh/deploy_zcode_05_install.webp "按 安装")
   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_zcode_06_installing.webp "安装中")

1. 被控端从 Z.ai 下载安装文件：Linux 上是一个 AppImage，macOS 上是一个磁盘映像，Windows 上是一个安装程序。被控端只从里面取出程序，复制到模块的程序目录，安装程序本身不运行。标签显示 **可用**，这时安装完成。ZCode 是普通程序，标签上没有 **启动** 和 **停止**。

   ![标签显示可用](/guide/zh/deploy_zcode_07_installed.webp)

## 使用

ZCode 装在被控端这个系统上，你在这台电脑前打开它，不在电脑前时可以通过[远程桌面](/deploy/remote_desktop)打开。在 Linux 上，打开系统的应用菜单，找到 **ZCode**；在 Windows 上，打开开始菜单，找到 **ZCode**；在 macOS 上，打开“应用程序”文件夹，打开 **ZCode**。

![Linux 的应用菜单，ZCode 标红](/guide/zh/deploy_zcode_45_desktop_menu.webp "在应用菜单里找到 ZCode")
![ZCode 的窗口](/guide/zh/deploy_zcode_46_desktop_window.webp "ZCode")

要让 ZCode 用中枢的模型，在面板的 **可用账户** 里打开这个账户的表单，在 **AI 工具使用中枢网关** 里打开 **ZCode** 这一行，再按 **保存**。这个账户打开的 ZCode 就使用 [AI 网关](/hub/ai_gateway) 里的模型，不用在 ZCode 里另外填密钥。

![账户表单，AI 工具使用中枢网关里的 ZCode 一行标红](/guide/zh/deploy_zcode_47_gateway.webp "打开 ZCode 这一行")

每个账户的设置和会话存在它自己的 `~/.zcode` 里。

## 分享

ZCode 没有网页，不能用[应用分享](/share/web_share)生成链接。如果你要在浏览器里使用编程智能体并分享，可以安装 [OpenIDEA](/deploy/openidea)、[CloudCLI](/deploy/cloudcli) 或 [Codeg](/deploy/codeg)。

## 注意

ZCode 能在这个账户里运行命令、读写文件，和你自己在终端里操作一样。

ZCode 带有自己的更新程序，微子·中枢不关闭它。要换成面板上列出的版本，用 **安装另一个版本…**。

## 设置

ZCode 的标签上没有要配置的账户和选项，下面两项在别的地方设置。

| 设置                          | 位置                    | 作用                                                                      |
| ----------------------------- | ----------------------- | ------------------------------------------------------------------------- |
| **更新**、**安装另一个版本…** | 标签的状态下面          | 更换版本，步骤见[换版本](/deploy/on_a_machine#换版本)                     |
| **AI 工具使用中枢网关**       | **可用账户** 的账户表单 | 打开 **ZCode** 这一行，这个账户的 ZCode 就使用 [AI 网关](/hub/ai_gateway) |

## 卸载

在 **ZCode** 标签上按 **卸载**，再在弹窗里确认。弹窗说明，每个账户在 `~/.zcode` 里的设置和会话都保留。

![卸载 ZCode 的弹窗，卸载按钮标红](/guide/zh/deploy_zcode_14_uninstall_dialog.webp)

卸载会删掉快捷方式和模块的程序目录。

如果遇到报错，查看[故障排查](/reference/troubleshooting)。
