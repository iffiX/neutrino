"""frpc's file from a vendor's config, and frpc's lines read as states.

The file holds the named fields alone: a vendor's config carrying a
plugin, visitors, a web server, includes or another tunnel's proxy gives a
file without any of them, and the hub sets ``localIP``, ``localPort``,
``loginFailExit`` and ``log.to`` itself.
"""

import tomllib

import pytest

from neutrino_hub.modules.frp.renderer import (
    ini_server,
    judge_exit,
    plain_lines,
    refused_line,
    render_frpc,
    render_ini_frpc,
    render_server_frpc,
    server_port,
)
from tests.modules.frp.fake_vendors import (
    CHMLFRP_NODE_CONFIG,
    OPENFRP_NODE_CONFIG,
    SAKURAFRP_CONFIG,
)


def rendered(text=SAKURAFRP_CONFIG, name="neutrino", port=18443) -> dict:
    return tomllib.loads(render_frpc(text, tunnel_name=name, loopback_port=port))


def test_the_file_holds_the_named_fields_and_the_hubs_own():
    assert rendered() == {
        "serverAddr": "frp-a.natfrp.cloud",
        "serverPort": 7001,
        "user": "a1b2c3d4.neutrino",
        "loginFailExit": True,
        "log": {"to": "console"},
        "auth": {"method": "token", "token": "SakuraFrpNodeToken"},
        "metadatas": {"sakura": "neutrino"},
        "transport": {
            "protocol": "tcp",
            "tls": {"enable": True},
            "heartbeatInterval": 30,
        },
        "proxies": [
            {
                "name": "neutrino",
                "type": "tcp",
                "remotePort": 41234,
                "localIP": "127.0.0.1",
                "localPort": 18443,
                "transport": {"useEncryption": True},
                "metadatas": {"tunnel": "114514"},
            }
        ],
    }


@pytest.mark.parametrize("left_out", ["includes", "webServer", "visitors"])
def test_a_part_the_hub_does_not_name_is_left_out(left_out):
    assert left_out not in rendered()


def test_the_proxys_plugin_and_every_other_tunnel_are_left_out():
    proxies = rendered()["proxies"]

    assert [proxy["name"] for proxy in proxies] == ["neutrino"]
    assert "plugin" not in proxies[0]


def test_the_tunnel_of_the_name_is_taken_from_a_nodes_config():
    proxies = rendered(OPENFRP_NODE_CONFIG, port=18444)["proxies"]

    assert proxies == [
        {
            "name": "neutrino",
            "type": "tcp",
            "remotePort": 51607,
            "localIP": "127.0.0.1",
            "localPort": 18444,
        }
    ]


def test_a_config_without_the_tunnel_is_refused():
    with pytest.raises(ValueError):
        render_frpc(SAKURAFRP_CONFIG, tunnel_name="gone", loopback_port=18443)


def test_text_that_is_not_toml_is_refused():
    with pytest.raises(ValueError):
        render_frpc("[common]\nserver_addr = x\n[[", tunnel_name="x", loopback_port=1)


def test_a_string_with_quotes_and_a_line_break_stays_one_value():
    text = 'user = "a\\"b\\nc"\n[[proxies]]\nname = "n"\ntype = "tcp"\n'

    assert rendered(text, name="n")["user"] == 'a"b\nc'


def test_the_server_port_is_read_and_defaults_to_frps_own():
    assert server_port(SAKURAFRP_CONFIG) == 7001
    assert server_port('serverAddr = "x"\n') == 7000


