"""The words of ``nclient`` in Korean."""

# What each typed refusal or failure code says.
CODE_WORDS = {
    "client_not_running": "클라이언트가 실행 중이 아닙니다. 먼저 nclient gui를 실행하세요.",
    "resident_not_running": "클라이언트가 실행 중이 아닙니다. 먼저 nclient gui를 실행하세요.",
    "busy": "클라이언트가 아직 이전 요청을 처리하고 있습니다",
    "crashed": "이 컴퓨터에서 이전 요청이 실패했습니다",
    "root_refused": "nclient는 본인 계정으로 실행해야 하며 root로는 실행할 수 없습니다",
    "bundle_missing": "이 설치에 {binary} 파일이 없습니다. 클라이언트를 다시 설치하세요",
    "unknown_terminal": "허브가 {device_id} 머신의 터미널을 제공하지 않습니다",
    "permission_denied": "허브가 이 클라이언트에 {kind} 권한을 주지 않았습니다",
    "agent_offline": "{device} 머신이 오프라인입니다",
    "connect_failed": "허브가 그 서비스에 연결하지 못했습니다({reason})",
    "connect_limit": "이 클라이언트가 허브를 통해 연 연결이 너무 많습니다({limit})",
    "port_not_published": "그 머신은 지금 {port} 포트를 게시하지 않습니다",
    "admission_paused": "허브가 새 참가를 일시 중지했습니다. 이 클라이언트는 {retry_after_s}초 후 다시 시도합니다",
    "control_unavailable": "허브가 바빠서 응답하지 않았습니다. 잠시 후 다시 시도하세요.",
    "shell_unknown": "허브에 더 이상 그 터미널이 없습니다",
    "terminal_input_failed": "클라이언트가 이 터미널을 종료했습니다. 키 입력을 읽을 수 없습니다({detail})",
    "terminal_account_missing": "이 머신의 터미널에 활성화된 계정이 없습니다. 머신 페이지에서 계정을 하나 활성화하세요.",
    "account_not_enabled": "이 머신의 터미널에 {account} 계정이 활성화되어 있지 않습니다.",
    "key_missing": "{account} 계정의 SSH 서버에 허브가 발급한 키가 없습니다. 이 모듈을 다시 적용하세요.",
    "op_unknown": "이 에이전트는 파일에 {op} 작업을 할 수 없습니다.",
    "session_not_owned": "이 세션은 다른 사람의 것이며 공유되지 않았습니다",
    "session_unknown": "그 머신이 더 이상 이 세션을 유지하지 않습니다",
    "account_unknown": "그 머신에 {account} 계정이 없습니다",
    "shell_program_unusable": "그 머신에서 {path} 프로그램을 실행할 수 없습니다",
    "kind_unknown": "허브 버전이 너무 오래되어 열 수 없습니다. 먼저 허브를 업데이트하세요",
    "overlay_daemon_down": "이 기기의 가상 네트워크 서비스가 실행 중이 아닙니다. 클라이언트를 다시 설치하세요",
    "overlay_not_authorized": "이 기기는 가상 네트워크 참가가 승인되지 않았습니다",
    "overlay_other_network": "이 기기는 이미 다른 가상 네트워크에 있습니다. {network} 네트워크에 참가하려면 먼저 나가세요",
    "overlay_join_failed": "가상 네트워크 참가 실패: {detail}",
    "overlay_leave_failed": "가상 네트워크 나가기 실패: {detail}",
    "overlay_routes_failed": "서브넷 경로 적용 실패: {detail}",
    "overlay_key_failed": "허브가 {provider} 참가용 키를 주지 않았습니다. 다른 방법으로 허브에 연결한 뒤 다시 시도하세요",
    "overlay_key_refused": "Tailscale이 이 키를 거부했습니다: {detail}",
    "overlay_unknown": "이 허브는 키를 만들 수 있는 {provider} 서비스를 실행하지 않습니다",
    "tailscale_oauth_refused": "Tailscale이 허브의 OAuth 클라이언트를 거부했습니다: {detail}",
    "tailscale_tag_refused": "허브의 OAuth 클라이언트가 해당 태그를 부여할 수 없습니다: {detail}",
    "tailscale_unreachable": "허브가 Tailscale에 연결하지 못했습니다: {detail}",
    "tailscale_not_configured": "허브에 저장된 Tailscale OAuth 클라이언트가 없습니다",
    "overlay_network_invalid": "잘못된 가상 네트워크 이름: 허브가 알려 준 이름을 이 클라이언트에서 사용할 수 없습니다",
    "overlay_peer_invalid": "잘못된 부트스트랩 피어: 허브가 알려 준 주소에 이 클라이언트가 연결할 수 없습니다",
    "overlay_secret_missing": "가상 네트워크의 키가 전달되지 않았습니다. 다시 시도하세요",
    "overlay_restart_failed": "가상 네트워크 서비스를 다시 시작할 수 없습니다",
    "overlay_console_invalid": "잘못된 콘솔 주소: 허브가 알려 준 EasyTier 콘솔을 이 클라이언트에서 사용할 수 없습니다",
    "overlay_request_invalid": "잘못된 요청: 가상 네트워크 서비스가 이 요청을 이해하지 못했습니다. 클라이언트를 업데이트하세요",
    "overlay_missing": "이 허브는 가상 네트워크를 게시하지 않습니다",
    "overlay_no_address": "가상 네트워크가 제때 이 기기에 주소를 할당하지 않았습니다",
    "overlay_hub_unreachable": "허브가 가상 네트워크를 통해 제때 응답하지 않았습니다",
    "overlay_engine_stopped": "가상 네트워크가 멈췄습니다",
    "overlay_withdrawn": "허브가 더 이상 {network} 네트워크를 제공하지 않습니다",
    "overlay_auto_connect_other": "{hub} 허브가 이미 시작 시 자체 가상 네트워크를 사용합니다",
    "overlay_running_here": "이 기기에서 이미 {engine} 서비스가 실행 중입니다",
    "bench_busy": "허브가 이미 다른 테스트를 실행 중입니다. 끝난 뒤 다시 시도하세요",
    "path_last": "경로를 하나 이상 켜 두어야 합니다",
    "test_missing": "이 허브에는 아직 완료된 테스트가 없습니다",
    "export_failed": "보고서를 저장하지 못했습니다: {detail}",
    "config_unwritable": "클라이언트 설정을 저장할 수 없습니다: {detail}",
    "clipboard_unreadable": "클립보드를 읽을 수 없습니다: {detail}",
    "clipboard_unwritable": "클립보드에 쓸 수 없습니다: {detail}",
    "web_token_missing": "허브가 이 웹 페이지의 토큰을 주지 않았습니다. 다시 시도하세요",
    "port_taken": "{port}번 로컬 포트가 이미 사용 중입니다. nclient app set으로 이 항목에 다른 포트를 지정하세요",
    "local_port_invalid": "1024에서 65535 사이의 포트를 지정하세요. {port} 포트는 쓸 수 없습니다",
    "app_in_use": "먼저 앱을 중지하세요: nclient app stop",
    "app_not_in_use": "먼저 앱을 사용하세요: nclient app use",
    "app_no_page": "이 앱에는 열 수 있는 웹 페이지가 없습니다",
    "unknown_app": "이 클라이언트에 그런 앱이 없습니다",
    "setting_value_unknown": "{name} 항목은 {value} 값으로 설정할 수 없습니다. nclient settings show를 참고하세요",
    "ticket_spent": "허브가 이 링크를 거부했습니다. 이미 사용되었거나 만료되었습니다. 이 허브에서 나간 뒤 새 링크로 다시 참가하세요",
    "mount_not_authorized": "이 컴퓨터에서 마운트가 승인되지 않았습니다",
    "mount_timed_out": "시스템이 10분 안에 마운트를 끝내지 못했습니다. 다시 마운트하세요",
    "mount_tooling_missing": "이 컴퓨터에 마운트 도구가 없습니다",
    "mount_request_invalid": "잘못된 마운트 요청: {field} 항목은 사용할 수 없습니다",
    "control_peer_refused": "실행 중인 클라이언트는 다른 계정의 것입니다",
    "control_quit_only": "실행 중인 클라이언트는 다른 계정의 것입니다. 다른 계정의 관리자는 종료만 요청할 수 있습니다",
    "control_socket_unavailable": "이 세션에서는 클라이언트를 시작할 수 없습니다",
    "control_channel_closed": "클라이언트가 더 이상 응답하지 않습니다. 다시 여세요",
    "client_internal": "클라이언트에 예기치 않은 오류가 발생했습니다. 로그를 확인하세요",
    "client_disabled": "허브가 이 기기를 비활성화했습니다",
    "link_missing": "허브 클라이언트 페이지의 링크를 붙여 넣으세요",
    "link_unreadable": "참가 링크가 아닙니다. 허브에서 한 줄 전체를 복사하세요",
    "link_incomplete": "이 링크에는 허브 주소와 토큰이 없습니다",
    "link_not_for_client": "에이전트용 링크입니다",
    "enroll_refused": "허브가 이 링크를 거부했습니다. 만료되었을 수 있으니 새 링크를 만드세요",
    "enroll_no_token": "허브가 토큰을 보내지 않았습니다",
    "hub_refused": "허브가 이 클라이언트의 토큰을 거부했습니다",
    "hub_untrusted": "허브의 키가 일치하지 않습니다. 허브를 초기화했다면 다시 참가하세요.",
    "hub_key_missing": "이 바인딩은 0.5 버전의 것이며 허브는 더 이상 이전하지 않습니다. 새 링크로 허브에 다시 참가하세요.",
    "binding_unknown": "이 허브에 이 클라이언트의 기록이 없습니다. 새 링크로 다시 참가하세요",
    "role_mismatch": "허브에 따르면 이 링크는 클라이언트용 링크가 아닙니다",
    "hello_invalid": "잘못된 핸드셰이크: 허브가 이 클라이언트를 읽지 못했습니다. 클라이언트를 업데이트하세요",
    "unknown_hub": "이 클라이언트는 그 허브에 참가하지 않았습니다",
    "ambiguous_hub": "여러 허브에 참가해 있습니다. --hub로 하나를 지정하세요: {hubs}",
    "no_exit_hub": "AI 도구는 연결된 허브만 가리킬 수 있습니다",
    "hub_unreachable": "허브에 연결할 수 없습니다",
    "hub_reply_unreadable": "클라이언트가 허브의 응답을 읽지 못했습니다",
    "protocol_too_old": "이 클라이언트는 프로토콜 {peer} 버전을 쓰고, 허브는 {min} 버전 이상을 받습니다. 클라이언트를 업그레이드하세요",
    "protocol_too_new": "이 클라이언트는 프로토콜 {peer} 버전을, 허브는 {hub} 버전을 씁니다. 먼저 허브를 업그레이드하세요",
    "no_endpoint": "허브가 아직 이 클라이언트에 키를 발급하지 않았습니다",
    "ai_tools_managed": "에이전트가 관리하는 머신입니다. 허브 패널의 머신 페이지에서 AI 도구를 설정하세요.",
    "mountpoint_not_empty": "그 폴더가 비어 있지 않습니다",
    "share_login_rejected": "사용자 이름 또는 비밀번호가 틀렸습니다. 다시 마운트하고 다시 입력하세요",
    "share_hub_login_rejected": "허브가 준 로그인 정보가 거부되었습니다. 패널에서 이 머신의 파일 공유를 확인하세요",
    "share_access_denied": "로그인이 거부되었습니다. 비밀번호가 틀렸거나 이 계정은 이 공유를 사용할 수 없습니다",
    "share_not_found": "호스트에 이 공유가 없습니다",
    "share_unreachable": "호스트에 연결할 수 없습니다. 잠시 후 마운트를 다시 시도합니다",
    "share_session_conflict": "Windows가 이미 다른 계정으로 이 서버에 연결되어 있습니다. 먼저 그 연결을 끊으세요",
    "mountpoint_in_use": "다른 공유가 이미 {path} 경로에 마운트되도록 설정되어 있습니다",
    "credentials_missing": "저장된 로그인 정보가 없어졌습니다. 공유를 다시 마운트하고 입력하세요",
    "fs_refused": "이 계정은 그 폴더를 사용할 수 없습니다",
    "client_held": "이 컴퓨터에서 {account} 계정의 클라이언트가 실행 중입니다. 한 컴퓨터에서는 한 번에 한 사람의 클라이언트만 실행됩니다",
    "client_binary_invalid": "잘못된 프로그램: 설치된 클라이언트가 아니므로 클라이언트 시스템 서비스가 이 프로그램을 처리하지 않습니다",
    "client_not_holder": "클라이언트 시스템 서비스가 이 클라이언트를 받아들이지 않았습니다. 클라이언트를 종료한 뒤 다시 여세요",
    "files_adapter_unavailable": "파일 어댑터를 시작할 수 없습니다: {detail}. NeutrinoClientDaemon 서비스를 확인하세요",
    "folder_open_failed": "파일 관리자가 {path} 경로를 열지 못했습니다",
    "share_not_mounted": "먼저 공유를 마운트하세요: nclient file mount",
    "mountpoint_invalid": "잘못된 마운트 경로: 홈 아래의 폴더를 입력하세요(예: ~/remote/share)",
    "mountpoint_not_drive_letter": "비어 있는 드라이브 문자를 입력하세요(예: N:)",
    "service_unknown": "허브가 더 이상 그 서비스를 게시하지 않습니다",
    "rdp_not_shared": "그 데스크톱은 더 이상 공유되지 않습니다",
    "vault_locked": "허브의 보관함가 잠겨 있어 이 클라이언트의 키를 가져올 수 없습니다",
    "rdp_no_desktop": "이 세션에는 뷰어를 열 화면이 없습니다",
    "rdp_launch_failed": "RustDesk 뷰어를 시작할 수 없습니다: {detail}",
    "rdp_no_address": "그 머신이 연결할 수 있는 주소를 게시하지 않았습니다",
    "rdp_viewer_open": "이 데스크톱에 이미 뷰어가 열려 있습니다. 먼저 닫으세요",
    "unsupported_platform": "이 컴퓨터에서는 이 작업을 지원하지 않습니다",
    "update_not_packaged": "이 클라이언트는 릴리스 패키지가 아니므로 스스로 업데이트하지 않습니다",
    "update_no_package": "최신 릴리스에 {os} {arch}용 클라이언트 패키지가 없습니다",
    "update_declined": "관리자 승인을 받지 못해 아무것도 설치하지 않았습니다",
    "update_install_failed": "시스템 설치 프로그램이 오류로 종료되었습니다({exit_code})",
    "update_pkexec_missing": "이 컴퓨터에 업데이트에 필요한 pkexec가 없습니다. pkexec를 설치하거나 새 클라이언트를 직접 설치하세요",
    "download_failed": "{file} 파일을 제공한 릴리스 사이트가 없습니다. 나중에 다시 시도하세요",
    "gui_webkitgtk_missing": "창을 띄우려면 WebKitGTK가 필요합니다. 설치하세요: sudo apt install {packages}",
    "gui_webview2_missing": "창을 띄우려면 {runtime} 런타임이 필요합니다. 설치한 뒤 다시 시도하세요",
    "gui_wkwebview_missing": "창을 띄우려면 pyobjc가 필요합니다. 설치하세요: pip install {packages}",
    "ssh_entry_unknown": "{machine} 머신은 {account} 계정에 SSH를 열지 않았습니다",
    "ssh_jump_invalid": "잘못된 점프 호스트: {field} 값이 올바르지 않습니다",
    "ssh_jump_name_taken": "{name} 이름의 점프 호스트가 이미 있습니다",
    "ssh_jump_unknown": "{name} 이름의 점프 호스트가 없습니다",
    "ssh_jump_via_unknown": "연결된 허브에 SSH가 열린 그 머신이 없습니다",
    "ssh_key_unwritable": "{machine} 머신의 SSH 키를 저장할 수 없습니다: {detail}",
    "transport_missing": "이 설치에 neutrino_transport가 없습니다. 클라이언트를 다시 설치하세요",
    "transport_unavailable": "클라이언트의 전송 프로세스가 실행 중이 아닙니다. 클라이언트를 종료한 뒤 다시 여세요",
    "rdp_nobody_seated": "그 머신의 화면 앞에 아무도 없습니다",
    "rdp_screen_not_allowed": "그 머신은 아직 화면 공유를 허용하지 않습니다",
    "unknown_request": "클라이언트가 이 요청을 인식할 수 없습니다",
}

