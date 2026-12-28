package io.github.iffix.neutrino.screen

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.iffix.neutrino.CLIENT_REACHED_THROUGH
import io.github.iffix.neutrino.CLIENT_USAGE_FEATURES
import io.github.iffix.neutrino.PATH_TEST_TRAFFIC_DEFAULT_MB
import io.github.iffix.neutrino.PATH_TEST_TRAFFIC_MB
import io.github.iffix.neutrino.channel.HubView
import io.github.iffix.neutrino.design.Badge
import io.github.iffix.neutrino.design.BarChart
import io.github.iffix.neutrino.design.ButtonTier
import io.github.iffix.neutrino.design.ChartTipLine
import io.github.iffix.neutrino.design.ChartTitle
import io.github.iffix.neutrino.design.DataCell
import io.github.iffix.neutrino.design.DataColumn
import io.github.iffix.neutrino.design.DataTable
import io.github.iffix.neutrino.design.DotTone
import io.github.iffix.neutrino.design.ErrorLine
import io.github.iffix.neutrino.design.LineChart
import io.github.iffix.neutrino.design.NeutrinoButton
import io.github.iffix.neutrino.design.NeutrinoTheme
import io.github.iffix.neutrino.design.PickerField
import io.github.iffix.neutrino.design.PlotChart
import io.github.iffix.neutrino.design.PlotMark
import io.github.iffix.neutrino.design.PlotRow
import io.github.iffix.neutrino.design.PlotSeries
import io.github.iffix.neutrino.design.ScreenColumn
import io.github.iffix.neutrino.design.StatBox
import io.github.iffix.neutrino.design.StatusDot
import io.github.iffix.neutrino.design.SurfaceCard
import io.github.iffix.neutrino.design.ViewTabs
import io.github.iffix.neutrino.path_test.PathTest
import io.github.iffix.neutrino.path_test.PathTestPath
import io.github.iffix.neutrino.path_test.PathTestStage
import io.github.iffix.neutrino.words.WordCatalog
import java.time.ZoneId
import kotlinx.coroutines.delay

/** The views of Today's usage, one tab each, By feature first. */
private val USAGE_VIEWS = listOf("feature", "app", "path")

/** The p95 under load, by the step it was taken in, in the order the chart draws them. */
private val LOADED_STEPS = listOf("idle", "download", "upload")

/**
 * A hub's Details page, also for a hub this phone cannot reach: the connection, today's usage
 * while connected, the paths of the last round, and the performance test. One column; a table
 * wider than its card scrolls inside its own frame, and a tap shows what a hover shows on a desktop.
 *
 * @param hub The hub.
 * @param language The page's language, for the test's date.
 * @param onStartTest What Start test does, with the traffic per path in MB, 0 for a reach-only test.
 * @param onExport What Export JSON does.
 * @param onExportHtml What Export HTML does, with the hub's state line for the report and its dot's tone.
 */
