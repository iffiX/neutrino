"""The four DNS hosts' clients: the signatures against each provider's
documented example, and the requests and answers against recorded shapes.

Aliyun's RPC signature example is the one in "RPC 风格请求体 & 签名机制"
(help.aliyun.com/zh/sdk/product-overview/rpc-mechanism): AccessKey
``testid`` / ``testsecret``, ECS DescribeRegions at 2016-02-23T12:46:24Z,
signature ``OLeaidS1JvxuMvnyHOwuJ+uX5qY=``. Tencent Cloud's TC3-HMAC-SHA256
example is the one in "签名方法 v3" (cloud.tencent.com/document/api/1427/56189):
CVM DescribeInstances at 1551113065 with the documented example key, payload
hash ``35e9c5b0...f064``, signature ``72e494ea...5168`` over
``content-type;host``.
"""

import hashlib
import json
import urllib.parse

import pytest

from neutrino_hub.exceptions import DdnsProviderError
from neutrino_hub.modules.ddns.constants import (
    DDNS_ALIYUN,
    DDNS_CLOUDFLARE,
    DDNS_CODE_CREDENTIAL_REFUSED,
    DDNS_CODE_PROVIDER_UNREACHABLE,
    DDNS_CODE_RECORD_REFUSED,
    DDNS_CODE_UPDATE_THROTTLED,
    DDNS_DNSPOD,
    DDNS_HE,
    DDNS_USER_AGENT,
)
from neutrino_hub.modules.ddns.provider_api import (
    DdnsAliyunApi,
    DdnsCloudflareApi,
    DdnsDnspodApi,
    DdnsHeApi,
    DdnsZone,
    aliyun_signature,
    provider_api,
    tc3_authorization,
)
from tests.modules.ddns.fake_providers import (
    ALIYUN_KEY_ID,
    ALIYUN_SECRET,
    CLOUDFLARE_TOKEN,
    DNSPOD_SECRET_ID,
    DNSPOD_SECRET_KEY,
    HE_KEY,
    FakeAliyun,
    FakeCloudflare,
    FakeDnspod,
    FakeHe,
    json_answer,
    text_answer,
)

# Tencent Cloud's documented example SecretId, in two pieces for GitHub's push
# protection.
TC3_EXAMPLE_SECRET_ID = "AKIDz8krbsJ5yKBZQpn74WFkmLPx3" + "EXAMPLE"  # scan: allow
TC3_PAYLOAD = (
    b'{"Limit": 1, "Filters": [{"Values": ["\\u672a\\u547d\\u540d"], '
    b'"Name": "instance-name"}]}'
)


def test_the_aliyun_signature_is_the_documented_example():
    params = {
        "Timestamp": "2016-02-23T12:46:24Z",
        "Format": "XML",
        "AccessKeyId": "testid",
        "Action": "DescribeRegions",
        "SignatureMethod": "HMAC-SHA1",
        "SignatureNonce": "3ee8c1b8-83d3-44af-a94f-4e0ad82fd6cf",
        "Version": "2014-05-26",
        "SignatureVersion": "1.0",
    }

    assert aliyun_signature(params, "testsecret") == "OLeaidS1JvxuMvnyHOwuJ+uX5qY="


def test_the_tc3_signature_is_the_documented_example():
    authorization = tc3_authorization(
        secret_id=TC3_EXAMPLE_SECRET_ID,
        secret_key="Gu5t9xGARNpq86cd98joQYCN3EXAMPLE",  # scan: allow
        host="cvm.tencentcloudapi.com",
        service="cvm",
        payload=TC3_PAYLOAD,
        timestamp=1551113065,
    )

    assert hashlib.sha256(TC3_PAYLOAD).hexdigest() == (
        "35e9c5b0e3ae67532d3c9f17ead6c90222632e5b1ff7f6e89887f1398934f064"  # scan: allow
    )
    assert authorization == (
        f"TC3-HMAC-SHA256 Credential={TC3_EXAMPLE_SECRET_ID}/"
        "2019-02-25/cvm/tc3_request, SignedHeaders=content-type;host, "
        "Signature=72e494ea809ad7a8c8f7a4507b9bddcbaa8e581f516e8da2f66e2c5a96525168"
    )


