---
description: "微子中枢把家里会变的公网地址自动写进你的域名，手机和笔记本在外面用域名连回家，支持 Cloudflare 等四家 DNS 服务商。"
---

# DDNS

DDNS 是用域名连接中枢的外部访问方式。中枢把公网地址写进你的域名的 A 记录和 AAAA 记录，地址变化后自动更新，设备通过这个域名连接中枢。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

中枢支持四家 DNS 服务商：Cloudflare、阿里云 DNS、腾讯云 DNSPod 和 Hurricane Electric。连接不经过第三方服务器，外部网络的访客也能打开分享链接。

## 开始之前

- 你的宽带有公网地址，地址变化也没有关系。确认方法见[直连](/access/direct)。
- 你在路由器上设置了端口转发，把路由器的一个对外端口转发到中枢的连接端口。连接端口在面板 **网络** 页的 **端口** 一节，默认是 8443，对外端口通常也用 8443。设置方法也在直连那一页。
- 你有一个域名，它的 DNS 由上面四家中的一家管理。中枢只写入你指定的一个名称，比如 `home.example.com`，这个名称下不能已有 CNAME 记录。

## 在面板上开启 DDNS

1. 在面板左侧栏点 **外部访问**，按 **添加外部访问**，勾选 **DDNS**，再按窗口下面的 **关闭**。

   ![添加外部访问的列表，DDNS 标红](/guide/zh/access_ddns_01_add.webp)

1. 打开 **DDNS** 卡片的 **启用** 开关，再按 **应用外部访问**。

   ![DDNS 卡片的启用开关标红](/guide/zh/access_ddns_02_enable.webp)

1. 卡片下面出现 **状态** 和 **设置**，状态显示 **未配置**。

   ![状态一节显示未配置](/guide/zh/access_ddns_03_status.webp)

## 准备服务商的密钥

在 **设置** 一节的 **服务商** 里选择管理你的域名的那一家，再按下面对应的小节获取密钥，填到面板上。

![服务商的列表，四家服务商标红](/guide/zh/access_ddns_10_provider.webp)

### Cloudflare

Cloudflare 使用 API 令牌。这个令牌要有两项权限：Zone / DNS / Edit，以及 Zone / Zone / Read。

