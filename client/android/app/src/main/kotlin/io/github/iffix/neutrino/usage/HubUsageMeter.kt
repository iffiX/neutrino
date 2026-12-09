package io.github.iffix.neutrino.usage

import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.CLIENT_USAGE_PUBLISH_MILLIS
import io.github.iffix.neutrino.CLIENT_USAGE_WRITE_S
import java.io.File
import java.io.IOException
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.serialization.SerializationException
import kotlinx.serialization.builtins.MapSerializer
import kotlinx.serialization.builtins.serializer
import kotlinx.serialization.json.Json

/**
 * The bytes each hub's streams carry, as the transport counts them: today's by feature, by app and
 * by path, kept in a file of their own by binding id and started again at local midnight, and the
 * live session's each way. The screens take the counts every 2 s and the file every 60 s, and the
 * file again when the app leaves the screen. A hub left takes its counts with it.
 *
 * @param file Where today's counts are kept.
 * @param scope Where the counts are published and written.
 * @param clock The time in milliseconds.
 * @param zone The phone's time zone, whose midnight starts a new day.
 */
class HubUsageMeter(
    private val file: File,
    private val scope: CoroutineScope,
    private val clock: () -> Long = System::currentTimeMillis,
    private val zone: () -> ZoneId = ZoneId::systemDefault,
) {
    private val lock = Any()
    private var days: Map<String, HubUsage> = read()
    private val sessions = HashMap<String, LongArray>()
    private var isChanged = false
    private var isUnwritten = false
    private val current = MutableStateFlow(snapshot())

    /** Every hub's counts by binding id; a hub not in the map counted nothing. */
    val lines: StateFlow<Map<String, HubUsageLine>> = current.asStateFlow()

    /** Publish the counts every 2 s and write them every 60 s, while the app runs. */
    fun start() {
        scope.launch {
            var sinceWrite = 0L
            while (isActive) {
                delay(CLIENT_USAGE_PUBLISH_MILLIS)
                publish()
                sinceWrite += CLIENT_USAGE_PUBLISH_MILLIS
                if (sinceWrite >= CLIENT_USAGE_WRITE_S * 1000) {
                    sinceWrite = 0
                    write()
                }
            }
        }
    }

    /**
     * Count bytes the streams of one feature, app and path carried.
     *
     * @param bindingId The hub.
     * @param feature The feature that opened the stream.
     * @param path The path the channel was on, empty when not known.
     * @param upBytes The bytes to the hub.
     * @param downBytes The bytes from the hub.
     * @param app The app's title and its machine's name for an app's stream, null for any other.
     */
    fun count(
        bindingId: String,
        feature: String,
        path: String,
        upBytes: Long,
        downBytes: Long,
        app: Pair<String, String>? = null,
    ) = synchronized(lock) {
        if (upBytes <= 0 && downBytes <= 0) return@synchronized
        val day = today()
        val held = days[bindingId]?.takeIf { it.day == day } ?: HubUsage(day = day)
        days = days + (bindingId to held.plus(feature, path, upBytes + downBytes, app))
        isChanged = true
        isUnwritten = true
    }

    /**
     * What the hub's live session carried each way since it opened.
     *
     * @param bindingId The hub.
     * @param upBytes The bytes to the hub.
     * @param downBytes The bytes from the hub.
     */
    fun session(bindingId: String, upBytes: Long, downBytes: Long) = synchronized(lock) {
        val held = sessions.getOrPut(bindingId) { LongArray(2) }
        if (held[0] == upBytes && held[1] == downBytes) return@synchronized
        held[0] = upBytes
        held[1] = downBytes
        isChanged = true
    }

    /**
     * A session of the hub opened: its counts each way start again.
     *
     * @param bindingId The hub.
     */
    fun startSession(bindingId: String) = synchronized(lock) {
        sessions[bindingId] = LongArray(2)
        isChanged = true
    }

    /**
     * A hub is being left: its counts go, from the file too.
     *
     * @param bindingId The hub.
     */
    fun forget(bindingId: String) {
        synchronized(lock) {
            days = days - bindingId
            sessions.remove(bindingId)
            isChanged = true
            isUnwritten = true
        }
        publish()
        write()
    }

    /** Write today's counts now, when anything changed since the last write. */
    fun write() {
        val held = synchronized(lock) {
            if (!isUnwritten) return
            isUnwritten = false
            days
        }
        try {
            file.parentFile?.mkdirs()
            val temporary = File(file.parentFile, file.name + ".part")
            temporary.writeText(json.encodeToString(serializer, held))
            if (!temporary.renameTo(file)) throw IOException("cannot replace ${file.name}")
        } catch (error: IOException) {
            Log.w(CLIENT_LOG_TAG, "today's usage was not written: ${error.message}")
        }
    }

    private fun publish() {
        synchronized(lock) {
            val day = today()
            val isNewDay = days.values.any { it.day != day }
            if (!isChanged && !isNewDay) return
            isChanged = false
        }
        current.value = snapshot()
    }

    private fun snapshot(): Map<String, HubUsageLine> = synchronized(lock) {
        val day = today()
        (days.keys + sessions.keys).associateWith { bindingId ->
            val session = sessions[bindingId]
            HubUsageLine(
                today = days[bindingId]?.takeIf { it.day == day } ?: HubUsage(day = day),
                sessionUpBytes = session?.get(0) ?: 0,
                sessionDownBytes = session?.get(1) ?: 0,
            )
        }
    }

    private fun today(): String = DAY.format(Instant.ofEpochMilli(clock()).atZone(zone()))

    private fun read(): Map<String, HubUsage> {
        if (!file.exists()) return emptyMap()
        return try {
            json.decodeFromString(serializer, file.readText())
        } catch (_: SerializationException) {
            emptyMap()
        } catch (_: IllegalArgumentException) {
            emptyMap()
        } catch (_: IOException) {
            emptyMap()
        }
    }

    private companion object {
        val DAY: DateTimeFormatter = DateTimeFormatter.ofPattern("yyyy-MM-dd")
        val json = Json { ignoreUnknownKeys = true }
        val serializer = MapSerializer(String.serializer(), HubUsage.serializer())
    }
}
