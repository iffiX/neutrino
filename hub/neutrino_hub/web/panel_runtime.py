"""Shared runtime objects the panel's routes work through.

One instance is built at startup and reached from every route. It owns the live
things (session store, running jobs, the agents' sockets) and knows how to
re-render and apply the configuration, so no route shells out to systemd or nft
by itself.
"""

import asyncio
import functools
import logging
import subprocess
import threading

from neutrino_hub import edition
from neutrino_hub.modules.router.dnsmasq_renderer import RouterDnsmasqRenderer
from neutrino_hub.modules.router.routes import (
    install_dnsmasq,
    read_network_resolvers,
    record_network_resolvers,
    rendered_network_resolvers,
)
from neutrino_hub.modules.router.connections import RouterConnectionSet
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.modules.router.link_status import RouterLinkStatus
from neutrino_hub.modules.firewall.ops import (
    is_firewalld_moved,
    is_network_set_moved,
)
from neutrino_hub.modules.router.controller import (
    RouterStateController,
    change_codes,
    failure_codes,
    engine_cgroups,
    failure_text,
    read_proxy_routing,
    rendered_engine_cgroups,
    rendered_overlay_devices,
    router_lock,
)
from neutrino_hub.modules.channel.port_guard import ChannelPortGuard
from neutrino_hub.modules.channel.tickets import ChannelTicketRegistry
from neutrino_hub.modules.cliproxyapi.ops import CliproxyApiServedModelCache
from neutrino_hub.modules.cliproxyapi.model_catalog import read_model_catalog
from neutrino_hub.modules.cliproxyapi.ops import read_engines, serving_engines
from neutrino_hub.modules.ai.constants import AI_CONTEXT_ORIGIN_ACCOUNT
from neutrino_hub.modules.ai.context_lengths import (
    AiContextLengthResolver,
    is_context_length_input,
    load_known_models,
    read_set_lengths,
)
from neutrino_hub.modules.ai.exchange_rate import (
    read_exchange_rate,
    refresh_exchange_rate,
)
from neutrino_hub.modules.ai.model_prices import (
    AiPriceTable,
    default_price,
    is_media_model,
    prices_in_force,
    read_set_prices,
    refresh_model_prices,
    source_price,
    source_price_provider,
)
from neutrino_hub.modules.ai.vendors import load_vendors, vendor_endpoints
from neutrino_hub.modules.ai.registry import AiProviderRegistry
from neutrino_hub.modules.ai_test.runner import AiTestRunner
from neutrino_hub.modules.devices.auto_update import auto_update_device
from neutrino_hub.modules.devices.catalog import DeviceCatalogCache
from neutrino_hub.modules.clients.ai_keys import apply_keys, gateway_models
from neutrino_hub.modules.devices.desired_state import (
    DesiredStateStore,
    machine_apps,
)
from neutrino_hub.modules.devices.engine_providers import (
    EngineProviderTable,
    pool_machines,
)
from neutrino_hub.modules.devices.constants import (
    DEVICE_OLLAMA_KEPT_MODELS_KEY,
    DEVICE_OLLAMA_MODULE,
)
from neutrino_hub.modules.devices.module_table import engine_module_names
from neutrino_hub.modules.devices.module_releases import (
    ModuleReleaseStore,
    reported_newest_run,
)
from neutrino_hub.modules.devices.retry_marks import DeviceRetryMarks
from neutrino_hub.modules.services.apps import app_slugs, machine_slugs
from neutrino_hub.modules.services.constants import SERVICES_MACHINE_SLUG_FALLBACK
from neutrino_hub.modules.devices.ollama_kept_models import OllamaKeptModelController
from neutrino_hub.modules.devices.ollama_models import OllamaPullQueue
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.system.machine import machine_id
from neutrino_hub.modules.overlay.constants import OVERLAY_ENGINES
from neutrino_hub.modules.overlay.routes_config import read_routes
from neutrino_hub.modules.overlay.ops import (
    OverlayCheck,
    OverlayRoutesKeeper,
    OverlaySwitcher,
    overlay_devices,
    overlay_parts,
    recorded_engine_devices,
)
from neutrino_hub.modules.cloudflare.config import CloudflareConfig, read_cloudflare
from neutrino_hub.modules.cloudflare.ops import CloudflareApplier, CloudflareStatus
from neutrino_hub.modules.ddns.ops import DdnsUpdater, plain_fetch_text
from neutrino_hub.modules.frp.config import read_way
from neutrino_hub.modules.frp.constants import FRP_OPENFRP, FRP_WAYS
from neutrino_hub.modules.frp.ops import (
    ChmlFrpLogin,
    FrpApplier,
    FrpMonitor,
    OpenFrpLogin,
)
from neutrino_hub.modules.overlay.peer_latency import OverlayPeerLatencies
from neutrino_hub.modules.overlay.relay_config import read_relay
from neutrino_hub.modules.overlay.relay_ops import (
    OverlayRelayApplier,
    OverlayRelayMonitor,
)
from neutrino_hub.modules.router.link_status import (
    device_addresses,
    device_ipv6_addresses,
)
from neutrino_hub.modules.router.traffic_history import RouterTrafficHistory
from neutrino_hub.modules.services.probe import DeclaredServiceProbe
from neutrino_hub.modules.services.device_shares import DeviceShareRegistry
from neutrino_hub.modules.overlay.route_check import overlay_address
from neutrino_hub.modules.services.host_scope import HostScope, served_scopes
from neutrino_hub.modules.services.published import PublishedServiceCache
from neutrino_hub.system.interface_traffic import traffic_interface
from neutrino_hub.system.listening_ports import ListeningPortReader
from neutrino_hub.web.constants import (
    WEB_DEFAULT_AGENT_LISTEN_PORT,
    WEB_EVENT_AI_USAGE,
    WEB_EVENT_CLIENTS,
    WEB_EVENT_CONFIG,
    WEB_EVENT_DEVICES,
    WEB_EVENT_NODES,
    WEB_EVENT_SERVICES,
    WEB_EVENT_TASK,
    WEB_PROXY_SCOPE_HUB,
    WEB_PROXY_SCOPE_JOINER,
    WEB_PROXY_SCOPE_LAN,
    WEB_PROXY_SCOPE_OFF,
    WEB_PROXY_SCOPE_UNUSED,
)
from neutrino_hub.platforms.detect import is_linux, process_controller
from neutrino_hub.utils.constants import UTILS_GENERATED_DIR
from neutrino_hub.utils.json_file import (
    CONFIG_WRITE_LOCK,
    read_config,
    set_config_write_hook,
    write_config,
)
from neutrino_hub.utils.source_fetch import DownloadProgress
from neutrino_hub.utils.subprocess_run import command_failure_text
from neutrino_hub.web.auth import PanelTokenStore, SessionStore, session_secret
from neutrino_hub.web import channel_state
from neutrino_hub.web.address_sampler import PanelAddressSampler
from neutrino_hub.web.channel_addresses import channel_urls, own_agent_urls
from neutrino_hub.web.events import PanelEventBus
from neutrino_hub.web.link_sampler import PanelLinkSampler
from neutrino_hub.web.enrollment_sweep import PanelEnrollmentSweeper
from neutrino_hub.web.daily_read_sampler import PanelDailyReadSampler
from neutrino_hub.web.model_catalog_sampler import PanelModelCatalogSampler
from neutrino_hub.web.module_making import ModuleMaking
from neutrino_hub.web.release_sampler import PanelReleaseSampler
from neutrino_hub.web.web_share_access import (
    PanelWebShareSweeper,
    WebShareGuestSessions,
)
from neutrino_hub.modules.channel.hub_forwards import HubForwardTable
from neutrino_hub.web.app_forwards import AppForwardTable
from neutrino_hub.web.panel_tls import served_context
from neutrino_hub.modules.channel.local_channel import (
    LocalChannelClient,
    open_local_connection,
)
from neutrino_hub.modules.transport.ops import (
    TransportApplier,
    control_socket_address,
    transport_process_id,
    transport_secret,
)
from neutrino_hub.web.shell_bridge import device_name
from neutrino_hub.web.identity import hub_name
from neutrino_hub.modules.devices.agent_module_cache import AgentModuleCache
from neutrino_hub.modules.devices.agent_package import AgentPackageCache
from neutrino_hub.exceptions import (
    AgentOfflineError,
    NetworkApplyError,
    StreamRefusedError,
)
from neutrino_hub.modules.channel.constants import (
    CHANNEL_CODE_BINDING_UNKNOWN,
    CHANNEL_ROLE_AGENT,
    CHANNEL_ROLE_CLIENT,
)
from neutrino_hub.modules.channel.sessions import ChannelSessionRegistry
from neutrino_hub.web.shell_bridge import ShellSessionLedger
from neutrino_hub.web.task_stream import TaskStreamRegistry

