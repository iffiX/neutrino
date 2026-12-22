package io.github.iffix.neutrino.overlay

import android.net.ConnectivityManager
import android.net.LinkProperties
import android.net.LocalSocket
import android.net.LocalSocketAddress
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.ParcelFileDescriptor
import android.system.ErrnoException
import android.system.Os
import android.util.Log
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.OVERLAY_EASYTIER_INSTANCE
import io.github.iffix.neutrino.OVERLAY_EASYTIER_MODE_MANUAL
import io.github.iffix.neutrino.OVERLAY_PROVIDER_EASYTIER
import io.github.iffix.neutrino.OVERLAY_STOP_TIMEOUT_S
import io.github.iffix.neutrino.channel.ChannelOverlay
import io.github.iffix.neutrino.channel.ChannelResult
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileDescriptor
import java.io.IOException
import java.net.NetworkInterface
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.encodeToJsonElement

/**
 * A virtual network's engine run as a program of its own beside the app: NetBird, EasyTier or Tailscale,
 * started from the app's native library directory. The program listens on a socket in the app's cache;
 * the app sends it the hub's material, builds the TUN device each time the program asks with the
 * addresses, routes and resolvers it names, keeps each socket the program hands over off that device,
 * names the phone's interfaces and resolvers, and reads its state. A program that stops on a key it
 * lacks or Tailscale refused is started once more with a key the hub makes. The program's crash ends
 * this network and leaves the app running.
 *
 * @param program The engine's file in the native library directory.
 * @param socket The socket the engine listens on.
 * @param stateDir Where the engine keeps this hub's network state.
 * @param hostname The name this phone registers under.
 * @param version The app's version, which NetBird's management sees.
 * @param connectivity The phone's connectivity service, which names the phone's own resolvers.
 * @param askKey Asks the hub for a key of this phone's own to join its network; null for an engine
 *   that takes none.
 */
