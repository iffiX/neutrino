---
description: "微子中枢帮你接好 Tailscale，没有公网 IP 也能让手机和笔记本在外面连回家里，在面板里填一个 OAuth 客户端就能开启。"
---

# Tailscale

Tailscale 是把你的设备组成一张虚拟网的软件，这张虚拟网叫 tailnet。中枢用你在 Tailscale 控制台创建的 OAuth 客户端加入 tailnet，客户端再连接中枢在 tailnet 里的地址。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| 免费账号的额度 | 数值                                  |
| -------------- | ------------------------------------- |
| 用户           | 最多 6 个                             |
| 带标签的设备   | 最多 50 台，中枢和每个客户端各算 1 台 |
| 用途           | 只限非商业使用                        |
| 读取日期       | 2026-12-24，以 Tailscale 官网为准     |

开始之前，你要把设备[加入中枢](/access/join)，并打开这台设备的 **虚拟网** 权限，见[客户端](/hub/clients)。客户端不需要 Tailscale 账号。

只打开 Tailscale 时，中枢不生成[应用分享](/share/web_share)的链接。一台设备同一时间只使用 [NetBird](/access/netbird)、[EasyTier](/access/easytier) 和 Tailscale 中的一个。在 iPhone 上，你要安装 Tailscale 自己的 App，见 [iOS 应用](/access/ios)。

## 在策略里添加标签

中枢和每个客户端都以一个标签加入 tailnet，本页用 `tag:neutrino`。标签要先写进 tailnet 的策略文件。

