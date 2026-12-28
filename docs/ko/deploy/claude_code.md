---
title: "Claude Code 원클릭 배포"
description: "Neutrino 허브는 Windows, macOS, Linux에 Claude Code를 원클릭으로 설치합니다. 허브 AI 게이트웨이의 모델을 바로 쓰며, 밖에서도 휴대폰으로 터미널을 열어 코드 작성을 이어 갑니다."
---

# Claude Code

Claude Code는 Anthropic의 명령줄 AI 코딩 도구입니다. Neutrino 허브는 사용 설정된 계정에 Claude Code를 설치합니다. 이 머신의 터미널에서 `claude`를 실행해 사용합니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Claude Code는 일반 프로그램이므로 시작과 중지가 없으며, 직접 실행할 때만 실행됩니다. 출처는 외부 소스이며, 허브가 게시자에게서 다운로드합니다. [앱 분류](/ko/deploy/app_kinds)를 참조하십시오. Claude Code는 오픈 소스 소프트웨어가 아니며, Anthropic의 법적 약관에 따라 사용합니다.

## 지원 시스템

| 운영 체제            | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| -------------------- | ------------------- | -------------------------------- |
| Linux                | amd64, arm64        | 0.6.0                            |
| Windows 10 1809 이상 | amd64, arm64        | 0.6.0                            |
| macOS 13 이상        | Apple 실리콘, Intel | 0.6.0                            |

## 여러 계정 지원

