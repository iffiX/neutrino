---
description: "Neutrino 허브는 바뀌는 집의 공인 주소를 도메인에 자동으로 기록하므로 휴대폰과 노트북이 밖에서 도메인으로 집에 연결할 수 있습니다. Cloudflare 등 DNS 공급업체 네 곳을 지원합니다."
---

# DDNS

DDNS는 도메인으로 허브에 연결하는 외부 접속 방식입니다. 허브는 공인 주소를 도메인의 A 레코드와 AAAA 레코드에 기록하고 주소가 바뀌면 자동으로 업데이트합니다. 기기는 이 도메인으로 허브에 연결합니다.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

허브가 지원하는 DNS 공급업체는 Cloudflare, Alibaba Cloud DNS, Tencent Cloud DNSPod, Hurricane Electric 네 곳입니다. 연결은 타사 서버를 거치지 않으며, 외부 네트워크의 게스트도 공유 링크를 열 수 있습니다.

## 시작하기 전에

- 인터넷 회선에 공인 주소가 있어야 합니다. 주소가 바뀌어도 상관없습니다. 확인 방법은 [직접 연결](/ko/access/direct)을 참조하십시오.
- 라우터에서 포트 포워딩을 설정해 라우터의 외부 포트 하나를 허브의 연결 포트로 전달해야 합니다. 연결 포트는 패널 **네트워크** 페이지의 **포트** 섹션에 있으며 기본값은 8443입니다. 외부 포트도 보통 8443을 사용합니다. 설정 방법도 직접 연결 페이지에 있습니다.
- 위의 네 곳 중 한 곳에서 DNS를 관리하는 도메인이 있어야 합니다. 허브는 `home.example.com`처럼 지정한 이름 하나에만 기록하며, 이 이름에 CNAME 레코드가 이미 있으면 안 됩니다.

## 패널에서 DDNS 켜기

1. 패널의 왼쪽 사이드바에서 **외부 접속**을 선택하고 **외부 접속 추가**를 누릅니다. **DDNS**를 선택한 다음 창 아래쪽의 **닫기**를 누릅니다.

   ![외부 접속 추가 목록, DDNS가 빨간색으로 표시됨](/guide/en/access_ddns_01_add.webp)

1. **DDNS** 카드의 **사용** 스위치를 켜고 **외부 접속 적용**을 누릅니다.

   ![DDNS 카드의 사용 스위치가 빨간색으로 표시됨](/guide/en/access_ddns_02_enable.webp)

1. 카드 아래에 **상태**와 **설정**이 나타나고, 상태에는 **구성되지 않음**이 표시됩니다.

   ![상태 섹션에 구성되지 않음이 표시됨](/guide/en/access_ddns_03_status.webp)

## 공급업체의 키 준비

**설정** 섹션의 **공급업체**에서 도메인을 관리하는 곳을 선택하고, 아래에서 그 공급업체의 섹션에 따라 키를 받아 패널에 입력합니다.

![공급업체 목록, 공급업체 네 곳이 빨간색으로 표시됨](/guide/en/access_ddns_10_provider.webp)

### Cloudflare

Cloudflare는 API 토큰을 사용합니다. 이 토큰에는 Zone / DNS / Edit와 Zone / Zone / Read의 두 가지 권한이 있어야 합니다.