@Composable
fun HubDetailsScreen(
    hub: HubView,
    language: String,
    onStartTest: (Int) -> Unit,
    onExport: () -> Unit,
    onExportHtml: (String, String) -> Unit,
) {
    val now by produceState(System.currentTimeMillis() / 1000.0, hub.isConnected) {
        while (true) {
            value = System.currentTimeMillis() / 1000.0
            delay(1000)
        }
    }
    ScreenColumn {
        ConnectionCard(hub, now)
        if (hub.isConnected) UsageCard(hub)
        PathsCard(hub)
        TestCard(hub, language, onStartTest, onExport, onExportHtml)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DetailCard(title: String, aside: @Composable () -> Unit, content: @Composable ColumnScope.() -> Unit) {
    SurfaceCard {
        Column(modifier = Modifier.padding(vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp),
                itemVerticalAlignment = Alignment.CenterVertically,
            ) {
                BasicText(
                    title,
                    style = NeutrinoTheme.body.copy(
                        fontSize = 16.sp,
                        lineHeight = 22.sp,
                        fontWeight = FontWeight.SemiBold,
                    ),
                )
                aside()
            }
            content()
        }
    }
}

@Composable
private fun CardNote(text: String) {
    BasicText(text, style = NeutrinoTheme.note.copy(color = NeutrinoTheme.palette.textFaint))
}

@Composable
private fun ConnectionCard(hub: HubView, now: Double) {
    val words = NeutrinoTheme.words
    DetailCard(words.word("ui.details.connection"), aside = { StateMark(hub) }) {
        val stats = if (hub.isConnected) {
            val (upValue, upUnit) = detailsByteParts(hub.sessionUpBytes)
            val (downValue, downUnit) = detailsByteParts(hub.sessionDownBytes)
            listOf(
                Triple(words.word("ui.details.path"), detailsPathTitle(hub.reachedThrough, hub.paths, words), ""),
                Triple(
                    words.word("ui.details.rtt"),
                    detailsNumber(hub.rttMs?.toDouble()),
                    if (hub.rttMs ==
                        null
                    ) {
                        ""
                    } else {
                        "ms"
                    },
                ),
                Triple(
                    words.word("ui.details.connected_for"),
                    hub.connectedAt?.let { detailsDuration(now - it, words) } ?: DETAILS_EMPTY,
                    "",
                ),
                Triple(words.word("ui.details.session_up"), upValue, upUnit),
                Triple(words.word("ui.details.session_down"), downValue, downUnit),
            )
        } else {
            val path = hub.lastReachedThrough
            listOf(
                Triple(
                    words.word("ui.details.last_connected"),
                    hub.lastConnectedAt?.let { detailsAgo(now - it, words) } ?: words.word("ui.details.never"),
                    "",
                ),
                Triple(
                    words.word("ui.details.last_path"),
                    if (path.isEmpty()) DETAILS_EMPTY else detailsPathTitle(path, hub.paths, words),
                    "",
                ),
            )
        }
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            for (pair in stats.chunked(2)) {
                Row(
                    modifier = Modifier.height(IntrinsicSize.Min),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    for ((label, value, unit) in pair) StatBox(label, value, unit, Modifier.weight(1f).fillMaxHeight())
                    if (pair.size == 1) Spacer(Modifier.weight(1f))
                }
            }
        }
        ErrorLine(hub.jobError)
        val history = hub.rttHistory
        if (hub.isConnected && history.size > 1) {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                ChartTitle(words.word("ui.details.rtt_chart"), note = words.word("ui.details.rtt_chart_note"))
                LineChart(
                    values = history.map { it.rttMs },
                    axisText = { "${detailsNumber(it)} ms" },
                    tipOf = { index ->
                        val beat = history[index]
                        detailsAgo(now - beat.at, words) to
                            (beat.rttMs?.let { detailsUnit(it, "ms") } ?: words.word("ui.details.lost"))
                    },
                )
            }
        }
    }
}

@Composable
private fun StateMark(hub: HubView) {
    val words = NeutrinoTheme.words
    val nowMillis by produceState(System.currentTimeMillis(), hub.nextRoundAtMillis) {
        while (true) {
            value = System.currentTimeMillis()
            val leftMillis = hub.nextRoundAtMillis - value
            if (leftMillis <= 0) break
            delay((leftMillis - 1) % 1000 + 1)
        }
    }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
        StatusDot(hubTone(hub))
        BasicText(detailsStateLine(hub, words, nowMillis), style = NeutrinoTheme.note)
    }
}

/**
 * The hub's state line as the Connection card shows it: a connected hub's tags, else its row's state line.
 *
 * @param hub The hub.
 * @param words The catalog.
 * @param nowMillis The time now.
 * @return The line.
 */
fun detailsStateLine(hub: HubView, words: WordCatalog, nowMillis: Long): String {
    val tags = hubTags(hub, words)
    return if (tags.isEmpty()) hubStateLine(hub, words, nowMillis) else tags.joinToString(" · ")
}

/**
 * The hub's state line as the HTML report writes it: a connected hub's tags, else its state word alone, without
 * the refusal's wording, which may name a hub, a device or an account.
 *
 * @param hub The hub.
 * @param words The catalog.
 * @return The line.
 */
fun detailsReportStateLine(hub: HubView, words: WordCatalog): String =
    hubTags(hub, words).ifEmpty { listOf(hubStateWord(hub, words, System.currentTimeMillis())) }.joinToString(" · ")

