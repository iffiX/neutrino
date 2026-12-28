---
description: "Neutrino 허브는 Cloudflare를 거쳐 집으로 연결해 줍니다. 내 도메인을 쓰며, 공인 IP가 없어도 휴대폰과 노트북이 밖에서 집의 컴퓨터에 접속할 수 있습니다."
---

# Cloudflare Tunnel

Cloudflare Tunnel은 Cloudflare의 터널 서비스입니다. 허브는 cloudflared를 실행하고, cloudflared는 Cloudflare 네트워크와 연결을 유지합니다. 클라이언트는 내 도메인 아래 호스트 이름 하나를 거쳐 허브에 연결하며, 터널과 이 호스트 이름의 DNS 레코드는 허브가 직접 만듭니다. 기기와 허브 사이의 내용은 암호화되어 있어 Cloudflare가 읽을 수 없습니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

| 무료 계정 할당량 | 값                                        |
| ---------------- | ----------------------------------------- |
| 터널             | 무료 계정에서 사용 가능, 허브는 1개 사용  |
| 도메인           | Cloudflare에 추가된 도메인 1개 필요       |
| 확인 날짜        | 2026-12-24, Cloudflare 공식 웹사이트 기준 |

시작하기 전에 Cloudflare 계정이 있어야 하고, 이 계정에 도메인 하나를 추가해 두어야 합니다. Cloudflare Tunnel만 켜져 있으면 허브는 [앱 공유](/ko/share/web_share) 링크를 만들지 않습니다.

## API 토큰 만들기

허브는 API 토큰으로 터널과 DNS 레코드를 만듭니다. 이 토큰에는 Account / Cloudflare Tunnel / Edit, Zone / DNS / Edit, Zone / Zone / Read 세 가지 권한이 있어야 합니다.

