---
description: "微子中枢按屏幕上的提示和错误码列出每个问题的原因和解决办法。"
---

# 故障排查

你可以按屏幕上的提示或错误码，在下面的条目里查到原因和解决办法。

条目按界面分组，每条先写原因，再写解决办法。你可以按 Ctrl+F 搜索屏幕上的文字和错误码。最常见的条目如下。

- [**多次失败后已锁定。**](#面板访问和登录)：运行 `sudo nhub unlock`
- [忘记面板密码](#面板访问和登录)：运行 `sudo nhub reset password`
- [**中枢未响应**](#客户端-中枢一行)：先确认中枢正在运行，再打开一种外部访问，见[外部访问：选择一种方式](/access/ways_in)
- [**中枢密钥不符**](#客户端-中枢一行)：中枢重置过，按 **离开**，再用新链接加入
- [`agent_offline`](#通用错误)：到那个系统上运行 `sudo nagent status`
- [`download_failed`](#系统页-安装、启动、卸载)：检查那个系统和中枢的网络
- [**这个链接已失效。**](#分享链接)：分享已结束，重新生成一条分享链接

![客户端的中枢页，这一行显示中枢密钥不符](/guide/zh/reference_troubleshooting_01_untrusted.webp)

## 通用错误

### `agent_offline`

你要使用的系统现在没有连接中枢。

1. 到那个系统上运行 `sudo nagent status`，查看 `service` 和 `heartbeat` 两行。
1. 如果服务已停止，运行 `sudo nagent start`。
1. 回到面板，等这个系统变成在线，再重新操作。

### `hub_unreachable`

无法连接中枢的连接端口，这个端口默认是 8443。

1. 确认中枢所在的电脑已开机，再运行 `nhub status`，`transport` 这一行应该显示 `running`。
1. 如果你不在中枢所在的局域网，确认 **外部访问** 页打开了一种方式。
1. 到 **网络** 页查看 **开放范围**，你使用的网络要打开。

### `permission_denied`

这个客户端没有这类权限，或者权限不包括那个系统。

到面板 **客户端** 页，按这一行的 **权限**，打开对应的权限，再按 **应用权限**。

### `control_unavailable`

中枢正忙，没有及时响应。这不算失败，程序会自动重试，你不用操作。

### `result_too_large`

这个系统返回的结果超过了一条记录最多能装的 65536 字节（64 KiB），被控端改为返回这个代码。面板显示 **这个系统返回的结果超过了一条记录最多能装的 65536 字节。**

### `vault_locked`

这个系统上没有保险库的工作密钥，所以中枢无法读取凭据。

到 **设置** 页恢复一份备份，并填写做这份备份时的保险库口令。

## 面板访问和登录

### 浏览器打不开面板地址

可能的原因是服务没有运行、端口已修改，或者你的设备不在开放范围内。

1. 在中枢所在的电脑上运行 `nhub status`，`web` 这一行应该显示 `running`。
1. 运行 `sudo nhub open --print`，查看面板当前的地址。
1. 进入面板后，到 **网络** 页查看 **端口** 和 **开放范围**。

### 修改面板端口或者切换 HTTPS 后退出了登录

切换会结束所有会话，这是正常现象。在跳转到的新地址重新登录。

### **浏览器里的旧会话挡住了这次登录。**

浏览器还保留着 HTTPS 端口的旧登录记录。按 **清掉旧会话**，再登录。

### **多次失败后已锁定。**

你连续输错了密码。在中枢所在的电脑上运行 `sudo nhub unlock`，SSH 封禁也会一起解除。

### 忘记面板密码

面板密码无法读取，只能更换。

1. 在中枢所在的电脑上运行 `sudo nhub reset password`。
1. 输入 `y`，再输入新密码。所有人都会退出登录，之后用新密码重新登录。

### 忘记保险库口令

用旧口令创建的备份无法打开，运行中的中枢不受影响。

1. 运行 `sudo nhub vault rekey`，设置新口令。
1. 到 **设置** 页下载一份新备份，以后使用这一份。

### `setup_in_progress`

这个中枢的向导已经在运行。等向导结束，或者回到向导页面继续操作。

## 面板的 HTTPS 证书

下面的条目只和面板的 HTTPS 端口有关，和设备连接中枢无关。

### 浏览器提示证书不可信

你还没有在这台设备上安装中枢的证书。到 **设置** 页按 **安装证书**，按步骤操作，再重启浏览器。

### **开启 HTTPS** 是灰色的，显示 **先安装证书并重启浏览器。**

这个浏览器不信任中枢的证书。

1. 到 **设置** 页按 **安装证书**，按步骤操作，再重启浏览器。
1. 用 `http://` 地址打开面板，再按 **开启 HTTPS**。

### 同一台电脑上 Firefox 报警，Chrome 不报警

Firefox 有自己的证书列表，所以你要按 **安装证书** 里 Firefox 的步骤再操作一次。

### 修改设置后每个浏览器都报警

有人按过 **重新生成证书**。这时每台设备都要重新安装证书，再重启浏览器。

### 浏览器提示证书属于其他名称

地址栏的地址不在证书上，证书不包含公网地址。改用证书上列出的名称或者地址打开。

### `https_authority_missing`

这个中枢还没有证书颁发机构，先到 **设置** 页生成。

### `https_reset_over_https`

只能从 HTTP 地址重新生成证书。用 `http://` 地址打开面板，再操作一次。

## 设置页和向导

恢复备份时，错误码可能以 `backup_` 或 `vault_passphrase_` 开头。这表示中枢没有恢复任何内容，你的设置保持不变。这一节最后三个错误码出现在更新中枢时。

### `backup_wrong_extension`

你选择的不是面板导出的备份文件。改选面板下载的备份文件。

### `backup_unrecognized`、`backup_corrupt`

中枢无法识别这个文件，或者文件已经损坏。换一份备份。

### `backup_mode_unavailable`

这个中枢没有备份里的网络模式。换一份备份，或者换对应版本的中枢。

### `vault_passphrase_needed`、`vault_passphrase_wrong`

你没有填写口令，或者口令错误。填写做这份备份时的保险库口令。

### 文件已恢复，弹窗提示应用未完成

文件已经恢复，但生效的某一步失败了。按弹窗显示的原因处理，再运行 `sudo nhub apply`。

### `health_gate_failed`

新版本没有在限定时间内响应，所以中枢已恢复旧版本。查看日志找到原因，再更新一次。

### `disk_space_short`

磁盘空间不足，无法保存新版本。释放空间后再更新。

### `release_major`

新的大版本不能在面板上直接升级。按升级说明手动操作，比如[从 0.5 升级](/hub/upgrade)。

## 凭据页

### `key_is_public`

你粘贴的是公钥。这里要粘贴配对的私钥，也就是不带 `.pub` 的文件。

### `key_passphrase_needed`

这个私钥有口令保护，你要同时填写口令。

## 被控端页

### `unsupported_remote_install`

**用 SSH 添加** 只能安装到 Linux。这时先在那个系统上安装被控端，再改用 **用链接添加**。

### `key_passphrase_not_stored`

**用 SSH 添加** 或 **重新安装** 的弹窗显示 **这个密钥有口令保护，中枢打不开它。请在凭据页带上口令添加这个密钥。** 中枢存着这个密钥，但没有它的口令。到 **凭据** 页按 **添加密钥**，粘贴私钥并填写 **密钥口令**，再在弹窗里选择这条新密钥。

### `install_credentials_invalid`

那个系统不接受这份登录信息。核对用户名、密钥或者密码。

### `agent_package_missing`

中枢没有这个平台的被控端安装包。到那个系统上用安装脚本安装。

### `transport_key_missing`

连接端口还没有就绪。稍后再生成链接。

### `wol_no_mac`

这个系统没有上报过 MAC 地址，所以无法唤醒。让它上线一次后，以后就能唤醒。

### `reinstall_failed`、`update_failed`

被控端重新安装或者更新失败。到那个系统上重新运行安装脚本。

## 外部访问页

这一组是每种外部访问都会遇到的条目。

### **保险库已锁定**

这和上面的 `vault_locked` 相同，到 **设置** 页恢复一份备份。

### `overlay_switch_failed`

中枢没能启动或停止外部访问的程序，后面显示原因。按原因处理后，再按一次应用按钮。

## 外部访问页：虚拟网

### `overlay_subnet_overlap`

虚拟网的网段和另一个虚拟网重叠，或者和这个系统的网络重叠。修改 EasyTier 的地址，或者到 **网络** 页修改局域网地址。NetBird 的网段在它的控制台里修改，见[修改 NetBird 分配的网段](/access/netbird#修改-netbird-分配的网段)。

### `overlay_range_blocked`

这个虚拟网的网段和这个系统自己的网络重叠，所以没有启动。外部访问页的 **虚拟网网段** 表里，重叠的那一行标着 **重叠**，后面说明去哪里修改。手动模式的 EasyTier 在设置里按 **换一个网段**。

### `easytier_range_exhausted`

`10.0.0.0/8` 里的网段都已经有虚拟网在用，**换一个网段** 找不到空的。先停用一个不用的虚拟网，空出一个网段，再按一次。

### `easytier_range_console`

控制台模式的 EasyTier，网段在 EasyTier 控制台里这个网络的设置中修改，面板上不能换。

### `overlay_route_overlap`

一条虚拟网路由和这个系统的网络重叠。到管理这个虚拟网的控制台修改这条路由。

### `overlay_default_route_refused`

控制台向中枢下发了一条默认路由，中枢已经删除它，始终从自己的上行网络访问互联网。你也要到控制台删除这条路由。

### `overlay_not_integrated`、`overlay_not_supported`

这个中枢的安装包里没有这种虚拟网，或者没有适合这个系统的版本。改用另一种外部访问。

### `overlay_leave_failed`

按 **离开** 时，中枢没能退出 NetBird 或 Tailscale 的网络，后面显示原因。按原因处理后，再按一次 **离开**。

### `easytier_config_server_invalid`

控制台地址错误。从 EasyTier 控制台重新复制。

### `easytier_invalid`

手动模式下没有填写引导节点，至少要填写一个。

### `easytier_secret_missing`

手动模式下没有网络密码，忘掉密码后会出现这种情况。填写 **网络密码**，再按 **应用 EasyTier 设置**。

### NetBird 显示 **未加入**

中枢没有 NetBird 身份，或者登录已经失效。用新的 setup key 重新加入。

### NetBird 显示 **管理面不可达。**

中枢无法连接 NetBird 的管理面。检查这个系统的上行网络和 DNS。

### NetBird 显示 **未运行**

NetBird 没有运行。关闭卡片再打开，然后按 **应用外部访问**。

### EasyTier 显示 **还没有系统加入。**

另一个系统的网络名或者密码不一致。重新复制命令，到那个系统上再运行一次。

### `tailscale_invalid`

**客户端 ID** 或 **标签** 的格式不对，或者还没有填写 **客户端密钥**。从 Tailscale 控制台重新复制客户端 ID 和密钥，标签写成 `tag:neutrino` 这样的形式，再按 **保存 OAuth 客户端**。

### `tailscale_join_failed`

中枢的 tailscaled 没能加入 tailnet，后面显示原因。按原因处理后，再按 **保存 OAuth 客户端**。

### Tailscale 显示 **未配置**（`tailscale_not_configured`）

中枢还没有加入 tailnet，也没有保存完整的 OAuth 客户端。填写 **客户端 ID**、**客户端密钥** 和 **标签**，再按 **保存 OAuth 客户端**。

### **OAuth 客户端被拒**（`tailscale_oauth_refused`）

Tailscale 不接受这个 OAuth 客户端。它可能已经删除，或者没有写入 `auth_keys` 的权限。

1. 打开 Tailscale 控制台的 **Trust credentials**，新建一个 OAuth 客户端，勾选 `auth_keys` 的写入权限和你的标签。
1. 在 **客户端密钥** 一行按 **替换**，填写新的客户端 ID 和密钥。
1. 按 **保存 OAuth 客户端**，卡片显示 **已连上** 就恢复了。

### **标签不被允许**（`tailscale_tag_refused`）

这个 OAuth 客户端不能分配你填写的标签。到 Tailscale 控制台，在 tailnet 策略的 `tagOwners` 里写上这个标签，并把它加到 OAuth 客户端上，或者把 **标签** 改成客户端已有的标签。再按 **保存 OAuth 客户端**。

### **连不上控制服务器**（`tailscale_unreachable`）

Tailscale 的服务器没有正常回答。检查这个系统的上行网络和 DNS，再按 **保存 OAuth 客户端**。

### 无法通过虚拟网连接中枢

**开放范围** 里没有打开虚拟网。到 **网络** 页打开它，再按 **应用开放范围**。

## 外部访问页：frp

### `frpc_missing`

中枢的安装包缺少 frpc。在原来的系统上重新安装中枢。

### `frps_host_invalid`

**服务器地址** 既不是 IP 地址，也不是主机名。改正后按 **应用自己的 frp 服务器**。

### 自己的 frp 服务器显示 **未配置**

还没有填写 **服务器地址**。填写后按 **应用自己的 frp 服务器**。

### `frp_credential_refused`

服务商不接受这个登录信息。重新复制访问密钥，或者重新登录。

### `frp_not_signed_in`、**未登录**

你还没有登录服务商，或者登录已过期。重新登录，见 [OpenFrp](/access/openfrp) 和 [ChmlFrp](/access/chmlfrp)。SakuraFrp 要重新保存访问密钥。

### `frp_tunnel_unknown`

选中的隧道已经不在账户的列表里。刷新列表，选择一条列出的隧道。

### `frp_vendor_unreachable`

中枢没有从服务商获取到可用的回复。检查中枢的上行网络和 DNS，再试一次。

### `frp_config_unusable`

服务商返回的配置里没有这条隧道。到服务商的控制台查询，再刷新。

### **已启用，未连接**

你已经登录，但还没有选择隧道。选择一行，再按 **应用隧道**。

### **本机端口已有程序在用**

其他程序占用了本机端口。SakuraFrp 使用 18443，OpenFrp 使用 18444，ChmlFrp 使用 18445，自己的 frp 服务器使用 18446。停止那个程序，关闭卡片再打开。

### 卡片上的其他红字

服务商的隧道或者服务器出现问题，见[外部访问：选择一种方式](/access/ways_in)里这个服务商的页面。使用自己的 frp 服务器时，按下面的红字处理。

- **节点登录失败**：服务器不接受这个令牌，或者要求令牌而你没有填写。在 **令牌** 一行按 **替换**，填写服务器的 `auth.token`。
- **节点拒绝了隧道**：服务器的 `allowPorts` 不包含 **对外端口**。在服务器上加上这个端口，或者换一个端口。
- **连不上节点**：服务器没有运行，或者防火墙挡住了 **服务器端口**。

## 外部访问页：SSH 中继

### `relay_host_invalid`、`relay_account_invalid`

**服务器** 或 **账户** 为空，含有空格，或者以短横线开头，账户里还不能有 `@`。服务器只填写主机名或 IP 地址，账户单独填写。

### `relay_ssh_missing`

这个系统没有 OpenSSH 客户端。安装 OpenSSH 客户端，再打开 SSH 中继。

### `relay_apply_failed`

中枢没能应用 SSH 中继的设置，后面显示原因。按原因处理后，再按 **应用 SSH 中继**。

### SSH 中继显示 **连接中**

第一次检查还没有完成，一分钟后再查看。

### SSH 中继显示 **未配置**

服务器、账户或者凭据没有填写。填写后按 **应用 SSH 中继**。

### **认证失败**

服务器不接受这个密钥或者这个密码。核对服务器上的 `authorized_keys`，或者核对密码。

### **服务器不让对外监听**

服务器拒绝监听，或者这个端口已有其他程序在使用，也可能是中枢自己的旧连接还占着它。确认 `permitlisten` 的设置，再释放这个端口。在服务器的 SSH 设置里加上 `ClientAliveInterval 15`，再加上 `ClientAliveCountMax 3`，然后重启 SSH。服务器约 45 秒后清掉旧连接。已经卡住时，结束占着端口的那个 sshd 会话，或者换一个端口。

### **对外端口不通**

转发在运行，但公网地址没有响应。使用 SSH 中继时，检查 `GatewayPorts` 和防火墙。使用自己的 frp 服务器时，检查服务器的防火墙是否放行对外端口。使用其他 frp 服务时，到服务商那里查询。

### **主机密钥已变**

服务器提供的密钥已更改。确认你重新安装过服务器后，再按 **忘记主机密钥**。如果你没有重新安装过，不要继续操作。

### **连不上服务器**

SSH 无法连接服务器。检查服务器是否正在运行，SSH 端口是否填写正确。

## 外部访问页：直连和 DDNS

### `direct_host_invalid`

**对外地址** 既不是 IP 地址，也不是主机名。改正后按 **应用直连**。

### `direct_apply_failed`

中枢没能应用直连的设置，后面显示原因。按原因处理后，再按 **应用直连**。

### DDNS 显示 **未配置**

凭据、域名、子域名还没有填写完整，或者两种记录都没有勾选。Hurricane Electric 要填写的是 **主机名**。填写后按 **应用 DDNS**。

### `ddns_subdomain_invalid`

**子域名** 既不是 `@`，也不是主机名。只用字母、数字和短横线，`@` 表示域名本身。

### `ddns_hostname_invalid`

**主机名** 不是完整的域名。填写你在 dns.he.net 建立记录的完整名字，比如 `home.example.com`。

### `ddns_zone_unknown`

保存的凭据读不到这个域名。从列表里选择一个域名。如果列表里没有它，先到服务商那里给凭据加上这个域名的权限，再在凭据一行按 **替换**。

### `ddns_provider_unreachable`

服务商没有正常回答，后面显示原因。检查中枢的上行网络和 DNS，再按 **应用 DDNS**。

### `ddns_apply_failed`

中枢没能应用 DDNS 的设置，后面显示原因。按原因处理后，再按 **应用 DDNS**。

### DDNS 显示 **更新失败**

服务商拒绝了这次更新，卡片上显示服务商的原话或者中枢的原因。按下面的情况处理后，再按 **应用 DDNS**。

- 服务商拒绝凭据，或者凭据没有写入解析记录的权限：到服务商那里给凭据加上权限，再按 **替换**。
- 这个名字上已有 CNAME 记录或者 URL 转发：中枢不覆盖它。换一个子域名，或者到服务商那里删除它。
- 这个名字上有不止一条同类型的记录：到服务商那里只留一条。
- Hurricane Electric 显示 `badauth`：DDNS 密钥不对，或者这条记录没有勾选 **Enable entry for dynamic dns**。
- Hurricane Electric 显示 `abuse`：更新太频繁，一小时后自动恢复。

## 外部访问页：Cloudflare Tunnel

### `cloudflared_missing`

中枢的安装包缺少 cloudflared。在原来的系统上重新安装中枢。

### `cloudflare_no_token`

还没有保存 API 令牌。填写 **API 令牌**，再按 **应用 Cloudflare Tunnel**。

### **令牌被拒绝**（`cloudflare_token_refused`）

Cloudflare 不接受这个 API 令牌，后面显示 Cloudflare 的原话。

1. 在 Cloudflare 控制台新建一个 API 令牌，给它 Account / Cloudflare Tunnel / Edit、Zone / DNS / Edit、Zone / Zone / Read 三项权限。
1. 在 **API 令牌** 一行按 **替换**，粘贴新令牌。
1. 按 **应用 Cloudflare Tunnel**，卡片显示 **已连上** 就恢复了。

### `cloudflare_zone_unknown`

这个 API 令牌读不到你选的域名。给令牌加上这个域名的 Zone / Zone / Read 权限，或者从列表里选择另一个域名。

### `cloudflare_subdomain_invalid`

**子域名** 里有不能用的字符。只用字母、数字、短横线和点。

### **主机名已被占用**（`cloudflare_hostname_taken`）

这个主机名上已有一条 DNS 记录，不是中枢建立的，中枢不覆盖它。换一个子域名。如果那条记录已经不用，到 Cloudflare 的 DNS 页面删除它，再按 **应用 Cloudflare Tunnel**。

### `cloudflare_api_failed`

Cloudflare 拒绝了这个请求，后面显示的原话常常写出缺少的权限。核对令牌的三项权限，再试一次。忘掉令牌时遇到它，中枢保留全部设置，你可以稍后再按 **忘掉**。

### `cloudflare_unreachable`

Cloudflare 没有应答。检查中枢的上行网络和 DNS，再试一次。忘掉令牌时遇到它，中枢保留全部设置，你可以稍后再按 **忘掉**。

### Cloudflare Tunnel 显示 **未配置**

还没有保存 API 令牌，或者还没有选择域名和子域名。填写后按 **应用 Cloudflare Tunnel**。

### Cloudflare Tunnel 显示 **出错**

cloudflared 已经退出，卡片上显示它的最后一行输出。按这一行处理后，关闭卡片再打开，然后按 **应用外部访问**。

## 网络页

### `network_invalid`

**开放范围** 里打开的网口，角色是 **停用**。修改它的角色，或者关闭它的开放。

### `port_out_of_range`

端口不在允许的范围内。改成提示显示的范围。

### `port_already_in_use`

页面显示 **已被占用**，其他程序正在使用这个端口。更换端口，或者停止那个程序。端口 18443 到 18448 留给外部访问，连接端口和面板端口都不能用它们。

### `lan_subnet_overlaps`

两个网络的网段重叠。修改其中一个。

### `dhcp_range_invalid`

DHCP 范围错误。改成这个网段里的范围。

### `interface_not_ap_capable`

这个无线网卡只能加入其他网络。更换网卡，或者用它加入其他网络。

### `wifi_join_failed`

这个系统无法接入无线网络。核对网络名和密码。

### `resolver_required`、`no_exit_node_enabled`、`xray_refused`

这三个错误码只在出口设置里出现。`resolver_required` 表示没有远程解析器，`no_exit_node_enabled` 表示没有启用任何出口，`xray_refused` 后面显示 xray 的原始输出。

## 系统页：安装、启动、卸载

处理原因后，再按一次原来的按钮就会重试。

### `download_failed`

所有下载源都无法提供这个文件，后面列出了每个下载源和失败的原因。

1. 检查这个系统和中枢能否访问互联网。
1. 网络恢复后，再按一次刚才的按钮。

### `no_platform_build`、`module_architecture_unsupported`

这个系统或者架构不能运行这个应用。查看[支持的平台](/reference/platforms)。

### `install_failed`

安装失败，后面显示原因。按原因处理后，再按 **安装**。

### `install_unconfirmed`

安装结束，但找不到这个软件。再按一次 **安装**。

### `uninstall_unconfirmed`

卸载结束，但软件仍然存在。再按一次 **卸载**。

### `module_digest_mismatch`

下载的文件和校验值不符。再按一次。如果仍然失败，更换网络后再试。

### `package_manager_busy`

其他程序占用系统的包管理器已有 5 分钟，比如系统在自动更新。等更新结束后再按。

### `module_needed`

它依赖的应用没有运行，提示会说明是哪一个。如果提示要按 **安装**，就按 **安装**。如果提示要按 **启动**，就按 **启动**。两个应用会一起重试。

### `containers_not_applied`

**容器** 无法运行这个应用的容器。先处理 **容器** 标签上的错误，再按 **启动**。

### `module_in_use`

还有应用依赖它，提示会说明是哪一个。先卸载那个应用，再卸载它。

### `state_not_settled`

这个应用正在应用配置。稍后再按。

### `version_switch_failed`

新版本启动失败，已经恢复原来的版本。查看后面显示的原因，或者继续使用原来的版本。

### `version_locked`

这个应用的版本是固定的，不能选择。

如果这个应用的版本跟随系统或者被控端，你不用处理。

如果系统上的这个程序是你自己安装的，中枢只列出它现在的版本。例如你自己的 Podman 或 Ollama，或者 Windows 上你给整台电脑安装的 VSCodium、OpenIDEA、Grok Build 桌面端。要让应用换版本，先卸载你自己安装的那一份。

### `apply_failed`

这个系统无法应用这份配置，后面显示原因。按原因处理后，再按一次。

### `module_obsolete`

这个模块已经不再支持，见[应用的分类](/deploy/app_kinds#不再支持)。已经安装的可以启动、停止和卸载，不能新安装、换版本、勾选组件或启用新账户。code-server 请换成 [VSCodium](/deploy/vs_codium)。

### `components_empty`

至少要勾选一个组件。要整个去掉这个应用，按 **卸载**。

### `component_unsupported`、`component_unknown`

这个系统不能安装这个组件，比如没有桌面的系统不能装桌面版。这种组件的勾选框是灰色的。

### `network_app_not_chosen`

这个模块的 **网页服务** 没有勾选，所以不能为账户启用。先勾选 **网页服务**，再启用账户。

### `module_make_failed`

中枢从发布方的文件里做 OpenIDEA 的模块文件时失败，后面是文件名和原因。检查中枢所在系统的磁盘空间，再按一次 **安装**，或者换一个版本。

### 灰色的卡片

这个系统不能运行这个应用。查看[支持的平台](/reference/platforms)。

### **在等系统的包管理器空出来** 这类等待提示

这不是错误，操作正在排队。等待操作完成。

## 系统页：账户

### `account_unknown`

系统上没有这个账户。更换账户，或者先在系统上创建它。

### `account_invalid`

这个名称在这个应用里不能使用。更换账户。

### `account_duplicate`

这个账户已经添加过，不用再添加。

### `account_no_profile`

这个 Windows 账户从未登录过，而这个应用要使用它的主目录。用这个账户在电脑上登录一次，再按一次原来的按钮。容器不受这条限制。

### `account_no_login`

这个账户没有登录 shell，或者主目录不存在，所以不能登录。在系统上给这个账户设置登录 shell、建好主目录，或者换一个账户。

### `default_account_missing`

这个系统还没有默认账户，所有模块都是灰色的。在 **可用账户** 里添加第一个账户，它就是默认账户，见[添加第一个账户](/deploy/on_a_machine#添加第一个账户)。

### `credential_missing`

这个 Windows 账户没有保存密码。在 **可用账户** 里按这一行的 **编辑**，填写 **密码**。

### `credential_invalid`

Windows 不接受这个密码，比如密码已修改。在账户表单或者配置向导里填写正确的密码。

### `account_logon_refused`

这个账户已锁定、已停用或者密码已过期，后面显示 Windows 的原始提示。到 Windows 里处理这个账户。

## 系统页：各个应用

### `page_silent`

容器都在运行，但应用的页面 5 分钟没有响应。检查这个端口上还有什么程序在监听。

### `gitea_git_missing`

Mac 上安装了 Apple 命令行工具后，Gitea 仍找不到 git。安装开发者工具或者 Homebrew 的 git，再按 **安装**。

### `terms_not_accepted`

你还没有在这个系统上接受微软的条款。到 **VS Code** 标签按 **打开并接受条款**。

### `cloudcli_npm_install_failed`

npm 安装失败，后面显示原因。按原因处理后，再按 **应用 CloudCLI**。

### `dsh_npm_install_failed`、`dsh_install_out_of_memory`

npm 为这个账户安装 DeepSeek Harness 失败，或者安装时内存用完了，后面显示原因。按原因处理或腾出内存后，再按 **应用 DeepSeek Harness**。

### `grok_build_npm_install_failed`、`grok_build_install_out_of_memory`

npm 为这个账户安装 Grok Build 失败，或者安装时内存用完了，后面显示原因。按原因处理或腾出内存后，再按一次原来的按钮。

### `minimax_code_npm_install_failed`、`minimax_code_install_out_of_memory`

npm 为这个账户安装 MiniMax Code 失败，或者安装时内存用完了。按后面的原因处理或腾出内存后，再按一次原来的按钮。

### `qoder_cli_npm_install_failed`、`qoder_cli_install_out_of_memory`

npm 为这个账户安装 Qoder CLI 失败，或者内存不够用。处理后面显示的原因或腾出内存，再按一次原来的按钮。

### `codebuddy_code_npm_install_failed`、`codebuddy_code_install_out_of_memory`

npm 为这个账户安装 CodeBuddy Code 时失败，或者内存用完了。处理原因或腾出内存后，再按 **应用 CodeBuddy Code**。

### `dsh_gateway_failed`

被控端没能改动这个账户 `~/.dsh` 里的网关设置，后面显示原因。按原因处理后，编辑这个账户。在 **AI 工具使用中枢网关** 里打开 **Coding agent** 标签，DeepSeek Harness 这一行先关掉再打开，然后按 **保存**。

### `cloudcli_native_module_failed`

一个预编译文件下载失败。确认这个系统能访问 GitHub，再按 **应用 CloudCLI**。

### `cloudcli_install_out_of_memory`

npm 安装时内存耗尽。关闭其他程序释放内存，再按 **应用 CloudCLI**。

### `cloudcli_register_failed`

这个 CloudCLI 已经有一个密码不同的管理员。中枢重置或者重新安装后，CloudCLI 会自动使用新的数据库，旧文件会保留。

### `cloudcli_port_taken`、`code_server_port_taken`、`codeg_port_taken`、`siyuan_port_taken`、`codebuddy_code_port_taken`、`openidea_port_taken`

页面显示 **已被占用**，其他程序正在使用这个端口。停止那个程序，再按一次。

### `ayakaleaf_setup_failed`

第一次启动停在某一步，后面显示是哪一步。按原因处理后，再按 **安装**。

### `ayakaleaf_guest_failed`

访客账户创建失败，所以分享显示 **失败**。下次应用时会自动重试，你可以查看后面的原因。

### `share_name_taken`

这个系统已经有同名的共享。添加时遇到它，给新共享换一个名称。如果同名的是你自己创建的共享，只有微子的这个共享不上线，其他共享照常。给微子的共享换一个名称，或者修改你自己的共享。

### `share_path_missing`

共享的文件夹不存在，或者被控端读不到它。添加或修改共享时遇到它，表单什么都不保存，改选一个存在的文件夹。如果共享添加以后文件夹才不见，共享会保留，暂时不上线。文件夹回来后，共享会自动上线。如果你不再需要这个共享，按 **移除**，或者取消勾选这个账户。

### `share_path_link`

共享的文件夹是一个链接，或者路径上有链接。改选链接指向的那个文件夹。

### `share_not_served`

在 Windows 和 macOS 上，系统的 SMB 服务拒绝了这个共享，后面是系统给出的原因。其他共享照常。按原因处理后，再按 **应用文件共享**。

### `user_name_taken`

这个系统已有同名账户，这个账户不是文件共享创建的。修改那个账户。

### `share_users_unknown`

一个文件夹共享没有勾选账户，所以中枢没有提供它。给它勾选账户，或者移除它。

### `samba_domain_member`

这个系统的 Samba 是域成员，这样的系统不能使用文件共享。

### `samba_hosts_allow_no_loopback`、`samba_interfaces_no_loopback`

Samba 配置排除了本机。在 Samba 配置里添加 `127.0.0.1` 和 `lo`。

### `reboot_required`

安装 WSL 要重启电脑。按 **立即重启**，重启后会自动继续安装。

### `windows_feature_failed`

Windows 无法打开 WSL 需要的功能。确认内部版本是 19041 及以上，再按 **安装**。

### `podman_install_failed`

WSL 或者 Podman 的安装包返回了错误。查询这个退出码，再按 **安装**。

### `machine_account_missing`

这个系统还没有默认账户，容器在 Windows 和 macOS 上要用默认账户运行。先添加第一个账户，见[添加第一个账户](/deploy/on_a_machine#添加第一个账户)。

### `machine_image_missing`

虚拟机映像已丢失。按 **卸载**，再按 **安装**。

### `machine_init_failed`、`machine_set_failed`

Podman 无法创建或者修改虚拟机。确认电脑固件里已打开虚拟化，再查看后面的输出。

### `machine_unreachable`

虚拟机没有响应。刚开机时等待 30 秒。如果一直没有响应，按 **启动**。

### `machine_cpus_invalid`、`machine_memory_invalid`

填写的数字超过了电脑实际的数量。改成提示显示的上限以内。

### `machine_disk_shrink`、`machine_disk_invalid`

磁盘上限小于当前大小，或者在 Windows 上填写了 0。填写当前大小或者更大的值。

### `volume_not_shared`

虚拟机无法访问卷的文件夹。在 Windows 上使用固定磁盘，在 macOS 上使用 `/Users` 下的文件夹，或者改用命名卷。

### `udp_not_forwarded`

你在 Windows 上发布了 UDP 端口，Windows 上不支持。改用 TCP 发布。

### `container_name_invalid`、`container_name_duplicate`、`container_name_reserved`

**名称** 不合规、重名，或者以 `neutrino_` 开头。更换 **名称**。

### `container_hub_owned`

这个容器由应用运行，你要到那个应用的标签里修改。

### `image_invalid`

**镜像标签** 为空，或者含有空格。填写正确的标签，比如 `redis:7`。

### `port_mapping_invalid`

**端口** 格式错误。写成 `8080:80`，UDP 在后面加 `/udp`。

### `service_invalid`、`service_protocol_none`

**服务** 里的端口错误，或者 TCP、UDP 都没有勾选。每个端口保留一行，并勾选协议。

### `volume_invalid`、`environment_invalid`、`command_invalid`

**卷**、**环境变量** 或者 **命令（可选）** 格式错误。按提示修改。

### `mirror_invalid`

**镜像源** 不是主机名。只填写主机名，不带 `http://`。

### `rdp_takeover_failed`、`rdp_restore_failed`

启动或者恢复 RustDesk 的某一步失败。按后面的原因处理，再按 **应用远程桌面**。

### `terminal_account_missing`

这个系统还没有账户，所以终端没有启用的账户。先添加第一个账户，见[添加第一个账户](/deploy/on_a_machine#添加第一个账户)。

### `key_missing`

SSH 服务器没有中枢生成的密钥。再按一次 **应用 SSH 服务器**。

## 服务页

### `entry_unknown`

按 **打开** 时，这个应用的网页已经不再发布，比如应用已经停止或卸载。刷新页面，确认这一行还在再按。

### `declared_service_name_invalid`

服务名称只能用英文字母、数字、空格、`-`、`_` 和 `.`。改一个名称，再按一次。

### `forward_port_unavailable`

中枢给 **打开** 用的端口 19000 到 19099 都已经有程序在用。关掉不用的应用标签页，30 分钟后空闲的端口会自动释放，再按 **打开**。

## AI

手机上没有 AI 页。

### `gateway_not_serving`、`gateway_no_models`

AI 网关还没有可用的模型。先到 **AI** 页添加提供方，或者登录订阅。

### `gateway_unreachable`

网关没有响应。查看 **AI** 页的日志，在 Linux 上也可以运行下面的命令。

```bash
systemctl status neutrino_hub_cliproxyapi
```

### `gateway_settings_refused`

网关不接受这些设置。按后面显示的原因修改。

### `login_expired`

这次登录超时。重新按 **登录**，尽快完成。

### `quota_read_failed`

按 **刷新** 时，服务商没有正常回答，后面的数字是它回的状态码，0 表示请求没有到达服务商。账号一行保留上一次读到的额度。过一会儿再按 **刷新**。

### `quota_read_unparsed`

服务商的回答里读不出额度，可能是服务商改了格式。账号一行保留上一次读到的额度，账号本身照常使用。

### `quota_read_unsupported`

这种账号不能读取额度，比如 xAI 的账号。

### `price_invalid`、`currency_invalid`

价格要是 0 到 10000 之间的数，最多 6 位小数，输入价格和输出价格要一起填写。币种只能是美元或人民币。

### `switch_failed`

cc-switch 无法把工具指向网关，后面显示出错的工具和原因。按原因处理后，把那个工具这一行的开关关掉再打开。

### `no_exit_hub`

打开开关时，那个中枢没有连接。等中枢那一行显示 **已连接**。

### `no_endpoint`

中枢还没有给这个客户端分配密钥。到 **AI** 页吊销它的密钥，中枢会重新分配。

### `ai_tools_managed`

这台电脑安装了被控端，由中枢设置。到它的系统页面，在账户表单里设置。

### 工具无法连接

工具连接的是客户端的转发。客户端关闭后转发也关闭，所以你要保持客户端运行。

## 分享链接

### **这个链接不完整。**

复制时链接缺了一部分。重新复制完整的链接。

### **这个链接已失效。**

页面打开期间分享已结束。重新生成一条分享链接。

### **中枢已离线。**

无法连接中枢所在的电脑，或者分享已经结束。页面会自动重试。如果一直显示这个提示，重新生成一条分享链接。

### **应用暂时打不开。**

应用所在的系统已离线，或者应用已停止。恢复后页面会自动打开应用。

### **线路较慢，仍在连接…**

线路较慢，页面仍在连接。如果 30 秒后仍未连接成功，页面显示 **中枢已离线。**

### `web_share_entry_invalid`

这个应用的页面不能分享。选择列表里的应用。

### `web_share_site_invalid`

站点不是 `https://` 地址。改成以 `https://` 开头的地址。

### `web_share_unknown`

这个分享已经不存在。刷新页面。

### `web_share_no_public_address`

能让外部网络连接的外部访问一种都没有打开，中枢不生成分享链接。面板显示 **先打开一种公网可达的外部访问：直连、DDNS、frps、SakuraFrp、OpenFrp、ChmlFrp 或 SSH 中继。** 只打开 NetBird、EasyTier、Tailscale 或 Cloudflare Tunnel 也是这样。

1. 打开自己的 frp 服务器、SakuraFrp、OpenFrp、ChmlFrp、SSH 中继、直连或者 DDNS 中的一种，见[外部访问：选择一种方式](/access/ways_in)。
1. 重新生成分享链接，见[应用分享](/share/web_share)。

## 客户端：中枢一行

带倒计时的状态，倒计时到 0 时客户端会自动重新连接。

### 一直在 **连接中…** 和 **中枢未响应** 之间切换

链接里的地址都无法连接，比如手机不在中枢所在的局域网。回到中枢所在的网络，或者连接虚拟网。

### **中枢未响应 · 5 秒后重试**

这一轮尝试的地址都没有连接成功。确认中枢正在运行。如果你不在中枢所在的局域网，确认打开了一种外部访问，见[外部访问：选择一种方式](/access/ways_in)。

### **中枢未上虚拟网 · 5 秒后重试**

本机在虚拟网里，但无法通过虚拟网连接中枢。到面板查看这个虚拟网的状态和 **开放范围**。

### **无网络**

本机没有网络。连接网络后会恢复。

### **中枢密钥不符 · 60 秒后重试**（`hub_untrusted`）

中枢重置或者重新安装过，密钥已更改。

1. 在这一行按 **离开**。
1. 到面板 **客户端** 页生成新链接，重新加入。

### **中枢暂停接纳 · 60 秒后重试**（`admission_paused`）

失败的加入过多，中枢暂时不接受新的加入。倒计时到 0 时，客户端会自动重新加入。

### **中枢没有本机的记录**（`binding_unknown`）

中枢的 **客户端** 页上没有这个客户端。按 **离开**，再用新链接加入。

### **版本太旧 · 更新客户端**（`protocol_too_old`）

客户端比中枢旧。安装新版客户端，已加入的中枢都会保留。

### **版本太旧**（`protocol_too_new`）

客户端比中枢新，你要升级中枢。

### **加入被拒**（`ticket_spent`、`role_mismatch`、`hub_key_missing`）

链接已过期、已使用或者不是客户端链接，或者绑定来自 0.5。按 **离开**，再用新链接加入。

### **已被替换 · 重新连接**（`replaced`）

另一个客户端用同一个绑定连接了中枢。按 **重新连接**。

### **已停用**（`client_disabled`）

屏幕显示 **中枢已把本机停用。** 你在面板上停用了这台设备。到面板的 **客户端** 页按 **启用**。

### `channel_full`

中枢的连接数已达到上限。这不算失败，程序会自动重试。

## 客户端：加入框

### `link_not_for_client`

你粘贴的是被控端的链接。到面板 **客户端** 页生成一条客户端链接。

### `link_unreadable`、`link_incomplete`

链接没有粘贴完整。从面板复制完整的链接。

## 客户端：虚拟网一行

失败后客户端不会自动重试，你处理后再按 **使用**。

### `overlay_join_failed`

加入失败，常见原因是 setup key 只能使用一次。创建一个可以重复使用的 setup key，到 **NetBird** 卡片按 **替换**。

### `overlay_other_network`

本机已经在另一个虚拟网里。先断开那个虚拟网。

### `overlay_no_address`

90 秒内没有获取到地址。确认本机能访问互联网，再按 **使用**。

### `overlay_daemon_down`、`bundle_missing`

安装不完整。重新安装客户端。

### `overlay_console_invalid`

中枢提供的 EasyTier 控制台地址不可用。到 **EasyTier** 卡片上核对。

### `overlay_withdrawn`

中枢不再提供这个网络。到 **外部访问** 页重新打开它。

### `overlay_not_authorized`

你没有在手机上选择允许，或者在系统设置里撤销了授权。到系统设置里允许，再按 **使用**。

### 一直显示 **连接中…**，提示本机已登记到控制台

EasyTier 控制台还没有把它挂载到网络。到控制台把它挂载到中枢所在的网络。

### `overlay_key_failed`

加入 Tailscale 要先从中枢领取密钥，但客户端现在没有连上中枢。先通过局域网或者另一种外部访问连上中枢，再按 **使用**。

### `overlay_key_refused`

Tailscale 不接受中枢给的这个密钥。再按一次 **使用**，中枢会生成新的密钥。

### `overlay_unknown`

中枢没有运行 Tailscale。到中枢的 **外部访问** 页打开 Tailscale，再按 **使用**。

### 以 `tailscale_` 开头的代码

中枢的 OAuth 客户端出了问题，客户端领不到密钥。客户端显示的代码是下面四个之一，到中枢上处理，见上面的[外部访问页：虚拟网](#外部访问页-虚拟网)。

- `tailscale_not_configured`
- `tailscale_oauth_refused`
- `tailscale_tag_refused`
- `tailscale_unreachable`

## 客户端：中枢的配置和详情

### `overlay_auto_connect_other`

另一个中枢已经打开了 **启动时自动使用**，同一时间只能有一个中枢打开它。先到那个中枢的 **配置** 里关掉，再回来打开。

### `path_last`

**通路** 里的开关全关了。至少留一条通路开着，再按 **保存**。

### `config_unwritable`

客户端没能把设置写进自己的文件，后面显示原因。按原因处理，比如腾出磁盘空间，再按一次 **保存**。

### `bench_busy`

中枢正在给另一个客户端做性能测试，一个中枢同一时间只做一个。等一会儿再按 **开始测试**。

### `test_missing`

这个中枢还没有做完一次性能测试，所以没有报告可以导出。先按 **开始测试**，等它做完。

### `export_failed`

报告没能保存到你选的位置，后面显示原因。换一个能写入的文件夹，再导出一次。

## 客户端：程序本身

### `client_not_running`

客户端没有运行。运行 `nclient gui`。

### `client_held`

这台电脑上其他账户的客户端正在运行。让那个账户从托盘退出。

### `root_refused`

你用 `sudo` 启动了客户端。改用你自己的账户启动。

### `gui_webkitgtk_missing`、`gui_webview2_missing`

缺少窗口需要的组件。安装提示里列出的软件包。

### `transport_unavailable`

传输程序没有运行。退出客户端再打开。如果仍然失败，重新安装客户端。

## 客户端：应用页

### **当前无法访问**

提供它的系统或者服务现在无法连接。让它重新上线。

### `connect_failed`

那个服务没有响应。确认服务正在运行。如果是声明的应用，再核对地址。

### `port_not_published`

那个系统不再发布这个端口。到它的页面重新启动应用。

### `service_unknown`

中枢不再发布这一项。刷新客户端。

### `connect_limit`

这个客户端打开的连接过多。关闭不需要的转发或者程序。

### `port_taken`

页面显示 **已被占用**，其他程序正在使用这个本机端口。按 **配置** 更换端口。

### `app_in_use`

应用正在使用时不能修改本机端口。先按 **停止**。

### `app_not_in_use`

你还没有按 **使用**。先按 **使用**。

### `web_token_missing`

中枢没有提供这个网页的令牌。再按一次 **打开**。

## 客户端：文件页

### `mountpoint_invalid`

路径不在你的主目录下。填写主目录下的文件夹。

### `mountpoint_not_drive_letter`

你在 Windows 上选择的不是空闲盘符。选择一个空闲盘符。

### `mountpoint_not_empty`

这个文件夹里有文件。更换一个空文件夹。

### `mountpoint_in_use`

另一个共享已经设置为挂载到这里。更换位置。

### `mount_not_authorized`

登录框已关闭，或者客户端是从 ssh 这类非桌面会话启动的。再按一次 **挂载**，在 Linux 上要从桌面启动客户端。

### `mount_timed_out`

系统十分钟内没有完成挂载。再按一次 **挂载**。

### `mount_tooling_missing`

缺少挂载工具。重新安装客户端的软件包。

### `share_not_mounted`

这个共享还没有挂载，所以打不开。界面显示 **先挂载这个共享。** 先按 **挂载**，或者运行 `nclient file mount`。

### `folder_open_failed`

系统的文件管理器打不开挂载的文件夹，界面显示 **文件管理器打不开**，后面是文件夹的路径。确认这台电脑装有文件管理器，再按一次 **打开**。

### `pkexec_missing`

Linux 上没有 `pkexec`。用包管理器安装它。

### `credentials_missing`

保存的登录信息已丢失。按 **配置** 重新填写。

### `share_login_rejected`

用户名或者密码错误。到 **配置** 里重新填写。

### `share_hub_login_rejected`

屏幕显示 **中枢给的登录被拒了，请在面板检查这个系统的文件共享。** 这时到面板打开这个系统的 **文件共享** 标签，按 **配置**，再按 **应用文件共享**。

### `share_access_denied`

屏幕显示 **登录被拒绝：密码不对，或者这个账号不能用这个共享。** 这时核对密码和这个共享勾选的账户。

### `share_not_found`

主机上没有这个共享。到面板确认共享是否存在。

### `share_unreachable`

无法连接主机，电脑和手机都可能出现。先查看中枢一行，再让那个系统上线。

### `share_session_conflict`

Windows 已经用另一个账号连接这台服务器。先断开那个连接。

### `files_adapter_unavailable`

Windows 的客户端守护服务缺失或者已停止，文件适配器由它运行。运行 `sc query NeutrinoClientDaemon`。如果服务缺失，重新安装客户端。

### `client_not_holder`

挂载的一行显示 **客户端的系统服务没有接受这个客户端；请退出客户端后重新打开**。客户端的系统服务只为持有这台电脑的那个客户端挂载共享。退出客户端，再重新打开它。

## 客户端：终端页

### **这个系统的终端没有启用的账户。**

这个系统还没有账户。到它的页面添加第一个账户，见[添加第一个账户](/deploy/on_a_machine#添加第一个账户)。

### `account_not_enabled`

这个账户没有启用。到 **终端** 标签勾选它。

### `session_not_owned`

这个会话是在其他位置打开的。让对方打开 **共享**，或者新开一个终端。

### `session_unknown`

会话已经结束，比如被控端重启过。新开一个终端。

### `unknown_terminal`

中枢没有提供那个系统的终端。选择列表里的系统。

### **中枢已把本机停用，这个终端已结束。**

你在面板上停用了这台设备，普通终端随之结束。到面板的 **客户端** 页按 **启用**，再新开一个终端。打开了 **持久** 或 **共享** 的终端会显示 **已断开，正在等待中枢**，启用后自动接回。

### **中枢没有本机的记录，这个终端已结束。**

中枢已经没有这台设备的记录，比如设备已删除。用新链接重新加入中枢，见[加入中枢](/access/join)。如果显示 **这个终端仍在它所在的系统上运行**，说明这是持久或共享的终端，重新加入后可以再次连接这个会话。

### **已断开，这个终端已结束。**

网络断开，普通终端随之结束。恢复连接后新开一个终端。如果要在断网时保留会话，打开终端下面的 **持久**。

### **已断开，正在等待中枢**

持久或共享的终端在等待重新连接，命令仍在系统上运行。连接恢复后，客户端会自动接回原来的 shell，你不需要操作。

### `shell_program_unusable`

这个程序不存在，或者不能运行。更换程序，或者把 **默认 shell** 留空。

## 客户端：远程桌面页

### `rdp_viewer_open`

这个桌面已经打开了一个查看器。关闭那个窗口，再按 **连接**。

### `rdp_not_shared`

那个系统停止了共享。到它的 **远程桌面** 标签打开共享。

### `rdp_nobody_seated`

屏幕前没有人登录。在那台电脑上登录桌面。Linux 系统在屏幕前没人登录时会共享登录界面，你连接后在登录界面上登录。

### `rdp_screen_not_allowed`

这个 Linux 系统的 Wayland 桌面还没有允许屏幕共享。到屏幕前允许一次。

### RustDesk 显示 `Login screen using Wayland is not supported`

这个 Linux 系统的登录界面使用 Wayland，而它没有接着并亮着的显示器，RustDesk 读不到画面。给它接上显示器或者 HDMI 假负载，再按 **连接**。你也可以先在那台电脑上登录桌面。

### `rdp_permissions_needed`

你还没有在 Mac 上给 RustDesk 权限。打开“屏幕录制”和“辅助功能”。

### `rdp_no_desktop`

这个会话没有屏幕。在有桌面的会话里打开。

### `rdp_launch_failed`

查看器启动失败。按后面的原因处理。如果仍然失败，重新安装客户端。

### `rdp_no_address`

那个系统没有发布可连接的地址。到它的 **远程桌面** 标签再按一次 **应用远程桌面**。

## 客户端：SSH 页

### `ssh_jump_invalid`

跳转主机有一栏填得不对，提示里会说明是哪一栏。名称只能用字母、数字、点、横线和下划线，不能以 `.nt` 结尾；主机地址和账户不能有空格、引号或 @；端口是 1 到 65535。改好后再按 **保存**。

### `ssh_jump_name_taken`

已经有一台跳转主机用了这个名称。换一个名称。

### `ssh_jump_unknown`

要修改的跳转主机已经删除了，比如在另一个窗口或者用 `nclient` 删除的。按 **添加** 重新添加它。

### `ssh_jump_via_unknown`

**经由** 选的系统不在任何一个已连接的中枢里。等那个中枢连接上，或者在 **经由** 里换一个开放 SSH 的系统。

## 客户端：设置页

### `update_not_packaged`

这个客户端不是从发布的安装包安装的，比如从源代码运行，所以不检查更新。安装发布的客户端，见[安装客户端](/access/install_client)。

### `download_failed`

所有发布站都没有给出后面写的文件，比如 `latest.json` 或者安装包。检查这台电脑的网络，稍后再按 **检查更新**。

### `update_no_package`

最新的发布里没有这个系统和架构的客户端安装包。继续使用现在的版本。

### `update_declined`

系统请求管理员授权时，你没有同意，所以什么都没有安装。再按一次 **更新到**，在系统的授权窗口里同意。

### `update_install_failed`

系统的安装程序出错退出，后面是它的退出码。再按一次 **更新到**。如果仍然失败，手动安装新版客户端。

### `update_pkexec_missing`

这台 Linux 电脑没有 pkexec，客户端更新要经过它。用系统的包管理器安装 pkexec，或者手动安装新版客户端。

## 被控端所在的系统

`nagent status` 显示的内容见 [nagent 命令](/reference/nagent)。

### `hub_key_missing`

这份绑定来自 0.5。用新链接运行 `sudo nagent join`，见[从 0.5 升级](/hub/upgrade)。

### `binding_unknown`、`hub_untrusted`

中枢没有这个系统的记录，或者中枢的密钥已更改。

1. 到面板 **被控端** 页按 **用链接添加**，生成新链接。
1. 在这个系统上运行 `sudo nagent join '<link>'`。

### `replaced`

另一个会话占用了这份绑定。重启服务，或者用新链接加入。

## 日志位置

上面没有列出的问题，可以查看日志。

| 日志             | Linux                                                   | macOS                                       | Windows                                       |
| ---------------- | ------------------------------------------------------- | ------------------------------------------- | --------------------------------------------- |
| 中枢             | `journalctl -u neutrino_hub_web -n 200`，其他服务同样写 | `/Library/Logs/Neutrino/hub/`               | `C:\ProgramData\Neutrino\hub\log\`            |
| 被控端           | `journalctl -u neutrino_agent -n 200`                   | `/Library/Logs/Neutrino/agent/agent.log`    | `C:\ProgramData\Neutrino\agent\log\agent.log` |
| 客户端           | `~/.config/neutrino/client/client.log`                  | `~/Library/Logs/Neutrino/client/client.log` | `%LOCALAPPDATA%\Neutrino\client\client.log`   |
| 第一次设置的过程 | `/var/log/neutrino/hub/setup.log`                       |                                             |                                               |

AI 网关的日志也在面板 **AI** 页。
