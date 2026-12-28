"""The material a ``service`` stream closes with, and where a ``connect``
stream goes, judged for one client now.

A desktop's material is the seat password; the gateway's is the client's
key and a model. A client that is switched off, an entry that is not
published, a share that stopped, and a locked vault each close with their
code and no material. A ``connect`` is judged by the same checks with the
stream limit after the client's own two, and goes to the agent of the
machine that provides the entry, to a declared record's own address, or
to the gateway or the panel on loopback. An agent's ``connect`` names the
``ai`` entry alone and goes to the gateway on loopback while its machine's
AI tools setting is on.
"""

import types

import pytest

from neutrino_hub.modules.clients import services
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.channel.constants import CHANNEL_CONNECT_STREAMS_MAX
from neutrino_hub.modules.clients.services import (
    ConnectTarget,
    agent_connect_target,
    connect_target,
    entry_port,
    entry_protocol,
    panel_material,
    service_material,
)
from neutrino_hub.modules.services.device_shares import DeviceShareRegistry
from neutrino_hub.modules.services.collector import resolve_entries
from neutrino_hub.modules.services.host_scope import HostScope, device_host_for

ENTRY = {
    "id": "web_gitea",
    "type": "web",
    "title": "Gitea",
    "payload": {"url": "http://192.168.100.1:3000"},
    "is_healthy": True,
    "source": "module",
    "description": "",
    "description_code": "",
    "description_params": {},
    "record_id": None,
    "detail_code": None,
}
RDP_ENTRY = {
    **ENTRY,
    "id": "rdp_dev",
    "type": "rdp",
    "payload": {"host": "192.168.100.7", "port": 21118},
    "device_id": "dev",
}
AI_ENTRY = {**ENTRY, "id": "ai", "type": "ai", "payload": {"endpoint": "http://x"}}
VSCODE_ENTRY = {
    **ENTRY,
    "id": "vscode_dev_alice",
    "title": "VS Code (alice)",
    "payload": {"url": "http://192.168.100.7:8000/", "is_token_required": True},
    "description_code": "vscode_module",
    "description_params": {"host": "192.168.100.7", "account": "alice"},
    "device_id": "dev",
}
LAN = HostScope(
    id="192.168.100.0/24", cidr="192.168.100.0/24", hub_address="192.168.100.1"
)
OVERLAY = HostScope(id="overlay", cidr="100.64.0.0/16", hub_address="100.64.0.1")


class StubPublishedServices:
    """The published list, resolved per scope the way the cache resolves it."""

    def __init__(self, entries, runtime, hub_addresses=()):
        self.listed = list(entries)
        self.runtime = runtime
        self.hub_addresses = set(hub_addresses)

    def entries(self):
        return list(self.listed), "fingerprint"

    def entries_for(self, scope):
        device_hosts = {
            device_id: device_host_for(
                scope,
                self.runtime.device_interfaces.get(device_id, []),
                self.runtime.device_address.get(device_id, ""),
            )
            for device_id in self.runtime.device_address
        }
        return resolve_entries(
            self.listed,
            device_hosts=device_hosts,
            hub_addresses=self.hub_addresses,
            hub_host=scope.hub_address,
        )


class StubDesiredStates:
    def __init__(self):
        self.tokens = {("dev", "alice"): "tkn-alice"}
        self.ai_tools_on: set = set()
        self.gateway_modules: set = set()
        self.instance_keys: set = set()

    def is_ai_tools_enabled(self, key):
        return key in self.ai_tools_on

    def has_gateway_module(self, key):
        return key in self.gateway_modules

    def has_instance_keys(self, key):
        return key in self.instance_keys

    def seat_password(self, key):
        return "seat-pass" if key == "dev" else ""  # scan: allow

    def instance_token(self, key, module, account):
        return self.tokens.get((key, account), "")


class FakeRuntime:
    def __init__(self, entries=(ENTRY, RDP_ENTRY, AI_ENTRY, VSCODE_ENTRY)):
        self.client_scope = {}
        self.device_interfaces = {}
        self.device_address = {}
        self.published_services = StubPublishedServices(entries, self)
        self.device_shares = DeviceShareRegistry()
        self.desired_states = StubDesiredStates()
        self.served_models = None


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    return tmp_path


@pytest.fixture
def credential(monkeypatch):
    """The gateway credential minted for a client, without a gateway."""
    minted: list = []

    def fake(registry, client, *, served_models):
        minted.append(client.id)
        return {"api_key": "k", "model": "m"}

    monkeypatch.setattr(services, "client_credential", fake)
    return minted


