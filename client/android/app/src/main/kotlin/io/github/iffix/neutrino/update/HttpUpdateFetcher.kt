package io.github.iffix.neutrino.update

import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.CLIENT_UPDATE_DOCUMENT_BYTES_MAX
import io.github.iffix.neutrino.CLIENT_UPDATE_PROBE_BYTES
import io.github.iffix.neutrino.CLIENT_UPDATE_PROBE_TIMEOUT_S
import io.github.iffix.neutrino.CLIENT_UPDATE_STALL_S
import io.github.iffix.neutrino.CLIENT_UPDATE_USER_AGENT
import io.github.iffix.neutrino.channel.ChannelResult
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.URL
import java.security.MessageDigest
import java.util.Locale
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull

/** How long a small file's read may take, in milliseconds. */
private const val DOCUMENT_TIMEOUT_MILLIS = 15_000

/** The bytes one read of a download takes. */
private const val CHUNK_BYTES = 64 * 1024

/**
 * The release sites read over HTTPS, as the install scripts read them: a small file from every
 * site at once, the fastest valid answer taken; a package from the sites ranked by a probe of each,
 * resumed on the next at a stall or a failure, its digest checked at the end.
 *
 * @param scope Where the reads that outlast their answer end.
 */
class HttpUpdateFetcher(private val scope: CoroutineScope) : UpdateFetcher {
    override suspend fun document(urls: List<String>, isValid: (ByteArray) -> Boolean): ChannelResult<ByteArray> {
        val file = urls.firstOrNull()?.substringAfterLast('/').orEmpty()
        if (urls.isEmpty()) return ChannelResult.refused("download_failed", "file" to file)
        val answers = Channel<Pair<String, ByteArray?>>(urls.size)
        for (url in urls) {
            scope.launch(Dispatchers.IO) {
                val bytes = try {
                    get(url)
                } catch (error: IOException) {
                    Log.i(CLIENT_LOG_TAG, "update: $url did not answer: ${error.message}")
                    null
                }
                answers.send(url to bytes)
            }
        }
        repeat(urls.size) {
            val (url, bytes) = answers.receive()
            if (bytes != null && isValid(bytes)) return ChannelResult.Ok(bytes)
            Log.i(CLIENT_LOG_TAG, "update: $url gave no valid $file")
        }
        return ChannelResult.refused("download_failed", "file" to file)
    }

    override suspend fun download(
        urls: List<String>,
        target: File,
        sha256: String,
        progress: FileProgress,
    ): ChannelResult<Unit> {
        val probes = Channel<SiteProbe>(urls.size)
        for (url in urls) scope.launch(Dispatchers.IO) { probes.send(probe(url)) }
        val measured = mutableListOf<SiteProbe>()
        withTimeoutOrNull((CLIENT_UPDATE_PROBE_TIMEOUT_S + 1) * 1000) {
            repeat(urls.size) { measured += probes.receive() }
        }
        val ranked = ReleaseFiles.rank(measured)
        val order = ranked + urls.filter { it !in ranked }
        Log.i(CLIENT_LOG_TAG, "update: ranked ${measured.joinToString { describe(it) }}; order $order")
        target.parentFile?.mkdirs()
        target.delete()
        val reasons = mutableListOf<String>()
        for (url in order) {
            progress.site = URL(url).host
            val reason = withContext(Dispatchers.IO) { fetchFrom(url, target, sha256, progress) { isActive } }
                ?: return ChannelResult.Ok(Unit)
            Log.i(CLIENT_LOG_TAG, "update: $url failed: $reason")
            reasons += "$url $reason"
        }
        target.delete()
        Log.i(CLIENT_LOG_TAG, "update: no site served ${target.name}: ${reasons.joinToString("; ")}")
        return ChannelResult.refused("download_failed", "file" to target.name)
    }

