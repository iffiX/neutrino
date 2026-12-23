"""DDNS on the hub: the public addresses, the one record per type, and the
updater's states and timing, against the fake providers."""

import pytest

from neutrino_hub.exceptions import DdnsProviderError
from neutrino_hub.modules.ddns import ops
from neutrino_hub.modules.ddns.config import DdnsConfig, read_ddns, write_ddns
from neutrino_hub.modules.ddns.constants import DDNS_CODE_RECORD_REFUSED
from neutrino_hub.modules.ddns.ops import (
    DdnsUpdater,
    address_in_answer,
    ipv4_lookup_urls,
    public_ipv4,
    public_ipv6,
    write_record,
)
from neutrino_hub.modules.ddns.provider_api import (
    DdnsAliyunApi,
    DdnsCloudflareApi,
    DdnsDnspodApi,
    DdnsHeApi,
    DdnsZone,
)
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from tests.conftest import FakeClock, unlock_vault
from tests.modules.ddns.fake_providers import (
    FakeAliyun,
    FakeCloudflare,
    FakeDnspod,
    FakeHe,
    json_answer,
    text_answer,
)

TRACE = "fl=1f\nh=1.1.1.1\nip=1.2.3.7\nts=1797940922.000\nvisit_scheme=https\n"


# --- The public addresses ---------------------------------------------------


@pytest.mark.parametrize(
    "text, address",
    [
        (TRACE, "1.2.3.7"),
        ("1.2.3.7\n", "1.2.3.7"),
        ("203.0.113.7", ""),
        ("当前 IP：1.2.3.7  来自于：中国 上海", "1.2.3.7"),
        ("Current IP Address: 1.2.3.7", "1.2.3.7"),
        ("192.168.1.2", ""),
        ("10.0.0.1 then 100.64.0.1", ""),
        ("no address here", ""),
        ("999.1.1.1", ""),
    ],
)
def test_the_answer_names_one_global_ipv4_address(text, address):
    assert address_in_answer(text) == address


def test_each_edition_tries_its_own_services_first():
    intl = ipv4_lookup_urls("intl")
    cn = ipv4_lookup_urls("cn")

    assert intl[0] == "https://1.1.1.1/cdn-cgi/trace"
    assert cn[0] == "https://myip.ipip.net"
    assert sorted(intl) == sorted(cn)


def test_the_first_service_that_names_an_address_wins():
    asked = []

    def fetch_text(url, *, limit_bytes):
        asked.append(url)
        if url == "a":
            raise ConnectionError("refused")
        if url == "b":
            return "<html>busy</html>"
        return "1.2.3.9"

    assert public_ipv4(fetch_text, ("a", "b", "c", "d")) == "1.2.3.9"
    assert asked == ["a", "b", "c"]


def test_no_service_answering_is_no_address():
    def fetch_text(url, *, limit_bytes):
        raise ConnectionError("down")

    assert public_ipv4(fetch_text, ("a", "b")) == ""


def test_the_ipv6_address_is_an_enabled_interfaces_global_one(monkeypatch):
    network = RouterNetworkConfig.from_dict(
        {
            "mode": "router",
            "interfaces": [
                {"name": "eth0", "role": "wan"},
                {"name": "eth1", "role": "disabled"},
            ],
        }
    )
    monkeypatch.setattr(
        ops,
        "device_ipv6_addresses",
        lambda: {
            "eth0": ["fd00::5/64", "2400:3200:1::5/64"],
            "eth1": ["2400:3200:2::5/64"],
        },
    )

    assert public_ipv6(network) == "2400:3200:1::5"


# --- One record per type ----------------------------------------------------


@pytest.fixture(params=["cloudflare", "aliyun", "dnspod"])
def provider(request):
    """Each provider's client on its fake, and how the fake names a record."""
    if request.param == "cloudflare":
        fake = FakeCloudflare(["example.com"])
        api = DdnsCloudflareApi("t", transport=fake)
        zone = DdnsZone("example.com", "zone-example.com")
        return fake, api, zone, "home.example.com"
    if request.param == "aliyun":
        fake = FakeAliyun(["example.com"])
        api = DdnsAliyunApi("id", "s", transport=fake)
        return fake, api, DdnsZone("example.com", "example.com"), "home.example.com"
    fake = FakeDnspod(["example.com"])
    api = DdnsDnspodApi("id", "s", transport=fake)
    return fake, api, DdnsZone("example.com", "0"), "home"


