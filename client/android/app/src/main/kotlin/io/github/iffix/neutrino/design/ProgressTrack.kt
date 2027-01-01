package io.github.iffix.neutrino.design

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp

/**
 * A bar that fills from the left.
 *
 * @param progress How full it is, 0 to 1.
 * @param modifier The bar's place and width.
 */
@Composable
fun ProgressTrack(progress: Float, modifier: Modifier = Modifier) {
    val palette = NeutrinoTheme.palette
    val shape = RoundedCornerShape(50)
    Box(modifier.height(6.dp).clip(shape).background(palette.elevated)) {
        Box(
            Modifier
                .fillMaxHeight()
                .fillMaxWidth(progress.coerceIn(0f, 1f))
                .clip(shape)
                .background(palette.accent),
        )
    }
}
