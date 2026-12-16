package io.github.iffix.neutrino.netbird

import android.net.ConnectivityManager
import android.net.LinkProperties
import android.net.Network
import android.net.NetworkCapabilities
import java.net.InetAddress

/** The phone's own DNS servers, which NetBird's resolver asks for every name outside its zones. */
object NetbirdHostDns {
    /**
     * The servers handed to NetBird's core.
     *
     * @param servers A network's DNS servers, in its order.
     * @return Each server's address once, the link-local ones dropped while another is there.
     */
    fun addresses(servers: List<InetAddress>): List<String> {
        val routable = servers.filterNot { it.isLinkLocalAddress }
        return routable.ifEmpty { servers }.mapNotNull { it.hostAddress }.distinct()
    }

    /**
     * The DNS servers of the phone's default network, when that network is not a VPN.
     *
     * @param connectivity The phone's connectivity service.
     * @return The servers, or an empty list when the default network is a VPN or there is none.
     */
    fun ofDefaultNetwork(connectivity: ConnectivityManager): List<String> {
        val network = connectivity.activeNetwork ?: return emptyList()
        if (isVpn(connectivity, network)) return emptyList()
        return ofLink(connectivity.getLinkProperties(network))
    }

    /**
     * The DNS servers of one network's link.
     *
     * @param link The network's link properties, or null.
     * @return The servers.
     */
    fun ofLink(link: LinkProperties?): List<String> = addresses(link?.dnsServers.orEmpty())

    private fun isVpn(connectivity: ConnectivityManager, network: Network): Boolean =
        connectivity.getNetworkCapabilities(network)?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) == true
}
