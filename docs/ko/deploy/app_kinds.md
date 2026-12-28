---
description: "Neutrino 허브는 앱마다 출처, 종류, 기능을 표시합니다. 누가 설치하고 업그레이드하는지, 몇 개가 실행되는지, 명령줄, 브라우저, 데스크톱 중 어디에서 쓰는지 알 수 있습니다."
---

# 앱 분류

앱 분류는 패널이 각 모듈 탭에 표시하는 작은 태그 세 가지, 곧 출처, 종류, 기능입니다. 출처는 이 소프트웨어를 누가 설치하고 업그레이드하고 제거하는지 알려 줍니다. 종류는 몇 개가 실행되고 누구의 권한으로 실행되는지 알려 주고, 기능은 앱을 어디에서 쓰는지 알려 줍니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

머신 페이지의 **모듈 구성**에서 모듈 하나를 선택하면, 탭 제목 뒤와 실행 상태 앞에 이 작은 태그들이 있습니다. 아래 그림의 **터미널**에는 **기본 제공**과 **계정 서비스**가 표시되며, 터미널에는 기능 태그가 없습니다.

![머신 페이지의 모듈 구성, 터미널 탭 제목 뒤에 작은 태그 두 개가 있음](/guide/en/deploy_app_kinds_00_page.webp "모듈 구성")
![터미널 탭의 제목, 기본 제공이 빨간색으로 표시되고 뒤에 계정 서비스와 실행 상태가 있음](/guide/en/deploy_app_kinds_01_chips.webp "출처와 종류")

**모듈 구성**의 모듈은 다음 순서로 나열됩니다. 터미널, SSH 서버, 원격 데스크톱, 파일 공유, Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, Grok Build 데스크톱, ZCode, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, SiYuan, 컨테이너, Hermes WebUI, Ayakaleaf, AstrBot.

## 출처

| 출처          | 의미                                                                                                                  | 모듈                                                                                                                                                                                                                                                                                                            |
| ------------- | --------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **기본 제공** | 에이전트와 함께 설치되며 에이전트가 관리                                                                              | 터미널, SSH 서버, 원격 데스크톱                                                                                                                                                                                                                                                                                 |
| **시스템**    | 운영 체제가 관리. 운영 체제의 패키지 관리자로 설치하거나, 운영 체제에 들어 있는 서비스. 원래 직접 설치해 둔 것도 포함 | 파일 공유, Linux의 컨테이너                                                                                                                                                                                                                                                                                     |
| **외부 소스** | 허브가 게시자에게서 다운로드하고, 버전은 허브가 관리함                                                                | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, Grok Build 데스크톱, ZCode, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, SiYuan, Windows와 macOS의 컨테이너 |
| **컨테이너**  | 컨테이너 모듈의 Podman이 가져오는 이미지                                                                              | Hermes WebUI, Ayakaleaf, AstrBot                                                                                                                                                                                                                                                                                |

출처가 **시스템**인 소프트웨어는 Neutrino 허브가 설치했는지와 상관없이 운영 체제의 패키지 관리자가 업그레이드하고 제거합니다.

머신에 직접 설치한 같은 이름의 소프트웨어가 이미 있으면, Neutrino 허브는 그것을 그대로 넘겨받으며 따로 출처가 없습니다. 머신이 허브에 참가할 때 에이전트는 이 소프트웨어를 읽기만 하고, 설치하지도, 파일을 쓰지도, 서비스를 바꾸지도 않습니다. 이 모듈의 버튼을 처음 누를 때 비로소 에이전트가 관리를 시작합니다.

종류가 **일반 프로그램**인 앱과 CodeBuddy Code, Kimi Code는 예외입니다. 모듈은 항상 자신의 사본을 설치하고, 그 명령을 사용 설정된 계정의 PATH 맨 앞에 둡니다. 직접 설치한 사본은 영향을 받지 않습니다. [Claude Code](/ko/deploy/claude_code)를 참조하십시오.

Ollama도 다릅니다. Windows와 macOS에서 Ollama 공식 앱을 설치해 두었다면, Ollama 모듈을 설치한 뒤 허브가 그 앱을 중지합니다. 허브는 로그인할 때 그 앱이 자동으로 시작되지 않게 합니다. 모듈을 제거하면 원래대로 돌아옵니다. [Ollama](/ko/deploy/ollama)를 참조하십시오.

