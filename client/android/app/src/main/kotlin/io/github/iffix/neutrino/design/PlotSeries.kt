package io.github.iffix.neutrino.design

import androidx.compose.ui.graphics.Color

/**
 * One series in a [PlotChart]'s legend.
 *
 * @property label Its word.
 * @property color Its colour.
 * @property isTick Whether its mark is a tick rather than a dot.
 */
data class PlotSeries(val label: String, val color: Color, val isTick: Boolean = false)
