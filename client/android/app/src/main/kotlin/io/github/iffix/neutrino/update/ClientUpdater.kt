package io.github.iffix.neutrino.update

import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.CLIENT_UPDATE_APK_NAME
import io.github.iffix.neutrino.CLIENT_UPDATE_CHECKSUMS_NAME
import io.github.iffix.neutrino.CLIENT_UPDATE_CHECK_INTERVAL_H
import io.github.iffix.neutrino.CLIENT_UPDATE_RETRY_COUNT
import io.github.iffix.neutrino.CLIENT_UPDATE_RETRY_FIRST_S
import io.github.iffix.neutrino.ReleaseSite
import io.github.iffix.neutrino.channel.ChannelResult
import java.io.File
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

/**
 * The app's own update. The release sites' `latest.json` is read at start, every 24 hours and at
 * Check for updates, and the version kept when it is newer than this app. A read at start or on the
 * 24 hours that fails is tried again after 10 seconds, doubling, five times. Update reads the release's
 * `SHA256SUMS` and its APK from the same sites, checks the APK's digest, and hands it to the system's
 * package installer, which asks the person once to allow installs from the app and to confirm each
 * install. A build that stamped no site checks nothing, and says `update_not_packaged`.
 *
 * @param sites The release sites.
 * @param currentVersion This app's version.
 * @param os This app's system, as an update's refusal names it.
 * @param arch This phone's architecture.
 * @param fetcher How the sites are read.
 * @param install Hands a checked APK to the system's installer; the refusal when it could not.
 * @param directory Where the APK is downloaded to.
 * @param scope Where the checks and the update run.
 * @param clock The time in milliseconds.
 */
class ClientUpdater(
    private val sites: List<ReleaseSite>,
    private val currentVersion: String,
    private val os: String,
    private val arch: String,
    private val fetcher: UpdateFetcher,
    private val install: (File) -> ChannelResult<Unit>,
    private val directory: File,
    private val scope: CoroutineScope,
    private val clock: () -> Long = System::currentTimeMillis,
) {
    private val current = MutableStateFlow(ClientUpdate())
    private var tag = ""

    /** The update as the Settings page draws it. */
    val state: StateFlow<ClientUpdate> = current.asStateFlow()

    /**
     * Remove the last update's download, then check now and every 24 hours while the app runs, a failed
     * check tried again after `CLIENT_UPDATE_RETRY_FIRST_S`, doubling, `CLIENT_UPDATE_RETRY_COUNT` times.
     */
    fun start() {
        directory.deleteRecursively()
        if (sites.isEmpty()) {
            current.update { it.copy(lastError = ChannelResult.refused(CODE_NOT_PACKAGED)) }
            return
        }
        scope.launch {
            while (isActive) {
                var waitS = CLIENT_UPDATE_RETRY_FIRST_S
                var tries = 0
                while (!check() && tries < CLIENT_UPDATE_RETRY_COUNT) {
                    delay(waitS * 1000)
                    waitS *= 2
                    tries += 1
                }
                delay(CLIENT_UPDATE_CHECK_INTERVAL_H * 3600 * 1000)
            }
        }
    }

    /** Press Check for updates: read `latest.json` now. A press while a step runs is dropped. */
    fun startCheck() {
        if (sites.isEmpty()) {
            current.update { it.copy(lastError = ChannelResult.refused(CODE_NOT_PACKAGED)) }
            return
        }
        if (!begin(ClientUpdateJob.CHECKING)) return
        scope.launch { checkNow() }
    }

    /** Press Update to the newer version: fetch, check and install it. A press while a step runs is dropped. */
    fun startUpdate() {
        val version = current.value.version
        if (version.isEmpty() || !begin(ClientUpdateJob.UPDATING)) return
        scope.launch { update(version) }
    }

    /**
     * The system's installer ended the install with a failure.
     *
     * @param refusal `update_declined` when the person did not allow or confirm it, else
     *   `update_install_failed {exit_code}`.
     */
    fun installFailed(refusal: ChannelResult.Refused) {
        Log.i(CLIENT_LOG_TAG, "update: the system did not install the update: ${refusal.code} ${refusal.params}")
        current.update { it.copy(lastError = refusal) }
    }

    /** A check on the app's own turn; false when no site answered. A turn a running step holds counts as done. */
    private suspend fun check(): Boolean {
        if (!begin(ClientUpdateJob.CHECKING)) return true
        return checkNow()
    }

    /** Read `latest.json` and end the job; whether a site answered. */
    private suspend fun checkNow(): Boolean {
        val answer = fetcher.document(sites.map { it.latest }) { ReleaseFiles.latestOf(it) != null }
        val now = clock() / 1000.0
        when (answer) {
            is ChannelResult.Refused -> {
                current.update { it.copy(job = ClientUpdateJob.NONE, checkedAt = now, lastError = answer) }
                return false
            }

            is ChannelResult.Ok -> {
                val (latestTag, version) = ReleaseFiles.latestOf(answer.value) ?: return false
                val isNewer = ReleaseFiles.isNewer(version, currentVersion)
                tag = latestTag
                Log.i(CLIENT_LOG_TAG, "update: the newest release is $version; this app is $currentVersion")
                current.update {
                    it.copy(
                        version = if (isNewer) version else "",
                        job = ClientUpdateJob.NONE,
                        checkedAt = now,
                        lastError = null,
                    )
                }
                return true
            }
        }
    }

    private suspend fun update(version: String) {
        val files = sites.map { it.files.replace(TAG_FIELD, tag).trimEnd('/') }
        val name = CLIENT_UPDATE_APK_NAME.replace(VERSION_FIELD, version)
        val sums = fetcher.document(files.map { "$it/$CLIENT_UPDATE_CHECKSUMS_NAME" }) {
            ReleaseFiles.isListing(String(it, Charsets.UTF_8))
        }
        val outcome = when (sums) {
            is ChannelResult.Refused -> sums

            is ChannelResult.Ok -> {
                val digest = ReleaseFiles.digestOf(String(sums.value, Charsets.UTF_8), name)
                if (digest == null) {
                    ChannelResult.refused("update_no_package", "os" to os, "arch" to arch)
                } else {
                    val apk = File(directory, name)
                    when (val fetched = fetcher.download(files.map { "$it/$name" }, apk, digest)) {
                        is ChannelResult.Refused -> fetched
                        is ChannelResult.Ok -> install(apk)
                    }
                }
            }
        }
        current.update { it.copy(job = ClientUpdateJob.NONE, lastError = outcome as? ChannelResult.Refused) }
    }

    private fun begin(job: ClientUpdateJob): Boolean {
        var isStarted = false
        current.update {
            if (it.job != ClientUpdateJob.NONE) {
                it
            } else {
                isStarted = true
                it.copy(job = job, lastError = null)
            }
        }
        if (!isStarted) Log.i(CLIENT_LOG_TAG, "update: a step runs; the press is dropped")
        return isStarted
    }

    private companion object {
        const val TAG_FIELD = "{tag}"
        const val CODE_NOT_PACKAGED = "update_not_packaged"
        const val VERSION_FIELD = "{version}"
    }
}
