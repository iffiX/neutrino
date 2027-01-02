# The words the panel says

Every string a person reads in the panel: switch labels and descriptions,
field hints, button text, error messages, empty states. Prose in `docs/` is
governed by [../../doc-author/](../../../doc-author/SKILL.md); this page governs the
interface itself, where the reader is doing something rather than reading.

The difference is the budget. A documentation page has as many sentences as
its subject needs; a switch has one line, read at a glance, next to the thing
it changes. Almost every rule here follows from that.

## A switch's description begins "Whether"

One shape, everywhere, because a switch has one meaning and the reader should
not have to work out which half of the sentence applies to them:

```text
Whether <what is true while it is on>.
```

Not what happens when it is off; not an instruction; not a consequence. The
control already shows its state, so the description only has to name what the
state *is*.

```text
# BAD — describes the off position, so the on position is left to inference
Off leaves clients to configure themselves; the gateway still answers DNS.

# BAD — two sentences before the reader learns what the switch does
The box itself, tailscaled included, in any network mode and independently
of the LAN switch. This is the way back in when Tailscale cannot reach its
control plane over the local link.

# GOOD
Whether this network hands out addresses.

# GOOD
Whether name resolution and connections from Neutrino Hub itself go through
the proxy.
```

A consequence worth stating goes in a **second sentence**, after the first has
answered the question:

```text
Whether devices on one of the gateway's networks can reach devices on
another. Every network reaches the internet and the overlay either way.
```

Two sentences is the ceiling. A switch needing three is a switch whose page
needs a paragraph above it instead.

**Name products only where the product is the point.** A description that
names one VPN as *the* reason for a switch is wrong the day a second is
supported, and it was already wrong for anyone not running the first. Say what
the switch does to traffic; the reader knows what they run.

## Other controls

| Control | Shape | Example |
| --- | --- | --- |
| Switch | `Whether …` | `Whether this container starts with the box.` |
| Text field hint | what the field takes | `xray rule syntax: geoip:cn, geoip:private, 10.0.0.0/8.` |
| Button | the verb, imperative | `Apply nodes`, `Add node`, `Forget` |
| Empty state | what is missing, in the `No … yet` family when the list fills by itself; a second line only when the reader can do something | `No active exits yet`; `No nodes configured` / `Add one with a share link from your provider.` |
| Error | what happened, in the terms the reader used | `port 8080 is already in use on this box` |

A button says what pressing it does, never what state the system is in — and
never the same word for two different actions on one page. The one exception
is a first install's **Cancel** (`ui.modules.cancel`) beside a form's **Cancel**
on the same tab.

## The rules that apply to everything

**No narrated reasoning.** The panel says what is, not why the code does it.
Rationale belongs in the design pages. This is the same rule the comments obey
([../coding_style/comment.md](../../coding_style/comment.md)), and it
is broken most often in descriptions that start explaining the implementation.

**Sentence case, and a full stop on a sentence.** `Send LAN traffic through
the proxy`, not `Send LAN Traffic Through The Proxy`. A label is a fragment
and takes no full stop; a description is a sentence and takes one.

**One name per thing, everywhere.** The mode is `side gateway` in every string
that names it, never `side-gateway` in one place and `Side Gateway` in
another. The config key may be `side_gateway`; what the reader sees is not the
key.

**The reader's vocabulary, not the implementation's.** `exit node`, not
`outbound`; `this network`, not `the LAN interface with the lan role`. Where a
technical term is the honest one — `VLAN`, `DHCP`, `IPv6` — use it plainly
rather than inventing a friendlier word nobody else uses.

**Numbers and units are half-width, with a space**: `12 devices`, `443 ms`,
`8 MB`. A count of one still reads as a count: `1 device`.

**No em dash inside a sentence.** `The saved login is gone; enter it again`,
never `The saved login is gone — enter it again`. As a plain separator
between two values it is fine — `5 GHz — faster, shorter range`, a `—`
placeholder for a missing reading — the ban is on splicing prose with it.

**States, not mechanics; progress, not sentences.** A surface says where a
thing stands (`mounting…`, `shared`), never how the system will get there
(`the machine answers on its next heartbeat`). While something is under way
the control that asked shows it is busy; when it lands, the row itself is
the answer, and no `done` sentence follows it.

**Never announce what the product does not do.** `The password stays on this
machine; the hub is never told it` explains an implementation boundary
nobody asked about. Security properties live in the design pages. The surface
shows the controls that exist and omits the reassurance. The same rule covers a
mode or an option: `Server: routes nothing, answers on the port it is
reached on` tells the reader two things it does not do. `Server: serves on
the networks it is connected to` tells them what it does.

## Sentences that are deleted on sight

A sentence of any of these shapes is deleted, or rewritten into one of the
shapes above. Each reads as an assistant talking, and the reader came to a
switch, not to a conversation.

| Shape | Example | What replaces it |
| --- | --- | --- |
| A label with a clause about where or how | `The language the panel uses; the terminal stays English` | the label alone: `Language` |
| A fact the reader needs for no decision | `A certificate is generated whether or not this is on` | nothing |
| A comment on the question itself | `Skipping is also an answer` | nothing |
| A description of the mechanism under the control | `Keys are sent straight to the machine`, `The grid fills as machines start talking to the gateway` | nothing, or the state the surface can show |
| A reassurance or a nudge | `Do not worry, this can be changed later` | nothing |
| What the thing does not do | `Does no routing` | what it does |

A description that says what the control does stays, cut to the one
sentence that says it; a second sentence stays only when it names a
consequence the reader decides on. What goes is the sentence that says
nothing about function: the mechanism, the comment, the reassurance, the
negation. An apply bar's hint, which says what applying does (`Reloads the
firewall and rebuilds the uplink routes.`), is such a sentence of function
and stays.

**A catalog change is reviewed as a table before it lands**: file, key, the
text as it is, and the text it becomes or `deleted`. Both languages change in
the same table.

## Names that are fixed

A fixed name is spelled one way on every surface: the panel, the desktop
client, the Android app, the docs and the release notes. Each language has
its own word, and a string in one language carries no word of the other.

| Thing | English | Chinese | Rule |
| --- | --- | --- | --- |
| the hub | hub, this hub | 中枢，这台中枢 | English never writes 中枢 and Chinese never writes `hub`. Neither calls the hub a gateway (网关): that word names the AI gateway, the side gateway mode and a network's router. |
| the product | Neutrino | 微子 | Neutrino is described as remote access to a person's own machines (远程访问). No surface calls it a VPN or a proxy (代理, 翻墙); the proxy is one feature, named on its own page. |
| the page of the ways in | **Access** | **外部访问** | The page, its sidebar entry and every link to it use this name. The configuration, the routes and the protocol keep `overlay`, and so do the catalog keys (`ui.nav.overlay`, `ui.overlay.*`). |
| the way in through the person's own server | SSH relay | SSH 中继 | The card, the section, the client's hub row and the docs use it; a sentence that names it again may say "the relay" (中继). The server it reaches is "your server" (你的服务器) in a label and VPS in the guide. The client's word, `reached_through`, is `ssh_relay`; the configuration, routes and codes keep `relay`. |
| the three frp vendors | SakuraFrp, OpenFrp, ChmlFrp | SakuraFrp，OpenFrp，ChmlFrp | Spelled as each vendor spells itself, in both languages; never 樱花 or a shortened name. The program they run is frpc, and a sentence about the tunnel says "tunnel" (隧道). |
| the frp way in through the person's own server | own frp server | 自己的 frp 服务器 | The card and the section; the client's hub row shortens it to 自己的 frp in Chinese. A code sentence names it `frps`, the program's own name, in both languages. |
| the way in through Cloudflare | Cloudflare Tunnel | Cloudflare Tunnel | Spelled as Cloudflare spells it, in both languages, on the card and the section; the client's path word is Cloudflare. A sentence about the tunnel itself says "tunnel" (隧道), and the program on the hub is cloudflared. |
| a computer joined to the hub | machine | 系统 | Chinese writes 系统 for it on every surface and never 机器, 设备 or 电脑: 这个系统, 系统页, 系统离线, {count} 个系统. The computer a client runs on is the person's own computer, 电脑 in the client's words about it: 这台电脑没有 pkexec, 一台电脑同一时间只运行一个人的客户端. 主机 stays for a host on a network and 虚拟机 for a virtual machine. 机器人, a chat bot, is another word and stays: 机器人、对话、插件和设置都会删除. The check of the panel's words counts 机器 only outside 机器人. 设备 and 电脑 stay for a host on a network the hub serves, a phone or computer named as the person's own device, and a hardware device: 对内接设备, 只给你自己的设备打开, 在这台设备上安装证书. |
| the page of the managed machines | **Agents** | **被控端** | The page, its sidebar entry in the hub group, the header chip and the Overview card use this name, and the sidebar's machine group below carries the same word. The routes keep `device` (`/api/hub/device`) and the catalog keys keep `devices`; the panel's address is `/agents`. |
| a managed machine's page | the machine page | 系统页 | Each machine's own page, `/agents/<id>`, which holds its modules; the panel has no Modules, Terminals or Files page, and the Services page's **Terminals** panel lists the sessions. |

The sidebar's lines under the renamed entries, the Agents page's among them in "The Agents page's words":

| Key | English | Chinese |
| --- | --- | --- |
| `ui.nav.overlay`, `ui.overlay.title` | Access | 外部访问 |
| `ui.overlay.apply_engine`, the engine panel's apply bar | Apply access | 应用外部访问 |
| `ui.nav.overlay_description` | Reaching this hub from outside | 从外面连回这台中枢 |
| `ui.overlay.join_step_network`, `ui.overlay.join_step_peer`, `ui.overlay.join_step_key` | In the console, open Setup Keys and create a key. Make the key reusable with no usage limit, so every client of this hub can join with it. Copy the key it shows once and paste it below. | 在控制台里打开 Setup Keys，新建一把 key。把它设成可重复使用（reusable）、不限使用次数，这台中枢的每个客户端都用它加入。复制它只显示一次的 key，粘贴到下面。 |

A docs page follows this table where the term list in
[doc-author](../../../doc-author/SKILL.md) offers a choice.

A module's title on the panel is the catalog's `ui.module_title.<name>`, and
every module has a catalog entry. A name the catalog lacks, such as a module
of a newer agent, reads the manifest's `title`. A module named after its
product reads the same in both languages, unless its publisher names it in
Chinese: SiYuan is 思源笔记.

| Manifest name | English | Chinese |
| --- | --- | --- |
| `samba` | File share | 文件共享 |
| `terminal` | Terminal | 终端 |
| `remote_desktop` | Remote desktop | 远程桌面 |
| `podman` | Containers | 容器 |
| `gitea` | Gitea | Gitea |
| `ollama` | Ollama | Ollama |
| `comfyui` | ComfyUI | ComfyUI |
| `vscode` | VS Code | VS Code |
| `vs_codium` | VSCodium | VSCodium |
| `code_server` | code-server | code-server |
| `cloudcli` | CloudCLI | CloudCLI |
| `codeg` | Codeg | Codeg |
| `dsh` | DeepSeek Harness | DeepSeek Harness |
| `codebuddy_code` | CodeBuddy Code | CodeBuddy Code |
| `kimi_code` | Kimi Code | Kimi Code |
| `codex` | Codex | Codex |
| `claude_code` | Claude Code | Claude Code |
| `opencode` | OpenCode | OpenCode |
| `grok_build` | Grok Build | Grok Build |
| `minimax_code` | MiniMax Code | MiniMax Code |
| `qoder_cli` | Qoder CLI | Qoder CLI |
| `copilot_cli` | Copilot CLI | Copilot CLI |
| `gemini_cli` | Gemini CLI | Gemini CLI |
| `pi` | pi | pi |
| `agy` | Antigravity CLI | Antigravity CLI |
| `openidea` | OpenIDEA | OpenIDEA |
| `hermes_webui` | Hermes WebUI | Hermes WebUI |
| `ayakaleaf` | Ayakaleaf | Ayakaleaf |
| `astrbot` | AstrBot | AstrBot |
| `siyuan` | SiYuan | 思源笔记 |
| `ssh_server` | SSH server | SSH 服务器 |
| `grok_build_desktop` | Grok Build Desktop | Grok Build 桌面端 |
| `zcode` | ZCode | ZCode |

## Software the owner installs

Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, OpenIDEA, SiYuan, Hermes WebUI,
Ayakaleaf, AstrBot, Codex, Claude Code, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Kimi Code, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Desktop and ZCode are programs the machine's owner installs on their own machine through a module. The text
rules follow from that:

| Rule | Example |
| --- | --- |
| A module page names the publisher's terms only where the publisher asks for acceptance; VS Code is the one such module ([ui_behavior.md](ui_behavior.md), "Terms before a module opens"). No other module page carries a licence line or a line saying that the owner installs the software. | |
| No surface says the hub downloads, provides, bundles or distributes third-party software, in either language (代为下载, 提供, 自带). A sentence about the mechanism, in a standard page or a code comment, makes the module's installer its subject. The source chip's 自带 marks the modules the agent carries alone, and never one of these programs ("The machine page's words"). | `The module's installer fetches the archive.`, never `The hub downloads VS Code.` |
| The **About** card on the Settings page credits only the components the hub's own package carries on that system and in that edition, such as xray, CLIProxyAPI, NetBird, EasyTier, frp and tun2socks, and Brotli, whose dictionary the hub's Brotli decoder carries. Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, OpenIDEA, SiYuan, Hermes WebUI, Ayakaleaf, AstrBot, Codex, Claude Code, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Kimi Code, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Desktop and ZCode are never on it. | |

The VS Code notice and its button:

| Key | English | Chinese |
| --- | --- | --- |
| `ui.vscode.terms_notice` | You install VS Code Server on this machine under Microsoft's license terms. Open them to accept them and use VS Code here. | 你在这个系统上按微软的许可条款安装 VS Code Server。打开条款即接受，之后才能在这里使用 VS Code。 |
| `ui.vscode.terms_accept` | Open and accept the terms | 打开并接受条款 |
| `ui.vscode.terms_accepted` | Terms accepted | 已接受条款 |

## The Agents page's words

The hub group's page of managed machines is **Agents** in English and
**被控端** in Chinese, the word every surface already uses for an agent
([ui_behavior.md](ui_behavior.md), "The Agents page"). Every key that named
that page, its count or its sidebar entry as a device changes with it:

| Key | English | Chinese |
| --- | --- | --- |
| `ui.nav.devices`, `ui.devices.title` | Agents | 被控端 |
| `ui.nav.devices_description` | Managed machines and what you do with them | 被管理的系统和对它们的操作 |
| `ui.shell.chip_devices`, the header chip's label | agents | 被控端 |
| `ui.dashboard.tile_devices`, the Overview card, which links to `/agents` | Agents | 被控端 |
| `ui.devices.badge`, beside the title | {total} agents, {online} online | {total} 台被控端，{online} 台在线 |
| `ui.usage.device_row`, a usage row of a machine's key | agent {device} | 被控端 {device} |
| `ui.settings.update_confirm_body`, `ui.settings.update_confirm_body_installer` | The panel restarts, and agents on an older protocol need Reinstall on their machine page. If {version} does not answer within three minutes, {from} is put back. | 面板会重启，协议更旧的被控端要在各自的系统页上重新安装。{version} 三分钟内没有应答时，会装回 {from}。 |
| `ui.device_pick.no_devices_hint` | Add a machine on the Agents page. | 到“被控端”页添加一个系统。 |
| `ui.clients.filter_no_devices` | No agents yet. | 还没有被控端。 |
| `ui.nav.services_description` | What the hub publishes to clients | 中枢向客户端发布的内容 |
| `ui.install_agent.running_label`, the dot over the install output while it runs | installing | 安装中 |
| `ui.install_agent.done_label`, the dot once the output ends with `[exit N]` | exit {code} | 退出码 {code} |
| `ui.task.stream_closed`, the dot when the output ends with no such line | The task ended without a result | 任务没有返回结果就中断了 |
| `state.incomplete`, a machine with no default account in the sidebar's machine group, the Agents table and the machine page's header | incomplete | 未完成 |
| `code.key_passphrase_not_stored`, the install dialog's refusal of an encrypted key stored with no passphrase | This key is passphrase-protected and the hub cannot open it. Add it on the Credentials page with its passphrase. | 这个密钥有口令保护，中枢打不开它。请在凭据页带上口令添加这个密钥。 |

The **Add over SSH** button is `ui.devices.add_by_ssh`, **Add over SSH** /
**用 SSH 添加**. An app's source on the Services page is
`ui.app_source.module`, `ui.app_source.declared` or `ui.app_source.manual`.

## The Clients page's words

