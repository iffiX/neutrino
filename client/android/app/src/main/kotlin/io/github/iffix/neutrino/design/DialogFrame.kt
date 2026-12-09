package io.github.iffix.neutrino.design

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog

/**
 * Every dialog of the app: its title over its rule, its body, and its buttons at the bottom right,
 * Cancel before the action. The frame lights amber once anything in it differs from what it opened
 * on. The dialog never scrolls as a whole: the title and the buttons stay in view, and the body alone
 * scrolls inside it.
 *
 * @param title The dialog's title.
 * @param subject What it acts on, beside the title in mono; empty for none.
 * @param onDismiss What a press outside the dialog or Back does: what Cancel does.
 * @param isDirty Whether anything in it differs from what it opened on.
 * @param buttons The buttons, Cancel first.
 * @param body The fields.
 */
@Composable
fun DialogFrame(
    title: String,
    subject: String,
    onDismiss: () -> Unit,
    isDirty: Boolean = false,
    buttons: @Composable RowScope.() -> Unit,
    body: @Composable ColumnScope.() -> Unit,
) {
    val palette = NeutrinoTheme.palette
    val shape = RoundedCornerShape(10.dp)
    Dialog(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(shape)
                .background(palette.surface)
                .border(1.dp, if (isDirty) palette.warn else palette.border, shape)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            DialogTitle(title, subject)
            Column(
                modifier = Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(12.dp),
                content = body,
            )
            Row(
                modifier = Modifier.fillMaxWidth().padding(top = 4.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.End),
                verticalAlignment = Alignment.CenterVertically,
                content = buttons,
            )
        }
    }
}
