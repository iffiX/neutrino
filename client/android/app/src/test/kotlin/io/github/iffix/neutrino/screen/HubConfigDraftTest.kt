package io.github.iffix.neutrino.screen

import io.github.iffix.neutrino.channel.ChannelOverlay
import io.github.iffix.neutrino.channel.HubPath
import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.channel.Samples
import io.github.iffix.neutrino.overlay.OverlayJob
import io.github.iffix.neutrino.overlay.OverlayLine
import io.github.iffix.neutrino.overlay.OverlayState
import org.junit.Assert.assertEquals
import org.junit.Test

class HubConfigDraftTest {
    private val binding = Samples.binding.copy(
        overlays = listOf(ChannelOverlay("netbird"), ChannelOverlay("easytier")),
        overlayChoice = "easytier",
        isAutoConnect = true,
    )
    private val paths = listOf(HubPath("lan", "a:1"), HubPath("direct", "b:1", isEnabled = false))

    @Test
    fun theDialogOpensOnThePathsSwitchedOffThePickedNetworkAndConnectAtStart() {
        val draft = HubConfigDraft.of(HubView(binding, paths = paths))
        assertEquals(HubConfigDraft(setOf("direct"), "easytier", isConnected = false, isAutoConnect = true), draft)
    }

    @Test
    fun aNetworkOnOrConnectingIsTheOneShownAndConnectIsOn() {
        val on = HubView(binding, overlay = OverlayLine(OverlayState.ON, "netbird"))
        assertEquals("netbird", HubConfigDraft.of(on).network)
        assertEquals(true, HubConfigDraft.of(on).isConnected)
        val connecting = HubView(binding, overlay = OverlayLine(network = "netbird", job = OverlayJob.CONNECTING))
        assertEquals(true, HubConfigDraft.of(connecting).isConnected)
        val stopping =
            HubView(binding, overlay = OverlayLine(OverlayState.ON, "netbird", job = OverlayJob.DISCONNECTING))
        assertEquals(false, HubConfigDraft.of(stopping).isConnected)
    }

    @Test
    fun aHubWithNoChoiceTakesItsFirstNetwork() {
        val draft = HubConfigDraft.of(HubView(binding.copy(overlayChoice = "")))
        assertEquals("netbird", draft.network)
        assertEquals("", HubConfigDraft.of(HubView(Samples.binding)).network)
    }
}
