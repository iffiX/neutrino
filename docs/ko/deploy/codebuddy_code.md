---
title: "CodeBuddy Code 원클릭 배포"
description: "Neutrino 허브는 CodeBuddy Code를 원클릭으로 배포합니다. Windows, macOS, Linux에 설치할 수 있습니다. 브라우저에서 Tencent의 AI 코딩 에이전트를 쓰며, 허브 AI 게이트웨이에 연결할 수 있습니다."
---

# CodeBuddy Code

CodeBuddy Code는 Tencent의 AI 코딩 에이전트입니다. 브라우저나 터미널에서 CodeBuddy Code와 대화하면, CodeBuddy Code가 이 머신에서 코드를 읽고 쓰며 명령을 실행합니다. Neutrino 허브는 사용 설정된 계정마다 CodeBuddy Code 웹 페이지를 하나씩 설치하고 실행합니다. 이 페이지는 클라이언트에서 열 수 있고, 이 계정의 터미널에서 `codebuddy`를 실행할 수도 있습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

출처는 외부 소스이고 종류는 계정 서비스입니다. [앱 분류](/ko/deploy/app_kinds)를 참조하십시오. CodeBuddy Code는 Tencent 자체 라이선스를 사용하며, 라이선스 이름은 README에 적혀 있습니다.

CodeBuddy Code의 버전은 게시자를 따릅니다. 허브는 하루에 한 번 npm의 버전 목록을 읽습니다. 탭의 **자동 업데이트**는 기본으로 켜져 있으며, 새 버전이 나오면 허브가 자동으로 설치합니다. 허브가 테스트한 버전은 2.190.0이며, 이보다 새로운 버전에는 **테스트 안 됨**이 표시됩니다.

자동 업데이트를 끄려면 **자동 업데이트**를 한 번 누릅니다. **다른 버전 설치…** 버튼으로 버전을 선택할 때도 자동 업데이트가 꺼집니다.

## 지원 시스템

| 운영 체제       | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| --------------- | ------------------- | -------------------------------- |
| Linux           | amd64, arm64        | 0.7.0                            |
| Windows         | amd64, arm64        | 0.7.0                            |
| macOS 13.5 이상 | Apple 실리콘, Intel | 0.7.0                            |

## 여러 계정 지원

