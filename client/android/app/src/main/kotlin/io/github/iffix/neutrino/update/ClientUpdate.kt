package io.github.iffix.neutrino.update

import io.github.iffix.neutrino.channel.ChannelResult

/**
 * The app's own update: the state document's `client_update`.
 *
 * @property version The newest release's version when it is newer than this app, else empty.
 * @property job The step that runs.
 * @property checkedAt When the last check ended, in seconds since the epoch; null before the first.
 * @property download The update's numbers until the system's installer has the package, else null.
 * @property lastError The code the last check or update ended in, kept until the next press.
 */
data class ClientUpdate(
    val version: String = "",
    val job: ClientUpdateJob = ClientUpdateJob.NONE,
    val checkedAt: Double? = null,
    val download: UpdateDownload? = null,
    val lastError: ChannelResult.Refused? = null,
)