@Composable
private fun UsageCard(hub: HubView) {
    val words = NeutrinoTheme.words
    var view by rememberSaveable { mutableStateOf(USAGE_VIEWS.first()) }
    DetailCard(words.word("ui.details.usage"), aside = { CardNote(words.word("ui.details.usage_note")) }) {
        val usage = hub.usageToday
        Column {
            ViewTabs(USAGE_VIEWS.map { it to words.word("ui.details.by_$it") }, view, onPick = { view = it })
            Spacer(Modifier.height(8.dp))
            val rows = when (view) {
                "app" -> usage.apps.map { detailsAppLabel(it.name, it.machine) to it.bytes }

                "path" -> CLIENT_REACHED_THROUGH.filter { (usage.paths[it] ?: 0) > 0 }
                    .map { detailsPathWord(it, words) to (usage.paths[it] ?: 0) }

                else -> CLIENT_USAGE_FEATURES.map { words.word("ui.feature.$it") to (usage.features[it] ?: 0) }
            }
            BarChart(rows, valueText = ::detailsBytes, isLongList = view == "app")
        }
    }
}

@Composable
private fun PathsCard(hub: HubView) {
    val words = NeutrinoTheme.words
    val zone = remember { ZoneId.systemDefault() }
    DetailCard(
        words.word("ui.details.paths"),
        aside = {
            hub.lastRoundAt?.let {
                CardNote(words.word("ui.details.last_round", mapOf("time" to detailsClock(it, zone))))
            }
        },
    ) {
        ResultTable(hub, hub.paths.map { Triple(it.path, it.result, it.handshakeMs) })
    }
}

@Composable
private fun ResultTable(hub: HubView, rows: List<Triple<String, String, Double?>>) {
    val words = NeutrinoTheme.words
    val cell = NeutrinoTheme.body.copy(fontSize = 13.sp, lineHeight = 18.sp)
    DataTable(
        columns = listOf(
            DataColumn(words.word("ui.details.col_path")),
            DataColumn(words.word("ui.details.col_result")),
            DataColumn(words.word("ui.details.col_handshake"), isNumber = true),
        ),
        rows = rows.map { (path, result, handshakeMs) ->
            val address = hub.paths.firstOrNull { it.path == path }?.address.orEmpty()
            listOf(
                DataCell {
                    Column {
                        BasicText(detailsPathTitle(path, hub.paths, words), style = cell)
                        if (address.isNotEmpty()) BasicText(address, style = NeutrinoTheme.mono)
                    }
                },
                DataCell { ResultMark(result) },
                DataCell { BasicText(detailsUnit(handshakeMs, "ms"), style = cell) },
            )
        },
    )
}

