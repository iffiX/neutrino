package io.github.iffix.neutrino.overlay

import io.github.iffix.neutrino.OVERLAY_NETBIRD_NETWORK
import io.github.iffix.neutrino.OVERLAY_PROVIDER_EASYTIER
import io.github.iffix.neutrino.OVERLAY_PROVIDER_TAILSCALE
import io.github.iffix.neutrino.channel.ChannelOverlay

/**
 * Which of the routes an engine asks for go into the phone's VPN. A route inside the network's own
 * addresses always goes in, a default route never does, and a route holding an address the engine dials
 * outside the network stays out. Every other route is a subnet route: while the person accepts the
 * network's routes, all of them go in when none overlaps a network the phone is on, and none goes in when
 * one does.
 */
object OverlayRoutes {
    private const val IPV4_BITS = 32
    private const val IPV4_PARTS = 4
    private const val BYTE_BITS = 8
    private const val BYTE_MAX = 255
    private const val ALL_BITS = 0xFFFFFFFFL

    /**
     * The routes that go into the VPN, and what the routes switch gives.
     *
     * @param routes The routes the engine asked for, as `address/prefix`.
     * @param ownNetworks The network's own addresses, as `address/prefix`.
     * @param isAccepted Whether the person accepts the network's routes.
     * @param localNetworks The addresses the phone holds outside the VPN.
     * @param underlay The addresses the engine dials outside the network, as `address/prefix`.
     * @return The choice; an IPv6 route other than the default passes as it came.
     */
    fun choose(
        routes: List<String>,
        ownNetworks: List<String>,
        isAccepted: Boolean,
        localNetworks: List<OverlayLocalNetwork>,
        underlay: List<String>,
    ): OverlayRouteChoice {
        val own = ownNetworks.mapNotNull(::parse)
        val avoided = underlay.mapNotNull(::parse)
        val kept = mutableSetOf<String>()
        val subnets = mutableListOf<String>()
        for (route in routes) {
            val length = route.substringAfter('/', "").toIntOrNull()
            val network = parse(route)
            when {
                length == 0 -> Unit
                network == null -> kept.add(route)
                own.any { it.contains(network) } -> kept.add(route)
                avoided.any { it.overlaps(network) } -> Unit
                route !in subnets -> subnets.add(route)
            }
        }
        if (!isAccepted) return OverlayRouteChoice(routes.filter { it in kept }, OverlayRoutesState.OFF)
        val overlaps = subnets.flatMap { route -> overlapsOf(route, localNetworks) }
        if (overlaps.isNotEmpty()) {
            return OverlayRouteChoice(routes.filter { it in kept }, OverlayRoutesState.HELD, overlaps = overlaps)
        }
        return OverlayRouteChoice(
            routes.filter { it in kept || it in subnets },
            OverlayRoutesState.ACCEPTED,
            accepted = subnets,
        )
    }

    /**
     * The first network of the phone's that a range overlaps.
     *
     * @param range The range, as `address/prefix`; an empty or unreadable one overlaps nothing.
     * @param localNetworks The addresses the phone holds outside the VPN.
     * @return The overlapped network, its address with the host bits cleared, or null.
     */
    fun overlapping(range: String, localNetworks: List<OverlayLocalNetwork>): OverlayLocalNetwork? {
        if (range.isBlank()) return null
        return overlapsOf(range, localNetworks).firstOrNull()?.let { OverlayLocalNetwork(it.name, it.network) }
    }

    /**
     * The network's own addresses: the network of the phone's address, and Tailscale's whole range.
     *
     * @param address The phone's address on the network.
     * @param prefix Its prefix length.
     * @param provider The network's provider.
     * @return The networks, as `address/prefix`.
     */
    fun ownNetworks(address: String, prefix: Int, provider: String): List<String> = buildList {
        if (prefix in 1 until IPV4_BITS) add("$address/$prefix")
        if (provider == OVERLAY_PROVIDER_TAILSCALE) add(OVERLAY_NETBIRD_NETWORK)
    }

    /**
     * The hosts an engine that hands the app none of its sockets dials outside its network, read from the
     * hub's material: EasyTier's peer and console. NetBird and Tailscale hand every such socket over to be
     * kept off the VPN.
     *
     * @param overlay The hub's object for the network.
     * @return The hosts, names or addresses, without ports.
     */
    fun underlayHosts(overlay: ChannelOverlay): List<String> = if (overlay.provider == OVERLAY_PROVIDER_EASYTIER) {
        listOf(overlay.peer, overlay.configServer).mapNotNull { hostOf(it) }
    } else {
        emptyList()
    }

    private fun hostOf(url: String): String? {
        if (url.isBlank()) return null
        val rest = url.substringAfter("://")
        val authority = rest.substringBefore('/').substringAfterLast('@')
        val host = if (authority.startsWith(
                "[",
            )
        ) {
            authority.substringAfter('[').substringBefore(']')
        } else {
            authority.substringBefore(':')
        }
        return host.ifBlank { null }
    }

    private fun overlapsOf(route: String, localNetworks: List<OverlayLocalNetwork>): List<OverlayRouteOverlap> {
        val network = parse(route) ?: return emptyList()
        return localNetworks.mapNotNull { local ->
            parse(local.address)?.takeIf {
                it.overlaps(network)
            }?.let { OverlayRouteOverlap(route, it.text, local.name) }
        }.distinct()
    }

    private fun parse(text: String): Network? {
        val parts = text.split('/')
        val octets = parts[0].split('.')
        if (octets.size != IPV4_PARTS) return null
        var base = 0L
        for (octet in octets) {
            val value = octet.toIntOrNull()?.takeIf { it in 0..BYTE_MAX } ?: return null
            base = (base shl BYTE_BITS) or value.toLong()
        }
        val length = parts.getOrNull(1)?.toIntOrNull() ?: IPV4_BITS
        if (length !in 0..IPV4_BITS) return null
        return Network(base and mask(length), length)
    }

    private fun mask(length: Int): Long = if (length == 0) 0L else (ALL_BITS shl (IPV4_BITS - length)) and ALL_BITS

    /** One IPv4 network: its first address and its prefix length. */
    private data class Network(val base: Long, val length: Int) {
        val text: String
            get() = (0 until IPV4_PARTS).joinToString(".") {
                ((base shr (BYTE_BITS * (IPV4_PARTS - 1 - it))) and BYTE_MAX.toLong()).toString()
            } + "/$length"

        fun contains(other: Network): Boolean = other.length >= length && (other.base and mask(length)) == base

        fun overlaps(other: Network): Boolean = contains(other) || other.contains(this)
    }
}