def test_a_missing_record_is_created_then_left(provider):
    fake, api, zone, name = provider

    assert write_record(api, zone, "home", "A", "1.2.3.7") is True
    assert write_record(api, zone, "home", "A", "1.2.3.7") is False

    assert [(row["type"], row["value"]) for row in fake.at(name)] == [("A", "1.2.3.7")]
    assert len(fake.writes) == 1


def test_a_record_on_another_address_is_updated(provider):
    fake, api, zone, name = provider
    fake.add(name, "AAAA", "2001:db8::1")
    fake.add(name, "TXT", "v=spf1 -all")

    assert write_record(api, zone, "home", "AAAA", "2001:0db8::7") is True
    assert write_record(api, zone, "home", "AAAA", "2001:db8:0::7") is False

    assert [row["value"] for row in fake.at(name) if row["type"] == "AAAA"] == [
        "2001:0db8::7"
    ]


def test_a_cname_at_the_name_is_never_replaced(provider):
    fake, api, zone, name = provider
    fake.add(name, "CNAME", "elsewhere.example.net")

    with pytest.raises(DdnsProviderError) as raised:
        write_record(api, zone, "home", "A", "1.2.3.7")

    assert raised.value.code == DDNS_CODE_RECORD_REFUSED
    assert "holds a CNAME record" in raised.value.detail
    assert fake.writes == []


def test_two_records_of_the_type_are_refused(provider):
    fake, api, zone, name = provider
    fake.add(name, "A", "198.51.100.1")
    fake.add(name, "A", "198.51.100.2")

    with pytest.raises(DdnsProviderError) as raised:
        write_record(api, zone, "home", "A", "1.2.3.7")

    assert "holds 2 A records" in raised.value.detail
    assert fake.writes == []


def test_a_proxied_cloudflare_record_is_written_unproxied():
    fake = FakeCloudflare(["example.com"])
    api = DdnsCloudflareApi("t", transport=fake)
    fake.add("home.example.com", "A", "1.2.3.7", proxied=True)

    assert write_record(
        api, DdnsZone("example.com", "zone-example.com"), "home", "A", "1.2.3.7"
    )
    assert fake.at("home.example.com")[0]["proxied"] is False


# --- The updater ------------------------------------------------------------


class Box:
    """A hub with an unlocked vault, its DDNS file, and Cloudflare and
    Hurricane Electric faked."""

    def __init__(self, monkeypatch, tmp_path):
        monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
        unlock_vault(monkeypatch, tmp_path)
        self.cloudflare = FakeCloudflare(["example.com", "example.org"])
        self.he = FakeHe(
            {
                ("home.example.com", "A"): "1.2.3.1",
                ("home.example.com", "AAAA"): "2001:db8::1",
            }
        )
        self.he.keys = {"home.example.com": "the-token"}
        self.ipv4 = "1.2.3.7"
        self.ipv6 = ""
        self.clock = FakeClock()
        self.fetched: list = []
        monkeypatch.setattr(ops, "public_ipv6", self.public_ipv6)
        self.updater = DdnsUpdater(
            fetch_text=self.fetch_text,
            network_of=lambda: None,
            api_of=self.api_of,
            lookup_urls=("https://lookup.example/",),
            clock=self.clock,
        )

    def fetch_text(self, url, *, limit_bytes):
        self.fetched.append(url)
        if not self.ipv4:
            raise ConnectionError("down")
        return self.ipv4

    def public_ipv6(self, network):
        return self.ipv6

    def api_of(self, provider, *, key_id, secret):
        if provider == "he":
            return DdnsHeApi(secret, transport=self.he)
        assert secret == "the-token"
        return DdnsCloudflareApi(secret, transport=self.cloudflare)

    def store(self, **changes) -> DdnsConfig:
        config = DdnsConfig(
            is_enabled=True, zone="example.com", subdomain="home", **changes
        )
        config.set_secret("the-token")
        write_ddns(config)
        return config

    def store_he(self, secret: str = "the-token", **changes) -> DdnsConfig:
        config = DdnsConfig(
            is_enabled=True, provider="he", hostname="home.example.com", **changes
        )
        config.set_secret(secret)
        write_ddns(config)
        return config


