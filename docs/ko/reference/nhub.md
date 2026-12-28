---
description: "Neutrino 허브에서는 허브가 설치된 컴퓨터에서 nhub 명령으로 설치, 설정, 백업, 문제 해결을 합니다."
---

# nhub 명령

`nhub`는 Neutrino 허브에 포함된 명령이며 허브 설치 패키지와 함께 설치됩니다. 패널이 열리지 않을 때 허브가 설치된 컴퓨터의 터미널에서 이 명령으로 허브를 복구할 수 있습니다.

아래 명령은 모두 허브가 설치된 컴퓨터에서 실행합니다. Linux와 macOS에서는 관리자 권한이 필요한 명령 앞에 `sudo`를 붙입니다. Windows에서는 관리자 터미널을 열어 실행하며 `sudo`는 쓰지 않습니다. 권한이 부족하면 명령이 실행할 명령줄을 출력합니다.

어느 단계의 명령이든 뒤에 `-h`를 붙이면 도움말을 볼 수 있습니다. 도움말은 영어입니다.

## 자주 쓰는 명령

각 서비스가 실행 중인지 확인하려면 `nhub status`를 실행합니다. 이 명령에는 관리자 권한이 필요하지 않습니다.

Linux에서는 서비스마다 한 줄이 표시됩니다. `running, enabled`는 실행 중이며 부팅할 때 시작하는 상태입니다. `not installed`는 이 기능을 한 번도 켜지 않은 상태입니다. macOS와 Windows에서는 한 줄만 표시됩니다.

```bash
nhub status
```

```text
  xray: running, enabled
  router: running, enabled
  transport: running, enabled
  dnsmasq: running, enabled
  web: running, enabled
  cliproxyapi: running, enabled
  netbird: stopped, disabled
  easytier: stopped, disabled
  tailscale: not installed
  relay: not installed
  frps: not installed
  sakurafrp: not installed
  openfrp: not installed
  chmlfrp: not installed
  cloudflared: not installed
```