from neutrino_hub.modules.router.constants import ROUTER_NFT_PATH

LOGGER = logging.getLogger(__name__)


class PanelRuntime:
    """Everything the routes share, plus the render-and-apply pipeline."""

    def __init__(self):
        settings = read_config("web/settings.json")
        self.settings = settings
        self.session_secret = session_secret()
        self.sessions = SessionStore(
            password_hash=settings.get("admin_password_hash", ""),
            session_ttl_hours=settings.get("session_ttl_hours", 168),
        )
        # The sign-in tokens minted for clients that hold the panel permission.
        self.panel_tokens = PanelTokenStore()
        # The one channel the panel hears about everything on. Built first,
        # since what follows publishes through it.
        self.events = PanelEventBus()
        self.tasks = TaskStreamRegistry(on_change=self._publish_task)
        # The numbers of the hub's own package download, None before the first.
        self.hub_download: "DownloadProgress | None" = None
        # Ends the hub's own staging once set, None when none can be ended.
        self.hub_staging_stop: "threading.Event | None" = None
        self.services = process_controller()
        self.listening_ports = ListeningPortReader()
        # The proxy's part, from the edition table: its stats client, its
        # probe, every node's measurement window, and the one thing that
        # measures them and pins the exit. Built here and started by the
        # application; a CLI run builds a runtime and never wants the
        # thread. None in a tree without the proxy, and so are the four
        # names the proxy's own routes reach them by.
        part = edition.hook("panel_proxy")
        self.proxy = (
            None
            if part is None
            else part(
                on_change=self._publish_nodes,
                on_out_of_sync=self._mark_config_dirty,
            )
        )
        self.stats = self.proxy.stats if self.proxy is not None else None
        self.node_probe = self.proxy.node_probe if self.proxy is not None else None
        self.node_health = self.proxy.node_health if self.proxy is not None else None
        self.exit_controller = (
            self.proxy.exit_controller if self.proxy is not None else None
        )
        self.declared_probe = DeclaredServiceProbe()
        self.served_models = CliproxyApiServedModelCache()
        # What each managed machine last said about sharing its desktop.
        # Runtime only: a share is the machine's own word, refreshed every
        # beat, and a hub restart simply waits for the next one.
        self.device_shares = DeviceShareRegistry()
        # Every managed machine's live session on the transport.
        self.agent_sessions = ChannelSessionRegistry(CHANNEL_ROLE_AGENT)
        self.agent_sessions.on_presence_change = self._publish_devices
        # The agents' replies to the persist and stop_session frames the hub
        # relayed, by the request it sent. Imported here: the handler reads
        # the routes' helpers, which read this module for the runtime's type.
        from neutrino_hub.web.channel_serve import ChannelControlHandler
        from neutrino_hub.web.channel_shell import SessionReplyBook

        self.channel_replies = SessionReplyBook()
        # The owner and the sharing of each terminal session as the hub
        # stamped and relayed them, ahead of the machines' reports.
        self.shell_ledger = ShellSessionLedger()
        # Every client program's live session, keyed by client id.
        self.client_sessions = ChannelSessionRegistry(CHANNEL_ROLE_CLIENT)
        self.client_sessions.on_presence_change = self._publish_clients
        # Every App share visitor's live session, by the transport's id.
        self.web_share_guests = WebShareGuestSessions()
        # The local channel to the transport, which holds every session and
        # asks here before it admits a peer or opens a stream. The serving
        # loop runs it; a CLI run builds a runtime and never dials.
        self.channel = LocalChannelClient(
            address=control_socket_address,
            secret_of=transport_secret,
            connect=functools.partial(
                open_local_connection, server_pid_of=transport_process_id
            ),
            handler=ChannelControlHandler(self),
        )
        # The forwards of the hub's transport on its loopback, each to a
        # port a machine publishes. The gateway's providers generated from the
        # machines' engines reach each engine through one, every machine's
        # Ollama pulls reach Ollama's API, and the models a person loaded are
        # loaded again through it.
        self.hub_forwards = HubForwardTable(channel=self.channel)
        # The listeners the Services page's Open starts, each in front of
        # one web entry, on the loopback.
        self.app_forwards = AppForwardTable(
            hub_forwards=self.hub_forwards,
            tls_context_of=served_context,
        )
        self.engine_providers = EngineProviderTable(on_change=self._engines_changed)
        # The context lengths last handed on, None until the first
        # computation; and the reads of the gateway's catalog they come from.
        self._context_lengths: "tuple | None" = None
        self._context_lock = threading.Lock()
        self.model_catalog = PanelModelCatalogSampler(
            on_change=self.note_context_lengths
        )
        # The one test of a model on one of its sources.
        self.ai_tests = AiTestRunner()
        # The daily reads of the models.dev price list and the exchange rate.
        self.model_prices = PanelDailyReadSampler(
            name="model_prices", refresh=refresh_model_prices, held=prices_in_force
        )
        self.exchange_rate = PanelDailyReadSampler(
            name="exchange_rate",
            refresh=refresh_exchange_rate,
            held=read_exchange_rate,
        )
        self.ollama_pulls = OllamaPullQueue(address_of=self.ollama_address)
        self.ollama_kept = OllamaKeptModelController(kept_of=self._ollama_kept_models)
        # The scope each client's socket arrived from, settled at its hello;
        # its list and its gateway URL are resolved for it.
        self.client_scope: dict[str, HostScope] = {}
        # Where each device is, keyed by id: the address its socket leaves
        # by, or the peer address when the report names none, refreshed
        # every report.
        self.device_address: dict[str, str] = {}
        # The interfaces each agent last reported, keyed by device id:
        # ``[{"name", "mac", "addresses"}]``.
        self.device_interfaces: dict[str, list] = {}
        # What each device should host, one directory per device under
        # config/, composed into the state its agent applies.
        self.desired_states = DesiredStateStore()
        # The publishers' feeds as last read: the versions a machine may
        # choose for each module.
        self.module_releases = ModuleReleaseStore()
        self.published_services = PublishedServiceCache(
            declared_probe=self.declared_probe,
            served_models=self.served_models,
            units=self.services,
            device_shares=self.device_shares,
            agent_sessions=self.agent_sessions,
            device_addresses=self.device_address,
            device_interfaces=self.device_interfaces,
            desired_states=self.desired_states,
            device_names=self.device_names,
            hub_name=hub_name,
            on_fingerprint_change=self._services_changed,
            context_lengths_of=self.context_lengths,
            hour_cache_models_of=self.hour_cache_models,
        )
        self.device_catalog = DeviceCatalogCache(services=self.published_services)
        # The hub's own agent packages, seeded by its package and topped up
        # from the release for a platform it was not built for.
        self.agent_packages = AgentPackageCache()
        # The bytes a module's ``package`` stream serves, fetched once and
        # kept; the agent installs them by the recipe its state carries.
        self.agent_modules = AgentModuleCache(
            named_modules=self.desired_states.named_modules,
            named_versions=self.named_versions,
            releases=self.module_releases,
        )
        # The made files of a chosen version, made ahead of the machine's
        # install.
        self.module_making = ModuleMaking(runtime=self)
        self.is_config_dirty = False
        # Latest agent metrics, keyed by device id. Runtime only: these are
        # stale the moment the panel restarts, so they are never written to
        # config/.
        self.device_metrics: dict[str, dict] = {}
        # Latest per-module reconcile state an agent reported, keyed by
        # device id. Runtime only, for the same reason as the metrics.
        self.device_modules: dict[str, dict] = {}
        # The round trip the hub measured to each relayed overlay peer.
        self.peer_latencies = OverlayPeerLatencies()
        # The platform tuple an agent last reported, keyed by device id, so
        # the panel can show only the modules that platform can install. It
        # starts from what the device list kept, so a hub that starts again
        # knows every machine before its agent reports.
        self.device_platform: dict[str, dict] = {
            device.id: dict(device.platform)
            for device in DeviceRegistry().all_stored()
            if device.platform
        }
        # The hostname each agent last reported, keyed by device id. Runtime
        # only, like the metrics.
        self.device_hostname: dict[str, str] = {}
        # The human accounts each agent last reported, keyed by device id,
        # and each one's home and login shell.
        self.device_accounts: dict[str, list] = {}
        self.device_account_details: dict[str, dict] = {}
        # The scope each device's socket arrived from, settled at its hello;
        # the drawer's services view resolves the list for it.
        self.device_scope: dict[str, HostScope] = {}
        # The most recent error each agent reported, keyed by device id:
        # ``{"code", "params"}``.
        self.device_last_error: dict[str, dict] = {}
        # The open enrolment tickets, read back from the state root.
        self.enrollments = ChannelTicketRegistry()
        # The failed admissions on the agent port, which pause join.
        self.channel_port = ChannelPortGuard()
        # Where the relay stands: its process and the probe of its public
        # address. The application starts it; a CLI run never wants it.
        self.relay_monitor = OverlayRelayMonitor(controller=self.services)
        # Where each frp way in stands: its frpc and the probe of its public
        # address. The application starts them; a CLI run never wants them.
        self.frp_monitors = {
            way: FrpMonitor(vendor=way, controller=self.services) for way in FRP_WAYS
        }
        # Where Cloudflare Tunnel stands, and the zones its token listed since
        # the hub started: None before any listing.
        self.cloudflare_status = CloudflareStatus(controller=self.services)
        self.cloudflare_zones: "list | None" = None
        # DDNS's records at the person's DNS host, kept on the hub's public
        # addresses. The application starts it; a CLI run never wants it.
        self.ddns_updater = DdnsUpdater(
            fetch_text=self.fetch_direct_text, network_of=self.network
        )
        # OpenFrp's browser login, one at a time; a login that stores an
        # Authorization runs the converge step.
        self.openfrp_login = OpenFrpLogin(on_signed_in=self._converge_quietly)
        # ChmlFrp's sign-in through QZhua Account, one login at a time, and the
        # access token it keeps; a login that stores a refresh token runs the
        # converge step.
        self.chmlfrp_login = ChmlFrpLogin(on_signed_in=self._converge_quietly)
        # A cable, a lease or a radio moving is a change nothing writes, so
        # it is sampled. The application starts it; a CLI run builds a runtime
        # and never wants the thread.
        self.link_sampler = PanelLinkSampler(runtime=self)
        self.release_sampler = PanelReleaseSampler(
            store=self.module_releases, on_read=self.auto_update_online
        )
        # A client row whose link expired unused is removed by a sweep.
        self.enrollment_sweeper = PanelEnrollmentSweeper(events=self.events)
        # An App share ends at its expiry by a sweep.
        self.web_share_sweeper = PanelWebShareSweeper(runtime=self)
        # The channel's own address set moves the same way, and every peer
        # holds a copy; sampled, and pushed to both roles when it moved.
        self.address_sampler = PanelAddressSampler(runtime=self)
        # The Dashboard's traffic history, counted once a second and written
        # every 5 minutes. The application starts it and writes it at a stop.
        self.traffic_history = RouterTrafficHistory(
            drawn_interface=self._traffic_interface
        )
        # What the last pass over the running virtual networks found: their
        # ranges, what each routes switch gave, and the default routes
        # deleted. Runtime only: the next pass reads everything again.
        self.overlay_check = OverlayCheck()
        self._overlay_keeper = OverlayRoutesKeeper()
        # What the nodes panel last drew, so a cycle reading the same numbers
        # tells nobody. One place, since a collector lives per open socket.
        self._node_readings: dict = {}
        self._apply_lock = asyncio.Lock()
        set_config_write_hook(self._publish_config_write)

    def fetch_direct_text(self, url: str, *, limit_bytes: int) -> str:
        """Fetch one URL's body past the proxy's exit.

        Args:
            url: The URL.
            limit_bytes: The most of the answer read.

        Returns:
            The body.

        Raises:
            ConnectionError: If nothing answers or the answer is an error.
        """
        if self.proxy is not None:
            return self.proxy.node_probe.fetch_text(url, limit_bytes=limit_bytes)
        return plain_fetch_text(url, limit_bytes=limit_bytes)

    def network(self) -> RouterNetworkConfig:
        """Read the current router configuration.

        Returns:
            Parsed ``config/router/network.json``, with the pre-roles shape
            migrated on the way through, carrying the overlay devices the
            loaded ruleset was rendered for.
        """
        return RouterNetworkConfig.from_dict(
            read_config("router/network.json")
        ).with_overlay_devices(rendered_overlay_devices())

    def follow_overlay_devices(self) -> bool:
        """Converge again when an overlay's device or engine cgroup moved.

        On macOS and Windows a change of the networks the box's devices
        hold, which the system firewall was last written for, converges too;
        on Linux, firewalld's runtime holding other rules of the hub's than
        the last pass wrote.

        Returns:
            True when the devices, the engine cgroups, the networks or the
            firewalld rules found now differ from the ones the last pass
            used and a converge ran; False on a box not set up.
        """
        try:
            network = RouterNetworkConfig.from_dict(read_config("router/network.json"))
            routing = read_proxy_routing()
        except (FileNotFoundError, ValueError):
            return False
        found = overlay_devices(network)
        cgroups = engine_cgroups(routing) if is_linux() else {}
        is_moved = is_firewalld_moved() if is_linux() else is_network_set_moved()
        if (
            found == rendered_overlay_devices()
            and cgroups == rendered_engine_cgroups()
            and not is_moved
        ):
            return False
        LOGGER.info("overlay devices moved: %s; engine cgroups: %s", found, cgroups)
        try:
            self.converge_network_blocking()
        except (
            TimeoutError,
            ValueError,
            OSError,
            RuntimeError,
            subprocess.SubprocessError,
        ) as error:
            LOGGER.warning("overlay devices not applied: %s", error)
        return True

    def sample_peer_latencies(self) -> None:
        """Measure the round trip to each relayed peer an engine gives none for.

        Runs on the address sampler's thread; an engine that is off is not
        asked.
        """
        try:
            network = RouterNetworkConfig.from_dict(read_config("router/network.json"))
        except (FileNotFoundError, ValueError):
            return
        enabled = {overlay.provider for overlay in network.enabled_overlays}
        addresses = []
        for provider, part in overlay_parts().items():
            if provider in enabled and hasattr(part, "relayed_peer_addresses"):
                addresses += part().relayed_peer_addresses()
        self.peer_latencies.refresh(addresses)

    def check_overlay_routes(self, *, is_router_locked: bool = False) -> OverlayCheck:
        """One pass over the running virtual networks: their ranges, their
        routes as each routes switch says, and the default routes.

        Args:
            is_router_locked: Whether the caller already holds the router
                lock; else the pass takes it, and is skipped when a converge
                holds it past the lock's timeout.

        Returns:
            What the pass found, also kept on :attr:`overlay_check` for the
            Access page.
        """
        try:
            network = RouterNetworkConfig.from_dict(read_config("router/network.json"))
        except (FileNotFoundError, ValueError):
            return self.overlay_check
        if is_router_locked:
            found = self._overlay_keeper.check(network, read_routes())
        else:
            try:
                with router_lock():
                    found = self._overlay_keeper.check(network, read_routes())
            except TimeoutError:
                return self.overlay_check
        for row in found.ranges:
            if row.is_blocked and not any(
                old.provider == row.provider and old.is_blocked
                for old in self.overlay_check.ranges
            ):
                LOGGER.warning("overlay %s stopped: its range overlaps", row.provider)
        for conflict in found.default_routes:
            if conflict not in self.overlay_check.default_routes:
                LOGGER.warning("overlay default route deleted: %s", conflict)
        for provider, choice in found.routes.items():
            if choice != self.overlay_check.routes.get(provider):
                LOGGER.info("overlay routes of %s: %s", provider, choice)
        self.overlay_check = found
        return found

    def write_network(self, network: RouterNetworkConfig) -> None:
        """Store the router configuration.

        Args:
            network: The configuration to write. Always the whole file: it is
                small, and a partial write would leave the roles inconsistent
                with each other.
        """
        write_config("router/network.json", network.to_dict())

    def host_scopes(self) -> list[HostScope]:
        """The networks a caller can arrive from.

        Returns:
            Each served LAN and each overlay this box holds an address on.
        """
        return served_scopes(self.network(), device_addresses())

    def interface_networks(self, *, is_ipv6: bool = False) -> list:
        """The addresses the box's own interfaces hold, overlays aside.

        Args:
            is_ipv6: Whether to read the stable IPv6 addresses instead of the
                IPv4 ones.

        Returns:
            Each address with its prefix length, of every device that is not
            an overlay engine's; a peer inside none of their networks reached
            the hub from outside them. No engine is asked, as a channel's
            hello waits on this.
        """
        recorded = rendered_overlay_devices()
        overlays = {
            name
            for provider in OVERLAY_ENGINES
            for name in recorded_engine_devices(provider, recorded)
        }
        return [
            address
            for name, held in _held_addresses(is_ipv6).items()
            if name not in overlays
            for address in held
        ]

    def overlay_networks(self, *, is_ipv6: bool = False) -> dict:
        """The networks each overlay engine's devices hold an address in.

        Args:
            is_ipv6: Whether to read the stable IPv6 addresses instead of the
                IPv4 ones.

        Returns:
            Engine key to the CIDRs of the addresses its devices hold now,
            the devices the Overlay page counts clients by, as the last
            converge recorded them, Tailscale's one address with the prefix
            of its range; no engine is asked, as a channel's hello waits on
            this.
        """
        held = _held_addresses(is_ipv6)
        recorded = rendered_overlay_devices()
        return {
            provider: [
                overlay_address(address)
                for name in recorded_engine_devices(provider, recorded)
                for address in held.get(name, [])
            ]
            for provider in OVERLAY_ENGINES
        }

    def connections(self) -> RouterConnectionSet:
        """Read the wireless networks this box knows how to join.

        Returns:
            Parsed ``config/router/connections.json``.
        """
        return RouterConnectionSet.from_dict(read_config("router/connections.json"))

    def write_connections(self, connections: RouterConnectionSet) -> None:
        """Store the wireless networks.

        Args:
            connections: The whole set, always: it is small, and a partial
                write would leave the supplicant with half a list.
        """
        write_config("router/connections.json", connections.to_dict())

    def routing(self) -> dict:
        """Read the current routing configuration.

        Returns:
            Parsed ``config/xray/routing.json``, its two resolver fields read
            as lists; empty in a tree without the proxy.
        """
        return self.proxy.routing() if self.proxy is not None else {}

    def follow_network_resolvers(self) -> bool:
        """Converge again when the network's resolvers moved.

        A DHCP uplink's lease names them, and a lease arrives or changes with
        no write to ``config/``.

        Returns:
            True when the resolvers read now differ from the ones the last
            render used and a converge ran; False otherwise, and on a box
            not set up.
        """
        try:
            network = RouterNetworkConfig.from_dict(read_config("router/network.json"))
            routing = self.routing()
        except (FileNotFoundError, ValueError):
            return False
        if (
            not is_linux()
            and self.proxy is not None
            and self.proxy.has_direct_resolvers(routing)
        ):
            return False
        found = read_network_resolvers(network)
        if found == rendered_network_resolvers():
            return False
        LOGGER.info("network resolvers moved: %s", found)
        try:
            self.converge_network_blocking()
        except (
            TimeoutError,
            ValueError,
            OSError,
            RuntimeError,
            subprocess.SubprocessError,
        ) as error:
            LOGGER.warning("network resolvers not applied: %s", error)
        return True

    def node_list(self):
        """Read the current node list, for the proxy's own routes.

        Returns:
            Parsed ``config/xray/nodes.json``.

        Raises:
            AttributeError: In a tree without the proxy.
        """
        return self.proxy.node_list()

    def link_status(self) -> RouterLinkStatus:
        """Build a reader for the live state of the interfaces.

        Returns:
            A reader; it takes no configuration because it reports what the
            system is doing, not what the config asked for.
        """
        return RouterLinkStatus()

    def proxy_scope(self) -> str:
        """Which traffic the proxy is actually taking right now.

        The diversion states are read from the ruleset that was last applied
        rather than from ``config/``, because the two disagree for as long as
        a change is saved and not yet applied. The file is written after the
        load succeeds, so it is what the kernel holds and not what it was
        about to be handed — and the status strip has to answer "where is my
        traffic going", which during that window the config would answer with
        where it is *about* to go.

        Returns:
            One of the ``WEB_PROXY_SCOPE_*`` answers. When nothing has been
            applied yet, the configured intention is the best available
            answer. ``off`` in a tree without the proxy.
        """
        if self.proxy is None:
            return WEB_PROXY_SCOPE_OFF
        routing = self.routing()
        network = self.network()
        try:
            ruleset = ROUTER_NFT_PATH.read_text(encoding="utf-8")
        except OSError:
            is_lan_diverted = routing.get("is_proxy_enabled", True) and bool(
                network.lan_interfaces
            )
            is_hub_diverted = bool(routing.get("is_local_proxy_enabled", False))
        else:
            # The hub's own diversion hairpins through loopback, which is the
            # one tproxy statement naming that interface; the forwarded one
            # does not, and the interfaces it takes from are the set on the
            # line before it.
            diversions = [
                line for line in ruleset.splitlines() if "tproxy ip to" in line
            ]
            is_lan_diverted = any('iifname "lo"' not in line for line in diversions)
            is_hub_diverted = any('iifname "lo"' in line for line in diversions)
        parts = [
            word
            for word, is_on in (
                (WEB_PROXY_SCOPE_LAN, is_lan_diverted),
                (WEB_PROXY_SCOPE_HUB, is_hub_diverted),
            )
            if is_on
        ]
        if parts:
            return WEB_PROXY_SCOPE_JOINER.join(parts)
        if routing.get("is_proxy_enabled", True) or routing.get(
            "is_local_proxy_enabled", False
        ):
            return WEB_PROXY_SCOPE_UNUSED
        return WEB_PROXY_SCOPE_OFF

    def uplink_address(self) -> str | None:
        """The address this box reaches the internet from.

        Returns:
            The first configured WAN that has an address — with several
            uplinks it is the one nearest the front of the list — or, in the
            modes that give no port the WAN role, the address of the interface
            carrying the default route. None when the box has no way out. The
            strip shows this as "the WAN address", and it has to answer in
            every mode: a server has no uplink and still got here somehow.
        """
        status = RouterLinkStatus()
        for interface in self.network().wan_interfaces:
            link = status.link(interface.device_name)
            if link.ipv4_address:
                return link.ipv4_address
        for route in status.default_routes():
            hops = route.get("nexthops") or [route]
            for hop in hops:
                device = hop.get("dev")
                if not device:
                    continue
                link = status.link(str(device))
                if link.ipv4_address:
                    return link.ipv4_address
        return None

    async def converge_network(self, *, only: str | None = None) -> list[dict]:
        """Make everything derived from ``config/`` true, and hand it on.

        Every writer of the network, the proxy or an overlay calls this, so
        one sequence recomputes the set: the engines, the firewall, dnsmasq,
        xray, and the state of every device and client. Serialized behind a
        lock: two browser tabs hitting Apply at once must not interleave an
        xray restart with an nftables reload.

        Args:
            only: Apply just this interface's role, leaving the others as they
                are. Every other step still runs on the whole configuration.

        Returns:
            One ``{code, params}`` per thing the apply changed.

        Raises:
            subprocess.CalledProcessError: If a command an apply runs fails.
            NetworkApplyError: If xray or an overlay engine refused what it
                was handed, or a routing step failed. The steps after the one
                that failed still ran.
            RuntimeError: If the box is not set up yet.
            TimeoutError: When another writer holds the router lock too long.
            ValueError: If ``only`` names no configured interface, or the
                configuration is invalid.
        """
        async with self._apply_lock:
            return await asyncio.to_thread(self.converge_network_blocking, only)

    def converge_network_blocking(self, only: str | None = None) -> list[dict]:
        """Run the converge step on the calling thread.

        Under the router lock, in this order: the enabled engines start
        (EasyTier restarted only when what it runs changed), the routing
        state is reconciled, dnsmasq and xray restart only when their text
        changed, every online device and every client is handed its state,
        and only then are the engines turned off stopped, so a peer reached
        through one of them hears the new state first. Last, the routes the
        running overlays installed are checked.

        Args:
            only: Apply just this interface's role.

        Returns:
            One ``{code, params}`` per thing the apply changed.

        Raises:
            NetworkApplyError: If xray or an overlay engine refused what it
                was handed, or a routing step failed.
            TimeoutError: When another writer holds the router lock too long.
            ValueError: If ``only`` names no configured interface, or the
                configuration is invalid.
            FileNotFoundError: When the box is not set up.
        """
        network = RouterNetworkConfig.from_dict(read_config("router/network.json"))
        network_resolvers = read_network_resolvers(network)
        record_network_resolvers(network_resolvers)
        proxy_config = (
            self.proxy.render(network_resolvers) if self.proxy is not None else None
        )
        switcher = OverlaySwitcher()
        changes: list[dict] = []
        failures: list[str] = []
        failed: list[dict] = []
        with router_lock():
            try:
                switcher.start(network)
            except (
                subprocess.SubprocessError,
                OSError,
                ValueError,
                NotImplementedError,
            ) as error:
                failures.append(f"overlay: {command_failure_text(error)}")
                failed.append(
                    {
                        "code": "overlay_failed",
                        "params": {"detail": command_failure_text(error)},
                    }
                )
            # The interface must carry its new address before dnsmasq is told
            # to bind it, or the restart fails with nothing to listen on.
            results = self._router_controller().reconcile_locked(only=only)
            changes += change_codes(results)
            if is_linux() and install_dnsmasq(self._dnsmasq_config(network_resolvers)):
                changes.append({"code": "dnsmasq_restarted", "params": {}})
            # A refused xray configuration stops none of the other steps.
            if self.proxy is not None:
                proxy_changes, proxy_failed, sentences = self.proxy.apply(proxy_config)
                changes += proxy_changes
                failed += proxy_failed
                failures += sentences
            changes += self._push_desired_states()
            channel_state.push_states(self, CHANNEL_ROLE_CLIENT)
            switcher.stop(network)
            try:
                relay_change = self.apply_relay()
                if relay_change:
                    changes.append({"code": relay_change, "params": {}})
            except (subprocess.SubprocessError, OSError, ValueError) as error:
                failures.append(f"relay: {command_failure_text(error)}")
                failed.append(
                    {
                        "code": "relay_apply_failed",
                        "params": {"detail": command_failure_text(error)},
                    }
                )
            try:
                transport_change = self.apply_transport()
                if transport_change:
                    changes.append({"code": transport_change, "params": {}})
            except (subprocess.SubprocessError, OSError, ValueError) as error:
                failures.append(f"transport: {command_failure_text(error)}")
                failed.append(
                    {
                        "code": "transport_apply_failed",
                        "params": {"detail": command_failure_text(error)},
                    }
                )
            for vendor in FRP_WAYS:
                try:
                    self.apply_frp(vendor)
                except (subprocess.SubprocessError, OSError, ValueError) as error:
                    failures.append(f"{vendor}: {command_failure_text(error)}")
                    failed.append(
                        {
                            "code": "overlay_failed",
                            "params": {
                                "detail": f"{vendor}: {command_failure_text(error)}"
                            },
                        }
                    )
            try:
                self.apply_cloudflare()
            except (subprocess.SubprocessError, OSError, ValueError) as error:
                failures.append(f"cloudflared: {command_failure_text(error)}")
                failed.append(
                    {
                        "code": "overlay_failed",
                        "params": {
                            "detail": f"cloudflared: {command_failure_text(error)}"
                        },
                    }
                )
            self.check_overlay_routes(is_router_locked=True)
        router_failure = failure_text(results)
        if router_failure:
            failures.append(router_failure)
            failed += failure_codes(results)
        if failures:
            raise NetworkApplyError("; ".join(failures), failed)
        self.is_config_dirty = False
        return switcher.changes + changes

    def apply_transport(self, *, is_restarted: bool = False) -> str:
        """Make the stored transport settings the ones that run.

        Args:
            is_restarted: Whether a running transport is started again anyway.

        Returns:
            ``transport_started`` or ``transport_restarted``, empty when
            nothing changed.

        Raises:
            OSError: If a file cannot be written.
            subprocess.SubprocessError: If the system refuses the unit.
        """
        note = TransportApplier(controller=self.services).apply(
            self.settings, is_restarted=is_restarted
        )
        if note:
            LOGGER.info("transport: %s", note)
        return note

    def device_names(self) -> dict:
        """Device id to what the hub calls the machine, for every stored device."""
        return {
            device.id: device_name(self, device)
            for device in DeviceRegistry().all_stored()
        }

    def apply_relay(self, *, is_restarted: bool = False) -> str:
        """Make the stored relay the one that runs.

        Args:
            is_restarted: Whether a running relay is started again anyway.

        Returns:
            ``relay_started`` or ``relay_stopped``, empty when nothing
            changed.

        Raises:
            OSError: If a file cannot be written.
            ValueError: If ``relay.json`` is not JSON.
            subprocess.SubprocessError: If the system refuses the unit.
        """
        note = OverlayRelayApplier(
            controller=self.services,
            agent_port=int(
                self.settings.get("agent_listen_port", WEB_DEFAULT_AGENT_LISTEN_PORT)
            ),
        ).apply(read_relay(), is_restarted=is_restarted)
        if note:
            LOGGER.info("relay: %s", note)
            self.relay_monitor.restart_checks()
        return note

    def apply_frp(self, vendor: str, *, is_restarted: bool = False) -> str:
        """Make one stored frp way in the frpc that runs.

        Args:
            vendor: A key of ``FRP_WAYS``.
            is_restarted: Whether a running frpc is started again anyway.

        Returns:
            ``frp_started`` or ``frp_stopped``, empty when nothing changed.

        Raises:
            OSError: If a file cannot be written.
            subprocess.SubprocessError: If the system refuses the unit.
        """
        note = FrpApplier(
            controller=self.services,
            monitor=self.frp_monitors[vendor],
            chmlfrp_login=self.chmlfrp_login,
        ).apply(read_way(vendor), is_restarted=is_restarted)
        if note:
            LOGGER.info("%s: %s", vendor, note)
        return note

    def apply_cloudflare(
        self,
        *,
        config: "CloudflareConfig | None" = None,
        is_restarted: bool = False,
    ) -> str:
        """Make Cloudflare Tunnel's settings the cloudflared that runs.

        Args:
            config: The settings to make true; None reads the stored ones.
            is_restarted: Whether a running cloudflared is started again anyway.

        Returns:
            ``cloudflared_started`` or ``cloudflared_stopped``, empty when
            nothing changed.

        Raises:
            OSError: If a file cannot be written.
            subprocess.SubprocessError: If the system refuses the unit.
        """
        note = CloudflareApplier(controller=self.services).apply(
            read_cloudflare() if config is None else config,
            is_restarted=is_restarted,
        )
        if note:
            LOGGER.info("cloudflared: %s", note)
        return note

    def _converge_quietly(self) -> None:
        """Run the converge step from a thread of the hub's own, its failure
        in the log."""
        try:
            self.converge_network_blocking()
        except (
            TimeoutError,
            ValueError,
            OSError,
            RuntimeError,
            subprocess.SubprocessError,
        ) as error:
            LOGGER.warning("converge after the %s login: %s", FRP_OPENFRP, error)

    def desired_state_for(self, device) -> tuple[str, dict]:
        """What a device should host, and the hash the agent compares against.

        Args:
            device: The device asking, or its key.

        Returns:
            The hash and the state.
        """
        key = device if isinstance(device, str) else device.id
        # The wants and the retry marks, read in one hold of the lock a press
        # writes them under.
        with CONFIG_WRITE_LOCK:
            wanted = self.desired_states.modules(key)
            marks = DeviceRetryMarks().marks(key)
        models = self._gateway_models_for(key, wanted=wanted)
        desired, state_hash = self.desired_states.compose(
            key,
            self.device_platform.get(key, {}),
            address=self.device_address.get(key, ""),
            urls=self._device_urls(key),
            is_hub_machine=self.is_hub_machine(key),
            ai_models=models,
            ai_lengths=self.context_lengths(models),
            ai_hour_cache_models=self.hour_cache_models(models),
            retry_marks=marks,
            wanted=wanted,
            account_details=self.account_details(key),
            machine_slug=self.machine_slug(key),
            releases=self.module_releases,
            newest_runs=self.newest_runs(key),
            on_unmade=functools.partial(
                self.module_making.ask, key, self.device_platform.get(key, {})
            ),
        )
        return state_hash, desired

    def newest_runs(self, key: str) -> dict:
        """Module to the newest version it has run at on one device, as its last report says.

        Args:
            key: The device.

        Returns:
            Each module whose row names one, to that version.
        """
        found = {}
        for name, row in dict(self.device_modules.get(key, {})).items():
            version = reported_newest_run(row)
            if version:
                found[name] = version
        return found

    def named_versions(self) -> dict:
        """Module to the versions some machine chose or has run, whose files the cache keeps.

        Returns:
            Module name to a set of versions.
        """
        versions = self.desired_states.named_versions()
        for key in list(self.device_modules):
            for name, version in self.newest_runs(key).items():
                versions.setdefault(name, set()).add(version)
        return versions

    def account_details(self, key: str) -> dict:
        """Account to ``{home, shell}`` as the device last reported them."""
        return dict(self.device_account_details.get(key, {}))

    def machine_slug(self, key: str) -> str:
        """The slug of one device's name, told apart from the other machines'."""
        return machine_slugs(self.device_names()).get(
            key, SERVICES_MACHINE_SLUG_FALLBACK
        )

    def module_agent_config(self, key: str, name: str, stored: dict) -> dict:
        """One module's configuration as the device's state would carry it.

        Args:
            key: The device.
            name: The module.
            stored: What its file holds, or is about to hold.

        Returns:
            What :meth:`desired_state_for` would put in the module's entry.

        Raises:
            VaultLockedError: When a sealed token or login cannot be opened.
        """
        models = self._gateway_models_for(key)
        return self.desired_states.agent_config(
            key,
            name,
            stored,
            self.device_platform.get(key, {}),
            address=self.device_address.get(key, ""),
            is_hub_machine=self.is_hub_machine(key),
            account_details=self.account_details(key),
            machine_slug=self.machine_slug(key),
            app_slug_of=app_slugs(machine_apps(self.desired_states, key)),
            ai_models=models,
            ai_lengths=self.context_lengths(models),
            releases=self.module_releases,
            newest_runs=self.newest_runs(key),
        )

    def _gateway_models_for(self, key: str, *, wanted: "dict | None" = None) -> list:
        """The names the gateway serves, for a device whose AI tools, SiYuan or DeepSeek Harness accounts, Ayakaleaf or Hermes WebUI call it.

        Args:
            key: The device.
            wanted: The modules ``modules.json`` names, as the state's one
                read gave them; None reads the file.

        Returns:
            The served names; none for a device whose state needs none.
        """
        if self.desired_states.uses_gateway_models(key, wanted=wanted):
            return gateway_models(self.served_models)
        return []

    def _device_urls(self, key: str) -> list:
        """The addresses a device's state names: loopback first for the hub's own.

        Args:
            key: The device.

        Returns:
            :func:`own_agent_urls` for the device on the hub's own machine,
            :func:`channel_urls` for every other.
        """
        if self.is_hub_machine(key):
            return own_agent_urls(self)
        return channel_urls(self)

    def is_hub_machine(self, key: str) -> bool:
        """Whether a device is the machine the hub runs on."""
        device = DeviceRegistry().get(key)
        own_machine = machine_id()
        return bool(device and own_machine and device.machine_id == own_machine)

    def push_desired_state(self, key: str) -> None:
        """Send one device the state it should hold now.

        Args:
            key: The device.

        Raises:
            AgentOfflineError: When the device has no channel.
            StreamRefusedError: When the socket did not take it in time.
        """
        channel_state.push_state(self, CHANNEL_ROLE_AGENT, key)

    def auto_update_online(self) -> None:
        """Run the modules' automatic update on every online machine, and push each state it changed.

        Call from a thread other than the channel's loop.
        """
        for session in self.agent_sessions.sessions():
            try:
                if auto_update_device(self, session.key):
                    self.push_desired_state(session.key)
            except (AgentOfflineError, StreamRefusedError):
                continue
            except OSError as error:
                LOGGER.warning(
                    "automatic update of %s not written: %s", session.key, error
                )

    def note_hub_download(self, progress: "DownloadProgress | None") -> None:
        """Keep the numbers of the hub's own package download.

        Args:
            progress: The numbers now; None before a download starts.
        """
        self.hub_download = progress

    def ollama_address(self, device_id: str) -> str:
        """Where the hub reaches one machine's Ollama API: its forward on the hub's loopback.

        Call from a thread other than the channel's loop.

        Args:
            device_id: The machine.

        Returns:
            ``127.0.0.1:<port>``.

        Raises:
            AgentOfflineError: When the transport is not reached.
            StreamRefusedError: With the transport's code.
            ConnectionError: When the machine's Ollama does not serve.
        """
        port = self.engine_providers.port(DEVICE_OLLAMA_MODULE, device_id)
        if not port:
            raise ConnectionError("Ollama does not serve")
        return self.hub_forwards.address(device_id, port)

    def _ollama_kept_models(self, device_id: str) -> list:
        """The models one machine keeps in memory, as its ``ollama.json`` names them.

        Args:
            device_id: The machine.

        Returns:
            The names; empty while the file names none.
        """
        held = self.desired_states.read(device_id, DEVICE_OLLAMA_MODULE).get(
            DEVICE_OLLAMA_KEPT_MODELS_KEY
        )
        return list(held) if isinstance(held, list) else []

    def _engines_changed(self) -> None:
        """Hand the gateway the machines' changed engines in place, tell the AI page, and compute the context lengths again."""
        apply_keys()
        self.publish_ai_usage()
        self.note_context_lengths()

    def context_lengths(self, models: "list | None" = None) -> dict:
        """Each served name's context length (hub_components/ai.md, "Each model's context length").

        Args:
            models: The served list; None reads it.

        Returns:
            Name to ``{context_length, input_limit, output_limit}``.
        """
        served = gateway_models(self.served_models) if models is None else models
        if not served:
            return {}
        return self._context_resolver().lengths(served)

    def hour_cache_models(self, models: "list | None" = None) -> list:
        """The served names signed-in Claude accounts serve (hub_components/ai.md, "Claude Code's cache time").

        Args:
            models: The served list; None reads it.

        Returns:
            The names, in the served list's order.
        """
        served = gateway_models(self.served_models) if models is None else models
        if not served:
            return []
        return self._context_resolver().hour_cache_models(served)

    def model_view(self) -> dict:
        """Every served name's context length with where it comes from, and each cloud name's price.

        Returns:
            ``{cloud, engine}``, as ``GET /api/hub/ai/model`` answers: each
            cloud name with ``price``, the one a person set, and
            ``default_price``, the models.dev price of its first source in
            serving order that has one; each source of a name with
            ``price``, the price its records of the name are priced at, and
            ``is_media_model``, whether the model it serves makes pictures or
            video, or no text.
        """
        resolver = self._context_resolver()
        view = resolver.view(gateway_models(self.served_models))
        set_prices = read_set_prices()
        listed = prices_in_force()
        table = AiPriceTable(listed["providers"])
        media = set(listed["media_models"])
        endpoints = vendor_endpoints(load_vendors())
        records = {record.id: record for record in resolver.providers()}
        for entry in view["cloud"] + view["engine"]:
            # An engine name's records take no price a person set.
            is_cloud = entry in view["cloud"]
            held = set_prices.get(entry["model"]) if is_cloud else None
            priced = [
                (
                    source,
                    source_price_provider(
                        source.origin == AI_CONTEXT_ORIGIN_ACCOUNT,
                        source.name,
                        records.get(source.id),
                        endpoints,
                    ),
                )
                for source in resolver.serving_sources(entry["model"])
            ]
            prices = {
                (source.origin, source.id): source_price(
                    provider, source.upstream, held, table
                )
                for source, provider in priced
            }
            upstreams = {
                (source.origin, source.id): source.upstream for source, _ in priced
            }
            for shown in entry["sources"]:
                key = (shown["origin"], shown["id"])
                shown["price"] = prices.get(key)
                shown["is_media_model"] = is_media_model(upstreams.get(key, ""), media)
            if is_cloud:
                entry["price"] = held
                entry["default_price"] = default_price(
                    [(provider, source.upstream) for source, provider in priced],
                    table,
                )
        return view

    def note_context_lengths(self) -> None:
        """Compute the context lengths and the one-hour cache's names again, and hand them on where one changed.

        Call from a thread other than a state's compose.
        """
        lengths = (self.context_lengths(), self.hour_cache_models())
        with self._context_lock:
            is_changed = (
                self._context_lengths is not None and lengths != self._context_lengths
            )
            self._context_lengths = lengths
        if is_changed:
            self.hand_on_gateway_change()
            self.publish_ai_usage()

    def hand_on_gateway_change(self) -> None:
        """Hand every online machine its state where it changed, and compose the published list again.

        The ``ai`` entry of the published list carries the change to the
        clients.
        """
        for session in self.agent_sessions.sessions():
            try:
                channel_state.offer_agent_state(self, session, session.offered_hash)
            except (AgentOfflineError, StreamRefusedError):
                continue
        self.published_services.schedule_refresh()

    def _context_resolver(self) -> AiContextLengthResolver:
        """The resolver over what the context lengths come from, as stored now."""
        try:
            providers = [
                provider
                for provider in AiProviderRegistry().list_records()
                if provider.is_enabled and provider.secret_id
            ]
        except ValueError:
            providers = []
        return AiContextLengthResolver(
            known_models=load_known_models(),
            catalog=read_model_catalog(),
            providers=providers,
            set_lengths=read_set_lengths(),
            engine_machines=pool_machines(
                read_engines(),
                names=self.device_names(),
                want_of=self.desired_states.want_of,
            ),
            engine_names={
                name for engine in serving_engines() for name in engine["models"]
            },
        )

    def forget_device(self, device_id: str) -> None:
        """Drop everything held in memory about one device.

        Called when the device leaves or is forgotten. Its socket, if one is
        open, is refused with ``binding_unknown``: the binding it spoke for
        is gone. ``config/devices/<id>/`` stays; the Devices page's remove
        is what deletes it.

        Args:
            device_id: The device.
        """
        key = device_id
        self.device_metrics.pop(key, None)
        self.device_hostname.pop(key, None)
        self.device_modules.pop(key, None)
        self.device_platform.pop(key, None)
        self.device_accounts.pop(key, None)
        self.device_account_details.pop(key, None)
        self.device_interfaces.pop(key, None)
        self.device_address.pop(key, None)
        self.device_scope.pop(key, None)
        self.device_last_error.pop(key, None)
        self.device_shares.withdraw(key)
        for module in engine_module_names():
            self.hub_forwards.stop(key, self.engine_providers.port(module, key))
        self.engine_providers.forget(key)
        self.ollama_kept.drop(key)
        self.agent_sessions.refuse_from_thread(key, CHANNEL_CODE_BINDING_UNKNOWN)
        self.published_services.schedule_refresh()

    def forget_client(self, client_id: str) -> None:
        """Drop everything held in memory about one client.

        Its socket, if one is open, is refused with ``binding_unknown``.

        Args:
            client_id: The client.
        """
        self.client_scope.pop(client_id, None)
        self.client_sessions.refuse_from_thread(client_id, CHANNEL_CODE_BINDING_UNKNOWN)

    def publish_node_readings(self, readings: dict) -> None:
        """Say the nodes' live readings moved, where they have.

        Args:
            readings: What the nodes panel draws, by outbound tag.
        """
        if readings == self._node_readings:
            return
        self._node_readings = readings
        self.events.publish(WEB_EVENT_NODES)

    def publish_ai_usage(self) -> None:
        """Say the AI gateway's counters or served list moved."""
        self.events.publish(WEB_EVENT_AI_USAGE)

    def served_models_changed(self) -> None:
        """Read the gateway's catalog again and compute the context lengths again, after the served list moved."""
        self.model_catalog.wake()
        self.note_context_lengths()

    def _dnsmasq_config(self, network_resolvers: list[dict]) -> str:
        """The dnsmasq configuration every apply path installs.

        Rendered from the settled routing, so a network apply and a full apply
        produce the same file instead of each overwriting the other's.

        Args:
            network_resolvers: The network's resolvers, as read for this
                apply.

        Returns:
            The rendered configuration.
        """
        return RouterDnsmasqRenderer(
            network=self.network(),
            routing=(self.proxy.settled_routing() if self.proxy is not None else {}),
            network_resolvers=network_resolvers,
        ).render()

    def _router_controller(self) -> RouterStateController:
        """The one pass every apply of the routing state runs."""
        return RouterStateController()

    def _traffic_interface(self) -> str:
        """The interface the traffic history card draws."""
        return traffic_interface(network=self.network())

    def _push_desired_states(self) -> list[dict]:
        """Hand every online device the state the network now composes.

        A git server's address derives from the network, so a network
        change that never reached a device would leave it naming an address
        the network no longer has.

        Returns:
            ``devices_pushed {count}`` and ``devices_not_pushed {devices}``,
            each only when it has a device. A device that would not take the
            push is named rather than raised: the network is already applied
            by this point.
        """
        pushed = []
        refused = []
        for key in self.agent_sessions.keys():
            try:
                self.push_desired_state(key)
            except (AgentOfflineError, StreamRefusedError):
                refused.append(key)
                continue
            pushed.append(key)
        codes = []
        if pushed:
            codes.append({"code": "devices_pushed", "params": {"count": len(pushed)}})
        if refused:
            codes.append(
                {
                    "code": "devices_not_pushed",
                    "params": {"devices": ", ".join(refused)},
                }
            )
        return codes

    def _publish_nodes(self, status) -> None:
        """Say the pinned exit moved.

        Args:
            status: What the round concluded; the pages read it back.
        """
        del status
        self.events.publish(WEB_EVENT_NODES)

    def _mark_config_dirty(self, status) -> None:
        """Record that xray does not carry the exits the render names.

        Args:
            status: What the round concluded, with the tags that do not match.
        """
        del status
        self.is_config_dirty = True

    def _publish_devices(self) -> None:
        """Say an agent's channel opened or ended, and recompose what devices publish.

        Every client is handed its state as well, whose ``terminals`` name
        each machine's presence; that push runs on a thread of its own.
        """
        self.events.publish(WEB_EVENT_DEVICES)
        self.published_services.schedule_refresh()
        threading.Thread(
            target=channel_state.push_states,
            args=(self, CHANNEL_ROLE_CLIENT),
            name="client_state_push",
            daemon=True,
        ).start()

    def _publish_clients(self) -> None:
        """Say the client list moved."""
        self.events.publish(WEB_EVENT_CLIENTS)

    def _services_changed(self) -> None:
        """Say the published list composes differently, and hand it on.

        The push runs on a thread of its own. A compose under a binding's push
        lock reads the list and reaches this, and that lock would stop a push
        on the same thread for good.
        """
        self.events.publish(WEB_EVENT_SERVICES)
        threading.Thread(
            target=channel_state.push_states,
            args=(self, CHANNEL_ROLE_CLIENT),
            name="client_state_push",
            daemon=True,
        ).start()

    def _publish_config_write(self, relative_path: str) -> None:
        """Say one file under ``config/`` was written, and compute the context lengths again after a file they come from.

        The computation runs on a thread of its own. A write can come from
        a state's compose, under a push lock that a push on the same thread
        would wait on for good.
        """
        self.events.publish(WEB_EVENT_CONFIG, relative_path)
        if is_context_length_input(relative_path):
            threading.Thread(
                target=self.note_context_lengths,
                name="context_lengths",
                daemon=True,
            ).start()

    def _publish_task(self, task_id: str) -> None:
        """Say a background job started or finished."""
        self.events.publish(WEB_EVENT_TASK, task_id)


def generated_dir_exists() -> bool:
    """Whether the generated-config directory has been created.

    Returns:
        True once the installer has run at least once.
    """
    return UTILS_GENERATED_DIR.is_dir()


__all__ = ["PanelRuntime", "generated_dir_exists"]


def _held_addresses(is_ipv6: bool) -> dict:
    """Device name to the addresses it holds of one family.

    Args:
        is_ipv6: Whether to read the stable IPv6 addresses instead of the
            IPv4 ones.

    Returns:
        Each device's addresses with their prefix lengths.
    """
    if is_ipv6:
        return device_ipv6_addresses()
    return {name: [address] for name, address in device_addresses().items() if address}
