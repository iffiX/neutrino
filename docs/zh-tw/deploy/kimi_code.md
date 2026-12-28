---
title: "一鍵部署 Kimi Code"
description: "微子中樞一鍵部署 Kimi Code：Windows、macOS、Linux 都能裝，每個帳戶一個網頁，手機和筆電隨時開啟，能用中樞 AI 閘道的模型。"
---

# Kimi Code

Kimi Code 是 Moonshot AI 的開源程式設計代理，你在瀏覽器裡或者終端機裡指派任務給它佈置任務，它在這個系統上讀寫程式碼、執行指令。微子·中樞為每個啟用的帳戶執行一個 Kimi Code 網頁，你從用戶端開啟它，也能在這個帳戶的終端機裡執行 `kimi`。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

它的來源是外部來源，種類是帳戶服務，見[應用程式的分類](/zh-tw/deploy/app_kinds)。Kimi Code 以 MIT 授權條款發布。

Kimi Code 的版本跟隨發布方。中樞每天讀取一次發布方的版本清單，分頁上的 **自動更新** 預設開啟，有新版本時中樞自動安裝它。中樞測試過的版本是 2.9.1，比它新的版本標 **未測試**。如果你要關閉自動更新，按一下 **自動更新**；你用 **安裝另一個版本…** 選擇一個版本時，自動更新也會關閉。

## 支援的系統

| 系統    | 架構              | 開始支援的微子·中樞版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.7.0                   |
| Windows | amd64、arm64      | 0.7.0                   |
| macOS   | Apple 晶片、Intel | 0.7.0                   |

## 支援多帳戶

Kimi Code 以這個系統的預設帳戶執行，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 Kimi Code**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。每個帳戶的 **Kimi Code** 行要分別開啟，才會使用中樞的 AI 閘道。

## 安裝

Kimi Code 要連線模型才能工作。推薦的做法是先在中樞的 AI 頁新增 API 金鑰或訂閱，見 [AI 閘道](/zh-tw/hub/ai_gateway)，再為這個帳戶開啟 **Kimi Code** 這一行。如果你不使用中樞的閘道，跳過第一組步驟，以後在 Kimi Code 裡登入 Kimi 帳號或者填寫金鑰。

### 接入 AI 閘道

閘道還沒有可用的模型時，這一行的開關無法開啟。

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。在 **可用帳戶** 裡，按你要使用的帳戶那一行的 **編輯**，圖裡的帳戶是 lab。

   ![系統頁面的可用帳戶，lab 這一行的編輯按鈕以紅框標示](/guide/zh/deploy_kimi_code_01_account_edit.webp)

1. 帳戶表單裡有 **AI 工具使用中樞閘道** 區域。如果它上方顯示分頁，先選 **Coding agent**。清單一次顯示八行，向下捲動到 **Kimi Code** 這一行，開啟它的開關。開關右邊會出現模型選擇框，第一項 **閘道預設** 使用中樞的預設模型，你也可以選擇一個具體的模型。

   ![Coding agent 清單，Kimi Code 這一行的開關以紅框標示](/guide/zh/deploy_kimi_code_02_coding_agent_row.webp "開啟 Kimi Code 這一行")
   ![Kimi Code 這一行的模型選擇框展開，一個模型以紅框標示](/guide/zh/deploy_kimi_code_03_model.webp "選擇模型")

1. 按表單右下角的 **儲存**。這個帳戶那一行顯示 **使用中樞的 AI 閘道** 時，設定生效。

   ![lab 這一行顯示使用中樞的 AI 閘道](/guide/zh/deploy_kimi_code_04_saved.webp)

### 部署模組

1. 在同一個系統頁面的 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Kimi Code** 卡片，它在 **AI agent** 分類裡。卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_kimi_code_10_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Kimi Code 的卡片以紅框標示](/guide/zh/deploy_kimi_code_11_catalog.webp "勾選 Kimi Code")
   ![Kimi Code 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_kimi_code_12_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Kimi Code** 這一行，右邊會顯示它的分頁。按 **安裝**。

   ![模組清單，Kimi Code 這一行以紅框標示](/guide/zh/deploy_kimi_code_13_tab.webp "點選 Kimi Code")
   ![Kimi Code 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_kimi_code_14_install.webp "按 安裝")

1. 分頁會列出每一步。被控端下載 Kimi Code 的套件，linux-x64 的套件約 62 MiB，解壓縮後約 196 MB，每個系統只解壓縮一份。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_kimi_code_15_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_kimi_code_16_installed.webp "按 啟動")

1. 被控端先設定每個啟用的帳戶，再啟動它的執行個體。某個版本第一次啟動時，Kimi Code 要解壓縮約 34 MB 的網頁檔案，放在帳戶的 `~/.cache/kimi-code` 裡，在 Linux 上約 11 秒。分頁變成 **執行中** 時，安裝完成。版本一行顯示已安裝的版本。**自動更新** 開啟時，這是發布方最新的版本。

   ![分頁顯示執行中](/guide/zh/deploy_kimi_code_17_running.webp)

如果下載失敗，分頁會顯示原因，比如某個位址無法連線。網路恢復後，再按一次 **安裝** 就會重試。其他情況查看[疑難排解](/zh-tw/reference/troubleshooting)。

## 使用

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

開啟用戶端，進入 **應用程式** 頁，找到 **Kimi Code (lab)** 這一行，括號裡是帳戶名。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_kimi_code_20_client_use.webp "按 使用")
![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_kimi_code_21_client_open.webp "按 開啟")

瀏覽器會開啟 Kimi Code 的網頁，你不用輸入密碼。第一次開啟時，按下面的順序完成設定：

