package io.github.iffix.neutrino.overlay

import io.github.iffix.neutrino.channel.ChannelOverlay
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class OverlayRoutesTest {
    private val wifi = listOf(OverlayLocalNetwork("wlan0", "192.168.1.23/24"))

    private fun choose(
        routes: List<String>,
        own: List<String>,
        isAccepted: Boolean = true,
        local: List<OverlayLocalNetwork> = wifi,
        underlay: List<String> = emptyList(),
    ) = OverlayRoutes.choose(routes, own, isAccepted, local, underlay)

    @Test
    fun theNetworksOwnRoutesAlwaysGoIn() {
        val own = OverlayRoutes.ownNetworks("100.72.139.145", 16, "netbird")
        assertEquals(listOf("100.72.139.145/16"), own)
        val choice = choose(listOf("100.72.0.0/16"), own, isAccepted = false)
        assertEquals(listOf("100.72.0.0/16"), choice.routes)
        assertEquals(OverlayRoutesState.OFF, choice.state)
    }

    @Test
    fun tailscalesWholeRangeIsItsOwn() {
        val own = OverlayRoutes.ownNetworks("100.91.98.86", 32, "tailscale")
        assertEquals(listOf("100.64.0.0/10"), own)
        assertEquals(
            listOf("100.64.0.0/10", "fd7a:115c:a1e0::/48"),
            choose(listOf("100.64.0.0/10", "fd7a:115c:a1e0::/48", "10.89.0.0/24"), own, isAccepted = false).routes,
        )
    }

    @Test
    fun everySubnetRouteGoesInWhileAcceptedAndNoneOverlaps() {
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        val routes = listOf("10.0.0.0/24", "172.16.5.0/24", "10.30.0.0/24")
        val choice = choose(routes, own)
        assertEquals(routes, choice.routes)
        assertEquals(OverlayRoutesState.ACCEPTED, choice.state)
        assertEquals(listOf("172.16.5.0/24", "10.30.0.0/24"), choice.accepted)
        assertEquals(listOf("10.0.0.0/24"), choose(routes, own, isAccepted = false).routes)
    }

    @Test
    fun aNetworkOfferingNoSubnetRouteIsAcceptedWithNone() {
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        val choice = choose(listOf("10.0.0.0/24", "0.0.0.0/0"), own)
        assertEquals(OverlayRoutesState.ACCEPTED, choice.state)
        assertEquals(emptyList<String>(), choice.accepted)
    }

    @Test
    fun aDefaultRouteNeverGoesInAndHoldsNothingBack() { // scan: allow
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        val choice = choose(listOf("0.0.0.0/0", "::/0", "10.0.0.0/24", "172.16.5.0/24"), own)
        assertEquals(listOf("10.0.0.0/24", "172.16.5.0/24"), choice.routes)
        assertEquals(OverlayRoutesState.ACCEPTED, choice.state)
    }

    @Test
    fun oneOverlappingRouteHoldsEverySubnetRouteBack() {
        val own = OverlayRoutes.ownNetworks("100.72.139.145", 16, "netbird")
        val routes = listOf("100.72.0.0/16", "192.168.0.0/16", "192.168.2.0/24", "10.30.0.0/24")
        val choice = choose(routes, own)
        assertEquals(listOf("100.72.0.0/16"), choice.routes)
        assertEquals(OverlayRoutesState.HELD, choice.state)
        assertEquals(emptyList<String>(), choice.accepted)
        assertEquals(listOf(OverlayRouteOverlap("192.168.0.0/16", "192.168.1.0/24", "wlan0")), choice.overlaps)
    }

    @Test
    fun eachOverlapNamesTheRouteThePhonesNetworkAndItsInterface() {
        val own = OverlayRoutes.ownNetworks("100.72.139.145", 16, "netbird")
        val local = wifi + OverlayLocalNetwork("rmnet0", "10.30.0.9/30")
        val choice = choose(listOf("192.168.1.128/25", "10.30.0.0/24"), own, local = local)
        assertEquals(
            listOf(
                OverlayRouteOverlap("192.168.1.128/25", "192.168.1.0/24", "wlan0"),
                OverlayRouteOverlap("10.30.0.0/24", "10.30.0.8/30", "rmnet0"),
            ),
            choice.overlaps,
        )
    }

    @Test
    fun theRoutesComeBackWhenThePhoneLeavesTheOverlappedNetwork() {
        val own = OverlayRoutes.ownNetworks("100.72.139.145", 16, "netbird")
        val routes = listOf("192.168.1.0/24", "192.168.2.0/24")
        assertEquals(OverlayRoutesState.HELD, choose(routes, own).state)
        val moved = choose(routes, own, local = listOf(OverlayLocalNetwork("wlan0", "10.20.30.40/24")))
        assertEquals(routes, moved.routes)
        assertEquals(OverlayRoutesState.ACCEPTED, moved.state)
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
    fun aSubnetRouteHoldingTheEnginesPeerStaysOutAndHoldsNothingBack() { // scan: allow
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        val choice = choose(
            listOf("10.0.0.0/24", "192.168.122.0/24", "10.89.0.0/24"),
            own,
            local = listOf(OverlayLocalNetwork("wlan0", "192.168.122.40/24")),
            underlay = listOf("192.168.122.179/32"),
        )
        assertEquals(listOf("10.0.0.0/24", "10.89.0.0/24"), choice.routes)
        assertEquals(OverlayRoutesState.ACCEPTED, choice.state)
        assertEquals(listOf("10.89.0.0/24"), choice.accepted)
    }

    @Test
    fun anUnreadableLocalAddressOverlapsNothing() {
        val own = OverlayRoutes.ownNetworks("10.0.0.2", 24, "easytier")
        val choice = choose(listOf("172.16.5.0/24"), own, local = listOf(OverlayLocalNetwork("wlan0", "fe80::1/64")))
        assertEquals(listOf("172.16.5.0/24"), choice.routes)
    }

    @Test
    fun aRangeOverlappingAPhonesNetworkNamesThatNetwork() {
        assertEquals(
            OverlayLocalNetwork("wlan0", "192.168.1.0/24"),
            OverlayRoutes.overlapping("192.168.0.0/16", wifi),
        )
        assertEquals(
            OverlayLocalNetwork("wlan0", "192.168.1.0/24"),
            OverlayRoutes.overlapping("192.168.1.5/32", wifi),
        )
        assertNull(OverlayRoutes.overlapping("100.88.0.0/16", wifi))
        assertNull(OverlayRoutes.overlapping("", wifi))
        assertNull(OverlayRoutes.overlapping("not a range", wifi))
    }
}
