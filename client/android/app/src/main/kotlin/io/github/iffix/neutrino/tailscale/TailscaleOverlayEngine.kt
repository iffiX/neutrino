package io.github.iffix.neutrino.tailscale

import android.net.LocalSocket
import android.net.LocalSocketAddress
import android.os.ParcelFileDescriptor
import android.system.ErrnoException
import android.system.Os
import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.OVERLAY_STOP_TIMEOUT_S
import io.github.iffix.neutrino.channel.ChannelOverlay
import io.github.iffix.neutrino.channel.ChannelResult
import io.github.iffix.neutrino.overlay.OverlayEngine
import io.github.iffix.neutrino.overlay.OverlayPhase
import io.github.iffix.neutrino.overlay.TunBuilder
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileDescriptor
import java.io.IOException
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/**
 * Tailscale in the app as a program of its own: the engine runs from the app's native library
 * directory, listens on a socket in the app's cache, and takes the TUN device the app builds for it
 * over that socket. The engine asks for a device each time its addresses, routes or resolvers change,
 * hands each of its own sockets over to be kept off the device, and reports its state there. A crash
 * of the engine ends this network and leaves the app running.
 *
 * @param program The engine's file in the native library directory.
 * @param socket The socket the engine listens on.
 * @param stateDir Where the engine keeps the node's state.
 * @param deviceName The name the node registers under.
 * @param hostDns The phone's own resolvers, which answer names outside the tailnet.
 */
