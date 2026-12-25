"""The words of ``nclient`` in Japanese."""

# What each typed refusal or failure code says.
CODE_WORDS = {
    "client_not_running": "クライアントが実行されていません。nclient guiで起動してください。",
    "resident_not_running": "クライアントが実行されていません。nclient guiで起動してください。",
    "busy": "前のリクエストを処理中です",
    "crashed": "前のリクエストはこのコンピューターで失敗しました",
    "root_refused": "nclientは自分のユーザーとして実行します。rootでは実行できません",
    "bundle_missing": "このインストールには{binary}が含まれていません。クライアントを再インストールしてください",
    "unknown_terminal": "ハブは{device_id}のターミナルを提供していません",
    "permission_denied": "ハブはこのクライアントに{kind}の権限を与えていません",
    "agent_offline": "{device}はオフラインです",
    "connect_failed": "ハブがそのサービスに接続できませんでした（{reason}）",
    "connect_limit": "このクライアントがハブ経由で開いている接続が多すぎます（{limit}）",
    "port_not_published": "そのマシンは現在ポート{port}を公開していません",
    "admission_paused": "ハブが新しい参加を一時停止しています。このクライアントは{retry_after_s}秒後に再試行します",
    "control_unavailable": "ハブがビジー状態で応答しませんでした。しばらくしてから再試行してください。",
    "shell_unknown": "ハブにそのターミナルはもうありません",
    "terminal_input_failed": "クライアントがこのターミナルを終了しました：キー入力を読み取れません（{detail}）",
    "terminal_account_missing": "このマシンのターミナルで有効なアカウントがありません。マシンページで有効にしてください。",
    "account_not_enabled": "このマシンのターミナルでは{account}が有効になっていません。",
    "key_missing": "{account}のSSHサーバーにハブからの鍵がありません。モジュールを再適用してください。",
    "op_unknown": "このエージェントはファイルに対して{op}を実行できません。",
    "session_not_owned": "このセッションは他のユーザーのもので、共有されていません",
    "session_unknown": "そのマシンはこのセッションを保持していません",
    "account_unknown": "そのマシンにはアカウント{account}がありません",
    "shell_program_unusable": "そのマシンでは{path}を実行できません",
    "kind_unknown": "ハブが古すぎて開けません。先にハブを更新してください",
    "overlay_daemon_down": "このコンピューターで仮想ネットワークサービスが実行されていません。クライアントを再インストールしてください",
    "overlay_not_authorized": "このコンピューターでの仮想ネットワークへの参加が許可されませんでした",
    "overlay_other_network": "このコンピューターは別の仮想ネットワークに参加しています。{network}に参加するには先にそちらから離脱してください",
    "overlay_join_failed": "仮想ネットワークへの参加に失敗しました：{detail}",
    "overlay_leave_failed": "仮想ネットワークからの離脱に失敗しました：{detail}",
    "overlay_routes_failed": "サブネットルートの適用に失敗しました：{detail}",
    "overlay_key_failed": "ハブから{provider}に参加するためのキーが提供されませんでした。別の方法でハブに接続してから再試行してください",
    "overlay_key_refused": "Tailscaleがキーを拒否しました：{detail}",
    "overlay_unknown": "このハブではキーを生成できる{provider}が実行されていません",
    "tailscale_oauth_refused": "TailscaleがハブのOAuthクライアントを拒否しました：{detail}",
    "tailscale_tag_refused": "ハブのOAuthクライアントはそのタグを付与できません：{detail}",
    "tailscale_unreachable": "ハブがTailscaleに接続できません：{detail}",
    "tailscale_not_configured": "ハブにTailscaleのOAuthクライアントが保存されていません",
    "overlay_network_invalid": "無効な仮想ネットワーク名：ハブが指定した名前はこのクライアントでは使用できません",
    "overlay_peer_invalid": "無効なブートストラップピア：ハブが指定したアドレスにこのクライアントは接続できません",
    "overlay_secret_missing": "仮想ネットワークの鍵が届きませんでした。再試行してください",
    "overlay_restart_failed": "仮想ネットワークサービスを再起動できません",
    "overlay_console_invalid": "無効なコンソールアドレス：ハブが指定したEasyTierコンソールはこのクライアントでは使用できません",
    "overlay_request_invalid": "無効なリクエスト：仮想ネットワークサービスがリクエストを理解できません。クライアントを更新してください",
    "overlay_missing": "このハブは仮想ネットワークを公開していません",
    "overlay_no_address": "仮想ネットワークがこのコンピューターに時間内にアドレスを割り当てませんでした",
    "overlay_hub_unreachable": "ハブが仮想ネットワーク経由で時間内に応答しませんでした",
    "overlay_engine_stopped": "仮想ネットワークが停止しました",
    "overlay_withdrawn": "ハブは{network}を提供しなくなりました",
    "overlay_auto_connect_other": "{hub}がすでに起動時に仮想ネットワークを使用しています",
    "overlay_running_here": "このコンピューターではすでに{engine}が実行されています",
    "bench_busy": "ハブは別のテストを実行中です。終了してから再試行してください",
    "path_last": "少なくとも1つの経路をオンのままにしてください",
    "test_missing": "このハブには完了したテストがまだありません",
    "export_failed": "レポートを保存できませんでした：{detail}",
    "config_unwritable": "クライアントの設定を書き込めません：{detail}",
    "clipboard_unreadable": "クリップボードを読み取れません：{detail}",
    "clipboard_unwritable": "クリップボードに書き込めません：{detail}",
    "web_token_missing": "ハブからこのページのトークンが提供されませんでした。再試行してください",
    "port_taken": "ローカルポート{port}は使用中です。nclient app setでこのエントリに別のポートを指定してください",
    "local_port_invalid": "ポートは1024～65535で指定してください。{port}は使用できません",
    "app_in_use": "先にアプリを停止してください：nclient app stop",
    "app_not_in_use": "先にアプリを使用してください：nclient app use",
    "app_no_page": "このアプリには開けるWebページがありません",
    "unknown_app": "このクライアントにそのアプリはありません",
    "setting_value_unknown": "{name}を{value}に設定することはできません。nclient settings showを参照してください",
    "ticket_spent": "ハブがこのリンクを拒否しました。使用済みか期限切れです。このハブから離脱し、新しいリンクで再度参加してください",
    "mount_not_authorized": "このコンピューターでのマウントが許可されませんでした",
    "mount_timed_out": "システムが10分以内にマウントを完了しませんでした。もう一度マウントしてください",
    "mount_tooling_missing": "このコンピューターにはマウント用のツールがありません",
    "mount_request_invalid": "無効なマウント要求：{field}は使用できません",
    "control_peer_refused": "実行中のクライアントは別のアカウントのものです",
    "control_quit_only": "実行中のクライアントは別のアカウントのものです。別のアカウントの管理者は終了させることしかできません",
    "control_socket_unavailable": "このセッションではクライアントを起動できません",
    "control_channel_closed": "クライアントが応答しなくなりました。開き直してください",
    "client_internal": "クライアントで予期しないエラーが発生しました。ログを確認してください",
    "client_disabled": "ハブがこのクライアントを無効にしました",
    "link_missing": "ハブの「クライアント」ページにあるリンクを貼り付けてください",
    "link_unreadable": "参加リンクではありません。ハブから行全体をコピーしてください",
    "link_incomplete": "このリンクにはハブのアドレスとトークンが含まれていません",
    "link_not_for_client": "これはエージェントのリンクです",
    "enroll_refused": "ハブがこのリンクを拒否しました。期限切れの可能性があるため、新しいリンクを生成してください",
    "enroll_no_token": "ハブからトークンが返されませんでした",
    "hub_refused": "ハブがこのクライアントのトークンを拒否しました",
    "hub_untrusted": "ハブの鍵が一致しません。ハブをリセットした場合は再度参加してください。",
    "hub_key_missing": "このバインディングは0.5のもので、ハブはもう移行しません。新しいリンクでハブに再度参加してください。",
    "binding_unknown": "このハブにはこのクライアントの記録がありません。新しいリンクで再度参加してください",
    "role_mismatch": "ハブによると、これはクライアントのリンクではありません",
    "hello_invalid": "無効なハンドシェイク：ハブがこのクライアントを読み取れません。クライアントを更新してください",
    "unknown_hub": "このクライアントはそのハブに参加していません",
    "ambiguous_hub": "複数のハブに参加しています。--hubで1つ指定してください：{hubs}",
    "no_exit_hub": "AIツールの接続先にできるのは接続済みのハブだけです",
    "hub_unreachable": "ハブに接続できません",
    "hub_reply_unreadable": "ハブの応答をクライアントが読み取れません",
    "protocol_too_old": "このクライアントはプロトコル{peer}を使用していますが、ハブが受け付けるのは{min}以上です。クライアントを更新してください",
    "protocol_too_new": "このクライアントはプロトコル{peer}、ハブはプロトコル{hub}を使用しています。先にハブを更新してください",
    "no_endpoint": "ハブからまだ鍵が付与されていません",
    "ai_tools_managed": "これは管理対象のマシンです。ハブのパネルで、このマシンのマシンページからAIツールを設定してください。",
    "mountpoint_not_empty": "そのフォルダーは空ではありません",
    "share_login_rejected": "ユーザー名またはパスワードが正しくありません。再度マウントして入力し直してください",
    "share_hub_login_rejected": "ハブが提供したログインが拒否されました。パネルでこのマシンのファイル共有を確認してください",
    "share_access_denied": "ログインが拒否されました：パスワードが間違っているか、このアカウントではこの共有を使用できません",
    "share_not_found": "ホストにこの名前の共有がありません",
    "share_unreachable": "ホストに接続できません。しばらくしてからマウントを再試行します",
    "share_session_conflict": "Windowsはすでに別のアカウントでこのサーバーに接続しています。先にその接続を切断してください",
    "mountpoint_in_use": "別の共有がすでに{path}へのマウントに設定されています",
    "credentials_missing": "保存されたログイン情報が失われました。再度マウントして入力し直してください",
    "fs_refused": "このアカウントはそのフォルダーを使用できません",
    "client_held": "{account}のクライアントがこのコンピューターで実行中です。1台のコンピューターで同時に実行できるのは1人のクライアントだけです",
    "client_binary_invalid": "無効なプログラム：インストール済みのクライアントではないため、クライアントのシステムサービスは応答しません",
    "client_not_holder": "クライアントのシステムサービスがこのクライアントを受け付けませんでした。クライアントを終了して開き直してください",
    "files_adapter_unavailable": "ファイルアダプターを起動できません：{detail}。NeutrinoClientDaemonサービスを確認してください",
    "folder_open_failed": "ファイルマネージャーで{path}を開けませんでした",
    "share_not_mounted": "先に共有をマウントしてください：nclient file mount",
    "mountpoint_invalid": "無効なマウントパス：ホームフォルダー内のフォルダーを指定してください（例：~/remote/share）",
    "mountpoint_not_drive_letter": "空いているドライブ文字を指定してください（例：N:）",
    "service_unknown": "ハブはそのサービスを公開しなくなりました",
    "rdp_not_shared": "そのデスクトップはもう共有されていません",
    "vault_locked": "ハブの保管庫がロックされているため、このクライアントの鍵を取得できません",
    "rdp_no_desktop": "このセッションにはビューアーを開ける画面がありません",
    "rdp_launch_failed": "RustDeskビューアーを起動できません：{detail}",
    "rdp_no_address": "そのマシンは接続可能なアドレスを公開していません",
    "rdp_viewer_open": "このデスクトップにはすでにビューアーが開いています。先に閉じてください",
    "unsupported_platform": "このコンピューターではこの操作はサポートされていません",
    "update_not_packaged": "このクライアントはリリースパッケージではないため、自動更新されません",
    "update_no_package": "最新リリースに{os} {arch}向けのクライアントパッケージがありません",
    "update_declined": "管理者の承認が得られなかったため、何もインストールされていません",
    "update_install_failed": "システムのインストーラーがエラーで終了しました（{exit_code}）",
    "update_pkexec_missing": "このコンピューターにはpkexecがありません。更新にはpkexecが必要です。pkexecをインストールするか、新しいクライアントを手動でインストールしてください",
    "download_failed": "どのリリースサイトからも{file}を取得できませんでした。しばらくしてから再試行してください",
    "gui_webkitgtk_missing": "ウィンドウにはWebKitGTKが必要です。インストールしてください：sudo apt install {packages}",
    "gui_webview2_missing": "ウィンドウには{runtime}が必要です。インストールしてから再試行してください",
    "gui_wkwebview_missing": "ウィンドウにはpyobjcが必要です。インストールしてください：pip install {packages}",
    "ssh_entry_unknown": "{machine}は{account}にSSHを開放していません",
    "ssh_jump_invalid": "無効な踏み台ホスト：{field}が正しくありません",
    "ssh_jump_name_taken": "{name}という名前の踏み台ホストがすでにあります",
    "ssh_jump_unknown": "{name}という名前の踏み台ホストはありません",
    "ssh_jump_via_unknown": "接続済みのハブに、SSHを開放しているこのマシンはありません",
    "ssh_key_unwritable": "{machine}のSSH鍵を書き込めません：{detail}",
    "transport_missing": "このインストールにはneutrino_transportが含まれていません。クライアントを再インストールしてください",
    "transport_unavailable": "クライアントのトランスポートプロセスが実行されていません。クライアントを終了して起動し直してください",
    "rdp_nobody_seated": "そのマシンの画面の前に誰もいません",
    "rdp_screen_not_allowed": "そのマシンはまだ画面の共有を許可していません",
    "unknown_request": "クライアントはこのリクエストを認識できません",
}

