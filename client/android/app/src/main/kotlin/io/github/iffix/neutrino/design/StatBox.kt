package io.github.iffix.neutrino.design

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * One figure of the Details page: its label over its value, the unit small after the value.
 *
 * @param label What the figure is.
 * @param value The figure.
 * @param unit Its unit, empty for none.
 * @param modifier Placement.
 */
@Composable
fun StatBox(label: String, value: String, unit: String, modifier: Modifier = Modifier) {
    val palette = NeutrinoTheme.palette
    val shape = RoundedCornerShape(10.dp)
    Column(
        modifier = modifier
            .clip(shape)
            .background(palette.bg)
            .border(1.dp, palette.border, shape)
            .padding(horizontal = 12.dp, vertical = 10.dp),
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        BasicText(label, style = NeutrinoTheme.note)
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.Bottom) {
            BasicText(
                value,
                style = NeutrinoTheme.body.copy(fontSize = 18.sp, lineHeight = 24.sp, fontWeight = FontWeight.Bold),
            )
            if (unit.isNotEmpty()) {
                BasicText(unit, style = NeutrinoTheme.note, modifier = Modifier.padding(bottom = 2.dp))
            }
        }
    }
}
