---
description: "Neutrino 허브가 NetBird를 연결해 휴대폰, 노트북, 집 컴퓨터를 하나로 묶습니다. 공인 IP가 없어도 밖에서 접속할 수 있습니다."
---

# NetBird

NetBird는 기기들을 하나의 가상 네트워크로 묶는 소프트웨어입니다. 허브와 기기가 같은 가상 네트워크에 참가하고, 기기는 가상 네트워크 안의 허브 주소로 연결합니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

| 무료 계정 할당량 | 값                                     |
| ---------------- | -------------------------------------- |
| 사용자           | 최대 5명                               |
| 기기             | 최대 100대                             |
| 확인 날짜        | 2026-12-24, NetBird 공식 웹사이트 기준 |

시작하기 전에 기기를 [허브에 참가](/ko/access/join)시키고 이 기기의 **가상 네트워크** 권한을 켭니다. [클라이언트](/ko/hub/clients)를 참조하십시오. 아래 단계에서는 netbird.io 계정 하나와 setup key 하나도 사용합니다.

NetBird만 켜면 허브는 [앱 공유](/ko/share/web_share) 링크를 만들지 않습니다. 앱을 공유하려면 [SakuraFrp](/ko/access/sakurafrp)도 켭니다.

기기 한 대는 한 번에 NetBird, EasyTier, [Tailscale](/ko/access/tailscale) 중 하나만 사용합니다. iPhone에서는 NetBird의 자체 앱을 설치해야 합니다. [iOS 앱](/ko/access/ios)을 참조하십시오.

## setup key 만들기

허브와 모든 클라이언트가 setup key 하나를 함께 쓰므로, 이 키는 횟수 제한 없이 재사용할 수 있어야 합니다. 콘솔의 **Install NetBird** 페이지에서 주는 키는 한 번만 쓸 수 있으므로 사용하지 않습니다.

1. netbird.io를 열고 가입한 다음 로그인해 콘솔로 들어갑니다.

   ![NetBird 콘솔의 Peers 페이지, 기기 두 대가 나열됨](/guide/zh/access_netbird_19_console_home.webp)

1. 왼쪽 사이드바에서 **Settings**를 선택하고 **Setup Keys**를 연 다음 **Create Key**를 누릅니다.

   ![NetBird 콘솔의 Setup Keys 페이지, Setup Keys와 Create Key가 빨간색으로 표시됨](/guide/zh/access_netbird_20_console_keys.webp)

1. **Name**을 입력하고 **Make this key reusable**을 켭니다. **Usage limit**은 비워 두고 **Expires in**의 기본값 7을 지운 다음 **Create Setup Key**를 누릅니다.

   ![새 setup key 양식, Expires in에 기본값 7이 들어 있음](/guide/zh/access_netbird_21_console_key_form.webp)

1. 키는 이때 한 번만 표시되므로 복사해 둡니다.

   ![setup key가 만들어져 한 번만 표시됨, 그림의 키는 예시](/guide/zh/access_netbird_22_console_key_once.webp)

## 허브를 가상 네트워크에 참가시키기

