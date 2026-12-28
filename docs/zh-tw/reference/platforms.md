---
description: "微子中樞的中樞、被控端和用戶端在 Linux、Windows、macOS 上都能裝，手機有 Android 和 iPhone 用戶端，這一頁列出每個應用程式支援的系統。"
---

# 支援的平台

微子·中樞全部是 64 位元，沒有 32 位版。Linux、Windows 和 macOS 上都能安裝中樞、被控端和用戶端，手機上只有用戶端。

## 中樞、被控端、用戶端

找到你的系統那一行，最後三列顯示要下載的安裝套件類型。

| 系統                                                           | 架構          | 中樞           | 被控端         | 用戶端                               |
| -------------------------------------------------------------- | ------------- | -------------- | -------------- | ------------------------------------ |
| Debian 12 及以上、Ubuntu 22.04 及以上、Raspberry Pi OS 64 位元 | x86-64、ARM64 | `.deb`         | `.deb`         | `.deb`                               |
| RHEL 9 系（AlmaLinux、Rocky）、Fedora                          | x86-64、ARM64 | `.rpm`         | `.rpm`         | `.rpm`                               |
| Arch、EndeavourOS、Manjaro                                     | x86-64        | `.pkg.tar.zst` | `.pkg.tar.zst` | `.pkg.tar.zst`                       |
| Windows 10 1809 及以上、Windows 11                             | x86-64        | `.msi`         | `.msi`         | `.msi`                               |
| macOS 13 及以上，Apple 晶片                                    | ARM64         | `.pkg`         | `.pkg`         | `.pkg`                               |
| macOS 13 及以上，Intel                                         | x86-64        | `.pkg`         | `.pkg`         | `.pkg`                               |
| Android 8.0 及以上                                             | arm64-v8a     | 沒有           | 沒有           | `.apk`                               |
| iOS 16 及以上                                                  | arm64         | 沒有           | 沒有           | `.ipa`，沒有簽名，你要自行簽名後安裝 |

Linux 套件要求的 glibc 最低是 2.34。RHEL 9 系要先啟用 EPEL，安裝腳本會自動啟用，Fedora 不用啟用。用戶端在 Linux 上需要桌面工作階段才能執行。

Windows 版只有 x86-64，因為 RustDesk 沒有 Windows 的 ARM64 版。

中樞設定完成時，同一個系統上也會安裝一個被控端，Arch 上也一樣。

上面這些檔案和 `SHA256SUMS` 都在同一個發布標籤下發布。

## 執行身分

中樞和被控端以管理員身分執行，用戶端以你自己的帳戶執行。

| 程式         | Linux        | macOS              | Windows      |
| ------------ | ------------ | ------------------ | ------------ |
| 中樞、被控端 | root         | root，LaunchDaemon | SYSTEM       |
| 用戶端       | 你自己的帳戶 | 你自己的帳戶       | 你自己的帳戶 |

被控端沒有視窗。手機上的用戶端就是 App 本身。

## 版本相容

0.7 的中樞接受 0.6 和 0.7 的被控端和用戶端。0.7 的用戶端也能連線 0.6 的中樞，這時效能測試只測量正在使用的通路。0.7 的被控端連線 0.6 的中樞時，中樞拒絕連線，你要先升級中樞。

0.5 和更早的被控端和用戶端連線 0.7 的中樞時，收不到任何回應，所以你要重新安裝，再用新連結加入，見[從 0.5 升級](/zh-tw/hub/upgrade)。

## 網路模式

伺服器模式三個系統都有，路由器和旁路閘道只在 Linux 上有。

| 模式                 | Linux | Windows | macOS |
| -------------------- | ----- | ------- | ----- |
| 伺服器               | 有    | 有      | 有    |
| 路由器（含單臂路由） | 有    | 沒有    | 沒有  |
| 旁路閘道             | 有    | 沒有    | 沒有  |

各模式支援的版本見[網路形態：伺服器、路由器、旁路閘道](/zh-tw/hub/network)。

## 應用程式

系統不能執行的應用程式，在 **新增模組** 對話框裡顯示為灰色。

