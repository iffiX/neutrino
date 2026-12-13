package io.github.iffix.neutrino.screen

import io.github.iffix.neutrino.channel.ChannelServiceEntry
import io.github.iffix.neutrino.channel.HubConnection
import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.channel.HubWaitReason
import io.github.iffix.neutrino.channel.Samples
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class FilesScreenTest {
    private val hub = HubView(Samples.binding, HubConnection.CONNECTED)

    private fun share(isHealthy: Boolean?) = ChannelServiceEntry("smb_s1", "file", "lab_share", isHealthy = isHealthy)

    @Test
    fun anUnreachableShareSaysWhyOpenInFilesIsDisabled() {
        assertEquals("ui.reason.unhealthy", openInFilesReasonKey(hub, share(isHealthy = false)))
    }

    @Test
    fun aReachableOrUnprobedShareHasNoReason() {
        assertNull(openInFilesReasonKey(hub, share(isHealthy = true)))
        assertNull(openInFilesReasonKey(hub, share(isHealthy = null)))
    }

    @Test
    fun aShareOfADisabledHubSaysWhyOpenInFilesIsDisabled() {
        val disabled = hub.copy(waitReason = HubWaitReason.DISABLED)
        assertEquals("ui.reason.disabled", openInFilesReasonKey(disabled, share(isHealthy = true)))
    }
}
