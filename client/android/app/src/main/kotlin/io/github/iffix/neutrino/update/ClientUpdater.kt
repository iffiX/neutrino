package io.github.iffix.neutrino.update

import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.CLIENT_UPDATE_APK_NAME
import io.github.iffix.neutrino.CLIENT_UPDATE_CHECKSUMS_NAME
import io.github.iffix.neutrino.CLIENT_UPDATE_CHECK_INTERVAL_H
import io.github.iffix.neutrino.CLIENT_UPDATE_RETRY_COUNT
import io.github.iffix.neutrino.CLIENT_UPDATE_RETRY_FIRST_S
import io.github.iffix.neutrino.CLIENT_UPDATE_SPEED_TELLS
import io.github.iffix.neutrino.CLIENT_UPDATE_TELL_MILLIS
import io.github.iffix.neutrino.ReleaseSite
import io.github.iffix.neutrino.channel.ChannelResult
import java.io.File
import java.util.UUID
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.getAndUpdate
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull

/**
 * The app's own update. The release sites' `latest.json` is read at start, every 24 hours and at
 * Check for updates, and the version kept when it is newer than this app. A read at start or on the
 * 24 hours that fails is tried again after 10 seconds, doubling, five times, the job checking and no
 * error shown until the last try; a press during a wait reads at once and ends the job with that read. Update reads the release's
 * `SHA256SUMS` and its APK from the same sites, checks the APK's digest, and hands it to the system's
 * package installer, which asks the person once to allow installs from the app and to confirm each
 * install. A cancel before the installer has the APK leaves the state as it was before the press. A
 * build that stamped no site checks nothing, and says `update_not_packaged`.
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
    private val presses = Channel<Unit>(Channel.CONFLATED)
    private var updateRun: Job? = null

    @Volatile
    private var isRetryWaiting = false

    /** The update as the Settings page draws it. */
    val state: StateFlow<ClientUpdate> = current.asStateFlow()

    /**
     * Remove the last update's download, then check now and every 24 hours while the app runs, a failed
     * read tried again after `CLIENT_UPDATE_RETRY_FIRST_S`, doubling, `CLIENT_UPDATE_RETRY_COUNT` times.
     */
    fun start() {
        directory.deleteRecursively()
        if (sites.isEmpty()) {
            current.update { it.copy(lastError = ChannelResult.refused(CODE_NOT_PACKAGED)) }
            return
        }
        scope.launch {
            while (isActive) {
                if (begin(ClientUpdateJob.CHECKING)) checkWithRetries()
                delay(CLIENT_UPDATE_CHECK_INTERVAL_H * 3600 * 1000)
            }
        }
    }

    /**
     * Press Check for updates: read `latest.json` now. During a wait to try a scheduled check again, that
     * check reads now; another press while a step runs is dropped.
     */
    fun startCheck() {
        if (sites.isEmpty()) {
            current.update { it.copy(lastError = ChannelResult.refused(CODE_NOT_PACKAGED)) }
            return
        }
        if (isRetryWaiting) {
            presses.trySend(Unit)
            return
        }
        if (!begin(ClientUpdateJob.CHECKING)) return
        scope.launch { endCheck(read()) }
    }

    /** Press Update to the newer version: fetch, check and install it. A press while a step runs is dropped. */
    fun startUpdate() {
        val version = current.value.version
        if (version.isEmpty() || !begin(ClientUpdateJob.UPDATING)) return
        updateRun = scope.launch { update(version) }
    }

    /**
     * Press Cancel: end the update while it downloads. Its thread ends by itself and removes what it
     * downloaded. Once the installer has the APK it is too late, and the press is dropped.
     */
    fun cancelUpdate() {
        val before = current.getAndUpdate {
            if (it.download == null) it else it.copy(job = ClientUpdateJob.NONE, download = null)
        }
        if (before.download != null) updateRun?.cancel()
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

    /** Read until a read answers, the last try fails or a press during a wait reads once more; then end the job. */
    private suspend fun checkWithRetries() {
        var waitS = CLIENT_UPDATE_RETRY_FIRST_S
        var answer = read()
        var tries = 0
        while (answer is ChannelResult.Refused && tries < CLIENT_UPDATE_RETRY_COUNT) {
            tries += 1
            Log.i(CLIENT_LOG_TAG, "update: no site answered; again in $waitS s")
            presses.tryReceive()
            isRetryWaiting = true
            val isPressed = try {
                withTimeoutOrNull(waitS * 1000) { presses.receive() } != null
            } finally {
                isRetryWaiting = false
            }
            answer = read()
            if (isPressed) break
            waitS *= 2
        }
        endCheck(answer)
    }

    private suspend fun read(): ChannelResult<ByteArray> =
        fetcher.document(sites.map { it.latest }) { ReleaseFiles.latestOf(it) != null }

    /** End the check's job with what its last read found. */
    private fun endCheck(answer: ChannelResult<ByteArray>) {
        val now = clock() / 1000.0
        when (answer) {
            is ChannelResult.Refused -> current.update {
                it.copy(job = ClientUpdateJob.NONE, checkedAt = now, lastError = answer)
            }

            is ChannelResult.Ok -> {
                val (latestTag, version) = ReleaseFiles.latestOf(answer.value) ?: return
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
            }
        }
    }

    private suspend fun update(version: String) {
        val folder = File(directory, UUID.randomUUID().toString())
        try {
            val fetched = coroutineScope {
                val progress = FileProgress()
                val teller = launch { tell(progress) }
                fetch(version, folder, progress).also { teller.cancel() }
            }
            val before = current.getAndUpdate { it.copy(download = null) }
            if (before.download == null) return
            val outcome = when (fetched) {
                is ChannelResult.Refused -> fetched
                is ChannelResult.Ok -> install(fetched.value)
            }
            current.update { it.copy(job = ClientUpdateJob.NONE, lastError = outcome as? ChannelResult.Refused) }
        } finally {
            folder.deleteRecursively()
        }
    }

    /** Read the release's digests, then fetch and check its APK. */
    private suspend fun fetch(version: String, folder: File, progress: FileProgress): ChannelResult<File> {
        val files = sites.map { it.files.replace(TAG_FIELD, tag).trimEnd('/') }
        val name = CLIENT_UPDATE_APK_NAME.replace(VERSION_FIELD, version)
        val sums = fetcher.document(files.map { "$it/$CLIENT_UPDATE_CHECKSUMS_NAME" }) {
            ReleaseFiles.isListing(String(it, Charsets.UTF_8))
        }
        if (sums is ChannelResult.Refused) return sums
        val listing = String((sums as ChannelResult.Ok).value, Charsets.UTF_8)
        val digest = ReleaseFiles.digestOf(listing, name)
            ?: return ChannelResult.refused("update_no_package", "os" to os, "arch" to arch)
        val apk = File(folder, name)
        return when (val fetched = fetcher.download(files.map { "$it/$name" }, apk, digest, progress)) {
            is ChannelResult.Refused -> fetched
            is ChannelResult.Ok -> ChannelResult.Ok(apk)
        }
    }

    /** Put the download's numbers in the state while it runs, its speed taken over the last seconds. */
    private suspend fun tell(progress: FileProgress) {
        val received = ArrayDeque<Long>()
        while (true) {
            received.addLast(progress.receivedBytes)
            if (received.size > CLIENT_UPDATE_SPEED_TELLS + 1) received.removeFirst()
            val spanMillis = (received.size - 1).coerceAtLeast(1) * CLIENT_UPDATE_TELL_MILLIS
            val speed = (received.last() - received.first()).coerceAtLeast(0) * 1000 / spanMillis
            current.update {
                if (it.download == null) {
                    it
                } else {
                    it.copy(
                        download = UpdateDownload(progress.site, received.last(), progress.totalBytes, speed),
                    )
                }
            }
            delay(CLIENT_UPDATE_TELL_MILLIS)
        }
    }

    private fun begin(job: ClientUpdateJob): Boolean {
        var isStarted = false
        current.update {
            if (it.job != ClientUpdateJob.NONE) {
                it
            } else {
                isStarted = true
                it.copy(
                    job = job,
                    lastError = null,
                    download = if (job == ClientUpdateJob.UPDATING) UpdateDownload() else null,
                )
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
