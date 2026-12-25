"""The words of ``nclient`` in Traditional Chinese (zh-TW)."""

# What each typed refusal or failure code says.
CODE_WORDS = {
    "client_not_running": "用戶端沒有執行，先 nclient gui。",
    "resident_not_running": "用戶端沒有執行，先 nclient gui。",
    "busy": "仍在處理上一個請求",
    "crashed": "上一個請求在這台電腦上失敗了",
    "root_refused": "nclient 以你自己的身分執行，不能用 root",
    "bundle_missing": "此安裝未包含 {binary}，請重新安裝用戶端",
    "unknown_terminal": "中樞沒有提供 {device_id} 的終端機",
    "permission_denied": "中樞沒有給這個用戶端 {kind} 權限",
    "agent_offline": "{device} 不在線上",
    "connect_failed": "中樞連不上那個服務（{reason}）",
    "connect_limit": "這個用戶端經中樞開著的連線太多了（{limit}）",
    "port_not_published": "那個系統現在沒有發布 {port} 連接埠",
    "admission_paused": "中樞暫停了新的加入；本用戶端 {retry_after_s} 秒後再試",
    "control_unavailable": "中樞正忙，沒有回應，請稍後再試。",
    "shell_unknown": "中樞那邊已經沒有這個終端機了",
    "terminal_input_failed": "用戶端結束了這個終端機：讀不到它的按鍵（{detail}）",
    "terminal_account_missing": "這個系統的終端機沒有啟用的帳戶，請到它的系統頁上啟用一個。",
    "account_not_enabled": "這個系統的終端機沒有啟用 {account}。",
    "key_missing": "{account} 的 SSH 伺服器沒有中樞發的金鑰，請重新套用這個模組。",
    "op_unknown": "這個被控端不能對檔案執行 {op}。",
    "session_not_owned": "這個工作階段屬於別人，且沒有共用",
    "session_unknown": "那個系統已不再保留這個工作階段",
    "account_unknown": "那個系統上沒有帳戶 {account}",
    "shell_program_unusable": "那個系統無法執行 {path}",
    "kind_unknown": "中樞版本太舊，打不開這個；請先更新中樞",
    "overlay_daemon_down": "本機的虛擬網路服務沒有執行；請重新安裝用戶端",
    "overlay_not_authorized": "本機沒有授權加入虛擬網路",
    "overlay_other_network": "本機已在另一個虛擬網路裡；先離開它再加入 {network}",
    "overlay_join_failed": "加入虛擬網路失敗：{detail}",
    "overlay_leave_failed": "離開虛擬網路失敗：{detail}",
    "overlay_routes_failed": "套用子網路由失敗：{detail}",
    "overlay_key_failed": "中樞沒有給出加入 {provider} 的 key；請先用別的方式連上中樞再試",
    "overlay_key_refused": "Tailscale 拒絕了這個 key：{detail}",
    "overlay_unknown": "這台中樞沒有執行能產生 key 的 {provider}",
    "tailscale_oauth_refused": "Tailscale 拒絕了中樞的 OAuth 用戶端：{detail}",
    "tailscale_tag_refused": "中樞的 OAuth 用戶端不能指派它的標籤：{detail}",
    "tailscale_unreachable": "中樞連不上 Tailscale：{detail}",
    "tailscale_not_configured": "中樞沒有儲存 Tailscale OAuth 用戶端",
    "overlay_network_invalid": "無效的虛擬網路名稱：中樞給出的名稱本用戶端不能使用",
    "overlay_peer_invalid": "無效的引導節點：中樞給出的位址本用戶端連不上",
    "overlay_secret_missing": "虛擬網路的金鑰沒有送到；請再試一次",
    "overlay_restart_failed": "虛擬網路服務無法重新啟動",
    "overlay_console_invalid": "無效的控制台位址：中樞給出的 EasyTier 控制台本用戶端用不了",
    "overlay_request_invalid": "無效的請求：虛擬網路服務看不懂這個請求；請更新用戶端",
    "overlay_missing": "這台中樞沒有發布虛擬網路",
    "overlay_no_address": "虛擬網路沒有及時給本機分配位址",
    "overlay_hub_unreachable": "中樞沒有及時經由虛擬網路回應",
    "overlay_engine_stopped": "虛擬網路已停止",
    "overlay_withdrawn": "中樞不再提供 {network}",
    "overlay_auto_connect_other": "{hub} 已在啟動時自動使用它的虛擬網路",
    "overlay_running_here": "本機已在執行 {engine}",
    "bench_busy": "中樞正在執行另一個測試，等它結束再試",
    "path_last": "至少要留一條通路開著",
    "test_missing": "這個中樞還沒有完成的測試",
    "export_failed": "報告沒能儲存：{detail}",
    "config_unwritable": "用戶端的設定寫不進去：{detail}",
    "clipboard_unreadable": "讀不到剪貼簿：{detail}",
    "clipboard_unwritable": "寫不進剪貼簿：{detail}",
    "web_token_missing": "中樞沒有給出這個網頁的權杖；請再試一次",
    "port_taken": "本機連接埠 {port} 已被占用，用 nclient app set 給這個入口換一個",
    "local_port_invalid": "連接埠要在 1024 到 65535 之間，{port} 不行",
    "app_in_use": "先停止這個應用程式：nclient app stop",
    "app_not_in_use": "先使用這個應用程式：nclient app use",
    "app_no_page": "這個應用程式沒有可以開啟的網頁",
    "unknown_app": "這個用戶端沒有這個應用程式",
    "setting_value_unknown": "{name} 不能設成 {value}，請看 nclient settings show",
    "ticket_spent": "中樞拒絕了這個連結：它已被用過或已過期；請離開這台中樞，用新連結重新加入",
    "mount_not_authorized": "這台電腦上的掛載未獲授權",
    "mount_timed_out": "系統十分鐘內沒有完成掛載，請再掛載一次",
    "mount_tooling_missing": "這台電腦上缺少掛載工具",
    "mount_request_invalid": "無效的掛載請求：{field} 不能用",
    "control_peer_refused": "正在執行的用戶端屬於另一個帳戶",
    "control_quit_only": "正在執行的用戶端屬於另一個帳戶；另一個帳戶的管理員只能讓它結束",
    "control_socket_unavailable": "用戶端在這個工作階段裡無法啟動",
    "control_channel_closed": "用戶端不再回應，請重新開啟它",
    "client_internal": "用戶端發生非預期的錯誤，請查看它的記錄檔",
    "client_disabled": "中樞已將本機停用",
    "link_missing": "貼上中樞用戶端頁面上的連結",
    "link_unreadable": "這不是加入連結，請從中樞複製整行",
    "link_incomplete": "此連結沒有中樞位址和權杖",
    "link_not_for_client": "這是被控端的連結",
    "enroll_refused": "中樞拒絕了這個連結，它可能已過期，請重新產生一個",
    "enroll_no_token": "中樞沒有傳回權杖",
    "hub_refused": "中樞拒絕了此用戶端的權杖",
    "hub_untrusted": "中樞的金鑰不符；中樞重設過的話就重新加入。",
    "hub_key_missing": "這份綁定來自 0.5，中樞已不再遷移；請用新連結重新加入中樞。",
    "binding_unknown": "這台中樞已沒有這個用戶端的紀錄，請用新連結重新加入",
    "role_mismatch": "中樞說這不是用戶端的連結",
    "hello_invalid": "無效的交握：中樞讀不懂這個用戶端，請更新用戶端",
    "unknown_hub": "此用戶端沒有加入那台中樞",
    "ambiguous_hub": "已加入多台中樞，用 --hub 指明其中一台：{hubs}",
    "no_exit_hub": "AI 工具只能指向已連線的中樞",
    "hub_unreachable": "連不上中樞",
    "hub_reply_unreadable": "用戶端讀不懂中樞的回應",
    "protocol_too_old": "此用戶端使用協定 {peer}，中樞接受 {min} 及以上，請升級用戶端",
    "protocol_too_new": "此用戶端使用協定 {peer}，中樞使用 {hub}，請先升級中樞",
    "no_endpoint": "中樞還沒有給你金鑰",
    "ai_tools_managed": "這是被管理的系統，請到中樞面板上它的系統頁設定它的 AI 工具。",
    "mountpoint_not_empty": "那個資料夾不是空的",
    "share_login_rejected": "使用者名稱或密碼不對，請重新掛載並重新填寫。",
    "share_hub_login_rejected": "中樞給的登入被拒絕了，請在面板檢查這個系統的檔案共用。",
    "share_access_denied": "登入被拒絕：密碼不對，或者這個帳號不能用這個共用。",
    "share_not_found": "主機上沒有這個共用。",
    "share_unreachable": "連不上主機，稍後會再試著掛載。",
    "share_session_conflict": "Windows 已經用另一個帳號連著這台伺服器，請先中斷那個連線。",
    "mountpoint_in_use": "另一個共用已設為掛載到 {path}",
    "credentials_missing": "儲存的登入資訊已遺失，請重新掛載並重新填寫",
    "fs_refused": "此帳戶不能使用那個資料夾",
    "client_held": "{account} 的用戶端正在這台電腦上執行；一台電腦同一時間只執行一個人的用戶端",
    "client_binary_invalid": "無效的程式：它不是已安裝的用戶端，用戶端的系統服務不為它服務",
    "client_not_holder": "用戶端的系統服務沒有接受這個用戶端；請結束用戶端後重新開啟",
    "files_adapter_unavailable": "檔案配接器無法啟動：{detail}；請檢查 NeutrinoClientDaemon 服務",
    "folder_open_failed": "檔案管理員打不開 {path}",
    "share_not_mounted": "先掛載這個共用：nclient file mount",
    "mountpoint_invalid": "無效的掛載路徑：請填家目錄下的資料夾，例如 ~/remote/share",
    "mountpoint_not_drive_letter": "請填一個未使用的磁碟機代號，例如 N:",
    "service_unknown": "中樞已不再發布那個服務",
    "rdp_not_shared": "那個桌面已不再共用",
    "vault_locked": "中樞的保險庫已鎖定，取不到此用戶端的金鑰",
    "rdp_no_desktop": "此工作階段沒有可供檢視器開啟的螢幕",
    "rdp_launch_failed": "RustDesk 檢視器無法啟動：{detail}",
    "rdp_no_address": "那個系統沒有發布可連線的位址",
    "rdp_viewer_open": "這個桌面已經開著一個檢視器，請先關閉它",
    "unsupported_platform": "這台電腦不支援此操作",
    "update_not_packaged": "這個用戶端不是發布的安裝套件，不會自行更新",
    "update_no_package": "最新發布裡沒有 {os} {arch} 的用戶端安裝套件",
    "update_declined": "沒有得到管理員授權，什麼都沒有安裝",
    "update_install_failed": "系統的安裝程式出錯結束（{exit_code}）",
    "update_pkexec_missing": "這台電腦沒有 pkexec，更新要經過它；請安裝 pkexec，或者手動安裝新版用戶端",
    "download_failed": "沒有發布站提供 {file}，請稍後再試",
    "gui_webkitgtk_missing": "視窗需要 WebKitGTK，請安裝：sudo apt install {packages}",
    "gui_webview2_missing": "視窗需要 {runtime}，請安裝後再試",
    "gui_wkwebview_missing": "視窗需要 pyobjc，請安裝：pip install {packages}",
    "ssh_entry_unknown": "{machine} 沒有給 {account} 開放 SSH",
    "ssh_jump_invalid": "無效的跳板主機：{field} 填得不對",
    "ssh_jump_name_taken": "已有名為 {name} 的跳板主機",
    "ssh_jump_unknown": "沒有名為 {name} 的跳板主機",
    "ssh_jump_via_unknown": "已連線的中樞裡沒有開放 SSH 的這個系統",
    "ssh_key_unwritable": "{machine} 的 SSH 金鑰寫不進去：{detail}",
    "transport_missing": "這份安裝缺少 neutrino_transport，請重新安裝用戶端",
    "transport_unavailable": "用戶端的傳輸程序沒有執行，請結束用戶端再重新開啟",
    "rdp_nobody_seated": "那個系統的螢幕前沒有人",
    "rdp_screen_not_allowed": "那個系統還不允許共用螢幕",
    "unknown_request": "用戶端無法辨識這個請求",
}