def sharing(runtime) -> None:
    runtime.device_shares.declare(
        device_id="dev",
        share_id="s1",
        hostname="desk",
        host="192.168.100.7",
        port=21118,
    )
    runtime.device_address["dev"] = "192.168.100.7"
    runtime.device_interfaces["dev"] = [
        {"name": "wt0", "mac": "", "addresses": ["100.64.9.2"]},
        {"name": "enp1s0", "mac": "", "addresses": ["192.168.100.7"]},
    ]


def test_a_desktops_material_is_the_seat_password_alone(config_dir):
    runtime = FakeRuntime()
    sharing(runtime)
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN

    code, params = service_material(runtime, client_id, "rdp_dev")

    assert code == ""
    assert params == {"password": "seat-pass"}  # scan: allow


def test_a_desktop_that_stopped_sharing_is_rdp_not_shared(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "rdp_dev") == (
        "rdp_not_shared",
        {"service_id": "rdp_dev"},
    )


def test_the_gateways_material_is_the_clients_key_and_a_model(config_dir, credential):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN

    code, params = service_material(runtime, client_id, "ai")

    assert code == ""
    assert params == {"api_key": "k", "model": "m"}
    assert credential == [client_id]


def test_a_locked_vault_mints_no_key_and_says_so(config_dir, monkeypatch):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    monkeypatch.setattr(services, "client_credential", lambda *a, **k: None)

    assert service_material(runtime, client_id, "ai") == ("vault_locked", {})


def test_an_entry_that_is_not_published_is_service_unknown(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "rdp_s9") == (
        "service_unknown",
        {"service_id": "rdp_s9"},
    )


def test_a_type_with_no_material_closes_empty(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "web_gitea") == ("", {})


def test_a_disabled_or_forgotten_client_is_handed_nothing(config_dir, credential):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")
    ClientRegistry().set_disabled(client_id, True)

    assert service_material(runtime, client_id, "ai") == ("client_disabled", {})
    assert service_material(runtime, "nobody", "ai") == ("binding_unknown", {})
    assert credential == []


def test_an_entry_outside_the_clients_kinds_is_permission_denied(config_dir):
    runtime = FakeRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")
    registry.set_permission(client_id, ["ai"])

    assert service_material(runtime, client_id, "web_gitea") == (
        "permission_denied",
        {"kind": "web"},
    )


def test_an_entry_of_a_device_outside_the_filter_is_permission_denied(config_dir):
    hosted = {**RDP_ENTRY, "device_id": "d1"}
    runtime = FakeRuntime(entries=(hosted,))
    registry = ClientRegistry()
    client_id = registry.create("alice")

    registry.set_permission(client_id, ["rdp"], {"rdp": ["d2"]})

    assert service_material(runtime, client_id, "rdp_dev") == (
        "permission_denied",
        {"kind": "rdp"},
    )

    registry.set_permission(client_id, ["rdp"], {"rdp": ["d1"]})

    assert service_material(runtime, client_id, "rdp_dev") == (
        "rdp_not_shared",
        {"service_id": "rdp_dev"},
    )


def test_an_unpublished_entry_is_service_unknown_whatever_the_kinds(config_dir):
    runtime = FakeRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")
    registry.set_default_permission([])

    assert service_material(runtime, client_id, "rdp_s9") == (
        "service_unknown",
        {"service_id": "rdp_s9"},
    )


def test_a_vscode_instances_material_is_its_own_token(config_dir):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "vscode_dev_alice") == (
        "",
        {"token": "tkn-alice"},
    )


def test_a_vscode_token_that_does_not_open_is_vault_locked(config_dir):
    runtime = FakeRuntime()
    runtime.desired_states.tokens = {}
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "vscode_dev_alice") == (
        "vault_locked",
        {},
    )


class SambaDesiredStates(StubDesiredStates):
    def account_secret(self, key, module, account, field):
        return {"ann": "pw-ann", "bob": "pw-bob"}.get(account, "")


def samba_entry(entry_id: str, share: str, user: str, account: str) -> dict:
    return {
        **ENTRY,
        "id": entry_id,
        "type": "file",
        "title": share,
        "payload": {
            "protocol": "smb",
            "host": "192.168.100.7",
            "share": share,
            "users": [user],
            "account": account,
        },
        "source": "module",
        "device_id": "dev",
    }


