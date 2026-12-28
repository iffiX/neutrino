---
title: "一鍵部署 OpenIDEA"
description: "微子中樞一鍵安裝開源的 OpenIDEA：三個系統都支援，網頁版和桌面版一起裝好，裡面直接用 Claude Code 和 Codex，發個連結就能分享。"
---

# OpenIDEA

OpenIDEA 是仿照 IntelliJ IDEA 做的開源編輯器，由 l0ng-ai 發布，以 Apache-2.0 授權條款發布。微子·中樞安裝它的兩個元件：**網頁服務** 在電腦、手機或平板的瀏覽器裡使用，**OpenIDEA 桌面版** 是裝在這個系統上的程式，從系統的應用程式選單開啟。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

網頁服務每個帳戶執行一個執行個體，桌面版所有帳戶共用一份。OpenIDEA 裡能直接執行程式設計代理，比如這個帳戶的 Claude Code 和 Codex。微子·中樞支援 OpenIDEA 0.1.54 及以後的版本，網頁服務從這個版本開始才有。

## 支援的系統

| 系統    | 架構              | 開始支援的微子·中樞版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.7.8                   |
| Windows | amd64、arm64      | 0.7.8                   |
| macOS   | Apple 晶片、Intel | 0.7.8                   |

Windows 上 **安裝另一個版本…** 的清單從 0.1.63 開始，OpenIDEA 在這之前沒有發布 Windows 的網頁伺服器端。桌面版只能裝在有桌面的系統上，沒有桌面的 Linux 伺服器上只裝網頁服務。

## 支援多帳戶

OpenIDEA 的網頁服務以這個系統的預設帳戶執行，安裝時不用選擇帳戶。如果其他帳戶也要使用，按 **配置**，在 **啟用的帳戶** 裡勾選它，再按 **套用 OpenIDEA**，見[新增更多帳戶](/zh-tw/deploy/on_a_machine#新增更多帳戶)。桌面版不分帳戶，每個能登入這個系統的帳戶都能開啟。

## 安裝

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **OpenIDEA** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_openidea_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，OpenIDEA 的卡片以紅框標示](/guide/zh/deploy_openidea_02_catalog.webp "勾選 OpenIDEA")
   ![OpenIDEA 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_openidea_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **OpenIDEA** 這一行，右邊會顯示它的分頁。按 **安裝**。

   ![模組清單，OpenIDEA 這一行以紅框標示](/guide/zh/deploy_openidea_04_tab.webp "點選 OpenIDEA")
   ![OpenIDEA 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_openidea_05_install.webp "按 安裝")

1. 分頁會列出每一步。中樞先從 OpenIDEA 的發布檔案裡取出網頁服務的程式和網頁，每個版本只做一次，要十幾秒；被控端再下載這些檔案和桌面版。整個過程通常幾分鐘。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_openidea_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_openidea_07_installed.webp "按 啟動")

1. 分頁變成 **執行中**，這時安裝完成。**自動更新** 後面是 **網頁服務** 和 **OpenIDEA 桌面版** 兩個勾選框，系統能裝的元件都已經勾選。沒有桌面的系統上，**OpenIDEA 桌面版** 是灰色的。

   ![分頁顯示執行中](/guide/zh/deploy_openidea_17_running.webp)
   ![自動更新後面的兩個元件勾選框，都已勾選](/guide/zh/deploy_openidea_18_components.webp "兩個元件")

如果你只要其中一個，去掉另一個的勾選，被控端會解除安裝它，留下的那個照常執行，見[應用程式的分類](/zh-tw/deploy/app_kinds#元件)。

如果你在 Windows 上已經給整台電腦裝過 OpenIDEA，模組不再安裝桌面版，直接使用你裝的那一份。這時版本鎖定在你裝的版本，解除安裝模組時也保留它。

## 使用

### 網頁服務

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

開啟用戶端，進入 **應用程式** 頁，找到 **OpenIDEA (lab)** 這一行，括號裡是帳戶名稱。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_openidea_40_client_use.webp "按 使用")
![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_openidea_41_client_open.webp "按 開啟")

瀏覽器會開啟 OpenIDEA，你不用輸入密碼。第一次開啟時顯示歡迎頁，按 **Open**，選擇這個帳戶的一個專案資料夾，再按 **Trust Project**，專案就開啟了。底部的 **Terminal** 是這個帳戶的終端機。

![瀏覽器裡的 OpenIDEA，顯示歡迎頁](/guide/zh/deploy_openidea_16_visitor.webp "歡迎頁")
![OpenIDEA 開啟了一個專案](/guide/zh/deploy_openidea_19_project.webp "開啟的專案")

