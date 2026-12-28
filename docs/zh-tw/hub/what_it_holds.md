---
description: "微子中樞把金鑰和密碼加密存在你自己的電腦上，這一頁列出它儲存什麼、主動連線哪些外部位址。"
---

# 資料和對外連線

中樞把金鑰和密碼加密儲存在你自己的電腦上，並主動連線下面列出的外部位址。下面的內容都不需要你操作。

你的檔案、Gitea 儲存庫和容器的磁碟區保留在各自的電腦上，不進入中樞。中樞不記錄分享訪客的身分和位址。

## 儲存的資料

| 資料                                                              | 儲存方式                           | 誰能讀取                                                        |
| ----------------------------------------------------------------- | ---------------------------------- | --------------------------------------------------------------- |
| **認證資訊** 頁的 **SSH 金鑰**、**登入資訊**、**權杖**            | 儲存在保險庫，儲存後不再顯示       | 執行中的中樞；這台電腦的管理員                                  |
| **中樞產生的** 一節：**SMB 密碼**、**遠端桌面密碼**、**SSH 金鑰** | 儲存在保險庫，每個系統一組         | 密碼能在這一節 **顯示**，每次顯示都記錄日誌；SSH 金鑰只顯示指紋 |
| 外部存取用到的第三方金鑰，見表後的清單                            | 儲存在設定目錄，用保險庫金鑰加密   | 執行中的中樞；這台電腦的管理員                                  |
| 面板密碼                                                          | 只儲存雜湊值                       | 無法讀取                                                        |
| 用戶端、被控端                                                    | 權杖只儲存雜湊值，另外儲存公開金鑰 | 無法讀取                                                        |
| 加入連結、分享連結                                                | 只儲存雜湊值                       | 面板無法再次顯示                                                |
| AI 訂閱的登入檔案                                                 | 儲存在狀態目錄，不包含在備份裡     | 這台電腦的管理員                                                |

![認證資訊頁的中樞產生的一節，密碼遮住](/guide/zh/hub_what_it_holds_05_generated.webp)

外部存取儲存下面這些第三方金鑰。

- 虛擬網路：NetBird 的 setup key，EasyTier 的網路密碼和控制台位址，Tailscale 的 OAuth 用戶端金鑰。
- frp：自己的 frp 伺服器的權杖，SakuraFrp 的存取金鑰，OpenFrp 和 ChmlFrp 登入後得到的認證資訊。ChmlFrp 只儲存輕爪帳號的重新整理權杖。
- DDNS：Cloudflare 的 API 權杖，阿里雲的 AccessKey Secret，DNSPod 的 SecretKey，或者 Hurricane Electric 的 DDNS 金鑰。AccessKey ID 和 SecretId 不加密。
- Cloudflare Tunnel：API 權杖和通道權杖。

frpc 和 cloudflared 執行時讀取的檔案裡也有權杖。這些檔案和 Tailscale 的節點金鑰都儲存在狀態目錄，只有管理員能讀取。

保險庫用精靈裡設定的 **保險庫通關密語** 加密。如果你要更換通關密語，執行 `sudo nhub vault rekey`。

這台電腦儲存一個工作金鑰，所以中樞執行時不用輸入通關密語。只有管理員能讀取這個金鑰，在 Linux 和 macOS 上是 root，在 Windows 上是 SYSTEM 和管理員。

在 EasyTier 控制台模式下，權杖寫在處理程序的啟動指令裡，這台電腦的本機帳戶都能讀取。

中樞金鑰加密後儲存在備份裡，所以換電腦還原後，裝置不用重新加入。

這些內容儲存在下面兩個目錄裡。

| 目錄 | Linux                   | macOS                                              | Windows                              |
| ---- | ----------------------- | -------------------------------------------------- | ------------------------------------ |
| 設定 | `/etc/neutrino/hub`     | `/Library/Application Support/Neutrino/hub/config` | `C:\ProgramData\Neutrino\hub\config` |
| 狀態 | `/var/lib/neutrino/hub` | `/Library/Application Support/Neutrino/hub/state`  | `C:\ProgramData\Neutrino\hub\state`  |

