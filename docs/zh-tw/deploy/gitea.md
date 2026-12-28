---
title: "一鍵部署 Gitea"
description: "微子中樞一鍵部署 Gitea：在 Windows、macOS、Linux 上搭好自己的程式碼託管，程式碼存在自己電腦上，發個連結就能一起管理儲存庫。"
---

# Gitea

Gitea 是可以自行部署的程式碼託管服務，類似 GitHub。程式碼儲存在你自己的電腦上，你也可以和別人一起管理儲存庫。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

每個系統只執行一個執行個體。Gitea 有自己的執行帳戶，所以你不用選擇帳戶。

## 支援的系統

| 系統    | 架構              | 開始支援的微子·中樞版本 | git                             |
| ------- | ----------------- | ----------------------- | ------------------------------- |
| Linux   | amd64、arm64      | 0.2.0                   | 安裝時一起安裝                  |
| Windows | amd64             | 0.5.0                   | Gitea 內建 git                  |
| macOS   | Apple 晶片、Intel | 0.5.0                   | 安裝時自動安裝 Apple 命令列工具 |

## 安裝

1. 在瀏覽器裡開啟面板並登入，再到左側欄的下半部分，點選你要安裝到的系統。
1. 在 **模組設定** 區域，按 **+ 新增模組**。在對話框裡勾選 **Gitea** 卡片，卡片亮起後按 **關閉**。

   ![模組清單，新增模組按鈕以紅框標示](/guide/zh/deploy_gitea_01_add_module.webp "按 + 新增模組")
   ![新增模組的對話框，Gitea 的卡片以紅框標示](/guide/zh/deploy_gitea_02_catalog.webp "勾選 Gitea")
   ![Gitea 的卡片亮了，關閉按鈕以紅框標示](/guide/zh/deploy_gitea_03_catalog_ticked.webp "按 關閉")

1. 對話框關閉後，在左邊的清單裡點選 **Gitea** 這一行，右邊會顯示它的分頁。按 **安裝**。

   ![模組清單，Gitea 這一行以紅框標示](/guide/zh/deploy_gitea_04_tab.webp "點選 Gitea")
   ![Gitea 分頁顯示未安裝，安裝按鈕以紅框標示](/guide/zh/deploy_gitea_05_install.webp "按 安裝")

1. 分頁會列出每一步。在 Linux 上，它還會安裝系統套件 git。分頁變成 **已安裝** 後，按 **啟動**。

   ![分頁顯示安裝中，下面列出每一步](/guide/zh/deploy_gitea_06_installing.webp "安裝中")
   ![分頁顯示已安裝，啟動按鈕以紅框標示](/guide/zh/deploy_gitea_07_installed.webp "按 啟動")

1. 分頁變成 **執行中**。按 **配置**，下面會展開設定。在 **管理員** 區域填寫 **使用者名稱** 和 **密碼**，你以後用它們登入 Gitea。**電子郵件（選填）** 可以不填。

   ![分頁顯示執行中，配置按鈕以紅框標示](/guide/zh/deploy_gitea_17_started.webp "按 配置")
   ![管理員區域，使用者名稱一欄以紅框標示](/guide/zh/deploy_gitea_08_config.webp "填寫使用者名稱和密碼")

1. 按 **建立管理員**。**管理員** 旁邊顯示 **已存在**，下面列出這個使用者名稱，這時安裝完成。

   ![填好了使用者名稱和密碼，建立管理員按鈕以紅框標示](/guide/zh/deploy_gitea_09_admin_create.webp "按 建立管理員")
   ![管理員區域顯示已存在](/guide/zh/deploy_gitea_10_admin_created.webp "已存在")

## 使用

開始之前，你要先把手機或電腦加入中樞，見[加入中樞](/zh-tw/access/join)。

1. 開啟用戶端，進入 **應用程式** 頁，找到 **Gitea** 這一行。這一行下面有兩個位址，一個是網址，一個是 git 使用的 SSH 位址。按 **使用**，再按 **開啟**。

   ![用戶端的應用程式頁，使用按鈕以紅框標示](/guide/zh/deploy_gitea_40_client_use.webp "按 使用")
   ![Gitea 這一行，開啟按鈕以紅框標示](/guide/zh/deploy_gitea_41_client_open.webp "按 開啟")

1. 瀏覽器會開啟 Gitea 的首頁，按右上角的 **登入**。填寫你剛才設定的使用者名稱和密碼，再按 **登入**。

   ![Gitea 首頁，登入按鈕以紅框標示](/guide/zh/deploy_gitea_42_home.webp "按 登入")
   ![登入頁，登入按鈕以紅框標示](/guide/zh/deploy_gitea_43_login.webp "填寫後按 登入")

