---
title: "一鍵部署 Hermes WebUI"
description: "微子中樞一鍵部署 Hermes WebUI：Windows、macOS、Linux 都能裝，帶記憶和技能的 AI 助手，手機隨時開啟，發個連結就能分享。"
---

# Hermes WebUI

Hermes WebUI 是 AI 助手 Hermes Agent 的網頁介面。Hermes Agent 支援記憶和技能，你可以在手機上隨時開啟它。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Hermes WebUI 執行在[容器](/zh-tw/deploy/containers)裡，每個系統只執行一個執行個體，所有使用它的人共用同一份對話。

## 支援的系統

| 系統    | 架構              | 開始支援的微子·中樞版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.6.0                   |
| Windows | amd64             | 0.6.0                   |
| macOS   | Apple 晶片、Intel | 0.6.0                   |

## 安裝

Hermes WebUI 跟隨預設帳戶表單裡的一個開關，它在 **AI 工具使用中樞閘道** 的 **其他應用程式** 下，名為 **Hermes WebUI**。這個開關開啟時，它的模型都來自 AI 閘道。開始之前，你要先到 [AI 閘道](/zh-tw/hub/ai_gateway) 新增 API 金鑰或者訂閱帳號。這個開關在你按 **安裝** 之後才出現，安裝後在系統頁面編輯預設帳戶，開啟它，步驟見[加入了中樞的系統](/zh-tw/hub/ai_gateway#加入了中樞的系統)。

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Hermes WebUI** 卡片，卡片上顯示 **需要：容器**，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_hermes_webui_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Hermes WebUI 的卡片以紅框標示](/guide/zh/deploy_hermes_webui_02_catalog.webp "勾選 Hermes WebUI")
   ![Hermes WebUI 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_hermes_webui_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Hermes WebUI** 這一行，右邊會顯示它的分頁。按 **安裝**。如果容器還沒有安裝，會先彈出確認框，按 **是** 會一起安裝兩個模組。圖中的容器已經安裝，所以沒有彈出確認框。

   ![模組清單，Hermes WebUI 這一行以紅框標示](/guide/zh/deploy_hermes_webui_04_tab.webp "點選 Hermes WebUI")
   ![Hermes WebUI 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_hermes_webui_05_install.webp "按 安裝")

1. 在 Windows 和 macOS 上第一次安裝時，接著會彈出 **執行設定**。確認 **CPU 數**、**記憶體（GiB）** 和 **磁碟上限（GiB）**，再按 **安裝**，詳細步驟見[依賴容器的應用程式](/zh-tw/deploy/on_a_machine#依賴容器的應用程式)。Linux 上沒有這個對話框。

   ![執行設定的對話框，安裝按鈕以紅框標示](/guide/zh/containers_run_settings.webp)

1. 在 Windows 上，如果要重新啟動，這個分頁會顯示提示，旁邊有 **立即重新啟動**。按 **立即重新啟動**，電腦重新啟動後會自動繼續安裝。

   ![Hermes WebUI 分頁顯示 Windows 需要重新啟動，立即重新啟動按鈕以紅框標示](/guide/zh/deploy_hermes_webui_10_reboot.webp)

1. 分頁會列出每一步。它要拉取兩個映像檔，需要幾分鐘。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_hermes_webui_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_hermes_webui_07_installed.webp "按 啟動")

1. 這一步會執行 **首次啟動**，第一次需要幾分鐘。分頁變成 **執行中**，這時安裝完成。

   ![分頁正在執行首次啟動這一步](/guide/zh/deploy_hermes_webui_08_first_start.webp "首次啟動")
   ![分頁顯示執行中](/guide/zh/deploy_hermes_webui_09_running.webp "執行中")

## 使用

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

1. 開啟用戶端，進入 **應用程式** 頁，找到 **Hermes WebUI** 這一行。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

   ![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_hermes_webui_40_client_use.webp "按 使用")
   ![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_hermes_webui_41_client_open.webp "按 開啟")

1. 瀏覽器直接進入已登入的頁面。在下面的輸入框裡填寫你要問的內容，然後傳送。新對話使用 AI 閘道的[預設模型](/zh-tw/hub/ai_gateway#預設模型)。輸入框旁邊可以換模型，清單裡是 AI 閘道正在提供的模型。

   ![瀏覽器裡的 Hermes WebUI](/guide/zh/deploy_hermes_webui_24_visitor.webp)

使用完後回到用戶端按 **停止**。手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**。

## 分享

Hermes WebUI 能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟。

1. 在面板左側欄點選 **服務**，找到 **Hermes WebUI** 這一行，按 **分享**。

   ![服務頁，Hermes WebUI 這一行的分享按鈕以紅框標示](/guide/zh/deploy_hermes_webui_20_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這個連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_hermes_webui_21_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_hermes_webui_22_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_hermes_webui_23_share_link.webp "按 複製")

對話框裡的黃色提示顯示的帳戶是 hermeswebui，這是 Hermes WebUI 在容器裡使用的帳戶。對方開啟連結後不用登入，看到的就是上面的頁面。

## 注意

所有使用它的人共用一份對話、記憶和工作區。對方能看到你的對話，使用的也是你的 AI 額度。

Hermes 頁面裡自己產生的分享連結，只有登入過的瀏覽器才能開啟。

它佔用的磁碟空間如下：映像檔約 3.2 GB，快取約 2.4 GB。在 Windows 和 macOS 上，所有容器應用程式共用一台虛擬機器的記憶體，這個應用程式需要 1 GiB。

容器停止後，Hermes WebUI 也顯示 **已停止**。容器再次啟動後，它也恢復執行。

## 設定

它沒有 **配置** 按鈕，分頁裡只有狀態、日誌和操作按鈕。要換模型，在 Hermes 的頁面裡選擇。

關掉預設帳戶的 **Hermes WebUI** 這一行時，Hermes WebUI 不再使用 AI 閘道，你在頁面裡儲存的預設模型和其他設定都保留。再開啟這一行，它重新使用 AI 閘道。

Hermes 的頁面預設是深色的。如果你要換成淺色，按頁面左下角的齒輪，在 **外观** 的 **主题** 裡選擇 **Light**。

![外觀頁面，主題裡的 Light 以紅框標示](/guide/zh/deploy_hermes_webui_25_theme.webp)

它的版本是鎖定的，**安裝另一個版本…** 的對話框裡只有一個無法點選的版本。兩個映像檔是測試過的一對，會隨微子·中樞的新版本更新。

## 解除安裝

在 **Hermes WebUI** 分頁上按 **解除安裝**。對話框裡的紅字提示，對話、設定和工作區裡的檔案都會刪除，無法恢復。你要先把需要保留的內容複製出來，確認後再按紅色的 **解除安裝**。

![Hermes WebUI 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_hermes_webui_50_uninstall.webp "按 解除安裝")
![解除安裝的對話框，紅字提示資料會刪除](/guide/zh/deploy_hermes_webui_51_uninstall_dialog.webp "確認")

解除安裝 Hermes WebUI 時，容器不會一起解除安裝。

如果 Hermes WebUI 無法啟動，查看[疑難排解](/zh-tw/reference/troubleshooting)。
