package io.github.iffix.neutrino.design

/**
 * One row of a [PlotChart]: a path and its marks.
 *
 * @property label The row's word, at its left.
 * @property marks Its marks, drawn in order, a later one over an earlier one.
 * @property tip What a tap on the row shows: every series of the row.
 */
data class PlotRow(val label: String, val marks: List<PlotMark>, val tip: List<ChartTipLine>)