@Composable
private fun ResultMark(result: String) {
    val words = NeutrinoTheme.words
    val cell = NeutrinoTheme.body.copy(fontSize = 13.sp, lineHeight = 18.sp)
    if (result !in DETAILS_PATH_RESULTS) {
        BasicText(DETAILS_EMPTY, style = cell)
        return
    }
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
        StatusDot(detailsResultTone(result))
        BasicText(words.word("ui.path_result.$result"), style = cell)
        if (result == "won") Badge(words.word("ui.path_result.won_tag"))
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TestCard(
    hub: HubView,
    language: String,
    onStartTest: (Int) -> Unit,
    onExport: () -> Unit,
    onExportHtml: (String, String) -> Unit,
) {
    val words = NeutrinoTheme.words
    val zone = remember { ZoneId.systemDefault() }
    val test = hub.test
    val run = hub.testRun
    val isTesting = hub.jobs.isTesting
    var traffic by rememberSaveable(hub.binding.id) {
        mutableIntStateOf(test?.trafficMb?.takeIf { it in PATH_TEST_TRAFFIC_MB } ?: PATH_TEST_TRAFFIC_DEFAULT_MB)
    }
    DetailCard(
        words.word("ui.test.title"),
        aside = {
            if (test != null) {
                CardNote(
                    words.word(
                        "ui.test.last",
                        mapOf(
                            "date" to detailsDateTime(test.finishedAt, language, zone),
                            "count" to test.paths.size,
                            "duration" to detailsDuration(test.finishedAt - test.startedAt, words),
                        ),
                    ),
                )
            }
        },
    ) {
        BasicText(
            words.word(if (hub.isConnected) "ui.test.steps" else "ui.test.reach_only"),
            style = NeutrinoTheme.note,
        )
        FlowRow(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.End),
            verticalArrangement = Arrangement.spacedBy(8.dp),
            itemVerticalAlignment = Alignment.CenterVertically,
        ) {
            if (hub.isConnected) {
                PickerField(
                    options = PATH_TEST_TRAFFIC_MB.map {
                        it.toString() to
                            words.word("ui.test.traffic", mapOf("mb" to it))
                    },
                    selected = traffic.toString(),
                    onSelect = { traffic = it.toInt() },
                    isEnabled = !isTesting,
                    isWide = false,
                )
            }
            NeutrinoButton(
                words.word(if (isTesting) "ui.job.testing" else "ui.test.start"),
                { onStartTest(if (hub.isConnected) traffic else 0) },
                tier = ButtonTier.PRIMARY,
                isBusy = isTesting,
                isEnabled = !isTesting && !hub.jobs.isLeaving,
            )
        }
        if (run != null) {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                for (path in run.paths) ProgressRow(detailsPathWord(path.path, words), path.progress, path.stage)
            }
        }
        when {
            test == null -> Unit
            test.isReachOnly -> ResultTable(hub, test.paths.map { Triple(it.path, it.result, it.handshakeMs) })
            else -> TestResults(hub, test, onExport, onExportHtml)
        }
    }
}

@Composable
private fun ProgressRow(label: String, progress: Double, stage: PathTestStage) {
    val palette = NeutrinoTheme.palette
    val words = NeutrinoTheme.words
    val small = NeutrinoTheme.body.copy(fontSize = 12.5.sp, lineHeight = 18.sp)
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
        BasicText(label, style = small, maxLines = 1, modifier = Modifier.width(88.dp))
        Box(
            Modifier
                .weight(1f)
                .height(6.dp)
                .clip(RoundedCornerShape(50))
                .background(palette.elevated),
        ) {
            Box(
                Modifier
                    .fillMaxHeight()
                    .fillMaxWidth(progress.toFloat().coerceIn(0f, 1f))
                    .clip(RoundedCornerShape(50))
                    .background(palette.accent),
            )
        }
        BasicText(
            words.word("ui.test.stage.${stage.wireName}"),
            style = NeutrinoTheme.note,
            modifier = Modifier.width(72.dp),
        )
    }
}

@Composable
private fun TestResults(hub: HubView, test: PathTest, onExport: () -> Unit, onExportHtml: (String, String) -> Unit) {
    val words = NeutrinoTheme.words
    val limit = test.roundTripTimeoutMs
    Column(verticalArrangement = Arrangement.spacedBy(18.dp)) {
        SummaryTable(hub, test)
        val measured = test.paths.filter { it.isMeasured && !it.isAllTimedOut }
        if (measured.isNotEmpty()) {
            Column(verticalArrangement = Arrangement.spacedBy(20.dp)) {
                SpeedChart(measured)
                SpreadChart(measured, limit)
                LoadedChart(measured, limit)
                FitTable(measured, limit)
            }
        }
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.End)) {
            NeutrinoButton(words.word("ui.test.export"), onExport)
            NeutrinoButton(words.word("ui.test.export_html"), {
                onExportHtml(detailsReportStateLine(hub, words), hubTone(hub).name.lowercase())
            })
        }
    }
}

