---
title: "一鍵部署 Grok Build"
description: "微子中樞一鍵安裝 xAI 的 Grok Build：Windows、macOS、Linux 都支援，每個帳戶一份，接中樞 AI 閘道的模型，手機開啟終端機也能用。"
---

# Grok Build

Grok Build 是 xAI 發布的命令列 AI 程式設計工具。微子·中樞用 npm 為每個啟用的帳戶安裝一份 Grok Build，你在這個系統的終端機裡執行 `grok` 就能使用。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Grok Build 是普通程式，沒有啟動和停止，只在你執行它時執行。它的來源是外部來源，見[應用程式的分類](/zh-tw/deploy/app_kinds)。被控端先安裝中樞提供的 Node.js，再以每個帳戶的身分執行 npm，把 Grok Build 安裝到這個帳戶自己的目錄裡。Grok Build 以 Apache-2.0 授權條款發布。xAI 的桌面編輯器是另一個模組，見 [Grok Build 桌面端](/zh-tw/deploy/grok_build_desktop)。

## 支援的系統

| 系統                         | 架構              | 開始支援的微子·中樞版本 |
| ---------------------------- | ----------------- | ----------------------- |
| Linux                        | amd64、arm64      | 0.7.0                   |
| Windows 10 1809 或更新的版本 | amd64、arm64      | 0.7.0                   |
| macOS 13.5 或更新的版本      | Apple 晶片、Intel | 0.7.0                   |

## 支援多帳戶

Grok Build 安裝給這個系統的預設帳戶，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 Grok Build**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。每個勾選的帳戶都會用 npm 安裝自己的一份，在 Linux 上每份約佔 511 MB 磁碟。

## 安裝

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Grok Build** 卡片，它在 **AI agent** 分類裡。卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_grok_build_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Grok Build 的卡片以紅框標示](/guide/zh/deploy_grok_build_02_catalog.webp "勾選 Grok Build")
   ![Grok Build 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_grok_build_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Grok Build** 這一行，右邊會顯示它的分頁。按 **安裝**，分頁會列出每一步。**為 lab 執行 npm** 這一步為預設帳戶 lab 安裝 Grok Build。

   ![模組清單，Grok Build 這一行以紅框標示](/guide/zh/deploy_grok_build_04_tab.webp "點選 Grok Build")
   ![Grok Build 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_grok_build_05_install.webp "按 安裝")
   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_grok_build_06_installing.webp "安裝中")

1. 安裝完成後，分頁顯示 **可用**。在 Linux amd64 上整個安裝約 46 秒。在 Windows 11 上，開著 Microsoft Defender、同時安裝另外兩個模組時約 3 分鐘。被控端已經讓預設帳戶的 PATH 先找到 `grok`。分頁上只有 **安裝**、**解除安裝** 和 **配置**，沒有 **啟動** 和 **停止**。

   ![分頁顯示可用，配置按鈕以紅框標示](/guide/zh/deploy_grok_build_07_installed.webp)

如果 npm 這一步失敗，分頁會顯示原因，比如某個位址無法連線，或者系統記憶體不足。問題解決後，再按一次 **安裝** 就會重試。其他情況查看[疑難排解](/zh-tw/reference/troubleshooting)。

## 使用

開始之前，你要能開啟這個系統上這個帳戶的終端機。你可以在這個系統上直接開啟終端機，也可以從用戶端開啟，見[終端機](/zh-tw/deploy/terminal)。

1. 開啟一個新的終端機。安裝之前已經開啟的終端機還是原來的 PATH，找不到 `grok`，所以要新開一個。
1. 執行 `grok`。Grok Build 在終端機裡開啟它的介面。如果你已經按本節後面的步驟開啟這個帳戶的 Grok Build 開關，輸入框下方顯示 **Neutrino Hub**，右下角顯示 **Signed in with API key**，你可以直接輸入要求。開關沒有開啟時，按螢幕上的提示完成設定，費用由你選擇的服務商決定。

   ![終端機裡執行 grok，顯示第一次執行的畫面](/guide/zh/deploy_grok_build_12_terminal.webp)

用微子的 SSH 連線時也一樣，比如 `nclient ssh` 和 VS Code 的 Remote-SSH。新開的 SSH 工作階段會把勾選的程式排在 PATH 的最前面，已經開啟的 SSH 工作階段保持原來的 PATH。

如果你要讓 Grok Build 使用中樞的 AI 閘道，按下面的步驟開啟這個帳戶的 Grok Build 開關：

1. 在系統頁面的 **可用帳戶** 裡，按這個帳戶那一行的 **編輯**。

   ![系統頁面，帳戶那一行的編輯按鈕以紅框標示](/guide/zh/hub_ai_gateway_19_account_edit.webp)

1. 在 **AI 工具使用中樞閘道** 的 **Coding agent** 一欄，開啟 **Grok Build** 這一行的開關。開關開啟後，這一行會出現 **模型** 選擇框，你可以在裡面換成閘道裡的其他模型。

   ![帳戶表單的 Coding agent 一欄，Grok Build 這一行的開關以紅框標示](/guide/zh/deploy_grok_build_13_gateway_row.webp)

1. 按 **儲存**。Grok Build 分頁上這個帳戶那一行顯示 **使用中樞的 AI 閘道** 時，設定就生效了。

   ![Grok Build 分頁，帳戶那一行顯示使用中樞的 AI 閘道](/guide/zh/deploy_grok_build_14_gateway_on.webp)

