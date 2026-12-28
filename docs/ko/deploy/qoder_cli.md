---
title: "Qoder CLI 원클릭 배포"
description: "Neutrino 허브가 Qoder CLI 국제판을 원클릭으로 설치합니다. Windows, macOS, Linux에서 계정마다 하나씩 설치되며 허브 AI 게이트웨이의 모델을 사용할 수 있습니다. 휴대폰에서 터미널을 열어도 사용할 수 있습니다."
---

# Qoder CLI

Qoder CLI는 Qoder의 명령줄 AI 코딩 에이전트이며, 이 모듈은 국제판을 설치합니다. Neutrino 허브는 사용 설정된 계정마다 npm으로 Qoder CLI를 하나씩 설치합니다. 이 머신의 터미널에서 `qodercli`를 실행하면 사용할 수 있습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Qoder CLI는 일반 프로그램이므로 시작과 중지가 없고, 직접 실행할 때만 실행됩니다. 출처는 외부 소스입니다. [앱 분류](/ko/deploy/app_kinds)를 참조하십시오.

Qoder CLI의 버전은 게시자를 따릅니다. 허브는 하루에 한 번 npm의 버전 목록을 읽으며, 베타 버전은 목록에 없습니다. 탭의 **자동 업데이트**는 기본으로 켜져 있으며, 새 버전이 나오면 허브가 자동으로 설치합니다. 허브가 테스트한 버전은 1.1.108이며, 이보다 새로운 버전에는 **테스트 안 됨**이 표시됩니다.

자동 업데이트를 끄려면 **자동 업데이트**를 한 번 누릅니다. **다른 버전 설치…** 버튼으로 버전을 선택할 때도 자동 업데이트가 꺼집니다.

## 지원 시스템

| 운영 체제       | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| --------------- | ------------------- | -------------------------------- |
| Linux           | amd64, arm64        | 0.7.0                            |
| Windows         | amd64, arm64        | 0.7.0                            |
| macOS 13.5 이상 | Apple 실리콘, Intel | 0.7.0                            |

## 여러 계정 지원

