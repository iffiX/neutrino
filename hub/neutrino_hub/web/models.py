"""Request and response shapes of the panel API.

These are the contract the frontend's ``api_types.ts`` mirrors field for field,
so a rename here is a rename there.
"""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
    model_serializer,
)

from neutrino_hub.web.constants import (
    WEB_DEFAULT_AGENT_LISTEN_PORT,
    WEB_DEFAULT_HTTPS_LISTEN_PORT,
    WEB_DEFAULT_LANGUAGE,
    WEB_DEFAULT_LISTEN_PORT,
    WEB_DEFAULT_THEME,
)


class LoginRequest(BaseModel):
    """Credentials submitted by the login form."""

    password: str


class SessionView(BaseModel):
    """Whether the caller currently holds a valid session.

    ``lockout_remaining_s`` above zero means login is refused for that many
    more seconds after repeated failures; the login page shows the countdown.
    """

    is_authenticated: bool
    lockout_remaining_s: int = 0
    # This process's start moment. A page that saw one value and now sees
    # another is talking to a restarted panel.
    panel_started_at: str = ""
    # The port the panel serves HTTPS on, where a browser still holding a
    # ``Secure`` cookie goes to have it deleted.
    https_listen_port: int = WEB_DEFAULT_HTTPS_LISTEN_PORT
    # Whether a client's token opened this session, its browser reaching the
    # panel through that client's forward.
    is_opened_by_client: bool = False


class DnsServerView(BaseModel):
    """One resolver: an address, and the port it answers on."""

    address: str
    port: int = 53


class NodeView(BaseModel):
    """One proxy node as the Nodes tab shows it."""

    id: str
    name: str
    address: str
    protocol: str
    port: int
    is_enabled: bool
    has_reality: bool
    # What the hub's own measurements say. Alive is a window whose newest
    # sample succeeded; selected is the exit pinned in xray.
    is_alive: bool = False
    is_selected: bool = False
    connect_ms: int | None = None
    request_ms: int | None = None
    # When the node was last measured; empty for one nobody has measured.
    probed_at: str = ""
    success_rate: float = 0.0
    score_ms: int | None = None
    uplink_bytes: int = 0
    downlink_bytes: int = 0


class NodeRequest(BaseModel):
    """A request naming one node."""

    node_id: str


class NodeUpdate(BaseModel):
    """Partial update to one node."""

    node_id: str
    is_enabled: bool | None = None
    name: str | None = None


class NodeTestRequest(BaseModel):
    """A request to measure one node, or every node at once."""

    node_id: str | None = None


class BalancerSettings(BaseModel):
    """How the hub measures the nodes it picks the exit from."""

    probe_url: str
    reference_url: str
    probe_interval_s: int


class NodeListView(BaseModel):
    """The Nodes tab payload."""

    nodes: list[NodeView]
    balancer: BalancerSettings
    is_dirty: bool


class ApplyChange(BaseModel):
    """One thing an apply did, or why it did not; the pages do the wording."""

    code: str
    params: dict = Field(default_factory=dict)


class ApplyResult(BaseModel):
    """Outcome of applying pending configuration changes."""

    is_applied: bool
    changes: list[ApplyChange] = Field(default_factory=list)
    failures: list[ApplyChange] = Field(default_factory=list)


class OutboundTrafficView(BaseModel):
    """Byte counters for one outbound."""

    tag: str
    uplink_bytes: int
    downlink_bytes: int


class NodeProbeView(BaseModel):
    """The latest measurement of one node."""

    tag: str
    name: str = ""
    is_alive: bool
    is_enabled: bool = True
    is_selected: bool = False
    connect_ms: int | None = None
    request_ms: int | None = None
    # When it was taken: a frame repeats the same measurement for as long as
    # it stands, and a chart of them reads this to add each one once.
    probed_at: str = ""
    success_rate: float = 0.0


class StatsFrame(BaseModel):
    """One push on the statistics websocket."""

    timestamp: str
    outbounds: list[OutboundTrafficView] = Field(default_factory=list)
    nodes: list[NodeProbeView] = Field(default_factory=list)
    cpu_percent: float = 0.0
    memory_percent: float = 0.0
    uptime_s: int = 0
    wan_address: str | None = None
    total_uplink_bytes: int = 0
    total_downlink_bytes: int = 0
    # What the machine's own uplink is carrying, from its kernel counters.
    # Not the xray totals above: those are the proxy core's traffic since it
    # last started, and the dashboard's bandwidth reading has to be the same
    # interface the history chart is drawn from.
    interface_name: str = ""
    interface_rx_bytes_per_s: int = 0
    interface_tx_bytes_per_s: int = 0
    # Carried on the frame rather than fetched separately: the strip shows it
    # and it is only true as of the moment the frame was taken. One of the
    # WEB_PROXY_SCOPE_* answers — whose traffic the proxy is taking.
    proxy_scope: str = "off"
    # What this machine is set up as, so the strip can say it. Every other
    # chip's meaning follows from it, and the strip used to show none of them
    # a mode to read them by.
    network_mode: str = "server"
    lan_device_count: int = 0
    # Devices whose agent is reporting. Not the neighbour count: a machine
    # this box can see is not a machine it manages, and an SSH login is not
    # an agent.
    agent_device_count: int = 0
    # The exit the hub has pinned in xray and when that pin last moved, so
    # the strip can answer "where is my traffic going" with one name.
    exit_tag: str = ""
    exit_name: str = ""
    exit_since: str = ""
    # What the last round found: whether the uplink answered directly,
    # whether xray answered its API, and whether xray carries the exits the
    # render names.
    is_wan_reachable: bool = True
    is_xray_reachable: bool = True
    is_in_sync: bool = True
    enabled_node_count: int = 0


class DashboardSummary(BaseModel):
    """The Dashboard tab's initial payload."""

    stats: StatsFrame
    active_exit_tags: list[str]
    dns_query_count: int
    lan_device_count: int


class TrafficSample(BaseModel):
    """Traffic totals for one history bucket."""

    label: str
    received_bytes: int
    sent_bytes: int


class TrafficHistory(BaseModel):
    """A series of history buckets, and the day so far beside it."""

    range: str
    samples: list[TrafficSample]
    today: TrafficSample | None = None


class DnsLogEntry(BaseModel):
    """One resolved query from the dnsmasq log."""

    timestamp: str
    domain: str
    client: str
    outbound: str | None = None


class WanInterfaceSettings(BaseModel):
    """How an interface reaches the internet, while its role is ``wan``.

    There is no ranking field. Which uplink carries traffic is worked out from
    what the box can see; ``intent`` says only the part it cannot infer.
    """

    method: str = "dhcp"
    address: str | None = None
    prefix_len: int = 24
    gateway: str | None = None
    intent: str = "auto"
    cloned_mac: str | None = None
    # A static uplink's resolvers, in the order they are asked.
    dns: list[DnsServerView] = Field(default_factory=list)


class LanInterfaceSettings(BaseModel):
    """The network an interface serves, while its role is ``lan``.

    ``upstream_gateway`` set makes it a side gateway: the box joins an
    existing network, and its way out is that network's real router.
    """

    address: str = ""
    prefix_len: int = 24
    is_dhcp_enabled: bool = True
    dhcp_range_start: str = ""
    dhcp_range_end: str = ""
    dhcp_lease_time: str = "12h"
    upstream_gateway: str | None = None


class WifiInterfaceSettings(BaseModel):
    """Radio settings, used in whichever role a wireless interface has.

    The passphrase of a joined network is absent by design: NetworkManager
    holds it, so the panel never needs a second copy. ``ap_passphrase`` is the
    one the gateway publishes, and is shown because its owner has to be able to
    read it back off the box.
    """

    ssid: str = ""
    ap_ssid: str = ""
    ap_passphrase: str = ""
    ap_band: str = "bg"
    ap_country_code: str = ""


class VlanInterfaceSettings(BaseModel):
    """What makes an interface ride on a trunk port.

    ``id`` None marks the trunk's untagged main, shown as ``<parent>.main``.
    """

    parent: str
    id: int | None = None


class InterfaceSettings(BaseModel):
    """One interface's role and the settings for all three of them."""

    name: str
    role: str
    # Read-only here. Which segments are exposed is written as two sets, by
    # the panel that shows all of them at once, so a save of one interface
    # takes the stored answers and ignores whatever arrives in the body.
    is_ipv4_exposed: bool = False
    is_ipv6_exposed: bool = False
    wan: WanInterfaceSettings = Field(default_factory=WanInterfaceSettings)
    lan: LanInterfaceSettings = Field(default_factory=LanInterfaceSettings)
    wifi: WifiInterfaceSettings = Field(default_factory=WifiInterfaceSettings)
    vlan: VlanInterfaceSettings | None = None


class InterfaceLink(BaseModel):
    """What an interface is actually doing, as opposed to what it is for."""

    name: str
    kind: str = "ethernet"
    is_present: bool = False
    is_up: bool = False
    ipv4_address: str | None = None
    mac_address: str | None = None
    ssid: str | None = None
    signal_percent: int | None = None
    speed_mbps: int | None = None
    gateway: str | None = None
    is_ap_capable: bool = True
    # The resolvers a DHCP uplink's lease names; empty for a static uplink
    # and for an interface holding no lease.
    lease_dns: list[str] = Field(default_factory=list)


class SegmentView(BaseModel):
    """One of an interface's two segments, as the Exposure section draws it.

    Attributes:
        networks: Every network of the segment's family the interface holds
            an address in now; an IPv6 segment holds ``fe80::/64`` while the
            interface has a link-local address.
        device_count: How many managed devices are reaching this hub from
            inside those networks right now, which is what closing the
            segment would end.
    """

    networks: list[str] = Field(default_factory=list)
    device_count: int = 0


class InterfaceView(BaseModel):
    """One row of the Network tab: an interface's config beside its state."""

    settings: InterfaceSettings
    link: InterfaceLink
    ipv4_segment: SegmentView = Field(default_factory=SegmentView)
    ipv6_segment: SegmentView = Field(default_factory=SegmentView)
    # The configuration does not name it and the hub does not use it until
    # the person turns it on: every such interface on Linux, none elsewhere.
    is_unsaved: bool = False


class PlannedUplinkView(BaseModel):
    """One uplink's place in the gateway's plan for them."""

    name: str
    rank: int
    is_active: bool
    route_metric: int
    reason: str
    speed_mbps: int | None = None


class UpstreamLineView(BaseModel):
    """One path to the internet, and the interfaces that reach it.

    Two interfaces on one line are two doors onto one broadband connection, so
    only the first of them ever carries traffic. Drawing them as one line is
    what makes that self-evident rather than surprising.
    """

    id: str
    gateway: str | None = None
    is_shared: bool = False
    is_carrying: bool = False
    members: list[PlannedUplinkView] = Field(default_factory=list)


class NetworkModeView(BaseModel):
    """One mode, as the Mode panel lists it.

    The key alone: what a mode is called and the line under it are the
    panel's own words, in the panel's own language.
    """

    key: str
    is_addressing_owned: bool


class OverlayView(BaseModel):
    """One overlay network this box is a member of.

    Attributes:
        provider: Who runs it, the key the write side names it by.
        title: What it is called where a person reads it.
        address: This box's address on it, empty when the overlay is not up.
        is_exposed: Whether the hub's own ports answer its senders.
        device_count: How many managed devices are reaching this hub over it
            right now, which is what closing it would end.
    """

    provider: str
    title: str
    address: str = ""
    is_exposed: bool = True
    device_count: int = 0


class StaticLeaseSettings(BaseModel):
    """One device that always gets the same address from a served network.

    ``name`` is optional; when present dnsmasq resolves it as well.
    """

    mac_address: str
    address: str
    name: str = ""


class NetworkView(BaseModel):
    """The Network tab payload.

    ``hub_os`` is the system the hub runs on, ``linux``, ``darwin`` or
    ``windows``; ``modes`` holds ``server`` alone outside Linux.
    """

    hub_os: str
    mode: str
    modes: list[NetworkModeView] = Field(default_factory=list)
    interfaces: list[InterfaceView]
    overlays: list[OverlayView] = Field(default_factory=list)
    static_leases: list[StaticLeaseSettings] = Field(default_factory=list)
    uplink_policy: str = "failover"
    is_inter_lan_allowed: bool = True
    is_addressing_owned: bool = True
    default_gateway: str | None = None
    lines: list[UpstreamLineView] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class NetworkOptions(BaseModel):
    """The Network tab's settings that belong to no single interface.

    Each list is absent or whole. Absent leaves what the box holds as it is;
    present replaces it, so a panel writes only the list it owns.
    """

    uplink_policy: str = "failover"
    is_inter_lan_allowed: bool = True
    # The interfaces whose IPv4 segment is exposed, and those whose IPv6
    # segment is, by name. Sets rather than a flag per request, because the
    # panel shows every segment at once and applying it is one decision
    # about the whole box.
    ipv4_exposed_interfaces: list[str] | None = None
    ipv6_exposed_interfaces: list[str] | None = None
    # And which overlays, by provider. The same question about the same box,
    # so it is answered in the same write.
    exposed_overlays: list[str] | None = None
    # The devices that always get one address, whole.
    static_leases: list[StaticLeaseSettings] | None = None
    # In router mode, the role each port with a segment turned on with this
    # write takes: ``wan``, or ``lan`` for a wired port. A port with the role
    # ``disabled`` has no exposed segment there.
    interface_roles: dict[str, str] | None = None


class InterfaceRequest(BaseModel):
    """A request naming one interface."""

    name: str


class NetworkModeRequest(BaseModel):
    """The mode to become. Nothing else: what each port is for is its own."""

    mode: str


class WifiNetworkView(BaseModel):
    """One network a radio can see."""

    ssid: str
    signal_percent: int
    security: str
    is_active: bool
    is_saved: bool


class WifiScanView(BaseModel):
    """Everything one scan found."""

    networks: list[WifiNetworkView]


class WifiJoinRequest(BaseModel):
    """A network to join on one radio, with its passphrase if the gateway
    lacks one."""

    name: str
    ssid: str
    passphrase: str | None = None


class WifiNetworkRequest(BaseModel):
    """A request naming one saved wireless network."""

    ssid: str


class SavedNetworkView(BaseModel):
    """One wireless network the box knows how to join.

    The passphrase never comes back out: ``has_secret`` is the whole of what
    the panel is told about it. False means the network was read from a store
    that kept its key somewhere unreadable — a desktop keyring — and the page
    asks for it once.
    """

    ssid: str
    key_mgmt: str
    has_secret: bool
    priority: int
    is_hidden: bool
    source: str


class SavedNetworkListView(BaseModel):
    """Every network the box knows."""

    networks: list[SavedNetworkView]


