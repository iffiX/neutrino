---
description: "Neutrino 허브의 nclient 명령으로 Windows, macOS, Linux의 명령줄에서 앱, 터미널, SSH, 파일, 원격 데스크톱을 열 수 있으며, 스크립트에서도 쓸 수 있습니다."
---

# nclient 명령

`nclient`는 클라이언트의 명령줄 프로그램입니다. 창에서 할 수 있는 작업은 모두 터미널과 스크립트에서 이 프로그램으로 할 수 있습니다.

`nclient`는 클라이언트와 함께 설치되며, 휴대폰에는 없습니다. 내 계정으로 실행합니다. `sudo`를 붙이면 `root_refused`를 반환합니다.

`nclient gui`를 제외한 모든 명령은 클라이언트가 실행 중이어야 합니다. 클라이언트가 실행 중이 아니면 명령은 1과 `client_not_running`을 반환하며, 이때는 먼저 `nclient gui`로 클라이언트를 엽니다. 도움말과 메시지는 항상 영어이며, 클라이언트의 언어는 창에만 적용됩니다. 아래 출력은 모두 실제로 실행한 결과이며, 머신 이름은 `my-computer`입니다.

명령의 각 단계 뒤에 `-h`를 붙이면 도움말을 볼 수 있습니다. 예를 들면 다음과 같습니다.

```bash
nclient settings -h
```

```text
Usage: nclient settings <command> [arguments]

The client's own settings, the same as the Settings page.

  show         every setting and its value
  set          change one

Example: nclient settings set language zh-CN
```

## 전역 옵션

이 옵션은 하위 명령 앞에 씁니다. 표의 꺾쇠괄호 안에서 hub는 허브 이름이나 번호, link는 참가 링크, app은 앱 이름, system은 머신 이름, account는 계정 이름, file은 파일 경로로 바꿉니다.

| 옵션           | 기능                                                                                       |
| -------------- | ------------------------------------------------------------------------------------------ |
| `-h`, `--help` | 이 단계의 도움말을 표시합니다                                                              |
| `--version`    | 클라이언트 버전을 출력합니다                                                               |
| `--hub <hub>`  | 허브 여러 개에 참가했을 때 이 명령을 적용할 허브를 지정합니다. 허브가 하나면 쓰지 않습니다 |

## 클라이언트 자체

| 명령           | 기능                                                                       |
| -------------- | -------------------------------------------------------------------------- |
| `nclient gui`  | 클라이언트를 실행하고 창을 엽니다. 이미 실행 중이면 창을 앞으로 가져옵니다 |
| `nclient quit` | 창을 닫고, 모든 포워딩을 닫고, 모든 공유를 마운트 해제합니다               |

## hub: 허브

`nclient hub list`는 허브마다 한 줄씩 번호, 이름, 연결 상태, 연결 방식, 왕복 시간을 표시합니다.

```bash
nclient hub list
```

```text
1  my-computer  Connected · LAN · 0 ms
```

연결 방식은 LAN, NetBird, EasyTier, Tailscale, Own frp server, SakuraFrp, OpenFrp, ChmlFrp, SSH relay, Direct, Cloudflare로 표시됩니다. DDNS 주소로 연결하면 Direct로 표시됩니다.

