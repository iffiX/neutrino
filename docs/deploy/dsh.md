---
title: "一键部署 DeepSeek Harness"
description: "微子中枢一键部署 DeepSeek Harness：Windows、macOS、Linux 都能装，浏览器里用 DeepSeek 编程智能体，接中枢网关。"
---

# DeepSeek Harness

DeepSeek Harness 是 DeepSeek 出的编程智能体，你在浏览器里和它对话，它在这个系统上读写代码、运行命令。微子·中枢为一个账户安装它，你从客户端打开它的网页。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.4" />

每个启用的账户运行一个实例。它的来源是外部源，种类是账户服务，见[应用的分类](/deploy/app_kinds)。**安装另一个版本…** 的列表里是 0.3.0 及以上的版本，包括预览版，中枢测试过的是 0.3.0-rc.4。[自动更新](/deploy/on_a_machine#自动更新) 默认打开。升到 0.3.0 以后不能退回 0.2.x。DeepSeek Harness 以 MIT 许可证发布。

## 支持的系统

| 系统                    | 架构              | 开始支持的微子·中枢版本 |
| ----------------------- | ----------------- | ----------------------- |
| Linux                   | amd64、arm64      | 0.6.4                   |
| Windows                 | amd64、arm64      | 0.6.4                   |
| macOS 13.5 或更新的版本 | Apple 芯片、Intel | 0.6.4                   |

## 支持多账户

DeepSeek Harness 以这个系统的默认账户运行，安装时不用选择账户。如果其他账户也要使用，按 **配置**，在 **启用的账户** 里勾选它，再按 **应用 DeepSeek Harness**，见[添加更多账户](/deploy/on_a_machine#添加更多账户)。

## 安装

DeepSeek Harness 要连接模型才能工作。推荐的做法是在中枢的 AI 页添加 API 密钥或订阅，再编辑这个账户，在 **AI 工具使用中枢网关** 的 **Coding agent** 下，打开 **DeepSeek Harness**，见 [AI 网关](/hub/ai_gateway)。你也可以以后在它自己的模型页里添加服务商。

1. 在浏览器里打开面板并登录，再到左侧栏的下半部分，点你要安装到的系统。
1. 在 **模块配置** 区域，按 **+ 添加模块**。在弹窗里勾选 **DeepSeek Harness** 卡片，卡片亮起后按 **关闭**。

   ![模块列表，添加模块按钮标红](/guide/zh/deploy_dsh_01_add_module.webp "按 + 添加模块")
   ![添加模块的弹窗，DeepSeek Harness 的卡片标红](/guide/zh/deploy_dsh_02_catalog.webp "勾选 DeepSeek Harness")
   ![DeepSeek Harness 的卡片亮了，关闭按钮标红](/guide/zh/deploy_dsh_03_catalog_ticked.webp "按 关闭")

1. 弹窗关闭后，在左边的列表里点 **DeepSeek Harness** 这一行，右边会显示它的标签。按 **安装**。

   ![模块列表，DeepSeek Harness 这一行标红](/guide/zh/deploy_dsh_04_tab.webp "点 DeepSeek Harness")
   ![DeepSeek Harness 标签显示未安装，安装按钮标红](/guide/zh/deploy_dsh_05_install.webp "按 安装")

1. 标签会列出每一步：安装自带的 Node.js，再检查安装结果，只要几秒钟。标签变成 **已安装** 后，按 **启动**。

   ![标签显示安装中，下面列出每一步](/guide/zh/deploy_dsh_06_installing.webp "安装中")
   ![标签显示已安装，启动按钮标红](/guide/zh/deploy_dsh_07_installed.webp "按 启动")

1. 第一次启动时，被控端先用 npm 为每个启用的账户安装 DeepSeek Harness，再设置账户并启动。标签依次显示 **启动中** 和 **安装中**，中间可能短暂显示 **已停止**，最后变成 **运行中**，这时安装完成。npm 这一步通常要一分钟左右，Windows 上开着 Microsoft Defender 时要七八分钟。

   ![标签显示运行中](/guide/zh/deploy_dsh_17_running.webp)

如果 npm 这一步失败，标签会显示原因，比如某个地址无法连接。网络恢复后，再按一次 **启动** 就会重试。其他情况查看[故障排查](/reference/troubleshooting)。

## 使用

开始之前，你要先把手机或电脑加入中枢，见[加入中枢](/access/join)。

打开客户端，进入 **应用** 页，找到 **DeepSeek Harness (lab)** 这一行，括号里是账户名。按 **使用**，按钮变成 **配置**、**打开** 和 **停止**。按 **打开**。

![客户端的应用页，使用按钮标红](/guide/zh/deploy_dsh_40_client_use.webp "按 使用")
![这一行有了本机地址，打开按钮标红](/guide/zh/deploy_dsh_41_client_open.webp "按 打开")

浏览器会打开 DeepSeek Harness，你不用输入密码。第一次打开时会先弹出预览版说明，按 **继续**。第一次使用时，在输入框旁边的模型列表里选择一个中枢的模型，它们在 **Neutrino** 下面。选过的模型以后是新会话的默认模型。

![模型列表展开，Neutrino 下的一个模型标红](/guide/zh/deploy_dsh_20_model.webp "选择中枢的模型")
![DeepSeek Harness 回答了第一个问题](/guide/zh/deploy_dsh_21_answer.webp "开始对话")

在输入框里写下你要它做的事，按发送。它以这个账户运行，读写的是这个账户的文件。

如果你在这个账户里自己装过 `dsh`，两者共用 `~/.dsh` 这个文件夹，设置和会话都是同一份。

使用完后回到客户端按 **停止**。手机上的操作相同：在 **应用** 页按 **使用**，再按 **打开**。

## 分享

DeepSeek Harness 能用[应用分享](/share/web_share)生成链接，对方用浏览器就能打开。

1. 在面板左侧栏点 **服务**，找到 **DeepSeek Harness (lab)** 这一行，按 **分享**。

   ![服务页，DeepSeek Harness (lab) 这一行的分享按钮标红](/guide/zh/deploy_dsh_12_services_share.webp)

1. 弹窗打开后，在 **名称** 里填写便于你自己识别的名称，对方看不到这个名称。下面的黄色提示说明，对方会以这个账户的身份使用这个应用。**有效期** 默认是 7 天，你可以选择其他选项。选好后按 **生成链接**。立即按 **复制**，把链接发给对方，再按 **完成** 关闭弹窗。弹窗关闭后，面板不再显示这条链接。

   ![分享弹窗，名称一栏标红](/guide/zh/deploy_dsh_13_share_dialog.webp "填写名称")
   ![分享弹窗填好了，生成链接按钮标红](/guide/zh/deploy_dsh_14_share_generate.webp "按 生成链接")
   ![分享弹窗显示链接和二维码，链接一行标红](/guide/zh/deploy_dsh_15_share_link.webp "按 复制")

对方打开链接后不用登录，和你使用同一个账户、同一份会话和同样的模型额度。

## 注意

会话里的智能体以这个账户运行，能读写它的文件，也能运行命令，对方同样能做这些操作，所以链接只发给你信任的人。

在 Linux 上，DeepSeek Harness 每次启动时把登录口令写进系统日志。属于 `adm`、`systemd-journal` 或 `wheel` 组的账户能读系统日志，所以能登录别人正在运行的实例。macOS 和 Windows 上的日志只有这个账户自己能读。

如果这个账户的主目录里有 `.env` 文件，并且文件里设置了影响程序启动或联网的变量，DeepSeek Harness 无法启动。这时去掉这些变量，再按 **启动**。

在 Windows 上，每个实例在这个账户自己的桌面会话里运行，所以自动操作电脑的功能可以使用。这个账户登录了这个系统的桌面时，实例才运行。账户没有登录桌面时，面板显示 **lab 没有登录这个系统的桌面。**，客户端里不能使用这一行。账户下次登录桌面时，实例自动启动。

在 macOS 上，自动操作电脑要在系统设置里允许 **辅助功能** 和 **屏幕录制**，要由坐在这台电脑前的人操作。按 DeepSeek Harness 自己的指引操作，允许屏幕录制后，macOS 会要求退出并重新打开它的辅助程序。

在 Linux 上，DeepSeek Harness 没有自动操作电脑的功能。它预览 Office 文档时使用系统的字体，系统里没有中文字体时，中文显示为空白。在 Ubuntu 和 Debian 上，运行下面的命令安装中文字体：

```bash
sudo apt install fonts-noto-cjk
```

每个账户的安装约占 850 MB 磁盘，每个运行中的实例空闲时约占 460 MB 内存。

## 设置

除了启用账户，下面的设置保持默认即可。

| 设置                                              | 位置                    | 作用                                                                                                                                                            |
| ------------------------------------------------- | ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **启用的账户**                                    | 标签的 **配置**         | 每个勾选的账户运行一个实例                                                                                                                                      |
| **AI 工具使用中枢网关** 里的 **DeepSeek Harness** | **可用账户** 的账户表单 | 打开时，中枢在这个账户的 DeepSeek Harness 里添加服务商 **Neutrino**，里面是 [AI 网关](/hub/ai_gateway) 的模型。关闭时只删除这个服务商，你自己添加的服务商都保留 |

## 卸载

在 **DeepSeek Harness** 标签上按 **卸载**。弹窗说明，每个账户的 `~/.dsh` 和它的安装文件夹都保留，会话和设置在 `~/.dsh` 里。确认后按 **卸载**。

![DeepSeek Harness 标签，卸载按钮标红](/guide/zh/deploy_dsh_50_uninstall.webp "按 卸载")
![卸载的弹窗，卸载按钮标红](/guide/zh/deploy_dsh_51_uninstall_dialog.webp "确认")

卸载时，中枢先从每个账户的 `~/.dsh` 里删除它添加的服务商和密钥，其他内容不变。
