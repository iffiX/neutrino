"""Rendering the nftables ruleset: the firewall, and the proxy's diversion.

Pure: this module turns ``config/`` data into ruleset text and never touches the
system. Loading the result is :mod:`neutrino_hub.modules.router.routes`. The
chains that divert into the proxy are the proxy's own, taken from the
edition table; a tree without the proxy renders the firewall alone.
"""

import ipaddress

from neutrino_hub import edition
from neutrino_hub.modules.firewall.constants import (
    FIREWALL_DNS_PORT,
    FIREWALL_PROTOCOL_TCP,
    FIREWALL_PROTOCOL_UDP,
)
from neutrino_hub.modules.firewall.renderer import FirewallExposure
from neutrino_hub.modules.overlay.constants import OVERLAY_TAILSCALE
from neutrino_hub.modules.router.constants import (
    ROUTER_FAMILY_IPV4,
    ROUTER_FAMILY_IPV6,
    ROUTER_IPV6_LINK_LOCAL_NETWORK,
    ROUTER_MODE_ROUTER,
    ROUTER_NFT_FAMILY,
    ROUTER_NFT_INPUT_PRIORITY,
    ROUTER_NFT_TABLE,
    ROUTER_PODMAN_BRIDGE_PATTERNS,
    ROUTER_RESERVED_NETWORKS,
    ROUTER_UPLINK_DHCP_CLIENT_PORTS,
)
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig


