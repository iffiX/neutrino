---
title: "一键部署 VSCodium"
description: "微子中枢一键安装开源的 VSCodium：Windows、macOS、Linux 都支持，网页版和桌面版一起装好，手机平板也能写代码，发个链接就能分享。"
---

# VSCodium

VSCodium 是 VSCodium 项目发布的开源 VS Code，去掉了微软的品牌和数据上报，以 MIT 许可证发布。微子·中枢安装它的两个组件：**网页服务** 在电脑、手机或平板的浏览器里使用，**桌面版** 是装在这个系统上的程序，从系统的应用菜单打开。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

网页服务每个账户运行一个实例，桌面版所有账户共用一份。它的扩展来自 Open VSX，不用接受微软的条款。VSCodium 从 0.7.8 起代替 code-server。如果你更想用微软自己的版本，可以安装 [VS Code](/deploy/vscode)。

## 支持的系统

| 系统    | 架构              | 开始支持的微子·中枢版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.7.8                   |
| Windows | amd64             | 0.7.8                   |
| macOS   | Apple 芯片、Intel | 0.7.8                   |

桌面版只能装在有桌面的系统上。没有桌面的 Linux 服务器上只装网页服务。

## 支持多账户

VSCodium 的网页服务以这个系统的默认账户运行，安装时不用选择账户。如果其他账户也要使用，按 **配置**，在 **启用的账户** 里勾选它，再按 **应用 VSCodium**，见[添加更多账户](/deploy/on_a_machine#添加更多账户)。桌面版不分账户，每个能登录这个系统的账户都能打开。

## 安装

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。
1. 在 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **VSCodium** 卡片，卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_vs_codium_01_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，VSCodium 的卡片标红](/guide/zh/deploy_vs_codium_02_catalog.webp "勾选 VSCodium")
   ![VSCodium 的卡片亮了，关闭按钮标红](/guide/zh/deploy_vs_codium_03_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **VSCodium** 这一行，右边会显示它的标签。按 **安装**。

   ![模块列表，VSCodium 这一行标红](/guide/zh/deploy_vs_codium_04_tab.webp "点 VSCodium")
   ![VSCodium 标签显示未安装，安装按钮标红](/guide/zh/deploy_vs_codium_05_install.webp "按 安装")

1. 标签会列出每一步。被控端要下载网页服务和桌面版两个压缩包，在 Windows 上桌面版是一个安装包，由系统的安装程序静默安装，通常几分钟内完成。标签变成 **已安装** 后，按 **启动**。

   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_vs_codium_06_installing.webp "安装中")
   ![标签显示已安装，启动按钮标红](/guide/zh/deploy_vs_codium_07_installed.webp "按 启动")

1. 标签变成 **运行中**，这时安装完成。**自动更新** 后面是 **网页服务** 和 **桌面版** 两个勾选框，系统能装的组件都已经勾选。没有桌面的系统上，**桌面版** 是灰色的。

   ![标签显示运行中](/guide/zh/deploy_vs_codium_17_running.webp)
   ![自动更新后面的两个组件勾选框，都已勾选](/guide/zh/deploy_vs_codium_18_components.webp "两个组件")