# The state tokens a row reports.
STATE_WORDS = {
    "installed": "就緒",
    "absent": "未安裝",
    "failed": "失敗",
    "unknown": "正在等待用戶端",
    "replaced": "已被另一個用戶端取代",
    "on": "已加入",
    "joining": "加入中",
    "leaving": "離開中",
}

# Where a mount record stands.
MOUNT_STATE_WORDS = {
    "queued": "正在等待用戶端",
    "mounting": "掛載中",
    "pending": "等待掛載",
    "mounted": "已掛載",
    "unmounting": "卸載中",
    "detached": "未掛載",
    "failed": "失敗",
}

# Every other line a command prints.
LINES = {
    "not_joined": "這個用戶端還沒有加入中樞",
    "quit_asked": "已請用戶端結束",
    "nothing_changed": "沒有變更",
    "no_terminal": "錯誤：沒有終端機可以回答；加上 --yes 再執行一次就不再確認",
    "exec_command_missing": "在 -- 後面寫命令，例如：nclient terminal exec <系統> -- uptime",
    "session_ambiguous": "{machine} 上有幾個工作階段都以 {prefix} 開頭；請多寫幾位：",
    "joined": "已加入 {url}，正在連線",
    "link_prompt": "貼上加入連結：",
    "leave_question": "離開 {hub}？它的轉送、掛載和檢視器都會結束 [y/N] ",
    "left": "已離開 {hub}",
    "panel_opening": "正在開啟 {hub} 的面板",
    "unknown_name": "沒有叫 {name} 的{what}，有這些：{names}",
    "unknown_name_none": "沒有叫 {name} 的{what}，一個也沒有",
    "ambiguous_name": "{name} 對得上不只一個{what}，請指明是哪個：{names}",
    "what_machine": "系統",
    "what_hub": "中樞",
    "what_app": "應用程式",
    "what_share": "共用",
    "what_entry": "入口",
    "what_account": "帳戶",
    "what_setting": "設定項目",
    "opening": "正在開啟 {address}",
    "forwarding": "已轉送 {address}",
    "stopped": "已停止 {app}",
    "port_value_invalid": "--port 要寫成 <入口>=<連接埠>，不是 {value}",
    "port_missing": "至少寫一個 --port <入口>=<連接埠>",
    "in_use": "使用中",
    "not_in_use": "未使用",
    "yes": "是",
    "no": "否",
    "none": "-",
    "source_module": "模組",
    "source_declared": "宣告",
    "source_manual": "手動",
    "kind_web": "網頁",
    "kind_port": "連接埠",
    "kind_ssh": "ssh",
    "kind_file": "檔案",
    "unhealthy": "現在連不上",
    "ask_user": "{share} 的使用者名稱：",
    "ask_password": "{share} 的密碼：",
    "user_missing": "宣告的共用要填使用者名稱",
    "ai_hub": "中樞的",
    "ai_own": "它自己的",
    "ai_switching": "切換工具中",
    "ai_none": "沒有中樞給這個用戶端發布 AI 閘道",
    "ai_set": "工具已指向 {address}",
    "rdp_open": "檢視器開著",
    "rdp_opening": "正在開啟 {machine} 的檢視器",
    "rdp_nobody": "螢幕前沒有人",
    "on": "on",
    "off": "off",
    "ssh_config_absent": "{path} 還沒有寫出來",
    "ssh_jump_via_gone": "經由的系統已不在",
    "ssh_jump_saved": "已儲存 {name}",
    "ssh_jump_removed": "已刪除 {name}",
    "ssh_jump_unchanged": "至少寫一個 --name、--host、--port、--via、--account、--key",
    "ssh_installed": "已在 ~/.ssh/config 裡加上 Include ~/.ssh/neutrino_config",
    "ssh_uninstalled": "已從 ~/.ssh/config 裡拿掉 Include ~/.ssh/neutrino_config",
    "session_flags_missing": "寫 --persist on|off、--share on|off，或者兩個都寫",
    "terminal_none": "{machine} 上沒有工作階段",
    "terminal_session": "工作階段",
    "terminal_account": "帳戶",
    "terminal_open_for": "開了多久",
    "terminal_persistent": "持久",
    "terminal_shared": "共用",
    "terminal_attached": "在看",
    "see_help": "請看 {command} -h",
    "update_newer": "這個用戶端是 {current}；{version} 已發布",
    "update_on_newest": "這個用戶端是 {current}，已是最新版",
    "update_question": "把這個用戶端從 {current} 更新到 {version}？安裝程式會關閉它再啟動新版 [y/N] ",
    "update_downloading": "正在下載 {version}",
    "update_handed_over": "系統的安裝程式已接手 {version}；安裝好後用戶端會再啟動",
    "hub_flags_missing": "寫 --path <通路>=on|off、--auto-connect on|off，或者兩個都寫",
    "path_value_invalid": "--path 要寫成 <通路>=on|off，不是 {value}",
    "what_path": "通路",
    "hub_saved": "已儲存 {hub} 的開關",
    "test_exported": "報告已寫到 {path}",
}

