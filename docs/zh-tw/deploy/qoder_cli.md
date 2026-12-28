---
title: "一鍵部署 Qoder CLI"
description: "微子中樞一鍵安裝 Qoder CLI 國際版：Windows、macOS、Linux 都支援，每個帳戶一份，能用中樞 AI 閘道的模型，手機上開終端機也能用。"
---

# Qoder CLI

Qoder CLI 是 Qoder 的命令列程式設計代理，這個模組安裝的是它的國際版。微子·中樞用 npm 為每個啟用的帳戶安裝一份 Qoder CLI，你在這個系統的終端機裡執行 `qodercli` 就能使用。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Qoder CLI 是普通程式，沒有啟動和停止，只在你執行它時執行。它的來源是外部來源，見[應用程式的分類](/zh-tw/deploy/app_kinds)。

Qoder CLI 的版本跟隨發布方。中樞每天讀取一次 npm 上的版本清單，測試版不在清單裡。分頁上的 **自動更新** 預設開啟，有新版本時中樞自動安裝它。中樞測試過的版本是 1.1.108，比它新的版本標 **未測試**。如果你要關閉自動更新，按一下 **自動更新**；你用 **安裝另一個版本…** 選擇一個版本時，自動更新也會關閉。

## 支援的系統

| 系統                    | 架構              | 開始支援的微子·中樞版本 |
| ----------------------- | ----------------- | ----------------------- |
| Linux                   | amd64、arm64      | 0.7.0                   |
| Windows                 | amd64、arm64      | 0.7.0                   |
| macOS 13.5 或更新的版本 | Apple 晶片、Intel | 0.7.0                   |

## 支援多帳戶

Qoder CLI 安裝給這個系統的預設帳戶，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 Qoder CLI**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。每個帳戶有自己的一份 Qoder CLI，也有自己的 **Qoder CLI** 行，要分別開啟。

## 安裝

建議先在中樞的 AI 頁新增 API 金鑰或訂閱，見 [AI 閘道](/zh-tw/hub/ai_gateway)，再為這個帳戶開啟 **Qoder CLI** 這一行，Qoder CLI 就能使用中樞的模型。如果你不使用中樞的閘道，跳過第一組步驟。

### 接入 AI 閘道

Qoder CLI 要滿足兩個條件才會使用中樞的模型：你在 Qoder CLI 裡登入了 Qoder 帳號，而且這個帳號的方案允許使用自訂模型（BYOK）。這是 Qoder 的要求，微子·中樞無法改變。閘道還沒有可用的模型時，這一行的開關無法開啟。

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。在 **可用帳戶** 裡，按你要使用的帳戶那一行的 **編輯**，圖裡的帳戶是 lab。

   ![系統頁面的可用帳戶，lab 這一行的編輯按鈕以紅框標示](/guide/zh/deploy_qoder_cli_01_account_edit.webp)

1. 帳戶表單裡有 **AI 工具使用中樞閘道** 區域。如果它上方顯示分頁，先選 **Coding agent**。**Qoder CLI** 是清單的最後一行，向下捲動到它，開啟它的開關。開關右邊會出現模型選擇框，第一項 **閘道預設** 使用中樞的預設模型，你也可以選擇一個具體的模型。

   ![Coding agent 清單，Qoder CLI 這一行的開關以紅框標示](/guide/zh/deploy_qoder_cli_02_coding_agent_row.webp "開啟 Qoder CLI 這一行")
   ![Qoder CLI 這一行的模型選擇框展開，一個模型以紅框標示](/guide/zh/deploy_qoder_cli_03_model.webp "選擇模型")

1. 按表單右下角的 **儲存**。這個帳戶那一行顯示 **使用中樞的 AI 閘道** 時，設定生效。

   ![lab 這一行顯示使用中樞的 AI 閘道](/guide/zh/deploy_qoder_cli_04_saved.webp)

### 部署模組

1. 在同一個系統頁面的 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Qoder CLI** 卡片，它在 **AI agent** 分類裡。卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_qoder_cli_10_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Qoder CLI 的卡片以紅框標示](/guide/zh/deploy_qoder_cli_11_catalog.webp "勾選 Qoder CLI")
   ![Qoder CLI 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_qoder_cli_12_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Qoder CLI** 這一行，右邊會顯示它的分頁。按 **安裝**，分頁會列出每一步：安裝內建的 Node.js，用 npm 為每個啟用的帳戶安裝 Qoder CLI，再設定帳戶。

   ![模組清單，Qoder CLI 這一行以紅框標示](/guide/zh/deploy_qoder_cli_13_tab.webp "點選 Qoder CLI")
   ![Qoder CLI 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_qoder_cli_14_install.webp "按 安裝")
   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_qoder_cli_15_installing.webp "安裝中")

1. 分頁顯示 **可用** 時，安裝完成。整個安裝在 Linux 上約 28 秒。在開著 Microsoft Defender 的 Windows 上，最長約 5 分鐘。被控端已經讓預設帳戶的 PATH 先找到模組安裝的 `qodercli`。Qoder CLI 是普通程式，分頁上沒有 **啟動** 和 **停止**。

   ![分頁顯示可用，配置按鈕以紅框標示](/guide/zh/deploy_qoder_cli_16_ready.webp)