def test_each_provider_has_its_client():
    assert isinstance(
        provider_api(DDNS_CLOUDFLARE, key_id="", secret="t"), DdnsCloudflareApi
    )
    assert isinstance(provider_api(DDNS_ALIYUN, key_id="i", secret="s"), DdnsAliyunApi)
    assert isinstance(provider_api(DDNS_DNSPOD, key_id="i", secret="s"), DdnsDnspodApi)
    with pytest.raises(KeyError):
        provider_api("route53", key_id="", secret="")


# --- Cloudflare -------------------------------------------------------------


def test_cloudflare_lists_zones_with_the_token_as_a_bearer():
    fake = FakeCloudflare(["example.org", "example.com"])

    zones = DdnsCloudflareApi(CLOUDFLARE_TOKEN, transport=fake).zones()

    assert zones == [
        DdnsZone(name="example.com", zone_id="zone-example.com"),
        DdnsZone(name="example.org", zone_id="zone-example.org"),
    ]
    method, url, headers, _ = fake.requests[0]
    assert method == "GET"
    assert url.startswith("https://api.cloudflare.com/client/v4/zones?")
    assert headers["Authorization"] == f"Bearer {CLOUDFLARE_TOKEN}"
    assert headers["User-Agent"] == DDNS_USER_AGENT


def test_cloudflare_reads_and_writes_the_one_name_unproxied():
    fake = FakeCloudflare(["example.com"])
    api = DdnsCloudflareApi(CLOUDFLARE_TOKEN, transport=fake)
    zone = DdnsZone(name="example.com", zone_id="zone-example.com")
    fake.add("home.example.com", "A", "198.51.100.1", proxied=True)
    fake.add("other.example.com", "A", "198.51.100.9")

    records = api.records(zone, "home")
    api.update(zone, "home", records[0], "203.0.113.7")
    api.create(zone, "@", "AAAA", "2001:db8::7")

    assert [(record.record_type, record.value) for record in records] == [
        ("A", "198.51.100.1")
    ]
    assert records[0].is_proxied is True
    assert fake.writes == [
        ("PATCH", {"content": "203.0.113.7", "proxied": False}),
        (
            "POST",
            {
                "type": "AAAA",
                "name": "example.com",
                "content": "2001:db8::7",
                "ttl": 60,
                "proxied": False,
            },
        ),
    ]
    assert "name=home.example.com" in fake.requests[0][1]


@pytest.mark.parametrize(
    "status, code",
    [
        (403, 9109),
        (400, 6003),
        (403, 10000),
    ],
)
def test_cloudflare_refusing_the_token_is_a_refused_credential(status, code):
    fake = FakeCloudflare([])
    fake.list_refusal = json_answer(
        status,
        {
            "success": False,
            "errors": [{"code": code, "message": "Invalid access token"}],
            "result": None,
        },
    )

    with pytest.raises(DdnsProviderError) as raised:
        DdnsCloudflareApi("bad", transport=fake).zones()

    assert raised.value.code == DDNS_CODE_CREDENTIAL_REFUSED
    assert raised.value.detail == (
        f"Cloudflare API {status}: Invalid access token ({code})"
    )


def test_cloudflare_refusing_a_record_names_its_error():
    fake = FakeCloudflare(["example.com"])
    fake.refusal = json_answer(
        400,
        {
            "success": False,
            "errors": [
                {
                    "code": 81053,
                    "message": "An A, AAAA, or CNAME record with that host already exists.",
                }
            ],
        },
    )
    api = DdnsCloudflareApi(CLOUDFLARE_TOKEN, transport=fake)

    with pytest.raises(DdnsProviderError) as raised:
        api.create(DdnsZone("example.com", "zone-example.com"), "www", "A", "1.1.1.1")

    assert raised.value.code == DDNS_CODE_PROVIDER_UNREACHABLE
    assert "(81053)" in raised.value.detail