def test_a_shares_material_is_the_login_of_the_account_it_logs_in_as(config_dir):
    """A Home share logs in as the account it is named after, and each entry
    of a folder share as the account its payload names."""
    runtime = FakeRuntime(
        entries=(
            samba_entry("samba_dev_ann", "ann", "neutrino_ann", ""),
            samba_entry("samba_folder_dev_lab_bob", "lab", "neutrino_bob", "bob"),
        )
    )
    runtime.desired_states = SambaDesiredStates()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "samba_dev_ann") == (
        "",
        {"user": "neutrino_ann", "password": "pw-ann"},
    )
    assert service_material(runtime, client_id, "samba_folder_dev_lab_bob") == (
        "",
        {"user": "neutrino_bob", "password": "pw-bob"},
    )


CLOUDCLI_ENTRY = {
    **ENTRY,
    "id": "cloudcli_dev_alice",
    "title": "CloudCLI (alice)",
    "payload": {
        "url": "http://192.168.100.7:3001/",
        "is_token_required": True,
    },
    "description_code": "cloudcli_module",
    "description_params": {"host": "192.168.100.7", "account": "alice"},
    "device_id": "dev",
}


class MintingDesiredStates(StubDesiredStates):
    def __init__(self):
        super().__init__()
        self.minted: list = []

    def instance_token(self, key, module, account):
        self.minted.append((key, account))
        return f"fresh-{len(self.minted)}" if key == "dev" else ""


def test_a_cloudcli_instances_material_is_a_token_minted_for_each_answer(config_dir):
    runtime = FakeRuntime(entries=(CLOUDCLI_ENTRY,))
    runtime.desired_states = MintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    first = service_material(runtime, client_id, "cloudcli_dev_alice")
    second = service_material(runtime, client_id, "cloudcli_dev_alice")

    assert (first, second) == (("", {"token": "fresh-1"}), ("", {"token": "fresh-2"}))
    assert runtime.desired_states.minted == [("dev", "alice"), ("dev", "alice")]


def test_a_cloudcli_secret_that_does_not_open_is_vault_locked(config_dir):
    entry = {**CLOUDCLI_ENTRY, "device_id": "elsewhere"}
    runtime = FakeRuntime(entries=(entry,))
    runtime.desired_states = MintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "cloudcli_dev_alice") == (
        "vault_locked",
        {},
    )


CODE_SERVER_ENTRY = {
    **ENTRY,
    "id": "code_server_dev_alice",
    "title": "code-server (alice)",
    "payload": {"url": "http://192.168.100.7:8443/", "is_token_required": True},
    "description_code": "code_server_module",
    "description_params": {"host": "192.168.100.7", "account": "alice"},
    "device_id": "dev",
}


class CodeServerDesiredStates(StubDesiredStates):
    def __init__(self):
        super().__init__()
        self.minted: list = []

    def instance_token(self, key, module, account):
        self.minted.append((key, account))
        return f"fresh-{len(self.minted)}" if key == "dev" else ""


def test_a_code_server_instances_material_is_a_token_minted_for_each_answer(
    config_dir,
):
    runtime = FakeRuntime(entries=(CODE_SERVER_ENTRY,))
    runtime.desired_states = CodeServerDesiredStates()
    client_id = ClientRegistry().create("alice")

    first = service_material(runtime, client_id, "code_server_dev_alice")
    second = service_material(runtime, client_id, "code_server_dev_alice")

    assert (first, second) == (("", {"token": "fresh-1"}), ("", {"token": "fresh-2"}))
    assert runtime.desired_states.minted == [("dev", "alice"), ("dev", "alice")]


def test_a_code_server_secret_that_does_not_open_is_vault_locked(config_dir):
    entry = {**CODE_SERVER_ENTRY, "device_id": "elsewhere"}
    runtime = FakeRuntime(entries=(entry,))
    runtime.desired_states = CodeServerDesiredStates()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "code_server_dev_alice") == (
        "vault_locked",
        {},
    )


CODEG_ENTRY = {
    **ENTRY,
    "id": "codeg_dev_alice",
    "title": "Codeg (alice)",
    "payload": {"url": "http://192.168.100.7:3101/", "is_token_required": True},
    "description_code": "codeg_module",
    "description_params": {"host": "192.168.100.7", "account": "alice"},
    "device_id": "dev",
}