1. [Cloudflare](https://dash.cloudflare.com/)에 로그인하고 사용자 설정을 엽니다. **API credentials** 아래의 **API tokens**를 선택한 다음 **Create token**을 누릅니다.

   ![API tokens 페이지, Create token 버튼이 빨간색으로 표시됨](/guide/en/access_ddns_30_cloudflare_tokens.webp)

1. **Token name**에 `neutrino`를 입력합니다. **Policies**에서는 **Include**와 **All zones**를 그대로 두거나 내 도메인만 선택합니다. 검색 상자에 `DNS`를 입력하고 **DNS** 행의 **Edit**와 **Zone** 행의 **Read**를 선택합니다.

   ![권한 목록, DNS의 Edit와 Zone의 Read가 선택되고 빨간색으로 표시됨](/guide/en/access_ddns_31_cloudflare_permissions.webp)

1. 페이지 맨 아래의 버튼을 눌러 토큰을 만들고, 페이지에 표시된 토큰을 복사합니다. 토큰은 이때 한 번만 표시됩니다.

1. 패널로 돌아가 **공급업체**에서 **Cloudflare**를 선택하고 **API 토큰**에 토큰을 붙여 넣습니다.

   ![공급업체가 Cloudflare이고 API 토큰 행이 빨간색으로 표시됨](/guide/en/access_ddns_19_cloudflare.webp)

### Alibaba Cloud DNS

Alibaba Cloud는 RAM 사용자의 AccessKey를 사용합니다. 이 RAM 사용자에게는 AliyunDNSFullAccess 권한이 있어야 합니다.

1. Alibaba Cloud에 로그인하고 **云解析 DNS**(클라우드 DNS) 콘솔의 **公网权威解析**(공용 권한 DNS)를 엽니다. 도메인이 목록에 없으면 **添加域名**(도메인 추가)를 누릅니다.

   ![공용 권한 DNS 페이지, 도메인 추가 버튼이 빨간색으로 표시됨](/guide/zh/access_ddns_20_add_domain.webp)

1. 도메인을 입력하고 **绑定实例**(인스턴스 연결)에서 **免费版**(무료 버전)을 선택한 다음 **确定**(확인)을 누릅니다. 도메인을 Alibaba Cloud가 아닌 곳에서 등록했다면 등록 기관에서 도메인의 DNS 서버를 바꿉니다. 새 DNS 서버는 Alibaba Cloud가 알려 주는 주소입니다.

   ![인스턴스 연결 목록, 무료 버전이 빨간색으로 표시됨](/guide/zh/access_ddns_21_free_plan.webp "무료 버전을 선택합니다")
   ![도메인 추가 창, 확인 버튼이 빨간색으로 표시됨](/guide/zh/access_ddns_22_domain_confirm.webp "확인을 누릅니다")

1. **RAM 访问控制**(RAM 액세스 제어)의 **用户**(사용자) 페이지를 열고 **创建用户**(사용자 만들기)를 누릅니다.

   ![RAM 사용자 페이지, 사용자 만들기 버튼이 빨간색으로 표시됨](/guide/zh/access_ddns_23_ram_users.webp)

1. **登录名称**(로그인 이름)에 `neutrino-ddns`를 입력합니다. **访问配置**(액세스 구성)에서 **使用永久 AccessKey 访问**(영구 AccessKey로 액세스)를 선택합니다. **我确认必须创建 AccessKey**(AccessKey를 만들어야 함을 확인)도 선택하고 **确定**(확인)을 누릅니다. Alibaba Cloud가 휴대폰으로 인증 코드를 보내면 인증을 마칩니다.

   ![사용자 만들기 양식, 확인 버튼이 빨간색으로 표시됨](/guide/zh/access_ddns_24_create_user.webp)

1. 페이지에 새 사용자의 키 두 가지 **AccessKey ID**와 **AccessKey Secret**이 표시됩니다. 이 페이지를 떠나면 Secret은 다시 볼 수 없으므로 이 페이지에서 두 값을 복사합니다.

   ![만들기 결과, AccessKey ID와 AccessKey Secret이 가려짐](/guide/zh/access_ddns_25_accesskey.webp)

1. **用户**(사용자) 페이지로 돌아가 `neutrino-ddns` 행에서 **新增授权**(권한 부여 추가)를 누릅니다.

   ![사용자 목록, 권한 부여 추가가 빨간색으로 표시됨](/guide/zh/access_ddns_26_grant.webp)

1. **权限策略**(권한 정책)에서 `AliyunDNSFullAccess`를 검색해 선택하고 **确认新增授权**(권한 부여 추가 확인)을 누릅니다.

   ![AliyunDNSFullAccess가 선택됨](/guide/zh/access_ddns_27_policy.webp "AliyunDNSFullAccess를 선택합니다")
   ![권한 부여 추가 확인 버튼이 빨간색으로 표시됨](/guide/zh/access_ddns_28_confirm_grant.webp "권한 부여 추가 확인을 누릅니다")

1. 패널로 돌아가 **공급업체**에서 **Alibaba Cloud DNS**를 선택하고 **AccessKey ID**와 **AccessKey Secret**을 입력합니다.

   ![공급업체가 Alibaba Cloud DNS이고 AccessKey ID 행이 빨간색으로 표시됨](/guide/en/access_ddns_29_aliyun.webp)

### Tencent Cloud DNSPod

DNSPod는 CAM 하위 사용자의 SecretId와 SecretKey를 사용합니다. 이 하위 사용자에게는 QcloudDNSPodFullAccess 권한이 있어야 하고, 도메인도 이미 DNSPod에 추가되어 있어야 합니다.

1. Tencent Cloud에 로그인하고 **访问管理**(액세스 관리)의 **用户列表**(사용자 목록)를 엽니다. **新建用户**(새 사용자)를 누르고 **快速创建**(빠른 만들기)를 누릅니다.

   ![새 사용자 페이지, 빠른 만들기가 빨간색으로 표시됨](/guide/zh/access_ddns_30_quick_create.webp)

1. 사용자 이름에 `neutrino-ddns`를 입력하고 액세스 방식은 프로그래밍 방식 액세스를 선택합니다. 사용자 권한은 QcloudDNSPodFullAccess만 남기고 **创建用户**(사용자 만들기)를 누릅니다.

1. 페이지에 **成功新建用户**(사용자를 만들었습니다)가 표시됩니다. **SecretId**를 복사하고 **显示**(표시)를 눌러 SecretKey를 복사합니다. SecretKey는 만들 때만 표시됩니다.

   ![사용자를 만들었습니다, SecretId와 SecretKey가 가려짐](/guide/zh/access_ddns_31_created.webp)

1. 패널로 돌아가 **공급업체**에서 **Tencent Cloud DNSPod**를 선택하고 **SecretId**와 **SecretKey**를 입력합니다.

   ![공급업체가 Tencent Cloud DNSPod이고 SecretId 행이 빨간색으로 표시됨](/guide/en/access_ddns_39_dnspod.webp)

### Hurricane Electric

Hurricane Electric의 무료 DNS는 dns.he.net에 있습니다. 도메인 목록을 가져오는 API가 없으므로 먼저 레코드를 만든 다음, 레코드의 DDNS 키와 전체 이름을 패널에 입력해야 합니다.

1. [dns.he.net](https://dns.he.net/)에 로그인하고 왼쪽의 **Add a new domain**을 누릅니다. 페이지에 ns1.he.net부터 ns5.he.net까지 나열되며, 등록 기관에서 도메인의 DNS 서버를 이 다섯 개로 바꿔야 합니다.

   ![Hurricane Electric 첫 페이지, Add a new domain이 빨간색으로 표시됨](/guide/zh/access_ddns_40_add_domain.webp)

1. **Domain Name**에 도메인을 입력하고 **Add Domain!** 버튼을 누릅니다. 아래 그림의 `hetest.neutrinohub.net`처럼 이미 Hurricane Electric에 위임한 하위 도메인을 입력해도 됩니다.

   ![도메인을 입력했고 Add Domain!이 빨간색으로 표시됨](/guide/zh/access_ddns_41_domain_name.webp)

1. 도메인 행의 편집 아이콘을 누르고 **New A**를 누릅니다.

   ![도메인 목록, 편집 아이콘이 빨간색으로 표시됨](/guide/zh/access_ddns_42_edit_zone.webp "편집 아이콘을 누릅니다")
   ![도메인의 레코드 페이지, New A가 빨간색으로 표시됨](/guide/zh/access_ddns_43_new_a.webp "New A를 누릅니다")

1. **Name**에 `home.hetest.neutrinohub.net` 같은 전체 이름을 입력합니다. **IPv4 Address**에는 우선 `192.0.2.1`을 입력하며, 허브가 이 값을 실제 주소로 바꿉니다. **Enable entry for dynamic dns**를 선택하고 **Submit**을 누릅니다. AAAA 레코드도 필요하면 **New AAAA**로 같은 이름에 레코드를 하나 더 만들고 이 항목을 똑같이 선택합니다.

   ![A 레코드 양식, Enable entry for dynamic dns가 빨간색으로 표시됨](/guide/zh/access_ddns_44_a_record.webp)

1. 새 레코드 행의 **DDNS** 열에서 새로 고침 아이콘을 누르고 **Generate a key**를 누릅니다. 생성된 키를 복사한 다음 **Submit**을 누릅니다.

   ![새 레코드의 DDNS 아이콘이 빨간색으로 표시됨](/guide/zh/access_ddns_45_ddns_key.webp "DDNS 아이콘을 누릅니다")
   ![Generate a key 버튼이 빨간색으로 표시됨](/guide/zh/access_ddns_46_generate_key.webp "Generate a key를 누릅니다")
   ![키가 가려지고 Submit 버튼이 빨간색으로 표시됨](/guide/zh/access_ddns_47_key_submit.webp "키를 복사한 다음 Submit을 누릅니다")

1. 패널로 돌아가 **공급업체**에서 **Hurricane Electric**을 선택합니다. **DDNS 키**에 키를, **호스트 이름**에 레코드의 전체 이름을 입력합니다.

   ![공급업체가 Hurricane Electric이고 호스트 이름 행이 빨간색으로 표시됨](/guide/en/access_ddns_49_he.webp)

## 도메인 선택과 적용

1. 공급업체가 Cloudflare, Alibaba Cloud DNS, Tencent Cloud DNSPod 중 하나이면 먼저 **DDNS 적용**을 눌러 키를 저장합니다. **도메인**에 이 키로 관리할 수 있는 도메인이 나열되면 내 도메인을 선택합니다. **하위 도메인**에 `home` 같은 이름을 입력하면 아래에 **전체 호스트 이름**이 표시되며, `@`를 입력하면 도메인 자체를 뜻합니다. Hurricane Electric은 이미 **호스트 이름**을 입력했으므로 이 단계를 건너뜁니다.

   ![도메인 목록, example.com이 빨간색으로 표시됨](/guide/en/access_ddns_50_zone.webp)

1. **외부 포트**에 라우터가 전달하는 외부 포트(기본값 8443)를 입력합니다. **IPv4 업데이트(A 레코드)** 스위치는 인터넷 회선의 공인 IPv4 주소를 기록합니다. **IPv6 업데이트(AAAA 레코드)** 스위치는 허브가 있는 컴퓨터 자체의 IPv6 주소를 기록하며, 공인 IPv6 주소가 없는 컴퓨터에서는 끕니다. 그런 다음 **DDNS 적용**을 누릅니다.

   ![입력을 마친 설정, DDNS 적용 버튼이 빨간색으로 표시됨](/guide/en/access_ddns_52_apply.webp)

1. 상태에 먼저 **업데이트 중**이 표시되고 이어서 **업데이트됨**으로 바뀝니다. **현재 IPv4**와 **현재 IPv6**는 레코드에 있는 주소이고, **클라이언트 연결 주소**는 기기가 사용하는 주소입니다.

   ![상태에 업데이트됨이 표시되고, 아래에 주소 두 개와 클라이언트 연결 주소가 있음](/guide/en/access_ddns_53_updated.webp)

**도메인** 자리에 권한 설명 문장이 표시되면 이 키로 도메인 목록을 읽을 수 없다는 뜻입니다. 그 문장에 따라 키에 권한을 추가하고 **DDNS 적용**을 한 번 더 누릅니다.

각 상태의 의미는 다음과 같습니다.

| 상태              | 의미                                                                                         |
| ----------------- | -------------------------------------------------------------------------------------------- |
| **구성되지 않음** | 키, 도메인, 하위 도메인, 호스트 이름 중 입력하지 않은 것이 있거나 두 스위치가 모두 꺼져 있음 |
| **보관함 잠김**   | 허브가 저장된 키를 읽을 수 없음                                                              |
| **업데이트 중**   | 설정을 바꾼 뒤 첫 번째 업데이트가 아직 끝나지 않음                                           |
| **업데이트됨**    | 레코드의 주소가 이미 허브의 주소와 같음                                                      |
| **업데이트 실패** | 공급업체가 레코드를 기록하지 않음. 상태 아래에 공급업체가 돌려준 이유가 표시됨               |

업데이트에 실패하면 이유에 따라 [문제 해결](/ko/reference/troubleshooting)을 참조하십시오.

## 연결 확인

이미 참가한 기기는 이 도메인을 자동으로 받으므로 다시 참가하지 않아도 됩니다. 휴대폰의 Wi-Fi를 끄고 모바일 데이터로 클라이언트를 연 다음, 허브 행에서 **세부 정보**를 누릅니다. **각 경로**의 DDNS 행에 **핸드셰이크 완료**가 표시되면 구성이 끝난 것입니다.

![클라이언트 세부 정보의 각 경로, DDNS 행이 빨간색으로 표시됨](/guide/en/access_ddns_60_client_paths.webp)

## 이후 관리

- **공인 주소 변경:** 허브가 5분 안에 새 주소를 레코드에 기록하므로 따로 할 일은 없습니다.
- **연결 포트 변경:** **네트워크** 페이지에서 연결 포트를 바꾸면 라우터의 포트 포워딩도 함께 바꿔야 합니다.
- **잠시 중지:** 카드의 **사용**을 끄고 **외부 접속 적용**을 누릅니다. 설정은 보존됩니다.
- **키 변경:** 키 행에서 **바꾸기**를 눌러 새 키를 입력하거나 **삭제**를 눌러 키를 지웁니다. 삭제하면 허브는 더 이상 레코드를 업데이트하지 않습니다.
- **이 도메인을 더 이상 사용하지 않음:** DDNS를 끄거나 키를 삭제해도 공급업체의 레코드는 삭제되지 않습니다. 공급업체의 콘솔에서 직접 삭제해야 합니다.
