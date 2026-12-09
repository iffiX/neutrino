package io.github.iffix.neutrino.design

import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.log10
import kotlin.math.pow

/**
 * A log scale from the power of ten under the least value to the one over the most, with a tick
 * at each power.
 *
 * @property low The power of ten at the left edge.
 * @property high The power of ten at the right edge, above [low].
 */
class PlotScale private constructor(private val low: Int, private val high: Int) {
    /** The values a grid line and a tick label stand at, left to right. */
    val ticks: List<Double>
        get() = (low..high).map { 10.0.pow(it) }

    /**
     * Where a value stands.
     *
     * @param value A positive value.
     * @return Its place from the left edge, 0 to 1; a value off the scale stands at its edge.
     */
    fun at(value: Double): Float {
        val place = (log10(value.coerceAtLeast(10.0.pow(low))) - low) / (high - low)
        return place.toFloat().coerceIn(0f, 1f)
    }

    companion object {
        /**
         * The scale over some values.
         *
         * @param values The values; those not positive and finite are left out.
         * @return The scale, from 1 to 10 when no value is left.
         */
        fun over(values: List<Double>): PlotScale {
            val positive = values.filter { it > 0 && it.isFinite() }
            val least = positive.minOrNull() ?: 1.0
            val most = positive.maxOrNull() ?: 10.0
            val low = floor(log10(least)).toInt()
            val high = ceil(log10(most)).toInt()
            return PlotScale(low, if (high <= low) low + 1 else high)
        }

        /**
         * A tick's label: thousands as `k`.
         *
         * @param value The tick.
         * @return Such as `0.1`, `10` or `1k`.
         */
        fun tickText(value: Double): String {
            val isThousands = value >= 1000
            val shown = (if (isThousands) value / 1000 else value).toBigDecimal().stripTrailingZeros().toPlainString()
            return if (isThousands) "${shown}k" else shown
        }
    }
}
