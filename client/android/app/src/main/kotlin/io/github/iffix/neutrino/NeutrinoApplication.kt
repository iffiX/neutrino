package io.github.iffix.neutrino

import android.app.Activity
import android.app.Application
import android.content.Context
import android.content.Intent
import android.net.ConnectivityManager
import android.net.LinkAddress
import android.net.LinkProperties
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.Settings
import android.util.Log
import androidx.core.content.ContextCompat
import io.github.iffix.neutrino.binding.BindingStore
import io.github.iffix.neutrino.binding.KeystoreSecretSealer
import io.github.iffix.neutrino.channel.ChannelResult
import io.github.iffix.neutrino.channel.ClientMachine
import io.github.iffix.neutrino.channel.HubConnections
import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.files.ShareLogin
import io.github.iffix.neutrino.files.ShareLoginStore
import io.github.iffix.neutrino.files.ShareRoot
import io.github.iffix.neutrino.files.SmbShareClient
import io.github.iffix.neutrino.forward.LocalPortTable
import io.github.iffix.neutrino.forward.PortForwardRow
import io.github.iffix.neutrino.forward.PortForwards
import io.github.iffix.neutrino.forward.TransportLocalForwarder
import io.github.iffix.neutrino.overlay.OverlayController
import io.github.iffix.neutrino.overlay.OverlayLocalNetwork
import io.github.iffix.neutrino.overlay.ServiceOverlayLauncher
import io.github.iffix.neutrino.path_test.PathTestLine
import io.github.iffix.neutrino.path_test.PathTests
import io.github.iffix.neutrino.path_test.TransportPathTestProbe
import io.github.iffix.neutrino.remote_desktop.MissingRemoteDesktopCore
import io.github.iffix.neutrino.remote_desktop.RemoteDesktopChoiceStore
import io.github.iffix.neutrino.remote_desktop.RemoteDesktopCore
import io.github.iffix.neutrino.remote_desktop.RemoteDesktopSessions
import io.github.iffix.neutrino.remote_desktop.RustDeskNative
import io.github.iffix.neutrino.remote_desktop.RustDeskRemoteDesktopCore
import io.github.iffix.neutrino.settings.ClientSettingsStore
import io.github.iffix.neutrino.terminal.TerminalHub
import io.github.iffix.neutrino.terminal.TerminalTabs
import io.github.iffix.neutrino.transport.ClientTransport
import io.github.iffix.neutrino.transport.GomobileTransportLibrary
import io.github.iffix.neutrino.transport.LocalSocketTransportDialer
import io.github.iffix.neutrino.transport.TransportStream
import io.github.iffix.neutrino.update.ApkInstaller
import io.github.iffix.neutrino.update.ClientUpdater
import io.github.iffix.neutrino.update.HttpUpdateFetcher
import io.github.iffix.neutrino.usage.HubUsageLine
import io.github.iffix.neutrino.usage.HubUsageMeter
import java.io.File
import java.io.IOException
import java.net.Inet4Address
import java.net.InetAddress
import java.net.UnknownHostException
import java.util.Locale
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.transformLatest
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put

/** The app's process: what outlives one screen, made once. */
class NeutrinoApplication : Application() {
    /** Where every session and every service runs; a job that fails is logged and ends alone. */
    val scope: CoroutineScope = appScope()

    /** The language, the theme and whether the app tries to take the virtual network's routes. */
    val settingsStore: ClientSettingsStore by lazy {
        ClientSettingsStore(
            preferences = getSharedPreferences(CLIENT_SETTINGS_FILE_NAME, Context.MODE_PRIVATE),
            phoneLanguage = Locale.getDefault().toLanguageTag(),
        )
    }

    /** Every hub joined, sealed under the Keystore's key. */
    val bindingStore: BindingStore by lazy {
        BindingStore(File(noBackupFilesDir, CLIENT_BINDINGS_FILE_NAME), KeystoreSecretSealer(CLIENT_KEYSTORE_ALIAS))
    }

    /** What this phone says about itself to every hub. */
    val machine: ClientMachine by lazy {
        ClientMachine(
            machineId = bindingStore.machineId,
            hostname = deviceName,
            arch = architecture,
            version = BuildConfig.VERSION_NAME,
        )
    }

    /** The transport the app embeds, started once in this process, and its local channel. */
    val transport: ClientTransport by lazy {
        ClientTransport(
            library = GomobileTransportLibrary(),
            directory = noBackupFilesDir.path,
            dialerOf = ::LocalSocketTransportDialer,
            scope = scope,
        )
    }

