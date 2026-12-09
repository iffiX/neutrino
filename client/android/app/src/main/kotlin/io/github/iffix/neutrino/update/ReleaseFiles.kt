package io.github.iffix.neutrino.update

import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

/** What the app reads of a release's files, and how it ranks the sites it reads them from. */
object ReleaseFiles {
    private val digest = Regex("^[0-9a-f]{64}$")

    /**
     * The release `latest.json` names.
     *
     * @param bytes The file.
     * @return Its `tag` and `version`, or null when it names none.
     */
    fun latestOf(bytes: ByteArray): Pair<String, String>? {
        val json = try {
            Json.parseToJsonElement(String(bytes, Charsets.UTF_8)) as? JsonObject
        } catch (_: SerializationException) {
            null
        } ?: return null
        val tag = (json["tag"] as? JsonPrimitive)?.content.orEmpty()
        val version = (json["version"] as? JsonPrimitive)?.content.orEmpty()
        if (tag.isEmpty() || partsOf(version) == null) return null
        return tag to version
    }

    /**
     * Whether a version is newer than another.
     *
     * @param candidate The version read.
     * @param current This app's version.
     * @return True when its major, minor and patch, in that order, are greater; a version of no such shape is
     *   not, and no version is newer than a current one that does not parse or ends in `+dev`.
     */
    fun isNewer(candidate: String, current: String): Boolean {
        val next = partsOf(candidate) ?: return false
        val now = partsOf(current) ?: return false
        for (index in next.indices) {
            if (next[index] != now[index]) return next[index] > now[index]
        }
        return false
    }

    /**
     * Whether a text is a `SHA256SUMS`: one `<sha256>  <name>` per line, at least one.
     *
     * @param sums The text.
     * @return True when every line that is not blank is a digest and a name.
     */
    fun isListing(sums: String): Boolean {
        val lines = sums.lines().filter { it.isNotBlank() }
        return lines.isNotEmpty() && lines.all {
            val parts = it.trim().split(Regex("\\s+"))
            parts.size == 2 && digest.matches(parts[0].lowercase())
        }
    }

    /**
     * A file's digest in a release's `SHA256SUMS`.
     *
     * @param sums The file's text, one `<sha256>  <name>` per line.
     * @param name The file's name.
     * @return The lowercase hex digest, or null when the list names no such file.
     */
    fun digestOf(sums: String, name: String): String? = sums.lineSequence()
        .map { it.trim().split(Regex("\\s+"), limit = 2) }
        .firstOrNull { it.size == 2 && it[1].removePrefix("*") == name && digest.matches(it[0].lowercase()) }
        ?.get(0)?.lowercase()

    /**
     * Rank the sites that answered a probe: each speed scored over the best speed and each latency
     * as the best latency over it, half each, the highest total first.
     *
     * @param probes Each site's address, speed in bytes a second and latency in milliseconds; null
     *   measures for a site that did not answer.
     * @return The addresses that answered, best first.
     */
    fun rank(probes: List<SiteProbe>): List<String> {
        val answered = probes.filter { it.speed != null && it.latencyMs != null }
        val bestSpeed = answered.maxOfOrNull { it.speed ?: 0.0 }?.coerceAtLeast(1e-9) ?: return emptyList()
        val bestLatency = answered.minOfOrNull { it.latencyMs ?: 0.0 }?.coerceAtLeast(1e-3) ?: return emptyList()
        return answered.sortedByDescending {
            0.5 * (it.speed ?: 0.0) / bestSpeed + 0.5 * bestLatency / (it.latencyMs ?: 0.0).coerceAtLeast(1e-3)
        }.map { it.url }
    }

    private fun partsOf(version: String): List<Int>? {
        val parts = version.substringBefore('-').split('.').map { it.toIntOrNull() ?: return null }
        return parts.takeIf { it.size == 3 }
    }
}