class NodeCreate(BaseModel):
    """A share link to add as a node.

    One field, because a share link is how every provider hands these out and
    retyping its parts into a form is only a chance to get one wrong.
    """

    link: str


class ProxySettings(BaseModel):
    """The Proxy tab's switches and the routing lists behind them."""

    is_proxy_enabled: bool = True
    is_direct_fallback_enabled: bool = False
    is_geoip_split_enabled: bool
    direct_domains: list[str]
    direct_ips: list[str]
    is_local_proxy_enabled: bool
    # Each asked in order. An empty direct list follows the network's
    # resolvers.
    remote_dns: list[DnsServerView]
    direct_dns: list[DnsServerView] = Field(default_factory=list)


class GeodataReleaseView(BaseModel):
    """The release each of the two databases is taken from."""

    geoip_version: str
    geosite_version: str


class GeodataView(GeodataReleaseView):
    """Which release of each database the box loads, and where it came from.

    ``latest`` is what the repositories publish now, which costs two requests
    to GitHub: a scan fills it, and reading the page leaves it empty.
    """

    source: str
    latest: GeodataReleaseView | None = None


class ProxyView(ProxySettings):
    """The Proxy page: its settings, and the databases the split runs on."""

    geodata: GeodataView


class KeyView(BaseModel):
    """One SSH key the gateway holds, without its material."""

    id: str
    name: str
    key_type: str
    fingerprint: str
    has_passphrase: bool
    created_at: str
    device_count: int = 0
    # Whether config/overlay/relay.json names this key.
    is_relay_key: bool = False


class KeyListView(BaseModel):
    """The Credentials page's SSH key section."""

    keys: list[KeyView]


class CredentialKeyRequest(BaseModel):
    """A request naming one stored SSH key."""

    key_id: str


class KeyCreate(BaseModel):
    """A pasted key to store under a name."""

    name: str
    private_key: str
    passphrase: str | None = None


class LoginView(BaseModel):
    """One stored login, without its password; None is a bare password."""

    id: str
    name: str
    username: str | None = None
    created_at: str = ""
    device_count: int = 0
    # Whether ``config/overlay/relay.json`` names this login.
    is_relay_login: bool = False


class LoginListView(BaseModel):
    """The Credentials page's login section."""

    logins: list[LoginView]


class CredentialLoginRequest(BaseModel):
    """A request naming one stored login."""

    login_id: str


class LoginCreate(BaseModel):
    """A login to store under a name; the password travels one way.

    A null username is a bare password, which is what the form sends.
    """

    name: str
    username: str | None = None
    password: str


class TokenView(BaseModel):
    """One stored token, without its value."""

    id: str
    name: str
    created_at: str = ""
    provider_count: int = 0
    node_count: int = 0
    # The names of the exit nodes it keys, in the node list's order.
    node_names: list[str] = Field(default_factory=list)


class TokenListView(BaseModel):
    """The Credentials page's token section."""

    tokens: list[TokenView]


class CredentialTokenRequest(BaseModel):
    """A request naming one stored token."""

    token_id: str


class TokenCreate(BaseModel):
    """A token to store under a name; the value travels one way."""

    name: str
    value: str


class GeneratedCredentialItemView(BaseModel):
    """A secret the hub generated for a machine, without its value."""

    # ``smb_password``, ``seat_password`` or ``ssh_key``.
    kind: str
    # The account it belongs to; empty for the seat password.
    account: str = ""
    # An SSH key's ``SHA256:<base64>``; empty for a password.
    fingerprint: str = ""


class GeneratedCredentialMachineView(BaseModel):
    """A machine's generated secrets."""

    device_id: str
    name: str
    items: list[GeneratedCredentialItemView] = Field(default_factory=list)


class GeneratedCredentialListView(BaseModel):
    """The Credentials page's **Generated by the hub** section."""

    machines: list[GeneratedCredentialMachineView] = Field(default_factory=list)


class GeneratedCredentialRequest(BaseModel):
    """A request naming a generated secret."""

    device_id: str
    kind: str
    account: str = ""


class GeneratedCredentialRevealView(BaseModel):
    """A generated password, opened for this answer alone."""

    value: str


class AiProviderModelView(BaseModel):
    """One model alias a provider serves: real name in, served alias out."""

    name: str
    alias: str = ""


class AiProviderView(BaseModel):
    """One stored AI provider; its key is a reference into the vault.

    ``vendor`` and ``endpoint`` are the ids of the preset its base URL
    names, both empty for **Custom**.
    """

    id: str
    name: str
    kind: str
    base_url: str = ""
    secret_id: str | None = None
    is_enabled: bool = True
    models: list[AiProviderModelView] = Field(default_factory=list)
    created_at: str = ""
    vendor: str = ""
    endpoint: str = ""


class AiVendorEndpointView(BaseModel):
    """One endpoint of a vendor preset."""

    id: str
    base_url: str
    price_provider: str
    is_plan: bool = False
    kind: str = "custom"
    models: list[str] = Field(default_factory=list)


class AiVendorView(BaseModel):
    """One vendor preset of the provider form, with its endpoints in order."""

    id: str
    endpoints: list[AiVendorEndpointView]


class AiProviderListView(BaseModel):
    """The AI page's provider section, and the vendor presets of its form.

    ``levels`` are the levels the gateway serves from, the first one first:
    the ids of the stored providers and, as ``<module>:<device id>``, of the
    machines' engines.
    """

    providers: list[AiProviderView]
    levels: list[list[str]] = Field(default_factory=list)
    vendors: list[AiVendorView] = Field(default_factory=list)


class AiEngineProviderView(BaseModel):
    """A provider the hub generates from one machine's engine, read-only."""

    module: str
    device_id: str
    name: str
    models: list[str]


class AiEngineProviderListView(BaseModel):
    """The providers generated from the machines' engines, by the machine's name."""

    providers: list[AiEngineProviderView]


class AiModelPriceView(BaseModel):
    """A price a person set: input and output per million tokens, in USD or CNY."""

    input: float
    output: float
    currency: str


class AiModelDefaultPriceView(BaseModel):
    """A name's models.dev price per million tokens, in USD; a cache price models.dev does not give is absent."""

    input: float
    output: float
    cache_read: float | None = None
    cache_write: float | None = None
    currency: str

    @model_serializer(mode="wrap")
    def _without_absent_cache(self, handler):
        data = handler(self)
        for field in ("cache_read", "cache_write"):
            if data.get(field) is None:
                data.pop(field, None)
        return data


class AiModelSourceView(BaseModel):
    """An account or a stored provider that serves a name, the price its records of the name are priced at, and whether its model makes pictures or video, or no text."""

    origin: str
    id: str
    name: str
    account_label: str = ""
    price: AiModelDefaultPriceView | None = None
    is_media_model: bool = False


class AiCloudModelView(BaseModel):
    """A cloud name's context length and price: each the one a person set, or its default."""

    model: str
    sources: list[AiModelSourceView]
    context_length: int | None = None
    default_context_length: int
    price: AiModelPriceView | None = None
    default_price: AiModelDefaultPriceView | None = None


class AiEngineModelMachineView(BaseModel):
    """One machine's engine of an engine name's pool."""

    module: str
    device_id: str
    name: str
    setting_context_length: int
    trained_context_length: int


class AiEngineModelView(BaseModel):
    """An engine name's context length, computed from its pool and its cloud sources."""

    model: str
    machines: list[AiEngineModelMachineView]
    sources: list[AiModelSourceView]
    cloud_context_length: int
    context_length: int


class AiModelView(BaseModel):
    """The context length of every name the gateway serves, and each cloud name's price."""

    cloud: list[AiCloudModelView]
    engine: list[AiEngineModelView]


class AiModelPriceSet(BaseModel):
    """A price a person sets for a cloud name."""

    input: StrictInt | StrictFloat
    output: StrictInt | StrictFloat
    currency: StrictStr


class AiModelUpdate(BaseModel):
    """The lengths and prices a person set, by cloud name; a null takes a name back to its default."""

    lengths: dict[str, StrictInt | None] = Field(default_factory=dict)
    prices: dict[str, AiModelPriceSet | None] = Field(default_factory=dict)


class AiTestSourceView(BaseModel):
    """Where a tested model is served: an account, a stored provider, or a machine's engine."""

    origin: Literal["account", "provider", "engine"]
    id: str
    name: str
    account_label: str = ""
    module: str = ""


class AiTestSettingView(BaseModel):
    """One setting an engine ran with during a test."""

    name: str
    parameter: str = ""
    value: str | int


class AiTestToolCallsView(BaseModel):
    """How many questions of the tool call test were answered with the right call."""

    right: int
    total: int


class AiTestParallelView(BaseModel):
    """One round of the parallel test, and what its requests wrote together per second."""

    agents: int
    write_per_s: float | None


class AiTestResultView(BaseModel):
    """A finished test. A reading its test did not take is null, and ``parallel`` empty."""

    id: str
    ended_at: str
    model: str
    source: AiTestSourceView
    first_token_s: float | None
    read_per_s: float | None
    write_per_s: float | None
    tool_calls: AiTestToolCallsView | None
    parallel: list[AiTestParallelView]
    settings: list[AiTestSettingView]


class AiTestRunView(BaseModel):
    """The running test: its step, the step's finished parts, and how much of the whole is done, from 0 to 1."""

    model: str
    source: AiTestSourceView
    kinds: list[str]
    step: str
    done: int
    total: int
    share: float
    used_tokens: int


class AiTestFailureView(BaseModel):
    """The last test, when a request of it failed."""

    model: str
    source: AiTestSourceView
    code: str
    params: dict


class AiTestView(BaseModel):
    """The running test, the last failure, the results, newest first, and about how many tokens each kind takes."""

    run: AiTestRunView | None
    failure: AiTestFailureView | None
    results: list[AiTestResultView]
    token_estimates: dict[str, int]


class AiTestStart(BaseModel):
    """A test to run: a served name, a source that serves it, and what to measure."""

    model: str
    source_id: str
    kinds: list[Literal["speed", "tool_calls", "parallel"]] = Field(min_length=1)


class AiTestResultRemove(BaseModel):
    """Stored results to delete."""

    result_ids: list[str]


class AiProviderCreate(BaseModel):
    """A provider to store; ``secret_id`` names a vault token, or nothing."""

    name: str
    kind: str
    base_url: str = ""
    secret_id: str | None = None
    models: list[AiProviderModelView] = Field(default_factory=list)


class AiSourceLevelsUpdate(BaseModel):
    """The levels being saved: the accounts', or the providers' and the engines'."""

    levels: list[list[str]]


class AiProviderRequest(BaseModel):
    """A request naming one provider."""

    provider_id: str


class AiProviderUpdate(BaseModel):
    """Partial update to one provider; ``secret_id`` sent as null clears the
    reference, and left out keeps it."""

    provider_id: str
    name: str | None = None
    kind: str | None = None
    base_url: str | None = None
    secret_id: str | None = None
    is_enabled: bool | None = None
    models: list[AiProviderModelView] | None = None


class CliproxyApiKeyView(BaseModel):
    """One client key of the AI gateway, shown in full to its owner."""

    id: str
    name: str
    key: str
    created_at: str = ""


class CliproxyApiPluginSwitch(BaseModel):
    """One plugin of the gateway with its switch."""

    key: str
    is_enabled: bool


class CliproxyApiPluginView(CliproxyApiPluginSwitch):
    """One plugin of the gateway with its switch, and why it does not run."""

    # None while the switch is off, the plugin runs or the gateway does not
    # answer.
    fault: ApplyChange | None = None


class CliproxyApiStatusView(BaseModel):
    """The AI page payload."""

    is_installed: bool
    is_active: bool
    listen_port: int
    client_keys: list[CliproxyApiKeyView] = Field(default_factory=list)
    is_reachable: bool = False
    # Why the probe found nothing to serve, as a code the page words.
    probe_code: str = ""
    probe_params: dict = Field(default_factory=dict)
    served_models: list[str] = Field(default_factory=list)
    enabled_provider_count: int = 0
    # Whether the stored configuration differs from what the last apply handed
    # the gateway, which is what lights the Sources panel's apply bar.
    is_serving_stale: bool = False
    # The strip's numbers: the current UTC day, tokens as input plus output,
    # and the cost and the API value, each in millionths per currency.
    requests_today: int = 0
    tokens_today: int = 0
    cost_today: dict[str, int] = Field(default_factory=dict)
    api_value_today: dict[str, int] = Field(default_factory=dict)
    # Signed-in subscription accounts, which serve beside the key providers
    # and are counted separately because nothing applies them.
    account_count: int = 0
    # The saved default model, kept while the gateway no longer serves it;
    # empty while none is saved.
    default_model: str = ""
    # Whether an installed Ayakaleaf names no model of its own, so a new
    # default model restarts its app.
    has_ayakaleaf_on_default: bool = False
    # The plugins whose library this hub has, in the plugin table's order.
    plugins: list[CliproxyApiPluginView] = Field(default_factory=list)


class CliproxyApiUsageRates(BaseModel):
    """Requests and tokens per minute, averaged over the last hour."""

    rpm: float = 0.0
    tpm: float = 0.0


class CliproxyApiUsageTotals(BaseModel):
    """One counter set over a range or bucket.

    ``cost`` and ``api_value`` are millionths of each currency that has an
    amount; ``unpriced_requests`` counts the requests with no price.
    """

    requests: int = 0
    failed: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost: dict[str, int] = Field(default_factory=dict)
    api_value: dict[str, int] = Field(default_factory=dict)
    unpriced_requests: int = 0


class CliproxyApiUsageBucket(CliproxyApiUsageTotals):
    """One series bucket: an ISO hour for day range, a date for the rest."""

    bucket: str


class CliproxyApiUsageKey(CliproxyApiUsageTotals):
    """One client key's usage over the range, or one CloudCLI device's.

    ``is_hub`` marks the hub's own key, which the AI page's tests use.
    """

    key_id: str
    name: str
    client_name: str | None = None
    device_name: str | None = None
    is_hub: bool = False
    first_seen_at: str = ""
    last_seen_at: str = ""


class CliproxyApiHealthBucket(BaseModel):
    """One hour of a provider's health bar."""

    bucket: str
    requests: int = 0
    failed: int = 0


class CliproxyApiUsageProvider(CliproxyApiUsageTotals):
    """One upstream's usage over the range.

    An upstream is an API-key provider or a subscription account, and the two
    share this shape: ``provider_id`` is the provider's id or the account's
    token file, and ``kind`` the provider's kind or the account's service.
    """

    provider_id: str
    name: str
    kind: str
    is_account: bool = False
    first_seen_at: str = ""
    last_seen_at: str = ""
    health: list[CliproxyApiHealthBucket] = Field(default_factory=list)