CodeBuddy Code는 이 머신의 기본 계정으로 실행되므로 설치할 때 계정을 선택하지 않습니다. 다른 계정도 사용하려면 **구성**을 누르고 **사용하는 계정**에서 그 계정을 선택합니다. 이어서 **CodeBuddy Code 적용**을 누릅니다. [계정 더 추가](/ko/deploy/on_a_machine#계정-더-추가)를 참조하십시오. 계정마다 CodeBuddy Code가 하나씩 있고 **CodeBuddy Code** 행도 따로 있으므로 각각 켜야 합니다.

## 설치

CodeBuddy Code는 모델에 연결해야 작동합니다. 권장 방법은 허브의 AI 페이지에서 API 키나 구독을 추가하고, 이 계정의 **CodeBuddy Code** 행을 켜는 것입니다. [AI 게이트웨이](/ko/hub/ai_gateway)를 참조하십시오. 허브의 게이트웨이를 사용하지 않으면 첫 번째 단계 묶음을 건너뛰고, 나중에 웹 페이지에서 CodeBuddy 계정으로 로그인합니다.

### AI 게이트웨이 연결

게이트웨이에 사용 가능한 모델이 없으면 이 행의 스위치를 켤 수 없습니다. 이 행을 켜거나 끄면 허브가 이 계정의 CodeBuddy Code 서비스를 다시 시작합니다. 이때 웹 페이지에서 진행 중인 대화가 끊깁니다.

1. 브라우저에서 패널을 열고 로그인한 다음, 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다. **사용 가능한 계정**에서 사용할 계정 행의 **편집**을 누릅니다. 그림의 계정은 lab입니다.

   ![머신 페이지의 사용 가능한 계정, lab 행의 편집 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_01_account_edit.webp)

1. 계정 양식에 **AI 도구가 허브의 게이트웨이 사용** 영역이 있습니다. 영역 위에 탭이 표시되면 먼저 **Coding agent**를 선택합니다. 목록은 한 번에 여덟 행을 표시하므로 **CodeBuddy Code** 행까지 아래로 스크롤하여 스위치를 켭니다. 스위치 오른쪽에 모델 선택 상자가 나타납니다. 첫 항목인 **게이트웨이 기본값**은 허브의 기본 모델을 사용하며, 특정 모델을 선택할 수도 있습니다.

   ![Coding agent 목록, CodeBuddy Code 행의 스위치가 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_02_coding_agent_row.webp "CodeBuddy Code 행 켜기")
   ![CodeBuddy Code 행의 모델 선택 상자가 펼쳐지고 모델 하나가 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_03_model.webp "모델 선택")

1. 양식 오른쪽 아래의 **저장**을 누릅니다. 이 계정 행에 **허브의 AI 게이트웨이 사용**이 표시되면 설정이 적용된 상태입니다.

   ![lab 행에 허브의 AI 게이트웨이 사용이 표시됨](/guide/en/deploy_codebuddy_code_04_saved.webp)

### 모듈 배포

1. 같은 머신 페이지의 **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자의 **AI 에이전트** 분류에서 **CodeBuddy Code** 카드를 선택합니다. 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_10_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, CodeBuddy Code 카드가 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_11_catalog.webp "CodeBuddy Code 선택")
   ![CodeBuddy Code 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_12_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **CodeBuddy Code** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누릅니다.

   ![모듈 목록, CodeBuddy Code 행이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_13_tab.webp "CodeBuddy Code 선택")
   ![CodeBuddy Code 탭에 설치 안 됨이 표시되고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_14_install.webp "설치 누르기")

1. 탭에 각 단계가 나열됩니다. 함께 제공되는 Node.js를 설치한 뒤 설치 결과를 확인합니다. 탭에 **설치됨**이 표시되면 **시작**을 누릅니다.

   ![탭에 설치 중이 표시되고 아래에 각 단계가 나열됨](/guide/en/deploy_codebuddy_code_15_installing.webp "설치 중")
   ![탭에 설치됨이 표시되고 시작 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_16_installed.webp "시작 누르기")

1. 처음 시작할 때 에이전트는 사용 설정된 계정마다 npm으로 CodeBuddy Code를 설치합니다. 그다음 계정을 설정하고 시작합니다. 탭에 **시작 중**과 **설치 중**이 차례로 표시되고, **실행 중**으로 바뀌면 설치가 끝난 상태입니다. npm 단계는 Linux에서 약 43초, Microsoft Defender가 켜진 Windows에서 약 7분 걸립니다.

   ![탭에 실행 중이 표시됨](/guide/en/deploy_codebuddy_code_17_running.webp)

npm 단계가 실패하면 탭에 원인이 표시됩니다. 예를 들어 어떤 주소에 연결할 수 없는 경우입니다. 네트워크가 복구된 뒤 **시작**을 다시 누르면 다시 시도합니다. 그 밖의 경우는 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.

## 사용

시작하기 전에 휴대폰이나 컴퓨터를 허브에 참가시켜야 합니다. [허브 참가](/ko/access/join)를 참조하십시오.

클라이언트를 열고 **앱** 페이지에서 **CodeBuddy Code (lab)** 행을 찾습니다. 괄호 안은 계정 이름입니다. **사용**을 누르면 버튼이 **구성**, **열기**, **중지**로 바뀝니다. **열기**를 누릅니다.

![클라이언트의 앱 페이지, 사용 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_20_client_use.webp "사용 누르기")
![행에 로컬 주소가 생기고 열기 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_21_client_open.webp "열기 누르기")

브라우저가 CodeBuddy Code 웹 페이지를 열며, 웹 페이지의 비밀번호는 입력하지 않습니다. 이 계정의 **CodeBuddy Code** 행이 켜져 있으면 웹 페이지가 바로 대화 화면을 표시하고 허브의 모델을 사용합니다. CodeBuddy 계정으로 로그인하지 않으며, 기본 모델은 이 행에서 선택한 모델입니다. 이 행이 꺼져 있으면 웹 페이지가 먼저 CodeBuddy Code 로그인 페이지를 표시합니다.

`settings.json`에서 직접 모델을 설정했다면 CodeBuddy Code는 그 모델을 사용합니다.

![CodeBuddy Code 대화 페이지, 입력란이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_22_page.webp "입력란에 할 일 입력")

입력란에 할 일을 입력하고 보냅니다. CodeBuddy Code는 이 계정으로 실행되며 이 계정의 파일을 읽고 씁니다.

![CodeBuddy Code가 첫 질문에 답함](/guide/en/deploy_codebuddy_code_23_answer.webp "대화 시작")

터미널에서도 CodeBuddy Code를 사용할 수 있습니다. 이 계정의 새 터미널을 열고 `codebuddy`를 실행합니다. 설치 전에 열어 둔 터미널은 이전 PATH를 그대로 쓰므로 모듈이 설치한 `codebuddy`를 찾지 못합니다. 터미널은 이 머신에서 직접 열거나 클라이언트에서 열 수 있습니다. [터미널](/ko/deploy/terminal)을 참조하십시오.

폴더에서 처음 실행하면 CodeBuddy Code가 먼저 이 폴더를 신뢰할지 확인하는 화면을 표시합니다. **Trust folder only**를 선택하고 Enter 키를 누릅니다. Esc 키를 누르면 종료합니다.

![터미널에서 codebuddy를 실행하여 이 폴더를 신뢰할지 확인하는 화면이 표시됨](/guide/zh/deploy_codebuddy_code_25_terminal.webp)

웹 페이지와 `codebuddy` 명령은 `~/.codebuddy` 폴더를 함께 사용하므로 설정과 세션이 같습니다.

다 쓰고 나면 클라이언트로 돌아가 **중지**를 누릅니다. 휴대폰에서도 같습니다. **앱** 페이지에서 **사용**을 누른 다음 **열기**를 누릅니다.

## 공유

CodeBuddy Code는 [앱 공유](/ko/share/web_share)로 링크를 만들 수 있으며, 상대방은 브라우저로 이 링크를 엽니다.

1. 패널 왼쪽 사이드바에서 **서비스**를 선택하고 **CodeBuddy Code (lab)** 행을 찾아 **공유**를 누릅니다.

   ![서비스 페이지, CodeBuddy Code (lab) 행의 공유 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_30_services_share.webp)

1. 대화 상자가 열리면 **이름**에 알아보기 쉬운 이름을 입력합니다. 상대방에게는 이 이름이 보이지 않습니다. 아래의 노란색 안내는 상대방이 이 계정으로 이 앱을 사용한다는 내용입니다. **유효 기간**은 기본 7일이며 다른 옵션을 선택할 수 있습니다. 선택한 뒤 **링크 생성**을 누릅니다. 바로 **복사**를 눌러 링크를 상대방에게 보내고, **완료**를 눌러 대화 상자를 닫습니다. 대화 상자를 닫으면 패널에 이 링크가 더 이상 표시되지 않습니다.

   ![공유 대화 상자, 이름 필드가 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_31_share_dialog.webp "이름 입력")
   ![내용을 채운 공유 대화 상자, 링크 생성 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_32_share_generate.webp "링크 생성 누르기")
   ![공유 대화 상자에 링크와 QR 코드가 표시되고 링크 행이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_33_share_link.webp "복사 누르기")

상대방은 로그인하지 않고, 나와 같은 계정, 같은 세션, 같은 모델 할당량을 사용합니다.

## 주의 사항

세션의 AI 에이전트는 이 계정으로 실행되므로 이 계정의 파일을 읽고 쓰고 명령을 실행할 수 있습니다. 상대방도 같은 작업을 할 수 있으므로 링크는 신뢰하는 사람에게만 보냅니다.

계정 양식의 **CodeBuddy Code** 행을 켜거나 끄면 이 계정의 CodeBuddy Code 서비스가 다시 시작됩니다. 이때 웹 페이지에서 진행 중인 대화가 끊깁니다. 이 행을 바꾸기 전에 대화가 끝나기를 기다립니다.

모듈이 설치한 CodeBuddy Code는 자체 자동 업데이트가 꺼져 있으며, 버전은 허브가 관리합니다.

각 계정의 설치는 디스크를 약 542 MB 사용합니다.

Windows는 시스템 PATH를 먼저 찾고 사용자 PATH를 나중에 찾습니다. 따라서 Windows에서 다른 CodeBuddy Code가 시스템 PATH에 있으면 이 계정의 터미널은 그쪽을 실행합니다. 모듈이 설치한 `codebuddy`를 쓰려면 다른 사본을 제거하거나 그 디렉터리를 시스템 PATH에서 삭제합니다.

## 설정

계정 사용 설정과 **CodeBuddy Code** 행 외에 다음 설정은 기본값 그대로 두어도 됩니다.

| 설정                  | 위치                                             | 역할                                                                                                                                                                              |
| --------------------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **사용하는 계정**     | 탭의 **구성**                                    | 선택한 계정마다 CodeBuddy Code를 하나씩 설치하고 인스턴스를 하나씩 실행하며, `codebuddy`도 이 계정의 PATH 맨 앞에 둡니다                                                          |
| **CodeBuddy Code** 행 | 계정 양식의 **AI 도구가 허브의 게이트웨이 사용** | 켜면 허브가 이 계정의 `~/.codebuddy/models.json`에 허브의 모델을 추가하며, 직접 추가한 모델은 모두 유지됩니다. 끄면 `models.json`과 `settings.json`이 켜기 전 내용으로 돌아갑니다 |
| **자동 업데이트**     | 탭 버전 행의 **다른 버전 설치…** 뒤              | 기본으로 켜져 있으며, 게시자가 새 버전을 내면 허브가 자동으로 설치합니다                                                                                                          |

에이전트가 `codebuddy`를 PATH 맨 앞에 두는 방법은 [Claude Code](/ko/deploy/claude_code#설정)의 설정 절을 참조하십시오.

## 제거

**CodeBuddy Code** 탭에서 **제거**를 누릅니다. 대화 상자에는 각 계정의 `~/.codebuddy`에 있는 설정과 세션, 그리고 다음 폴더에 있는 그 계정의 CodeBuddy Code가 남는다고 표시됩니다.

```text
~/.local/share/neutrino/agent/codebuddy_code/
```

확인한 뒤 **제거**를 누릅니다.

![CodeBuddy Code 탭, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_40_uninstall.webp "제거 누르기")
![제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_codebuddy_code_41_uninstall_dialog.webp "확인")

제거하면 에이전트는 각 인스턴스와 함께 제공되는 Node.js를 삭제하고, 사용 설정된 계정마다 PATH에서 `codebuddy`를 뺍니다. 제거해도 계정 양식의 **CodeBuddy Code** 행은 바뀌지 않습니다. 허브의 게이트웨이가 더 이상 필요 없으면 이 행을 끕니다. 그러면 `~/.codebuddy`의 두 파일이 원래대로 돌아갑니다.
