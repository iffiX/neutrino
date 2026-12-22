package io.github.iffix.neutrino.channel

import io.github.iffix.neutrino.CLIENT_ADDRESS_SCHEME
import io.github.iffix.neutrino.CLIENT_CLOUDFLARE_SCHEME
import java.net.URI
import java.net.URISyntaxException

/**
 * One address a round dials, with the way it reaches the hub.
 *
 * @property address `tcp://<host>:<port>`, an IPv6 host in brackets, or `cf://<hostname>`.
 * @property path The path's word, one of [ChannelPath]'s.
 */
data class ChannelCandidate(val address: String, val path: String) {
    companion object {
        /**
         * Whether a round dials an address.
         *
         * @param url An address the binding holds.
         * @return True for a `tcp://` address and for a `cf://` address with a hostname and no port.
         */
        fun isDialable(url: String): Boolean = try {
            val parts = URI(url)
            when (parts.scheme.orEmpty().lowercase()) {
                CLIENT_ADDRESS_SCHEME -> true
                CLIENT_CLOUDFLARE_SCHEME -> !parts.host.isNullOrEmpty() && parts.port < 0
                else -> false
            }
        } catch (_: URISyntaxException) {
            false
        }
    }
}