class CliproxyApiUsageModelUpstream(CliproxyApiUsageTotals):
    """One upstream's usage of a served name over the range.

    ``upstream`` is a stored provider's id, an account's token file,
    ``<module>:<device id>`` for a machine's engine, or ``""`` for records of
    no known upstream.
    """

    upstream: str


class CliproxyApiUsageModel(CliproxyApiUsageTotals):
    """One served name's usage over the range; ``""`` for the days stored before the model field."""

    model: str
    upstreams: list[CliproxyApiUsageModelUpstream] = Field(default_factory=list)


class CliproxyApiUsageView(BaseModel):
    """The usage answer: rates, totals, the series, keys, providers and models.

    ``cny_per_usd`` is the exchange rate rows are sorted by cost with, None
    until the hub first read one.
    """

    range: str
    generated_at: str
    rates: CliproxyApiUsageRates
    totals: CliproxyApiUsageTotals
    series: list[CliproxyApiUsageBucket] = Field(default_factory=list)
    keys: list[CliproxyApiUsageKey] = Field(default_factory=list)
    providers: list[CliproxyApiUsageProvider] = Field(default_factory=list)
    models: list[CliproxyApiUsageModel] = Field(default_factory=list)
    cny_per_usd: float | None = None


class CliproxyApiJournalView(BaseModel):
    """The AI gateway's journal tail, most recent last."""

    lines: list[str] = Field(default_factory=list)


class CliproxyApiKeyRequest(BaseModel):
    """A request naming one client key."""

    key_id: str


class CliproxyApiKeyCreate(BaseModel):
    """A client key to generate under a name."""

    name: str


class CliproxyApiSettingsUpdate(BaseModel):
    """The AI gateway's adjustable settings, each written only when it is sent."""

    listen_port: int | None = None
    # The default model; empty takes the first name the gateway serves.
    default_model: str | None = None
    # Each plugin whose switch is set; one left out keeps its own.
    plugins: list[CliproxyApiPluginSwitch] | None = None


class CliproxyApiQuotaWindowView(BaseModel):
    """One limit window of an account: its used share from 0 to 1, its reset, and when it was seen.

    ``origin`` is ``signal`` for what the gateway kept from the vendor's
    answers, ``read`` for a **Refresh** of the vendor's usage endpoint.
    """

    name: str
    used_share: float
    resets_at: str = ""
    seen_at: str = ""
    origin: str


class CliproxyApiThreadTurnsView(BaseModel):
    """A Claude account's Claude Code turns of the last 7 days, and how many the gateway sent as the new messages alone."""

    total: int
    continued: int


class CliproxyApiAccountView(BaseModel):
    """One subscription account the gateway holds a token file for.

    There is no expiry here because the gateway refreshes its own tokens; what
    it reports instead is whether the account is serving, until when the
    gateway cools it, and its windows.
    """

    name: str
    provider: str
    label: str = ""
    email: str = ""
    account_type: str = ""
    status: str = ""
    status_message: str = ""
    is_disabled: bool = False
    is_unavailable: bool = False
    next_retry_after: str = ""
    plan: str = ""
    subscription_ends_at: str = ""
    has_quota_read: bool = False
    windows: list[CliproxyApiQuotaWindowView] = Field(default_factory=list)
    # None for another login, with no turn, and while the incremental plugin is off.
    thread_turns: CliproxyApiThreadTurnsView | None = None
    failed_count: int = 0
    success_count: int = 0
    created_at: str = ""
    updated_at: str = ""


class CliproxyApiAccountsView(BaseModel):
    """The signed-in accounts, the levels they serve in, and what can sign in.

    ``levels`` holds the accounts' token files, the first level served first.
    """

    accounts: list[CliproxyApiAccountView] = Field(default_factory=list)
    levels: list[list[str]] = Field(default_factory=list)
    login_kinds: list[str] = Field(default_factory=list)


class CliproxyApiAccountRequest(BaseModel):
    """A request naming one signed-in account by its token file."""

    name: str


class CliproxyApiLoginRequest(BaseModel):
    """A request naming one login flow by the handle its start returned."""

    state: str


class CliproxyApiLoginStart(BaseModel):
    """Which flow to begin."""

    kind: str


class CliproxyApiLoginView(BaseModel):
    """A login in progress, and what the person has to do with it.

    ``flow`` is ``device`` where the provider shows a code to approve and the
    gateway finishes on its own, ``redirect`` where the browser is sent to a
    loopback address on the gateway that it cannot reach, and the address bar
    is what comes back through :class:`CliproxyApiLoginCode`.
    """

    state: str
    kind: str
    url: str
    flow: str
    user_code: str = ""
    expires_in: int = 0


class CliproxyApiLoginCode(BaseModel):
    """The code a redirect flow came back with, or the whole address."""

    state: str
    code: str


class CliproxyApiLoginStateView(BaseModel):
    """Where a login has got to: ``pending``, ``complete`` or ``failed``."""

    state: str
    status: str
    message: str = ""


class DeviceSshConfig(BaseModel):
    """How the hub reaches a device over SSH to put its agent there.

    Every credential is a reference: ``key_id`` names a stored key,
    ``login_id`` a vault login. No secret material passes through this
    model; ``key_name`` is the resolved label for display.
    """

    host: str
    port: int = 22
    username: str
    auth: str = "key"
    key_id: str | None = None
    key_name: str | None = None
    login_id: str | None = None
    # The vault login sudo is answered with on the device; a reference, so
    # a reinstall preselects it.
    sudo_login_id: str | None = None


class DeviceGpuView(BaseModel):
    """One graphics card as the agent reports it."""

    vendor: str = ""
    name: str = ""
    utilization_percent: float | None = None
    memory_used_mb: int | None = None
    memory_total_mb: int | None = None
    temperature_c: float | None = None
    power_w: float | None = None


class DeviceProcessView(BaseModel):
    """One busy process from the agent's latest sample."""

    pid: int = 0
    user: str = ""
    name: str = ""
    cpu_percent: float = 0.0
    memory_percent: float = 0.0


class DeviceClientErrorView(BaseModel):
    """The most recent error an agent reported; the pages do the wording."""

    code: str
    params: dict = Field(default_factory=dict)


class DeviceClientInfoView(BaseModel):
    """Agent state and latest metrics for one device."""

    # A device the hub issued an agent token for and has not forgotten.
    is_managed: bool = False
    # Whether the agent holds a live session right now.
    is_online: bool = False
    # What the agent's last hello named, from memory: null for a device that
    # has not connected since the panel started.
    version: str | None = None
    # True when the agent's version is not this hub's. The two ship together
    # and are only supported together, so the panel offers an upgrade rather
    # than trying to interoperate.
    is_version_mismatched: bool = False
    # When the device's last session ended, from memory: null while it is
    # online and for one that has not connected since the panel started.
    last_seen: str | None = None
    # When its last report arrived, from memory: null while it is offline
    # and before its first report. What the live monitor samples on.
    last_report_at: str | None = None
    # What the agent said it runs on, held in memory from its reports and
    # never stored: None until it reports again after a panel restart.
    platform_os: str | None = None
    platform_arch: str | None = None
    hostname: str | None = None
    # The agent's ``machine.metrics`` as last reported: CPU in total and per
    # core, memory, the system disk, the temperature, the load average, the
    # uptime, the GPUs and the process table. Empty before the first report.
    metrics: dict = Field(default_factory=dict)
    last_error: DeviceClientErrorView | None = None


class DeviceOnlineView(BaseModel):
    """One device whose agent holds a live socket."""

    device_id: str
    name: str
    hostname: str = ""
    platform: dict = Field(default_factory=dict)
    # Whether this is the hub box's own agent: its machine id is this box's.
    is_hub: bool = False
    # The module tabs its Modules page shows; empty means the modules its
    # reports name.
    shown_module: list[str] = Field(default_factory=list)


class DeviceOnlineListView(BaseModel):
    """Every online agent, the hub box's own first."""

    devices: list[DeviceOnlineView] = Field(default_factory=list)


class DeviceView(BaseModel):
    """One LAN device as the Devices tab shows it.

    Reachability and capability are separate questions: ``is_online`` says
    whether the box can currently be reached at all, by any route, while the
    SSH block and the agent say what could be done once it is.
    """

    # The binding id, or ``scan:<mac>`` for a scan row no device claims.
    id: str
    # The machine's own id, as its agent reported it; empty until it joins.
    machine_id: str = ""
    # Every MAC the agent has reported on its link, and the most recent one.
    mac_addresses: list[str] = Field(default_factory=list)
    link_mac: str = ""
    ipv4_address: str
    name: str | None = None
    icon: str | None = None
    vendor: str = ""
    is_online: bool = False
    # Whether the kernel's neighbour table holds it, STALE included and
    # FAILED or INCOMPLETE not: the topology draws such a device unnamed.
    is_neighbour: bool = False
    # Whether the agent has beaten recently. False on a device with no agent,
    # and on one whose agent has gone quiet — which is how a machine that is
    # up but no longer reporting is told apart from one that is off.
    is_agent_online: bool = False
    # The machine's default account; empty while it has none, which an
    # online machine reads as incomplete.
    default_account: str = ""
    has_ssh: bool = False
    # Whether this box holds anything about the device — a name, credentials,
    # an agent token. A scan-only row holds nothing, so there is nothing to
    # forget.
    is_stored: bool = False
    ssh: DeviceSshConfig | None = None
    client: DeviceClientInfoView | None = None
    # The module tabs its Modules page shows; empty means the modules its
    # reports name.
    shown_module: list[str] = Field(default_factory=list)


class DeviceCountView(BaseModel):
    """How many managed machines there are, and how many are online."""

    total: int = 0
    online: int = 0


class DeviceListView(BaseModel):
    """The Agents page payload: every managed machine, and the count."""

    devices: list[DeviceView]
    count: DeviceCountView = Field(default_factory=DeviceCountView)


class DeviceRequest(BaseModel):
    """A request naming one device."""

    device_id: str


class DeviceAnnotation(BaseModel):
    """Partial update to one device: a name given is not empty."""

    device_id: str
    name: str | None = Field(default=None, min_length=1)
    icon: str | None = None
    ssh: DeviceSshConfig | None = None
    shown_module: list[str] | None = None


class DeviceAddRequest(BaseModel):
    """A machine by the host a person typed, and the SSH login the agent is
    installed with.

    Exactly one of a stored key, a stored login, or a password typed now,
    which ``is_password_saved`` stores as a login. ``sudo_login_id`` names
    the vault login whose password sudo is given on the device; empty for
    an account with passwordless sudo. ``sudo_password`` is the same thing
    typed for one install.
    """

    host: str = ""
    port: int = 22
    username: str = ""
    key_id: str | None = None
    login_id: str | None = None
    password: str | None = None
    is_password_saved: bool = False
    sudo_login_id: str | None = None
    sudo_password: str | None = None


class DeviceAgentInstallRequest(DeviceAddRequest):
    """The SSH login the agent is installed with, on a device on record."""

    device_id: str


class DeviceProcessKill(BaseModel):
    """A process to end on a device."""

    device_id: str
    pid: int


class DeviceFileEntryView(BaseModel):
    """One name in a device directory listing, its path in the machine's form."""

    name: str
    path: str = ""
    is_dir: bool = False
    is_link: bool = False
    size_bytes: int = 0
    modified_at: int = 0


class DeviceFileListView(BaseModel):
    """One device directory, resolved and listed, with the machine's separator."""

    path: str
    separator: str = "/"
    entries: list[DeviceFileEntryView] = Field(default_factory=list)


class RemoteDesktopStatusView(BaseModel):
    """One remote-desktop product's state on a device.

    Whether it can be put there is a module's business; this is what the
    running product itself knows.
    """

    product: str
    is_installed: bool
    is_running: bool
    # Why the device could not be asked, empty when it was. Without it a
    # machine that is off, a wrong password and a changed host key all read as
    # "not installed", and the panel offers to install what is already there.
    unreachable: str = ""
    session_id: str | None = None
    can_set_password: bool = False


class RemoteDesktopView(BaseModel):
    """The remote-desktop products' state on a device.

    AnyDesk and TeamViewer are read through the agent, because a person's
    own product is whatever the person put there. RustDesk is the agent's,
    and its share rides the device's own report, ``client.rdp``.
    """

    anydesk: RemoteDesktopStatusView
    teamviewer: RemoteDesktopStatusView


class RemoteDesktopPassword(BaseModel):
    """A password to set for unattended access to one product on a device."""

    device_id: str
    product: str
    password: str


class TaskStarted(BaseModel):
    """Handle for streaming a started action's output."""

    task_id: str


class WolResult(BaseModel):
    """Outcome of sending a magic packet; the drawer words the code."""

    is_sent: bool
    code: str
    params: dict = Field(default_factory=dict)


class PublishedServiceView(BaseModel):
    """One entry of the typed service list.

    ``payload`` is the type's own: a url for web, host and port for port,
    host, port, account and the host key's fingerprint for ssh, endpoint,
    protocol and models for ai, protocol, host and share for file.
    ``description`` is the English provenance line and ``description_code``
    names the same provenance for the page to word itself, empty on a
    declared entry whose person wrote their own line. ``detail_code`` is
    what a declared entry's last probe measured, None on one that answered
    as declared and on every module entry. ``app_id``, ``name`` and
    ``local_port`` are set on the entries of an app (protocol.md, "Apps").
    """

    id: str
    type: str
    title: str
    payload: dict
    is_healthy: bool | None = None
    source: str
    description: str = ""
    description_code: str = ""
    description_params: dict = Field(default_factory=dict)
    detail_code: str | None = None
    device_id: str = ""
    device_name: str = ""
    app_id: str = ""
    name: str = ""
    local_port: int = 0


class AppEntryView(BaseModel):
    """One entry of an app, as the Services page lists it under the app."""

    id: str
    name: str
    type: str
    payload: dict
    is_healthy: bool | None = None
    local_port: int = 0
    detail_code: str | None = None
    # How an App share's visitor signs in to a web entry: app, guest_account
    # or run_account. Empty on an entry of another type.
    guest_login: str = ""


class AppView(BaseModel):
    """One app: one program on one machine, with its entries."""

    id: str
    title: str
    source: str
    device_id: str = ""
    device_name: str = ""
    local_name: str = ""
    description: str = ""
    entries: list[AppEntryView] = Field(default_factory=list)


class DeclaredEntryCreate(BaseModel):
    """One entry of an app being declared: ``web``, ``port`` or ``file``."""

    type: str
    port: int | None = None
    scheme: str | None = None
    path: str | None = None
    protocol: str | None = None
    share: str | None = None


class DeclaredAppCreate(BaseModel):
    """An app as the Declare a service dialog submits it."""

    name: str
    host: str
    description: str = ""
    entries: list[DeclaredEntryCreate] = Field(default_factory=list)


class DeclaredAppRequest(BaseModel):
    """A request naming one declared app."""

    app_id: str


