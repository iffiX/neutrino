package io.github.iffix.neutrino.screen

import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.overlay.OverlayJob
import io.github.iffix.neutrino.overlay.OverlayState

/**
 * What a hub's Configure holds: as the hub stands when it opens, then as the person changes it.
 *
 * @property disabledPaths The paths switched off.
 * @property network The virtual network's engine picked.
 * @property isConnected Whether Connect is on: the network on, or connecting.
 * @property isAutoConnect Whether Connect at start is on.
 */
data class HubConfigDraft(
    val disabledPaths: Set<String>,
    val network: String,
    val isConnected: Boolean,
    val isAutoConnect: Boolean,
) {
    companion object {
        /**
         * The dialog as it opens on a hub.
         *
         * @param hub The hub.
         * @return What the hub holds now.
         */
        fun of(hub: HubView): HubConfigDraft {
            val line = hub.overlay
            val networks = hub.binding.overlays
            val network = line.network.takeIf { line.state != OverlayState.OFF || line.job != OverlayJob.NONE }
                ?: networks.firstOrNull { it.provider == hub.binding.overlayChoice }?.provider
                ?: networks.firstOrNull()?.provider.orEmpty()
            return HubConfigDraft(
                disabledPaths = hub.paths.filterNot { it.isEnabled }.map { it.path }.toSet(),
                network = network,
                isConnected = line.job == OverlayJob.CONNECTING ||
                    (line.state == OverlayState.ON && line.job != OverlayJob.DISCONNECTING),
                isAutoConnect = hub.binding.isAutoConnect,
            )
        }
    }
}
