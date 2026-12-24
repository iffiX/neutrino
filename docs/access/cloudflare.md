---
description: "微子中枢帮你经 Cloudflare 连回家里，用你自己的域名，没有公网 IP 也能让手机和笔记本在外面访问家里的电脑。"
---

# Cloudflare Tunnel

Cloudflare Tunnel 是 Cloudflare 的隧道服务。中枢运行 cloudflared，它和 Cloudflare 的网络保持连接，客户端经你域名下的一个主机名连到中枢。中枢自己创建隧道和这个主机名的 DNS 记录。设备和中枢之间的内容已加密，Cloudflare 无法读取。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| 免费账号的额度 | 数值                               |
| -------------- | ---------------------------------- |
| 隧道           | 免费账号可以使用，中枢使用 1 条    |
| 域名           | 要一个已添加到 Cloudflare 的域名   |
| 读取日期       | 2026-12-24，以 Cloudflare 官网为准 |

开始之前，你要有一个 Cloudflare 账号，并把一个域名添加到这个账号。只打开 Cloudflare Tunnel 时，中枢不生成[应用分享](/share/web_share)的链接。

## 创建 API 令牌

中枢用 API 令牌创建隧道和 DNS 记录。这个令牌要有三项权限：Account / Cloudflare Tunnel / Edit，Zone / DNS / Edit，Zone / Zone / Read。

1. 登录 [Cloudflare](https://dash.cloudflare.com/)，打开用户设置，在 **API credentials** 下点 **API tokens**，再按 **Create token**。

   ![API tokens 页，Create token 按钮标红](/guide/zh/access_cloudflare_10_tokens.webp)

1. **Token name** 填写 `neutrino`。在 **Policies** 的区域权限里保持 **Include** 和 **All zones**，也可以只选你的域名。在搜索框输入 `DNS`，勾选 **DNS** 一行的 **Edit** 和 **Zone** 一行的 **Read**。

   ![区域权限，DNS 的 Edit 和 Zone 的 Read 已勾选并标红](/guide/zh/access_cloudflare_11_zone_policy.webp)

1. 按 **Add new policy**，加一条账户权限。保持 **Include** 和 **All accounts**，在搜索框输入 `Cloudflare Tunnel`，勾选 **Cloudflare Tunnel** 一行的 **Edit**。**Token expiration** 保持 **No expiration**。

   ![账户权限，Cloudflare Tunnel 的 Edit 已勾选并标红](/guide/zh/access_cloudflare_12_account_policy.webp)

1. 进入 **Token Summary** 页，核对两条权限，再按 **Create Token**。

   ![Token Summary 页列出两条权限，Create Token 按钮标红](/guide/zh/access_cloudflare_13_summary.webp)

1. 复制页面显示的令牌。令牌只显示这一次。

## 在面板上开启

1. 在面板左侧栏点 **外部访问**，按 **添加外部访问**，勾选 **Cloudflare Tunnel**，再按窗口下面的 **关闭**。

   ![添加外部访问的列表，Cloudflare Tunnel 标红](/guide/zh/access_cloudflare_01_add.webp)

1. 打开 **Cloudflare Tunnel** 卡片的 **启用** 开关，再按 **应用外部访问**。卡片下面出现 **状态** 和 **设置**，状态显示 **未配置**。

   ![Cloudflare Tunnel 卡片的启用开关标红](/guide/zh/access_cloudflare_02_enable.webp)

1. 把令牌粘贴到 **API 令牌**，再按 **应用 Cloudflare Tunnel**。中枢向 Cloudflare 核对令牌，通过后保存，并在 **域名** 里列出令牌能读的域名。

   ![API 令牌一行标红，图里的令牌是示例](/guide/zh/access_cloudflare_03_token.webp)

1. **域名** 选你的域名，**子域名** 填写一个名称，比如 `hub`。下面会显示完整主机名，比如 `hub.example.com`。再按 **应用 Cloudflare Tunnel**。中枢创建隧道和这个主机名的 DNS 记录，然后连接。

   ![选了 example.com，子域名是 hub，应用 Cloudflare Tunnel 按钮标红](/guide/zh/access_cloudflare_04_domain.webp)

1. 等待状态变成 **已连上**。**客户端连接地址** 显示 `cf://` 加主机名，**连接** 显示 cloudflared 连着的 Cloudflare 机房。

   ![状态显示已连上，客户端连接地址是示例](/guide/zh/access_cloudflare_05_connected.webp)

各状态的含义如下。

| 状态               | 含义                                                    |
| ------------------ | ------------------------------------------------------- |
| **已关闭**         | Cloudflare Tunnel 卡片已关闭                            |
| **未配置**         | 还没有保存令牌，或还没有选择域名和子域名                |
| **保险库已锁定**   | 中枢无法读取令牌                                        |
| **连接中**         | cloudflared 在运行，还没有连上 Cloudflare               |
| **已连上**         | cloudflared 至少连着一个 Cloudflare 机房                |
| **令牌被拒绝**     | Cloudflare 不接受这个令牌。检查令牌的三项权限           |
| **主机名已被占用** | 这个主机名已有一条不是中枢创建的 DNS 记录。换一个子域名 |
| **出错**           | cloudflared 停止运行了                                  |

中枢不会替换不是它创建的 DNS 记录，因为这条记录可能属于你的网站或其他服务。

## 验证连接

已加入的设备会自动获取这个地址，你不用重新加入。在客户端中枢那一行按 **详情**。如果 **各条通路** 里 Cloudflare 那一行显示 **握手完成**，就说明配置成功。

![客户端详情的各条通路，Cloudflare 一行标红](/guide/zh/access_cloudflare_30_client_paths.webp)

## 后续维护

- **更换主机名：** 选择新的域名或子域名，再按 **应用 Cloudflare Tunnel**。中枢建好新的 DNS 记录后，删除旧的那条。
- **暂停使用：** 关闭卡片的 **启用**，cloudflared 停止运行，隧道和 DNS 记录都会保留。
- **不再使用：** 在 **API 令牌** 一行按 **忘掉**，再在弹窗里按 **忘掉**。中枢会在 Cloudflare 删除隧道和它的 DNS 记录，通过 Cloudflare 连接的客户端会断开。令牌本身要到 Cloudflare 的 **API tokens** 页删除。
- **更换令牌：** 在 **API 令牌** 一行按 **替换**，粘贴新令牌后按 **应用 Cloudflare Tunnel**。

只通过 Cloudflare Tunnel 连接的客户端，在你关闭这种方式后无法再连接中枢。之后它要经其他方式连上中枢一次，才能再拿到这个地址。
