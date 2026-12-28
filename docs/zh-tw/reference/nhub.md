---
description: "微子中樞用 nhub 指令在中樞所在的電腦上安裝、設定、備份和排查問題。"
---

# nhub 指令

`nhub` 是微子·中樞內建的指令，隨中樞的安裝套件一起安裝。面板打不開時，你可以在中樞所在電腦的終端機裡用它修復中樞。

下面的指令都在中樞所在的電腦上執行。在 Linux 和 macOS 上，需要管理員權限的指令前面加 `sudo`；在 Windows 上，開啟管理員終端機再執行，不用寫 `sudo`。權限不夠時，指令顯示要執行的那一行。

每一級指令後面加 `-h` 都能檢視說明，說明是英文的。

## 常用指令

如果你要檢視每個服務是否在執行，執行 `nhub status`。這條指令不需要管理員權限。在 Linux 上每個服務一行，`running, enabled` 表示正在執行並且開機啟動，`not installed` 表示這個功能沒有開啟過。在 macOS 和 Windows 上只有一行。

```bash
nhub status
```

```text
  xray: running, enabled
  router: running, enabled
  transport: running, enabled
  dnsmasq: running, enabled
  web: running, enabled
  cliproxyapi: running, enabled
  netbird: stopped, disabled
  easytier: stopped, disabled
  tailscale: not installed
  relay: not installed
  frps: not installed
  sakurafrp: not installed
  openfrp: not installed
  chmlfrp: not installed
  cloudflared: not installed
```