각 줄이 가리키는 서비스는 [서비스 이름](#서비스-이름)을 참조하십시오.

패널 주소를 잊었다면 다음 명령을 실행합니다. 이 명령은 주소만 출력하고 브라우저를 열지 않습니다. `sudo`를 붙이면 구성에 있는 주소와 설정 토큰을 출력합니다. 붙이지 않으면 아래에 안내를 한 줄 더 출력합니다.

```bash
nhub open --print
```

```text
http://192.168.1.20:8080/
for the panel's configured address and the setup token, run: sudo nhub open --print
```

패널 비밀번호를 잊었다면 `sudo nhub reset password`를 실행합니다. 명령이 먼저 확인 질문을 표시합니다. `y`로 답한 뒤 새 비밀번호를 입력합니다. 이때 모든 사용자가 로그아웃되며 다른 설정은 바뀌지 않습니다.

비밀번호를 여러 번 잘못 입력해 패널이 잠겼다면 `sudo nhub unlock`을 실행합니다. 이 명령은 패널 로그인 잠금과 SSH 차단을 해제합니다.

## 전체 명령

아래 순서는 `nhub -h`와 같습니다. 표의 꺾쇠괄호 안에서 file은 파일 경로, name은 서비스 이름, interface는 포트 이름으로 바꿉니다. part는 구성의 한 부분, target은 재설정 대상으로 바꿉니다.

| 명령                  | 동작                                                                                                                                      | 옵션                                                                               |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `nhub setup`          | 이 머신을 처음 설정하며 한 번만 실행합니다. 보통 브라우저의 마법사를 쓰고 이 명령은 쓰지 않습니다.                                        | `--stdin`, `--json <file>`: JSON 파일 하나를 전체 답으로 읽습니다.                 |
| `nhub run`            | 포그라운드에서 프로세스 하나를 실행합니다. 서비스 관리자가 호출하므로 직접 실행하지 않습니다.                                             | `--only-<name>`                                                                    |
| `nhub open`           | 브라우저로 패널을 엽니다. 아직 설정하지 않았으면 마법사를 엽니다.                                                                         | `--print`: 주소만 출력합니다.                                                      |
| `nhub start`          | 사용 설정된 모든 서비스를 시작합니다.                                                                                                     | `--yes`, `--only-<name>`, `--interface <interface>`                                |
| `nhub stop`           | 허브가 실행하는 서비스를 중지합니다. 서비스는 다음 부팅 때 다시 시작합니다. Linux에서는 NetBird, EasyTier, Tailscale을 중지하지 않습니다. | `--yes`, `--only-<name>`, `--interface <interface>`                                |
| `nhub status`         | 각 서비스의 실행 여부를 표시합니다.                                                                                                       | 없음                                                                               |
| `nhub service run`    | Windows 서비스 관리자가 호출하는 진입점입니다. 직접 실행하지 않습니다.                                                                    | 없음                                                                               |
| `nhub apply`          | `config/`에서 모든 구성을 다시 생성하고 검증한 뒤 적용합니다.                                                                             | `--dry-run`: 생성과 검증만 하고 적용하지 않습니다. `--skip-apply`, `--only <part>` |
| `nhub unlock`         | 패널 로그인 잠금과 SSH 차단을 해제합니다.                                                                                                 | 없음                                                                               |
| `nhub reset <target>` | 한 부분을 설치 직후 상태로 되돌립니다. 대상은 아래에 있습니다.                                                                            | `--yes`, `--stdin`                                                                 |
| `nhub update`         | 최신 릴리스를 설치합니다. 새 버전이 응답하지 않으면 이전 버전을 복원합니다.                                                               | `--yes`, `--package <file>`: 이 파일을 설치합니다.                                 |
| `nhub vault rekey`    | 보관함 암호 문구를 바꿉니다. 이전 백업은 계속 이전 암호 문구를 사용합니다.                                                                | `--stdin`                                                                          |

전역 옵션은 `--version`과 `--dev` 두 가지입니다.

- `--version`은 버전을 출력합니다.
- `--dev`는 하위 명령 앞에 쓰며, 소스 디렉터리에서 실행할 때 사용합니다.

## reset 대상

`sudo nhub reset`을 대상 없이 실행하면 재설정할 수 있는 항목만 나열하고 아무 작업도 하지 않습니다. 다음은 실제 출력이며 반환 값은 2입니다.

```bash
sudo nhub reset
```

```text
nhub reset <target>, where target is one of:

  all       every module's config, the panel password, and the keys and tokens this box collected; stops the hub's services too
  network   hands the machine's network back (the firewall, the engines, the resolver) and changes no config; removing the package runs it
  password  the panel password, leaving every other setting alone

Nothing was reset.
```

| 대상       | 동작                                                                                                                                 | 다음 단계                                                |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------- |
| `password` | 패널 비밀번호를 바꾸고 모든 사용자를 로그아웃합니다. `--stdin`을 붙이면 표준 입력에서 새 비밀번호를 읽습니다.                        | 새 비밀번호로 로그인합니다.                              |
| `network`  | 이 머신의 네트워크를 운영 체제에 돌려줍니다. 구성은 바꾸지 않으며 패널은 중지됩니다.                                                 | 네트워크가 복구되면 `sudo nhub start`를 실행합니다.      |
| `all`      | 허브가 Cloudflare에 만든 터널과 그 DNS 레코드를 삭제합니다. 구성을 모두 예시로 되돌리고 비밀번호와 키를 지운 뒤 서비스를 중지합니다. | `sudo nhub setup`을 실행하거나 마법사를 다시 완료합니다. |

`nhub reset all`을 실행한 뒤에는 허브 키가 바뀌므로 모든 에이전트와 클라이언트가 새 링크로 다시 참가해야 합니다. `all`은 다음 외부 접속 데이터도 지웁니다.

- 가상 네트워크: NetBird의 ID와 Tailscale의 노드 키. tailnet에 있던 허브 기기는 Tailscale 콘솔에 계속 표시되므로 콘솔에서 삭제할 수 있습니다.
- frp: 자체 frp 서버, SakuraFrp, OpenFrp, ChmlFrp 각각의 frpc 구성 파일. 이 파일에는 계정 또는 서버의 토큰이 들어 있습니다.
- DDNS: 공급업체 쪽의 DNS 레코드는 삭제하지 않습니다.
- Cloudflare Tunnel: 먼저 터널과 DNS 레코드를 삭제한 뒤 API 토큰을 지웁니다. Cloudflare가 거부하거나 응답하지 않으면 명령이 원인을 출력하고 재설정을 계속합니다.

## 서비스 이름

시작하거나 중지할 때 `--only-<name>`을 붙이면 서비스 하나만 다룹니다. 예를 들면 `sudo nhub stop --only-web`입니다. 이 옵션은 Linux에서만 제공됩니다. `nhub status`에 나오는 이름도 이와 같습니다.

`--only-` 없이 `nhub stop`을 실행하면 먼저 패널을 중지합니다. 다음으로 연결 포트를 외부에 게시하는 프로그램인 각 frpc, SSH 릴레이, cloudflared를 중지합니다. 마지막으로 연결 포트와 나머지 서비스를 중지합니다.

| 이름                                      | 의미                                                                           |
| ----------------------------------------- | ------------------------------------------------------------------------------ |
| `web`                                     | 패널                                                                           |
| `transport`                               | 연결 포트. 클라이언트와 에이전트가 모두 여기에 연결합니다.                     |
| `netbird`, `easytier`, `tailscale`        | 세 가지 가상 네트워크. `nhub status`에만 나오며 `--only-` 뒤에 쓸 수 없습니다. |
| `frps`, `sakurafrp`, `openfrp`, `chmlfrp` | 자체 frp 서버, SakuraFrp, OpenFrp, ChmlFrp 각각의 frpc                         |
| `relay`                                   | SSH 릴레이                                                                     |
| `cloudflared`                             | Cloudflare Tunnel의 cloudflared                                                |
| `cliproxyapi`                             | AI 게이트웨이                                                                  |
| `dnsmasq`, `router`                       | DNS와 라우팅                                                                   |
| `xray`                                    | 출구 프로그램                                                                  |
| `supplicant`, `dhcpcd`                    | 포트별로 실행합니다. `--interface <interface>`도 붙여야 합니다.                |

`nhub apply --only` 뒤에는 `router`, `dnsmasq`, `cliproxyapi`, `overlay`, `transport`, `xray`를 쓸 수 있습니다.

## 권한, 확인, 반환 값

`nhub status`와 `nhub run`을 제외한 모든 명령에는 관리자 권한이 필요합니다. 예외로 `nhub open`은 패널이 실행 중이면 관리자 권한이 필요하지 않으며, `nhub open --print`도 마찬가지입니다.

`nhub start`, `nhub stop`, `nhub reset <target>`, `nhub update`는 먼저 `[y/N]`을 표시하고 `y`로 답해야 실행합니다. `--yes`를 붙이면 표시하지 않습니다. 터미널이 없고 `--yes`도 붙이지 않으면 명령은 아무 작업도 하지 않으므로, 스크립트에 쓸 때는 `--yes`를 붙여야 합니다.

| 반환 값 | 의미                                      |
| ------- | ----------------------------------------- |
| 0       | 완료                                      |
| 1       | no로 답했거나 어느 단계가 실패했습니다.   |
| 2       | 권한이 부족하거나 대상을 쓰지 않았습니다. |
| 130     | Ctrl-C를 눌렀습니다.                      |
