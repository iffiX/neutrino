---
description: "Neutrino 허브는 내 서버에서 실행되는 frps에 연결합니다. 집에 공인 IP가 없어도 휴대폰과 노트북이 밖에서 집으로 연결되고, 게스트도 공유 링크를 열 수 있습니다."
---

# 자체 frp 서버

자체 frp 서버는 기기가 내 frps를 거쳐 허브에 연결하는 외부 접속 방식입니다. frp는 오픈 소스 포트 포워딩 프로그램이고, frps는 그 서버 쪽 프로그램입니다. 허브는 frpc를 실행해 frps에 로그인하고, frps에 TCP 포트 하나를 열게 합니다. 기기는 이 포트에 연결해 허브에 접속합니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

기기와 허브 사이의 내용은 암호화되어 있어 frps가 읽을 수 없습니다. 외부 네트워크의 게스트도 공유 링크를 열 수 있습니다. 공인 주소가 있는 서버가 한 대 있어야 하고, 그 서버에 프로그램을 설치하고 방화벽 설정을 바꿀 수 있어야 합니다. 허브는 이 서버에서 어떤 명령도 실행하지 않으므로 아래 설정은 직접 해야 합니다.

## 서버에서 frps 실행

아래는 Linux 서버를 예로 듭니다. frps는 7000 포트에서 frpc 로그인을 받고, 허브가 열게 하는 외부 포트는 8443입니다.