class TailscaleOverlayEngine(
    private val program: File,
    private val socket: File,
    private val stateDir: File,
    private val deviceName: String,
    private val hostDns: List<String>,
) : OverlayEngine {
    @Volatile
    private var process: Process? = null

    @Volatile
    private var channel: LocalSocket? = null

    @Volatile
    private var isStopped = false

    private val writeLock = Any()

    override fun start(
        overlay: ChannelOverlay,
        tun: TunBuilder,
        report: (OverlayPhase, String, ChannelResult.Refused?) -> Unit,
        onPeersChanged: () -> Unit,
    ) {
        thread(name = "tailscale") { run(overlay, tun, report, onPeersChanged) }
    }

    override fun stop() {
        isStopped = true
        try {
            channel?.let { send(it, TailscaleControlMessage(kind = KIND_STOP), null) }
        } catch (_: IOException) {
            // The engine is gone already.
        }
        val running = process ?: return
        if (!running.waitFor(OVERLAY_STOP_TIMEOUT_S, TimeUnit.SECONDS)) running.destroyForcibly()
        closeChannel()
    }

    private fun run(
        overlay: ChannelOverlay,
        tun: TunBuilder,
        report: (OverlayPhase, String, ChannelResult.Refused?) -> Unit,
        onPeersChanged: () -> Unit,
    ) {
        report(OverlayPhase.JOINING, "", null)
        stateDir.mkdirs()
        try {
            val started = ProcessBuilder(program.path, "--socket", socket.path, "--state", stateDir.path)
                .directory(stateDir)
                .start()
            process = started
            thread(name = "tailscale-log") {
                started.errorStream.bufferedReader().forEachLine { Log.i(ENGINE_LOG_TAG, it) }
            }
            val ready = started.inputStream.bufferedReader().readLine()
            if (ready != ENGINE_READY_LINE) throw IOException("the engine exited before it listened")
            val local = LocalSocket()
            local.connect(LocalSocketAddress(socket.path, LocalSocketAddress.Namespace.FILESYSTEM))
            channel = local
            if (isStopped) return
            send(
                local,
                TailscaleControlMessage(
                    kind = KIND_START,
                    key = overlay.setupKey,
                    hostname = deviceName,
                    hostDns = hostDns,
                ),
                null,
            )
            read(local, tun, report, onPeersChanged)
            val code = started.waitFor()
            if (isStopped) {
                report(OverlayPhase.OFF, "", null)
            } else {
                report(
                    OverlayPhase.FAILED,
                    "",
                    ChannelResult.refused("overlay_join_failed", "detail" to "the engine exited with $code"),
                )
            }
        } catch (error: IOException) {
            if (isStopped) {
                report(OverlayPhase.OFF, "", null)
            } else {
                report(
                    OverlayPhase.FAILED,
                    "",
                    ChannelResult.refused("overlay_join_failed", "detail" to (error.message ?: "")),
                )
            }
        } finally {
            closeChannel()
            process?.destroy()
        }
    }

    private fun read(
        local: LocalSocket,
        tun: TunBuilder,
        report: (OverlayPhase, String, ChannelResult.Refused?) -> Unit,
        onPeersChanged: () -> Unit,
    ) {
        val input = local.inputStream
        val buffer = ByteArray(CONTROL_READ_BYTES)
        val pending = ByteArrayOutputStream()
        val received = ArrayDeque<FileDescriptor>()
        var peers: Set<String>? = null
        while (true) {
            val count = input.read(buffer)
            if (count <= 0) return
            local.ancillaryFileDescriptors?.let { received.addAll(it) }
            pending.write(buffer, 0, count)
            var bytes = pending.toByteArray()
            var end = bytes.indexOf('\n'.code.toByte())
            while (end >= 0) {
                val message = json.decodeFromString<TailscaleControlMessage>(String(bytes, 0, end))
                bytes = bytes.copyOfRange(end + 1, bytes.size)
                end = bytes.indexOf('\n'.code.toByte())
                when (message.kind) {
                    KIND_TUN_REQUEST -> handOverTun(local, tun, message)

                    KIND_PROTECT -> {
                        val socketFd = received.removeFirstOrNull()
                        val isProtected = socketFd != null && protect(tun, socketFd)
                        send(local, TailscaleControlMessage(kind = KIND_PROTECTED, isOk = isProtected), null)
                    }

                    KIND_STATUS -> {
                        Log.i(
                            CLIENT_LOG_TAG,
                            "tailscale: ${message.state} ${message.address} ${message.peers.size} peers",
                        )
                        if (message.state == STATE_RUNNING && message.address.isNotEmpty()) {
                            report(OverlayPhase.ON, "${message.address}/32", null)
                        }
                        val now = message.peers.map { "${it.name} ${it.address} ${it.isOnline}" }.toSet()
                        if (now != peers) Log.i(CLIENT_LOG_TAG, "tailscale: peers $now")
                        if (peers != null && now != peers) onPeersChanged()
                        peers = now
                    }

                    KIND_FAILED -> Log.w(CLIENT_LOG_TAG, "tailscale: ${message.detail}")
                }
            }
            pending.reset()
            pending.write(bytes)
        }
    }

    private fun handOverTun(local: LocalSocket, tun: TunBuilder, request: TailscaleControlMessage) {
        val v4 = request.addresses.firstOrNull { ':' !in it }
        val fd = v4?.let {
            val (address, prefix) = it.split('/').let { parts -> parts[0] to (parts.getOrNull(1)?.toInt() ?: 32) }
            tun.establish(
                address,
                prefix,
                request.mtu,
                request.routes,
                request.dnsServers.filter { server -> ':' !in server },
                request.searchDomains,
                true,
            )
        }
        if (fd == null) {
            send(local, TailscaleControlMessage(kind = KIND_TUN, isOk = false), null)
            return
        }
        ParcelFileDescriptor.adoptFd(fd).use { device ->
            send(local, TailscaleControlMessage(kind = KIND_TUN, isOk = true), device.fileDescriptor)
        }
    }

    private fun protect(tun: TunBuilder, socketFd: FileDescriptor): Boolean = try {
        ParcelFileDescriptor.dup(socketFd).use { tun.protect(it.fd) }
    } finally {
        try {
            Os.close(socketFd)
        } catch (_: ErrnoException) {
            // Closed already.
        }
    }

    private fun send(local: LocalSocket, message: TailscaleControlMessage, fd: FileDescriptor?) =
        synchronized(writeLock) {
            local.setFileDescriptorsForSend(fd?.let { arrayOf(it) })
            local.outputStream.write((json.encodeToString(message) + "\n").toByteArray())
            local.outputStream.flush()
            local.setFileDescriptorsForSend(null)
        }

    private fun closeChannel() {
        try {
            channel?.close()
        } catch (_: IOException) {
            // Closed already.
        }
        channel = null
    }

    /** One line of the control channel, in either direction. */
    @Serializable
    data class TailscaleControlMessage(
        val kind: String,
        val key: String = "",
        val hostname: String = "",
        @SerialName("host_dns") val hostDns: List<String> = emptyList(),
        @SerialName("is_ok") val isOk: Boolean = false,
        val addresses: List<String> = emptyList(),
        val routes: List<String> = emptyList(),
        @SerialName("dns_servers") val dnsServers: List<String> = emptyList(),
        @SerialName("search_domains") val searchDomains: List<String> = emptyList(),
        val mtu: Int = 0,
        val state: String = "",
        val address: String = "",
        val peers: List<TailscalePeer> = emptyList(),
        val detail: String = "",
    )

    /** One other node of the tailnet as a status line names it. */
    @Serializable
    data class TailscalePeer(
        val name: String = "",
        val address: String = "",
        @SerialName("is_online") val isOnline: Boolean = false,
    )

    private companion object {
        const val ENGINE_LOG_TAG = "neutrino-tailscale"
        const val ENGINE_READY_LINE = "ready"
        const val CONTROL_READ_BYTES = 64 * 1024
        const val KIND_START = "start"
        const val KIND_TUN = "tun"
        const val KIND_PROTECTED = "protected"
        const val KIND_STOP = "stop"
        const val KIND_TUN_REQUEST = "tun_request"
        const val KIND_PROTECT = "protect"
        const val KIND_STATUS = "status"
        const val KIND_FAILED = "failed"
        const val STATE_RUNNING = "Running"
        val json = Json {
            ignoreUnknownKeys = true
            encodeDefaults = false
        }
    }
}