開關開啟後，被控端用 cc-switch 修改 `~/.grok/config.toml`，讓中樞成為這個帳戶的 Grok Build 目前的服務商。關閉開關後，Grok Build 換回原來的服務商，這個檔案恢復成開啟之前的樣子，分頁上顯示 **使用自己原來的設定**。改這個開關不用再按 **套用 Grok Build**。閘道還沒有可用模型時，這個開關無法開啟。

## 分享

這個模組只安裝命令列程式，面板上沒有 Grok Build 的網頁，所以不能用[應用程式分享](/zh-tw/share/web_share)產生連結。

## 注意

在終端機裡執行的 Grok Build 能做這個帳戶能做的一切，包括讀寫這個帳戶的所有檔案。

版本由中樞管理，換版本的步驟見[換版本](/zh-tw/deploy/on_a_machine#換版本)。模組安裝的 Grok Build 關閉了它自己的自動更新。分頁上的 **自動更新** 預設開啟，中樞每天讀取一次 npm 上的版本，有新版本時自動換到最新的版本。版本清單只列出 xAI 正式發布的版本，不列出 alpha 版本。如果你在 **安裝另一個版本…** 裡選了一個版本，**自動更新** 會關閉。

Grok Build 的設定和工作階段在這個帳戶的 `~/.grok` 裡。你自己另外安裝的 `grok` 也讀這個目錄，兩份程式使用同樣的設定和工作階段。

Grok Build 透過這個系統上的被控端連線中樞的 AI 閘道。被控端停止執行或者和中樞斷線時，Grok Build 無法使用閘道的模型。

在 Windows 上，如果另一份 Grok Build 在系統 PATH 裡，這個帳戶執行的是那一份，因為 Windows 先找系統 PATH，再找使用者 PATH。如果你要讓這個帳戶使用模組安裝的副本，先解除安裝那一份，或者把它的目錄從系統 PATH 裡刪除。

## 設定

下面的設定保持預設即可。

| 設定                                 | 位置                               | 作用                                                                                               |
| ------------------------------------ | ---------------------------------- | -------------------------------------------------------------------------------------------------- |
| **啟用的帳戶**                       | Grok Build 分頁的 **配置**         | 勾選的帳戶各自安裝一份 Grok Build                                                                  |
| **自動更新**                         | Grok Build 分頁的版本這一行        | 開啟時中樞自動換到最新的版本                                                                       |
| **Coding agent** 裡的 **Grok Build** | 帳戶表單的 **AI 工具使用中樞閘道** | 讓這個帳戶的 Grok Build 使用 [AI 閘道](/zh-tw/hub/ai_gateway)，Grok Build 分頁的帳戶那一行顯示結果 |

帳戶啟用後，被控端按系統做下面的設定，讓這個帳戶的 shell 先找到 `grok`：

| 系統    | 被控端的設定                                                                                                                    |
| ------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Linux   | 寫入 `~/.local/share/neutrino/agent/env.sh`，再在這個帳戶的啟動檔案末尾加一行載入它。這個檔案把模組的程式目錄排到 PATH 的最前面 |
| macOS   | 和 Linux 一樣，檔案是 `~/Library/Application Support/Neutrino/agent/env.sh`                                                     |
| Windows | 把模組的程式目錄放到這個帳戶的使用者 PATH 的最前面                                                                              |

加這一行的啟動檔案由這個帳戶的登入 shell 決定：

| 登入 shell | 啟動檔案                                                                                          |
| ---------- | ------------------------------------------------------------------------------------------------- |
| bash       | `~/.bashrc`，以及登入檔案：`~/.bash_profile`；沒有它時是 `~/.bash_login`；再沒有時是 `~/.profile` |
| zsh        | `~/.zshrc`                                                                                        |
| fish       | `~/.config/fish/config.fish`，這一行載入 `env.sh` 旁邊的 `env.fish`                               |
| 其他 shell | `~/.profile`                                                                                      |

取消勾選這個帳戶時，被控端從 `env.sh` 裡去掉 Grok Build 的程式目錄；在 Windows 上，從使用者 PATH 裡刪除這個目錄。[Claude Code](/zh-tw/deploy/claude_code) 等其他命令列程式模組也用這個 `env.sh` 和這一行。這個帳戶的這些模組都不再勾選時，被控端刪除這一行和 `env.sh`，帳戶的啟動檔案恢復原樣。

## 解除安裝

在 **Grok Build** 分頁上按 **解除安裝**，再在對話框裡確認。對話框寫明：每個帳戶在 `~/.grok` 裡的設定和工作階段都保留，Grok Build 目錄裡它的 Grok Build 也保留。對話框寫出這個系統上的目錄，每個系統的目錄見後面的表格。

![解除安裝 Grok Build 的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_grok_build_15_uninstall_dialog.webp)

每個系統上的 Grok Build 目錄如下，在 Linux 上每個帳戶約佔 511 MB 磁碟。如果你不再需要它，可以自己刪除這個目錄。

| 系統    | 目錄                                                      |
| ------- | --------------------------------------------------------- |
| Linux   | `~/.local/share/neutrino/agent/grok_build`                |
| macOS   | `~/Library/Application Support/Neutrino/agent/grok_build` |
| Windows | `%LOCALAPPDATA%\Neutrino\agent\grok_build`                |

被控端只刪除名稱一看就屬於微子·中樞的目錄。`~/.local/share`、`~/.local`、`~/.config/fish` 這類共用的目錄會保留。