1. 登录 [Cloudflare](https://dash.cloudflare.com/)，打开用户设置，在 **API credentials** 下点 **API tokens**，再按 **Create token**。

   ![API tokens 页，Create token 按钮标红](/guide/zh/access_ddns_30_cloudflare_tokens.webp)

1. **Token name** 填写 `neutrino`。在 **Policies** 里保持 **Include** 和 **All zones**，也可以只选你的域名。在搜索框输入 `DNS`，勾选 **DNS** 一行的 **Edit** 和 **Zone** 一行的 **Read**。

   ![权限列表，DNS 的 Edit 和 Zone 的 Read 已勾选并标红](/guide/zh/access_ddns_31_cloudflare_permissions.webp)

1. 按页面最下面的按钮创建令牌，复制页面显示的令牌。令牌只显示这一次。

1. 回到面板，**服务商** 选 **Cloudflare**，把令牌粘贴到 **API 令牌**。

   ![服务商是 Cloudflare，API 令牌一行标红](/guide/zh/access_ddns_19_cloudflare.webp)

### 阿里云 DNS

阿里云使用 RAM 用户的 AccessKey。这个 RAM 用户要有 AliyunDNSFullAccess 权限。

1. 登录阿里云，打开 **云解析 DNS** 控制台的 **公网权威解析**。如果你的域名不在列表里，按 **添加域名**。

   ![公网权威解析页，添加域名按钮标红](/guide/zh/access_ddns_20_add_domain.webp)

1. 填写你的域名，**绑定实例** 选 **免费版**，再按 **确定**。如果域名不是在阿里云注册的，到注册商把它的 DNS 服务器改成阿里云给出的地址。

   ![绑定实例的列表，免费版标红](/guide/zh/access_ddns_21_free_plan.webp "选择 免费版")
   ![添加域名的窗口，确定按钮标红](/guide/zh/access_ddns_22_domain_confirm.webp "按 确定")

1. 打开 **RAM 访问控制** 的 **用户** 页，按 **创建用户**。

   ![RAM 的用户页，创建用户按钮标红](/guide/zh/access_ddns_23_ram_users.webp)

1. **登录名称** 填写 `neutrino-ddns`。在 **访问配置** 里勾选 **使用永久 AccessKey 访问**，再勾选 **我确认必须创建 AccessKey**，然后按 **确定**。阿里云会发验证码到你的手机，完成验证。

   ![创建用户的表单，确定按钮标红](/guide/zh/access_ddns_24_create_user.webp)

1. 页面显示新用户的两项密钥：**AccessKey ID**、**AccessKey Secret**。离开这个页面以后 Secret 无法再查看，所以现在就复制这两项。

   ![创建结果，AccessKey ID 和 AccessKey Secret 已遮住](/guide/zh/access_ddns_25_accesskey.webp)

1. 回到 **用户** 页，在 `neutrino-ddns` 这一行按 **新增授权**。

   ![用户列表，新增授权标红](/guide/zh/access_ddns_26_grant.webp)

1. 在 **权限策略** 里搜索 `AliyunDNSFullAccess`，勾选它，再按 **确认新增授权**。

   ![勾选了 AliyunDNSFullAccess](/guide/zh/access_ddns_27_policy.webp "勾选 AliyunDNSFullAccess")
   ![确认新增授权按钮标红](/guide/zh/access_ddns_28_confirm_grant.webp "按 确认新增授权")

1. 回到面板，**服务商** 选 **阿里云 DNS**，填写 **AccessKey ID** 和 **AccessKey Secret**。

   ![服务商是阿里云 DNS，AccessKey ID 一行标红](/guide/zh/access_ddns_29_aliyun.webp)

### 腾讯云 DNSPod

DNSPod 使用 CAM 子用户的 SecretId 和 SecretKey。这个子用户要有 QcloudDNSPodFullAccess 权限，你的域名也要已经添加到 DNSPod。

1. 登录腾讯云，打开 **访问管理** 的 **用户列表**，按 **新建用户**，再按 **快速创建**。

   ![新建用户页，快速创建标红](/guide/zh/access_ddns_30_quick_create.webp)

1. 用户名填写 `neutrino-ddns`，访问方式选择编程访问，用户权限只保留 QcloudDNSPodFullAccess，然后按 **创建用户**。

1. 页面显示 **成功新建用户**。复制 **SecretId**，再按 **显示**，复制 SecretKey。SecretKey 只在创建时显示。

   ![成功新建用户，SecretId 和 SecretKey 已遮住](/guide/zh/access_ddns_31_created.webp)

1. 回到面板，**服务商** 选 **腾讯云 DNSPod**，填写 **SecretId** 和 **SecretKey**。

   ![服务商是腾讯云 DNSPod，SecretId 一行标红](/guide/zh/access_ddns_39_dnspod.webp)

### Hurricane Electric

Hurricane Electric 的免费 DNS 在 dns.he.net。它不提供列出域名的接口，所以你要先建好记录，再把记录的 DDNS 密钥和完整名称填到面板上。

1. 登录 [dns.he.net](https://dns.he.net/)，在左侧点 **Add a new domain**。页面列出 ns1.he.net 到 ns5.he.net，你要到注册商把域名的 DNS 服务器改成这五个。

   ![Hurricane Electric 的首页，Add a new domain 标红](/guide/zh/access_ddns_40_add_domain.webp)

1. 在 **Domain Name** 填写域名，再按 **Add Domain!**。你也可以填写一个已经委派给 Hurricane Electric 的子域名，比如下图的 `hetest.neutrinohub.net`。

   ![填写了域名，Add Domain! 标红](/guide/zh/access_ddns_41_domain_name.webp)

1. 在域名这一行点编辑图标，再点 **New A**。

   ![域名列表，编辑图标标红](/guide/zh/access_ddns_42_edit_zone.webp "点编辑图标")
   ![域名的记录页，New A 标红](/guide/zh/access_ddns_43_new_a.webp "点 New A")

1. **Name** 填写完整名称，比如 `home.hetest.neutrinohub.net`。**IPv4 Address** 先填写 `192.0.2.1`，中枢会改成真实地址。勾选 **Enable entry for dynamic dns**，再按 **Submit**。如果你还要 AAAA 记录，用 **New AAAA** 在同一个名称再建一条，同样勾选这一项。

   ![A 记录的表单，Enable entry for dynamic dns 标红](/guide/zh/access_ddns_44_a_record.webp)

1. 在新记录这一行的 **DDNS** 一列点刷新图标，按 **Generate a key**，复制生成的密钥，再按 **Submit**。

   ![新记录的 DDNS 图标标红](/guide/zh/access_ddns_45_ddns_key.webp "点 DDNS 图标")
   ![Generate a key 按钮标红](/guide/zh/access_ddns_46_generate_key.webp "按 Generate a key")
   ![密钥已遮住，Submit 按钮标红](/guide/zh/access_ddns_47_key_submit.webp "复制密钥后按 Submit")

1. 回到面板，**服务商** 选 **Hurricane Electric**，把密钥填到 **DDNS 密钥**，**主机名** 填写记录的完整名称。

   ![服务商是 Hurricane Electric，主机名一行标红](/guide/zh/access_ddns_49_he.webp)

## 选择域名并应用

1. 如果服务商是 Cloudflare、阿里云 DNS 或腾讯云 DNSPod，先按 **应用 DDNS** 保存密钥。**域名** 会列出这个密钥能管理的域名，选择你的域名，再在 **子域名** 填写一个名称，比如 `home`，下面会显示 **完整主机名**。在 **子域名** 填写 `@` 表示域名本身。Hurricane Electric 已经填好 **主机名**，跳过这一步。

   ![域名的列表，example.com 标红](/guide/zh/access_ddns_50_zone.webp)

1. **对外端口** 填写路由器转发的对外端口，默认是 8443。**更新 IPv4（A 记录）** 写入宽带的公网 IPv4 地址。**更新 IPv6（AAAA 记录）** 写入中枢所在电脑自己的 IPv6 地址，如果这台电脑没有公网 IPv6 地址，关闭这个开关。然后按 **应用 DDNS**。

   ![填好的设置，应用 DDNS 按钮标红](/guide/zh/access_ddns_52_apply.webp)

1. 状态先显示 **更新中**，然后变成 **已更新**。**当前 IPv4** 和 **当前 IPv6** 是记录里的地址，**客户端连接地址** 是设备使用的地址。

   ![状态显示已更新，下面是两个地址和客户端连接地址](/guide/zh/access_ddns_53_updated.webp)

如果 **域名** 的位置显示一句权限说明，表示这个密钥读不了域名列表。按这句话给密钥加上权限，再按一次 **应用 DDNS**。

各状态的含义如下。

| 状态             | 含义                                               |
| ---------------- | -------------------------------------------------- |
| **未配置**       | 密钥、域名、子域名或主机名还没填，或两个开关都关闭 |
| **保险库已锁定** | 中枢无法读取保存的密钥                             |
| **更新中**       | 设置改动后，第一次更新还没有完成                   |
| **已更新**       | 记录里已经是中枢现在的地址                         |
| **更新失败**     | 服务商没有写入记录，状态下面显示服务商返回的原因   |

更新失败时，按原因查看[故障排查](/reference/troubleshooting)。

## 验证连接

已加入的设备会自动获取这个域名，你不用重新加入。关闭手机的 Wi-Fi，用移动网络打开客户端，在中枢那一行按 **详情**。如果 **各条通路** 里 DDNS 那一行显示 **握手完成**，就说明配置成功。

![客户端详情的各条通路，DDNS 一行标红](/guide/zh/access_ddns_60_client_paths.webp)

## 后续维护

- **公网地址变化：** 中枢在 5 分钟内把新地址写进记录，你不用操作。
- **修改连接端口：** 修改 **网络** 页的连接端口后，路由器的端口转发也要一起修改。
- **暂停使用：** 关闭卡片的 **启用**，再按 **应用外部访问**。设置会保留。
- **更换密钥：** 在密钥那一行按 **替换** 填写新密钥，或者按 **忘掉** 删除它。删除以后中枢不再更新记录。
- **不再使用这个域名：** 关闭 DDNS 或删除密钥都不会删除服务商那里的记录，你要到服务商的控制台自己删除。
