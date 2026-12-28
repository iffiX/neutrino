---
description: "Neutrino 허브가 Tailscale을 연결해 두므로 공인 IP가 없어도 휴대폰과 노트북이 밖에서 집에 연결할 수 있습니다. 패널에 OAuth 클라이언트 하나만 입력하면 켜집니다."
---

# Tailscale

Tailscale은 기기들을 하나의 가상 네트워크로 묶는 소프트웨어이며, 이 가상 네트워크를 tailnet이라고 합니다. 허브는 Tailscale 콘솔에서 만든 OAuth 클라이언트로 tailnet에 참가하고, 클라이언트는 tailnet 안의 허브 주소로 연결합니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| 무료 계정 할당량 | 값                                          |
| ---------------- | ------------------------------------------- |
| 사용자           | 최대 6명                                    |
| 태그가 있는 기기 | 최대 50대, 허브와 클라이언트마다 1대로 계산 |
| 용도             | 비상업적 용도로만 사용                      |
| 확인 날짜        | 2026-12-24, Tailscale 공식 웹사이트 기준    |

시작하기 전에 기기를 [허브에 참가](/ko/access/join)시키고 이 기기의 **가상 네트워크** 권한을 켭니다. [클라이언트](/ko/hub/clients)를 참조하십시오. 클라이언트에는 Tailscale 계정이 필요 없습니다.

Tailscale만 켜면 허브는 [앱 공유](/ko/share/web_share) 링크를 만들지 않습니다. 기기 한 대는 한 번에 [NetBird](/ko/access/netbird), [EasyTier](/ko/access/easytier), Tailscale 중 하나만 사용합니다. iPhone에서는 Tailscale의 자체 앱을 설치해야 합니다. [iOS 앱](/ko/access/ios)을 참조하십시오.

## 정책에 태그 추가

허브와 모든 클라이언트는 태그 하나를 달고 tailnet에 참가합니다. 이 페이지에서는 `tag:neutrino`를 사용합니다. 먼저 tailnet의 정책 파일에 이 태그를 적어야 합니다.

