package io.github.iffix.neutrino.design

import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * The panel's data table in a frame of its own: the headers muted with each unit under its header,
 * a faint rule under every row but the last, figures set against their column's right edge. The
 * table fills its frame's width and, where it is wider, scrolls sideways inside the frame alone.
 *
 * @param columns The columns.
 * @param rows Each row's cells, left to right; a cell's span counts the columns it stands across.
 * @param modifier Placement.
 * @param sidePadding Each cell's padding at its left and its right.
 */
@Composable
fun DataTable(
    columns: List<DataColumn>,
    rows: List<List<DataCell>>,
    modifier: Modifier = Modifier,
    sidePadding: Dp = 10.dp,
) {
    val palette = NeutrinoTheme.palette
    val head = NeutrinoTheme.note.copy(fontWeight = FontWeight.Medium)
    val unit = NeutrinoTheme.note.copy(color = palette.textFaint, fontSize = 11.sp, lineHeight = 15.sp)
    BoxWithConstraints(modifier = modifier.fillMaxWidth()) {
        val least = constraints.maxWidth
        Layout(
            modifier = Modifier.horizontalScroll(rememberScrollState()),
            content = {
                for (column in columns) {
                    Column(Modifier.padding(horizontal = sidePadding, vertical = 6.dp)) {
                        BasicText(column.title, style = head, softWrap = false)
                        if (column.unit.isNotEmpty()) BasicText(column.unit, style = unit, softWrap = false)
                    }
                }
                Box(Modifier.background(palette.border))
                rows.forEachIndexed { index, row ->
                    for (cell in row) {
                        Box(Modifier.padding(horizontal = sidePadding, vertical = 8.dp)) { cell.content() }
                    }
                    if (index < rows.lastIndex) Box(Modifier.background(palette.border))
                }
            },
        ) { measurables, _ ->
            val rule = 1.dp.roundToPx()
            val loose = Constraints()
            var next = 0
            val headers = columns.map { measurables[next++].measure(loose) }
            val headRule = measurables[next++]
            val cells = rows.mapIndexed { index, row ->
                val placed = row.map { measurables[next++].measure(loose) }
                val divider = if (index < rows.lastIndex) measurables[next++] else null
                placed to divider
            }
            val widths = IntArray(columns.size) { headers[it].width }
            rows.forEachIndexed { index, row ->
                var column = 0
                row.forEachIndexed { at, cell ->
                    val width = cells[index].first[at].width
                    val last = (column + cell.span - 1).coerceAtMost(columns.lastIndex)
                    val room = (column..last).sumOf { widths[it] }
                    if (width > room) widths[last] += width - room
                    column += cell.span
                }
            }
            val natural = widths.sum()
            if (natural in 1 until least) {
                val extra = least - natural
                var given = 0
                for (column in widths.indices) {
                    val share = if (column == widths.lastIndex) extra - given else extra * widths[column] / natural
                    widths[column] += share
                    given += share
                }
            }
            val total = widths.sum()
            val starts = IntArray(columns.size)
            for (column in 1 until columns.size) starts[column] = starts[column - 1] + widths[column - 1]
            val headHeight = headers.maxOfOrNull { it.height } ?: 0
            val rowHeights = cells.map { (placed, _) -> placed.maxOfOrNull { it.height } ?: 0 }
            val height = headHeight + rule + rowHeights.sum() + rule * (rows.size - 1).coerceAtLeast(0)
            val headRulePlaced = headRule.measure(Constraints.fixed(total, rule))
            val dividers = cells.map { (_, divider) -> divider?.measure(Constraints.fixed(total, rule)) }
            layout(total, height) {
                headers.forEachIndexed { column, header ->
                    val room = if (columns[column].isNumber) widths[column] - header.width else 0
                    val x = starts[column] + room
                    header.place(x, headHeight - header.height)
                }
                headRulePlaced.place(0, headHeight)
                var y = headHeight + rule
                rows.forEachIndexed { index, row ->
                    var column = 0
                    row.forEachIndexed { at, cell ->
                        val placed = cells[index].first[at]
                        val last = (column + cell.span - 1).coerceAtMost(columns.lastIndex)
                        val room = (column..last).sumOf { widths[it] }
                        val isRight = cell.span == 1 && columns[column].isNumber
                        val x = if (isRight) starts[column] + room - placed.width else starts[column]
                        placed.place(x, y + (rowHeights[index] - placed.height) / 2)
                        column += cell.span
                    }
                    y += rowHeights[index]
                    dividers[index]?.let {
                        it.place(0, y)
                        y += rule
                    }
                }
            }
        }
    }
}
