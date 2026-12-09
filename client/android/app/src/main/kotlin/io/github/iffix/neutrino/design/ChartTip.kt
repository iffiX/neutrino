package io.github.iffix.neutrino.design

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntRect
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Popup
import androidx.compose.ui.window.PopupPositionProvider
import androidx.compose.ui.window.PopupProperties
import kotlin.math.roundToInt

/**
 * What a hover shows on the desktop, shown by a tap: a title, then one line per series, its value
 * strong after the series' line key. It stands below and right of the tap, above it where the
 * window's bottom is too near, and inside the window; a touch anywhere else takes it away.
 *
 * @param title The mark's name, empty for none.
 * @param lines Each series' colour, value and word.
 * @param at The tap, in the bounds of the layout that holds this tip.
 * @param onDismiss What a touch outside the tip does.
 */
@Composable
fun ChartTip(title: String, lines: List<ChartTipLine>, at: Offset, onDismiss: () -> Unit) {
    val palette = NeutrinoTheme.palette
    val density = LocalDensity.current
    val margin = with(density) { 8.dp.roundToPx() }
    val right = with(density) { 12.dp.roundToPx() }
    val below = with(density) { 14.dp.roundToPx() }
    val above = with(density) { 10.dp.roundToPx() }
    val place = remember(at, margin) {
        object : PopupPositionProvider {
            override fun calculatePosition(
                anchorBounds: IntRect,
                windowSize: IntSize,
                layoutDirection: LayoutDirection,
                popupContentSize: IntSize,
            ): IntOffset {
                val x = anchorBounds.left + at.x.roundToInt()
                val y = anchorBounds.top + at.y.roundToInt()
                val left = (x + right).coerceAtMost(windowSize.width - popupContentSize.width - margin)
                val isAbove = y + below + popupContentSize.height > windowSize.height - margin
                val top = if (isAbove) y - popupContentSize.height - above else y + below
                return IntOffset(left.coerceAtLeast(margin), top.coerceAtLeast(margin))
            }
        }
    }
    val shape = RoundedCornerShape(8.dp)
    Popup(
        popupPositionProvider = place,
        onDismissRequest = onDismiss,
        properties = PopupProperties(focusable = false, dismissOnClickOutside = true),
    ) {
        Column(
            modifier = Modifier
                .shadow(12.dp, shape, ambientColor = palette.shadow)
                .clip(shape)
                .background(palette.elevated)
                .border(1.dp, palette.borderStrong, shape)
                .padding(horizontal = 10.dp, vertical = 6.dp),
            verticalArrangement = Arrangement.spacedBy(2.dp),
        ) {
            if (title.isNotEmpty()) BasicText(title, style = NeutrinoTheme.note)
            for (line in lines) {
                Row(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Box(
                        Modifier.size(
                            width = 10.dp,
                            height = 2.dp,
                        ).clip(RoundedCornerShape(1.dp)).background(line.color),
                    )
                    BasicText(
                        line.value,
                        style = NeutrinoTheme.note.copy(color = palette.text, fontWeight = FontWeight.SemiBold),
                    )
                    if (line.label.isNotEmpty()) BasicText(line.label, style = NeutrinoTheme.note)
                }
            }
        }
    }
}
