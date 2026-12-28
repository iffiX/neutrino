---
title: "ComfyUI 원클릭 배포"
description: "Neutrino 허브는 ComfyUI를 원클릭으로 배포합니다. Windows, Linux, Apple 실리콘 Mac에 설치할 수 있습니다. 노드 워크플로로 이미지와 동영상을 만들고, AI 도구에서도 호출할 수 있습니다."
---

# ComfyUI

ComfyUI는 노드 워크플로로 이미지와 동영상을 만드는 프로그램입니다. 모델, 프롬프트, 샘플링 같은 노드를 이어 그래프 하나를 만듭니다. ComfyUI는 이 그래프를 따라 한 단계씩 결과를 계산합니다. Neutrino 허브가 머신 한 대에 설치한 ComfyUI는 클라이언트를 거쳐 브라우저에서 사용합니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.3" />

머신마다 ComfyUI는 하나만 실행되며, 자체 서비스 계정으로 실행됩니다. 모델과 출력은 이 머신의 기본 계정만 읽고 씁니다. ComfyUI를 호출하는 AI 도구도 기본 계정의 도구뿐입니다. 따라서 계정을 선택하지 않으며, 다른 계정을 사용 설정할 수도 없습니다.

Intel 칩 Mac에는 설치할 수 없으며, 모듈 추가 대화 상자에서 이 카드는 회색입니다. 출처는 외부 소스이고 종류는 시스템 서비스입니다. [앱 분류](/ko/deploy/app_kinds)를 참조하십시오. ComfyUI는 GPL-3.0 라이선스로 배포됩니다.

## 지원 시스템

| 운영 체제     | 아키텍처     | 지원을 시작한 Neutrino 허브 버전 |
| ------------- | ------------ | -------------------------------- |
| Linux         | amd64, arm64 | 0.6.3                            |
| Windows       | amd64        | 0.6.3                            |
| macOS 14 이상 | Apple 실리콘 | 0.6.3                            |

## 설치

1. 브라우저에서 패널을 열고 로그인합니다. 왼쪽 사이드바 아래쪽에서 설치할 머신을 선택합니다.
1. **모듈 구성** 영역에서 **+ 모듈 추가**를 누릅니다. 대화 상자에서 **ComfyUI** 카드를 선택합니다. 카드가 강조 표시되면 **닫기**를 누릅니다.

   ![모듈 목록, 모듈 추가 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_01_add_module.webp "+ 모듈 추가 누르기")
   ![모듈 추가 대화 상자, ComfyUI 카드가 빨간색으로 표시됨](/guide/en/deploy_comfyui_02_catalog.webp "ComfyUI 선택")
   ![ComfyUI 카드가 강조 표시되고 닫기 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_03_catalog_ticked.webp "닫기 누르기")

1. 대화 상자가 닫히면 왼쪽 목록에서 **ComfyUI** 행을 선택합니다. 오른쪽에 탭이 표시됩니다. **설치**를 누릅니다.

   ![모듈 목록, ComfyUI 행이 빨간색으로 표시됨](/guide/en/deploy_comfyui_04_tab.webp "ComfyUI 선택")
   ![설치 안 됨 상태의 ComfyUI 탭, 설치 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_05_install.webp "설치 누르기")

