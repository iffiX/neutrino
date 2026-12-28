---
title: "一鍵部署 Claude Code"
description: "微子中樞一鍵安裝 Claude Code：Windows、macOS、Linux 都支援，能直接用中樞 AI 閘道的模型，出門用手機開啟終端機接著寫程式碼。"
---

# Claude Code

Claude Code 是 Anthropic 的命令列 AI 程式設計工具。微子·中樞為啟用的帳戶安裝 Claude Code，你在這個系統的終端機裡執行 `claude` 就能使用。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Claude Code 是普通程式，沒有啟動和停止，只在你執行它時執行。它的來源是外部來源，由中樞從發布方下載，見[應用程式的分類](/zh-tw/deploy/app_kinds)。Claude Code 不是開源軟體，你按 Anthropic 的法律條款使用它。

## 支援的系統

| 系統                         | 架構              | 開始支援的微子·中樞版本 |
| ---------------------------- | ----------------- | ----------------------- |
| Linux                        | amd64、arm64      | 0.6.0                   |
| Windows 10 1809 或更新的版本 | amd64、arm64      | 0.6.0                   |
| macOS 13 或更新的版本        | Apple 晶片、Intel | 0.6.0                   |

## 支援多帳戶

Claude Code 安裝給這個系統的預設帳戶，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 Claude Code**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。

## 安裝

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Claude Code** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_claude_code_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Claude Code 的卡片以紅框標示](/guide/zh/deploy_claude_code_02_catalog.webp "勾選 Claude Code")
   ![Claude Code 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_claude_code_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Claude Code** 這一行，右邊會顯示它的分頁。按 **安裝**，分頁會列出每一步。

   ![模組清單，Claude Code 這一行以紅框標示](/guide/zh/deploy_claude_code_04_tab.webp "點選 Claude Code")
   ![Claude Code 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_claude_code_05_install.webp "按 安裝")
   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_claude_code_06_installing.webp "安裝中")

1. 安裝完成後，分頁顯示 **可用**，這時安裝完成。被控端已經讓預設帳戶的 PATH 先找到模組安裝的副本。Claude Code 是普通程式，分頁上只有 **安裝**、**解除安裝** 和 **配置**，沒有 **啟動** 和 **停止**。

   ![分頁顯示可用，配置按鈕以紅框標示](/guide/zh/deploy_claude_code_07_installed.webp)

## 使用

開始之前，你要能開啟這個系統上這個帳戶的終端機。你可以在這個系統上直接開啟終端機，也可以從用戶端開啟，見[終端機](/zh-tw/deploy/terminal)。

1. 開啟一個新的終端機。安裝之前已經開啟的終端機還是原來的 PATH，找不到模組安裝的副本，所以要新開一個。
1. 執行 `claude`。第一次執行時，按螢幕上的提示用你自己的 Claude 帳號登入。費用由 Anthropic 決定。

   ![終端機裡執行 claude，顯示第一次執行的畫面](/guide/zh/deploy_claude_code_12_terminal.webp)

用微子的 SSH 連線時也一樣，比如 `nclient ssh` 和 VS Code 的 Remote-SSH。新開的 SSH 工作階段會把勾選的程式排在 PATH 的最前面。勾選或取消勾選帳戶不會中斷已經開啟的 SSH 工作階段，這些工作階段保持原來的 PATH。

如果你要讓 Claude Code 使用中樞的 AI 閘道，在系統頁面的 **可用帳戶** 裡編輯這個帳戶。表單裡有 **AI 工具使用中樞閘道**，在它的 **Coding agent** 下開啟 **Claude Code**，需要時為 **預設模型**、**Opus 檔位**、**Sonnet 檔位** 和 **Haiku 檔位** 選擇模型，再按 **儲存**，步驟見 [AI 閘道](/zh-tw/hub/ai_gateway#加入了中樞的系統)。Claude Code 分頁的帳戶那一行會顯示 **使用中樞的 AI 閘道**；表單裡這個開關關閉時，顯示 **使用自己原來的設定**。這個開關不在 Claude Code 分頁上，改完也不用再按 **套用 Claude Code**。

## 分享

Claude Code 沒有網頁，不能用[應用程式分享](/zh-tw/share/web_share)產生連結。如果你要在瀏覽器裡使用 Claude Code，可以安裝 [CloudCLI](/zh-tw/deploy/cloudcli) 或 [Codeg](/zh-tw/deploy/codeg)，再分享它們。

## 注意

在終端機裡執行的 Claude Code 能做這個帳戶能做的一切，包括讀寫這個帳戶的所有檔案。

模組安裝的副本關閉了 Claude Code 自己的自動更新，版本由中樞管理。分頁上的 **自動更新** 預設開啟，發布者出了新版本時，中樞自動換到最新版本，見[自動更新](/zh-tw/deploy/on_a_machine#自動更新)。

在 Windows 上，如果另一份 Claude Code 在系統 PATH 裡，這個帳戶執行的是那一份，因為 Windows 先找系統 PATH，再找使用者 PATH。如果你要讓這個帳戶使用模組安裝的副本，先解除安裝那一份，或者把它的目錄從系統 PATH 裡刪除。

## 設定

下面的設定保持預設即可。

| 設定                                         | 位置                        | 作用                                                                                                 |
| -------------------------------------------- | --------------------------- | ---------------------------------------------------------------------------------------------------- |
| **啟用的帳戶**                               | Claude Code 分頁的 **配置** | 勾選的帳戶使用模組安裝的 Claude Code                                                                 |
| **AI 工具使用中樞閘道** 裡的 **Claude Code** | **可用帳戶** 的帳戶表單     | 讓這個帳戶的 Claude Code 使用 [AI 閘道](/zh-tw/hub/ai_gateway)，Claude Code 分頁的帳戶那一行顯示結果 |

帳戶啟用後，被控端按系統做下面的設定，讓這個帳戶的 shell 先找到模組安裝的副本：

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

取消勾選這個帳戶時，被控端從 `env.sh` 裡去掉 Claude Code 的程式目錄；在 Windows 上，從使用者 PATH 裡刪除這個目錄。[Codex](/zh-tw/deploy/codex)、[OpenCode](/zh-tw/deploy/opencode) 和其他命令列程式也用這個 `env.sh`，也用這一行。這個帳戶的這些模組都不再勾選時，被控端刪除這一行和 `env.sh`，帳戶的啟動檔案恢復原樣。

## 解除安裝

在 **Claude Code** 分頁上按 **解除安裝**，再在對話框裡確認。對話框寫明：每個帳戶在 `~/.claude` 裡的設定都保留，在本模組之外安裝的 Claude Code 也保留。

![解除安裝 Claude Code 的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_claude_code_14_uninstall_dialog.webp)

被控端只刪除名稱一看就屬於微子·中樞的目錄。`~/.local/share`、`~/.local`、`~/.config/fish` 這類共用的目錄會保留。