def test_a_provider_that_does_not_answer_is_unreachable():
    def transport(method, url, *, headers, body):
        raise ConnectionError("timed out")

    with pytest.raises(DdnsProviderError) as raised:
        DdnsCloudflareApi(CLOUDFLARE_TOKEN, transport=transport).zones()

    assert raised.value.code == DDNS_CODE_PROVIDER_UNREACHABLE
    assert raised.value.detail == "timed out"


# --- Aliyun -----------------------------------------------------------------


def aliyun_query(url: str) -> dict:
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))


def test_aliyun_signs_each_query_with_the_access_key():
    fake = FakeAliyun(["example.cn"])
    api = DdnsAliyunApi(
        ALIYUN_KEY_ID,
        ALIYUN_SECRET,
        transport=fake,
        clock=lambda: 1766400000.0,
        nonce=lambda: "nonce-1",
    )

    assert api.zones() == [DdnsZone(name="example.cn", zone_id="example.cn")]

    query = aliyun_query(fake.requests[0][1])
    signature = query.pop("Signature")
    assert query["Action"] == "DescribeDomains"
    assert query["Version"] == "2015-01-09"
    assert query["AccessKeyId"] == ALIYUN_KEY_ID
    assert query["Timestamp"] == "2025-12-22T10:40:00Z"
    assert query["SignatureNonce"] == "nonce-1"
    assert signature == aliyun_signature(query, ALIYUN_SECRET)
    assert fake.requests[0][1].startswith("https://alidns.aliyuncs.com/?")


def test_aliyun_reads_the_name_on_the_default_line_and_writes_it():
    fake = FakeAliyun(["example.cn"])
    api = DdnsAliyunApi(ALIYUN_KEY_ID, ALIYUN_SECRET, transport=fake)
    zone = DdnsZone(name="example.cn", zone_id="example.cn")
    fake.add("home.example.cn", "A", "198.51.100.1", ttl=300)
    fake.add("home.example.cn", "A", "198.51.100.2", line="telecom")

    records = api.records(zone, "home")
    api.update(zone, "home", records[0], "203.0.113.7")
    api.create(zone, "@", "A", "203.0.113.7")

    assert [record.value for record in records] == ["198.51.100.1"]
    assert aliyun_query(fake.requests[0][1])["SubDomain"] == "home.example.cn"
    (update_action, update), (add_action, add) = fake.writes
    assert update_action == "UpdateDomainRecord"
    assert (update["RR"], update["Type"], update["Value"], update["TTL"]) == (
        "home",
        "A",
        "203.0.113.7",
        "300",
    )
    assert add_action == "AddDomainRecord"
    assert (add["DomainName"], add["RR"], add["TTL"]) == ("example.cn", "@", "600")


def test_aliyun_bad_signature_text_stops_before_what_it_signed():
    """Aliyun quotes the signed text, AccessKey ID among it, after the reason."""
    fake = FakeAliyun([])
    fake.list_refusal = json_answer(
        400,
        {
            "Code": "SignatureDoesNotMatch",
            "Message": "Specified signature is not matched with our calculation."
            " server string to sign is:GET&%2F&AccessKeyId%3DLTAI0000",
        },
    )

    with pytest.raises(DdnsProviderError) as raised:
        DdnsAliyunApi(ALIYUN_KEY_ID, ALIYUN_SECRET, transport=fake).zones()

    assert raised.value.detail == (
        "SignatureDoesNotMatch: Specified signature is not matched with our"
        " calculation (DescribeDomains)"
    )


