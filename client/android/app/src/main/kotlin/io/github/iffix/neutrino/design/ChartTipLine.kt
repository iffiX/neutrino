package io.github.iffix.neutrino.design

import androidx.compose.ui.graphics.Color

/**
 * One line of a [ChartTip].
 *
 * @property color The series' colour.
 * @property value The value.
 * @property label The series' word, empty for none.
 */
data class ChartTipLine(val color: Color, val value: String, val label: String = "")
