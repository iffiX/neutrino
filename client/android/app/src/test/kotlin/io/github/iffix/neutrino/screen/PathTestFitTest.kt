package io.github.iffix.neutrino.screen

import io.github.iffix.neutrino.path_test.PathTestPath
import org.junit.Assert.assertEquals
import org.junit.Test

class PathTestFitTest {
    private fun path(p95: Double?, down: Double?, loaded: Double?) = PathTestPath(
        path = "lan",
        result = "closed",
        isMeasured = true,
        rttP95Ms = p95,
        downMbps = down,
        loadedRttP95Ms = mapOf("download" to loaded),
    )

    private fun fit(path: PathTestPath) = PathTestFit.of(path, 3000) { "loaded $it ms" }

    @Test
    fun eachUseIsGradedByTheBoundsOfClientMd() {
        val fast = fit(path(20.0, 200.0, 40.0))
        assertEquals(PathTestGrade("good", "p95 20 ms"), fast.terminal)
        assertEquals("good", fast.web.grade)
        assertEquals("good", fast.desktop.grade)
        assertEquals(PathTestGrade("good", "200 Mbit/s"), fast.files)
        val middle = fit(path(150.0, 9.0, 200.0))
        assertEquals("usable", middle.terminal.grade)
        assertEquals("usable", middle.web.grade)
        assertEquals("usable", middle.desktop.grade)
        assertEquals("poor", middle.files.grade)
    }

    @Test
    fun aUseOfTwoMeasuresTakesTheWorseWithItsNumberAndTheSecondsOnATie() {
        val slowLine = fit(path(30.0, 2.0, 50.0))
        assertEquals(PathTestGrade("poor", "2 Mbit/s"), slowLine.web)
        val tie = fit(path(30.0, 50.0, 50.0))
        assertEquals(PathTestGrade("good", "loaded 50 ms"), tie.desktop)
        assertEquals(PathTestGrade("good", "50 Mbit/s"), tie.web)
    }

    @Test
    fun aFigurePastTheTimeoutIsWorseThanAnyBound() {
        val lost = fit(path(null, 100.0, null))
        assertEquals(PathTestGrade("poor", "p95 > 3000 ms"), lost.terminal)
        assertEquals(PathTestGrade("poor", "loaded > 3000 ms"), lost.desktop)
        assertEquals("poor", PathTestFit.grade(null, 10.0 to 3.0, isHigherBetter = true))
        assertEquals("usable", PathTestFit.grade(3.0, 10.0 to 3.0, isHigherBetter = true))
        assertEquals("good", PathTestFit.grade(100.0, 100.0 to 250.0, isHigherBetter = false))
    }
}
