package io.github.iffix.neutrino.design

import androidx.compose.runtime.Composable

/**
 * One cell of a [DataTable] row.
 *
 * @property span How many columns it stands across.
 * @property content What it shows.
 */
class DataCell(val span: Int = 1, val content: @Composable () -> Unit)
