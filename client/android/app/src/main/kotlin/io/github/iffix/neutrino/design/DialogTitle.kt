package io.github.iffix.neutrino.design

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

/**
 * Every dialog's title: the grey label of a panel over its rule, and what the dialog acts on beside
 * it in mono, in the same grey.
 *
 * @param title The dialog's title.
 * @param subject What it acts on: a hub's name, a share's, an app's machine; empty for none.
 * @param modifier Placement.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun DialogTitle(title: String, subject: String, modifier: Modifier = Modifier) {
    val palette = NeutrinoTheme.palette
    val label = NeutrinoTheme.note.copy(fontSize = 11.sp, lineHeight = 16.sp, fontWeight = FontWeight.SemiBold)
    FlowRow(
        modifier = modifier
            .fillMaxWidth()
            .drawBehind {
                drawLine(palette.border, Offset(0f, size.height), Offset(size.width, size.height), 1.dp.toPx())
            }
            .padding(bottom = 6.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        itemVerticalAlignment = Alignment.CenterVertically,
    ) {
        BasicText(title.uppercase(), style = label.copy(letterSpacing = 0.09.em))
        if (subject.isNotEmpty()) {
            BasicText(subject, style = label.copy(fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Normal))
        }
    }
}