[ui_behavior.md](ui_behavior.md), "The Clients page", places them. The keys
are in `locales/<language>/devices.json` beside the page's other
`ui.clients.*` keys. A kind's name is its `ui.clients.kind_<kind>`, and in
Chinese a kind is 权限, as in 默认权限.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.clients.fine_mode` | Choose per app | 逐个应用选择 |
| `ui.clients.fine_mode_description` | Whether each app, share, desktop and machine has a switch of its own under its kind. A switch set here wins over its kind. | 是否在每种权限下给每个应用、共享、桌面和系统单独一个开关。这里设的开关优先于所属权限。 |
| `ui.clients.follow_kind` | Follow the kind | 跟随所属权限 |
| `ui.clients.fine_mode_clear_warning` | The switches set per app are cleared. | 逐个应用设的开关会全部清除。 |
| `ui.clients.rows_empty` | None yet | 暂时没有 |
| `ui.clients.generate_link`, the link dialog's foot | Generate link | 生成链接 |
| `ui.clients.waiting` | Waiting to join ({minutes} min left) | 等待加入（还剩 {minutes} 分钟） |
| `ui.clients.waiting_delete_body` | Its link stops working. | 它的链接随即失效。 |
| `ui.devices.generate_link`, the **Add by link** dialog's foot | Generate link | 生成链接 |
| `ui.devices.link_name_hint` | Left empty, the machine's host name names it. | 留空时用系统的主机名。 |
| `ui.clients.panel_clients`, `ui.web_shares.title`, the two panels | Clients, App shares | 客户端、应用分享 |
| `ui.web_shares.new_link` | New App share link | 新建应用分享链接 |
| `ui.web_shares.share`, on a Services page row | Share | 分享 |
| `ui.web_shares.field_name`, `field_app`, `field_expires`, `field_site` | Name, App, Expires, Site | 名称、应用、有效期、站点 |
| `ui.web_shares.expires_1d`, `expires_7d`, `expires_30d`, `until_revoked` | 1 day, 7 days, 30 days, Until revoked | 1 天、7 天、30 天、直到撤销 |
| `ui.web_shares.site_other`, `site_other_hint` | Another site; The https:// address of your own copy of the page. | 其他站点；你自己托管的那份页面的 https:// 地址。 |
| `ui.web_shares.link_once` | Anyone with this link opens this app until the share ends. Copy it now: the hub cannot show it again. | 拿到这个链接的人都能打开这个应用，直到分享结束。现在就复制：中枢之后无法再显示它。 |
| `ui.web_shares.run_account_warning`, under **App** for an app that signs visitors in as the account it runs as | Visitors use this app as {account}: they can do whatever the app lets that account do, until the link expires or is revoked. | 访客会以 {account} 的身份使用这个应用：在链接过期或撤销前，能做这个应用允许该账户做的一切。 |
| `ui.web_shares.guest_hint` | Visitors sign in as this account. Invite this address inside the app to give them a project. | 访客以这个账户登录。在应用里邀请这个地址，访客就能看到对应的项目。 |
| `ui.web_shares.expires_in` | Expires in {days} d | {days} 天后到期 |
| `ui.web_shares.online`, the share's open pages | {count} online | 在线 {count} |
| `state.share_active`, `state.share_preparing`, `state.share_unavailable`, `state.share_failed` | active, preparing, unavailable, failed | 可用、准备中、暂不可用、失败 |
| `ui.web_shares.revoke` | Revoke | 撤销 |
| `ui.web_shares.revoke_title` | Revoke {name} | 撤销 {name} |
| `ui.web_shares.revoke_body` | Every page open on this share closes, and its link stops working. | 这个分享上打开着的页面全部关闭，链接随即失效。 |
| `ui.web_shares.revoke_guest` | The guest account {email} is removed from the app; what it edited in your projects stays. | 应用里的访客账户 {email} 会删除；它在你的项目里改过的内容保留。 |
| `ui.web_shares.empty`, `ui.web_shares.empty_hint` | No App shares; Share one app's page with people who have no client. | 还没有应用分享；把一个应用的页面分享给没有客户端的人。 |
| `code.share_unknown` | This share no longer exists. | 这个分享已不存在。 |
| `code.web_share_entry_invalid` | This app's page cannot be shared. | 非法应用：这个应用的页面不能分享。 |
| `code.web_share_no_public_address` | First turn on one way in from the internet: Direct, DDNS, frps, SakuraFrp, OpenFrp, ChmlFrp or the SSH relay. | 先打开一种公网可达的外部访问：直连、DDNS、frps、SakuraFrp、OpenFrp、ChmlFrp 或 SSH 中继。 |
| `code.frps_host_invalid` | The server address {host} is neither a host name nor an IP address. | 非法服务器地址：{host} 既不是主机名，也不是 IP 地址。 |
| `code.web_share_site_invalid` | {site} is not an https:// address. | 非法站点：{site} 不是 https:// 地址。 |
| `code.web_share_unknown` | This share no longer exists. | 这个分享已不存在。 |

## The Credentials page's words

[ui_behavior.md](ui_behavior.md), "The Credentials page", places them. The
keys are in `locales/<language>/devices.json` beside the page's other `ui.credentials.*` keys, and the codes in
`codes.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.credentials.generated_title` | Generated by the hub | 中枢生成的 |
| `ui.credentials.generated_hint` | Passwords and keys the hub made for your machines. Clients receive them by themselves; you need one to sign in by hand. | 中枢为你的系统生成的密码和密钥。客户端会自己取用，手动登录时才需要它们。 |
| `ui.credentials.smb_password` | SMB password · {account} | SMB 密码 · {account} |
| `ui.credentials.seat_password` | Remote desktop password | 远程桌面密码 |
| `ui.credentials.ssh_key` | SSH key · {account} | SSH 密钥 · {account} |
| `ui.credentials.reveal`, `ui.credentials.hide`, `ui.credentials.copy`, `ui.credentials.rotate` | Reveal, Hide, Copy, Rotate | 显示、隐藏、复制、轮换 |
| `ui.credentials.rotate_title` | Rotate {name} | 轮换{name} |
| `ui.credentials.rotate_smb_body` | The share takes the new password at once. Clients use it at their next mount; a mount made by hand with the old one stops working. | 共享立即改用新密码。客户端下次挂载时自动用新密码；手动用旧密码挂载的会失效。 |
| `ui.credentials.rotate_seat_body` | Every viewer is disconnected, and clients use the new password at their next connection. | 所有正在看的人都会断开，客户端下次连接时用新密码。 |
| `ui.credentials.rotate_ssh_body` | The machine stops accepting the old key. Clients fetch the new one by themselves; a copy of the old key elsewhere stops working. | 这个系统不再接受旧密钥。客户端会自己取新密钥；别处留着的旧密钥副本随即失效。 |
| `ui.credentials.generated_empty` | No generated secrets yet | 还没有中枢生成的密钥 |
| `code.generated_credential_unknown` | The machine no longer has this secret. | 这个系统已没有这个密钥。 |
| `ui.credentials.token_delete_node_one`, a token's delete dialog for one node | Node {name} loses this token and is disabled. | 节点 {name} 会失去这个令牌并被停用。 |
| `ui.credentials.token_delete_nodes`, the same for several, `{names}` joined by `ui.credentials.name_separator` | Nodes {names} lose this token and are disabled. | 节点 {names} 会失去这个令牌并被停用。 |
| `ui.credentials.name_separator` | `, ` | 、 |

## The App share page's words

The page an App share link opens ([web_share.md](../web_share.md), "The
screens") carries its words in `shell.js`, in each of the eight languages
of "Localization", and shows the one the browser names, as "Where the
language is chosen" maps a tag. `<app>` is the link's `app.title`.

| Screen | English | Chinese |
| --- | --- | --- |
| Loading | Opening <app>… | 正在打开 <app>… |
| Loading, after 10 seconds, before the admission | The line is slow, still connecting… | 线路较慢，仍在连接… |
| Loading, after 10 seconds, after the admission | The line is slow, still loading… | 线路较慢，仍在加载… |
| The introduction | Neutrino App share / To use the shared app, open the full share link you were sent. | 微子应用分享 / 用别人发给你的完整分享链接，就能打开他分享的应用。 |
| The link is incomplete | This link is incomplete. / Copy the whole share link and open it again. | 这个链接不完整。/ 请把分享链接整段复制下来再打开。 |
| The link no longer works | This link is no longer valid. / Ask the person who shared it for a new one. | 这个链接已失效。/ 请向分享给你的人要一个新链接。 |
| The hub is offline | The hub is offline. / The computer that shares this app cannot be reached right now. | 中枢已离线。/ 分享这个应用的系统现在连不上。 |
| The app is unavailable | The app cannot be opened right now. / It opens by itself once it is back. | 应用暂时打不开。/ 恢复后会自动打开。 |
| Another tab has an app | An app is already open in another tab. / Only one can be open at a time. | 已经在另一个标签页打开了一个应用。/ 一次只能打开一个。 |
| The app moved to another tab | This app is now open in another tab. | 这个应用已在另一个标签页打开。 |
| The button of those two screens | Use here | 在这里使用 |

## The AI page's words

The **Access** panel, the **Models** panel, the **Activity** panel's
cost, range and Models table, the **Gateway settings** panel and the **Sources** panel of the AI page
([hub_components/ai.md](../hub_components/ai.md), "What each panel surface
owns"). `ui.ai.endpoint`'s line shows `http://127.0.0.1:<port>`, since the
gateway listens on the hub's loopback alone. A plugin's two texts are
`ui.ai.plugin_<key>` and `ui.ai.plugin_<key>_about`, and every key of the
gateway's plugin table has them in each language.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.ai.plugins_apply_hint`, the hint of the **Gateway settings** bar while a switch moved and the port did not | Takes effect at once, with no restart of the gateway. | 立即生效，网关不重启。 |
| `ui.ai.plugins_apply_warning`, its warning while a plugin is turned off | Turning a plugin off ends the answers it is sending now. | 关闭插件会中断它正在传送的回答。 |
| `code.plugin_not_loaded`, in red under the plugin's switch | The gateway did not load this plugin. Its journal has the reason. | 网关没有加载这个插件，原因见网关日志。 |
| `ui.ai.sources_title`, the panel of the accounts, the providers and the engines ([ui_behavior.md](ui_behavior.md), "The Sources panel of the AI page") | Sources | 来源 |
| `ui.ai.add_account`, `ui.ai.add_provider`, `ui.ai.merge_levels`, its head's buttons | Add account, Add provider, Merge levels | 添加账号、添加提供方、合并同级 |
| `ui.ai.merge_cancel`, `ui.ai.merge_done`, the two in place of the last while rows are picked | Cancel merge, Finish merge | 取消合并、完成合并 |
| `ui.ai.source_level`, the title of a level's number | Level {level} | 第 {level} 级 |
| `ui.ai.level_split`, the title of the button on a merged level's bracket | Split this level | 拆开同级 |
| `ui.ai.sources_apply`, its apply bar | Apply sources | 应用来源 |
| `ui.ai.sources_apply_warning`, the bar's warning while a provider's level or switch changed | The gateway restarts, and requests in flight fail. | 网关会重启，进行中的请求会失败。 |
| `ui.ai.kind_anthropic`, `ui.ai.kind_openai`, `ui.ai.kind_gemini`, `ui.ai.kind_vertex`, `ui.ai.kind_xai`, `ui.ai.kind_meta`, `ui.ai.kind_custom`, the provider form's kinds, each with the API it speaks | Anthropic — /v1/messages, OpenAI — /v1/responses, Gemini — generateContent, Vertex AI — generateContent, xAI — /responses, Meta — /responses, OpenAI-compatible — /chat/completions | the same, but OpenAI 兼容 — /chat/completions |
| `code.account_level_mismatch`, in the bar when the accounts changed elsewhere | The account list changed; check it and apply again. | 账号列表已经变了，请检查后再应用。 |
| `code.provider_level_mismatch`, when the providers or the engines did | The provider list changed; check it and apply again. | 提供方列表已经变了，请检查后再应用。 |
| `ui.ai.cost_today`, `ui.ai.equivalent_cost_today`, today's line on Activity ([ui_behavior.md](ui_behavior.md), "The Activity panel of the AI page") | actual cost today, equivalent cost today | 今日实际费用、今日等效费用 |
| `ui.ai.view_models`, the view chip of the Models table | Models | 模型 |
| `ui.usage.header_cost`, `ui.usage.header_equivalent_cost`, the tables' two cost columns, the **Models** panel's and the **Details** figures' ([hub_components/ai.md](../hub_components/ai.md), "Cost") | Actual cost, Equivalent cost | 实际费用、等效费用 |
| `ui.usage.header_model`, the Models table's first column | Model | 模型 |
| `ui.usage.hub_row`, the owner of the hub's own key in the Keys table | tests on this page | 本页的测试 |
| `ui.usage.no_price`, a row with requests and no cost | no price | 无价格 |
| `ui.usage.unpriced_requests`, the title of a cost with requests left unpriced | {count} requests with no price | {count} 个请求没有价格 |
| `ui.usage.model_unknown`, the row of the days stored before the model field | model unknown | 模型未知 |
| `ui.usage.models_empty`, the Models table with no row | No model activity yet | 还没有模型活动 |
| `ui.ai.field_vendor`, the provider form's first field ([ui_behavior.md](ui_behavior.md), "The provider form of the AI page") | Vendor | 服务商 |
| `ui.ai.vendor_deepseek`, `ui.ai.vendor_kimi`, `ui.ai.vendor_zhipu`, `ui.ai.vendor_qwen`, `ui.ai.vendor_doubao`, `ui.ai.vendor_minimax`, `ui.ai.vendor_openrouter`, `ui.ai.vendor_siliconflow`, `ui.ai.vendor_mistral`, `ui.ai.vendor_xai`, `ui.ai.vendor_custom`, its choices | DeepSeek, Kimi, Zhipu GLM, Qwen, Doubao, MiniMax, OpenRouter, SiliconFlow, Mistral, xAI, Custom | DeepSeek、Kimi、智谱 GLM、通义千问、豆包、MiniMax、OpenRouter、硅基流动、Mistral、xAI、自定义 |
| `ui.ai.field_endpoint`, the picker of a vendor's endpoints | Plan and region | 套餐和地区 |
| `ui.ai.endpoint_api`, `ui.ai.endpoint_api_cn`, `ui.ai.endpoint_api_global`, `ui.ai.endpoint_plan`, `ui.ai.endpoint_plan_cn`, `ui.ai.endpoint_plan_global`, its choices | API, API (mainland China), API (international), Coding Plan, Coding Plan (mainland China), Coding Plan (international) | API、API（中国大陆）、API（国际）、Coding Plan、Coding Plan（中国大陆）、Coding Plan（国际） |
| `state.paused`, an account's status while it is paused ([ui_behavior.md](ui_behavior.md), "The Sources panel of the AI page") | paused | 已暂停 |
| `ui.ai.limited_until`, an account's status while the gateway cools it, `{time}` the clock time it serves again, with the date when that is not today | limited until {time} | 受限至 {time} |
| `ui.ai.plan`, a Codex account's plan as the vendor names it | {plan} plan | {plan} 套餐 |
| `ui.ai.plan_until`, the end of that subscription | until {date} | {date} 到期 |
| `ui.ai.quota_5h`, `ui.ai.quota_1d`, `ui.ai.quota_7d`, `ui.ai.quota_month`, the words under an account's rings | 5 h, 1 day, 7 days, Month | 5 小时、1 天、7 天、本月 |
| `ui.ai.quota_7d_model`, the word under a model's own weekly ring, `{model}` its family such as `Fable` | {model} 7 days | {model} 7 天 |
| `ui.ai.quota_7d_scope`, the word under the weekly ring of a usage scope no model has claimed yet | One model 7 days | 单个模型 7 天 |
| `ui.ai.quota_not_started`, under a ring in place of its reset, a window not started | not started | 未开始 |
| `ui.ai.quota_resets`, under a ring | resets {time} | {time} 重置 |
| `ui.ai.thread_turns`, the word under the ring of a Claude account's turns | Incremental | 增量发送 |
| `ui.ai.thread_turns_count`, under that word | {continued} / {total} turns | {continued} / {total} 轮 |
| `ui.ai.thread_turns_title`, the title of that ring's cell | Last 7 days: {continued} of {total} turns sent only new content | 最近 7 天：{total} 轮里有 {continued} 轮只发了新内容 |
| `ui.ai.quota_updated`, after the rings, `{ago}` the newest window's time | updated {ago} | 更新于 {ago} |
| `ui.ai.refresh`, an account row's read of its quota | Refresh | 刷新 |
| `ui.ai.pause`, `ui.ai.resume`, an account row's pause and its undo | Pause, Resume | 暂停、恢复 |
| `code.quota_read_failed`, under a row whose **Refresh** failed | The quota read failed with {status}. | 额度读取失败：{status}。 |
| `code.quota_read_unparsed` | The vendor's answer held no quota window. | 服务商的回复里没有额度窗口。 |
| `code.quota_read_unsupported` | {provider} accounts have no quota read. | {provider} 账号不能读取额度。 |
| `ui.ai.access_hint` | For a tool on the hub's machine, or one using an SSH tunnel to it. | 给中枢所在系统上的工具用，或经 SSH 隧道连到它的工具用。 |
| `ui.ai.keys_empty_hint` | Generate one for a tool on the hub's machine. | 给中枢所在系统上的工具生成一个。 |
| `ui.ai.key_default_name` | tool | 工具 |
| `ui.ai.key_name_placeholder` | e.g. my tool | 例如 我的工具 |
| `ui.ai.port_apply_warning` | A tool set up by hand with a generated key stops reaching the gateway until its endpoint is changed too. | 手动配置了生成密钥的工具，在地址改过来之前都连不上网关。 |
| `ui.ai.port_reached_at`, `{origin}` being `http://127.0.0.1:<port>` | Reached at {origin}. | 当前地址 {origin}。 |
| `ui.ai.default_model`, the Access panel's picker ([ui_behavior.md](ui_behavior.md), "The Access panel of the AI page") | Default model | 默认模型 |
| `ui.ai.default_model_not_served`, at the right of a saved pick the gateway no longer serves | no longer served | 已不再提供 |
| `ui.ai.access_apply`, the Access panel's apply bar | Apply access settings | 应用接入配置 |
| `ui.ai.access_apply_warning`, shown only while an installed Ayakaleaf follows the gateway default ([ui_behavior.md](ui_behavior.md), "The Access panel of the AI page") | An Ayakaleaf on the gateway default restarts. | 用网关默认的 Ayakaleaf 会重启。 |
| `code.model_not_served` | The gateway does not serve {model}. | 网关不提供 {model}。 |
| `ui.ai.engine_provider`, the name of a provider generated from a machine's engine, `engine` the module's title ([ui_behavior.md](ui_behavior.md), "The Sources panel of the AI page") | from {machine}'s {engine} | 来自 {machine} 的 {engine} |
| `ui.ai.engine_models`, that row's link to the machine's tab of the engine, with its panel open | Manage | 管理 |
| `ui.ai.models_title`, the Models panel ([ui_behavior.md](ui_behavior.md), "The Models panel of the AI page") | Models | 模型 |
| `ui.ai.context_col_model`, `ui.ai.context_col_source`, `ui.ai.context_col_tokens`, its head row | Model, From, Context | 模型、来源、上下文 |
| `ui.ai.context_setting`, a machine's Ollama setting under an Ollama name | setting {length} | 设置 {length} |
| `ui.ai.context_trained`, the model's trained length beside it | model max {length} | 模型上限 {length} |
| `ui.ai.context_empty` | No models served yet | 还没有在服务的模型 |
| `ui.ai.model_configure`, a cloud row's button, the words of the machine page's **Configure** | Configure | 配置 |
| `ui.ai.model_configure_title`, the dialog it opens | Configure {model} | 配置 {model} |
| `ui.ai.model_context_length`, the dialog's length field, the words of the Ollama tab's **Context length (tokens)** | Context length (tokens) | 上下文长度（token） |
| `ui.ai.context_reset`, `{length}` being the name's default | Reset to {length} | 恢复为 {length} |
| `ui.ai.price_input`, `ui.ai.price_output`, `ui.ai.price_currency`, the dialog's price fields | Input price, Output price, Currency | 输入价格、输出价格、币种 |
| `ui.ai.price_unit`, their hint | per 1M tokens | 每百万 tokens |
| `ui.ai.currency_usd`, `ui.ai.currency_cny`, the currency picker's choices | USD, CNY | 美元、人民币 |
| `ui.ai.price_reset`, `{price}` being the default's two prices, such as `$0.28 / $1.10` | Reset to {price} | 恢复为 {price} |
| `ui.ai.no_price`, the placeholder of a name no source prices | no price | 无价格 |
| `ui.ai.model_save`, the dialog's write | Save | 保存 |
| `ui.ai.model_details`, a row's button | Details | 详情 |
| `ui.ai.model_details_title`, the dialog it opens | Usage and prices of {model} | {model} 的用量和价格 |
| `ui.ai.details_range_day`, `ui.ai.details_range_week`, `ui.ai.details_range_month`, `ui.ai.details_range_year`, the range of its figures | Last 24 hours, Last 7 days, Last 30 days, Last 12 months | 最近 24 小时、最近 7 天、最近 30 天、最近 12 个月 |
| `ui.ai.details_price`, one of its figures | Price | 价格 |
| `ui.ai.source_account`, `ui.ai.source_provider`, a source's kind in its box | Account, Provider | 账号、提供方 |
| `code.context_length_invalid`, under the dialog's length field and as the refusal of `ai/model/set` | The context length must be between {min} and {max} tokens. | 非法上下文长度：要在 {min} 到 {max} 个 token 之间。 |
| `code.price_invalid`, under the dialog's price fields and as the refusal of `ai/model/set` | A price must be a number from {min} to {max}, with at most 6 decimals. | 非法价格：要是 {min} 到 {max} 之间的数，最多 6 位小数。 |
| `code.currency_invalid`, the refusal of `ai/model/set` | The currency must be USD or CNY. | 非法币种：只能是 USD 或 CNY。 |

