"""A client's ``join``: the link's waiting row binds and keeps the permission
it waited with, and a machine that has a row lands back on it with the link's
name and permission while the waiting row goes. A package stream: how it ends
when the file or the agent goes. A client's report that lands after its
session ended: nothing raised and nothing else hidden. A client's second
hello whose welcome fails: the first session stays with its way in. An agent's module
taken over at the first report on the session that carries its row, and
never at a later one."""

import asyncio
from types import SimpleNamespace

import pytest

from neutrino_hub.exceptions import AgentOfflineError
from neutrino_hub.modules.channel.constants import (
    CHANNEL_ROLE_AGENT,
    CHANNEL_ROLE_CLIENT,
    PROTOCOL,
)
from neutrino_hub.modules.channel.sessions import ChannelSessionRegistry
from neutrino_hub.modules.clients.permissions import ClientPermission
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.channel.sessions import ChannelSession
from neutrino_hub.modules.devices.module_releases import ModuleReleaseStore
from neutrino_hub.modules.devices.registry import ManagedDevice
from neutrino_hub.modules.services.device_shares import DeviceShareRegistry
from neutrino_hub.web import channel_serve
from neutrino_hub.web.channel_serve import join_client, serve_package_stream
from neutrino_hub.web.models import ChannelJoin
from neutrino_hub.web.web_share_access import WebShareGuestSessions
from tests.conftest import (
    StubDesiredStates,
    StubHubForwards,
    StubEngineProviders,
    StubOllamaKeptModels,
    StubPublishedServices,
)

PUBLIC_KEY = "ab" * 32


class Events:
    def publish(self, event_type, key="", data=None):
        pass


class Runtime:
    def __init__(self):
        self.events = Events()
        self.forgotten: list = []

    def forget_client(self, client_id):
        self.forgotten.append(client_id)


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", tmp_path)
    return tmp_path


def joined(runtime, waiting_id, machine_id):
    request = ChannelJoin(
        ticket="t", role="client", machine_id=machine_id, name="laptop"
    )
    ticket = {"client_id": waiting_id, "name": "guest"}
    return join_client(runtime, request, ticket, public_key=PUBLIC_KEY)


def test_a_join_binds_the_waiting_row_with_the_permission_it_waited_with(config):
    waiting_id = ClientRegistry().create(
        "guest",
        permission=ClientPermission(entries={"ayakaleaf_d1": True}),
        link_expires_at=9e12,
    )

    client_id, token = joined(Runtime(), waiting_id, "m1")

    client = ClientRegistry().get(client_id)
    assert client_id == waiting_id and token
    assert not client.is_waiting
    assert client.permission == []
    assert client.permission_entries == {"ayakaleaf_d1": True}


def test_a_machine_with_a_row_lands_on_it_with_the_links_name_and_permission(
    config,
):
    registry = ClientRegistry()
    old_id = registry.create("old laptop")
    registry.record_seen(
        old_id, hostname="laptop", platform={}, version="0.6.0", machine_id="m1"
    )
    registry.set_permission(old_id, ["web", "panel"])
    waiting_id = registry.create(
        "guest",
        permission=ClientPermission(kinds=frozenset({"file"})),
        link_expires_at=9e12,
    )
    runtime = Runtime()

    client_id, _ = joined(runtime, waiting_id, "m1")

    client = ClientRegistry().get(client_id)
    assert client_id == old_id
    assert ClientRegistry().get(waiting_id) is None
    assert runtime.forgotten == [waiting_id]
    assert client.name == "guest"
    assert client.permission == ["file"]


class PackageStream:
    def __init__(self, *, is_offline=False):
        self.args = {"artifact": "agent", "digest": ""}
        self.is_offline = is_offline
        self.closed: list = []
        self.params: list = []

    async def send_bytes(self, data):
        if self.is_offline:
            raise AgentOfflineError("d1")

    async def close(self, code, params):
        if self.is_offline:
            raise AgentOfflineError("d1")
        self.closed.append(code)
        self.params.append(params)