1. 在 **欢迎使用 Kimi Code** 這一步，選擇 **语言** 和 **外观**（**跟随系统**、**月之亮面** 或 **月之暗面**），再按 **继续**。你也可以按 **跳过**。
1. 在 **选择配置模型**（選擇設定模型）這一步，如果這個帳戶的 **Kimi Code** 行已經開啟，中樞的模型已經在 Kimi Code 裡，按 **跳过，稍后再说**。如果這一行關閉，選擇 **使用 kimi.com 账号登录**（使用 kimi.com 帳號登入）、**使用 kimi.ai 账号登录**（使用 kimi.ai 帳號登入）或 **添加自定义供应商**（新增自訂供應商）。
1. 傳送第一則訊息前，Kimi Code 顯示 **请先选择工作空间**（請先選擇工作區）資料夾作為工作區。按 **新建项目**（新增專案），**项目所在主机**（專案所在主機）選擇 **本机**，再填寫 **项目名称**（專案名稱）和 **项目目录**（專案目錄）。
1. Kimi Code 顯示 **信任此项目**（信任此專案）的提示，選擇 **A. 信任此项目**（A. 信任此專案）。

設定完成後，網頁顯示專案和輸入框，輸入框下面是目前使用的模型。在輸入框裡寫下你要它做的事，按傳送。它以這個帳戶執行，讀寫的是這個帳戶的檔案。瀏覽器會保留登入狀態 7 天，過期後在用戶端再按一次 **開啟**。

![Kimi Code 的網頁，輸入框以紅框標示](/guide/zh/deploy_kimi_code_22_page.webp "Kimi Code 的網頁")
![Kimi Code 回答了第一個問題](/guide/zh/deploy_kimi_code_23_answer.webp "開始對話")

你也可以在終端機裡使用 Kimi Code。開啟這個帳戶的一個新終端機，執行 `kimi`。安裝之前已經開啟的終端機還是原來的 PATH，找不到模組安裝的 `kimi`。終端機可以在這個系統上直接開啟，也可以從用戶端開啟，見[終端機](/zh-tw/deploy/terminal)。

第一次在一個資料夾裡執行時，Kimi Code 顯示 **Trust this project?**。選擇 **Trust and continue**，按 Enter 鍵；選擇 **Exit** 會結束。

![終端機裡執行 kimi，顯示 Trust this project 的提問](/guide/zh/deploy_kimi_code_25_terminal.webp)

網頁和 `kimi` 指令共用這個帳戶的 `~/.kimi-code` 資料夾，設定和工作階段都是同一份。

使用完後回到用戶端按 **停止**。手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**。

## 分享

Kimi Code 能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟。

1. 在面板左側欄點選 **服務**，找到 **Kimi Code (lab)** 這一行，按 **分享**。

   ![服務頁，Kimi Code (lab) 這一行的分享按鈕以紅框標示](/guide/zh/deploy_kimi_code_30_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。下面的黃色提示說明，對方會以這個帳戶的身分使用這個應用程式。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這個連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_kimi_code_31_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_kimi_code_32_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_kimi_code_33_share_link.webp "按 複製")

對方開啟連結後不用登入，和你使用同一個帳戶、同一份工作階段和同樣的模型額度。

## 注意

工作階段裡的代理以這個帳戶執行，能讀寫它的檔案，也能執行指令，對方同樣能做這些操作，所以連結只發給你信任的人。

被控端每次啟動執行個體前，把網頁的權杖寫進這個帳戶的 `~/.kimi-code/server.token`。你在這個帳戶裡自己執行 `kimi web` 時，它使用同一個權杖。

模組安裝的 Kimi Code 關閉了它自己的自動更新，版本由中樞管理。

在 Windows 上，如果另一份 Kimi Code 在系統 PATH 裡，這個帳戶的終端機執行的是那一份，因為 Windows 先找系統 PATH，再找使用者 PATH。如果你要使用模組安裝的 `kimi`，先解除安裝那一份，或者把它的目錄從系統 PATH 裡刪除。

## 設定

除了啟用帳戶和 **Kimi Code** 這一行，下面的設定保持預設即可。

| 設定             | 位置                                      | 作用                                                                                                                             |
| ---------------- | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| **啟用的帳戶**   | 分頁的 **配置**                           | 每個勾選的帳戶執行一個執行個體，`kimi` 也排到這個帳戶的 PATH 最前面                                                              |
| **Kimi Code** 行 | 帳戶表單的 **AI 工具使用中樞閘道**        | 開啟時，中樞在這個帳戶的 `~/.kimi-code/config.toml` 裡新增中樞的服務商，你自己的服務商都保留。關閉時，這個檔案恢復成開啟前的內容 |
| **自動更新**     | 分頁上版本一行的 **安裝另一個版本…** 後面 | 預設開啟，發布方有新版本時，中樞自動安裝它                                                                                       |

被控端怎樣把 `kimi` 排到 PATH 最前面，見 [Claude Code](/zh-tw/deploy/claude_code#設定) 的設定一節。

## 解除安裝

在 **Kimi Code** 分頁上按 **解除安裝**。對話框寫明：每個帳戶在 `~/.kimi-code` 裡的設定和工作階段都保留，在本模組之外安裝的 Kimi Code 也保留。確認後按 **解除安裝**。

![Kimi Code 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_kimi_code_40_uninstall.webp "按 解除安裝")
![解除安裝的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_kimi_code_41_uninstall_dialog.webp "確認")

解除安裝時，被控端刪除每個執行個體和模組安裝的程式，並從每個啟用帳戶的 PATH 裡去掉 `kimi`。解除安裝不改變帳戶表單裡的 **Kimi Code** 行。如果不再需要中樞的閘道，關閉這一行，`~/.kimi-code/config.toml` 就會恢復原樣。
