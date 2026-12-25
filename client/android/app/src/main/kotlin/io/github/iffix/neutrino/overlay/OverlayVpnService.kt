package io.github.iffix.neutrino.overlay

import android.content.Context
import android.content.Intent
import android.net.ConnectivityManager
import android.net.LinkProperties
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.net.VpnService
import android.os.Handler
import android.os.Looper
import android.os.ParcelFileDescriptor
import android.util.Log
import io.github.iffix.neutrino.BuildConfig
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.NeutrinoApplication
import io.github.iffix.neutrino.OVERLAY_ENGINE_PROGRAMS
import io.github.iffix.neutrino.OVERLAY_ENGINE_SOCKET_SUFFIX
import io.github.iffix.neutrino.OVERLAY_PROVIDER_TAILSCALE
import io.github.iffix.neutrino.OVERLAY_SERVICE_ACTION_START
import io.github.iffix.neutrino.OVERLAY_SERVICE_ACTION_STOP
import io.github.iffix.neutrino.OVERLAY_SERVICE_EXTRA_BINDING
import io.github.iffix.neutrino.OVERLAY_SERVICE_EXTRA_PROVIDER
import io.github.iffix.neutrino.channel.ChannelResult
import java.io.File
import java.io.IOException
import java.net.Inet4Address
import java.net.InetAddress
import java.net.UnknownHostException
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.drop
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking

/**
 * The app's one VPN: runs whichever engine program the hub's material names, one network at a time.
 * The material is read from the binding store; an intent carries only the binding and the provider.
 * Every engine's start and stop runs in order on one worker thread, and each engine gets a TUN
 * builder of its own. An engine that stopped on a failure frees the service for the next start.
 * The routes an engine asks for pass [OverlayRoutes], and what passed is told to the controller; when
 * the person's choice or the phone's own networks change what passes, the engine is asked for its
 * device again.
 */
class OverlayVpnService : VpnService() {
    @Volatile
    private var engine: OverlayEngine? = null
    private var tun: ServiceTunBuilder? = null
    private var running: Pair<String, String>? = null
    private var lastStartId = 0
    private val main = Handler(Looper.getMainLooper())
    private val localNetworks = ConcurrentHashMap<Network, List<OverlayLocalNetwork>>()
    private var settingsWatch: Job? = null

    private val localWatch = object : ConnectivityManager.NetworkCallback() {
        override fun onLinkPropertiesChanged(network: Network, linkProperties: LinkProperties) {
            localNetworks[network] = OverlayLocalNetwork.ofLink(linkProperties)
            renewIfStale()
        }

        override fun onLost(network: Network) {
            localNetworks.remove(network)
            renewIfStale()
        }
    }

