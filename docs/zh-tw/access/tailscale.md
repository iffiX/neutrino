---
description: "微子中樞幫你接好 Tailscale，沒有公用 IP 也能讓手機和筆電在外面連回家裡，在面板裡填一個 OAuth 用戶端就能開啟。"
---

# Tailscale

Tailscale 是把你的裝置組成一個虛擬網路的軟體，這個虛擬網路叫 tailnet。中樞用你在 Tailscale 控制台建立的 OAuth 用戶端加入 tailnet，用戶端再連線中樞在 tailnet 裡的位址。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| 免費帳號的額度 | 數值                                  |
| -------------- | ------------------------------------- |
| 使用者         | 最多 6 個                             |
| 帶標籤的裝置   | 最多 50 台，中樞和每個用戶端各算 1 台 |
| 用途           | 只限非商業使用                        |
| 讀取日期       | 2026-12-24，以 Tailscale 官網為準     |

開始之前，你要把裝置[加入中樞](/zh-tw/access/join)，並開啟這台裝置的 **虛擬網路** 權限，見[用戶端](/zh-tw/hub/clients)。用戶端不需要 Tailscale 帳號。

只開啟 Tailscale 時，中樞不產生[應用程式分享](/zh-tw/share/web_share)的連結。一台裝置同一時間只使用 [NetBird](/zh-tw/access/netbird)、[EasyTier](/zh-tw/access/easytier) 和 Tailscale 中的一個。在 iPhone 上，你要安裝 Tailscale 自己的 App，見 [iOS 應用程式](/zh-tw/access/ios)。

## 在策略裡新增標籤

中樞和每個用戶端都以一個標籤加入 tailnet，本頁用 `tag:neutrino`。標籤要先寫進 tailnet 的策略檔案。