Claude Code는 이 머신의 기본 계정에 설치되므로, 설치할 때 계정을 선택하지 않습니다. 다른 계정도 사용하려면 **구성**을 누르고 **사용하는 계정**에서 그 계정을 선택합니다. 그다음 **Claude Code 적용**을 누릅니다. [계정 더 추가](/ko/deploy/on_a_machine#계정-더-추가)를 참조하십시오.

## 설치

1. 브라우저에서 패널을 열고 로그인합니다. 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **Claude Code** 카드를 선택하고, 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_claude_code_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, Claude Code 카드가 빨간색으로 표시됨](/guide/en/deploy_claude_code_02_catalog.webp "Claude Code 선택")
   ![Claude Code 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_claude_code_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **Claude Code** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누르면 탭에 각 단계가 표시됩니다.

   ![모듈 목록, Claude Code 행이 빨간색으로 표시됨](/guide/en/deploy_claude_code_04_tab.webp "Claude Code 선택")
   ![Claude Code 탭이 설치 안 됨을 표시하고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_claude_code_05_install.webp "설치 누르기")
   ![탭이 설치 중을 표시하고 아래에 각 단계가 나열됨](/guide/en/deploy_claude_code_06_installing.webp "설치 중")

1. 탭에 **사용 가능**이 표시되면 설치가 끝납니다. 에이전트는 기본 계정의 PATH가 모듈의 사본을 먼저 찾도록 이미 설정했습니다. Claude Code는 일반 프로그램이므로 탭에는 **설치**, **제거**, **구성**만 있습니다. **시작**과 **중지**는 없습니다.

   ![탭이 사용 가능을 표시하고 구성 버튼이 빨간색으로 표시됨](/guide/en/deploy_claude_code_07_installed.webp)

## 사용

시작하기 전에 이 머신에서 이 계정의 터미널을 열 수 있어야 합니다. 이 머신에서 터미널을 직접 열거나, 클라이언트에서 엽니다. [터미널](/ko/deploy/terminal)을 참조하십시오.

1. 새 터미널을 엽니다. 설치 전에 열려 있던 터미널은 예전 PATH를 써서 모듈의 사본을 찾지 못합니다.
1. `claude`를 실행합니다. 처음 실행하면 화면의 안내에 따라 Claude 계정으로 로그인합니다. 요금은 Anthropic이 정합니다.

   ![터미널에서 claude를 실행해 첫 실행 화면이 표시됨](/guide/zh/deploy_claude_code_12_terminal.webp)

Neutrino의 SSH로 연결할 때도 같습니다. `nclient ssh`와 VS Code의 Remote-SSH가 그 예입니다. 새로 연 SSH 세션은 선택한 프로그램을 PATH의 맨 앞에 둡니다. 계정을 선택하거나 해제해도 이미 열린 SSH 세션은 끊기지 않으며, 그 세션은 예전 PATH를 유지합니다.

Claude Code가 허브의 AI 게이트웨이를 쓰게 하려면 머신 페이지의 **사용 가능한 계정**에서 이 계정을 편집합니다. 양식의 **AI 도구가 허브의 게이트웨이 사용**에서 **Coding agent** 아래의 **Claude Code**를 켭니다. 필요하면 **기본 모델**, **Opus 슬롯**, **Sonnet 슬롯**, **Haiku 슬롯**의 모델을 선택하고 **저장**을 누릅니다. 단계는 [AI 게이트웨이](/ko/hub/ai_gateway#허브에-참가한-머신)를 참조하십시오.

Claude Code 탭의 계정 행에 **허브의 AI 게이트웨이 사용**이 표시됩니다. 양식에서 이 스위치를 끄면 **자체 설정 사용**이 표시됩니다. 이 스위치는 Claude Code 탭에 없으므로, 바꾼 뒤 **Claude Code 적용**을 누르지 않아도 됩니다.

## 공유

Claude Code에는 웹 페이지가 없으므로 [앱 공유](/ko/share/web_share)로 링크를 만들 수 없습니다. 브라우저에서 Claude Code를 쓰려면 [CloudCLI](/ko/deploy/cloudcli)나 [Codeg](/ko/deploy/codeg)를 설치하고 그 앱을 공유합니다.

## 주의 사항

터미널에서 실행한 Claude Code는 이 계정이 할 수 있는 모든 일을 하며, 이 계정의 모든 파일을 읽고 쓸 수 있습니다.

모듈이 설치한 사본에서는 Claude Code 자체의 자동 업데이트가 꺼져 있으며, 버전은 허브가 관리합니다. 탭의 **자동 업데이트**는 기본으로 켜져 있습니다. 게시자가 새 버전을 내면 허브가 자동으로 최신 버전으로 바꿉니다. [자동 업데이트](/ko/deploy/on_a_machine#자동-업데이트)를 참조하십시오.

Windows에서 다른 Claude Code가 시스템 PATH에 있으면 이 계정은 그 Claude Code를 실행합니다. Windows는 시스템 PATH를 먼저 찾고, 그다음 사용자 PATH를 찾습니다. 이 계정이 모듈의 사본을 쓰게 하려면 그 Claude Code를 먼저 제거하거나, 그 디렉터리를 시스템 PATH에서 지웁니다.

## 설정

아래 설정은 기본값으로 둡니다.

| 설정                                                   | 위치                             | 역할                                                                                                                   |
| ------------------------------------------------------ | -------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **사용하는 계정**                                      | Claude Code 탭의 **구성**        | 선택한 계정은 모듈이 설치한 Claude Code를 사용합니다                                                                   |
| **AI 도구가 허브의 게이트웨이 사용**의 **Claude Code** | **사용 가능한 계정**의 계정 양식 | 이 계정의 Claude Code가 [AI 게이트웨이](/ko/hub/ai_gateway)를 사용합니다. 결과는 Claude Code 탭의 계정 행에 표시됩니다 |

계정을 사용 설정하면 에이전트는 운영 체제에 따라 아래와 같이 설정합니다. 그러면 이 계정의 셸이 모듈의 사본을 먼저 찾습니다.

| 운영 체제 | 에이전트의 설정                                                                                                                                                          |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Linux     | `~/.local/share/neutrino/agent/env.sh`를 기록하고, 이 계정의 시작 파일 끝에 이 파일을 불러오는 줄을 추가합니다. 이 파일은 모듈의 프로그램 디렉터리를 PATH 맨 앞에 둡니다 |
| macOS     | Linux와 같으며, 파일은 `~/Library/Application Support/Neutrino/agent/env.sh`입니다                                                                                       |
| Windows   | 모듈의 프로그램 디렉터리를 이 계정의 사용자 PATH 맨 앞에 둡니다                                                                                                          |

이 줄을 추가할 시작 파일은 이 계정의 로그인 셸에 따라 다음과 같습니다.

| 로그인 셸 | 시작 파일                                                                                                                |
| --------- | ------------------------------------------------------------------------------------------------------------------------ |
| bash      | `~/.bashrc`와 로그인 파일. 로그인 파일은 `~/.bash_profile`이며, 없으면 `~/.bash_login`, 그것도 없으면 `~/.profile`입니다 |
| zsh       | `~/.zshrc`                                                                                                               |
| fish      | `~/.config/fish/config.fish`. 이 줄은 `env.sh` 옆의 `env.fish`를 불러옵니다                                              |
| 기타 셸   | `~/.profile`                                                                                                             |

이 계정의 선택을 해제하면 에이전트는 `env.sh`에서 Claude Code의 프로그램 디렉터리를 뺍니다. Windows에서는 사용자 PATH에서 이 디렉터리를 지웁니다. [Codex](/ko/deploy/codex), [OpenCode](/ko/deploy/opencode)와 다른 명령줄 프로그램도 같은 `env.sh`와 같은 줄을 씁니다. 이 계정을 선택한 모듈이 하나도 남지 않으면 에이전트는 이 줄과 `env.sh`를 지우고, 계정의 시작 파일은 원래대로 돌아갑니다.

## 제거

**Claude Code** 탭에서 **제거**를 누르고, 대화 상자에서 확인합니다. 대화 상자에 각 계정의 `~/.claude` 설정과 이 모듈 밖에서 설치한 Claude Code가 남는다고 표시됩니다.

![Claude Code 제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_claude_code_14_uninstall_dialog.webp)

에이전트는 이름만 봐도 Neutrino 허브의 것인 디렉터리만 삭제합니다. `~/.local/share`, `~/.local`, `~/.config/fish`처럼 함께 쓰는 디렉터리는 남습니다.