def test_a_codeg_instances_material_is_a_token_minted_for_each_answer(config_dir):
    runtime = FakeRuntime(entries=(CODEG_ENTRY,))
    runtime.desired_states = MintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    first = service_material(runtime, client_id, "codeg_dev_alice")
    second = service_material(runtime, client_id, "codeg_dev_alice")

    assert (first, second) == (("", {"token": "fresh-1"}), ("", {"token": "fresh-2"}))
    assert runtime.desired_states.minted == [("dev", "alice"), ("dev", "alice")]


def test_a_codeg_secret_that_does_not_open_is_vault_locked(config_dir):
    entry = {**CODEG_ENTRY, "device_id": "elsewhere"}
    runtime = FakeRuntime(entries=(entry,))
    runtime.desired_states = MintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "codeg_dev_alice") == (
        "vault_locked",
        {},
    )


DSH_ENTRY = {
    **ENTRY,
    "id": "dsh_dev_alice",
    "title": "DeepSeek Harness (alice)",
    "payload": {"url": "http://192.168.100.7:3080/", "is_token_required": True},
    "description_code": "dsh_module",
    "description_params": {"host": "192.168.100.7", "account": "alice"},
    "device_id": "dev",
}


def test_a_dsh_instances_material_is_a_token_minted_for_each_answer(config_dir):
    runtime = FakeRuntime(entries=(DSH_ENTRY,))
    runtime.desired_states = MintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    first = service_material(runtime, client_id, "dsh_dev_alice")
    second = service_material(runtime, client_id, "dsh_dev_alice")

    assert (first, second) == (("", {"token": "fresh-1"}), ("", {"token": "fresh-2"}))
    assert runtime.desired_states.minted == [("dev", "alice"), ("dev", "alice")]


def test_a_dsh_secret_that_does_not_open_is_vault_locked(config_dir):
    entry = {**DSH_ENTRY, "device_id": "elsewhere"}
    runtime = FakeRuntime(entries=(entry,))
    runtime.desired_states = MintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "dsh_dev_alice") == (
        "vault_locked",
        {},
    )


# --- where a connect stream goes ---

DECLARED_ENTRY = {
    **ENTRY,
    "id": "declared_nas",
    "type": "web",
    "title": "NAS",
    "payload": {"url": "http://192.168.100.1:5000/"},
    "source": "declared",
    "record_id": "declared_nas",
    "device_id": "",
}
FILE_ENTRY = {
    **ENTRY,
    "id": "samba_dev_media",
    "type": "file",
    "payload": {"protocol": "smb", "host": "192.168.100.7", "share": "media"},
    "device_id": "dev",
}
PANEL_PORT = 8080


def target(runtime, client_id, args, open_count=0) -> tuple:
    return connect_target(
        runtime, client_id, args, open_count=open_count, panel_port=PANEL_PORT
    )


@pytest.fixture
def gateway_port(monkeypatch):
    """The gateway's configured port, without a gateway configuration."""
    from types import SimpleNamespace

    monkeypatch.setattr(
        services, "load_config", lambda: SimpleNamespace(listen_port=8317)
    )


def test_a_connect_is_refused_in_the_service_streams_order_with_the_limit(
    config_dir,
):
    runtime = FakeRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")

    assert target(runtime, "nobody", {"id": "nothing"}) == (
        "binding_unknown",
        {},
        None,
    )
    registry.set_disabled(client_id, True)
    assert target(
        runtime, client_id, {"id": "nothing"}, CHANNEL_CONNECT_STREAMS_MAX
    ) == ("client_disabled", {}, None)
    registry.set_disabled(client_id, False)
    assert target(
        runtime, client_id, {"id": "nothing"}, CHANNEL_CONNECT_STREAMS_MAX
    ) == ("connect_limit", {"limit": CHANNEL_CONNECT_STREAMS_MAX}, None)
    assert target(
        runtime, client_id, {"id": "nothing"}, CHANNEL_CONNECT_STREAMS_MAX - 1
    ) == ("service_unknown", {"service_id": "nothing"}, None)
    registry.set_permission(client_id, ["ai"])
    assert target(runtime, client_id, {"id": "rdp_dev"}) == (
        "permission_denied",
        {"kind": "rdp"},
        None,
    )
    registry.set_permission(client_id, ["rdp"])
    assert target(runtime, client_id, {"id": "rdp_dev"}) == (
        "rdp_not_shared",
        {"service_id": "rdp_dev"},
        None,
    )


def test_a_device_filter_refuses_a_connect_to_another_devices_entry(config_dir):
    runtime = FakeRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")
    registry.set_permission(client_id, ["web"], {"web": ["other"]})

    assert target(runtime, client_id, {"id": "vscode_dev_alice"}) == (
        "permission_denied",
        {"kind": "web"},
        None,
    )