1. [Tailscale](https://login.tailscale.com/)을 열고 가입한 다음 로그인해 콘솔로 들어갑니다.

1. 왼쪽 사이드바에서 **Access controls**를 선택하고 **JSON editor**를 누릅니다. 첫 줄 `{` 아래에 다음 한 줄을 추가하고 **Save**를 누릅니다.

   ```json
   "tagOwners": {"tag:neutrino": ["autogroup:admin"]},
   ```

   ![JSON editor, 새로 추가한 tagOwners 줄과 Save 버튼이 빨간색으로 표시됨](/guide/en/access_tailscale_10_policy.webp)

   파일에 이미 `tagOwners`가 있으면 하나 더 추가하지 말고, 기존 `tagOwners` 안에 다음 항목을 추가합니다.

   ```json
   "tag:neutrino": ["autogroup:admin"]
   ```

## OAuth 클라이언트 만들기

1. 왼쪽 사이드바에서 **Settings**를 선택하고 **Trust credentials**를 누른 다음 **+ Credential**을 누릅니다.

   ![Trust credentials 페이지, Credential 버튼이 빨간색으로 표시됨](/guide/en/access_tailscale_11_trust.webp)

1. **OAuth**를 선택합니다. **Description**에 `neutrino` 같은 이름을 입력하고 **Continue**를 누릅니다.

   ![New credential 페이지, OAuth와 Continue가 빨간색으로 표시됨](/guide/en/access_tailscale_12_new.webp)

1. **Keys** 아래에서 **Auth Keys**를 찾아 **Write**를 선택합니다. 그 아래 **Tags**에서 `tag:neutrino`를 선택합니다. 다른 권한은 선택하지 않습니다.

   ![Auth Keys에 Write가 선택되고 Tags에 tag:neutrino가 선택됨](/guide/en/access_tailscale_13_scope.webp)

1. 페이지 아래쪽의 **Generate credential**을 누릅니다.

   ![Generate credential 버튼이 빨간색으로 표시됨](/guide/en/access_tailscale_14_generate.webp)

1. 창에 **Client ID**와 **Client secret**이 표시됩니다. 암호는 이때 한 번만 전체가 표시되므로 두 값을 모두 복사합니다. 그런 다음 **Done**을 누릅니다.

   ![Credential created 창, 클라이언트 ID와 암호는 검게 가려짐](/guide/en/access_tailscale_15_created.webp)

## 허브를 tailnet에 참가시키기

1. 패널의 왼쪽 사이드바에서 **외부 접속**을 선택하고 **외부 접속 추가**를 누른 다음, **Tailscale**을 선택하고 창 아래쪽의 **닫기**를 누릅니다.

   ![외부 접속 추가 목록, Tailscale이 빨간색으로 표시됨](/guide/en/access_tailscale_01_add.webp)

1. **Tailscale** 카드의 **사용** 스위치를 켜고 **외부 접속 적용**을 누릅니다. 아래에 **설정**이 나타납니다.

   ![Tailscale 카드의 사용 스위치가 빨간색으로 표시됨](/guide/en/access_tailscale_02_enable.webp)

1. **설정**에서 **클라이언트 ID**에 Client ID를, **태그**에 `tag:neutrino`를, **클라이언트 암호**에 Client secret을 입력합니다. 그런 다음 **OAuth 클라이언트 저장**을 누릅니다. 허브는 먼저 Tailscale에 이 클라이언트를 대조해 확인하고, 확인되면 저장한 다음 tailnet에 참가합니다.

   ![입력을 마친 설정, OAuth 클라이언트 저장 버튼이 빨간색으로 표시됨, 그림의 값은 예시](/guide/en/access_tailscale_03_oauth.webp)

1. **Tailscale** 제목 옆에 **연결됨**이 표시될 때까지 기다립니다. **토폴로지**에는 허브, tailnet의 기기, LAN이 표시됩니다.

   ![Tailscale이 연결됨으로 표시되고 토폴로지에 기기 두 대가 연결되어 있음](/guide/en/access_tailscale_04_connected.webp)

각 상태의 뜻은 다음과 같습니다.

| 상태                           | 뜻                                                                            |
| ------------------------------ | ----------------------------------------------------------------------------- |
| **연결 안 됨**                 | Tailscale 카드가 꺼져 있음                                                    |
| **참가 안 함**                 | 허브가 아직 tailnet에 참가하지 않았고 완전한 OAuth 클라이언트도 저장하지 않음 |
| **보관함 잠김**                | 허브가 클라이언트 암호를 읽을 수 없음                                         |
| **연결 중**                    | 허브가 참가하는 중이며 아직 주소를 받지 못함                                  |
| **연결됨**                     | 허브가 tailnet에 참가함                                                       |
| **OAuth 클라이언트 거부됨**    | Tailscale이 이 클라이언트 ID나 암호를 받아들이지 않음                         |
| **허용되지 않은 태그**         | 이 OAuth 클라이언트는 입력한 태그를 할당할 수 없음                            |
| **제어 서버에 연결할 수 없음** | 허브가 Tailscale에 연결할 수 없음                                             |

**허용되지 않은 태그**가 나타나면 정책 파일, OAuth 클라이언트의 **Tags**, 패널의 **태그** 세 곳의 태그가 같은지 확인합니다.

## 클라이언트 연결

클라이언트에서는 키를 입력하지 않아도 됩니다. 클라이언트가 처음 Tailscale을 사용할 때 허브가 OAuth 클라이언트로 한 번만 쓸 수 있는 키를 만들어 줍니다.

클라이언트의 **허브** 페이지를 열면 허브 행 아래에 **가상 네트워크 Tailscale · 사용 안 함**이 표시됩니다. 이 행의 **구성**을 누르고 **가상 네트워크** 아래에서 **사용**을 켠 다음 **저장**을 누릅니다. Android에서 처음 연결하면 **연결 요청** 대화 상자가 나타나며, 여기서 **확인**을 누릅니다.

![구성 대화 상자, 가상 네트워크 아래의 사용 스위치가 빨간색으로 표시됨](/guide/en/access_tailscale_08_client_connect.webp "사용을 켭니다")
![허브 행에 연결됨 · Tailscale이 표시되고, 아래에 가상 네트워크 Tailscale 연결됨과 주소가 표시됨](/guide/en/access_tailscale_09_client_connected.webp "연결됨이 표시됩니다")

가상 네트워크 행에 **연결됨**과 주소가 표시되면 연결된 것입니다. Tailscale 콘솔의 **Machines** 페이지에서 각 클라이언트가 허브 옆에 표시됩니다.

클라이언트에서 NetBird나 EasyTier로 바꾸려면 먼저 **구성**에서 **사용**을 끄고 저장합니다. 가상 네트워크 행에 **사용 안 함**이 표시되면 **사용** 옆에서 다른 네트워크를 선택합니다.

## 이후 관리

**피어** 섹션에는 tailnet의 기기가 모두 나열됩니다.

**네트워크** 페이지의 **공개 범위**에 있는 이 가상 네트워크의 스위치는 기본으로 켜져 있습니다. 끄면 tailnet의 기기가 허브에 연결할 수 없습니다.

**LAN 경로**에는 허브가 있는 서브넷이 나열됩니다. tailnet의 기기가 이 서브넷에 접속하게 하려면 콘솔의 **Machines**에서 허브 행의 메뉴를 엽니다. **Edit route settings**를 선택하고 서브넷마다 승인합니다. 단계는 [에이전트가 없는 기기에 접속](/ko/deploy/without_agent)을 참조하십시오.

![LAN 경로 섹션](/guide/en/access_tailscale_05_routes.webp)

암호를 바꾸려면 **클라이언트 암호** 행에서 **바꾸기**를 누르고 새 암호를 붙여 넣은 다음 **OAuth 클라이언트 저장**을 누릅니다. 저장한 암호를 삭제하려면 **삭제**를 누르고 대화 상자에서 다시 **삭제**를 누릅니다. 허브는 tailnet에 그대로 남지만, 새 암호를 저장하기 전까지 새 클라이언트는 참가할 수 없습니다.

tailnet에서 나가려면 **나가기**를 누르고 대화 상자에서 다시 **나가기**를 누릅니다. 허브는 tailnet에서 나가고 OAuth 클라이언트를 삭제합니다. 그러면 Tailscale로만 연결하던 기기는 허브에 연결할 수 없습니다. 그런 다음 콘솔의 **Machines**에서 허브의 이전 기록을 삭제합니다.

## Tailscale이 할당하는 주소 변경

허브가 `overlay_subnet_overlap`을 보고하면 Tailscale의 주소가 이 머신의 네트워크나 다른 가상 네트워크와 겹치는 것입니다. 이때는 Tailscale 콘솔에서 허브의 주소를 바꿔야 합니다. 허브는 Tailscale 쪽 설정을 바꾸지 않습니다. Tailscale의 주소는 `100.64.0.0/10` 안에 있으며, NetBird의 주소도 마찬가지입니다.

1. 관리자 계정으로 Tailscale 콘솔에 로그인하고 **Machines** 페이지를 엽니다.
1. 허브 행의 메뉴를 열고 IPv4 주소를 바꾸는 항목을 선택한 다음, `100.64.0.0/10` 안에서 겹치지 않는 주소를 입력하고 저장합니다.
1. 패널로 돌아가 **Tailscale** 제목 옆에 다시 **연결됨**이 표시될 때까지 기다립니다.

나중에 참가하는 기기가 모두 더 작은 대역에서 주소를 받게 하려면 정책 파일의 `nodeAttrs`에 `ipPool`을 설정할 수 있습니다. 자세한 설명은 [Tailscale 문서](https://tailscale.com/kb/1304/ip-pool)를 참조하십시오.
