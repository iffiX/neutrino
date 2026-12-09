package io.github.iffix.neutrino.screen

/**
 * One use's grade of a tested path.
 *
 * @property grade `good`, `usable` or `poor`, worded as `ui.test.grade.<grade>`.
 * @property figure The number behind it, as What it suits writes it.
 */
data class PathTestGrade(val grade: String, val figure: String)