    override fun onCreate() {
        super.onCreate()
        val request = NetworkRequest.Builder()
            .addCapability(NetworkCapabilities.NET_CAPABILITY_NOT_VPN)
            .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
            .build()
        getSystemService(ConnectivityManager::class.java).registerNetworkCallback(request, localWatch)
        val app = application as NeutrinoApplication
        settingsWatch = app.scope.launch {
            app.settingsStore.settings.map { it.isOverlayRoutesAccepted }.distinctUntilChanged().drop(1).collect {
                renewIfStale()
            }
        }
    }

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
        settingsWatch?.cancel()
        getSystemService(ConnectivityManager::class.java).unregisterNetworkCallback(localWatch)
        super.onDestroy()
    }

    private fun begin(bindingId: String, provider: String) {
        end()
        val app = application as NeutrinoApplication
        val overlay = app.bindingStore.get(bindingId)?.overlays?.firstOrNull { it.provider == provider }
        val dir = File(noBackupFilesDir, "overlay/$provider/$bindingId")
        val created = OVERLAY_ENGINE_PROGRAMS[provider]?.let { program ->
            ProgramOverlayEngine(
                program = File(applicationInfo.nativeLibraryDir, program),
                socket = File(cacheDir, provider + OVERLAY_ENGINE_SOCKET_SUFFIX),
                stateDir = dir,
                hostname = app.deviceName,
                version = BuildConfig.VERSION_NAME,
                connectivity = getSystemService(ConnectivityManager::class.java),
                askKey = if (provider == OVERLAY_PROVIDER_TAILSCALE) {
                    { askKey(app, bindingId, provider) }
                } else {
                    null
                },
            )
        }
        if (overlay == null || created == null) {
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
        val builder = ServiceTunBuilder(bindingId, provider, OverlayRoutes.underlayHosts(overlay))
        engine = created
        tun = builder
        running = bindingId to provider
        engineQueue.execute {
            created.start(
                overlay,
                builder,
                report = { phase, address, refusal ->
                    Log.i(
                        CLIENT_LOG_TAG,
                        "virtual network $provider: $phase $address ${refusal?.code.orEmpty()} ${refusal?.wordParams.orEmpty()}",
                    )
                    if (engine === created) {
                        app.overlays.report(OverlayStatus(bindingId, provider, phase, address, refusal))
                    }
                    if (phase == OverlayPhase.FAILED) main.post { release(created) }
                },
                onPeersChanged = { if (engine === created) app.overlays.peersChanged(bindingId, provider) },
            )
        }
    }

    /** A key the hub makes for this phone to join its network, asked on the hub's channel. */
    private fun askKey(app: NeutrinoApplication, bindingId: String, provider: String): ChannelResult<String> =
        runBlocking {
            app.connections.session(bindingId)?.overlayKey(provider)
                ?: ChannelResult.refused("hub_unreachable", "detail" to "this hub is not connected")
        }

    /** Tell the controller what passes now, and ask the running engine for its device again when it changed. */
    private fun renewIfStale() {
        val running = engine ?: return
        if (tun?.recheck() == true) engineQueue.execute { running.renew() }
    }

    /** An engine that stopped on a failure leaves the service free, with nothing more to report. */
    private fun release(stopped: OverlayEngine) {
        if (engine !== stopped) return
        val device = tun
        engine = null
        tun = null
        running = null
        engineQueue.execute {
            stopped.stop()
            device?.close()
        }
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

    private inner class ServiceTunBuilder(
        private val bindingId: String,
        private val provider: String,
        private val underlayHosts: List<String>,
    ) : TunBuilder {
        private var held: ParcelFileDescriptor? = null
        private var isClosed = false
        private var asked: Pair<List<String>, List<String>>? = null
        private var carried: List<String>? = null
        private var underlay: List<String>? = null

        /**
         * Tell the controller what the routes switch gives now.
         *
         * @return Whether the routes that pass now differ from those the device carries.
         */
        fun recheck(): Boolean = synchronized(this) {
            val (routes, own) = asked ?: return false
            choose(routes, own).routes != carried
        }

        private fun choose(routes: List<String>, own: List<String>): OverlayRouteChoice {
            val app = application as NeutrinoApplication
            val choice = OverlayRoutes.choose(
                routes,
                own,
                app.settingsStore.settings.value.isOverlayRoutesAccepted,
                localNetworks.values.flatten(),
                underlay.orEmpty(),
            )
            app.overlays.routesChosen(bindingId, provider, choice)
            return choice
        }

        /** The addresses the engine dials outside the network, resolved once, on the engine's thread. */
        private fun resolveUnderlay() {
            if (underlay != null) return
            underlay = underlayHosts.flatMap { host ->
                try {
                    InetAddress.getAllByName(host).filterIsInstance<Inet4Address>().map { "${it.hostAddress}/32" }
                } catch (_: UnknownHostException) {
                    emptyList()
                }
            }
        }

        override fun establish(
            address: String,
            prefix: Int,
            mtu: Int,
            routes: List<String>,
            dnsServers: List<String>,
            searchDomains: List<String>,
            isHandedOver: Boolean,
        ): Int? {
            resolveUnderlay()
            val own = OverlayRoutes.ownNetworks(address, prefix, provider)
            val chosen = choose(routes, own).routes
            val builder = Builder()
                .setSession("Neutrino")
                .setMtu(mtu)
                .addAddress(address, prefix)
            for (route in chosen) {
                val (network, length) = route.split('/').let { it[0] to (it.getOrNull(1)?.toInt() ?: 32) }
                if (':' !in network) builder.addRoute(network, length)
            }
            dnsServers.forEach { builder.addDnsServer(it) }
            searchDomains.forEach { builder.addSearchDomain(it) }
            synchronized(this) {
                if (isClosed) return null
                val device = builder.establish() ?: return null
                asked = routes to own
                carried = chosen
                Log.i(CLIENT_LOG_TAG, "virtual network $provider: the VPN interface carries $chosen of $routes")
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
