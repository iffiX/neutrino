---
title: "一鍵部署 Grok Build 桌面端"
description: "微子中樞一鍵安裝 xAI 的 Grok Build 桌面編輯器，原名 Cursor：Windows、macOS、Linux 都支援，每個帳戶都能從應用程式選單開啟。"
---

# Grok Build 桌面端

原名 Cursor 的 Grok Build 桌面端是 xAI 的桌面程式碼編輯器。微子·中樞為整個系統安裝一份，這個系統上的每個帳戶都能從應用程式選單開啟它。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Grok Build 桌面端是普通程式，沒有啟動和停止，只在你開啟它時執行。它的來源是外部來源，分頁上有 **無校驗值** 小標籤，因為 xAI 沒有公佈安裝檔案的檢查碼，見[應用程式的分類](/zh-tw/deploy/app_kinds#無校驗值)。它是 xAI 的專有軟體，使用時遵守 xAI 的條款。命令列裡的 Grok Build 是另一個模組，見 [Grok Build](/zh-tw/deploy/grok_build)。

## 支援的系統

| 系統                  | 架構              | 開始支援的微子·中樞版本 |
| --------------------- | ----------------- | ----------------------- |
| Linux                 | amd64、arm64      | 0.7.8                   |
| Windows               | amd64、arm64      | 0.7.8                   |
| macOS 12 或更新的版本 | Apple 晶片、Intel | 0.7.8                   |

Grok Build 桌面端只能裝在有桌面的系統上。沒有桌面的 Linux 伺服器上，它的卡片是灰色的。

## 安裝

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Grok Build 桌面端** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_grok_build_desktop_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Grok Build 桌面端的卡片以紅框標示](/guide/zh/deploy_grok_build_desktop_02_catalog.webp "勾選 Grok Build 桌面端")
   ![Grok Build 桌面端的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_grok_build_desktop_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Grok Build 桌面端** 這一行，右邊會顯示它的分頁。按 **安裝**，分頁會列出每一步。

   ![模組清單，Grok Build 桌面端這一行以紅框標示](/guide/zh/deploy_grok_build_desktop_04_tab.webp "點選 Grok Build 桌面端")
   ![Grok Build 桌面端分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_grok_build_desktop_05_install.webp "按 安裝")
   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_grok_build_desktop_06_installing.webp "安裝中")

1. 被控端從 xAI 下載安裝檔案：Linux 上是一個 AppImage，macOS 上是一個磁碟映像，Windows 上是一個安裝程式，由系統靜默安裝到 `C:\Program Files\cursor\`。安裝檔案有幾百 MB，通常幾分鐘內完成。分頁顯示 **可用**，這時安裝完成。Grok Build 桌面端是普通程式，分頁上沒有 **啟動** 和 **停止**。

   ![分頁顯示可用](/guide/zh/deploy_grok_build_desktop_07_installed.webp)

如果你在 Windows 上已經給整台電腦裝過 Grok Build，模組不再安裝自己的那一份，直接使用你裝的。這時版本鎖定在你裝的版本，自動更新也跳過它，解除安裝模組時保留你裝的那一份。只給一個帳戶裝的 Grok Build 不受影響，模組會在旁邊裝自己的一份。

## 使用

Grok Build 桌面端裝在被控端這個系統上，你在這台電腦前開啟它，不在電腦前時可以透過[遠端桌面](/zh-tw/deploy/remote_desktop)開啟。在 Linux 上，開啟系統的應用程式選單，找到 **Grok Build**；在 Windows 上，開啟開始選單，找到 **Grok Build**；在 macOS 上，開啟「應用程式」資料夾，開啟 **Grok Build**。

![Linux 的應用程式選單，Grok Build 以紅框標示](/guide/zh/deploy_grok_build_desktop_45_desktop_menu.webp "在應用程式選單裡找到 Grok Build")
![Grok Build 桌面端的視窗](/guide/zh/deploy_grok_build_desktop_46_desktop_window.webp "Grok Build 桌面端")

第一次開啟時，按視窗裡的提示登入你的 xAI 帳號。Grok Build 桌面端不經過微子·中樞的 AI 閘道，用的是你在它裡面登入的帳號。每個帳戶的設定和擴充套件存在它自己的 `~/.cursor` 裡。

## 分享

Grok Build 桌面端沒有網頁，不能用[應用程式分享](/zh-tw/share/web_share)產生連結。如果你要在瀏覽器裡寫程式碼並分享，可以安裝 [VSCodium](/zh-tw/deploy/vs_codium) 或 [OpenIDEA](/zh-tw/deploy/openidea)。

## 注意

Grok Build 桌面端帶有自己的更新程式，微子·中樞不關閉它。要換成面板上列出的版本，用 **安裝另一個版本…**。

## 設定

Grok Build 桌面端沒有要設定的帳戶和選項。

| 設定                          | 位置           | 作用                                                        |
| ----------------------------- | -------------- | ----------------------------------------------------------- |
| **更新**、**安裝另一個版本…** | 分頁的狀態下面 | 更換版本，步驟見[換版本](/zh-tw/deploy/on_a_machine#換版本) |

## 解除安裝

在 **Grok Build 桌面端** 分頁上按 **解除安裝**，再在對話框裡確認。對話框說明，每個帳戶在 `~/.cursor` 裡的設定和擴充套件都保留，專案也保留。

![解除安裝 Grok Build 桌面端的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_grok_build_desktop_14_uninstall_dialog.webp)

解除安裝會刪掉捷徑和模組的程式目錄。在 Windows 上，被控端還執行 Grok Build 內建的解除安裝程式。

如果出現錯誤，查看[疑難排解](/zh-tw/reference/troubleshooting)。