# The state tokens a row reports.
STATE_WORDS = {
    "installed": "준비됨",
    "absent": "설치 안 됨",
    "failed": "실패",
    "unknown": "클라이언트 대기 중",
    "replaced": "다른 클라이언트로 대체됨",
    "on": "참가함",
    "joining": "참가 중",
    "leaving": "나가는 중",
}

# Where a mount record stands.
MOUNT_STATE_WORDS = {
    "queued": "클라이언트 대기 중",
    "mounting": "마운트 중",
    "pending": "마운트 대기",
    "mounted": "마운트됨",
    "unmounting": "마운트 해제 중",
    "detached": "마운트 안 됨",
    "failed": "실패",
}

# Every other line a command prints.
LINES = {
    "not_joined": "이 클라이언트는 아직 허브에 참가하지 않았습니다",
    "quit_asked": "클라이언트에 종료를 요청했습니다",
    "nothing_changed": "변경 사항 없음",
    "no_terminal": "오류: 응답할 터미널이 없습니다. --yes를 붙여 다시 실행하면 확인 없이 진행합니다",
    "exec_command_missing": "-- 뒤에 명령을 쓰세요. 예: nclient terminal exec <머신> -- uptime",
    "session_ambiguous": "{machine} 머신에 {prefix} 접두사로 시작하는 세션이 여러 개 있습니다. ID를 더 입력하세요:",
    "joined": "{url} 허브에 참가했습니다. 연결하는 중",
    "link_prompt": "참가 링크를 붙여 넣으세요: ",
    "leave_question": "{hub} 허브에서 나갈까요? 포워딩, 마운트, 뷰어가 모두 종료됩니다 [y/N] ",
    "left": "{hub} 허브에서 나갔습니다",
    "panel_opening": "{hub} 허브의 패널을 여는 중",
    "unknown_name": "이름이 {name}인 {what}이(가) 없습니다. 있는 것: {names}",
    "unknown_name_none": "이름이 {name}인 {what}이(가) 없습니다. 하나도 없습니다",
    "ambiguous_name": "{name}에 해당하는 {what}이(가) 둘 이상입니다. 하나를 지정하세요: {names}",
    "what_machine": "머신",
    "what_hub": "허브",
    "what_app": "앱",
    "what_share": "공유",
    "what_entry": "항목",
    "what_account": "계정",
    "what_setting": "설정 항목",
    "opening": "여는 중: {address}",
    "forwarding": "포워딩됨: {address}",
    "stopped": "중지됨: {app}",
    "port_value_invalid": "--port는 <항목>=<포트> 형식으로 쓰세요. {value} 값은 안 됩니다",
    "port_missing": "--port <항목>=<포트>를 하나 이상 쓰세요",
    "in_use": "사용 중",
    "not_in_use": "사용 안 함",
    "yes": "예",
    "no": "아니요",
    "none": "-",
    "source_module": "모듈",
    "source_declared": "선언",
    "source_manual": "수동",
    "kind_web": "웹",
    "kind_port": "포트",
    "kind_ssh": "ssh",
    "kind_file": "파일",
    "unhealthy": "현재 접속 불가",
    "ask_user": "{share} 사용자 이름: ",
    "ask_password": "{share} 비밀번호: ",
    "user_missing": "선언된 공유에는 사용자 이름이 필요합니다",
    "ai_hub": "허브의 것",
    "ai_own": "자체",
    "ai_switching": "도구 전환 중",
    "ai_none": "이 클라이언트에 AI 게이트웨이를 게시한 허브가 없습니다",
    "ai_set": "도구가 {address} 주소를 가리킵니다",
    "rdp_open": "뷰어 열림",
    "rdp_opening": "{machine} 머신의 뷰어를 여는 중",
    "rdp_nobody": "화면 앞에 아무도 없음",
    "on": "on",
    "off": "off",
    "ssh_config_absent": "{path} 파일이 아직 작성되지 않았습니다",
    "ssh_jump_via_gone": "경유하던 머신이 더 이상 없음",
    "ssh_jump_saved": "{name} 저장됨",
    "ssh_jump_removed": "{name} 삭제됨",
    "ssh_jump_unchanged": "--name, --host, --port, --via, --account, --key 중 하나 이상을 쓰세요",
    "ssh_installed": "~/.ssh/config에 Include ~/.ssh/neutrino_config를 추가했습니다",
    "ssh_uninstalled": "~/.ssh/config에서 Include ~/.ssh/neutrino_config를 제거했습니다",
    "session_flags_missing": "--persist on|off, --share on|off 중 하나 또는 둘 다 쓰세요",
    "terminal_none": "{machine} 머신에 세션이 없습니다",
    "terminal_session": "세션",
    "terminal_account": "계정",
    "terminal_open_for": "열린 시간",
    "terminal_persistent": "유지",
    "terminal_shared": "공유",
    "terminal_attached": "연결",
    "see_help": "{command} -h 참고",
    "update_newer": "이 클라이언트는 {current} 버전입니다. {version} 버전이 나왔습니다",
    "update_on_newest": "이 클라이언트는 {current} 버전으로 최신입니다",
    "update_question": "이 클라이언트를 {current} 버전에서 {version} 버전으로 업데이트할까요? 설치 프로그램이 클라이언트를 닫고 새 버전을 시작합니다 [y/N] ",
    "update_downloading": "{version} 다운로드 중",
    "update_handed_over": "시스템 설치 프로그램이 {version} 버전을 넘겨받았습니다. 설치가 끝나면 클라이언트가 다시 시작됩니다",
    "hub_flags_missing": "--path <경로>=on|off, --auto-connect on|off 중 하나 또는 둘 다 쓰세요",
    "path_value_invalid": "--path는 <경로>=on|off 형식으로 쓰세요. {value} 값은 안 됩니다",
    "what_path": "경로",
    "hub_saved": "{hub} 허브의 스위치를 저장했습니다",
    "test_exported": "보고서를 {path} 경로에 저장했습니다",
}

