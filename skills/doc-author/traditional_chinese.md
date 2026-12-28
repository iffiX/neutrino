# Traditional Chinese register

A `zh-tw` page reads as a page a technical writer in Taiwan wrote: Traditional
characters, Taiwan's computing vocabulary and Taiwan's punctuation. It translates
the Chinese page, and the English page is read beside it to check the meaning.
A page converted character by character from Simplified keeps Mainland words
such as 軟件, 網絡 and 默認, and a Taiwan reader spots them in the first line.

## Authorities

| Guide | What it settles here |
| --- | --- |
| Microsoft Traditional Chinese (Taiwan) Style Guide and Microsoft Terminology (zh-TW) | the step shape, the address form, the interface vocabulary: 檔案, 設定, 預設, 連接埠, 對話框, 工作階段 |
| 教育部《重訂標點符號手冊》 | the full-width marks, 「」 and 『』 quotes, the 、 between list items |
| 國家教育研究院 樂詞網 | a computing term the other sources leave open |
| 中文文案排版指北 | spacing between Han characters, Latin words and numbers |
| `chinese.md` in this folder | sentence length, banned shapes, manual anti-patterns; every rule there holds here, in Traditional characters |
| [ui_text.md](../core-code-author/design/ui/ui_text.md), "The fixed names in every language", column zh-TW | every product and feature name |

## Voice

| Rule | Reason |
| --- | --- |
| The reader is 你 throughout, never 您; the writer is absent: no 我們, 讓我們, 筆者. | Taiwan's software documentation uses 你 for a step, and a page switching between the two forms reads as two authors. |
| Present tense; nothing the product did or will do. | The page describes the product as it is. |
| A step is one imperative action: 按 **儲存**。, 在 **網路** 頁選擇 **伺服器**。 A condition or a location comes first: 如果……, 在……裡. | The reader finds the action at the same place in every step. |
| A result sentence uses 會 or 這時: 分頁會顯示 **執行中**。, 這時安裝完成。 | A result without 會 reads as a second instruction. |
| A program does what it performs: 傳回, 寫入, 啟動, 停止, 以錯誤碼拒絕. It never 等待, 想要, 詢問, 回答 or 決定. | Volition handed to a program hides which component acts. |
| No 被 sentence; the actor is the subject. | Taiwan writing avoids the 被 passive as much as Mainland writing does, and it hides the actor. |
| A clause is at most 20 characters, 30 to 39 only when unambiguous, never 40; a comma-chained sentence is at most 100 characters; a paragraph is at most seven lines, best four. | The same limits as `chinese.md`, so the two pages keep one rhythm. |

## Words

The right-hand word is the one to write. A bold interface label is copied from
the zh-TW catalog, whatever this table says.

| Do not write (Mainland or calque) | Write |
| --- | --- |
| 軟件, 硬件, 程序 (a program) | 軟體, 硬體, 程式 |
| 網絡, 局域網, 網口, 網卡 | 網路, 區域網路, 網路埠, 網路卡 |
| 端口, 埠 alone | 連接埠 |
| 文件 (a file), 文件夾, 文檔 | 檔案, 資料夾, 文件 |
| 默認, 設置, 配置 (as a noun) | 預設, 設定; the Configure button stays **配置** |
| 信息, 數據, 內存, 硬盤 | 資訊 or 訊息, 資料, 記憶體, 硬碟 |
| 服務器, 服務端, 客戶端 | 伺服器, 伺服器端, 用戶端 |
| 網關, 隧道, 令牌, 憑據, 口令 | 閘道, 通道, 權杖, 認證資訊, 通關密語 |
| 賬戶, 賬號 | 帳戶 (a system account), 帳號 (a vendor account) |
| 訪問 | 存取; 連上 for reaching a network |
| 應用 (an app) | 應用程式; 套用 when it means apply |
| 標籤頁, 標籤 (a module tab) | 分頁; 標籤 stays for a badge, a Tailscale tag or an image tag |
| 彈窗 | 對話框 |
| 終端 | 終端機 |
| 會話 | 工作階段 |
| 進程, 實例, 腳本 written 指令碼 | 處理程序, 執行個體, 腳本 |
| 鏡像 (a container image), 倉庫, 卷 | 映像檔, 儲存庫, 磁碟區; 鏡像來源 stays for a mirror |
| 二維碼, 掃碼 | QR 碼, 掃描 QR 碼 |
| 地址 | 位址; 網址 for a web address; 電子郵件地址 stays |
| 域名, 子域名 | 網域, 子網域 |
| 命令, 命令行 | 指令, 命令列 |
| 卸載 (remove software) | 解除安裝; 卸載 stays for unmounting a share |
| 退出 (a program), 退出登錄, 退出碼 | 結束, 登出, 結束代碼; 離開 for leaving a hub or a network |
| 重啟, 生成, 創建, 添加, 新建 | 重新啟動, 產生, 建立, 新增, 新增 |
| 打印 (to a terminal) | 顯示 |
| 本地 (this computer) | 本機 |
| 上報, 識別, 握手 | 回報, 辨識, 交握 |
| 證書, 協議, 共享 (a file share) | 憑證, 協定, 共用 |
| 筆記本 (a laptop), 台式機 | 筆電, 桌機 |
| 這一屏, 下一屏 | 這個畫面, 下一個畫面 |
| 故障排查 | 疑難排解 |
| 安卓 | Android |
| 視頻, 屏幕, 菜單, 窗口, 鼠標 | 影片, 螢幕, 選單, 視窗, 滑鼠 |
| 通過 (by means of) | 透過; 通過 stays for passing a check |
| 經 (via a way in) | 經由 |
| 臺 as a measure word | 台: 一台電腦, 這台中樞 |
| 項目, 插件, 緩存, 默認瀏覽器 | 專案, 外掛, 快取, 預設瀏覽器 |
| 嚮導 (a setup wizard) | 精靈: 設定精靈 |
| 身份 | 身分: 以這個帳戶的身分執行 |
| 紀錄 (a stored record, a DNS record) | 記錄, as the interface writes it |
| 點 (to click) | 點選: 點選 **服務**; 按 stays for a button |
| 公網 (an address or IP) | 公用: 公用位址, 公用 IP; 公開 for a web address: 公開網址 |
| 校驗值 (a file checksum) | 檢查碼; 雜湊值 for a stored password or token hash |
| 標紅 (in a picture caption) | 以紅框標示 |
| 64 位 | 64 位元 |
| 自定義 | 自訂 |
| 丟失 | 遺失 |

