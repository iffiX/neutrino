---
title: "一鍵部署 CodeBuddy Code"
description: "微子中樞一鍵部署 CodeBuddy Code：Windows、macOS、Linux 都能裝，瀏覽器裡用騰訊的程式設計代理，能接中樞 AI 閘道。"
---

# CodeBuddy Code

CodeBuddy Code 是騰訊的程式設計代理，你在瀏覽器裡或者終端機裡和它對話，它在這個系統上讀寫程式碼、執行指令。微子·中樞為每個啟用的帳戶安裝並執行一個 CodeBuddy Code 網頁，你從用戶端開啟它，也能在這個帳戶的終端機裡執行 `codebuddy`。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

它的來源是外部來源，種類是帳戶服務，見[應用程式的分類](/zh-tw/deploy/app_kinds)。CodeBuddy Code 使用騰訊自己的授權條款，授權條款的名稱寫在它的 README 裡。

CodeBuddy Code 的版本跟隨發布方。中樞每天讀取一次 npm 上的版本清單，分頁上的 **自動更新** 預設開啟，有新版本時中樞自動安裝它。中樞測試過的版本是 2.190.0，比它新的版本標 **未測試**。如果你要關閉自動更新，按一下 **自動更新**；你用 **安裝另一個版本…** 選擇一個版本時，自動更新也會關閉。

## 支援的系統

| 系統                    | 架構              | 開始支援的微子·中樞版本 |
| ----------------------- | ----------------- | ----------------------- |
| Linux                   | amd64、arm64      | 0.7.0                   |
| Windows                 | amd64、arm64      | 0.7.0                   |
| macOS 13.5 或更新的版本 | Apple 晶片、Intel | 0.7.0                   |

## 支援多帳戶

CodeBuddy Code 以這個系統的預設帳戶執行，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 CodeBuddy Code**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。每個帳戶自己有一份 CodeBuddy Code，也有自己的 **CodeBuddy Code** 行，要分別開啟。

## 安裝

CodeBuddy Code 要連線模型才能工作。建議的做法是先在中樞的 AI 頁新增 API 金鑰或訂閱，見 [AI 閘道](/zh-tw/hub/ai_gateway)，再為這個帳戶開啟 **CodeBuddy Code** 這一行。如果你不使用中樞的閘道，跳過第一組步驟，以後在它的網頁裡登入你的 CodeBuddy 帳號。

### 接入 AI 閘道

閘道還沒有可用的模型時，這一行的開關無法開啟。開啟或關閉這一行時，中樞會重新啟動這個帳戶的 CodeBuddy Code 服務，網頁上正在進行的對話會中斷。

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。在 **可用帳戶** 裡，按你要使用的帳戶那一行的 **編輯**，圖裡的帳戶是 lab。

   ![系統頁面的可用帳戶，lab 這一行的編輯按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_01_account_edit.webp)

1. 帳戶表單裡有 **AI 工具使用中樞閘道** 區域。如果它上方顯示分頁，先選 **Coding agent**。清單一次顯示八行，向下捲動到 **CodeBuddy Code** 這一行，開啟它的開關。開關右邊會出現模型選擇框，第一項 **閘道預設** 使用中樞的預設模型，你也可以選擇一個具體的模型。

   ![Coding agent 清單，CodeBuddy Code 這一行的開關以紅框標示](/guide/zh/deploy_codebuddy_code_02_coding_agent_row.webp "開啟 CodeBuddy Code 這一行")
   ![CodeBuddy Code 這一行的模型選擇框展開，一個模型以紅框標示](/guide/zh/deploy_codebuddy_code_03_model.webp "選擇模型")

1. 按表單右下角的 **儲存**。這個帳戶那一行顯示 **使用中樞的 AI 閘道** 時，設定生效。

   ![lab 這一行顯示使用中樞的 AI 閘道](/guide/zh/deploy_codebuddy_code_04_saved.webp)

### 部署模組

1. 在同一個系統頁面的 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **CodeBuddy Code** 卡片，它在 **AI agent** 分類裡。卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_10_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，CodeBuddy Code 的卡片以紅框標示](/guide/zh/deploy_codebuddy_code_11_catalog.webp "勾選 CodeBuddy Code")
   ![CodeBuddy Code 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_12_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **CodeBuddy Code** 這一行，右邊會顯示它的分頁。按 **安裝**。

   ![模組清單，CodeBuddy Code 這一行以紅框標示](/guide/zh/deploy_codebuddy_code_13_tab.webp "點選 CodeBuddy Code")
   ![CodeBuddy Code 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_14_install.webp "按 安裝")

1. 分頁會列出每一步：安裝內建的 Node.js，再檢查安裝結果。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_codebuddy_code_15_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_16_installed.webp "按 啟動")

1. 第一次啟動時，被控端先用 npm 為每個啟用的帳戶安裝 CodeBuddy Code，再設定帳戶並啟動。分頁依次顯示 **啟動中** 和 **安裝中**，最後變成 **執行中**，這時安裝完成。npm 這一步在 Linux 上約 43 秒，Windows 上開著 Microsoft Defender 時約 7 分鐘。

   ![分頁顯示執行中](/guide/zh/deploy_codebuddy_code_17_running.webp)

如果 npm 這一步失敗，分頁會顯示原因，比如某個位址無法連線。網路恢復後，再按一次 **啟動** 就會重試。其他情況檢視[疑難排解](/zh-tw/reference/troubleshooting)。

## 使用

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

