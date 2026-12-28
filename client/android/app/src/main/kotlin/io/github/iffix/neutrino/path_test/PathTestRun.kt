package io.github.iffix.neutrino.path_test

/**
 * The performance test that runs on one hub: the state document's `test_run`.
 *
 * @property trafficMb The traffic chosen per path, in MB; 0 for a reach-only test.
 * @property startedAt When it started, in seconds since the epoch.
 * @property isReachOnly Whether each path's handshake alone runs.
 * @property paths One per path to test, in rank order.
 */
data class PathTestRun(
    val trafficMb: Int,
    val startedAt: Double,
    val isReachOnly: Boolean,
    val paths: List<PathTestRunPath>,
)
