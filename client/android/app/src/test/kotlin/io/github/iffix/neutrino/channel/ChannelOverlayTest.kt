package io.github.iffix.neutrino.channel

import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ChannelOverlayTest {
    @Test
    fun aNetBirdObjectIsUsableWithItsSetupKey() {
        val overlay = ChannelOverlay(provider = "netbird", setupKey = "k", fqdn = "hub.netbird.cloud")
        assertTrue(overlay.isUsable)
        assertFalse(overlay.copy(setupKey = " ").isUsable)
        assertEquals("NetBird", overlay.title)
    }

    @Test
    fun aTailscaleObjectIsUsableWithItsTailnetAndNoKey() {
        val overlay =
            ChannelOverlay(provider = "tailscale", tailnet = "tail1234.ts.net", hubAddress = "100.101.102.103")
        assertTrue(overlay.isUsable)
        assertFalse(overlay.copy(tailnet = "").isUsable)
        assertEquals("Tailscale", overlay.title)
    }

    @Test
    fun aLinksTailscaleKeyStaysWhenTheStateSendsNone() {
        val linked = ChannelOverlay(provider = "tailscale", tailnet = "tail1234.ts.net", authKey = "k1")
        val state = linked.copy(authKey = "")
        assertEquals(listOf(linked), withLinkKeys(listOf(state), listOf(linked)))
        val other = state.copy(tailnet = "tail9999.ts.net")
        assertEquals(listOf(other), withLinkKeys(listOf(other), listOf(linked)))
        val fresh = state.copy(authKey = "k2")
        assertEquals(listOf(fresh), withLinkKeys(listOf(fresh), listOf(linked)))
    }

    @Test
    fun theHubsRangeIsReadAndEmptyWhenTheHubSendsNone() {
        val named = buildJsonObject {
            put("provider", JsonPrimitive("netbird"))
            put("setup_key", JsonPrimitive("k"))
            put("hub_network", JsonPrimitive("100.88.0.0/16"))
        }
        val bare = buildJsonObject {
            put("provider", JsonPrimitive("netbird"))
            put("setup_key", JsonPrimitive("k"))
        }
        val overlays = EnrollmentLink.cleanOverlays(
            buildJsonArray {
                add(named)
                add(bare)
            },
        )
        assertEquals(listOf("100.88.0.0/16", ""), overlays.map { it.hubNetwork })
    }

    @Test
    fun anUnknownProviderIsNotUsableAndGoesByItsName() {
        val overlay = ChannelOverlay(provider = "wireguard")
        assertFalse(overlay.isUsable)
        assertEquals("wireguard", overlay.title)
    }
}