# What frpc 0.71.1 wrote against a local frps, colour codes and all.
RECORDED_REFUSED = [
    "\x1b[1;34m2026-10-19 21:43:20.898 [I] [sub/root.go:194] start frpc service "
    "for config file [frpc.toml] with aggregated configuration",
    "\x1b[0m\x1b[1;34m2026-10-19 21:43:20.899 [I] [client/service.go:355] "
    "[20f7dbaa3d10298d] login to server success, get run id [20f7dbaa3d10298d]",
    "\x1b[0m\x1b[1;34m2026-10-19 21:43:20.899 [I] [proxy/proxy_manager.go:183] "
    "[20f7dbaa3d10298d] proxy added: [neutrino]",
    "\x1b[0m\x1b[1;33m2026-10-19 21:43:20.899 [W] [client/control.go:172] "
    "[20f7dbaa3d10298d] [neutrino] start error: proxy [acct.neutrino] already "
    "exists",
    "\x1b[0m",
]
RECORDED_WRONG_TOKEN = [
    "\x1b[1;34m2026-10-19 21:43:22.900 [I] [client/service.go:335] try to "
    "connect to server...",
    "\x1b[0m\x1b[1;33m2026-10-19 21:43:22.900 [W] [client/service.go:346] "
    "connect to server error: token in login doesn't match token from "
    "configuration",
    "\x1b[0mlogin to the server failed: token in login doesn't match token "
    "from configuration. With loginFailExit enabled, no additional retries will "
    "be attempted",
]
RECORDED_NO_NODE = [
    "\x1b[0m\x1b[1;33m2026-10-19 21:43:23.405 [W] [client/service.go:346] "
    "connect to server error: dial tcp 127.0.0.1:17999: connect: connection "
    "refused",
    "\x1b[0mlogin to the server failed: dial tcp 127.0.0.1:17999: connect: "
    "connection refused. With loginFailExit enabled, no additional retries will "
    "be attempted",
]


def test_frpcs_recorded_lines_read_as_their_states():
    refused = plain_lines(RECORDED_REFUSED)

    assert refused_line(refused) == (
        "2026-10-19 21:43:20.899 [W] [client/control.go:172] [20f7dbaa3d10298d] "
        "[neutrino] start error: proxy [acct.neutrino] already exists"
    )
    assert judge_exit(plain_lines(RECORDED_WRONG_TOKEN))[0] == "login_failed"
    assert judge_exit(plain_lines(RECORDED_NO_NODE))[0] == "unreachable"
    assert not any("\x1b" in line for line in refused)


def test_the_last_word_about_the_tunnel_decides_whether_it_was_refused():
    refused = [
        "[I] [service.go:1] login to server success",
        "[W] [control.go:2] [neutrino] start error: port already used",
    ]
    taken_later = refused + ["[I] [control.go:3] [neutrino] start proxy success"]

    assert refused_line(refused) == refused[1]
    assert refused_line(taken_later) == ""
    assert refused_line([]) == ""


@pytest.mark.parametrize(
    ("line", "state"),
    [
        (
            "[E] [service.go:9] login to the server failed: token in login "
            "doesn't match token from configuration",
            "login_failed",
        ),
        (
            "[E] login to the server failed: dial tcp 1.2.3.4:7000: connect: "
            "connection refused",
            "unreachable",
        ),
        ("[E] login to the server failed: i/o timeout", "unreachable"),
        ("[E] something else ended it", "unreachable"),
    ],
)
def test_an_ended_frpc_is_judged_by_its_last_lines(line, state):
    assert judge_exit(["[I] start frpc service", line]) == (state, line)


def test_an_ended_frpc_that_wrote_nothing_is_unreachable():
    assert judge_exit(["", "  "]) == ("unreachable", "")


# --- ChmlFrp's INI ---


def test_chmlfrps_ini_gives_the_named_fields_under_their_toml_names():
    text = render_ini_frpc(
        CHMLFRP_NODE_CONFIG, tunnel_name="neutrino", loopback_port=18445
    )

    assert tomllib.loads(text) == {
        "serverAddr": "cq.chmlfrp.example",
        "serverPort": 7000,
        "user": "ChmlFrpUserToken0123456789",  # scan: allow
        "auth": {"token": "ChmlFrpNodeToken"},
        "transport": {"tls": {"enable": False}},
        "loginFailExit": True,
        "log": {"to": "console"},
        "proxies": [
            {
                "name": "neutrino",
                "type": "tcp",
                "remotePort": 45678,
                "transport": {"useEncryption": False, "useCompression": True},
                "localIP": "127.0.0.1",
                "localPort": 18445,
            }
        ],
    }


