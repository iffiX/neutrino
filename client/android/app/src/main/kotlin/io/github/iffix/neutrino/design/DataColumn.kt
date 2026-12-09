package io.github.iffix.neutrino.design

/**
 * One column of a [DataTable].
 *
 * @property title Its header.
 * @property unit The unit under the header, empty for none.
 * @property isNumber Whether its cells hold figures, set against the column's right edge.
 */
data class DataColumn(val title: String, val unit: String = "", val isNumber: Boolean = false)