def served_package(monkeypatch, stream, path):
    monkeypatch.setattr(
        "neutrino_hub.web.channel_serve._package_file",
        lambda *args: (path, "title", "name"),
    )
    runtime = SimpleNamespace(device_platform={"d1": {"os": "linux"}})
    session = SimpleNamespace(key="d1", name="machine")
    asyncio.run(serve_package_stream(runtime, session, stream))
    return stream.closed


class NamedDevices:
    """The registry of one device, ``d1``, named in the panel."""

    def get(self, device_id):
        return SimpleNamespace(id=device_id, name="Lab box", ipv4_address="")


def test_a_module_package_s_sending_line_names_the_machine_s_panel_name(
    tmp_path, monkeypatch
):
    package = tmp_path / "package"
    package.write_bytes(b"bytes")
    lines: list = []
    monkeypatch.setattr(
        "neutrino_hub.web.channel_serve._package_file",
        lambda *args: (package, "Codex 0.166.0", "codex.tgz"),
    )
    monkeypatch.setattr(
        "neutrino_hub.web.channel_serve.load_module_manifests", lambda: {"codex": {}}
    )
    monkeypatch.setattr("neutrino_hub.web.channel_serve.DeviceRegistry", NamedDevices)
    monkeypatch.setattr(
        "neutrino_hub.web.channel_serve.publish_module_line",
        lambda runtime, label, line: lines.append(line),
    )
    stream = PackageStream()
    stream.args = {"module": "codex", "artifact": "codex", "digest": ""}
    runtime = SimpleNamespace(
        device_platform={"d1": {"os": "linux"}}, device_hostname={"d1": "ubuntu"}
    )

    asyncio.run(
        serve_package_stream(runtime, SimpleNamespace(key="d1", name="ubuntu"), stream)
    )

    assert lines and all(line.endswith(" MB to Lab box") for line in lines)


def test_a_package_stream_says_nothing_to_an_agent_gone_mid_send(tmp_path, monkeypatch):
    package = tmp_path / "package"
    package.write_bytes(b"bytes")

    assert served_package(monkeypatch, PackageStream(is_offline=True), package) == []


def test_a_package_stream_names_a_file_it_cannot_read(tmp_path, monkeypatch):
    closed = served_package(monkeypatch, PackageStream(), tmp_path / "gone")

    assert closed == ["module_artifact_missing"]


def test_a_module_package_closes_with_its_file_s_own_name_and_no_directory(tmp_path):
    """An npm tarball's file names its package's path on the registry; the
    close names the file alone, as its release gave it."""
    held = SimpleNamespace(
        path=tmp_path / "held",
        title="Codex 0.166.0",
        file="@openai/codex/-/codex-0.166.0-linux-x64.tgz",
    )
    runtime = SimpleNamespace(
        agent_modules=SimpleNamespace(artifact=lambda **kwargs: held)
    )

    path, title, name = channel_serve._package_file(
        runtime, "codex", {"os": "linux"}, None, "codex", "sha512-x"
    )

    assert (path, title, name) == (held.path, held.title, "codex-0.166.0-linux-x64.tgz")


def package_stream_failing(monkeypatch, stream, error):
    def failed(*args):
        raise error

    monkeypatch.setattr("neutrino_hub.web.channel_serve._package_file", failed)
    runtime = SimpleNamespace(device_platform={"d1": {"os": "linux"}})
    session = SimpleNamespace(key="d1", name="machine")
    asyncio.run(serve_package_stream(runtime, session, stream))


def test_a_failure_with_no_code_of_its_own_closes_the_package_stream(monkeypatch):
    """The agent waits on the stream until it closes, so a failure nothing
    names must not leave it open."""
    stream = PackageStream()

    package_stream_failing(monkeypatch, stream, ValueError("no sha256 digest"))

    assert stream.closed == ["module_cache_unwritable"]
    assert stream.params == [{"detail": "no sha256 digest"}]


def test_a_failure_with_the_agent_gone_closes_nothing(monkeypatch):
    stream = PackageStream(is_offline=True)

    package_stream_failing(monkeypatch, stream, RuntimeError("failed"))

    assert stream.closed == []


class RefusingChannel:
    """A local channel that takes the command ending a session."""

    def __init__(self):
        self.commands: list = []

    async def send_command(self, command, **fields):
        self.commands.append(command)
        return {}


