---
title: "Hermes WebUI 원클릭 배포"
description: "Neutrino 허브는 Hermes WebUI를 원클릭으로 배포합니다. Windows, macOS, Linux에 설치할 수 있으며, 기억과 스킬을 갖춘 AI 도우미를 휴대폰에서 언제든 엽니다. 링크 하나로 공유할 수도 있습니다."
---

# Hermes WebUI

Hermes WebUI는 AI 도우미 Hermes Agent의 웹 인터페이스입니다. Hermes Agent는 기억과 스킬을 지원하며, 휴대폰에서 언제든 열 수 있습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Hermes WebUI는 [컨테이너](/ko/deploy/containers)에서 실행되며, 머신마다 인스턴스는 하나만 실행됩니다. 사용하는 사람은 모두 같은 대화를 함께 씁니다.

## 지원 시스템

| 운영 체제 | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| --------- | ------------------- | -------------------------------- |
| Linux     | amd64, arm64        | 0.6.0                            |
| Windows   | amd64               | 0.6.0                            |
| macOS     | Apple 실리콘, Intel | 0.6.0                            |

## 설치

Hermes WebUI의 AI 연결은 기본 계정 양식의 스위치 하나로 켜고 끕니다. 이 스위치는 **AI 도구가 허브의 게이트웨이 사용**의 **기타 앱** 아래에 있으며, 이름은 **Hermes WebUI**입니다. 이 스위치가 켜져 있으면 모델은 모두 AI 게이트웨이에서 옵니다.

