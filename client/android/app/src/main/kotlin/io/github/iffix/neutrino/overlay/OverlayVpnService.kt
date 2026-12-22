package io.github.iffix.neutrino.overlay

import android.content.Context
import android.content.Intent
import android.net.ConnectivityManager
import android.net.VpnService
import android.os.ParcelFileDescriptor
import android.util.Log
import io.github.iffix.neutrino.BuildConfig
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.NeutrinoApplication
import io.github.iffix.neutrino.OVERLAY_PROVIDER_EASYTIER
import io.github.iffix.neutrino.OVERLAY_PROVIDER_NETBIRD
import io.github.iffix.neutrino.OVERLAY_PROVIDER_TAILSCALE
import io.github.iffix.neutrino.OVERLAY_SERVICE_ACTION_START
import io.github.iffix.neutrino.OVERLAY_SERVICE_ACTION_STOP
import io.github.iffix.neutrino.OVERLAY_SERVICE_EXTRA_BINDING
import io.github.iffix.neutrino.OVERLAY_SERVICE_EXTRA_PROVIDER
import io.github.iffix.neutrino.OVERLAY_TAILSCALE_PROGRAM
import io.github.iffix.neutrino.OVERLAY_TAILSCALE_SOCKET
import io.github.iffix.neutrino.channel.ChannelOverlay
import io.github.iffix.neutrino.channel.ChannelResult
import io.github.iffix.neutrino.netbird.NetbirdHostDns
import io.github.iffix.neutrino.netbird.NetbirdOverlayEngine
import io.github.iffix.neutrino.tailscale.TailscaleOverlayEngine
import java.io.File
import java.io.IOException
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors

/**
 * The app's one VPN: hosts whichever engine the hub's material names, one network at a time.
 * The material is read from the binding store; an intent carries only the binding and the provider.
 * Every engine's start and stop runs in order on one worker thread, and each engine gets a TUN
 * builder of its own.
 */
