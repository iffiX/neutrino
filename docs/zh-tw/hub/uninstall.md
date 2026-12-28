---
description: "微子中樞可以只解除安裝一個應用程式，也能整套解除安裝：這一頁列出哪些資料保留、哪些會刪除，以及每一步。"
---

# 解除安裝

你可以解除安裝一個應用程式，也可以解除安裝整套微子·中樞：

- **解除安裝一個應用程式：** 在面板上操作。
- **解除安裝整套微子·中樞：** 依次解除安裝用戶端、被控端和中樞。

## 解除安裝一個應用程式

開啟這個系統的頁面，在 **模組設定** 選取這個應用程式的分頁，再按 **解除安裝**。對話框說明資料保留還是刪除，讀完再按 **解除安裝**。

![解除安裝按鈕以紅框標示](/guide/zh/deploy_on_a_machine_39_uninstall.webp "按 解除安裝")
![解除安裝的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_on_a_machine_40_uninstall_dialog.webp "讀完再按 解除安裝")

大多數應用程式的資料都會保留。Ayakaleaf、Hermes WebUI 和 AstrBot 不同，對話框裡的紅字說明資料會刪除，無法恢復。你要先把需要保留的資料複製出來。

![Ayakaleaf 解除安裝對話框的紅字](/guide/zh/deploy_ayakaleaf_51_uninstall_dialog.webp)

## 解除安裝整套微子·中樞

你要按用戶端、被控端、中樞的順序操作。

### 第一步：用戶端