Qoder CLI는 이 머신의 기본 계정에 설치되므로 설치할 때 계정을 선택하지 않습니다. 다른 계정도 사용하려면 **구성**을 누르고 **사용하는 계정**에서 그 계정을 선택한 다음 **Qoder CLI 적용**을 누릅니다. [계정 더 추가](/ko/deploy/on_a_machine#계정-더-추가)를 참조하십시오. 계정마다 Qoder CLI가 하나씩 있고 **Qoder CLI** 행도 따로 있으므로 각각 켜야 합니다.

## 설치

허브의 AI 페이지에서 API 키나 구독을 먼저 추가한 뒤 이 계정의 **Qoder CLI** 행을 켜는 순서를 권장합니다. [AI 게이트웨이](/ko/hub/ai_gateway)를 참조하십시오. 그러면 Qoder CLI가 허브의 모델을 사용합니다. 허브의 게이트웨이를 사용하지 않으면 첫 번째 단계 묶음을 건너뜁니다.

### AI 게이트웨이 연결

Qoder CLI가 허브의 모델을 사용하려면 두 가지 조건을 만족해야 합니다. Qoder CLI에서 Qoder 계정으로 로그인해야 하고, 그 계정의 요금제가 사용자 지정 모델(BYOK)을 허용해야 합니다. 이 조건은 Qoder의 요구 사항이며 Neutrino 허브가 바꿀 수 없습니다. 게이트웨이에 사용 가능한 모델이 없으면 이 행의 스위치를 켤 수 없습니다.

1. 브라우저에서 패널을 열고 로그인한 다음, 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다. **사용 가능한 계정**에서 사용할 계정 행의 **편집**을 누릅니다. 그림의 계정은 lab입니다.

   ![머신 페이지의 사용 가능한 계정, lab 행의 편집 버튼이 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_01_account_edit.webp)

1. 계정 양식에 **AI 도구가 허브의 게이트웨이 사용** 영역이 있습니다. 영역 위에 탭이 표시되면 먼저 **Coding agent**를 선택합니다. **Qoder CLI**는 목록의 마지막 행이므로 아래로 스크롤하여 스위치를 켭니다. 스위치 오른쪽에 모델 선택 상자가 나타납니다. 첫 항목인 **게이트웨이 기본값**은 허브의 기본 모델을 사용하며, 특정 모델을 선택할 수도 있습니다.

   ![Coding agent 목록, Qoder CLI 행의 스위치가 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_02_coding_agent_row.webp "Qoder CLI 행 켜기")
   ![Qoder CLI 행의 모델 선택 상자가 펼쳐지고 모델 하나가 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_03_model.webp "모델 선택")

1. 양식 오른쪽 아래의 **저장**을 누릅니다. 이 계정 행에 **허브의 AI 게이트웨이 사용**이 표시되면 설정이 적용된 상태입니다.

   ![lab 행에 허브의 AI 게이트웨이 사용이 표시됨](/guide/en/deploy_qoder_cli_04_saved.webp)

### 모듈 배포

1. 같은 머신 페이지의 **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자의 **AI 에이전트** 분류에서 **Qoder CLI** 카드를 선택합니다. 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_10_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, Qoder CLI 카드가 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_11_catalog.webp "Qoder CLI 선택")
   ![Qoder CLI 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_12_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **Qoder CLI** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누르면 탭에 각 단계가 나열됩니다. 에이전트는 함께 제공되는 Node.js를 설치하고, 사용 설정된 계정마다 npm으로 Qoder CLI를 설치한 뒤 계정을 설정합니다.

   ![모듈 목록, Qoder CLI 행이 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_13_tab.webp "Qoder CLI 선택")
   ![Qoder CLI 탭에 설치 안 됨이 표시되고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_14_install.webp "설치 누르기")
   ![탭에 설치 중이 표시되고 아래에 각 단계가 나열됨](/guide/en/deploy_qoder_cli_15_installing.webp "설치 중")

1. 탭에 **사용 가능**이 표시되면 설치가 끝난 상태입니다. Linux에서 전체 설치는 약 28초 걸립니다. Microsoft Defender가 켜진 Windows에서는 최대 약 5분 걸립니다. 에이전트는 기본 계정의 PATH 맨 앞에 모듈이 설치한 `qodercli`를 이미 두었습니다. Qoder CLI는 일반 프로그램이므로 탭에 **시작**과 **중지**가 없습니다.

   ![탭에 사용 가능이 표시되고 구성 버튼이 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_16_ready.webp)

npm 단계가 실패하면 탭에 원인이 표시됩니다. 예를 들어 어떤 주소에 연결할 수 없는 경우입니다. 네트워크가 복구된 뒤 **설치**를 다시 누르면 다시 시도합니다. 그 밖의 경우는 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.

## 사용

시작하기 전에 이 머신에서 이 계정의 터미널을 열 수 있어야 합니다. 터미널은 이 머신에서 직접 열거나 클라이언트에서 열 수 있습니다. [터미널](/ko/deploy/terminal)을 참조하십시오.

1. 새 터미널을 엽니다. 설치 전에 열어 둔 터미널은 이전 PATH를 그대로 쓰므로 모듈이 설치한 사본을 찾지 못합니다.
1. `qodercli`를 실행합니다. 처음 실행하면 Qoder CLI가 **Not Login Please Auth**를 표시합니다. 먼저 Qoder 계정으로 로그인해야 합니다. **Sign in to continue**를 선택하고 화면의 안내에 따라 로그인합니다. 로그인한 뒤에는 Qoder CLI가 이 행에서 선택한 모델을 기본으로 사용합니다. 단, 이 계정의 **Qoder CLI** 행이 켜져 있고 요금제가 사용자 지정 모델을 허용해야 합니다.

   ![터미널에서 qodercli를 실행하여 Qoder 계정 로그인 안내가 표시됨](/guide/zh/deploy_qoder_cli_20_terminal.webp)

Qoder CLI에 할 일을 입력하고 Enter 키를 누릅니다. Qoder CLI는 이 계정으로 실행되며 이 계정의 파일을 읽고 씁니다.

`nclient ssh`나 VS Code의 Remote-SSH처럼 Neutrino의 SSH로 연결할 때도 같습니다. 새로 연 SSH 세션은 선택한 프로그램을 PATH의 맨 앞에 둡니다. 계정을 선택하거나 선택 해제해도 이미 열린 SSH 세션은 끊기지 않으며, 이 세션은 이전 PATH를 유지합니다.

## 공유

Qoder CLI에는 웹 페이지가 없으므로 [앱 공유](/ko/share/web_share)로 링크를 만들 수 없습니다. 상대방이 브라우저에서 사용하게 하려면 이 계정의 터미널이 들어 있는 [VSCodium](/ko/deploy/vs_codium)을 공유할 수 있습니다.

## 주의 사항

터미널에서 실행되는 Qoder CLI는 이 계정이 할 수 있는 모든 작업을 할 수 있습니다. 이 계정의 모든 파일을 읽고 쓰는 작업도 포함됩니다.

Qoder CLI는 Qoder 계정으로 로그인한 뒤에만 사용할 수 있습니다. 허브의 모델을 쓰려면 그 계정의 요금제가 사용자 지정 모델(BYOK)도 허용해야 합니다. 요금제가 허용하지 않으면 **Qoder CLI** 행을 켜도 허브의 모델을 사용할 수 없습니다.

이 모듈은 Qoder CLI 국제판만 관리하며, 설정과 세션은 이 계정의 `~/.qoder`에 있습니다. Qoder 중국판은 다른 서비스에 로그인하며 이 모듈에 포함되지 않습니다.

모듈은 Qoder CLI 자체 자동 업데이트를 끄고, 버전은 허브가 관리합니다. 에이전트는 이 계정으로 `~/.qoder/settings.json`을 수정하여 `general.enableAutoUpdate`를 `false`로 설정합니다. 파일의 다른 내용은 바뀌지 않습니다. 이 값을 `true`로 바꾸면 모듈이 다음 작업을 실행할 때 다시 `false`로 바꿉니다.

Windows는 시스템 PATH를 먼저 찾고 사용자 PATH를 나중에 찾습니다. 따라서 Windows에서 다른 Qoder CLI가 시스템 PATH에 있으면 이 계정은 그쪽을 실행합니다. 모듈이 설치한 사본을 쓰려면 다른 사본을 제거하거나 그 디렉터리를 시스템 PATH에서 삭제합니다.

각 계정의 설치는 디스크를 약 171 MB 사용합니다.

## 설정

계정 사용 설정과 **Qoder CLI** 행 외에 다음 설정은 기본값 그대로 두어도 됩니다.

| 설정              | 위치                                             | 역할                                                                                                                                                                                    |
| ----------------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **사용하는 계정** | Qoder CLI 탭의 **구성**                          | 선택한 계정마다 npm으로 Qoder CLI를 하나씩 설치하고, `qodercli`를 이 계정의 PATH 맨 앞에 둡니다                                                                                         |
| **Qoder CLI** 행  | 계정 양식의 **AI 도구가 허브의 게이트웨이 사용** | 켜면 허브가 이 계정의 `~/.qoder/settings.json`에 허브의 공급업체를 추가합니다. 끄면 이 파일이 켜기 전 내용으로 돌아가고, 에이전트가 `general.enableAutoUpdate: false`를 한 번 더 씁니다 |
| **자동 업데이트** | 탭 버전 행의 **다른 버전 설치…** 뒤              | 기본으로 켜져 있으며, 게시자가 새 버전을 내면 허브가 자동으로 설치합니다                                                                                                                |

에이전트가 `qodercli`를 PATH 맨 앞에 두는 방법은 [Claude Code](/ko/deploy/claude_code#설정)의 설정 절을 참조하십시오.

## 제거

**Qoder CLI** 탭에서 **제거**를 누르고 대화 상자에서 확인합니다. 대화 상자에는 각 계정의 `~/.qoder`에 있는 설정과 세션이 남는다고 표시됩니다. 다음 폴더에 있는 그 계정의 Qoder CLI도 남습니다.

```text
~/.local/share/neutrino/agent/qoder_cli/
```

![Qoder CLI 탭, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_30_uninstall.webp "제거 누르기")
![Qoder CLI 제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_qoder_cli_31_uninstall_dialog.webp "확인")

제거하면 에이전트는 사용 설정된 계정마다 PATH에서 `qodercli`를 뺍니다. `~/.qoder/settings.json`은 그대로 남고, 그 안의 `general.enableAutoUpdate: false`도 남습니다. 제거해도 계정 양식의 **Qoder CLI** 행은 바뀌지 않습니다. 허브의 게이트웨이가 더 이상 필요 없으면 이 행을 끕니다.
