package io.github.iffix.neutrino.screen

import io.github.iffix.neutrino.CLIENT_REACHED_THROUGH
import io.github.iffix.neutrino.channel.HubPath
import io.github.iffix.neutrino.design.DotTone
import io.github.iffix.neutrino.words.WordCatalog
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.roundToLong

/** What a figure with no value reads. */
const val DETAILS_EMPTY = "—"

/** The results a round or a test gives a path, each worded as `ui.path_result.<result>`. */
val DETAILS_PATH_RESULTS: List<String> = listOf("won", "closed", "no_answer", "refused", "switched_off")

private val BYTE_UNITS = listOf("B", "KB", "MB", "GB", "TB")

/**
 * A number as the Details page writes it: one decimal under 10, whole from 10.
 *
 * @param value The number, or null.
 * @return The text, or `—` for none.
 */
fun detailsNumber(value: Double?): String {
    if (value == null || value.isNaN() || value.isInfinite()) return DETAILS_EMPTY
    if (abs(value) >= 10) return value.roundToLong().toString()
    val tenths = String.format(Locale.ROOT, "%.1f", value)
    return tenths.removeSuffix(".0")
}

/**
 * A number with its unit.
 *
 * @param value The number, or null.
 * @param unit The unit.
 * @return `<number> <unit>`, or `—` for none.
 */
fun detailsUnit(value: Double?, unit: String): String = if (value ==
    null
) {
    DETAILS_EMPTY
} else {
    "${detailsNumber(value)} $unit"
}

/**
 * A round trip of a test: its number, or `> <timeout>` for one past the timeout, which the test holds as null.
 *
 * @param value The figure.
 * @param limitMs The test's timeout.
 * @return The text.
 */
fun detailsRtt(value: Double?, limitMs: Long): String = if (value == null) "> $limitMs" else detailsNumber(value)

/**
 * A round trip of a test with its unit, as a tip and What it suits say it.
 *
 * @param value The figure.
 * @param limitMs The test's timeout.
 * @return The text.
 */
fun detailsRttUnit(value: Double?, limitMs: Long): String =
    if (value == null) "> $limitMs ms" else detailsUnit(value, "ms")

/**
 * Bytes in decimal units.
 *
 * @param bytes The bytes.
 * @return The number and its unit.
 */
fun detailsByteParts(bytes: Long): Pair<String, String> {
    var value = bytes.coerceAtLeast(0).toDouble()
    var unit = 0
    while (value >= 1000 && unit < BYTE_UNITS.lastIndex) {
        value /= 1000
        unit += 1
    }
    val number = if (unit == 0) value.roundToLong().toString() else detailsNumber(value)
    return number to BYTE_UNITS[unit]
}

/**
 * Bytes in decimal units, as one text.
 *
 * @param bytes The bytes.
 * @return `<number> <unit>`.
 */
fun detailsBytes(bytes: Long): String = detailsByteParts(bytes).let { (number, unit) -> "$number $unit" }

/**
 * A length of time: hours and minutes, minutes and seconds, or seconds.
 *
 * @param seconds The length.
 * @param words The catalog.
 * @return The text.
 */
fun detailsDuration(seconds: Double, words: WordCatalog): String {
    val total = seconds.coerceAtLeast(0.0).roundToLong()
    val hours = total / 3600
    val minutes = (total % 3600) / 60
    val rest = total % 60
    return when {
        hours > 0 -> words.word("ui.time.h_min", mapOf("h" to hours, "min" to minutes))
        minutes > 0 && rest > 0 -> words.word("ui.time.min_s", mapOf("min" to minutes, "s" to rest))
        minutes > 0 -> words.word("ui.time.min", mapOf("min" to minutes))
        else -> words.word("ui.time.s", mapOf("s" to rest))
    }
}

/**
 * How long ago a moment was, in its largest whole unit.
 *
 * @param seconds The time since it.
 * @param words The catalog.
 * @return The text.
 */
fun detailsAgo(seconds: Double, words: WordCatalog): String = when {
    seconds < 60 -> words.word("ui.time.just_now")
    seconds < 3600 -> words.word("ui.time.minutes_ago", mapOf("n" to floor(seconds / 60).toLong()))
    seconds < 86400 -> words.word("ui.time.hours_ago", mapOf("n" to floor(seconds / 3600).toLong()))
    else -> words.word("ui.time.days_ago", mapOf("n" to floor(seconds / 86400).toLong()))
}

/**
 * A moment's time of day.
 *
 * @param at The moment, in seconds since the epoch.
 * @param zone The phone's time zone.
 * @return `HH:mm`.
 */
fun detailsClock(at: Double, zone: ZoneId): String =
    DateTimeFormatter.ofPattern("HH:mm").format(Instant.ofEpochMilli((at * 1000).toLong()).atZone(zone))

/**
 * A moment's day and time, in the page's language.
 *
 * @param at The moment, in seconds since the epoch.
 * @param language The page's language, one of the client's languages.
 * @param zone The phone's time zone.
 * @return Such as `12月8日 23:39`, `Dec 8, 23:39` or `8 Dez. 23:39`.
 */
fun detailsDateTime(at: Double, language: String, zone: ZoneId): String {
    val pattern = when (language.substringBefore('-')) {
        "zh", "ja" -> "M月d日 HH:mm"
        "ko" -> "M월 d일 HH:mm"
        "en" -> "MMM d, HH:mm"
        else -> "d MMM HH:mm"
    }
    val locale = Locale.forLanguageTag(language)
    return DateTimeFormatter.ofPattern(pattern, locale).format(Instant.ofEpochMilli((at * 1000).toLong()).atZone(zone))
}

/**
 * An app's row in Today's usage.
 *
 * @param name The app's title.
 * @param machine Its machine's name, empty where the hub names none.
 * @return `<app> · <machine>`, or the app alone.
 */
fun detailsAppLabel(name: String, machine: String): String = if (machine.isEmpty()) name else "$name · $machine"

/**
 * A path's word.
 *
 * @param path The path.
 * @param words The catalog.
 * @return `ui.through.<path>`, or the path itself for one this build does not name.
 */
fun detailsPathWord(path: String, words: WordCatalog): String =
    if (path in CLIENT_REACHED_THROUGH) words.word("ui.through.$path") else path

/**
 * A path's word with its node, its link or its IP version after it.
 *
 * @param path The path.
 * @param paths The hub's paths.
 * @param words The catalog.
 * @return The text.
 */
fun detailsPathTitle(path: String, paths: List<HubPath>, words: WordCatalog): String {
    val word = detailsPathWord(path, words)
    val entry = paths.firstOrNull { it.path == path } ?: return word
    val detail = when {
        entry.node.isNotEmpty() -> entry.node

        entry.link == "p2p" || entry.link == "relayed" -> words.word("ui.link.${entry.link}")

        entry.path == "direct" && (entry.ipVersion == 4 || entry.ipVersion == 6) -> words.word(
            "ui.ip.${entry.ipVersion}",
        )

        else -> ""
    }
    return if (detail.isEmpty()) word else "$word · $detail"
}

/**
 * The dot a path's result wears.
 *
 * @param result The result.
 * @return Green for a completed handshake, red for no answer or a refusal, grey otherwise.
 */
fun detailsResultTone(result: String): DotTone = when (result) {
    "won", "closed" -> DotTone.OK
    "no_answer", "refused" -> DotTone.BAD
    else -> DotTone.OFF
}