class ServiceShareListView(BaseModel):
    """What one SMB server exports, administrative shares dropped."""

    shares: list[str] = Field(default_factory=list)


class TerminalSessionView(BaseModel):
    """One terminal session a machine reports, as the Terminals panel lists it."""

    device_id: str
    device_name: str = ""
    session_id: str
    account: str = ""
    title: str = ""
    # When it was opened, in Unix seconds.
    started_at: int = 0
    owner_name: str = ""
    attached_count: int = 0
    is_persistent: bool = False
    is_shared: bool = False


class ServiceListView(BaseModel):
    """The Services page payload: the apps, the entries of no app, and every
    online machine's terminal sessions."""

    apps: list[AppView] = Field(default_factory=list)
    services: list[PublishedServiceView] = Field(default_factory=list)
    terminals: list[TerminalSessionView] = Field(default_factory=list)


class ServiceEntryOpenRequest(BaseModel):
    """The Services page's Open of one web entry."""

    entry_id: str


class ServiceEntryOpenView(BaseModel):
    """Where an Open's tab goes: the app forward's port, and the token the
    forwarder signs the browser in with, empty for an entry that takes none."""

    port: int
    token: str = ""


class JournalView(BaseModel):
    """A unit's journal tail."""

    text: str


class PasswordChange(BaseModel):
    """A password change request."""

    current_password: str
    new_password: str


class PasswordChangeResult(BaseModel):
    """Outcome of a password change."""

    is_changed: bool


class PanelSettings(BaseModel):
    """The panel's own settings.

    The fields nowhere else can hold: every other service settles its port in
    its own tab, and the language and the theme belong to the whole panel
    rather than to any one page.

    Attributes:
        listen_port: The TCP port the panel answers HTTP on.
        https_listen_port: The TCP port the panel answers HTTPS on. A write
            that leaves it out leaves it as it is.
        agent_listen_port: The TCP port agents and clients connect to. A
            write that leaves it out leaves it as it is.
        language: The language the panel is drawn in. A write that leaves it
            out leaves it as it is.
        theme: The palette the panel is drawn in. A write that leaves it out
            leaves it as it is.
        hub_name: The name clients show this hub as. A write that leaves it
            out leaves it as it is.
    """

    listen_port: int
    https_listen_port: int = WEB_DEFAULT_HTTPS_LISTEN_PORT
    agent_listen_port: int = WEB_DEFAULT_AGENT_LISTEN_PORT
    language: str = WEB_DEFAULT_LANGUAGE
    theme: str = WEB_DEFAULT_THEME
    hub_name: str = ""


class SettingsView(PanelSettings):
    """The panel's own settings, with the peers an agent port change loses.

    Attributes:
        offline_client_count: The clients with a binding row and no live
            session at this moment.
        offline_agent_count: The agents with a binding row and no live
            session at this moment.
    """

    offline_client_count: int = 0
    offline_agent_count: int = 0


class PanelHttpsView(BaseModel):
    """The panel's scheme, its two ports and the certificates behind it.

    Attributes:
        is_https_enabled: Whether the HTTP port sends every browser to the
            HTTPS port, as ``web/settings.json`` says.
        listen_port: The TCP port the panel answers HTTP on.
        https_listen_port: The TCP port the panel answers HTTPS on.
        has_authority: Whether the hub has made its certificate authority.
        authority_fingerprint: The SHA-256 of the authority's DER encoding,
            64 lowercase hex characters; empty without an authority.
        authority_created_at: When the authority was made, as an ISO stamp.
        authority_file_name: What the downloaded authority is called.
        leaf_names: The addresses and names the served certificate carries.
        leaf_issued_at: When the served certificate was issued.
        leaf_expires_at: When it expires.
        renewed_at: When it was last issued again for new names or a near
            expiry; None when it has not been since the panel started.
    """

    is_https_enabled: bool
    listen_port: int = WEB_DEFAULT_LISTEN_PORT
    https_listen_port: int = WEB_DEFAULT_HTTPS_LISTEN_PORT
    has_authority: bool
    authority_fingerprint: str = ""
    authority_created_at: str | None = None
    authority_file_name: str = ""
    leaf_names: list[str] = Field(default_factory=list)
    leaf_issued_at: str | None = None
    leaf_expires_at: str | None = None
    renewed_at: str | None = None


class PanelHttpsResetView(PanelHttpsView):
    """The certificates after the authority was made again.

    Attributes:
        authority_der: The new authority's DER encoding in base64, for the
            page to download at once.
    """

    authority_der: str


class PanelDisplayUpdate(BaseModel):
    """An update of the hub itself, as a page with no session follows it.

    ``finished_at`` is empty while it runs.
    """

    stage: str
    from_version: str
    to_version: str
    finished_at: str = ""


class PanelDisplay(BaseModel):
    """The language and the palette the panel is drawn in, before there is a
    session, and an update of the hub under way or ended in the last 30
    minutes, else None."""

    language: str
    theme: str
    update: PanelDisplayUpdate | None = None


class AcknowledgementView(BaseModel):
    """One component the hub's package carries, with its license and the
    address of its exact source."""

    name: str
    version: str
    license: str
    corresponding_source: str


class AboutView(BaseModel):
    """Versions and uptime for the Settings tab."""

    gateway_version: str
    cliproxyapi_version: str
    python_version: str
    kernel: str
    # The system the hub runs on, the word NetworkView.hub_os uses, and its
    # version: the macOS release, the Windows build, the kernel on Linux.
    os: str
    os_version: str
    uptime_s: int
    acknowledgements: list[AcknowledgementView] = Field(default_factory=list)
    # The proxy core's and its databases' versions; empty in a tree without
    # the proxy.
    xray_version: str = ""
    geodata_version: str = ""


class HubUpdateRecordView(BaseModel):
    """Where the last update of the hub itself stands, as its record says.

    ``reason`` is why the target version was given up on, the first failure
    whatever the rollback did after it; ``stage`` says what came of that.
    ``steps`` are the lines a person reads, one per step; ``output`` is the
    tail of the package manager's own log.
    """

    stage: str
    from_version: str
    to_version: str
    started_at: str
    finished_at: str = ""
    reason: str = ""
    output: str = ""
    steps: list[str] = Field(default_factory=list)


class HubUpdateDownloadView(BaseModel):
    """The numbers of the package's download while an update is staged.

    ``total_bytes`` is 0 while no site named the size; ``site`` is the host
    serving it.
    """

    site: str
    received_bytes: int
    total_bytes: int
    speed_bytes: int
    connections: int


class HubReleaseView(BaseModel):
    """The hub's own version, and the last update of it, for the Settings tab.

    ``task_id`` names the staging task while one runs, so a page that opens
    mid-update can follow it, and ``download`` is what that task downloads.
    ``package_family`` is the kind of package the hub was installed from,
    ``deb``, ``rpm``, ``arch``, ``msi`` or ``pkg``, empty in a checkout;
    ``log_root`` is the directory the hub writes its logs to.
    """

    current: str
    is_packaged: bool
    package_family: str = ""
    log_root: str = ""
    update: HubUpdateRecordView | None = None
    download: HubUpdateDownloadView | None = None
    task_id: str | None = None


class HubReleaseLatestView(BaseModel):
    """The newest release published, and the size of its package for this box."""

    version: str
    size_bytes: int


class HubReleaseScanView(BaseModel):
    """What a check of the releases found.

    ``latest`` is None when nothing has been published. ``has_package`` is
    whether that release carries a package of this hub's family; one without
    is not installable here and is no error. ``is_major`` names a
    release this panel will not install: a new major is a ``config/`` shape
    the box has to be carried across by hand. ``needed_bytes`` is what the
    update takes on the root with the least room, ``free_bytes`` what that
    root has.
    """

    current: str
    latest: HubReleaseLatestView | None = None
    has_package: bool = False
    is_newer: bool = False
    is_major: bool = False
    is_rollback_available: bool = False
    needed_bytes: int = 0
    free_bytes: int = 0
    is_space_enough: bool = True


class HubUpdateRequest(BaseModel):
    """Install one release, named so a release published in between is not
    installed unseen."""

    version: str


class DeviceEnrollmentRequest(BaseModel):
    """Ask the gateway for a link a machine can join with."""

    name: str = ""
    device_id: str | None = None
    # Whether the link is for the agent on the hub's own machine, which is
    # given loopback first.
    is_hub: bool = False


class DeviceEnrollmentView(BaseModel):
    """The link to paste into a machine's own agent window."""

    link: str
    token: str
    expires_in_s: int


class ClientView(BaseModel):
    """One enrolled client on the Clients page."""

    id: str
    name: str
    hostname: str = ""
    platform_os: str = ""
    version: str = ""
    is_online: bool = False
    last_seen: str | None = None
    is_disabled: bool = False
    # The kinds this client is allowed; None while it follows the default.
    permission: list[str] | None = None
    # With a permission of its own, the device ids each kind is narrowed to.
    permission_devices: dict[str, list[str]] = Field(default_factory=dict)
    # With a permission of its own, row id to on or off.
    permission_entries: dict[str, bool] = Field(default_factory=dict)
    # The seconds its link still works while it waits to join; None once
    # it joined.
    link_expires_in_s: int | None = None


class PermissionRowView(BaseModel):
    """A row the fine mode lists under a kind."""

    id: str
    title: str
    device_id: str = ""
    device_name: str = ""


class WebShareView(BaseModel):
    """An App share on the Clients page."""

    id: str
    name: str
    app_id: str
    entry_id: str
    app_title: str = ""
    device_name: str = ""
    # ISO stamp of its end; None for a share that lasts until it is revoked.
    expires_at: str | None = None
    expires_in_s: int | None = None
    # active, preparing, unavailable or failed.
    state: str
    code: str = ""
    params: dict = Field(default_factory=dict)
    online_count: int = 0
    # The guest account's e-mail, empty for an entry with no guest account.
    guest_email: str = ""


class WebShareEntryView(BaseModel):
    """A web entry a new share can offer now."""

    entry_id: str
    app_id: str
    title: str
    device_name: str = ""
    guest_login: str
    # The account a visitor uses the app as, for run_account; else empty.
    visitor_account: str = ""


class WebShareSiteView(BaseModel):
    """A site that serves the share page."""

    url: str
    title: str


class ClientListView(BaseModel):
    """Every enrolled client, the default permission, every kind, and the App shares."""

    clients: list[ClientView] = Field(default_factory=list)
    default_permission: list[str] = Field(default_factory=list)
    # The device ids each kind of the default is narrowed to.
    default_permission_devices: dict[str, list[str]] = Field(default_factory=dict)
    # The default's rows, row id to on or off.
    default_permission_entries: dict[str, bool] = Field(default_factory=dict)
    permission_kinds: list[str] = Field(default_factory=list)
    # The rows the fine mode lists, by kind, in the Services page's order.
    permission_rows: dict[str, list[PermissionRowView]] = Field(default_factory=dict)
    # Newest first.
    web_shares: list[WebShareView] = Field(default_factory=list)
    web_share_entries: list[WebShareEntryView] = Field(default_factory=list)
    web_share_sites: list[WebShareSiteView] = Field(default_factory=list)


class ClientPermissionFields(BaseModel):
    """A permission as a form sends it."""

    kinds: list[str]
    # Device ids by kind; a kind not named allows every device.
    devices: dict[str, list[str]] | None = None
    # Row id to on or off; a row not named follows its kind.
    entries: dict[str, StrictBool] | None = None


class WebShareCreateRequest(BaseModel):
    """A new App share; ``days`` None lasts until it is revoked."""

    name: str
    entry_id: str
    days: int | None = None
    site: str


class WebShareCreatedView(BaseModel):
    """A new share and its link, which the hub returns this once."""

    link: str
    share: WebShareView


class WebShareDestroyRequest(BaseModel):
    """A request naming one App share."""

    share_id: str


class ClientEnrollmentRequest(BaseModel):
    """Ask for a link a named client can join with."""

    name: str = ""
    # The permission the client joins with; None follows the default.
    permission: ClientPermissionFields | None = None


class ClientEnrollmentView(BaseModel):
    """The link to paste into the client program.

    ``expires_in_s`` is how long the link works, counted by the hub; a page
    that counted from ``expires_at`` against its own clock read a machine's
    clock error as the link's life.
    """

    link: str
    client_id: str
    expires_at: str
    expires_in_s: int


class ClientRequest(BaseModel):
    """A request naming one client."""

    client_id: str


class ClientUpdate(BaseModel):
    """A client's new name."""

    client_id: str
    name: str


class ClientDefaultPermissionRequest(ClientPermissionFields):
    """What a client with no permission of its own is allowed."""


class ClientPermissionRequest(BaseModel):
    """One client's own permission; ``kinds`` None puts it back on the default."""

    client_id: str
    kinds: list[str] | None
    # Device ids by kind; a kind not named allows every device.
    devices: dict[str, list[str]] | None = None
    # Row id to on or off; a row not named follows its kind.
    entries: dict[str, StrictBool] | None = None


# --- the channel ---
# The frames and the sections of the channel, as protocol.md defines them.
# Every model here is pinned by tests/web/channel_schema.json; a change fails
# that test until PROTOCOL moves or the change is shown to be additive. A
# frame travels with its name in ``type`` beside the fields its model names.


class ChannelJoin(BaseModel):
    """The ``join`` frame: a peer joins with the ticket its link carried."""

    ticket: str
    role: str
    protocol: int = 0
    machine_id: str = ""
    name: str = ""
    software: str = ""
    platform: dict = Field(default_factory=dict)


class ChannelJoined(BaseModel):
    """The ``joined`` frame: the binding a successful join leaves on the peer."""

    id: str
    token: str


class ChannelLeave(BaseModel):
    """The ``leave`` frame: a bound peer's word that it is going."""


class ChannelLeft(BaseModel):
    """The ``left`` frame: the hub's answer to a ``leave``."""


class ChannelHello(BaseModel):
    """The identity card a bound peer opens its session with."""

    protocol: int = 0
    role: str = ""
    id: str = ""
    name: str = ""
    software: str = ""
    # True on a client's probe session, which never replaces the live one.
    is_probe: bool = False


class ChannelWelcome(BaseModel):
    """The hub's identity card, answered to a hello."""

    protocol: int
    role: str
    id: str
    name: str
    software: str
    # The hub's clock as it sends the card, in seconds since the epoch.
    time: float = 0.0
    # The hub's system: linux, darwin or windows.
    hub_os: str = ""


class ChannelRefused(BaseModel):
    """Why a session is turned away; the hub ends the session after it."""

    code: str
    params: dict = Field(default_factory=dict)


class ChannelOpen(BaseModel):
    """A stream's ``open`` record; the kind's own arguments ride beside ``kind``."""

    model_config = ConfigDict(extra="allow")

    kind: str