Windows에서 VSCodium, OpenIDEA 또는 Grok Build 데스크톱을 컴퓨터 전체용으로 직접 설치해 두었다면, 모듈은 자신의 사본을 설치하지 않고 직접 설치한 것을 그대로 씁니다. 이때 버전은 직접 설치한 버전으로 고정됩니다. **다른 버전 설치…** 목록에는 그 버전 하나만 나오고, 자동 업데이트도 이 앱을 건너뜁니다. 모듈을 제거해도 직접 설치한 사본은 남습니다.

## 종류

| 종류              | 의미                                                                                                                              | 모듈                                                                                                                                        |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| **시스템 서비스** | 머신 전체에서 하나만 실행. 모듈 자신의 서비스 계정, root, SYSTEM으로 실행하거나 컨테이너 안에서 실행                              | 원격 데스크톱, 파일 공유, 컨테이너, Ollama, ComfyUI, Gitea, Hermes WebUI, Ayakaleaf, AstrBot                                                |
| **계정 서비스**   | 사용 설정된 계정마다 하나씩 실행하며, 그 계정의 권한으로 실행                                                                     | 터미널, SSH 서버, VS Code, VSCodium, code-server, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan            |
| **일반 프로그램** | 시작과 중지가 없고, 직접 실행할 때만 실행한 사람의 권한으로 실행. 명령줄 프로그램일 수도, 창이 있는 데스크톱 프로그램일 수도 있음 | Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build 데스크톱, ZCode |

터미널, SSH 서버, 원격 데스크톱은 에이전트가 실행하므로 탭에 **시작** 버튼이 없지만, 종류는 똑같이 표시됩니다.

## 기능

기능 태그는 앱을 어디에서 쓰는지 알려 줍니다. 태그 하나에 앱이 가진 항목이 정해진 순서로 나열됩니다. 순서는 **명령줄** · **네트워크 앱** · **데스크톱**입니다. 하나도 없는 앱에는 이 태그가 표시되지 않습니다.

| 기능            | 의미                                                                                             | 모듈                                                                                                                                                                     |
| --------------- | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **명령줄**      | 모듈이 사용 설정된 계정마다 PATH에 명령을 넣으며, 터미널에서 명령을 입력해 실행                  | Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, CodeBuddy Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Kimi Code                               |
| **네트워크 앱** | 모듈이 HTTP, HTTPS, TCP, UDP 항목 하나를 게시하며, 클라이언트가 Neutrino 허브를 거쳐 열거나 연결 | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan, Hermes WebUI, Ayakaleaf, AstrBot |
| **데스크톱**    | 모듈이 창이 있는 프로그램을 설치하고, 머신의 앱 메뉴에 바로 가기를 하나 둠                       | VS Code, VSCodium, OpenIDEA, Grok Build 데스크톱, ZCode                                                                                                                  |

터미널, SSH 서버, 원격 데스크톱, 파일 공유, 컨테이너에는 기능 태그가 없습니다. 이들은 클라이언트에 각자의 페이지가 있으며, 네트워크 앱으로 치지 않습니다.

데스크톱 프로그램은 데스크톱이 있는 머신에만 설치할 수 있습니다. 데스크톱이 없는 Linux 서버에서는 VS Code, VSCodium, OpenIDEA가 웹 부분만 설치하고, Grok Build 데스크톱과 ZCode는 설치할 수 없습니다.

## 구성 요소

VS Code, VSCodium, OpenIDEA에는 각각 구성 요소가 두 개 있습니다. 하나는 **웹 서비스**이고, 다른 하나는 데스크톱 버전입니다. 데스크톱 버전의 이름은 VS Code와 VSCodium에서 **데스크톱 버전**, OpenIDEA에서 **OpenIDEA 데스크톱**입니다. 모듈 탭에서 **자동 업데이트** 뒤에 구성 요소마다 확인란이 있습니다. 처음 설치할 때는 머신에 설치할 수 있는 구성 요소가 모두 선택됩니다.

