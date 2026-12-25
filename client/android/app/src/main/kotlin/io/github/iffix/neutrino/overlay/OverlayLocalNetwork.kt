package io.github.iffix.neutrino.overlay

import android.net.LinkProperties

/**
 * One address the phone holds on a network outside the VPN.
 *
 * @property name The interface that holds it, such as `wlan0`.
 * @property address The address with its prefix length, as `192.168.1.23/24`.
 */
data class OverlayLocalNetwork(val name: String, val address: String) {
    companion object {
        /**
         * The addresses one of the phone's networks holds.
         *
         * @param link The network's link properties, null when the phone gave none.
         * @return One entry per address, named after the link's interface.
         */
        fun ofLink(link: LinkProperties?): List<OverlayLocalNetwork> {
            if (link == null) return emptyList()
            val name = link.interfaceName.orEmpty()
            return link.linkAddresses.mapNotNull { held ->
                held.address.hostAddress?.let { OverlayLocalNetwork(name, "$it/${held.prefixLength}") }
            }
        }
    }
}
