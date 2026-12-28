package io.github.iffix.neutrino.path_test

/**
 * One path of a running test.
 *
 * @property path The path's word.
 * @property stage The step it is in.
 * @property progress How far through its steps, 0 to 1.
 */
data class PathTestRunPath(
    val path: String,
    val stage: PathTestStage = PathTestStage.WAITING,
    val progress: Double = 0.0,
)
