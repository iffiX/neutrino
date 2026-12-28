---
description: "微子中樞用 nagent 指令在被控端所在的系統上檢視狀態、加入或離開中樞。"
---

# nagent 指令

`nagent` 是被控端內建的指令，三個系統同名。系統無法連線中樞時，你可以在這個系統上用它查明原因，再重新加入。

下面的指令都在被控端所在的系統上執行。在 Linux 和 macOS 上，前面加 `sudo`；在 Windows 上，開啟管理員終端機再執行，不用寫 `sudo`。權限不夠時，指令顯示原因和要執行的那一行，並傳回 2。

```bash
nagent status
```

```text
nagent status needs root (it asks the agent over its root-only control socket):
    sudo nagent status
```

## 檢視狀態

如果系統無法連線中樞，先執行 `sudo nagent status`。正常時的輸出如下，傳回值是 0。

```bash
sudo nagent status
```

```text
neutrino-agent 0.7.8
hub        tcp://192.168.1.20:8443
binding    486e750d56454a11b1e71d7179789450
service    running
heartbeat  ok. The service holds its session to the hub
```

各行的含義如下。

| 行          | 含義                              |
| ----------- | --------------------------------- |
| 第一行      | 被控端的版本                      |
| `hub`       | 這個系統加入的中樞的位址          |
| `binding`   | 這個系統在中樞上的編號            |
| `service`   | 被控端的服務是否在執行            |
| `heartbeat` | 和中樞的連線情況，`ok` 表示已連線 |

不正常時傳回 1，輸出分別顯示三種情況：沒有加入中樞、服務沒有執行、無法連線中樞。無法連線中樞時，`heartbeat` 這一行顯示一個代碼，含義和處理方法如下。詳細步驟見[疑難排解](/zh-tw/reference/troubleshooting)。

| 代碼                    | 含義                                                    | 處理方法                                                             |
| ----------------------- | ------------------------------------------------------- | -------------------------------------------------------------------- |
| `hub_untrusted`         | 中樞的金鑰對不上，通常是中樞重設或者重新安裝過          | 在面板產生新連結，執行 `sudo nagent join`                            |
| `hub_key_missing`       | 這份繫結來自 0.5                                        | 用新連結執行 `sudo nagent join`，見[從 0.5 升級](/zh-tw/hub/upgrade) |
| `binding_unknown`       | 中樞已沒有這個系統的記錄，通常是你在面板上按過 **忘記** | 用新連結執行 `sudo nagent join`                                      |
| `replaced`              | 另一個工作階段佔用了這份繫結                            | 重新啟動服務，或者用新連結加入                                       |
| `hub_unreachable`       | 無法連線中樞                                            | 檢查這個系統到中樞的網路，防火牆要放行連線連接埠                     |
| `protocol_too_old`      | 被控端版本太舊                                          | 到它的頁面按 **更新被控端**                                          |
| `protocol_too_new`      | 中樞版本太舊                                            | 先更新中樞                                                           |
| `control_unavailable`   | 中樞正忙，沒有回應                                      | 等待，被控端會自動重新連線                                           |
| `transport_unavailable` | 被控端的傳輸程式缺失或者損壞                            | 重新安裝被控端                                                       |

## 加入和離開

要把這個系統加入中樞，先到面板 **被控端** 頁按 **用連結新增**，產生一個連結。把連結寫在單引號裡，執行下面的指令。

```bash
sudo nagent join '<link>'
```

也可以不寫連結，指令會提示你貼上。加入後，系統恢復到面板上原來那一行，名字和設定都保留。

如果這個系統已經加入過其他中樞，指令顯示 `this machine is bound to ...; replace it? [y/N]`。回答 `y` 就替換成新的中樞，加 `--yes` 就不顯示。

要離開中樞，執行 `sudo nagent leave`。這條指令刪除繫結，保留被控端和服務。沒有繫結時，這條指令傳回 1。

## 全部指令

下面的順序和 `nagent -h` 相同。

| 指令                       | 作用                                                                 | 參數                    |
| -------------------------- | -------------------------------------------------------------------- | ----------------------- |
| `nagent join [<link>]`     | 加入連結指定的中樞                                                   | `--yes`：替換已有的繫結 |
| `nagent leave`             | 離開中樞，刪除繫結，保留被控端和服務                                 | `--yes`                 |
| `nagent status`            | 顯示版本、繫結的中樞、服務和連線情況                                 | 沒有                    |
| `nagent sync`              | 立即向中樞傳送回報。服務沒有執行或者沒有繫結時傳回 1                 | 沒有                    |
| `nagent start`             | 啟動被控端的服務                                                     | `--yes`                 |
| `nagent stop`              | 停止服務，保留繫結，下次開機時會重新啟動                             | `--yes`                 |
| `nagent run`               | 在前景執行，由 systemd 和 macOS 的 LaunchDaemon 呼叫，不需要手動執行 | 沒有                    |
| `nagent service run`       | Windows 服務管理器呼叫的入口，不需要手動執行                         | 沒有                    |
| `nagent service uninstall` | 刪除被控端和應用程式新增的服務、排程工作和防火牆規則                 | `--yes`                 |
| `nagent answer`            | 由被控端呼叫，不需要手動執行                                         | `--prompt`、`--answer`  |
| `nagent step-down`         | 由被控端呼叫，不需要手動執行                                         | `--uid`、`--gid`        |

`nagent service uninstall` 會保留共用、帳戶和應用程式資料。安裝套件解除安裝時會自動執行它，升級時不執行。macOS 沒有解除安裝程式，所以這條指令也會刪除被控端，見[解除安裝](/zh-tw/hub/uninstall)。

## 權限、確認和傳回值

除了 `--version`、`nagent answer`、`nagent step-down`，其他指令都需要管理員權限。

`nagent leave`、`nagent start`、`nagent stop`、`nagent service uninstall` 先顯示 `[y/N]`，加 `--yes` 就不顯示。`nagent join` 只在已經繫結中樞時才顯示。沒有終端機又沒有加 `--yes` 時，指令只顯示一行說明，不執行任何操作。

不帶子指令，或者 `nagent service` 不帶動作時，指令顯示說明，並傳回 2。
