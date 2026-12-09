package io.github.iffix.neutrino.design

import org.junit.Assert.assertEquals
import org.junit.Test

class PlotScaleTest {
    @Test
    fun theScaleRunsFromThePowerUnderTheLeastToThePowerOverTheMost() {
        val scale = PlotScale.over(listOf(3.0, 250.0))
        assertEquals(listOf(1.0, 10.0, 100.0, 1000.0), scale.ticks)
        assertEquals(0f, scale.at(1.0), 1e-6f)
        assertEquals(1f / 3, scale.at(10.0), 1e-6f)
        assertEquals(1f, scale.at(1000.0), 1e-6f)
    }

    @Test
    fun aValueOffTheScaleStandsAtItsEdgeAndNoValueGivesOneToTen() {
        val scale = PlotScale.over(listOf(5.0, Double.POSITIVE_INFINITY, 0.0))
        assertEquals(listOf(1.0, 10.0), scale.ticks)
        assertEquals(0f, scale.at(0.1), 1e-6f)
        assertEquals(1f, scale.at(1e9), 1e-6f)
        assertEquals(listOf(1.0, 10.0), PlotScale.over(emptyList()).ticks)
    }

    @Test
    fun aTickIsWrittenWithThousandsAsK() {
        assertEquals("0.1", PlotScale.tickText(0.1))
        assertEquals("10", PlotScale.tickText(10.0))
        assertEquals("1k", PlotScale.tickText(1000.0))
        assertEquals("10k", PlotScale.tickText(10000.0))
    }
}
