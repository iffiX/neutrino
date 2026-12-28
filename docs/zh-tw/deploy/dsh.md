---
title: "一鍵部署 DeepSeek Harness"
description: "微子中樞一鍵部署 DeepSeek Harness：Windows、macOS、Linux 都能裝，瀏覽器裡用 DeepSeek 程式設計代理，接中樞閘道。"
---

# DeepSeek Harness

DeepSeek Harness 是 DeepSeek 出的程式設計代理，你在瀏覽器裡和它對話，它在這個系統上讀寫程式碼、執行指令。微子·中樞為一個帳戶安裝它，你從用戶端開啟它的網頁。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.4" />

每個啟用的帳戶執行一個執行個體。它的來源是外部來源，種類是帳戶服務，見[應用程式的分類](/zh-tw/deploy/app_kinds)。**安裝另一個版本…** 的清單裡是 0.3.0 及以上的版本，包括預覽版，中樞測試過的是 0.3.0-rc.4。[自動更新](/zh-tw/deploy/on_a_machine#自動更新) 預設開啟。升到 0.3.0 以後不能退回 0.2.x。DeepSeek Harness 以 MIT 授權條款發布。

## 支援的系統

| 系統                    | 架構              | 開始支援的微子·中樞版本 |
| ----------------------- | ----------------- | ----------------------- |
| Linux                   | amd64、arm64      | 0.6.4                   |
| Windows                 | amd64、arm64      | 0.6.4                   |
| macOS 13.5 或更新的版本 | Apple 晶片、Intel | 0.6.4                   |

## 支援多帳戶

DeepSeek Harness 以這個系統的預設帳戶執行，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 DeepSeek Harness**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。

## 安裝

DeepSeek Harness 要連線模型才能工作。推薦的做法是在中樞的 AI 頁新增 API 金鑰或訂閱，再編輯這個帳戶，在 **AI 工具使用中樞閘道** 的 **Coding agent** 下，開啟 **DeepSeek Harness**，見 [AI 閘道](/zh-tw/hub/ai_gateway)。你也可以以後在它自己的模型頁裡新增服務商。

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **DeepSeek Harness** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_dsh_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，DeepSeek Harness 的卡片以紅框標示](/guide/zh/deploy_dsh_02_catalog.webp "勾選 DeepSeek Harness")
   ![DeepSeek Harness 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_dsh_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **DeepSeek Harness** 這一行，右邊會顯示它的分頁。按 **安裝**。

   ![模組清單，DeepSeek Harness 這一行以紅框標示](/guide/zh/deploy_dsh_04_tab.webp "點選 DeepSeek Harness")
   ![DeepSeek Harness 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_dsh_05_install.webp "按 安裝")

1. 分頁會列出每一步：安裝內建的 Node.js，再檢查安裝結果，只要幾秒鐘。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_dsh_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_dsh_07_installed.webp "按 啟動")

1. 第一次啟動時，被控端先用 npm 為每個啟用的帳戶安裝 DeepSeek Harness，再設定帳戶並啟動。分頁依次顯示 **啟動中** 和 **安裝中**，中間可能短暫顯示 **已停止**，最後變成 **執行中**，這時安裝完成。npm 這一步通常要一分鐘左右，Windows 上開著 Microsoft Defender 時要七八分鐘。

   ![分頁顯示執行中](/guide/zh/deploy_dsh_17_running.webp)

如果 npm 這一步失敗，分頁會顯示原因，比如某個位址無法連線。網路恢復後，再按一次 **啟動** 就會重試。其他情況查看[疑難排解](/zh-tw/reference/troubleshooting)。

## 使用

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

開啟用戶端，進入 **應用程式** 頁，找到 **DeepSeek Harness (lab)** 這一行，括號裡是帳戶名。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_dsh_40_client_use.webp "按 使用")
![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_dsh_41_client_open.webp "按 開啟")

瀏覽器會開啟 DeepSeek Harness，你不用輸入密碼。第一次開啟時會先彈出預覽版說明，按 **继续**。第一次使用時，在輸入框旁邊的模型清單裡選擇一個中樞的模型，它們在 **Neutrino** 下面。選過的模型以後是新工作階段的預設模型。