시작하기 전에 [AI 게이트웨이](/ko/hub/ai_gateway)에서 API 키나 구독 계정을 추가합니다. 이 스위치는 **설치**를 누른 뒤에 표시됩니다. 설치한 다음 머신 페이지에서 기본 계정을 편집해 스위치를 켭니다. 단계는 [허브에 참가한 머신](/ko/hub/ai_gateway#허브에-참가한-머신)을 참조하십시오.

1. 브라우저에서 패널을 열고 로그인합니다. 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **Hermes WebUI** 카드를 선택합니다. 카드에는 **필요: 컨테이너**가 표시됩니다. 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, Hermes WebUI 카드가 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_02_catalog.webp "Hermes WebUI 선택")
   ![Hermes WebUI 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **Hermes WebUI** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누릅니다.

   컨테이너가 아직 설치되지 않았으면 먼저 확인 대화 상자가 표시됩니다. **예**를 누르면 두 모듈을 함께 설치합니다. 그림에서는 컨테이너가 이미 설치되어 있어 확인 대화 상자가 표시되지 않습니다.

   ![모듈 목록, Hermes WebUI 행이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_04_tab.webp "Hermes WebUI 선택")
   ![설치 안 됨 상태의 Hermes WebUI 탭, 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_05_install.webp "설치 누르기")

1. Windows와 macOS에서 처음 설치할 때는 이어서 **실행 설정**이 표시됩니다. **CPU 수**, **메모리(GiB)**, **디스크 한도(GiB)** 값을 확인하고 **설치**를 누릅니다. 자세한 단계는 [컨테이너가 필요한 앱](/ko/deploy/on_a_machine#컨테이너가-필요한-앱)을 참조하십시오. Linux에는 이 대화 상자가 없습니다.

   ![실행 설정 대화 상자, 설치 버튼이 빨간색으로 표시됨](/guide/en/containers_run_settings.webp)

1. Windows에서 다시 시작이 필요하면 탭에 알림이 표시되고, 옆에 **지금 다시 시작**이 표시됩니다. **지금 다시 시작**을 누릅니다. 컴퓨터가 다시 시작된 뒤 설치가 자동으로 이어집니다.

   ![Windows를 다시 시작해야 한다고 표시된 Hermes WebUI 탭, 지금 다시 시작 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_10_reboot.webp)

1. 탭에 각 단계가 나열됩니다. 이미지 두 개를 가져오므로 몇 분이 걸립니다. 탭이 **설치됨**으로 바뀌면 **시작**을 누릅니다.

   ![설치 중 상태의 탭, 아래에 각 단계가 나열됨](/guide/en/deploy_hermes_webui_06_installing.webp "설치 중")
   ![설치됨 상태의 탭, 시작 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_07_installed.webp "시작 누르기")

1. 이 단계에서 **처음 시작**이 실행되며, 처음에는 몇 분이 걸립니다. 탭이 **실행 중**으로 바뀌면 설치가 끝납니다.

   ![처음 시작 단계를 실행 중인 탭](/guide/en/deploy_hermes_webui_08_first_start.webp "처음 시작")
   ![실행 중 상태의 탭](/guide/en/deploy_hermes_webui_09_running.webp "실행 중")

## 사용

시작하기 전에 휴대폰이나 컴퓨터를 허브에 참가시킵니다. [허브 참가](/ko/access/join)를 참조하십시오.

1. 클라이언트를 열고 **앱** 페이지로 이동해 **Hermes WebUI** 행을 찾습니다. **사용**을 누르면 버튼이 **구성**, **열기**, **중지**로 바뀝니다. **열기**를 누릅니다.

   ![클라이언트의 앱 페이지, 사용 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_40_client_use.webp "사용 누르기")
   ![행에 로컬 주소가 생기고 열기 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_41_client_open.webp "열기 누르기")

1. 브라우저에 로그인된 페이지가 바로 열립니다. 아래 입력란에 질문을 입력하고 보냅니다. 새 대화는 AI 게이트웨이의 [기본 모델](/ko/hub/ai_gateway#기본-모델)을 사용합니다. 입력란 옆의 목록에서 AI 게이트웨이가 제공하는 다른 모델로 바꿀 수 있습니다.

   ![브라우저의 Hermes WebUI](/guide/en/deploy_hermes_webui_24_visitor.webp)

다 쓰면 클라이언트로 돌아가 **중지**를 누릅니다. 휴대폰에서도 같습니다. **앱** 페이지에서 **사용**을 누른 다음 **열기**를 누릅니다.

## 공유

Hermes WebUI는 [앱 공유](/ko/share/web_share)로 링크를 만들 수 있습니다. 상대방은 브라우저로 바로 엽니다.

1. 패널 왼쪽 사이드바에서 **서비스**를 선택합니다. **Hermes WebUI** 행에서 **공유**를 누릅니다.

   ![서비스 페이지, Hermes WebUI 행의 공유 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_20_services_share.webp)

1. 대화 상자가 열리면 **이름**에 알아보기 쉬운 이름을 입력합니다. 상대방에게는 이 이름이 보이지 않습니다. **유효 기간**은 기본값이 7일이며 다른 값을 선택할 수 있습니다. **링크 생성**을 누릅니다.

   바로 **복사**를 눌러 링크를 상대방에게 보내고, **완료**를 눌러 대화 상자를 닫습니다. 대화 상자를 닫으면 패널은 이 링크를 다시 표시하지 않습니다.

   ![공유 대화 상자, 이름 항목이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_21_share_dialog.webp "이름 입력")
   ![작성을 마친 공유 대화 상자, 링크 생성 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_22_share_generate.webp "링크 생성 누르기")
   ![링크와 QR 코드가 표시된 공유 대화 상자, 링크 행이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_23_share_link.webp "복사 누르기")

대화 상자의 노란색 알림에 표시되는 계정은 hermeswebui입니다. 이 계정은 Hermes WebUI가 컨테이너 안에서 쓰는 계정입니다. 상대방은 링크를 열면 로그인하지 않고 위와 같은 페이지를 봅니다.

## 주의 사항

사용하는 사람은 모두 대화, 기억, 작업 공간을 함께 씁니다. 상대방은 내 대화를 볼 수 있으며, 상대방이 쓰는 AI 할당량도 내 할당량입니다.

Hermes 페이지 안에서 만든 공유 링크는 로그인한 적이 있는 브라우저에서만 열립니다.

디스크는 이미지가 약 3.2 GB, 캐시가 약 2.4 GB를 차지합니다. Windows와 macOS에서는 모든 컨테이너 앱이 가상 머신 하나의 메모리를 함께 씁니다. 이 앱에는 1 GiB가 필요합니다.

컨테이너가 중지되면 Hermes WebUI도 **중지됨**으로 표시됩니다. 컨테이너가 다시 시작되면 Hermes WebUI도 다시 실행됩니다.

## 설정

**구성** 버튼은 없으며, 탭에는 상태, 로그, 작업 버튼만 있습니다. 모델은 Hermes 페이지에서 바꿉니다.

기본 계정의 **Hermes WebUI** 행을 끄면 Hermes WebUI는 AI 게이트웨이를 더 이상 쓰지 않습니다. 페이지에서 저장한 기본 모델과 다른 설정은 남습니다. 이 행을 다시 켜면 다시 AI 게이트웨이를 씁니다.

Hermes 페이지는 기본으로 어두운 테마입니다. 밝은 테마로 바꾸려면 페이지 왼쪽 아래의 톱니바퀴를 누릅니다. **Appearance**의 **Theme**에서 **Light**를 선택합니다.

![Appearance 페이지, Theme의 Light가 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_25_theme.webp)

버전은 고정되어 있습니다. **다른 버전 설치…** 대화 상자에는 선택할 수 없는 버전 하나만 있습니다. 두 이미지는 테스트를 마친 한 쌍이며, Neutrino 허브의 새 버전과 함께 업데이트됩니다.

## 제거

**Hermes WebUI** 탭에서 **제거**를 누릅니다. 대화 상자의 빨간 글씨는 대화, 설정, 작업 공간의 파일이 모두 삭제되며 복구할 수 없다고 알립니다. 남겨 둘 내용은 먼저 복사해 둡니다. 그런 다음 확인하고 빨간색 **제거**를 누릅니다.

![Hermes WebUI 탭, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_hermes_webui_50_uninstall.webp "제거 누르기")
![제거 대화 상자, 데이터가 삭제된다는 빨간 글씨가 표시됨](/guide/en/deploy_hermes_webui_51_uninstall_dialog.webp "확인")

Hermes WebUI를 제거해도 컨테이너는 제거되지 않습니다.

Hermes WebUI가 시작되지 않으면 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.
