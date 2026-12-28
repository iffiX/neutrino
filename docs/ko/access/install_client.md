---
description: "Neutrino 허브는 Windows, macOS, Linux, Android, iPhone용 클라이언트를 제공합니다. 설치하고 QR 코드로 참가하면 집 컴퓨터의 앱과 파일을 열 수 있습니다."
---

# 클라이언트 설치

머신의 앱과 파일을 사용하려면 휴대폰이나 컴퓨터에 클라이언트를 설치해야 합니다.

휴대폰의 클라이언트는 **Neutrino**라는 앱이고, 컴퓨터의 클라이언트는 **Neutrino Client**라는 창 프로그램입니다. 사용할 기기마다 따로 설치합니다. 설치한 뒤에는 기기를 허브에 참가시켜야 합니다. [허브 참가](/ko/access/join)를 참조하십시오.

## 지원 시스템

| 기기           | 시스템 요구 사항                                                                                           | 지원을 시작한 Neutrino 허브 버전 |
| -------------- | ---------------------------------------------------------------------------------------------------------- | -------------------------------- |
| Linux 컴퓨터   | 데스크톱 환경이 있는 Debian 12, Ubuntu 22.04, Fedora, RHEL 9, AlmaLinux 9 또는 이후 버전, Arch 계열(amd64) | 0.2.0                            |
| Windows 컴퓨터 | Windows 10 1809 이상, amd64                                                                                | 0.2.0                            |
| Mac            | macOS 13 이상, Apple 실리콘 또는 Intel                                                                     | 0.2.0                            |
| Android        | Android 8.0 이상, 64비트 ARM                                                                               | 0.5.0                            |
| iPhone         | iOS 16 이상                                                                                                | 0.6.0                            |

## Android 휴대폰에 설치

휴대폰 카메라나 WeChat으로 QR 코드를 스캔해 다운로드하고 설치합니다.

![Android 클라이언트 다운로드 페이지의 QR 코드](/home/qr_app.svg)

## iPhone에 설치

앱은 App Store에도 TestFlight에도 없습니다. `.ipa` 파일을 다운로드해 내 Apple ID로 서명한 다음 설치합니다. 단계는 [iOS 앱](/ko/access/ios)을 참조하십시오.

## 컴퓨터에 설치

1. 터미널을 엽니다. Linux에서는 **터미널** 프로그램을 엽니다. macOS에서는 **응용 프로그램**의 **유틸리티**에 있는 **터미널**을 열고, Windows에서는 시작 메뉴에서 PowerShell을 검색해 엽니다. 아래 명령은 root가 아닌 평소 계정으로 실행하며, 앞에 `sudo`를 붙이지 않습니다.

1. 아래 명령을 복사해 터미널에 붙여 넣고 Enter 키를 누릅니다. 네 명령은 같은 클라이언트를 설치하며, 스크립트는 더 빠른 사이트에서 다운로드합니다. 중국 본토에 있다면 CNB 명령을 선택해야 스크립트를 더 빨리 가져옵니다.

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- client
   ```

   ```powershell [Windows]
   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) client
   ```

   ```bash [CNB Linux, macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh -s -- client
   ```

   ```powershell [CNB Windows]
   & ([scriptblock]::Create((irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1))) client
   ```

   :::

1. 스크립트가 관리자 권한을 요청하면 한 번 승인합니다. Linux와 macOS에서는 터미널에 이 컴퓨터의 로그인 비밀번호를 입력합니다. 입력하는 동안 화면에 문자가 표시되지 않으며, 입력한 뒤 Enter 키를 누릅니다. Windows에서는 승인 대화 상자가 나타나면 **예**를 누릅니다.

1. 스크립트가 끝날 때까지 기다립니다. 터미널 마지막에 `Installed`가 표시되고 다음 줄에 허브 참가 안내가 나오면 설치가 끝난 것입니다.

   ```text
   neutrino-client_0.7.6_amd64.deb matches its SHA256SUMS line
   Installing neutrino-client_0.7.6_amd64.deb
   ...
   Installed neutrino-client_0.7.6_amd64.deb
   Next, join this computer to a hub: nclient hub join '<client link from the hub's Clients page>'
   ```

1. 클라이언트를 엽니다. 운영 체제의 애플리케이션 메뉴나 시작 메뉴에서 **Neutrino Client**를 찾거나 `nclient gui`를 실행합니다. 창이 열리면 **허브** 페이지가 표시되고, 위쪽에 **아직 참가한 허브 없음**이, 아래쪽에 링크를 붙여 넣는 입력란이 있습니다.

   ![클라이언트 창, 아직 참가한 허브 없음, 입력란이 빨간색으로 표시됨](/guide/en/access_install_client_02_empty.webp)

트레이에 클라이언트 아이콘이 표시됩니다. 창을 닫아도 클라이언트는 계속 실행됩니다. 완전히 종료하려면 트레이 메뉴에서 **종료**를 누릅니다.

## 스크립트 없이 설치

스크립트를 실행하고 싶지 않다면 릴리스 페이지에서 다운로드할 수 있습니다. 파일 이름은 `neutrino-client`로 시작하고 확장자는 `.deb`, `.rpm`, `.pkg.tar.zst`, `.pkg`, `.msi` 중 하나입니다. 운영 체제에 맞는 파일을 선택합니다.

다운로드한 뒤 운영 체제에 맞게 설치합니다. 아래 명령의 file 자리에는 다운로드한 파일 이름을 넣습니다.

- **Debian 계열:** `sudo apt install ./<file>`을 실행합니다.
- **RHEL 계열:** `sudo dnf install ./<file>`을 실행합니다.
- **Arch 계열:** `sudo pacman -U <file>`을 실행합니다.
- **macOS와 Windows:** 파일을 엽니다.

## 업그레이드

컴퓨터와 Android의 클라이언트는 **설정** 페이지에서 스스로 업데이트할 수 있습니다. [데스크톱 클라이언트](/ko/access/desktop#설정)를 참조하십시오. 허브를 업그레이드한 뒤에는 클라이언트의 그 허브 행에 **버전이 너무 오래됨 · 클라이언트 업데이트**가 표시될 수 있습니다.

이때 **설정** 페이지에서 업데이트하거나 위의 명령을 다시 실행합니다. 새 설치 패키지를 다운로드해 이전 버전 위에 바로 설치해도 됩니다. iPhone에서는 새 `.ipa`를 서명해 설치합니다. 참가한 허브는 모두 그대로 남으므로 다시 참가하지 않아도 됩니다.

0.5에서 업그레이드할 때는 단계가 다릅니다. [0.5에서 업그레이드](/ko/hub/upgrade)를 참조하십시오.