| 명령                                                              | 기능                                                                                                                                                                                                                |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient hub list`                                                | 각 허브와 상태를 나열합니다                                                                                                                                                                                         |
| `nclient hub join '<link>'`                                       | 패널의 **새 클라이언트 링크**로 만든 링크로 참가합니다. 링크는 한 번만 쓸 수 있고 30분 동안 유효합니다                                                                                                              |
| `nclient hub leave <hub> [--yes]`                                 | 포워딩을 닫고, 공유를 마운트 해제하고, 가상 네트워크에서 나가고, 바인딩을 삭제합니다. 실행하기 전에 `[y/N]` 확인을 표시합니다                                                                                       |
| `nclient hub open <hub>`                                          | 브라우저에서 패널을 엽니다. 이 클라이언트에 패널 권한이 있어야 합니다                                                                                                                                               |
| `nclient hub show <hub>`                                          | 허브의 **세부 정보**를 출력합니다. 연결, 오늘의 기능별 사용량, 각 경로의 결과, 마지막 테스트 요약이 나옵니다                                                                                                        |
| `nclient hub set <hub> --path <path>=on\|off`                     | 경로 하나를 켜거나 끄며, 여러 번 쓸 수 있습니다. 경로는 `lan`, `netbird`, `easytier`, `tailscale`, `frps`, `sakurafrp`, `openfrp`, `chmlfrp`, `ssh_relay`, `direct`, `cloudflare`입니다. 하나 이상 켜 두어야 합니다 |
| `nclient hub set <hub> --auto-connect on\|off`                    | **시작 시 사용**을 켜거나 끕니다. 한 번에 허브 하나만 켤 수 있습니다                                                                                                                                                |
| `nclient hub test <hub> [--traffic 1\|10\|100] [--export <file>]` | 성능 테스트를 실행하고 끝나면 요약표를 출력합니다. `--traffic`은 경로당 트래픽(MB)이며 기본값은 10입니다. `--export`는 JSON 보고서를 파일에 씁니다                                                                  |

`<hub>`에는 이름을 써도 되고 `nclient hub list`의 번호를 써도 됩니다. 잘못 쓰면 명령이 사용할 수 있는 허브를 나열합니다.

```bash
nclient hub leave 9
```

```text
no hub named 9; there are: my-computer
```

## app: 앱

먼저 `nclient app list`로 앱 목록을 확인합니다. 머신마다 그 아래에 앱이 한 줄씩 나오며, 출처와 사용 여부가 표시됩니다. 그 아래에는 각 항목과 로컬 주소가 나옵니다.

```bash
nclient app list
```

```text
my-computer
  whoami  declared  not in use
    8088  web  http://whoami.my-computer.localhost:24110/
```

앱을 사용하려면 `use`를 실행합니다. 이 앱의 항목마다 포워딩을 열고 로컬 주소를 출력합니다. 이 주소를 브라우저나 프로그램에 입력합니다.

```bash
nclient app use whoami
```

```text
forwarding http://whoami.my-computer.localhost:24110/
```

다 쓴 뒤에는 `stop`을 실행합니다.

```bash
nclient app stop whoami
```

```text
stopped whoami
```

앱을 사용하고 있지 않으면 `open`으로 열 수 없고, 명령은 1을 반환합니다.

```bash
nclient app open whoami
```

```text
use the app first: nclient app use
```

| 명령                                          | 기능                                                                                          |
| --------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `nclient app list`                            | 머신별로 앱, 출처, 항목, 로컬 주소, 사용 여부를 나열합니다                                    |
| `nclient app use <app>`                       | 각 항목의 포워딩을 열고 로컬 주소를 출력합니다                                                |
| `nclient app open <app>`                      | 브라우저에서 첫 번째 웹 항목을 엽니다                                                         |
| `nclient app stop <app>`                      | 이 앱의 포워딩을 닫습니다                                                                     |
| `nclient app set <app> --port <entry>=<port>` | 항목 하나의 로컬 포트를 고정하며, 여러 번 쓸 수 있습니다. 포트를 비우면 기본값으로 돌아갑니다 |

두 머신에 이름이 같은 앱이 있으면 머신 이름을 앞에 붙여 `<system>/<app>`으로 씁니다.

웹 항목의 주소는 `<app>.<system>.localhost:<port>`입니다. macOS에서 에이전트가 설치한 앱은 `127.0.0.1:<port>`이고, 선언한 앱, Gitea, 컨테이너의 웹 페이지는 `[::1]:<port>`입니다. 포트 항목의 주소는 `127.0.0.1:<port>`입니다. 포트는 24000~31999 사이이며, 처음 할당된 뒤에는 바뀌지 않습니다.

## ssh

`nclient ssh list`는 SSH를 켠 머신과 사용 설정된 계정을 나열합니다. 첫 번째 계정이 기본 계정이며, 계정 뒤에 로컬 주소가 나옵니다.

```bash
nclient ssh list
```

```text
my-computer  lab 127.0.0.1:26261
```

| 명령                                                   | 기능                                                                                                                                                                            |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient ssh list`                                     | 머신, 계정, 로컬 주소를 나열합니다                                                                                                                                              |
| `nclient ssh open [<account>@]<system> [-- <command>]` | 머신에 로그인합니다. `--`를 쓰면 그 명령만 실행하고 종료 코드를 그대로 반환합니다                                                                                               |
| `nclient ssh config show`                              | `~/.ssh/neutrino_config`의 경로와 내용을 출력합니다                                                                                                                             |
| `nclient ssh config install`                           | `~/.ssh/config` 맨 앞에 `Include` 한 줄을 추가합니다. 그 뒤 ssh, scp, VS Code에서 `<system>.nt`를 바로 쓸 수 있습니다                                                           |
| `nclient ssh config uninstall`                         | 그 `Include` 줄을 제거합니다. Neutrino 허브 자체의 구성 파일은 삭제하지 않습니다                                                                                                |
| `nclient ssh proxy`                                    | `ProxyCommand`가 호출하며, 직접 실행하지 않습니다                                                                                                                               |
| `nclient ssh jump list`                                | 점프 호스트를 나열합니다. 이름, `[<account>@]<host>:<port>`, 거치는 머신, 키 파일이 나옵니다                                                                                    |
| `nclient ssh jump add <name> <host> --via <system>`    | 점프 호스트를 추가합니다. **SSH** 페이지의 **추가**와 같습니다. `--port`(기본값 22), `--account`, `--key`를 붙일 수 있습니다                                                    |
| `nclient ssh jump edit <name>`                         | 점프 호스트에서 지정한 항목만 바꿉니다. `--name`, `--host`, `--port`, `--via`, `--account`, `--key`를 쓸 수 있습니다. `--account`나 `--key`를 빈 값으로 주면 그 항목을 없앱니다 |
| `nclient ssh jump remove <name>`                       | 점프 호스트와 그 구성을 삭제합니다                                                                                                                                              |

