---
description: "Neutrino 허브의 허브, 에이전트, 클라이언트는 Linux, Windows, macOS에 설치할 수 있고, 휴대폰용으로 Android와 iPhone 클라이언트가 있습니다. 이 페이지는 앱마다 지원하는 운영 체제를 나열합니다."
---

# 지원 플랫폼

Neutrino 허브는 모두 64비트이며 32비트판은 없습니다. Linux, Windows, macOS에는 허브, 에이전트, 클라이언트를 모두 설치할 수 있고, 휴대폰에는 클라이언트만 있습니다.

## 허브, 에이전트, 클라이언트

사용하는 운영 체제의 행을 찾습니다. 마지막 세 열에 다운로드할 설치 패키지 형식이 있습니다.

| 운영 체제                                                 | 아키텍처      | 허브           | 에이전트       | 클라이언트                                  |
| --------------------------------------------------------- | ------------- | -------------- | -------------- | ------------------------------------------- |
| Debian 12 이상, Ubuntu 22.04 이상, Raspberry Pi OS 64비트 | x86-64, ARM64 | `.deb`         | `.deb`         | `.deb`                                      |
| RHEL 9 계열(AlmaLinux, Rocky), Fedora                     | x86-64, ARM64 | `.rpm`         | `.rpm`         | `.rpm`                                      |
| Arch, EndeavourOS, Manjaro                                | x86-64        | `.pkg.tar.zst` | `.pkg.tar.zst` | `.pkg.tar.zst`                              |
| Windows 10 1809 이상, Windows 11                          | x86-64        | `.msi`         | `.msi`         | `.msi`                                      |
| macOS 13 이상, Apple 실리콘                               | ARM64         | `.pkg`         | `.pkg`         | `.pkg`                                      |
| macOS 13 이상, Intel                                      | x86-64        | `.pkg`         | `.pkg`         | `.pkg`                                      |
| Android 8.0 이상                                          | arm64-v8a     | 없음           | 없음           | `.apk`                                      |
| iOS 16 이상                                               | arm64         | 없음           | 없음           | `.ipa`, 서명이 없으므로 직접 서명한 뒤 설치 |

Linux 패키지에 필요한 glibc 최소 버전은 2.34입니다. RHEL 9 계열은 먼저 EPEL을 활성화해야 하며, 설치 스크립트가 자동으로 활성화합니다. Fedora는 활성화하지 않아도 됩니다. Linux에서 클라이언트를 실행하려면 데스크톱 세션이 필요합니다.

Windows판은 x86-64만 있습니다. RustDesk에 Windows용 ARM64판이 없기 때문입니다.

허브 설정이 끝나면 같은 머신에 에이전트도 하나 설치됩니다. Arch에서도 마찬가지입니다.

위 파일과 `SHA256SUMS`는 모두 같은 릴리스 태그로 배포됩니다.

## 실행 계정

허브와 에이전트는 관리자 권한으로 실행되고, 클라이언트는 내 계정으로 실행됩니다.

| 프로그램       | Linux   | macOS              | Windows |
| -------------- | ------- | ------------------ | ------- |
| 허브, 에이전트 | root    | root, LaunchDaemon | SYSTEM  |
| 클라이언트     | 내 계정 | 내 계정            | 내 계정 |

에이전트에는 창이 없습니다. 휴대폰의 클라이언트는 앱 자체입니다.

## 버전 호환

0.7 허브는 0.6과 0.7의 에이전트와 클라이언트를 받아들입니다. 0.7 클라이언트는 0.6 허브에도 연결합니다. 이때 성능 테스트는 사용 중인 경로만 측정합니다. 0.7 에이전트가 0.6 허브에 연결하면 허브가 연결을 거부하므로 먼저 허브를 업그레이드합니다.

0.5 이하의 에이전트와 클라이언트가 0.7 허브에 연결하면 아무 응답도 받지 못합니다. 다시 설치한 뒤 새 링크로 참가합니다. [0.5에서 업그레이드](/ko/hub/upgrade)를 참조하십시오.

## 네트워크 모드

서버 모드는 세 운영 체제 모두에 있고, 라우터와 사이드 게이트웨이는 Linux에만 있습니다.

| 모드                     | Linux | Windows | macOS |
| ------------------------ | ----- | ------- | ----- |
| 서버                     | 있음  | 있음    | 있음  |
| 라우터(원암 라우터 포함) | 있음  | 없음    | 없음  |
| 사이드 게이트웨이        | 있음  | 없음    | 없음  |

모드별로 지원하는 버전은 [네트워크 형태: 서버, 라우터, 사이드 게이트웨이](/ko/hub/network)를 참조하십시오.

## 앱

머신에서 실행할 수 없는 앱은 **모듈 추가** 대화 상자에서 회색으로 표시됩니다.

