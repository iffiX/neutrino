package io.github.iffix.neutrino.design

import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val BAR_ROW_HEIGHT = 32.dp
private val BAR_VALUE_ROOM = 76.dp
private const val BAR_LONG_LIST_ROWS = 8

/**
 * Bars of one series from one baseline, the largest first, each row's figure at its bar's end. A
 * long list gives its labels more room and shows eight rows, the rest scrolling inside the chart.
 * A tap on a row shows its figure.
 *
 * @param rows Each row's word and value.
 * @param valueText A value as its row writes it.
 * @param isLongList Whether the list is one of the long ones.
 * @param modifier Placement.
 */
@Composable
fun BarChart(
    rows: List<Pair<String, Long>>,
    valueText: (Long) -> String,
    isLongList: Boolean,
    modifier: Modifier = Modifier,
) {
    val palette = NeutrinoTheme.palette
    val color = palette.series[0]
    val most = (rows.maxOfOrNull { it.second } ?: 0).coerceAtLeast(1)
    var tipped by remember { mutableStateOf<Pair<Int, Offset>?>(null) }
    val list = if (isLongList) {
        Modifier.heightIn(max = BAR_ROW_HEIGHT * BAR_LONG_LIST_ROWS).verticalScroll(rememberScrollState())
    } else {
        Modifier
    }
    Column(modifier = modifier.fillMaxWidth().then(list)) {
        rows.sortedByDescending { it.second }.forEachIndexed { index, (label, value) ->
            val isTipped = tipped?.first == index
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(6.dp))
                    .background(if (isTipped) palette.text.copy(alpha = 0.05f) else Color.Transparent)
                    .pointerInput(index) { detectTapGestures { tipped = index to it } },
            ) {
                BarRow(label, value, most, valueText, isLongList)
                if (isTipped) {
                    tipped?.let { (_, at) ->
                        ChartTip(label, listOf(ChartTipLine(color, valueText(value))), at, onDismiss = {
                            tipped = null
                        })
                    }
                }
            }
        }
    }
}

@Composable
private fun BarRow(label: String, value: Long, most: Long, valueText: (Long) -> String, isLongList: Boolean) {
    Row(
        modifier = Modifier.fillMaxWidth().heightIn(min = BAR_ROW_HEIGHT),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        val labelWidth = if (isLongList) Modifier.weight(2f) else Modifier.width(88.dp)
        BasicText(
            label,
            style = NeutrinoTheme.body.copy(fontSize = 12.sp, lineHeight = 16.sp, textAlign = TextAlign.End),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = labelWidth,
        )
        BoxWithConstraints(modifier = Modifier.weight(if (isLongList) 3f else 1f)) {
            val room = (maxWidth - BAR_VALUE_ROOM).coerceAtLeast(0.dp)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                if (value > 0) {
                    Box(
                        Modifier
                            .width((room * (value.toFloat() / most)).coerceAtLeast(2.dp))
                            .height(14.dp)
                            .clip(RoundedCornerShape(topEnd = 4.dp, bottomEnd = 4.dp))
                            .background(NeutrinoTheme.palette.series[0]),
                    )
                }
                BasicText(valueText(value), style = NeutrinoTheme.mono, maxLines = 1)
            }
        }
    }
}
