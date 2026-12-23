"""The vendors' clients against recorded answers.

Every request names the hub in its User-Agent; SakuraFrp's refused key is
HTTP 500 with ``{"code": 401}``; OpenFrp's 401 is a login that expired, and
a new ``Authorization`` in any answer's header is handed on. ChmlFrp
answers HTTP 200 with a ``code`` of its own, 401 for a refused access token,
which is renewed once. QZhua Account takes form bodies as a public client
and answers OAuth's errors.
"""

import json
import urllib.parse

import pytest

from neutrino_hub.exceptions import FrpVendorError
from neutrino_hub.modules.frp.constants import (
    FRP_CHMLFRP_API,
    FRP_CHMLFRP_DEVICE_URL,
    FRP_CHMLFRP_REVOKE_URL,
    FRP_CHMLFRP_TOKEN_URL,
    FRP_OPENFRP_API,
    FRP_SAKURAFRP_API,
    FRP_USER_AGENT,
    FRP_VERSION,
)
from neutrino_hub.modules.frp.vendor_api import (
    ChmlFrpApi,
    OpenFrpApi,
    QzhuaAccountApi,
    QzhuaTokens,
    SakuraFrpApi,
)
from tests.modules.frp.fake_vendors import (
    CHMLFRP_NODE_CONFIG,
    CHMLFRP_TUNNELS,
    OPENFRP_AUTHORIZATION,
    QZHUA_ACCESS_TOKEN,
    QZHUA_CLIENT_ID,
    QZHUA_DEVICE_CODE,
    QZHUA_REFRESH_TOKEN,
    QZHUA_VERIFICATION_URL,
    SAKURAFRP_CONFIG,
    SAKURAFRP_KEY,
    FakeVendors,
    answer,
    chmlfrp_answer,
    openfrp_answer,
    qzhua_error,
    qzhua_tokens,
)


@pytest.fixture
def vendors():
    return FakeVendors()


def test_every_request_names_the_hub(vendors):
    sakura = SakuraFrpApi(SAKURAFRP_KEY, transport=vendors)
    openfrp = OpenFrpApi(OPENFRP_AUTHORIZATION, transport=vendors)

    sakura.user_info()
    sakura.tunnels()
    sakura.nodes()
    sakura.tunnel_config("114514")
    openfrp.user_proxies()
    openfrp.node_list()
    openfrp.node_conf("41")
    openfrp.request_login("key")
    openfrp.poll_login("uuid")

    assert len(vendors.requests) == 9
    assert all(
        headers["User-Agent"] == FRP_USER_AGENT for _, _, headers, _ in vendors.requests
    )
    assert FRP_USER_AGENT.startswith("Neutrino/")


def test_sakurafrp_takes_the_key_as_a_bearer_token(vendors):
    SakuraFrpApi(SAKURAFRP_KEY, transport=vendors).tunnels()

    _, url, headers, _ = vendors.requests[0]
    assert url == f"{FRP_SAKURAFRP_API}/tunnels"
    assert headers["Authorization"] == f"Bearer {SAKURAFRP_KEY}"


def test_sakurafrp_asks_a_tunnels_config_for_the_carried_frpc(vendors):
    text = SakuraFrpApi(SAKURAFRP_KEY, transport=vendors).tunnel_config("114514")

    method, url, _, body = vendors.requests[0]
    assert (method, url) == ("POST", f"{FRP_SAKURAFRP_API}/tunnel/config")
    assert urllib.parse.parse_qs(body.decode()) == {
        "query": ["114514"],
        "frpc": [FRP_VERSION],
    }
    assert text == SAKURAFRP_CONFIG


def test_a_key_sakurafrp_refuses_is_frp_credential_refused(vendors):
    vendors.answers[("GET", f"{FRP_SAKURAFRP_API}/user/info")] = answer(
        {"code": 401, "msg": "访问密钥无效"}, status=500
    )

    with pytest.raises(FrpVendorError) as refused:
        SakuraFrpApi("wrong", transport=vendors).user_info()

    assert refused.value.code == "frp_credential_refused"
    assert refused.value.params == {"title": "SakuraFrp"}


