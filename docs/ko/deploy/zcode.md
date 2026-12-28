---
title: "ZCode 원클릭 배포"
description: "Neutrino 허브는 Zhipu Z.ai의 데스크톱 AI 코딩 에이전트 ZCode를 원클릭으로 설치합니다. Windows, macOS, Linux에서 모든 계정이 열 수 있으며, 모델은 허브의 AI 게이트웨이를 거칩니다."
---

# ZCode

ZCode는 Zhipu Z.ai가 배포하는 데스크톱 AI 코딩 에이전트입니다. ZCode 창에서 AI와 대화하며 코드를 읽고 쓰고 명령을 실행하게 합니다. Neutrino 허브는 머신 전체에 ZCode를 하나 설치하며, 이 머신의 모든 계정이 앱 메뉴에서 ZCode를 열 수 있습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.8" />

ZCode는 일반 프로그램이므로 시작과 중지가 없으며, 열 때만 실행됩니다. 출처는 외부 소스이며, 설치 파일은 Z.ai의 다운로드 서버에서 받습니다. [앱 분류](/ko/deploy/app_kinds)를 참조하십시오. ZCode는 Z.ai의 독점 소프트웨어이며, Z.ai의 약관에 따라 사용합니다.

## 지원 시스템

| 운영 체제     | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| ------------- | ------------------- | -------------------------------- |
| Linux         | amd64, arm64        | 0.7.8                            |
| Windows       | amd64, arm64        | 0.7.8                            |
| macOS 13 이상 | Apple 실리콘, Intel | 0.7.8                            |

ZCode는 데스크톱이 있는 머신에만 설치할 수 있습니다. 데스크톱이 없는 Linux 서버에서는 ZCode 카드가 회색입니다.

## 설치

1. 브라우저에서 패널을 열고 로그인합니다. 왼쪽 사이드바의 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **ZCode** 카드를 선택하고, 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_zcode_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, ZCode 카드가 빨간색으로 표시됨](/guide/en/deploy_zcode_02_catalog.webp "ZCode 선택")
   ![ZCode 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_zcode_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **ZCode** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누르면 탭에 각 단계가 표시됩니다.

   ![모듈 목록, ZCode 행이 빨간색으로 표시됨](/guide/en/deploy_zcode_04_tab.webp "ZCode 선택")
   ![ZCode 탭이 설치 안 됨을 표시하고 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_zcode_05_install.webp "설치 누르기")
   ![탭이 설치 중을 표시하고 아래에 각 단계가 나열됨](/guide/en/deploy_zcode_06_installing.webp "설치 중")

1. 에이전트가 Z.ai에서 설치 파일을 다운로드합니다. Linux에서는 AppImage, macOS에서는 디스크 이미지, Windows에서는 설치 프로그램입니다. 에이전트는 그 안에서 프로그램만 꺼내 모듈의 프로그램 디렉터리에 복사합니다. 설치 프로그램 자체는 실행하지 않습니다. 탭에 **사용 가능**이 표시되면 설치가 끝납니다. ZCode는 일반 프로그램이므로 탭에 **시작**과 **중지**가 없습니다.

   ![탭이 사용 가능을 표시함](/guide/en/deploy_zcode_07_installed.webp)

## 사용

ZCode는 이 머신에 설치됩니다. 그 컴퓨터 앞에서 열며, 자리에 없을 때는 [원격 데스크톱](/ko/deploy/remote_desktop)으로 엽니다. Linux에서는 앱 메뉴에서 **ZCode**를 찾습니다. Windows에서는 시작 메뉴에서 **ZCode**를 찾습니다. macOS에서는 **응용 프로그램** 폴더에서 **ZCode**를 엽니다.

![Linux 앱 메뉴, ZCode가 빨간색으로 표시됨](/guide/en/deploy_zcode_45_desktop_menu.webp "앱 메뉴에서 ZCode 찾기")
![ZCode 창](/guide/en/deploy_zcode_46_desktop_window.webp "ZCode")

ZCode가 허브의 모델을 쓰게 하려면 패널의 **사용 가능한 계정**에서 이 계정의 양식을 엽니다. **AI 도구가 허브의 게이트웨이 사용**에서 **ZCode** 행을 켜고 **저장**을 누릅니다. 그러면 이 계정이 여는 ZCode는 [AI 게이트웨이](/ko/hub/ai_gateway)의 모델을 사용합니다. ZCode에 키를 따로 입력하지 않습니다.

![계정 양식, AI 도구가 허브의 게이트웨이 사용의 ZCode 행이 빨간색으로 표시됨](/guide/en/deploy_zcode_47_gateway.webp "ZCode 행 켜기")

각 계정의 설정과 세션은 그 계정의 `~/.zcode`에 저장됩니다.

## 공유

ZCode에는 웹 페이지가 없으므로 [앱 공유](/ko/share/web_share)로 링크를 만들 수 없습니다. 브라우저에서 AI 코딩 에이전트를 쓰고 공유하려면 [OpenIDEA](/ko/deploy/openidea), [CloudCLI](/ko/deploy/cloudcli), [Codeg](/ko/deploy/codeg) 중 하나를 설치합니다.

## 주의 사항

ZCode는 이 계정으로 명령을 실행하고 파일을 읽고 쓸 수 있습니다. 터미널에서 직접 작업하는 것과 같습니다.

ZCode에는 자체 업데이트 프로그램이 있으며, Neutrino 허브는 이를 끄지 않습니다. 패널에 나열된 버전으로 바꾸려면 **다른 버전 설치…** 버튼을 누릅니다.

## 설정

ZCode 탭에는 구성할 계정과 옵션이 없습니다. 아래 두 항목은 다른 곳에서 설정합니다.

| 설정                                 | 위치                             | 역할                                                                                      |
| ------------------------------------ | -------------------------------- | ----------------------------------------------------------------------------------------- |
| **업데이트**, **다른 버전 설치…**    | 탭의 상태 아래                   | 버전을 바꿉니다. 단계는 [버전 바꾸기](/ko/deploy/on_a_machine#버전-바꾸기)를 참조하십시오 |
| **AI 도구가 허브의 게이트웨이 사용** | **사용 가능한 계정**의 계정 양식 | **ZCode** 행을 켜면 이 계정의 ZCode가 [AI 게이트웨이](/ko/hub/ai_gateway)를 사용합니다    |

## 제거

**ZCode** 탭에서 **제거**를 누르고, 대화 상자에서 확인합니다. 대화 상자에 각 계정의 `~/.zcode`에 있는 설정과 세션이 남는다고 표시됩니다.

![ZCode 제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_zcode_14_uninstall_dialog.webp)

제거하면 바로 가기와 모듈의 프로그램 디렉터리가 삭제됩니다.

오류가 나타나면 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.