The banned words of `chinese.md` hold in Traditional form: 賦能, 閉環, 打通,
落地, 生態, 極致, 一站式 and the rest. The same holds for its banned shapes:
不是……而是……, 反問句, 排比, 結尾總結 and 隱喻動作.

## Punctuation and spacing

| Rule | Reason |
| --- | --- |
| Full-width marks in a Chinese sentence: ，。、；：？！ and （）. A sentence wholly in English keeps half-width marks. | 教育部 punctuation; half-width marks in Han text break the line rhythm. |
| Quotes are 「」, inner quotes 『』; never “ ” or ‘ ’. | Taiwan's standard quotes. A macOS folder reads 「應用程式」. |
| One half-width space between Han characters and a Latin word or a number: 在 Windows 上, 8 個字元, 一個 QR 碼. No space next to a full-width mark. | 中文文案排版指北. |
| A bold label has a space on each side when Han text touches it: 按 **儲存**，再……. A full-width mark after it takes no space. | Markdown needs the space to close the bold, and the page then reads evenly. |
| A number and its unit take a space: 10 MB, 500 ms; % and ° take none. | 排版指北. |
| No em dash and no 「——」 inside a sentence; a comma, a period or parentheses do the work. | The dash is the strongest machine tell, and this repository bans it in every language. |
| A numeric range is written 3 到 5 天. | One form across the site. |

## What stays as is

| Item | Rule |
| --- | --- |
| Code blocks and inline code | Byte-identical to the Chinese page; a placeholder there is English kebab-case, such as `<hub-address>`. Only the tab title of a `::: code-group` fence, such as `[國內版 Linux、macOS]`, is translated. |
| Program output | What the program prints. `nclient`, `nhub` and `nagent` print English, and a `text` block shows it unchanged. |
| An interface label of the product | Bold, copied from `hub/frontend/src/locales/zh-TW/`, `client/desktop/frontend/locales/zh-TW.json`, the Android and iOS app catalogs, or the share page's zh-TW strings. A label holding a value, such as `更新到 {version}`, keeps the value of the Chinese page. |
| A third-party screen that exists only in Simplified Chinese | The label stays bold, exactly as the screen shows it, in Simplified characters. When its words differ from Taiwan usage, the Taiwan wording follows in full-width brackets: **隧道列表**（通道清單）. |
| A third-party screen that also exists in Traditional Chinese | The label the Traditional screen shows: iOS **隱私權與安全性**, macOS **輔助使用**, Gitea **建立儲存庫**. |
| A list of interface languages | Each language by its own name as the picker shows it: 简体中文, 繁體中文, English, 日本語, 한국어, Türkçe, Русский, Deutsch. A step choosing the page's language selects **繁體中文**. |
| Product, vendor and program names | Their own spelling: NetBird, Tailscale, Cloudflare Tunnel, SakuraFrp, frps, cc-switch; 思源筆記 for SiYuan. |
| English left in the Chinese page | Kept where the interface shows English (**Setup Keys**, `AI agent`), as the Chinese page keeps it. |

## Headings and anchors

| Rule | Reason |
| --- | --- |
| A heading translates the Chinese heading, keeps its level and count, ends without punctuation and holds no bold. | `check_translations.py` compares headings one to one, and the sidebar shows them. |
| A sidebar entry that opens a page reads exactly as that page's H1. | The reader sees one name in the sidebar and on the page. |
| An anchor is the translated heading as VitePress writes it: Han characters kept, spaces and marks such as ： turned into `-`. A link writes `/zh-tw/hub/agents#喚醒`, from the zh-tw heading, never from the Simplified one. | A Simplified anchor points nowhere on a Traditional page. |
| A link to another page goes to the same page under `/zh-tw/`; an outside link stays. | The reader stays in one language. |
