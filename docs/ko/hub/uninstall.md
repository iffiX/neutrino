---
description: "Neutrino 허브는 앱 하나만 제거할 수도 있고 전체를 제거할 수도 있습니다. 이 페이지는 남는 데이터와 삭제되는 데이터, 그리고 각 단계를 설명합니다."
---

# 제거

앱 하나를 제거할 수도 있고, Neutrino 허브 전체를 제거할 수도 있습니다.

- **앱 하나 제거:** 패널에서 제거합니다.
- **Neutrino 허브 전체 제거:** 클라이언트, 에이전트, 허브 순서로 제거합니다.

## 앱 하나 제거

이 머신의 페이지를 열고 **모듈 구성**에서 이 앱의 탭을 선택합니다. **제거**를 누르면 대화 상자에 데이터가 남는지 삭제되는지 표시됩니다. 내용을 읽은 뒤 **제거**를 누릅니다.

![제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_on_a_machine_39_uninstall.webp "제거를 누릅니다")
![제거 대화 상자, 제거 버튼이 빨간색으로 표시됨](/guide/en/deploy_on_a_machine_40_uninstall_dialog.webp "읽은 뒤 제거를 누릅니다")

대부분의 앱은 데이터를 남깁니다. Ayakaleaf, Hermes WebUI, AstrBot은 예외입니다. 이 앱들의 대화 상자에는 데이터가 삭제되며 복구할 수 없다는 빨간 글씨가 있습니다. 남겨야 할 데이터는 먼저 복사해 둡니다.

![Ayakaleaf 제거 대화 상자의 빨간 글씨](/guide/en/deploy_ayakaleaf_51_uninstall_dialog.webp)

## Neutrino 허브 전체 제거

클라이언트, 에이전트, 허브 순서로 제거합니다.

### 1단계: 클라이언트

각 기기에서 클라이언트의 **허브** 페이지를 열고 **나가기**를 누릅니다. 버튼이 **한 번 더 누르면 나가기**로 바뀌며, 한 번 더 눌러야 적용됩니다.

