package io.github.iffix.neutrino.overlay

/**
 * Which of an engine's routes go into the phone's VPN, and why the subnet routes do or do not.
 *
 * @property routes The routes that go in, in the order asked.
 * @property state What the routes switch gives.
 * @property accepted The subnet routes that go in, while [state] is [OverlayRoutesState.ACCEPTED].
 * @property overlaps Each subnet route that overlaps a network of the phone's, while [state] is
 *   [OverlayRoutesState.HELD].
 */
data class OverlayRouteChoice(
    val routes: List<String>,
    val state: OverlayRoutesState,
    val accepted: List<String> = emptyList(),
    val overlaps: List<OverlayRouteOverlap> = emptyList(),
)
