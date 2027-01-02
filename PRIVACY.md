# Privacy / 隐私

Neutrino runs on your own machines. It has no telemetry, no analytics and no
crash reporting, and no request it makes on its own carries your name, an
account, or an identifier of your machines.

微子·中枢运行在你自己的机器上。它没有遥测、没有统计，也没有崩溃上报。它自己发出
的请求里，不带你的名字、账号，也不带你机器的标识。

## What Neutrino contacts on its own / 微子自己联系的地方

These requests start without a press. Each one asks for public information
and sends nothing about you.

下面这些请求不需要你按任何按钮就会发出。每一个都只是读取公开信息，不发送关于你的任何内容。

1. Release check: the desktop client and the Android app read the latest
   version from GitHub and CNB at start and every 24 hours. The hub checks
   only when you press **Check for updates** in Settings. The iOS app has no
   release check. / 检查新版本：桌面客户端和安卓应用在启动时和之后每 24 小时，
   从 GitHub 和 CNB 读取最新版本号。中枢只在你在设置里按**检查更新**时才检查。iOS
   应用不检查新版本。
1. Module versions: the hub reads the latest version of each module from its
   public source (GitHub, npm, GitHub Container Registry, Docker Hub and the
   vendors' own release pages) once a day. / 模块版本：中枢每天一次，从各模块的
   公开发布源（GitHub、npm、GitHub 容器仓库、Docker Hub 和厂商自己的发布页）读取
   最新版本号。
1. Model prices: the hub reads the public price list at
   [models.dev](https://models.dev) once a day, for the cost figures on the AI
   page. / 模型价格：中枢每天一次，从 [models.dev](https://models.dev) 读取公开的
   价格表，用于 AI 页面上的费用数字。
1. Exchange rate: the hub reads a public file of exchange rates once a day,
   to sort rows by cost on the AI page. It reads `cdn.jsdelivr.net` first, then
   `latest.currency-api.pages.dev`, then `registry.npmmirror.com`. / 汇率：中枢
   每天一次，读取一份公开的汇率文件，用于 AI 页面按费用排序。它先读
   `cdn.jsdelivr.net`，读不到再读 `latest.currency-api.pages.dev`，最后读
   `registry.npmmirror.com`。

## What contacts a service you choose / 你打开的功能联系的地方

A feature you turn on talks to the service it is for, with the account or key
you give it. Neutrino keeps these and sends them nowhere else.

你打开某个功能后，它会用你提供的账号或密钥，去联系这个功能对应的服务。微子只在本地
保存这些账号和密钥，不会把它们发到别处。

- **The hub's downloads from GitHub / 中枢从 GitHub 下载**：when one is slow or
  GitHub is not reached, the hub reads the public hosts file at
  `raw.hellogithub.com` for GitHub's addresses and asks `api.github.com` for
  the file's download address. / 下载很慢或连不上 GitHub 时，中枢从
  `raw.hellogithub.com` 读取公开的 hosts 文件，得到 GitHub 的地址，并向
  `api.github.com` 读取这个文件的下载地址。
- **Installing a module / 安装模块**：the module's own sources and their
  mirrors, such as GitHub, npm, PyPI and Hugging Face. / 从模块自己的发布源和镜像
  下载，例如 GitHub、npm、PyPI、Hugging Face。
- **AI gateway / AI 网关**：the providers you add and the accounts you sign in
  to. Your prompts go to the provider you chose, with your key or your
  account. / 你添加的服务商和你登录的账号。你的提示词会带着你的密钥或账号，
  发给你选的那家服务商。
- **Virtual networks / 虚拟网**：the coordination server of NetBird, Tailscale
  or EasyTier, whichever you use. / 你所用的 NetBird、Tailscale 或 EasyTier 的协调
  服务器。
- **Reaching the hub from outside / 从外网访问中枢**：Cloudflare, the frp
  provider or the DDNS provider you set up. DDNS also asks a public address
  service for the hub's own address every 5 minutes. / 你设置的 Cloudflare、frp
  服务商或 DDNS 服务商。DDNS 还会每 5 分钟向公开的地址查询服务询问中枢自己的公网地址。
- **Proxy / 代理**：each proxy node tests itself every minute by fetching
  `www.gstatic.com/generate_204` through it. / 每个代理节点每分钟通过自己访问一次
  `www.gstatic.com/generate_204`，用来检测节点是否可用。
- **Geodata / 分流数据**：pressing **Update** downloads the domain and
  address lists from the v2fly project on GitHub. / 按**更新**时，从 GitHub 上的
  v2fly 项目下载域名和地址列表。
- **App share / 应用分享**：a visitor's browser loads the share page's files
  from `share.neutrinohub.net`. The link's address and key sit after the `#`,
  which a browser never sends, and the app's traffic goes straight from the
  browser to your hub. / 访客的浏览器从 `share.neutrinohub.net` 加载分享页的文件。
  链接里的地址和密钥写在 `#` 后面，浏览器不会把这部分发出去；应用的流量从访客的
  浏览器直接到你的中枢。
- **Install script / 安装脚本**：`install.sh` and `install.ps1` download the
  package from GitHub or CNB. Before a download from GitHub they read the
  public hosts file at `raw.hellogithub.com` for GitHub's addresses, and they
  ask `api.github.com` for the release's file list and each file's download
  address. / `install.sh` 和 `install.ps1` 从 GitHub 或 CNB 下载安装包。从 GitHub
  下载前，它们从 `raw.hellogithub.com` 读取公开的 hosts 文件，得到 GitHub 的地址，
  并向 `api.github.com` 读取版本的文件列表和每个文件的下载地址。

## Limitations / 已知限制

Some programs Neutrino runs come from other projects and contact their own
servers.

微子运行的一部分程序来自其他项目，它们会联系各自项目的服务器。

- The RustDesk that remote desktop runs looks up four public STUN servers
  (Cloudflare, Google, antisip, Nextcloud) when it starts, and on a machine
  with a public IPv6 address asks them for that address. The request carries
  no RustDesk ID. / 远程桌面使用的 RustDesk 启动时会解析 4 个公网 STUN 服务器的
  域名（Cloudflare、Google、antisip、Nextcloud）；在有公网 IPv6 地址的机器上，还会
  向它们询问这个地址。请求里不带 RustDesk ID。
- NetBird, EasyTier and cloudflared exchange their own signalling with their
  projects' servers once you use them. / 你使用 NetBird、EasyTier 或 cloudflared
  后，它们会和各自项目的服务器交换自己的连接信令。
- A module is the upstream program. Neutrino turns off what it can: update and
  usage reports in code-server, tracking in ComfyUI's MCP server, update
  checks in Hermes WebUI, automatic updates in RustDesk. Other modules keep
  their own defaults. / 模块就是上游程序本身。微子关掉了能关的部分：code-server 的
  更新检查和使用统计、ComfyUI 的 MCP 服务的跟踪、Hermes WebUI 的更新检查、RustDesk
  的自动更新。其他模块保持各自的默认设置。

## Questions / 问题

Open an issue at <https://github.com/iffiX/neutrino/issues>.

在 <https://github.com/iffiX/neutrino/issues> 提一个 issue。
