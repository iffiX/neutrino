package io.github.iffix.neutrino.design

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp

/**
 * The panel's AI tools tabs: a row of words over a faint rule, the chosen one in the text colour over
 * a 2 dp accent line, the others muted.
 *
 * @param tabs Each tab's key and word.
 * @param chosen The chosen tab's key.
 * @param onPick What a press on a tab does, with its key.
 * @param modifier Placement.
 */
@Composable
fun ViewTabs(
    tabs: List<Pair<String, String>>,
    chosen: String,
    onPick: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    val palette = NeutrinoTheme.palette
    Row(
        modifier = modifier
            .fillMaxWidth()
            .drawBehind {
                drawLine(palette.border, Offset(0f, size.height), Offset(size.width, size.height), 1.dp.toPx())
            },
    ) {
        for ((key, word) in tabs) {
            val isChosen = key == chosen
            Column(
                modifier = Modifier
                    .width(IntrinsicSize.Max)
                    .clickable(role = Role.Tab) { onPick(key) }
                    .padding(horizontal = 14.dp),
            ) {
                BasicText(
                    word,
                    style = NeutrinoTheme.body.copy(color = if (isChosen) palette.text else palette.textMuted),
                    modifier = Modifier.padding(vertical = 10.dp),
                )
                Spacer(
                    Modifier
                        .fillMaxWidth()
                        .height(2.dp)
                        .then(if (isChosen) Modifier.background(palette.accent) else Modifier),
                )
            }
        }
    }
}