@pytest.fixture
def box(monkeypatch, tmp_path):
    return Box(monkeypatch, tmp_path)


def test_ddns_off_or_not_configured_reads_nothing(box):
    write_ddns(DdnsConfig(zone="example.com", subdomain="home"))
    box.updater.tick()
    assert box.updater.view()["state"] == "disabled"

    write_ddns(DdnsConfig(is_enabled=True, zone="example.com"))
    box.updater.tick()
    assert box.updater.view()["state"] == "not_configured"
    assert box.fetched == []
    assert box.cloudflare.requests == []


def test_a_first_tick_writes_the_record_and_reads_updated(box):
    box.store()
    assert box.updater.view()["state"] == "updating"

    box.updater.tick()

    view = box.updater.view()
    assert view["state"] == "updated"
    assert view["ipv4"] == "1.2.3.7"
    assert view["ipv6"] == ""
    assert view["updated_at"]
    assert view["last_error"] == ""
    assert box.cloudflare.at("home.example.com")[0]["value"] == "1.2.3.7"
    assert box.updater.zones(read_ddns()) == (["example.com", "example.org"], False)


def test_the_next_update_waits_for_the_interval_and_writes_only_a_change(box):
    box.store()
    box.updater.tick()
    box.clock.now += 60

    box.updater.tick()
    assert len(box.fetched) == 1

    box.clock.now += 300
    box.updater.tick()
    assert len(box.fetched) == 2
    assert len(box.cloudflare.writes) == 1

    box.ipv4 = "1.2.3.8"
    box.clock.now += 300
    box.updater.tick()
    assert len(box.cloudflare.writes) == 2
    assert box.updater.view()["ipv4"] == "1.2.3.8"


def test_a_wake_or_a_new_setting_updates_at_once(box):
    box.store()
    box.updater.tick()

    box.updater.wake()
    box.updater.tick()
    assert len(box.fetched) == 2

    port_moved = read_ddns()
    port_moved.public_port = 443
    write_ddns(port_moved)
    box.updater.tick()
    assert len(box.fetched) == 2

    write_ddns(
        DdnsConfig(
            is_enabled=True,
            zone="example.com",
            subdomain="hub",
            secret_sealed=read_ddns().secret_sealed,
        )
    )
    box.updater.tick()
    assert len(box.fetched) == 3
    assert box.cloudflare.at("hub.example.com")


def test_a_new_ipv6_address_updates_at_once(box):
    box.store(is_ipv6_enabled=True)
    box.ipv6 = "2001:db8::7"
    box.updater.tick()
    assert box.cloudflare.at("home.example.com")[1]["value"] == "2001:db8::7"

    box.ipv6 = "2001:db8::8"
    box.clock.now += 30
    box.updater.tick()

    assert box.updater.view()["ipv6"] == "2001:db8::8"
    assert [row["value"] for row in box.cloudflare.at("home.example.com")] == [
        "1.2.3.7",
        "2001:db8::8",
    ]


def test_no_public_ipv4_fails_the_update(box):
    box.store()
    box.ipv4 = ""

    box.updater.tick()

    view = box.updater.view()
    assert view["state"] == "update_failed"
    assert view["last_error"].startswith("no public IPv4 address")
    assert box.cloudflare.writes == []


def test_no_ipv6_address_fails_but_the_a_record_is_written(box):
    box.store(is_ipv6_enabled=True)

    box.updater.tick()

    view = box.updater.view()
    assert view["state"] == "update_failed"
    assert view["last_error"] == "no global IPv6 address on an enabled interface"
    assert view["ipv4"] == "1.2.3.7"


def test_the_providers_refusal_is_the_last_error(box):
    box.store()
    box.cloudflare.refusal = json_answer(
        403,
        {
            "success": False,
            "errors": [{"code": 10000, "message": "Authentication error"}],
        },
    )

    box.updater.tick()

    assert box.updater.view() == {
        "state": "update_failed",
        "ipv4": "",
        "ipv6": "",
        "updated_at": "",
        "last_error": "Cloudflare API 403: Authentication error (10000)",
    }


def test_a_token_refused_the_list_is_kept_as_refused(box):
    box.store()
    box.cloudflare.list_refusal = json_answer(
        403,
        {"success": False, "errors": [{"code": 9109, "message": "Unauthorized"}]},
    )

    box.updater.tick()

    assert box.updater.zones(read_ddns()) == ([], True)
    assert box.updater.view()["last_error"] == (
        "Cloudflare API 403: Unauthorized (9109)"
    )


