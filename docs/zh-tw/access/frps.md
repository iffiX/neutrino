---
description: "微子中樞連線你自己伺服器上的 frps，家裡不用公用 IP，手機和筆電在外面也能連回家，訪客也能開啟分享連結。"
---

# 自己的 frp 伺服器

自己的 frp 伺服器是裝置經過你的 frps 連線中樞的外部存取方式。frp 是開源的連接埠轉送程式，frps 是它的伺服器端。中樞執行 frpc 登入你的 frps，讓 frps 開啟一個 TCP 連接埠，裝置連線這個連接埠就能連到中樞。

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

裝置和中樞之間的內容已加密，frps 無法讀取。外部網路的訪客也能開啟分享連結。你要有一台有公用位址的伺服器，並且能在上面安裝程式、修改防火牆。中樞不在這台伺服器上執行任何指令，下面的設定要你自己完成。

## 在伺服器上執行 frps

下面以 Linux 伺服器為例。frps 在 7000 連接埠接受 frpc 登入，中樞讓它開啟的對外連接埠是 8443。

1. 開啟 frp 的[發布頁](https://github.com/fatedier/frp/releases)，下載和伺服器系統對應的壓縮檔，再解壓縮。中樞內建的 frpc 是 0.71.1 版，下面的指令用同一個版本和 amd64 的壓縮檔，ARM 伺服器換成 arm64 的壓縮檔。

   ```bash
   curl -LO https://github.com/fatedier/frp/releases/download/v0.71.1/frp_0.71.1_linux_amd64.tar.gz
   tar -xzf frp_0.71.1_linux_amd64.tar.gz
   sudo install frp_0.71.1_linux_amd64/frps /usr/local/bin/frps
   sudo mkdir -p /etc/frp
   ```

1. 產生一個權杖，複製輸出的字串。中樞和 frps 用它互相驗證。

   ```bash
   openssl rand -hex 16
   ```

1. 新增 `/etc/frp/frps.toml`，寫入下面三行。把 `<token>` 換成上一步的權杖。`allowPorts` 只允許 frpc 開啟 8443 連接埠。

   ```toml
   bindPort = 7000
   auth.token = "<token>"
   allowPorts = [{ single = 8443 }]
   ```

1. 新增 `/etc/systemd/system/frps.service`，讓 frps 開機啟動，中斷後自動重新啟動。

   ```ini
   [Unit]
   Description=frps
   After=network-online.target

   [Service]
   ExecStart=/usr/local/bin/frps -c /etc/frp/frps.toml
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

1. 啟動 frps。

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now frps
   ```

1. 放行 TCP 7000 和 TCP 8443，伺服器的防火牆和服務商控制台的安全群組都要放行。如果伺服器使用 ufw，執行下面的指令。

   ```bash
   sudo ufw allow 7000/tcp
   sudo ufw allow 8443/tcp
   ```

## 在面板上連線 frps

1. 在面板左側欄點選 **外部存取**，按 **新增外部存取**，勾選 **自己的 frp 伺服器**，再按視窗下面的 **關閉**。

   ![新增外部存取的清單，自己的 frp 伺服器以紅框標示](/guide/zh/access_frps_01_add.webp)

1. 開啟 **自己的 frp 伺服器** 卡片的 **啟用** 開關，再按 **套用外部存取**。

   ![自己的 frp 伺服器卡片的啟用開關以紅框標示](/guide/zh/access_frps_02_enable.webp)

1. 卡片下面出現 **狀態** 和 **設定**，狀態顯示 **未設定**。

   ![狀態一節顯示未設定](/guide/zh/access_frps_03_status.webp)

1. 在 **伺服器位址** 填寫伺服器的主機名稱或 IP 位址。**伺服器連接埠** 是 frps 的 `bindPort`，保持 7000。**對外連接埠** 是 `allowPorts` 裡的連接埠，保持 8443。然後在 **權杖** 貼上 frps 的權杖。

   ![伺服器位址輸入框以紅框標示](/guide/zh/access_frps_10_host.webp "填寫 伺服器位址")
   ![權杖一行以紅框標示](/guide/zh/access_frps_11_token.webp "貼上 權杖")

1. 如果你要給 frpc 和 frps 之間的連線再加一層 TLS，開啟 **TLS**。frps 預設同時接受 TLS 連線和普通連線。然後按 **套用自己的 frp 伺服器**。

   ![TLS 開關以紅框標示](/guide/zh/access_frps_12_tls.webp "開啟 TLS")
   ![套用自己的 frp 伺服器按鈕以紅框標示](/guide/zh/access_frps_13_apply.webp "按 套用自己的 frp 伺服器")

1. 等待狀態變成 **已連線**，一分鐘內會有結果。**用戶端連線位址** 是裝置使用的位址。

   ![狀態顯示已連線，用戶端連線位址是範例](/guide/zh/access_frps_14_connected.webp)

各狀態的含義如下，狀態裡的「節點」指你的 frps。

| 狀態                         | 含義                                                            |
| ---------------------------- | --------------------------------------------------------------- |
| **未設定**                   | 還沒有填寫 **伺服器位址**                                       |
| **保險庫已鎖定**             | 中樞無法讀取儲存的權杖                                          |
| **本機連接埠已有程式在使用** | 另一個程式佔用了中樞為 frpc 預留的本機連接埠                    |
| **連線中**                   | 第一次檢查還沒有完成，一分鐘內有結果                            |
| **已連線**                   | 從外部網路能連線到這台中樞                                      |
| **節點拒絕了通道**           | frps 沒有開啟對外連接埠，比如連接埠不在 `allowPorts` 裡         |
| **對外連接埠不通**           | frpc 在執行，但從外部網路連不上對外連接埠，檢查防火牆和安全群組 |
| **節點登入失敗**             | frps 不接受這個權杖                                             |
| **連不上節點**               | 中樞連不上 frps 的 `bindPort`，或連線已中斷                     |

狀態不對時，下面會顯示 frpc 最後一行輸出，處理辦法見[疑難排解](/zh-tw/reference/troubleshooting)。

## 驗證連線

已加入的裝置會自動取得這個位址，你不用重新加入。關閉手機的 Wi-Fi，用行動網路開啟用戶端，在中樞那一行按 **詳細資訊**。如果 **各條通路** 裡 **自己的 frp** 那一行顯示 **交握完成**，就表示設定成功。

![用戶端詳情的各條通路，自己的 frp 一行以紅框標示](/guide/zh/access_frps_60_client_paths.webp)

## 後續維護

- **修改對外連接埠：** 先在 `frps.toml` 的 `allowPorts` 裡加上新連接埠，重新啟動 frps，放行防火牆，再修改面板上的 **對外連接埠**。
- **更換權杖：** 修改 `frps.toml` 並重新啟動 frps，再在面板上按 **取代**，填寫新權杖後按 **套用自己的 frp 伺服器**。
- **暫停使用：** 關閉卡片的 **啟用**，再按 **套用外部存取**。設定會保留。
- **多台中樞共用一台 frps：** 每台中樞用不同的對外連接埠，比如 8443 和 8444。把它們都寫進 `allowPorts`，寫成 `[{ single = 8443 }, { single = 8444 }]`，重新啟動 frps，再放行新連接埠。