class RouterNftRenderer:
    """Builds the whole ``inet neutrino`` table from the router config.

    The table carries five chains: ``prerouting`` diverts LAN traffic into the
    TPROXY socket, ``output`` optionally does the same for the gateway's own
    traffic, ``forward`` and ``input`` are the firewall, and ``postrouting``
    masquerades whatever leaves through a WAN. The first two are the proxy's,
    and a tree without it renders the other three.

    Which interfaces ``forward`` and ``postrouting`` name comes from the
    roles in the network config, so a box with two LANs or two uplinks
    renders the same rules over a larger set rather than needing different
    ones. ``input`` reads the exposure instead: it governs the hub's own
    ports by the sender's network, and in ``router`` it sends what arrives on
    an uplink through ``input_uplinks``, which drops every new connection but
    to a hub port, an overlay engine's peer port and the uplink's lease.
    """

    def __init__(
        self,
        *,
        network: RouterNetworkConfig,
        routing: dict,
        xray_uid: int,
        exposure: FirewallExposure,
        overlay_devices: dict | None = None,
        engine_cgroups: list | None = None,
    ):
        """
        Args:
            network: The parsed router configuration.
            routing: The proxy's routing options, handed to its chains;
                empty in a tree without the proxy.
            xray_uid: Numeric uid the xray service runs as, handed to the
                proxy's chains; 0 in a tree without the proxy.
            exposure: What the firewall answers: the hub's ports, the
                exposed segments and Direct.
            overlay_devices: Provider to the kernel devices its overlay rides
                on, found at run time; a provider left out rides on its
                engine's own device. None keeps what ``network`` carries.
            engine_cgroups: The overlay engines' cgroups present now, each a
                path under the cgroup root such as
                ``system.slice/neutrino_hub_netbird.service``. Their packets
                leave directly while the local proxy is on. Only paths that
                exist: nft refuses one that does not.
        """
        if overlay_devices is not None:
            network = network.with_overlay_devices(overlay_devices)
        # Device names, not entry names: the untagged main of a split port is
        # config-side only, and the firewall must match the port itself.
        self._wans = network.wan_device_names
        self._is_router = network.mode == ROUTER_MODE_ROUTER
        self._lans = network.lan_device_names
        self._exposed_overlays = network.exposed_overlay_device_names
        self._overlay_groups = [
            network.devices_of(overlay)
            for overlay in network.enabled_overlays
            if network.devices_of(overlay)
        ]
        self._exposure = exposure
        self._side_lans = _side_lan_subnets(network)
        self._snat_overlays = [
            name
            for overlay in network.enabled_overlays
            if overlay.is_exposed and overlay.provider == OVERLAY_TAILSCALE
            for name in network.devices_of(overlay)
        ]
        self._is_inter_lan_allowed = network.is_inter_lan_allowed
        part = edition.hook("router_nft")
        self._proxy = (
            None
            if part is None
            else part(
                routing=routing,
                xray_uid=xray_uid,
                lan_devices=self._lans,
                engine_cgroups=list(engine_cgroups or []),
            )
        )

    def render(self) -> str:
        """Render the complete ruleset.

        Returns:
            Text ready for ``nft -f -``, including the ``flush`` that makes
            reloading idempotent.
        """
        blocks = [
            "#!/usr/sbin/nft -f",
            "",
            "# Generated by neutrino. Do not edit; change config/ instead.",
            "",
            "# Create-then-delete makes a reload idempotent whether or not the",
            "# table is already present.",
            f"table {ROUTER_NFT_FAMILY} {ROUTER_NFT_TABLE} {{}}",
            f"delete table {ROUTER_NFT_FAMILY} {ROUTER_NFT_TABLE}",
            "",
            f"table {ROUTER_NFT_FAMILY} {ROUTER_NFT_TABLE} {{",
            self._render_reserved_set(),
            self._render_prerouting(),
            self._render_output(),
            self._render_forward(),
            self._render_overlay_fence(),
            self._render_input(),
            self._render_uplink_input(),
            self._render_postrouting(),
            "}",
            "",
        ]
        return "\n".join(block for block in blocks if block)

    def _render_reserved_set(self) -> str:
        elements = ", ".join(ROUTER_RESERVED_NETWORKS)
        return (
            "    set reserved_v4 {\n"
            "        type ipv4_addr\n"
            "        flags interval\n"
            f"        elements = {{ {elements} }}\n"
            "    }\n"
        )

    def _render_prerouting(self) -> str:
        if self._proxy is None:
            return ""
        return self._proxy.prerouting(_interface_set)

    def _render_output(self) -> str:
        if self._proxy is None:
            return ""
        return self._proxy.output()

    def _render_forward(self) -> str:
        if not self._lans and not self._wans:
            # Nothing here has a role that forwards, so this box is not a
            # router and the packets crossing it are somebody else's —
            # docker's, libvirt's, a container runtime nobody told us about.
            # A drop policy would cut those off silently.
            return (
                "    # No interface routes anything: whatever forwards here is\n"
                "    # not ours to police.\n"
                "    chain forward {\n"
                "        type filter hook forward priority filter; policy accept;\n"
                "    }\n"
            )
        lines = [
            "    chain forward {",
            "        type filter hook forward priority filter; policy drop;",
            "",
            "        ct state established,related accept",
            "        ct state invalid drop",
            "",
        ]
        if self._lans and self._wans:
            lines += [
                "        # The served networks reach the internet through the uplinks,",
                "        # whatever is not diverted included, so the box is a plain",
                "        # router rather than dark when nothing diverts.",
                f"        iifname {_interface_set(self._lans)} "
                f"oifname {_interface_set(self._wans)} accept",
            ]
        if self._side_lans:
            devices = [device for device, _ in self._side_lans]
            lines += [
                "",
                "        # A side-gateway network is also the way out: traffic",
                "        # hairpins back through the same wire to its real router,",
                "        # and every other network exits through it too.",
                f"        iifname {_interface_set(self._lans)} "
                f"oifname {_interface_set(devices)} accept",
            ]
        if len(self._lans) > 1:
            if self._is_inter_lan_allowed:
                lines += [
                    "",
                    "        # The served networks are one trust domain: a device",
                    "        # on the Wi-Fi and one on the wire can reach each other.",
                    f"        iifname {_interface_set(self._lans)} "
                    f"oifname {_interface_set(self._lans)} accept",
                ]
            else:
                lines += [
                    "",
                    "        # The served networks are fenced off from each other:",
                    "        # no rule here, so the drop policy holds between them.",
                ]
        if self._exposed_overlays:
            overlays = _interface_set(self._exposed_overlays)
            lines += [
                "",
                "        # An overlay reaches anything this box routes, the closed",
                "        # uplink's network included; which peers may is the",
                "        # overlay's own rule set's decision.",
                f"        iifname {overlays} accept",
            ]
            if self._lans:
                lines.append(
                    f"        iifname {_interface_set(self._lans)} "
                    f"oifname {overlays} accept"
                )
        lines += [
            "",
            "        # Containers on every Podman bridge, netavark's and CNI's.",
            *(
                f'        {direction}name "{bridge}" accept'
                for bridge in ROUTER_PODMAN_BRIDGE_PATTERNS
                for direction in ("iif", "oif")
            ),
        ]
        lines.append("    }\n")
        return "\n".join(lines)

    def _render_overlay_fence(self) -> str:
        """The drops between two overlays, in a chain of their own.

        A chain one step ahead of ``forward``: an overlay daemon inserts an
        accept for its own device at the top of the forward chain, and a drop
        in an earlier chain holds whatever the later one accepts.

        Returns:
            The chain, one rule per ordered pair of running overlays; empty
            with fewer than two.
        """
        if len(self._overlay_groups) < 2:
            return ""
        lines = [
            "    # A peer of one overlay never reaches a peer of another",
            "    # through this box.",
            "    chain forward_overlays {",
            "        type filter hook forward priority filter - 1; policy accept;",
        ]
        for source in self._overlay_groups:
            for target in self._overlay_groups:
                if source is target:
                    continue
                lines.append(
                    f"        iifname {_interface_set(source)} "
                    f"oifname {_interface_set(target)} drop"
                )
        lines.append("    }\n")
        return "\n".join(lines)

    def _render_input(self) -> str:
        """The hub's own ports, answering loopback and the exposed segments.

        A nat chain, so no overlay daemon edits it: NetBird's inserts an
        accept for its device into every filter chain on the input hook,
        and into no nat chain. A packet passes only when every chain on the
        hook accepts it, so an accept elsewhere passes nothing this chain
        drops. A nat chain sees the first packet of each connection, which
        is the packet the drop is for; its ``ct state`` match is what has
        conntrack follow this table's packets on a box where nothing else
        does. Every other port passes on the chain's accept policy, and the
        overlays' peer ports and DHCP with it.

        Returns:
            The chain.
        """
        exposure = self._exposure
        lines = [
            "    chain input {",
            f"        type nat hook input priority {ROUTER_NFT_INPUT_PRIORITY}; "
            "policy accept;",
            "",
            '        iifname "lo" accept',
        ]
        if self._proxy is not None:
            lines += self._proxy.input_lines()
        for bridge in ROUTER_PODMAN_BRIDGE_PATTERNS:
            for protocol in (FIREWALL_PROTOCOL_UDP, FIREWALL_PROTOCOL_TCP):
                lines.append(
                    f'        iifname "{bridge}" {protocol.lower()} dport '
                    f"{FIREWALL_DNS_PORT} accept"
                )
        if self._is_router and self._wans:
            lines.append(
                f"        iifname {_interface_set(self._wans)} jump input_uplinks"
            )
        ipv4 = exposure.networks(ROUTER_FAMILY_IPV4)
        if ipv4:
            lines.append(f"        ip saddr {_element_set(ipv4)} accept")
        ipv6 = exposure.networks(ROUTER_FAMILY_IPV6)
        if ipv6:
            lines.append(f"        ip6 saddr {_element_set(ipv6)} accept")
        for device in exposure.link_local_devices:
            lines.append(
                f'        iifname "{device}" ip6 saddr '
                f"{ROUTER_IPV6_LINK_LOCAL_NETWORK} accept"
            )
        if exposure.direct_port is not None and exposure.enabled_devices:
            lines.append(
                f"        iifname {_interface_set(list(exposure.enabled_devices))} "
                f"tcp dport {exposure.direct_port} accept"
            )
        for protocol in (FIREWALL_PROTOCOL_TCP, FIREWALL_PROTOCOL_UDP):
            ports = [
                port.spelled()
                for port in exposure.hub_ports
                if port.protocol == protocol
            ]
            if ports:
                lines.append(
                    f"        ct state new {protocol.lower()} dport "
                    f"{_element_set(list(dict.fromkeys(ports)))} drop"
                )
        lines.append("    }\n")
        return "\n".join(lines)

    def _render_uplink_input(self) -> str:
        """What answers on an uplink in ``router``: the hub's own ports, each
        running overlay engine's peer port, and the uplink's DHCP client.

        A regular chain ``input`` jumps to, so a packet it returns still
        meets the exposure. An ICMPv6 neighbor or router message carries no
        connection, so the nat hook never sees it.

        Returns:
            The chain; empty outside ``router`` or with no uplink.
        """
        if not self._is_router or not self._wans:
            return ""
        exposure = self._exposure
        lines = [
            "    chain input_uplinks {",
        ]
        for protocol in (FIREWALL_PROTOCOL_TCP, FIREWALL_PROTOCOL_UDP):
            ports = [
                port.spelled()
                for port in (*exposure.hub_ports, *exposure.peer_ports)
                if port.protocol == protocol
            ]
            if protocol == FIREWALL_PROTOCOL_UDP:
                ports += [str(port) for port in ROUTER_UPLINK_DHCP_CLIENT_PORTS]
            if ports:
                lines.append(
                    f"        {protocol.lower()} dport "
                    f"{_element_set(list(dict.fromkeys(ports)))} return"
                )
        lines += ["        ct state new drop", "    }\n"]
        return "\n".join(lines)

    def _render_postrouting(self) -> str:
        lines = [
            "    chain postrouting {",
            "        type nat hook postrouting priority srcnat; policy accept;",
            "",
        ]
        if self._wans:
            lines.append(f"        oifname {_interface_set(self._wans)} masquerade")
        for device, subnet in self._side_lans:
            lines += [
                "        # Forwarded traffic leaving through the side gateway's",
                "        # router must carry the box's address, or the router",
                "        # replies past the box and conntrack never sees it.",
                "        # Delivery to the network's own hosts stays untouched.",
                f'        oifname "{device}" ip daddr != {subnet} masquerade',
            ]
        if self._snat_overlays:
            devices = _interface_set(self._snat_overlays)
            lines += [
                "        # What a tailnet peer sends on through a route the hub",
                "        # offers carries the box's address, as Tailscale's own",
                "        # subnet router does, so the far host's reply comes back.",
                f"        iifname {devices} oifname != {devices} masquerade",
            ]
        if not self._wans and not self._side_lans and not self._snat_overlays:
            lines.append("        # No uplink configured: nothing to masquerade.")
        lines.append("    }")
        return "\n".join(lines)