다음 명령은 점프 호스트 `server1`을 추가합니다.

```bash
nclient ssh jump add server1 server1.example.org --via my-computer --account alice
```

```text
saved server1
```

이 프로그램들의 연결 방법과 점프 호스트 사용법은 [SSH 연결](/ko/access/ssh)을 참조하십시오.

## terminal: 터미널

명령 하나를 실행하고 바로 돌아오려면 `exec`을 씁니다. 입력, 출력, 종료 코드를 그대로 반환하므로 스크립트에 넣기 좋습니다.

```bash
nclient terminal exec my-computer -- uname -sr
```

```text
Linux 5.15.0-198-generic
```

| 명령                                          | 기능                                                                              |
| --------------------------------------------- | --------------------------------------------------------------------------------- |
| `nclient terminal list <system>`              | 머신의 세션을 나열합니다                                                          |
| `nclient terminal open <system>`              | 새 셸을 엽니다. 셸을 나가면 끝납니다                                              |
| `nclient terminal attach <system> <session>`  | 실행 중인 세션에 연결합니다. Ctrl+]를 누르면 연결이 끊기고 세션은 계속 실행됩니다 |
| `nclient terminal exec <system> -- <command>` | 명령 하나를 실행합니다                                                            |
| `nclient terminal set <system> <session>`     | 세션을 바꿉니다. `--persist on\|off`, `--share on\|off`를 쓸 수 있습니다          |
| `nclient terminal stop <system> <session>`    | 세션과 그 안의 프로그램을 끝냅니다                                                |

`--account`는 사용 설정된 계정을 고르며, 기본값은 이 머신의 기본 계정입니다. `open`과 `exec`에서 모두 쓸 수 있습니다. `exec`에 `--tty`를 붙이면 명령에 터미널을 할당합니다. htop이나 vim에는 이 옵션이 필요합니다.

`exec`은 원격 명령의 종료 코드를 반환합니다. 125는 거부, 126은 이 머신을 제공하는 허브가 없다는 뜻입니다. 머신 이름을 잘못 쓰면 **no machine named lab-gpu; there are: my-computer**를 표시하고 126을 반환합니다.

## file: 파일