## The setup's account screen's words

The screen of the setup page that asks the default account
([ui_behavior.md](ui_behavior.md), "The setup page"). The keys are in
`locales/<language>/setup.json`. The terminal wizard of `nhub setup` says the
English words.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.setup.screen_account` | Your account on this machine | 你在这个系统上的账户 |
| `ui.setup.account_lead` | The account you pick is this machine's default account and cannot be changed later. | 你选的账户就是这个系统的默认账户，之后不能更改。 |
| `ui.setup.account` | Account | 账户 |
| `ui.setup.account_password` | Password | 密码 |
| `ui.setup.review_account` | Default account | 默认账户 |

## The machine page's words

The machine page's sections, the available accounts, the catalog and a
module's version line ([ui_behavior.md](ui_behavior.md), "The machine
page"). The model pickers follow the desktop client's words for its AI page
where they fit.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.machine.agent_version` | Agent v{version} | 被控端 v{version} |
| `ui.machine.monitor` | Monitor | 监控 |
| `ui.machine.modules` | Modules | 模块 |
| `ui.machine.agent` | The agent | 被控端本身 |
| `ui.machine.agent_update` | Update agent | 更新被控端 |
| `ui.machine.agent_reinstall` | Reinstall | 重新安装 |
| `ui.accounts.title` | Available accounts | 可用账户 |
| `ui.accounts.empty` | No account added yet. | 还没有添加账户。 |
| `ui.accounts.empty_hint` | Add the accounts of this machine its terminal, files and programs run as. | 添加这个系统上的账户，终端、文件和各个程序都以这些账户运行。 |
| `ui.accounts.add` | Add | 添加 |
| `ui.accounts.system_account` | System account | 系统账户 |
| `ui.accounts.password` | Password | 密码 |
| `ui.accounts.password_hint` | Windows signs this account in with it for every feature. | Windows 的各项功能都用它登录这个账户。 |
| `ui.accounts.share_path` | Share path | 文件共享路径 |
| `ui.accounts.shell` | Shell | 默认 shell |
| `ui.accounts.ai_tools` | AI tools use the hub's gateway | AI 工具使用中枢网关 |
| `ui.accounts.cancel`, `ui.accounts.save`, the foot of an account's form | Cancel, Save | 取消、保存 |
| `ui.accounts.edit`, `ui.accounts.remove` | Edit, Remove | 编辑、移除 |
| `ui.accounts.remove_title` | Remove {account} | 移除 {account} |
| `ui.accounts.remove_body` | What runs as {account} stops: {modules}. Its AI tools go back to their own settings. | {modules} 不再以 {account} 运行，它的 AI 工具改回原来的设置。 |
| `ui.accounts.remove_body_none` | {account} leaves this machine's accounts, and its AI tools go back to their own settings. | {account} 从这个系统的可用账户里移除，它的 AI 工具改回原来的设置。 |
| `ui.accounts.default`, the chip of the default account's row | Default | 默认 |
| `ui.accounts.make_default`, the confirming button of the first account's dialog | Make default | 设为默认 |
| `ui.accounts.default_title` | Make {account} the default account | 把 {account} 设为默认账户 |
| `ui.accounts.default_body` | {account} becomes this machine's default account and cannot be changed later. | {account} 会成为这个系统的默认账户，之后不能更改。 |
| `ui.modules.default_needed`, every apply bar's reason on a machine with no default account | Add this machine's default account under Available accounts first. | 先在“可用账户”里添加这个系统的默认账户。 |
| `code.account_no_login` | {account} cannot log in on this machine: it has no login shell or no home. | {account} 不能在这个系统上登录：它没有登录 shell 或家目录。 |
| `code.account_is_default` | {account} is this machine's default account. | {account} 是这个系统的默认账户。 |
| `code.default_account_missing` | This machine has no default account yet. | 这个系统还没有默认账户。 |
| `ui.machine.version`, `ui.machine.platform`, `ui.machine.hostname`, `ui.machine.last_report` | Version, Platform, Host name, Last report | 版本、平台、主机名、最后上报 |
| `ui.machine.uptime`, `ui.machine.load`, `ui.machine.disk`, `ui.machine.temperature` | Uptime, Load 1/5/15 min, Disk, Temperature | 运行时间、负载 1/5/15 分钟、磁盘、温度 |
| `ui.machine.not_found` | This machine is not on record. | 没有这个系统的记录。 |
| `ui.ai_tools.gateway_default` | Gateway default | 网关默认 |
| `ui.modules.tabs_title` | Module configuration | 模块配置 |
| `ui.modules.source_agent`, `ui.modules.source_system`, `ui.modules.source_upstream`, `ui.modules.source_container`, the source chip of a module's tab | Built-in, System, Upstream, Container | 自带、系统、外部源、容器 |
| `ui.modules.kind_system_service`, `ui.modules.kind_account_service`, `ui.modules.kind_program`, the kind chip of a module's tab | System service, Account service, Program | 系统服务、账户服务、普通程序 |
| `ui.modules.forward_only`, the chip of a module whose data moves forward only | Upgrade only | 只能升级 |
| `ui.modules.capability_cli`, `ui.modules.capability_network_app`, `ui.modules.capability_desktop`, the words of the capability chip of a module's tab and of a catalog card | Command line, Network app, Desktop | 命令行、网络应用、桌面端 |
| `ui.modules.no_digest`, the chip of a module a file of which has no publisher's digest | No digest | 无校验值 |
| `ui.modules.obsolete`, the chip of a module no longer supported, its catalog card's tag and the label of its circled mark in the module list | Obsolete | 不再支持 |
| `ui.modules.log_title` | Log · last 200 lines | 日志 · 最后 200 行 |
| `ui.modules.config_title` | Configuration | 配置 |
| `ui.modules.enabled_accounts` | Enabled accounts | 启用的账户 |
| `ui.samba.home_shares`, `ui.samba.folder_shares`, the File share tab's two panels | Home shares, Folder shares | 主目录共享、文件夹共享 |
| `ui.samba.home_shares_hint` | One share for each checked account, named after it, at its share path. | 每个勾选的账户一个共享，以账户命名，位置是它的文件共享路径。 |
| `ui.samba.folder_shares_hint` | A folder you name, shared with the accounts you check. Each account's files are written as that account. | 你命名的一个文件夹，共享给勾选的账户。每个账户写入的文件都归它自己。 |
| `ui.samba.folder_add` | Add | 添加 |
| `ui.samba.folder_name`, `ui.samba.folder_path`, `ui.samba.folder_accounts` | Name, Folder, Accounts | 名称、文件夹、账户 |
| `ui.samba.folder_edit`, `ui.samba.folder_remove` | Edit, Remove | 编辑、移除 |
| `ui.samba.folder_remove_title` | Remove {name} | 移除 {name} |
| `ui.samba.folder_remove_body` | The share goes away. The folder {path} and its files stay. | 共享会移除，文件夹 {path} 和里面的文件都保留。 |
| `ui.samba.folder_empty` | No folder shares yet. | 还没有文件夹共享。 |
| `ui.samba.folder_no_accounts` | Enable an account under Home shares first. | 先在“主目录共享”里启用账户。 |
| `ui.samba.stop_title` | Stop File share on {device} | 停止 {device} 上的文件共享 |
| `ui.samba.stop_body` | The machine's SMB server stops, with every share on it. | 这个系统的 SMB 服务会停止，上面所有共享都会停。 |
| `code.share_name_invalid` | {name} cannot name a share: use 1 to 64 letters, digits, -, _ and ., other than global, homes and printers. | {name} 不能用作共享名：只能用 1 到 64 个字母、数字、-、_ 和 .，也不能是 global、homes 或 printers。 |
| `code.share_account_not_enabled` | {account} is not enabled for this machine's file share. | 这个系统的文件共享没有启用 {account}。 |
| `code.folder_share_unknown` | This machine has no folder share named {name}. | 这个系统没有叫 {name} 的文件夹共享。 |
| `ui.modules.add_module` | + Add module | + 添加模块 |
| `ui.module_catalog.title` | Add module | 添加模块 |
| `ui.module_catalog.search` | Search names and descriptions | 搜索名称或说明 |
| `ui.module_catalog.close` | Close | 关闭 |
| `ui.module_catalog.category_all`, `_ai_agent`, `_ai_harness`, `_ai_assistant`, `_ai_chatbot`, `_ai_local_model`, `_ai_image_video`, `_ai_editor`, `_ai_paper`, `_ai_notes`, `_code_hosting`, `_system_access`, `_containers` | All, AI agents, AI harnesses, AI assistants, AI chat bots, AI local models, AI images and video, AI editors, AI paper writing, AI notes, Hosting code, System access, Containers | 全部、AI agent、AI harness、AI 助手、AI 聊天机器人、AI 本地模型、AI 生图和视频、AI 编辑器、AI 写论文、AI 笔记、放代码、系统访问、跑容器 |
| `ui.module_catalog.<module>` | one line on the module, in each language | |
| `ui.module_catalog.requires`, under the line of a module that requires another | Needs: {modules} | 需要：{modules} |
| `ui.modules.install_title` | Install {module} on {device} | 在 {device} 上安装 {module} |
| `ui.modules.install_requires_body`, the body of **Install** on a module whose required modules are absent, the modules listed under it one to a line | Installing this also installs: | 安装本项会额外安装以下模块： |
| `ui.modules.install_requires_question`, under that list | Install? | 要安装吗？ |
| `ui.confirm.yes`, `ui.confirm.no`, its two buttons | Yes, No | 是，否 |
| `ui.ssh_server.host_key` | Host key {fingerprint} | 主机密钥 {fingerprint} |
| `ui.ssh_server.apply` | Apply SSH server | 应用 SSH 服务器 |
| `state.queued` | queued | 排队中 |
| `state.starting`, a tab's word after **Start** until the machine reports another state | starting | 启动中 |
| `state.stopping`, a tab's word after **Stop** until the machine reports another state | stopping | 停止中 |
| `state.running_no_accounts`, the state line of a running module of the account layer with no enabled account | running, no accounts | 运行中，没有账户 |
| `state.install_failed`, and `ui.module_state.install_failed` on a machine chip | install failed | 安装失败 |
| `state.ai_tools_switched` | Uses the hub's AI gateway | 使用中枢的 AI 网关 |
| `state.ai_tools_switched_back` | Uses its own settings | 使用自己原来的设置 |
| `ui.ai_tools.switch_back_failed`, an account `failed` with `switch_failed` while its switch is off | cc-switch did not put the tools back to their own settings: {detail} | cc-switch 没能把工具改回原来的设置：{detail} |
| `ui.ai_tools.coding_agent`, `ui.ai_tools.other_apps`, the two tabs of an account's AI tools | Coding agent, Other apps | Coding agent、其它应用 |
| `ui.ai_tools.all_on`, `ui.ai_tools.all_off` | All on, All off | 全开、全关 |
| `ui.ai_tools.tool_<key>`, one per key of `tool_configs` | Claude Code, Claude Desktop, Codex, Gemini CLI, Grok Build, OpenCode, OpenClaw, Hermes Agent, pi, MiniMax Code, Kimi Code, DeepSeek Harness, Antigravity CLI, Oh My Pi, Copilot CLI, WorkBuddy, CodeBuddy Code, ZCode, Qoder CLI, SiYuan, Hermes WebUI, Ayakaleaf, AstrBot | the same names, SiYuan as 思源笔记 |
| `ui.ai_tools.slot_default`, `ui.ai_tools.slot_opus`, `ui.ai_tools.slot_sonnet`, `ui.ai_tools.slot_haiku` | Default model, Opus slot, Sonnet slot, Haiku slot | 默认模型、Opus 档位、Sonnet 档位、Haiku 档位 |
| `ui.ai_tools.codex_effort` | Reasoning effort | 推理强度 |
| `ui.ai_tools.cache_time` | Automatic cache time | 自动识别缓存时间 |
| `code.gateway_not_serving` | The hub's AI gateway serves no model yet; set it up on the AI page first. | 中枢的 AI 网关还没有可用的模型，先到 AI 页设置好。 |
| `ui.modules.version_installed` | Installed {version} | 已安装 {version} |
| `ui.modules.version_newest` | newest {version} | 最新 {version} |
| `ui.modules.update` | Update | 更新 |
| `ui.modules.install_version` | Install another version… | 安装另一个版本… |
| `ui.modules.version_tested` | tested | 已测试 |
| `ui.modules.version_untested` | untested | 未测试 |
| `ui.modules.version_follow_tested` | Follow the tested version | 跟随已测试的版本 |
| `ui.modules.auto_update` | Automatic update | 自动更新 |
| `ui.modules.version_updating`, the version line while a version switch runs | Updating to {version} | 正在更新到 {version} |
| `code.download_failed` | No source served {file}: {sources} | 没有来源能提供 {file}：{sources} |
| `code.version_switch_failed` | Version {version} did not start, so the previous version runs again: {detail} | 版本 {version} 没能启动，已换回原来的版本：{detail} |
| `code.version_unknown` | Version {version} is not listed for this machine. | 这个系统没有版本 {version}。 |
| `code.version_locked` | The version of {module} is fixed and cannot be chosen. | {module} 的版本是固定的，不能选择。 |
| `code.version_older_than_run` | {module} has run {newest_run} on this machine and moved its data forward, so it cannot install the older {version}. | {module} 在这个系统上运行过 {newest_run}，数据已经往前迁移，不能安装更旧的 {version}。 |
| `code.module_obsolete` | {module} is no longer supported and cannot be installed or changed. | {module} 已不再支持，不能安装或更改。 |
| `code.module_conflict` | Remove the conflicting install of {module} first. | 先卸载 {module} 已存在的冲突版本。 |
| `code.module_data_unknown` | The module holds no data named {id}. | 模块没有名为 {id} 的数据。 |
| `code.conflict_remove_failed` | The conflicting install could not be removed: {detail} | 无法卸载冲突版本：{detail} |
| `code.data_remove_failed` | The data could not be deleted: {detail} | 无法删除数据：{detail} |
| `code.components_empty` | Choose at least one component. | 至少选择一个组件。 |
| `code.network_app_not_chosen` | {module} serves no accounts while its web service is not chosen. | {module} 的网页服务没有勾选，不能为账户启用。 |
| `code.component_unknown` | This machine has no component {component}. | 这个系统没有组件 {component}。 |
| `code.component_unsupported` | This machine cannot install the component {component}. | 这个系统不能安装组件 {component}。 |
| `ui.modules.stopped_hint`, the hint of every apply bar of a module's panel while its module's `want` is not `running`, and under the file share's folder shares. The panels of the modules the agent carries keep their own hint | The module is stopped; these settings take effect at the next Start. | 模块已停止，这些设置在下次启动时生效。 |

A module tab's chips hold one short label each. What each label says and which
install method reads as which source is
[agent/module_install.md](../agent/module_install.md), "The source chip and the
kind chip", and which module reads as which kind is the one module table of
[agent/accounts.md](../agent/accounts.md), "Which modules serve which accounts":

| Chip | English | Chinese |
| --- | --- | --- |
| source | Built-in | 自带 |
| source | System | 系统 |
| source | Upstream | 外部源 |
| source | Container | 容器 |
| kind | System service | 系统服务 |
| kind | Account service | 账户服务 |
| kind | Program | 普通程序 |
| capability | Command line | 命令行 |
| capability | Network app | 网络应用 |
| capability | Desktop | 桌面端 |
| obsolete | Obsolete | 不再支持 |

The capability chip holds every word of the module's capabilities in one
label, joined by ` · ` in the order of the table: 命令行 · 网络应用 · 桌面端.
A component's checkbox reads the component's own title, which its manifest
gives in each language ([agent/module_install.md](../agent/module_install.md),
"Components").

Codex, Claude Code, OpenCode, Grok Build, MiniMax Code and Qoder CLI read Program and Upstream, and CodeBuddy Code Account service and Upstream.

**Configure** is `ui.modules.configure` and its closing word
`ui.modules.configure_close`, the page's existing words. The desktop
client's reason for its disabled AI page and the code its command line
refuses with:

| Key | English | Chinese |
| --- | --- | --- |
| `ui.reason.ai_managed`, `code.ai_tools_managed` | This is an agent's machine: set its AI tools on the hub's panel, in the account's form on its machine page. | 这是被控端所在的系统，请到中枢面板上它的系统页，在账户的表单里设置它的 AI 工具。 |
| `code.config_invalid`, a module's refusal of a stored setting, `field` the setting's key | The {field} setting holds a value this module cannot take. | 非法模块设置：{field} 不是这个模块能用的值。 |

## A module task's words

