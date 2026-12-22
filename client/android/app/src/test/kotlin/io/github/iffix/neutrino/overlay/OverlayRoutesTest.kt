package io.github.iffix.neutrino.overlay

import io.github.iffix.neutrino.channel.ChannelOverlay
import org.junit.Assert.assertEquals
import org.junit.Test

class OverlayRoutesTest {
    private val wifi = listOf("192.168.1.23/24")

    @Test
    fun theNetworksOwnRoutesAlwaysGoIn() {
        val own = OverlayRoutes.ownNetworks("100.72.139.145", 16, "netbird")
        assertEquals(listOf("100.72.139.145/16"), own)
        assertEquals(
            listOf("100.72.0.0/16"),
            OverlayRoutes.chosen(listOf("100.72.0.0/16"), own, isAccepted = false, avoided = wifi),
        )
    }

    @Test
    fun tailscalesWholeRangeIsItsOwn() {
        val own = OverlayRoutes.ownNetworks("100.91.98.86", 32, "tailscale")
        assertEquals(listOf("100.64.0.0/10"), own)
        assertEquals(
            listOf("100.64.0.0/10", "fd7a:115c:a1e0::/48"),
            OverlayRoutes.chosen(
                listOf("100.64.0.0/10", "fd7a:115c:a1e0::/48", "10.89.0.0/24"),
                own,
                isAccepted = false,
                avoided = wifi,
            ),
        )
    }

    @Test
    fun aSubnetRouteGoesInWhileAccepted() {
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        val routes = listOf("10.0.0.0/24", "172.16.5.0/24")
        assertEquals(routes, OverlayRoutes.chosen(routes, own, isAccepted = true, avoided = wifi))
        assertEquals(listOf("10.0.0.0/24"), OverlayRoutes.chosen(routes, own, isAccepted = false, avoided = wifi))
    }

    @Test
    fun aDefaultRouteNeverGoesIn() {
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        assertEquals(
            listOf("10.0.0.0/24"),
            OverlayRoutes.chosen(
                listOf("0.0.0.0/0", "::/0", "10.0.0.0/24"),
                own,
                isAccepted = true,
                avoided = wifi,
            ),
        )
    }

    @Test
    fun aSubnetRouteOverlappingThePhonesNetworkIsSkippedUntilThePhoneMoves() {
        val own = OverlayRoutes.ownNetworks("100.72.139.145", 16, "netbird")
        val routes = listOf("192.168.1.0/24", "192.168.0.0/16", "192.168.1.128/25", "192.168.2.0/24")
        assertEquals(
            listOf("192.168.2.0/24"),
            OverlayRoutes.chosen(routes, own, isAccepted = true, avoided = wifi),
        )
        assertEquals(
            routes,
            OverlayRoutes.chosen(routes, own, isAccepted = true, avoided = listOf("10.20.30.40/8")),
        )
    }

    @Test
    fun easyTiersPeerAndConsoleAreTheHostsItDials() {
        val overlay = ChannelOverlay(
            provider = "easytier",
            peer = "tcp://192.168.122.179:11010",
            configServer = "udp://user@[fd00::1]:22020/token",
        )
        assertEquals(listOf("192.168.122.179", "fd00::1"), OverlayRoutes.underlayHosts(overlay))
        val netbird = ChannelOverlay(provider = "netbird", managementUrl = "https://192.168.122.179:33073")
        assertEquals(emptyList<String>(), OverlayRoutes.underlayHosts(netbird))
    }

    @Test
    fun aSubnetRouteHoldingTheEnginesPeerIsSkipped() {
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        assertEquals(
            listOf("10.0.0.0/24", "10.89.0.0/24"),
            OverlayRoutes.chosen(
                listOf("10.0.0.0/24", "192.168.122.0/24", "10.89.0.0/24"),
                own,
                isAccepted = true,
                avoided = listOf("192.168.122.179/32"),
            ),
        )
    }

    @Test
    fun anUnreadableLocalAddressOverlapsNothing() {
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        assertEquals(
            listOf("172.16.5.0/24"),
            OverlayRoutes.chosen(listOf("172.16.5.0/24"), own, isAccepted = true, avoided = listOf("fe80::1/64")),
        )
    }
}
