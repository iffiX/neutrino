---
title: "一键部署 Grok Build 桌面端"
description: "微子中枢一键安装 xAI 的 Grok Build 桌面编辑器，原名 Cursor：Windows、macOS、Linux 都支持，每个账户都能从应用菜单打开。"
---

# Grok Build 桌面端

原名 Cursor 的 Grok Build 桌面端是 xAI 的桌面代码编辑器。微子·中枢为整个系统安装一份，这个系统上的每个账户都能从应用菜单打开它。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Grok Build 桌面端是普通程序，没有启动和停止，只在你打开它时运行。它的来源是外部源，标签上有 **无校验值** 小标签，因为 xAI 没有公布安装文件的校验值，见[应用的分类](/deploy/app_kinds#无校验值)。它是 xAI 的专有软件，使用时遵守 xAI 的条款。命令行里的 Grok Build 是另一个模块，见 [Grok Build](/deploy/grok_build)。

## 支持的系统

| 系统                  | 架构              | 开始支持的微子·中枢版本 |
| --------------------- | ----------------- | ----------------------- |
| Linux                 | amd64、arm64      | 0.7.8                   |
| Windows               | amd64、arm64      | 0.7.8                   |
| macOS 12 或更新的版本 | Apple 芯片、Intel | 0.7.8                   |

Grok Build 桌面端只能装在有桌面的系统上。没有桌面的 Linux 服务器上，它的卡片是灰色的。

## 安装

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。
1. 在 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **Grok Build 桌面端** 卡片，卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_grok_build_desktop_01_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，Grok Build 桌面端的卡片标红](/guide/zh/deploy_grok_build_desktop_02_catalog.webp "勾选 Grok Build 桌面端")
   ![Grok Build 桌面端的卡片亮了，关闭按钮标红](/guide/zh/deploy_grok_build_desktop_03_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **Grok Build 桌面端** 这一行，右边会显示它的标签。按 **安装**，标签会列出每一步。

   ![模块列表，Grok Build 桌面端这一行标红](/guide/zh/deploy_grok_build_desktop_04_tab.webp "点 Grok Build 桌面端")
   ![Grok Build 桌面端标签显示未安装，安装按钮标红](/guide/zh/deploy_grok_build_desktop_05_install.webp "按 安装")
   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_grok_build_desktop_06_installing.webp "安装中")

1. 被控端从 xAI 下载安装文件：Linux 上是一个 AppImage，macOS 上是一个磁盘映像，Windows 上是一个安装程序，由系统静默安装到 `C:\Program Files\cursor\`。安装文件有几百 MB，通常几分钟内完成。标签显示 **可用**，这时安装完成。Grok Build 桌面端是普通程序，标签上没有 **启动** 和 **停止**。

   ![标签显示可用](/guide/zh/deploy_grok_build_desktop_07_installed.webp)

如果你在 Windows 上已经给整台电脑装过 Grok Build，模块不再安装自己的那一份，直接使用你装的。这时版本锁定在你装的版本，自动更新也跳过它，卸载模块时保留你装的那一份。只给一个账户装的 Grok Build 不受影响，模块会在旁边装自己的一份。

## 使用

Grok Build 桌面端装在被控端这个系统上，你在这台电脑前打开它，不在电脑前时可以通过[远程桌面](/deploy/remote_desktop)打开。在 Linux 上，打开系统的应用菜单，找到 **Grok Build**；在 Windows 上，打开开始菜单，找到 **Grok Build**；在 macOS 上，打开“应用程序”文件夹，打开 **Grok Build**。

![Linux 的应用菜单，Grok Build 标红](/guide/zh/deploy_grok_build_desktop_45_desktop_menu.webp "在应用菜单里找到 Grok Build")
![Grok Build 桌面端的窗口](/guide/zh/deploy_grok_build_desktop_46_desktop_window.webp "Grok Build 桌面端")

第一次打开时，按窗口里的提示登录你的 xAI 账号。Grok Build 桌面端不经过微子·中枢的 AI 网关，用的是你在它里面登录的账号。每个账户的设置和扩展存在它自己的 `~/.cursor` 里。

## 分享

Grok Build 桌面端没有网页，不能用[应用分享](/share/web_share)生成链接。如果你要在浏览器里写代码并分享，可以安装 [VSCodium](/deploy/vs_codium) 或 [OpenIDEA](/deploy/openidea)。

## 注意

Grok Build 桌面端带有自己的更新程序，微子·中枢不关闭它。要换成面板上列出的版本，用 **安装另一个版本…**。

## 设置

Grok Build 桌面端没有要配置的账户和选项。

| 设置                          | 位置           | 作用                                                  |
| ----------------------------- | -------------- | ----------------------------------------------------- |
| **更新**、**安装另一个版本…** | 标签的状态下面 | 更换版本，步骤见[换版本](/deploy/on_a_machine#换版本) |

## 卸载

在 **Grok Build 桌面端** 标签上按 **卸载**，再在弹窗里确认。弹窗说明，每个账户在 `~/.cursor` 里的设置和扩展都保留，项目也保留。

![卸载 Grok Build 桌面端的弹窗，卸载按钮标红](/guide/zh/deploy_grok_build_desktop_14_uninstall_dialog.webp)

卸载会删掉快捷方式和模块的程序目录。在 Windows 上，被控端还运行 Grok Build 自带的卸载程序。

如果遇到报错，查看[故障排查](/reference/troubleshooting)。
