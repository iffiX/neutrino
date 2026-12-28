---
title: "一鍵部署 AstrBot"
description: "微子中樞一鍵部署 AstrBot：Windows、macOS、Linux 都能裝，用中樞的 AI 模型在 QQ、微信、飛書、Telegram 裡自動回覆。"
---

# AstrBot

AstrBot 是把大型語言模型接進 QQ、微信、飛書這些聊天軟體的機器人平台，內建網頁管理台。機器人回覆訊息時，用的是中樞 AI 閘道裡的模型。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.2" />

AstrBot 在[容器](/zh-tw/deploy/containers)裡執行，每個系統只執行一個執行個體。所有開啟它的人看到的是同一套機器人、對話和外掛。

## 支援的系統

| 系統    | 架構              | 開始支援的微子·中樞版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.6.2                   |
| Windows | amd64             | 0.6.2                   |
| macOS   | Apple 晶片、Intel | 0.6.2                   |

## 安裝

AstrBot 跟隨預設帳戶表單裡的一個開關，它在 **AI 工具使用中樞閘道** 的 **其他應用程式** 下，名為 **AstrBot**。這個開關開啟時，機器人用的模型來自 AI 閘道。開始之前，你要先到 [AI 閘道](/zh-tw/hub/ai_gateway) 新增 API 金鑰或者訂閱帳號。這個開關在你按 **安裝** 之後才出現，安裝後在系統頁面編輯預設帳戶，開啟它，步驟見[加入了中樞的系統](/zh-tw/hub/ai_gateway#加入了中樞的系統)。

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **AstrBot** 卡片，卡片上顯示 **需要：容器**，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_astrbot_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，AstrBot 的卡片以紅框標示](/guide/zh/deploy_astrbot_02_catalog.webp "勾選 AstrBot")
   ![AstrBot 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_astrbot_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **AstrBot** 這一行，右邊會顯示它的分頁。按 **安裝**。如果容器還沒有安裝，會先彈出確認框，按 **是** 會一起安裝兩個模組。圖中的容器已經安裝，所以沒有彈出確認框。

   ![模組清單，AstrBot 這一行以紅框標示](/guide/zh/deploy_astrbot_04_tab.webp "點選 AstrBot")
   ![AstrBot 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_astrbot_05_install.webp "按 安裝")

1. 在 Windows 和 macOS 上第一次安裝時，接著會彈出 **執行設定**。確認 **CPU 數**、**記憶體（GiB）** 和 **磁碟上限（GiB）**，再按 **安裝**。在 Windows 上，如果要重新啟動，分頁上會出現 **立即重新啟動**，電腦重新啟動後會自動繼續安裝。詳細步驟見[依賴容器的應用程式](/zh-tw/deploy/on_a_machine#依賴容器的應用程式)。Linux 上沒有這個對話框。

   ![執行設定的對話框，安裝按鈕以紅框標示](/guide/zh/containers_run_settings.webp)

1. 分頁會列出每一步。它要拉取一個約 723 MB 的映像檔，需要幾分鐘。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_astrbot_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_astrbot_07_installed.webp "按 啟動")

1. 這一步會執行 **首次啟動**，通常一分鐘左右。分頁變成 **執行中**，這時安裝完成。

   ![分頁正在執行首次啟動這一步](/guide/zh/deploy_astrbot_08_first_start.webp "首次啟動")
   ![分頁顯示執行中](/guide/zh/deploy_astrbot_09_running.webp "執行中")

## 使用

### 開啟 AstrBot

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

1. 開啟用戶端，進入 **應用程式** 頁，找到 **AstrBot** 這一行。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

   ![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_astrbot_40_client_use.webp "按 使用")
   ![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_astrbot_41_client_open.webp "按 開啟")

1. 瀏覽器直接進入已登入的 AstrBot 管理台，不用輸入密碼。第一次開啟時會先彈出歡迎對話框，按底部的 **关闭**。機器人、外掛和人格都在這個頁面裡新增。預設帳戶的 **AstrBot** 這一行開啟時，AstrBot 已經接好 AI 閘道，預設使用閘道的[預設模型](/zh-tw/hub/ai_gateway#預設模型)。無論瀏覽器是什麼語言，管理台都顯示中文。如果要換成英文，按右上角的 **选项**，在 **语言** 裡選擇 **English**。

   ![瀏覽器裡的 AstrBot 管理台](/guide/zh/deploy_astrbot_24_main.webp)

使用完後回到用戶端按 **停止**。手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**。機器人一直在系統上執行，不受用戶端的 **停止** 影響。

### 能接的聊天平台

下面這些平台由 AstrBot 主動連線平台的伺服器，訊息從這條連線收發，所以可以接：

| 平台                  | 連線方式                     |
| --------------------- | ---------------------------- |
| QQ 官方機器人         | WebSocket                    |
| 個人微信              | 騰訊官方的 iLink，掃描 QR 碼 |
| 企業微信智慧機器人    | 長連線                       |
| 飛書、Lark            | 長連線                       |
| 釘釘                  | Stream                       |
| Telegram              | 長輪詢                       |
| Discord               | Gateway                      |
| Slack                 | Socket Mode                  |
| Misskey、KOOK、Satori | WebSocket                    |
| Mattermost            | WebSocket，訊息按鈕不能用    |

下面這些平台用 Webhook 方式收發訊息：平台的伺服器把每條訊息發到你提供的一個公開 HTTPS 網址。中樞不給 AstrBot 提供公開網址，所以這些平台接不了。個人微信能接，微信公眾號接不了：

| 平台                                            | 原因              |
| ----------------------------------------------- | ----------------- |
| 微信公眾號                                      | 只有 Webhook 方式 |
| 企業微信應用程式、微信客服                      | 只有 Webhook 方式 |
| QQ 官方機器人的 Webhook 方式                    | 要公網回呼網址    |
| LINE                                            | 只有 Webhook 方式 |
| 飛書、企業微信智慧機器人、Slack 的 Webhook 方式 | 要公網回呼網址    |

### 連線 NapCat

AstrBot 不帶 NapCat。如果你在同一個系統上自己安裝了 NapCat，開啟 NapCat 的 OneBot v11 設定，填寫 `127.0.0.1:6199`。這是 AstrBot 的預設連接埠。在 AstrBot 裡新增 OneBot v11 機器人後，它馬上開始接受 NapCat 的連線，不用重新啟動。

這個連接埠只在本機開啟，別的電腦和用戶端都連不到。

## 分享

AstrBot 能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟。

1. 在面板左側欄點選 **服務**，找到 **AstrBot** 這一行，按 **分享**。

   ![服務頁，AstrBot 這一行的分享按鈕以紅框標示](/guide/zh/deploy_astrbot_20_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這條連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_astrbot_21_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_astrbot_22_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_astrbot_23_share_link.webp "按 複製")

對話框裡的黃色提示說明，訪客會以 astrbot 的身分使用這個應用程式，astrbot 是 AstrBot 管理台唯一的帳戶。對方開啟連結後不用登入，直接進入管理台，能修改你的機器人、外掛和對話，直到分享撤銷或者到期。

## 注意

所有開啟 AstrBot 的人共用同一套機器人、對話和外掛，用的也是你的 AI 額度。

AstrBot 管理台裡有幾項設定由中樞負責，在頁面裡修改會失敗：密碼和使用者名稱、兩步驟驗證、SSL、連接埠和監聽位址。AstrBot 自己的更新按鈕也不能用，換版本見下面的「設定」一節。

在 AstrBot 裡登出，或者登入過了 7 天，頁面會顯示 AstrBot 的登入框，這個登入框無法登入。回到用戶端重新按 **開啟** 即可。

如果這個系統上已經有其他程式佔用了 `127.0.0.1:6199`，AstrBot 無法啟動。

它閒置時約佔 300 到 400 MB 記憶體，映像檔約佔 2.0 GB 磁碟，外掛越多，資料越大。在 Windows 和 macOS 上，所有容器應用程式共用一台虛擬機器的記憶體，這個應用程式需要 1 GiB。

容器停止後，AstrBot 也顯示 **已停止**。容器再次啟動後，它也恢復執行。

## 設定

它沒有 **配置** 按鈕，分頁裡只有狀態、日誌和操作按鈕。機器人、外掛和模型都在 AstrBot 的管理台裡設定。

AstrBot 的預設模型跟著 AI 閘道的預設模型變。中樞還把這個模型的[上下文長度](/zh-tw/hub/ai_gateway#上下文長度)寫進 AstrBot，對話超過這個長度時，AstrBot 會壓縮對話。中樞新增的模型名稱以 `neutrino_gateway/` 開頭。如果你在 AstrBot 裡把預設模型換成了別的模型，中樞不再改預設模型。要重新跟著 AI 閘道變，把預設模型選回中樞新增的那一個。

關掉預設帳戶的 **AstrBot** 這一行時，中樞從 AstrBot 裡刪除它新增的提供者。如果預設模型是中樞新增的模型，預設模型也會清空。你自己新增的提供者和你選的預設模型都保留。再開啟這一行，中樞重新新增。

在 AstrBot 裡給 AI 閘道這個來源新增模型時，取得模型清單的按鈕會顯示錯誤，直接填寫模型名稱即可。名稱就是 AI 閘道裡顯示的模型名稱。

| 設定                          | 位置           | 作用                                                        |
| ----------------------------- | -------------- | ----------------------------------------------------------- |
| **更新**、**安裝另一個版本…** | 分頁的狀態下面 | 更換版本，步驟見[換版本](/zh-tw/deploy/on_a_machine#換版本) |

AstrBot 只能升級，因為它第一次啟動新版本時會遷移資料，舊版本讀不了遷移過的資料。**安裝另一個版本…** 的清單裡，比目前版本舊的版本是灰色的，不能選。換版本時，機器人、外掛和設定都保留。

## 解除安裝

在 **AstrBot** 分頁上按 **解除安裝**。對話框裡的紅字提示，機器人、對話、外掛和設定都會刪除，無法恢復。你要先在 AstrBot 管理台裡備份需要保留的內容，確認後再按紅色的 **解除安裝**。

![AstrBot 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_astrbot_50_uninstall.webp "按 解除安裝")
![解除安裝的對話框，紅字提示資料會刪除](/guide/zh/deploy_astrbot_51_uninstall_dialog.webp "確認")

AstrBot 的映像檔在沒有別的容器使用時一起刪除。解除安裝 AstrBot 時，容器模組不會一起解除安裝。

如果 AstrBot 無法啟動，檢視[疑難排解](/zh-tw/reference/troubleshooting)。