class ChannelClose(BaseModel):
    """A stream's ``close`` record: its result, or a refusal when ``code`` is set."""

    code: str = ""
    params: dict = Field(default_factory=dict)


class ChannelResize(BaseModel):
    """A ``resize`` record on a ``shell`` stream or a tty ``exec`` stream."""

    cols: int
    rows: int


class ChannelPing(BaseModel):
    """A peer's round-trip probe; the transport answers a pong with its nonce."""

    nonce: str = ""


class ChannelPong(BaseModel):
    """The answer to a ping, at once, with the ping's nonce."""

    nonce: str = ""


class ChannelService(BaseModel):
    """The ``service`` frame: a client asks for one entry's material, or the panel's."""

    request: str
    id: str = ""
    is_panel: bool = False


class ChannelPersist(BaseModel):
    """The ``persist`` frame: whether a kept shell stays and whether it is shared."""

    request: str
    session_id: str
    is_persistent: bool | None = None
    is_shared: bool | None = None


class ChannelStopSession(BaseModel):
    """The ``stop_session`` frame: ends a kept shell."""

    request: str
    session_id: str


class ChannelReply(BaseModel):
    """The ``reply`` frame: the answer to a ``service``, ``persist`` or ``stop_session``."""

    request: str
    code: str = ""
    params: dict = Field(default_factory=dict)


class ChannelModuleState(BaseModel):
    """What one module on a device is to be."""

    want: str
    config: dict = Field(default_factory=dict)
    # The recipe resolved for the machine's platform: ``{runner, method,
    # params}``.
    install: dict = Field(default_factory=dict)
    # The mark a press after a failure left; it changes the entry's hash.
    retry_mark: str = ""
    # True while the hub took the module over and no press has touched it
    # since: the agent then plans no install for it.
    is_taken_over: bool = False


class ChannelDesktopState(BaseModel):
    """The desktop share's settings."""

    seat_password: str = ""


class ChannelAiToolsAccount(BaseModel):
    """One available account whose AI tools use the gateway."""

    account: str
    # The login's own password, sent to a Windows machine alone.
    password: str = ""
    # ``{<tool>: {<choices>}}`` for exactly the tools that are on: Claude
    # Code's ``{default, opus, sonnet, haiku, has_hour_cache}``, Codex's
    # ``{model, model_reasoning_effort}``, every other tool's ``{model}``,
    # every model filled.
    tool_configs: dict = Field(default_factory=dict)


class ChannelAiToolsState(BaseModel):
    """The machine's AI tools setting; off, it carries the cc-switch version and artifact alone."""

    is_enabled: bool = False
    # Whether the agent opens its AI gateway forward on 127.0.0.1:8317: true
    # on a managed machine while an account has a tool on, a SiYuan or
    # DeepSeek Harness instance holds a key or a container module that uses
    # the gateway is installed, false on the hub's own.
    is_forwarded: bool = False
    # The gateway's own port, which the hub's own agent relays to its
    # containers while such a module is installed there; 0 otherwise.
    gateway_port: int = 0
    # What the tools are pointed at: the forward, or the gateway itself on
    # the hub's own machine.
    base_url: str = ""
    api_key: str = ""
    accounts: list[ChannelAiToolsAccount] = Field(default_factory=list)
    # Each model the accounts' tool configurations name, to its
    # ``{context_length, input_limit, output_limit}``.
    context_lengths: dict = Field(default_factory=dict)
    cc_switch_version: str = ""
    # The cc-switch artifact for the machine's platform, ``{name, kind,
    # digest}``, which the agent asks the package stream for.
    cc_switch_artifact: dict = Field(default_factory=dict)
    retry_mark: str = ""


class ChannelAgentState(BaseModel):
    """The ``state`` frame to an agent."""

    hash: str
    modules: dict[str, ChannelModuleState] = Field(default_factory=dict)
    desktop: ChannelDesktopState = Field(default_factory=ChannelDesktopState)
    # Every address the hub answers the channel on, each ``tcp://<host>:<port>``.
    urls: list[str] = Field(default_factory=list)
    ai_tools: ChannelAiToolsState = Field(default_factory=ChannelAiToolsState)
    # Each source set the modules' recipes name, ``{probe, sources, variables}``.
    source_sets: dict = Field(default_factory=dict)


class ChannelShellSession(BaseModel):
    """One shell session a machine holds, as its agent reports it."""

    session_id: str
    account: str = ""
    # When it was opened, in Unix seconds; the order sessions are listed in.
    started_at: int = 0
    title: str = ""
    # Who opened it, as the hub stamped the open: ``hub`` or ``client:<id>``.
    owner: str = ""
    is_attached: bool = False
    is_persistent: bool = False
    # Whether every viewer with terminal rights on the machine sees it.
    is_shared: bool = False
    # How many streams are attached now.
    attached_count: int = 0


class ChannelTerminalSession(ChannelShellSession):
    """One shell session as a client is shown it in a ``terminals`` entry."""

    device_id: str
    device_name: str = ""
    # What the owner is called: the hub's name, or the client's.
    owner_name: str = ""
    # Whether this client is its owner.
    is_owned: bool = False


class ChannelAccountDetail(BaseModel):
    """One of the machine's accounts, with the defaults its form shows."""

    account: str
    # The home directory, in the machine's own form.
    home: str = ""
    # The login shell; empty on Windows.
    shell: str = ""


class ChannelMachine(BaseModel):
    """The ``machine`` section of an agent's report."""

    hostname: str = ""
    platform: dict = Field(default_factory=dict)
    accounts: list[str] = Field(default_factory=list)
    account_details: list[ChannelAccountDetail] = Field(default_factory=list)
    metrics: dict = Field(default_factory=dict)
    sessions: list[ChannelShellSession] = Field(default_factory=list)


class ChannelLink(BaseModel):
    """The interface the session runs on, as the agent sees it."""

    interface: str = ""
    mac: str = ""
    address: str = ""


class ChannelInterface(BaseModel):
    """One interface of the machine."""

    name: str = ""
    mac: str = ""
    addresses: list[str] = Field(default_factory=list)


class ChannelNetwork(BaseModel):
    """The ``network`` section of an agent's report."""

    link: ChannelLink = Field(default_factory=ChannelLink)
    interfaces: list[ChannelInterface] = Field(default_factory=list)


class ChannelModuleTaskStep(BaseModel):
    """One step of a module's task: its name from the closed list, and its params."""

    name: str
    params: dict = Field(default_factory=dict)


class ChannelModuleTaskWait(BaseModel):
    """What a module's step waits for now; an empty code while the step works."""

    code: str = ""
    params: dict = Field(default_factory=dict)


class ChannelModuleTask(BaseModel):
    """A module's task, as the agent reports it on the module's row."""

    # The plan, in the order the steps run.
    steps: list[ChannelModuleTaskStep] = Field(default_factory=list)
    # 1-based: the step that runs, or the last one run once the task ended.
    index: int = 0
    wait: ChannelModuleTaskWait = Field(default_factory=ChannelModuleTaskWait)
    is_running: bool = False


class ChannelModuleFailedStep(BaseModel):
    """The step a module's kept failure failed at, and its place in the plan."""

    name: str
    params: dict = Field(default_factory=dict)
    # 1-based: the step's place in the plan.
    index: int = 0
    # The steps in the plan.
    count: int = 0


class ChannelModuleReport(BaseModel):
    """What the agent observed of one module."""

    state: str = ""
    is_active: bool = False
    # The version installed, as the machine reports it.
    version: str = ""
    code: str = ""
    params: dict = Field(default_factory=dict)
    details: dict = Field(default_factory=dict)
    # The module's last task since the agent started; None before its first.
    task: ChannelModuleTask | None = None
    # The step the module's kept failure failed at; None without one.
    step: ChannelModuleFailedStep | None = None


class ChannelDesktopReport(BaseModel):
    """What the machine last said about sharing its desktop."""

    is_shared: bool = False
    # ``switch`` for the Remote desktop module's share, ``command`` for one an
    # old ``nagent rdp start`` record keeps running.
    origin: str = ""
    account: str = ""
    share_id: str = ""
    port: int = 0
    attention: str = ""
    connected_count: int = 0


class ChannelAiToolsAccountReport(BaseModel):
    """What one account's AI tools came to, as the agent reports it."""

    account: str
    # ``switched``, ``switched_back`` or ``failed``.
    state: str = ""
    code: str = ""
    params: dict = Field(default_factory=dict)
    # Whether the agent keeps the account's records, so a tool of it still
    # points at the hub.
    has_records: bool = False


class ChannelAiToolsReport(BaseModel):
    """The ``ai_tools`` section of an agent's report."""

    accounts: list[ChannelAiToolsAccountReport] = Field(default_factory=list)


class ChannelError(BaseModel):
    """The agent's most recent failure worth showing."""

    code: str
    params: dict = Field(default_factory=dict)


class ChannelAgentReport(BaseModel):
    """The ``report`` frame from an agent."""

    state_hash: str = ""
    machine: ChannelMachine = Field(default_factory=ChannelMachine)
    network: ChannelNetwork = Field(default_factory=ChannelNetwork)
    modules: dict[str, ChannelModuleReport] = Field(default_factory=dict)
    desktop: ChannelDesktopReport = Field(default_factory=ChannelDesktopReport)
    ai_tools: ChannelAiToolsReport = Field(default_factory=ChannelAiToolsReport)
    error: ChannelError | None = None


class ChannelServiceEntry(BaseModel):
    """One published service as a client is given it."""

    id: str
    type: str
    title: str
    payload: dict
    is_healthy: bool | None = None
    source: str
    description: str = ""
    description_code: str = ""
    description_params: dict = Field(default_factory=dict)
    # The id of the managed machine providing it; empty for a declared app
    # and for the hub's own gateway.
    device_id: str = ""
    # What the hub calls the machine providing it; empty when no machine it
    # knows does.
    device_name: str = ""
    # Whether the machine providing it is the one the client runs on.
    is_own_machine: bool = False
    # The app the entry belongs to, its name inside it, and the port a client
    # forwards it on: on ``web``, ``port`` and ``ssh`` entries alone.
    app_id: str = ""
    name: str = ""
    local_port: int = 0


class ChannelApp(BaseModel):
    """One app the ``web``, ``port`` and ``ssh`` entries belong to."""

    id: str
    title: str
    source: str
    device_id: str = ""
    device_name: str = ""
    # ``<slug of the title>.<slug of the machine name>.localhost``.
    local_name: str = ""


class ChannelOverlay(BaseModel):
    """What a client joins the hub's overlay with; only its provider's fields."""

    provider: str
    setup_key: str = ""
    management_url: str = ""
    fqdn: str = ""
    # EasyTier's: `manual` names the network, `console` the console address.
    mode: str = ""
    network_name: str = ""
    network_secret: str = ""
    peer: str = ""
    config_server: str = ""
    is_secure_mode: bool = False
    # The hub's own address on the network, which a client probes; empty
    # when unknown.
    hub_address: str = ""
    # The network that address is in, with its prefix: NetBird's account
    # range, EasyTier's network, Tailscale's address as a /32; a client
    # joins no network that overlaps its own. Empty when unknown.
    hub_network: str = ""


class ChannelTerminal(BaseModel):
    """One managed machine a client may open a shell or run a command on."""

    device_id: str
    name: str
    is_online: bool = False
    # The Terminal module's enabled accounts there, the first the default.
    accounts: list[str] = Field(default_factory=list)
    # The sessions this client sees on it: its own and the shared ones,
    # oldest first; empty while it is offline.
    sessions: list[ChannelTerminalSession] = Field(default_factory=list)


class ChannelClientState(BaseModel):
    """The ``state`` frame to a client."""

    hash: str
    is_disabled: bool = False
    services: list[ChannelServiceEntry] = Field(default_factory=list)
    # The apps the ``web``, ``port`` and ``ssh`` entries belong to.
    apps: list[ChannelApp] = Field(default_factory=list)
    # Every address the hub answers the channel on, each ``tcp://<host>:<port>``.
    urls: list[str] = Field(default_factory=list)
    # The members of ``urls`` that are the SSH relay's address, the own frp
    # server's, SakuraFrp's, OpenFrp's and ChmlFrp's, each empty while its
    # way in adds none: what a client ranks a candidate's path by.
    ssh_relay_url: str = ""
    frps_url: str = ""
    sakurafrp_url: str = ""
    openfrp_url: str = ""
    chmlfrp_url: str = ""
    # One per running overlay with material, the preferred first.
    overlays: list[ChannelOverlay] = Field(default_factory=list)
    terminals: list[ChannelTerminal] = Field(default_factory=list)
    # Whether the client may open the hub's panel through ``connect``.
    is_panel_allowed: bool = False
    # How the client's session reached the hub: ``lan``, ``netbird``,
    # ``easytier``, ``ssh_relay``, ``direct``, ``frps``, ``sakurafrp``,
    # ``openfrp`` or ``chmlfrp``.
    reached_through: str = ""


class ChannelClientMachine(BaseModel):
    """The ``machine`` section of a client's report."""

    hostname: str = ""
    platform: dict = Field(default_factory=dict)
    # The operating system's id for the machine, as an agent reads its own.
    os_machine_id: str = ""


class ChannelClientReport(BaseModel):
    """The ``report`` frame from a client."""

    state_hash: str = ""
    machine: ChannelClientMachine = Field(default_factory=ChannelClientMachine)
    # A refresh the person asked for: the hub answers with its whole state,
    # whatever the hash.
    is_refresh: bool = False


class ModuleUninstallDataView(BaseModel):
    """What an uninstall does to a module's data, as its dialog says it."""

    # True when the data goes with the module.
    is_deleted: bool = False
    # The dialog's line in each language of the panel, keyed by language,
    # the machine's data directory written in.
    text: dict[str, str] = Field(default_factory=dict)


class ModuleDataPathView(BaseModel):
    """One path of a module's data, as the Uninstall dialog offers it."""

    # What an Uninstall names to delete it.
    id: str
    # data, account_data or service_account.
    kind: str
    # Where it is on the machine; for service_account, its home.
    path: str = ""
    # The account it belongs to, or the account itself for service_account.
    account: str = ""
    # Its size, when the machine measured it.
    size_bytes: int | None = None


class ModuleConflictView(BaseModel):
    """A copy of a module's software the person installed, which the module
    cannot run beside."""

    # The program's name, as Ollama or RustDesk.
    name: str
    # Its version, as the machine reads it.
    version: str = ""
    # Where it came from: package, script or app.
    source: str = ""


class ModuleComponentView(BaseModel):
    """One component of a module, as the machine page's checkbox shows it."""

    id: str
    # The component's name in each language of the panel, keyed by language.
    title: dict[str, str] = Field(default_factory=dict)
    # What the component gives: cli, network_app or desktop.
    capabilities: list[str] = Field(default_factory=list)
    # Whether the machine can install it: its entry installs it, and a
    # component with a desktop program has a desktop to go on.
    is_supported: bool = True
    # Whether the machine installs it: its choice, or every component it can
    # install while it chose none.
    is_chosen: bool = False