The step list under a module tab's state line, the words of a step's wait,
and the codes a task ends with ([ui_behavior.md](ui_behavior.md), "The machine
page"; [agent.md](../agent.md), "The steps"). The `ui.*` keys are in
`locales/<language>/modules.json` and the `code.*` keys in `codes.json`. A
step's words are a label with no full stop; a wait and a code are
sentences.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.modules.step.packages` | Install system packages | 安装系统软件包 |
| `ui.modules.step.artifact`, in a plan with several `artifact` steps, for an artifact with no words of its own | Install {name} | 安装 {name} |
| `ui.modules.step.artifact_alone`, in a plan with one `artifact` step, for an artifact with no words of its own | Install the program | 安装程序 |
| `ui.modules.step.verify` | Check the install | 检查安装结果 |
| `ui.modules.step.switch` | Switch to version {version} | 切换到版本 {version} |
| `ui.modules.step.configure` | Apply the configuration | 应用配置 |
| `ui.modules.step.account` | Set up account {account} | 设置账户 {account} |
| `ui.modules.step.npm` | Run npm for {account} | 为 {account} 运行 npm |
| `ui.modules.step.start` | Start the module | 启动模块 |
| `ui.modules.step.stop` | Stop the module | 停止模块 |
| `ui.modules.step.uninstall` | Uninstall the module | 卸载模块 |
| `ui.modules.step.remove_data` | Delete the chosen data | 删除选中的数据 |
| `ui.modules.step.remove_conflict` | Remove the conflicting install | 卸载已存在的冲突版本 |
| `ui.modules.step.wait_module` | Wait for {module} | 等待“{module}” |
| `ui.modules.step.pull`, for an image with no words of its own | Pull image {image} | 拉取镜像 {image} |
| `ui.modules.step.render` | Create the containers | 创建容器 |
| `ui.modules.step.windows_features` | Turn on Windows features | 打开 Windows 功能 |
| `ui.modules.step.restart` | Wait for the restart | 等待重启 |
| `ui.modules.step.machine` | Set up the Podman machine | 准备 Podman 虚拟机 |
| `ui.modules.step.command_line_tools` | Install Apple's Command Line Tools | 安装 Apple 命令行工具 |
| `ui.modules.step.settings` | Write the first settings | 写入初始设置 |
| `ui.modules.step.first_start` | First start | 首次启动 |
| `ui.modules.step.update_check` | Read the update setting | 读取更新设置 |
| `ui.modules.step.replica_set` | Set up the database | 初始化数据库 |
| `ui.modules.step.wait_app` | Wait for the app to start | 等待应用启动 |
| `ui.modules.step.admin` | Create the administrator | 创建管理员 |
| `ui.modules.step.tex` | Install TeX packages | 安装 TeX 宏包 |
| `ui.modules.step.guests` | Create the App share guests | 建好应用分享的访客账户 |
| `ui.modules.step.tools` | Set the AI tools of {account} | 设置 {account} 的 AI 工具 |
| `ui.modules.step.desktop`, the step that makes a desktop app's shortcut | Create the shortcut | 创建快捷方式 |
| `ui.modules.step.remove_component`, the step that removes an unchecked component | Remove {component} | 移除“{component}” |
| `ui.modules.failed_step`, the first line of a failed row's notice, `{step}` being one of the step words above | Failed at step {index} of {count}: {step} | 第 {index}/{count} 步失败：{step} |

An `artifact` step reads its artifact's own words,
`ui.modules.step.artifact.<module>.<artifact>`, and a `pull` step its
image's, `ui.modules.step.pull.<module>.<image>`. Every artifact of a
manifest entry that names more than one has them, except an npm package,
which takes no step of its own:

| Key | English | Chinese |
| --- | --- | --- |
| `ui.modules.step.artifact.podman.wsl` | Install WSL | 安装 WSL |
| `ui.modules.step.artifact.podman.podman` | Install Podman | 安装 Podman |
| `ui.modules.step.artifact.podman.image` | Download the machine image | 下载虚拟机映像 |
| `ui.modules.step.artifact.cloudcli.node`, `ui.modules.step.artifact.codeg.node`, `ui.modules.step.artifact.dsh.node`, `ui.modules.step.artifact.grok_build.node`, `ui.modules.step.artifact.minimax_code.node`, `ui.modules.step.artifact.codebuddy_code.node`, `ui.modules.step.artifact.qoder_cli.node`, `ui.modules.step.artifact.gemini_cli.node` | Install Node.js | 安装 Node.js |
| `ui.modules.step.artifact.gemini_cli.gemini` | Install Gemini CLI | 安装 Gemini CLI |
| `ui.modules.step.artifact.codeg.server` | Install the Codeg server | 安装 Codeg 服务端 |
| `ui.modules.step.artifact.openidea.server` | Install the OpenIDEA server | 安装 OpenIDEA 服务端 |
| `ui.modules.step.artifact.openidea.frontend` | Install the OpenIDEA web page | 安装 OpenIDEA 网页 |
| `ui.modules.step.artifact.openidea.desktop` | Install OpenIDEA desktop | 安装 OpenIDEA 桌面版 |
| `ui.modules.step.artifact.gitea.git` | Install Git | 安装 Git |
| `ui.modules.step.artifact.gitea.gitea` | Install Gitea | 安装 Gitea |
| `ui.modules.step.artifact.comfyui.python` | Install Python | 安装 Python |
| `ui.modules.step.artifact.comfyui.uv` | Install uv | 安装 uv |
| `ui.modules.step.artifact.comfyui.source` | Install ComfyUI | 安装 ComfyUI |
| `ui.modules.step.artifact.comfyui.vc_runtime`, `ui.modules.step.artifact.dsh.vc_runtime` | Install the Visual C++ runtime | 安装 Visual C++ 运行库 |
| `ui.modules.step.artifact.dsh.pnpm` | Install pnpm | 安装 pnpm |
| `ui.modules.step.artifact.comfyui.mcp` | Install comfy-mcp | 安装 comfy-mcp |
| `ui.modules.step.artifact.comfyui.venv` | Install ComfyUI's Python packages | 安装 ComfyUI 的 Python 软件包 |
| `ui.modules.step.pull.ayakaleaf.app` | Pull the Ayakaleaf image | 拉取 Ayakaleaf 镜像 |
| `ui.modules.step.pull.ayakaleaf.mongo` | Pull the MongoDB image | 拉取 MongoDB 镜像 |
| `ui.modules.step.pull.ayakaleaf.redis` | Pull the Redis image | 拉取 Redis 镜像 |
| `ui.modules.step.pull.hermes_webui.webui` | Pull the Hermes WebUI image | 拉取 Hermes WebUI 镜像 |
| `ui.modules.step.pull.hermes_webui.agent` | Pull the Hermes Agent image | 拉取 Hermes Agent 镜像 |

In a step, a wait or a code, `{lock}` reads as the lock's words below, `{module}`
as the module's title, and `{state}` as the state's word. In a step,
`{component}` reads as the component's title. A `{module}` of
`agent`, the self-update, reads `ui.modules.holder_agent`, and an empty
`{holder}` reads `ui.modules.holder_unnamed`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.modules.lock.containers` | the container engine | 容器引擎 |
| `ui.modules.lock.package_manager` | the package manager | 包管理器 |
| `ui.modules.lock.system_accounts` | the system accounts | 系统账户 |
| `ui.modules.holder_agent` | the agent's update | 被控端更新 |
| `ui.modules.holder_unnamed` | another program | 另一个程序 |
| `code.waiting_for_lock` | Waiting for {lock}, held by {module}. | 在等“{module}”用完{lock}。 |
| `code.waiting_for_package_manager` | Waiting for the system's package manager, held by {holder}. | 在等系统的包管理器空出来（占用者：{holder}）。 |
| `code.waiting_for_module` | Waiting for {module} to be ready. | 在等“{module}”准备好。 |
| `code.waiting_for_check` | Checking every {seconds} seconds. | 每 {seconds} 秒检查一次。 |
| `code.module_needed` | This module needs {module} running, and the state of {module} is {state}. Press Install to try both again. | 这个模块需要“{module}”在运行，而“{module}”现在的状态是“{state}”。按“安装”会把两个模块一起重试。 |
| `code.module_needed_start` | This module needs {module} running, and the state of {module} is {state}. Press Start to try both again. | 这个模块需要“{module}”在运行，而“{module}”现在的状态是“{state}”。按“启动”会把两个模块一起重试。 |
| `code.package_manager_busy` | The system's package manager stayed busy for 5 minutes, held by {holder}; try again later. | 系统的包管理器一直在忙，等了 5 分钟（占用者：{holder}），稍后再试。 |
| `code.state_not_settled` | {module} is still applying its configuration. | “{module}”还在应用配置。 |

## The uninstall dialog's words

Every module's **Uninstall** opens one dialog ([ui_behavior.md](ui_behavior.md),
"The machine page"). Its words are catalog keys in
`locales/<language>/modules.json`; `ui.modules.uninstall_body` goes.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.modules.uninstall_title` | Uninstall {module} from {device} | 从 {device} 卸载 {module} |
| `ui.modules.uninstall` | Uninstall | 卸载 |
| `ui.modules.uninstall_always`, the dialog's first line | The module's programs and services are always removed. Checked data is deleted with them, and unchecked data stays. | 模块的程序和服务总会移除。勾选的数据会一起删除，没勾选的保留。 |
| `ui.modules.uninstall_no_data`, a module with no data | This module has no data. | 这个模块没有数据。 |
| `ui.modules.uninstall_group_data`, `ui.modules.uninstall_group_account_data`, `ui.modules.uninstall_group_service_account`, the three groups | The module's data, Each account's folder, Accounts the module made | 模块的数据、各账户的文件夹、模块创建的账户 |
| `ui.modules.uninstall_delete`, `ui.modules.uninstall_delete_one`, `ui.modules.uninstall_keep`, the confirming button | Uninstall and delete {count} items, Uninstall and delete 1 item, Uninstall and keep data | 卸载并删除 {count} 项、卸载并删除 1 项、卸载并保留数据 |
| `ui.modules.uninstall_rest`, beside a directory listed with parts of its own | everything else | 其余数据 |

The **Cancel** dialog of a first install shows the module's own line, kept
in `uninstall_data` of its manifest and not in the catalog
([agent/module_install.md](../agent/module_install.md), "The manifest").
`{data_dir}` is the per-account data directory the hub writes in for the
machine's system.

| Module | Deleted | English | Chinese |
| --- | --- | --- | --- |
| `samba` | no | The shared folders and the files in them stay where they are. | 共享的文件夹和里面的文件都原样保留。 |
| `podman` | no | The declared containers' volumes stay, and on Windows and macOS so does the Podman machine. | 声明的容器的卷都保留，Windows 和 macOS 上的 Podman 虚拟机也保留。 |
| `gitea` | no | The repositories, Gitea's accounts and its database stay in its data directory. | 仓库、Gitea 的账户和数据库都留在它的数据目录里。 |
| `ollama` | no | The pulled models stay in its data directory. | 拉取的模型都留在它的数据目录里。 |
| `comfyui` | no | The models, inputs, outputs and custom nodes stay in its data directory. | 模型、输入、输出和自定义节点都留在它的数据目录里。 |
| `vscode` | no | Each account's settings and extensions stay in its home folder. | 每个账户的设置和扩展都留在它的主目录里。 |
| `vs_codium` | no | Each account's VSCodium settings and extensions stay in its home folder. | 每个账户的 VSCodium 设置和扩展都留在它的主目录里。 |
| `code_server` | no | Each account's code-server settings and extensions stay in its home folder. | 每个账户的 code-server 设置和扩展都留在它的主目录里。 |
| `cloudcli` | no | Each account's CloudCLI data stays in {data_dir}. | 每个账户的 CloudCLI 数据留在 {data_dir}。 |
| `codeg` | no | Each account's Codeg data stays in {data_dir}. | 每个账户的 Codeg 数据留在 {data_dir}。 |
| `dsh` | no | Each account's settings and sessions in ~/.dsh stay, and so do its DeepSeek Harness files in {data_dir}. | 每个账户在 ~/.dsh 里的设置和会话都保留，{data_dir} 里的 DeepSeek Harness 文件也保留。 |
| `codex` | no | Each account's settings in ~/.codex stay, and so does a copy of Codex installed outside this module. | 每个账户在 ~/.codex 里的设置都保留，在本模块之外安装的 Codex 也保留。 |
| `claude_code` | no | Each account's settings in ~/.claude stay, and so does a copy of Claude Code installed outside this module. | 每个账户在 ~/.claude 里的设置都保留，在本模块之外安装的 Claude Code 也保留。 |
| `opencode` | no | Each account's settings in ~/.config/opencode stay, and so does a copy of OpenCode installed outside this module. | 每个账户在 ~/.config/opencode 里的设置都保留，在本模块之外安装的 OpenCode 也保留。 |
| `grok_build` | no | Each account's settings and sessions in ~/.grok stay, and so does its copy of Grok Build in {data_dir}. | 每个账户在 ~/.grok 里的设置和会话都保留，{data_dir} 里它的 Grok Build 也保留。 |
| `minimax_code` | no | Each account's settings and sessions in ~/.minimax stay, and so does its copy of MiniMax Code in {data_dir}. | 每个账户在 ~/.minimax 里的设置和会话都保留，{data_dir} 里它的 MiniMax Code 也保留。 |
| `codebuddy_code` | no | Each account's settings and sessions in ~/.codebuddy stay, and so does its copy of CodeBuddy Code in {data_dir}. | 每个账户在 ~/.codebuddy 里的设置和会话都保留，{data_dir} 里它的 CodeBuddy Code 也保留。 |
| `qoder_cli` | no | Each account's settings and sessions in ~/.qoder stay, and so does its copy of Qoder CLI in {data_dir}. | 每个账户在 ~/.qoder 里的设置和会话都保留，{data_dir} 里它的 Qoder CLI 也保留。 |
| `copilot_cli` | no | Each account's settings in ~/.copilot stay, and so does a copy of Copilot CLI installed outside this module. | 每个账户在 ~/.copilot 里的设置都保留，在本模块之外安装的 Copilot CLI 也保留。 |
| `gemini_cli` | no | Each account's settings in ~/.gemini stay, and so does a copy of Gemini CLI installed outside this module. | 每个账户在 ~/.gemini 里的设置都保留，在本模块之外安装的 Gemini CLI 也保留。 |
| `pi` | no | Each account's settings in ~/.pi stay, and so does a copy of pi installed outside this module. | 每个账户在 ~/.pi 里的设置都保留，在本模块之外安装的 pi 也保留。 |
| `agy` | no | Each account's settings in ~/.gemini/antigravity-cli stay, and so does a copy of Antigravity CLI installed outside this module. | 每个账户在 ~/.gemini/antigravity-cli 里的设置都保留，在本模块之外安装的 Antigravity CLI 也保留。 |
| `kimi_code` | no | Each account's settings and sessions in ~/.kimi-code stay, and so does a copy of Kimi Code installed outside this module. | 每个账户在 ~/.kimi-code 里的设置和会话都保留，在本模块之外安装的 Kimi Code 也保留。 |
| `openidea` | no | Each account's settings and project data in ~/.openidea stay, and so do the projects themselves. | 每个账户在 ~/.openidea 里的设置和项目数据都保留，项目本身也保留。 |
| `siyuan` | no | Each account's notes stay in {data_dir}. | 每个账户的笔记留在 {data_dir}。 |
| `hermes_webui` | no | The conversations, settings and workspace files stay in its volumes. | 对话、设置和工作区里的文件保留在它的卷里。 |
| `ayakaleaf` | no | The papers and projects stay in its volumes. | 论文和项目保留在它的卷里。 |
| `astrbot` | no | The bots, conversations, plugins and settings stay in its volume. | 机器人、对话、插件和设置保留在它的卷里。 |

## A conflicting copy's words

A module row that reports a person's conflicting copy
([ui_behavior.md](ui_behavior.md), "The machine page"). The keys are in
`locales/<language>/modules.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.modules.conflict_found`, the line under the title | Found {name} {version} already installed on this machine ({source}) | 发现本机已安装的 {name} {version}（{source}） |
| `ui.modules.conflict_source_package`, `ui.modules.conflict_source_script`, `ui.modules.conflict_source_app`, the `{source}` of the line | system package, publisher's install script, publisher's app | 系统软件包、官方安装脚本、官方应用 |
| `ui.modules.conflict_remove`, the red button | Remove the conflicting install | 卸载已存在的冲突版本 |
| `ui.modules.conflict_remove_armed`, the button armed | Click again to remove | 再点一次以卸载 |
| `ui.modules.conflict_first`, the reason of the panel's apply bars and of **Reset seat password** | Remove the conflicting install first. | 先卸载已存在的冲突版本。 |
| `ui.modules.conflict_mark`, the label of the mark in the module list | Conflicting install | 存在冲突版本 |

## The Cancel of a first install's words

While a module's first install runs, **Install** reads **Cancel**
([ui_behavior.md](ui_behavior.md), "The machine page"). The keys are in
`locales/<language>/modules.json`. The line under the dialog's body is the
module's own `uninstall_data` line above.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.modules.cancel`, on the tab | Cancel | 取消 |
| `ui.modules.cancelling`, on the tab, disabled | Cancelling | 正在取消 |
| `ui.modules.cancel_title` | Cancel the install of {module} on {device} | 取消在 {device} 上安装 {module} |
| `ui.modules.cancel_body` | The running step ends first, no further step runs, and what the install left is removed. | 正在运行的这一步先完成，之后的步骤不再运行，安装留下的内容都会移除。 |
| `ui.modules.cancel_confirm`, the button that cancels | Cancel install | 取消安装 |
| `ui.modules.cancel_keep`, the button that closes the dialog | Keep installing | 继续安装 |

## The Terminal and Remote desktop tabs' words

The tabs' names are the module titles of "Names that are fixed":
**Terminal** and **Remote desktop** in English, **终端** and **远程桌面** in
Chinese. The Terminal tab's panel is its enabled accounts, each row with the
account's shell.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.terminal_module.apply` | Apply terminal | 应用终端设置 |
| `ui.terminal_module.apply_hint` | Terminals opened from now on use these; open ones keep what they run. | 之后打开的终端用这些设置，已打开的不变。 |
| `state.ready`, an enabled account's row on the Terminal tab while the module reads `running` | ready | 可用 |
| `ui.remote_desktop_module.switch` | Share this machine's desktop | 共享这个系统的桌面 |
| `ui.remote_desktop_module.switch_hint` | Whether this machine runs the agent's RustDesk for this hub's clients. | 是否让这个系统运行被控端自带的 RustDesk，供这台中枢的客户端连接。 |
| `ui.remote_desktop_module.apply` | Apply remote desktop | 应用远程桌面 |
| `ui.remote_desktop_module.apply_hint` | Starts or stops sharing this desktop now. | 立即开始或停止共享这个桌面。 |
| `ui.remote_desktop.shared_by`, the RustDesk card's line before the viewer count, shown only while the report names an account; with nobody at the screen the line is the count alone | Shared by {account}. | 由 {account} 共享。 |
| `code.shell_program_unusable` | {path} is not a program this machine can run. | {path} 不是这个系统能运行的程序。 |
| `code.rdp_takeover_failed` | Remote desktop could not start at {step}: {detail} | 远程桌面在 {step} 这一步没能启动：{detail} |
| `code.rdp_restore_failed` | Remote desktop could not put back the machine's RustDesk at {step}: {detail} | 远程桌面在 {step} 这一步没能还原系统原来的 RustDesk：{detail} |

## The command line programs' words

