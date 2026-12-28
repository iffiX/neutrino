package io.github.iffix.neutrino.remote_desktop

import io.github.iffix.neutrino.RDP_RECONNECT_WINDOW_MILLIS
import io.github.iffix.neutrino.channel.ChannelResult

/**
 * Whether the viewer dials a machine again after its connection ended: only once the connection
 * showed a picture, only for an end the machine gave, `rdp_closed`, and only within
 * [RDP_RECONNECT_WINDOW_MILLIS] of the first end since the picture last showed. A machine whose
 * desktop goes away for a moment, a login that ends the login screen's session among them, is
 * shown again with no press; a refused password is never tried again.
 *
 * @param clock The time in milliseconds.
 */
class RemoteDesktopReconnect(private val clock: () -> Long) {
    private var hasShown = false
    private var firstEndAt: Long? = null

    /** The picture shows: the next end starts a new window. */
    fun shown() {
        hasShown = true
        firstEndAt = null
    }

    /**
     * The connection ended.
     *
     * @param refusal Why.
     * @return Whether the viewer dials again.
     */
    fun isRetried(refusal: ChannelResult.Refused): Boolean {
        if (!hasShown || refusal.code != RDP_CLOSED_CODE) return false
        val now = clock()
        val first = firstEndAt ?: now.also { firstEndAt = it }
        return now - first < RDP_RECONNECT_WINDOW_MILLIS
    }

    private companion object {
        const val RDP_CLOSED_CODE = "rdp_closed"
    }
}