開啟用戶端，進入 **應用程式** 頁，找到 **CodeBuddy Code (lab)** 這一行，括號裡是帳戶名稱。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_20_client_use.webp "按 使用")
![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_21_client_open.webp "按 開啟")

瀏覽器會開啟 CodeBuddy Code 的網頁，你不用輸入網頁的密碼。這個帳戶的 **CodeBuddy Code** 行開啟時，網頁直接進入對話，使用中樞的模型，不用登入 CodeBuddy 帳號，預設模型是你在這一行選擇的模型。這一行關閉時，網頁先顯示 CodeBuddy Code 的登入頁。如果你自己在 `settings.json` 裡設定過模型，CodeBuddy Code 使用你設定的模型。

![CodeBuddy Code 的對話頁，輸入框以紅框標示](/guide/zh/deploy_codebuddy_code_22_page.webp "在輸入框裡寫下要做的事")

在輸入框裡寫下你要它做的事，按傳送。它以這個帳戶執行，讀寫的是這個帳戶的檔案。

![CodeBuddy Code 回答了第一個問題](/guide/zh/deploy_codebuddy_code_23_answer.webp "開始對話")

你也可以在終端機裡使用 CodeBuddy Code。開啟這個帳戶的一個新終端機，執行 `codebuddy`。安裝之前已經開啟的終端機還是原來的 PATH，找不到模組安裝的 `codebuddy`。終端機可以在這個系統上直接開啟，也可以從用戶端開啟，見[終端機](/zh-tw/deploy/terminal)。

第一次在一個資料夾裡執行時，CodeBuddy Code 先顯示是否信任這個資料夾的提示。選擇 **Trust folder only**，按 Enter 鍵；按 Esc 會結束。

![終端機裡執行 codebuddy，顯示是否信任這個資料夾的提示](/guide/zh/deploy_codebuddy_code_25_terminal.webp)

網頁和 `codebuddy` 指令共用 `~/.codebuddy` 資料夾，設定和工作階段都是同一份。

使用完後回到用戶端按 **停止**。手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**。

## 分享

CodeBuddy Code 能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟。

1. 在面板左側欄點選 **服務**，找到 **CodeBuddy Code (lab)** 這一行，按 **分享**。

   ![服務頁，CodeBuddy Code (lab) 這一行的分享按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_30_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。下面的黃色提示說明，對方會以這個帳戶的身分使用這個應用程式。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這條連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_codebuddy_code_31_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_32_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_codebuddy_code_33_share_link.webp "按 複製")

對方開啟連結後不用登入，和你使用同一個帳戶、同一份工作階段和同樣的模型額度。

## 注意

工作階段裡的程式設計代理以這個帳戶執行，能讀寫它的檔案，也能執行指令，對方同樣能做這些操作，所以連結只發給你信任的人。

開啟或關閉帳戶表單裡的 **CodeBuddy Code** 行，會重新啟動這個帳戶的 CodeBuddy Code 服務，網頁上正在進行的對話會中斷。改這一行之前，先等對話結束。

模組安裝的 CodeBuddy Code 關閉了它自己的自動更新，版本由中樞管理。

每個帳戶的安裝約佔 542 MB 磁碟。

在 Windows 上，如果另一份 CodeBuddy Code 在系統 PATH 裡，這個帳戶的終端機執行的是那一份，因為 Windows 先找系統 PATH，再找使用者 PATH。如果你要使用模組安裝的 `codebuddy`，先解除安裝那一份，或者把它的目錄從系統 PATH 裡刪除。

## 設定

除了啟用帳戶和 **CodeBuddy Code** 這一行，下面的設定保持預設即可。

| 設定                  | 位置                                      | 作用                                                                                                                                                  |
| --------------------- | ----------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **啟用的帳戶**        | 分頁的 **配置**                           | 每個勾選的帳戶安裝一份 CodeBuddy Code，執行一個執行個體，`codebuddy` 也排到這個帳戶的 PATH 最前面                                                     |
| **CodeBuddy Code** 行 | 帳戶表單的 **AI 工具使用中樞閘道**        | 開啟時，中樞在這個帳戶的 `~/.codebuddy/models.json` 裡新增中樞的模型，你自己的模型都保留。關閉時，`models.json` 和 `settings.json` 恢復成開啟前的內容 |
| **自動更新**          | 分頁上版本一行的 **安裝另一個版本…** 後面 | 預設開啟，發布方有新版本時，中樞自動安裝它                                                                                                            |

被控端怎樣把 `codebuddy` 排到 PATH 最前面，見 [Claude Code](/zh-tw/deploy/claude_code#設定) 的設定一節。

## 解除安裝

在 **CodeBuddy Code** 分頁上按 **解除安裝**。對話框寫明：每個帳戶在 `~/.codebuddy` 裡的設定和工作階段都保留，下面這個資料夾裡它的 CodeBuddy Code 也保留：

```text
~/.local/share/neutrino/agent/codebuddy_code/
```

確認後按 **解除安裝**。

![CodeBuddy Code 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_40_uninstall.webp "按 解除安裝")
![解除安裝的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_codebuddy_code_41_uninstall_dialog.webp "確認")

解除安裝時，被控端刪除每個執行個體和內建的 Node.js，並從每個啟用帳戶的 PATH 裡去掉 `codebuddy`。解除安裝不改變帳戶表單裡的 **CodeBuddy Code** 行。如果不再需要中樞的閘道，關閉這一行，`~/.codebuddy` 裡的這兩個檔案就會恢復原樣。