def refused_session(client_id) -> ChannelSession:
    """A client's session the hub refused, whose transport has not ended it yet."""

    async def refuse():
        session = ChannelSession(
            key=client_id,
            role="client",
            session_id="s1",
            channel=RefusingChannel(),
            loop=asyncio.get_running_loop(),
        )
        await session.refuse("client_disabled", {})
        return session

    return asyncio.run(refuse())


def test_a_client_s_report_after_its_session_ended_raises_nothing(config, monkeypatch):
    """A report on its way at a Disable: the hub's log holds no traceback."""
    client_id = ClientRegistry().create("laptop", link_expires_at=9e12)
    client = ClientRegistry().get(client_id)
    session = refused_session(client_id)
    monkeypatch.setattr(
        channel_serve.channel_state,
        "client_state",
        lambda runtime, client_id: {"hash": "new"},
    )

    asyncio.run(channel_serve._ClientFrames(Runtime(), session, client).take_report({}))

    assert session.is_closed
    assert session.offered_hash is None


def test_a_client_s_report_keeps_a_failure_that_is_not_its_session_s_end(
    config, monkeypatch
):
    """A compose that fails is the hub's fault, whichever error it names."""
    client_id = ClientRegistry().create("laptop", link_expires_at=9e12)
    client = ClientRegistry().get(client_id)
    session = refused_session(client_id)

    def failed_compose(runtime, client_id):
        raise AgentOfflineError("another-machine")

    monkeypatch.setattr(channel_serve.channel_state, "client_state", failed_compose)

    with pytest.raises(AgentOfflineError):
        asyncio.run(
            channel_serve._ClientFrames(Runtime(), session, client).take_report({})
        )


class WelcomeChannel:
    """The local channel, a welcome on a session it lost raising."""

    def __init__(self, lost: set):
        self.lost = lost
        self.welcomed: list = []

    async def send_frame(self, session, frame, *, is_last=False):
        if session in self.lost:
            raise AgentOfflineError(session)
        self.welcomed.append(session)


class HelloRuntime(Runtime):
    """The runtime as a client's hello reaches it."""

    def __init__(self, channel):
        super().__init__()
        self.channel = channel
        self.agent_sessions = ChannelSessionRegistry(CHANNEL_ROLE_AGENT)
        self.client_sessions = ChannelSessionRegistry(CHANNEL_ROLE_CLIENT)
        self.client_scope: dict = {}
        self.web_share_guests = WebShareGuestSessions()

    def overlay_networks(self, *, is_ipv6=False):
        return {"easytier": ["10.126.0.1/24"]}

    def interface_networks(self, *, is_ipv6=False):
        return ["192.168.100.1/24"]

    def host_scopes(self):
        return []


def test_a_second_hello_whose_welcome_fails_leaves_the_first_sessions_way_in(
    config, monkeypatch
):
    monkeypatch.setattr(channel_serve, "welcome_frame", lambda: {"type": "welcome"})
    client_id = ClientRegistry().create("laptop")
    channel = WelcomeChannel(lost={"s-easytier"})
    runtime = HelloRuntime(channel)
    handler = channel_serve.ChannelControlHandler(runtime)
    hello = {
        "type": "hello",
        "protocol": PROTOCOL,
        "role": "client",
        "id": client_id,
        "name": "laptop",
        "software": "neutrino_client/0.7.7",
    }

    async def two_hellos():
        for session_id, address in (
            ("s-lan", "192.168.100.20"),
            ("s-easytier", "10.126.0.5"),
        ):
            await handler.take_event(
                "session_open",
                {
                    "session": session_id,
                    "binding_id": client_id,
                    "role": "client",
                    "address": address,
                    "listener": "main",
                },
            )
            await handler.take_frame(session_id, hello)
        await handler.take_event("session_end", {"session": "s-easytier"})

    asyncio.run(two_hellos())

    session = runtime.client_sessions.get(client_id)
    assert channel.welcomed == ["s-lan"]
    assert session.session_id == "s-lan" and not session.is_closed
    assert session.reached_through == "lan"