# What -h prints at every level, by the words of the command.
HELP = {
    "": """用法：nclient <命令> [參數]

微子用戶端的命令列。視窗裡每個按鈕對應這裡一條命令。

程式本身
  gui          執行用戶端和視窗
  quit         停止執行中的用戶端

預設功能
  ssh          用 ssh 登入被控端，給別的軟體用的設定和代理

頁面
  hub          中樞：加入、離開、開啟面板
  app          應用程式：轉送和開啟
  ai           AI：本機工具指向的閘道（手機端沒有）
  file         檔案：掛載被控端的共用
  terminal     終端機：被控端上的工作階段
  rdp          桌面：遠端桌面
  settings     設定：用戶端自己的設定項目
  update       更新：檢查有沒有新版用戶端，並安裝它

選項
  -h, --help     看這份說明
  --version      用戶端版本
  --hub <中樞>   綁定了幾個中樞時，這條命令對哪一個；只綁一個時不用寫，
                 綁了幾個又不寫就報錯並列出名稱

每條命令後面加 -h 看它的參數，例如 nclient app open -h。""",
    "gui": """用法：nclient gui

執行用戶端和它的視窗。已經在執行就把視窗叫到前面。""",
    "quit": """用法：nclient quit

停止執行中的用戶端：關閉視窗，收回所有轉送和掛載。""",
    "ssh": """用法：nclient ssh <命令> [參數]

用 ssh 登入被控端。被控端自帶 SSH 伺服器，只接受中樞發給你的金鑰，不用密碼。

  list         開了 ssh 的系統、各自啟用的帳戶和本機位址
  open         登入一個系統
  config       給別的軟體用的 ssh 設定
  proxy        給 ProxyCommand 用，不直接輸入
  jump         中樞以外、經由一個系統連線的主機

範例：nclient ssh open lab-gpu""",
    "ssh list": """用法：nclient ssh list

列出開了 ssh 的系統：每個系統一行，後面是啟用的帳戶，第一個是預設帳戶。
每個帳戶後面是它的本機位址，給 FileZilla 這類只支援主機和連接埠的軟體用；
用戶端執行時一直轉送著。

範例：nclient ssh list
  lab-gpu     iffi 127.0.0.1:26017  lab 127.0.0.1:29443
  iffi-mac    iffi 127.0.0.1:24802""",
    "ssh open": """用法：nclient ssh open [<帳戶>@]<系統> [-- <命令>]

登入一個系統。不寫帳戶就用第一個啟用的；寫了 -- 就只執行那條命令然後結束。

  系統         系統名稱，和視窗裡一樣
  帳戶         要用的帳戶，必須是啟用的
  -- 命令      只執行這條命令，保留輸入輸出和結束代碼

範例：nclient ssh open lab-gpu
      nclient ssh open lab@lab-gpu -- nvidia-smi""",
    "ssh config": """用法：nclient ssh config <命令>

用戶端為每個系統寫一份 ssh 設定（~/.ssh/neutrino_config），系統清單一變就重寫。
這組命令檢視它，並決定要不要把它接進 ~/.ssh/config。

  show         印出這份設定
  install      在 ~/.ssh/config 加一行 Include，讓 ssh、scp、VS Code 直接認得 <系統>.nt
  uninstall    拿掉那行 Include

範例：nclient ssh config install""",
    "ssh config show": """用法：nclient ssh config show

印出 ~/.ssh/neutrino_config 的路徑和內容。""",
    "ssh config install": """用法：nclient ssh config install

在 ~/.ssh/config 開頭加一行 Include ~/.ssh/neutrino_config。已經有就不動。
之後 ssh lab-gpu.nt、scp、sftp、rsync、VS Code Remote-SSH 直接能用。""",
    "ssh config uninstall": """用法：nclient ssh config uninstall

拿掉 ~/.ssh/config 裡那行 Include。微子自己的設定檔不刪除。""",
    "ssh proxy": """用法：nclient ssh proxy [<帳戶>@]<系統>[.nt]

給 ssh 的 ProxyCommand 用：把標準輸入輸出接到那個系統上該帳戶的 SSH 伺服器。
設定檔裡寫的是 ProxyCommand nclient ssh proxy %r@%h，所以它收到的是
「帳戶@系統.nt」：.nt 後綴能辨識，去掉就是系統名稱；帳戶不寫就用第一個啟用的。
需要用戶端正在執行。一般不用自己輸入。

  系統         系統名稱，帶不帶 .nt 都行
  帳戶         啟用的帳戶""",
    "ssh jump": """用法：nclient ssh jump <命令>

跳板主機：中樞以外的主機，例如學校的伺服器，ssh 經由你的一個系統連過去。
每個跳板主機是 ~/.ssh/neutrino_config 裡的一個 Host 區塊，ProxyJump 是 <系統>.nt；
~/.ssh/config 接進這個檔案後，ssh <名稱> 就能用。

  list         每個跳板主機、它連到哪裡、經由哪個系統
  add          新增跳板主機
  edit         修改跳板主機
  remove       刪除跳板主機

範例：nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump list": """用法：nclient ssh jump list

每個跳板主機一行：名稱、[帳戶@]主機:連接埠、經由的系統 <系統>.nt、金鑰檔案。""",
    "ssh jump add": """用法：nclient ssh jump add <名稱> <主機> --via <系統> [--port <連接埠>] [--account <帳戶>] [--key <檔案>]

新增跳板主機。經由的系統用它的預設帳戶連線。

  名稱         ssh 用的名稱；字母、數字、. - _，不能以 .nt 結尾
  主機         它的網域名稱或位址
  --via        經由的開了 ssh 的系統，帶不帶 .nt 都行
  --port       它的 ssh 連接埠，不寫就是 22
  --account    登入用的帳戶；不寫時 ssh 用你輸入的帳戶，或本機的使用者名稱
  --key        金鑰檔案；不寫時 ssh 用你平時的金鑰

範例：nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump edit": """用法：nclient ssh jump edit <名稱> [--name <名稱>] [--host <主機>] [--port <連接埠>] [--via <系統>] [--account <帳戶>] [--key <檔案>]

修改跳板主機；沒寫的保持不變。--account 或 --key 給空值就去掉它。

範例：nclient ssh jump edit gpu1 --port 2222""",
    "ssh jump remove": """用法：nclient ssh jump remove <名稱>

刪除跳板主機和它的設定區塊。

範例：nclient ssh jump remove gpu1""",
    "hub": """用法：nclient hub <命令> [參數]

你綁定的中樞。

  list         每個中樞的連線狀態和連線方式
  join         用連結加入一個中樞
  leave        離開一個中樞
  open         經轉送在瀏覽器開啟中樞面板
  show         中樞的詳細資訊：工作階段、今天的用量、各條通路、上次測試
  set          開關中樞的通路和「啟動時自動使用」
  test         逐條測量中樞的通路

範例：nclient hub join "neutrino://…\"""",
    "hub list": """用法：nclient hub list

每個中樞一行：名稱、連線狀態、連線方式（區域網路、NetBird、EasyTier、SSH 中繼、自己的 frp 伺服器、直連、SakuraFrp、OpenFrp、ChmlFrp、Cloudflare）、往返時間。""",
    "hub join": """用法：nclient hub join <連結>

用面板產生的連結加入一個中樞。連結只能用一次，30 分鐘內有效。

  連結         面板「新增用戶端連結」給出的那一串""",
    "hub leave": """用法：nclient hub leave <中樞> [--yes]

離開一個中樞：收回它的轉送和掛載，退出它的虛擬網路，刪除綁定。

  中樞         中樞名稱，或 nclient hub list 裡的序號
  --yes        不再確認""",
    "hub open": """用法：nclient hub open <中樞>

經用戶端的轉送在瀏覽器裡開啟這個中樞的面板。需要這個用戶端有面板權限。

  中樞         中樞名稱，或序號""",
    "hub show": """用法：nclient hub show <中樞>

印出中樞的詳細資訊：連線狀態，目前工作階段的通路、往返時間、時長和流量，今天依功能分的用量，上一輪裡每條通路的位址和結果，以及上次測試的摘要。

  中樞         中樞名稱，或序號""",
    "hub set": """用法：nclient hub set <中樞> [--path <通路>=on|off] [--auto-connect on|off]

改中樞「配置」裡的開關：每輪連線撥哪些通路，以及「啟動時自動使用」，即用戶端啟動時使用這個中樞的虛擬網路。至少留一條通路開著，同一時間只有一個中樞能開「啟動時自動使用」。

  中樞            中樞名稱，或序號
  --path          通路和 on 或 off；多條通路就寫多次
  --auto-connect  on 或 off

範例：nclient hub set home --path ssh_relay=off""",
    "hub test": """用法：nclient hub test <中樞> [--traffic 1|10|100] [--export <檔案>]

逐條測量中樞的每條通路，測完印出摘要表。中樞沒連上時，只測每條通路能不能連通。

  中樞         中樞名稱，或序號
  --traffic    每條通路大約傳多少 MB：1、10（預設）或 100
  --export     把報告寫到這個檔案，報告裡沒有任何位址

範例：nclient hub test home --export report.json""",
    "app": """用法：nclient app <命令> [參數]

被控端上發布的應用程式。一個應用程式有一個或幾個入口（網頁、連接埠）。

  list         每個系統下的應用程式、入口、本機位址
  use          使用一個應用程式：給它的每個入口開轉送
  open         應用程式使用中時，在瀏覽器裡開啟它的網頁
  stop         收回它的轉送
  set          固定某個入口的本機連接埠

範例：nclient app use gitea""",
    "app list": """用法：nclient app list

依系統列出應用程式：名稱、來源、每個入口的種類和本機位址、是否使用中。""",
    "app use": """用法：nclient app use <應用程式>

使用一個應用程式：給它的每個入口開轉送，並列出本機位址。
網頁入口的本機位址是 <應用程式>.<系統>.localhost:<連接埠>，連接埠入口的是
127.0.0.1:<連接埠>，連接埠第一次分配後不再變。

  應用程式     應用程式名稱；同名時寫 <系統>/<應用程式>""",
    "app open": """用法：nclient app open <應用程式>

在瀏覽器裡開啟這個應用程式的第一個 http/https 入口。應用程式要先在使用中：先 nclient app use。

  應用程式     應用程式名稱；同名時寫 <系統>/<應用程式>""",
    "app stop": """用法：nclient app stop <應用程式>

收回這個應用程式的轉送。

  應用程式     應用程式名稱；同名時寫 <系統>/<應用程式>""",
    "app set": """用法：nclient app set <應用程式> --port <入口>=<本機連接埠>

固定某個入口的本機連接埠。入口名稱在 nclient app list 裡。

  應用程式              應用程式名稱
  --port 入口=連接埠    一次一個，可以重複；連接埠留空就回到中樞給的""",
    "ai": """用法：nclient ai <命令>

這台電腦上的 AI 工具（claude、codex、gemini、opencode）指向哪個閘道。手機端沒有這一頁。

  show         現在指向哪裡
  set          把中樞的閘道寫進這些工具的設定""",
    "ai show": """用法：nclient ai show

每個工具一行：指向的閘道位址，和它是不是中樞的。""",
    "ai set": """用法：nclient ai set

把中樞的 AI 閘道寫進本機工具的設定。再執行一次就是重新整理。""",
    "file": """用法：nclient file <命令> [參數]

被控端的檔案共用。不用密碼，用戶端從中樞取得。

  list         每個系統的共用和本機的掛載狀態
  mount        掛載一個共用
  unmount      卸載
  open         已掛載時，在檔案管理員裡開啟

範例：nclient file mount lab-gpu""",
    "file list": """用法：nclient file list

依系統列出共用：共用名稱（資料夾共用另附帳戶）、掛在本機哪裡、掛著沒有。""",
    "file mount": """用法：nclient file mount <系統>[/<共用>] [--account <帳戶>] [--path <路徑> | --drive <磁碟機代號>]

掛載一個共用。什麼都不寫就用預設位置：
Linux 和 macOS 是 ~/remote/<系統>-<共用>，資料夾共用再加 -<帳戶>，Windows 是第一個未使用的磁碟機代號。

  系統/共用    系統名稱；系統只有一個共用時共用名稱可以不寫
  --account    資料夾共用以哪個帳戶掛載；只有一個帳戶能用時可以不寫
  --path       掛到這個資料夾（Linux、macOS）
  --drive      掛到這個磁碟機代號（Windows），例如 Z:""",
    "file unmount": """用法：nclient file unmount <系統>[/<共用>] [--account <帳戶>]

卸載。資料夾共用掛了幾個帳戶時，用 --account 指定卸載哪個。""",
    "file open": """用法：nclient file open <系統>[/<共用>] [--account <帳戶>]

在檔案管理員裡開啟一個已掛載的共用。共用要先掛載：先 nclient file mount。

  系統/共用    系統名稱；系統只有一個共用時共用名稱可以不寫
  --account    資料夾共用以哪個帳戶掛載；只有一個帳戶能用時可以不寫""",
    "terminal": """用法：nclient terminal <命令> <系統> [參數]

被控端上的終端機工作階段，以啟用的帳戶執行，不用密碼。

  list         系統上的工作階段
  open         開一個新 shell
  attach       接上一個工作階段
  exec         執行一條命令
  set          改工作階段的持久和共用
  stop         結束一個工作階段

範例：nclient terminal open lab-gpu""",
    "terminal list": """用法：nclient terminal list <系統>

系統上的工作階段：id 開頭幾位、帳戶、開了多久、是否持久、是否共用、幾個人接著。""",
    "terminal open": """用法：nclient terminal open <系統> [--account <帳戶>]

開一個新 shell，接在這個終端機裡。結束 shell 就結束。

  --account    用哪個啟用的帳戶，預設第一個""",
    "terminal attach": """用法：nclient terminal attach <系統> <工作階段>

接上一個還在的工作階段。Ctrl+] 離開，工作階段留著。

  工作階段     工作階段的 id，或 nclient terminal list 印出的開頭幾位""",
    "terminal exec": """用法：nclient terminal exec <系統> [--account <帳戶>] [--tty] -- <命令>

執行一條命令，輸入輸出和結束代碼原樣傳回。給指令碼和 agent 用。

  --account    用哪個啟用的帳戶，預設第一個
  --tty        給命令一個終端機：要互動的程式（htop、vim、帶進度列的）用它；
               不寫就是管道，適合指令碼

範例：nclient terminal exec lab-gpu -- nvidia-smi
      nclient terminal exec lab-gpu --tty -- htop""",
    "terminal set": """用法：nclient terminal set <系統> <工作階段> [--persist on|off] [--share on|off]

改一個工作階段：--persist 是最後一個視窗離開以後還留不留，--share 是別的用戶端能不能接上。""",
    "terminal stop": """用法：nclient terminal stop <系統> <工作階段>

結束一個工作階段，裡面的程式一起結束。""",
    "rdp": """用法：nclient rdp <命令> [參數]

遠端桌面。

  list         共用著桌面的系統
  connect      開啟檢視器

範例：nclient rdp connect iffi-mac""",
    "rdp list": """用法：nclient rdp list

共用著桌面的系統一行一個：螢幕前的使用者、這裡是否開著檢視器。""",
    "rdp connect": """用法：nclient rdp connect <系統>

開啟檢視器連上這個系統的桌面。座位密碼用戶端自己取得，不用輸入。""",
    "settings": """用法：nclient settings <命令> [參數]

用戶端自己的設定，和設定頁一一對應。

  show         所有項目和目前的值
  set          改一項

範例：nclient settings set language zh-CN""",
    "settings show": """用法：nclient settings show

每項一行：項目名稱、目前的值、可選的值。""",
    "settings set": """用法：nclient settings set <項目> <值>

改一項。項目名稱和可選的值請看 nclient settings show。""",
    "update": """用法：nclient update <命令> [參數]

新版用戶端，和設定頁的更新卡片一一對應。

  check        到發布站檢查有沒有新版用戶端
  install      下載新版用戶端並安裝

範例：nclient update install""",
    "update check": """用法：nclient update check

到發布站檢查有沒有新版用戶端。印出這個用戶端的版本，有新版時也印出新版本號。""",
    "update install": """用法：nclient update install [--yes]

下載新版用戶端，用發布的 SHA256SUMS 校驗，交給系統的安裝程式，由它向管理員取得授權。
安裝程式會關閉這個用戶端，再啟動新版。

  --yes        不先詢問，直接安裝

範例：nclient update install --yes""",
}
