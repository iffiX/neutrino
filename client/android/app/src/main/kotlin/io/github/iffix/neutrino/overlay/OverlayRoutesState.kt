package io.github.iffix.neutrino.overlay

/** What the routes switch gives on the network in use. */
enum class OverlayRoutesState {
    /** The switch is off: no subnet route goes in. */
    OFF,

    /** The switch is on and no subnet route overlaps a network of the phone's: every one goes in. */
    ACCEPTED,

    /** The switch is on and a subnet route overlaps a network of the phone's: none goes in. */
    HELD,
}
