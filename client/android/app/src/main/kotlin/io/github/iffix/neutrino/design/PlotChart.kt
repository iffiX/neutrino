package io.github.iffix.neutrino.design

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.abs
import kotlin.math.min
import kotlin.math.roundToInt

private val PLOT_LABEL_WIDTH = 88.dp
private val PLOT_ROW_HEIGHT = 32.dp
private val PLOT_TRACK_INSET = 10.dp

/**
 * A chart of one row per path: the path's word, then its marks on one log scale, with a grid line
 * at each power of ten and the ticks under the rows, the legend over them and the note under them.
 * A figure past the timeout stands at the right edge as a hollow dot with an arrow, and the scale
 * then reaches the timeout. A tap on a row shows every series of the row.
 *
 * @param title The chart's title.
 * @param note The note under the plot.
 * @param series The legend.
 * @param rows The rows, top to bottom.
 * @param limit The timeout the scale reaches when a figure is past it, 0 for none.
 * @param modifier Placement.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PlotChart(
    title: String,
    note: String,
    series: List<PlotSeries>,
    rows: List<PlotRow>,
    limit: Double,
    modifier: Modifier = Modifier,
) {
    val palette = NeutrinoTheme.palette
    val values = rows.flatMap { row ->
        row.marks.flatMap { mark ->
            when (mark) {
                is PlotMark.Span -> listOfNotNull(mark.from, mark.to)
                is PlotMark.Dot -> listOfNotNull(mark.at)
                is PlotMark.Tick -> listOfNotNull(mark.at)
            }
        }
    }
    val isBeyond = values.any { it.isInfinite() } && limit > 0
    val scale = PlotScale.over(if (isBeyond) values + limit else values)
    var tipped by remember { mutableStateOf<Pair<Int, Offset>?>(null) }
    Column(modifier = modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        ChartTitle(title)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            for (each in series) {
                Row(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    val key = if (each.isTick) {
                        Modifier.size(width = 3.dp, height = 12.dp).clip(RoundedCornerShape(2.dp))
                    } else {
                        Modifier.size(9.dp).clip(CircleShape)
                    }
                    Box(key.background(each.color))
                    BasicText(each.label, style = NeutrinoTheme.note)
                }
            }
        }
        Column {
            rows.forEachIndexed { index, row ->
                val isTipped = tipped?.first == index
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(6.dp))
                        .background(if (isTipped) palette.text.copy(alpha = 0.05f) else Color.Transparent)
                        .pointerInput(index) { detectTapGestures { tipped = index to it } },
                ) {
                    PlotLine(row, scale)
                    if (isTipped) {
                        tipped?.let { (_, at) -> ChartTip(row.label, row.tip, at, onDismiss = { tipped = null }) }
                    }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Box(Modifier.width(PLOT_LABEL_WIDTH))
                Layout(
                    modifier = Modifier.weight(1f).height(16.dp).padding(horizontal = PLOT_TRACK_INSET),
                    content = {
                        for (tick in scale.ticks) {
                            BasicText(
                                PlotScale.tickText(tick),
                                style = NeutrinoTheme.mono.copy(fontSize = 11.sp),
                            )
                        }
                    },
                ) { measurables, constraints ->
                    val labels = measurables.map { it.measure(Constraints()) }
                    layout(constraints.maxWidth, constraints.maxHeight) {
                        labels.forEachIndexed { index, label ->
                            val x = (scale.at(scale.ticks[index]) * constraints.maxWidth).roundToInt() - label.width / 2
                            label.place(x, 0)
                        }
                    }
                }
            }
        }
        if (note.isNotEmpty()) BasicText(note, style = NeutrinoTheme.note.copy(color = palette.textFaint))
    }
}

@Composable
private fun PlotLine(row: PlotRow, scale: PlotScale) {
    val palette = NeutrinoTheme.palette
    Row(
        modifier = Modifier.fillMaxWidth().heightIn(min = PLOT_ROW_HEIGHT),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        BasicText(
            row.label,
            style = NeutrinoTheme.body.copy(fontSize = 12.sp, lineHeight = 16.sp, textAlign = TextAlign.End),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.width(PLOT_LABEL_WIDTH),
        )
        Canvas(
            modifier = Modifier
                .weight(1f)
                .height(PLOT_ROW_HEIGHT)
                .padding(horizontal = PLOT_TRACK_INSET),
        ) {
            for (tick in scale.ticks) {
                val x = scale.at(tick) * size.width
                drawLine(palette.border, Offset(x, 0f), Offset(x, size.height), 1.dp.toPx())
            }
            for (mark in row.marks) drawMark(mark, scale, palette)
        }
    }
}

private fun DrawScope.drawMark(mark: PlotMark, scale: PlotScale, palette: NeutrinoPalette) {
    val place = { value: Double -> if (value.isInfinite()) size.width else scale.at(value) * size.width }
    val middle = size.height / 2
    when (mark) {
        is PlotMark.Span -> {
            val from = mark.from ?: return
            val to = mark.to ?: return
            val left = min(place(from), place(to))
            val width = abs(place(to) - place(from))
            if (mark.isWash) {
                val tall = 6.dp.toPx()
                drawRoundRect(
                    palette.series[0].copy(alpha = 0.35f),
                    Offset(left, middle - tall / 2),
                    Size(width, tall),
                    CornerRadius(tall / 2),
                )
            } else {
                val tall = 2.dp.toPx()
                drawRect(palette.borderStrong, Offset(left, middle - tall / 2), Size(width, tall))
            }
        }

        is PlotMark.Tick -> {
            val at = mark.at ?: return
            if (at.isInfinite()) return drawBeyond(mark.color, palette)
            val wide = 3.dp.toPx()
            val tall = 16.dp.toPx()
            drawRoundRect(
                mark.color,
                Offset(place(at) - wide / 2, middle - tall / 2),
                Size(wide, tall),
                CornerRadius(2.dp.toPx()),
            )
        }

        is PlotMark.Dot -> {
            val at = mark.at ?: return
            if (at.isInfinite()) return drawBeyond(mark.color, palette)
            val center = Offset(place(at), middle)
            drawCircle(palette.surface, 6.5.dp.toPx(), center)
            drawCircle(mark.color, 4.5.dp.toPx(), center)
        }
    }
}

private fun DrawScope.drawBeyond(color: Color, palette: NeutrinoPalette) {
    val middle = size.height / 2
    val arrow = 5.dp.toPx()
    val center = Offset(size.width - arrow - 1.dp.toPx() - 5.5.dp.toPx(), middle)
    drawCircle(palette.surface, 7.5.dp.toPx(), center)
    drawCircle(color, 4.5.dp.toPx(), center, style = Stroke(2.dp.toPx()))
    val half = 4.dp.toPx()
    val tip = Path().apply {
        moveTo(size.width - arrow, middle - half)
        lineTo(size.width, middle)
        lineTo(size.width - arrow, middle + half)
        close()
    }
    drawPath(tip, color)
}
