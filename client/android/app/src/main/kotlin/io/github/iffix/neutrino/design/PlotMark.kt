package io.github.iffix.neutrino.design

import androidx.compose.ui.graphics.Color

/**
 * One mark on a [PlotChart] row. A value of `Double.POSITIVE_INFINITY` is a figure past the
 * test's timeout, drawn at the plot's right edge; a null value draws nothing.
 */
sealed interface PlotMark {
    /**
     * A line between two values, or a wide wash.
     *
     * @property from One end.
     * @property to The other end.
     * @property isWash Whether it is the wide wash of the first series rather than a thin line.
     */
    data class Span(val from: Double?, val to: Double?, val isWash: Boolean = false) : PlotMark

    /**
     * A dot ringed in the surface colour.
     *
     * @property at Its value.
     * @property color Its series' colour.
     */
    data class Dot(val at: Double?, val color: Color) : PlotMark

    /**
     * An upright tick.
     *
     * @property at Its value.
     * @property color Its series' colour.
     */
    data class Tick(val at: Double?, val color: Color) : PlotMark
}