如果 npm 這一步失敗，分頁會顯示原因，比如某個位址無法連線。網路恢復後，再按一次 **安裝** 就會重試。其他情況檢視[疑難排解](/zh-tw/reference/troubleshooting)。

## 使用

開始之前，你要能開啟這個系統上這個帳戶的終端機。你可以在這個系統上直接開啟終端機，也可以從用戶端開啟，見[終端機](/zh-tw/deploy/terminal)。

1. 開啟一個新的終端機。安裝之前已經開啟的終端機還是原來的 PATH，找不到模組安裝的副本，所以要新開一個。
1. 執行 `qodercli`。第一次執行時，Qoder CLI 顯示 **Not Login Please Auth**，要求你先登入 Qoder 帳號。選擇 **Sign in to continue**，按螢幕上的提示登入。登入後，如果這個帳戶的 **Qoder CLI** 行已經開啟，而且帳號的方案允許自訂模型，Qoder CLI 預設使用你在這一行選擇的模型。

   ![終端機裡執行 qodercli，提示先登入 Qoder 帳號](/guide/zh/deploy_qoder_cli_20_terminal.webp)

在 Qoder CLI 裡寫下你要它做的事，按 Enter 鍵。它以這個帳戶執行，讀寫的是這個帳戶的檔案。

用微子的 SSH 連線時也一樣，比如 `nclient ssh` 和 VS Code 的 Remote-SSH。新開的 SSH 工作階段會把勾選的程式排在 PATH 的最前面。勾選或取消勾選帳戶不會中斷已經開啟的 SSH 工作階段，這些工作階段保持原來的 PATH。

## 分享

Qoder CLI 沒有網頁，不能用[應用程式分享](/zh-tw/share/web_share)產生連結。如果要讓對方在瀏覽器裡使用，可以分享 [VSCodium](/zh-tw/deploy/vs_codium)，裡面有這個帳戶的終端機。

## 注意

在終端機裡執行的 Qoder CLI 能做這個帳戶能做的一切，包括讀寫這個帳戶的所有檔案。

Qoder CLI 只在登入 Qoder 帳號後才能使用，中樞的模型還要求這個帳號的方案允許自訂模型（BYOK）。方案不允許時，開啟 **Qoder CLI** 這一行也無法使用中樞的模型。

這個模組只管理 Qoder CLI 的國際版，它的設定和工作階段在這個帳戶的 `~/.qoder` 裡。Qoder 的國內版登入另一個服務，不在這個模組裡。

模組關閉了 Qoder CLI 自己的自動更新，版本由中樞管理。被控端以這個帳戶的身分修改 `~/.qoder/settings.json`，把 `general.enableAutoUpdate` 設為 `false`，檔案裡的其他內容不變。你把它改成 `true` 後，模組下次執行任務時會把它改回 `false`。

在 Windows 上，如果另一份 Qoder CLI 在系統 PATH 裡，這個帳戶執行的是那一份，因為 Windows 先找系統 PATH，再找使用者 PATH。如果你要使用模組安裝的副本，先解除安裝那一份，或者把它的目錄從系統 PATH 裡刪除。

每個帳戶的安裝約佔 171 MB 磁碟。

## 設定

除了啟用帳戶和 **Qoder CLI** 這一行，下面的設定保持預設即可。

| 設定             | 位置                                      | 作用                                                                                                                                                         |
| ---------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **啟用的帳戶**   | Qoder CLI 分頁的 **配置**                 | 每個勾選的帳戶用 npm 安裝一份 Qoder CLI，`qodercli` 排到這個帳戶的 PATH 最前面                                                                               |
| **Qoder CLI** 行 | 帳戶表單的 **AI 工具使用中樞閘道**        | 開啟時，中樞在這個帳戶的 `~/.qoder/settings.json` 裡新增中樞的服務商。關閉時，這個檔案恢復成開啟前的內容，被控端再寫入一次 `general.enableAutoUpdate: false` |
| **自動更新**     | 分頁上版本一行的 **安裝另一個版本…** 後面 | 預設開啟，發布方有新版本時，中樞自動安裝它                                                                                                                   |

被控端怎樣把 `qodercli` 排到 PATH 最前面，見 [Claude Code](/zh-tw/deploy/claude_code#設定) 的設定一節。

## 解除安裝

在 **Qoder CLI** 分頁上按 **解除安裝**，再在對話框裡確認。對話框寫明：每個帳戶在 `~/.qoder` 裡的設定和工作階段都保留，下面這個資料夾裡它的 Qoder CLI 也保留：

```text
~/.local/share/neutrino/agent/qoder_cli/
```

![Qoder CLI 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_qoder_cli_30_uninstall.webp "按 解除安裝")
![解除安裝 Qoder CLI 的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_qoder_cli_31_uninstall_dialog.webp "確認")

解除安裝時，被控端從每個啟用帳戶的 PATH 裡去掉 `qodercli`。`~/.qoder/settings.json` 保持原樣，`general.enableAutoUpdate: false` 也留在裡面。解除安裝不改變帳戶表單裡的 **Qoder CLI** 行，如果不再需要中樞的閘道，關閉這一行。