- 구성 요소를 선택하면 에이전트가 그것을 추가로 설치하고, 이미 설치된 다른 구성 요소는 건드리지 않습니다.
- 구성 요소의 선택을 해제하면 에이전트가 그것을 제거하고, 다른 구성 요소는 계속 실행됩니다. 구성 요소 하나는 반드시 선택되어 있어야 합니다.
- 머신에 설치할 수 없는 구성 요소의 확인란은 회색입니다.
- **웹 서비스**의 선택을 해제하면 **사용하는 계정**의 계정이 모두 회색이 되어 선택할 수 없습니다. 계정에 줄 웹 페이지가 없기 때문입니다.

## 체크섬 없음

탭의 **체크섬 없음**은 게시자가 설치 파일의 체크섬을 공개하지 않았다는 뜻입니다. 그래서 에이전트는 다운로드한 파일이 게시자의 파일과 같은지 확인할 수 없습니다. 이 태그가 있는 모듈은 Grok Build 데스크톱뿐입니다.

## 지원 종료

**지원 종료**는 노란색 표시로, Neutrino 허브가 이 모듈을 더 이상 관리하지 않는다는 뜻입니다. 이 표시가 있는 모듈은 code-server뿐이며, 0.7.8부터 VSCodium이 대신합니다. 이 표시는 세 곳에 나타납니다.

- 모듈 추가 대화 상자에서 모듈 카드의 오른쪽 위, 실행 상태의 왼쪽.
- **모듈 구성** 목록에서 실행 상태 점의 왼쪽에 있는 경고 기호.
- 모듈 탭에서 실행 상태의 왼쪽.

이미 설치된 사본은 그대로 실행되며, 시작, 중지, 제거할 수 있습니다. Neutrino 허브가 자동으로 제거하지는 않습니다. 새로 설치하기, 버전 바꾸기, 자동 업데이트, 구성 요소 선택, 새 계정 사용 설정은 더 이상 할 수 없습니다.

## 업그레이드만 가능

어떤 앱의 탭에는 세 번째 작은 태그 **업그레이드만 가능**이 있습니다. Gitea, Ayakaleaf, AstrBot, Codeg, CloudCLI, OpenCode, DeepSeek Harness입니다. 이 앱들의 데이터는 업그레이드한 뒤 이전 버전으로 되돌릴 수 없습니다. 그래서 **다른 버전 설치…** 목록에서 설치된 버전보다 오래된 버전은 회색이고 선택할 수 없습니다.

## 설치 파일의 유형

에이전트는 설치 파일의 유형에 따라 소프트웨어를 배치하며, 유형은 모두 일곱 가지입니다. 패널에는 이 유형이 표시되지 않습니다.

| 유형               | 파일 형식                                   | 에이전트의 처리                                                                                                                           | 사용하는 모듈                                                                                                                                                                                                                |
| ------------------ | ------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 압축 파일          | `tar_gz`, `zip`, Linux의 Ollama는 `tar_zst` | 모듈의 프로그램 디렉터리에 압축을 풀고 읽기 전용으로 설정. Linux의 Ollama `tar_zst`는 운영 체제의 zstd가 압축을 품                        | VS Code, VSCodium, code-server, OpenIDEA의 웹 서비스, Codeg의 서버, Linux의 SiYuan, Ollama, Claude Code, Codex, OpenCode, Kimi Code, Copilot CLI, Gemini CLI, pi, Antigravity CLI, 그리고 Node.js가 필요한 앱에 딸린 Node.js |
| 설치 패키지        | Windows의 `msi`와 `inno`, macOS의 `pkg`     | 모듈의 프로그램 디렉터리에 넣은 뒤 운영 체제의 설치 프로그램에 넘겨 사용자 입력 없이 설치. 제거할 때는 패키지에 딸린 제거 프로그램을 실행 | Windows의 VSCodium 데스크톱 버전, OpenIDEA 데스크톱, Grok Build 데스크톱, Windows와 macOS의 컨테이너                                                                                                                         |
| 디스크 이미지      | macOS의 `dmg`, Windows의 `nsis`             | 안에서 프로그램을 꺼내 모듈의 프로그램 디렉터리에 복사하고 읽기 전용으로 설정. 이미지 안의 프로그램은 실행하지 않음                       | macOS의 OpenIDEA 데스크톱, Grok Build 데스크톱, ZCode, Windows의 ZCode, Windows와 macOS의 SiYuan                                                                                                                             |
| 가상 머신 이미지   | `tar_zst`, `raw_zst`                        | 허브가 다운로드한 뒤 그대로 모듈의 프로그램 디렉터리에 넣고, Podman에 넘겨 가상 머신을 만듦                                               | Windows와 macOS의 컨테이너                                                                                                                                                                                                   |
| 컨테이너 이미지    | `image`                                     | 머신의 Podman이 이미지 레지스트리에서 가져옴                                                                                              | Hermes WebUI, Ayakaleaf, AstrBot                                                                                                                                                                                             |
| 단일 프로그램 파일 | `binary`, Linux의 `appimage`                | 게시자의 원본 파일을 그대로 두고 실행 권한을 줌. AppImage는 시작할 때 임시 디렉터리에 스스로 압축을 풀므로 운영 체제에 FUSE가 필요 없음   | Gitea, Linux의 OpenIDEA 데스크톱, Grok Build 데스크톱, ZCode                                                                                                                                                                 |
| npm 패키지         | `npm`                                       | 계정의 권한으로 npm을 써서 계정의 데이터 디렉터리에 설치                                                                                  | CloudCLI, DeepSeek Harness, CodeBuddy Code, Grok Build, MiniMax Code, Qoder CLI                                                                                                                                              |

