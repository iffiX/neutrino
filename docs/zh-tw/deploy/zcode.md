---
title: "一鍵部署 ZCode"
description: "微子中樞一鍵安裝智譜 Z.ai 的桌面程式設計代理 ZCode：Windows、macOS、Linux 都支援，每個帳戶都能開啟，模型走中樞的 AI 閘道。"
---

# ZCode

ZCode 是智譜 Z.ai 發布的桌面程式設計代理，你在它的視窗裡和 AI 對話，讓它讀寫程式碼、執行指令。微子·中樞為整個系統安裝一份，這個系統上的每個帳戶都能從應用程式選單開啟它。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

ZCode 是普通程式，沒有啟動和停止，只在你開啟它時執行。它的來源是外部來源，安裝檔案來自 Z.ai 的下載伺服器，見[應用程式的分類](/zh-tw/deploy/app_kinds)。它是 Z.ai 的專有軟體，使用時遵守 Z.ai 的條款。

## 支援的系統

| 系統                  | 架構              | 開始支援的微子·中樞版本 |
| --------------------- | ----------------- | ----------------------- |
| Linux                 | amd64、arm64      | 0.7.8                   |
| Windows               | amd64、arm64      | 0.7.8                   |
| macOS 13 或更新的版本 | Apple 晶片、Intel | 0.7.8                   |

ZCode 只能裝在有桌面的系統上。沒有桌面的 Linux 伺服器上，它的卡片是灰色的。

## 安裝

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **ZCode** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_zcode_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，ZCode 的卡片以紅框標示](/guide/zh/deploy_zcode_02_catalog.webp "勾選 ZCode")
   ![ZCode 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_zcode_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **ZCode** 這一行，右邊會顯示它的分頁。按 **安裝**，分頁會列出每一步。

   ![模組清單，ZCode 這一行以紅框標示](/guide/zh/deploy_zcode_04_tab.webp "點選 ZCode")
   ![ZCode 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_zcode_05_install.webp "按 安裝")
   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_zcode_06_installing.webp "安裝中")

1. 被控端從 Z.ai 下載安裝檔案：Linux 上是一個 AppImage，macOS 上是一個磁碟映像檔，Windows 上是一個安裝程式。被控端只從裡面取出程式，複製到模組的程式目錄，安裝程式本身不執行。分頁顯示 **可用**，這時安裝完成。ZCode 是普通程式，分頁上沒有 **啟動** 和 **停止**。

   ![分頁顯示可用](/guide/zh/deploy_zcode_07_installed.webp)

## 使用

ZCode 裝在被控端這個系統上，你在這台電腦前開啟它，不在電腦前時可以透過[遠端桌面](/zh-tw/deploy/remote_desktop)開啟。在 Linux 上，開啟系統的應用程式選單，找到 **ZCode**；在 Windows 上，開啟開始選單，找到 **ZCode**；在 macOS 上，開啟「應用程式」資料夾，開啟 **ZCode**。

![Linux 的應用程式選單，ZCode 以紅框標示](/guide/zh/deploy_zcode_45_desktop_menu.webp "在應用程式選單裡找到 ZCode")
![ZCode 的視窗](/guide/zh/deploy_zcode_46_desktop_window.webp "ZCode")

要讓 ZCode 用中樞的模型，在面板的 **可用帳戶** 裡開啟這個帳戶的表單，在 **AI 工具使用中樞閘道** 裡開啟 **ZCode** 這一行，再按 **儲存**。這個帳戶開啟的 ZCode 就使用 [AI 閘道](/zh-tw/hub/ai_gateway) 裡的模型，不用在 ZCode 裡另外填金鑰。

![帳戶表單，AI 工具使用中樞閘道裡的 ZCode 一行以紅框標示](/guide/zh/deploy_zcode_47_gateway.webp "開啟 ZCode 這一行")

每個帳戶的設定和工作階段存在它自己的 `~/.zcode` 裡。

## 分享

ZCode 沒有網頁，不能用[應用程式分享](/zh-tw/share/web_share)產生連結。如果你要在瀏覽器裡使用程式設計代理並分享，可以安裝 [OpenIDEA](/zh-tw/deploy/openidea)、[CloudCLI](/zh-tw/deploy/cloudcli) 或 [Codeg](/zh-tw/deploy/codeg)。

## 注意

ZCode 能在這個帳戶裡執行指令、讀寫檔案，和你自己在終端機裡操作一樣。

ZCode 帶有自己的更新程式，微子·中樞不關閉它。要換成面板上列出的版本，用 **安裝另一個版本…**。

## 設定

ZCode 的分頁上沒有要設定的帳戶和選項，下面兩項在別的地方設定。

| 設定                          | 位置                    | 作用                                                                            |
| ----------------------------- | ----------------------- | ------------------------------------------------------------------------------- |
| **更新**、**安裝另一個版本…** | 分頁的狀態下面          | 更換版本，步驟見[換版本](/zh-tw/deploy/on_a_machine#換版本)                     |
| **AI 工具使用中樞閘道**       | **可用帳戶** 的帳戶表單 | 開啟 **ZCode** 這一行，這個帳戶的 ZCode 就使用 [AI 閘道](/zh-tw/hub/ai_gateway) |

## 解除安裝

在 **ZCode** 分頁上按 **解除安裝**，再在對話框裡確認。對話框說明，每個帳戶在 `~/.zcode` 裡的設定和工作階段都保留。

![解除安裝 ZCode 的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_zcode_14_uninstall_dialog.webp)

解除安裝會刪掉捷徑和模組的程式目錄。

如果出現錯誤，檢視[疑難排解](/zh-tw/reference/troubleshooting)。