1. [Cloudflare](https://dash.cloudflare.com/)에 로그인하고 사용자 설정을 엽니다. **API credentials** 아래의 **API tokens**를 선택한 다음 **Create token**을 누릅니다.

   ![API tokens 페이지, Create token 버튼이 빨간색으로 표시됨](/guide/en/access_cloudflare_10_tokens.webp)

1. **Token name**에 `neutrino`를 입력합니다. **Policies**의 영역 권한에서 **Include**와 **All zones**를 그대로 두거나, 내 도메인만 선택합니다. 검색 상자에 `DNS`를 입력하고 **DNS** 행의 **Edit**와 **Zone** 행의 **Read**를 선택합니다.

   ![영역 권한, DNS의 Edit와 Zone의 Read가 선택되어 빨간색으로 표시됨](/guide/en/access_cloudflare_11_zone_policy.webp)

1. **Add new policy**를 눌러 계정 권한을 하나 추가합니다. **Include**와 **All accounts**를 그대로 둡니다. 검색 상자에 `Cloudflare Tunnel`을 입력하고 **Cloudflare Tunnel** 행의 **Edit**를 선택합니다. **Token expiration**은 **No expiration**으로 둡니다.

   ![계정 권한, Cloudflare Tunnel의 Edit가 선택되어 빨간색으로 표시됨](/guide/en/access_cloudflare_12_account_policy.webp)

1. **Token Summary** 페이지에서 두 권한을 확인하고 **Create Token**을 누릅니다.

   ![Token Summary 페이지에 두 권한이 나열되고, Create Token 버튼이 빨간색으로 표시됨](/guide/en/access_cloudflare_13_summary.webp)

1. 페이지에 표시된 토큰을 복사합니다. 토큰은 이때 한 번만 표시됩니다.

## 패널에서 켜기

1. 패널 왼쪽 사이드바에서 **외부 접속**을 선택하고 **외부 접속 추가**를 누릅니다. **Cloudflare Tunnel**을 선택한 다음 창 아래쪽의 **닫기**를 누릅니다.

   ![외부 접속 추가 목록, Cloudflare Tunnel이 빨간색으로 표시됨](/guide/en/access_cloudflare_01_add.webp)

1. **Cloudflare Tunnel** 카드의 **사용** 스위치를 켜고 **외부 접속 적용**을 누릅니다. 카드 아래에 **상태**와 **설정**이 나타나고, 상태는 **구성되지 않음**으로 표시됩니다.

   ![Cloudflare Tunnel 카드의 사용 스위치가 빨간색으로 표시됨](/guide/en/access_cloudflare_02_enable.webp)

1. 토큰을 **API 토큰**에 붙여 넣고 **Cloudflare Tunnel 적용**을 누릅니다. 허브는 Cloudflare에서 토큰을 확인하고, 통과하면 저장합니다. 그런 다음 토큰이 읽을 수 있는 도메인을 **도메인**에 나열합니다.

   ![API 토큰 행이 빨간색으로 표시됨, 그림의 토큰은 예시](/guide/en/access_cloudflare_03_token.webp)

1. **도메인**에서 내 도메인을 선택하고, **하위 도메인**에 `hub` 같은 이름을 입력합니다. 아래에 `hub.example.com` 같은 전체 호스트 이름이 표시됩니다. 다시 **Cloudflare Tunnel 적용**을 누릅니다. 허브는 터널과 이 호스트 이름의 DNS 레코드를 만든 다음 연결합니다.

   ![example.com이 선택되고 하위 도메인은 hub, Cloudflare Tunnel 적용 버튼이 빨간색으로 표시됨](/guide/en/access_cloudflare_04_domain.webp)

1. 상태가 **연결됨**으로 바뀔 때까지 기다립니다. **클라이언트 연결 주소**에는 `cf://`와 호스트 이름이 표시됩니다. **연결**에는 cloudflared가 연결된 Cloudflare 데이터 센터가 표시됩니다.

   ![상태가 연결됨으로 표시됨, 클라이언트 연결 주소는 예시](/guide/en/access_cloudflare_05_connected.webp)

각 상태의 의미는 다음과 같습니다.

| 상태                    | 의미                                                                                |
| ----------------------- | ----------------------------------------------------------------------------------- |
| **꺼짐**                | Cloudflare Tunnel 카드가 꺼져 있음                                                  |
| **구성되지 않음**       | 아직 토큰을 저장하지 않았거나, 도메인과 하위 도메인을 선택하지 않음                 |
| **보관함 잠김**         | 허브가 토큰을 읽을 수 없음                                                          |
| **연결 중**             | cloudflared가 실행 중이지만 아직 Cloudflare에 연결되지 않음                         |
| **연결됨**              | cloudflared가 Cloudflare 데이터 센터 하나 이상에 연결되어 있음                      |
| **토큰 거부됨**         | Cloudflare가 이 토큰을 받아들이지 않음. 토큰의 세 가지 권한을 확인                  |
| **호스트 이름 사용 중** | 이 호스트 이름에 허브가 만들지 않은 DNS 레코드가 이미 있음. 다른 하위 도메인을 사용 |
| **오류**                | cloudflared가 실행을 멈춤                                                           |

허브는 자신이 만들지 않은 DNS 레코드를 바꾸지 않습니다. 그 레코드가 웹사이트나 다른 서비스의 것일 수 있기 때문입니다.

## 연결 확인

이미 참가한 기기는 이 주소를 자동으로 받으므로 다시 참가할 필요가 없습니다. 클라이언트의 허브 행에서 **세부 정보**를 누릅니다. **각 경로**의 Cloudflare 행에 **핸드셰이크 완료**가 표시되면 구성에 성공한 것입니다.

![클라이언트 세부 정보의 각 경로, Cloudflare 행이 빨간색으로 표시됨](/guide/en/access_cloudflare_30_client_paths.webp)

## 이후 관리

- **호스트 이름 바꾸기:** 새 도메인이나 하위 도메인을 선택하고 **Cloudflare Tunnel 적용**을 누릅니다. 허브는 새 DNS 레코드를 만든 뒤 이전 레코드를 삭제합니다.
- **잠시 중지:** 카드의 **사용**을 끕니다. cloudflared가 멈추고, 터널과 DNS 레코드는 그대로 남습니다.
- **더 이상 사용하지 않기:** **API 토큰** 행에서 **삭제**를 누르고, 대화 상자에서 다시 **삭제**를 누릅니다. 허브는 Cloudflare에서 터널과 그 DNS 레코드를 삭제하고, Cloudflare를 거쳐 연결된 클라이언트는 연결이 끊깁니다. 토큰 자체는 Cloudflare의 **API tokens** 페이지에서 삭제합니다.
- **토큰 바꾸기:** **API 토큰** 행에서 **바꾸기**를 누르고 새 토큰을 붙여 넣은 다음 **Cloudflare Tunnel 적용**을 누릅니다.

Cloudflare Tunnel로만 연결하던 클라이언트는 이 방식을 끄면 허브에 연결할 수 없습니다. 그 뒤에 다른 방식으로 허브에 한 번 연결해야 이 주소를 다시 받습니다.