| 應用程式          | Linux                        | Windows                  | macOS             | 其他要求                                                                   |
| ----------------- | ---------------------------- | ------------------------ | ----------------- | -------------------------------------------------------------------------- |
| 遠端桌面          | 有                           | 有                       | 有                | 被控端內建                                                                 |
| 檔案共用          | Debian、RHEL、Arch 三族      | 系統內建                 | 系統內建          | Linux 上系統的 Samba 4.15 及以上                                           |
| 終端機            | 有                           | 有                       | 有                | 被控端內建                                                                 |
| SSH 伺服器        | amd64、arm64                 | amd64                    | Apple 晶片、Intel | 被控端內建                                                                 |
| VS Code           | amd64、arm64                 | amd64                    | Apple 晶片、Intel | 你要先接受微軟的條款；桌面版要有桌面                                       |
| VSCodium          | amd64、arm64                 | amd64                    | Apple 晶片、Intel | 桌面版要有桌面                                                             |
| code-server       | amd64、arm64                 | 沒有                     | Apple 晶片、Intel | 從 0.7.8 起不再支援，不能新安裝                                            |
| Grok Build 桌面端 | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，要有桌面；macOS 12 及以上                                        |
| ZCode             | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，要有桌面；macOS 13 及以上                                        |
| OpenIDEA          | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 桌面版要有桌面；Windows 上從 OpenIDEA 0.1.63 開始                          |
| Gitea             | amd64、arm64                 | amd64                    | Apple 晶片、Intel | 在 Windows、macOS 上，你要自行安裝 git 2.0 及以上                          |
| CloudCLI          | amd64、arm64                 | amd64                    | Apple 晶片、Intel | 內建 Claude Code，推薦在 **AI 工具使用中樞閘道** 裡開啟 Claude Code 這一行 |
| Codeg             | amd64、arm64                 | amd64                    | Apple 晶片、Intel |                                                                            |
| DeepSeek Harness  | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | macOS 13.5 及以上                                                          |
| CodeBuddy Code    | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | macOS 13.5 及以上                                                          |
| Kimi Code         | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel |                                                                            |
| Hermes WebUI      | 能執行 **容器** 的系統都支援 | amd64                    | Apple 晶片、Intel | 需要 **容器**，建議記憶體 1 GiB                                            |
| Ayakaleaf         | 能執行 **容器** 的系統都支援 | amd64                    | Apple 晶片、Intel | 需要 **容器**，建議記憶體 3 GiB                                            |
| AstrBot           | 能執行 **容器** 的系統都支援 | amd64                    | Apple 晶片、Intel | 需要 **容器**，建議記憶體 1 GiB                                            |
| 思源筆記          | amd64、arm64                 | amd64                    | Apple 晶片、Intel |                                                                            |
| Claude Code       | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行                                                   |
| Codex             | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行                                                   |
| OpenCode          | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行                                                   |
| Grok Build        | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行；macOS 13.5 及以上                                |
| MiniMax Code      | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行；macOS 13.5 及以上                                |
| Qoder CLI         | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行；macOS 13.5 及以上                                |
| Copilot CLI       | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行                                                   |
| Gemini CLI        | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行；macOS 13.5 及以上                                |
| pi                | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行                                                   |
| Antigravity CLI   | amd64、arm64                 | amd64、arm64             | Apple 晶片、Intel | 普通程式，在終端機裡執行                                                   |
| Ollama            | amd64、arm64                 | amd64                    | Apple 晶片、Intel | Linux 上自動安裝系統的 zstd；macOS 14 及以上                               |
| ComfyUI           | amd64、arm64                 | amd64                    | Apple 晶片        | macOS 14 及以上                                                            |
| 容器              | Debian、RHEL、Arch 三族      | amd64，組建 19041 及以上 | 13 及以上         | Linux 上系統的 Podman 3.4 及以上                                           |

不屬於這三族的 Linux，比如 Alpine，沒有容器，所以也不能執行 Hermes WebUI、Ayakaleaf 和 AstrBot。

Windows 上的容器只在組建 26100 上實測過，19041 是安裝套件接受的最低版本。

**AI 工具使用中樞閘道** 使用 cc-switch，支援 Linux 和 Windows 的 amd64、arm64，以及 macOS 的 Apple 晶片和 Intel。