# The state tokens a row reports.
STATE_WORDS = {
    "installed": "準備完了",
    "absent": "未インストール",
    "failed": "失敗",
    "unknown": "クライアントを待機中",
    "replaced": "別のクライアントに置き換えられました",
    "on": "参加済み",
    "joining": "参加中",
    "leaving": "離脱中",
}

# Where a mount record stands.
MOUNT_STATE_WORDS = {
    "queued": "クライアントを待機中",
    "mounting": "マウント中",
    "pending": "マウント待ち",
    "mounted": "マウント済み",
    "unmounting": "マウント解除中",
    "detached": "未マウント",
    "failed": "失敗",
}

# Every other line a command prints.
LINES = {
    "not_joined": "このクライアントはまだハブに参加していません",
    "quit_asked": "クライアントに終了を要求しました",
    "nothing_changed": "変更はありません",
    "no_terminal": "エラー：応答するターミナルがありません。確認なしで進めるには--yesを付けて再実行してください",
    "exec_command_missing": "--の後にコマンドを書いてください。例：nclient terminal exec <マシン> -- uptime",
    "session_ambiguous": "{machine}に{prefix}で始まるセッションが複数あります。IDをもっと長く指定してください：",
    "joined": "{url}に参加しました。接続中",
    "link_prompt": "参加リンクを貼り付けてください：",
    "leave_question": "{hub}から離脱しますか？転送、マウント、ビューアーはすべて終了します [y/N] ",
    "left": "{hub}から離脱しました",
    "panel_opening": "{hub}のパネルを開いています",
    "unknown_name": "{name}という{what}はありません。候補：{names}",
    "unknown_name_none": "{name}という{what}はありません。候補もありません",
    "ambiguous_name": "{name}に該当する{what}が複数あります。どれかを指定してください：{names}",
    "what_machine": "マシン",
    "what_hub": "ハブ",
    "what_app": "アプリ",
    "what_share": "共有",
    "what_entry": "エントリ",
    "what_account": "アカウント",
    "what_setting": "設定項目",
    "opening": "{address}を開いています",
    "forwarding": "{address}を転送中",
    "stopped": "{app}を停止しました",
    "port_value_invalid": "--portは<エントリ>=<ポート>の形式で指定してください。{value}は無効です",
    "port_missing": "--port <エントリ>=<ポート>を少なくとも1つ指定してください",
    "in_use": "使用中",
    "not_in_use": "未使用",
    "yes": "はい",
    "no": "いいえ",
    "none": "-",
    "source_module": "モジュール",
    "source_declared": "宣言",
    "source_manual": "手動",
    "kind_web": "Web",
    "kind_port": "ポート",
    "kind_ssh": "ssh",
    "kind_file": "ファイル",
    "unhealthy": "現在接続できません",
    "ask_user": "{share}のユーザー名：",
    "ask_password": "{share}のパスワード：",
    "user_missing": "宣言された共有にはユーザー名が必要です",
    "ai_hub": "ハブのもの",
    "ai_own": "独自のもの",
    "ai_switching": "ツールを切り替え中",
    "ai_none": "このクライアントにAIゲートウェイを公開しているハブはありません",
    "ai_set": "ツールの接続先：{address}",
    "rdp_open": "ビューアー表示中",
    "rdp_opening": "{machine}のビューアーを開いています",
    "rdp_nobody": "画面の前に誰もいません",
    "on": "on",
    "off": "off",
    "ssh_config_absent": "{path}はまだ書き出されていません",
    "ssh_jump_via_gone": "経由するマシンがなくなりました",
    "ssh_jump_saved": "{name}を保存しました",
    "ssh_jump_removed": "{name}を削除しました",
    "ssh_jump_unchanged": "--name、--host、--port、--via、--account、--keyのうち少なくとも1つを指定してください",
    "ssh_installed": "~/.ssh/configにInclude ~/.ssh/neutrino_configを追加しました",
    "ssh_uninstalled": "~/.ssh/configからInclude ~/.ssh/neutrino_configを削除しました",
    "session_flags_missing": "--persist on|off、--share on|offのいずれか、または両方を指定してください",
    "terminal_none": "{machine}にセッションはありません",
    "terminal_session": "セッション",
    "terminal_account": "アカウント",
    "terminal_open_for": "経過時間",
    "terminal_persistent": "保持",
    "terminal_shared": "共有",
    "terminal_attached": "アタッチ",
    "see_help": "{command} -hを参照してください",
    "update_newer": "このクライアントは{current}です。{version}が公開されています",
    "update_on_newest": "このクライアントは{current}で、最新バージョンです",
    "update_question": "このクライアントを{current}から{version}に更新しますか？インストーラーがクライアントを閉じて新しいバージョンを起動します [y/N] ",
    "update_downloading": "{version}をダウンロード中",
    "update_handed_over": "システムのインストーラーが{version}を引き継ぎました。インストール後にクライアントが再起動します",
    "hub_flags_missing": "--path <経路>=on|off、--auto-connect on|offのいずれか、または両方を指定してください",
    "path_value_invalid": "--pathは<経路>=on|offの形式で指定してください。{value}は無効です",
    "what_path": "経路",
    "hub_saved": "{hub}のスイッチを保存しました",
    "test_exported": "レポートを{path}に書き出しました",
}

