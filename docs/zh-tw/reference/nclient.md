---
description: "微子中樞的 nclient 指令讓你在 Windows、macOS、Linux 的命令列裡開啟應用程式、終端機、SSH、檔案和遠端桌面，腳本裡也能用。"
---

# nclient 指令

`nclient` 是用戶端的命令列程式。你在視窗裡能做的操作，都能在終端機和腳本裡用它完成。

`nclient` 隨用戶端一起安裝，手機上沒有。你要用自己的帳戶執行它，不要加 `sudo`，否則它傳回 `root_refused`。

除了 `nclient gui`，每條指令都要求用戶端正在執行。用戶端沒有執行時，指令傳回 1 和 `client_not_running`，這時先執行 `nclient gui` 開啟用戶端。說明和提示一律用英文，用戶端的語言只影響視窗。下面的輸出都來自真實執行，系統名稱是 `my-computer`。

每一級指令後面加 `-h` 都能檢視說明，比如下面這條。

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

## 全域選項

這些選項寫在子指令前面。

| 選項           | 作用                                                           |
| -------------- | -------------------------------------------------------------- |
| `-h`、`--help` | 檢視這一級的說明                                               |
| `--version`    | 顯示用戶端的版本                                               |
| `--hub <hub>`  | 加入了多個中樞時，指定這條指令作用於哪一個。只加入一個時不用寫 |

## 用戶端本身

| 指令           | 作用                                               |
| -------------- | -------------------------------------------------- |
| `nclient gui`  | 執行用戶端並開啟視窗，已經在執行時把視窗顯示到前面 |
| `nclient quit` | 關閉視窗，關閉所有轉送並卸載所有共用               |

## hub：中樞

`nclient hub list` 為每個中樞列出一行，顯示序號、名稱、連線狀態、連線方式和往返時間。

```bash
nclient hub list
```

```text
1  my-computer  Connected · LAN · 0 ms
```

連線方式顯示為 LAN、NetBird、EasyTier、Tailscale、Own frp server、SakuraFrp、OpenFrp、ChmlFrp、SSH relay、Direct、Cloudflare。透過 DDNS 位址連線時顯示 Direct。

| 指令                                                              | 作用                                                                                                                                                                             |
| ----------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient hub list`                                                | 列出每個中樞和它的狀態                                                                                                                                                           |
| `nclient hub join '<link>'`                                       | 用面板 **新增用戶端連結** 產生的連結加入。連結只能使用一次，30 分鐘內有效                                                                                                        |
| `nclient hub leave <hub> [--yes]`                                 | 關閉轉送並卸載共用，離開虛擬網路，刪除繫結。執行前先提示 `[y/N]`                                                                                                                 |
| `nclient hub open <hub>`                                          | 在瀏覽器開啟面板，這個用戶端要有面板權限                                                                                                                                         |
| `nclient hub show <hub>`                                          | 顯示中樞的 **詳細資訊**：連線、今天按功能分的用量、每條通路的結果、上次測試的彙總                                                                                                |
| `nclient hub set <hub> --path <path>=on\|off`                     | 開啟或關閉一條通路，可以寫多次。通路寫 `lan`、`netbird`、`easytier`、`tailscale`、`frps`、`sakurafrp`、`openfrp`、`chmlfrp`、`ssh_relay`、`direct`、`cloudflare`，至少留一條開啟 |
| `nclient hub set <hub> --auto-connect on\|off`                    | 開啟或關閉 **啟動時自動使用**，同一時間只有一台中樞能開啟                                                                                                                        |
| `nclient hub test <hub> [--traffic 1\|10\|100] [--export <file>]` | 執行效能測試，測完顯示彙總表。`--traffic` 是每條通路的流量（MB），預設 10；`--export` 把 JSON 報告寫到檔案                                                                       |

`<hub>` 可以寫名稱，也可以寫 `nclient hub list` 裡的序號。寫錯時，指令會列出可用的中樞。

```bash
nclient hub leave 9
```

```text
no hub named 9; there are: my-computer
```

## app：應用程式

先用 `nclient app list` 檢視有哪些應用程式。每個系統下面每個應用程式一行，顯示來源和是否正在使用，再下面是每個入口和本機位址。

```bash
nclient app list
```

```text
my-computer
  whoami  declared  not in use
    8088  web  http://whoami.my-computer.localhost:24110/
