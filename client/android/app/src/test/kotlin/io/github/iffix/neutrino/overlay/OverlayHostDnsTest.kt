package io.github.iffix.neutrino.overlay

import java.net.InetAddress
import org.junit.Assert.assertEquals
import org.junit.Test

class OverlayHostDnsTest {
    private fun servers(vararg literals: String): List<InetAddress> = literals.map { InetAddress.getByName(it) }

    @Test
    fun theNetworksServersAreHandedOverInTheirOrder() {
        assertEquals(
            listOf("192.168.12.1", "2607:fb90:0:0:0:0:0:1"),
            OverlayHostDns.addresses(servers("192.168.12.1", "2607:fb90::1")),
        )
    }

    @Test
    fun aLinkLocalServerGivesWayToARoutableOne() {
        assertEquals(
            listOf("192.168.12.1"),
            OverlayHostDns.addresses(servers("fe80::ca99:b2ff:fef4:54c9", "192.168.12.1")),
        )
    }

    @Test
    fun linkLocalServersAloneAreKept() {
        assertEquals(listOf("fe80:0:0:0:0:0:0:1"), OverlayHostDns.addresses(servers("fe80::1")))
    }

    @Test
    fun aServerListedTwiceIsHandedOverOnce() {
        assertEquals(listOf("10.0.0.1"), OverlayHostDns.addresses(servers("10.0.0.1", "10.0.0.1")))
    }

    @Test
    fun noLinkIsNoServers() {
        assertEquals(emptyList<String>(), OverlayHostDns.ofLink(null))
    }
}