在 Windows 上，安裝程式會檢查 `C:\ProgramData\Neutrino` 下的目錄。如果某個目錄是別的帳戶建立的，或者是一個連結，安裝程式會給它改名，再建立這個目錄。所以不能用目錄聯接（junction）把這些目錄移到別的磁碟。

## 中樞發起的連線

中樞自身發起的連線如下。

| 時機                                                                                    | 連線目標                                                                                                                                                                                                                                          |
| --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 檢查和安裝更新時                                                                        | GitHub、CNB                                                                                                                                                                                                                                       |
| 每天讀取一次各應用程式的版本清單時；某個應用程式還沒有版本清單時，一小時後再讀一次      | 各應用程式的發布方，多數是 api.github.com                                                                                                                                                                                                         |
| 安裝應用程式、更換版本，檔案先下載到中樞時                                              | 發布方和鏡像站：GitHub、nodejs.org、npmmirror、USTC 鏡像站、微軟、dl.gitea.com、release.liuyun.io、SourceForge、code.kimi.com，每次下載選擇最快的來源                                                                                             |
| 為另一種系統的被控端取得安裝套件時                                                      | GitHub、CNB                                                                                                                                                                                                                                       |
| **容器** 列出映像檔的標籤時                                                             | Docker Hub                                                                                                                                                                                                                                        |
| 執行 NetBird、EasyTier、Tailscale 時                                                    | NetBird 的管理伺服器；EasyTier 控制台或你填寫的引導節點；Tailscale 的協調伺服器 controlplane.tailscale.com 和它的中繼伺服器                                                                                                                       |
| 儲存 Tailscale 的 OAuth 用戶端、中樞加入 tailnet、產生用戶端連結、用戶端加入 tailnet 時 | api.tailscale.com，用來產生一次性金鑰                                                                                                                                                                                                             |
| 開啟自己的 frp 伺服器後                                                                 | 你填寫的伺服器                                                                                                                                                                                                                                    |
| 登入或重新整理 SakuraFrp、OpenFrp、ChmlFrp 時                                           | api.natfrp.com；api.openfrp.net、access.openfrp.net；輕爪帳號 account-api.qzhua.net、cf-v2.uapis.cn；清單裡的每台伺服器（用來測量延遲）                                                                                                           |
| 開啟 SakuraFrp、OpenFrp 或 ChmlFrp，並選擇一條通道後                                    | 這條通道所在的伺服器                                                                                                                                                                                                                              |
| 執行 SSH 中繼時                                                                         | 你的 VPS                                                                                                                                                                                                                                          |
| 開啟 DDNS 後每 5 分鐘一次，儲存設定時也連線                                             | 查詢公用 IPv4 的服務：依次嘗試 1.1.1.1、api.ipify.org、ipv4.icanhazip.com，都沒有結果時再試 myip.ipip.net、ddns.oray.com、ipv4.ddnspod.com；你選擇的服務商：api.cloudflare.com、alidns.aliyuncs.com、dnspod.tencentcloudapi.com 或 dyn.dns.he.net |
| 應用套用或忘記 Cloudflare Tunnel 的 API 權杖時；中樞啟動後讀取一次網域清單              | api.cloudflare.com                                                                                                                                                                                                                                |
| 開啟 Cloudflare Tunnel 後                                                               | Cloudflare 的邊緣網路，cloudflared 一直保持連線                                                                                                                                                                                                   |
| AI 閘道轉送請求時                                                                       | 你新增的提供者，或訂閱帳號所屬的服務                                                                                                                                                                                                              |
| 開啟代理後                                                                              | 你的出口；參照位址，預設是 www.msftconnecttest.com；按 **更新 geodata** 時連線 GitHub                                                                                                                                                             |

## 不由中樞發起的連線

部分檔案由安裝應用程式的系統直接下載，來源是 npm 來源、容器鏡像站、PyPI 和 CTAN 鏡像站。

訪客開啟分享連結時，瀏覽器從分享站點載入頁面，再連線你的連線連接埠。

系統的 DNS 和時間同步由作業系統負責。

上面的表只列出微子·中樞自身的連線。安裝套件附帶的程式和各應用程式還連線哪些位址，見它們各自的說明。