使用完後回到用戶端按 **停止**，本機位址隨即關閉。網頁服務重新啟動後，瀏覽器裡的登入失效，回到用戶端再按一次 **開啟**。

手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**。

### 程式設計代理

OpenIDEA 按名字找這個帳戶能執行的程式設計代理，比如 Claude Code 的 `claude` 和 Codex 的 `codex`。先在同一個系統上安裝 [Claude Code](/zh-tw/deploy/claude_code) 或 [Codex](/zh-tw/deploy/codex) 模組，並為這個帳戶啟用，OpenIDEA 新增任務時就會列出它們。

這些代理讀的是這個帳戶的 Claude Code 和 Codex 設定。所以只要在 **可用帳戶** 的帳戶表單裡開啟這兩個工具的 **AI 工具使用中樞閘道**，OpenIDEA 裡的任務也走 [AI 閘道](/zh-tw/hub/ai_gateway)。OpenIDEA 自己也能設定提供者，位置是 **Settings › Agents › Providers**。在那裡設定了提供者以後，新任務改用它。

### 桌面版

桌面版裝在被控端這個系統上，你在這台電腦前開啟它，不在電腦前時可以透過[遠端桌面](/zh-tw/deploy/remote_desktop)開啟。在 Linux 上，開啟系統的應用程式選單，找到 **OpenIDEA**；在 Windows 上，開啟開始選單或者用桌面上的 **OpenIDEA** 捷徑；在 macOS 上，開啟「應用程式」資料夾，開啟 **OpenIDEA**。

![Linux 的應用程式選單，OpenIDEA 以紅框標示](/guide/zh/deploy_openidea_45_desktop_menu.webp "在應用程式選單裡找到 OpenIDEA")
![OpenIDEA 桌面版的視窗](/guide/zh/deploy_openidea_46_desktop_window.webp "OpenIDEA 桌面版")

每個帳戶開啟的桌面版用自己的設定，存在它的 `~/.openidea` 裡。桌面版不出現在用戶端的 **應用程式** 頁。

## 分享

OpenIDEA 的網頁服務能用[應用程式分享](/zh-tw/share/web_share)產生連結，對方用瀏覽器就能開啟，不用安裝任何軟體。

1. 在面板左側欄點選 **服務**，找到 **OpenIDEA (lab)** 這一行，按 **分享**。

   ![服務頁，OpenIDEA (lab) 這一行的分享按鈕以紅框標示](/guide/zh/deploy_openidea_12_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。下面的黃色提示說明，對方會以這個帳戶的身分使用這個應用程式。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這條連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_openidea_13_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_openidea_14_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_openidea_15_share_link.webp "按 複製")

對方開啟連結後不用登入，直接進入 OpenIDEA，和你使用同一個帳戶。

## 注意

對方能開啟裡面的終端機，也能讓程式設計代理執行指令，讀寫這個帳戶的檔案，所以連結只發給你信任的人。

你在 OpenIDEA 裡啟動的開發伺服器不會出現在用戶端。如果要使用它，按[加入已有的服務](/zh-tw/deploy/services)宣告。

## 設定

除了啟用帳戶，下面的設定保持預設即可。

| 設定                          | 位置                     | 作用                                                                                                 |
| ----------------------------- | ------------------------ | ---------------------------------------------------------------------------------------------------- |
| **啟用的帳戶**                | 分頁的 **配置**          | 每個勾選的帳戶執行一個網頁服務執行個體                                                               |
| 元件勾選框                    | **自動更新** 後面        | 勾選或去掉 **網頁服務**、**OpenIDEA 桌面版**，被控端補裝或解除安裝這個元件                           |
| **更新**、**安裝另一個版本…** | 分頁的狀態下面           | 更換版本，步驟見[換版本](/zh-tw/deploy/on_a_machine#換版本)                                          |
| **AI 工具使用中樞閘道**       | **可用帳戶** 的帳戶表單  | 開啟 Claude Code 或 Codex 的那一行，OpenIDEA 裡執行的這個代理就使用 [AI 閘道](/zh-tw/hub/ai_gateway) |
| 提供者                        | OpenIDEA 的 **Settings** | **Agents › Providers** 裡設定的提供者用在之後新增的任務上                                            |

## 解除安裝

在 **OpenIDEA** 分頁上按 **解除安裝**。對話框說明，每個帳戶在 `~/.openidea` 裡的設定和專案資料都保留，專案本身也保留。確認後按 **解除安裝**。

![OpenIDEA 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_openidea_50_uninstall.webp "按 解除安裝")
![解除安裝的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_openidea_51_uninstall_dialog.webp "確認")

如果出現錯誤，檢視[疑難排解](/zh-tw/reference/troubleshooting)。