在每台裝置上開啟用戶端的 **中樞** 頁，按 **離開**。按鈕會變成 **再按一次離開**，再按一次才生效。然後解除安裝程式，方法見[解除安裝程式](#解除安裝程式)。在 Android 和 iOS 上，直接刪除 App。

![中樞頁，離開按鈕以紅框標示](/guide/zh/hub_uninstall_01_leave.webp "按 離開")
![按鈕變成再按一次離開](/guide/zh/hub_uninstall_01b_leave_armed.webp "再按一次")

如果用戶端無法連線中樞，到面板的 **用戶端** 頁，按那一行的 **刪除**。如果你要用命令列離開，執行 `nclient hub leave <hub>`，其中 `<hub>` 是中樞的名字，或者它在 `nclient hub list` 裡的序號。

### 第二步：被控端

在面板的 **被控端** 頁，按每個系統那一行的 **忘記**，再在對話框裡按 **忘記**。然後到那台電腦上解除安裝程式。如果你要用命令列離開，執行 `sudo nagent leave`。

![這一行的忘記按鈕以紅框標示](/guide/zh/hub_uninstall_02_forget.webp)

### 第三步：中樞

如果你要保留備份，先到 **設定** 頁按 **下載備份**，記好保險庫通關密語。然後解除安裝程式。這台電腦上的被控端要另外解除安裝。

![設定封存檔一節，下載備份按鈕以紅框標示](/guide/zh/hub_uninstall_03_backup.webp)

你的檔案、Gitea 儲存庫和容器的資料都保留在電腦上。

## 解除安裝程式

安裝套件的名字是 `neutrino-hub`、`neutrino-agent` 和 `neutrino-client`，下表的 `<package-name>` 是其中一個。

| 系統      | 解除安裝方法                                                                                     |
| --------- | ------------------------------------------------------------------------------------------------ |
| Debian 系 | `sudo apt remove <package-name>`，保留設定和狀態                                                 |
| RHEL 系   | `sudo dnf remove <package-name>`，保留設定和狀態                                                 |
| Arch 系   | `sudo pacman -R <package-name>`，保留設定和狀態                                                  |
| Windows   | 在系統設定的 **應用程式** 裡解除安裝 **Neutrino Hub**、**Neutrino Agent** 或 **Neutrino Client** |
| macOS     | 沒有解除安裝程式，執行下面對應的指令                                                             |

在 Debian 系上，如果執行 `sudo apt purge <package-name>`，設定和狀態也會一起刪除。中樞的保險庫也會刪除，只有備份能還原它。

在 Windows 上解除安裝用戶端時，勾選 **Keep my configuration**，就能保留加入過的中樞。

安裝腳本也能解除安裝。在 macOS 和 Linux 上執行：

```sh
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- --uninstall
```

在 Windows 上執行：

```powershell
& ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) -Uninstall
```

腳本列出這個系統上的微子·中樞程式，問你一次，再按用戶端、被控端、中樞的順序解除安裝，設定都保留。在後面加上 `hub`、`agent` 或 `client`，就只解除安裝這一個；加上 `--yes`（在 Windows 上是 `-Yes`），就不再問。

## 在 macOS 上解除安裝

解除安裝中樞時，先執行 `sudo nhub reset network`，再執行下面的指令。

```bash
sudo launchctl bootout system/com.neutrino.hub
sudo rm -rf "/Library/Application Support/Neutrino/hub/app" "/Applications/Neutrino Hub.app"
sudo rm -f /Library/LaunchDaemons/com.neutrino.hub.plist /usr/local/bin/nhub
```

解除安裝被控端時，執行下面的指令。

```bash
sudo nagent service uninstall
sudo rm -rf "/Library/Application Support/Neutrino/agent" /Library/Logs/Neutrino/agent
```

解除安裝用戶端時，執行下面的指令。

```bash
sudo launchctl bootout system/com.neutrino.client.daemon
sudo rm -f /Library/LaunchDaemons/com.neutrino.client.*.plist /usr/local/bin/nclient
sudo rm -rf "/Applications/Neutrino Client.app"
```

## 每個部分解除安裝的內容

解除安裝中樞時，安裝套件的解除安裝腳本先把網路交還給系統，再刪除程式。

解除安裝被控端時，應用程式新增的服務和排程工作都會刪除，AI 工具恢復原來的設定，桌面共用關閉。共用和帳戶（系統的 SMB 服務繼續提供）、儲存庫、帳戶裡的資料、容器的資料都會保留。

你帳戶裡的 Claude Code、它的工作階段和你的檔案都不受影響。

在開啟了 SELinux 的系統上，檔案共用開啟過系統開關 `samba_export_all_rw`。執行 `sudo nagent service uninstall` 之後，這個開關仍然開啟。如果你要關閉它，執行下面的指令。

```bash
sudo setsebool -P samba_export_all_rw off
```

## 恢復到剛安裝時的狀態

如果你不解除安裝程式，只要恢復到剛安裝時的狀態，可以執行下面的指令。每條指令都先顯示 `[y/N]`，加上 `--yes` 就不顯示。在 Windows 上要用管理員 PowerShell，並去掉 `sudo`。

- `sudo nhub reset network` 把網路交還給這台電腦，並停止面板，設定不變。
- `sudo nhub reset all` 把設定恢復為範例，刪除保險庫金鑰、中樞金鑰和面板的憑證，並停止服務。之後執行 `sudo nhub setup` 重新設定，裝置都要用新連結重新加入。

## 解除安裝後保留的內容

如果你不再需要這些內容，手動刪除它們。下表的 `<part>` 是 `hub`、`agent` 或 `client`。

| 內容                            | Linux                           | macOS                                                 | Windows                                 |
| ------------------------------- | ------------------------------- | ----------------------------------------------------- | --------------------------------------- |
| 設定                            | `/etc/neutrino/<part>`          | `/Library/Application Support/Neutrino/<part>/config` | `C:\ProgramData\Neutrino\<part>\config` |
| 狀態                            | `/var/lib/neutrino/<part>`      | `/Library/Application Support/Neutrino/<part>/state`  | `C:\ProgramData\Neutrino\<part>\state`  |
| 日誌                            | `/var/log/neutrino/<part>`      | `/Library/Logs/Neutrino/<part>`                       | `C:\ProgramData\Neutrino\<part>\log`    |
| 每個帳戶的用戶端設定            | `~/.config/neutrino/client`     | `~/Library/Application Support/Neutrino/client`       | `%APPDATA%\Neutrino\client`             |
| CloudCLI、Codeg、思源筆記的資料 | `~/.local/share/neutrino/agent` | `~/Library/Application Support/Neutrino/agent`        | `%LOCALAPPDATA%\Neutrino\agent`         |

在 Windows 上，安裝程式會檢查 `C:\ProgramData\Neutrino` 下的目錄。如果某個目錄是別的帳戶建立的，或者是一個連結，安裝程式會給它改名，再建立這個目錄。所以不能用目錄聯接（junction）把這些目錄移到別的磁碟。