1. 開啟 [Tailscale](https://login.tailscale.com/)，註冊並登入，進入控制台。

1. 在左側欄點選 **Access controls**，再點選 **JSON editor**。在第一行 `{` 的下面加一行，然後按 **Save**。

   ```json
   "tagOwners": {"tag:neutrino": ["autogroup:admin"]},
   ```

   ![JSON editor，新加的 tagOwners 一行和 Save 按鈕以紅框標示](/guide/zh/access_tailscale_10_policy.webp)

   如果檔案裡已經有 `tagOwners`，不要再加一個，在原有的 `tagOwners` 裡加上下面這一項。

   ```json
   "tag:neutrino": ["autogroup:admin"]
   ```

## 建立 OAuth 用戶端

1. 在左側欄點選 **Settings**，再點選 **Trust credentials**，然後按 **+ Credential**。

   ![Trust credentials 頁，Credential 按鈕以紅框標示](/guide/zh/access_tailscale_11_trust.webp)

1. 選 **OAuth**。**Description** 填寫一個名稱，比如 `neutrino`，再按 **Continue**。

   ![New credential 頁，OAuth 和 Continue 以紅框標示](/guide/zh/access_tailscale_12_new.webp)

1. 在 **Keys** 下找到 **Auth Keys**，勾選 **Write**。在下面的 **Tags** 裡選 `tag:neutrino`。其他權限都不要勾選。

   ![Auth Keys 勾選了 Write，Tags 裡選了 tag:neutrino](/guide/zh/access_tailscale_13_scope.webp)

1. 按頁面下面的 **Generate credential**。

   ![Generate credential 按鈕以紅框標示](/guide/zh/access_tailscale_14_generate.webp)

1. 視窗顯示 **Client ID** 和 **Client secret**。複製兩項，因為金鑰只完整顯示這一次。然後按 **Done**。

   ![Credential created 視窗，用戶端 ID 和金鑰已塗黑](/guide/zh/access_tailscale_15_created.webp)

## 把中樞加入 tailnet

1. 在面板左側欄點選 **外部存取**，按 **新增外部存取**，勾選 **Tailscale**，再按視窗下面的 **關閉**。

   ![新增外部存取的清單，Tailscale 以紅框標示](/guide/zh/access_tailscale_01_add.webp)

1. 開啟 **Tailscale** 卡片的 **啟用** 開關，再按 **套用外部存取**。下面會出現 **設定**。

   ![Tailscale 卡片的啟用開關以紅框標示](/guide/zh/access_tailscale_02_enable.webp)

1. 在 **設定** 裡，**用戶端 ID** 填寫 Client ID，**標籤** 填寫 `tag:neutrino`，**用戶端金鑰** 填寫 Client secret，再按 **儲存 OAuth 用戶端**。中樞先向 Tailscale 核對這個用戶端，通過後儲存，再加入 tailnet。

   ![填好的設定，儲存 OAuth 用戶端按鈕以紅框標示，圖裡的值是範例](/guide/zh/access_tailscale_03_oauth.webp)

1. 等待 **Tailscale** 標題旁顯示 **已連線**。**拓樸** 裡顯示中樞、tailnet 裡的裝置和區域網路。

   ![Tailscale 顯示已連線，拓樸裡連著兩台裝置](/guide/zh/access_tailscale_04_connected.webp)

各狀態的含義如下。

| 狀態                 | 含義                                                  |
| -------------------- | ----------------------------------------------------- |
| **未連線**           | Tailscale 卡片已關閉                                  |
| **未加入**           | 中樞還沒有加入 tailnet，也沒有儲存完整的 OAuth 用戶端 |
| **保險庫已鎖定**     | 中樞無法讀取用戶端金鑰                                |
| **正在連線**         | 中樞正在加入，還沒有取得位址                          |
| **已連線**           | 中樞已加入 tailnet                                    |
| **OAuth 用戶端遭拒** | Tailscale 不接受這個用戶端 ID 或金鑰                  |
| **標籤不被允許**     | 這個 OAuth 用戶端不能分配填寫的標籤                   |
| **連不上控制伺服器** | 中樞無法連線 Tailscale                                |

出現 **標籤不被允許** 時，檢查三處標籤是否一樣：策略檔案，OAuth 用戶端的 **Tags**，面板上的 **標籤**。

## 連線用戶端

你不需要在用戶端上填寫 key。用戶端第一次使用 Tailscale 時，中樞用 OAuth 用戶端給它產生一個只能使用一次的 key。

開啟用戶端的 **中樞** 頁，中樞那一行下面顯示 **虛擬網路 Tailscale · 未使用**。按這一行的 **配置**，在 **虛擬網路** 下開啟 **使用**，再按 **儲存**。在 Android 上第一次連線時，系統會彈出 **網路連線要求**，按 **確定**。

![設定對話框，虛擬網路下的使用開關以紅框標示](/guide/zh/access_tailscale_08_client_connect.webp "開啟 使用")
![中樞那一行顯示已連線 · Tailscale，下面顯示虛擬網路 Tailscale 已連線和位址](/guide/zh/access_tailscale_09_client_connected.webp "顯示 已連線")

虛擬網路這一行顯示 **已連線** 和位址，就說明連線成功。Tailscale 控制台的 **Machines** 頁裡，每個用戶端都會顯示在中樞旁邊。

如果用戶端要換用 NetBird 或 EasyTier，先在 **配置** 裡關閉 **使用** 並儲存。等虛擬網路這一行顯示 **未使用** 後，再在 **使用** 旁邊選擇。

## 後續維護

**節點** 一欄列出 tailnet 裡的每台裝置。

**網路** 頁 **開放範圍** 裡這個虛擬網路的開關預設開啟。關閉後，tailnet 裡的裝置無法連線中樞。

**區域網路路由** 列出中樞所在的子網。如果你要讓 tailnet 裡的裝置存取這些子網，在控制台的 **Machines** 裡開啟中樞那一行的選單，選 **Edit route settings**，核准每個子網，步驟見[存取沒有安裝被控端的裝置](/zh-tw/deploy/without_agent)。

![區域網路路由一欄](/guide/zh/access_tailscale_05_routes.webp)

如果你要更換金鑰，在 **用戶端金鑰** 一行按 **取代**，貼上新金鑰後按 **儲存 OAuth 用戶端**。如果你要刪除已儲存的金鑰，按 **忘記**，再在對話框裡按 **忘記**。中樞仍在 tailnet 裡，但在儲存新金鑰之前，新的用戶端無法加入。

如果你要離開，按 **離開**，再在對話框裡按 **離開**。中樞會離開 tailnet，並刪掉 OAuth 用戶端。這時只透過 Tailscale 連線的裝置無法連線中樞。然後到控制台的 **Machines** 刪除中樞的舊記錄。

## 修改 Tailscale 分配的位址

中樞報 `overlay_subnet_overlap`，說 Tailscale 的位址和這個系統的網路或另一個虛擬網路重疊時，你要在 Tailscale 控制台裡給中樞換一個位址。中樞不修改 Tailscale 那邊的設定。Tailscale 的位址在 `100.64.0.0/10` 裡，NetBird 的也是。

1. 用管理員帳號登入 Tailscale 控制台，開啟 **Machines** 頁。
1. 開啟中樞那一行的選單，選修改 IPv4 位址的那一項，填寫 `100.64.0.0/10` 裡一個不重疊的位址，再儲存。
1. 回到面板，等待 **Tailscale** 標題旁重新顯示 **已連線**。

如果要讓以後加入的裝置都從一個較小的網段取位址，可以在策略檔案的 `nodeAttrs` 裡設定 `ipPool`。詳細說明見 [Tailscale 的文件](https://tailscale.com/kb/1304/ip-pool)。
