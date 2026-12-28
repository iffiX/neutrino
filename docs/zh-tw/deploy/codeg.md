---
title: "一鍵部署 Codeg"
description: "微子中樞一鍵部署 Codeg：一個網頁裡用 Claude Code、Codex、OpenCode，Windows、macOS、Linux 都能裝，手機上接著聊。"
---

# Codeg

Codeg 是 AI 程式設計工作台。你可以在同一個網頁裡使用 Claude Code、Codex、OpenCode 和 Gemini，並在另一台裝置上繼續對話。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.1" />

每個帳戶執行一個執行個體。如果你只使用 Claude Code，需要更簡單的頁面，可以改用 [CloudCLI](/zh-tw/deploy/cloudcli)。

## 支援的系統

| 系統    | 架構              | 開始支援的微子·中樞版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.5.1                   |
| Windows | amd64             | 0.5.1                   |
| macOS   | Apple 晶片、Intel | 0.5.1                   |

## 支援多帳戶

Codeg 以這個系統的預設帳戶執行，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 Codeg**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。

## 安裝

Codeg 不包含 AI 工具。開始之前，你要先用你的帳戶在這個系統上安裝要使用的工具，並登入一次。其中幾個工具有現成的模組，見 [Claude Code](/zh-tw/deploy/claude_code)、[Codex](/zh-tw/deploy/codex)、[OpenCode](/zh-tw/deploy/opencode) 和 [Gemini CLI](/zh-tw/deploy/gemini_cli)。

Codeg 直接使用 OpenCode 模組安裝的 OpenCode，你不用在 Codeg 裡再安裝或升級 OpenCode，兩邊的工作階段也是同一份。如果 Codeg 提示 OpenCode 版本太舊，那是舊版 Codeg 自己裝過的一份，在 Codeg 的設定裡升級它也可以，讀的還是同一份工作階段。

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Codeg** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_codeg_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Codeg 的卡片以紅框標示](/guide/zh/deploy_codeg_02_catalog.webp "勾選 Codeg")
   ![Codeg 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_codeg_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Codeg** 這一行，右邊會顯示它的分頁。按 **安裝**。

   ![模組清單，Codeg 這一行以紅框標示](/guide/zh/deploy_codeg_04_tab.webp "點選 Codeg")
   ![Codeg 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_codeg_05_install.webp "按 安裝")

1. 分頁會列出每一步。它先安裝 Codeg 伺服器端，再安裝內建的 Node.js。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_codeg_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_codeg_07_installed.webp "按 啟動")

1. 分頁變成 **執行中**，這時安裝完成。

   ![分頁顯示執行中](/guide/zh/deploy_codeg_17_running.webp)

## 使用

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

開啟用戶端，進入 **應用程式** 頁，找到 **Codeg (lab)** 這一行，括號裡是帳戶名稱。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_codeg_40_client_use.webp "按 使用")
![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_codeg_41_client_open.webp "按 開啟")

瀏覽器會直接進入工作區，你不用輸入密碼。如果看到 Codeg 的登入頁，回到用戶端再按一次 **開啟**。

第一次使用某個工具之前，你要先給它安裝轉接器。Codeg 透過轉接器和工具通訊。轉接器和你在帳戶裡安裝的工具是兩個不同的程式。

1. 工作區中間有一行紅字，提示這個工具的轉接器還沒有安裝。點選這行字，新的分頁會開啟 **设置**（設定）的 **智能体**（代理）頁面，左邊列出每個工具。

   ![工作區，紅字提示轉接器尚未安裝，以紅框標示](/guide/zh/deploy_codeg_20_workspace.webp "點紅字")
   ![設定頁的代理清單](/guide/zh/deploy_codeg_21_agents_settings.webp "代理頁面")

1. 按 **版本状态** 下面的 **安装**。轉接器從 npm 官方來源下載，通常不到一分鐘。如果設定頁只顯示 HTTP 502，重新整理一次頁面。

   ![代理的詳細資料，安裝按鈕以紅框標示](/guide/zh/deploy_codeg_22_agent_install.webp)

回到工作區，在輸入框上面選擇工具，填寫你要它做的事，按傳送按鈕。左邊的 **打开文件夹**（開啟資料夾）可以選擇你的專案。

