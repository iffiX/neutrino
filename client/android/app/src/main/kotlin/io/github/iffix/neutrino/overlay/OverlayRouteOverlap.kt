package io.github.iffix.neutrino.overlay

/**
 * One offered subnet route that overlaps a network the phone is on outside the VPN.
 *
 * @property route The route, as `address/prefix`.
 * @property network The phone's network it overlaps, as `address/prefix` with the host bits cleared.
 * @property name The interface that holds that network.
 */
data class OverlayRouteOverlap(val route: String, val network: String, val name: String) {
    /** The parameters of the words `ui.settings.overlay_route_overlap`. */
    val wordParams: Map<String, String>
        get() = mapOf("route" to route, "network" to network, "name" to name)
}