def test_another_sakurafrp_error_names_its_status_and_message(vendors):
    vendors.answers[("GET", f"{FRP_SAKURAFRP_API}/tunnels")] = answer(
        {"code": 403, "msg": "无权访问"}, status=403
    )

    with pytest.raises(FrpVendorError) as refused:
        SakuraFrpApi(SAKURAFRP_KEY, transport=vendors).tunnels()

    assert refused.value.code == "frp_vendor_unreachable"
    assert refused.value.params == {
        "title": "SakuraFrp",
        "detail": "HTTP 403: 无权访问",
    }


def test_a_vendor_not_reached_is_frp_vendor_unreachable(vendors):
    vendors.answers.clear()

    with pytest.raises(FrpVendorError) as refused:
        OpenFrpApi(OPENFRP_AUTHORIZATION, transport=vendors).node_list()

    assert refused.value.code == "frp_vendor_unreachable"
    assert refused.value.params["title"] == "OpenFrp"


def test_openfrp_takes_the_authorization_as_the_header_itself(vendors):
    OpenFrpApi(OPENFRP_AUTHORIZATION, transport=vendors).user_proxies()

    method, url, headers, body = vendors.requests[0]
    assert (method, url) == ("POST", f"{FRP_OPENFRP_API}/getUserProxies")
    assert headers["Authorization"] == OPENFRP_AUTHORIZATION
    assert json.loads(body) == {}


def test_openfrp_asks_a_nodes_config_by_its_number(vendors):
    OpenFrpApi(OPENFRP_AUTHORIZATION, transport=vendors).node_conf("41")

    assert json.loads(vendors.requests[0][3]) == {"node_id": 41}


def test_openfrps_401_is_frp_not_signed_in(vendors):
    vendors.answers[("POST", f"{FRP_OPENFRP_API}/getUserProxies")] = answer(
        {"flag": False, "msg": "未登录"}, status=401
    )

    with pytest.raises(FrpVendorError) as refused:
        OpenFrpApi(OPENFRP_AUTHORIZATION, transport=vendors).user_proxies()

    assert refused.value.code == "frp_not_signed_in"


def test_a_rotated_authorization_is_handed_on_and_used_from_then(vendors):
    rotated = []
    vendors.answers[("POST", f"{FRP_OPENFRP_API}/getUserProxies")] = openfrp_answer(
        {"total": 0, "list": []}, headers={"authorization": "OPENFRPsecond"}
    )
    api = OpenFrpApi(
        OPENFRP_AUTHORIZATION, on_rotated=rotated.append, transport=vendors
    )

    api.user_proxies()
    api.user_proxies()
    api.node_list()

    assert rotated == ["OPENFRPsecond"]
    assert [headers["Authorization"] for _, _, headers, _ in vendors.requests] == [
        OPENFRP_AUTHORIZATION,
        "OPENFRPsecond",
        "OPENFRPsecond",
    ]


def test_an_answer_whose_flag_is_off_is_frp_vendor_unreachable(vendors):
    vendors.answers[("POST", f"{FRP_OPENFRP_API}/getNodeList")] = answer(
        {"data": None, "flag": False, "msg": "节点列表获取失败"}
    )

    with pytest.raises(FrpVendorError) as refused:
        OpenFrpApi(OPENFRP_AUTHORIZATION, transport=vendors).node_list()

    assert refused.value.params["detail"] == "节点列表获取失败"


def test_the_login_asks_with_the_public_key_and_reads_the_url(vendors):
    url, request_uuid = OpenFrpApi(transport=vendors).request_login("v6rrxUpQ3-M1=")

    assert json.loads(vendors.requests[0][3]) == {"public_key": "v6rrxUpQ3-M1="}
    assert url.startswith("https://console.openfrp.net/usercenter?argoaccess=")
    assert request_uuid == "9a23ed00-07e6-4f11-bcfd-b0216e3bcacf"


