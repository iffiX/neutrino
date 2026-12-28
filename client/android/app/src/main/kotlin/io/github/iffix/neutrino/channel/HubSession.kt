package io.github.iffix.neutrino.channel

import android.os.SystemClock
import android.util.Log
import io.github.iffix.neutrino.CLIENT_ADDRESS_SCHEME
import io.github.iffix.neutrino.CLIENT_BACKOFF_MAX_S
import io.github.iffix.neutrino.CLIENT_BACKOFF_MIN_S
import io.github.iffix.neutrino.CLIENT_CLOUDFLARE_SCHEME
import io.github.iffix.neutrino.CLIENT_CONNECT_TIMEOUT_S
import io.github.iffix.neutrino.CLIENT_HUB_ROLE
import io.github.iffix.neutrino.CLIENT_LOG_TAG
import io.github.iffix.neutrino.CLIENT_PING_INTERVAL_S
import io.github.iffix.neutrino.CLIENT_PROTOCOL_REFUSAL_CODES
import io.github.iffix.neutrino.CLIENT_REFRESH_TIMEOUT_S
import io.github.iffix.neutrino.CLIENT_REFUSAL_CODE_ADMISSION_PAUSED
import io.github.iffix.neutrino.CLIENT_REFUSAL_CODE_BINDING_UNKNOWN
import io.github.iffix.neutrino.CLIENT_REFUSAL_CODE_CONTROL_UNAVAILABLE
import io.github.iffix.neutrino.CLIENT_REFUSAL_CODE_DISABLED
import io.github.iffix.neutrino.CLIENT_REFUSAL_CODE_REPLACED
import io.github.iffix.neutrino.CLIENT_REFUSAL_LOG_INTERVAL_S
import io.github.iffix.neutrino.CLIENT_REPORT_INTERVAL_S
import io.github.iffix.neutrino.CLIENT_ROLE
import io.github.iffix.neutrino.CLIENT_ROUND_RETRIED_CODES
import io.github.iffix.neutrino.CLIENT_ROUND_SILENT_CODES
import io.github.iffix.neutrino.CLIENT_RTT_HISTORY_S
import io.github.iffix.neutrino.CLIENT_STREAM_KIND_SHELL
import io.github.iffix.neutrino.CLIENT_STREAM_TIMEOUT_S
import io.github.iffix.neutrino.CLIENT_USAGE_INTERVAL_S
import io.github.iffix.neutrino.PROTOCOL
import io.github.iffix.neutrino.TRANSPORT_JOIN_TIMEOUT_S
import io.github.iffix.neutrino.binding.BindingStore
import io.github.iffix.neutrino.binding.HubBinding
import io.github.iffix.neutrino.overlay.OverlayChoice
import io.github.iffix.neutrino.path_test.PathTestPlan
import io.github.iffix.neutrino.transport.ClientTransport
import io.github.iffix.neutrino.transport.TransportEvent
import io.github.iffix.neutrino.transport.TransportRoundCandidate
import io.github.iffix.neutrino.transport.TransportStream
import java.io.IOException
import java.net.URI
import java.net.URISyntaxException
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap
import kotlin.math.round
import kotlin.math.roundToLong
import kotlin.time.Duration.Companion.nanoseconds
import kotlin.time.DurationUnit
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonObjectBuilder
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.longOrNull
import kotlinx.serialization.json.put

/**
 * One hub's channel, run by the transport the app embeds: the binding's ticket spent with the
 * transport's `join`, then `dial` with every candidate address and its path, the `hello` on each
 * session the transport opens, the state taken and the reports sent, and the row's state from the
 * transport's events.
 *
 * A round dials the hub's address on every virtual network the hub publishes, on or not, the
 * address the hub's name resolves to, and the binding's addresses, each with the path it reaches
 * the hub by. The view is
 * `connecting` while a round dials, `connected` from the `welcome`, and `waiting` with a
 * [HubWaitReason] otherwise, counting down to the next round the transport names. Every address
 * failing waits as `hub_silent`, or `hub_off_overlay` while this phone is on the hub's virtual
 * network, or as `no_network` while the phone has no network; `hub_untrusted` waits 60 s;
 * `binding_unknown`, a protocol refusal and `replaced` wait for a person. A session that ends with
 * no refusal is dialled again at once by the transport. A session the transport moved to a better
 * path is greeted again, and the channel stays connected. The live session sends a `ping` frame
 * every 20 s and once after each welcome, and the `pong` echoing its nonce sets the view's `rttMs`
 * and fills the heartbeat of the last 10 minutes that ping added.
 *
 * The view lists every path the hub has, the paths of its candidates and of its virtual networks,
 * with what each did in the last round: `won` for the round's winner, and `switched_off` for a path
 * switched off in Configure, which is not dialled. The hub's address on every virtual network it
 * publishes is dialled whether this phone's own network is on or not, since another app's VPN may
 * reach it.
 *
 * A binding whose ticket is unspent spends it with the transport's `join`; a refusal of the
 * ticket is `join_refused` with its code, and no round runs after it, except `admission_paused`:
 * the ticket is kept, and the join runs again after the `retry_after_s` it names. A binding of
 * 0.5's shape, with no hub key, is `join_refused` with `hub_key_missing` and dials nothing.
 *
 * @param bindingId The binding the session is for, and the name the transport knows it by.
 * @param store Where the binding is kept and noted.
 * @param transport The transport's local channel.
 * @param machine What this phone says about itself.
 * @param resolveHubName The IPv4 address `hub.neutrino.internal` resolves to here, or null.
 * @param onJoined Called with the binding's id and the hub's id for it once its ticket is spent.
 * @param onWelcomed Called with the binding's id and the hub id after each welcome, before the binding
 *   takes that id and before the session's first state is read.
 * @param clock The time in milliseconds, stamped on the view when the live session ends and for the next round.
 * @param localNetworks The networks this phone holds an address in, read for each candidate's path.
 * @param nanoClock The time in nanoseconds, by which each ping's round trip is measured.
 * @param hasNetwork Whether the phone has a network at all, read when a round ended with no session.
 * @param writeLog Writes one log line.
 * @param countBytes Counts the bytes the session's streams carried since the last count, as the transport's
 *   `usage` names them: the stream's feature, the path, the bytes to the hub and from it, and the app's title
 *   and machine for an app's stream.
 * @param countSession Takes what the live session's connection carried each way since it opened.
 * @throws IllegalArgumentException When the store holds no binding with [bindingId].
 */