def test_the_panel_is_its_own_kind_on_loopback_at_the_panels_http_port(config_dir):
    runtime = FakeRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")
    registry.set_permission(client_id, ["web", "panel"])

    assert target(runtime, client_id, {"is_panel": True}) == (
        "",
        {},
        ConnectTarget("", "127.0.0.1", PANEL_PORT),
    )

    registry.set_permission(client_id, ["web", "terminal"])

    assert target(runtime, client_id, {"is_panel": True}) == (
        "permission_denied",
        {"kind": "panel"},
        None,
    )


def test_an_entry_a_machine_provides_goes_to_its_agent_at_the_entrys_port(
    config_dir,
):
    runtime = FakeRuntime(entries=(VSCODE_ENTRY, RDP_ENTRY, FILE_ENTRY))
    sharing(runtime)
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = OVERLAY

    assert [
        target(runtime, client_id, {"id": entry_id})[2]
        for entry_id in ("vscode_dev_alice", "rdp_dev", "samba_dev_media")
    ] == [
        ConnectTarget("dev", "", 8000),
        ConnectTarget("dev", "", 21118),
        ConnectTarget("dev", "", 445),
    ]


def test_a_declared_record_is_dialled_at_its_own_address_whatever_the_scope(
    config_dir,
):
    runtime = FakeRuntime(entries=(DECLARED_ENTRY,))
    runtime.published_services.hub_addresses = {"192.168.100.1"}
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = OVERLAY

    assert target(runtime, client_id, {"id": "declared_nas"}) == (
        "",
        {},
        ConnectTarget("", "192.168.100.1", 5000),
    )


def test_the_gateway_is_dialled_on_loopback_at_its_port(config_dir, gateway_port):
    runtime = FakeRuntime()
    client_id = ClientRegistry().create("alice")

    assert target(runtime, client_id, {"id": "ai"}) == (
        "",
        {},
        ConnectTarget("", "127.0.0.1", 8317),
    )


def test_an_agents_connect_goes_to_the_gateway_while_its_ai_tools_are_on(
    config_dir, gateway_port
):
    runtime = FakeRuntime()
    runtime.desired_states.ai_tools_on.add("dev")

    code, params, target = agent_connect_target(runtime, "dev", {"id": "ai"})

    assert (code, params) == ("", {})
    assert target == ConnectTarget("", "127.0.0.1", 8317)
    assert (target.kind, target.provider, target.protocol) == ("ai", "dev", "tcp")


def test_an_agents_connect_is_refused_while_its_ai_tools_are_off_and_no_module_uses_it(
    config_dir, gateway_port
):
    runtime = FakeRuntime()

    assert agent_connect_target(runtime, "dev", {"id": "ai"}) == (
        "permission_denied",
        {"kind": "ai"},
        None,
    )


def test_an_agents_connect_goes_to_the_gateway_for_a_container_module_alone(
    config_dir, gateway_port
):
    runtime = FakeRuntime()
    runtime.desired_states.gateway_modules.add("dev")

    code, params, target = agent_connect_target(runtime, "dev", {"id": "ai"})

    assert (code, params) == ("", {})
    assert target == ConnectTarget("", "127.0.0.1", 8317)


def test_an_agents_connect_goes_to_the_gateway_for_a_siyuan_or_dsh_key_alone(
    config_dir, gateway_port
):
    """agent.md: a SiYuan or DeepSeek Harness instance holding a key opens
    the stream though no tool's row is on."""
    runtime = FakeRuntime()
    runtime.desired_states.instance_keys.add("dev")

    code, params, target = agent_connect_target(runtime, "dev", {"id": "ai"})

    assert (code, params) == ("", {})
    assert target == ConnectTarget("", "127.0.0.1", 8317)


@pytest.mark.parametrize("args", [{"id": "web_gitea"}, {"port": 8317}, {}])
def test_an_agents_connect_to_anything_but_the_gateway_is_service_unknown(
    config_dir, gateway_port, args
):
    runtime = FakeRuntime()
    runtime.desired_states.ai_tools_on.add("dev")

    assert agent_connect_target(runtime, "dev", args) == (
        "service_unknown",
        {"service_id": args.get("id", "")},
        None,
    )


