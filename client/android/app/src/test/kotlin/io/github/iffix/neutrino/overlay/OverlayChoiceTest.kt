package io.github.iffix.neutrino.overlay

import io.github.iffix.neutrino.channel.ChannelOverlay
import io.github.iffix.neutrino.channel.Samples
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class OverlayChoiceTest {
    private val netbird = ChannelOverlay(provider = "netbird", setupKey = "k", fqdn = "hub.netbird.cloud")
    private val easytier = ChannelOverlay(
        provider = "easytier",
        networkName = "n",
        networkSecret = "s",
        peer = "tcp://p:1",
        hubAddress = "10.126.126.1",
    )
    private val both = Samples.binding.copy(overlays = listOf(netbird, easytier))

    @Test
    fun withNoPickTheHubsFirstIsJoined() {
        assertEquals(netbird, OverlayChoice.preferred(both))
    }

    @Test
    fun thePickedNetworkIsJoined() {
        assertEquals(easytier, OverlayChoice.preferred(both.copy(overlayChoice = "easytier")))
    }

    @Test
    fun aPickTheHubNoLongerPublishesFallsBackToTheFirst() {
        assertEquals(netbird, OverlayChoice.preferred(both.copy(overlayChoice = "wireguard")))
    }

    @Test
    fun noNetworkIsNothing() {
        assertNull(OverlayChoice.preferred(both.copy(overlays = emptyList())))
    }

    @Test
    fun theHubsAddressOnANetworkTakesThePortOfItsFirstTcpAddress() {
        assertEquals("tcp://100.88.0.1:8443", OverlayChoice.hubUrl(both, netbird.copy(hubAddress = "100.88.0.1")))
        assertEquals("tcp://10.126.126.1:8443", OverlayChoice.hubUrl(both, easytier))
        val tunnelled = both.copy(
            gatewayUrl = "cf://hub.example.com",
            gatewayUrls = listOf("cf://hub.example.com", "tcp://192.168.100.1:9443"),
        )
        assertEquals("tcp://10.126.126.1:9443", OverlayChoice.hubUrl(tunnelled, easytier))
    }

    @Test
    fun withNoHubAddressNetBirdTakesAListedAddressInsideItsNetworkAndNeverTheName() {
        assertEquals("tcp://100.72.4.1:8443", OverlayChoice.hubUrl(both, netbird))
        val lanOnly = both.copy(gatewayUrls = listOf("tcp://192.168.100.1:8443"))
        assertEquals("", OverlayChoice.hubUrl(lanOnly, netbird))
    }

    @Test
    fun withNoHubAddressEasyTierTakesAListedAddressInsideThePhonesNetwork() {
        val listed = both.copy(gatewayUrls = both.gatewayUrls + "tcp://10.126.126.1:8443")
        val bare = easytier.copy(hubAddress = "")
        assertEquals("tcp://10.126.126.1:8443", OverlayChoice.hubUrl(listed, bare, "10.126.126.9", 24))
        assertEquals("", OverlayChoice.hubUrl(listed, bare, "10.144.0.9", 24))
    }

    @Test
    fun theHubAddressComesBeforeAListedAddressInsideTheNetwork() {
        val listed = both.copy(gatewayUrls = both.gatewayUrls + "tcp://10.126.126.2:8443")
        assertEquals("tcp://10.126.126.1:8443", OverlayChoice.hubUrl(listed, easytier, "10.126.126.9", 24))
    }

    @Test
    fun anAddressTheHubListsOnThatHostIsTakenAsItIs() {
        val listed = both.copy(gatewayUrls = both.gatewayUrls + "tcp://10.126.126.1:9443")
        assertEquals("tcp://10.126.126.1:9443", OverlayChoice.hubUrl(listed, easytier))
    }

    @Test
    fun aNetworkThatNamesNoHubAddressHasNone() {
        assertEquals("", OverlayChoice.hubUrl(both, easytier.copy(hubAddress = "")))
    }
}