1. 打开 [Tailscale](https://login.tailscale.com/)，注册并登录，进入控制台。

1. 在左侧栏点 **Access controls**，再点 **JSON editor**。在第一行 `{` 的下面加一行，然后按 **Save**。

   ```json
   "tagOwners": {"tag:neutrino": ["autogroup:admin"]},
   ```

   ![JSON editor，新加的 tagOwners 一行和 Save 按钮标红](/guide/zh/access_tailscale_10_policy.webp)

   如果文件里已经有 `tagOwners`，不要再加一个，在原有的 `tagOwners` 里加上下面这一项。

   ```json
   "tag:neutrino": ["autogroup:admin"]
   ```

## 创建 OAuth 客户端

1. 在左侧栏点 **Settings**，再点 **Trust credentials**，然后按 **+ Credential**。

   ![Trust credentials 页，Credential 按钮标红](/guide/zh/access_tailscale_11_trust.webp)

1. 选 **OAuth**。**Description** 填写一个名称，比如 `neutrino`，再按 **Continue**。

   ![New credential 页，OAuth 和 Continue 标红](/guide/zh/access_tailscale_12_new.webp)

1. 在 **Keys** 下找到 **Auth Keys**，勾选 **Write**。在下面的 **Tags** 里选 `tag:neutrino`。其他权限都不要勾选。

   ![Auth Keys 勾选了 Write，Tags 里选了 tag:neutrino](/guide/zh/access_tailscale_13_scope.webp)

1. 按页面下面的 **Generate credential**。

   ![Generate credential 按钮标红](/guide/zh/access_tailscale_14_generate.webp)

1. 窗口显示 **Client ID** 和 **Client secret**。复制两项，因为密钥只完整显示这一次。然后按 **Done**。

   ![Credential created 窗口，客户端 ID 和密钥已涂黑](/guide/zh/access_tailscale_15_created.webp)

## 把中枢加入 tailnet

1. 在面板左侧栏点 **外部访问**，按 **添加外部访问**，勾选 **Tailscale**，再按窗口下面的 **关闭**。

   ![添加外部访问的列表，Tailscale 标红](/guide/zh/access_tailscale_01_add.webp)

1. 打开 **Tailscale** 卡片的 **启用** 开关，再按 **应用外部访问**。下面会出现 **设置**。

   ![Tailscale 卡片的启用开关标红](/guide/zh/access_tailscale_02_enable.webp)

1. 在 **设置** 里，**客户端 ID** 填写 Client ID，**标签** 填写 `tag:neutrino`，**客户端密钥** 填写 Client secret，再按 **保存 OAuth 客户端**。中枢先向 Tailscale 核对这个客户端，通过后保存，再加入 tailnet。

   ![填好的设置，保存 OAuth 客户端按钮标红，图里的值是示例](/guide/zh/access_tailscale_03_oauth.webp)

1. 等待 **Tailscale** 标题旁显示 **已连接**。**拓扑** 里显示中枢、tailnet 里的设备和局域网。

   ![Tailscale 显示已连接，拓扑里连着两台设备](/guide/zh/access_tailscale_04_connected.webp)

各状态的含义如下。

| 状态                 | 含义                                                  |
| -------------------- | ----------------------------------------------------- |
| **未连接**           | Tailscale 卡片已关闭                                  |
| **未加入**           | 中枢还没有加入 tailnet，也没有保存完整的 OAuth 客户端 |
| **保险库已锁定**     | 中枢无法读取客户端密钥                                |
| **正在连接**         | 中枢正在加入，还没有拿到地址                          |
| **已连接**           | 中枢已加入 tailnet                                    |
| **OAuth 客户端被拒** | Tailscale 不接受这个客户端 ID 或密钥                  |
| **标签不被允许**     | 这个 OAuth 客户端不能分配填写的标签                   |
| **连不上控制服务器** | 中枢无法连接 Tailscale                                |

出现 **标签不被允许** 时，检查三处标签是否一样：策略文件，OAuth 客户端的 **Tags**，面板上的 **标签**。

## 连接客户端

你不需要在客户端上填写 key。客户端第一次使用 Tailscale 时，中枢用 OAuth 客户端给它生成一个只能使用一次的 key。

打开客户端的 **中枢** 页，中枢那一行下面显示 **虚拟网 Tailscale · 未使用**。按这一行的 **配置**，在 **虚拟网** 下打开 **使用**，再按 **保存**。在 Android 上第一次连接时，系统会弹出 **网络连接请求**，按 **确定**。

![配置弹窗，虚拟网下的使用开关标红](/guide/zh/access_tailscale_08_client_connect.webp "打开 使用")
![中枢那一行显示已连接 · Tailscale，下面显示虚拟网 Tailscale 已连接和地址](/guide/zh/access_tailscale_09_client_connected.webp "显示 已连接")

虚拟网这一行显示 **已连接** 和地址，就说明连接成功。Tailscale 控制台的 **Machines** 页里，每个客户端都会显示在中枢旁边。

如果客户端要换用 NetBird 或 EasyTier，先在 **配置** 里关闭 **使用** 并保存。等虚拟网这一行显示 **未使用** 后，再在 **使用** 旁边选择。

## 后续维护

**节点** 一栏列出 tailnet 里的每台设备。

**网络** 页 **开放范围** 里这张虚拟网的开关默认打开。关闭后，tailnet 里的设备无法连接中枢。

**局域网路由** 列出中枢所在的子网。如果你要让 tailnet 里的设备访问这些子网，在控制台的 **Machines** 里打开中枢那一行的菜单，选 **Edit route settings**，批准每个子网，步骤见[访问没有安装被控端的设备](/deploy/without_agent)。

![局域网路由一栏](/guide/zh/access_tailscale_05_routes.webp)

如果你要更换密钥，在 **客户端密钥** 一行按 **替换**，粘贴新密钥后按 **保存 OAuth 客户端**。如果你要删除已保存的密钥，按 **忘掉**，再在弹窗里按 **忘掉**。中枢仍在 tailnet 里，但在保存新密钥之前，新的客户端无法加入。

如果你要退出，按 **离开**，再在弹窗里按 **离开**。中枢会离开 tailnet，并删掉 OAuth 客户端。这时只通过 Tailscale 连接的设备无法连接中枢。然后到控制台的 **Machines** 删除中枢的旧记录。

## 修改 Tailscale 分配的地址

中枢报 `overlay_subnet_overlap`，说 Tailscale 的地址和这个系统的网络或另一个虚拟网重叠时，你要在 Tailscale 控制台里给中枢换一个地址。中枢不修改 Tailscale 那边的设置。Tailscale 的地址在 `100.64.0.0/10` 里，NetBird 的也是。

1. 用管理员账号登录 Tailscale 控制台，打开 **Machines** 页。
1. 打开中枢那一行的菜单，选修改 IPv4 地址的那一项，填写 `100.64.0.0/10` 里一个不重叠的地址，再保存。
1. 回到面板，等待 **Tailscale** 标题旁重新显示 **已连接**。

如果要让以后加入的设备都从一个较小的网段取地址，可以在策略文件的 `nodeAttrs` 里设置 `ipPool`。详细说明见 [Tailscale 的文档](https://tailscale.com/kb/1304/ip-pool)。