The tabs of Codex, Claude Code, OpenCode, Grok Build, MiniMax Code, Qoder
CLI, Copilot CLI, Gemini CLI, pi and Antigravity CLI ([ui_behavior.md](ui_behavior.md), "The machine page"). The `ui.*` keys are in `locales/<language>/modules.json`
and the `code.*` keys in `codes.json`. Each tool is one entry of the
`ai_agent` category.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.module_catalog.codex` | Codex on the command line, for each account. | 命令行里的 Codex，每个账户都能用。 |
| `ui.module_catalog.claude_code` | Claude Code on the command line, for each account. | 命令行里的 Claude Code，每个账户都能用。 |
| `ui.module_catalog.opencode` | OpenCode on the command line, for each account. | 命令行里的 OpenCode，每个账户都能用。 |
| `ui.module_catalog.grok_build` | xAI's Grok Build on the command line, for each account. | 命令行里 xAI 的 Grok Build，每个账户都能用。 |
| `ui.module_catalog.minimax_code` | MiniMax Code on the command line, for each account. | 命令行里的 MiniMax Code，每个账户都能用。 |
| `ui.module_catalog.qoder_cli` | Qoder CLI, its international edition, on the command line, for each account. | 命令行里的 Qoder CLI 国际版，每个账户都能用。 |
| `ui.module_catalog.copilot_cli` | Copilot CLI on the command line, for each account. | 命令行里的 Copilot CLI，每个账户都能用。 |
| `ui.module_catalog.gemini_cli` | Gemini CLI on the command line, for each account. | 命令行里的 Gemini CLI，每个账户都能用。 |
| `ui.module_catalog.pi` | pi on the command line, for each account. | 命令行里的 pi，每个账户都能用。 |
| `ui.module_catalog.agy` | Antigravity CLI on the command line as agy, for each account. | 命令行里的 Antigravity CLI，命令是 agy，每个账户都能用。 |
| `ui.codex.apply` | Apply Codex | 应用 Codex |
| `ui.claude_code.apply` | Apply Claude Code | 应用 Claude Code |
| `ui.opencode.apply` | Apply OpenCode | 应用 OpenCode |
| `ui.grok_build.apply` | Apply Grok Build | 应用 Grok Build |
| `ui.minimax_code.apply` | Apply MiniMax Code | 应用 MiniMax Code |
| `ui.qoder_cli.apply` | Apply Qoder CLI | 应用 Qoder CLI |
| `ui.copilot_cli.apply` | Apply Copilot CLI | 应用 Copilot CLI |
| `ui.gemini_cli.apply` | Apply Gemini CLI | 应用 Gemini CLI |
| `ui.pi.apply` | Apply pi | 应用 pi |
| `ui.agy.apply` | Apply Antigravity CLI | 应用 Antigravity CLI |
| `code.grok_build_npm_install_failed` | Installing Grok Build for {account} with npm failed: {detail} | 用 npm 为 {account} 安装 Grok Build 失败了：{detail} |
| `code.grok_build_install_out_of_memory` | The machine ran out of memory while npm installed Grok Build for {account}. It needs more free memory before Grok Build can install. | npm 为 {account} 安装 Grok Build 时，这个系统的内存用完了。要先腾出更多内存，Grok Build 才能装上。 |
| `code.minimax_code_npm_install_failed` | Installing MiniMax Code for {account} with npm failed: {detail} | 用 npm 为 {account} 安装 MiniMax Code 失败了：{detail} |
| `code.minimax_code_install_out_of_memory` | The machine ran out of memory while npm installed MiniMax Code for {account}. It needs more free memory before MiniMax Code can install. | npm 为 {account} 安装 MiniMax Code 时，这个系统的内存用完了。要先腾出更多内存，MiniMax Code 才能装上。 |
| `code.qoder_cli_npm_install_failed` | Installing Qoder CLI for {account} with npm failed: {detail} | 用 npm 为 {account} 安装 Qoder CLI 失败了：{detail} |
| `code.qoder_cli_install_out_of_memory` | The machine ran out of memory while npm installed Qoder CLI for {account}. It needs more free memory before Qoder CLI can install. | npm 为 {account} 安装 Qoder CLI 时，这个系统的内存用完了。要先腾出更多内存，Qoder CLI 才能装上。 |
| `ui.program.apply_hint` | Puts this module's copy first on each checked account's PATH. | 让每个勾选账户的 PATH 先找到本模块安装的副本。 |
| `code.module_not_service` | {module} is a program and has no Start or Stop. | “{module}”是普通程序，没有启动和停止。 |

## The DeepSeek Harness tab's words

[ui_behavior.md](ui_behavior.md), "The machine page", places them. The keys
are in `locales/<language>/modules.json`, and the Services page's line in
`devices.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.module_catalog.dsh`, DeepSeek Harness's line in the **Add module** dialog | DeepSeek's coding agent in the browser, one per account. | 浏览器里的 DeepSeek 编程智能体，每个账户一个。 |
| `ui.dsh.apply` | Apply DeepSeek Harness | 应用 DeepSeek Harness |
| `ui.dsh.apply_hint` | Starts DeepSeek Harness for each checked account on this machine. | 在这个系统上为每个勾选的账户启动 DeepSeek Harness。 |
| `ui.services.description_dsh_module`, the Services page's provenance line of the `web` entry | published by the DeepSeek Harness module on {host} for {account} | 由 {host} 上的 DeepSeek Harness 模块为 {account} 发布 |
| `code.dsh_gateway_failed`, in `codes.json` | The gateway settings in ~/.dsh of {account} could not be changed: {detail} | 没能改动 {account} 的 ~/.dsh 里的网关设置：{detail} |

## The CodeBuddy Code tab's words

[ui_behavior.md](ui_behavior.md), "The machine page", places them. The keys
are in `locales/<language>/modules.json`, the codes in `codes.json`, and the
Services page's line in `devices.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.module_catalog.codebuddy_code`, in the `ai_agent` category | Tencent's CodeBuddy Code on the command line and in the browser, one per account. | 命令行和浏览器里腾讯的 CodeBuddy Code，每个账户一个。 |
| `ui.codebuddy_code.apply` | Apply CodeBuddy Code | 应用 CodeBuddy Code |
| `ui.codebuddy_code.apply_hint` | Starts CodeBuddy Code for each checked account on this machine. | 在这个系统上为每个勾选的账户启动 CodeBuddy Code。 |
| `ui.services.description_codebuddy_code_module`, the Services page's provenance line of the `web` entry | published by the CodeBuddy Code module on {host} for {account} | 由 {host} 上的 CodeBuddy Code 模块为 {account} 发布 |
| `code.codebuddy_code_npm_install_failed` | Installing CodeBuddy Code for {account} with npm failed: {detail} | 用 npm 为 {account} 安装 CodeBuddy Code 失败了：{detail} |
| `code.codebuddy_code_install_out_of_memory` | The machine ran out of memory while npm installed CodeBuddy Code for {account}. It needs more free memory before CodeBuddy Code can install. | npm 为 {account} 安装 CodeBuddy Code 时，这个系统的内存用完了。要先腾出更多内存，CodeBuddy Code 才能装上。 |
| `code.codebuddy_code_port_taken` | Port {port} on the machine is taken, so CodeBuddy Code of {account} has nowhere to listen. | 这个系统的端口 {port} 已被占用，{account} 的 CodeBuddy Code 无法在上面监听。 |

## The Kimi Code tab's words

[ui_behavior.md](ui_behavior.md), "The machine page", places them. The keys
are in `locales/<language>/modules.json`, and the Services page's line in
`devices.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.module_catalog.kimi_code`, in the `ai_agent` category | Kimi Code on the command line and in the browser, one page per account. | 命令行和浏览器里的 Kimi Code，每个账户一个页面。 |
| `ui.kimi_code.apply` | Apply Kimi Code | 应用 Kimi Code |
| `ui.kimi_code.apply_hint` | Starts Kimi Code for each checked account on this machine. | 在这个系统上为每个勾选的账户启动 Kimi Code。 |
| `ui.services.description_kimi_code_module`, the Services page's provenance line of the `web` entry | published by the Kimi Code module on {host} for {account} | 由 {host} 上的 Kimi Code 模块为 {account} 发布 |

## The OpenIDEA tab's words

[ui_behavior.md](ui_behavior.md), "The machine page", places them. The keys
are in `locales/<language>/modules.json`, the code in `codes.json`, and the
Services page's line in `devices.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.module_catalog.openidea`, in the `ai_editor` category | OpenIDEA in the browser, one per account, and its desktop app. | 浏览器里的 OpenIDEA，每个账户一个，还有它的桌面版。 |
| `ui.openidea.apply` | Apply OpenIDEA | 应用 OpenIDEA |
| `ui.openidea.apply_hint` | Starts OpenIDEA for each checked account on this machine. | 在这个系统上为每个勾选的账户启动 OpenIDEA。 |
| `ui.services.description_openidea_module`, the Services page's provenance line of the `web` entry | published by the OpenIDEA module on {host} for {account} | 由 {host} 上的 OpenIDEA 模块为 {account} 发布 |
| `code.openidea_port_taken` | Port {port} on the machine is taken, so OpenIDEA of {account} has nowhere to listen. | 这个系统的端口 {port} 已被占用，{account} 的 OpenIDEA 无法在上面监听。 |

## The Ollama tab's words

[ui_behavior.md](ui_behavior.md), "The machine page", places them. The keys
are in `locales/<language>/modules.json`, and the codes' in `codes.json`.
A size reads as `format_bytes.ts` writes it, and a time as the panel's
other times.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.module_catalog.ollama` | Language models on this machine, through Ollama's API. | 在这个系统上运行大语言模型，通过 Ollama 的 API 使用。 |
| `ui.ollama.models_title` | Models | 模型 |
| `ui.ollama.models_summary`, and `ui.ollama.models_summary_one` for one model | {count} models, {size}; 1 model, {size} | {count} 个模型，共 {size}；1 个模型，共 {size} |
| `ui.ollama.pull` | Pull | 拉取 |
| `ui.ollama.models_empty` | No models yet. | 还没有模型。 |
| `ui.ollama.col_name`, `col_parameters`, `col_quantization`, `col_size`, `col_modified`, `col_memory` | Name, Parameters, Quantization, Size, Modified, Memory | 名称、参数量、量化、大小、修改时间、内存 |
| `ui.ollama.memory_gpu`, a model all on a GPU | {percent}% GPU | {percent}% GPU |
| `ui.ollama.memory_cpu`, a model all in system memory | {percent}% CPU | {percent}% CPU |
| `ui.ollama.memory_split`, a model split between the two, as `ollama ps` words it | {cpu}%/{gpu}% CPU/GPU | {cpu}%/{gpu}% CPU/GPU |
| `ui.ollama.memory_context`, the tokens a model in memory holds, under its memory | Context {tokens} | 上下文 {tokens} |
| `ui.ollama.loading` | loading | 载入中 |
| `ui.ollama.load` | Load | 载入内存 |
| `ui.ollama.unload` | Unload | 移出内存 |
| `ui.ollama.system_memory` | System memory | 系统内存 |
| `ui.ollama.memory_used`, a GPU's memory or the system's | {used} / {total} | {used} / {total} |
| `ui.ollama.gpu_number`, a GPU the report names no name for | GPU {number} | GPU {number} |
| `ui.ollama.settings_title` | Settings | 设置 |
| `ui.ollama.keep_alive` | Idle unload time | 空闲多久后移出内存 |
| `ui.ollama.keep_alive_5m`, `_30m`, `_1h`, `_4h`, `_never` | 5 minutes, 30 minutes, 1 hour, 4 hours, Never | 5 分钟、30 分钟、1 小时、4 小时、从不 |
| `ui.ollama.context_length`, a number field, its unit in the label as **Memory (GiB)** has it | Context length (tokens) | 上下文长度（token） |
| `ui.ollama.answers`, how many requests a model answers at once | Answers at once | 同时答几个 |
| `ui.ollama.gpus` | GPUs | GPU |
| `ui.ollama.settings_apply` | Apply settings | 应用设置 |
| `ui.ollama.settings_apply_hint` | Restarts Ollama with these settings. | 用这些设置重启 Ollama。 |
| `ui.ollama.settings_restart_warning` | Ollama restarts, and only the models loaded with Load come back into memory. | Ollama 会重启，只有用“载入内存”载入的模型会回到内存。 |
| `ui.ollama.remove` | Remove | 删除 |
| `ui.ollama.remove_title` | Remove {name} | 删除 {name} |
| `ui.ollama.remove_body` | The model is deleted from this machine, which frees {size}. | 这个模型会从这个系统上删除，腾出 {size}。 |
| `ui.ollama.pull_progress` | {done} of {total}, {speed}/s | {done} / {total}，{speed}/s |
| `ui.ollama.pull_preparing` | preparing | 准备中 |
| `ui.ollama.cancel` | Cancel | 取消 |
| `code.ollama_unreachable` | Ollama on this machine did not answer: {detail} | 这个系统上的 Ollama 没有响应：{detail} |
| `code.ollama_not_running` | Ollama is not running on this machine. | 这个系统上的 Ollama 没有运行。 |
| `code.ollama_model_name_invalid` | {name} is not a model name. | {name} 不是模型名称。 |
| `code.ollama_context_length_invalid` | The context length must be between {min} and {max} tokens. | 非法上下文长度：要在 {min} 到 {max} 个 token 之间。 |
| `code.ollama_model_unknown` | This machine has no model named {name}. | 这个系统上没有叫 {name} 的模型。 |
| `code.ollama_pull_unknown` | No pull of {name} is waiting or running. | 没有在等待或进行中的 {name} 拉取。 |
| `code.ollama_pull_failed` | Ollama could not pull {name}: {detail} | Ollama 没能拉取 {name}：{detail} |

## The ComfyUI tab's words

[ui_behavior.md](ui_behavior.md), "The machine page", places them. The keys
are in `locales/<language>/modules.json`, and the Services page's line in
`devices.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.module_catalog.comfyui`, ComfyUI's line in the **Add module** dialog | Images and video from node workflows, on this machine. | 在这个系统上用节点工作流生成图片和视频。 |
| `ui.comfyui.settings_title` | Settings | 设置 |
| `ui.comfyui.torch_build` | Runs on | 运行在 |
| `ui.comfyui.torch_build_nvidia`, `_amd`, `_intel`, `_cpu` | NVIDIA GPU (CUDA), AMD GPU (ROCm), Intel Arc GPU (XPU), CPU | NVIDIA 显卡（CUDA）、AMD 显卡（ROCm）、Intel Arc 显卡（XPU）、CPU |
| `ui.comfyui.idle_unload` | Idle unload time | 空闲多久后移出内存 |
| `ui.comfyui.idle_unload_5m`, `_30m`, `_1h`, `_4h`, `_never` | 5 minutes, 30 minutes, 1 hour, 4 hours, Never | 5 分钟、30 分钟、1 小时、4 小时、从不 |
| `ui.comfyui.models_dir` | Models folder | 模型文件夹 |
| `ui.comfyui.settings_apply` | Apply settings | 应用设置 |
| `ui.comfyui.settings_apply_hint` | A new Runs on installs its PyTorch and restarts ComfyUI. The idle unload time takes effect at once. | 换了“运行在”会安装对应的 PyTorch 并重启 ComfyUI。空闲时间立即生效。 |
| `ui.comfyui.torch_build_warning` | ComfyUI stops while the new PyTorch downloads, several GB of it. | 下载新的 PyTorch 期间 ComfyUI 会停止，要下载几 GB。 |
| `ui.services.description_comfyui_module`, the Services page's provenance line of the `web` entry | published by the ComfyUI module on {host} | 由 {host} 上的 ComfyUI 模块发布 |

## The Ayakaleaf tab's words

[ui_behavior.md](ui_behavior.md), "The machine page", places them. The keys
are in `locales/<language>/modules.json`, and the code's in `codes.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `code.ayakaleaf_setup_failed` | Ayakaleaf's first start stopped at {step}: {detail} | Ayakaleaf 首次启动停在 {step} 这一步：{detail} |
| `code.ayakaleaf_guest_failed`, under an App share's row | Ayakaleaf could not make the guest account at {step}: {detail} | Ayakaleaf 在 {step} 这一步没能建好访客账户：{detail} |

## The AstrBot tab's words

[ui_behavior.md](ui_behavior.md), "The machine page", places them. The keys
are in `locales/<language>/modules.json`, and the Services page's line in
`devices.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.module_catalog.astrbot`, AstrBot's line in the **Add module** dialog | Chat bots that answer with the hub's AI models. | 用中枢的 AI 模型回复消息的聊天机器人。 |
| `ui.services.description_astrbot_module`, the Services page's provenance line of the `web` entry | published by the AstrBot module on {host} | 由 {host} 上的 AstrBot 模块发布 |

## The Containers tab's words