그런 다음 프로그램을 제거합니다. 방법은 [프로그램 제거](#프로그램-제거)를 참조하십시오. Android와 iOS에서는 앱을 바로 삭제합니다.

![허브 페이지, 나가기 버튼이 빨간색으로 표시됨](/guide/en/hub_uninstall_01_leave.webp "나가기를 누릅니다")
![버튼이 한 번 더 누르면 나가기로 바뀐 화면](/guide/en/hub_uninstall_01b_leave_armed.webp "한 번 더 누릅니다")

클라이언트가 허브에 연결할 수 없으면 패널의 **클라이언트** 페이지에서 그 행의 **삭제**를 누릅니다. 명령줄로 나가려면 `<hub>` 자리에 허브 이름이나 `nclient hub list`에 표시된 허브 번호를 넣어 `nclient hub leave <hub>`를 실행합니다.

### 2단계: 에이전트

패널의 **에이전트** 페이지에서 각 머신 행의 **제거**를 누르고, 대화 상자에서 **제거**를 누릅니다. 그런 다음 그 컴퓨터에서 프로그램을 제거합니다. 명령줄로 나가려면 `sudo nagent leave`를 실행합니다.

![이 행의 제거 버튼이 빨간색으로 표시됨](/guide/en/hub_uninstall_02_forget.webp)

### 3단계: 허브

백업을 남기려면 먼저 **설정** 페이지에서 **백업 다운로드**를 누르고, 보관함 암호 문구를 기록해 둡니다. 그런 다음 프로그램을 제거합니다. 이 컴퓨터의 에이전트는 따로 제거합니다.

![구성 아카이브 섹션, 백업 다운로드 버튼이 빨간색으로 표시됨](/guide/en/hub_uninstall_03_backup.webp)

내 파일, Gitea 저장소, 컨테이너의 데이터는 모두 컴퓨터에 남습니다.

## 프로그램 제거

설치 패키지 이름은 `neutrino-hub`, `neutrino-agent`, `neutrino-client`입니다. 아래 표의 `<package-name>` 자리에는 이 중 하나를 넣습니다.

| 운영 체제   | 제거 방법                                                                                      |
| ----------- | ---------------------------------------------------------------------------------------------- |
| Debian 계열 | `sudo apt remove <package-name>`, 구성과 상태는 남김                                           |
| RHEL 계열   | `sudo dnf remove <package-name>`, 구성과 상태는 남김                                           |
| Arch 계열   | `sudo pacman -R <package-name>`, 구성과 상태는 남김                                            |
| Windows     | Windows 설정의 **앱**에서 **Neutrino Hub**, **Neutrino Agent** 또는 **Neutrino Client**를 제거 |
| macOS       | 제거 프로그램이 없으며, 아래 명령을 실행                                                       |

Debian 계열에서 `sudo apt purge <package-name>`을 실행하면 구성과 상태도 함께 삭제됩니다. 허브의 보관함도 삭제되며, 백업으로만 복원할 수 있습니다.

Windows에서 클라이언트를 제거할 때 **Keep my configuration**을 선택하면 참가했던 허브가 남습니다.

설치 스크립트로도 제거할 수 있습니다. macOS와 Linux에서는 다음을 실행합니다.

```sh
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- --uninstall
```

Windows에서는 다음을 실행합니다.

```powershell
& ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) -Uninstall
```

스크립트는 이 시스템에 있는 Neutrino Hub 프로그램을 나열하고 한 번 묻은 뒤, 클라이언트, 에이전트, 허브 순서로 제거합니다. 설정은 모두 남습니다. 뒤에 `hub`, `agent`, `client` 중 하나를 붙이면 그것만 제거하고, `--yes`(Windows에서는 `-Yes`)를 붙이면 묻지 않습니다.

## macOS에서 제거

허브를 제거할 때는 먼저 `sudo nhub reset network`을 실행한 뒤 아래 명령을 실행합니다.

```bash
sudo launchctl bootout system/com.neutrino.hub
sudo rm -rf "/Library/Application Support/Neutrino/hub/app" "/Applications/Neutrino Hub.app"
sudo rm -f /Library/LaunchDaemons/com.neutrino.hub.plist /usr/local/bin/nhub
```

에이전트를 제거할 때는 아래 명령을 실행합니다.

```bash
sudo nagent service uninstall
sudo rm -rf "/Library/Application Support/Neutrino/agent" /Library/Logs/Neutrino/agent
```

클라이언트를 제거할 때는 아래 명령을 실행합니다.

```bash
sudo launchctl bootout system/com.neutrino.client.daemon
sudo rm -f /Library/LaunchDaemons/com.neutrino.client.*.plist /usr/local/bin/nclient
sudo rm -rf "/Applications/Neutrino Client.app"
```

## 부분별로 제거되는 내용

허브를 제거하면 설치 패키지의 제거 스크립트가 먼저 네트워크를 운영 체제에 돌려줍니다. 그다음 프로그램을 삭제합니다.

에이전트를 제거하면 앱이 추가한 서비스와 예약 작업이 모두 삭제됩니다. AI 도구는 원래 설정으로 돌아가고, 데스크톱 공유는 꺼집니다. 공유와 계정(운영 체제의 SMB 서비스가 계속 제공), 저장소, 계정 안의 데이터, 컨테이너의 데이터는 남습니다.

계정에 있는 Claude Code와 그 세션, 파일은 영향을 받지 않습니다.

SELinux가 켜진 운영 체제에서는 파일 공유가 시스템 스위치 `samba_export_all_rw`를 켰습니다. `sudo nagent service uninstall`을 실행한 뒤에도 이 스위치는 켜져 있습니다. 끄려면 아래 명령을 실행합니다.

```bash
sudo setsebool -P samba_export_all_rw off
```

## 설치 직후 상태로 되돌리기

프로그램을 제거하지 않고 설치 직후 상태로만 되돌리려면 아래 명령을 실행합니다. 각 명령은 먼저 `[y/N]`을 표시하며, `--yes`를 붙이면 표시하지 않습니다. Windows에서는 관리자 PowerShell에서 `sudo`를 빼고 실행합니다.

- `sudo nhub reset network`는 네트워크를 이 컴퓨터에 돌려주고 패널을 중지합니다. 구성은 바뀌지 않습니다.
- `sudo nhub reset all`은 구성을 예제로 되돌리고 서비스를 중지합니다. 보관함 키, 허브 키, 패널 인증서도 삭제합니다. 그 뒤 `sudo nhub setup`을 실행해 다시 설정하며, 모든 기기는 새 링크로 다시 참가해야 합니다.

## 제거 후 남는 내용

더 이상 필요 없으면 직접 삭제합니다. 아래 표의 `<part>`는 `hub`, `agent` 또는 `client`입니다.

| 내용                             | Linux                           | macOS                                                 | Windows                                 |
| -------------------------------- | ------------------------------- | ----------------------------------------------------- | --------------------------------------- |
| 구성                             | `/etc/neutrino/<part>`          | `/Library/Application Support/Neutrino/<part>/config` | `C:\ProgramData\Neutrino\<part>\config` |
| 상태                             | `/var/lib/neutrino/<part>`      | `/Library/Application Support/Neutrino/<part>/state`  | `C:\ProgramData\Neutrino\<part>\state`  |
| 로그                             | `/var/log/neutrino/<part>`      | `/Library/Logs/Neutrino/<part>`                       | `C:\ProgramData\Neutrino\<part>\log`    |
| 계정별 클라이언트 구성           | `~/.config/neutrino/client`     | `~/Library/Application Support/Neutrino/client`       | `%APPDATA%\Neutrino\client`             |
| CloudCLI, Codeg, SiYuan의 데이터 | `~/.local/share/neutrino/agent` | `~/Library/Application Support/Neutrino/agent`        | `%LOCALAPPDATA%\Neutrino\agent`         |

Windows에서는 설치 프로그램이 `C:\ProgramData\Neutrino` 아래의 디렉터리를 확인합니다. 어떤 디렉터리를 다른 계정이 만들었거나 그 디렉터리가 링크이면, 설치 프로그램은 그 이름을 바꾼 뒤 디렉터리를 새로 만듭니다. 따라서 디렉터리 연결(junction)로 이 디렉터리들을 다른 드라이브로 옮길 수 없습니다.
