package io.github.iffix.neutrino.channel

import io.github.iffix.neutrino.binding.HubBinding
import io.github.iffix.neutrino.overlay.OverlayLine
import io.github.iffix.neutrino.path_test.PathTest
import io.github.iffix.neutrino.path_test.PathTestRun
import io.github.iffix.neutrino.usage.HubUsage

/**
 * One hub as every screen reads it: the binding, where its session stands, what its last state
 * published, its virtual network, and the jobs running on it.
 *
 * @property binding The binding as kept.
 * @property connection Where the session stands.
 * @property waitReason What the row waits for while [connection] is waiting, null otherwise.
 * @property waitRefusal The code behind [waitReason], null when none came with it.
 * @property nextRoundAtMillis When the next round starts, in the session's clock; 0 when no countdown runs.
 * @property software What the hub's welcome named, such as `neutrino_hub/0.5.0`.
 * @property services The published list.
 * @property apps The apps the published `web`, `port` and `ssh` entries belong to.
 * @property terminals The machines this phone may open a shell on.
 * @property connectedAddress The address the live session runs on, empty while down.
 * @property hasConnected Whether the hub welcomed this phone since the app started.
 * @property droppedAtMillis When the open session last closed, in the session's clock; 0 while open or before the first.
 * @property jobs The actions running on the hub.
 * @property jobError The code of a leave whose binding could not be forgotten here, or of a failed Panel, kept
 *   until the next press on the row or a refresh.
 * @property overlay The hub's virtual network.
 * @property reachedThrough The way the session reached the hub as its last state named it, empty before the first.
 * @property rttMs The last round trip from this phone's ping to the hub's pong, in milliseconds; null before
 *   the first pong and while the session is not open.
 * @property isPanelAllowed Whether the hub's last state lets this phone open its panel.
 * @property panelForward The loopback number the panel's forward listens on, 0 while it has none.
 * @property hubOs The hub's system as its welcome names it, `linux`, `darwin` or `windows`; empty before the first.
 * @property connectedAt When the live session's welcome came, in seconds since the epoch; null while not connected.
 * @property sessionUpBytes What the live session carried to the hub, as this app counted it.
 * @property sessionDownBytes What it carried from the hub.
 * @property paths Every path the hub has, in rank order, with what each did in the last round.
 * @property lastRoundAt When the last round ended, in seconds since the epoch; null before the first.
 * @property rttHistory The heartbeats of the last 10 minutes, oldest first; empty while not connected.
 * @property usageToday The bytes carried through the hub since local midnight.
 * @property test The last finished performance test, null before the first.
 * @property testRun The performance test that runs, null when none.
 */
data class HubView(
    val binding: HubBinding,
    val connection: HubConnection = HubConnection.CONNECTING,
    val waitReason: HubWaitReason? = null,
    val waitRefusal: ChannelResult.Refused? = null,
    val nextRoundAtMillis: Long = 0,
    val software: String = "",
    val services: List<ChannelServiceEntry> = emptyList(),
    val apps: List<ChannelApp> = emptyList(),
    val terminals: List<ChannelTerminal> = emptyList(),
    val connectedAddress: String = "",
    val hasConnected: Boolean = false,
    val droppedAtMillis: Long = 0,
    val jobs: HubJobs = HubJobs(),
    val jobError: ChannelResult.Refused? = null,
    val overlay: OverlayLine = OverlayLine(),
    val reachedThrough: String = "",
    val rttMs: Long? = null,
    val isPanelAllowed: Boolean = false,
    val panelForward: Int = 0,
    val hubOs: String = "",
    val connectedAt: Double? = null,
    val sessionUpBytes: Long = 0,
    val sessionDownBytes: Long = 0,
    val paths: List<HubPath> = emptyList(),
    val lastRoundAt: Double? = null,
    val rttHistory: List<HubHeartbeat> = emptyList(),
    val usageToday: HubUsage = HubUsage(),
    val test: PathTest? = null,
    val testRun: PathTestRun? = null,
) {
    /** When the last session ended, in seconds since the epoch; null while connected and before any session. */
    val lastConnectedAt: Double?
        get() = if (isConnected) null else binding.lastConnectedAt

    /** The way the live session, or else the last one, reached the hub; empty before the first. */
    val lastReachedThrough: String
        get() = reachedThrough.ifEmpty { binding.lastReachedThrough }

    /** Whether the session is open and the hub serves this phone. */
    val isConnected: Boolean
        get() = connection == HubConnection.CONNECTED

    /** Whether nothing runs any more and Leave is the row's one action: the ticket refused, or the binding unknown. */
    val isLeaveOnly: Boolean
        get() = waitReason == HubWaitReason.JOIN_REFUSED || waitReason == HubWaitReason.UNKNOWN_DEVICE

    /** Whether the hub switched this client off. */
    val isDisabled: Boolean
        get() = waitReason == HubWaitReason.DISABLED

    /**
     * The published entries of one type, empty unless the hub serves this phone.
     *
     * @param type `web`, `port`, `ai`, `file` or `rdp`.
     * @return The entries.
     */
    fun servicesOf(type: String): List<ChannelServiceEntry> =
        if (isConnected) services.filter { it.type == type } else emptyList()
}
