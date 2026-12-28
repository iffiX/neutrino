---
title: "Antigravity CLI 원클릭 배포"
description: "Neutrino 허브는 Windows, macOS, Linux에 Antigravity CLI를 원클릭으로 설치합니다. 허브 AI 게이트웨이의 모델을 바로 사용하고, 밖에서도 휴대폰으로 터미널을 열어 코딩을 이어 갑니다."
---

# Antigravity CLI

Antigravity CLI는 Google의 명령줄 AI 코딩 도구입니다. Neutrino 허브는 사용 설정된 계정에 Antigravity CLI를 설치합니다. 이 머신의 터미널에서 `agy`를 실행하면 Antigravity CLI를 사용할 수 있습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.0" />

Antigravity CLI는 일반 프로그램이므로 시작과 중지 없이 직접 실행할 때만 실행됩니다. 출처는 외부 소스이며, 허브가 게시자에게서 다운로드합니다. [앱 분류](/ko/deploy/app_kinds)를 참조하십시오. Antigravity CLI는 오픈 소스 소프트웨어가 아닙니다. 저장소에 라이선스가 명시되어 있지 않으며, Google의 약관에 따라 사용합니다.

## 지원 시스템

| 운영 체제            | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| -------------------- | ------------------- | -------------------------------- |
| Linux                | amd64, arm64        | 0.7.0                            |
| Windows 10 1809 이상 | amd64, arm64        | 0.7.0                            |
| macOS 13 이상        | Apple 실리콘, Intel | 0.7.0                            |

## 여러 계정 지원