    /** One session per hub joined. */
    val connections: HubConnections by lazy {
        HubConnections(
            store = bindingStore,
            transport = transport,
            machine = machine,
            resolveHubName = ::resolveHubName,
            scope = scope,
            onLeaving = { bindingId ->
                overlays.forget(bindingId)
                remoteDesktops.forget(bindingId)
                remoteDesktopChoices.forget(bindingId)
                portForwards.forget(bindingId)
                pathTests.forget(bindingId)
                usage.forget(bindingId)
            },
            hasNetwork = ::hasNetwork,
            countBytes = usage::count,
            countSession = usage::session,
            onSessionOpened = usage::startSession,
        )
    }

    /** The bytes each hub's streams carry: today's, and the live session's. */
    val usage: HubUsageMeter by lazy { HubUsageMeter(File(noBackupFilesDir, CLIENT_USAGE_FILE_NAME), scope) }

    /** The app's own update, from the release sites the build stamped. */
    val updater: ClientUpdater by lazy {
        ClientUpdater(
            sites = CLIENT_RELEASE_SITES,
            currentVersion = BuildConfig.VERSION_NAME,
            os = CLIENT_PLATFORM_OS,
            arch = architecture,
            fetcher = HttpUpdateFetcher(scope),
            install = ApkInstaller(this)::install,
            directory = File(cacheDir, CLIENT_UPDATE_DIR),
            scope = scope,
        )
    }

    /** Each hub's performance test, the last finished one kept with the binding. */
    val pathTests: PathTests by lazy {
        PathTests(TransportPathTestProbe(transport), scope, keep = { bindingId, test ->
            try {
                bindingStore.update(bindingId) { it.copy(test = test) }
            } catch (error: IOException) {
                Log.w(CLIENT_LOG_TAG, "the test of $bindingId was not kept: ${error.message}")
            }
        })
    }

    /** Each hub's virtual network, and the one network the VPN runs. */
    val overlays: OverlayController by lazy {
        OverlayController(
            store = bindingStore,
            launcher = ServiceOverlayLauncher(this),
            scope = scope,
            localNetworks = ::localNetworks,
            onPeersChanged = { bindingId -> connections.session(bindingId)?.networkChanged() },
        ) { bindingId, route -> connections.session(bindingId)?.overlayChanged(route) }
    }

    /**
     * The one state document every screen draws: each hub with its virtual network, its panel's forward,
     * its counted bytes, its performance test and its jobs.
     */
    val hubs: StateFlow<List<HubView>> by lazy {
        combine(
            connections.views,
            overlays.lines,
            portForwards.rows,
            usage.lines,
            pathTests.lines,
        ) { views, lines, forwards, counts, tests ->
            views.map { view ->
                val id = view.binding.id
                val line = (lines[id] ?: view.overlay).copy(isAutoConnect = view.binding.isAutoConnect)
                val panel = forwards[PortForwards.panelKeyOf(id)] ?: PortForwardRow()
                val count = counts[id] ?: HubUsageLine()
                val test = tests[id] ?: PathTestLine()
                view.copy(
                    overlay = line,
                    panelForward = panel.localPort,
                    jobError = view.jobError ?: panel.error ?: test.error,
                    jobs = view.jobs.copy(
                        overlayJob = line.job,
                        isOpeningPanel = panel.job != null,
                        isTesting = test.run != null,
                    ),
                    usageToday = count.today,
                    sessionUpBytes = if (view.isConnected) count.sessionUpBytes else 0,
                    sessionDownBytes = if (view.isConnected) count.sessionDownBytes else 0,
                    test = test.test ?: view.binding.test,
                    testRun = test.run,
                )
            }
        }.stateIn(scope, SharingStarted.Eagerly, emptyList())
    }

    /** The remote desktop Connects and the one viewer open, each viewer dialling its entry's forward. */
    val remoteDesktops: RemoteDesktopSessions by lazy {
        RemoteDesktopSessions(
            material = { bindingId, entryId ->
                connections.session(bindingId)?.openService(entryId) ?: ChannelResult.refused("unknown_hub")
            },
            forward = portForwards::hold,
            release = portForwards::release,
            scope = scope,
            choiceOf = remoteDesktopChoices::get,
        )
    }

    /** Each shared desktop's codec and quality. */
    val remoteDesktopChoices: RemoteDesktopChoiceStore by lazy {
        RemoteDesktopChoiceStore(getSharedPreferences(CLIENT_SETTINGS_FILE_NAME, Context.MODE_PRIVATE))
    }