OpenIDEA의 웹 서비스는 허브가 준비합니다. 허브는 배포 파일에서 서버와 웹 프런트엔드를 꺼내 압축 파일로 묶어 에이전트에 보냅니다. 허브는 버전마다 이 작업을 한 번만 하며, 처음 설치할 때는 10여 초가 더 걸립니다.

## 설치 위치

머신별 모듈의 프로그램 디렉터리와 계정의 데이터 디렉터리 위치는 다음과 같습니다. `<module>`은 모듈의 이름입니다.

| 디렉터리               | Linux                                     | macOS                                                         | Windows                                        |
| ---------------------- | ----------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------- |
| 프로그램 디렉터리      | `/var/lib/neutrino/agent/<module>/`       | `/Library/Application Support/Neutrino/agent/state/<module>/` | `%ProgramData%\Neutrino\agent\state\<module>\` |
| 계정의 데이터 디렉터리 | `~/.local/share/neutrino/agent/<module>/` | `~/Library/Application Support/Neutrino/agent/<module>/`      | `%LOCALAPPDATA%\Neutrino\agent\<module>\`      |

위치가 다른 경우가 몇 가지 있습니다.

- **단일 프로그램 파일:** Gitea는 Linux에서 `/usr/local/bin/`에 두고, macOS와 Windows에서는 모듈의 프로그램 디렉터리에 둡니다. AppImage는 모듈의 프로그램 디렉터리에 둡니다. 새 버전은 이전 파일을 통째로 바꿉니다.
- **컨테이너 이미지:** Podman 자체 저장소에 두며, 모듈의 프로그램 디렉터리에는 넣지 않습니다. Linux에서는 root의 저장소이고, Windows와 macOS에서는 Podman 가상 머신 안의 저장소입니다.
- **일반 프로그램:** 프로그램은 모듈의 프로그램 디렉터리에 둡니다. Grok Build, MiniMax Code, Qoder CLI는 예외로, npm이 계정마다 데이터 디렉터리에 설치합니다. 에이전트는 프로그램이 있는 디렉터리를 사용 설정된 계정의 PATH 맨 앞에 둡니다. [Claude Code](/ko/deploy/claude_code)의 "설정" 절을 참조하십시오.
- **설치 패키지:** 운영 체제의 설치 프로그램이 프로그램을 자기 위치에 설치합니다. Podman의 위치는 Windows에서 `C:\Program Files\Podman\`, macOS에서 `/opt/podman/`입니다. Windows에서 나머지의 위치는 VSCodium `C:\Program Files\VSCodium\`, OpenIDEA `C:\Program Files\OpenIDEA\`, Grok Build 데스크톱 `C:\Program Files\cursor\`입니다.
- **데스크톱 프로그램의 바로 가기:** Linux에서는 운영 체제의 앱 메뉴에, macOS에서는 **응용 프로그램** 폴더에, Windows에서는 모든 계정이 볼 수 있는 시작 메뉴에 둡니다. 바로 가기는 모듈 프로그램 디렉터리의 프로그램을 가리킵니다.

머신에 앱을 설치하는 단계는 [머신에 앱 설치](/ko/deploy/on_a_machine)를 참조하십시오.