1. 패널의 왼쪽 사이드바에서 **외부 접속**을 선택합니다. 페이지에 **NetBird** 카드가 없으면 **외부 접속 추가**를 누르고 **NetBird**를 선택한 다음 **닫기**를 누릅니다. [외부 접속: 방식 선택](/ko/access/ways_in#외부-접속-켜기)을 참조하십시오.

1. **NetBird** 카드의 **사용** 스위치를 켜고 **외부 접속 적용**을 누릅니다. 아래에 **설정**이 나타납니다. **NetBird** 제목 옆의 **콘솔 열기**로도 NetBird 웹사이트를 열 수 있습니다.

   ![NetBird 스위치가 켜지고 외부 접속 적용 버튼이 빨간색으로 표시됨](/guide/en/access_netbird_01_switch.webp "외부 접속 적용을 누릅니다")
   ![NetBird 설정, 콘솔 열기가 빨간색으로 표시됨](/guide/en/access_netbird_02_console.webp "여기서도 NetBird 웹사이트를 열 수 있습니다")

1. setup key 입력란에 키를 붙여 넣습니다. netbird.io를 사용한다면 옆의 관리 서버 주소(NetBird 관리 서버의 주소)는 비워 둡니다. 직접 운영하는 NetBird일 때만 입력합니다. 그런 다음 **참가**를 누릅니다.

   ![Setup key 입력란이 빨간색으로 표시됨](/guide/en/access_netbird_03_steps.webp "키를 붙여 넣습니다")
   ![키를 입력했고 참가 버튼이 빨간색으로 표시됨](/guide/en/access_netbird_04_join.webp "참가를 누릅니다")

1. 패널에 **연결됨**이 표시될 때까지 기다립니다.

   ![NetBird가 연결됨으로 표시되고 토폴로지에 기기 한 대가 연결되어 있음](/guide/en/access_netbird_06_connected.webp)

각 상태의 뜻은 다음과 같습니다.

| 상태                           | 뜻                                                                           |
| ------------------------------ | ---------------------------------------------------------------------------- |
| **참가 중**                    | 허브가 키로 참가하는 중                                                      |
| **연결됨**                     | 허브가 가상 네트워크에 참가함                                                |
| **연결 중**                    | NetBird가 다시 시작된 뒤 다시 연결하는 중                                    |
| **참가 안 함**                 | 허브가 아직 참가하지 않았거나 지난 로그인이 만료됨. 새 키로 다시 참가해야 함 |
| **관리 서버에 연결할 수 없음** | 허브가 NetBird의 관리 서버에 연결할 수 없음                                  |
| **실행 안 됨**                 | NetBird가 실행되고 있지 않음                                                 |

## 클라이언트 연결

클라이언트에서는 키를 입력하지 않아도 됩니다.

클라이언트의 **허브** 페이지를 열면 허브 행 아래에 **가상 네트워크 NetBird · 사용 안 함**이 표시됩니다. 이 행의 **구성**을 누르고 **가상 네트워크** 아래에서 **사용**을 켠 다음 **저장**을 누릅니다. Android에서 처음 연결하면 **연결 요청** 대화 상자가 나타나며, 여기서 **확인**을 누릅니다.

가상 네트워크 행에 **연결됨**과 주소가 표시되면 연결된 것입니다. 그런 다음 Wi-Fi를 끄고 모바일 데이터로 다시 시도하면 허브 행에 **연결됨 · NetBird**가 표시됩니다.

![구성 대화 상자, 가상 네트워크 아래의 사용 스위치가 빨간색으로 표시됨](/guide/en/access_netbird_08_client_connect.webp "사용을 켭니다")
![허브 행에 연결됨 · NetBird가 표시되고, 아래에 가상 네트워크 NetBird 연결됨과 주소가 표시됨](/guide/en/access_netbird_09_client_connected.webp "연결됨이 표시됩니다")

클라이언트에서 EasyTier나 Tailscale로 바꾸려면 먼저 **구성**에서 **사용**을 끄고 저장합니다. 가상 네트워크 행에 **사용 안 함**이 표시되면 **사용** 옆에서 다른 네트워크를 선택합니다.

## 이후 관리

**피어** 섹션에는 가상 네트워크의 기기가 모두 나열됩니다.

**네트워크** 페이지의 **공개 범위**에 있는 이 가상 네트워크의 스위치는 기본으로 켜져 있습니다. 끄면 가상 네트워크의 기기가 허브에 연결할 수 없습니다.

**LAN 경로**는 에이전트를 설치하지 않은 기기에 접속할 때 씁니다. NetBird 콘솔에서 그 서브넷을 추가해야 합니다. 단계는 [에이전트가 없는 기기에 접속](/ko/deploy/without_agent)을 참조하십시오.

![LAN 경로 섹션](/guide/en/access_netbird_05_routes.webp)

키를 바꾸려면 **Setup key** 행에서 **바꾸기**를 누르고 새 키를 붙여 넣은 다음 **저장**을 누릅니다. 저장한 키를 삭제하려면 **삭제**를 누르고 대화 상자에서 다시 **삭제**를 누릅니다. 삭제한 뒤 새 키를 저장하기 전까지 클라이언트는 가상 네트워크에 참가할 수 없습니다.

가상 네트워크에서 나가려면 **나가기**를 누르고 대화 상자에서 다시 **나가기**를 누릅니다. 그러면 NetBird로만 연결하던 기기는 허브에 연결할 수 없습니다. 그런 다음 콘솔의 **Peers**에서 허브의 이전 기록을 삭제합니다.

## NetBird가 할당하는 대역 변경

허브가 `overlay_subnet_overlap`을 보고하면 NetBird의 대역이 이 머신의 네트워크나 다른 가상 네트워크와 겹치는 것입니다. 이때는 NetBird 콘솔에서 다른 대역으로 바꿔야 합니다. 허브는 NetBird 쪽 설정을 바꾸지 않습니다. 새 계정의 대역은 기본으로 `100.64.0.0/10` 안에서 무작위로 배정된 `/16` 하나입니다.

1. owner 또는 admin 계정으로 NetBird 콘솔에 로그인합니다. 이 두 역할만 대역을 바꿀 수 있습니다.
1. **Settings** → **Networks**를 열고 **Network Range**에 IPv4 대역을 입력한 다음 저장합니다. 대역은 가장 작아도 `/28`이어야 하고, 기존 기기 수에 그 절반을 더한 만큼을 담을 수 있어야 합니다. `100.64.0.0/10` 안에 있을 필요는 없습니다.
1. 저장하면 가상 네트워크의 모든 기기가 바로 새 대역의 주소로 바뀝니다. 방화벽 규칙처럼 다른 곳에 이전 주소를 고정해 둔 규칙은 직접 고쳐야 합니다.

직접 운영하는 NetBird도 같은 위치에서 바꿉니다. 자세한 설명은 [NetBird 문서](https://docs.netbird.io/manage/settings/networks)를 참조하십시오.