![模型清單展開，Neutrino 下的一個模型以紅框標示](/guide/zh/deploy_dsh_20_model.webp "選擇中樞的模型")
![DeepSeek Harness 回答了第一個問題](/guide/zh/deploy_dsh_21_answer.webp "開始對話")

在輸入框裡寫下你要它做的事，按傳送。它以這個帳戶執行，讀寫的是這個帳戶的檔案。

如果你在這個帳戶裡自己裝過 `dsh`，兩者共用 `~/.dsh` 這個資料夾，設定和工作階段都是同一份。

使用完後回到用戶端按 **停止**。手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**。

## 分享

DeepSeek Harness 能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟。

1. 在面板左側欄點選 **服務**，找到 **DeepSeek Harness (lab)** 這一行，按 **分享**。

   ![服務頁，DeepSeek Harness (lab) 這一行的分享按鈕以紅框標示](/guide/zh/deploy_dsh_12_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。下面的黃色提示說明，對方會以這個帳戶的身分使用這個應用程式。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這個連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_dsh_13_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_dsh_14_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_dsh_15_share_link.webp "按 複製")

對方開啟連結後不用登入，和你使用同一個帳戶、同一份工作階段和同樣的模型額度。

## 注意

工作階段裡的代理以這個帳戶執行，能讀寫它的檔案，也能執行指令，對方同樣能做這些操作，所以連結只發給你信任的人。

在 Linux 上，DeepSeek Harness 每次啟動時把登入權杖寫進系統日誌。屬於 `adm`、`systemd-journal` 或 `wheel` 群組的帳戶能讀系統日誌，所以能登入別人正在執行的執行個體。macOS 和 Windows 上的日誌只有這個帳戶自己能讀。

如果這個帳戶的主資料夾裡有 `.env` 檔案，並且檔案裡設定了影響程式啟動或連網的變數，DeepSeek Harness 無法啟動。這時去掉這些變數，再按 **啟動**。

在 Windows 上，每個執行個體在這個帳戶自己的桌面工作階段裡執行，所以自動操作電腦的功能可以使用。這個帳戶登入了這個系統的桌面時，執行個體才執行。帳戶沒有登入桌面時，面板顯示 **lab 沒有登入這個系統的桌面。**，用戶端裡不能使用這一行。帳戶下次登入桌面時，執行個體自動啟動。

在 macOS 上，自動操作電腦要在系統設定裡允許 **輔助使用** 和 **螢幕錄製**，要由坐在這台電腦前的人操作。按 DeepSeek Harness 自己的指引操作，允許螢幕錄製後，macOS 會要求結束並重新開啟它的輔助程式。

在 Linux 上，DeepSeek Harness 沒有自動操作電腦的功能。它預覽 Office 文件時使用系統的字型，系統裡沒有中文字型時，中文顯示為空白。在 Ubuntu 和 Debian 上，執行下面的指令安裝中文字型：

```bash
sudo apt install fonts-noto-cjk
```

每個帳戶的安裝約佔 850 MB 磁碟，每個執行中的執行個體閒置時約佔 460 MB 記憶體。

## 設定

除了啟用帳戶，下面的設定保持預設即可。

| 設定                                              | 位置                    | 作用                                                                                                                                                                  |
| ------------------------------------------------- | ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **啟用的帳戶**                                    | 分頁的 **配置**         | 每個勾選的帳戶執行一個執行個體                                                                                                                                        |
| **AI 工具使用中樞閘道** 裡的 **DeepSeek Harness** | **可用帳戶** 的帳戶表單 | 開啟時，中樞在這個帳戶的 DeepSeek Harness 裡新增服務商 **Neutrino**，裡面是 [AI 閘道](/zh-tw/hub/ai_gateway) 的模型。關閉時只刪除這個服務商，你自己新增的服務商都保留 |

## 解除安裝

在 **DeepSeek Harness** 分頁上按 **解除安裝**。對話框說明，每個帳戶的 `~/.dsh` 和它的安裝資料夾都保留，工作階段和設定在 `~/.dsh` 裡。確認後按 **解除安裝**。

![DeepSeek Harness 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_dsh_50_uninstall.webp "按 解除安裝")
![解除安裝的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_dsh_51_uninstall_dialog.webp "確認")

解除安裝時，中樞先從每個帳戶的 `~/.dsh` 裡刪除它新增的服務商和金鑰，其他內容不變。