# What -h prints at every level, by the words of the command.
HELP = {
    "": """使い方：nclient <コマンド> [引数]

Neutrinoクライアントのコマンドラインです。ウィンドウの各ボタンが、ここでの1つのコマンドに対応します。

プログラム本体
  gui          クライアントとウィンドウを起動
  quit         実行中のクライアントを停止

既定の機能
  ssh          sshでマシンにログイン、他のプログラム向けの設定とプロキシ

ページ
  hub          ハブ：参加、離脱、パネルを開く
  app          アプリ：転送して開く
  ai           AI：このコンピューターのツールの接続先ゲートウェイ（スマートフォンにはありません）
  file         ファイル：マシンの共有をマウント
  terminal     ターミナル：マシン上のセッション
  rdp          デスクトップ：リモートデスクトップ
  settings     設定：クライアント自体の設定
  update       更新：新しいクライアントを確認してインストール

オプション
  -h, --help     このヘルプを表示
  --version      クライアントのバージョン
  --hub <ハブ>   複数のハブに参加しているとき、コマンドの対象とするハブ。1つだけなら不要で、
                 複数あるのに指定しないと、そのコマンドはハブの名前を一覧表示します

コマンドの後に-hを付けると、その引数を表示します（例：nclient app open -h）。""",
    "gui": """使い方：nclient gui

クライアントとウィンドウを起動します。すでに実行中の場合はウィンドウを前面に表示します。""",
    "quit": """使い方：nclient quit

実行中のクライアントを停止します：ウィンドウを閉じ、すべての転送とマウントを終了します。""",
    "ssh": """使い方：nclient ssh <コマンド> [引数]

sshでマシンにログインします。エージェントは独自のSSHサーバーを持ち、ハブが発行した鍵だけを
受け付け、パスワードは使いません。

  list         sshを開放しているマシン、それぞれで有効なアカウントとローカルアドレス
  open         マシンにログイン
  config       他のプログラム向けのssh設定
  proxy        ProxyCommand用。手で入力するものではありません
  jump         ハブの外にあり、マシンを経由して接続するホスト

例：nclient ssh open lab-gpu""",
    "ssh list": """使い方：nclient ssh list

sshを開放しているマシンを一覧表示します。1マシン1行で、その後に有効なアカウントが続き、
最初のものが既定です。各アカウントの後には、FileZillaのようにホストとポートしか指定できない
プログラム向けのローカルアドレスが続きます。クライアントの実行中は常に転送されます。

例：nclient ssh list
  lab-gpu     iffi 127.0.0.1:26017  lab 127.0.0.1:29443
  iffi-mac    iffi 127.0.0.1:24802""",
    "ssh open": """使い方：nclient ssh open [<アカウント>@]<マシン> [-- <コマンド>]

マシンにログインします。アカウントを省略すると最初の有効なアカウントを使います。
--を付けるとそのコマンドだけを実行し、コマンドが終わると終了します。

  マシン       マシンの名前（ウィンドウでの表示と同じ）
  アカウント   使用するアカウント（有効なもの）
  -- コマンド  このコマンドだけを実行し、入出力と終了コードを保持

例：nclient ssh open lab-gpu
    nclient ssh open lab@lab-gpu -- nvidia-smi""",
    "ssh config": """使い方：nclient ssh config <コマンド>

クライアントはすべてのマシンについて1つのssh設定（~/.ssh/neutrino_config）を書き出し、
マシンが変わるたびに書き直します。これらのコマンドで内容を表示し、~/.ssh/configに
取り込むかどうかを決めます。

  show         その設定を表示
  install      ~/.ssh/configにInclude行を1行追加し、ssh、scp、VS Codeで<マシン>.ntを使えるようにする
  uninstall    そのInclude行を削除

例：nclient ssh config install""",
    "ssh config show": """使い方：nclient ssh config show

~/.ssh/neutrino_configのパスと内容を表示します。""",
    "ssh config install": """使い方：nclient ssh config install

~/.ssh/configの先頭にInclude ~/.ssh/neutrino_configの行を追加します。すでにあれば何もしません。
その後はssh lab-gpu.nt、scp、sftp、rsync、VS Code Remote-SSHがそのまま使えます。""",
    "ssh config uninstall": """使い方：nclient ssh config uninstall

~/.ssh/configからInclude行を削除します。Neutrino自身の設定ファイルは残ります。""",
    "ssh proxy": """使い方：nclient ssh proxy [<アカウント>@]<マシン>[.nt]

sshのProxyCommand用です。標準入出力を、そのマシン上の該当アカウントのSSHサーバーにつなぎます。
設定ファイルにはProxyCommand nclient ssh proxy %r@%hと書かれるため、受け取るのは
"アカウント@マシン.nt"です。.ntは取り除かれ、アカウントを省略すると最初の有効なアカウントを
使います。クライアントが実行中である必要があります。通常は手で入力しません。

  マシン       マシンの名前（.ntは付けても付けなくてもよい）
  アカウント   有効なアカウント""",
    "ssh jump": """使い方：nclient ssh jump <コマンド>

踏み台ホスト：大学のサーバーなど、ハブの外にあり、sshが自分のマシンの1つを経由して接続する
ホストです。各踏み台ホストは~/.ssh/neutrino_config内のHostブロックで、ProxyJumpは
<マシン>.ntです。~/.ssh/configがこのファイルを取り込めば、ssh <名前>で使えます。

  list         各踏み台ホスト、その接続先と経由するマシン
  add          踏み台ホストを追加
  edit         踏み台ホストを変更
  remove       踏み台ホストを削除

例：nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump list": """使い方：nclient ssh jump list

1つの踏み台ホストにつき1行：名前、[アカウント@]ホスト:ポート、経由するマシン（<マシン>.nt）、
鍵ファイル。""",
    "ssh jump add": """使い方：nclient ssh jump add <名前> <ホスト> --via <マシン> [--port <ポート>] [--account <アカウント>] [--key <ファイル>]

踏み台ホストを追加します。経由するマシンには、その既定のアカウントで接続します。

  名前         sshで使う名前。英字、数字、. - _を使用でき、.ntで終わる名前は使えません
  ホスト       ドメイン名またはアドレス
  --via        経由するsshを開放したマシン（.ntは付けても付けなくてもよい）
  --port       sshのポート。省略時は22
  --account    ログインするアカウント。省略時はsshで入力したアカウント、または自分のユーザー名
  --key        鍵ファイル。省略時はsshの通常の鍵

例：nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump edit": """使い方：nclient ssh jump edit <名前> [--name <名前>] [--host <ホスト>] [--port <ポート>] [--via <マシン>] [--account <アカウント>] [--key <ファイル>]

踏み台ホストを変更します。指定しなかった項目はそのままです。--accountまたは--keyに空の値を
指定すると削除します。

例：nclient ssh jump edit gpu1 --port 2222""",
    "ssh jump remove": """使い方：nclient ssh jump remove <名前>

踏み台ホストとそのブロックを削除します。

例：nclient ssh jump remove gpu1""",
    "hub": """使い方：nclient hub <コマンド> [引数]

参加しているハブ。

  list         各ハブの接続状態と接続方法
  join         リンクでハブに参加
  leave        ハブから離脱
  open         転送を経由してブラウザーでハブのパネルを開く
  show         ハブの詳細：セッション、今日の使用量、各経路、前回のテスト
  set          ハブの経路と「起動時に自動で使用」を切り替え
  test         ハブの各経路を測定

例：nclient hub join "neutrino://…\"""",
    "hub list": """使い方：nclient hub list

1ハブにつき1行：名前、接続状態、接続方法（LAN、NetBird、EasyTier、SSHリレー、
自分のfrpサーバー、直接接続、SakuraFrp、OpenFrp、ChmlFrp、Cloudflare）、往復時間。""",
    "hub join": """使い方：nclient hub join <リンク>

パネルで生成したリンクでハブに参加します。リンクは1回だけ、30分間有効です。

  リンク       パネルの「新しいクライアントリンク」で表示される文字列""",
    "hub leave": """使い方：nclient hub leave <ハブ> [--yes]

ハブから離脱します。転送とマウントを終了し、仮想ネットワークから離脱し、バインディングを
削除します。

  ハブ         ハブの名前、またはnclient hub listでの番号
  --yes        確認しない""",
    "hub open": """使い方：nclient hub open <ハブ>

クライアントの転送を経由して、ブラウザーでこのハブのパネルを開きます。このクライアントに
パネルの権限が必要です。

  ハブ         ハブの名前、または番号""",
    "hub show": """使い方：nclient hub show <ハブ>

ハブの詳細を表示します：接続状態、現在のセッションの経路、往復時間、接続時間と転送量、
今日の機能別の使用量、前回のラウンドでの各経路のアドレスと結果、前回のテストの概要。

  ハブ         ハブの名前、または番号""",
    "hub set": """使い方：nclient hub set <ハブ> [--path <経路>=on|off] [--auto-connect on|off]

ハブの「構成」のスイッチを変更します：各ラウンドで試す経路と、「起動時に自動で使用」
（クライアントの起動時にこのハブの仮想ネットワークを使用）。少なくとも1つの経路はオンの
ままで、「起動時に自動で使用」をオンにできるのは同時に1つのハブだけです。

  ハブ            ハブの名前、または番号
  --path          経路とonまたはoff。複数の経路は繰り返し指定
  --auto-connect  onまたはoff

例：nclient hub set home --path ssh_relay=off""",
    "hub test": """使い方：nclient hub test <ハブ> [--traffic 1|10|100] [--export <ファイル>]

ハブの各経路を順に測定し、テスト終了後に概要表を表示します。ハブに接続できない場合は、
各経路が接続できるかどうかだけをテストします。

  ハブ         ハブの名前、または番号
  --traffic    各経路の通信量の目安（MB）：1、10（既定）、100
  --export     レポートをこのファイルに書き出す（アドレスは含まれません）

例：nclient hub test home --export report.json""",
    "app": """使い方：nclient app <コマンド> [引数]

マシンで公開されているアプリ。1つのアプリには1つ以上のエントリ（Web、ポート）があります。

  list         各マシンのアプリ、エントリ、ローカルアドレス
  use          アプリを使用：各エントリを転送
  open         使用中のアプリのWebページをブラウザーで開く
  stop         アプリの転送を終了
  set          エントリのローカルポートを固定

例：nclient app use gitea""",
    "app list": """使い方：nclient app list

マシンごとにアプリを一覧表示します：名前、ソース、各エントリの種類とローカルアドレス、
使用中かどうか。""",
    "app use": """使い方：nclient app use <アプリ>

アプリを使用します。各エントリを転送し、ローカルアドレスを表示します。Webエントリの
ローカルアドレスは<アプリ>.<マシン>.localhost:<ポート>、ポートエントリは
127.0.0.1:<ポート>で、ポートは最初に割り当てられた後は変わりません。

  アプリ       アプリの名前。2つのマシンに同じ名前がある場合は<マシン>/<アプリ>""",
    "app open": """使い方：nclient app open <アプリ>

アプリの最初のhttpまたはhttpsエントリをブラウザーで開きます。アプリは使用中である必要が
あります：先にnclient app use。

  アプリ       アプリの名前。2つのマシンに同じ名前がある場合は<マシン>/<アプリ>""",
    "app stop": """使い方：nclient app stop <アプリ>

このアプリの転送を終了します。

  アプリ       アプリの名前。2つのマシンに同じ名前がある場合は<マシン>/<アプリ>""",
    "app set": """使い方：nclient app set <アプリ> --port <エントリ>=<ポート>

1つのエントリのローカルポートを固定します。エントリ名はnclient app listにあります。

  アプリ                  アプリの名前
  --port エントリ=ポート  1回に1つ、繰り返し指定可。ポートを空にするとハブの値に戻ります""",
    "ai": """使い方：nclient ai <コマンド>

このコンピューターのAIツール（claude、codex、gemini、opencode）の接続先ゲートウェイ。
スマートフォンにはこのページはありません。

  show         現在の接続先
  set          ハブのゲートウェイをこれらのツールの設定に書き込む""",
    "ai show": """使い方：nclient ai show

1ツールにつき1行：接続先のゲートウェイアドレスと、それがハブのものかどうか。""",
    "ai set": """使い方：nclient ai set

ハブのAIゲートウェイをこのコンピューターのツールに書き込みます。再実行すると更新されます。""",
    "file": """使い方：nclient file <コマンド> [引数]

マシンのファイル共有。パスワードは不要で、クライアントがハブから取得します。

  list         各マシンの共有と、このコンピューターでのマウント状態
  mount        共有をマウント
  unmount      マウントを解除
  open         マウント済みの共有をファイルマネージャーで開く

例：nclient file mount lab-gpu""",
    "file list": """使い方：nclient file list

マシンごとに共有を一覧表示します：共有名（フォルダー共有の場合はアカウントも）、
このコンピューターでのマウント先、マウントされているかどうか。""",
    "file mount": """使い方：nclient file mount <マシン>[/<共有>] [--account <アカウント>] [--path <パス> | --drive <ドライブ文字>]

共有をマウントします。何も指定しなければ既定の場所にマウントします：LinuxとmacOSでは
~/remote/<マシン>-<共有>（フォルダー共有はその後に-<アカウント>）、Windowsでは最初の
空きドライブ文字です。

  マシン/共有     マシンの名前。マシンの共有が1つなら共有名は省略可
  --account       フォルダー共有をマウントするアカウント。使えるアカウントが1つなら省略可
  --path          このフォルダーにマウント（Linux、macOS）
  --drive         このドライブ文字としてマウント（Windows）。例：Z:""",
    "file unmount": """使い方：nclient file unmount <マシン>[/<共有>] [--account <アカウント>]

マウントを解除します。フォルダー共有が複数のアカウントでマウントされている場合は、
--accountでアカウントを指定します。""",
    "file open": """使い方：nclient file open <マシン>[/<共有>] [--account <アカウント>]

マウント済みの共有をファイルマネージャーで開きます。共有はマウント済みである必要が
あります：先にnclient file mount。

  マシン/共有     マシンの名前。マシンの共有が1つなら共有名は省略可
  --account       フォルダー共有をマウントするアカウント。使えるアカウントが1つなら省略可""",
    "terminal": """使い方：nclient terminal <コマンド> <マシン> [引数]

マシン上のターミナルセッション。有効なアカウントで実行し、パスワードは不要です。

  list         マシン上のセッション
  open         新しいシェルを開く
  attach       セッションにアタッチ
  exec         コマンドを1つ実行
  set          セッションの保持と共有を変更
  stop         セッションを終了

例：nclient terminal open lab-gpu""",
    "terminal list": """使い方：nclient terminal list <マシン>

マシン上のセッション：IDの先頭部分、アカウント、開いてからの時間、保持かどうか、
共有かどうか、アタッチしている数。""",
    "terminal open": """使い方：nclient terminal open <マシン> [--account <アカウント>]

このターミナルで新しいシェルを開きます。シェルを終了するとセッションも終了します。

  --account    使用する有効なアカウント。既定は最初のもの""",
    "terminal attach": """使い方：nclient terminal attach <マシン> <セッション>

まだ保持されているセッションにアタッチします。Ctrl+]で離れてもセッションは実行を続けます。

  セッション   セッションのID、またはnclient terminal listで表示される先頭部分""",
    "terminal exec": """使い方：nclient terminal exec <マシン> [--account <アカウント>] [--tty] -- <コマンド>

コマンドを1つ実行します。入力、出力、終了コードはそのまま返ります。
スクリプトやエージェント向けです。

  --account    使用する有効なアカウント。既定は最初のもの
  --tty        コマンドにターミナルを割り当てる。対話型プログラム（htop、vim、
               プログレスバー）向け。省略時はパイプで実行し、スクリプト向け

例：nclient terminal exec lab-gpu -- nvidia-smi
    nclient terminal exec lab-gpu --tty -- htop""",
    "terminal set": """使い方：nclient terminal set <マシン> <セッション> [--persist on|off] [--share on|off]

セッションを変更します：--persistは最後のウィンドウがデタッチした後も残すかどうか、
--shareは他のクライアントがアタッチできるかどうかです。""",
    "terminal stop": """使い方：nclient terminal stop <マシン> <セッション>

セッションと、その中のすべてのプログラムを終了します。""",
    "rdp": """使い方：nclient rdp <コマンド> [引数]

リモートデスクトップ。

  list         デスクトップを共有しているマシン
  connect      ビューアーを開く

例：nclient rdp connect iffi-mac""",
    "rdp list": """使い方：nclient rdp list

デスクトップを共有しているマシンを1台1行で表示します：画面の前にいるユーザーと、
このコンピューターでビューアーが開いているかどうか。""",
    "rdp connect": """使い方：nclient rdp connect <マシン>

このマシンのデスクトップにビューアーを開きます。アクセスパスワードはクライアントが取得する
ため、入力は不要です。""",
    "settings": """使い方：nclient settings <コマンド> [引数]

クライアント自体の設定。「設定」ページと同じです。

  show         すべての設定項目と値
  set          1つを変更

例：nclient settings set language zh-CN""",
    "settings show": """使い方：nclient settings show

1項目につき1行：名前、値、指定できる値。""",
    "settings set": """使い方：nclient settings set <名前> <値>

設定を1つ変更します。名前と指定できる値はnclient settings showで確認できます。""",
    "update": """使い方：nclient update <コマンド> [引数]

新しいクライアント。「設定」ページの「更新」カードと同じです。

  check        リリースサイトで新しいクライアントを確認
  install      新しいクライアントをダウンロードしてインストール

例：nclient update install""",
    "update check": """使い方：nclient update check

リリースサイトで新しいクライアントを確認します。このクライアントのバージョンと、
新しいバージョンがあればそのバージョンを表示します。""",
    "update install": """使い方：nclient update install [--yes]

新しいクライアントをダウンロードし、リリースのSHA256SUMSで検証して、システムの
インストーラーに渡します。インストーラーは管理者の承認を求め、このクライアントを閉じて
新しいバージョンを起動します。

  --yes        確認せずにインストール

例：nclient update install --yes""",
}