每一行對應的服務見[服務的名字](#服務的名字)。

如果你忘了面板位址，執行下面的指令。它只顯示位址，不開啟瀏覽器。加 `sudo` 時顯示設定裡的位址和設定權杖，不加時下面多一行提示。

```bash
nhub open --print
```

```text
http://192.168.1.20:8080/
for the panel's configured address and the setup token, run: sudo nhub open --print
```

如果你忘了面板密碼，執行 `sudo nhub reset password`。指令先顯示確認提示，你回答 `y` 後再輸入新密碼。這時所有人都會登出，其他設定不變。

如果多次輸錯密碼後面板已鎖定，執行 `sudo nhub unlock`。這條指令解除面板的登入鎖定和 SSH 封鎖。

## 全部指令

下面的順序和 `nhub -h` 相同。

| 指令                  | 作用                                                                                       | 參數                                                               |
| --------------------- | ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| `nhub setup`          | 第一次設定這個系統，只執行一次。通常使用瀏覽器裡的設定精靈，不用這條指令                   | `--stdin`、`--json <file>`：讀取一個 JSON 檔案作為全部答案         |
| `nhub run`            | 在前景執行一個處理程序，由服務管理器呼叫，不需要手動執行                                   | `--only-<name>`                                                    |
| `nhub open`           | 用瀏覽器開啟面板，還沒有設定時開啟設定精靈                                                 | `--print`：只顯示位址                                              |
| `nhub start`          | 啟動已啟用的全部服務                                                                       | `--yes`、`--only-<name>`、`--interface <interface>`                |
| `nhub stop`           | 停止中樞執行的服務，下次開機時會重新啟動。在 Linux 上不停止 NetBird、EasyTier 和 Tailscale | `--yes`、`--only-<name>`、`--interface <interface>`                |
| `nhub status`         | 顯示每個服務是否在執行                                                                     | 沒有                                                               |
| `nhub service run`    | Windows 服務管理器呼叫的入口，不需要手動執行                                               | 沒有                                                               |
| `nhub apply`          | 從 `config/` 重新產生每個設定，校驗，再生效                                                | `--dry-run`：只產生和校驗，不生效。`--skip-apply`、`--only <part>` |
| `nhub unlock`         | 解除面板登入鎖定和 SSH 封鎖                                                                | 沒有                                                               |
| `nhub reset <target>` | 把一部分恢復到剛安裝時的狀態，目標見下面                                                   | `--yes`、`--stdin`                                                 |
| `nhub update`         | 安裝最新發行版本，新版本沒有回應時恢復舊版本                                               | `--yes`、`--package <file>`：安裝這個檔案                          |
| `nhub vault rekey`    | 更換保險庫通關密語，舊備份仍然使用舊通關密語                                               | `--stdin`                                                          |

全域參數有兩個：`--version` 和 `--dev`。

- `--version` 顯示版本。
- `--dev` 寫在子指令前面，用來在原始碼目錄裡執行。

## reset 的目標

`sudo nhub reset` 不寫目標時，只列出可以重設的內容，不執行任何操作。下面是實際輸出，傳回值是 2。

```bash
sudo nhub reset
```

```text
nhub reset <target>, where target is one of:

  all       every module's config, the panel password, and the keys and tokens this box collected; stops the hub's services too
  network   hands the machine's network back (the firewall, the engines, the resolver) and changes no config; removing the package runs it
  password  the panel password, leaving every other setting alone

Nothing was reset.
```

| 目標       | 作用                                                                                            | 後續操作                                     |
| ---------- | ----------------------------------------------------------------------------------------------- | -------------------------------------------- |
| `password` | 更換面板密碼，所有人登出。加 `--stdin` 時從標準輸入讀取新密碼                                   | 用新密碼登入                                 |
| `network`  | 把這個系統的網路交還給系統，不修改設定，面板會停止                                              | 網路恢復後執行 `sudo nhub start`             |
| `all`      | 刪除中樞在 Cloudflare 建立的通道和它的 DNS 記錄，把設定全部恢復為範例，清除密碼和金鑰，停止服務 | 執行 `sudo nhub setup`，或者重新完成設定精靈 |

執行 `nhub reset all` 之後，所有被控端和用戶端都要用新連結重新加入，因為中樞金鑰已更換。`all` 還清除下面這些外部存取的資料。

- 虛擬網路：NetBird 的身分和 Tailscale 的節點金鑰。中樞在 tailnet 裡的裝置仍然列在 Tailscale 控制台裡，你可以到控制台刪除它。
- frp：自己的 frp 伺服器、SakuraFrp、OpenFrp、ChmlFrp 各自的 frpc 設定檔，裡面有帳戶或伺服器的權杖。
- DDNS：服務商那裡的解析記錄不刪除。
- Cloudflare Tunnel：先刪除通道和 DNS 記錄，再清除 API 權杖。Cloudflare 拒絕或者沒有回應時，指令顯示原因，繼續重設。

## 服務的名字

啟動和停止時加 `--only-<name>`，只操作一個服務，比如 `sudo nhub stop --only-web`。這個參數只在 Linux 上提供。`nhub status` 裡的名字也是這些。`nhub stop` 不加 `--only-` 時，先停止面板，再停止把連線連接埠發布到外部的程式，也就是每個 frpc、SSH 中繼和 cloudflared，最後停止連線連接埠和其他服務。

| 名字                                      | 含義                                                             |
| ----------------------------------------- | ---------------------------------------------------------------- |
| `web`                                     | 面板                                                             |
| `transport`                               | 連線連接埠，用戶端和被控端都連線它                               |
| `netbird`、`easytier`、`tailscale`        | 三種虛擬網路，只出現在 `nhub status` 裡，不能加在 `--only-` 後面 |
| `frps`、`sakurafrp`、`openfrp`、`chmlfrp` | 自己的 frp 伺服器、SakuraFrp、OpenFrp、ChmlFrp 各自的 frpc       |
| `relay`                                   | SSH 中繼                                                         |
| `cloudflared`                             | Cloudflare Tunnel 的 cloudflared                                 |
| `cliproxyapi`                             | AI 閘道                                                          |
| `dnsmasq`、`router`                       | DNS 和路由                                                       |
| `xray`                                    | 出口程式                                                         |
| `supplicant`、`dhcpcd`                    | 按網路埠執行，還要加 `--interface <interface>`                   |

`nhub apply --only` 後面可以寫 `router`、`dnsmasq`、`cliproxyapi`、`overlay`、`transport`、`xray`。

## 權限、確認和傳回值

除了 `nhub status` 和 `nhub run`，其他指令都需要管理員權限。`nhub open` 是例外：面板正在執行時不需要管理員權限，`nhub open --print` 也一樣。

`nhub start`、`nhub stop`、`nhub reset <target>`、`nhub update` 先顯示 `[y/N]`，你回答 `y` 後才執行，加 `--yes` 就不顯示。沒有終端機又沒有加 `--yes` 時，指令不執行任何操作，所以寫入腳本時要加 `--yes`。

| 傳回值 | 含義                      |
| ------ | ------------------------- |
| 0      | 完成                      |
| 1      | 回答了 no，或者某一步失敗 |
| 2      | 權限不夠，或者沒有寫目標  |
| 130    | 按了 Ctrl-C               |