The Run settings, the memory advice on a container module's tab, the
container editor's **Services** row, the restart notice and the codes
Containers adds. [ui_behavior.md](ui_behavior.md),
"The machine page", places them. The `ui.*` keys are in
`locales/<language>/modules.json` and the `code.*` keys in `codes.json`;
the agent's `cli/wording.py` words the same codes in English.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.containers.run_title` | Run settings | 运行设置 |
| `ui.containers.run_cpus` | CPUs | CPU 数 |
| `ui.containers.run_memory` | Memory (GiB) | 内存（GiB） |
| `ui.containers.run_disk` | Disk limit (GiB) | 磁盘上限（GiB） |
| `ui.containers.run_default_hint` | 0 uses the default: half the CPUs, half the memory up to 4 GiB, a 100 GiB disk. | 填 0 用默认值：一半的 CPU、一半的内存（最多 4 GiB）、100 GiB 磁盘。 |
| `ui.containers.run_default_hint_windows` | A 0 for CPUs or memory uses the default: half the CPUs, half the memory up to 4 GiB. | CPU 数或内存填 0 用默认值：一半的 CPU、一半的内存（最多 4 GiB）。 |
| `ui.containers.run_memory_need`, under **Memory (GiB)** | Set {need} GiB or more for the container modules installed here. | 为这里安装的容器模块，设为 {need} GiB 或更多。 |
| `ui.modules.memory_need`, on a container module's tab | The Podman machine has {memory} GiB of memory; set {need} GiB under Containers, Run settings. | Podman 虚拟机现有 {memory} GiB 内存；请在“容器”的“运行设置”里设为 {need} GiB。 |
| `ui.containers.run_disk_hint` | The disk only grows. It is {current} GiB now. | 磁盘只能改大，现在是 {current} GiB。 |
| `ui.containers.run_apply` | Apply run settings | 应用运行设置 |
| `ui.containers.run_apply_hint` | Starts the default account's Podman machine, and creates it the first time. | 启动默认账户的 Podman 虚拟机，第一次会先新建。 |
| `ui.containers.run_restart_warning` | The machine restarts, and its containers stop for a moment. | 虚拟机会重启，容器会停一会儿。 |
| `ui.containers.run_wsl_warning` | Every WSL system of this account restarts with the new settings. | 这个账户下的所有 WSL 系统都会重启并使用新设置。 |
| `ui.containers.browse` | Browse… | 浏览… |
| `ui.containers.volume_placeholder_linux`, `ui.containers.volume_placeholder_windows`, `ui.containers.volume_placeholder_darwin` | `/srv/share:/data`, `C:\data:/data`, `/Users/me/data:/data` | `/srv/share:/data`、`C:\data:/data`、`/Users/me/data:/data` |
| `ui.containers.services` | Services | 服务 |
| `ui.containers.service_auto`, `ui.containers.service_web`, `ui.containers.service_port` | Auto, Web, Port | 自动、网页、端口 |
| `ui.containers.service_http`, `ui.containers.service_https`, `ui.containers.service_tcp`, `ui.containers.service_udp` | http, https, TCP, UDP | http、https、TCP、UDP |
| `ui.containers.service_detected` | Auto: {kind} detected | 自动：检测到 {kind} |
| `ui.containers.service_pending` | Auto: detected after the container starts | 自动：容器运行后检测 |
| `ui.containers.services_hint` | Each port is an entry of the container's app on the clients' Apps page, Web opening in the browser. | 每个端口都是这个容器在客户端“应用”页上的一个入口，网页入口会在浏览器里打开。 |
| `ui.containers.hub_title` | Hub containers | 中枢的容器 |
| `ui.containers.hub_hint` | The hub's modules run these. Change them in their module's tab. | 这些由中枢的模块运行，要改就到对应模块的标签页里改。 |
| `ui.containers.hub_empty` | No module runs a container on this machine. | 这个系统上还没有模块运行容器。 |
| `ui.containers.source_hub`, `ui.containers.source_declared`, `ui.containers.source_manual` | hub, declared, manual | 中枢、声明、手动 |
| `ui.modules.restart_now` | Restart now | 立即重启 |
| `ui.modules.restart_title` | Restart {device} | 重启 {device} |
| `ui.modules.restart_body` | The machine restarts now, and every program open on it closes. | 这个系统会立即重启，上面打开的程序都会关闭。 |
| `ui.modules.restart_confirm` | Restart | 重启 |
| `code.reboot_required` | Windows needs a restart to finish turning on WSL; the install goes on after it. | Windows 需要重启才能装好 WSL，重启后会接着安装。 |
| `code.service_protocol_none` | Port {port} needs TCP, UDP or both. | 端口 {port} 至少要勾选 TCP 或 UDP。 |
| `code.service_invalid` | The service on port {port} of {name} cannot be used: the port is not published, is listed twice, or has an unknown type or protocol. | 非法服务设置：容器 {name} 的端口 {port} 没有发布、重复列出，或类型、协议不在可选范围内。 |
| `code.volume_invalid` | The volume {volume} of {name} needs a folder or a volume name, a colon, and a path in the container. | 非法卷：容器 {name} 的卷 {volume} 要写成文件夹或卷名、冒号、容器里的路径。 |
| `code.container_unknown` | Podman has no container called {name}. | Podman 里没有叫 {name} 的容器。 |
| `code.container_name_invalid` | The container name {name} cannot be used; use up to 64 lowercase letters, digits, dashes and underscores, starting with a letter or a digit. | 非法容器名：{name}，只能用小写字母、数字、连字符和下划线，以字母或数字开头，最多 64 个字符。 |
| `code.container_name_duplicate` | Two containers are both named {name}. | 有两个容器都叫 {name}。 |
| `code.image_invalid` | The image tag of {name} is empty or holds a space. | 非法镜像：容器 {name} 的镜像标签为空或含空格。 |
| `code.port_mapping_invalid` | The port {port} of {name} needs a host port, a colon and a container port, such as 8080:80, with /udp after it for UDP. | 非法端口映射：容器 {name} 的端口 {port} 要写成主机端口、冒号、容器端口，例如 8080:80，UDP 在后面加 /udp。 |
| `code.environment_invalid` | The environment entry {entry} of {name} needs a name, an equals sign and a value, such as KEY=value. | 非法环境变量：容器 {name} 的 {entry} 要写成变量名、等号、值，例如 KEY=value。 |
| `code.command_invalid` | The command of {name} needs to fit on one line. | 非法命令：容器 {name} 的命令只能写在一行里。 |
| `code.mirror_invalid` | The mirror {mirror} needs a registry host, with an optional port and path and no http://, such as mirror.ccs.tencentyun.com. | 非法镜像源：{mirror} 要写成镜像仓库的主机名，可带端口和路径，不带 http://，例如 mirror.ccs.tencentyun.com。 |
| `code.windows_feature_failed` | Windows could not turn on {feature} (exit code {exit_code}). | Windows 没能打开 {feature}（退出码 {exit_code}）。 |
| `code.podman_install_failed` | The {artifact} installer failed (exit code {exit_code}). | {artifact} 安装包没能装上（退出码 {exit_code}）。 |
| `code.machine_account_missing` | Set this machine's default account first. | 先设置这个系统的默认账户。 |
| `code.machine_cpus_invalid` | CPUs must be between 0 and {max}. | 非法 CPU 数：要在 0 到 {max} 之间。 |
| `code.machine_memory_invalid` | Memory must be between 0 and {max} GiB. | 非法内存大小：要在 0 到 {max} GiB 之间。 |
| `code.machine_disk_shrink` | The disk is {current_gib} GiB and only grows; {disk_gib} GiB is smaller. | 磁盘现在是 {current_gib} GiB，只能改大，{disk_gib} GiB 比它小。 |
| `code.credential_invalid` | Windows does not accept this password for {account}. Type the right one and try again. | 非法凭据：Windows 不接受 {account} 的这个密码，请填对后再试。 |
| `code.account_logon_refused` | Windows refused the logon of {account}: {detail} | Windows 拒绝了 {account} 的登录：{detail} |
| `code.machine_disk_invalid` | The disk limit {disk_gib} GiB is not valid: on Windows it is 1 GiB or more. | 非法磁盘上限：Windows 上至少要 1 GiB，{disk_gib} GiB 不行。 |
| `code.volume_not_shared` | The volume {volume} of {name} is outside what the Podman machine shares: a fixed drive on Windows; /Users, /private or /var/folders on macOS. | 容器 {name} 的卷 {volume} 不在 Podman 虚拟机共享的范围内：Windows 上是本机的固定磁盘，macOS 上是 /Users、/private 或 /var/folders。 |
| `code.udp_not_forwarded` | Port {port} of {name} is UDP, and WSL forwards TCP alone; on Windows publish it on TCP. | 容器 {name} 的端口 {port} 是 UDP，而 WSL 只转发 TCP；在 Windows 上请用 TCP 发布。 |
| `code.machine_image_missing` | The Podman machine image is not on this machine; install the module again. | 这个系统上没有 Podman 虚拟机映像，重新安装这个模块。 |
| `code.machine_init_failed` | Podman could not create the machine: {detail} | Podman 没能新建虚拟机：{detail} |
| `code.machine_set_failed` | Podman could not change the machine: {detail} | Podman 没能修改虚拟机：{detail} |
| `code.machine_unreachable` | The Podman machine does not answer: {detail} | Podman 虚拟机没有响应：{detail} |
| `code.container_name_reserved` | The name {name} starts with neutrino_, which the hub keeps for the containers of its modules. | 容器名 {name} 以 neutrino_ 开头，这个前缀留给中枢模块的容器。 |
| `code.module_in_use` | First uninstall what requires this module: {modules}. | 先卸载依赖这个模块的“{modules}”。 |
| `code.container_hub_owned` | {name} is run by a module of the hub; change it in that module's tab. | {name} 由中枢的模块运行，要改就到那个模块的标签页里改。 |
| `code.containers_not_applied` | Containers did not apply the containers of this module; fix the error on the Containers tab, then press Start here. | 容器模块没能应用这个模块的容器；请先处理“容器”标签页上的错误，再在这里按“启动”。 |
| `code.page_silent` | The page at port {port} does not respond. Check what else listens on that port. | 端口 {port} 上的页面没有响应。请检查这个端口上还有什么程序在监听。 |
| `code.image_pull_failed` | The image {image} of {name} could not be pulled. Check its tag and the registry mirrors. | 容器 {name} 的镜像 {image} 拉取失败。请检查镜像标签和镜像源。 |
| `code.container_start_failed` | The container {name} did not start from {image}. Its journal names the reason. | 容器 {name} 没能用镜像 {image} 启动，原因见它的日志。 |

The Podman machine is the default account's.

## The Services page's health words

A declared row's state word, beside the still dot the page uses for no
opinion when the row holds no health:

| Key | English | Chinese | The row |
| --- | --- | --- | --- |
| `state.checking` | checking… | 检查中… | a TCP, web or file record the hub has not probed yet |
| `state.not_checked` | not checked | 未检查 | a record the hub never probes, a UDP port; and a record whose last probe could not judge it |

A UDP port record is in neither number of the page's badge, `{healthy} of
{total} healthy`, since the hub holds no health for it.

## The Services page's Open words

[ui_behavior.md](ui_behavior.md), "The Services page", places them. The
keys are in `locales/<language>/devices.json` beside the page's other
`ui.services.*` keys, and the codes in `codes.json`.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.services.open`, on an app's row with a `web` entry | Open | 打开 |
| `code.entry_unknown` | This app's page is no longer published. | 这个应用的网页已经不再发布。 |
| `code.forward_port_unavailable` | Every port from {minimum} to {maximum} is in use; try again later. | {minimum} 到 {maximum} 的端口都在用，稍后再试。 |

## The Services page's Terminals words

The **Terminals** panel's words ([ui_behavior.md](ui_behavior.md), "The
Services page"), in `locales/<language>/devices.json`. The two badges are
the words a client's terminal tab wears ([client.md](../client.md), "The
Terminals page").

| Key | English | Chinese |
| --- | --- | --- |
| `ui.services.group_terminal`, the panel's title | Terminals | 终端 |
| `ui.services.terminals_empty` | No terminal sessions yet | 还没有终端会话 |
| `ui.services.terminal_where` | {account} on {machine} | {machine} 上的 {account} |
| `ui.services.terminal_opened` | Opened by {owner} at {time} | 由 {owner} 在 {time} 打开 |
| `ui.services.terminal_attached` | {count} attached | 连接 {count} |
| `ui.services.terminal_kept`, `ui.services.terminal_shared` | kept, shared | 持久、共享 |

## The Network page's words

| Key | English | Chinese |
| --- | --- | --- |
| `ui.network.exposure_title` | Exposure | 开放范围 |
| `ui.network.exposure_hint` | The networks whose hosts reach the hub's own ports: the panel over HTTP and HTTPS and the apps it opens, the connection port and DNS. SSH and the other services the hub does not run are the system firewall's. | 哪些网段的主机能连到中枢自己的端口：面板的 HTTP 和 HTTPS 及它打开的应用、连接端口、DNS。SSH 等不归中枢的服务由系统防火墙管。 |
| `ui.network.unsaved_interface` | New, not in use until turned on and applied | 新网口，打开并应用后才使用 |
| `ui.network.field_country_code` | Country code | 国家代码 |
| `ui.network.error_country_code` | Two letters, such as DE. 5 GHz needs one. | 两个字母，例如 CN。5 GHz 需要国家代码。 |

## The update dialog's words

| Key | English | Chinese |
| --- | --- | --- |
| `ui.settings.update_preparing` | Downloading | 正在下载 |
| `ui.settings.update_download_progress` | {percent}%, {done} of {total} | {percent}%，{done} / {total} |
| `ui.settings.update_download_speed` | {speed}/s, {left} left | {speed}/s，剩余 {left} |
| `ui.settings.update_download_site` | from {site} | 来自 {site} |
| `ui.settings.update_download_site_connections` | from {site}, {count} connections | 来自 {site}，{count} 个连接 |

## The dead exits notice's words