class DeviceModuleView(BaseModel):
    """One managed module, as the panel shows it for a device."""

    name: str
    title: str
    description: str = ""
    # The agent runner the entry for the device's platform names.
    runner: str = ""
    # How the module is installed on the device's platform: agent (the
    # agent's own package carries it, so the row offers none of the four
    # presses), builtin (the system holds it), system (the system's package
    # manager installs it), hub (the module's installer fetches it) or
    # container (its images run on Containers).
    method: str = ""
    # The source chip's word: agent, system, upstream or container by the
    # method, user for a command line program running no copy of its own;
    # empty where the platform has no entry.
    source: str = ""
    # The kind chip's word: system_service, account_service or program, as
    # the description table names it.
    kind: str = ""
    # Whether the manifest says the module's data moves forward only, which
    # shows the upgrade only chip.
    is_data_forward_only: bool = False
    # The capability chip's words, in its order: cli, network_app and
    # desktop, each the module gives; empty shows no chip.
    capabilities: list[str] = Field(default_factory=list)
    # The module's components on the device's platform; empty for a module
    # of one component.
    components: list[ModuleComponentView] = Field(default_factory=list)
    # Whether the module is no longer supported: it runs and uninstalls, and
    # installs nowhere new.
    is_obsolete: bool = False
    # Whether every file of the device's entry is checked against its
    # publisher's digest; false shows the no digest chip.
    is_digest_checked: bool = True
    is_supported: bool = True
    # The line the uninstall dialog shows under its body. None for a module
    # the agent carries.
    uninstall_data: ModuleUninstallDataView | None = None
    # The modules the entry for the device's platform requires.
    requires: list[str] = Field(default_factory=list)
    # Who publishes the software.
    publisher: str = ""
    # What the hub asks of the module here: ``absent``, ``installed``,
    # ``stopped`` or ``running``; empty when it asks nothing.
    want: str = ""
    # Whether the hub holds a configuration for the module on this device;
    # the first Configure imports one from the machine where it holds none.
    is_configured: bool = False
    # Whether the module is of the account layer and enables no account.
    is_without_accounts: bool = False
    state: str = "unknown"
    is_active: bool = False
    # The version installed, as the machine reports it; empty before it does.
    version: str = ""
    # Why the state is what it is, when the agent said; the pages word it.
    code: str = ""
    params: dict = Field(default_factory=dict)
    details: dict = Field(default_factory=dict)
    # The person's copy the module cannot run beside; None when none.
    conflict: ModuleConflictView | None = None
    # The module's data on the device, each path the Uninstall dialog offers
    # to delete; empty for a module with none.
    data_paths: list[ModuleDataPathView] = Field(default_factory=list)
    # The module's last task as the machine reports it; None before its first.
    task: ChannelModuleTask | None = None
    # The step the module's kept failure failed at; None without one.
    step: ChannelModuleFailedStep | None = None
    # The hub's task with the lines of the module's last task, for the page
    # to follow; empty when the agent has opened no log for it.
    task_id: str = ""
    # Whether the agent's own package carries the module: Terminal, Remote
    # desktop and the SSH server, whose tabs are always on the page.
    is_carried: bool = False
    # Whether the machine page shows the module's tab.
    is_shown: bool = False


class DeviceServicesView(BaseModel):
    """One managed device's services, for the drawer's operable panels.

    The entries are the catalog the agent itself is served; the rows are
    what its last beat reported. Everything here the machine's own page
    also shows, and no credential is in any of it. Empty entries mean the
    device has not beaten since the panel started.
    """

    accounts: list[str] = Field(default_factory=list)
    entries: list[dict] = Field(default_factory=list)
    ai_targets: dict[str, bool] = Field(default_factory=dict)
    ai_states: dict = Field(default_factory=dict)
    # What a mount location is on that machine, and one it offers: a path
    # under the account's home, or the free drive letter Windows found.
    mount_location_shape: str = "path"
    mount_location_suggestion: str = ""
    mounts: list[dict] = Field(default_factory=list)
    # The machine's share at a glance: ``{"is_shared", "state", "port",
    # "account"}``, empty until it beats.
    rdp: dict = Field(default_factory=dict)


class PodmanMemoryNeedView(BaseModel):
    """The memory the machine's container modules need, beside the Podman
    machine's memory."""

    # The sum of their ``memory_mib``, in whole GiB rounded up.
    need_gib: int
    memory_gib: int


class DeviceModuleListView(BaseModel):
    """Every module a device could run, with its state.

    ``is_agent_online`` is what makes the list readable: every module's
    state comes from the agent, so with no agent answering they are all
    unknown, and a page that cannot say why draws them as "not installed"
    beside a remote desktop it can see running.
    """

    modules: list[DeviceModuleView] = Field(default_factory=list)
    is_agent_managed: bool = False
    is_agent_online: bool = False
    # Set on Windows and macOS while the container modules need more memory
    # than the Podman machine has; None otherwise.
    memory_need: PodmanMemoryNeedView | None = None


class DeviceModuleRequest(BaseModel):
    """A request naming one module on one device."""

    device_id: str
    module: str


class ModuleUninstallRequest(DeviceModuleRequest):
    """An uninstall, with the ids of the data paths it deletes; none keeps all."""

    delete: list[str] = Field(default_factory=list)


class ModuleCatalogEntryView(BaseModel):
    """One module of the catalog, in the Add module dialog."""

    name: str
    title: str
    category: str
    # Whether the machine's platform has an entry, and each module that
    # entry requires has one too.
    is_supported: bool = True
    # Whether the agent's package carries it, its card locked checked.
    is_carried: bool = False
    # Whether its tab is on the machine page.
    is_shown: bool = False
    state: str = "unknown"
    # The modules the entry for the machine's platform requires.
    requires: list[str] = Field(default_factory=list)
    # The capability chip's words, as the module's row names them.
    capabilities: list[str] = Field(default_factory=list)
    # Whether the module is no longer supported.
    is_obsolete: bool = False


class ModuleCatalogView(BaseModel):
    """Every module by the activity it serves, in the catalog's order."""

    categories: list[str] = Field(default_factory=list)
    modules: list[ModuleCatalogEntryView] = Field(default_factory=list)


class ModuleVersionEntryView(BaseModel):
    """One version a machine may choose."""

    version: str
    is_tested: bool = False
    # Newer than the tested one, so not what the hub's release ran.
    is_untested: bool = False
    # Older than the newest version the module has run at on a module whose
    # data moves forward only, so the module cannot go to it.
    is_older_than_run: bool = False


class ModuleVersionView(BaseModel):
    """One module's versions on one machine (module_install.md, "Module versions")."""

    # The version the machine reports installed.
    installed: str = ""
    # The machine's choice in modules.json; empty while it follows the tested.
    chosen: str = ""
    tested: str = ""
    newest: str = ""
    # True for an agent, builtin or system module, for a container module
    # whose manifest names no releases, and for a person's Podman.
    is_locked: bool = False
    versions: list[ModuleVersionEntryView] = Field(default_factory=list)
    # Whether the module's data moves forward only, so an older version
    # cannot read it.
    is_data_forward_only: bool = False
    # The newest version the module has run at on the machine; empty while
    # it has run at none the hub knows of.
    newest_run: str = ""
    # The switch of the module's automatic update: the stored one, else on
    # for a module of the catalog category ai_agent.
    is_auto_update: bool = False
    # When the feeds were last read; empty before the first time.
    read_at: str = ""


class ModuleVersionRequest(BaseModel):
    """A machine's choice of a module's version; empty follows the tested one."""

    device_id: str
    module: str
    version: str = ""


class ModuleAutoUpdateRequest(BaseModel):
    """A machine's switch of a module's automatic update."""

    device_id: str
    module: str
    is_auto_update: bool


class ModuleComponentsRequest(BaseModel):
    """A machine's choice of a module's components."""

    device_id: str
    module: str
    components: list[str]


class DeviceInstallTaskView(BaseModel):
    """One install on a device, as the drawer's install pane shows it."""

    task_id: str
    # The module installed or uninstalled; empty for the agent's own install.
    module: str = ""
    # The module's own title, so a failure is read beside the thing it was.
    title: str = ""
    is_finished: bool = False
    exit_code: int | None = None
    # What the task printed, so a person reads the vendor's own words
    # rather than only that something went wrong.
    output: str = ""
    started_at: str = ""
    finished_at: str = ""


class DeviceInstallOutputView(BaseModel):
    """Every install this device has run since the panel started, newest first."""

    tasks: list[DeviceInstallTaskView] = Field(default_factory=list)


class ModuleDeviceFields(BaseModel):
    """What every per-device module view carries beside its own fields."""

    device_id: str
    host: str = ""
    is_online: bool = False
    state: str = "unknown"
    code: str = ""
    params: dict = Field(default_factory=dict)
    # The module's last task as the machine reports it; None before its first.
    task: ChannelModuleTask | None = None


class AccountToolsView(BaseModel):
    """One account's last AI tools result, as the machine reported it."""

    # ``switched``, ``switched_back`` or ``failed``; empty before the
    # machine reported the account.
    state: str = ""
    code: str = ""
    params: dict = Field(default_factory=dict)


class AccountView(BaseModel):
    """One available account of a machine, as the machine page's form holds it."""

    account: str
    # Whether a Windows account's password is stored as a vault login.
    has_login: bool = False
    # The folder the account's share serves; empty is the account's home.
    share_path: str = ""
    # The shell its terminal and SSH server start; empty is its login shell.
    shell_path: str = ""
    # Its AI tools rows, ``{<key>: {is_enabled, <choices>}}``.
    tool_configs: dict = Field(default_factory=dict)
    # The account-layer modules that enable the account.
    modules: list[str] = Field(default_factory=list)
    ai_tools: AccountToolsView = Field(default_factory=AccountToolsView)


class SystemAccountView(BaseModel):
    """One account the machine reports, for the form's picker and defaults."""

    account: str
    home: str = ""
    shell: str = ""


class AccountListView(BaseModel):
    """A machine's available accounts, the machine's own, and the gateway."""

    device_id: str
    is_online: bool = False
    # The machine's default account; empty while it has none.
    default_account: str = ""
    accounts: list[AccountView] = Field(default_factory=list)
    # The Other apps rows the default account lists: Hermes WebUI, Ayakaleaf
    # and AstrBot while their modules are installed.
    other_apps: list[str] = Field(default_factory=list)
    system_accounts: list[SystemAccountView] = Field(default_factory=list)
    platform_os: str = ""
    # The names the gateway serves, for the model pickers.
    models: list[str] = Field(default_factory=list)
    is_gateway_serving: bool = False


class AccountCreate(BaseModel):
    """An available account being added or replaced.

    ``password`` is read on a Windows machine alone and stored as a vault
    login; empty on a replace keeps the login the account has.
    """

    device_id: str
    account: str = Field(min_length=1)
    password: str = ""
    share_path: str = ""
    shell_path: str = ""
    # The rows, a key the form does not send off.
    tool_configs: dict = Field(default_factory=dict)


class AccountRequest(BaseModel):
    """A request naming one account of one machine."""

    device_id: str
    account: str


class EnabledAccountRowView(BaseModel):
    """One available account as an account-layer module's tab lists it."""

    account: str
    is_enabled: bool = False
    # The port the agent took for the instance, as last reported; 0 before.
    port: int = 0
    is_running: bool = False
    code: str = ""
    params: dict = Field(default_factory=dict)
    # The Terminal module's and the SSH server's: the account row's shell.
    shell_path: str | None = None
    # The SSH server's: the account instance's host key as
    # ``SHA256:<base64>``, empty before the machine reports it.
    host_key_fingerprint: str | None = None
    # The file share's: the account row's share path and its SMB user.
    share_path: str | None = None
    user: str | None = None
    # A command line program's: the account's last AI tools result, and its
    # row of the program's tool.
    ai_tools: AccountToolsView | None = None
    is_ai_tools_enabled: bool | None = None


class EnabledAccountsView(ModuleDeviceFields):
    """One account-layer module on one device: its enabled accounts."""

    # The machine's default account, always enabled; empty while it has none.
    default_account: str = ""
    accounts: list[EnabledAccountRowView] = Field(default_factory=list)
    is_active: bool = False
    # The release the machine reports, where the module has one.
    version: str = ""
    # VS Code's: whether the person accepted the terms, and their address.
    is_terms_accepted: bool | None = None
    terms_url: str | None = None
    # Whether the machine installs the component that serves the module's
    # network app; false greys every account row.
    is_network_app_chosen: bool = True


class EnabledAccountsUpdate(BaseModel):
    """The enabled accounts being saved, in the order they were checked."""

    device_id: str
    accounts: list[str] = Field(default_factory=list)


class SambaSessionView(BaseModel):
    """One live connection to the server."""

    username: str
    hostname: str
    remote_address: str
    shares: list[str] = Field(default_factory=list)


class SambaDiskView(BaseModel):
    """How full one share's filesystem is."""

    share: str
    total_bytes: int
    free_bytes: int


class SambaStatusView(BaseModel):
    """What the server is doing right now."""

    is_active: bool
    sessions: list[SambaSessionView]
    disks: list[SambaDiskView]


class FolderShareView(BaseModel):
    """A named share at a folder, open to the accounts checked."""

    name: str
    path: str
    # The accounts checked for it, in the file share's order.
    accounts: list[str] = Field(default_factory=list)


class FolderShareListView(BaseModel):
    """A machine's folder shares and the accounts a folder share can name."""

    # In the order they were added.
    shares: list[FolderShareView] = Field(default_factory=list)
    # The file share's enabled accounts, in their order.
    accounts: list[str] = Field(default_factory=list)


class FolderShareUpdate(BaseModel):
    """A folder share being added, or replaced under its name."""

    device_id: str
    name: str
    path: str
    accounts: list[str] = Field(min_length=1)


class FolderShareRemove(BaseModel):
    """A folder share being removed."""

    device_id: str
    name: str


class GiteaSettingsView(BaseModel):
    """The Gitea tab: configuration plus what the box actually has."""

    listen_port: int
    root_url: str
    is_registration_enabled: bool
    is_installed: bool
    is_active: bool
    version: str
    has_admin: bool
    admin_usernames: list[str] = Field(default_factory=list)


class GiteaDeviceView(ModuleDeviceFields, GiteaSettingsView):
    """One device's git server: the configuration and what it actually has."""

    url: str = ""


class VscodeTermsUpdate(BaseModel):
    """The person's acceptance of Microsoft's terms for one machine."""

    device_id: str
    is_accepted: bool