def test_the_poll_is_pending_on_204_and_answers_the_sealed_data_on_200(vendors):
    api = OpenFrpApi(transport=vendors)
    pending = api.poll_login("9a23")
    vendors.answers[("GET", "https://access.openfrp.net/argoAccess/pollLogin")] = (
        answer(
            {
                "code": 200,
                "data": {"authorization_data": "CqWR", "request_uuid": "9a23"},
            },
            headers={"x-request-public-key": "I9E_WWIG="},
        )
    )

    assert pending is None
    assert api.poll_login("9a23") == ("CqWR", "I9E_WWIG=")
    assert vendors.requests[0][1].endswith("pollLogin?request_uuid=9a23")


# --- ChmlFrp ---


class FakeTokens:
    """The sign-in's access tokens, a new one at each renewal."""

    def __init__(self):
        self.asked: list = []

    def __call__(self, is_renewed: bool) -> str:
        self.asked.append(is_renewed)
        return f"{QZHUA_ACCESS_TOKEN}.{len(self.asked)}"


def test_chmlfrp_takes_the_access_token_as_a_bearer_token_and_names_the_hub(
    vendors,
):
    tokens = FakeTokens()
    api = ChmlFrpApi(tokens, transport=vendors)

    assert [row["name"] for row in api.tunnels()][0] == "neutrino"
    assert api.nodes()[0]["name"] == "英国伦敦"

    assert tokens.asked == [False, False]
    for method, url, headers, body in vendors.requests:
        assert method == "GET" and body is None
        assert headers["Authorization"].startswith(f"Bearer {QZHUA_ACCESS_TOKEN}.")
        assert headers["User-Agent"] == FRP_USER_AGENT
        assert QZHUA_ACCESS_TOKEN not in url


def test_chmlfrp_asks_a_nodes_config_by_its_name_and_the_tunnels(vendors):
    api = ChmlFrpApi(FakeTokens(), transport=vendors)

    assert api.tunnel_config("重庆联通", "neutrino") == CHMLFRP_NODE_CONFIG
    assert api.tunnel_config("重庆联通") == CHMLFRP_NODE_CONFIG

    queries = [
        urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        for _, url, _, _ in vendors.requests
    ]
    assert queries == [
        {"node": ["重庆联通"], "tunnel_names": ["neutrino"]},
        {"node": ["重庆联通"]},
    ]


@pytest.mark.parametrize(
    "refused",
    [chmlfrp_answer(None, code=401, msg="无效的登录状态"), answer(b"{}", status=401)],
)
def test_a_refused_access_token_is_renewed_once_and_asked_again(vendors, refused):
    """ChmlFrp refuses with HTTP 200 and code 401, as recorded."""
    tokens = FakeTokens()
    vendors.answers[("GET", f"{FRP_CHMLFRP_API}/tunnel")] = [
        refused,
        chmlfrp_answer(CHMLFRP_TUNNELS),
    ]

    rows = ChmlFrpApi(tokens, transport=vendors).tunnels()

    assert rows[0]["name"] == "neutrino"
    assert tokens.asked == [False, True]
    assert vendors.requests[1][2]["Authorization"] == (f"Bearer {QZHUA_ACCESS_TOKEN}.2")


def test_a_renewed_access_token_chmlfrp_refuses_too_is_frp_not_signed_in(vendors):
    vendors.answers[("GET", f"{FRP_CHMLFRP_API}/tunnel")] = chmlfrp_answer(
        None, code=401, msg="无效的登录状态"
    )

    with pytest.raises(FrpVendorError) as raised:
        ChmlFrpApi(FakeTokens(), transport=vendors).tunnels()

    assert raised.value.code == "frp_not_signed_in"
    assert raised.value.params == {"title": "ChmlFrp"}
    assert len(vendors.requests) == 2