@Composable
private fun SummaryTable(hub: HubView, test: PathTest) {
    val words = NeutrinoTheme.words
    val limit = test.roundTripTimeoutMs
    val cell = NeutrinoTheme.body.copy(fontSize = 13.sp, lineHeight = 18.sp)
    val text = { value: String -> DataCell { BasicText(value, style = cell) } }
    DataTable(
        columns = listOf(
            DataColumn(words.word("ui.details.col_path")),
            DataColumn(words.word("ui.details.col_handshake"), "ms", isNumber = true),
            DataColumn("p50", "ms", isNumber = true),
            DataColumn("p95", "ms", isNumber = true),
            DataColumn("p99", "ms", isNumber = true),
            DataColumn(words.word("ui.test.col_jitter"), "ms", isNumber = true),
            DataColumn(words.word("ui.test.col_timeouts"), "%", isNumber = true),
            DataColumn(words.word("ui.test.col_down"), "Mbit/s", isNumber = true),
            DataColumn(words.word("ui.test.col_up"), "Mbit/s", isNumber = true),
            DataColumn(words.word("ui.test.col_down_loss"), "%", isNumber = true),
            DataColumn(words.word("ui.test.col_up_loss"), "%", isNumber = true),
            DataColumn(words.word("ui.test.col_loaded_down"), "ms", isNumber = true),
            DataColumn(words.word("ui.test.col_loaded_up"), "ms", isNumber = true),
        ),
        rows = test.paths.map { path ->
            val title = text(detailsPathTitle(path.path, hub.paths, words))
            when {
                path.result != "closed" -> listOf(title, DataCell(span = 12) { ResultMark(path.result) })

                path.isAllTimedOut -> listOf(
                    title,
                    text(detailsNumber(path.handshakeMs)),
                    DataCell(span = 11) { BasicText(words.word("ui.test.all_timed_out"), style = cell) },
                )

                else -> listOf(
                    title,
                    text(detailsNumber(path.handshakeMs)),
                    text(detailsRtt(path.rttP50Ms, limit)),
                    text(detailsRtt(path.rttP95Ms, limit)),
                    text(detailsRtt(path.rttP99Ms, limit)),
                    text(detailsNumber(path.jitterMs)),
                    text(detailsNumber(path.timeoutPct)),
                    text(detailsNumber(path.downMbps)),
                    text(detailsNumber(path.upMbps)),
                    text(detailsNumber(path.downLossPct)),
                    text(detailsNumber(path.upLossPct)),
                    text(loadedText(path, "download", limit, isUnit = false)),
                    text(loadedText(path, "upload", limit, isUnit = false)),
                )
            }
        },
        sidePadding = 6.dp,
    )
}

/**
 * A p95 under load as the page writes it: `—` where its step did not run, `> <timeout>` past the timeout.
 */
private fun loadedText(path: PathTestPath, step: String, limitMs: Long, isUnit: Boolean): String {
    if (step !in path.loadedRttP95Ms) return DETAILS_EMPTY
    val value = path.loadedRttP95Ms[step]
    return if (isUnit) detailsRttUnit(value, limitMs) else detailsRtt(value, limitMs)
}

/** A round-trip figure as a chart places it: past the timeout at the right edge. */
private fun placed(value: Double?): Double = value ?: Double.POSITIVE_INFINITY

@Composable
private fun SpeedChart(paths: List<PathTestPath>) {
    val words = NeutrinoTheme.words
    val series = NeutrinoTheme.palette.series
    val down = words.word("ui.test.col_down")
    val up = words.word("ui.test.col_up")
    PlotChart(
        title = words.word("ui.test.speed"),
        note = words.word("ui.test.speed_note"),
        series = listOf(PlotSeries(down, series[0]), PlotSeries(up, series[1])),
        rows = paths.map { path ->
            PlotRow(
                label = detailsPathWord(path.path, words),
                marks = listOf(
                    PlotMark.Span(path.downMbps, path.upMbps),
                    PlotMark.Dot(path.upMbps, series[1]),
                    PlotMark.Dot(path.downMbps, series[0]),
                ),
                tip = listOf(
                    ChartTipLine(series[0], detailsUnit(path.downMbps, "Mbit/s"), down),
                    ChartTipLine(series[1], detailsUnit(path.upMbps, "Mbit/s"), up),
                ),
            )
        },
        limit = 0.0,
    )
}

