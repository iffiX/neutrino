---
title: "Ayakaleaf 원클릭 배포"
description: "Neutrino 허브는 Ayakaleaf를 원클릭으로 배포합니다. Windows, macOS, Linux에 설치할 수 있습니다. 휴대폰과 노트북에서 언제든 열고, 링크 하나로 다른 사람과 함께 LaTeX 논문을 씁니다."
---

# Ayakaleaf

Ayakaleaf는 LaTeX 논문을 쓰는 웹 편집기입니다. 다른 사람과 함께 쓸 수 있으며, 논문은 내 컴퓨터에 저장됩니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Ayakaleaf는 [컨테이너](/ko/deploy/containers)에서 실행되며, 머신마다 인스턴스는 하나만 실행됩니다. 인터페이스는 영어이며 Overleaf와 비슷합니다.

## 지원 시스템

| 운영 체제 | 아키텍처            | 지원을 시작한 Neutrino 허브 버전 |
| --------- | ------------------- | -------------------------------- |
| Linux     | amd64, arm64        | 0.6.0                            |
| Windows   | amd64               | 0.6.0                            |
| macOS     | Apple 실리콘, Intel | 0.6.0                            |

## 설치

1. 브라우저에서 패널을 열고 로그인합니다. 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **Ayakaleaf** 카드를 선택합니다. 카드에는 **필요: 컨테이너**가 표시됩니다. 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, Ayakaleaf 카드가 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_02_catalog.webp "Ayakaleaf 선택")
   ![Ayakaleaf 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **Ayakaleaf** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누릅니다. 컨테이너가 아직 설치되지 않았으면 먼저 확인 대화 상자가 표시됩니다. **예**를 누르면 두 모듈을 함께 설치합니다. 그림에서는 컨테이너가 이미 설치되어 있어 확인 대화 상자가 표시되지 않았습니다.

   ![모듈 목록, Ayakaleaf 행이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_04_tab.webp "Ayakaleaf 선택")
   ![설치 안 됨 상태의 Ayakaleaf 탭, 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_05_install.webp "설치 누르기")

1. Windows와 macOS에서 처음 설치할 때는 이어서 **실행 설정**이 표시됩니다. **CPU 수**, **메모리(GiB)**, **디스크 한도(GiB)** 값을 확인하고 **설치**를 누릅니다. 자세한 단계는 [컨테이너가 필요한 앱](/ko/deploy/on_a_machine#컨테이너가-필요한-앱)을 참조하십시오. Linux에는 이 대화 상자가 없습니다.

   ![실행 설정 대화 상자, 설치 버튼이 빨간색으로 표시됨](/guide/en/containers_run_settings.webp)

1. Windows에서 다시 시작이 필요하면 탭에 알림과 **지금 다시 시작** 버튼이 표시됩니다. **지금 다시 시작**을 누릅니다. 컴퓨터가 다시 시작된 뒤 설치가 자동으로 이어집니다.

   ![Windows를 다시 시작해야 한다고 표시된 Ayakaleaf 탭, 지금 다시 시작 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_10_reboot.webp)

1. 탭에 각 단계가 나열됩니다. 이미지 세 개를 가져오므로 몇 분이 걸립니다. 중단하려면 **취소**를 누릅니다. 탭이 **설치됨**으로 바뀌면 **시작**을 누릅니다.

   ![설치 중 상태의 탭, 아래에 각 단계가 나열됨](/guide/en/deploy_ayakaleaf_06_installing.webp "설치 중")
   ![설치됨 상태의 탭, 시작 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_07_installed.webp "시작 누르기")

1. 첫 시작에서는 데이터베이스를 초기화하고, 관리자를 만들고, 중국어 TeX 패키지를 설치합니다. 몇 분에서 십여 분이 걸립니다. 이 동안 페이지를 닫아도 시작은 계속됩니다. 중단하려면 **취소**를 누릅니다. 탭이 **실행 중**으로 바뀌면 설치가 끝납니다.

   ![앱 시작을 기다리는 단계를 실행 중인 탭, 취소 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_08_first_start.webp "처음 시작")
   ![실행 중 상태의 탭](/guide/en/deploy_ayakaleaf_09_running.webp "실행 중")

## 사용

시작하기 전에 휴대폰이나 컴퓨터를 허브에 참가시킵니다. [허브 참가](/ko/access/join)를 참조하십시오.

1. 클라이언트를 열고 **앱** 페이지로 이동해 **Ayakaleaf** 행을 찾습니다. **사용**을 누르면 버튼이 **구성**, **열기**, **중지**로 바뀝니다. **열기**를 누릅니다.

   ![클라이언트의 앱 페이지, 사용 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_40_client_use.webp "사용 누르기")
   ![행에 로컬 주소가 생기고 열기 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_41_client_open.webp "열기 누르기")

1. 브라우저에 프로젝트 목록이 열립니다. 비밀번호를 입력하지 않고 바로 관리자로 들어갑니다. **Create a new project**를 누른 다음 **Blank project**를 선택해 빈 프로젝트를 만듭니다.

   ![프로젝트 목록, Create a new project가 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_30_projects.webp "Create a new project 누르기")
   ![메뉴가 펼쳐지고 Blank project가 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_31_new_menu.webp "Blank project 선택")

1. 프로젝트 이름을 입력하고 **Create**를 누릅니다. 편집기가 열리면 왼쪽은 소스, 오른쪽은 PDF입니다. 중국어로 쓰려면 컴파일러를 바꿉니다. 왼쪽 아래의 톱니바퀴를 누르고, **Compiler**에서 **pdfLaTeX** 대신 **XeLaTeX**을 선택합니다. Esc를 눌러 닫습니다. 중국어 패키지는 첫 시작에서 이미 설치되었으므로, 문서 첫머리에 `\documentclass{ctexart}`를 씁니다.

   ![새 프로젝트 대화 상자, Create 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_32_new_name.webp "Create 누르기")
   ![설정 대화 상자, Compiler 항목이 빨간색으로 표시되고 XeLaTeX이 선택됨](/guide/en/deploy_ayakaleaf_33_compiler.webp "XeLaTeX 선택")

1. 다 쓰면 오른쪽 위의 **Recompile**을 누릅니다. 컴파일된 PDF가 오른쪽에 표시됩니다.

   ![편집기, Recompile 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_34_editor.webp "Recompile 누르기")
   ![왼쪽은 소스, 오른쪽은 컴파일된 중국어 PDF](/guide/en/deploy_ayakaleaf_35_pdf.webp "컴파일된 PDF")

사용을 마치면 클라이언트로 돌아가 **중지**를 누릅니다. 휴대폰에서도 같습니다. **앱** 페이지에서 **사용**을 누른 다음 **열기**를 누릅니다.

## 공유

Ayakaleaf는 [앱 공유](/ko/share/web_share)로 링크를 만들 수 있습니다. 링크마다 전용 게스트 계정이 있습니다. 상대방은 가입하거나 비밀번호를 입력하지 않습니다.

1. 패널 왼쪽 사이드바에서 **서비스**를 선택합니다. **Ayakaleaf** 행에서 **공유**를 누릅니다.

   ![서비스 페이지, Ayakaleaf 행의 공유 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_20_services_share.webp)

1. 대화 상자가 열리면 **이름**에 알아보기 쉬운 이름을 입력합니다. 상대방에게는 이 이름이 보이지 않습니다. **유효 기간**은 기본값이 7일이며 다른 값을 선택할 수 있습니다. **링크 생성**을 누릅니다. 바로 **복사**를 눌러 링크를 상대방에게 보냅니다. 대화 상자를 닫으면 패널은 이 링크를 다시 표시하지 않으므로, 아직 닫지 않습니다.

   ![공유 대화 상자, 이름 항목이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_21_share_dialog.webp "이름 입력")
   ![작성을 마친 공유 대화 상자, 링크 생성 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_22_share_generate.webp "링크 생성 누르기")
   ![링크와 QR 코드가 표시된 공유 대화 상자, 링크 행이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_23_share_link.webp "복사 누르기")

대화 상자에는 링크 아래에 `guest-a1b2@share.neutrino` 같은 게스트 주소도 표시됩니다. 그림의 주소는 예시입니다. 이 주소는 상대방을 초대할 때 쓰므로 복사해 둡니다. 그런 다음 **완료**를 눌러 대화 상자를 닫습니다.

공유의 **상태**가 **준비 중**이면 잠시 뒤에 초대합니다.

상대방은 이 게스트 주소로 초대된 프로젝트만 봅니다. 그래서 이 게스트 주소를 프로젝트에 따로 초대합니다.

프로젝트를 열고 오른쪽 위의 **Share**를 누릅니다. **Add email address**에 게스트 주소를 붙여 넣고 **Invite**를 누르면, 아래에 이 주소와 **Editor**가 표시된 행이 추가됩니다. 옆의 **Invite not yet accepted.** 메시지는 그대로 둡니다. 상대방이 링크를 열 때 초대가 자동으로 수락됩니다.

![Share Project 대화 상자, Invite 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_36_share_project.webp "Invite 누르기")
![대화 상자에 게스트 주소 행이 추가됨](/guide/en/deploy_ayakaleaf_37_invited.webp "행 하나 추가")

이제 상대방은 링크를 열면 바로 프로젝트 목록으로 들어갑니다.

![게스트의 브라우저에 프로젝트 목록이 열림](/guide/en/deploy_ayakaleaf_24_visitor.webp)

공유가 취소되거나 만료되면 이 게스트 계정도 삭제되며, 그 계정이 수정한 내용은 프로젝트에 남습니다.

## 주의 사항

컴파일은 모두 같은 컨테이너에서 실행되며, 서로 격리되어 있지 않습니다. 링크는 신뢰하는 사람에게만 보냅니다.

Ayakaleaf는 자원을 많이 씁니다. 유휴 상태에서 메모리 약 1.6 GB, 디스크 약 5.5 GB를 씁니다. Windows와 macOS에서는 가상 머신에 메모리 3 GiB가 필요합니다. 메모리가 부족하면 탭에 권장 값이 표시되며, 실행은 되지만 느려집니다.

버전을 바꾸면 TeX 패키지를 다시 설치해야 하므로 몇 분 더 기다려야 합니다.

Ayakaleaf는 zip 다운로드를 1분에 최대 10번으로 제한합니다. 이를 넘으면 페이지에 오류가 표시됩니다. 페이지를 새로 고치면 다시 동작합니다.

Ayakaleaf의 Git 동기화 기능은 쓸 수 없습니다.

## 설정

Ayakaleaf 탭에는 **구성** 버튼이 없습니다. 버전 외의 다음 설정은 기본값을 그대로 둡니다.

![계정 양식의 기타 앱 항목, Ayakaleaf 행](/guide/en/deploy_ayakaleaf_47_config.webp)

| 설정                              | 위치                                                                      | 역할                                                                                                                                             |
| --------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Ayakaleaf** 행과 그 **모델**    | 기본 계정의 계정 양식, **AI 도구가 허브의 게이트웨이 사용**의 **기타 앱** | 편집기의 AI 도우미가 [AI 게이트웨이](/ko/hub/ai_gateway)를 쓸지 여부와 쓸 모델. 바꾸면 Ayakaleaf가 다시 시작되고, 열려 있는 편집기는 다시 연결됨 |
| **업데이트**, **다른 버전 설치…** | 탭의 상태 아래                                                            | 버전 변경. 단계는 [버전 바꾸기](/ko/deploy/on_a_machine#버전-바꾸기) 참조                                                                        |

**Ayakaleaf** 행은 **설치**를 누른 뒤에 **기타 앱** 아래에 표시됩니다. 이 행을 끄면 Ayakaleaf는 AI 게이트웨이를 더 이상 쓰지 않고 다시 시작됩니다. 이 행에서 선택한 **모델**은 남으며, 다시 켜면 그대로 쓰입니다.

Ayakaleaf는 업그레이드만 할 수 있습니다. 이전 버전은 새 버전이 마이그레이션한 데이터를 읽지 못할 수 있습니다. **다른 버전 설치…** 목록에서 설치된 버전보다 오래된 버전은 회색이며 선택할 수 없습니다.

![버전 목록, 설치된 버전보다 오래된 버전이 회색으로 표시됨](/guide/en/deploy_ayakaleaf_44_version_dialog.webp)

## 제거

**Ayakaleaf** 탭에서 **제거**를 누릅니다. 대화 상자의 빨간 글씨는 논문과 프로젝트가 모두 삭제되며 복구할 수 없다고 알립니다. 남겨 둘 프로젝트는 먼저 Ayakaleaf에서 다운로드합니다. 그런 다음 확인하고 빨간색 **제거**를 누릅니다.

![Ayakaleaf 탭, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_ayakaleaf_50_uninstall.webp "제거 누르기")
![제거 대화 상자, 데이터가 삭제된다는 빨간 글씨가 표시됨](/guide/en/deploy_ayakaleaf_51_uninstall_dialog.webp "확인")

Ayakaleaf를 제거해도 컨테이너는 제거되지 않습니다.

설치나 시작이 어느 단계에서 멈추면 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.