@pytest.mark.parametrize(("code", "msg"), [(400, "缺少登录态"), (403, "")])
def test_a_chmlfrp_400_or_403_is_frp_credential_refused(vendors, code, msg):
    vendors.answers[("GET", f"{FRP_CHMLFRP_API}/tunnel")] = chmlfrp_answer(
        None, code=code, msg=msg
    )

    with pytest.raises(FrpVendorError) as raised:
        ChmlFrpApi(FakeTokens(), transport=vendors).tunnels()

    assert raised.value.code == "frp_credential_refused"
    assert raised.value.params == {"title": "ChmlFrp"}


def test_another_chmlfrp_code_names_itself_and_its_message(vendors):
    vendors.answers[("GET", f"{FRP_CHMLFRP_API}/tunnel")] = chmlfrp_answer(
        None, code=500, msg="服务器内部错误"
    )

    with pytest.raises(FrpVendorError) as raised:
        ChmlFrpApi(FakeTokens(), transport=vendors).tunnels()

    assert raised.value.code == "frp_vendor_unreachable"
    assert raised.value.params["detail"] == "code 500: 服务器内部错误"


@pytest.mark.parametrize(
    "held",
    [answer(b"<html>bad gateway</html>", status=502), answer(b"not json")],
)
def test_a_chmlfrp_answer_that_is_not_its_shape_is_refused(vendors, held):
    vendors.answers[("GET", f"{FRP_CHMLFRP_API}/tunnel")] = held

    with pytest.raises(FrpVendorError) as raised:
        ChmlFrpApi(FakeTokens(), transport=vendors).tunnels()

    assert raised.value.code == "frp_vendor_unreachable"


def test_a_chmlfrp_config_with_no_text_is_frp_config_unusable(vendors):
    vendors.answers[("GET", f"{FRP_CHMLFRP_API}/tunnel_config")] = chmlfrp_answer("")

    with pytest.raises(FrpVendorError) as raised:
        ChmlFrpApi(FakeTokens(), transport=vendors).tunnel_config("重庆联通")

    assert raised.value.code == "frp_config_unusable"


# --- QZhua Account ---


def form(request) -> dict:
    """A recorded request's form body."""
    return dict(urllib.parse.parse_qsl(request[3].decode()))


def test_the_device_code_is_asked_as_a_public_client_with_the_scopes(vendors):
    device = QzhuaAccountApi(QZHUA_CLIENT_ID, transport=vendors).request_device_code()

    assert device.device_code == QZHUA_DEVICE_CODE
    assert device.verification_url == QZHUA_VERIFICATION_URL
    assert (device.interval, device.expires_in) == (5.0, 600.0)
    method, url, headers, _ = vendors.requests[0]
    assert (method, url) == ("POST", FRP_CHMLFRP_DEVICE_URL)
    assert headers["Content-Type"] == "application/x-www-form-urlencoded"
    assert headers["User-Agent"] == FRP_USER_AGENT
    assert form(vendors.requests[0]) == {
        "client_id": QZHUA_CLIENT_ID,
        "scope": "offline_access chmlfrp_api",
    }


def test_a_device_answer_without_the_complete_url_takes_the_plain_one(vendors):
    vendors.answers[("POST", FRP_CHMLFRP_DEVICE_URL)] = answer(
        {"device_code": "d", "verification_uri": "https://account.qzhua.net/device"}
    )

    device = QzhuaAccountApi(QZHUA_CLIENT_ID, transport=vendors).request_device_code()

    assert device.verification_url == "https://account.qzhua.net/device"
    assert (device.interval, device.expires_in) == (5.0, 300.0)


