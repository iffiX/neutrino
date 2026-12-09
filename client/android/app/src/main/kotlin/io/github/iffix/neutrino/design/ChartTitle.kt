package io.github.iffix.neutrino.design

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/**
 * A chart's title, and its faint note under it.
 *
 * @param title The title.
 * @param modifier Placement.
 * @param note The note, empty for none.
 */
@Composable
fun ChartTitle(title: String, modifier: Modifier = Modifier, note: String = "") {
    Column(modifier = modifier) {
        BasicText(
            title,
            style = NeutrinoTheme.body.copy(fontSize = 13.sp, lineHeight = 19.sp, fontWeight = FontWeight.SemiBold),
        )
        if (note.isNotEmpty()) BasicText(note, style = NeutrinoTheme.note.copy(color = NeutrinoTheme.palette.textFaint))
    }
}
