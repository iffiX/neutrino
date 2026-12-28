package io.github.iffix.neutrino.remote_desktop

import io.github.iffix.neutrino.channel.ChannelResult
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class RemoteDesktopReconnectTest {
    private var now = 0L
    private val reconnect = RemoteDesktopReconnect { now }
    private val closed = ChannelResult.refused("rdp_closed", "reason" to "Reset by the peer")

    @Test
    fun aConnectionThatNeverShowedIsNotDialledAgain() {
        assertFalse(reconnect.isRetried(closed))
    }

    @Test
    fun anEndAfterThePictureShowedIsDialledAgainForTenSeconds() {
        reconnect.shown()
        now = 1_000
        assertTrue(reconnect.isRetried(closed))
        now = 10_999
        assertTrue(reconnect.isRetried(closed))
        now = 11_000
        assertFalse(reconnect.isRetried(closed))
    }

    @Test
    fun thePictureShownAgainStartsANewWindow() {
        reconnect.shown()
        now = 1_000
        assertTrue(reconnect.isRetried(closed))
        now = 9_000
        reconnect.shown()
        now = 18_000
        assertTrue(reconnect.isRetried(closed))
    }

    @Test
    fun aRefusedPasswordIsNeverTriedAgain() {
        reconnect.shown()
        assertFalse(reconnect.isRetried(ChannelResult.refused("rdp_login_failed")))
    }
}