Antigravity CLI는 이 머신의 기본 계정에 설치되므로 설치할 때 계정을 선택하지 않습니다. 다른 계정도 사용하려면 **구성**을 누르고 **사용하는 계정**에서 그 계정을 선택합니다. 이어서 **Antigravity CLI 적용**을 누릅니다. [계정 더 추가](/ko/deploy/on_a_machine#계정-더-추가)를 참조하십시오.

## 설치

1. 브라우저에서 패널을 열고 로그인합니다. 왼쪽 사이드바의 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **Antigravity CLI** 카드를 선택합니다. 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_agy_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, Antigravity CLI 카드가 빨간색으로 표시됨](/guide/en/deploy_agy_02_catalog.webp "Antigravity CLI 선택")
   ![Antigravity CLI 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_agy_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **Antigravity CLI** 행을 선택합니다. 오른쪽에 Antigravity CLI 탭이 표시됩니다. **설치**를 누르면 탭에 각 단계가 나열됩니다.

   ![모듈 목록, Antigravity CLI 행이 빨간색으로 표시됨](/guide/en/deploy_agy_04_tab.webp "Antigravity CLI 선택")
   ![Antigravity CLI 탭에 설치 안 됨이 표시되고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_agy_05_install.webp "설치 누르기")
   ![탭에 설치 중이 표시되고 아래에 각 단계가 나열됨](/guide/en/deploy_agy_06_installing.webp "설치 중")

1. 탭에 **사용 가능**이 표시되면 설치가 끝난 것입니다. 에이전트는 기본 계정의 PATH가 모듈이 설치한 사본을 먼저 찾도록 이미 설정했습니다. Antigravity CLI는 일반 프로그램이라서 탭에 **설치**, **제거**, **구성**만 있습니다. **시작**과 **중지**는 없습니다.

   ![탭에 사용 가능이 표시되고 구성 버튼이 빨간색으로 표시됨](/guide/en/deploy_agy_07_installed.webp)

## 사용

### 허브의 AI 게이트웨이 사용

허브의 AI 게이트웨이를 사용하려면 처음 실행하기 전에 이 계정의 **Antigravity CLI** 스위치를 켭니다. AI 게이트웨이에 모델이 없으면 스위치가 회색으로 표시됩니다. 이때는 먼저 **AI** 페이지에서 키나 구독을 추가합니다. [AI 게이트웨이](/ko/hub/ai_gateway)를 참조하십시오.

1. 이 머신의 페이지에서 **사용 가능한 계정** 영역으로 이동합니다. 이 계정 행의 **편집**을 누릅니다.

   ![사용 가능한 계정 영역, 계정 행의 편집 버튼이 빨간색으로 표시됨](/guide/en/deploy_agy_08_account_edit.webp)

1. **AI 도구가 허브의 게이트웨이 사용** 영역의 **Coding agent** 탭에서 **Antigravity CLI** 행의 스위치를 켭니다.

   ![Coding agent 탭, Antigravity CLI 행의 스위치가 빨간색으로 표시됨](/guide/en/deploy_agy_09_tool_row.webp)

1. 선택 사항: 이 행의 **모델**에서 모델을 선택합니다. **게이트웨이 기본값**으로 두면 Antigravity CLI는 AI 게이트웨이의 기본 모델을 사용합니다.

   ![Antigravity CLI 행의 모델 선택 상자가 펼쳐지고 모델 하나가 빨간색으로 표시됨](/guide/en/deploy_agy_10_tool_model.webp)

1. **저장**을 누릅니다.

   ![계정 양식 아래쪽, 저장 버튼이 빨간색으로 표시됨](/guide/en/deploy_agy_11_save.webp)

1. **Antigravity CLI** 탭으로 돌아갑니다. 계정 행에 **허브의 AI 게이트웨이 사용**이 표시되면 설정이 적용된 것입니다. 스위치가 꺼져 있으면 이 행에 **자체 설정 사용**이 표시됩니다. 이 스위치는 Antigravity CLI 탭 밖에 있으므로, 바꾼 뒤 **Antigravity CLI 적용**을 누르지 않아도 됩니다.

   ![Antigravity CLI 탭, 계정 행에 허브의 AI 게이트웨이 사용이 표시됨](/guide/en/deploy_agy_12_switched.webp)

스위치를 켜면 에이전트가 이 계정의 `~/.gemini/config/config.json`을 수정합니다. 이 수정으로 허브가 Antigravity CLI가 사용하는 공급업체가 됩니다. 스위치를 끄면 이 파일은 스위치를 켜기 전의 상태로 돌아갑니다.

### 터미널에서 실행

시작하기 전에 이 머신에서 이 계정의 터미널을 열 수 있어야 합니다. 터미널은 이 머신에서 직접 열거나 클라이언트에서 엽니다. [터미널](/ko/deploy/terminal)을 참조하십시오.

1. 새 터미널을 엽니다. 설치 전에 연 터미널은 이전 PATH를 그대로 쓰므로 모듈이 설치한 사본을 찾지 못합니다.
1. `agy`를 실행합니다. 이 계정의 **Antigravity CLI** 스위치가 꺼져 있으면 처음 실행할 때 화면의 안내를 따릅니다. Google 계정으로 로그인하거나 Gemini API 키를 입력합니다. 요금은 Google이 정합니다.

   ![터미널에서 agy를 실행해 처음 실행 화면이 표시됨](/guide/zh/deploy_agy_13_terminal.webp)

`nclient ssh`나 VS Code의 Remote-SSH처럼 Neutrino의 SSH로 연결할 때도 같습니다. 새 SSH 세션에서는 선택한 프로그램이 PATH의 맨 앞에 옵니다. 계정을 선택하거나 선택 해제해도 이미 열린 SSH 세션은 끊기지 않습니다. 이 세션은 이전 PATH를 유지합니다.

## 공유

Antigravity CLI는 웹 페이지가 없으므로 [앱 공유](/ko/share/web_share)로 링크를 만들 수 없습니다.

## 주의 사항

터미널에서 실행한 Antigravity CLI는 이 계정이 할 수 있는 모든 작업을 할 수 있습니다. 이 계정의 모든 파일을 읽고 쓰는 작업도 포함됩니다.

모듈이 설치한 사본에서는 Antigravity CLI 자체의 자동 업데이트가 꺼져 있으며, 버전은 허브가 관리합니다. 허브는 하루에 한 번 GitHub의 버전 목록을 읽습니다. 게시자는 거의 매일 새 버전을 냅니다. Antigravity CLI 탭의 **자동 업데이트**는 기본으로 켜져 있습니다. 새 버전이 나오면 **업데이트**를 누르지 않아도 허브가 이 머신을 최신 버전으로 바꿉니다.

허브는 미러 없이 GitHub의 릴리스 페이지에서만 Antigravity CLI를 다운로드합니다. Antigravity CLI를 설치하고 업데이트하려면 허브가 실행되는 컴퓨터가 GitHub에 접속할 수 있어야 합니다.

Linux amd64에서 프로그램은 압축을 풀면 323 MB 파일 하나입니다. 이 파일은 머신마다 하나만 있으며, 사용 설정된 모든 계정이 함께 씁니다.

Windows는 시스템 PATH를 사용자 PATH보다 먼저 찾습니다. 그래서 다른 Antigravity CLI 사본이 시스템 PATH에 있으면 이 계정은 그 사본을 실행합니다. 모듈이 설치한 사본을 사용하려면 다른 사본을 제거하거나 그 디렉터리를 시스템 PATH에서 삭제합니다.

## 설정

다음 설정은 기본값 그대로 두면 됩니다.

| 설정                              | 위치                                                                  | 역할                                                                                                                     |
| --------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| **사용하는 계정**                 | Antigravity CLI 탭의 **구성**                                         | 선택한 계정은 모듈이 설치한 Antigravity CLI를 사용합니다                                                                 |
| **Antigravity CLI** 스위치와 모델 | 계정 양식의 **AI 도구가 허브의 게이트웨이 사용**, **Coding agent** 탭 | 이 계정의 Antigravity CLI가 AI 게이트웨이의 모델을 사용하게 합니다. 결과는 Antigravity CLI 탭의 계정 행에 표시됩니다     |
| **자동 업데이트**                 | Antigravity CLI 탭의 버전 행                                          | 기본으로 켜져 있으며, 허브가 최신 버전을 자동으로 설치합니다. **다른 버전 설치…** 버튼으로 다른 버전을 선택하면 꺼집니다 |

![Antigravity CLI 탭의 버전 행, 자동 업데이트 버튼이 빨간색으로 표시됨](/guide/en/deploy_agy_14_auto_update.webp)

계정이 사용 설정되면 에이전트는 운영 체제별로 다음과 같이 설정합니다. 그러면 이 계정의 셸이 모듈이 설치한 사본을 먼저 찾습니다.

| 운영 체제 | 에이전트의 설정                                                                                                                                                        |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux     | `~/.local/share/neutrino/agent/env.sh`를 쓰고, 이 계정의 시작 파일 끝에 이 파일을 불러오는 줄을 추가합니다. 이 파일은 모듈의 프로그램 디렉터리를 PATH의 맨 앞에 둡니다 |
| macOS     | Linux와 같으며, 파일은 `~/Library/Application Support/Neutrino/agent/env.sh`입니다                                                                                     |
| Windows   | 모듈의 프로그램 디렉터리를 이 계정의 사용자 PATH 맨 앞에 둡니다                                                                                                        |

이 줄을 추가할 시작 파일은 이 계정의 로그인 셸에 따라 다릅니다.

| 로그인 셸 | 시작 파일                                                                                                  |
| --------- | ---------------------------------------------------------------------------------------------------------- |
| bash      | `~/.bashrc`와 로그인 파일: `~/.bash_profile`, 이 파일이 없으면 `~/.bash_login`, 그것도 없으면 `~/.profile` |
| zsh       | `~/.zshrc`                                                                                                 |
| fish      | `~/.config/fish/config.fish`. 이 줄은 `env.sh` 옆의 `env.fish`를 불러옵니다                                |
| 기타 셸   | `~/.profile`                                                                                               |

이 계정을 선택 해제하면 에이전트는 `env.sh`에서 Antigravity CLI의 프로그램 디렉터리를 뺍니다. Windows에서는 사용자 PATH에서 이 디렉터리를 삭제합니다. [Claude Code](/ko/deploy/claude_code), [Codex](/ko/deploy/codex) 등 다른 명령줄 프로그램도 같은 `env.sh`와 같은 줄을 씁니다. 이 계정을 선택한 모듈이 하나도 남지 않으면 에이전트는 이 줄과 `env.sh`를 삭제하고, 시작 파일은 원래대로 돌아갑니다.

## 제거

**Antigravity CLI** 탭에서 **제거**를 누르고 대화 상자에서 확인합니다. 대화 상자에는 각 계정의 `~/.gemini/antigravity-cli` 설정과 이 모듈 밖에서 설치한 Antigravity CLI가 남는다고 적혀 있습니다.

![Antigravity CLI 제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_agy_15_uninstall_dialog.webp)

에이전트는 모듈이 설치한 프로그램을 삭제합니다. 에이전트는 이름으로 Neutrino 허브의 것임이 분명한 디렉터리만 삭제합니다. `~/.local/share`, `~/.local`, `~/.config/fish` 같은 공용 디렉터리는 남습니다.
