package io.github.iffix.neutrino.channel

import io.github.iffix.neutrino.CLIENT_CLOUDFLARE_SCHEME
import java.net.InetAddress
import java.net.NetworkInterface
import java.net.SocketException
import java.net.URI
import java.net.URISyntaxException
import java.net.UnknownHostException

/**
 * The way a candidate address reaches a hub, known before its hello, with the rank a round on a
 * connected hub compares: `lan`, then `direct`, then the virtual networks, then the frp tunnels, then
 * the hub's Cloudflare Tunnel, then the SSH relay.
 *
 * @property wireName The hub's word for the path, as `reached_through` names it.
 * @property rank The path's place, 1 the best.
 */
enum class ChannelPath(val wireName: String, val rank: Int) {
    /** An address inside a network this phone holds an address in. */
    LAN("lan", 1),

    /** Any other address of the hub's. */
    DIRECT("direct", 2),

    /** The hub's address on its NetBird network. */
    NETBIRD("netbird", 3),

    /** The hub's address on its EasyTier network. */
    EASYTIER("easytier", 3),

    /** The hub's address on its tailnet. */
    TAILSCALE("tailscale", 3),

    /** The own frp server's address the hub's state names. */
    FRPS("frps", 4),

    /** The SakuraFrp tunnel's address the hub's state names. */
    SAKURAFRP("sakurafrp", 4),

    /** The OpenFrp tunnel's address the hub's state names. */
    OPENFRP("openfrp", 4),

    /** The ChmlFrp tunnel's address the hub's state names. */
    CHMLFRP("chmlfrp", 4),

    /** The hub's Cloudflare Tunnel hostname, any `cf://` address. */
    CLOUDFLARE("cloudflare", 5),

    /** The SSH relay's address the hub's state names. */
    SSH_RELAY("ssh_relay", 6),
    ;

    companion object {
        /**
         * The path of one candidate address.
         *
         * @param url The address, `tcp://host:port` or `cf://hostname`.
         * @param overlay The virtual network that is on, or null.
         * @param serverUrls The address of each path through a server, from the hub's last state,
         *   empty when it names none.
         * @param localNetworks The networks this phone holds an address in.
         * @param overlayNames The hub's name on each virtual network, by the network's provider.
         * @return The path: `cloudflare` for a `cf://` address, the network's engine for the hub's
         *   address or name on it or an address inside it, the server's path for a server's address,
         *   `lan` inside a local network, else `direct`.
         */
        fun of(
            url: String,
            overlay: ChannelOverlayRoute?,
            serverUrls: Map<ChannelPath, String>,
            localNetworks: List<ChannelLocalNetwork>,
            overlayNames: Map<String, String> = emptyMap(),
        ): ChannelPath {
            if (url.startsWith("$CLIENT_CLOUDFLARE_SCHEME://")) return CLOUDFLARE
            val host = literalHostOf(url)
            if (overlay != null && (url == overlay.url || (host != null && overlay.network?.holds(host) == true))) {
                return ofEngine(overlay.provider)
            }
            val name = nameOf(url)
            overlayNames.entries.firstOrNull { name.isNotEmpty() && it.value.trimEnd('.').lowercase() == name }
                ?.let { return ofEngine(it.key) }
            serverUrls.entries.firstOrNull { it.value.isNotEmpty() && it.value == url }?.let { return it.key }
            if (host != null && localNetworks.any { it.holds(host) }) return LAN
            return DIRECT
        }

        /**
         * The path of a virtual network's engine.
         *
         * @param provider `netbird`, `easytier` or `tailscale`.
         * @return The engine's path; `direct` for an engine with no path of its own.
         */
        fun ofEngine(provider: String): ChannelPath = entries.firstOrNull { it.wireName == provider } ?: DIRECT

        /**
         * The networks the phone's interfaces that are up hold an address in, loopback aside.
         *
         * @return Each interface address with its prefix length; empty when the interfaces cannot be read.
         */
        fun deviceNetworks(): List<ChannelLocalNetwork> = try {
            NetworkInterface.getNetworkInterfaces()?.toList().orEmpty()
                .filter { it.isUp && !it.isLoopback }
                .flatMap { it.interfaceAddresses }
                .mapNotNull { held -> held.address?.let { ChannelLocalNetwork(it, held.networkPrefixLength.toInt()) } }
        } catch (_: SocketException) {
            emptyList()
        }

        private fun literalHostOf(url: String): InetAddress? {
            val host = try {
                URI(url).host
            } catch (_: URISyntaxException) {
                null
            }?.removePrefix("[")?.removeSuffix("]") ?: return null
            if (!host.contains(':') && !IPV4.matches(host)) return null
            return try {
                InetAddress.getByName(host)
            } catch (_: UnknownHostException) {
                null
            }
        }

        private fun nameOf(url: String): String = try {
            URI(url).host.orEmpty().trimEnd('.').lowercase()
        } catch (_: URISyntaxException) {
            ""
        }

        private val IPV4 = Regex("""\d{1,3}(\.\d{1,3}){3}""")
    }
}