@Composable
private fun SpreadChart(paths: List<PathTestPath>, limit: Long) {
    val words = NeutrinoTheme.words
    val palette = NeutrinoTheme.palette
    val first = palette.series[0]
    val quiet = palette.textMuted
    PlotChart(
        title = words.word("ui.test.spread"),
        note = words.word("ui.test.spread_note"),
        series = listOf(PlotSeries("p50", first), PlotSeries("p95", first, isTick = true), PlotSeries("p99", quiet)),
        rows = paths.map { path ->
            PlotRow(
                label = detailsPathWord(path.path, words),
                marks = listOf(
                    PlotMark.Span(placed(path.rttP50Ms), placed(path.rttP99Ms), isWash = true),
                    PlotMark.Tick(placed(path.rttP95Ms), first),
                    PlotMark.Dot(placed(path.rttP50Ms), first),
                    PlotMark.Dot(placed(path.rttP99Ms), quiet),
                ),
                tip = listOf(
                    ChartTipLine(first, detailsRttUnit(path.rttP50Ms, limit), "p50"),
                    ChartTipLine(first, detailsRttUnit(path.rttP95Ms, limit), "p95"),
                    ChartTipLine(quiet, detailsRttUnit(path.rttP99Ms, limit), "p99"),
                ),
            )
        },
        limit = limit.toDouble(),
    )
}

@Composable
private fun LoadedChart(paths: List<PathTestPath>, limit: Long) {
    val words = NeutrinoTheme.words
    val series = NeutrinoTheme.palette.series
    val labels = listOf(words.word("ui.test.idle"), words.word("ui.test.downloading"), words.word("ui.test.uploading"))
    PlotChart(
        title = words.word("ui.test.loaded"),
        note = words.word("ui.test.loaded_note"),
        series = labels.mapIndexed { index, label -> PlotSeries(label, series[index]) },
        rows = paths.map { path ->
            val loaded = path.loadedRttP95Ms
            val values = LOADED_STEPS.map { step -> if (step in loaded) placed(loaded[step]) else null }
            val measured = values.filterNotNull().filter { it.isFinite() }
            val isBeyond = values.any { it?.isInfinite() == true }
            PlotRow(
                label = detailsPathWord(path.path, words),
                marks = listOf(
                    PlotMark.Span(
                        measured.minOrNull(),
                        if (isBeyond) Double.POSITIVE_INFINITY else measured.maxOrNull(),
                    ),
                ) + values.mapIndexed { index, value -> PlotMark.Dot(value, series[index]) },
                tip = LOADED_STEPS.mapIndexed { index, step ->
                    ChartTipLine(series[index], loadedText(path, step, limit, isUnit = true), labels[index])
                },
            )
        },
        limit = limit.toDouble(),
    )
}

@Composable
private fun FitTable(paths: List<PathTestPath>, limit: Long) {
    val words = NeutrinoTheme.words
    val cell = NeutrinoTheme.body.copy(fontSize = 13.sp, lineHeight = 18.sp)
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        ChartTitle(words.word("ui.test.fit"))
        DataTable(
            columns = listOf(
                DataColumn(words.word("ui.details.col_path")),
                DataColumn(words.word("ui.test.fit_terminal")),
                DataColumn(words.word("ui.test.fit_web")),
                DataColumn(words.word("ui.test.fit_desktop")),
                DataColumn(words.word("ui.test.fit_files")),
            ),
            rows = paths.map { path ->
                val fit = PathTestFit.of(path, limit) { words.word("ui.test.fit_loaded", mapOf("ms" to it)) }
                listOf(
                    DataCell { BasicText(detailsPathWord(path.path, words), style = cell) },
                    DataCell { FitMark(fit.terminal) },
                    DataCell { FitMark(fit.web) },
                    DataCell { FitMark(fit.desktop) },
                    DataCell { FitMark(fit.files) },
                )
            },
        )
    }
}

@Composable
private fun FitMark(grade: PathTestGrade) {
    val words = NeutrinoTheme.words
    val palette = NeutrinoTheme.palette
    val tone = when (grade.grade) {
        "good" -> DotTone.OK
        "usable" -> DotTone.WAIT
        else -> DotTone.BAD
    }
    Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
        StatusDot(tone)
        BasicText(
            words.word("ui.test.grade.${grade.grade}"),
            style = NeutrinoTheme.body.copy(fontSize = 13.sp, lineHeight = 18.sp),
        )
        BasicText(grade.figure, style = NeutrinoTheme.mono.copy(color = palette.textFaint, fontSize = 11.sp))
    }
}
