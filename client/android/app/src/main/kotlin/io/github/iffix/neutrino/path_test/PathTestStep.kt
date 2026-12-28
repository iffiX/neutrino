package io.github.iffix.neutrino.path_test

/**
 * One step of a path test, as the transport's `path_test_step` names it.
 *
 * @property bindingId The hub.
 * @property stage The step.
 * @property progress How far through the path's steps, 0 to 1.
 */
data class PathTestStep(val bindingId: String, val stage: PathTestStage, val progress: Double)