1. frp [릴리스 페이지](https://github.com/fatedier/frp/releases)를 열고 서버 운영 체제에 맞는 압축 파일을 다운로드하고 압축을 풉니다. 허브에 들어 있는 frpc는 0.71.1 버전이므로 아래 명령은 같은 버전의 amd64 패키지를 씁니다. ARM 서버라면 arm64 패키지로 바꿉니다.

   ```bash
   curl -LO https://github.com/fatedier/frp/releases/download/v0.71.1/frp_0.71.1_linux_amd64.tar.gz
   tar -xzf frp_0.71.1_linux_amd64.tar.gz
   sudo install frp_0.71.1_linux_amd64/frps /usr/local/bin/frps
   sudo mkdir -p /etc/frp
   ```

1. 토큰을 하나 만들고 출력된 문자열을 복사합니다. 허브와 frps는 이 토큰으로 서로를 확인합니다.

   ```bash
   openssl rand -hex 16
   ```

1. `/etc/frp/frps.toml`을 새로 만들고 아래 세 줄을 넣습니다. `<token>`은 앞 단계의 토큰으로 바꿉니다. `allowPorts`는 frpc가 8443 포트만 열 수 있게 합니다.

   ```toml
   bindPort = 7000
   auth.token = "<token>"
   allowPorts = [{ single = 8443 }]
   ```

1. `/etc/systemd/system/frps.service`를 새로 만듭니다. 서버가 부팅하면 frps가 시작되고, frps가 멈추면 자동으로 다시 시작됩니다.

   ```ini
   [Unit]
   Description=frps
   After=network-online.target

   [Service]
   ExecStart=/usr/local/bin/frps -c /etc/frp/frps.toml
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

1. frps를 시작합니다.

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now frps
   ```

1. TCP 7000과 TCP 8443을 허용합니다. 서버의 방화벽과 공급업체 콘솔의 보안 그룹 모두에서 허용해야 합니다. 서버가 ufw를 쓴다면 아래 명령을 실행합니다.

   ```bash
   sudo ufw allow 7000/tcp
   sudo ufw allow 8443/tcp
   ```

## 패널에서 frps 연결

1. 패널 왼쪽 사이드바에서 **외부 접속**을 선택하고 **외부 접속 추가**를 누릅니다. **자체 frp 서버**를 선택한 다음 창 아래쪽의 **닫기**를 누릅니다.

   ![외부 접속 추가 목록, 자체 frp 서버가 빨간색으로 표시됨](/guide/en/access_frps_01_add.webp)

1. **자체 frp 서버** 카드의 **사용** 스위치를 켜고 **외부 접속 적용**을 누릅니다.

   ![자체 frp 서버 카드의 사용 스위치가 빨간색으로 표시됨](/guide/en/access_frps_02_enable.webp)

1. 카드 아래에 **상태**와 **설정**이 나타나고, 상태는 **구성되지 않음**으로 표시됩니다.

   ![상태 섹션에 구성되지 않음이 표시됨](/guide/en/access_frps_03_status.webp)

1. **서버 주소**에 서버의 호스트 이름이나 IP 주소를 입력합니다. **서버 포트**는 frps의 `bindPort`이므로 7000으로 둡니다. **외부 포트**는 `allowPorts`에 넣은 포트이므로 8443으로 둡니다. 그런 다음 **토큰**에 frps의 토큰을 붙여 넣습니다.

   ![서버 주소 입력란이 빨간색으로 표시됨](/guide/en/access_frps_10_host.webp "서버 주소를 입력합니다")
   ![토큰 행이 빨간색으로 표시됨](/guide/en/access_frps_11_token.webp "토큰을 붙여 넣습니다")

1. frpc와 frps 사이의 연결에 TLS를 한 겹 더 씌우려면 **TLS**를 켭니다. frps는 기본으로 TLS 연결과 일반 연결을 모두 받습니다. 그런 다음 **자체 frp 서버 적용**을 누릅니다.

   ![TLS 스위치가 빨간색으로 표시됨](/guide/en/access_frps_12_tls.webp "TLS를 켭니다")
   ![자체 frp 서버 적용 버튼이 빨간색으로 표시됨](/guide/en/access_frps_13_apply.webp "자체 frp 서버 적용을 누릅니다")

1. 상태가 **연결됨**으로 바뀔 때까지 기다립니다. 1분 안에 결과가 나옵니다. **클라이언트 연결 주소**는 기기가 쓰는 주소입니다.

   ![상태가 연결됨으로 표시됨, 클라이언트 연결 주소는 예시](/guide/en/access_frps_14_connected.webp)

각 상태의 의미는 다음과 같습니다. 상태에 나오는 '노드'는 내 frps입니다.

| 상태                      | 의미                                                                                         |
| ------------------------- | -------------------------------------------------------------------------------------------- |
| **구성되지 않음**         | 아직 **서버 주소**를 입력하지 않음                                                           |
| **보관함 잠김**           | 허브가 저장된 토큰을 읽을 수 없음                                                            |
| **로컬 포트 사용 중**     | 허브가 frpc용으로 남겨 둔 로컬 포트를 다른 프로그램이 쓰고 있음                              |
| **연결 중**               | 첫 확인이 아직 끝나지 않음. 1분 안에 결과가 나옴                                             |
| **연결됨**                | 외부 네트워크에서 이 허브에 연결할 수 있음                                                   |
| **노드가 터널을 거부함**  | frps가 외부 포트를 열지 않음. 예를 들어 포트가 `allowPorts`에 없음                           |
| **공개 포트 닫힘**        | frpc는 실행 중이지만 외부 네트워크에서 외부 포트에 연결할 수 없음. 방화벽과 보안 그룹을 확인 |
| **노드 로그인 실패**      | frps가 이 토큰을 받아들이지 않음                                                             |
| **노드에 연결할 수 없음** | 허브가 frps의 `bindPort`에 연결할 수 없거나, 연결이 끊김                                     |

상태가 정상이 아니면 아래에 frpc의 마지막 출력 한 줄이 표시됩니다. 해결 방법은 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.

## 연결 확인

이미 참가한 기기는 이 주소를 자동으로 받으므로 다시 참가할 필요가 없습니다. 휴대폰의 Wi-Fi를 끄고 모바일 데이터로 클라이언트를 연 다음, 허브 행에서 **세부 정보**를 누릅니다. **각 경로**의 **자체 frp 서버** 행에 **핸드셰이크 완료**가 표시되면 구성에 성공한 것입니다.

![클라이언트 세부 정보의 각 경로, 자체 frp 서버 행이 빨간색으로 표시됨](/guide/en/access_frps_60_client_paths.webp)

## 이후 관리

- **외부 포트 바꾸기:** 먼저 `frps.toml`의 `allowPorts`에 새 포트를 추가하고 frps를 다시 시작합니다. 방화벽에서 새 포트를 허용한 다음 패널의 **외부 포트**를 바꿉니다.
- **토큰 바꾸기:** `frps.toml`을 고치고 frps를 다시 시작합니다. 그런 다음 패널에서 **바꾸기**를 누르고, 새 토큰을 입력한 뒤 **자체 frp 서버 적용**을 누릅니다.
- **잠시 중지:** 카드의 **사용**을 끄고 **외부 접속 적용**을 누릅니다. 설정은 그대로 남습니다.
- **허브 여러 대가 frps 한 대를 함께 쓰기:** 허브마다 다른 외부 포트를 씁니다. 예를 들어 8443과 8444입니다. 두 포트를 모두 `allowPorts`에 `[{ single = 8443 }, { single = 8444 }]`처럼 넣고 frps를 다시 시작합니다. 그런 다음 새 포트를 허용합니다.