def _side_lan_subnets(network: RouterNetworkConfig) -> list[tuple[str, str]]:
    """The side-gateway networks as (device, subnet) pairs.

    Args:
        network: The parsed router configuration.

    Returns:
        One pair per LAN with an upstream router, the subnet normalised to its
        network address. An unparsable address is skipped rather than raised:
        the validation layers refuse it long before rendering.
    """
    pairs = []
    for interface in network.side_gateway_lans:
        try:
            subnet = ipaddress.ip_network(interface.lan.cidr, strict=False)
        except ValueError:
            continue
        pairs.append((interface.device_name, str(subnet)))
    return pairs


def _interface_set(names: list[str]) -> str:
    """Render interface names as an nft anonymous set.

    Args:
        names: One or more interface names.

    Returns:
        A quoted set literal such as ``{ "enp1s0", "wlp3s0" }``. Callers must
        not pass an empty list: nft rejects an empty set, and every rule that
        needs one is already skipped when there are no interfaces to name.
    """
    quoted = ", ".join(f'"{name}"' for name in names)
    return f"{{ {quoted} }}"


def _element_set(elements: list[str]) -> str:
    """Render addresses, networks or ports as an nft anonymous set.

    Args:
        elements: One or more elements, written as nft reads them.

    Returns:
        A set literal such as ``{ 192.168.1.0/24, 10.0.0.0/8 }``. Callers
        must not pass an empty list: nft rejects an empty set.
    """
    return f"{{ {', '.join(elements)} }}"