class OverlayVpnService : VpnService() {
    @Volatile
    private var engine: OverlayEngine? = null
    private var tun: ServiceTunBuilder? = null
    private var running: Pair<String, String>? = null
    private var lastStartId = 0

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        lastStartId = startId
        when (intent?.action) {
            OVERLAY_SERVICE_ACTION_START -> {
                val bindingId = intent.getStringExtra(OVERLAY_SERVICE_EXTRA_BINDING).orEmpty()
                val provider = intent.getStringExtra(OVERLAY_SERVICE_EXTRA_PROVIDER).orEmpty()
                if (running != bindingId to provider) begin(bindingId, provider)
            }

            OVERLAY_SERVICE_ACTION_STOP -> {
                end()
                engineQueue.execute { stopSelf(startId) }
            }
        }
        return START_NOT_STICKY
    }

    override fun onRevoke() {
        end()
        (application as NeutrinoApplication).overlays.revoked()
        val startId = lastStartId
        engineQueue.execute { stopSelf(startId) }
    }

    override fun onDestroy() {
        end()
        super.onDestroy()
    }

    private fun begin(bindingId: String, provider: String) {
        end()
        val app = application as NeutrinoApplication
        val overlay = app.bindingStore.get(bindingId)?.overlays?.firstOrNull { it.provider == provider }
        val dir = File(noBackupFilesDir, "overlay/$provider/$bindingId")
        val created = when (provider) {
            OVERLAY_PROVIDER_EASYTIER -> EasyTierOverlayEngine(dir, app.deviceName)

            OVERLAY_PROVIDER_NETBIRD -> NetbirdOverlayEngine(
                dir,
                app.deviceName,
                BuildConfig.VERSION_NAME,
                getSystemService(ConnectivityManager::class.java),
            )

            OVERLAY_PROVIDER_TAILSCALE -> TailscaleOverlayEngine(
                File(applicationInfo.nativeLibraryDir, OVERLAY_TAILSCALE_PROGRAM),
                File(cacheDir, OVERLAY_TAILSCALE_SOCKET),
                dir,
                app.deviceName,
                NetbirdHostDns.ofDefaultNetwork(getSystemService(ConnectivityManager::class.java)),
            )

            else -> null
        }
        val material = overlay ?: probeOverlay(provider)
        if (material == null || created == null) {
            app.overlays.report(
                OverlayStatus(
                    bindingId,
                    provider,
                    OverlayPhase.FAILED,
                    refusal = ChannelResult.refused("overlay_missing"),
                ),
            )
            return
        }
        val builder = ServiceTunBuilder()
        engine = created
        tun = builder
        running = bindingId to provider
        engineQueue.execute {
            created.start(
                material,
                builder,
                report = { phase, address, refusal ->
                    Log.i(
                        CLIENT_LOG_TAG,
                        "virtual network $provider: $phase $address ${refusal?.code.orEmpty()} ${refusal?.wordParams.orEmpty()}",
                    )
                    if (engine === created) {
                        app.overlays.report(OverlayStatus(bindingId, provider, phase, address, refusal))
                    }
                },
                onPeersChanged = { if (engine === created) app.overlays.peersChanged(bindingId, provider) },
            )
        }
    }

    /**
     * The prototype's Tailscale material in a debug build: the auth key in the probe file, read once
     * and deleted; an empty key once the node's state holds its login.
     */
    private fun probeOverlay(provider: String): ChannelOverlay? {
        if (!BuildConfig.DEBUG || provider != OVERLAY_PROVIDER_TAILSCALE) return null
        val keyFile = File(noBackupFilesDir, TAILSCALE_PROBE_KEY_FILE)
        val key = if (keyFile.exists()) keyFile.readText().trim().also { keyFile.delete() } else ""
        return ChannelOverlay(provider = provider, setupKey = key)
    }

    private fun end() {
        val stopping = running
        val stopped = engine
        val device = tun
        engine = null
        tun = null
        running = null
        engineQueue.execute {
            stopped?.stop()
            device?.close()
        }
        if (stopping != null) {
            (application as NeutrinoApplication).overlays.report(
                OverlayStatus(stopping.first, stopping.second, OverlayPhase.OFF),
            )
        }
    }

    private inner class ServiceTunBuilder : TunBuilder {
        private var held: ParcelFileDescriptor? = null
        private var isClosed = false

        override fun establish(
            address: String,
            prefix: Int,
            mtu: Int,
            routes: List<String>,
            dnsServers: List<String>,
            searchDomains: List<String>,
            isHandedOver: Boolean,
        ): Int? {
            val builder = Builder()
                .setSession("Neutrino")
                .setMtu(mtu)
                .addAddress(address, prefix)
            for (route in routes) {
                val (network, length) = route.split('/').let { it[0] to (it.getOrNull(1)?.toInt() ?: 32) }
                if (':' !in network) builder.addRoute(network, length)
            }
            dnsServers.forEach { builder.addDnsServer(it) }
            searchDomains.forEach { builder.addSearchDomain(it) }
            synchronized(this) {
                if (isClosed) return null
                val device = builder.establish() ?: return null
                if (isHandedOver) return device.detachFd()
                closeHeld()
                held = device
                return device.fd
            }
        }

        override fun protect(fd: Int): Boolean = this@OverlayVpnService.protect(fd)

        override fun close() = synchronized(this) {
            isClosed = true
            closeHeld()
        }

        private fun closeHeld() {
            try {
                held?.close()
            } catch (_: IOException) {
                // The engine closed the device already.
            }
            held = null
        }
    }

    companion object {
        private val engineQueue: ExecutorService = Executors.newSingleThreadExecutor { Thread(it, "overlay-engine") }

        /** The prototype's auth key file in a debug build. */
        private const val TAILSCALE_PROBE_KEY_FILE = "tailscale_probe_key"

        /**
         * The intent that runs one hub's network.
         *
         * @param context Any context of the app.
         * @param bindingId The hub.
         * @param provider The network's provider.
         * @return The intent.
         */
        fun startIntent(context: Context, bindingId: String, provider: String): Intent =
            Intent(context, OverlayVpnService::class.java)
                .setAction(OVERLAY_SERVICE_ACTION_START)
                .putExtra(OVERLAY_SERVICE_EXTRA_BINDING, bindingId)
                .putExtra(OVERLAY_SERVICE_EXTRA_PROVIDER, provider)

        /**
         * The intent that leaves the network.
         *
         * @param context Any context of the app.
         * @return The intent.
         */
        fun stopIntent(context: Context): Intent =
            Intent(context, OverlayVpnService::class.java).setAction(OVERLAY_SERVICE_ACTION_STOP)
    }
}