| 명령                                      | 기능                                                                                                                                                 |
| ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient file list`                       | 머신별로 공유를 나열합니다. 공유 이름, 로컬 마운트 위치, 마운트 상태가 나옵니다                                                                      |
| `nclient file mount <system>[/<share>]`   | 비밀번호 입력 없이 마운트합니다. 기본 위치는 `~/remote/<system>-<share>`이며, Windows에서는 비어 있는 첫 번째 드라이브 문자입니다                    |
| `nclient file unmount <system>[/<share>]` | 마운트 해제합니다. 폴더 공유를 여러 계정으로 마운트했으면 `--account`로 지정합니다                                                                   |
| `nclient file open <system>[/<share>]`    | 마운트된 공유를 운영 체제의 파일 관리자로 엽니다. 마운트되지 않았으면 **mount the share first: nclient file mount** 메시지를 표시하고 1을 반환합니다 |

`nclient file mount`에는 다음 옵션도 있습니다. `--account`는 계정, `--path`는 디렉터리(Linux, macOS), `--drive`는 드라이브 문자(Windows)를 고릅니다. `nclient file open`에서도 `--account`로 계정을 고를 수 있습니다.

## ai

| 명령              | 기능                                                                                                                 |
| ----------------- | -------------------------------------------------------------------------------------------------------------------- |
| `nclient ai show` | AI 도구마다 한 줄씩, 도구가 가리키는 게이트웨이 주소와 그 주소가 허브의 게이트웨이인지 도구 자체 설정인지 표시합니다 |
| `nclient ai set`  | **AI** 페이지의 **구성**에서 켠 도구에 허브의 AI 게이트웨이를 기록합니다. 다시 실행하면 새로 고칩니다                |

에이전트를 설치한 컴퓨터에서는 이 두 명령을 쓰지 않고, 패널의 머신 페이지에서 설정합니다. [AI 게이트웨이](/ko/hub/ai_gateway)를 참조하십시오. 이때 `nclient ai show`의 출력 아래에 다음 줄이 추가됩니다.

```text
This is a managed device: set its AI tools on the hub's panel, on its machine page.
```

## rdp: 원격 데스크톱

| 명령                           | 기능                                                                              |
| ------------------------------ | --------------------------------------------------------------------------------- |
| `nclient rdp list`             | 데스크톱을 공유하는 머신을 나열합니다. 화면 앞의 사용자와 보는 사람 수가 나옵니다 |
| `nclient rdp connect <system>` | 뷰어를 엽니다. 클라이언트가 비밀번호를 자동으로 가져옵니다                        |

## settings: 설정

`nclient settings show`는 항목마다 한 줄씩 항목 이름, 설정된 값, 고를 수 있는 값을 표시합니다.

```bash
nclient settings show
```

```text
language        zh-CN  en, zh-CN, zh-TW, ja, ko, tr, ru, de
theme           system  system, dark, light
overlay_routes  off  on, off
ssh_include     off  on, off
```

항목 하나를 바꾸려면 `nclient settings set` 뒤에 항목 이름과 값을 붙여 실행합니다(예: `nclient settings set theme dark`). `overlay_routes`는 **설정** 페이지 **네트워크** 카드의 **이 가상 네트워크의 경로 수락 시도**이며, 기본값은 `off`입니다. `ssh_include`는 **SSH** 페이지의 **SSH 프로그램으로 머신에 직접 연결** 스위치입니다.

## update: 업데이트

| 명령                             | 기능                                                                                                                                                                             |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient update check`           | 배포 사이트에서 새 버전 클라이언트를 확인하고, 이 클라이언트의 버전을 출력합니다. 새 버전이 있으면 그 버전 번호도 출력합니다                                                     |
| `nclient update install [--yes]` | 새 버전 클라이언트를 다운로드해 `SHA256SUMS`로 검증한 뒤 운영 체제의 설치 프로그램에 넘깁니다. 설치 프로그램이 관리자 권한을 요청합니다. 실행하기 전에 `[y/N]` 확인을 표시합니다 |

## 권한과 확인

컴퓨터 한 대에서는 한 번에 한 계정의 클라이언트만 실행됩니다. 이 컴퓨터에서 다른 계정의 클라이언트가 실행 중이면 명령은 `client_held`를 반환합니다.

실행하기 전에 `[y/N]` 확인을 표시하는 명령은 `nclient hub leave`와 `nclient update install`뿐입니다. 나머지 명령은 바로 실행됩니다.
