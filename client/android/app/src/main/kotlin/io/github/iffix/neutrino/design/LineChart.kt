package io.github.iffix.neutrino.design

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.floor
import kotlin.math.log10
import kotlin.math.pow
import kotlin.math.roundToInt

/**
 * One series as a line on a linear scale from 0, the axis's three ticks at its left, a missing
 * value a gap in the line and the last value a dot. A tap or a drag finds the nearest value and
 * shows its tip.
 *
 * @param values The values, oldest first; null for a missing one.
 * @param axisText A tick as the axis writes it.
 * @param tipOf The tip of a value by its index: its title and its figure.
 * @param modifier Placement.
 */
@Composable
fun LineChart(
    values: List<Double?>,
    axisText: (Double) -> String,
    tipOf: (Int) -> Pair<String, String>,
    modifier: Modifier = Modifier,
) {
    val palette = NeutrinoTheme.palette
    val color = palette.series[0]
    val top = niceCeiling(values.filterNotNull().maxOrNull()?.coerceAtLeast(1.0) ?: 1.0)
    val ticks = listOf(top, top / 2, 0.0)
    val last = values.lastIndex
    var tipped by remember { mutableStateOf<Pair<Int, Offset>?>(null) }
    Row(
        modifier = modifier.fillMaxWidth().height(108.dp).padding(vertical = 6.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Layout(
            modifier = Modifier.width(52.dp).fillMaxHeight(),
            content = {
                for (tick in ticks) {
                    BasicText(
                        axisText(tick),
                        style = NeutrinoTheme.mono.copy(fontSize = 11.sp),
                        maxLines = 1,
                    )
                }
            },
        ) { measurables, constraints ->
            val labels = measurables.map { it.measure(Constraints()) }
            layout(constraints.maxWidth, constraints.maxHeight) {
                labels.forEachIndexed { index, label ->
                    val y = ((1 - ticks[index] / top) * constraints.maxHeight).roundToInt() - label.height / 2
                    label.place(constraints.maxWidth - label.width, y)
                }
            }
        }
        Box(modifier = Modifier.weight(1f).fillMaxHeight().padding(end = 8.dp)) {
            val pick = { at: Offset, width: Int ->
                val share = if (width > 0) at.x / width else 0f
                tipped = (share * last).roundToInt().coerceIn(0, last.coerceAtLeast(0)) to at
            }
            Canvas(
                modifier = Modifier
                    .fillMaxSize()
                    .pointerInput(last) { detectTapGestures { pick(it, size.width) } }
                    .pointerInput(last) {
                        detectHorizontalDragGestures(
                            onDragStart = { pick(it, size.width) },
                            onHorizontalDrag = { change, _ -> pick(change.position, size.width) },
                        )
                    },
            ) {
                val xOf = { index: Int -> if (last > 0) index.toFloat() / last * size.width else 0f }
                val yOf = { value: Double -> ((1 - value / top) * size.height).toFloat() }
                for (tick in ticks) {
                    val y = yOf(tick)
                    drawLine(palette.border, Offset(0f, y), Offset(size.width, y), 1.dp.toPx())
                }
                tipped?.let { (index, _) ->
                    drawLine(palette.borderStrong, Offset(xOf(index), 0f), Offset(xOf(index), size.height), 1.dp.toPx())
                }
                val line = Path()
                var isOpen = false
                values.forEachIndexed { index, value ->
                    if (value == null) {
                        isOpen = false
                    } else {
                        if (isOpen) line.lineTo(xOf(index), yOf(value)) else line.moveTo(xOf(index), yOf(value))
                        isOpen = true
                    }
                }
                drawPath(line, color, style = Stroke(2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round))
                values.lastOrNull()?.let { value ->
                    val center = Offset(xOf(last), yOf(value))
                    drawCircle(palette.surface, 6.5.dp.toPx(), center)
                    drawCircle(color, 4.5.dp.toPx(), center)
                }
            }
            tipped?.let { (index, at) ->
                val (title, figure) = tipOf(index)
                ChartTip(title, listOf(ChartTipLine(color, figure)), at, onDismiss = { tipped = null })
            }
        }
    }
}

private fun niceCeiling(value: Double): Double {
    val power = 10.0.pow(floor(log10(value)))
    return listOf(1.0, 2.0, 5.0, 10.0).map { it * power }.first { it >= value }
}