| Key | English | Chinese |
| --- | --- | --- |
| `ui.proxy.dead_exits` | Every enabled exit node is unreachable. Traffic sent to the proxy (the LAN's names included) fails until one answers. | 所有启用的出口节点都不可达。在有节点应答之前，送往代理的流量都会失败，局域网的域名解析也一样。 |
| `ui.proxy.dead_exits_fallback` | Every enabled exit node is unreachable, so traffic sent to the proxy is leaving through the WAN instead, under this machine's own address. | 所有启用的出口节点都不可达，送往代理的流量正改从 WAN 出去，用的是这个系统自己的地址。 |
| `state.exit_down_cut`, the strip's exit half while the fallback is off | exit down, cut off | 出口不通，已断开 |
| `state.exit_down_direct`, the strip's exit half while traffic falls back | exit down, going direct | 出口不通，走直连 |

## Direct's words

| Key | English | Chinese |
| --- | --- | --- |
| `ui.overlay.direct_title` | Direct | 直连 |
| `ui.overlay.summary_direct` | Clients reach the hub's connection port at its own addresses | 客户端直接连中枢自己地址上的连接端口 |
| `ui.overlay.direct_switch_hint` | Whether the hub's connection port answers on every enabled interface. It opens that port, and no other, to every host that can reach those interfaces. | 是否在每个启用的网口上开放中枢的连接端口。只开放这一个端口，所有能连到这些网口的主机都能连上它。 |
| `ui.overlay.direct_public_host` | External address | 对外地址 |
| `ui.overlay.direct_public_port` | External port | 对外端口 |
| `ui.overlay.direct_public_host_hint` | The address clients use to reach this hub from outside, such as the router's public IP or a DDNS name. Left empty, only the hub's own interface addresses are used. | 客户端从外面连这台中枢用的地址，比如路由器的公网 IP 或 DDNS 域名。留空时只用中枢网口上自己的地址。 |
| `ui.overlay.direct_public_port_hint` | The port the router forwards to this hub. | 路由器转发到这台中枢的端口。 |
| `ui.overlay.direct_addresses` | Addresses for clients | 客户端连接地址 |
| `ui.overlay.direct_addresses_empty` | No enabled interface has an address. | 没有哪个启用的网口有地址。 |
| `ui.overlay.direct_addresses_exposed` | Every enabled interface with an address is already exposed and answers on the connection port, so Direct adds none of them. An external address can still be set. | 每个有地址的启用网口都已开放，已经能连上连接端口，所以直连不再添加它们的地址。对外地址仍然可以设置。 |
| `ui.overlay.direct_apply` | Apply Direct | 应用直连 |
| `ui.overlay.direct_apply_hint` | Saves the external address and gives it to clients and agents. | 保存对外地址，并发给客户端和被控端。 |

A client's Hubs row names the way it reached the hub; `reached_through`
`direct` is `ui.through.direct`, **Direct** / **直连**.

| Rule | Reason |
| --- | --- |
| Direct takes no listen address. | A connection names no host, so the hub cannot turn one away by the name it dialled. |

## DDNS's words

| Key | English | Chinese |
| --- | --- | --- |
| `state.ddns_disabled` | Off | 已关闭 |
| `state.ddns_not_configured` | Not configured | 未配置 |
| `state.ddns_vault_locked` | Vault locked | 保险库已锁定 |
| `state.ddns_updating` | Updating | 更新中 |
| `state.ddns_updated` | Updated | 已更新 |
| `state.ddns_update_failed` | Update failed | 更新失败 |
| `ui.overlay.ddns_title` | DDNS | DDNS |
| `ui.overlay.summary_ddns` | Clients reach the hub's connection port at a domain that follows its address | 客户端经跟着中枢地址更新的域名，连到中枢的连接端口 |
| `ui.overlay.ddns_status_title` | Status | 状态 |
| `ui.overlay.ddns_provider` | Provider | 服务商 |
| `ui.overlay.ddns_provider_cloudflare` | Cloudflare | Cloudflare |
| `ui.overlay.ddns_provider_aliyun` | Alibaba Cloud DNS | 阿里云 DNS |
| `ui.overlay.ddns_provider_dnspod` | Tencent Cloud DNSPod | 腾讯云 DNSPod |
| `ui.overlay.ddns_provider_he` | Hurricane Electric | Hurricane Electric |
| `ui.overlay.ddns_api_token` | API token | API 令牌 |
| `ui.overlay.ddns_access_key_id` | AccessKey ID | AccessKey ID |
| `ui.overlay.ddns_access_key_secret` | AccessKey Secret | AccessKey Secret |
| `ui.overlay.ddns_secret_id` | SecretId | SecretId |
| `ui.overlay.ddns_secret_key` | SecretKey | SecretKey |
| `ui.overlay.ddns_he_key` | DDNS key | DDNS 密钥 |
| `ui.overlay.ddns_hostname` | Hostname | 主机名 |
| `ui.overlay.ddns_zone_empty` | Once the credential is saved, the domains it can read are listed here. | 保存凭据后，这里列出凭据能读的域名。 |
| `ui.overlay.ddns_zone_list_refused_cloudflare` | This API token cannot read the domain list. Give it the Zone / Zone / Read permission. | 这个 API 令牌读不了域名列表。给它加上 Zone / Zone / Read 权限。 |
| `ui.overlay.ddns_zone_list_refused_aliyun` | This AccessKey cannot read the domain list. Give its RAM user the AliyunDNSReadOnlyAccess policy, or allow the DescribeDomains action. | 这个 AccessKey 读不了域名列表。给它的 RAM 用户加上 AliyunDNSReadOnlyAccess 权限，或允许 DescribeDomains 操作。 |
| `ui.overlay.ddns_zone_list_refused_dnspod` | This key cannot read the domain list. Give it the permission to read the DNSPod domain list (DescribeDomainList). | 这个密钥读不了域名列表。给它加上读取 DNSPod 域名列表的权限（DescribeDomainList）。 |
| `ui.overlay.ddns_public_port` | Public port | 对外端口 |
| `ui.overlay.ddns_ipv4` | Update IPv4 (A record) | 更新 IPv4（A 记录） |
| `ui.overlay.ddns_ipv6` | Update IPv6 (AAAA record) | 更新 IPv6（AAAA 记录） |
| `ui.overlay.ddns_current_ipv4` | Current IPv4 | 当前 IPv4 |
| `ui.overlay.ddns_current_ipv6` | Current IPv6 | 当前 IPv6 |
| `ui.overlay.ddns_updated_at` | Last update | 上次更新 |
| `ui.overlay.ddns_address` | Address for clients | 客户端连接地址 |
| `ui.overlay.ddns_apply` | Apply DDNS | 应用 DDNS |
| `ui.overlay.ddns_apply_hint` | Saves the settings, updates the records now and gives the domain to clients and agents. | 保存设置，立即更新记录，并把域名发给客户端和被控端。 |
| `ui.overlay.ddns_secret_forget_title` | Forget the {name} | 忘掉 {name} |
| `ui.overlay.ddns_secret_forget_body` | The provider's whole credential is forgotten. DDNS stops updating the records until it is saved again. | 这个服务商的凭据会整个忘掉。再次保存之前，DDNS 不再更新记录。 |
| `code.ddns_subdomain_invalid` | The subdomain {subdomain} is neither @ nor a host name. | 子域名 {subdomain} 既不是 @，也不是主机名。 |
| `code.ddns_hostname_invalid` | The hostname {hostname} is not a full domain name, such as home.example.com. | 主机名 {hostname} 不是完整的域名，例如 home.example.com。 |
| `code.ddns_zone_unknown` | The saved credential lists no domain {zone}. | 保存的凭据没有列出域名 {zone}。 |
| `code.ddns_provider_unreachable` | {title} did not answer: {detail} | {title} 没有应答：{detail} |
| `code.ddns_apply_failed` | DDNS did not apply: {detail} | DDNS 没能应用：{detail} |

A client's Hubs row names a session through DDNS's name by its
`reached_through`, `direct`, as **Direct** / **直连**.

## Tailscale's words

| Key | English | Chinese |
| --- | --- | --- |
| `state.tailscale_disabled` | Off | 已关闭 |
| `state.tailscale_not_configured` | Not configured | 未配置 |
| `state.tailscale_vault_locked` | Vault locked | 保险库已锁定 |
| `state.tailscale_connecting` | Connecting | 连接中 |
| `state.tailscale_connected` | Connected | 已连上 |
| `state.tailscale_oauth_refused` | OAuth client refused | OAuth 客户端被拒 |
| `state.tailscale_tag_refused` | Tag not permitted | 标签不被允许 |
| `state.tailscale_unreachable` | Control server unreachable | 连不上控制服务器 |
| `ui.overlay.summary_tailscale` | A private network over the public internet, on Tailscale's coordination server. | 借 Tailscale 的协调服务器，在公网上组一张私网。 |
| `ui.overlay.tailscale_oauth_title` | OAuth client | OAuth 客户端 |
| `ui.overlay.tailscale_client_id` | Client ID | 客户端 ID |
| `ui.overlay.tailscale_client_secret` | Client secret | 客户端密钥 |
| `ui.overlay.tailscale_tag` | Tag | 标签 |
| `ui.overlay.tailscale_tag_hint` | A tag the OAuth client may assign, such as tag:neutrino. | OAuth 客户端可以分配的标签，例如 tag:neutrino。 |
| `ui.overlay.tailscale_oauth_hint` | A one-time key made with it is given to each client allowed on the overlay. | 每个允许加入虚拟网的客户端会拿到一把用它生成的一次性 key。 |
| `ui.overlay.tailscale_oauth_save` | Save OAuth client | 保存 OAuth 客户端 |
| `ui.overlay.tailscale_oauth_save_hint` | Checks the client with Tailscale, stores it and joins the tailnet as a tagged device. | 向 Tailscale 核对这个客户端，通过后保存，并让这台中枢带着标签加入 tailnet。 |
| `ui.overlay.tailscale_apply_warning` | Clients connected through Tailscale disconnect and connect again. | 经 Tailscale 连着的客户端会断开再重连。 |
| `ui.overlay.tailscale_peers_empty` | No peers yet. | 还没有节点。 |
| `ui.overlay.topology_lane_tailscale` | TAILSCALE NETWORK | TAILSCALE 虚拟网 |
| `ui.overlay.tailscale_leave_title` | Leave the tailnet | 离开 tailnet |
| `ui.overlay.tailscale_leave_body` | This hub is deleted from the tailnet and the OAuth client is forgotten. A person who reaches it only through Tailscale loses the way in. | 这台中枢会从 tailnet 里删掉，OAuth 客户端也一起忘掉。只经 Tailscale 进来的人会失去通路。 |
| `ui.overlay.tailscale_secret_forget_title` | Forget the client secret | 忘掉客户端密钥 |
| `ui.overlay.tailscale_secret_forget_body` | New clients cannot join this overlay until a secret is saved again. | 再次保存密钥之前，新的客户端无法加入这张虚拟网。 |
| `ui.overlay.tailscale_routes_hint` | In the console under Machines, open this hub's menu, choose Edit route settings and approve each subnet below. | 在控制台的 Machines 里打开这台中枢的菜单，选 Edit route settings，批准下面每个子网。 |
| `code.tailscale_invalid` | Tailscale does not take that {field}: a client ID is printable with no space, and a tag is tag: followed by letters, digits and dashes. | Tailscale 不接受这个 {field}：客户端 ID 是不含空格的可打印字符，标签是 tag: 加字母、数字和短横线。 |
| `code.tailscale_join_failed` | This hub could not join the tailnet: {detail} | 这台中枢没能加入 tailnet：{detail} |
| `code.tailscale_oauth_refused` | Tailscale refused the OAuth client: {detail} | Tailscale 拒绝了这个 OAuth 客户端：{detail} |
| `code.tailscale_tag_refused` | The OAuth client may not give that tag: {detail} | 这个 OAuth 客户端不能分配这个标签：{detail} |
| `code.tailscale_unreachable` | Tailscale did not answer: {detail} | Tailscale 没有回应：{detail} |
| `code.tailscale_not_configured` | This hub stores no complete Tailscale OAuth client. | 这台中枢没有存完整的 Tailscale OAuth 客户端。 |
| `code.overlay_unknown` | This hub runs no {provider} that makes keys. | 这台中枢没有运行能生成 key 的 {provider}。 |

A client's Hubs row names a session through the tailnet by its
`reached_through`, `tailscale`, as **Tailscale** in both languages.

## The Access page's words

| Key | English | Chinese |
| --- | --- | --- |
| `ui.overlay.badge` | {working} of {total} working | {total} 个中有 {working} 个正常 |
| `ui.overlay.add_access` | Add access | 添加外部访问 |
| `ui.overlay.empty` | No way in added | 还没有添加外部访问 |
| `ui.overlay.empty_hint` | Pick one with Add access. | 用「添加外部访问」选一种。 |
| `ui.overlay.catalog_enabled` | on | 已开启 |
| `ui.overlay.catalog_no_matches` | No matches | 没有匹配的外部访问 |
| `ui.overlay.tech_virtual_network` | Virtual network | 虚拟网 |
| `ui.overlay.tech_frp` | FRP | FRP |
| `ui.overlay.tech_ssh` | SSH | SSH |
| `ui.overlay.tech_direct` | Direct | 直连 |
| `ui.overlay.tech_cloudflare` | Cloudflare | Cloudflare |
| `code.overlay_kind_enabled` | {title} is on. Turn it off before taking it off the list. | {title} 正在开启。先停用，才能从列表里去掉。 |
| `code.overlay_kind_unknown` | This hub has no way in called {key}. | 这个中枢没有叫 {key} 的外部访问。 |

The engine panel has no heading and no hint above its cards.

## The relay's words

| Key | English | Chinese |
| --- | --- | --- |
| `ui.overlay.relay_title` | SSH relay | SSH 中继 |
| `ui.overlay.summary_relay` | Through a server you own, over SSH | 经你自己的服务器，用 SSH 转发 |
| `ui.overlay.relay_host` | Server | 服务器 |
| `ui.overlay.relay_ssh_port` | SSH port | SSH 端口 |
| `ui.overlay.relay_account` | Account | 账户 |
| `ui.overlay.relay_credential_hint` | How the hub signs in to your server. | 中枢用什么方式登录你的服务器。 |
| `ui.overlay.relay_public_port` | Public port | 对外端口 |
| `ui.overlay.relay_address` | Address for clients | 客户端连接地址 |
| `ui.overlay.relay_host_key` | Host key | 主机密钥 |
| `ui.overlay.relay_forget_host_key` | Forget host key | 忘记主机密钥 |
| `ui.overlay.relay_apply` | Apply SSH relay | 应用 SSH 中继 |
| `ui.overlay.relay_apply_hint` | Saves the SSH relay and connects it again. | 保存 SSH 中继设置并重新连接。 |
| `ui.overlay.relay_apply_warning` | Clients connected through the SSH relay disconnect and connect again. | 经 SSH 中继连着的客户端会断开再重连。 |

The credential's controls are the agent install's, with its words:
`ui.install_agent.credential` (**Credential** / **凭据**) choosing
`ui.install_agent.kind_key` (**SSH key**) or `ui.install_agent.kind_login`
(**Password** / **密码**), then the vault picker labelled
`ui.install_agent.key` with `ui.install_agent.key_hint`, or
`ui.install_agent.login` with `ui.install_agent.login_hint`.

The state words, `state.relay_<code>`:

| `state` | English | Chinese |
| --- | --- | --- |
| `disabled` | Off | 已关闭 |
| `not_configured` | Not configured | 未配置 |
| `vault_locked` | Vault locked | 保险库已锁定 |
| `connecting` | Connecting | 连接中 |
| `connected` | Connected | 已连上 |
| `port_closed` | Public port closed | 对外端口不通 |
| `auth_failed` | Authentication failed | 认证失败 |
| `host_key_changed` | Host key changed | 主机密钥已变 |
| `forward_refused` | Forward refused | 服务器不让对外监听 |
| `unreachable` | Server unreachable | 连不上服务器 |

## The frp cards' words

SakuraFrp's, OpenFrp's and ChmlFrp's sections share the keys below;
`{vendor}` is the card's title. [ui_behavior.md](ui_behavior.md), "The cards on the Access
page", places them.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.overlay.sakurafrp_title` | SakuraFrp | SakuraFrp |
| `ui.overlay.openfrp_title` | OpenFrp | OpenFrp |
| `ui.overlay.summary_sakurafrp` | Through a SakuraFrp node | 经 SakuraFrp 的节点 |
| `ui.overlay.summary_openfrp` | Through an OpenFrp node | 经 OpenFrp 的节点 |
| `ui.overlay.chmlfrp_title` | ChmlFrp | ChmlFrp |
| `ui.overlay.summary_chmlfrp` | Through a ChmlFrp node | 经 ChmlFrp 的节点 |
| `ui.overlay.frp_address` | Address for clients | 客户端连接地址 |
| `ui.overlay.frp_name` | Tunnel | 隧道 |
| `ui.overlay.frp_node` | Node | 节点 |
| `ui.overlay.frp_access_key` | Access key | 访问密钥 |
| `ui.overlay.frp_access_key_hint` | The access key of your SakuraFrp account. | 你的 SakuraFrp 账户的访问密钥。 |
| `ui.overlay.frp_access_key_save` | Save access key | 保存访问密钥 |
| `ui.overlay.frp_access_key_forget` | Forget the access key | 忘掉访问密钥 |
| `ui.overlay.frp_login` | Log in | 登录 |
| `ui.overlay.frp_logout` | Log out | 退出登录 |
| `ui.overlay.frp_login_waiting` | Confirm the login on the {vendor} page. | 到 {vendor} 的页面上确认登录。 |
| `ui.overlay.frp_login_open` | Open the login page again | 重新打开登录页 |
| `ui.overlay.frp_login_timed_out` | The login was not confirmed within 5 minutes. | 5 分钟内没有确认登录。 |
| `ui.overlay.frp_login_failed` | The login failed. | 登录失败。 |
| `ui.overlay.frp_login_expired` | The login has expired. The tunnel keeps running; log in again to pick another. | 登录已过期。隧道照常运行，要换隧道得重新登录。 |
| `ui.overlay.openfrp_openapi` | Uses the OpenFrp OPENAPI | 使用 OpenFrp OPENAPI |
| `ui.overlay.chmlfrp_api` | Uses the ChmlFrp API, signed in through QZhua Account | 使用 ChmlFrp API，通过轻爪账号登录 |
| `ui.overlay.openfrp_notice` | This project is developed by its community. OpenFrp offers technical support for node problems only. | 此项目由社区开发，OpenFrp 官方不负责除节点问题以外的技术支持 |
| `ui.overlay.frp_tunnels` | Tunnels | 隧道 |
| `ui.overlay.frp_refresh` | Refresh | 刷新 |
| `ui.overlay.frp_region` | Region | 地区 |
| `ui.overlay.frp_latency` | Latency | 延迟 |
| `ui.overlay.frp_region_mainland` | Mainland China | 中国大陆 |
| `ui.overlay.frp_region_hk_mo_tw` | Hong Kong, Macao, Taiwan | 港澳台 |
| `ui.overlay.frp_region_abroad` | Outside China | 海外 |
| `ui.overlay.frp_region_outside_mainland` | Outside mainland China | 中国大陆以外 |
| `ui.overlay.frp_empty` | No TCP tunnel has local port {port}. Create one at {vendor}. | 没有本地端口为 {port} 的 TCP 隧道。到 {vendor} 建一条。 |
| `ui.overlay.openfrp_empty` | No TCP tunnel has local port {port} and auto TLS off. Create one at OpenFrp. | 没有本地端口为 {port}、关闭自动 TLS 的 TCP 隧道。到 OpenFrp 建一条。 |
| `ui.overlay.frp_console` | Open the {vendor} console | 打开 {vendor} 控制台 |
| `ui.overlay.frp_port_mismatch` | The connection port is {port}. At {vendor}, change this tunnel's local port to {port}, then apply the tunnel again. | 连接端口现在是 {port}。到 {vendor} 把这条隧道的本地端口改成 {port}，再重新应用隧道。 |
| `ui.overlay.frp_apply` | Apply tunnel | 应用隧道 |
| `ui.overlay.frp_apply_hint` | Connects through the picked tunnel and gives its address to clients and agents. | 经选中的隧道连接，并把它的地址发给客户端和被控端。 |
| `ui.overlay.frp_apply_warning` | Clients connected through {vendor} disconnect and connect again. | 经 {vendor} 连着的客户端会断开再重连。 |
| `ui.network.agent_port_frp_warning` | {vendor} has a tunnel: change its local port at {vendor} to match. | {vendor} 已选隧道：到 {vendor} 把隧道的本地端口也跟着改。 |

`ui.overlay.openfrp_notice` in Chinese is OpenFrp's own sentence, word for
word, which its terms ask for.

The state words, `state.frp_<code>`:

| `state` | English | Chinese |
| --- | --- | --- |
| `disabled` | Off | 已关闭 |
| `not_signed_in` | Not signed in | 未登录 |
| `vault_locked` | Vault locked | 保险库已锁定 |
| `no_tunnel` | Enabled, not connected | 已启用，未连接 |
| `loopback_port_taken` | Local port in use | 本机端口已有程序在用 |
| `config_failed` | Tunnel config unavailable | 取不到隧道配置 |
| `connecting` | Connecting | 连接中 |
| `connected` | Connected | 已连上 |
| `proxy_refused` | Tunnel refused by the node | 节点拒绝了隧道 |
| `port_closed` | Public port closed | 对外端口不通 |
| `login_failed` | Node login failed | 节点登录失败 |
| `unreachable` | Node unreachable | 连不上节点 |

A client's Hubs row words `reached_through` `sakurafrp`, `openfrp` and
`chmlfrp` as `ui.through.sakurafrp`, `ui.through.openfrp` and
`ui.through.chmlfrp`, **SakuraFrp**, **OpenFrp** and **ChmlFrp** in both
languages, and `frps` as `ui.through.frps`, **Own frp server** / **自己的
frp**.

The own frp server's section has keys of its own; its states use the frp
state words above, with `state.frp_not_configured`, **Not configured** /
**未配置**:

| Key | English | Chinese |
| --- | --- | --- |
| `ui.overlay.frps_title` | Own frp server | 自己的 frp 服务器 |
| `ui.overlay.summary_frps` | Through an frp server you own | 经你自己的 frp 服务器 |
| `ui.overlay.frps_host` | Server address | 服务器地址 |
| `ui.overlay.frps_server_port` | Server port | 服务器端口 |
| `ui.overlay.frps_token` | Token | 令牌 |
| `ui.overlay.frps_public_port` | Public port | 对外端口 |
| `ui.overlay.frps_tls` | TLS | TLS |
| `ui.overlay.frps_tls_description` | Whether frpc reaches the server over TLS. | 是否用 TLS 连接服务器。 |
| `ui.overlay.frps_apply` | Apply own frp server | 应用自己的 frp 服务器 |
| `ui.overlay.frps_apply_hint` | Saves the server and connects to it again. | 保存服务器设置并重新连接。 |
| `ui.overlay.frps_apply_warning` | Clients connected through your own frp server disconnect and connect again. | 经自己的 frp 服务器连着的客户端会断开再重连。 |
| `ui.overlay.frps_token_forget_title` | Forget the token | 忘掉令牌 |
| `ui.overlay.frps_token_forget_body` | frpc connects to the server again without a token. A server that requires one refuses the login. | frpc 会不带令牌重新连接服务器。服务器要求令牌时会拒绝登录。 |

## The iOS share page's words

The iOS app's share page ([client.md](../client.md), "The share page") words
its rows, its dialogs and its codes with these keys of the app's own
catalog. The password keys are the Android app's.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.forget_password` | Forget password | 忘掉密码 |
| `ui.forget_password_arm` | Press again to forget | 再按一次以忘掉 |
| `ui.remember` | Remember | 记住 |
| `ui.add` | Add | 添加 |
| `ui.upload_from_files` | Upload from Files | 从“文件”上传 |
| `ui.upload_from_photos` | Upload from Photos | 从“照片”上传 |
| `ui.more` | More | 更多 |
| `ui.rename` | Rename | 重命名 |
| `ui.save_to_files` | Save to Files | 存储到“文件” |
| `ui.delete` | Delete | 删除 |
| `ui.delete_armed` | Press again to delete | 再按一次删除 |
| `ui.retry` | Retry | 重试 |
| `ui.create` | Create | 新建 |
| `ui.name_hint` | Name | 名称 |
| `ui.empty_folder` | This folder is empty | 这个文件夹是空的 |
| `ui.share_progress` | {done} of {total} | {done} / {total} |
| `ui.share_waiting` | Waiting | 等待中 |
| `ui.job.downloading` | Downloading… | 下载中… |
| `ui.job.uploading` | Uploading… | 上传中… |
| `ui.job.renaming` | Renaming… | 重命名中… |
| `ui.job.deleting` | Deleting… | 删除中… |
| `code.share_name_taken` | This folder already holds that name. | 这个文件夹里已经有这个名字。 |
| `code.share_interrupted` | Interrupted when the app went to the background. | 应用转入后台时中断了。 |
| `code.share_photo_unavailable` | Photos did not hand over one of the picked items. | “照片”没有交出所选的其中一项。 |

**New folder**, **Open**, **Connect**, **Cancel**, the user name and password
fields and `ui.job.opening` are the desktop client's keys.

## The iOS remote desktop's words

The iOS app's **Remote desktops** page and its viewer ([client.md](../client.md),
"The remote desktop viewer") use the Android app's keys for the viewer's
buttons, the Configure sheet and the codes `rdp_closed`, `rdp_core_missing`
and `rdp_login_failed`, and the desktop client's keys for the page's rows.
The bar adds one key of the app's own, which the Android app's catalog holds
too ([client.md](../client.md), "The layout").

| Key | English | Chinese |
| --- | --- | --- |
| `ui.bar_desktops` | Desktops | 桌面 |

## The 0.6.0 channel and the clients' words

