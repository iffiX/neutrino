---
description: "微子中枢的 nclient 命令让你在 Windows、macOS、Linux 的命令行里打开应用、终端、SSH、文件和远程桌面，脚本里也能用。"
---

# nclient 命令

`nclient` 是客户端的命令行程序。你在窗口里能做的操作，都能在终端和脚本里用它完成。

`nclient` 随客户端一起安装，手机上没有。你要用自己的账户运行它，不要加 `sudo`，否则它返回 `root_refused`。

除了 `nclient gui`，每条命令都要求客户端正在运行。客户端没有运行时，命令返回 1 和 `client_not_running`，这时先运行 `nclient gui` 打开客户端。帮助和提示一律用英文，客户端的语言只影响窗口。下面的输出都来自真实运行，系统名称是 `my-computer`。

每一级命令后面加 `-h` 都能查看帮助，比如下面这条。

```bash
nclient settings -h
```

```text
Usage: nclient settings <command> [arguments]

The client's own settings, the same as the Settings page.

  show         every setting and its value
  set          change one

Example: nclient settings set language zh-CN
```

## 全局选项

这些选项写在子命令前面。

| 选项           | 作用                                                           |
| -------------- | -------------------------------------------------------------- |
| `-h`、`--help` | 查看这一级的帮助                                               |
| `--version`    | 打印客户端的版本                                               |
| `--hub <hub>`  | 加入了多个中枢时，指定这条命令作用于哪一个。只加入一个时不用写 |

## 客户端本身

| 命令           | 作用                                               |
| -------------- | -------------------------------------------------- |
| `nclient gui`  | 运行客户端并打开窗口，已经在运行时把窗口显示到前面 |
| `nclient quit` | 关闭窗口，关闭所有转发并卸载所有共享               |

## hub：中枢

`nclient hub list` 为每个中枢列出一行，显示序号、名称、连接状态、连接方式和往返时间。

```bash
nclient hub list
```

```text
1  my-computer  Connected · LAN · 0 ms
```

连接方式显示为 LAN、NetBird、EasyTier、Tailscale、Own frp server、SakuraFrp、OpenFrp、ChmlFrp、SSH relay、Direct、Cloudflare。通过 DDNS 地址连接时显示 Direct。

| 命令                                                              | 作用                                                                                                                                                                             |
| ----------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient hub list`                                                | 列出每个中枢和它的状态                                                                                                                                                           |
| `nclient hub join '<link>'`                                       | 用面板 **新建客户端链接** 生成的链接加入。链接只能使用一次，30 分钟内有效                                                                                                        |
| `nclient hub leave <hub> [--yes]`                                 | 关闭转发并卸载共享，退出虚拟网，删除绑定。运行前先提示 `[y/N]`                                                                                                                   |
| `nclient hub open <hub>`                                          | 在浏览器打开面板，这个客户端要有面板权限                                                                                                                                         |
| `nclient hub show <hub>`                                          | 打印中枢的 **详情**：连接、今天按功能分的用量、每条通路的结果、上次测试的汇总                                                                                                    |
| `nclient hub set <hub> --path <path>=on\|off`                     | 打开或关闭一条通路，可以写多次。通路写 `lan`、`netbird`、`easytier`、`tailscale`、`frps`、`sakurafrp`、`openfrp`、`chmlfrp`、`ssh_relay`、`direct`、`cloudflare`，至少留一条打开 |
| `nclient hub set <hub> --auto-connect on\|off`                    | 打开或关闭 **启动时自动使用**，同一时间只有一台中枢能打开                                                                                                                        |
| `nclient hub test <hub> [--traffic 1\|10\|100] [--export <file>]` | 运行性能测试，测完打印汇总表。`--traffic` 是每条通路的流量（MB），默认 10；`--export` 把 JSON 报告写到文件                                                                       |

`<hub>` 可以写名称，也可以写 `nclient hub list` 里的序号。写错时，命令会列出可用的中枢。

```bash
nclient hub leave 9
```

```text
no hub named 9; there are: my-computer
```

## app：应用

先用 `nclient app list` 查看有哪些应用。每个系统下面每个应用一行，显示来源和是否正在使用，再下面是每个入口和本机地址。

```bash
nclient app list
```

```text
my-computer
  whoami  declared  not in use
    8088  web  http://whoami.my-computer.localhost:24110/
