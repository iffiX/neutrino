---
description: "微子中枢连接你自己服务器上的 frps，家里不用公网 IP，手机和笔记本在外面也能连回家，访客也能打开分享链接。"
---

# 自己的 frp 服务器

自己的 frp 服务器是设备经过你的 frps 连接中枢的外部访问方式。frp 是开源的端口转发程序，frps 是它的服务端。中枢运行 frpc 登录你的 frps，让 frps 打开一个 TCP 端口，设备连接这个端口就能连到中枢。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

设备和中枢之间的内容已加密，frps 无法读取。外部网络的访客也能打开分享链接。你要有一台有公网地址的服务器，并且能在上面安装程序、修改防火墙。中枢不在这台服务器上运行任何命令，下面的设置要你自己完成。

## 在服务器上运行 frps

下面以 Linux 服务器为例。frps 在 7000 端口接受 frpc 登录，中枢让它打开的对外端口是 8443。

1. 打开 frp 的[发布页](https://github.com/fatedier/frp/releases)，下载和服务器系统对应的压缩包，再解压。中枢自带的 frpc 是 0.71.1 版，下面的命令用同一个版本和 amd64 的包，ARM 服务器换成 arm64 的包。

   ```bash
   curl -LO https://github.com/fatedier/frp/releases/download/v0.71.1/frp_0.71.1_linux_amd64.tar.gz
   tar -xzf frp_0.71.1_linux_amd64.tar.gz
   sudo install frp_0.71.1_linux_amd64/frps /usr/local/bin/frps
   sudo mkdir -p /etc/frp
   ```

1. 生成一个令牌，复制输出的字符串。中枢和 frps 用它互相验证。

   ```bash
   openssl rand -hex 16
   ```

1. 新建 `/etc/frp/frps.toml`，写入下面三行。把 `<token>` 换成上一步的令牌。`allowPorts` 只允许 frpc 打开 8443 端口。

   ```toml
   bindPort = 7000
   auth.token = "<token>"
   allowPorts = [{ single = 8443 }]
   ```

1. 新建 `/etc/systemd/system/frps.service`，让 frps 开机启动，断开后自动重启。

   ```ini
   [Unit]
   Description=frps
   After=network-online.target

   [Service]
   ExecStart=/usr/local/bin/frps -c /etc/frp/frps.toml
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

1. 启动 frps。

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now frps
   ```

1. 放行 TCP 7000 和 TCP 8443，服务器的防火墙和服务商控制台的安全组都要放行。如果服务器使用 ufw，运行下面的命令。

   ```bash
   sudo ufw allow 7000/tcp
   sudo ufw allow 8443/tcp
   ```

## 在面板上连接 frps

1. 在面板左侧栏点 **外部访问**，按 **添加外部访问**，勾选 **自己的 frp 服务器**，再按窗口下面的 **关闭**。

   ![添加外部访问的列表，自己的 frp 服务器标红](/guide/zh/access_frps_01_add.webp)

1. 打开 **自己的 frp 服务器** 卡片的 **启用** 开关，再按 **应用外部访问**。

   ![自己的 frp 服务器卡片的启用开关标红](/guide/zh/access_frps_02_enable.webp)

1. 卡片下面出现 **状态** 和 **设置**，状态显示 **未配置**。

   ![状态一节显示未配置](/guide/zh/access_frps_03_status.webp)

1. 在 **服务器地址** 填写服务器的主机名或 IP 地址。**服务器端口** 是 frps 的 `bindPort`，保持 7000。**对外端口** 是 `allowPorts` 里的端口，保持 8443。然后在 **令牌** 粘贴 frps 的令牌。

   ![服务器地址输入框标红](/guide/zh/access_frps_10_host.webp "填写 服务器地址")
   ![令牌一行标红](/guide/zh/access_frps_11_token.webp "粘贴 令牌")

1. 如果你要给 frpc 和 frps 之间的连接再加一层 TLS，打开 **TLS**。frps 默认同时接受 TLS 连接和普通连接。然后按 **应用自己的 frp 服务器**。

   ![TLS 开关标红](/guide/zh/access_frps_12_tls.webp "打开 TLS")
   ![应用自己的 frp 服务器按钮标红](/guide/zh/access_frps_13_apply.webp "按 应用自己的 frp 服务器")

1. 等待状态变成 **已连上**，一分钟内会有结果。**客户端连接地址** 是设备使用的地址。

   ![状态显示已连上，客户端连接地址是示例](/guide/zh/access_frps_14_connected.webp)

各状态的含义如下，状态里的“节点”指你的 frps。

| 状态                     | 含义                                                        |
| ------------------------ | ----------------------------------------------------------- |
| **未配置**               | 还没有填写 **服务器地址**                                   |
| **保险库已锁定**         | 中枢无法读取保存的令牌                                      |
| **本机端口已有程序在用** | 另一个程序占用了中枢为 frpc 预留的本机端口                  |
| **连接中**               | 第一次检查还没有完成，一分钟内有结果                        |
| **已连上**               | 从外部网络能连接到这台中枢                                  |
| **节点拒绝了隧道**       | frps 没有打开对外端口，比如端口不在 `allowPorts` 里         |
| **对外端口不通**         | frpc 在运行，但从外部网络连不上对外端口，检查防火墙和安全组 |
| **节点登录失败**         | frps 不接受这个令牌                                         |
| **连不上节点**           | 中枢连不上 frps 的 `bindPort`，或连接已断开                 |

状态不对时，下面会显示 frpc 最后一行输出，处理办法见[故障排查](/reference/troubleshooting)。

## 验证连接

已加入的设备会自动获取这个地址，你不用重新加入。关闭手机的 Wi-Fi，用移动网络打开客户端，在中枢那一行按 **详情**。如果 **各条通路** 里 **自己的 frp** 那一行显示 **握手完成**，就说明配置成功。

![客户端详情的各条通路，自己的 frp 一行标红](/guide/zh/access_frps_60_client_paths.webp)

## 后续维护

- **修改对外端口：** 先在 `frps.toml` 的 `allowPorts` 里加上新端口，重启 frps，放行防火墙，再修改面板上的 **对外端口**。
- **更换令牌：** 修改 `frps.toml` 并重启 frps，再在面板上按 **替换**，填写新令牌后按 **应用自己的 frp 服务器**。
- **暂停使用：** 关闭卡片的 **启用**，再按 **应用外部访问**。设置会保留。
- **多台中枢共用一台 frps：** 每台中枢用不同的对外端口，比如 8443 和 8444。把它们都写进 `allowPorts`，写成 `[{ single = 8443 }, { single = 8444 }]`，重启 frps，再放行新端口。
