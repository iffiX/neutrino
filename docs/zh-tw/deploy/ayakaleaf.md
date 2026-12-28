---
title: "一鍵部署 Ayakaleaf"
description: "微子中樞一鍵部署 Ayakaleaf：Windows、macOS、Linux 都能裝，手機和筆電隨時開啟，發個連結就能和同學一起寫 LaTeX 論文。"
---

# Ayakaleaf

Ayakaleaf 是寫 LaTeX 論文的網頁編輯器。你可以和別人一起寫，論文儲存在你自己的電腦上。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Ayakaleaf 在[容器](/zh-tw/deploy/containers)裡執行，每個系統只執行一個執行個體。介面是英文的，和 Overleaf 相似。

## 支援的系統

| 系統    | 架構              | 開始支援的微子·中樞版本 |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64、arm64      | 0.6.0                   |
| Windows | amd64             | 0.6.0                   |
| macOS   | Apple 晶片、Intel | 0.6.0                   |

## 安裝

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Ayakaleaf** 卡片，卡片上顯示 **需要：容器**，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Ayakaleaf 的卡片以紅框標示](/guide/zh/deploy_ayakaleaf_02_catalog.webp "勾選 Ayakaleaf")
   ![Ayakaleaf 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Ayakaleaf** 這一行，右邊會顯示它的分頁。按 **安裝**。如果容器還沒有安裝，會先彈出確認框，按 **是** 會一起安裝兩個模組。圖中的容器已經安裝，所以沒有彈出確認框。

   ![模組清單，Ayakaleaf 這一行以紅框標示](/guide/zh/deploy_ayakaleaf_04_tab.webp "點選 Ayakaleaf")
   ![Ayakaleaf 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_05_install.webp "按 安裝")

1. 在 Windows 和 macOS 上第一次安裝時，接著會彈出 **執行設定**。確認 **CPU 數**、**記憶體（GiB）** 和 **磁碟上限（GiB）**，再按 **安裝**，詳細步驟見[依賴容器的應用程式](/zh-tw/deploy/on_a_machine#依賴容器的應用程式)。Linux 上沒有這個對話框。

   ![執行設定的對話框，安裝按鈕以紅框標示](/guide/zh/containers_run_settings.webp)

1. 在 Windows 上，如果要重新啟動，這個分頁會顯示提示，旁邊有 **立即重新啟動**。按 **立即重新啟動**，電腦重新啟動後會自動繼續安裝。

   ![Ayakaleaf 分頁顯示 Windows 需要重新啟動，立即重新啟動按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_10_reboot.webp)

1. 分頁會列出每一步。它要拉取三個映像檔，需要幾分鐘。如果你要放棄，可以按 **取消**。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_ayakaleaf_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_07_installed.webp "按 啟動")

1. 第一次啟動時，它要初始化資料庫、建立管理員、安裝中文 TeX 巨集套件，需要幾分鐘到十幾分鐘。這段時間你可以關閉頁面，啟動會繼續執行。如果你要放棄，可以按 **取消**。分頁變成 **執行中**，這時安裝完成。

   ![分頁正在執行等待應用程式啟動這一步，取消按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_08_first_start.webp "第一次啟動")
   ![分頁顯示執行中](/guide/zh/deploy_ayakaleaf_09_running.webp "執行中")

## 使用

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

1. 開啟用戶端，進入 **應用程式** 頁，找到 **Ayakaleaf** 這一行。按 **使用**，按鈕變成 **配置**、**開啟** 和 **停止**。按 **開啟**。

   ![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_40_client_use.webp "按 使用")
   ![這一行有了本機位址，開啟按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_41_client_open.webp "按 開啟")

1. 瀏覽器會開啟專案清單，你不用輸入密碼，直接以管理員身分進入。按 **Create a new project**，再選擇 **Blank project**，建立一個空白專案。

   ![專案清單，Create a new project 以紅框標示](/guide/zh/deploy_ayakaleaf_30_projects.webp "按 Create a new project")
   ![選單展開了，Blank project 以紅框標示](/guide/zh/deploy_ayakaleaf_31_new_menu.webp "選擇 Blank project")

1. 填寫專案名稱，再按 **Create**。編輯器開啟後，左邊是原始碼，右邊是 PDF。如果要寫中文，你要更換編譯器：按左下角的齒輪，在 **Compiler** 裡把 **pdfLaTeX** 換成 **XeLaTeX**，再按 Esc 關閉。中文巨集套件在第一次啟動時已經安裝，文件開頭寫 `\documentclass{ctexart}`。

   ![新專案的對話框，Create 按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_32_new_name.webp "按 Create")
   ![設定對話框，Compiler 一欄以紅框標示，選了 XeLaTeX](/guide/zh/deploy_ayakaleaf_33_compiler.webp "選擇 XeLaTeX")

1. 寫好後，按右邊上方的 **Recompile**。編譯好的 PDF 顯示在右邊。

   ![編輯器，Recompile 按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_34_editor.webp "按 Recompile")
   ![左邊是原始碼，右邊是編譯好的中文 PDF](/guide/zh/deploy_ayakaleaf_35_pdf.webp "編譯好的 PDF")

使用完後回到用戶端按 **停止**。手機上的操作相同：在 **應用程式** 頁按 **使用**，再按 **開啟**。

## 分享

Ayakaleaf 能用[應用程式分享](/zh-tw/share/web_share)產生連結。每條連結有一個專用的訪客帳戶，對方不用註冊，也不用輸入密碼。

1. 在面板左側欄點選 **服務**，找到 **Ayakaleaf** 這一行，按 **分享**。

   ![服務頁，Ayakaleaf 這一行的分享按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_20_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方。對話框關閉後，面板不再顯示這條連結，所以先不要關閉。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_ayakaleaf_21_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_22_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_ayakaleaf_23_share_link.webp "按 複製")

對話框裡除了連結，下面還顯示一個訪客位址，形如 `guest-a1b2@share.neutrino`，圖裡的位址已換成範例。複製這個位址，接下來邀請對方時要用到，然後按 **完成** 關閉對話框。分享的 **狀態** 顯示 **準備中** 時，稍後再操作。

對方進入後，只能看到你邀請這個訪客位址加入的專案，所以你還要邀請一次。

開啟專案，按右上角的 **Share**。在 **Add email address** 裡貼上訪客位址，按 **Invite**。下面會多出一行，顯示這個位址和 **Editor**。旁邊顯示的 **Invite not yet accepted.** 不用處理，對方開啟連結時會自動接受。

![Share Project 對話框，Invite 按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_36_share_project.webp "按 Invite")
![對話框裡多了一行訪客位址](/guide/zh/deploy_ayakaleaf_37_invited.webp "多了一行")

這樣對方開啟連結後，會直接進入專案清單。

![訪客的瀏覽器裡開啟了專案清單](/guide/zh/deploy_ayakaleaf_24_visitor.webp)

分享撤銷或者到期後，這個訪客帳戶也會刪除，它修改過的內容保留在專案裡。

## 注意

編譯都在同一個容器裡執行，彼此沒有隔離，所以連結只發給你信任的人。

它佔用的資源較多：閒置時約 1.6 GB 記憶體，磁碟約 5.5 GB。在 Windows 和 macOS 上，虛擬機器要預留 3 GiB 記憶體，記憶體不足時分頁會顯示建議的值。記憶體不足不會阻止執行，只是速度變慢。

換版本時，TeX 巨集套件要重新安裝，需要再等幾分鐘。

Ayakaleaf 限制每分鐘最多下載 10 次 zip。超過後頁面會顯示錯誤，重新整理頁面後恢復。

Ayakaleaf 的 Git 同步功能不可用。

## 設定

Ayakaleaf 的分頁沒有 **配置** 按鈕。除了版本，下面的設定保持預設即可。

![帳戶表單的其他應用程式一欄，Ayakaleaf 這一行](/guide/zh/deploy_ayakaleaf_47_config.webp)

| 設定                                | 位置                                                            | 作用                                                                                                                               |
| ----------------------------------- | --------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| **Ayakaleaf** 這一行和它的 **模型** | 預設帳戶的帳戶表單，**AI 工具使用中樞閘道** 的 **其他應用程式** | 編輯器裡的 AI 助手是否使用 [AI 閘道](/zh-tw/hub/ai_gateway)，以及使用哪個模型。改動後 Ayakaleaf 會重新啟動，開啟的編輯器會重新連線 |
| **更新**、**安裝另一個版本…**       | 分頁的狀態下面                                                  | 更換版本，步驟見[換版本](/zh-tw/deploy/on_a_machine#換版本)                                                                        |

**Ayakaleaf** 這一行在你按 **安裝** 之後才出現在 **其他應用程式** 下。關掉這一行時，Ayakaleaf 不再使用 AI 閘道並重新啟動，這一行選的 **模型** 保留，再開啟時繼續使用。

Ayakaleaf 只能升級，因為舊版本可能無法讀取新版本遷移過的資料。**安裝另一個版本…** 的清單裡，比目前版本舊的版本是灰色的，不能選。

![版本清單，比目前版本舊的版本是灰色的](/guide/zh/deploy_ayakaleaf_44_version_dialog.webp)

## 解除安裝

在 **Ayakaleaf** 分頁上按 **解除安裝**。對話框裡的紅字提示，論文和專案都會刪除，無法恢復。你要先在 Ayakaleaf 裡下載需要保留的專案，確認後再按紅色的 **解除安裝**。

![Ayakaleaf 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_ayakaleaf_50_uninstall.webp "按 解除安裝")
![解除安裝的對話框，紅字提示資料會刪除](/guide/zh/deploy_ayakaleaf_51_uninstall_dialog.webp "確認")

解除安裝 Ayakaleaf 時，容器不會一起解除安裝。

如果安裝或啟動停在某一步，檢視[疑難排解](/zh-tw/reference/troubleshooting)。
