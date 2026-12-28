---
description: "微子中樞為 Windows、macOS、Linux、Android 和 iPhone 都提供用戶端，安裝後掃描 QR 碼加入，就能開啟家裡電腦上的應用程式和檔案。"
---

# 安裝用戶端

你要在手機或電腦上安裝用戶端，才能使用系統上的應用程式和檔案。

手機上的用戶端是一個 App，名稱是 **微子**。電腦上的用戶端是一個視窗程式，名稱是 **Neutrino Client**。你要在每台需要使用的裝置上分別安裝。安裝後，你還要把裝置加入中樞，見[加入中樞](/zh-tw/access/join)。

## 支援的系統

| 裝置         | 系統要求                                                                                      | 開始支援的微子·中樞版本 |
| ------------ | --------------------------------------------------------------------------------------------- | ----------------------- |
| Linux 電腦   | 帶桌面的 Debian 12、Ubuntu 22.04、Fedora、RHEL 9、AlmaLinux 9，或更新的版本；Arch 系（amd64） | 0.2.0                   |
| Windows 電腦 | Windows 10 1809 或更新的版本，amd64                                                           | 0.2.0                   |
| Mac          | macOS 13 或更新的版本，Apple 晶片或 Intel                                                     | 0.2.0                   |
| Android      | Android 8.0 或更新的版本，64 位元 ARM                                                         | 0.5.0                   |
| iPhone       | iOS 16 或更新的版本                                                                           | 0.6.0                   |

## 在 Android 手機上安裝

用手機的相機或微信掃描 QR 碼，下載安裝。

![Android 用戶端下載頁的 QR 碼](/home/qr_app.svg)

## 在 iPhone 上安裝

App 不在 App Store，也不在 TestFlight。你要下載 `.ipa` 檔案，用自己的 Apple ID 簽名後安裝。步驟見 [iOS 應用程式](/zh-tw/access/ios)。

## 在電腦上安裝

1. 開啟終端機。在 Linux 上開啟「終端機」程式，在 macOS 上開啟「應用程式」裡「工具程式」下的「終端機」，在 Windows 上從開始選單搜尋 PowerShell 並開啟。下面的指令要用你平時的帳戶執行，不要用 root，前面也不要加 `sudo`。

1. 複製下面的指令，貼到終端機裡，再按 Enter 鍵。四個指令安裝的是同一個用戶端，腳本會從更快的站點下載。如果你在中國大陸，選擇 CNB 的指令，取腳本更快。

   ::: code-group

   ```bash [Linux、macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- client
   ```

   ```powershell [Windows]
   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) client
   ```

   ```bash [CNB Linux、macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh -s -- client
   ```

   ```powershell [CNB Windows]
   & ([scriptblock]::Create((irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1))) client
   ```

   :::

1. 腳本請求管理員權限時，授權一次。在 Linux 和 macOS 上，終端機會提示你輸入這台電腦的登入密碼，輸入時螢幕上不顯示字元，輸入後按 Enter 鍵。在 Windows 上會彈出授權框，選擇「是」。

1. 等待腳本執行結束。終端機最後顯示 `Installed`，下一行提示加入中樞，這時安裝完成。

   ```text
   neutrino-client_0.7.6_amd64.deb matches its SHA256SUMS line
   Installing neutrino-client_0.7.6_amd64.deb
   ...
   Installed neutrino-client_0.7.6_amd64.deb
   Next, join this computer to a hub: nclient hub join '<client link from the hub's Clients page>'
   ```

1. 開啟用戶端。在系統的應用程式選單或開始選單裡找到 **Neutrino Client**，也可以執行 `nclient gui`。視窗開啟後顯示 **中樞** 頁，上面顯示 **尚未加入任何中樞**，下面是貼上連結的輸入框。

   ![用戶端視窗，尚未加入任何中樞，輸入框以紅框標示](/guide/zh/access_install_client_02_empty.webp)

用戶端在系統匣裡有一個圖示。關閉視窗後用戶端繼續執行。如果要完全結束，在系統匣選單裡按 **結束**。

## 不用腳本安裝

如果你不想執行腳本，可以從發布頁下載。檔名以 `neutrino-client` 開頭，副檔名是 `.deb`、`.rpm`、`.pkg.tar.zst`、`.pkg` 或 `.msi`，按你的系統選擇。

下載後，按你的系統安裝。

- **Debian 系：** 執行 `sudo apt install ./<file>`。
- **RHEL 系：** 執行 `sudo dnf install ./<file>`。
- **Arch 系：** 執行 `sudo pacman -U <file>`。
- **macOS 和 Windows：** 按兩下檔案。

## 升級

電腦和 Android 上的用戶端可以在 **設定** 頁自己更新，見[電腦用戶端的設定](/zh-tw/access/desktop#設定)。中樞升級後，用戶端這一行可能顯示 **版本太舊 · 更新用戶端**。這時在 **設定** 頁更新，或者重新執行上面的指令，也可以下載新的安裝套件，直接安裝在舊版本上。在 iPhone 上，把新的 `.ipa` 簽名後安裝。已加入的中樞都會保留，你不用重新加入。

從 0.5 升級時步驟不同，見[從 0.5 升級](/zh-tw/hub/upgrade)。
