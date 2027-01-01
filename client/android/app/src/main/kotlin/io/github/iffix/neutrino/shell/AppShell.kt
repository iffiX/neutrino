package io.github.iffix.neutrino.shell

import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.displayCutout
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.union
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import io.github.iffix.neutrino.CLIENT_BOTTOM_BAR_HEIGHT_DP
import io.github.iffix.neutrino.CLIENT_SIDEBAR_MIN_WIDTH_DP
import io.github.iffix.neutrino.channel.HubJoin
import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.design.ArmState
import io.github.iffix.neutrino.design.LocalArm
import io.github.iffix.neutrino.design.LocalPageActionSlot
import io.github.iffix.neutrino.design.NeutrinoTheme
import io.github.iffix.neutrino.design.PageActionSlot
import io.github.iffix.neutrino.design.disarmOnPress
import io.github.iffix.neutrino.forward.PortForwards
import io.github.iffix.neutrino.overlay.OverlayJob
import io.github.iffix.neutrino.overlay.OverlayRouteChoice
import io.github.iffix.neutrino.remote_desktop.RemoteDesktopCore
import io.github.iffix.neutrino.remote_desktop.RemoteDesktopSessions
import io.github.iffix.neutrino.remote_desktop.RemoteDesktopViewer
import io.github.iffix.neutrino.screen.AppsScreen
import io.github.iffix.neutrino.screen.FilesScreen
import io.github.iffix.neutrino.screen.HubConfigDraft
import io.github.iffix.neutrino.screen.HubDetailsScreen
import io.github.iffix.neutrino.screen.HubsScreen
import io.github.iffix.neutrino.screen.JoinScreen
import io.github.iffix.neutrino.screen.RemoteDesktopScreen
import io.github.iffix.neutrino.screen.SettingsScreen
import io.github.iffix.neutrino.screen.TerminalScreen
import io.github.iffix.neutrino.settings.ClientSettings
import io.github.iffix.neutrino.terminal.TerminalTabs
import io.github.iffix.neutrino.update.ClientUpdate

/**
 * Every screen under one frame: the sidebar in a window wider than tall or at least 720 dp wide,
 * the bottom bar otherwise, the top bar over the open screen either way. Beside the sidebar
 * the open screen's body starts right of it, and its own action sits in the top bar. Pages change
 * with no transition.
 *
 * @param deviceName This phone's name, for the About card.
 * @param platform This phone's platform, for the About card.
 * @param version The app's version.
 * @param settings The settings in force.
 * @param overlayRoutes What the routes switch gives on the network that runs, null while none runs.
 * @param onSaveSettings What saving the settings does.
 * @param hubs Every hub joined, with its virtual network and its jobs.
 * @param join The join the app core runs.
 * @param update The app's own update.
 * @param actions What the screens can do.
 * @param terminalTabs Every terminal tab.
 * @param desktops The remote desktop Connects and the viewer open.
 * @param forwards The loopback forwards.
 * @param remoteDesktopCore What the remote desktop viewer draws and sends input with.
 */