def test_a_domain_the_account_no_longer_lists_fails(box):
    box.store()
    box.cloudflare.zones = ["example.org"]

    box.updater.tick()

    assert box.updater.view()["last_error"] == (
        "the account lists no domain example.com"
    )


def test_a_locked_vault_reads_vault_locked(box, tmp_path):
    box.store()
    (tmp_path / "state" / "vault.key").unlink()

    box.updater.tick()

    assert box.updater.view()["state"] == "vault_locked"
    assert box.fetched == []


def test_a_credential_while_ddns_is_on_has_its_domains_read(box):
    config = DdnsConfig(is_enabled=True)
    config.set_secret("the-token")
    write_ddns(config)

    box.updater.tick()

    assert box.updater.zones(read_ddns()) == (["example.com", "example.org"], False)
    assert box.updater.view()["state"] == "not_configured"


# --- Hurricane Electric -------------------------------------------------------


def test_he_is_sent_the_address_and_lists_nothing(box):
    box.store_he(is_ipv6_enabled=True)
    box.ipv6 = "2001:db8::7"

    box.updater.tick()

    assert box.he.sent() == [
        ("home.example.com", "1.2.3.7"),
        ("home.example.com", "2001:db8::7"),
    ]
    view = box.updater.view()
    assert (view["state"], view["ipv4"], view["ipv6"]) == (
        "updated",
        "1.2.3.7",
        "2001:db8::7",
    )
    assert box.updater.has_zones(read_ddns()) is False


def test_he_is_sent_nothing_while_the_address_stays(box):
    box.store_he()
    box.updater.tick()
    box.updater.wake()
    box.updater.tick()
    box.clock.now += 300
    box.updater.tick()

    assert len(box.fetched) == 3
    assert len(box.he.requests) == 1
    assert box.updater.view()["state"] == "updated"

    box.ipv4 = "1.2.3.8"
    box.clock.now += 300
    box.updater.tick()

    assert box.he.sent()[-1] == ("home.example.com", "1.2.3.8")
    assert box.he.records[("home.example.com", "A")] == "1.2.3.8"


def test_a_refused_key_is_sent_again_only_after_an_hour_or_a_new_key(box):
    box.store_he(secret="wrong")
    box.updater.tick()
    box.clock.now += 300
    box.updater.tick()

    assert len(box.he.requests) == 1
    view = box.updater.view()
    assert view["state"] == "update_failed"
    assert view["last_error"] == (
        "badauth: Hurricane Electric refused the DDNS key of home.example.com (A)"
    )

    box.clock.now += 3600
    box.updater.tick()
    assert len(box.he.requests) == 2

    box.store_he()
    box.updater.tick()
    assert len(box.he.requests) == 3
    assert box.updater.view()["state"] == "updated"


def test_a_name_with_no_dynamic_record_fails_with_nohost(box):
    box.store_he(is_ipv4_enabled=False, is_ipv6_enabled=True)
    box.he.records.pop(("home.example.com", "AAAA"))
    box.ipv6 = "2001:db8::7"

    box.updater.tick()

    assert box.updater.view()["last_error"] == (
        "nohost: home.example.com holds no AAAA record with dynamic DNS on"
    )


def test_abuse_stops_every_send_for_an_hour(box):
    box.store_he()
    box.he.answer = text_answer("abuse")
    box.updater.tick()
    box.he.answer = None

    box.store_he(public_port=443)
    box.ipv4 = "1.2.3.8"
    box.clock.now += 300
    box.updater.tick()
    assert len(box.he.requests) == 1
    assert box.updater.view()["last_error"].startswith("abuse: ")

    box.clock.now += 3600
    box.updater.tick()
    assert len(box.he.requests) == 2
    assert box.updater.view()["state"] == "updated"


def test_he_not_answering_is_tried_again_on_the_next_cycle(box):
    box.store_he()
    box.he.answer = text_answer("911")
    box.updater.tick()
    assert box.updater.view()["last_error"] == (
        "911: Hurricane Electric did not update home.example.com (A)"
    )

    box.he.answer = None
    box.clock.now += 300
    box.updater.tick()

    assert len(box.he.requests) == 2
    assert box.updater.view()["state"] == "updated"
