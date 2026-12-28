---
title: "Grok Build 원클릭 배포"
description: "Neutrino 허브가 xAI의 Grok Build를 원클릭으로 설치합니다. Windows, macOS, Linux에서 계정마다 하나씩 설치되고 허브 AI 게이트웨이의 모델을 사용합니다. 휴대폰에서 터미널을 열어도 사용할 수 있습니다."
---

# Grok Build

Grok Build는 xAI가 출시한 명령줄 AI 코딩 도구입니다. Neutrino 허브는 사용 설정된 계정마다 npm으로 Grok Build를 하나씩 설치합니다. 이 머신의 터미널에서 `grok`을 실행하면 사용할 수 있습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Grok Build는 일반 프로그램이므로 시작과 중지가 없고, 직접 실행할 때만 실행됩니다. 출처는 외부 소스입니다. [앱 분류](/ko/deploy/app_kinds)를 참조하십시오.

에이전트는 먼저 허브가 제공하는 Node.js를 설치합니다. 그다음 각 계정으로 npm을 실행하여 Grok Build를 그 계정의 디렉터리에 설치합니다. Grok Build는 Apache-2.0 라이선스로 배포됩니다. xAI의 데스크톱 편집기는 별도의 모듈인 [Grok Build 데스크톱](/ko/deploy/grok_build_desktop)입니다.

## 지원 시스템

| 운영 체제            | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| -------------------- | ------------------- | -------------------------------- |
| Linux                | amd64, arm64        | 0.7.0                            |
| Windows 10 1809 이상 | amd64, arm64        | 0.7.0                            |
| macOS 13.5 이상      | Apple 실리콘, Intel | 0.7.0                            |

## 여러 계정 지원