    /** The loopback forwards of every app in use, of the shared desktops and of the hubs' panels. */
    val portForwards: PortForwards by lazy {
        PortForwards(
            material = { bindingId, args ->
                connections.session(bindingId)?.openService(args) ?: ChannelResult.refused("unknown_hub")
            },
            forwarder = TransportLocalForwarder(transport),
            scope = scope,
            table = LocalPortTable(getSharedPreferences(CLIENT_SETTINGS_FILE_NAME, Context.MODE_PRIVATE)),
        )
    }

    /** Every share the connected hubs publish, as roots of the system's Files, held a minute past a drop. */
    @OptIn(ExperimentalCoroutinesApi::class)
    val shareRoots: StateFlow<List<ShareRoot>> by lazy {
        connections.views.transformLatest { hubs ->
            while (true) {
                val now = System.currentTimeMillis()
                emit(ShareRoot.all(hubs, now))
                val end = ShareRoot.holdEndsAt(hubs, now) ?: break
                delay(end - now)
            }
        }.stateIn(scope, SharingStarted.Eagerly, emptyList())
    }

    /** The shares' logins. */
    val shareLogins: ShareLoginStore by lazy {
        ShareLoginStore(
            File(noBackupFilesDir, CLIENT_SHARE_LOGINS_FILE_NAME),
            KeystoreSecretSealer(CLIENT_KEYSTORE_ALIAS),
        )
    }

    /** The SMB connections the shares are read through. */
    val shares: SmbShareClient by lazy {
        SmbShareClient(
            CLIENT_SHARE_IO_TIMEOUT_S,
            CLIENT_SHARE_IDLE_PROBE_S,
            CLIENT_SHARE_PROBE_TIMEOUT_S,
        ) { root -> openConnect(root.bindingId, root.entryId) }
    }

    /** Every terminal tab. */
    val terminalTabs: TerminalTabs by lazy {
        TerminalTabs(
            opener = { bindingId ->
                connections.session(bindingId)?.takeIf { it.view.value.isConnected }?.let { session ->
                    object : TerminalHub {
                        override fun open(open: JsonObject) = session.openStream(open)

                        override suspend fun persist(sessionId: String, isPersistent: Boolean, isShared: Boolean) =
                            session.persist(sessionId, isPersistent, isShared)

                        override suspend fun stopSession(sessionId: String) = session.stopSession(sessionId)
                    }
                }
            },
            scope = scope,
        )
    }

    /** What the remote desktop viewer decodes and sends input with. */
    val remoteDesktopCore: RemoteDesktopCore by lazy {
        if (RustDeskNative.isLoaded) RustDeskRemoteDesktopCore(filesDir.path) else MissingRemoteDesktopCore()
    }

    /** The name this phone goes by: the one the person gave it, else its model. */
    val deviceName: String
        get() = Settings.Global.getString(contentResolver, Settings.Global.DEVICE_NAME) ?: Build.MODEL

    /** The machine this build runs on, as the hub names architectures. */
    val architecture: String
        get() = when (Build.SUPPORTED_ABIS.firstOrNull()) {
            "arm64-v8a" -> "arm64"
            "x86_64" -> "amd64"
            else -> Build.SUPPORTED_ABIS.firstOrNull().orEmpty()
        }

    /**
     * The login the hub hands for a machine's share, read with the `service` frame at each connect
     * and kept nowhere.
     *
     * @param root The share.
     * @return The share's SMB user and password.
     * @throws ConnectRefusedException When the hub refuses the material or names no user.
     */
    fun hubShareLogin(root: ShareRoot): ShareLogin {
        val answer = runBlocking {
            connections.session(root.bindingId)?.openService(root.entryId) ?: ChannelResult.refused("unknown_hub")
        }
        val material = when (answer) {
            is ChannelResult.Refused -> throw ConnectRefusedException(answer.code, answer.params)
            is ChannelResult.Ok -> answer.value
        }
        val user = (material["user"] as? JsonPrimitive)?.content.orEmpty()
        val password = (material["password"] as? JsonPrimitive)?.content.orEmpty()
        if (user.isEmpty()) throw ConnectRefusedException("share_hub_login_rejected", JsonObject(emptyMap()))
        return ShareLogin(user, password)
    }