The codes 0.6.0 adds ([protocol.md](../protocol.md), "The codes 0.6.0 adds and
removes") and the words of the clients' Apps page, Files page, Terminals
page and SSH setting ([client.md](../client.md)). A code is in the hub's
`codes.json`, in each client's catalog and in each command line's
`cli/wording.py`; a `ui.*` key is in the surface that draws it.

| Key | English | Chinese |
| --- | --- | --- |
| `code.control_unavailable` | The hub is busy and did not answer; try again. | 中枢正忙，没有应答，稍后再试。 |
| `code.transport_key_missing` | The hub's connection port is not ready yet; make the link again in a moment. | 中枢的连接端口还没就绪，稍后再生成链接。 |
| `code.transport_apply_failed` | The transport could not be started: {detail} | 传输层没能启动：{detail} |
| `code.account_home_unknown` | The machine has not reported a home directory for {account}; set its share path. | 这个系统还没有报告 {account} 的家目录，请填写它的共享路径。 |
| `code.account_no_profile` | {account} has never signed in on this machine. Sign in as {account} once, then try again. | {account} 还没有在这个系统上登录过。请先用这个账户登录一次，再重试。 |
| `code.account_not_signed_in` | {account} is not signed in at this machine's desktop. | {account} 没有登录这个系统的桌面。 |
| `code.share_name_taken` | The machine already has a share named {name}. Give the new share another name, or rename or remove the other one. | 这个系统上已经有一个叫 {name} 的共享。请给新的共享换个名字，或者把原来那个改名或删掉。 |
| `code.samba_hosts_allow_no_loopback` | Samba's hosts allow on this machine leaves out 127.0.0.1, so the module's shares cannot answer; add it there. | 这个系统的 Samba hosts allow 没有 127.0.0.1，本模块的共享无法应答；请在那里加上它。 |
| `code.samba_interfaces_no_loopback` | Samba binds to interfaces without lo on this machine, so the module's shares cannot answer; add lo there. | 这个系统的 Samba 只绑定了不含 lo 的网卡，本模块的共享无法应答；请在那里加上 lo。 |
| `code.samba_domain_member` | Samba on this machine is a domain member, which the module's local users cannot sign in to. | 这个系统的 Samba 是域成员，本模块的本地用户无法登录。 |
| `code.share_users_unknown` | The folder shares {shares} have no account and are not served; check an account for them, or remove them. | 文件夹共享 {shares} 没有勾选任何账户，所以没有提供；请给它们勾选账户，或删掉它们。 |
| `code.share_path_missing` | There is no folder {path} on this machine for the share {name}. | 这个系统上没有共享 {name} 的文件夹 {path}。 |
| `code.share_not_served` | This machine's SMB server refused the share {name}: {detail} | 这个系统的 SMB 服务拒绝了共享 {name}：{detail} |
| `code.share_path_link` | The folder {path} of the share {name} is a link, or is reached through one; choose the folder it leads to. | 共享 {name} 的文件夹 {path} 是一个链接，或者要经过链接才能到达；请改选它指向的那个文件夹。 |
| `code.share_hub_login_rejected`, a machine's share refusing the login the hub gave | The share refused the login the hub gave. Check this machine's file share in the panel. | 中枢给的登录被拒了，请在面板检查这个系统的文件共享。 |
| `code.terminal_account_missing` | No account is enabled for this machine's terminal; enable one on its machine page. | 这个系统的终端没有启用的账户，到它的系统页上启用一个。 |
| `code.account_not_enabled` | {account} is not enabled for this machine's terminal. | 这个系统的终端没有启用 {account}。 |
| `code.key_missing` | The SSH server of {account} has no key from the hub; apply the module again. | {account} 的 SSH 服务器没有中枢发的密钥，重新应用这个模块。 |
| `code.op_unknown` | This agent cannot do {op} on files. | 这个被控端不能对文件做 {op}。 |
| `code.hub_untrusted` | The hub's key does not match; if it was reset, join it again. | 中枢的密钥对不上；中枢重置过的话就重新加入。 |
| `ui.state.untrusted`, on a hub row | Hub key mismatch | 中枢密钥不符 |
| `code.hub_key_missing` | This binding is from 0.5 and the hub no longer moves it; join the hub again with a new link. | 这份绑定来自 0.5，中枢已不再迁移；用新链接重新加入中枢。 |
| `code.port_taken` | Local port {port} is in use; give this entry another in Configure. | 本机端口 {port} 已被占用，在“配置”里给这个入口换一个。 |
| `code.client_not_running` | The client is not running; start it with nclient gui. | 客户端没有运行，先 nclient gui。 |
| `ui.panel_apps`, the page's title and its bar label | Apps | 应用 |
| `ui.app_source.module`, `ui.app_source.declared`, `ui.app_source.manual` | module, declared, manual | 模块、声明、手动 |
| `ui.app.use`, `ui.app.configure`, `ui.app.stop`, `ui.app.open`, the last also the Files page's **Open** | Use, Configure, Stop, Open | 使用、配置、停止、打开 |
| `code.folder_open_failed`, **Open** on a mounted share whose file manager does not start | The file manager could not open {path}. | 文件管理器打不开 {path}。 |
| `code.app_not_in_use`, **Open** on an app not in use | Use the app first. | 先点使用。 |
| `code.app_no_page`, **Open** on an app with no `http` or `https` entry | This app has no web page to open. | 这个应用没有可以打开的网页。 |
| `code.app_in_use`, **Configure** on an app in use | Stop the app first to change its local ports. | 先停止这个应用，才能改它的本机端口。 |
| `code.share_not_mounted`, `nclient file open` on a share not mounted | Mount the share first. | 先挂载这个共享。 |
| `ui.app.port_dialog_title` | Local ports of {app} | {app} 的本机端口 |
| `ui.reason.terminal_no_account` | No account is enabled for this machine's terminal. | 这个系统的终端没有启用的账户。 |
| `ui.terminal.account` | Account | 账户 |
| `ui.terminal.disabled`, a plain session's terminal tab's status line once the hub switched this client off | The hub has switched this client off, and this terminal has ended. | 中枢已把本机停用，这个终端已结束。 |
| `ui.terminal.unknown_device`, the same once the hub no longer knows this client | The hub has no record of this client, and this terminal has ended. | 中枢没有本机的记录，这个终端已结束。 |
| `ui.terminal.detached_ended`, the same once the hub's channel dropped | Detached, and this terminal has ended. | 已断开，这个终端已结束。 |
| `ui.terminal.unknown_device_running`, a persistent or shared session's tab's status line once the hub no longer knows this client | The hub has no record of this client; this terminal still runs on its machine. | 中枢没有本机的记录，这个终端仍在它所在的系统上运行。 |
| `ui.terminal.detached`, the same while the hub's channel is down or the hub has this client switched off | Detached; waiting for the hub | 已断开，正在等待中枢 |
| `ui.settings.ssh_include` | SSH programs reach the machines | 让 SSH 程序直接连被控端 |
| `ui.settings.ssh_include_hint` | Whether ssh, scp, git and VS Code reach each machine as `<machine>.nt`. | 是否让 ssh、scp、git 和 VS Code 用 `<系统>.nt` 直接连到每个系统。 |
| `ui.services.apps_title`, the Services page's section | Apps | 应用 |
| `ui.services.entries`, `ui.services.add_entry`, `ui.services.entry_type`, `ui.services.entry_path`, `ui.services.entry_remove` | Entries, Add entry, Type, Path, Remove | 入口、添加入口、类型、路径、移除 |
| `ui.services.entry_share`, a `file` entry's field | Share name | 共享名 |
| `code.declared_service_name_invalid`, a declared service's name of other characters | The service name may use only English letters, digits, spaces, -, _ and . | 非法服务名称：只能用英文字母、数字、空格、-、_ 和 .。 |

## The clients' virtual network words

The virtual network line under a hub's row and the virtual network part of
the hub's **Configure** ([client.md](../client.md), "The virtual network
line"). The line names this client's own engine, so its off word says the
client does not use it, not that the computer is off the network. The three
clients read these keys from the desktop's catalog.

| Key | English | Chinese |
| --- | --- | --- |
| `ui.overlay.off` | Not in use | 未使用 |
| `ui.overlay.connecting` | Connecting | 正在连接 |
| `ui.overlay.on` | Connected · {address} | 已连接 · {address} |
| `ui.network_connect`, the switch | Use | 使用 |
| `ui.config.auto_connect`, the switch | Use at start | 启动时自动使用 |
| `ui.reason.overlay_running_here`, `code.overlay_running_here` | {engine} already runs on this machine | 本机已在运行 {engine} |
| `code.overlay_auto_connect_other` | {hub} already uses its virtual network at start | {hub} 已在启动时自动使用它的虚拟网 |

## Localization

The interface and the docs are translated; the command lines are not.

- The panel, the client page, the Android and iOS apps and the App share
  page speak eight languages, the set cc-switch speaks: English (`en`),
  简体中文 (`zh-CN`), 繁體中文 (`zh-TW`), 日本語 (`ja`), 한국어 (`ko`),
  Türkçe (`tr`), Русский (`ru`) and Deutsch (`de`).
- The docs are translated as [../../doc-author/](../../../doc-author/SKILL.md)
  says.
- `nhub`, `nagent` and `nclient` print English only, their `-h` help
  included, whatever language the panel or the client's window speaks.

Every word an interface shows comes from a catalog, never from a literal in a
component.

**Simplified Chinese is the source, English the second.** A sentence is
written first in `zh-CN`, then in `en`; the other six are translated from
both, follow the table of "The fixed names in every language", and carry no
mark of how they were made. `zh-TW` is written in Traditional characters
with Taiwan's usage.

**One catalog format on both surfaces.** A flat JSON object per language, keys
`ui.<area>.<thing>`, `state.<token>` and `code.<code>`, values whole sentences
or labels with `{name}` placeholders. The hub keeps one file per page group
under `hub/frontend/src/locales/<language>/`; the client keeps
`client/desktop/frontend/locales/<language>.json`; the phone apps read the
client's catalog with their own beside it, `assets/locales/app/<language>.json`
on Android and `app_locales/<language>.json` on iOS. `nclient` keeps its
English tables in `cli/wording.py` and `cli/help_pages.py`. `t(key, params)` reads the current language, falls back to
English, then to the key itself, on every surface. A language whose keys
differ from English's, a sentence whose placeholders differ from English's, an
empty sentence, a key used in the source but absent from English, or a backend
code with no `code.<code>` entry fails the tests.

**Where the language is chosen.** The hub's is a setting in
`config/web/settings.json`, asked first by `nhub setup` and by the web setup
page, changed later on the Settings page, and read before login through
`GET /api/language`. The web setup page starts in the browser's language
until its language screen sets one. The client's is a preference in its
store, taken from the system locale on the first start and changed on its
own page. The App share page takes the browser's. Nothing else is per
browser.

A locale tag maps to a language one way on every surface: a Chinese tag
naming Taiwan, Hong Kong, Macau or the `Hant` script reads `zh-TW`, any other
Chinese tag `zh-CN`, a tag whose language is one of the eight that language,
and every other tag English. Windows names its UI language by a LANGID, read
the same way. Every language picker lists the eight, each under its own name
in its own script; the terminal wizard of `nhub setup` names them in
English.

**The backend returns codes, not sentences.** An error a person reads is
composed in the frontend from an identifier the API returned; a backend that
returns `"port 8080 is already in use on this box"` has made itself the
translation surface, and no amount of frontend work can undo that. A
success is a code as well: an apply answers with the codes of what it did
(`xray_restarted`, `devices_pushed` with a count) and the frontend words
them, so `applied (xray restarted; desired state pushed to 1 devices)` never
reaches a Chinese page.

**A Chinese `*_invalid` code opens with 非法<名词>.** Every code whose name
ends in `_invalid` reads `非法<名词>：…` in the `zh-CN` catalog and
`無效的<名詞>：…` in the `zh-TW` one, the noun
naming the value refused, and the rest of the sentence keeps its
placeholders and what to write instead: `volume_invalid` is `非法卷：容器
{name} 的卷 {volume} 要写成文件夹或卷名、冒号、容器里的路径。`. English
keeps its own shape.

**A translation is not a port of the structure.** Each language follows its own
typographic authority, exactly as `docs/` does: Google's developer
documentation style guide for English, 中文文案排版指北 for both Chineses,
the JTF 日本語標準スタイルガイド for Japanese (no space between Japanese and a
Latin word or a number), and Microsoft's style guide of the language for
Korean, Turkish, Russian and German. Never
translate sentence by sentence — the `Whether …` shape is an English shape, and
the Chinese rendering of a switch description is whatever that guide says a
switch description is.

**A placeholder carries no ending glued to it.** In Turkish, Russian and
German a noun stands beside the placeholder (`{account} hesabı`, `учётной
записи {account}`), or the placeholder follows a colon (`Kaldır: {name}`), so
no case ending is written onto a value the sentence does not know; Korean
writes the double particle, `{name}은(는)`.

**What cannot be translated must not be assembled.** A string built by joining
fragments (`"port " + n + " is already in use"`) has an English word order
baked into it. Whole sentences with named placeholders survive translation;
concatenation does not.

**Interface terms keep their English beside the Chinese on first use**, the way
the Xray documentation does it, because the config keys, the upstream tools and
this standard are all English.

## The fixed names in every language

A fixed name of "Names that are fixed" is spelled one way in each of the
eight languages, on every surface. A product, a vendor, a protocol and a
program keep their own spelling in every language (Gitea, NetBird,
EasyTier, Tailscale, Cloudflare Tunnel, SakuraFrp, frps, SSH, SMB, DNS,
xray, cc-switch), and so does a module named after its product; SiYuan is
思源笔记 in Simplified and 思源筆記 in Traditional Chinese. A page's name is
the column's word with a capital where the language capitalizes a title.

| Thing | en | zh-CN | zh-TW | ja | ko | tr | ru | de |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| the product | Neutrino | 微子 | 微子 | Neutrino | Neutrino | Neutrino | Neutrino | Neutrino |
| the hub's full name | Neutrino Hub | 微子·中枢 | 微子·中樞 | Neutrinoハブ | Neutrino 허브 | Neutrino Hub | Хаб Neutrino | Neutrino Hub |
| the client's full name | Neutrino Client | 微子·客户端 | 微子·用戶端 | Neutrinoクライアント | Neutrino 클라이언트 | Neutrino İstemcisi | Клиент Neutrino | Neutrino Client |
| the hub | hub | 中枢 | 中樞 | ハブ | 허브 | hub | хаб | Hub |
| the Agents page, an agent | Agents, agent | 被控端 | 被控端 | エージェント | 에이전트 | Ajanlar, ajan | Агенты, агент | Agents, Agent |
| a computer joined to the hub | machine | 系统 | 系統 | マシン | 머신 | makine | машина | Rechner |
| the machine page | machine page | 系统页 | 系統頁 | マシンページ | 머신 페이지 | makine sayfası | страница машины | Rechnerseite |
| a client, the Clients page | client, Clients | 客户端 | 用戶端 | クライアント | 클라이언트 | istemci, İstemciler | клиент, Клиенты | Client, Clients |
| the virtual network | virtual network | 虚拟网 | 虛擬網路 | 仮想ネットワーク | 가상 네트워크 | sanal ağ | виртуальная сеть | virtuelles Netzwerk |
| the Access page | Access | 外部访问 | 外部存取 | 外部アクセス | 외부 접속 | Dış erişim | Внешний доступ | Externer Zugriff |
| the proxy | proxy | 代理 | 代理 | プロキシ | 프록시 | proxy | прокси | Proxy |
| an exit node | exit node | 出口节点 | 出口節點 | 出口ノード | 출구 노드 | çıkış düğümü | выходной узел | Exit-Knoten |
| a node | node | 节点 | 節點 | ノード | 노드 | düğüm | узел | Knoten |
| the side gateway mode | side gateway | 旁路网关 | 旁路閘道 | サイドゲートウェイ | 사이드 게이트웨이 | yan ağ geçidi | боковой шлюз | Seiten-Gateway |
| the AI gateway | AI gateway | AI 网关 | AI 閘道 | AIゲートウェイ | AI 게이트웨이 | AI ağ geçidi | AI-шлюз | AI-Gateway |
| the panel | panel | 面板 | 面板 | パネル | 패널 | panel | панель | Panel |
| a module | module | 模块 | 模組 | モジュール | 모듈 | modül | модуль | Modul |
| a system account | account | 账户 | 帳戶 | アカウント | 계정 | hesap | учётная запись | Konto |
| an AI vendor's account | account | 账号 | 帳號 | アカウント | 계정 | hesap | аккаунт | Konto |
| the default account | default account | 默认账户 | 預設帳戶 | 既定のアカウント | 기본 계정 | varsayılan hesap | учётная запись по умолчанию | Standardkonto |
| the Credentials page, a credential | Credentials, credential | 凭据 | 認證資訊 | 認証情報 | 자격 증명 | Kimlik bilgileri | Учётные данные | Zugangsdaten |
| a key | key | 密钥 | 金鑰 | 鍵 for an SSH key or a secret key, キー for an API key or an access key | 키 | anahtar | ключ | Schlüssel |
| a token | token | 令牌 | 權杖 | トークン | 토큰 | token | токен | Token |
| the vault | vault | 保险库 | 保險庫 | ボールト | 보관함 | kasa | хранилище | Tresor |
| a passphrase | passphrase | 口令 | 通關密語 | パスフレーズ | 암호 문구 | parola ifadesi | парольная фраза | Passphrase |
| an app | app | 应用 | 應用程式 | アプリ | 앱 | uygulama | приложение | App |
| an App share | App share | 应用分享 | 應用程式分享 | アプリ共有 | 앱 공유 | uygulama paylaşımı | общий доступ к приложению | App-Freigabe |
| an apply bar's button | Apply … | 应用… | 套用… | …を適用 | … 적용 | … uygula | Применить … | … anwenden |
| the Configure button | Configure | 配置 | 配置 | 構成 | 구성 | Yapılandır | Настроить | Konfigurieren |
| the Services page | Services | 服务 | 服務 | サービス | 서비스 | Hizmetler | Сервисы | Dienste |
| a terminal | terminal | 终端 | 終端機 | ターミナル | 터미널 | terminal | терминал | Terminal |
| a kept terminal session | kept | 持久 | 持久 | 保持 | 유지 | kalıcı | постоянный | dauerhaft |
| remote desktop | remote desktop | 远程桌面 | 遠端桌面 | リモートデスクトップ | 원격 데스크톱 | uzak masaüstü | удалённый рабочий стол | Remotedesktop |
| the file share | file share | 文件共享 | 檔案共用 | ファイル共有 | 파일 공유 | dosya paylaşımı | общий доступ к файлам | Dateifreigabe |
| to mount a share | mount | 挂载 | 掛載 | マウント | 마운트 | bağlamak | подключить | einbinden |
| to unmount a share | unmount | 卸载 | 卸載 | マウント解除 | 마운트 해제 | ayırmak | отключить | aushängen |
| containers | containers | 容器 | 容器 | コンテナ | 컨테이너 | konteynerler | контейнеры | Container |
| the LAN | LAN | 局域网 | 區域網路 | LAN | LAN | yerel ağ | локальная сеть | LAN |
| an address range | address range | 网段 | 網段 | アドレス範囲 | 대역 | adres aralığı | диапазон адресов | Adressbereich |
| a subnet route | subnet route | 子网路由 | 子網路由 | サブネットルート | 서브넷 경로 | alt ağ rotası | маршрут подсети | Subnetzroute |
| a network interface | port | 网口 | 網路埠 | ポート | 포트 | port | порт | Port |
| a TCP or UDP port | port | 端口 | 連接埠 | ポート | 포트 | port | порт | Port |
| the SSH relay | SSH relay | SSH 中继 | SSH 中繼 | SSHリレー | SSH 릴레이 | SSH rölesi | SSH-ретранслятор | SSH-Relay |
| a tunnel | tunnel | 隧道 | 通道 | トンネル | 터널 | tünel | туннель | Tunnel |
| the Direct way in | Direct | 直连 | 直連 | 直接接続 | 직접 연결 | Doğrudan | Напрямую | Direkt |
| a join link | join link | 加入链接 | 加入連結 | 参加リンク | 참가 링크 | katılma bağlantısı | ссылка для подключения | Beitrittslink |
| an overlay's console | console | 控制台 | 控制台 | コンソール | 콘솔 | konsol | консоль | Konsole |
| a bootstrap peer | bootstrap peer | 引导节点 | 引導節點 | ブートストラップピア | 부트스트랩 피어 | önyükleme eşi | начальный узел | Bootstrap-Peer |
| an AI provider | provider | 提供方 | 提供者 | プロバイダー | 제공자 | sağlayıcı | провайдер | Anbieter |
| an AI vendor | vendor | 服务商 | 服務商 | ベンダー | 공급업체 | satıcı | поставщик | Dienstanbieter |
| a quota | quota | 额度 | 額度 | クォータ | 할당량 | kota | квота | Kontingent |
| a model | model | 模型 | 模型 | モデル | 모델 | model | модель | Modell |
| a session | session | 会话 | 工作階段 | セッション | 세션 | oturum | сеанс | Sitzung |
| the server mode | server | 服务器 | 伺服器 | サーバー | 서버 | sunucu | сервер | Server |
| the Dashboard page | Dashboard | 总览 | 總覽 | ダッシュボード | 대시보드 | Pano | Обзор | Übersicht |
| the Network page | Network | 网络 | 網路 | ネットワーク | 네트워크 | Ağ | Сеть | Netzwerk |
| the Settings page | Settings | 设置 | 設定 | 設定 | 설정 | Ayarlar | Настройки | Einstellungen |
