package io.github.iffix.neutrino.overlay

import io.github.iffix.neutrino.OVERLAY_NETBIRD_NETWORK
import io.github.iffix.neutrino.OVERLAY_PROVIDER_EASYTIER
import io.github.iffix.neutrino.OVERLAY_PROVIDER_TAILSCALE
import io.github.iffix.neutrino.channel.ChannelOverlay

/**
 * Which of the routes an engine asks for go into the phone's VPN. A route inside the network's own
 * addresses always goes in. Any other route is a subnet route the network hands the phone: it goes in
 * while the person accepts subnet routes, overlaps no network the phone is on, and holds no address the
 * engine dials outside the network. A default route never goes in.
 */
object OverlayRoutes {
    private const val IPV4_BITS = 32
    private const val IPV4_PARTS = 4
    private const val BYTE_BITS = 8
    private const val BYTE_MAX = 255
    private const val ALL_BITS = 0xFFFFFFFFL

    /**
     * The routes that go into the VPN, in the order asked.
     *
     * @param routes The routes the engine asked for, as `address/prefix`.
     * @param ownNetworks The network's own addresses, as `address/prefix`.
     * @param isAccepted Whether the person accepts subnet routes.
     * @param avoided The networks the phone is on outside the VPN, and the addresses the engine dials
     *   outside the network, as `address/prefix`.
     * @return The routes kept; an IPv6 route other than the default passes as it came.
     */
    fun chosen(
        routes: List<String>,
        ownNetworks: List<String>,
        isAccepted: Boolean,
        avoided: List<String>,
    ): List<String> {
        val own = ownNetworks.mapNotNull(::parse)
        val local = avoided.mapNotNull(::parse)
        return routes.filter { route ->
            val length = route.substringAfter('/', "").toIntOrNull()
            val network = parse(route)
            when {
                length == 0 -> false
                network == null -> true
                own.any { it.contains(network) } -> true
                else -> isAccepted && local.none { it.overlaps(network) }
            }
        }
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
        fun contains(other: Network): Boolean = other.length >= length && (other.base and mask(length)) == base

        fun overlaps(other: Network): Boolean = contains(other) || other.contains(this)
    }
}