    override fun onCreate() {
        super.onCreate()
        transport.start()
        usage.start()
        pathTests.follow()
        updater.start()
        connections.start()
        overlays.start()
        terminalTabs.follow(connections.views)
        portForwards.follow(connections.views, transport.forwardEnds)
        scope.launch { ClientCoreHold.changes(bindingStore.bindings).collect { if (it) holdCore() } }
        scope.launch {
            shareRoots.collect {
                contentResolver.notifyChange(DocumentsContract.buildRootsUri(CLIENT_FILES_AUTHORITY), null)
            }
        }
        registerActivityLifecycleCallbacks(ForegroundWatch())
        val connectivity = getSystemService(ConnectivityManager::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val request = NetworkRequest.Builder()
                .addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                .addCapability(NetworkCapabilities.NET_CAPABILITY_NOT_VPN)
                .build()
            connectivity.registerBestMatchingNetworkCallback(request, NetworkWatch(), Handler(Looper.getMainLooper()))
        } else {
            connectivity.registerDefaultNetworkCallback(NetworkWatch())
        }
    }

    private fun holdCore() {
        try {
            ContextCompat.startForegroundService(this, Intent(this, ClientCoreService::class.java))
        } catch (error: IllegalStateException) {
            Log.w(CLIENT_LOG_TAG, "the app core's service could not start: ${error.message}")
        }
    }

    private fun openConnect(bindingId: String, entryId: String): ChannelResult<TransportStream> {
        val open = buildJsonObject {
            put("kind", "connect")
            put("id", entryId)
        }
        return connections.session(bindingId)?.openStream(open) ?: ChannelResult.refused("unknown_hub")
    }

    /** The addresses the phone holds on its networks that are not a VPN. */
    private fun localNetworks(): List<OverlayLocalNetwork> {
        val connectivity = getSystemService(ConnectivityManager::class.java)

        @Suppress("DEPRECATION")
        val networks = connectivity.allNetworks
        return networks.filter {
            connectivity.getNetworkCapabilities(it)?.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_VPN) == true
        }.flatMap { OverlayLocalNetwork.ofLink(connectivity.getLinkProperties(it)) }
    }

    private fun hasNetwork(): Boolean = getSystemService(ConnectivityManager::class.java).activeNetwork != null

    private suspend fun resolveHubName(): String? = withContext(Dispatchers.IO) {
        withTimeoutOrNull(CLIENT_CONNECT_TIMEOUT_S * 1000) {
            try {
                InetAddress.getAllByName(CLIENT_HUB_NAME).firstOrNull { it is Inet4Address }?.hostAddress
            } catch (_: UnknownHostException) {
                null
            }
        }
    }

    private inner class ForegroundWatch : ActivityLifecycleCallbacks {
        private var started = 0

        override fun onActivityStarted(activity: Activity) {
            started += 1
            if (started != 1) return
            shares.markStale()
            connections.resume()
            if (bindingStore.bindings.value.isNotEmpty()) holdCore()
        }

        override fun onActivityStopped(activity: Activity) {
            started -= 1
            if (started == 0) scope.launch(Dispatchers.IO) { usage.write() }
        }

        override fun onActivityCreated(activity: Activity, savedInstanceState: Bundle?) = Unit

        override fun onActivityResumed(activity: Activity) = Unit

        override fun onActivityPaused(activity: Activity) = Unit

        override fun onActivitySaveInstanceState(activity: Activity, outState: Bundle) = Unit

        override fun onActivityDestroyed(activity: Activity) = Unit
    }

    /**
     * The phone's best network that is not a VPN on Android 12 and later, the app's default network
     * before. A new one coming up, the current one going down, or its addresses changing is a network
     * change for every hub. The first network seen at start is not.
     */
    private inner class NetworkWatch : ConnectivityManager.NetworkCallback() {
        private var current: Network? = null
        private var addresses: List<LinkAddress> = emptyList()
        private var hasSeen = false

        override fun onAvailable(network: Network) {
            val previous = current
            current = network
            val isChange = hasSeen && previous != network
            hasSeen = true
            if (isChange) connections.networkChanged()
        }

        override fun onLost(network: Network) {
            if (network != current) return
            current = null
            addresses = emptyList()
            connections.networkChanged()
        }

        override fun onLinkPropertiesChanged(network: Network, linkProperties: LinkProperties) {
            if (network != current) return
            val previous = addresses
            addresses = linkProperties.linkAddresses
            if (previous.isNotEmpty() && previous.toSet() != addresses.toSet()) connections.networkChanged()
        }
    }
}