@pytest.mark.parametrize(
    "entry, port",
    [
        ({"type": "web", "payload": {"url": "http://h:3000/"}}, 3000),
        ({"type": "web", "payload": {"url": "http://h/"}}, 80),
        ({"type": "web", "payload": {"url": "https://h/x"}}, 443),
        ({"type": "port", "payload": {"host": "h", "port": 2222}}, 2222),
        ({"type": "rdp", "payload": {"host": "h", "port": 21118}}, 21118),
        ({"type": "file", "payload": {"host": "h", "share": "s"}}, 445),
        ({"type": "ai", "payload": {"endpoint": "http://h:8317"}}, 0),
    ],
)
def test_an_entrys_port_follows_its_type(entry, port):
    assert entry_port(entry) == port


UDP_ENTRY = {
    **ENTRY,
    "id": "podman_dev_dns_53_udp",
    "type": "port",
    "title": "dns",
    "payload": {"host": "192.168.100.7", "port": 53, "protocol": "udp"},
    "device_id": "dev",
}
DECLARED_UDP_ENTRY = {
    **DECLARED_ENTRY,
    "id": "declared_dns",
    "type": "port",
    "payload": {"host": "192.168.100.9", "port": 53, "protocol": "udp"},
    "record_id": "declared_dns",
}


def test_a_udp_port_entry_goes_out_as_udp_to_its_agent_or_its_record(config_dir):
    runtime = FakeRuntime(entries=(UDP_ENTRY, DECLARED_UDP_ENTRY, FILE_ENTRY))
    sharing(runtime)
    client_id = ClientRegistry().create("alice")

    found = [
        target(runtime, client_id, {"id": entry_id})[2]
        for entry_id in ("podman_dev_dns_53_udp", "declared_dns", "samba_dev_media")
    ]

    assert found == [
        ConnectTarget("dev", "", 53, protocol="udp"),
        ConnectTarget("", "192.168.100.9", 53, protocol="udp"),
        ConnectTarget("dev", "", 445),
    ]
    assert [one.protocol for one in found] == ["udp", "udp", "tcp"]


@pytest.mark.parametrize(
    "entry, protocol",
    [
        ({"type": "port", "payload": {"host": "h", "port": 53}}, "tcp"),
        ({"type": "port", "payload": {"port": 53, "protocol": "udp"}}, "udp"),
        ({"type": "port", "payload": {"port": 53, "protocol": "sctp"}}, "tcp"),
        ({"type": "file", "payload": {"host": "h", "protocol": "smb"}}, "tcp"),
    ],
)
def test_an_entrys_protocol_is_udp_only_for_a_udp_port(entry, protocol):
    assert entry_protocol(entry) == protocol


# --- the panel's sign-in token ---


class TokenRuntime(FakeRuntime):
    def __init__(self):
        super().__init__()
        self.minted: list = []
        self.panel_tokens = self

    def mint(self, client_id):
        self.minted.append(client_id)
        return f"token-{len(self.minted)}"


def test_a_client_holding_the_panel_is_handed_a_fresh_token_each_time(config_dir):
    runtime = TokenRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")
    registry.set_permission(client_id, ["panel"])

    first = panel_material(runtime, client_id)
    second = panel_material(runtime, client_id)

    assert (first, second) == (("", {"token": "token-1"}), ("", {"token": "token-2"}))
    assert runtime.minted == [client_id, client_id]


def test_a_panel_token_is_refused_in_the_service_streams_order(config_dir):
    runtime = TokenRuntime()
    registry = ClientRegistry()
    client_id = registry.create("alice")

    assert panel_material(runtime, "nobody") == ("binding_unknown", {})
    assert panel_material(runtime, client_id) == (
        "permission_denied",
        {"kind": "panel"},
    )
    registry.set_permission(client_id, ["panel"])
    registry.set_disabled(client_id, True)
    assert panel_material(runtime, client_id) == ("client_disabled", {})
    assert runtime.minted == []


HERMES_ENTRY = {
    **ENTRY,
    "id": "hermes_webui_dev",
    "title": "Hermes WebUI",
    "payload": {"url": "http://192.168.100.7:8787/", "is_token_required": True},
    "description_code": "hermes_webui_module",
    "description_params": {"host": "192.168.100.7"},
    "device_id": "dev",
}


class ModuleMintingDesiredStates(StubDesiredStates):
    def __init__(self):
        super().__init__()
        self.minted: list = []

    def module_token(self, key, module):
        self.minted.append((key, module))
        return f"fresh-{len(self.minted)}" if key == "dev" else ""