| 앱                  | Linux                                        | Windows                | macOS               | 기타 요구 사항                                                                                  |
| ------------------- | -------------------------------------------- | ---------------------- | ------------------- | ----------------------------------------------------------------------------------------------- |
| 원격 데스크톱       | 있음                                         | 있음                   | 있음                | 에이전트에 포함                                                                                 |
| 파일 공유           | Debian, RHEL, Arch 세 계열                   | 운영 체제 기본 제공    | 운영 체제 기본 제공 | Linux에서는 운영 체제의 Samba 4.15 이상                                                         |
| 터미널              | 있음                                         | 있음                   | 있음                | 에이전트에 포함                                                                                 |
| SSH 서버            | amd64, arm64                                 | amd64                  | Apple 실리콘, Intel | 에이전트에 포함                                                                                 |
| VS Code             | amd64, arm64                                 | amd64                  | Apple 실리콘, Intel | 먼저 Microsoft 약관에 동의해야 합니다. 데스크톱판은 데스크톱이 필요합니다.                      |
| VSCodium            | amd64, arm64                                 | amd64                  | Apple 실리콘, Intel | 데스크톱판은 데스크톱이 필요합니다.                                                             |
| code-server         | amd64, arm64                                 | 없음                   | Apple 실리콘, Intel | 0.7.8부터 지원하지 않으며 새로 설치할 수 없습니다.                                              |
| Grok Build 데스크톱 | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 데스크톱이 필요합니다. macOS 12 이상                                          |
| ZCode               | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 데스크톱이 필요합니다. macOS 13 이상                                          |
| OpenIDEA            | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 데스크톱판은 데스크톱이 필요합니다. Windows에서는 OpenIDEA 0.1.63부터                           |
| Gitea               | amd64, arm64                                 | amd64                  | Apple 실리콘, Intel | Windows와 macOS에서는 git 2.0 이상을 직접 설치해야 합니다.                                      |
| CloudCLI            | amd64, arm64                                 | amd64                  | Apple 실리콘, Intel | Claude Code 포함. **AI 도구가 허브의 게이트웨이 사용**에서 Claude Code 행을 켜는 것이 좋습니다. |
| Codeg               | amd64, arm64                                 | amd64                  | Apple 실리콘, Intel |                                                                                                 |
| DeepSeek Harness    | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | macOS 13.5 이상                                                                                 |
| CodeBuddy Code      | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | macOS 13.5 이상                                                                                 |
| Kimi Code           | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel |                                                                                                 |
| Hermes WebUI        | **컨테이너**를 실행할 수 있는 모든 운영 체제 | amd64                  | Apple 실리콘, Intel | **컨테이너** 필요, 권장 메모리 1 GiB                                                            |
| Ayakaleaf           | **컨테이너**를 실행할 수 있는 모든 운영 체제 | amd64                  | Apple 실리콘, Intel | **컨테이너** 필요, 권장 메모리 3 GiB                                                            |
| AstrBot             | **컨테이너**를 실행할 수 있는 모든 운영 체제 | amd64                  | Apple 실리콘, Intel | **컨테이너** 필요, 권장 메모리 1 GiB                                                            |
| SiYuan              | amd64, arm64                                 | amd64                  | Apple 실리콘, Intel |                                                                                                 |
| Claude Code         | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다.                                                        |
| Codex               | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다.                                                        |
| OpenCode            | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다.                                                        |
| Grok Build          | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다. macOS 13.5 이상                                        |
| MiniMax Code        | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다. macOS 13.5 이상                                        |
| Qoder CLI           | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다. macOS 13.5 이상                                        |
| Copilot CLI         | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다.                                                        |
| Gemini CLI          | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다. macOS 13.5 이상                                        |
| pi                  | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다.                                                        |
| Antigravity CLI     | amd64, arm64                                 | amd64, arm64           | Apple 실리콘, Intel | 일반 프로그램이며 터미널에서 실행합니다.                                                        |
| Ollama              | amd64, arm64                                 | amd64                  | Apple 실리콘, Intel | Linux에서는 운영 체제의 zstd를 자동으로 설치합니다. macOS 14 이상                               |
| ComfyUI             | amd64, arm64                                 | amd64                  | Apple 실리콘        | macOS 14 이상                                                                                   |
| 컨테이너            | Debian, RHEL, Arch 세 계열                   | amd64, 빌드 19041 이상 | 13 이상             | Linux에서는 운영 체제의 Podman 3.4 이상                                                         |

이 세 계열에 속하지 않는 Linux(예: Alpine)에는 컨테이너가 없으므로 Hermes WebUI, Ayakaleaf, AstrBot도 실행할 수 없습니다.

Windows의 컨테이너는 빌드 26100에서만 실제로 테스트했습니다. 19041은 설치 패키지가 허용하는 최소 버전입니다.

**AI 도구가 허브의 게이트웨이 사용**은 cc-switch를 사용합니다. Linux와 Windows의 amd64, arm64, macOS의 Apple 실리콘과 Intel을 지원합니다.