如果你只要其中一个，去掉另一个的勾选，被控端会卸载它，留下的那个照常运行，见[应用的分类](/deploy/app_kinds#组件)。

如果你在 Windows 上已经给整台电脑装过 VSCodium，模块不再安装桌面版，直接使用你装的那一份。这时版本锁定在你装的版本，卸载模块时也保留它。

## 使用

### 网页服务

开始之前，你要先把手机或电脑加入中枢，见[加入中枢](/access/join)。

打开客户端，进入 **应用** 页，找到 **VSCodium (lab)** 这一行，括号里是账户名。按 **使用**，按钮变成 **配置**、**打开** 和 **停止**。按 **打开**。

![客户端的应用页，使用按钮标红](/guide/zh/deploy_vs_codium_40_client_use.webp "按 使用")
![这一行有了本机地址，打开按钮标红](/guide/zh/deploy_vs_codium_41_client_open.webp "按 打开")

浏览器会打开编辑器，你不用输入密码。第一次打开时显示欢迎页，在左上角的菜单里选 **File**，再选 **Open Folder…**，选择你的项目文件夹，就能开始写代码。左上角的菜单里也有 **Terminal**，可以打开这个账户的终端。

![浏览器里的 VSCodium，显示欢迎页](/guide/zh/deploy_vs_codium_16_visitor.webp)

使用完后回到客户端按 **停止**，本机地址随即关闭。登录过期后，回到客户端再按一次 **打开**。

手机上的操作相同：在 **应用** 页按 **使用**，再按 **打开**。

### 桌面版

桌面版装在被控端这个系统上，你在这台电脑前打开它，不在电脑前时可以通过[远程桌面](/deploy/remote_desktop)打开。在 Linux 上，打开系统的应用菜单，找到 **VSCodium**；在 Windows 上，打开开始菜单，找到 **VSCodium**；在 macOS 上，打开“应用程序”文件夹，打开 **VSCodium**。

![Linux 的应用菜单，VSCodium 标红](/guide/zh/deploy_vs_codium_45_desktop_menu.webp "在应用菜单里找到 VSCodium")
![VSCodium 桌面版的窗口](/guide/zh/deploy_vs_codium_46_desktop_window.webp "VSCodium 桌面版")

每个账户打开的桌面版用自己的设置和扩展。桌面版不出现在客户端的 **应用** 页。

## 分享

VSCodium 的网页服务能用[应用分享](/share/web_share)生成链接，对方用浏览器就能打开，不用安装任何软件。

1. 在面板左侧栏点 **服务**，找到 **VSCodium (lab)** 这一行，按 **分享**。

   ![服务页，VSCodium (lab) 这一行的分享按钮标红](/guide/zh/deploy_vs_codium_12_services_share.webp)

1. 弹窗打开后，在 **名称** 里填写便于你自己识别的名称，对方看不到这个名称。下面的黄色提示说明，对方会以这个账户的身份使用这个应用。**有效期** 默认是 7 天，你可以选择其他选项。选好后按 **生成链接**。立即按 **复制**，把链接发给对方，再按 **完成** 关闭弹窗。弹窗关闭后，面板不再显示这条链接。

   ![分享弹窗，名称一栏标红](/guide/zh/deploy_vs_codium_13_share_dialog.webp "填写名称")
   ![分享弹窗填好了，生成链接按钮标红](/guide/zh/deploy_vs_codium_14_share_generate.webp "按 生成链接")
   ![分享弹窗显示链接和二维码，链接一行标红](/guide/zh/deploy_vs_codium_15_share_link.webp "按 复制")

对方打开链接后不用登录，直接进入上面的编辑器，和你使用同一个账户。

## 注意

对方打开里面的终端，就能读写这个账户的文件，也能运行命令，所以链接只发给你信任的人。

你在 VSCodium 里启动的开发服务器不会出现在客户端。如果要使用它，按[加入已有的服务](/deploy/services)声明。

Open VSX 上没有 GitHub Copilot。Claude Code、Codex、Cline、Gemini Code Assist、通义灵码这些 AI 扩展，Open VSX 上都有。

## 设置

除了启用账户，下面的设置保持默认即可。

| 设置                          | 位置                        | 作用                                                                                            |
| ----------------------------- | --------------------------- | ----------------------------------------------------------------------------------------------- |
| **启用的账户**                | 标签的 **配置**             | 每个勾选的账户运行一个网页服务实例                                                              |
| 组件勾选框                    | **自动更新** 后面           | 勾选或去掉 **网页服务**、**桌面版**，被控端补装或卸载这个组件                                   |
| **更新**、**安装另一个版本…** | 标签的状态下面              | 更换版本，步骤见[换版本](/deploy/on_a_machine#换版本)                                           |
| **AI 工具使用中枢网关**       | **可用账户** 的账户表单     | 打开一个工具的那一行，这个账户的这个工具就使用 [AI 网关](/hub/ai_gateway)，在终端里运行时也一样 |
| 扩展                          | 编辑器左边的 **Extensions** | 搜索后按 **Install**                                                                            |

## 卸载

在 **VSCodium** 标签上按 **卸载**。弹窗说明，每个账户的 VSCodium 设置和扩展都留在它的主目录里。确认后按 **卸载**。

![VSCodium 标签，卸载按钮标红](/guide/zh/deploy_vs_codium_50_uninstall.webp "按 卸载")
![卸载的弹窗，卸载按钮标红](/guide/zh/deploy_vs_codium_51_uninstall_dialog.webp "确认")

如果遇到报错，查看[故障排查](/reference/troubleshooting)。
