---
description: "微子中樞幫你經由 Cloudflare 連回家裡，用你自己的網域，沒有公用 IP 也能讓手機和筆電在外面存取家裡的電腦。"
---

# Cloudflare Tunnel

Cloudflare Tunnel 是 Cloudflare 的通道服務。中樞執行 cloudflared，它和 Cloudflare 的網路保持連線，用戶端經由你網域下的一個主機名稱連到中樞。中樞自己建立通道和這個主機名稱的 DNS 記錄。裝置和中樞之間的內容已加密，Cloudflare 無法讀取。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| 免費帳號的額度 | 數值                               |
| -------------- | ---------------------------------- |
| 通道           | 免費帳號可以使用，中樞使用 1 條    |
| 網域           | 要一個已新增到 Cloudflare 的網域   |
| 讀取日期       | 2026-12-24，以 Cloudflare 官網為準 |

開始之前，你要有一個 Cloudflare 帳號，並把一個網域新增到這個帳號。只開啟 Cloudflare Tunnel 時，中樞不產生[應用程式分享](/zh-tw/share/web_share)的連結。

## 建立 API 權杖

中樞用 API 權杖建立通道和 DNS 記錄。這個權杖要有三項權限：Account / Cloudflare Tunnel / Edit，Zone / DNS / Edit，Zone / Zone / Read。

1. 登入 [Cloudflare](https://dash.cloudflare.com/)，開啟使用者設定，在 **API credentials** 下點選 **API tokens**，再按 **Create token**。

   ![API tokens 頁，Create token 按鈕以紅框標示](/guide/zh/access_cloudflare_10_tokens.webp)

1. **Token name** 填寫 `neutrino`。在 **Policies** 的區域權限裡保持 **Include** 和 **All zones**，也可以只選你的網域。在搜尋框輸入 `DNS`，勾選 **DNS** 一行的 **Edit** 和 **Zone** 一行的 **Read**。

   ![區域權限，DNS 的 Edit 和 Zone 的 Read 已勾選並以紅框標示](/guide/zh/access_cloudflare_11_zone_policy.webp)

1. 按 **Add new policy**，加一條帳戶權限。保持 **Include** 和 **All accounts**，在搜尋框輸入 `Cloudflare Tunnel`，勾選 **Cloudflare Tunnel** 一行的 **Edit**。**Token expiration** 保持 **No expiration**。

   ![帳戶權限，Cloudflare Tunnel 的 Edit 已勾選並以紅框標示](/guide/zh/access_cloudflare_12_account_policy.webp)

1. 進入 **Token Summary** 頁，核對兩條權限，再按 **Create Token**。

   ![Token Summary 頁列出兩條權限，Create Token 按鈕以紅框標示](/guide/zh/access_cloudflare_13_summary.webp)

1. 複製頁面顯示的權杖。權杖只顯示這一次。

## 在面板上開啟

1. 在面板左側欄點選 **外部存取**，按 **新增外部存取**，勾選 **Cloudflare Tunnel**，再按視窗下面的 **關閉**。

   ![新增外部存取的清單，Cloudflare Tunnel 以紅框標示](/guide/zh/access_cloudflare_01_add.webp)

1. 開啟 **Cloudflare Tunnel** 卡片的 **啟用** 開關，再按 **套用外部存取**。卡片下面出現 **狀態** 和 **設定**，狀態顯示 **未設定**。

   ![Cloudflare Tunnel 卡片的啟用開關以紅框標示](/guide/zh/access_cloudflare_02_enable.webp)

1. 把權杖貼到 **API 權杖**，再按 **套用 Cloudflare Tunnel**。中樞向 Cloudflare 核對權杖，通過後儲存，並在 **網域名稱** 裡列出權杖能讀的網域。

   ![API 權杖一行以紅框標示，圖裡的權杖是範例](/guide/zh/access_cloudflare_03_token.webp)

1. **網域名稱** 選你的網域，**子網域名稱** 填寫一個名稱，比如 `hub`。下面會顯示完整主機名稱，比如 `hub.example.com`。再按 **套用 Cloudflare Tunnel**。中樞建立通道和這個主機名稱的 DNS 記錄，然後連線。

   ![選了 example.com，子網域是 hub，套用 Cloudflare Tunnel 按鈕以紅框標示](/guide/zh/access_cloudflare_04_domain.webp)

1. 等待狀態變成 **已連線**。**用戶端連線位址** 顯示 `cf://` 加主機名稱，**連線** 顯示 cloudflared 連著的 Cloudflare 機房。

   ![狀態顯示已連線，用戶端連線位址是範例](/guide/zh/access_cloudflare_05_connected.webp)

各狀態的含義如下。

| 狀態                 | 含義                                                      |
| -------------------- | --------------------------------------------------------- |
| **已關閉**           | Cloudflare Tunnel 卡片已關閉                              |
| **未設定**           | 還沒有儲存權杖，或還沒有選擇網域和子網域                  |
| **保險庫已鎖定**     | 中樞無法讀取權杖                                          |
| **連線中**           | cloudflared 在執行，還沒有連上 Cloudflare                 |
| **已連線**           | cloudflared 至少連著一個 Cloudflare 機房                  |
| **權杖遭拒**         | Cloudflare 不接受這個權杖。檢查權杖的三項權限             |
| **主機名稱已被占用** | 這個主機名稱已有一條不是中樞建立的 DNS 記錄。換一個子網域 |
| **發生錯誤**         | cloudflared 停止執行了                                    |

中樞不會替換不是它建立的 DNS 記錄，因為這條記錄可能屬於你的網站或其他服務。

## 驗證連線

已加入的裝置會自動取得這個位址，你不用重新加入。在用戶端中樞那一行按 **詳細資訊**。如果 **各條通路** 裡 Cloudflare 那一行顯示 **交握完成**，就表示設定成功。

![用戶端詳情的各條通路，Cloudflare 一行以紅框標示](/guide/zh/access_cloudflare_30_client_paths.webp)

## 後續維護

- **更換主機名稱：** 選擇新的網域或子網域，再按 **套用 Cloudflare Tunnel**。中樞建好新的 DNS 記錄後，刪除舊的那條。
- **暫停使用：** 關閉卡片的 **啟用**，cloudflared 停止執行，通道和 DNS 記錄都會保留。
- **不再使用：** 在 **API 權杖** 一行按 **忘記**，再在對話框裡按 **忘記**。中樞會在 Cloudflare 刪除通道和它的 DNS 記錄，透過 Cloudflare 連線的用戶端會中斷。權杖本身要到 Cloudflare 的 **API tokens** 頁刪除。
- **更換權杖：** 在 **API 權杖** 一行按 **取代**，貼上新權杖後按 **套用 Cloudflare Tunnel**。

只透過 Cloudflare Tunnel 連線的用戶端，在你關閉這種方式後無法再連線到中樞。之後它要經由其他方式連上中樞一次，才能再拿到這個位址。