def test_hermes_webui_s_material_is_a_token_minted_for_each_answer(config_dir):
    runtime = FakeRuntime(entries=(HERMES_ENTRY,))
    runtime.desired_states = ModuleMintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    first = service_material(runtime, client_id, "hermes_webui_dev")
    second = service_material(runtime, client_id, "hermes_webui_dev")

    assert (first, second) == (("", {"token": "fresh-1"}), ("", {"token": "fresh-2"}))
    assert runtime.desired_states.minted == [
        ("dev", "hermes_webui"),
        ("dev", "hermes_webui"),
    ]


def test_hermes_webui_s_secret_that_does_not_open_is_vault_locked(config_dir):
    entry = {**HERMES_ENTRY, "device_id": "elsewhere"}
    runtime = FakeRuntime(entries=(entry,))
    runtime.desired_states = ModuleMintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    assert service_material(runtime, client_id, "hermes_webui_dev") == (
        "vault_locked",
        {},
    )


AYAKALEAF_ENTRY = {
    **HERMES_ENTRY,
    "id": "ayakaleaf_dev_web",
    "title": "Ayakaleaf",
    "payload": {"url": "http://192.168.100.7:8900/", "is_token_required": True},
    "description_code": "ayakaleaf_module",
}


def test_ayakaleaf_s_material_is_a_token_minted_from_its_own_secret(config_dir):
    runtime = FakeRuntime(entries=(AYAKALEAF_ENTRY,))
    runtime.desired_states = ModuleMintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    answer = service_material(runtime, client_id, "ayakaleaf_dev_web")

    assert answer == ("", {"token": "fresh-1"})
    assert runtime.desired_states.minted == [("dev", "ayakaleaf")]


COMFYUI_ENTRY = {
    **HERMES_ENTRY,
    "id": "comfyui_dev_web",
    "title": "ComfyUI",
    "payload": {"url": "http://192.168.100.7:8188/", "is_token_required": True},
    "description_code": "comfyui_module",
}


def test_comfyui_s_material_is_a_token_minted_from_its_own_secret(config_dir):
    runtime = FakeRuntime(entries=(COMFYUI_ENTRY,))
    runtime.desired_states = ModuleMintingDesiredStates()
    client_id = ClientRegistry().create("alice")

    answer = service_material(runtime, client_id, "comfyui_dev_web")

    assert answer == ("", {"token": "fresh-1"})
    assert runtime.desired_states.minted == [("dev", "comfyui")]


# --- the rows of the fine mode ---


def test_a_row_set_on_opens_its_app_while_its_kind_is_off(config_dir):
    runtime = FakeRuntime()
    sharing(runtime)
    registry = ClientRegistry()
    client_id = registry.create("alice")
    registry.set_permission(client_id, ["ai"], entries={"rdp_dev": True})
    runtime.client_scope[client_id] = LAN

    assert service_material(runtime, client_id, "rdp_dev") == (
        "",
        {"password": "seat-pass"},  # scan: allow
    )
    assert service_material(runtime, client_id, "web_gitea") == (
        "permission_denied",
        {"kind": "web"},
    )


def test_a_row_set_off_refuses_its_app_while_its_kind_is_on(config_dir):
    runtime = FakeRuntime(entries=(VSCODE_ENTRY, RDP_ENTRY))
    sharing(runtime)
    registry = ClientRegistry()
    client_id = registry.create("alice")
    registry.set_permission(
        client_id, ["web", "rdp"], entries={"vscode_dev_alice": False}
    )
    runtime.client_scope[client_id] = LAN

    assert target(runtime, client_id, {"id": "vscode_dev_alice"}) == (
        "permission_denied",
        {"kind": "web"},
        None,
    )
    assert target(runtime, client_id, {"id": "rdp_dev"})[0] == ""


def test_a_connect_names_its_row_for_the_transport(config_dir):
    runtime = FakeRuntime(
        entries=(
            {**VSCODE_ENTRY, "id": "vscode_dev_alice_web", "app_id": "vscode_dev"},
            RDP_ENTRY,
        )
    )
    sharing(runtime)
    client_id = ClientRegistry().create("alice")
    runtime.client_scope[client_id] = LAN

    rows = [
        target(runtime, client_id, {"id": entry_id})[2].row_id
        for entry_id in ("vscode_dev_alice_web", "rdp_dev")
    ]

    assert rows == ["vscode_dev", "rdp_dev"]