使用完後回到用戶端按 **停止**。手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**。

![手機上的 Codeg 工作區](/guide/zh/deploy_codeg_60_phone.webp)

## 分享

Codeg 能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟。

1. 在面板左側欄點選 **服務**，找到 **Codeg (lab)** 這一行，按 **分享**。

   ![服務頁，Codeg (lab) 這一行的分享按鈕以紅框標示](/guide/zh/deploy_codeg_12_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。下面的黃色提示說明，對方會以這個帳戶的身分使用這個應用程式。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這條連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_codeg_13_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_codeg_14_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_codeg_15_share_link.webp "按 複製")

對方開啟連結後不用登入，直接進入工作區，和你使用同一個帳戶和 AI 額度。

![訪客的瀏覽器裡開啟了 Codeg 工作區](/guide/zh/deploy_codeg_16_visitor.webp)

## 注意

工作階段裡的工具以這個帳戶執行，能讀寫它的檔案，也能執行指令，對方同樣能做這些操作，所以連結只發給你信任的人。

每個開啟的工作階段佔用約 300 MB 記憶體，關閉頁面幾分鐘後釋放。

工具要連線 AI 服務才能使用。你可以在這個帳戶裡自己登入，也可以編輯這個帳戶，在 **AI 工具使用中樞閘道** 裡，開啟 **Claude Code** 和 **Codex** 這兩行，Codeg 裡這兩個工具的工作階段跟著它們使用 AI 閘道。Codeg 自己的 **模型供应商** 設定也寫入同樣的檔案，這兩行開啟時以它們為準。

工作區右下角可能提示有新版本。版本由面板管理。如果要更換版本，到面板上按 **更新**，Codeg 內部不能更換版本。

## 設定

除了啟用帳戶，下面的設定保持預設即可。

| 設定                                                    | 位置                    | 作用                                                                    |
| ------------------------------------------------------- | ----------------------- | ----------------------------------------------------------------------- |
| **啟用的帳戶**                                          | 分頁的 **配置**         | 每個勾選的帳戶執行一個執行個體                                          |
| **更新**、**安裝另一個版本…**                           | 分頁的狀態下面          | 更換版本，步驟見表格下方                                                |
| **AI 工具使用中樞閘道** 裡的 **Claude Code**、**Codex** | **可用帳戶** 的帳戶表單 | 讓 Claude Code 和 Codex 的工作階段使用 [AI 閘道](/zh-tw/hub/ai_gateway) |

如果要更換版本，先檢視分頁上的版本這一行，它顯示目前版本和發布者的最新版本。

1. 按 **安裝另一個版本…**。對話框裡新版本排在上面，標 **已測試** 的是測試過的版本，比它新的版本標 **未測試**，打勾的是目前安裝的版本。點選你要的版本。

   ![版本這一行，安裝另一個版本按鈕以紅框標示](/guide/zh/deploy_codeg_30_version_button.webp "按 安裝另一個版本")
   ![版本清單，一個版本以紅框標示](/guide/zh/deploy_codeg_31_version_dialog.webp "點版本")

1. 對話框關閉後，分頁開始切換版本。分頁恢復為 **執行中**，版本這一行顯示新的版本。

   ![分頁顯示安裝中，第一步是切換到版本](/guide/zh/deploy_codeg_32_version_switching.webp "切換中")
   ![版本這一行顯示新的版本，更新按鈕以紅框標示](/guide/zh/deploy_codeg_33_version_older.webp "切換完成")

如果你要回到測試過的版本，在對話框裡點選最上面的 **跟隨已測試的版本**。

## 解除安裝

在 **Codeg** 分頁上按 **解除安裝**。對話框說明每個帳戶的資料保留在哪個資料夾，資料庫、上傳的檔案和它安裝的工具都在那裡。確認後按 **解除安裝**。

![Codeg 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_codeg_50_uninstall.webp "按 解除安裝")
![解除安裝的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_codeg_51_uninstall_dialog.webp "確認")

如果你無法使用 Codeg，檢視[疑難排解](/zh-tw/reference/troubleshooting)。