@pytest.mark.parametrize(
    "code",
    ["Forbidden.RAM", "InvalidAccessKeyId.NotFound", "SignatureDoesNotMatch"],
)
def test_aliyun_refusing_the_key_is_a_refused_credential(code):
    fake = FakeAliyun([])
    fake.list_refusal = json_answer(
        403,
        {
            "RequestId": "r",
            "HostId": "alidns.aliyuncs.com",
            "Code": code,
            "Message": "User not authorized to operate on the specified resource.",
        },
    )

    with pytest.raises(DdnsProviderError) as raised:
        DdnsAliyunApi(ALIYUN_KEY_ID, ALIYUN_SECRET, transport=fake).zones()

    assert raised.value.code == DDNS_CODE_CREDENTIAL_REFUSED
    assert raised.value.detail == (
        f"{code}: User not authorized to operate on the specified resource."
        " (DescribeDomains)"
    )


def test_aliyun_throttling_is_not_a_refused_credential():
    fake = FakeAliyun([])
    fake.list_refusal = json_answer(
        400, {"Code": "Throttling.User", "Message": "Request was denied."}
    )

    with pytest.raises(DdnsProviderError) as raised:
        DdnsAliyunApi(ALIYUN_KEY_ID, ALIYUN_SECRET, transport=fake).zones()

    assert raised.value.code == DDNS_CODE_PROVIDER_UNREACHABLE


# --- DNSPod -----------------------------------------------------------------


def test_dnspod_signs_each_post_with_tc3():
    fake = FakeDnspod(["example.cn"])
    api = DdnsDnspodApi(
        DNSPOD_SECRET_ID, DNSPOD_SECRET_KEY, transport=fake, clock=lambda: 1766400000
    )

    assert api.zones() == [DdnsZone(name="example.cn", zone_id="0")]

    method, url, headers, body = fake.requests[0]
    assert (method, url) == ("POST", "https://dnspod.tencentcloudapi.com/")
    assert headers["X-TC-Action"] == "DescribeDomainList"
    assert headers["X-TC-Version"] == "2021-03-23"
    assert headers["X-TC-Timestamp"] == "1766400000"
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert headers["Authorization"] == tc3_authorization(
        secret_id=DNSPOD_SECRET_ID,
        secret_key=DNSPOD_SECRET_KEY,
        host="dnspod.tencentcloudapi.com",
        service="dnspod",
        payload=body,
        timestamp=1766400000,
    )
    assert f"Credential={DNSPOD_SECRET_ID}/2025-12-22/dnspod/tc3_request" in (
        headers["Authorization"]
    )


def test_dnspod_reads_and_writes_the_name_on_the_default_line():
    fake = FakeDnspod(["example.cn"])
    api = DdnsDnspodApi(DNSPOD_SECRET_ID, DNSPOD_SECRET_KEY, transport=fake)
    zone = DdnsZone(name="example.cn", zone_id="0")

    assert api.records(zone, "home") == []
    fake.add("home", "AAAA", "2001:db8::1", ttl=120)
    records = api.records(zone, "home")
    api.update(zone, "home", records[0], "2001:db8::7")
    api.create(zone, "home", "A", "203.0.113.7")

    assert json.loads(fake.requests[0][3]) == {
        "Domain": "example.cn",
        "Subdomain": "home",
        "Limit": 3000,
    }
    assert fake.writes == [
        (
            "ModifyRecord",
            {
                "Domain": "example.cn",
                "SubDomain": "home",
                "RecordType": "AAAA",
                "RecordLine": "默认",
                "Value": "2001:db8::7",
                "RecordId": int(records[0].record_id),
                "TTL": 120,
            },
        ),
        (
            "CreateRecord",
            {
                "Domain": "example.cn",
                "SubDomain": "home",
                "RecordType": "A",
                "RecordLine": "默认",
                "Value": "203.0.113.7",
                "TTL": 600,
            },
        ),
    ]


def test_dnspod_refusing_the_key_is_a_refused_credential():
    fake = FakeDnspod([])
    fake.list_refusal = json_answer(
        200,
        {
            "Response": {
                "Error": {
                    "Code": "AuthFailure.SecretIdNotFound",
                    "Message": "The SecretId is not found.",
                },
                "RequestId": "r",
            }
        },
    )

    with pytest.raises(DdnsProviderError) as raised:
        DdnsDnspodApi("AKIDx", "k", transport=fake).zones()

    assert raised.value.code == DDNS_CODE_CREDENTIAL_REFUSED
    assert raised.value.detail == (
        "AuthFailure.SecretIdNotFound: The SecretId is not found. (DescribeDomainList)"
    )


