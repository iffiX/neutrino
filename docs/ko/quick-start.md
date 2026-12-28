---
description: "Neutrino 허브는 몇 분이면 설치됩니다. 허브와 CloudCLI를 설치하고 휴대폰으로 QR 코드를 스캔해 참가하면, 컴퓨터의 AI 코딩 세션을 휴대폰에서 열 수 있습니다."
---

# 빠른 시작

허브와 CloudCLI를 설치한 뒤, 휴대폰으로 컴퓨터의 AI 세션을 엽니다.

아래에서는 CloudCLI를 예로 듭니다. CloudCLI는 Claude Code의 웹 인터페이스입니다. 설치하면 휴대폰에서 컴퓨터의 Claude Code에게 코드를 고치게 할 수 있습니다. 다른 앱도 같은 방식으로 설치하고 사용합니다.

## 시작하기 전에

인터넷에 연결할 수 있는 컴퓨터를 준비합니다. 운영 체제는 Windows, macOS 또는 Linux이고, 이 컴퓨터의 관리자 권한이 있어야 합니다. 휴대폰이 연결할 수 있도록 이 컴퓨터는 앞으로 항상 켜 두어야 합니다.

Android 휴대폰도 준비하고, 이 컴퓨터와 같은 Wi-Fi나 라우터에 연결합니다. 휴대폰이 모바일 네트워크를 쓰는 동안에는 아직 허브에 연결할 수 없습니다. 아래 단계를 마친 뒤 외부 접속 방식을 하나 켭니다. [외부 접속: 방식 선택](/ko/access/ways_in)을 참조하십시오. 휴대폰이 iPhone이면 먼저 [iOS 앱](/ko/access/ios)에 따라 앱을 설치하고, 아래의 앱 다운로드와 설치 단계는 건너뜁니다.

## 1단계: 허브 설치

허브는 컴퓨터에 설치하는 프로그램이고, 패널은 허브의 웹 페이지입니다. 앱은 모두 패널에서 설치합니다.

### 설치 명령 실행

1. 컴퓨터에서 터미널을 엽니다. Linux에서는 **터미널** 앱을 엽니다. macOS에서는 **응용 프로그램**의 **유틸리티**에 있는 **터미널**을 엽니다. Windows에서는 시작 메뉴에서 PowerShell을 검색해 엽니다.