class AgentRuntime:
    """The runtime as an agent's reports reach it."""

    def __init__(self):
        self.events = Events()
        self.published_services = StubPublishedServices()
        self.hub_forwards = StubHubForwards()
        self.engine_providers = StubEngineProviders()
        self.ollama_kept = StubOllamaKeptModels()
        self.desired_states = StubDesiredStates()
        self.module_releases = ModuleReleaseStore(path=None)
        self.device_shares = DeviceShareRegistry()
        self.device_metrics: dict = {}
        self.device_modules: dict = {}
        self.device_platform: dict = {}
        self.device_hostname: dict = {}
        self.device_accounts: dict = {}
        self.device_interfaces: dict = {}
        self.device_address: dict = {}
        self.device_last_error: dict = {}
        self.pushed: list = []

    def host_scopes(self):
        return []

    def push_desired_state(self, key):
        self.pushed.append(key)


def podman_row(state: str, *, is_active: bool) -> dict:
    """Containers' row as the agent reports a person's Podman."""
    return {
        "state": state,
        "is_active": is_active,
        "details": {"containers": [], "mirrors": []},
    }


def reports_on_one_session(monkeypatch, *reports) -> tuple:
    """Each report taken in turn on one agent's session; the runtime and the device."""
    monkeypatch.setattr(
        channel_serve.channel_state,
        "offer_agent_state",
        lambda runtime, session, state_hash: None,
    )
    runtime = AgentRuntime()
    device = ManagedDevice(id="device-one", name="box")

    async def take():
        session = ChannelSession(
            key=device.id,
            role="agent",
            session_id="s1",
            channel=None,
            loop=asyncio.get_running_loop(),
        )
        frames = channel_serve._AgentFrames(
            runtime, session, device, hub_version="0.6.0"
        )
        for report in reports:
            await frames.take_report(report)

    asyncio.run(take())
    return runtime, device


def test_a_module_whose_row_comes_after_the_session_s_first_report_is_taken_over(
    monkeypatch,
):
    """The agent reads its modules one after another from its join: on the
    lab's Ubuntu 22.04 the first report carried no row of the person's
    running Podman."""
    runtime, device = reports_on_one_session(
        monkeypatch,
        {"modules": {"samba": {"state": "absent"}}},
        {
            "modules": {
                "samba": {"state": "absent"},
                "podman": podman_row("installed", is_active=True),
            }
        },
    )

    assert runtime.desired_states.want_of(device.id, "podman") == "running"
    assert runtime.desired_states.read(device.id, "podman") == {
        "containers": [],
        "mirrors": [],
    }
    assert runtime.pushed == [device.id]


def test_a_later_report_takes_over_no_module_an_earlier_one_carried(monkeypatch):
    """Podman a person installs by hand while the session runs stays theirs."""
    runtime, device = reports_on_one_session(
        monkeypatch,
        {"modules": {"podman": {"state": "absent"}}},
        {"modules": {"podman": podman_row("installed", is_active=True)}},
    )

    assert runtime.desired_states.want_of(device.id, "podman") == ""
    assert runtime.pushed == []


def test_a_connection_s_first_report_runs_the_automatic_update_before_its_state(
    monkeypatch,
):
    """A machine offline at a feed read moves at its next connection, and a
    later report of the same connection moves nothing."""
    calls: list = []
    monkeypatch.setattr(
        channel_serve,
        "auto_update_device",
        lambda runtime, key: calls.append(("auto_update", key)),
    )

    def offer(runtime, session, state_hash):
        calls.append(("offer", session.key))
        session.offered_hash = "offered"

    monkeypatch.setattr(channel_serve.channel_state, "offer_agent_state", offer)
    runtime = AgentRuntime()
    device = ManagedDevice(id="device-one", name="box")

    async def take():
        session = ChannelSession(
            key=device.id,
            role="agent",
            session_id="s1",
            channel=None,
            loop=asyncio.get_running_loop(),
        )
        frames = channel_serve._AgentFrames(
            runtime, session, device, hub_version="0.6.0"
        )
        await frames.take_report({"modules": {}})
        await frames.take_report({"modules": {}})

    asyncio.run(take())

    assert calls == [("auto_update", device.id), ("offer", device.id)]