@pytest.mark.parametrize(
    ("held", "detail"),
    [
        (qzhua_error("invalid_client", status=401), "HTTP 401: invalid_client"),
        (answer({"user_code": "X"}), "HTTP 200"),
    ],
)
def test_a_device_code_refused_is_frp_vendor_unreachable(vendors, held, detail):
    vendors.answers[("POST", FRP_CHMLFRP_DEVICE_URL)] = held

    with pytest.raises(FrpVendorError) as raised:
        QzhuaAccountApi(QZHUA_CLIENT_ID, transport=vendors).request_device_code()

    assert raised.value.code == "frp_vendor_unreachable"
    assert raised.value.params["detail"] == detail


def test_the_poll_hands_back_the_tokens_or_the_oauth_error(vendors):
    vendors.answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = [
        qzhua_error("authorization_pending"),
        qzhua_error("slow_down"),
        qzhua_tokens(),
    ]
    api = QzhuaAccountApi(QZHUA_CLIENT_ID, transport=vendors)

    assert api.poll_device_code(QZHUA_DEVICE_CODE) == "authorization_pending"
    assert api.poll_device_code(QZHUA_DEVICE_CODE) == "slow_down"
    tokens = api.poll_device_code(QZHUA_DEVICE_CODE)

    assert tokens == QzhuaTokens(
        access_token=QZHUA_ACCESS_TOKEN,
        refresh_token=QZHUA_REFRESH_TOKEN,
        expires_in=299.0,
    )
    assert form(vendors.requests[0]) == {
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        "device_code": QZHUA_DEVICE_CODE,
        "client_id": QZHUA_CLIENT_ID,
    }


def test_a_poll_answer_that_is_no_oauth_answer_is_frp_vendor_unreachable(vendors):
    vendors.answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = answer(
        b"<html>bad gateway</html>", status=502
    )

    with pytest.raises(FrpVendorError) as raised:
        QzhuaAccountApi(QZHUA_CLIENT_ID, transport=vendors).poll_device_code("d")

    assert raised.value.code == "frp_vendor_unreachable"
    assert raised.value.params["detail"] == "HTTP 502"


def test_the_refresh_grant_sends_the_refresh_token_in_the_body(vendors):
    vendors.answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = qzhua_tokens(
        "QzhuaAccessToken.second", ""
    )

    tokens = QzhuaAccountApi(QZHUA_CLIENT_ID, transport=vendors).refresh(
        QZHUA_REFRESH_TOKEN
    )

    assert tokens.access_token == "QzhuaAccessToken.second"
    assert tokens.refresh_token == ""
    _, url, headers, _ = vendors.requests[0]
    assert QZHUA_REFRESH_TOKEN not in url and "Authorization" not in headers
    assert form(vendors.requests[0]) == {
        "grant_type": "refresh_token",
        "refresh_token": QZHUA_REFRESH_TOKEN,
        "client_id": QZHUA_CLIENT_ID,
    }


@pytest.mark.parametrize(
    ("held", "code"),
    [
        (qzhua_error("invalid_grant"), "frp_not_signed_in"),
        (qzhua_error("invalid_client", status=401), "frp_not_signed_in"),
        (answer(b"", status=503), "frp_vendor_unreachable"),
    ],
)
def test_a_refused_refresh_is_frp_not_signed_in(vendors, held, code):
    vendors.answers[("POST", FRP_CHMLFRP_TOKEN_URL)] = held

    with pytest.raises(FrpVendorError) as raised:
        QzhuaAccountApi(QZHUA_CLIENT_ID, transport=vendors).refresh(QZHUA_REFRESH_TOKEN)

    assert raised.value.code == code
    assert QZHUA_REFRESH_TOKEN not in str(raised.value.params)


def test_the_revocation_names_the_refresh_token(vendors):
    api = QzhuaAccountApi(QZHUA_CLIENT_ID, transport=vendors)

    assert api.revoke(QZHUA_REFRESH_TOKEN) is True

    assert vendors.urls() == [FRP_CHMLFRP_REVOKE_URL]
    assert form(vendors.requests[0]) == {
        "token": QZHUA_REFRESH_TOKEN,
        "token_type_hint": "refresh_token",
        "client_id": QZHUA_CLIENT_ID,
    }