def test_dnspod_with_no_domain_lists_none():
    fake = FakeDnspod([])
    fake.list_refusal = json_answer(
        200,
        {
            "Response": {
                "Error": {"Code": "ResourceNotFound.NoDataOfDomain", "Message": ""},
                "RequestId": "r",
            }
        },
    )

    assert DdnsDnspodApi("AKIDx", "k", transport=fake).zones() == []


# --- Hurricane Electric -------------------------------------------------------


def test_he_posts_the_name_the_key_and_the_address_as_a_form():
    fake = FakeHe({("home.example.com", "A"): "1.2.3.6"})
    api = provider_api(DDNS_HE, key_id="", secret=HE_KEY, transport=fake)

    api.set_address("home.example.com", "A", "1.2.3.7")

    method, url, headers, body = fake.requests[0]
    assert (method, url) == ("POST", "https://dyn.dns.he.net/nic/update")
    assert headers["Content-Type"] == "application/x-www-form-urlencoded"
    assert headers["User-Agent"] == DDNS_USER_AGENT
    assert "Authorization" not in headers
    assert dict(urllib.parse.parse_qsl(body.decode())) == {
        "hostname": "home.example.com",
        "password": HE_KEY,
        "myip": "1.2.3.7",
    }
    assert fake.records[("home.example.com", "A")] == "1.2.3.7"


@pytest.mark.parametrize("text", ["good 1.2.3.7", "nochg 1.2.3.7", "nochg"])
def test_he_good_and_nochg_take_the_address(text):
    fake = FakeHe({})
    fake.answer = text_answer(text)

    DdnsHeApi(HE_KEY, transport=fake).set_address("h.example.com", "A", "1.2.3.7")


@pytest.mark.parametrize(
    "answer, code, detail",
    [
        (
            text_answer("badauth"),
            DDNS_CODE_CREDENTIAL_REFUSED,
            "badauth: Hurricane Electric refused the DDNS key of h.example.com (A)",
        ),
        (
            text_answer("Authorization Required", 401),
            DDNS_CODE_CREDENTIAL_REFUSED,
            "badauth: Hurricane Electric refused the DDNS key of h.example.com (A)",
        ),
        (
            text_answer("nohost"),
            DDNS_CODE_RECORD_REFUSED,
            "nohost: h.example.com holds no A record with dynamic DNS on",
        ),
        (
            text_answer("notfqdn"),
            DDNS_CODE_RECORD_REFUSED,
            "notfqdn: h.example.com is not a full domain name (A)",
        ),
        (
            text_answer("abuse"),
            DDNS_CODE_UPDATE_THROTTLED,
            "abuse: Hurricane Electric refuses updates of h.example.com for now (A)",
        ),
        (
            text_answer("911"),
            DDNS_CODE_PROVIDER_UNREACHABLE,
            "911: Hurricane Electric did not update h.example.com (A)",
        ),
        (
            text_answer("<html>Bad Gateway</html>", 502),
            DDNS_CODE_PROVIDER_UNREACHABLE,
            "HTTP 502: Hurricane Electric did not update h.example.com (A)",
        ),
    ],
)
def test_he_answers_become_the_refusals(answer, code, detail):
    fake = FakeHe({})
    fake.answer = answer

    with pytest.raises(DdnsProviderError) as raised:
        DdnsHeApi(HE_KEY, transport=fake).set_address("h.example.com", "A", "1.2.3.7")

    assert (raised.value.code, raised.value.detail) == (code, detail)


def test_he_not_reached_is_unreachable():
    def transport(method, url, *, headers, body):
        raise ConnectionError("timed out")

    with pytest.raises(DdnsProviderError) as raised:
        DdnsHeApi(HE_KEY, transport=transport).set_address("h.example.com", "A", "x")

    assert raised.value.code == DDNS_CODE_PROVIDER_UNREACHABLE
