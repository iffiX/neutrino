---
title: "CloudCLI 원클릭 배포"
description: "Neutrino 허브는 CloudCLI를 원클릭으로 배포해 Claude Code에 웹 인터페이스를 붙입니다. Windows, macOS, Linux에서 동작하며, 휴대폰에서도 AI 코딩을 이어 갑니다."
---

# CloudCLI

CloudCLI는 Claude Code 같은 AI 코딩 도구의 웹 인터페이스입니다. 휴대폰에서 CloudCLI로 AI 도구에게 컴퓨터의 코드를 고치게 할 수 있습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

계정마다 인스턴스가 하나씩 실행됩니다. CloudCLI를 쓸 계정마다 CloudCLI를 사용 설정합니다. 웹 페이지 하나에서 여러 AI 도구를 쓰려면 [Codeg](/ko/deploy/codeg)를 대신 사용합니다.

## 지원 시스템

| 운영 체제 | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| --------- | ------------------- | -------------------------------- |
| Linux     | amd64, arm64        | 0.5.0                            |
| Windows   | amd64               | 0.5.0                            |
| macOS     | Apple 실리콘, Intel | 0.5.0                            |

## 여러 계정 지원

CloudCLI는 이 머신의 기본 계정으로 실행되므로, 설치할 때 계정을 선택하지 않습니다. 다른 계정도 사용하려면 **구성**을 누르고 **사용하는 계정**에서 그 계정을 선택합니다. 그다음 **CloudCLI 적용**을 누릅니다. [계정 더 추가](/ko/deploy/on_a_machine#계정-더-추가)를 참조하십시오.

## 설치

CloudCLI에는 Claude Code가 포함되어 있어 따로 설치하지 않습니다. 시작하기 전에 CloudCLI가 모델에 접근하도록 준비합니다.

권장 방법은 다음과 같습니다. 허브의 AI 페이지에서 구독이나 API 키를 추가합니다. 그다음 이 계정을 편집해 **AI 도구가 허브의 게이트웨이 사용**의 **Coding agent** 아래에서 **Claude Code**를 켭니다. [AI 게이트웨이](/ko/hub/ai_gateway)를 참조하십시오. CloudCLI의 Codex는 **Codex** 행을 따릅니다.

AI 게이트웨이를 쓰지 않으면 먼저 Claude 계정으로 Claude Code에 한 번 로그인합니다. 예를 들어 [Claude Code](/ko/deploy/claude_code) 모듈을 설치하고 터미널에서 `claude`를 실행합니다. 로그인 정보는 이 계정의 `~/.claude`에 저장되며, CloudCLI도 이 정보를 사용합니다.

CloudCLI는 아래 디렉터리에서만 `claude`를 찾습니다. 공식 설치 명령의 설치 디렉터리도 여기에 들어 있습니다.

| 운영 체제 | 디렉터리                                                       |
| --------- | -------------------------------------------------------------- |
| Linux     | `~/.local/bin`, `~/bin`, `/usr/local/bin`, `/usr/bin`          |
| macOS     | `~/.local/bin`, `~/bin`, `/opt/homebrew/bin`, `/usr/local/bin` |
| Windows   | `%APPDATA%\npm` 또는 이 계정의 `PATH`에 있는 디렉터리          |

다음 단계는 모두 패널에서 합니다.

1. 브라우저에서 패널을 열고 로그인합니다. 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **CloudCLI** 카드를 선택하고, 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, CloudCLI 카드가 빨간색으로 표시됨](/guide/en/deploy_cloudcli_02_catalog.webp "CloudCLI 선택")
   ![CloudCLI 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **CloudCLI** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누릅니다.

   ![모듈 목록, CloudCLI 행이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_04_tab.webp "CloudCLI 선택")
   ![CloudCLI 탭이 설치 안 됨을 표시하고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_05_install.webp "설치 누르기")

1. 탭에 각 단계가 표시됩니다. 먼저 함께 제공되는 Node.js를 설치하며, 이 단계는 금방 끝납니다. 탭이 **설치됨**으로 바뀌면 **시작**을 누릅니다.

   ![탭이 설치 중을 표시하고 첫 단계가 Node.js 설치임](/guide/en/deploy_cloudcli_06_installing.webp "설치 중")
   ![탭이 설치됨을 표시하고 시작 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_07_installed.webp "시작 누르기")

1. 탭에 **lab에 대해 npm 실행** 단계가 표시됩니다. 이 단계는 npm으로 기본 계정 lab에 CloudCLI를 설치합니다. 처음에는 네트워크 속도와 머신 성능에 따라 몇 분에서 10여 분 걸립니다. 페이지를 닫아도 이 단계는 머신에서 계속 실행됩니다.
1. 모든 단계가 초록색 점으로 바뀌고 30초쯤 지나면 탭이 **실행 중**으로 바뀝니다. 이때 설치가 끝납니다.

   ![탭이 실행 중을 표시하고 아래 단계가 모두 초록색 점임](/guide/en/deploy_cloudcli_17_running.webp)

npm 단계가 실패하면 탭에 원인이 표시됩니다. 예를 들면 어떤 주소에 연결할 수 없다는 내용입니다. 네트워크가 복구된 다음 **시작**을 다시 누르면 다시 시도합니다. 그 밖의 경우는 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.

## 사용

시작하기 전에 휴대폰이나 컴퓨터를 허브에 참가시킵니다. [허브 참가](/ko/access/join)를 참조하십시오.

클라이언트를 열고 **앱** 페이지에서 **CloudCLI (lab)** 행을 찾습니다. 괄호 안은 계정 이름입니다. **사용**을 누르면 버튼이 **구성**, **열기**, **중지**로 바뀝니다. **열기**를 누릅니다.

![클라이언트의 앱 페이지, 사용 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_40_client_use.webp "사용 누르기")
![행에 로컬 주소가 생기고 열기 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_41_client_open.webp "열기 누르기")

브라우저에 CloudCLI가 열리며, 비밀번호는 입력하지 않습니다. 처음 열면 영어 설정 화면 두 개가 나타납니다. 두 화면을 마치면 CloudCLI를 쓸 수 있습니다.

1. 첫 화면은 **Git Configuration**입니다. **Git Name**과 **Git Email**에 이름과 이메일을 입력합니다. 이 값은 이 계정의 git 설정에 기록됩니다. **Next**를 누릅니다.

   ![Git Configuration 화면, Git Name 칸이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_20_git_config.webp "이름과 이메일 입력")
   ![두 칸을 모두 입력하고 Next 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_21_git_next.webp "Next 누르기")

1. 두 번째 화면은 **Connect Your AI Agents**이며, 각 도구의 로그인 여부가 표시됩니다. 로그인은 나중에 해도 되므로, **Complete Setup**을 바로 누릅니다.

   ![Connect Your AI Agents 화면, Complete Setup 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_22_connect_agents.webp)

메인 페이지에서 인터페이스 언어를 바꿉니다. 아래는 **简体中文**으로 바꾸는 예입니다.

1. 창 오른쪽 가장자리의 작은 화살표를 눌러 **Quick Settings**를 엽니다. **Language**에서 원하는 언어를 선택합니다. 그림은 **简体中文**을 선택한 예입니다.

   ![메인 페이지, 오른쪽의 작은 화살표가 빨간색으로 표시됨](/guide/en/deploy_cloudcli_23_home.webp "작은 화살표 누르기")
   ![Quick Settings가 열리고 Language 칸이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_24_language.webp "简体中文 선택")

1. 인터페이스가 선택한 언어로 바뀌며, 다음에 열 때도 그 언어로 표시됩니다.

   ![중국어로 바뀐 메인 페이지](/guide/en/deploy_cloudcli_25_home_zh.webp)

CloudCLI의 프로젝트는 머신의 폴더 하나입니다. 처음 쓸 때는 프로젝트를 먼저 만듭니다.

1. 왼쪽 위의 **+**를 누릅니다. **Workspace Path**에 폴더의 전체 경로를 입력합니다. 여기서는 `/home/lab/demo`를 입력합니다. **Next**를 누릅니다.

   ![왼쪽 위의 더하기 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_26_new_project.webp "+ 누르기")
   ![새 프로젝트 만들기 대화 상자, Workspace Path 칸이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_27_new_project_path.webp "경로 입력")

1. 경로가 맞는지 확인하고 **Create Project**를 누릅니다. 프로젝트가 왼쪽 목록에 나타나면 그 프로젝트를 선택합니다.

   ![확인 화면, Create Project 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_28_new_project_confirm.webp "Create Project 누르기")
   ![왼쪽 목록에 demo가 추가되어 빨간색으로 표시됨](/guide/en/deploy_cloudcli_29_project_listed.webp "demo 선택")

1. 오른쪽에 새 세션이 열립니다. 아래 입력 상자에 Claude Code에게 시킬 일을 입력하고 Enter 키를 눌러 보냅니다. 오른쪽 위에서 **Shell**, **Files**, **Source Control**로 전환할 수도 있습니다.

   ![프로젝트가 열리고 아래에 입력 상자가 있음](/guide/en/deploy_cloudcli_30_project_open.webp)

CloudCLI 1.37.3은 보낸 메시지를 두 번 표시하며, 실제로는 한 번만 보냅니다.

사용을 마치면 클라이언트로 돌아가 **중지**를 누릅니다. 로컬 주소가 바로 닫힙니다. 브라우저에 로그인 화면이 표시되면 클라이언트로 돌아가 **열기**를 다시 누릅니다.

휴대폰에서도 같습니다. **앱** 페이지에서 **사용**을 누른 다음 **열기**를 누르면, 휴대폰의 브라우저에 앱이 열립니다.

![휴대폰의 CloudCLI](/guide/en/access_android_14_browser.webp)

## 공유

CloudCLI는 [앱 공유](/ko/share/web_share)로 링크를 만들 수 있습니다. 상대방은 소프트웨어를 설치하지 않고 브라우저로 그 링크를 엽니다.

1. 패널 왼쪽 사이드바에서 **서비스**를 선택하고 **CloudCLI (lab)** 행을 찾아 **공유**를 누릅니다.

   ![서비스 페이지, CloudCLI 행의 공유 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_12_services_share.webp)

1. 대화 상자의 **이름**에 알아보기 쉬운 이름을 입력합니다. 상대방에게는 이 이름이 보이지 않습니다. 아래의 노란색 안내는 상대방이 lab 계정으로 이 앱을 사용한다는 내용입니다. **유효 기간**의 기본값은 7일이며, 다른 값을 선택할 수 있습니다. 그다음 **링크 생성**을 누릅니다. 바로 **복사**를 눌러 링크를 상대방에게 보내고, **완료**를 눌러 대화 상자를 닫습니다. 대화 상자를 닫으면 패널은 이 링크를 다시 표시하지 않습니다.

   ![공유 대화 상자, 이름 칸이 빨간색으로 표시되고 아래에 노란색 안내가 있음](/guide/en/deploy_cloudcli_13_share_dialog.webp "이름 입력")
   ![입력을 마친 공유 대화 상자, 링크 생성 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_14_share_generate.webp "링크 생성 누르기")
   ![링크와 QR 코드가 표시된 공유 대화 상자, 링크 행이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_15_share_link.webp "복사 누르기")

상대방은 로그인하지 않고 CloudCLI로 바로 들어가며, 링크를 보낸 사람과 같은 계정을 사용합니다.

![게스트의 브라우저에 열린 CloudCLI](/guide/en/deploy_cloudcli_16_visitor.webp)

## 주의 사항

상대방은 프로젝트와 세션을 볼 수 있으며, 링크를 보낸 사람의 AI 할당량을 사용합니다. AI 도구는 이 계정의 파일을 읽고 쓰며 명령을 실행할 수 있고, 상대방도 똑같이 할 수 있습니다. 링크는 신뢰하는 사람에게만 보냅니다.

CloudCLI 왼쪽 아래에 업데이트 알림이 나타날 수 있습니다. 버전은 패널이 관리하므로, 업데이트하려면 패널에서 **업데이트**를 누릅니다.

Neutrino 허브를 초기화하거나 다시 설치하면 CloudCLI는 새 계정 데이터베이스를 사용합니다. 파일은 컴퓨터에 그대로 있지만, 새 데이터베이스에는 이전 기록이 없습니다.

## 설정

계정 사용 설정 말고는 아래 설정을 기본값으로 둡니다.

| 설정                                 | 위치                             | 역할                                                                                      |
| ------------------------------------ | -------------------------------- | ----------------------------------------------------------------------------------------- |
| **사용하는 계정**                    | 탭의 **구성**                    | 선택한 계정마다 인스턴스가 하나씩 실행되며, 인스턴스는 서로 독립적입니다                  |
| **업데이트**, **다른 버전 설치…**    | 탭의 상태 아래                   | 버전을 바꿉니다. 단계는 [버전 바꾸기](/ko/deploy/on_a_machine#버전-바꾸기)를 참조하십시오 |
| **AI 도구가 허브의 게이트웨이 사용** | **사용 가능한 계정**의 계정 양식 | 켠 행의 도구는 이 계정에서 [AI 게이트웨이](/ko/hub/ai_gateway)를 사용합니다               |

## 제거

1. **CloudCLI** 탭에서 **제거**를 누릅니다.

   ![CloudCLI 탭, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_50_uninstall.webp)

1. 대화 상자에 각 계정의 데이터가 남는 폴더가 표시되며, 제거해도 이 데이터는 삭제되지 않습니다. 확인한 다음 **제거**를 누릅니다.

   ![제거 대화 상자, 데이터가 남는 위치가 표시되고 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_cloudcli_51_uninstall_dialog.webp)

제거하면 이 앱의 공유가 모두 끝납니다. 다시 설치하면 지난번에 선택한 계정이 그대로 있으며, **시작**을 누르면 실행됩니다.