# What -h prints at every level, by the words of the command.
HELP = {
    "": """사용법: nclient <명령> [인수]

Neutrino 클라이언트의 명령줄입니다. 창의 버튼 하나하나가 여기의 명령 하나에 대응합니다.

프로그램 자체
  gui          클라이언트와 창 실행
  quit         실행 중인 클라이언트 중지

기본 기능
  ssh          ssh로 머신에 로그인, 다른 프로그램용 구성과 프록시

페이지
  hub          허브: 참가, 나가기, 패널 열기
  app          앱: 포워딩과 열기
  ai           AI: 이 컴퓨터의 도구가 가리키는 게이트웨이(휴대폰에는 없음)
  file         파일: 머신의 공유 마운트
  terminal     터미널: 머신의 세션
  rdp          데스크톱: 원격 데스크톱
  settings     설정: 클라이언트 자체 설정
  update       업데이트: 새 클라이언트를 확인하고 설치

옵션
  -h, --help     이 도움말 출력
  --version      클라이언트 버전
  --hub <허브>   여러 허브에 참가했을 때 명령을 적용할 허브. 하나뿐이면 쓰지 않아도 되고,
                 여러 개인데 쓰지 않으면 이 옵션이 필요한 명령이 허브 이름을 보여 줍니다

명령 뒤에 -h를 붙이면 인수를 볼 수 있습니다. 예: nclient app open -h""",
    "gui": """사용법: nclient gui

클라이언트와 창을 실행합니다. 이미 실행 중이면 창을 앞으로 가져옵니다.""",
    "quit": """사용법: nclient quit

실행 중인 클라이언트를 중지합니다. 창을 닫고 모든 포워딩과 마운트를 끝냅니다.""",
    "ssh": """사용법: nclient ssh <명령> [인수]

ssh로 머신에 로그인합니다. 에이전트에는 자체 SSH 서버가 있으며, 허브가 발급한 키만
받고 비밀번호는 받지 않습니다.

  list         ssh가 열린 머신, 각 머신에서 활성화된 계정과 로컬 주소
  open         머신에 로그인
  config       다른 프로그램용 ssh 구성
  proxy        ProxyCommand용, 직접 입력하지 않음
  jump         허브 밖에 있으며 머신을 경유해 접속하는 호스트

예: nclient ssh open lab-gpu""",
    "ssh list": """사용법: nclient ssh list

ssh가 열린 머신을 나열합니다. 머신마다 한 줄이며, 뒤에 활성화된 계정이 오고 첫 번째가
기본 계정입니다. 각 계정 뒤에는 FileZilla처럼 호스트와 포트만 받는 프로그램용 로컬
주소가 붙습니다. 클라이언트가 실행 중인 동안 계속 포워딩됩니다.

예: nclient ssh list
  lab-gpu     iffi 127.0.0.1:26017  lab 127.0.0.1:29443
  iffi-mac    iffi 127.0.0.1:24802""",
    "ssh open": """사용법: nclient ssh open [<계정>@]<머신> [-- <명령>]

머신에 로그인합니다. 계정을 쓰지 않으면 첫 번째 활성화된 계정을 씁니다. --를 쓰면
그 명령만 실행하고 끝나면 종료합니다.

  머신         머신 이름, 창에 표시된 그대로
  계정         사용할 계정, 활성화된 계정이어야 함
  -- 명령      이 명령만 실행, 입력, 출력, 종료 코드를 그대로 유지

예: nclient ssh open lab-gpu
    nclient ssh open lab@lab-gpu -- nvidia-smi""",
    "ssh config": """사용법: nclient ssh config <명령>

클라이언트는 모든 머신에 대한 ssh 구성 하나(~/.ssh/neutrino_config)를 쓰고, 머신 목록이
바뀔 때마다 다시 씁니다. 이 명령들은 그 구성을 보여 주고, ~/.ssh/config에 포함할지
정합니다.

  show         그 구성 출력
  install      ~/.ssh/config에 Include 한 줄 추가, ssh, scp, VS Code가 <머신>.nt를 인식
  uninstall    그 Include 줄 제거

예: nclient ssh config install""",
    "ssh config show": """사용법: nclient ssh config show

~/.ssh/neutrino_config의 경로와 내용을 출력합니다.""",
    "ssh config install": """사용법: nclient ssh config install

~/.ssh/config 맨 앞에 Include ~/.ssh/neutrino_config 줄을 한 번 추가합니다. 이미 있으면
그대로 둡니다. 그 뒤로 ssh lab-gpu.nt, scp, sftp, rsync, VS Code Remote-SSH를 바로 쓸 수 있습니다.""",
    "ssh config uninstall": """사용법: nclient ssh config uninstall

~/.ssh/config에서 그 Include 줄을 제거합니다. Neutrino 자체 파일은 남습니다.""",
    "ssh proxy": """사용법: nclient ssh proxy [<계정>@]<머신>[.nt]

ssh의 ProxyCommand용입니다. 표준 입력과 출력을 그 머신에 있는 계정의 SSH 서버에
연결합니다. 구성에는 ProxyCommand nclient ssh proxy %r@%h가 쓰여 있으므로
"계정@머신.nt"를 받습니다. .nt는 떼어 내고, 계정이 없으면 첫 번째 활성화된 계정을
씁니다. 클라이언트가 실행 중이어야 합니다. 직접 입력할 일은 거의 없습니다.

  머신         머신 이름, .nt는 있어도 없어도 됨
  계정         활성화된 계정""",
    "ssh jump": """사용법: nclient ssh jump <명령>

점프 호스트: 대학 서버처럼 허브 밖에 있으며, ssh가 사용자의 머신 하나를 경유해 접속하는
호스트입니다. 각각은 ~/.ssh/neutrino_config 안의 Host 블록이고 ProxyJump는
<머신>.nt입니다. ~/.ssh/config가 그 파일을 포함하면 ssh <이름>으로 접속할 수 있습니다.

  list         각 점프 호스트, 접속 대상, 경유하는 머신
  add          점프 호스트 추가
  edit         점프 호스트 변경
  remove       점프 호스트 삭제

예: nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump list": """사용법: nclient ssh jump list

점프 호스트마다 한 줄: 이름, [계정@]호스트:포트, 경유하는 머신(<머신>.nt), 키 파일.""",
    "ssh jump add": """사용법: nclient ssh jump add <이름> <호스트> --via <머신> [--port <포트>] [--account <계정>] [--key <파일>]

점프 호스트를 추가합니다. 경유하는 머신에는 그 머신의 기본 계정으로 접속합니다.

  이름         ssh가 접속할 때 쓰는 이름, 영문자, 숫자, . - _만 가능, .nt로 끝날 수 없음
  호스트       도메인 이름 또는 주소
  --via        경유하는 ssh가 열린 머신, .nt는 있어도 없어도 됨
  --port       ssh 포트, 쓰지 않으면 22
  --account    로그인할 계정, 쓰지 않으면 ssh가 입력한 계정이나 본인 계정을 씀
  --key        키 파일, 쓰지 않으면 ssh가 평소 키를 씀

예: nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump edit": """사용법: nclient ssh jump edit <이름> [--name <이름>] [--host <호스트>] [--port <포트>] [--via <머신>] [--account <계정>] [--key <파일>]

점프 호스트를 변경합니다. 쓰지 않은 항목은 그대로 둡니다. --account나 --key에 빈 값을
주면 그 항목을 뺍니다.

예: nclient ssh jump edit gpu1 --port 2222""",
    "ssh jump remove": """사용법: nclient ssh jump remove <이름>

점프 호스트와 그 블록을 삭제합니다.

예: nclient ssh jump remove gpu1""",
    "hub": """사용법: nclient hub <명령> [인수]

참가한 허브.

  list         각 허브의 연결 상태와 연결 방식
  join         링크로 허브에 참가
  leave        허브에서 나가기
  open         포워딩을 거쳐 브라우저에서 허브 패널 열기
  show         허브 세부 정보: 세션, 오늘 사용량, 각 경로, 마지막 테스트
  set          허브의 경로와 '시작 시 사용' 켜기/끄기
  test         허브의 각 경로 측정

예: nclient hub join "neutrino://…\"""",
    "hub list": """사용법: nclient hub list

허브마다 한 줄: 이름, 연결 상태, 연결 방식(LAN, NetBird, EasyTier, SSH 릴레이, 자체 frp 서버,
직접 연결, SakuraFrp, OpenFrp, ChmlFrp, Cloudflare), 왕복 시간.""",
    "hub join": """사용법: nclient hub join <링크>

패널이 만든 링크로 허브에 참가합니다. 링크는 한 번만, 30분 동안 쓸 수 있습니다.

  링크         패널의 '새 클라이언트 링크'가 주는 한 줄""",
    "hub leave": """사용법: nclient hub leave <허브> [--yes]

허브에서 나갑니다. 포워딩과 마운트를 끝내고, 가상 네트워크에서 나가고, 바인딩을
삭제합니다.

  허브         허브 이름, 또는 nclient hub list의 번호
  --yes        확인하지 않음""",
    "hub open": """사용법: nclient hub open <허브>

클라이언트의 포워딩을 거쳐 브라우저에서 이 허브의 패널을 엽니다. 이 클라이언트에
패널 권한이 있어야 합니다.

  허브         허브 이름, 또는 번호""",
    "hub show": """사용법: nclient hub show <허브>

허브 세부 정보를 출력합니다: 연결 상태, 현재 세션의 경로, 왕복 시간, 지속 시간과 전송량,
기능별 오늘 사용량, 마지막 회차의 각 경로 주소와 결과, 마지막 테스트 요약.

  허브         허브 이름, 또는 번호""",
    "hub set": """사용법: nclient hub set <허브> [--path <경로>=on|off] [--auto-connect on|off]

허브 '구성'의 스위치를 바꿉니다. 회차마다 시도할 경로와 '시작 시 사용'(클라이언트가
시작할 때 이 허브의 가상 네트워크 사용)입니다. 경로는 하나 이상 켜져 있어야 하며,
'시작 시 사용'은 한 번에 한 허브만 켤 수 있습니다.

  허브            허브 이름, 또는 번호
  --path          경로와 on 또는 off, 경로가 여럿이면 여러 번 씀
  --auto-connect  on 또는 off

예: nclient hub set home --path ssh_relay=off""",
    "hub test": """사용법: nclient hub test <허브> [--traffic 1|10|100] [--export <파일>]

허브의 각 경로를 차례로 측정하고, 테스트가 끝나면 요약 표를 출력합니다. 연결되지 않은
허브는 각 경로의 연결 여부만 테스트합니다.

  허브         허브 이름, 또는 번호
  --traffic    경로당 대략 전송할 MB: 1, 10(기본값) 또는 100
  --export     보고서를 이 파일에 저장, 보고서에는 주소가 없음

예: nclient hub test home --export report.json""",
    "app": """사용법: nclient app <명령> [인수]

머신에 게시된 앱. 앱에는 항목(웹, 포트)이 하나 이상 있습니다.

  list         머신별 앱, 항목, 로컬 주소
  use          앱 사용: 각 항목을 포워딩
  open         사용 중인 앱의 웹 페이지를 브라우저에서 열기
  stop         포워딩 종료
  set          항목의 로컬 포트 고정

예: nclient app use gitea""",
    "app list": """사용법: nclient app list

머신별로 앱을 나열합니다: 이름, 출처, 각 항목의 종류와 로컬 주소, 사용 여부.""",
    "app use": """사용법: nclient app use <앱>

앱을 사용합니다. 각 항목을 포워딩하고 로컬 주소를 출력합니다. 웹 항목의 로컬 주소는
<앱>.<머신>.localhost:<포트>, 포트 항목은 127.0.0.1:<포트>이며, 포트는 처음 정해진
뒤로 바뀌지 않습니다.

  앱           앱 이름, 두 머신에 같은 이름이 있으면 <머신>/<앱>""",
    "app open": """사용법: nclient app open <앱>

앱의 첫 번째 http 또는 https 항목을 브라우저에서 엽니다. 앱이 사용 중이어야 합니다.
먼저 nclient app use를 실행하세요.

  앱           앱 이름, 두 머신에 같은 이름이 있으면 <머신>/<앱>""",
    "app stop": """사용법: nclient app stop <앱>

이 앱의 포워딩을 끝냅니다.

  앱           앱 이름, 두 머신에 같은 이름이 있으면 <머신>/<앱>""",
    "app set": """사용법: nclient app set <앱> --port <항목>=<포트>

항목 하나의 로컬 포트를 고정합니다. 항목 이름은 nclient app list에 있습니다.

  앱                  앱 이름
  --port 항목=포트    한 번에 하나, 여러 번 쓸 수 있음, 포트를 비우면 허브의 값으로 돌아감""",
    "ai": """사용법: nclient ai <명령>

이 컴퓨터의 AI 도구(claude, codex, gemini, opencode)가 가리키는 게이트웨이. 휴대폰에는
이 페이지가 없습니다.

  show         지금 가리키는 곳
  set          허브의 게이트웨이를 이 도구들의 구성에 기록""",
    "ai show": """사용법: nclient ai show

도구마다 한 줄: 가리키는 게이트웨이 주소, 그리고 허브의 것인지 여부.""",
    "ai set": """사용법: nclient ai set

허브의 AI 게이트웨이를 이 컴퓨터의 도구에 기록합니다. 다시 실행하면 새로 고칩니다.""",
    "file": """사용법: nclient file <명령> [인수]

머신의 파일 공유. 비밀번호는 필요 없으며 클라이언트가 허브에서 받아 옵니다.

  list         머신별 공유와 이 기기의 마운트 여부
  mount        공유 마운트
  unmount      마운트 해제
  open         마운트된 공유를 파일 관리자에서 열기

예: nclient file mount lab-gpu""",
    "file list": """사용법: nclient file list

머신별로 공유를 나열합니다: 공유 이름(폴더 공유는 계정 포함), 이 기기의 마운트 위치,
마운트 여부.""",
    "file mount": """사용법: nclient file mount <머신>[/<공유>] [--account <계정>] [--path <경로> | --drive <드라이브>]

공유를 마운트합니다. 아무것도 지정하지 않으면 기본 위치를 씁니다. Linux와 macOS에서는
~/remote/<머신>-<공유>(폴더 공유는 뒤에 -<계정>), Windows에서는 첫 번째 빈 드라이브
문자입니다.

  머신/공유       머신 이름, 머신에 공유가 하나뿐이면 공유 이름은 생략 가능
  --account       폴더 공유를 마운트할 계정, 쓸 수 있는 계정이 하나뿐이면 생략 가능
  --path          이 폴더에 마운트(Linux, macOS)
  --drive         이 드라이브 문자로 마운트(Windows), 예: Z:""",
    "file unmount": """사용법: nclient file unmount <머신>[/<공유>] [--account <계정>]

마운트를 해제합니다. 폴더 공유가 여러 계정으로 마운트되어 있으면 --account로 계정을
지정하세요.""",
    "file open": """사용법: nclient file open <머신>[/<공유>] [--account <계정>]

마운트된 공유를 파일 관리자에서 엽니다. 공유가 마운트되어 있어야 합니다. 먼저 nclient
file mount를 실행하세요.

  머신/공유       머신 이름, 머신에 공유가 하나뿐이면 공유 이름은 생략 가능
  --account       폴더 공유를 마운트한 계정, 쓸 수 있는 계정이 하나뿐이면 생략 가능""",
    "terminal": """사용법: nclient terminal <명령> <머신> [인수]

머신의 터미널 세션. 활성화된 계정으로 실행하며 비밀번호는 필요 없습니다.

  list         머신의 세션
  open         새 셸 열기
  attach       세션에 연결
  exec         명령 하나 실행
  set          세션의 유지와 공유 변경
  stop         세션 종료

예: nclient terminal open lab-gpu""",
    "terminal list": """사용법: nclient terminal list <머신>

머신의 세션: ID 앞부분, 계정, 열린 시간, 유지 여부, 공유 여부, 연결된 수.""",
    "terminal open": """사용법: nclient terminal open <머신> [--account <계정>]

이 터미널에서 새 셸을 엽니다. 셸을 나가면 끝납니다.

  --account    사용할 활성화된 계정, 기본값은 첫 번째 계정""",
    "terminal attach": """사용법: nclient terminal attach <머신> <세션>

아직 유지되고 있는 세션에 연결합니다. Ctrl+]를 누르면 세션은 실행 중인 채로 빠져나옵니다.

  세션         세션 ID, 또는 nclient terminal list에 표시된 앞부분""",
    "terminal exec": """사용법: nclient terminal exec <머신> [--account <계정>] [--tty] -- <명령>

명령 하나를 실행합니다. 입력, 출력, 종료 코드가 그대로 돌아옵니다. 스크립트와 에이전트용입니다.

  --account    사용할 활성화된 계정, 기본값은 첫 번째 계정
  --tty        명령에 터미널을 줌, 대화형 프로그램(htop, vim, 진행률 표시줄)용,
               쓰지 않으면 파이프로 실행되어 스크립트에 적합

예: nclient terminal exec lab-gpu -- nvidia-smi
    nclient terminal exec lab-gpu --tty -- htop""",
    "terminal set": """사용법: nclient terminal set <머신> <세션> [--persist on|off] [--share on|off]

세션을 변경합니다. --persist는 마지막 창이 연결을 끊은 뒤에도 남을지, --share는 다른
클라이언트가 연결할 수 있을지입니다.""",
    "terminal stop": """사용법: nclient terminal stop <머신> <세션>

세션과 그 안의 모든 프로그램을 종료합니다.""",
    "rdp": """사용법: nclient rdp <명령> [인수]

원격 데스크톱.

  list         데스크톱을 공유하는 머신
  connect      뷰어 열기

예: nclient rdp connect iffi-mac""",
    "rdp list": """사용법: nclient rdp list

데스크톱을 공유하는 머신마다 한 줄: 화면 앞에 있는 사용자, 이 기기에 뷰어가 열려 있는지
여부.""",
    "rdp connect": """사용법: nclient rdp connect <머신>

이 머신의 데스크톱에 뷰어를 엽니다. 접속 비밀번호는 클라이언트가 직접 받아 오므로
입력할 필요가 없습니다.""",
    "settings": """사용법: nclient settings <명령> [인수]

클라이언트 자체 설정. 설정 페이지와 같습니다.

  show         모든 설정과 값
  set          설정 하나 변경

예: nclient settings set language zh-CN""",
    "settings show": """사용법: nclient settings show

설정마다 한 줄: 이름, 현재 값, 가능한 값.""",
    "settings set": """사용법: nclient settings set <이름> <값>

설정 하나를 변경합니다. 이름과 가능한 값은 nclient settings show에 있습니다.""",
    "update": """사용법: nclient update <명령> [인수]

새 클라이언트. 설정 페이지의 업데이트 카드와 같습니다.

  check        릴리스 사이트에서 새 클라이언트 확인
  install      새 클라이언트를 다운로드해 설치

예: nclient update install""",
    "update check": """사용법: nclient update check

릴리스 사이트에서 새 클라이언트를 확인합니다. 이 클라이언트의 버전을 출력하고, 새 버전이
있으면 그 버전도 출력합니다.""",
    "update install": """사용법: nclient update install [--yes]

새 클라이언트를 다운로드하고, 릴리스의 SHA256SUMS로 검증한 뒤 시스템 설치 프로그램에
넘깁니다. 설치 프로그램은 관리자 승인을 요청합니다. 설치 프로그램이 이 클라이언트를 닫고
새 버전을 시작합니다.

  --yes        먼저 묻지 않고 설치

예: nclient update install --yes""",
}