1. 탭에 각 단계가 나열됩니다. 단계는 Python, uv, ComfyUI, comfy-mcp 설치, 설치 결과 확인, 계정 neutrino_comfyui 설정, 마지막으로 ComfyUI의 Python 패키지 설치입니다.

   마지막 단계에서 PyTorch를 다운로드합니다. 크기는 ComfyUI가 실행되는 하드웨어에 따라 약 1~7.5 GB입니다. [설정](#설정)을 참조하십시오.

   Linux에서 CPU를 선택하면 전체 설치에 1~2분이 걸립니다. 탭이 **설치됨**으로 바뀌면 **시작**을 누릅니다.

   ![설치 중 상태의 탭, 아래에 각 단계가 나열됨](/guide/en/deploy_comfyui_06_installing.webp "설치 중")
   ![설치됨 상태의 탭, 시작 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_07_installed.webp "시작 누르기")

1. 탭에 먼저 **시작 중**이 표시됩니다. 첫 시작은 이후보다 느립니다. Linux에서는 1분이 안 걸리고, Windows에서는 약 2분이 걸립니다. 탭이 **실행 중**으로 바뀌면 설치가 끝납니다.

   ![실행 중 상태의 탭](/guide/en/deploy_comfyui_17_running.webp)

설치할 때 허브가 이 머신의 그래픽 카드에 맞춰 **실행 장치**를 선택합니다. NVIDIA 그래픽 카드가 있으면 NVIDIA, Linux에서 AMD 그래픽 카드가 있으면 AMD를 선택합니다. Intel Arc 그래픽 카드가 있으면 Intel Arc, 모두 없으면 CPU를 선택합니다.

Mac에는 이 옵션이 없으며, ComfyUI는 Apple 실리콘용으로 배포된 PyTorch를 씁니다. 설치에 실패하면 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.

## 사용

### 클라이언트에서 열기

시작하기 전에 휴대폰이나 컴퓨터를 허브에 참가시킵니다. [허브 참가](/ko/access/join)를 참조하십시오.

클라이언트를 열고 **앱** 페이지로 이동해 **ComfyUI** 행을 찾습니다. **사용**을 누르면 버튼이 **구성**, **열기**, **중지**로 바뀝니다. **열기**를 누릅니다.

![클라이언트의 앱 페이지, ComfyUI 행의 사용 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_40_client_use.webp "사용 누르기")
![행에 로컬 주소가 생기고 열기 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_41_client_open.webp "열기 누르기")

브라우저에 ComfyUI 페이지가 열립니다. 비밀번호는 입력하지 않습니다.

![브라우저의 ComfyUI](/guide/en/deploy_comfyui_16_visitor.webp)

새로 설치한 ComfyUI에는 모델이 없습니다. 워크플로의 모델 노드는 **모델 폴더**에서 모델을 읽습니다. 이 폴더의 경로는 패널의 **설정**에 표시됩니다.

다운로드한 모델 파일은 이 폴더의 하위 폴더에 넣습니다. 예를 들어 전체 모델은 `checkpoints`에 넣습니다.

파일은 이동하지 않고 복사해서 넣습니다. 홈 디렉터리에서 이동한 파일은 원래 권한이 남아 ComfyUI가 읽지 못합니다. 이미 이동했다면 패널의 **ComfyUI** 탭에서 **중지**를 누른 다음 **시작**을 누릅니다. 에이전트가 이 파일들의 권한을 다시 설정합니다.

기본 계정은 **모델 폴더**와, 같은 데이터 디렉터리의 `input`, `output` 폴더를 읽고 씁니다. ComfyUI가 만든 이미지와 동영상은 `output`에 저장됩니다.

### 사용자 지정 노드 설치

사용자 지정 노드는 다른 사람이 작성한 노드이며, ComfyUI가 그 코드를 실행합니다. 사용자 지정 노드는 ComfyUI 페이지에서 ComfyUI-Manager로 설치합니다. 기본 계정은 `custom_nodes` 폴더에 파일을 직접 넣을 수 없습니다.

ComfyUI가 시작될 때마다 ComfyUI-Manager가 인터넷에서 전체 노드 목록을 읽으며, 몇 분이 걸립니다. 다 읽기 전에 노드를 설치하면 is not a CNR node 메시지가 표시됩니다. 이때는 몇 분 뒤 다시 설치합니다.

### AI 도구에서 ComfyUI 호출

기본 계정에 [Claude Code](/ko/deploy/claude_code), [Codex](/ko/deploy/codex), [OpenCode](/ko/deploy/opencode) 중 하나라도 설치되어 있으면, Neutrino 허브가 각 도구에 `comfyui` MCP 서버를 추가합니다. 이 서버가 comfy-mcp입니다. 이 계정의 터미널에서 도구를 열고 ComfyUI 작업을 바로 요청합니다. ComfyUI가 실행되는 하드웨어 확인, 모델 검색과 다운로드, 워크플로 실행, 생성된 이미지 가져오기를 요청할 수 있습니다.

![Claude Code가 comfyui로 시스템 정보를 읽어 옴](/guide/en/deploy_comfyui_60_claude_mcp.webp)

도구가 다운로드한 모델은 **모델 폴더**에 바로 들어가며, ComfyUI를 다시 시작하지 않아도 쓸 수 있습니다. 각 AI 도구가 쓰는 모델은 기본 계정의 **AI 도구가 허브의 게이트웨이 사용**에서 그 도구의 행에서 확인합니다. [허브에 참가한 머신](/ko/hub/ai_gateway#허브에-참가한-머신)을 참조하십시오.

comfy-mcp는 사용자 지정 노드를 설치하지 못하고, ComfyUI를 시작하거나 중지하지도 못합니다. 이 두 작업은 각각 ComfyUI 페이지와 패널에서 합니다. 다른 계정의 도구에는 이 MCP 서버가 없습니다.

## 공유

ComfyUI는 [앱 공유](/ko/share/web_share)로 링크를 만들 수 있습니다. 상대방은 브라우저로 바로 엽니다.

1. 패널 왼쪽 사이드바에서 **서비스**를 선택합니다. **ComfyUI** 행에서 **공유**를 누릅니다.

   ![서비스 페이지, ComfyUI 행의 공유 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_12_services_share.webp)

1. 대화 상자가 열리면 **이름**에 알아보기 쉬운 이름을 입력합니다. 상대방에게는 이 이름이 보이지 않습니다. 아래의 노란색 안내에는 상대방이 쓰는 계정이 neutrino_comfyui로 표시됩니다. 이 계정은 ComfyUI를 실행하는 계정입니다.

   **유효 기간**은 기본값이 7일이며, 다른 값을 선택할 수 있습니다. **링크 생성**을 누릅니다. 바로 **복사**를 눌러 링크를 상대방에게 보내고, **완료**를 눌러 대화 상자를 닫습니다. 대화 상자를 닫으면 패널은 이 링크를 다시 표시하지 않습니다.

   ![공유 대화 상자, 이름 항목이 빨간색으로 표시됨](/guide/en/deploy_comfyui_13_share_dialog.webp "이름 입력")
   ![작성을 마친 공유 대화 상자, 링크 생성 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_14_share_generate.webp "링크 생성 누르기")
   ![링크와 QR 코드가 표시된 공유 대화 상자, 링크 행이 빨간색으로 표시됨](/guide/en/deploy_comfyui_15_share_link.webp "복사 누르기")

상대방은 링크를 열면 로그인하지 않고 링크를 보낸 사람과 같은 작업 공간을 씁니다. 입력, 출력, 대기열, 기록을 볼 수 있고 워크플로를 실행할 수 있습니다. ComfyUI-Manager로 사용자 지정 노드도 설치할 수 있습니다.

## 주의 사항

ComfyUI에는 로그인이 없습니다. 이 머신의 모든 계정의 프로그램이 ComfyUI에 연결할 수 있습니다. 이 프로그램들은 워크플로를 실행하고, 파일을 업로드하고, ComfyUI-Manager로 사용자 지정 노드를 설치할 수 있습니다.

사용자 지정 노드의 코드는 ComfyUI를 실행하는 계정으로 실행됩니다. 노드가 설치하는 Python 패키지는 버전이 고정되어 있지 않습니다. 그래서 PyTorch를 포함한 ComfyUI의 원래 패키지를 바꿀 수 있습니다. 신뢰하는 노드만 설치합니다.

모델과 생성된 파일은 모두 데이터 디렉터리에 저장됩니다. 모델 하나는 보통 몇 GB이므로, 넣기 전에 디스크 공간을 확인합니다.

## 설정

다음 설정은 기본값을 그대로 둡니다. **ComfyUI** 탭에서 **구성**을 누르면 아래에 **설정** 영역이 표시됩니다.

| 설정                    | 역할                                                                                                                                                           |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **실행 장치**           | ComfyUI가 쓰는 하드웨어. **NVIDIA 그래픽 카드(CUDA)**, **AMD 그래픽 카드(ROCm)**, **Intel Arc 그래픽 카드(XPU)**, **CPU** 중에서 선택. Mac에서는 표시되지 않음 |
| **유휴 후 언로드 시간** | 마지막 작업이 끝나고 모델을 메모리에서 내릴 때까지의 시간. **5분**, **30분**, **1시간**, **4시간**, **안 함** 중에서 선택하며, 기본값은 30분                   |
| **모델 폴더**           | 모델이 있는 폴더. 보기만 가능                                                                                                                                  |

바꾼 다음 **설정 적용**을 누릅니다. 새 유휴 시간은 바로 적용되며, ComfyUI는 다시 시작되지 않습니다. **실행 장치**를 바꾸면 허브가 맞는 PyTorch를 다운로드합니다. 다운로드하는 동안 ComfyUI는 중지되고, 다운로드가 끝나면 다시 시작됩니다.

![설정 영역, 실행 장치 항목이 빨간색으로 표시됨](/guide/en/deploy_comfyui_30_settings.webp "설정 영역")
![실행 장치를 바꾼 상태, 설정 적용 버튼이 빨간색으로 표시되고 위에 다운로드 알림이 표시됨](/guide/en/deploy_comfyui_31_settings_apply.webp "설정 적용 누르기")

하드웨어마다 맞는 PyTorch가 하나씩 있습니다. 선택할 수 있는 항목은 운영 체제에 따라 다릅니다.

| **실행 장치**                  | 지원 운영 체제           | 다운로드 크기                        |
| ------------------------------ | ------------------------ | ------------------------------------ |
| **NVIDIA 그래픽 카드(CUDA)**   | Linux, Windows           | Linux에서 약 4 GB, Windows에서 3 GB  |
| **AMD 그래픽 카드(ROCm)**      | Linux amd64              | 7.5 GB                               |
| **Intel Arc 그래픽 카드(XPU)** | Linux amd64, Windows     | Linux에서 3.4 GB, Windows에서 2.3 GB |
| **CPU**                        | Linux, Windows           | 약 1 GB                              |
| 표시 안 됨                     | macOS, Apple 실리콘 사용 | 0.9 GB                               |

ComfyUI의 데이터 디렉터리와 ComfyUI를 실행하는 계정은 다음과 같습니다. **모델 폴더**는 데이터 디렉터리 안의 `data/models`입니다.

| 운영 체제 | 데이터 디렉터리                                                   | ComfyUI를 실행하는 계정 |
| --------- | ----------------------------------------------------------------- | ----------------------- |
| Linux     | `/var/lib/neutrino/agent/comfyui_data/`                           | `neutrino_comfyui`      |
| macOS     | `/Library/Application Support/Neutrino/agent/state/comfyui_data/` | `neutrino_comfyui`      |
| Windows   | `%ProgramData%\Neutrino\agent\state\comfyui_data\`                | LOCAL SERVICE           |

## 제거

**ComfyUI** 탭에서 **제거**를 누릅니다. 대화 상자에 모델, 입력, 출력, 사용자 지정 노드가 모두 데이터 디렉터리에 남는다고 표시됩니다. 확인한 다음 **제거**를 누릅니다.

![ComfyUI 탭, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_50_uninstall.webp "제거 누르기")
![제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_comfyui_51_uninstall_dialog.webp "확인")

제거하면 ComfyUI의 Python 환경과 캐시가 삭제되고, AI 도구의 `comfyui`도 삭제됩니다. 다시 설치하면 허브가 ComfyUI와 Python 환경을 다시 설치하고, PyTorch도 다시 다운로드합니다. 기존 모델과 사용자 지정 노드는 그대로 쓸 수 있습니다. Linux와 macOS에서는 계정 `neutrino_comfyui`도 남습니다.