```

如果要使用一個應用程式，執行 `use`。它會為這個應用程式的每個入口開啟轉送，並顯示本機位址，你把這個位址填寫到瀏覽器或者你的程式裡。

```bash
nclient app use whoami
```

```text
forwarding http://whoami.my-computer.localhost:24110/
```

使用完後執行 `stop`。

```bash
nclient app stop whoami
```

```text
stopped whoami
```

應用程式沒有在使用時，`open` 無法開啟，指令傳回 1。

```bash
nclient app open whoami
```

```text
use the app first: nclient app use
```

| 指令                                          | 作用                                                       |
| --------------------------------------------- | ---------------------------------------------------------- |
| `nclient app list`                            | 按系統列出應用程式、來源、入口、本機位址、是否正在使用     |
| `nclient app use <app>`                       | 為每個入口開啟轉送，顯示本機位址                           |
| `nclient app open <app>`                      | 在瀏覽器開啟第一個網頁入口                                 |
| `nclient app stop <app>`                      | 關閉這個應用程式的轉送                                     |
| `nclient app set <app> --port <entry>=<port>` | 固定一個入口的本機連接埠，可以寫多次。連接埠留空時恢復預設 |

兩個系統有同名應用程式時，寫成 `<system>/<app>`。

網頁入口位址是 `<app>.<system>.localhost:<port>`。macOS 上，被控端安裝的應用程式是 `127.0.0.1:<port>`，宣告的應用程式、Gitea 和容器的網頁是 `[::1]:<port>`。連接埠入口的位址是 `127.0.0.1:<port>`。連接埠在 24000 到 31999 之間，第一次分配後不再改變。

## ssh

`nclient ssh list` 列出開啟了 SSH 的系統和啟用的帳戶。第一個帳戶是預設帳戶，帳戶後面是本機位址。

```bash
nclient ssh list
```

```text
my-computer  lab 127.0.0.1:26261
```

| 指令                                                   | 作用                                                                                                                               |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| `nclient ssh list`                                     | 列出系統、帳戶和本機位址                                                                                                           |
| `nclient ssh open [<account>@]<system> [-- <command>]` | 登入一個系統。寫了 `--` 時只執行那條指令，保留結束代碼                                                                             |
| `nclient ssh config show`                              | 顯示 `~/.ssh/neutrino_config` 的路徑和內容                                                                                         |
| `nclient ssh config install`                           | 在 `~/.ssh/config` 開頭新增一行 `Include`，之後 ssh、scp、VS Code 可以直接使用 `<system>.nt`                                       |
| `nclient ssh config uninstall`                         | 移除那行 `Include`，不刪除微子·中樞自己的設定檔案                                                                                  |
| `nclient ssh proxy`                                    | 供 `ProxyCommand` 呼叫，不用手動執行                                                                                               |
| `nclient ssh jump list`                                | 列出跳板主機：名稱、`[<account>@]<host>:<port>`、經由的系統、金鑰檔案                                                              |
| `nclient ssh jump add <name> <host> --via <system>`    | 新增跳板主機，和 **SSH** 頁的 **新增** 相同。可以加 `--port`（預設 22）、`--account`、`--key`                                      |
| `nclient ssh jump edit <name>`                         | 修改跳板主機，只改寫出的項：`--name`、`--host`、`--port`、`--via`、`--account`、`--key`。`--account` 或 `--key` 給空值時去掉這一項 |
| `nclient ssh jump remove <name>`                       | 刪除跳板主機和它的設定                                                                                                             |

下面的指令新增跳板主機 `server1`。

```bash
nclient ssh jump add server1 server1.example.org --via my-computer --account alice
```

```text
saved server1
```

這些軟體的連線方法和跳板主機的用法見 [SSH 連線](/zh-tw/access/ssh)。

## terminal：終端機

如果要執行一條指令後立即傳回，可以用 `exec`。輸入、輸出和結束代碼都原樣傳回，所以它適合寫進腳本。

```bash
nclient terminal exec my-computer -- uname -sr
```

```text
Linux 5.15.0-198-generic
```

| 指令                                          | 作用                                                     |
| --------------------------------------------- | -------------------------------------------------------- |
| `nclient terminal list <system>`              | 列出系統上的工作階段                                     |
| `nclient terminal open <system>`              | 開啟一個新 shell，離開 shell 時工作階段結束              |
| `nclient terminal attach <system> <session>`  | 連線仍在執行的工作階段，按 Ctrl+] 中斷，工作階段繼續執行 |
| `nclient terminal exec <system> -- <command>` | 執行一條指令                                             |
| `nclient terminal set <system> <session>`     | 修改工作階段：`--persist on\|off`、`--share on\|off`     |
| `nclient terminal stop <system> <session>`    | 結束工作階段和裡面的程式                                 |

`--account` 用來選擇啟用的帳戶，預設是這個系統的預設帳戶，`open` 和 `exec` 都可以使用。`exec` 加 `--tty` 會給指令分配一個終端機，執行 htop、vim 時需要它。

`exec` 傳回遠端指令的結束代碼。125 表示拒絕，126 表示沒有中樞提供這個系統。寫錯系統名稱時，它顯示 **no machine named lab-gpu; there are: my-computer**，並傳回 126。

## file：檔案

| 指令                                      | 作用                                                                                                             |
| ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `nclient file list`                       | 按系統列出共用：共用名稱、本機掛載位置、掛載狀態                                                                 |
| `nclient file mount <system>[/<share>]`   | 掛載，不用輸入密碼。預設位置是 `~/remote/<system>-<share>`，Windows 上是第一個閒置磁碟機代號                     |
| `nclient file unmount <system>[/<share>]` | 卸載。資料夾共用掛載了多個帳戶時，用 `--account` 指定                                                            |
| `nclient file open <system>[/<share>]`    | 用系統的檔案管理器開啟已經掛載的共用。沒有掛載時顯示 **mount the share first: nclient file mount**，結束代碼是 1 |

`nclient file mount` 還有下面的參數：`--account` 選擇帳戶，`--path` 選擇目錄（Linux、macOS），`--drive` 選擇磁碟機代號（Windows）。`nclient file open` 也可以用 `--account` 選擇帳戶。

## ai

| 指令              | 作用                                                                         |
| ----------------- | ---------------------------------------------------------------------------- |
| `nclient ai show` | 每個 AI 工具一行，顯示它指向的閘道位址，以及用的是中樞的閘道還是它自己的設定 |
| `nclient ai set`  | 把中樞的 AI 閘道寫入 **AI** 頁 **配置** 裡開啟的工具，再次執行會重新整理     |

安裝了被控端的電腦不使用這兩條指令，要到面板上這個系統的頁面設定，見 [AI 閘道](/zh-tw/hub/ai_gateway)。這時 `nclient ai show` 的輸出下面多出這一行：

```text
This is a managed device: set its AI tools on the hub's panel, on its machine page.
```

## rdp：遠端桌面

| 指令                           | 作用                                           |
| ------------------------------ | ---------------------------------------------- |
| `nclient rdp list`             | 列出分享桌面的系統：螢幕前的使用者、檢視的人數 |
| `nclient rdp connect <system>` | 開啟檢視器，用戶端自動取得密碼                 |

## settings：設定

`nclient settings show` 每項一行，顯示項目名稱、目前值和可選值。

```bash
nclient settings show
```

```text
language        zh-CN  en, zh-CN, zh-TW, ja, ko, tr, ru, de
theme           system  system, dark, light
overlay_routes  off  on, off
ssh_include     off  on, off
```

如果要修改一項，執行 `nclient settings set`，後面寫項目名稱和值，比如 `nclient settings set theme dark`。`overlay_routes` 是 **網路** 卡片的 **嘗試接受該虛擬網路的路由**，在 **設定** 頁上，預設是 `off`。`ssh_include` 對應 **SSH** 頁的 **讓 SSH 程式直接連被控端**。

## update：更新

| 指令                             | 作用                                                                                                 |
| -------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `nclient update check`           | 到發布站檢查新版用戶端，顯示這台用戶端的版本，有新版時也顯示新版本號                                 |
| `nclient update install [--yes]` | 下載新版用戶端，用 `SHA256SUMS` 校驗，再交給系統的安裝程式，由它向管理員要授權。執行前先提示 `[y/N]` |

## 權限和確認

一台電腦同一時間只執行一個帳戶的用戶端，所以這台電腦上其他帳戶的用戶端正在執行時，指令傳回 `client_held`。

執行前先提示 `[y/N]` 的指令只有 `nclient hub leave`、`nclient update install`。其他指令都直接執行。