class ProgramOverlayEngine(
    private val program: File,
    private val socket: File,
    private val stateDir: File,
    private val hostname: String,
    private val version: String,
    private val connectivity: ConnectivityManager,
    private val askKey: (() -> ChannelResult<String>)? = null,
) : OverlayEngine {
    @Volatile
    private var process: Process? = null

    @Volatile
    private var channel: LocalSocket? = null

    @Volatile
    private var isStopped = false

    private val writeLock = Any()

    private val hostDns = HostDnsWatch()

    override fun start(
        overlay: ChannelOverlay,
        tun: TunBuilder,
        report: (OverlayPhase, String, ChannelResult.Refused?) -> Unit,
        onPeersChanged: () -> Unit,
    ) {
        thread(name = "overlay-${program.name}") { run(overlay, tun, report, onPeersChanged) }
    }

    override fun renew() {
        val local = channel ?: return
        try {
            send(local, OverlayEngineMessage(kind = OverlayEngineMessage.KIND_RENEW), null)
        } catch (error: IOException) {
            Log.w(CLIENT_LOG_TAG, "virtual network engine: the ask for the device again: ${error.message}")
        }
    }

    override fun stop() {
        isStopped = true
        try {
            channel?.let { send(it, OverlayEngineMessage(kind = OverlayEngineMessage.KIND_STOP), null) }
        } catch (_: IOException) {
            // The engine is gone already.
        }
        process?.let { running ->
            if (!running.waitFor(OVERLAY_STOP_TIMEOUT_S, TimeUnit.SECONDS)) running.destroyForcibly()
        }
        closeChannel()
    }

    private fun run(
        overlay: ChannelOverlay,
        tun: TunBuilder,
        report: (OverlayPhase, String, ChannelResult.Refused?) -> Unit,
        onPeersChanged: () -> Unit,
    ) {
        report(OverlayPhase.JOINING, "", null)
        hostDns.start()
        try {
            var material = overlay
            var isAsked = false
            while (true) {
                val ending = runOnce(material, tun, report, onPeersChanged)
                if (isStopped) {
                    report(OverlayPhase.OFF, "", null)
                    return
                }
                val ask = askKey
                if (ending.code in KEY_CODES && ask != null && !isAsked) {
                    isAsked = true
                    Log.i(CLIENT_LOG_TAG, "virtual network ${overlay.provider}: asking the hub for a key")
                    when (val answer = ask()) {
                        is ChannelResult.Ok -> {
                            material = material.copy(authKey = answer.value)
                            continue
                        }

                        is ChannelResult.Refused -> {
                            report(OverlayPhase.FAILED, "", keyRefusalOf(answer, overlay.provider))
                            return
                        }
                    }
                }
                report(OverlayPhase.FAILED, "", refusalOf(ending, overlay.provider))
                return
            }
        } finally {
            hostDns.stop()
        }
    }

    /** One run of the program, from its start to its exit. */
    private fun runOnce(
        overlay: ChannelOverlay,
        tun: TunBuilder,
        report: (OverlayPhase, String, ChannelResult.Refused?) -> Unit,
        onPeersChanged: () -> Unit,
    ): ProgramEnding {
        stateDir.mkdirs()
        val started = try {
            ProcessBuilder(program.path, "--socket", socket.path, "--state", stateDir.path)
                .directory(stateDir)
                .start()
        } catch (error: IOException) {
            return ProgramEnding(CODE_JOIN_FAILED, error.message.orEmpty())
        }
        process = started
        thread(name = "overlay-${program.name}-log") {
            try {
                started.errorStream.bufferedReader().forEachLine { Log.i(ENGINE_LOG_TAG, it) }
            } catch (_: IOException) {
                // The program ended.
            }
        }
        try {
            val ready = started.inputStream.bufferedReader().readLine()
            if (ready != ENGINE_READY_LINE) throw IOException("the engine exited before it listened")
            val local = LocalSocket()
            local.connect(LocalSocketAddress(socket.path, LocalSocketAddress.Namespace.FILESYSTEM))
            channel = local
            if (isStopped) return ProgramEnding.STOPPED
            send(local, startOf(overlay), null)
            val failed = read(local, tun, report, onPeersChanged)
            val code = started.waitFor()
            Log.i(CLIENT_LOG_TAG, "virtual network ${overlay.provider}: the engine exited with $code")
            return failed ?: if (isStopped) ProgramEnding.STOPPED else ProgramEnding(CODE_ENGINE_STOPPED, "")
        } catch (error: IOException) {
            return if (isStopped) ProgramEnding.STOPPED else ProgramEnding(CODE_JOIN_FAILED, error.message.orEmpty())
        } finally {
            closeChannel()
            started.destroy()
            process = null
        }
    }

    private fun startOf(overlay: ChannelOverlay): OverlayEngineMessage = OverlayEngineMessage(
        kind = OverlayEngineMessage.KIND_START,
        overlay = json.encodeToJsonElement(overlay),
        hostname = hostname,
        version = version,
        sdkInt = Build.VERSION.SDK_INT,
        hostDns = hostDns.servers,
        config = if (overlay.provider == OVERLAY_PROVIDER_EASYTIER &&
            overlay.easyTierMode == OVERLAY_EASYTIER_MODE_MANUAL
        ) {
            EasyTierConfig.render(overlay, OVERLAY_EASYTIER_INSTANCE, hostname)
        } else {
            ""
        },
    )

    /** Serve the program's lines until it goes; return the refusal it stopped on, if it named one. */
    private fun read(
        local: LocalSocket,
        tun: TunBuilder,
        report: (OverlayPhase, String, ChannelResult.Refused?) -> Unit,
        onPeersChanged: () -> Unit,
    ): ProgramEnding? {
        val input = local.inputStream
        val buffer = ByteArray(CONTROL_READ_BYTES)
        val pending = ByteArrayOutputStream()
        val received = ArrayDeque<FileDescriptor>()
        var peers: List<String>? = null
        var failed: ProgramEnding? = null
        try {
            while (true) {
                val count = input.read(buffer)
                if (count <= 0) return failed
                local.ancillaryFileDescriptors?.let { received.addAll(it) }
                pending.write(buffer, 0, count)
                var bytes = pending.toByteArray()
                var end = bytes.indexOf('\n'.code.toByte())
                while (end >= 0) {
                    val message = json.decodeFromString<OverlayEngineMessage>(String(bytes, 0, end))
                    bytes = bytes.copyOfRange(end + 1, bytes.size)
                    end = bytes.indexOf('\n'.code.toByte())
                    when (message.kind) {
                        OverlayEngineMessage.KIND_TUN_REQUEST -> if (!handOverTun(local, tun, message)) {
                            failed = ProgramEnding(CODE_NOT_AUTHORIZED, "")
                            send(local, OverlayEngineMessage(kind = OverlayEngineMessage.KIND_STOP), null)
                        }

                        OverlayEngineMessage.KIND_PROTECT -> {
                            val socketFd = received.removeFirstOrNull()
                            val isProtected = socketFd != null && protect(tun, socketFd)
                            send(
                                local,
                                OverlayEngineMessage(kind = OverlayEngineMessage.KIND_PROTECTED, isOk = isProtected),
                                null,
                            )
                        }

                        OverlayEngineMessage.KIND_INTERFACES -> send(
                            local,
                            OverlayEngineMessage(kind = OverlayEngineMessage.KIND_INTERFACES, text = interfaces()),
                            null,
                        )

                        OverlayEngineMessage.KIND_STATUS -> {
                            when (message.phase) {
                                OverlayEngineMessage.PHASE_ON -> report(OverlayPhase.ON, message.address, null)
                                OverlayEngineMessage.PHASE_WAITING -> report(OverlayPhase.WAITING, "", null)
                                else -> report(OverlayPhase.JOINING, "", null)
                            }
                            if (peers != null && message.peers != peers) onPeersChanged()
                            peers = message.peers
                        }

                        OverlayEngineMessage.KIND_FAILED -> {
                            Log.w(CLIENT_LOG_TAG, "virtual network engine: ${message.code}")
                            if (failed == null) failed = ProgramEnding(message.code, message.detail)
                        }
                    }
                }
                pending.reset()
                pending.write(bytes)
            }
        } catch (error: IOException) {
            if (failed == null && !isStopped) Log.w(CLIENT_LOG_TAG, "virtual network engine: ${error.message}")
            return failed
        }
    }

    /** Build the device the program asked for and hand it over; false when the phone refused it. */
    private fun handOverTun(local: LocalSocket, tun: TunBuilder, request: OverlayEngineMessage): Boolean {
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
            send(local, OverlayEngineMessage(kind = OverlayEngineMessage.KIND_TUN, isOk = false), null)
            return false
        }
        ParcelFileDescriptor.adoptFd(fd).use { device ->
            send(local, OverlayEngineMessage(kind = OverlayEngineMessage.KIND_TUN, isOk = true), device.fileDescriptor)
        }
        return true
    }

    private fun protect(tun: TunBuilder, socketFd: FileDescriptor): Boolean = try {
        ParcelFileDescriptor.dup(socketFd).use { tun.protect(it.fd) }
    } catch (_: IOException) {
        false
    } finally {
        try {
            Os.close(socketFd)
        } catch (_: ErrnoException) {
            // Closed already.
        }
    }

    private fun send(local: LocalSocket, message: OverlayEngineMessage, fd: FileDescriptor?) = synchronized(writeLock) {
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

    /**
     * Follows the DNS servers of the phone's best network that is not a VPN, and hands each new set to
     * the program; on Android 12 and later, which name that network.
     */
    private inner class HostDnsWatch : ConnectivityManager.NetworkCallback() {
        @Volatile
        var servers: List<String> = emptyList()

        private var isWatching = false

        fun start() = synchronized(this) {
            servers = OverlayHostDns.ofDefaultNetwork(connectivity)
            Log.i(CLIENT_LOG_TAG, "the engine asks $servers for names outside its network")
            if (isWatching || Build.VERSION.SDK_INT < Build.VERSION_CODES.S) return@synchronized
            val request = NetworkRequest.Builder()
                .addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                .addCapability(NetworkCapabilities.NET_CAPABILITY_NOT_VPN)
                .build()
            connectivity.registerBestMatchingNetworkCallback(request, this, Handler(Looper.getMainLooper()))
            isWatching = true
        }

        override fun onLinkPropertiesChanged(network: Network, linkProperties: LinkProperties) {
            val changed = OverlayHostDns.ofLink(linkProperties)
            if (changed.isEmpty() || changed == servers) return
            servers = changed
            val local = channel ?: return
            try {
                send(local, OverlayEngineMessage(kind = OverlayEngineMessage.KIND_HOST_DNS, hostDns = changed), null)
                Log.i(CLIENT_LOG_TAG, "the engine asks $changed for names outside its network")
            } catch (error: IOException) {
                Log.w(CLIENT_LOG_TAG, "the engine did not take the phone's DNS servers: ${error.message}")
            }
        }

        fun stop() = synchronized(this) {
            if (!isWatching) return@synchronized
            isWatching = false
            connectivity.unregisterNetworkCallback(this)
        }
    }

    /** How one run of the program ended: the refusal it stopped on, or empty for a stop. */
    private data class ProgramEnding(val code: String, val detail: String) {
        companion object {
            val STOPPED = ProgramEnding("", "")
        }
    }

    companion object {
        private const val ENGINE_LOG_TAG = "neutrino-engine"
        private const val ENGINE_READY_LINE = "ready"
        private const val CONTROL_READ_BYTES = 64 * 1024
        private const val CODE_JOIN_FAILED = "overlay_join_failed"
        private const val CODE_ENGINE_STOPPED = "overlay_engine_stopped"
        private const val CODE_NOT_AUTHORIZED = "overlay_not_authorized"
        private const val CODE_KEY_NEEDED = "overlay_key_needed"
        private const val CODE_KEY_REFUSED = "overlay_key_refused"
        private const val CODE_KEY_FAILED = "overlay_key_failed"
        private const val CODE_HUB_UNREACHABLE = "hub_unreachable"
        private val KEY_CODES = setOf(CODE_KEY_NEEDED, CODE_KEY_REFUSED)
        private val json = Json {
            ignoreUnknownKeys = true
            encodeDefaults = false
            explicitNulls = false
        }

        /**
         * The phone's interfaces as NetBird reads them: one line per interface, its name, index, MTU and
         * flags, then its addresses with their prefixes.
         *
         * @return The lines.
         */
        fun interfaces(): String = try {
            NetworkInterface.getNetworkInterfaces()?.toList().orEmpty().joinToString("\n") { face ->
                val flags = listOf(
                    face.isUp,
                    !face.isLoopback && !face.isPointToPoint,
                    face.isLoopback,
                    face.isPointToPoint,
                    face.supportsMulticast(),
                )
                "${face.name} ${face.index} ${face.mtu} " + flags.joinToString(" ") + "|" +
                    face.interfaceAddresses.joinToString(" ") { "${it.address.hostAddress}/${it.networkPrefixLength}" }
            }
        } catch (_: java.net.SocketException) {
            ""
        }

        /**
         * The refusal a run of the program ends the line with.
         *
         * @param ending The code the program stopped on, with its words.
         * @param provider The network's provider.
         * @return The refusal: a key still missing after the hub was asked is `overlay_key_failed`.
         */
        private fun refusalOf(ending: ProgramEnding, provider: String): ChannelResult.Refused = when (ending.code) {
            CODE_KEY_NEEDED -> ChannelResult.refused(CODE_KEY_FAILED, "provider" to provider)
            CODE_ENGINE_STOPPED, CODE_NOT_AUTHORIZED -> ChannelResult.refused(ending.code)
            else -> ChannelResult.refused(ending.code, "detail" to ending.detail)
        }

        /**
         * The refusal the hub's answer to a key ends the line with.
         *
         * @param answer The hub's refusal.
         * @param provider The network's provider.
         * @return The hub's own code, or `overlay_key_failed` when the hub was not reached.
         */
        private fun keyRefusalOf(answer: ChannelResult.Refused, provider: String): ChannelResult.Refused =
            if (answer.code ==
                CODE_HUB_UNREACHABLE
            ) {
                ChannelResult.refused(CODE_KEY_FAILED, "provider" to provider)
            } else {
                answer
            }
    }
}