@Composable
fun AppShell(
    deviceName: String,
    platform: String,
    version: String,
    settings: ClientSettings,
    overlayRoutes: OverlayRouteChoice?,
    onSaveSettings: (ClientSettings) -> Unit,
    hubs: List<HubView>,
    join: HubJoin,
    update: ClientUpdate,
    actions: ClientActions,
    terminalTabs: TerminalTabs,
    desktops: RemoteDesktopSessions,
    forwards: PortForwards,
    remoteDesktopCore: RemoteDesktopCore,
    offeredLink: String? = null,
    onLinkTaken: () -> Unit = {},
) {
    var consentFor by remember { mutableStateOf("") }
    val consent = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        if (result.resultCode == Activity.RESULT_OK && consentFor.isNotEmpty()) actions.connectOverlay(consentFor)
        consentFor = ""
    }
    val connectOverlay = { bindingId: String ->
        val ask = actions.overlayConsent()
        if (ask == null) {
            actions.connectOverlay(bindingId)
        } else {
            consentFor = bindingId
            consent.launch(ask)
        }
    }
    val saveConfig = { bindingId: String, saved: HubConfigDraft, draft: HubConfigDraft ->
        if (draft.disabledPaths != saved.disabledPaths || draft.isAutoConnect != saved.isAutoConnect) {
            actions.configureHub(bindingId, draft.disabledPaths.toList(), draft.isAutoConnect)
        }
        if (draft.network != saved.network) actions.pickOverlay(bindingId, draft.network)
        if (draft.isConnected != saved.isConnected) {
            val line = hubs.firstOrNull { it.binding.id == bindingId }?.overlay
            when {
                draft.isConnected -> connectOverlay(bindingId)
                line?.job == OverlayJob.CONNECTING -> actions.cancelOverlay(bindingId)
                else -> actions.disconnectOverlay(bindingId)
            }
        }
    }
    var detailsOf by rememberSaveable { mutableStateOf("") }
    val connecting by desktops.connecting.collectAsStateWithLifecycle()
    val desktopErrors by desktops.errors.collectAsStateWithLifecycle()
    val viewing by desktops.viewing.collectAsStateWithLifecycle()
    val forwardRows by forwards.rows.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val noticeAsk = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {}
    val askNotices = {
        val isAsked = Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) !=
            PackageManager.PERMISSION_GRANTED
        if (isAsked) noticeAsk.launch(Manifest.permission.POST_NOTIFICATIONS)
    }
    val arm = remember { ArmState() }
    val palette = NeutrinoTheme.palette
    val words = NeutrinoTheme.words
    val navigation = rememberNavController()
    val entry by navigation.currentBackStackEntryAsState()
    val screen = AppScreen.of(entry?.destination?.route)
    val tab = screen.parent ?: screen
    val open = { target: AppScreen -> openTab(navigation, target) }
    val back: (() -> Unit)? = if (screen.parent != null) ({ navigation.popBackStack() }) else null
    var joinDraft by rememberSaveable { mutableStateOf("") }
    LaunchedEffect(offeredLink) {
        val link = offeredLink ?: return@LaunchedEffect
        clearJoinForLink(join, actions::clearJoin)
        joinDraft = link
        openTab(navigation, AppScreen.HUBS)
        navigation.navigate(AppScreen.JOIN.route) { launchSingleTop = true }
        onLinkTaken()
    }
    CompositionLocalProvider(LocalArm provides arm) {
        BoxWithConstraints(modifier = Modifier.fillMaxSize().background(palette.bg).disarmOnPress(arm)) {
            val isWide = maxWidth > maxHeight || maxWidth >= CLIENT_SIDEBAR_MIN_WIDTH_DP.dp
            val slot = remember(isWide) { PageActionSlot(isHeader = isWide) }
            val sides = if (isWide) {
                Modifier.windowInsetsPadding(
                    WindowInsets.displayCutout.union(WindowInsets.navigationBars).only(WindowInsetsSides.Horizontal),
                )
            } else {
                Modifier
            }
            Row(modifier = Modifier.fillMaxSize().statusBarsPadding().then(sides)) {
                if (isWide) SideBar(current = tab, onOpen = open)
                Column(modifier = Modifier.weight(1f).fillMaxHeight().clipToBounds()) {
                    val detailsHub = hubs.firstOrNull { it.binding.id == detailsOf }
                    TopBar(
                        title = if (screen == AppScreen.DETAILS) {
                            detailsHub?.binding?.title.orEmpty()
                        } else {
                            words.word(screen.titleKey)
                        },
                        isRefreshing = hubs.any { it.jobs.isRefreshing },
                        onRefresh = actions::refresh,
                        onBack = back,
                        isWide = isWide,
                        action = slot.action,
                    )
                    val below = if (isWide) {
                        Modifier.windowInsetsPadding(WindowInsets.navigationBars.only(WindowInsetsSides.Bottom))
                    } else {
                        Modifier
                            .consumeWindowInsets(WindowInsets.navigationBars)
                            .consumeWindowInsets(PaddingValues(bottom = CLIENT_BOTTOM_BAR_HEIGHT_DP.dp))
                    }
                    CompositionLocalProvider(LocalPageActionSlot provides slot) {
                        NavHost(
                            navController = navigation,
                            startDestination = AppScreen.HUBS.route,
                            modifier = Modifier.weight(1f).then(below),
                            enterTransition = { EnterTransition.None },
                            exitTransition = { ExitTransition.None },
                            popEnterTransition = { EnterTransition.None },
                            popExitTransition = { ExitTransition.None },
                        ) {
                            val toJoin = {
                                actions.clearJoin()
                                joinDraft = ""
                                navigation.navigate(AppScreen.JOIN.route)
                            }
                            composable(AppScreen.HUBS.route) {
                                HubsScreen(
                                    hubs,
                                    onJoin = toJoin,
                                    onLeave = actions::leave,
                                    onReconnect = actions::reconnect,
                                    onOpenPanel = { bindingId ->
                                        askNotices()
                                        actions.openPanel(bindingId)
                                    },
                                    onDetails = { bindingId ->
                                        detailsOf = bindingId
                                        navigation.navigate(AppScreen.DETAILS.route)
                                    },
                                    onSaveConfig = saveConfig,
                                )
                            }
                            composable(AppScreen.DETAILS.route) {
                                if (detailsHub == null) {
                                    LaunchedEffect(Unit) { navigation.popBackStack() }
                                } else {
                                    HubDetailsScreen(
                                        detailsHub,
                                        language = settings.language,
                                        onStartTest = { actions.startTest(detailsHub.binding.id, it) },
                                        onExport = { actions.exportTest(detailsHub.binding.id) },
                                        onExportHtml = { state, tone ->
                                            actions.exportTestHtml(
                                                detailsHub.binding.id,
                                                words,
                                                settings.language,
                                                state,
                                                tone,
                                            )
                                        },
                                    )
                                }
                            }
                            composable(AppScreen.APPS.route) {
                                AppsScreen(
                                    hubs,
                                    forwards = forwardRows,
                                    portOf = forwards::portOf,
                                    onUse = { bindingId, appId ->
                                        askNotices()
                                        actions.useApp(bindingId, appId)
                                    },
                                    onOpen = actions::openApp,
                                )
                            }
                            composable(AppScreen.FILES.route) {
                                FilesScreen(
                                    hubs,
                                    hasLogin = actions::hasShareLogin,
                                    onLogin = actions::giveShareLogin,
                                    onForget = actions::forgetShareLogin,
                                    onOpen = actions::openShare,
                                )
                            }
                            composable(AppScreen.TERMINALS.route) { TerminalScreen(hubs, terminalTabs) }
                            composable(AppScreen.REMOTE_DESKTOP.route) {
                                RemoteDesktopScreen(
                                    hubs,
                                    connecting = connecting,
                                    errors = desktopErrors,
                                    viewingKey = viewing?.first,
                                    onConnect = actions::connectDesktop,
                                )
                            }
                            composable(AppScreen.SETTINGS.route) {
                                SettingsScreen(
                                    saved = settings,
                                    routes = overlayRoutes,
                                    deviceName = deviceName,
                                    platform = platform,
                                    version = version,
                                    update = update,
                                    onSave = onSaveSettings,
                                    onCheckUpdate = actions::checkUpdate,
                                    onUpdate = actions::updateClient,
                                    onCancelUpdate = actions::cancelClientUpdate,
                                )
                            }
                            composable(AppScreen.JOIN.route) {
                                JoinScreen(
                                    join = join,
                                    offered = joinDraft,
                                    onJoin = actions::join,
                                    onJoined = {
                                        actions.clearJoin()
                                        joinDraft = ""
                                        navigation.popBackStack()
                                    },
                                )
                            }
                        }
                    }
                    if (!isWide) BottomBar(current = tab, onOpen = open)
                }
            }
            viewing?.let { (_, target) ->
                RemoteDesktopViewer(target, remoteDesktopCore, onCopied = {
                    actions.copy(it)
                }, onClose = actions::closeDesktop)
            }
        }
    }
}

/**
 * Clears the last join's outcome before Join shows a link the system handed over; a join that runs
 * keeps its state, and Join shows it until it ends.
 *
 * @param join The join the app core runs.
 * @param clearJoin What clears the last join's outcome.
 */
internal fun clearJoinForLink(join: HubJoin, clearJoin: () -> Unit) {
    if (!join.isJoining) clearJoin()
}

private fun openTab(navigation: NavHostController, target: AppScreen) {
    navigation.navigate(target.route) {
        popUpTo(navigation.graph.findStartDestination().id) { saveState = true }
        launchSingleTop = true
        restoreState = true
    }
}