class HubSession(
    val bindingId: String,
    private val store: BindingStore,
    private val transport: ClientTransport,
    private val machine: ClientMachine,
    private val resolveHubName: suspend () -> String?,
    private val onJoined: (String, String) -> Unit = { _, _ -> },
    private val onWelcomed: (String, String) -> Unit = { _, _ -> },
    private val clock: () -> Long = System::currentTimeMillis,
    private val localNetworks: () -> List<ChannelLocalNetwork> = ChannelPath::deviceNetworks,
    private val nanoClock: () -> Long = SystemClock::elapsedRealtimeNanos,
    private val hasNetwork: () -> Boolean = { true },
    private val writeLog: (String) -> Unit = { Log.i(CLIENT_LOG_TAG, it) },
    private val countBytes: (String, String, Long, Long, Pair<String, String>?) -> Unit = { _, _, _, _, _ -> },
    private val countSession: (Long, Long) -> Unit = { _, _ -> },
) {
    private val current = MutableStateFlow(HubView(requireNotNull(store.get(bindingId))))
    private val news = Channel<Unit>(Channel.CONFLATED)
    private val requests = ConcurrentHashMap<String, CompletableDeferred<ChannelResult<JsonObject>>>()
    private var job: Job? = null
    private var scope: CoroutineScope? = null
    private var refreshTimer: Job? = null
    private var countdown: Job? = null
    private var liveJobs: Job? = null
    private var backoffS = CLIENT_BACKOFF_MIN_S
    private var stateHash = ""
    private var sessionAddress = ""
    private var dialled: List<ChannelCandidate>? = null

    // What each path did in the last round, by its word: the result and the handshake in milliseconds.
    private var roundResults: Map<String, Pair<String, Double?>> = emptyMap()

    // Every address of the hub with its path, as the last dial read them.
    private var everyDialled: List<ChannelCandidate> = emptyList()

    @Volatile
    private var sessionProtocol = PROTOCOL

    // The path the live session's connection is on.
    @Volatile
    private var sessionPath = ""

    // The control_unavailable refusals since the line at unavailableLoggedAtMillis. It is null outside a run.
    private var unavailableCount = 0
    private var unavailableLoggedAtMillis: Long? = null

    @Volatile
    private var held: HubWaitReason? = null

    @Volatile
    private var isLive = false

    @Volatile
    private var isJoining = false

    @Volatile
    private var overlay: ChannelOverlayRoute? = null

    @Volatile
    private var pingNonce = ""

    @Volatile
    private var pingSentNanos = 0L

    /** The hub as the screens read it. */
    val view: StateFlow<HubView> = current.asStateFlow()

    /**
     * Join and dial the hub, and follow the transport's events until [stop].
     *
     * @param scope Where the session's work and the refresh's timer run.
     */
    fun start(scope: CoroutineScope) {
        this.scope = scope
        if (job != null) return
        val events = transport.subscribe(bindingId)
        job = scope.launch {
            val binding = store.get(bindingId) ?: return@launch
            if (binding.isKeyMissing) {
                hold(HubWaitReason.JOIN_REFUSED, ChannelResult.refused("hub_key_missing"))
                return@launch
            }
            if (binding.isPending && !join()) return@launch
            dial(isForced = true)
            for (event in events) take(event)
        }
    }

    /** Stop following the hub, and tell the transport to dial it no more. */
    fun stop() {
        job?.cancel()
        job = null
        refreshTimer?.cancel()
        countdown?.cancel()
        endLive()
        transport.unsubscribe(bindingId)
        scope?.launch { transport.command("undial", fields()) }
    }

    /** Take the binding back from a client that replaced this one, and dial now. */
    fun reconnect() {
        if (held != HubWaitReason.REPLACED) return
        held = null
        backoffS = CLIENT_BACKOFF_MIN_S
        current.update { it.dialling() }
        scope?.launch { dial(isForced = true) }
    }

    /**
     * A network changed: a virtual network of the hub's turned on or its peer list changed, the
     * phone's connectivity changed, or the hub's state named other addresses. A hub that waits for
     * a person, or the hub's admission, runs nothing; any other hub dials its candidates again and
     * starts a round now, beside the live session when there is one, with the backoff at its floor.
     */
    fun networkChanged() {
        when (held) {
            null -> Unit
            HubWaitReason.NO_NETWORK -> held = null
            else -> return
        }
        val reason = current.value.waitReason
        if (reason == HubWaitReason.DISABLED || reason == HubWaitReason.ADMISSION_PAUSED) return
        backoffS = CLIENT_BACKOFF_MIN_S
        if (isJoining) {
            news.trySend(Unit)
            return
        }
        scope?.launch { roundNow() }
    }

    /** The app came back to the foreground: a hub with no live session runs a round now, as on a network change. */
    fun resume() {
        if (!isLive) networkChanged()
    }

    /**
     * The hub's virtual network this phone is on, or none: its address is a candidate of every
     * round, and a network turning on is a network change.
     *
     * @param route The network that is on, or null once it is off.
     */
    fun overlayChanged(route: ChannelOverlayRoute?) {
        val previous = overlay
        overlay = route
        if (route != null && route != previous) {
            networkChanged()
        } else if (route == null && previous != null) {
            scope?.launch { dial() }
        }
    }

    /**
     * A person pressed refresh: the hub is asked again. A connected hub gets a report with
     * `is_refresh`; a hub with no live session runs a round now. A replaced or disabled hub, or one
     * that waits only for Leave, takes no refresh. The refresh ends on a state frame, a code, or after 10 s.
     *
     * @return Whether the hub entered refreshing, or already was.
     */
    fun refresh(): Boolean {
        val isStopped = held == HubWaitReason.REPLACED || held == HubWaitReason.UNKNOWN_DEVICE ||
            held == HubWaitReason.JOIN_REFUSED
        if (isStopped || current.value.isDisabled) return false
        if (current.value.jobs.isRefreshing) return true
        current.update { it.copy(jobs = it.jobs.copy(isRefreshing = true)) }
        refreshTimer?.cancel()
        refreshTimer = scope?.launch {
            delay(CLIENT_REFRESH_TIMEOUT_S * 1000)
            refreshTimer = null
            current.update { it.copy(jobs = it.jobs.copy(isRefreshing = false)) }
        }
        if (isLive) {
            report(isRefresh = true)
        } else {
            if (held == HubWaitReason.TOO_OLD || held == HubWaitReason.NO_NETWORK) held = null
            backoffS = CLIENT_BACKOFF_MIN_S
            if (isJoining) news.trySend(Unit) else scope?.launch { roundNow() }
        }
        return true
    }

    /**
     * Open one stream on the live session, on a local connection of its own. Blocks until the hub answers.
     *
     * @param open The stream's `open` record, `{kind, ...args}`.
     * @return The stream, or the refusal; `hub_unreachable` while the hub is not connected.
     */
    fun openStream(open: JsonObject): ChannelResult<TransportStream> {
        if (!isLive) return ChannelResult.refused("hub_unreachable", "detail" to "this hub is not connected")
        return transport.open(bindingId, open)
    }

    /**
     * What a performance test pressed now runs: each path switched on with its candidates and the probe's
     * `hello`; the live path alone on a session of protocol 4; each path's handshake alone while the hub
     * is not connected.
     *
     * @return The plan.
     */
    fun testPlan(): PathTestPlan {
        val view = current.value
        val enabled = view.paths.filter { it.isEnabled }
        val candidates = everyDialled.groupBy { it.path }
        val binding = store.get(bindingId) ?: view.binding
        return when {
            !isLive -> PathTestPlan(enabled, candidates, hello = null, isLive = false)

            sessionProtocol < PROTOCOL -> PathTestPlan(
                enabled.filter { it.path == sessionPath },
                emptyMap(),
                hello = null,
                isLive = true,
            )

            else -> PathTestPlan(
                enabled,
                candidates,
                ChannelFrames.hello(binding, machine, sessionProtocol, true),
                false,
            )
        }
    }

    /**
     * The paths switched off in Configure changed: the candidates are given again at once. A round starts with them
     * while no session is live, when a path was switched on, or when the live session's path was switched off.
     *
     * @param previous The paths switched off before the change.
     */
    fun pathsChanged(previous: List<String>) {
        scope?.launch {
            val disabled = store.get(bindingId)?.disabledPaths.orEmpty()
            val isRoundDue = !isLive || sessionPath in disabled || previous.any { it !in disabled }
            dial(isForced = true)
            if (isRoundDue) transport.command("round", fields())
        }
    }

    /**
     * The material one published entry takes from the hub: the reply to a `service` frame.
     *
     * @param entryId The entry's id.
     * @return The reply's params, or its refusal.
     */
    suspend fun openService(entryId: String): ChannelResult<JsonObject> =
        openService(ChannelFrames.args("id" to entryId))

    /**
     * What the hub hands this phone on a `service` frame: an entry's material for `{id}`, the
     * panel's one-time `{token}` for `{is_panel: true}`. The material is logged nowhere.
     *
     * @param args The frame's arguments.
     * @return The reply's params, or its refusal.
     */
    suspend fun openService(args: Map<String, JsonElement>): ChannelResult<JsonObject> =
        ask { ChannelFrames.service(it, args) }

    /**
     * Set whether a kept shell stays and whether others can attach to it.
     *
     * @param sessionId The session.
     * @param isPersistent Whether it outlives every window.
     * @param isShared Whether every client with terminal rights on the machine lists it.
     * @return The reply, or its refusal.
     */
    suspend fun persist(sessionId: String, isPersistent: Boolean, isShared: Boolean): ChannelResult<JsonObject> =
        ask { ChannelFrames.persist(it, sessionId, isPersistent, isShared) }

    /**
     * End a kept shell and every program in it.
     *
     * @param sessionId The session.
     * @return The reply, or its refusal.
     */
    suspend fun stopSession(sessionId: String): ChannelResult<JsonObject> =
        ask { ChannelFrames.stopSession(it, sessionId) }

    /**
     * A key the hub makes for this phone to join one of its overlays: the reply to an `overlay_key` frame.
     * The key is logged nowhere.
     *
     * @param provider The overlay, `tailscale`.
     * @return The key, or the hub's refusal; a reply with no key is `overlay_unknown {provider}`.
     */
    suspend fun overlayKey(provider: String): ChannelResult<String> =
        when (val answer = ask { ChannelFrames.overlayKey(it, provider) }) {
            is ChannelResult.Refused -> answer

            is ChannelResult.Ok -> (answer.value["auth_key"] as? JsonPrimitive)?.content?.takeIf { it.isNotEmpty() }
                ?.let { ChannelResult.Ok(it) }
                ?: ChannelResult.refused("overlay_unknown", "provider" to provider)
        }

    private suspend fun ask(frameOf: (String) -> JsonObject): ChannelResult<JsonObject> {
        if (!isLive) return ChannelResult.refused("hub_unreachable", "detail" to "this hub is not connected")
        val request = UUID.randomUUID().toString()
        val answer = CompletableDeferred<ChannelResult<JsonObject>>()
        requests[request] = answer
        val frame = frameOf(request)
        if (!transport.frame(bindingId, frame)) {
            requests.remove(request)
            return ChannelResult.refused("hub_unreachable", "detail" to "the transport is gone")
        }
        val got = withTimeoutOrNull(CLIENT_STREAM_TIMEOUT_S * 1000) { answer.await() }
        requests.remove(request)
        val result = got ?: ChannelResult.refused("hub_unreachable", "detail" to "the hub did not answer")
        if (result is ChannelResult.Refused) log("the hub refused a ${frame.text("type")}: ${result.code}")
        return result
    }

    /**
     * Spend the binding's ticket with the transport's `join`, again after each wait, until the hub
     * takes it or refuses it.
     *
     * @return Whether the binding now holds its token.
     */
    private suspend fun join(): Boolean {
        isJoining = true
        try {
            while (true) {
                val binding = store.get(bindingId) ?: return false
                if (!binding.isPending) return true
                news.tryReceive()
                current.update { it.dialling() }
                val fields = buildJsonObject {
                    put("binding", bindingId)
                    put("hub_key", binding.hubKey)
                    put("private_key", binding.privateKey)
                    put("addresses", JsonArray(candidates(binding).map { JsonPrimitive(it.address) }))
                    ChannelFrames.join(binding.ticket, machine).forEach { (name, value) -> put(name, value) }
                }
                val waitS = when (val answer = transport.command("join", fields, TRANSPORT_JOIN_TIMEOUT_S * 1000)) {
                    is ChannelResult.Ok -> {
                        if (spend(answer.value)) return true
                        hold(HubWaitReason.JOIN_REFUSED, ChannelResult.refused("enroll_no_token"))
                        return false
                    }

                    is ChannelResult.Refused -> when (answer.code) {
                        "hub_untrusted" -> waitFor(HubWaitReason.UNTRUSTED, answer, CLIENT_BACKOFF_MAX_S)

                        CLIENT_REFUSAL_CODE_ADMISSION_PAUSED ->
                            waitFor(HubWaitReason.ADMISSION_PAUSED, answer, retryAfterS(answer))

                        in CLIENT_ROUND_SILENT_CODES -> silent(answer, null)

                        in CLIENT_ROUND_RETRIED_CODES -> waitFor(silentReason(), answer, retryAfterS(answer))

                        else -> {
                            hold(HubWaitReason.JOIN_REFUSED, answer)
                            return false
                        }
                    }
                }
                withTimeoutOrNull(waitS * 1000) { news.receive() }
            }
        } finally {
            isJoining = false
        }
    }

    private fun spend(answer: JsonObject): Boolean {
        val id = answer.text("binding_id")
        val token = answer.text("token")
        if (id.isEmpty() || token.isEmpty()) return false
        val kept = try {
            store.update(bindingId) { it.copy(hubBindingId = id, token = token, ticket = "") }
        } catch (error: IOException) {
            log("the joined binding could not be written: ${error.message}")
            null
        } ?: return false
        current.update { it.copy(binding = kept) }
        log("joined the hub as $id")
        onJoined(bindingId, id)
        return true
    }

    /**
     * Give the transport the hub's candidates; unchanged candidates are not sent again unless forced.
     *
     * @param isForced Whether the `dial` goes even with the candidates it last named.
     */
    private suspend fun dial(isForced: Boolean = false) {
        val binding = store.get(bindingId) ?: return
        val every = everyCandidate(binding)
        everyDialled = every
        showPaths(binding, every)
        if (binding.isPending || binding.isKeyMissing || held == HubWaitReason.REPLACED) return
        val candidates = every.filter { isDialled(binding, it) }
        if (!isForced && candidates == dialled) return
        dialled = candidates
        val fields = fields {
            put("hub_key", binding.hubKey)
            put("private_key", binding.privateKey)
            put("psk", binding.psk)
            put("role", CLIENT_ROLE)
            put("protocol", PROTOCOL)
            put(
                "candidates",
                JsonArray(
                    candidates.map {
                        buildJsonObject {
                            put("address", it.address)
                            put("path", it.path)
                        }
                    },
                ),
            )
        }
        val answer = transport.command("dial", fields)
        if (answer is ChannelResult.Refused) {
            dialled = null
            log("the transport did not take the dial: ${answer.code}")
            if (!isLive) {
                val waitS = silent(answer, null)
                countdown = scope?.launch {
                    delay(waitS * 1000)
                    dial(isForced = true)
                }
            }
        }
    }

    private suspend fun roundNow() {
        dial()
        transport.command("round", fields())
    }

    private suspend fun take(event: TransportEvent) {
        when (event) {
            is TransportEvent.SessionOpen -> open(event)

            is TransportEvent.Frame -> takeFrame(event.frame)

            is TransportEvent.RoundEnd -> roundEnded(event)

            is TransportEvent.RoundPaths -> endRound(resultsOf(event.candidates))

            is TransportEvent.SessionEnd -> sessionEnded(event.refusal)

            TransportEvent.Restarted -> {
                endLive()
                current.update { it.dialling() }
                dial(isForced = true)
            }
        }
    }

    private fun open(event: TransportEvent.SessionOpen) {
        val binding = store.get(bindingId) ?: return
        if (held == HubWaitReason.TOO_OLD || held == HubWaitReason.NO_NETWORK) held = null
        sessionAddress = event.address
        sessionProtocol = event.protocol
        sessionPath = event.path
        val isMove = isLive
        log(
            if (isMove) {
                "the channel moves to ${event.address} (${event.path}) after a ${event.handshakeMs} ms handshake"
            } else {
                "a session opened at ${event.address} (${event.path}) after a ${event.handshakeMs} ms handshake"
            },
        )
        transport.frame(bindingId, ChannelFrames.hello(binding, machine, event.protocol))
    }

    private fun takeFrame(frame: JsonObject) {
        val inbound = try {
            ChannelInbound.decode(frame)
        } catch (error: IllegalArgumentException) {
            log("a frame the hub sent does not read: ${error.message.orEmpty()}")
            return
        }
        when (inbound) {
            is ChannelInbound.Welcome -> if (inbound.role == CLIENT_HUB_ROLE) welcome(inbound)

            is ChannelInbound.State -> {
                takeState(inbound.state)
                report()
            }

            is ChannelInbound.Reply -> requests.remove(inbound.request)?.complete(inbound.result)

            is ChannelInbound.Pong -> takePong(inbound.nonce)

            is ChannelInbound.Refused -> refused(inbound.refusal)

            is ChannelInbound.Unknown -> Unit
        }
    }

    private fun welcome(welcome: ChannelInbound.Welcome) {
        if (unavailableLoggedAtMillis != null) {
            val refused = if (unavailableCount > 0) {
                "; refused $CLIENT_REFUSAL_CODE_CONTROL_UNAVAILABLE $unavailableCount times since the last line"
            } else {
                ""
            }
            log("the hub welcomed this client$refused")
            unavailableCount = 0
            unavailableLoggedAtMillis = null
        }
        onWelcomed(bindingId, welcome.id)
        isLive = true
        backoffS = CLIENT_BACKOFF_MIN_S
        countdown?.cancel()
        note { held ->
            val isKept = schemeOf(sessionAddress) == CLIENT_CLOUDFLARE_SCHEME &&
                held.storedUrls.any { schemeOf(it) == CLIENT_ADDRESS_SCHEME }
            val answered = if (isKept) held.gatewayUrl else sessionAddress.ifEmpty { held.gatewayUrl }
            held.copy(gatewayUrl = answered, hubId = welcome.id, hubName = welcome.name)
        }
        current.update {
            it.copy(
                connection = HubConnection.CONNECTED,
                waitReason = if (it.waitReason == HubWaitReason.DISABLED) it.waitReason else null,
                waitRefusal = null,
                nextRoundAtMillis = 0,
                software = welcome.software,
                hubOs = welcome.hubOs.ifEmpty { it.hubOs },
                connectedAddress = sessionAddress,
                hasConnected = true,
                droppedAtMillis = 0,
                connectedAt = clock() / 1000.0,
                rttHistory = if (it.isConnected) it.rttHistory else emptyList(),
            )
        }
        report(isRefresh = current.value.jobs.isRefreshing)
        ping()
        if (liveJobs == null) {
            liveJobs = scope?.launch {
                launch {
                    while (isActive) {
                        delay(CLIENT_REPORT_INTERVAL_S * 1000)
                        report()
                    }
                }
                launch {
                    while (isActive) {
                        delay(CLIENT_PING_INTERVAL_S * 1000)
                        ping()
                    }
                }
                launch {
                    while (isActive) {
                        delay(CLIENT_USAGE_INTERVAL_S * 1000)
                        readUsage()
                    }
                }
            }
        }
    }

    private fun refused(refusal: ChannelResult.Refused) {
        log("the hub refused the session: ${refusal.code}")
        when (refusal.code) {
            CLIENT_REFUSAL_CODE_REPLACED -> held = HubWaitReason.REPLACED

            CLIENT_REFUSAL_CODE_BINDING_UNKNOWN -> held = HubWaitReason.UNKNOWN_DEVICE

            in CLIENT_PROTOCOL_REFUSAL_CODES -> held = HubWaitReason.TOO_OLD

            CLIENT_REFUSAL_CODE_DISABLED -> {
                endLive()
                switchedOff()
            }

            else -> Unit
        }
    }

    private fun roundEnded(event: TransportEvent.RoundEnd) {
        val refusal = event.refusal ?: ChannelResult.refused("hub_unreachable")
        endRefresh()
        when (refusal.code) {
            "hub_untrusted" -> waitFor(HubWaitReason.UNTRUSTED, refusal, event.nextRoundS)
            CLIENT_REFUSAL_CODE_BINDING_UNKNOWN -> hold(HubWaitReason.UNKNOWN_DEVICE, refusal)
            CLIENT_REFUSAL_CODE_REPLACED -> hold(HubWaitReason.REPLACED, refusal)
            in CLIENT_PROTOCOL_REFUSAL_CODES -> hold(HubWaitReason.TOO_OLD, refusal)
            else -> silent(refusal, event.nextRoundS)
        }
    }

    private fun sessionEnded(refusal: ChannelResult.Refused?) {
        endLive()
        when {
            refusal?.code == CLIENT_REFUSAL_CODE_REPLACED || held == HubWaitReason.REPLACED ->
                hold(HubWaitReason.REPLACED, refusal)

            refusal?.code == CLIENT_REFUSAL_CODE_BINDING_UNKNOWN || held == HubWaitReason.UNKNOWN_DEVICE ->
                hold(HubWaitReason.UNKNOWN_DEVICE, refusal)

            refusal != null && (refusal.code in CLIENT_PROTOCOL_REFUSAL_CODES || held == HubWaitReason.TOO_OLD) ->
                hold(HubWaitReason.TOO_OLD, refusal)

            refusal?.code == CLIENT_REFUSAL_CODE_DISABLED -> switchedOff()

            refusal != null -> waitFor(silentReason(), refusal, retryAfterS(refusal))

            else -> current.update { it.dialling() }
        }
    }

    private fun endLive() {
        if (isLive) {
            val through = current.value.reachedThrough
            note { it.copy(lastConnectedAt = clock() / 1000.0, lastReachedThrough = through) }
        }
        isLive = false
        liveJobs?.cancel()
        liveJobs = null
        pingNonce = ""
        val gone = requests.values.toList()
        requests.clear()
        gone.forEach { it.complete(ChannelResult.refused("hub_unreachable", "detail" to "the session ended")) }
        current.update {
            if (it.connectedAddress.isEmpty() && it.connection != HubConnection.CONNECTED) {
                it
            } else {
                it.copy(
                    connection = HubConnection.CONNECTING,
                    connectedAddress = "",
                    droppedAtMillis = clock(),
                    rttMs = null,
                    connectedAt = null,
                    rttHistory = emptyList(),
                    waitReason = if (it.waitReason == HubWaitReason.DISABLED) null else it.waitReason,
                )
            }
        }
    }

    private fun ping() {
        val nonce = UUID.randomUUID().toString()
        pingSentNanos = nanoClock()
        pingNonce = nonce
        val nowS = clock() / 1000.0
        current.update { view ->
            val kept = view.rttHistory.filter { it.at > nowS - CLIENT_RTT_HISTORY_S }
            view.copy(rttHistory = kept + HubHeartbeat(nowS))
        }
        transport.frame(bindingId, ChannelFrames.ping(nonce))
    }

    private fun takePong(nonce: String) {
        if (nonce.isEmpty() || nonce != pingNonce) return
        pingNonce = ""
        val exact = (nanoClock() - pingSentNanos).nanoseconds.toDouble(DurationUnit.MILLISECONDS)
        current.update { view ->
            val beats = view.rttHistory
            val filled = if (beats.isEmpty()) {
                beats
            } else {
                beats.dropLast(1) +
                    beats.last().copy(rttMs = round(exact * 10) / 10)
            }
            view.copy(rttMs = exact.roundToLong(), rttHistory = filled)
        }
    }

    private fun takeState(state: ChannelClientState) {
        stateHash = state.hash
        val known = current.value.binding
        val isNewUrls = state.urls.isNotEmpty() && state.urls.toSet() != known.gatewayUrls.toSet()
        val isNewServers = state.sshRelayUrl != known.sshRelayUrl ||
            state.frpsUrl != known.frpsUrl ||
            state.sakurafrpUrl != known.sakurafrpUrl ||
            state.openfrpUrl != known.openfrpUrl ||
            state.chmlfrpUrl != known.chmlfrpUrl
        note { binding ->
            binding.copy(
                gatewayUrls = state.urls.ifEmpty { binding.gatewayUrls },
                sshRelayUrl = state.sshRelayUrl,
                frpsUrl = state.frpsUrl,
                sakurafrpUrl = state.sakurafrpUrl,
                openfrpUrl = state.openfrpUrl,
                chmlfrpUrl = state.chmlfrpUrl,
                overlays = withLinkKeys(state.overlays, binding.overlays),
            )
        }
        endRefresh()
        current.update {
            it.copy(
                connection = if (state.isDisabled) HubConnection.WAITING else HubConnection.CONNECTED,
                waitReason = if (state.isDisabled) HubWaitReason.DISABLED else null,
                waitRefusal = null,
                services = state.services,
                apps = state.apps,
                terminals = state.terminals,
                reachedThrough = state.reachedThrough,
                isPanelAllowed = state.isPanelAllowed,
            )
        }
        if (isNewUrls || isNewServers) networkChanged()
    }

    private fun report(isRefresh: Boolean = false): Boolean =
        transport.frame(bindingId, ChannelFrames.report(stateHash, machine, isRefresh))

    private suspend fun candidates(binding: HubBinding): List<ChannelCandidate> =
        everyCandidate(binding).filter { isDialled(binding, it) }

    /**
     * Every address of the hub with its path: the hub's address on the virtual network that is on, the
     * address its name resolves to, the binding's addresses, and the hub's address on each of its
     * virtual networks that is not on, which takes that network's path.
     */
    private suspend fun everyCandidate(binding: HubBinding): List<ChannelCandidate> {
        val stored = binding.storedUrls.filter(ChannelCandidate::isDialable)
        val nameUrl = stored.firstOrNull { schemeOf(it) == CLIENT_ADDRESS_SCHEME }
            ?.let { first -> resolveHubName()?.let { addressOn(first, it) } }.orEmpty()
        val route = overlay
        val networks = localNetworks()
        val serverUrls = binding.serverUrls
        val names = binding.overlays.filter { it.fqdn.isNotEmpty() }.associate { it.provider to it.fqdn }
        val offNetworks = binding.overlays.filter { it.provider != route?.provider }
            .associate { OverlayChoice.hubUrl(binding, it) to ChannelPath.ofEngine(it.provider).wireName }
            .filterKeys { it.isNotEmpty() }
        return (listOf(route?.url.orEmpty(), nameUrl) + stored + offNetworks.keys)
            .filter { it.isNotEmpty() }
            .distinct()
            .map {
                ChannelCandidate(it, offNetworks[it] ?: ChannelPath.of(it, route, serverUrls, networks, names).wireName)
            }
    }

    /** Whether a round dials a candidate: its path is switched on. */
    private fun isDialled(binding: HubBinding, candidate: ChannelCandidate): Boolean =
        candidate.path !in binding.disabledPaths

    /** Put every path the hub has on the view, in rank order, with what each did in the last round. */
    private fun showPaths(binding: HubBinding, every: List<ChannelCandidate>) {
        val paths = ChannelPath.entries.mapNotNull { rank ->
            val word = rank.wireName
            val mine = every.filter { it.path == word }
            val isNetwork = binding.overlays.any { it.provider == word }
            if (mine.isEmpty() && !isNetwork) return@mapNotNull null
            val address = mine.firstOrNull()?.address?.let(::hostPortOf).orEmpty()
            val isEnabled = word !in binding.disabledPaths
            val done = roundResults[word]
            HubPath(
                path = word,
                address = address,
                ipVersion = if (rank == ChannelPath.LAN || rank == ChannelPath.DIRECT) ipVersionOf(address) else 0,
                isEnabled = isEnabled,
                result = if (isEnabled) done?.first.orEmpty() else RESULT_SWITCHED_OFF,
                handshakeMs = done?.second?.takeIf { isEnabled },
            )
        }
        current.update { it.copy(paths = paths) }
    }

    /** A round ended: each path's result, the winner's among them, and the moment. */
    private fun endRound(results: Map<String, Pair<String, Double?>>) {
        roundResults = results
        val binding = store.get(bindingId) ?: return
        current.update { view ->
            view.copy(
                lastRoundAt = clock() / 1000.0,
                paths = view.paths.map { path ->
                    val done = results[path.path]
                    when {
                        path.result == RESULT_SWITCHED_OFF -> path
                        path.path in binding.disabledPaths -> path
                        else -> path.copy(result = done?.first.orEmpty(), handshakeMs = done?.second)
                    }
                },
            )
        }
    }

    /** Each path's result in a round: the best of its candidates, and its handshake when it completed. */
    private fun resultsOf(candidates: List<TransportRoundCandidate>): Map<String, Pair<String, Double?>> =
        candidates.groupBy { it.path }.mapValues { (_, each) ->
            val best = each.minBy {
                RESULT_ORDER.indexOf(it.result).let { rank ->
                    if (rank <
                        0
                    ) {
                        RESULT_ORDER.size
                    } else {
                        rank
                    }
                }
            }
            best.result to best.handshakeMs
        }

    /**
     * Read the transport's counts of the live session: what its connection carried, and each stream's bytes
     * since the last read, counted under the feature of the entry its `open` named.
     */
    private suspend fun readUsage() {
        val answer = transport.command("usage", fields()) as? ChannelResult.Ok ?: return
        val usage = answer.value
        countSession(usage.number("session_up_bytes"), usage.number("session_down_bytes"))
        val view = current.value
        for (stream in (usage["streams"] as? JsonArray).orEmpty().mapNotNull { it as? JsonObject }) {
            val entry = view.services.firstOrNull { it.id == stream.text("id") }
            val app = entry?.appId?.let { id -> view.apps.firstOrNull { it.id == id } }
            val feature = when {
                stream.text("is_panel") == "true" -> FEATURE_PANEL
                stream.text("kind") == CLIENT_STREAM_KIND_SHELL -> FEATURE_TERMINALS
                else -> FEATURE_OF_TYPE[entry?.type] ?: FEATURE_APPS
            }
            val owner = app?.let { it.title to it.deviceName }?.takeIf { feature == FEATURE_APPS }
            countBytes(feature, stream.text("path"), stream.number("up"), stream.number("down"), owner)
        }
    }

    private fun fields(more: JsonObjectBuilder.() -> Unit = {}): JsonObject = buildJsonObject {
        put("binding", bindingId)
        more()
    }

    private fun note(change: (HubBinding) -> HubBinding) {
        val kept = try {
            store.update(bindingId, change)
        } catch (_: IOException) {
            null
        } ?: return
        current.update { it.copy(binding = kept) }
    }

    private fun endRefresh() {
        refreshTimer?.cancel()
        refreshTimer = null
        current.update { it.copy(jobs = it.jobs.copy(isRefreshing = false)) }
    }

    /**
     * Every address of a round failed: `no_network` with no countdown while the phone has none,
     * else `hub_silent` or `hub_off_overlay` until the next round.
     *
     * @param refusal The code the round ended in.
     * @param nextRoundS The seconds the transport names to its next round; null to count down the
     *   backoff, which then doubles.
     * @return The seconds waited.
     */
    private fun silent(refusal: ChannelResult.Refused, nextRoundS: Long?): Long {
        if (!hasNetwork()) {
            hold(HubWaitReason.NO_NETWORK, refusal)
            return CLIENT_CONNECT_TIMEOUT_S
        }
        val waitS = nextRoundS ?: backoffS.also { backoffS = minOf(backoffS * 2, CLIENT_BACKOFF_MAX_S) }
        return waitFor(silentReason(), refusal, waitS)
    }

    private fun silentReason(): HubWaitReason =
        if (overlay != null) HubWaitReason.HUB_OFF_OVERLAY else HubWaitReason.HUB_SILENT

    /** The refusal's `retry_after_s`, else [CLIENT_BACKOFF_MAX_S], and at least a second. */
    private fun retryAfterS(refusal: ChannelResult.Refused): Long =
        ((refusal.params["retry_after_s"] as? JsonPrimitive)?.longOrNull ?: CLIENT_BACKOFF_MAX_S).coerceAtLeast(1)

    /** Wait [waitS] seconds on [reason], the next round's moment on the view, and show `connecting` at 0. */
    private fun waitFor(reason: HubWaitReason, refusal: ChannelResult.Refused?, waitS: Long): Long {
        endRefresh()
        logWait(reason, refusal, waitS)
        val nextAt = if (waitS > 0) clock() + waitS * 1000 else 0
        current.update { it.waiting(reason, refusal, nextAt) }
        countdown?.cancel()
        if (waitS > 0) {
            countdown = scope?.launch {
                delay(waitS * 1000)
                current.update { if (it.nextRoundAtMillis == nextAt && !isLive) it.dialling() else it }
            }
        }
        return waitS
    }

    /**
     * Read `disabled` with no countdown until the next state. The transport dials again by itself. The
     * state's hash is emptied, so the hub sends the next session its state.
     */
    private fun switchedOff() {
        stateHash = ""
        endRefresh()
        countdown?.cancel()
        current.update { it.waiting(HubWaitReason.DISABLED, null, 0) }
    }

    /** Stop on [reason] until a person, or a network change for `no_network`, starts the rounds again. */
    private fun hold(reason: HubWaitReason, refusal: ChannelResult.Refused?) {
        held = reason
        endRefresh()
        countdown?.cancel()
        log("waiting on ${reason.wireName}: ${refusal?.code.orEmpty()}")
        current.update { it.waiting(reason, refusal, 0) }
    }

    /**
     * Log a wait. A wait after `control_unavailable` writes its line at the first refusal, then at most once every
     * [CLIENT_REFUSAL_LOG_INTERVAL_S] with the count since the line before.
     */
    private fun logWait(reason: HubWaitReason, refusal: ChannelResult.Refused?, waitS: Long) {
        val line = "waiting on ${reason.wireName} for ${waitS}s: ${refusal?.code.orEmpty()}"
        if (refusal?.code != CLIENT_REFUSAL_CODE_CONTROL_UNAVAILABLE) {
            log(line)
            return
        }
        unavailableCount += 1
        val now = clock()
        val loggedAt = unavailableLoggedAtMillis
        if (loggedAt != null && now - loggedAt < CLIENT_REFUSAL_LOG_INTERVAL_S * 1000) return
        val count = unavailableCount
        unavailableCount = 0
        unavailableLoggedAtMillis = now
        log(if (loggedAt == null) line else "$line, $count times since the last line")
    }

    private fun log(text: String) {
        writeLog("hub ${current.value.binding.title}: $text")
    }

    private fun HubView.dialling(): HubView = copy(
        connection = HubConnection.CONNECTING,
        waitReason = null,
        waitRefusal = null,
        nextRoundAtMillis = 0,
    )

    private fun HubView.waiting(reason: HubWaitReason, refusal: ChannelResult.Refused?, nextRoundAt: Long): HubView =
        copy(
            connection = HubConnection.WAITING,
            waitReason = reason,
            waitRefusal = refusal,
            nextRoundAtMillis = nextRoundAt,
        )

    private fun JsonObject.text(name: String): String = (this[name] as? JsonPrimitive)?.content.orEmpty()

    private fun JsonObject.number(name: String): Long = (this[name] as? JsonPrimitive)?.longOrNull ?: 0

    private companion object {
        const val RESULT_SWITCHED_OFF = "switched_off"

        /** A path's candidates' results, best first: the path takes the best. */
        val RESULT_ORDER = listOf("won", "closed", "refused", "no_answer")

        const val FEATURE_APPS = "apps"
        const val FEATURE_PANEL = "panel"
        const val FEATURE_TERMINALS = "terminals"

        /** The feature an entry's stream counts under, by the entry's type. */
        val FEATURE_OF_TYPE = mapOf(
            "web" to FEATURE_APPS,
            "port" to FEATURE_APPS,
            "ssh" to FEATURE_APPS,
            "rdp" to "desktops",
            "file" to "files",
            "ai" to "ai",
        )

        fun hostPortOf(url: String): String = url.substringAfter("://")

        fun ipVersionOf(hostPort: String): Int = if (hostPort.startsWith("[")) 6 else 4

        fun schemeOf(url: String): String = try {
            URI(url).scheme.orEmpty().lowercase()
        } catch (_: URISyntaxException) {
            ""
        }

        fun addressOn(url: String, address: String): String = try {
            val parts = URI(url)
            "${parts.scheme}://$address:${parts.port}"
        } catch (_: URISyntaxException) {
            ""
        }
    }
}

/**
 * The hub's overlay objects, each holding the `auth_key` the stored object of the same provider and tailnet
 * held: a key the link carried, which the hub's state sends without.
 *
 * @param overlays The objects the hub's state sent.
 * @param stored The objects on the binding.
 * @return [overlays] with the stored keys copied in.
 */
internal fun withLinkKeys(overlays: List<ChannelOverlay>, stored: List<ChannelOverlay>): List<ChannelOverlay> {
    val keys = stored.filter { it.authKey.isNotEmpty() }.associate { (it.provider to it.tailnet) to it.authKey }
    return overlays.map { overlay ->
        val key = keys[overlay.provider to overlay.tailnet]
        if (key != null && overlay.authKey.isEmpty()) overlay.copy(authKey = key) else overlay
    }
}
