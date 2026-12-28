package io.github.iffix.neutrino.path_test

import io.github.iffix.neutrino.channel.ChannelResult

/**
 * One hub's performance test as the state document holds it.
 *
 * @property test The last finished test, null before the first.
 * @property run The test that runs, null when none.
 * @property error The code the last test ended in, such as `bench_busy`, kept until the next test or a refresh.
 */
data class PathTestLine(
    val test: PathTest? = null,
    val run: PathTestRun? = null,
    val error: ChannelResult.Refused? = null,
)