def test_chmlfrps_ini_leaves_out_the_admin_port_plugins_and_other_tunnels():
    text = render_ini_frpc(
        CHMLFRP_NODE_CONFIG, tunnel_name="neutrino", loopback_port=18445
    )

    for left_out in ("admin", "plugin", "docker", "45679", "192.168.1.9"):
        assert left_out not in text


def test_an_ini_asking_for_tls_and_metadata_keeps_them():
    ini = (
        "[common]\nserver_addr = a.example\ntls_enable = true\nmeta_area = cq\n"
        "[t]\ntype = tcp\nremote_port = 1\nmeta_id = 7\n"
    )

    parsed = tomllib.loads(render_ini_frpc(ini, tunnel_name="t", loopback_port=1))

    assert parsed["transport"] == {"tls": {"enable": True}}
    assert parsed["metadatas"] == {"area": "cq"}
    assert parsed["proxies"][0]["metadatas"] == {"id": "7"}
    assert "serverPort" not in parsed


@pytest.mark.parametrize(
    ("text", "name"),
    [
        (CHMLFRP_NODE_CONFIG, "missing"),
        (CHMLFRP_NODE_CONFIG, "common"),
        ("[t]\ntype = tcp\n", "t"),
        ("not ini at all", "t"),
    ],
)
def test_an_ini_without_the_tunnel_or_common_is_refused(text, name):
    with pytest.raises(ValueError):
        render_ini_frpc(text, tunnel_name=name, loopback_port=18445)


def test_the_ini_names_where_frpc_logs_in():
    assert ini_server(CHMLFRP_NODE_CONFIG) == ("cq.chmlfrp.example", 7000)
    assert ini_server("[common]\nserver_addr = b.example\n") == ("b.example", 7000)
    with pytest.raises(ValueError):
        ini_server("[common]\nserver_port = 7000\n")


# --- the own frp server ---


def test_the_own_servers_file_asks_for_one_proxy_named_for_its_port():
    text = render_server_frpc(
        host="frp.example.net",
        server_port=7000,
        token="shared-secret",
        is_tls_enabled=True,
        public_port=8100,
        loopback_port=18446,
    )

    assert tomllib.loads(text) == {
        "serverAddr": "frp.example.net",
        "serverPort": 7000,
        "auth": {"token": "shared-secret"},
        "transport": {"tls": {"enable": True}},
        "loginFailExit": True,
        "log": {"to": "console"},
        "proxies": [
            {
                "name": "neutrino_hub_8100",
                "type": "tcp",
                "remotePort": 8100,
                "localIP": "127.0.0.1",
                "localPort": 18446,
            }
        ],
    }


def test_the_own_server_with_no_token_logs_in_without_one():
    text = render_server_frpc(
        host="2001:db8::9",
        server_port=7000,
        token="",
        is_tls_enabled=False,
        public_port=8443,
        loopback_port=18446,
    )

    parsed = tomllib.loads(text)
    assert "auth" not in parsed
    assert parsed["serverAddr"] == "2001:db8::9"
    assert parsed["transport"] == {"tls": {"enable": False}}


def test_a_quote_in_the_token_stays_inside_its_string():
    text = render_server_frpc(
        host="a.example",
        server_port=7000,
        token='x"\nplugin = "bad',
        is_tls_enabled=False,
        public_port=8443,
        loopback_port=18446,
    )

    parsed = tomllib.loads(text)
    assert parsed["auth"]["token"] == 'x"\nplugin = "bad'
    assert "plugin" not in parsed