    /** Fetch the rest of the file from one site and check it; null once it is whole and checked, else why not. */
    private fun fetchFrom(
        url: String,
        target: File,
        sha256: String,
        progress: FileProgress,
        isWanted: () -> Boolean,
    ): String? {
        val connection = open(url, CLIENT_UPDATE_STALL_S * 1000L)
        try {
            val offset = target.length()
            if (offset > 0) connection.setRequestProperty("Range", "bytes=$offset-")
            val status = connection.responseCode
            val isAppend = when (status) {
                HttpURLConnection.HTTP_PARTIAL -> offset > 0
                HttpURLConnection.HTTP_OK -> false
                else -> return "http_$status"
            }
            val held = if (isAppend) offset else 0L
            progress.receivedBytes = held
            progress.totalBytes = held + connection.contentLengthLong.coerceAtLeast(0)
            connection.inputStream.use { input ->
                FileOutputStream(target, isAppend).use { output ->
                    val buffer = ByteArray(CHUNK_BYTES)
                    while (isWanted()) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        output.write(buffer, 0, count)
                        progress.receivedBytes += count
                    }
                }
            }
        } catch (error: IOException) {
            return if (error is SocketTimeoutException) "stalled" else "unreachable: ${error.message}"
        } finally {
            connection.disconnect()
        }
        if (digestOf(target) == sha256) return null
        target.delete()
        return "digest_mismatch"
    }

    /** A Range read of the file's first MiB, the answer and the bytes within the probe's time together. */
    private fun probe(url: String): SiteProbe {
        val limitMillis = CLIENT_UPDATE_PROBE_TIMEOUT_S * 1000
        val started = System.nanoTime()
        val elapsed = { (System.nanoTime() - started) / 1_000_000.0 }
        return try {
            val connection = open(url, limitMillis)
            connection.setRequestProperty("Range", "bytes=0-${CLIENT_UPDATE_PROBE_BYTES - 1}")
            try {
                if (connection.responseCode !in setOf(HttpURLConnection.HTTP_OK, HttpURLConnection.HTTP_PARTIAL)) {
                    return SiteProbe(url, null, null)
                }
                connection.inputStream.use { input ->
                    val buffer = ByteArray(CHUNK_BYTES)
                    val first = input.read(buffer)
                    if (first < 0) return SiteProbe(url, null, null)
                    val latency = elapsed()
                    var total = first.toLong()
                    while (total < CLIENT_UPDATE_PROBE_BYTES && elapsed() < limitMillis) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        total += count
                    }
                    val seconds = ((elapsed() - latency) / 1000).coerceAtLeast(1e-3)
                    SiteProbe(url, total / seconds, latency)
                }
            } finally {
                connection.disconnect()
            }
        } catch (_: IOException) {
            SiteProbe(url, null, null)
        }
    }

    private fun get(url: String): ByteArray {
        val connection = open(url, DOCUMENT_TIMEOUT_MILLIS.toLong())
        try {
            if (connection.responseCode !=
                HttpURLConnection.HTTP_OK
            ) {
                throw IOException("http_${connection.responseCode}")
            }
            connection.inputStream.use { input ->
                val held = ByteArrayOutputStream()
                val buffer = ByteArray(CHUNK_BYTES)
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    held.write(buffer, 0, count)
                    if (held.size() > CLIENT_UPDATE_DOCUMENT_BYTES_MAX) throw IOException("too large")
                }
                return held.toByteArray()
            }
        } finally {
            connection.disconnect()
        }
    }

    private fun open(url: String, readTimeoutMillis: Long): HttpURLConnection =
        (URL(url).openConnection() as HttpURLConnection).apply {
            connectTimeout = (CLIENT_UPDATE_PROBE_TIMEOUT_S * 1000).toInt()
            readTimeout = readTimeoutMillis.toInt()
            instanceFollowRedirects = true
            setRequestProperty("User-Agent", CLIENT_UPDATE_USER_AGENT)
        }

    private fun digestOf(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(CHUNK_BYTES)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }

    private fun describe(probe: SiteProbe): String = if (probe.speed == null) {
        "${probe.url} timeout"
    } else {
        String.format(Locale.ROOT, "%s %.1f MB/s latency %.0f ms", probe.url, probe.speed / 1e6, probe.latencyMs)
    }
}