class GiteaConfigUpdate(BaseModel):
    """The Access group being saved."""

    device_id: str
    listen_port: int
    root_url: str = ""
    is_registration_enabled: bool = False


class GiteaAdminCreate(BaseModel):
    """The first administrator, made from the panel because a Gitea with no
    accounts and registration off is a Gitea nobody can enter."""

    device_id: str
    username: str = Field(min_length=1, max_length=39)
    password: str = Field(min_length=1, max_length=128)
    email: str = Field(min_length=3, max_length=254)


class GiteaPasswordUpdate(BaseModel):
    """A new password for an administrator — the recovery door, since a
    forgotten admin password cannot be fixed from inside Gitea."""

    device_id: str
    username: str
    password: str = Field(min_length=1, max_length=128)


class PodmanServiceView(BaseModel):
    """The service type of one host port a container publishes."""

    port: int
    # auto, web or port.
    kind: str = "auto"
    # http or https, for web.
    scheme: str = "http"
    # tcp and udp, for port.
    protocols: list[str] = Field(default_factory=list)


class PodmanContainerView(BaseModel):
    """One declared container, as configured."""

    name: str
    image: str
    ports: list[str] = Field(default_factory=list)
    volumes: list[str] = Field(default_factory=list)
    environment: list[str] = Field(default_factory=list)
    command: str = ""
    is_autostart: bool = True
    # One per host port; a port with none is auto.
    services: list[PodmanServiceView] = Field(default_factory=list)


class PodmanHostBindingView(BaseModel):
    """One published host port of a container, as the machine reported it.

    ``address`` is empty for every address; ``detected`` is ``http``,
    ``https`` or ``tcp`` once the agent probed a running container's TCP
    port, and empty on UDP and before the probe.
    """

    address: str = ""
    port: int
    protocol: str = "tcp"
    detected: str = ""


class PodmanContainerStateView(BaseModel):
    """One container as podman sees it right now, whoever runs it."""

    name: str
    image: str
    status: str
    is_running: bool
    # hub for a container a module runs, declared for one the hub declares,
    # manual for one a person started by hand.
    source: str = "manual"
    # The module its label neutrino.module names; empty for any other.
    module: str = ""
    host_bindings: list[PodmanHostBindingView] = Field(default_factory=list)
    # image_pull_failed or container_start_failed {name, image} for a
    # container whose start systemd refused and which does not run.
    code: str = ""
    params: dict = Field(default_factory=dict)


class PodmanHubImageView(BaseModel):
    """A hub container's image: its digest and the references that serve it."""

    digest: str
    sources: list[str] = Field(default_factory=list)


class PodmanHubContainerView(BaseModel):
    """One container a container module runs, as the hub composes it."""

    module: str
    name: str
    image: PodmanHubImageView
    ports: list[str] = Field(default_factory=list)
    volumes: list[str] = Field(default_factory=list)


class PodmanMachineView(BaseModel):
    """The Run settings as stored: the resources of the default account's
    Podman machine, each 0 for Podman's default."""

    cpus: int = 0
    memory_gib: int = 0
    disk_gib: int = 0


class PodmanMachineStateView(BaseModel):
    """The Podman machine as the computer last reported it."""

    account: str = ""
    is_running: bool = False
    cpus: int = 0
    memory_gib: float = 0
    # The size of its disk now, the least a disk limit can be.
    disk_gib: float = 0
    # The memory a 0 in the Run settings gives on this computer.
    default_memory_gib: int = 0


class PodmanSettingsView(BaseModel):
    """The Containers tab: declarations beside what actually runs."""

    containers: list[PodmanContainerView]
    # The containers the machine's container modules run, read only.
    hub_containers: list[PodmanHubContainerView] = Field(default_factory=list)
    mirrors: list[str] = Field(default_factory=list)
    running: list[PodmanContainerStateView]
    is_installed: bool
    is_active: bool
    version: str
    # The Run settings on Windows and macOS; None on Linux and while the hub
    # holds none.
    machine: PodmanMachineView | None = None
    # The Podman machine as last reported; None until one is.
    machine_state: PodmanMachineStateView | None = None
    # Set on Windows and macOS while the container modules need more memory
    # than the Podman machine has; None otherwise.
    memory_need: PodmanMemoryNeedView | None = None


class PodmanNewMachineView(BaseModel):
    """The numbers a new Podman machine starts from, as the machine reports them."""

    cpus: int
    memory_gib: int
    # The default account's disk now, else the default.
    disk_gib: int
    # The default account's disk now; 0 while it has no machine.
    disk_gib_now: int
    # What the container modules need, the module being installed among them.
    need_gib: int


class PodmanDeviceView(ModuleDeviceFields, PodmanSettingsView):
    """One device's container engine: declarations beside what runs."""


class PodmanContainerListUpdate(BaseModel):
    """The declared-containers group being saved."""

    device_id: str
    containers: list[PodmanContainerView]


class PodmanMirrorListUpdate(BaseModel):
    """The registry-mirrors group being saved."""

    device_id: str
    mirrors: list[str]


class PodmanMachineUpdate(BaseModel):
    """The Run settings being saved: the limits of the default account's Podman machine."""

    device_id: str
    cpus: int = Field(default=0, ge=0)
    memory_gib: int = Field(default=0, ge=0)
    disk_gib: int = Field(default=0, ge=0)


class PodmanContainerRequest(BaseModel):
    """A request naming one container on one device."""

    device_id: str
    name: str


class PodmanTagListView(BaseModel):
    """Recent tags for one image, fetched from its registry best-effort."""

    tags: list[str] = Field(default_factory=list)


class OverlayRouteOverlapView(BaseModel):
    """One offered route that overlaps a network of the hub's or another
    virtual network's range."""

    route: str
    # The network it overlaps.
    network: str
    # The interface holding that network, or the virtual network's title.
    name: str


class OverlayRoutesView(BaseModel):
    """A virtual network's routes switch, and what the last read of its
    offered routes gave. The default route is never taken nor listed."""

    is_routes_accepted: bool = False
    # `off`, `accepted` (every offered route taken), `held` (none, while
    # one overlaps) or `unread` (the offered routes could not be read).
    state: Literal["off", "accepted", "held", "unread"] = "off"
    # The routes taken while `accepted`.
    accepted: list[str] = Field(default_factory=list)
    # Each offered route that overlaps, while `held`.
    overlaps: list[OverlayRouteOverlapView] = Field(default_factory=list)


class OverlayRoutesSetRequest(BaseModel):
    """The routes switch of one virtual network."""

    is_routes_accepted: bool


class EasyTierPeerView(BaseModel):
    """One node on the EasyTier network, as this box sees it."""

    hostname: str
    address: str
    link: str
    protocol: str
    latency_ms: float | None = None
    loss_ratio: float | None = None
    rx_bytes: int | None = None
    tx_bytes: int | None = None
    nat_type: str = ""
    version: str = ""
    is_connected: bool


class EasyTierNodeView(BaseModel):
    """This box on its own EasyTier network."""

    is_connected: bool
    address: str
    hostname: str
    nat_type: str = ""


class EasyTierSuggestedNetwork(BaseModel):
    """One network of this machine's own, offered for export."""

    cidr: str
    interface: str


class EasyTierInstanceView(BaseModel):
    """One network the engine runs, as it reports it; read-only."""

    instance_name: str = ""
    network_name: str = ""
    address: str = ""
    hostname: str = ""
    subnet_routes: list[str] = Field(default_factory=list)
    # Which of network_name, address and hostname came back empty.
    withheld: list[str] = Field(default_factory=list)


class EasyTierView(BaseModel):
    """The EasyTier sections of the Overlay page."""

    is_installed: bool
    is_active: bool
    version: str = ""
    # `manual` or `console`.
    mode: str = "manual"
    has_config_server: bool = False
    is_secure_mode: bool = False
    # What the engine reports it runs; filled in console mode.
    instances: list[EasyTierInstanceView] = Field(default_factory=list)
    network_name: str = ""
    is_secret_set: bool = False
    address: str = ""
    hostname: str = ""
    peers: list[str] = Field(default_factory=list)
    exported_networks: list[str] = Field(default_factory=list)
    suggested_networks: list[EasyTierSuggestedNetwork] = Field(default_factory=list)
    # What another machine puts after `-p` to reach this one, empty when this
    # box has no address a peer could dial.
    join_host: str = ""
    node: EasyTierNodeView | None = None
    live_peers: list[EasyTierPeerView] = Field(default_factory=list)
    routes: OverlayRoutesView = Field(default_factory=OverlayRoutesView)


class EasyTierSettingsRequest(BaseModel):
    """Every EasyTier setting the Overlay page applies at once."""

    # `manual` or `console`.
    mode: str
    # The console address with its token; empty keeps the stored one.
    config_server: str = Field(default="", max_length=512)
    is_secure_mode: bool = False
    network_name: str = Field(default="", max_length=64)
    # Empty keeps the secret already stored, so a form that never showed it
    # cannot blank it.
    network_secret: str = ""
    address: str = ""
    hostname: str = ""
    peers: list[str] = Field(default_factory=list)
    exported_networks: list[str] = Field(default_factory=list)


class EasyTierSuggestionView(BaseModel):
    """A network nothing has stored yet, for the form to start from."""

    network_name: str
    network_secret: str
    address: str


class EasyTierSecretSetRequest(BaseModel):
    """The network secret, replaced; empty forgets it."""

    network_secret: str = Field(max_length=512)


class EasyTierConfigServerSetRequest(BaseModel):
    """The console address with its token, replaced; empty forgets it."""

    config_server: str = Field(max_length=512)


class EasyTierSecretView(BaseModel):
    """The network secret, for the person who has to paste it elsewhere."""

    network_secret: str


class OverlayKindView(BaseModel):
    """One overlay engine this hub knows about, as its switch draws it."""

    key: str
    title: str
    is_enabled: bool
    is_integrated: bool
    is_supported: bool
    is_installed: bool
    is_active: bool
    # How many online clients reach the hub through this engine now.
    client_count: int = 0


class OverlayRouteConflictView(BaseModel):
    """A default route a running overlay installed, which the hub deleted.

    ``code`` is ``overlay_default_route_refused``, and ``params`` is
    ``{title, route}``.
    """

    code: str
    params: dict = Field(default_factory=dict)
    # Whether the hub took the route away; one it cannot is only reported.
    is_withdrawn: bool = False


class OverlayRangeOverlapView(BaseModel):
    """One network a virtual network's range overlaps: one of the hub's own,
    or another virtual network's range."""

    # The row's own range that overlaps.
    range: str
    # The network it overlaps.
    network: str
    # The interface holding that network, or the virtual network's title.
    name: str


class OverlayRangeView(BaseModel):
    """One running virtual network's range, compared with the hub's networks
    and every other virtual network's."""

    # netbird, easytier or tailscale.
    key: str
    # The product's own name, the same in every language.
    title: str
    # EasyTier's mode, manual or console; empty for the others.
    mode: Literal["manual", "console", ""] = ""
    # The network's range; for Tailscale, the address the device holds.
    ranges: list[str] = Field(default_factory=list)
    # `blocked` when it cannot start because its range overlaps one of the
    # hub's own networks.
    state: Literal["running", "blocked"] = "running"
    overlaps: list[OverlayRangeOverlapView] = Field(default_factory=list)


class OverlayChoiceView(BaseModel):
    """Which overlays this box runs, their ranges, and the default routes of
    theirs it deleted."""

    # Every way in this hub runs, the ones not added among them.
    kinds: list[OverlayKindView] = Field(default_factory=list)
    # The keys of the ways in the person added, in the order added.
    added: list[str] = Field(default_factory=list)
    route_conflicts: list[OverlayRouteConflictView] = Field(default_factory=list)
    # One row per virtual network switched on, in the order of `kinds`.
    ranges: list[OverlayRangeView] = Field(default_factory=list)


class OverlayKindAddRequest(BaseModel):
    """One way in to add to the Access page's list, or to take off it."""

    key: str = Field(max_length=64)


class OverlayEngineSwitch(BaseModel):
    """Whether one engine runs."""

    is_enabled: bool


class OverlayChoiceRequest(BaseModel):
    """The engines to turn on or off; an engine left out keeps what it has."""

    netbird: OverlayEngineSwitch | None = None
    easytier: OverlayEngineSwitch | None = None
    tailscale: OverlayEngineSwitch | None = None
    relay: OverlayEngineSwitch | None = None
    direct: OverlayEngineSwitch | None = None
    ddns: OverlayEngineSwitch | None = None
    sakurafrp: OverlayEngineSwitch | None = None
    openfrp: OverlayEngineSwitch | None = None
    chmlfrp: OverlayEngineSwitch | None = None
    frps: OverlayEngineSwitch | None = None
    cloudflare: OverlayEngineSwitch | None = None


class DirectView(BaseModel):
    """Direct: its settings and the addresses it gives clients."""

    is_enabled: bool
    public_host: str
    public_port: int
    # What Direct adds to ``urls`` while it is on: every enabled interface's
    # address that is not exposed, then the stated public address.
    urls: list[str] = Field(default_factory=list)
    # ``added``, ``exposed`` or ``none``: whether Direct adds an interface's
    # address, adds none because every one already answers, or finds none.
    interface_state: str


class DirectSetRequest(BaseModel):
    """Direct's public address, stored at once; an empty host states none."""

    public_host: str
    public_port: int


class DdnsView(BaseModel):
    """DDNS: its settings, the domains the credential lists, and where the
    records stand."""

    is_enabled: bool
    provider: Literal["cloudflare", "aliyun", "dnspod", "he"]
    # The domains the stored credential lists; empty without one or while
    # the provider refuses it the list.
    zones: list[str] = Field(default_factory=list)
    is_zone_list_refused: bool = False
    zone: str = ""
    # The name under the domain; ``@`` names the domain itself.
    subdomain: str = ""
    # Hurricane Electric's full name of the record; empty for the others.
    hostname: str = ""
    public_port: int
    is_ipv4_enabled: bool
    is_ipv6_enabled: bool
    # Aliyun's AccessKey ID or DNSPod's SecretId; empty for the others.
    key_id: str = ""
    has_secret: bool = False
    # The address DDNS adds to ``urls``; empty while not configured.
    url: str = ""
    state: str
    # The addresses the A and AAAA records hold, as the last update left them.
    ipv4: str = ""
    ipv6: str = ""
    # The last good update's time in ISO 8601; empty before the first.
    updated_at: str = ""
    last_error: str = ""


class DdnsSetRequest(BaseModel):
    """DDNS's settings; an empty ``secret`` keeps the stored one."""

    provider: Literal["cloudflare", "aliyun", "dnspod", "he"]
    zone: str = ""
    subdomain: str = ""
    # Hurricane Electric's full name of the record; unused for the others.
    hostname: str = ""
    public_port: int
    is_ipv4_enabled: bool
    is_ipv6_enabled: bool
    key_id: str = ""
    secret: str = ""


