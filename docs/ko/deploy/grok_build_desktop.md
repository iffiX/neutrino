---
title: "Grok Build 데스크톱 원클릭 배포"
description: "Neutrino 허브는 이전 이름이 Cursor인 xAI의 데스크톱 편집기 Grok Build를 원클릭으로 설치합니다. Windows, macOS, Linux를 지원하며, 계정마다 앱 메뉴에서 열 수 있습니다."
---

# Grok Build 데스크톱

Grok Build 데스크톱은 xAI의 데스크톱 코드 편집기이며, 이전 이름은 Cursor입니다. Neutrino 허브는 머신 전체에 Grok Build 데스크톱을 하나 설치하며, 이 머신의 모든 계정에서 앱 메뉴로 열 수 있습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

Grok Build 데스크톱은 일반 프로그램이므로 시작과 중지가 없으며, 열 때만 실행됩니다. 출처는 외부 소스입니다. xAI가 설치 파일의 체크섬을 공개하지 않으므로, 탭에 **체크섬 없음** 표시가 붙습니다. [앱 분류](/ko/deploy/app_kinds#체크섬-없음)를 참조하십시오.

Grok Build 데스크톱은 xAI의 독점 소프트웨어이며, xAI의 약관에 따라 사용합니다. 명령줄용 Grok Build는 별도 모듈입니다. [Grok Build](/ko/deploy/grok_build)를 참조하십시오.

## 지원 시스템

| 운영 체제     | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| ------------- | ------------------- | -------------------------------- |
| Linux         | amd64, arm64        | 0.7.8                            |
| Windows       | amd64, arm64        | 0.7.8                            |
| macOS 12 이상 | Apple 실리콘, Intel | 0.7.8                            |

Grok Build 데스크톱은 데스크톱이 있는 머신에만 설치할 수 있습니다. 데스크톱이 없는 Linux 서버에서는 카드가 회색입니다.

## 설치

1. 브라우저에서 패널을 열고 로그인합니다. 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **Grok Build 데스크톱** 카드를 선택하고, 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_desktop_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, Grok Build 데스크톱 카드가 빨간색으로 표시됨](/guide/en/deploy_grok_build_desktop_02_catalog.webp "Grok Build 데스크톱 선택")
   ![Grok Build 데스크톱 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_desktop_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **Grok Build 데스크톱** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누르면 탭에 각 단계가 표시됩니다.

   ![모듈 목록, Grok Build 데스크톱 행이 빨간색으로 표시됨](/guide/en/deploy_grok_build_desktop_04_tab.webp "Grok Build 데스크톱 선택")
   ![Grok Build 데스크톱 탭이 설치 안 됨을 표시하고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_desktop_05_install.webp "설치 누르기")
   ![탭이 설치 중을 표시하고 아래에 각 단계가 나열됨](/guide/en/deploy_grok_build_desktop_06_installing.webp "설치 중")

1. 에이전트가 xAI에서 설치 파일을 다운로드합니다. Linux에서는 AppImage, macOS에서는 디스크 이미지, Windows에서는 설치 프로그램입니다. Windows에서는 설치 프로그램이 `C:\Program Files\cursor\`에 자동으로 설치합니다. 설치 파일은 수백 MB이며, 보통 몇 분 안에 끝납니다.

   탭에 **사용 가능**이 표시되면 설치가 끝납니다. Grok Build 데스크톱은 일반 프로그램이므로 탭에 **시작**과 **중지**가 없습니다.

   ![탭이 사용 가능을 표시함](/guide/en/deploy_grok_build_desktop_07_installed.webp)

Windows에 컴퓨터 전체용 Grok Build가 이미 설치되어 있으면 모듈은 자체 사본을 설치하지 않고 그 Grok Build를 사용합니다. 이때 버전은 직접 설치한 버전으로 고정되며, 자동 업데이트도 이 사본을 건너뜁니다. 모듈을 제거해도 이 사본은 남습니다. 한 계정에만 설치한 Grok Build는 그대로 두며, 모듈은 그 옆에 자체 사본을 설치합니다.

## 사용

Grok Build 데스크톱은 이 머신에 설치됩니다. 그 컴퓨터 앞에서 열며, 자리에 없을 때는 [원격 데스크톱](/ko/deploy/remote_desktop)으로 엽니다. Linux에서는 앱 메뉴, Windows에서는 시작 메뉴에서 **Grok Build**를 찾습니다. macOS에서는 **응용 프로그램** 폴더에서 **Grok Build**를 엽니다.

![Linux 앱 메뉴, Grok Build가 빨간색으로 표시됨](/guide/en/deploy_grok_build_desktop_45_desktop_menu.webp "앱 메뉴에서 Grok Build 찾기")
![Grok Build 데스크톱 창](/guide/en/deploy_grok_build_desktop_46_desktop_window.webp "Grok Build 데스크톱")

처음 열면 창의 안내에 따라 xAI 계정으로 로그인합니다. Grok Build 데스크톱은 Neutrino 허브의 AI 게이트웨이를 거치지 않으며, 그 안에서 로그인한 계정을 사용합니다. 각 계정의 설정과 확장은 그 계정의 `~/.cursor`에 저장됩니다.

## 공유

Grok Build 데스크톱에는 웹 페이지가 없으므로 [앱 공유](/ko/share/web_share)로 링크를 만들 수 없습니다. 브라우저에서 코드를 작성하고 공유하려면 [VSCodium](/ko/deploy/vs_codium)이나 [OpenIDEA](/ko/deploy/openidea)를 설치합니다.

## 주의 사항

Grok Build 데스크톱에는 자체 업데이트 프로그램이 있으며, Neutrino 허브는 이를 끄지 않습니다. 패널에 나열된 버전으로 바꾸려면 **다른 버전 설치…** 버튼을 누릅니다.

## 설정

Grok Build 데스크톱에는 구성할 계정과 옵션이 없습니다.

| 설정                              | 위치           | 역할                                                                                      |
| --------------------------------- | -------------- | ----------------------------------------------------------------------------------------- |
| **업데이트**, **다른 버전 설치…** | 탭의 상태 아래 | 버전을 바꿉니다. 단계는 [버전 바꾸기](/ko/deploy/on_a_machine#버전-바꾸기)를 참조하십시오 |

## 제거

**Grok Build 데스크톱** 탭에서 **제거**를 누르고, 대화 상자에서 확인합니다. 대화 상자에 각 계정의 `~/.cursor`에 있는 설정과 확장이 남고, 프로젝트도 남는다고 표시됩니다.

![Grok Build 데스크톱 제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_grok_build_desktop_14_uninstall_dialog.webp)

제거하면 바로 가기와 모듈의 프로그램 디렉터리가 삭제됩니다. Windows에서는 에이전트가 Grok Build에 포함된 제거 프로그램도 실행합니다.

오류가 나타나면 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.