1. 아래 명령을 복사해 터미널에 붙여 넣고 Enter 키를 누릅니다. 중국 본토에서는 중국판을 선택합니다. 다운로드가 더 빠릅니다.

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
   ```

   ```powershell [Windows]
   irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
   ```

   ```bash [중국판 Linux, macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh
   ```

   ```powershell [중국판 Windows]
   irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1 | iex
   ```

   :::

1. 스크립트가 관리자 권한을 한 번 요청합니다. Linux와 macOS에서는 이 컴퓨터에 로그인할 때 쓰는 비밀번호를 입력하고 Enter 키를 누릅니다. 입력하는 동안 화면에 문자가 표시되지 않습니다. Windows에서는 권한 확인 창에서 **예**를 선택한 뒤 새로 열린 창을 확인합니다.

1. 스크립트가 끝날 때까지 기다립니다. 터미널에 `http://`로 시작하고 `?token=`이 들어 있는 주소가 출력됩니다. 주소 아래에 `Press Enter to begin:` 줄이 더 있으면 Enter 키를 누르지 않습니다.

   ```text
   Installed neutrino-hub_0.6.0_amd64.deb
     The hub's service asks the same questions in a browser at:

       http://192.168.1.20:8080/?token=<wizard-token>

   NEUTRINO ─────────────────────────────────────
   ...
     Press Enter to begin:
   ```

### 설정 마법사 완료

1. 주소 한 줄 전체를 복사해 브라우저에서 열고 **이 머신 설정 시작**을 누릅니다. 마법사는 화면에서 어두운 테마로, 아래 그림에서는 밝은 테마로 표시됩니다. 버튼과 텍스트는 같습니다. 다음 화면인 **언어**에서 **한국어**를 선택하고 **다음**을 누릅니다.

   ![마법사의 첫 화면, 설정 시작 버튼이 빨간색으로 표시됨](/guide/en/hub_install_02_wizard_start.webp "이 머신 설정 시작을 누릅니다")
   ![언어 화면, 다음 버튼이 빨간색으로 표시됨](/guide/en/hub_install_04_language_next.webp "언어를 선택하고 다음을 누릅니다")

1. **패널 비밀번호**와 **보관함 암호 문구**를 설정합니다. 각각 두 번 입력하고 **다음**을 누릅니다.

   - **패널 비밀번호**는 8자 이상이며, 나중에 패널에 로그인할 때 씁니다.
   - **보관함 암호 문구**는 16자 이상이며, 영문 소문자, 대문자, 숫자, 기호를 섞어야 합니다. 백업을 복원할 때 필요하므로 기록해 둡니다.

   ![두 비밀번호를 모두 입력한 화면, 다음 버튼이 빨간색으로 표시됨](/guide/en/hub_install_05_passwords.webp "두 비밀번호를 설정하고 다음을 누릅니다")

1. **이 머신을 어떤 용도로 사용합니까?** 화면에서 **서버**를 선택하고 **다음**을 누릅니다. 노트북과 데스크톱 모두 이것을 선택하며, 네트워크는 바뀌지 않습니다.

   ![용도 선택 화면, 서버가 빨간색으로 표시됨](/guide/en/hub_install_06_mode_server.webp "서버를 선택하고 다음을 누릅니다")

1. **어떤 포트를 사용합니까?** 화면은 바꾸지 않고 바로 **다음**을 누릅니다. 다음 화면도 바꾸지 않고, **여기서 설정**을 꺼 둔 채 **다음**을 누릅니다.

   ![어떤 포트를 사용합니까 화면, 다음 버튼이 빨간색으로 표시됨](/guide/en/hub_install_07_network.webp "바꾸지 않고 다음을 누릅니다")
   ![스위치를 꺼 둔 화면, 다음 버튼이 빨간색으로 표시됨](/guide/en/hub_install_08_exit.webp "꺼 둔 채 다음을 누릅니다")

1. **이 머신의 내 계정** 화면에서 **계정**이 평소 이 컴퓨터에 로그인하는 계정인지 확인하고 **다음**을 누릅니다. 이 계정이 이 머신의 기본 계정이 되며, 나중에 바꿀 수 없습니다. Windows에서는 **비밀번호**에 이 계정의 로그인 비밀번호도 입력합니다. 평소 PIN으로 로그인하더라도 여기에는 PIN이 아닌 비밀번호를 입력합니다.

   ![계정 화면, 다음 버튼이 빨간색으로 표시됨](/guide/en/hub_install_12_account.webp "계정을 확인하고 다음을 누릅니다")

1. **준비 완료** 화면에서 **이 머신 설정 시작**을 누릅니다. 페이지가 **설정 중**으로 바뀌면 설정이 끝날 때까지 기다립니다. **이 허브의 설정이 끝났습니다**가 표시되면 **패널 열기**를 누릅니다.

   ![준비 완료 화면, 설정 시작 버튼이 빨간색으로 표시됨](/guide/en/hub_install_13_ready.webp "이 머신 설정 시작을 누릅니다")
   ![이 허브의 설정이 끝났습니다 화면, 패널 열기 버튼이 빨간색으로 표시됨](/guide/en/hub_install_11_done.webp "설정이 끝나면 패널 열기를 누릅니다")

1. 방금 설정한 패널 비밀번호로 로그인합니다. 로그인한 뒤 **대시보드** 페이지가 열리면 이 단계가 끝난 것입니다.

   ![비밀번호를 입력한 화면, 로그인 버튼이 빨간색으로 표시됨](/guide/en/hub_install_13_login_press.webp "비밀번호를 입력하고 로그인을 누릅니다")
   ![로그인 후의 대시보드 페이지](/guide/en/hub_install_14_dashboard.webp "대시보드 페이지가 열립니다")

마법사에서 오류가 나거나 마법사를 열 수 없으면 [허브 설치](/ko/hub/install)와 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.

## 2단계: AI 게이트웨이에 구독 또는 API 키 추가

CloudCLI는 허브의 AI 게이트웨이로 모델을 사용하므로 컴퓨터에 Claude Code를 설치할 필요가 없습니다. Claude 구독으로 로그인하거나 공급업체의 API 키를 추가합니다. 둘 중 하나만 하면 됩니다. 요금은 공급업체가 정합니다.

### Claude 구독으로 로그인

1. 패널 왼쪽 사이드바에서 **AI**를 누르고, **계정** 항목에서 **로그인**을 누른 뒤 대화 상자에서 Claude를 선택합니다.

   ![AI 페이지, 계정 항목의 로그인 버튼이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_18_accounts.webp "로그인을 누릅니다")
   ![구독 로그인 대화 상자, 선택할 수 있는 공급업체가 나열됨](/guide/en/hub_ai_gateway_08_sign_in.webp "Claude를 선택합니다")

1. 대화 상자에 주소가 표시됩니다. **복사**를 누르고 브라우저에서 이 주소를 연 뒤, Claude 계정으로 로그인하고 동의합니다.

1. 로그인한 뒤 브라우저에 페이지를 열 수 없다고 표시될 수 있으며, 이는 정상입니다. 주소 표시줄의 내용을 복사해 대화 상자의 **주소 표시줄 또는 인증 코드**에 붙여 넣고 **로그인 완료**를 누릅니다. **계정** 항목에 줄이 하나 생기면 이 단계가 끝난 것입니다.

   ![Claude로 로그인하는 대화 상자, 주소와 입력란이 있음](/guide/en/hub_ai_gateway_17_sign_in_step.webp "붙여 넣은 뒤 로그인 완료를 누릅니다")

### API 키 사용

아래에서는 DeepSeek를 예로 듭니다. 다른 공급업체의 입력 방법은 [AI 게이트웨이](/ko/hub/ai_gateway#api-키-추가)를 참조하십시오.

1. 패널 왼쪽 사이드바에서 **자격 증명**을 누르고, **토큰** 항목에서 **토큰 추가**를 누릅니다. **이름**에 `deepseek`를 입력하고, **값**에 DeepSeek에서 받은 API 키를 붙여 넣은 뒤 **토큰 저장**을 누릅니다. 저장한 뒤에는 키가 더 이상 표시되지 않습니다.

   ![자격 증명 페이지, 토큰 추가 버튼이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_01_credentials.webp "토큰 추가를 누릅니다")
   ![새 토큰 양식, 토큰 저장 버튼이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_02_token_form.webp "입력한 뒤 토큰 저장을 누릅니다")

1. 사이드바에서 **AI**를 누르고, **제공자** 항목에서 **제공자 추가**를 누릅니다.

   ![AI 페이지, 제공자 추가 버튼이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_03_page.webp)

1. **공급업체**에서 **DeepSeek**를 선택하면 양식에 **이름**, **Base URL**, 모델 이름 두 개가 자동으로 채워집니다.

   ![공급업체 목록이 펼쳐지고 DeepSeek 줄이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_20_provider_vendor.webp)

1. **API 토큰**에서 방금 저장한 `deepseek`를 선택하고 **제공자 저장**을 누릅니다.

   ![API 토큰 선택 상자가 펼쳐지고 방금 저장한 토큰이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_04_provider_token.webp "방금 저장한 토큰을 선택합니다")
   ![입력을 마친 제공자 양식, 제공자 저장 버튼이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_05_provider_form.webp "제공자 저장을 누릅니다")

1. 목록에 줄이 하나 생깁니다. **제공자 적용**을 눌러야 변경이 적용됩니다. 몇 초 뒤 페이지를 새로 고치면 맨 위의 **활동** 아래에 **모델 11개 서비스 중**처럼 모델 총수로 시작하는 줄이 보입니다. 이 줄에 **deepseek 2**가 나타나면 이 단계가 끝난 것입니다.

   ![제공자 목록과 노란색 알림, 제공자 적용 버튼이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_06_provider_list.webp "제공자 적용을 누릅니다")
   ![활동 항목에 서비스 중인 모델이 표시되고, 그중 deepseek가 2개](/guide/en/hub_ai_gateway_09_page_serving.webp "모델 총수 뒤에 deepseek 2가 있습니다")

## 3단계: 패널에서 CloudCLI 설치

1. 패널 사이드바 아래쪽에 허브에 참가한 머신이 나열됩니다. 이 컴퓨터의 이름을 눌러 머신 페이지를 엽니다. **사용 가능한 계정**에는 마법사에서 선택한 계정이 이미 있으며, **기본** 태그가 붙어 있습니다. 이 줄의 **편집**을 누릅니다.

   ![사이드바 아래쪽, 이 컴퓨터의 이름이 빨간색으로 표시됨](/guide/en/deploy_on_a_machine_01_sidebar.webp "이 컴퓨터의 이름을 누릅니다")
   ![머신 페이지, 계정 줄의 편집 버튼이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_19_account_edit.webp "편집을 누릅니다")

1. **AI 도구가 허브의 게이트웨이 사용**의 **Coding agent** 탭에서 **Claude Code** 줄의 스위치를 켜고 **저장**을 누릅니다. CloudCLI의 Claude Code는 이 줄을 따릅니다.

   ![계정 양식, AI 도구가 허브의 게이트웨이 사용 스위치가 빨간색으로 표시됨](/guide/en/hub_ai_gateway_13_account_switch.webp "스위치를 켜고 저장을 누릅니다")

1. **모듈 구성** 항목에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **CloudCLI** 카드를 누릅니다. 카드가 강조 표시되면 선택된 것입니다. 오른쪽 아래의 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_01_add_module.webp "+ 모듈 추가를 누릅니다")
   ![CloudCLI 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_03_catalog_ticked.webp "CloudCLI를 누르고 닫기를 누릅니다")

1. 목록에 **CloudCLI**가 생기면 선택하고 **설치**를 누릅니다. 이 단계에서는 파일을 다운로드하며, 페이지에 단계 목록이 표시됩니다. 탭에 **설치됨**이 표시되면 **시작**을 누릅니다.

   ![CloudCLI 탭에 설치 안 됨이 표시되고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_05_install.webp "설치를 누릅니다")
   ![탭에 설치됨이 표시되고 시작 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_07_installed.webp "시작을 누릅니다")

1. 탭에 내 계정으로 npm을 실행하는 단계가 나열되며, 처음에는 몇 분에서 십여 분이 걸립니다. 단계가 모두 초록색 점으로 바뀌고 30초쯤 지나 탭에 **실행 중**이 표시되면 이 단계가 끝난 것입니다. CloudCLI는 마법사에서 선택한 기본 계정으로 실행되므로 계정을 선택할 필요가 없습니다.

   ![탭에 실행 중이 표시되고 아래 나열된 단계가 모두 초록색 점](/guide/en/deploy_cloudcli_17_running.webp)

## 4단계: 휴대폰을 허브에 참가시키기

1. 휴대폰 카메라나 WeChat으로 QR 코드를 스캔해 앱을 다운로드하고 설치합니다.

   ![Android 클라이언트 다운로드 페이지의 QR 코드](/home/qr_app.svg)

1. 컴퓨터의 패널로 돌아가 사이드바에서 **클라이언트**를 누르고 **새 클라이언트 링크**를 누릅니다. **이름**에 "내 휴대폰"을 입력하고 **링크 생성**을 누릅니다.

   ![클라이언트 페이지, 새 클라이언트 링크 버튼이 빨간색으로 표시됨](/guide/en/access_join_01_clients.webp "새 클라이언트 링크를 누릅니다")
   ![이름을 입력한 대화 상자, 링크 생성 버튼이 빨간색으로 표시됨](/guide/en/access_join_02_name.webp "이름을 입력하고 링크 생성을 누릅니다")

1. 대화 상자에 QR 코드가 표시됩니다. 대화 상자를 열어 둡니다. 방금 설치한 앱의 이름은 **Neutrino**입니다. 휴대폰에서 이 앱을 열고 **허브** 페이지에서 **허브 참가**를 누른 뒤 **카메라 허용**을 누르고, 카메라를 패널의 QR 코드에 맞춥니다.

   ![대화 상자의 링크와 QR 코드](/guide/en/access_join_03_link.webp "패널에 QR 코드가 표시됩니다")
   ![휴대폰의 참가 페이지, 카메라가 QR 코드를 향함](/guide/en/access_android_05_camera_on.webp "휴대폰 카메라를 QR 코드에 맞춥니다")

1. 휴대폰의 **허브** 페이지에 허브 줄이 나타나고 **연결됨 · LAN**이 표시되면 이 단계가 끝난 것입니다. 패널로 돌아가 **완료**를 눌러 대화 상자를 닫습니다.

   ![휴대폰의 허브 페이지, 연결됨](/guide/en/access_android_07_joined.webp)

## 5단계: 휴대폰에서 CloudCLI 열기

1. 휴대폰 아래쪽 표시줄에서 **앱**을 누르고, **CloudCLI**와 계정 이름이 있는 줄을 찾아 **사용**을 누릅니다. Android가 알림 권한을 요청하면 **허용**을 선택합니다. 이 알림은 백그라운드 연결을 유지하는 데 씁니다.

   이 줄에 **열기** 버튼이 생깁니다. 이 버튼을 누르면 휴대폰 브라우저에서 CloudCLI가 열립니다. 이미 로그인되어 있으므로 비밀번호를 입력할 필요가 없습니다.

   ![휴대폰의 앱 페이지, 사용 버튼](/guide/en/access_android_11_use.webp "사용을 누릅니다")
   ![알림 권한을 묻는 Android 대화 상자](/guide/en/access_android_12_notify_prompt.webp "허용을 선택합니다")
   ![휴대폰의 앱 페이지, 열기 버튼](/guide/en/access_android_13_open.webp "열기를 누릅니다")

1. 처음 열면 영어로 된 설정 페이지가 표시됩니다. **Git Name**과 **Git Email**을 입력하고 **Next**를 누릅니다. **Connect Your AI Agents** 화면에서 **Complete Setup**을 누릅니다. 아래 그림은 컴퓨터 브라우저에서 찍은 것이며, 휴대폰에서는 내용은 같고 배치가 더 좁습니다.

   ![Git Configuration 화면, Git Name 항목이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_20_git_config.webp "입력한 뒤 Next를 누릅니다")
   ![Connect Your AI Agents 화면, Complete Setup 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_22_connect_agents.webp "Complete Setup을 누릅니다")

1. CloudCLI의 기본 페이지가 열리고, 컴퓨터의 프로젝트를 열어 Claude Code와 대화할 수 있으면 모두 끝난 것입니다. 다른 언어로 바꾸려면 오른쪽의 **Quick Settings**를 열고 **Language**에서 언어를 선택합니다.

   ![CloudCLI의 기본 페이지, 오른쪽의 작은 화살표가 빨간색으로 표시됨](/guide/en/deploy_cloudcli_23_home.webp "컴퓨터 브라우저의 기본 페이지")
   ![휴대폰의 CloudCLI](/guide/en/access_android_14_browser.webp "휴대폰에서 본 같은 페이지")

외부 네트워크에서 사용하려면 [외부 접속: 방식 선택](/ko/access/ways_in)을 참조하십시오. 앱을 다른 사람과 공유하려면 [앱 공유](/ko/share/web_share)를 참조하십시오.