class DdnsSecretSetRequest(BaseModel):
    """A secret in place of the stored one; empty forgets the whole credential."""

    secret: str


class RelayView(BaseModel):
    """The relay: its settings and where it stands."""

    is_enabled: bool
    host: str
    ssh_port: int
    account: str
    key_id: str
    # The login whose password the relay logs in with; empty with a key.
    login_id: str = ""
    public_port: int
    # The address the relay adds to ``urls``; empty while not configured.
    url: str = ""
    state: str
    # The recorded host key as ``SHA256:<base64>``; empty when none is.
    host_key_fingerprint: str = ""
    last_error: str = ""
    # The last check's time in ISO 8601; empty before the first.
    checked_at: str = ""


class RelaySetRequest(BaseModel):
    """The relay's settings, stored at once.

    Exactly one of ``key_id`` and ``login_id`` names the credential, as the
    agent install's request names it.
    """

    host: str
    ssh_port: int
    account: str
    key_id: str | None = None
    login_id: str | None = None
    public_port: int


class FrpsView(BaseModel):
    """The own frp server: its settings and where it stands."""

    is_enabled: bool
    host: str
    server_port: int
    # Whether the server's token is kept in the vault.
    has_token: bool
    public_port: int
    is_tls_enabled: bool
    # The address the server adds to ``urls``; empty while not configured.
    url: str = ""
    state: str
    last_error: str = ""
    # The last check's time in ISO 8601; empty before the first.
    checked_at: str = ""


class FrpsSetRequest(BaseModel):
    """The own frp server's settings; an empty token keeps the stored one."""

    host: str
    server_port: int
    token: str = ""
    public_port: int
    is_tls_enabled: bool = False


class FrpsTokenSetRequest(BaseModel):
    """The own frp server's token; empty forgets the stored one."""

    token: str


class FrpView(BaseModel):
    """One frp vendor: the account, the picked tunnel and where it stands."""

    is_enabled: bool
    is_signed_in: bool
    tunnel_id: str = ""
    node_name: str = ""
    local_port: int = 0
    # The address the tunnel adds to ``urls``; empty while none is picked.
    url: str = ""
    state: str
    last_error: str = ""
    # The last check's time in ISO 8601; empty before the first.
    checked_at: str = ""
    # The vendor's console, where a tunnel is created.
    console_url: str


class CloudflareView(BaseModel):
    """Cloudflare Tunnel: the token, the hostname and where it stands."""

    is_enabled: bool
    has_token: bool
    # The zones the kept token can read; empty without a token or while
    # Cloudflare refuses it.
    zones: list[str] = Field(default_factory=list)
    zone: str = ""
    subdomain: str = ""
    # The tunnel the hub created; empty before it exists.
    tunnel_name: str = ""
    # The edge location of each connection cloudflared holds.
    connections: list[str] = Field(default_factory=list)
    # The ``cf://`` address the way in adds last to ``urls``.
    url: str = ""
    state: str
    last_error: str = ""


class CloudflareTokenSetRequest(BaseModel):
    """A token to check and keep; an empty one forgets the stored token and
    deletes the tunnel and its DNS record."""

    token: str


class CloudflareSetRequest(BaseModel):
    """The token and the hostname; an empty token keeps the stored one, and
    an empty zone and subdomain keep the hostname."""

    token: str = ""
    zone: str = ""
    subdomain: str = ""


class FrpLoginView(BaseModel):
    """A vendor's browser login: ``idle``, ``waiting``, ``timed_out`` or
    ``failed``, and the address the person confirms at while ``waiting``."""

    state: str
    authorization_url: str = ""


class FrpLoginVendorView(FrpView):
    """OpenFrp's and ChmlFrp's view: :class:`FrpView` with the login."""

    # Whether the vendor refused the stored sign-in.
    is_login_expired: bool = False
    login: FrpLoginView


class FrpTunnelView(BaseModel):
    """One listed tunnel of a frp account."""

    tunnel_id: str
    name: str
    node_name: str
    # ``mainland``, ``hk_mo_tw``, ``abroad`` or ``outside_mainland``.
    region: str
    # The TCP connect time from the hub to the node; null when none
    # finished in time.
    latency_ms: int | None = None
    is_picked: bool = False


class FrpTunnelListView(BaseModel):
    """The tunnels of a frp account the hub lists."""

    tunnels: list[FrpTunnelView] = Field(default_factory=list)


class FrpAccessKeySetRequest(BaseModel):
    """SakuraFrp's access key; empty forgets the stored one."""

    access_key: str


class FrpTunnelSetRequest(BaseModel):
    """The tunnel to pick, by the vendor's id."""

    tunnel_id: str


class TailscalePeerView(BaseModel):
    """One other machine on the tailnet, as the hub's daemon sees it."""

    fqdn: str
    address: str
    is_connected: bool
    # Whether the tunnel to it runs through a DERP relay.
    is_relayed: bool
    latency_ms: int | None = None
    rx_bytes: int | None = None
    tx_bytes: int | None = None
    # Seconds since the tunnel to this peer last shook hands.
    last_handshake_s: int | None = None


class TailscaleView(BaseModel):
    """The hub on the tailnet, as a device tagged by its OAuth client."""

    is_installed: bool
    version: str
    # One of the Tailscale states, network.md "Tailscale".
    state: Literal[
        "disabled",
        "not_configured",
        "vault_locked",
        "connecting",
        "connected",
        "oauth_refused",
        "tag_refused",
        "unreachable",
    ]
    client_id: str
    has_client_secret: bool
    tag: str
    fqdn: str
    address: str
    last_error: str
    peers: list[TailscalePeerView] = Field(default_factory=list)
    # The networks the hub offers as routes on the tailnet.
    lan_subnets: list[str] = Field(default_factory=list)
    routes: OverlayRoutesView = Field(default_factory=OverlayRoutesView)


class TailscaleOAuthSetRequest(BaseModel):
    """The OAuth client; an empty secret keeps the stored one."""

    client_id: str = Field(max_length=128)
    client_secret: str = Field(default="", max_length=256)
    tag: str = Field(max_length=64)


class TailscaleSecretSetRequest(BaseModel):
    """A secret in place of the stored one; empty forgets it."""

    client_secret: str = Field(default="", max_length=256)


class NetbirdPeerView(BaseModel):
    """One other machine on the overlay, as this box sees it."""

    fqdn: str
    netbird_ip: str
    is_connected: bool
    connection_type: str
    latency_ms: int | None = None
    rx_bytes: int | None = None
    tx_bytes: int | None = None
    # Seconds since the tunnel to this peer last shook hands, which is how
    # long ago it was certainly there.
    last_handshake_s: int | None = None


class NetbirdView(BaseModel):
    """The NetBird tab: enrollment, the overlay, and the peers on it."""

    is_installed: bool
    is_active: bool
    version: str
    daemon_status: str
    is_enrolled: bool
    is_management_connected: bool
    management_url: str
    netbird_ip: str
    fqdn: str
    peers: list[NetbirdPeerView] = Field(default_factory=list)
    # The LAN networks this gateway serves, for the routes guidance: the
    # subnet route on the management plane should name exactly these.
    lan_subnets: list[str] = Field(default_factory=list)
    # Whether a setup key is kept for the clients admitted to the overlay.
    has_setup_key: bool = False
    routes: OverlayRoutesView = Field(default_factory=OverlayRoutesView)


class NetbirdJoinRequest(BaseModel):
    """An enrollment; the key is kept sealed once the join succeeds."""

    setup_key: str = Field(min_length=8, max_length=128)
    management_url: str = ""


class NetbirdSetupKeyRequest(BaseModel):
    """A setup key to keep in place of the kept one; empty forgets it."""

    setup_key: str = Field(default="", max_length=128)


# --- CloudCLI: one instance per account on a device ---


class RemoteDesktopShareView(BaseModel):
    """What the machine last said about sharing its desktop."""

    # Whether the machine is sharing its desktop right now.
    is_shared: bool = False
    # Whose desktop it is, as the machine named it; empty while nothing is
    # shared.
    account: str = ""
    # The port a direct connection lands on; 0 while nothing is shared.
    port: int = 0
    # What somebody must do at that machine before a peer is shown its
    # desktop, as a typed code the panel words; empty when nothing stands in
    # the way.
    attention: str = ""
    # How many viewers the machine has right now.
    connected_count: int = 0
    # Whether this machine's agent package carries the remote desktop host.
    is_available: bool = True


class RemoteDesktopDeviceView(ModuleDeviceFields):
    """One device's Remote desktop module: the switch, where it stands, and
    the share as the machine last declared it."""

    # Whether the desktop is to be shared.
    is_enabled: bool = False
    # The machine's ``linux``, ``windows`` or ``darwin``; empty before it
    # reported one.
    platform_os: str = ""
    rdp: RemoteDesktopShareView = Field(default_factory=RemoteDesktopShareView)


class RemoteDesktopConfigUpdate(BaseModel):
    """The Remote desktop switch being saved."""

    device_id: str
    is_enabled: bool


class HermesWebuiDeviceView(ModuleDeviceFields):
    """One device's Hermes WebUI: the forwarder's port and where the module stands."""

    # The forwarder's port as the machine reports it; 0 before it does.
    port: int = 0
    # The version the machine reports; empty before it reports one.
    version: str = ""
    # What the machine last reported: ``{version, port}``.
    details: dict = Field(default_factory=dict)


class AstrbotDeviceView(ModuleDeviceFields):
    """One device's AstrBot: the forwarder's port and where the module stands."""

    # The forwarder's port as the machine reports it; 0 before it does.
    port: int = 0
    # The version the machine reports; empty before it reports one.
    version: str = ""
    # What the machine last reported: ``{version, port}``.
    details: dict = Field(default_factory=dict)


class OllamaModelView(BaseModel):
    """One model a machine's Ollama holds, from ``/api/tags`` and ``/api/ps``."""

    name: str
    parameter_size: str = ""
    quantization: str = ""
    size_bytes: int = 0
    # When the model last changed, as Ollama names it.
    modified_at: str = ""
    # Whether the model is in memory now, whether the hub is loading it,
    # and how much of it is in memory, all of it and the part on a GPU.
    is_loaded: bool = False
    is_loading: bool = False
    memory_bytes: int = 0
    vram_bytes: int = 0
    # The tokens a model in memory holds, as ``/api/ps`` names it; 0 for one
    # not in memory.
    context_length: int = 0


class OllamaPullView(BaseModel):
    """One pull in a machine's queue."""

    name: str
    # ``running``, ``queued`` or ``failed``.
    state: str
    completed_bytes: int = 0
    total_bytes: int = 0
    # The bytes per second of the last few seconds.
    speed_bytes: int = 0
    code: str = ""
    params: dict = Field(default_factory=dict)


class OllamaGpuSetting(BaseModel):
    """One GPU of a machine's report in the Ollama settings, and whether the server uses it."""

    vendor: str
    is_used: StrictBool


class OllamaSettingsUpdate(BaseModel):
    """The Ollama module's settings on one device."""

    device_id: str
    # How long a model a request loaded stays in memory after its last
    # request, as ``OLLAMA_KEEP_ALIVE`` spells it; ``-1`` is never.
    keep_alive: Literal["5m", "30m", "1h", "4h", "-1"]
    # The most tokens each request holds, from 4096 to 262144.
    context_length: StrictInt
    # How many requests a loaded model answers at once.
    answers: Literal[1, 2, 4]
    # The machine's GPUs in its report's order; null for every GPU.
    gpus: list[OllamaGpuSetting] | None = None


class OllamaResourcesView(BaseModel):
    """What a machine has for its models, from its last report."""

    gpus: list[DeviceGpuView] = Field(default_factory=list)
    # The machine's memory in use and in all; null while the report lacks it.
    memory_used_mb: int | None = None
    memory_total_mb: int | None = None


class OllamaDeviceView(ModuleDeviceFields):
    """One device's Ollama: where the module stands, its settings, its models and its pulls."""

    # The version the machine reports; empty before it reports one.
    version: str = ""
    # What the machine last reported: ``{is_running, port, version}``.
    details: dict = Field(default_factory=dict)
    # Whether the server answers, as the machine reports it.
    is_running: bool = False
    # The stored settings: ``30m``, 65536 tokens, one answer at once and
    # every GPU while none are stored.
    keep_alive: str = "30m"
    context_length: int = 65536
    answers: int = 1
    gpus: list[OllamaGpuSetting] | None = None
    resources: OllamaResourcesView = Field(default_factory=OllamaResourcesView)
    # The models, read through the hub's forward while the server answers.
    models: list[OllamaModelView] = Field(default_factory=list)
    total_bytes: int = 0
    # The machine's pulls, the running one first.
    pulls: list[OllamaPullView] = Field(default_factory=list)


class OllamaModelRequest(BaseModel):
    """One model named on one device."""

    device_id: str
    name: str


class ComfyuiResourcesView(BaseModel):
    """What a machine has for ComfyUI, from its last report."""

    gpus: list[DeviceGpuView] = Field(default_factory=list)


class ComfyuiSettingsUpdate(BaseModel):
    """The ComfyUI module's settings on one device."""

    device_id: str
    # The PyTorch build the venv's lock holds; empty on a Mac.
    torch_build: Literal["nvidia", "amd", "intel", "cpu", ""]
    # How long a loaded model stays in memory with no job; ``-1`` is never.
    idle_unload: Literal["5m", "30m", "1h", "4h", "-1"]


class ComfyuiDeviceView(ModuleDeviceFields):
    """One device's ComfyUI: where the module stands, its settings and the forwarder's port."""

    # The version the machine reports; empty before it reports one.
    version: str = ""
    # What the machine last reported: ``{is_running, port, version}``.
    details: dict = Field(default_factory=dict)
    # The forwarder's port as the machine reports it; 0 before it does.
    port: int = 0
    # The stored build, ``cpu`` while none is stored, empty on a Mac; the
    # builds the machine's entry has a lock of, in the page's order.
    torch_build: str = ""
    torch_builds: list[str] = Field(default_factory=list)
    # The stored idle unload time, ``30m`` while none is stored.
    idle_unload: str = "30m"
    resources: ComfyuiResourcesView = Field(default_factory=ComfyuiResourcesView)
    # The shared models folder on the machine's system.
    models_dir: str = ""


class AyakaleafDeviceView(ModuleDeviceFields):
    """One device's Ayakaleaf: the forwarder's port and where the module stands."""

    # The forwarder's port as the machine reports it; 0 before it does.
    port: int = 0
    # The version the machine reports; empty before it reports one.
    version: str = ""
    # What the machine last reported: ``{version, port, guests}``.
    details: dict = Field(default_factory=dict)