Grok Build는 이 머신의 기본 계정에 설치되므로 설치할 때 계정을 선택하지 않습니다. 다른 계정도 사용하려면 **구성**을 누르고 **사용하는 계정**에서 그 계정을 선택한 다음 **Grok Build 적용**을 누릅니다. [계정 더 추가](/ko/deploy/on_a_machine#계정-더-추가)를 참조하십시오. 선택한 계정마다 npm으로 하나씩 설치하며, Linux에서는 하나당 디스크를 약 511 MB 사용합니다.

## 설치

1. 브라우저에서 패널을 열고 로그인한 다음, 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자의 **AI 에이전트** 분류에서 **Grok Build** 카드를 선택합니다. 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, Grok Build 카드가 빨간색으로 표시됨](/guide/en/deploy_grok_build_02_catalog.webp "Grok Build 선택")
   ![Grok Build 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **Grok Build** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누르면 탭에 각 단계가 나열됩니다. **lab에 대해 npm 실행** 단계는 기본 계정 lab에 Grok Build를 설치합니다.

   ![모듈 목록, Grok Build 행이 빨간색으로 표시됨](/guide/en/deploy_grok_build_04_tab.webp "Grok Build 선택")
   ![Grok Build 탭에 설치 안 됨이 표시되고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_05_install.webp "설치 누르기")
   ![탭에 설치 중이 표시되고 아래에 각 단계가 나열됨](/guide/en/deploy_grok_build_06_installing.webp "설치 중")

1. 설치가 끝나면 탭에 **사용 가능**이 표시됩니다.

   Linux amd64에서 전체 설치는 약 46초 걸립니다. Microsoft Defender가 켜진 Windows 11에서 다른 모듈 두 개와 함께 설치하면 약 3분 걸립니다. 기본 계정의 PATH는 `grok`을 먼저 찾도록 이미 설정되어 있습니다. 탭에는 **설치**, **제거**, **구성**만 있고 **시작**과 **중지**는 없습니다.

   ![탭에 사용 가능이 표시되고 구성 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_07_installed.webp)

npm 단계가 실패하면 탭에 원인이 표시됩니다. 예를 들어 어떤 주소에 연결할 수 없거나 머신의 메모리가 부족한 경우입니다. 문제를 해결한 뒤 **설치**를 다시 누르면 다시 시도합니다. 그 밖의 경우는 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.

## 사용

시작하기 전에 이 머신에서 이 계정의 터미널을 열 수 있어야 합니다. 터미널은 이 머신에서 직접 열거나 클라이언트에서 열 수 있습니다. [터미널](/ko/deploy/terminal)을 참조하십시오.

1. 새 터미널을 엽니다. 설치 전에 열어 둔 터미널은 이전 PATH를 그대로 쓰므로 `grok`을 찾지 못합니다.
1. `grok`을 실행합니다. Grok Build가 터미널에 화면을 표시합니다. 이 절 뒷부분의 단계로 이 계정의 Grok Build 스위치를 켰다면 입력란 아래에 **Neutrino Hub**가 표시됩니다. 오른쪽 아래에는 **Signed in with API key**가 표시되고, 바로 요청을 입력할 수 있습니다.

   스위치가 꺼져 있으면 화면의 안내에 따라 설정을 마칩니다. 요금은 선택한 공급업체가 정합니다.

   ![터미널에서 grok을 실행하여 첫 실행 화면이 표시됨](/guide/zh/deploy_grok_build_12_terminal.webp)

Neutrino의 SSH로 연결할 때도 같습니다. 예를 들어 `nclient ssh`와 VS Code의 Remote-SSH가 있습니다. 새로 연 SSH 세션은 선택한 프로그램을 PATH의 맨 앞에 두고, 이미 열린 SSH 세션은 이전 PATH를 유지합니다.

Grok Build가 허브의 AI 게이트웨이를 사용하게 하려면 다음 단계로 이 계정의 Grok Build 스위치를 켭니다.

1. 머신 페이지의 **사용 가능한 계정**에서 이 계정 행의 **편집**을 누릅니다.

   ![머신 페이지, 계정 행의 편집 버튼이 빨간색으로 표시됨](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. **AI 도구가 허브의 게이트웨이 사용**의 **Coding agent** 탭에서 **Grok Build** 행의 스위치를 켭니다. 스위치를 켜면 이 행에 **모델** 선택 상자가 나타납니다. 여기서 게이트웨이의 다른 모델을 선택할 수 있습니다.

   ![계정 양식의 Coding agent 탭, Grok Build 행의 스위치가 빨간색으로 표시됨](/guide/en/deploy_grok_build_13_gateway_row.webp)

1. **저장**을 누릅니다. Grok Build 탭의 이 계정 행에 **허브의 AI 게이트웨이 사용**이 표시되면 설정이 적용된 상태입니다.

   ![Grok Build 탭, 계정 행에 허브의 AI 게이트웨이 사용이 표시됨](/guide/en/deploy_grok_build_14_gateway_on.webp)

스위치를 켜면 에이전트가 cc-switch로 `~/.grok/config.toml`을 수정합니다. 그러면 허브가 이 계정 Grok Build가 사용하는 공급업체가 됩니다. 스위치를 끄면 Grok Build는 원래 공급업체로 돌아가고 이 파일도 켜기 전 상태로 돌아갑니다. 이때 탭에는 **자체 설정 사용**이 표시됩니다.

이 스위치를 바꾼 뒤에는 **Grok Build 적용**을 다시 누르지 않아도 됩니다. 게이트웨이에 사용 가능한 모델이 없으면 이 스위치를 켤 수 없습니다.

## 공유

이 모듈은 명령줄 프로그램만 설치하며 패널에 Grok Build 웹 페이지가 없습니다. 따라서 [앱 공유](/ko/share/web_share)로 링크를 만들 수 없습니다.

## 주의 사항

터미널에서 실행되는 Grok Build는 이 계정이 할 수 있는 모든 작업을 할 수 있습니다. 이 계정의 모든 파일을 읽고 쓰는 작업도 포함됩니다.

버전은 허브가 관리합니다. 버전을 바꾸는 단계는 [버전 바꾸기](/ko/deploy/on_a_machine#버전-바꾸기)를 참조하십시오. 모듈이 설치한 Grok Build는 자체 자동 업데이트가 꺼져 있습니다.

탭의 **자동 업데이트**는 기본으로 켜져 있습니다. 허브는 하루에 한 번 npm의 버전을 읽고, 새 버전이 있으면 최신 버전으로 자동으로 바꿉니다. 버전 목록에는 xAI가 정식 출시한 버전만 있고 alpha 버전은 없습니다. **다른 버전 설치…** 대화 상자에서 버전을 선택하면 **자동 업데이트**가 꺼집니다.

Grok Build의 설정과 세션은 이 계정의 `~/.grok`에 있습니다. 직접 따로 설치한 `grok`도 이 디렉터리를 읽으므로 두 프로그램은 같은 설정과 세션을 사용합니다.

Grok Build는 이 머신의 에이전트를 거쳐 허브의 AI 게이트웨이에 연결합니다. 에이전트가 멈추거나 허브와 연결이 끊기면 Grok Build는 게이트웨이의 모델을 사용할 수 없습니다.

Windows는 시스템 PATH를 먼저 찾고 사용자 PATH를 나중에 찾습니다. 따라서 Windows에서 다른 Grok Build가 시스템 PATH에 있으면 이 계정은 그쪽을 실행합니다. 이 계정이 모듈이 설치한 사본을 쓰게 하려면 다른 사본을 제거하거나 그 디렉터리를 시스템 PATH에서 삭제합니다.

## 설정

다음 설정은 기본값 그대로 두어도 됩니다.

| 설정                              | 위치                                             | 역할                                                                                                                      |
| --------------------------------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| **사용하는 계정**                 | Grok Build 탭의 **구성**                         | 선택한 계정마다 Grok Build를 하나씩 설치합니다                                                                            |
| **자동 업데이트**                 | Grok Build 탭의 버전 행                          | 켜져 있으면 허브가 최신 버전으로 자동으로 바꿉니다                                                                        |
| **Coding agent**의 **Grok Build** | 계정 양식의 **AI 도구가 허브의 게이트웨이 사용** | 이 계정의 Grok Build가 [AI 게이트웨이](/ko/hub/ai_gateway)를 사용하게 합니다. 결과는 Grok Build 탭의 계정 행에 표시됩니다 |

계정을 사용하도록 설정하면 에이전트는 운영 체제에 따라 다음과 같이 설정합니다. 그러면 이 계정의 셸이 `grok`을 먼저 찾습니다.

| 운영 체제 | 에이전트의 설정                                                                                                                                                        |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux     | `~/.local/share/neutrino/agent/env.sh`를 쓰고, 이 계정의 시작 파일 끝에 이 파일을 불러오는 줄을 추가합니다. 이 파일은 모듈의 프로그램 디렉터리를 PATH의 맨 앞에 둡니다 |
| macOS     | Linux와 같으며, 파일은 `~/Library/Application Support/Neutrino/agent/env.sh`입니다                                                                                     |
| Windows   | 모듈의 프로그램 디렉터리를 이 계정의 사용자 PATH 맨 앞에 둡니다                                                                                                        |

이 줄을 추가할 시작 파일은 이 계정의 로그인 셸에 따라 정해집니다.

| 로그인 셸 | 시작 파일                                                                                                 |
| --------- | --------------------------------------------------------------------------------------------------------- |
| bash      | `~/.bashrc`와 로그인 파일 `~/.bash_profile`. 이 파일이 없으면 `~/.bash_login`, 그것도 없으면 `~/.profile` |
| zsh       | `~/.zshrc`                                                                                                |
| fish      | `~/.config/fish/config.fish`. 이 줄은 `env.sh` 옆의 `env.fish`를 불러옵니다                               |
| 기타 셸   | `~/.profile`                                                                                              |

이 계정의 선택을 해제하면 에이전트는 `env.sh`에서 Grok Build의 프로그램 디렉터리를 뺍니다. Windows에서는 사용자 PATH에서 이 디렉터리를 삭제합니다. [Claude Code](/ko/deploy/claude_code)와 그 밖의 명령줄 프로그램 모듈도 같은 `env.sh`와 같은 줄을 사용합니다. 이 계정에서 이런 모듈이 하나도 선택되어 있지 않으면 에이전트는 이 줄과 `env.sh`를 삭제하고, 계정의 시작 파일은 원래대로 돌아갑니다.

## 제거

**Grok Build** 탭에서 **제거**를 누르고 대화 상자에서 확인합니다. 대화 상자에는 각 계정의 `~/.grok`에 있는 설정과 세션이 남는다고 표시됩니다. Grok Build 디렉터리에 있는 그 계정의 Grok Build도 남습니다. 대화 상자는 이 머신의 디렉터리를 표시하며, 운영 체제별 디렉터리는 아래 표에 있습니다.

![Grok Build 제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_15_uninstall_dialog.webp)

운영 체제별 Grok Build 디렉터리는 다음과 같습니다. Linux에서는 계정마다 디스크를 약 511 MB 사용합니다. 더 이상 필요하지 않으면 이 디렉터리를 직접 삭제할 수 있습니다.

| 운영 체제 | 디렉터리                                                  |
| --------- | --------------------------------------------------------- |
| Linux     | `~/.local/share/neutrino/agent/grok_build`                |
| macOS     | `~/Library/Application Support/Neutrino/agent/grok_build` |
| Windows   | `%LOCALAPPDATA%\Neutrino\agent\grok_build`                |

에이전트는 이름만 봐도 Neutrino 허브의 것임을 알 수 있는 디렉터리만 삭제합니다. `~/.local/share`, `~/.local`, `~/.config/fish`처럼 함께 쓰는 디렉터리는 남습니다.