1. 登入後進入你的主頁。如果要新增儲存庫，點選右上角的 **+**。在 **儲存庫名稱** 裡填寫名稱，其他項都可以不改，往下翻按 **建立儲存庫**。

   ![登入後的主頁](/guide/zh/deploy_gitea_44_dashboard.webp "點選 +")
   ![建立儲存庫頁，儲存庫名稱一欄以紅框標示](/guide/zh/deploy_gitea_45_new_repo.webp "填寫儲存庫名稱")

1. 儲存庫建立完成，頁面上顯示 clone 網址和要執行的指令。

   ![新儲存庫的頁面，顯示 clone 網址](/guide/zh/deploy_gitea_46_repo.webp)

你在用戶端按 **使用** 後，git 就能使用頁面上的 clone 網址。如果用 SSH 位址 clone，先在 Gitea 的網頁裡新增你的 SSH 金鑰。

![有兩個檔案的儲存庫首頁，下面顯示 README](/guide/zh/deploy_gitea_47_repo_files.webp)

## 分享

Gitea 能用[應用程式分享](/zh-tw/share/web_share)產生連結。

1. 在面板左側欄點選 **服務**，找到 **Gitea** 這一行，按 **分享**。

   ![服務頁，Gitea 這一行的分享按鈕以紅框標示](/guide/zh/deploy_gitea_20_services_share.webp)

1. 對話框開啟後，在 **名稱** 裡填寫便於你自己辨識的名稱，對方看不到這個名稱。**有效期** 預設是 7 天，你可以選擇其他選項。選好後按 **產生連結**。立即按 **複製**，把連結發給對方，再按 **完成** 關閉對話框。對話框關閉後，面板不再顯示這個連結。

   ![分享對話框，名稱一欄以紅框標示](/guide/zh/deploy_gitea_21_share_dialog.webp "填寫名稱")
   ![分享對話框填好了，產生連結按鈕以紅框標示](/guide/zh/deploy_gitea_22_share_generate.webp "按 產生連結")
   ![分享對話框顯示連結和 QR 碼，連結一行以紅框標示](/guide/zh/deploy_gitea_23_share_link.webp "按 複製")

對方開啟連結後，看到的是 Gitea 自己的首頁，對方要自己登入。你在 Gitea 裡給對方建立帳號後，對方就能登入。

![訪客的瀏覽器裡開啟了 Gitea 首頁](/guide/zh/deploy_gitea_24_visitor.webp)

## 注意

開啟 **開放註冊** 後，持有分享連結的人都能自己建立帳號。

帳號和儲存庫都在 Gitea 自己的網頁裡管理，面板只管理第一個管理員。

## 設定

除了管理員，下面的設定保持預設即可。

| 設定                          | 位置           | 作用                           |
| ----------------------------- | -------------- | ------------------------------ |
| **開放註冊**                  | **接入**       | 訪客能否自己建立帳號，預設關閉 |
| **連接埠**、**Root URL**      | **接入**       | 通常不用修改                   |
| **套用接入設定**              | **接入**       | 儲存上面幾項，Gitea 會重新啟動 |
| **重設密碼**                  | **管理員**     | 重設管理員的密碼               |
| **更新**、**安裝另一個版本…** | 分頁的狀態下面 | 更換版本，步驟見表格下方       |

如果要更換版本，先檢視分頁上的版本這一行，比如 **已安裝 28.3.0**。發布者有更新的版本時，後面還會顯示 **· 最新** 和那個版本號。

1. 按 **安裝另一個版本…**。對話框裡新版本排在上面，標 **已測試** 的是測試過的版本。新版本啟動時會遷移資料，所以 Gitea 只能升級，比目前版本舊的版本是灰色的，不能選。點選你要的新版本。

   ![版本這一行，安裝另一個版本按鈕以紅框標示](/guide/zh/deploy_gitea_30_version_button.webp "按 安裝另一個版本")
   ![版本清單，比目前版本舊的版本是灰色的](/guide/zh/deploy_gitea_31_version_dialog.webp "舊版本不能選")

1. 有更新的版本時，旁邊的 **更新** 直接切換到最新版本，分頁列出 **切換到版本** 這幾步，完成後恢復為 **執行中**。已經是最新版本時，**更新** 是灰色的。

## 解除安裝

在 **Gitea** 分頁上按 **解除安裝**。對話框說明，儲存庫、Gitea 的帳戶和資料庫都保留在它的資料目錄裡。確認後按 **解除安裝**。

![Gitea 分頁，解除安裝按鈕以紅框標示](/guide/zh/deploy_gitea_50_uninstall.webp "按 解除安裝")
![解除安裝的對話框，解除安裝按鈕以紅框標示](/guide/zh/deploy_gitea_51_uninstall_dialog.webp "確認")

再次安裝後，原來的儲存庫和帳戶仍然可以使用。

如果安裝失敗，查看[疑難排解](/zh-tw/reference/troubleshooting)。