def test_an_ssh_entrys_host_key_is_its_own_accounts_instances():
    reports = {
        "d1": {
            "modules": {
                "ssh_server": {
                    "details": {
                        "instances": [
                            {"account": "ann", "host_key": "ssh-ed25519 AAAAann"},
                            {"account": "bob", "host_key": "ssh-ed25519 AAAAbob"},
                        ]
                    }
                }
            }
        }
    }
    runtime = types.SimpleNamespace(
        agent_sessions=types.SimpleNamespace(reports=lambda: reports)
    )

    assert services.host_key_of(runtime, "d1", "bob") == "ssh-ed25519 AAAAbob"
    assert services.host_key_of(runtime, "d1", "ann") == "ssh-ed25519 AAAAann"
    assert services.host_key_of(runtime, "d1", "eve") == ""
    assert services.host_key_of(runtime, "d2", "ann") == ""


@pytest.mark.parametrize(
    "host_key",
    [
        "ssh-ed25519 AAAAann\n@revoked * ssh-ed25519 AAAAother",
        "ssh-ed25519 AAAAann\r* ssh-ed25519 AAAAevil",
        "ssh-ed25519  AAAAann",
        "ssh-ed25519 AAAA ann",
        "ssh-ed25519",
    ],
)
def test_a_host_key_of_another_shape_is_none(host_key):
    """A managed machine under another's control reports what it likes."""
    reports = {
        "d1": {
            "modules": {
                "ssh_server": {
                    "details": {"instances": [{"account": "ann", "host_key": host_key}]}
                }
            }
        }
    }
    runtime = types.SimpleNamespace(
        agent_sessions=types.SimpleNamespace(reports=lambda: reports)
    )

    assert services.host_key_of(runtime, "d1", "ann") == ""


class OnlineSessions:
    """The agents' sessions as the panel's Open reads them: who is online."""

    def __init__(self, online=()):
        self.online = set(online)

    def is_online(self, key):
        return key in self.online


def opening_runtime(entries, online=("dev",)) -> FakeRuntime:
    runtime = FakeRuntime(entries=entries)
    runtime.agent_sessions = OnlineSessions(online)
    return runtime


def test_the_panels_open_of_an_instance_mints_its_token_and_names_its_machine(
    config_dir,
):
    runtime = opening_runtime((CLOUDCLI_ENTRY,))
    runtime.desired_states = MintingDesiredStates()

    first = services.app_open(runtime, "cloudcli_dev_alice")
    second = services.app_open(runtime, "cloudcli_dev_alice")

    assert first == (
        "",
        {},
        services.AppOpen(
            entry_id="cloudcli_dev_alice",
            scheme="http",
            device_id="dev",
            host="",
            port=3001,
            token="fresh-1",
            has_forwarder=True,
        ),
    )
    assert second[2].token == "fresh-2"


def test_the_panels_open_of_a_page_with_no_token_answers_none(config_dir):
    entry = {**ENTRY, "device_id": "dev", "payload": {"url": "https://h:3000/"}}

    code, params, opened = services.app_open(opening_runtime((entry,)), "web_gitea")

    assert (code, params) == ("", {})
    assert (opened.scheme, opened.port, opened.token) == ("https", 3000, "")
    assert opened.has_forwarder is False


def test_the_panels_open_of_a_declared_app_dials_its_own_host(config_dir):
    _, _, opened = services.app_open(opening_runtime((DECLARED_ENTRY,)), "declared_nas")

    assert (opened.device_id, opened.host, opened.port) == ("", "192.168.100.1", 5000)
    assert opened.has_forwarder is False


def test_the_panels_open_refuses_what_is_no_web_entry_published_now(config_dir):
    runtime = opening_runtime(
        (ENTRY, RDP_ENTRY, {**ENTRY, "id": "loose", "source": "module"})
    )

    assert services.app_open(runtime, "rdp_dev") == (
        "entry_unknown",
        {"entry_id": "rdp_dev"},
        None,
    )
    assert services.app_open(runtime, "gone")[0] == "entry_unknown"
    assert services.app_open(runtime, "loose")[0] == "entry_unknown"


def test_the_panels_open_of_an_offline_machines_entry_is_agent_offline(config_dir):
    runtime = opening_runtime((CLOUDCLI_ENTRY,), online=())

    assert services.app_open(runtime, "cloudcli_dev_alice") == (
        "agent_offline",
        {"device": "dev"},
        None,
    )


def test_the_panels_open_of_a_secret_that_does_not_open_is_vault_locked(config_dir):
    runtime = opening_runtime((VSCODE_ENTRY,))
    runtime.desired_states.tokens = {}

    assert services.app_open(runtime, "vscode_dev_alice") == ("vault_locked", {}, None)
