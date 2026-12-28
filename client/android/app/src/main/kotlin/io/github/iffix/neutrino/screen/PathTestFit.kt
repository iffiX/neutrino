package io.github.iffix.neutrino.screen

import io.github.iffix.neutrino.path_test.PathTestPath

/**
 * What a tested path suits, graded as client.md's table fixes it: each use good, usable or poor,
 * with the number behind the grade. A use with two measures takes the worse grade, and the number
 * of that measure, the second's on a tie; a figure past the timeout is worse than any bound.
 *
 * @property terminal The terminal's grade, by the idle p95.
 * @property web Web apps', by the idle p95 and the download.
 * @property desktop Remote desktop's, by the download and the p95 under download.
 * @property files Files', by the download.
 */
data class PathTestFit(
    val terminal: PathTestGrade,
    val web: PathTestGrade,
    val desktop: PathTestGrade,
    val files: PathTestGrade,
) {
    companion object {
        /**
         * Grade one path.
         *
         * @param path A measured path.
         * @param limitMs The test's timeout.
         * @param loadedLabel Words the p95 under download, given its figure, as What it suits writes it.
         * @return The four grades.
         */
        fun of(path: PathTestPath, limitMs: Long, loadedLabel: (String) -> String): PathTestFit {
            val p95 = "p95 ${detailsRttUnit(path.rttP95Ms, limitMs)}"
            val down = detailsUnit(path.downMbps, "Mbit/s")
            val loaded = path.loadedRttP95Ms[LOADED_DOWNLOAD]
            val desktopLoaded = PathTestGrade(
                grade(loaded, DESKTOP_LOADED_MS, isHigherBetter = false),
                loadedLabel(detailsRtt(loaded, limitMs)),
            )
            return PathTestFit(
                terminal = PathTestGrade(grade(path.rttP95Ms, TERMINAL_P95_MS, isHigherBetter = false), p95),
                web = worse(
                    PathTestGrade(grade(path.rttP95Ms, WEB_P95_MS, isHigherBetter = false), p95),
                    PathTestGrade(grade(path.downMbps, WEB_DOWN_MBPS, isHigherBetter = true), down),
                ),
                desktop = worse(
                    PathTestGrade(grade(path.downMbps, DESKTOP_DOWN_MBPS, isHigherBetter = true), down),
                    desktopLoaded,
                ),
                files = PathTestGrade(grade(path.downMbps, FILES_DOWN_MBPS, isHigherBetter = true), down),
            )
        }

        /**
         * One measure's grade: good within the first bound, usable within the second.
         *
         * @param value The figure, null past the timeout or not measured.
         * @param bounds The good bound, then the usable one.
         * @param isHigherBetter Whether a larger figure is better.
         * @return `good`, `usable` or `poor`.
         */
        fun grade(value: Double?, bounds: Pair<Double, Double>, isHigherBetter: Boolean): String {
            if (value == null) return POOR
            val isWithin = { bound: Double -> if (isHigherBetter) value >= bound else value <= bound }
            return when {
                isWithin(bounds.first) -> GOOD
                isWithin(bounds.second) -> USABLE
                else -> POOR
            }
        }

        private fun worse(first: PathTestGrade, second: PathTestGrade): PathTestGrade =
            if (GRADES.indexOf(first.grade) > GRADES.indexOf(second.grade)) first else second

        /** The grades, best first. */
        val GRADES = listOf("good", "usable", "poor")
        private const val GOOD = "good"
        private const val USABLE = "usable"
        private const val POOR = "poor"
        private const val LOADED_DOWNLOAD = "download"
        private val TERMINAL_P95_MS = 100.0 to 250.0
        private val WEB_P95_MS = 80.0 to 200.0
        private val WEB_DOWN_MBPS = 10.0 to 3.0
        private val DESKTOP_DOWN_MBPS = 20.0 to 8.0
        private val DESKTOP_LOADED_MS = 120.0 to 300.0
        private val FILES_DOWN_MBPS = 50.0 to 10.0
    }
}