```

如果要使用一个应用，运行 `use`。它会为这个应用的每个入口打开转发，并打印本机地址，你把这个地址填写到浏览器或者你的程序里。

```bash
nclient app use whoami
```

```text
forwarding http://whoami.my-computer.localhost:24110/
```

使用完后运行 `stop`。

```bash
nclient app stop whoami
```

```text
stopped whoami
```

应用没有在使用时，`open` 无法打开，命令返回 1。

```bash
nclient app open whoami
```

```text
use the app first: nclient app use
```

| 命令                                          | 作用                                                   |
| --------------------------------------------- | ------------------------------------------------------ |
| `nclient app list`                            | 按系统列出应用、来源、入口、本机地址、是否正在使用     |
| `nclient app use <app>`                       | 为每个入口打开转发，打印本机地址                       |
| `nclient app open <app>`                      | 在浏览器打开第一个网页入口                             |
| `nclient app stop <app>`                      | 关闭这个应用的转发                                     |
| `nclient app set <app> --port <entry>=<port>` | 固定一个入口的本机端口，可以写多次。端口留空时恢复默认 |

两个系统有同名应用时，写成 `<system>/<app>`。

网页入口地址是 `<app>.<system>.localhost:<port>`。macOS 上，被控端安装的应用是 `127.0.0.1:<port>`，声明的应用、Gitea 和容器的网页是 `[::1]:<port>`。端口入口的地址是 `127.0.0.1:<port>`。端口在 24000 到 31999 之间，第一次分配后不再改变。

## ssh

`nclient ssh list` 列出打开了 SSH 的系统和启用的账户。第一个账户是默认账户，账户后面是本机地址。

```bash
nclient ssh list
```

```text
my-computer  lab 127.0.0.1:26261
```

| 命令                                                   | 作用                                                                                                                               |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| `nclient ssh list`                                     | 列出系统、账户和本机地址                                                                                                           |
| `nclient ssh open [<account>@]<system> [-- <command>]` | 登录一个系统。写了 `--` 时只运行那条命令，保留退出码                                                                               |
| `nclient ssh config show`                              | 打印 `~/.ssh/neutrino_config` 的路径和内容                                                                                         |
| `nclient ssh config install`                           | 在 `~/.ssh/config` 开头添加一行 `Include`，之后 ssh、scp、VS Code 可以直接使用 `<system>.nt`                                       |
| `nclient ssh config uninstall`                         | 移除那行 `Include`，不删除微子·中枢自己的配置文件                                                                                  |
| `nclient ssh proxy`                                    | 供 `ProxyCommand` 调用，不用手动运行                                                                                               |
| `nclient ssh jump list`                                | 列出跳转主机：名称、`[<account>@]<host>:<port>`、经由的系统、密钥文件                                                              |
| `nclient ssh jump add <name> <host> --via <system>`    | 添加跳转主机，和 **SSH** 页的 **添加** 相同。可以加 `--port`（默认 22）、`--account`、`--key`                                      |
| `nclient ssh jump edit <name>`                         | 修改跳转主机，只改写出的项：`--name`、`--host`、`--port`、`--via`、`--account`、`--key`。`--account` 或 `--key` 给空值时去掉这一项 |
| `nclient ssh jump remove <name>`                       | 删除跳转主机和它的配置                                                                                                             |

下面的命令添加跳转主机 `server1`。

```bash
nclient ssh jump add server1 server1.example.org --via my-computer --account alice
```

```text
saved server1
```

这些软件的连接方法和跳转主机的用法见 [SSH 连接](/access/ssh)。

## terminal：终端

如果要运行一条命令后立即返回，可以用 `exec`。输入、输出和退出码都原样返回，所以它适合写进脚本。

```bash
nclient terminal exec my-computer -- uname -sr
```

```text
Linux 5.15.0-198-generic
```

| 命令                                          | 作用                                             |
| --------------------------------------------- | ------------------------------------------------ |
| `nclient terminal list <system>`              | 列出系统上的会话                                 |
| `nclient terminal open <system>`              | 打开一个新 shell，退出 shell 后结束              |
| `nclient terminal attach <system> <session>`  | 连接仍在运行的会话，按 Ctrl+] 断开，会话继续运行 |
| `nclient terminal exec <system> -- <command>` | 运行一条命令                                     |
| `nclient terminal set <system> <session>`     | 修改会话：`--persist on\|off`、`--share on\|off` |
| `nclient terminal stop <system> <session>`    | 结束会话和里面的程序                             |

`--account` 用来选择启用的账户，默认是这个系统的默认账户，`open` 和 `exec` 都可以使用。`exec` 加 `--tty` 会给命令分配一个终端，运行 htop、vim 时需要它。

`exec` 返回远端命令的退出码。125 表示拒绝，126 表示没有中枢提供这个系统。写错系统名称时，它显示 **no machine named lab-gpu; there are: my-computer**，并返回 126。

## file：文件

| 命令                                      | 作用                                                                                                           |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `nclient file list`                       | 按系统列出共享：共享名、本机挂载位置、挂载状态                                                                 |
| `nclient file mount <system>[/<share>]`   | 挂载，不用输入密码。默认位置是 `~/remote/<system>-<share>`，Windows 上是第一个空闲盘符                         |
| `nclient file unmount <system>[/<share>]` | 卸载。文件夹共享挂载了多个账户时，用 `--account` 指定                                                          |
| `nclient file open <system>[/<share>]`    | 用系统的文件管理器打开已经挂载的共享。没有挂载时显示 **mount the share first: nclient file mount**，退出码是 1 |

`nclient file mount` 还有下面的参数：`--account` 选择账户，`--path` 选择目录（Linux、macOS），`--drive` 选择盘符（Windows）。`nclient file open` 也可以用 `--account` 选择账户。

## ai

| 命令              | 作用                                                                         |
| ----------------- | ---------------------------------------------------------------------------- |
| `nclient ai show` | 每个 AI 工具一行，显示它指向的网关地址，以及用的是中枢的网关还是它自己的设置 |
| `nclient ai set`  | 把中枢的 AI 网关写入 **AI** 页 **配置** 里打开的工具，再次运行会刷新         |

安装了被控端的电脑不使用这两条命令，要到面板上这个系统的页面设置，见 [AI 网关](/hub/ai_gateway)。这时 `nclient ai show` 的输出下面多出这一行：

```text
This is a managed device: set its AI tools on the hub's panel, on its machine page.
```

## rdp：远程桌面

| 命令                           | 作用                                         |
| ------------------------------ | -------------------------------------------- |
| `nclient rdp list`             | 列出共享桌面的系统：屏幕前的用户、查看的人数 |
| `nclient rdp connect <system>` | 打开查看器，客户端自动获取密码               |

## settings：设置

`nclient settings show` 每项一行，显示项名、当前值和可选值。

```bash
nclient settings show
```

```text
language        zh-CN  en, zh-CN, zh-TW, ja, ko, tr, ru, de
theme           system  system, dark, light
overlay_routes  off  on, off
ssh_include     off  on, off
```

如果要修改一项，运行 `nclient settings set`，后面写项名和值，比如 `nclient settings set theme dark`。`overlay_routes` 是 **网络** 卡片的 **尝试接受该虚拟网的路由**，在 **设置** 页上，默认是 `off`。`ssh_include` 对应 **SSH** 页的 **让 SSH 程序直接连被控端**。

## update：更新

| 命令                             | 作用                                                                                                 |
| -------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `nclient update check`           | 到发布站检查新版客户端，打印这台客户端的版本，有新版时也打印新版本号                                 |
| `nclient update install [--yes]` | 下载新版客户端，用 `SHA256SUMS` 校验，再交给系统的安装程序，由它向管理员要授权。运行前先提示 `[y/N]` |

## 权限和确认

一台电脑同一时间只运行一个账户的客户端，所以这台电脑上其他账户的客户端正在运行时，命令返回 `client_held`。

运行前先提示 `[y/N]` 的命令只有 `nclient hub leave`、`nclient update install`。其他命令都直接运行。
